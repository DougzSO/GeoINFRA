"""Compact corridor graph from already computed routes (pilot-agnostic).

Input: routes, each an ordered list of hashable vertices (grid cell indices or
coordinate pairs) with per-step attributes. Output: a graph whose nodes are the
route endpoints, the junctions (vertices where the set of incident steps is not
a simple chain) and the points where a route enters or leaves a reference
infrastructure; edges are the chains between nodes.

Rules kept on purpose:

* connectivity comes only from vertices shared by routes that were already
  computed; nothing is linked because two vertices are near each other;
* ``km`` is physical length, ``km_eq`` is the cost of the source model in
  kilometre-equivalents; they are separate fields and never mixed;
* no value is estimated: a missing attribute stays ``None``.

This is a presentation graph for screening. It is not a GIS topology, not an
engineering route and not a feasibility result (see ``network.py`` for the
generic graph utility, which this module does not replace).
"""

from __future__ import annotations

import heapq
import math
from collections import defaultdict
from collections.abc import Collection, Hashable, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

SIMPLIFY_TOLERANCE_M = 100.0
DEFAULT_NODE_SPACING_KM = 10.0  # trunk node every N km along a reference right of way
ROUND_KM = 3


@dataclass
class Route:
    """One computed corridor from a source to a destination."""

    route_id: str
    source_id: str
    destination_id: str
    alternative: str
    vertices: Sequence[Hashable]
    step_km: np.ndarray
    step_cost: np.ndarray | None = None
    step_attrs: Mapping[str, np.ndarray] = field(default_factory=dict)
    reference_cost: float | None = None
    # "route": a computed corridor (source to destination). The others belong to the
    # reference network (ADR-0034): "ramal" source to the right of way, "trunk" a path
    # along it, "link" right of way to destination. Only "route" is counted as a route.
    role: str = "route"

    def __post_init__(self) -> None:
        steps = len(self.vertices) - 1
        if steps < 1:
            raise ValueError(f"{self.route_id}: a route needs at least two vertices")
        arrays = [self.step_km, *self.step_attrs.values()]
        if self.step_cost is not None:
            arrays.append(self.step_cost)
        if any(len(a) != steps for a in arrays):
            raise ValueError(f"{self.route_id}: step arrays do not match the vertices")


@dataclass
class Edge:
    edge_id: int
    u: str
    v: str
    vertices: list[Hashable]
    km: float
    km_eq: float | None
    attrs: dict[str, float]
    routes: list[int]
    # Reference infrastructure the whole chain runs along (ADR-0024); empty when it
    # does not.
    reference: list[str] = field(default_factory=list)


@dataclass
class Graph:
    nodes: dict[str, dict]
    edges: list[Edge]
    routes: list[Route]
    route_edges: list[list[int]]  # signed edge ids: +id forward, -(id+1) reversed
    vertex_of: dict[str, Hashable]
    extra: list[Route] = field(default_factory=list)  # ramal / trunk / link paths
    extra_edges: list[list[int]] = field(default_factory=list)


def _key(a: Hashable, b: Hashable) -> tuple[Hashable, Hashable]:
    """Canonical undirected key; vertices of mixed types are ordered by repr."""
    try:
        return (a, b) if a <= b else (b, a)  # type: ignore[operator]
    except TypeError:
        return (a, b) if repr(a) <= repr(b) else (b, a)


def build_graph(
    routes: Sequence[Route],
    reference_vertices: Mapping[str, set[Hashable]] | None = None,
    supply: Mapping[str, Mapping[str, float | None]] | None = None,
    tolerance: float = 1e-6,
    extra: Sequence[Route] = (),
    marks: Collection[Hashable] = (),
) -> Graph:
    """Assemble nodes and edges from the shared steps of ``routes``.

    ``extra`` are paths of the reference network (ramais, trunk, link): their steps
    become edges like any other, but they are not routes: they do not count as users
    of an edge, do not appear in ``routes`` and name no destination of their own.
    ``marks`` are vertices that must be nodes (the trunk stations every N km).
    """
    n_routes = len(routes)
    routes = [*routes, *extra]  # indices >= n_routes are the extra paths
    step_data: dict[tuple, tuple[float, float | None, dict[str, float]]] = {}
    users: dict[tuple, set[int]] = defaultdict(set)
    neighbours: dict[Hashable, set[Hashable]] = defaultdict(set)
    for index, route in enumerate(routes):
        v = route.vertices
        for i in range(len(v) - 1):
            a, b = v[i], v[i + 1]
            if a == b:
                raise ValueError(f"{route.route_id}: repeated vertex {a}")
            key = _key(a, b)
            km = float(route.step_km[i])
            cost = None if route.step_cost is None else float(route.step_cost[i])
            attrs = {k: float(x[i]) for k, x in route.step_attrs.items()}
            known = step_data.get(key)
            if known is None:
                step_data[key] = (km, cost, attrs)
            else:
                same = abs(known[0] - km) <= tolerance + 1e-9 * abs(km)
                if cost is not None and known[1] is not None:
                    same &= abs(known[1] - cost) <= 1e-6 * max(1.0, abs(cost))
                if not same:
                    raise ValueError(
                        f"step {key} has different values in two routes "
                        f"({known[:2]} vs {km, cost}); the routes use different graphs"
                    )
            if index < n_routes:
                users[key].add(index)
            neighbours[a].add(b)
            neighbours[b].add(a)

    node_vertices: set[Hashable] = set()
    kind_of: dict[Hashable, set[str]] = defaultdict(set)
    for route in routes:
        if route.role in ("route", "ramal"):
            node_vertices.add(route.vertices[0])
            kind_of[route.vertices[0]].add("source")
        if route.role in ("route", "link"):
            node_vertices.add(route.vertices[-1])
            kind_of[route.vertices[-1]].add("destination")
    for vertex in marks:
        node_vertices.add(vertex)
        kind_of[vertex].add("trunk_mark")
    for vertex, around in neighbours.items():
        if len(around) != 2 and vertex not in node_vertices:
            node_vertices.add(vertex)
            kind_of[vertex].add("junction")
    entry_ids: dict[Hashable, set[str]] = defaultdict(set)
    for ref_id, cells in (reference_vertices or {}).items():
        for route in routes:
            inside = [vertex in cells for vertex in route.vertices]
            for i in range(1, len(inside)):
                if inside[i] != inside[i - 1]:
                    # the vertex that is on the reference infrastructure
                    entry = route.vertices[i] if inside[i] else route.vertices[i - 1]
                    entry_ids[entry].add(ref_id)
    for vertex in entry_ids:
        node_vertices.add(vertex)
        kind_of[vertex].add("reference_entry")

    # Node ids: stable, ordered by role then by vertex.
    names: dict[Hashable, str] = {}
    for route in routes:
        if route.role in ("route", "ramal"):
            names.setdefault(route.vertices[0], route.source_id)
        if route.role in ("route", "link"):
            names.setdefault(route.vertices[-1], route.destination_id)
    counter = 0
    for vertex in sorted(node_vertices, key=repr):
        if vertex not in names:
            counter += 1
            tag = (
                "E"
                if "reference_entry" in kind_of[vertex]
                else "T"
                if "trunk_mark" in kind_of[vertex]
                else "J"
            )
            names[vertex] = f"{tag}{counter}"
    # a vertex that is a source of one route and a pass-through of another keeps
    # its source name; a destination wins over a source.

    visited: set[tuple] = set()
    edges: list[Edge] = []
    edge_of_step: dict[tuple, tuple[int, int]] = {}  # step -> (edge id, direction)

    def walk(start: Hashable, first: Hashable) -> None:
        chain = [start, first]
        key = _key(start, first)
        visited.add(key)
        while chain[-1] not in node_vertices:
            options = [n for n in neighbours[chain[-1]] if n != chain[-2]]
            if not options:
                break
            nxt = options[0]
            visited.add(_key(chain[-1], nxt))
            chain.append(nxt)
        keys = [_key(chain[i], chain[i + 1]) for i in range(len(chain) - 1)]
        km = sum(step_data[k][0] for k in keys)
        costs = [step_data[k][1] for k in keys]
        km_eq = None if any(c is None for c in costs) else float(sum(costs))  # type: ignore[arg-type]
        names_ = {n for k in keys for n in step_data[k][2]}
        attrs = {
            n: sum(step_data[k][2].get(n, 0.0) for k in keys) for n in sorted(names_)
        }
        used = sorted(set().union(*(users[k] for k in keys)))
        # A chain follows a reference when every step has both vertices on it.
        # Transitions
        # always fall on a node (the entry vertex), so a chain is wholly on or off a
        # reference.
        along = sorted(
            ref_id
            for ref_id, cells in (reference_vertices or {}).items()
            if all(
                chain[i] in cells and chain[i + 1] in cells
                for i in range(len(chain) - 1)
            )
        )
        edge = Edge(
            len(edges),
            names[chain[0]],
            names[chain[-1]],
            chain,
            km,
            km_eq,
            attrs,
            used,
            along,
        )
        edges.append(edge)
        for i in range(len(keys)):
            edge_of_step[(chain[i], chain[i + 1])] = (edge.edge_id, 1)
            edge_of_step[(chain[i + 1], chain[i])] = (edge.edge_id, -1)

    for vertex in sorted(node_vertices, key=repr):
        for other in sorted(neighbours[vertex], key=repr):
            if _key(vertex, other) not in visited:
                walk(vertex, other)
    # closed loops with no node at all: start anywhere (should not happen)
    for key in sorted(step_data, key=repr):
        if key not in visited:
            node_vertices.add(key[0])
            names[key[0]] = f"J{len(names) + 1}"
            kind_of[key[0]].add("junction")
            walk(key[0], key[1])

    route_edges: list[list[int]] = []
    for route in routes:
        seq: list[int] = []
        v = route.vertices
        for i in range(len(v) - 1):
            edge_id, sign = edge_of_step[(v[i], v[i + 1])]
            code = edge_id if sign == 1 else -(edge_id + 1)
            if not seq or seq[-1] != code:
                seq.append(code)
        route_edges.append(seq)

    nodes: dict[str, dict] = {}
    for vertex in node_vertices:
        kinds = kind_of[vertex]
        role = (
            "destination"
            if "destination" in kinds
            else "source"
            if "source" in kinds
            else "reference_entry"
            if "reference_entry" in kinds
            else "trunk_mark"
            if "trunk_mark" in kinds
            else "junction"
        )
        nodes[names[vertex]] = {
            "id": names[vertex],
            "kind": role,
            "reference": sorted(entry_ids.get(vertex, ())),
        }
        if role == "source" and supply and names[vertex] in supply:
            nodes[names[vertex]]["supply"] = dict(supply[names[vertex]])
    vertex_of = {names[v]: v for v in node_vertices}
    return Graph(
        nodes,
        edges,
        list(routes[:n_routes]),
        route_edges[:n_routes],
        vertex_of,
        list(routes[n_routes:]),
        route_edges[n_routes:],
    )


# --------------------------------------------------------------------------- #
# Reference network on a regular grid (ADR-0034)
# --------------------------------------------------------------------------- #
# The trunk follows the cells that rasterise a declared reference infrastructure; it is
# a path through those cells, never a link made because two cells are near each other.
_STEPS8 = tuple(
    (dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)
)


def nearest_cell(cells: Collection[int], target: int, cols: int) -> int:
    """The cell of ``cells`` closest to ``target`` (straight line, grid units)."""
    tr, tc = divmod(target, cols)
    return min(
        cells,
        key=lambda c: ((c // cols - tr) ** 2 + (c % cols - tc) ** 2, c),
    )


def trunk_tree(
    cells: Collection[int], cols: int, anchor: int, cell_km: float
) -> tuple[dict[int, int], dict[int, float]]:
    """Shortest-km tree over ``cells`` (8-neighbours) from ``anchor``.

    Returns ``(parent, distance_km)`` for the cells reachable from the anchor through
    other cells of the set; cells of the set that are not reachable are left out.
    """
    members = set(cells)
    if anchor not in members:
        raise ValueError("the anchor must be one of the reference cells")
    dist = {anchor: 0.0}
    parent: dict[int, int] = {}
    queue = [(0.0, anchor)]
    while queue:
        d, cell = heapq.heappop(queue)
        if d > dist[cell]:
            continue
        row, col = divmod(cell, cols)
        for dr, dc in _STEPS8:
            if not 0 <= col + dc < cols:
                continue
            other = cell + dr * cols + dc
            if other not in members:
                continue
            step = cell_km * (math.sqrt(2.0) if dr and dc else 1.0)
            if d + step < dist.get(other, math.inf) - 1e-12:
                dist[other] = d + step
                parent[other] = cell
                heapq.heappush(queue, (d + step, other))
    return parent, dist


def trunk_paths(parent: Mapping[int, int], anchor: int) -> list[list[int]]:
    """One path leaf -> anchor per leaf of the tree; together they cover every step."""
    parents = set(parent.values())
    leaves = sorted(c for c in parent if c not in parents)
    paths = []
    for leaf in leaves:
        path = [leaf]
        while path[-1] != anchor:
            path.append(parent[path[-1]])
        paths.append(path)
    return paths


def trunk_marks(
    parent: Mapping[int, int], dist: Mapping[int, float], spacing_km: float
) -> set[int]:
    """Cells where the distance from the anchor crosses a multiple of ``spacing_km``."""
    if not spacing_km > 0:
        raise ValueError("the trunk node spacing must be positive")
    return {
        cell
        for cell, above in parent.items()
        if int(dist[cell] // spacing_km) > int(dist[above] // spacing_km)
    }


# --------------------------------------------------------------------------- #
# Queries
# --------------------------------------------------------------------------- #
def adjacency(
    graph: Graph, weight: str = "km_eq"
) -> dict[str, list[tuple[str, float]]]:
    out: dict[str, list[tuple[str, float]]] = {n: [] for n in graph.nodes}
    for edge in graph.edges:
        w = edge.km if weight == "km" else edge.km_eq
        if w is None:
            continue
        out[edge.u].append((edge.v, w))
        out[edge.v].append((edge.u, w))
    return out


def shortest_costs(
    graph: Graph, origin: str, weight: str = "km_eq"
) -> dict[str, float]:
    """Dijkstra over the compact graph (undirected edges)."""
    adj = adjacency(graph, weight)
    best = {origin: 0.0}
    queue = [(0.0, origin)]
    while queue:
        total, node = heapq.heappop(queue)
        if total > best.get(node, math.inf):
            continue
        for other, w in adj[node]:
            candidate = total + w
            if candidate < best.get(other, math.inf):
                best[other] = candidate
                heapq.heappush(queue, (candidate, other))
    return best


def isolated_nodes(graph: Graph) -> list[str]:
    touched = {e.u for e in graph.edges} | {e.v for e in graph.edges}
    return sorted(set(graph.nodes) - touched)


def coverage(graph: Graph, weight: str = "km_eq") -> dict:
    """Sources that reach a destination node of the graph."""
    sources = sorted(n for n, d in graph.nodes.items() if d["kind"] == "source")
    destinations = {n for n, d in graph.nodes.items() if d["kind"] == "destination"}
    reached = []
    for source in sources:
        costs = shortest_costs(graph, source, weight)
        if destinations & set(costs):
            reached.append(source)
    return {
        "sources_in_graph": len(sources),
        "sources_reaching_a_destination": len(reached),
        "unreached": sorted(set(sources) - set(reached)),
        "destinations": sorted(destinations),
    }


def reference_check(graph: Graph, weight: str = "km_eq") -> dict:
    """Graph shortest path against the cost recorded by the source of each route.

    For every (source, destination) pair with a recorded ``reference_cost`` the
    cheapest recorded value is the reference; the graph must reproduce it.
    """
    wanted: dict[tuple[str, str], float] = {}
    for route in graph.routes:
        if route.reference_cost is None:
            continue
        key = (route.source_id, route.destination_id)
        wanted[key] = min(wanted.get(key, math.inf), route.reference_cost)
    worst = 0.0
    rows = []
    cache: dict[str, dict[str, float]] = {}
    for (source, destination), reference in sorted(wanted.items()):
        costs = cache.setdefault(source, shortest_costs(graph, source, weight))
        found = costs.get(destination, math.inf)
        deviation = abs(found - reference) / reference if reference else 0.0
        worst = max(worst, deviation)
        rows.append((source, destination, reference, found, deviation))
    return {"pairs": len(rows), "max_relative_deviation": worst, "rows": rows}


# --------------------------------------------------------------------------- #
# Geometry
# --------------------------------------------------------------------------- #
def simplify_line(points: np.ndarray, tolerance: float) -> np.ndarray:
    """Douglas-Peucker on projected coordinates (same unit as ``tolerance``)."""
    n = len(points)
    if n <= 2 or tolerance <= 0:
        return points
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi <= lo + 1:
            continue
        a, b = points[lo], points[hi]
        seg = b - a
        norm = float(np.hypot(*seg))
        inner = points[lo + 1 : hi]
        if norm == 0:
            dist = np.hypot(*(inner - a).T)
        else:
            dist = (
                np.abs(seg[0] * (inner[:, 1] - a[1]) - seg[1] * (inner[:, 0] - a[0]))
                / norm
            )
        k = int(np.argmax(dist))
        if dist[k] > tolerance:
            mid = lo + 1 + k
            keep[mid] = True
            stack += [(lo, mid), (mid, hi)]
    return points[keep]


def road_distances(
    road: np.ndarray,
    cell_km: float,
    sources: Mapping[str, tuple[int, int]],
    destinations: Mapping[str, tuple[int, int]],
) -> dict:
    """Road-only distance on a raster of road cells, with declared off-road access.

    ``road`` is a boolean raster of cells that hold a mapped road segment. Cells
    are linked by 8-neighbour contact, which is a rasterisation of the mapped
    lines and not a verified road network. For each destination the road cells
    of the connected component that contains the road cell nearest to it are
    used; each source reaches its nearest cell of that component through an
    off-road access leg (straight line between cell centres), reported apart.
    """
    from scipy import ndimage
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree

    mask = np.asarray(road, bool)
    labels, _ = ndimage.label(mask, structure=np.ones((3, 3), int))
    rows, cols = np.nonzero(mask)
    if len(rows) == 0:
        raise ValueError("the road raster has no road cell")
    index = -np.ones(mask.shape, np.int64)
    index[rows, cols] = np.arange(len(rows))
    tree_all = cKDTree(np.c_[rows, cols])
    pairs_a, pairs_b, weights = [], [], []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        r2, c2 = rows + dr, cols + dc
        ok = (r2 >= 0) & (r2 < mask.shape[0]) & (c2 >= 0) & (c2 < mask.shape[1])
        ok[ok] &= mask[r2[ok], c2[ok]]
        pairs_a.append(index[rows[ok], cols[ok]])
        pairs_b.append(index[r2[ok], c2[ok]])
        weights.append(np.full(int(ok.sum()), cell_km * math.hypot(dr, dc)))
    a = np.concatenate(pairs_a)
    b = np.concatenate(pairs_b)
    w = np.concatenate(weights)
    n = len(rows)
    sparse = coo_matrix((np.r_[w, w], (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()

    out: dict = {"cells_road": int(n), "entries": [], "destinations": {}}
    for dest_id, (dr_, dc_) in destinations.items():
        _, nearest = tree_all.query([dr_, dc_])
        component = labels[rows[nearest], cols[nearest]]
        in_comp = np.flatnonzero(labels[rows, cols] == component)
        tree = cKDTree(np.c_[rows[in_comp], cols[in_comp]])
        d_gap, _ = tree.query([dr_, dc_])
        dist = dijkstra(sparse, directed=False, indices=int(nearest))
        out["destinations"][dest_id] = {
            "access_off_road_km": round(float(d_gap) * cell_km, ROUND_KM),
            "road_component_cells": int(len(in_comp)),
        }
        for source_id, (sr, sc) in sources.items():
            gap, k = tree.query([sr, sc])
            cell = int(in_comp[k])
            road_km = float(dist[cell])
            out["entries"].append(
                {
                    "source": source_id,
                    "destination": dest_id,
                    "road_km": round(road_km, ROUND_KM),
                    "access_off_road_km_source": round(float(gap) * cell_km, ROUND_KM),
                    "access_off_road_km_destination": round(
                        float(d_gap) * cell_km, ROUND_KM
                    ),
                    "total_km": round(
                        road_km + (float(gap) + float(d_gap)) * cell_km, ROUND_KM
                    ),
                }
            )
    return out
