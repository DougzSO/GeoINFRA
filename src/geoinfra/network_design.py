"""Shared collection network on the grid: many sources, one destination.

With a fixed activation cost per step and no capacities or flow costs, choosing
the cheapest set of steps that connects every source to the destination is the
minimum Steiner tree problem. ``shared_tree`` is a **heuristic** for it
(Takahashi and Matsuyama, 1980: repeatedly attach the source nearest to the
tree), followed by a minimum spanning tree of the chosen cells and removal of
branches that serve no source. For non-negative symmetric step costs the
heuristic costs at most ``2 (1 - 1/t)`` times the optimum (``t`` terminals); it
is not an exact solution.

The result is a topological and spatial-cost construction. It sizes nothing:
no flow, capacity, diameter or pressure is represented.
"""

from __future__ import annotations

import heapq
import math
from array import array
from collections.abc import Collection, Mapping

from geoinfra.exploratory import DIRECTIONS

Edge = tuple[int, int]


def _tables(weights: list, shape: tuple[int, int]) -> list:
    cols = shape[1]
    return [
        (dr * cols + dc, array("d", w.astype("float64").tobytes()))
        for (dr, dc), w in zip(DIRECTIONS, weights, strict=True)
    ]


def edge_cost(tables: list, edge: Edge) -> float:
    a, b = sorted(edge)
    for offset, table in tables:
        if b - a == offset and table[a] != math.inf:
            return table[a]
    raise ValueError(f"cells {a} and {b} are not connected")


def network_cost(weights: list, shape: tuple[int, int], edges: Collection[Edge]):
    """Activation cost of a set of steps, each counted once."""
    tables = _tables(weights, shape)
    return math.fsum(edge_cost(tables, e) for e in edges)


def shared_tree(
    weights: list,
    shape: tuple[int, int],
    root: int,
    terminals: Collection[int],
    path_weight: float = 0.0,
) -> tuple[set[Edge], set[int]]:
    """Tree edges and the terminals that cannot reach the root.

    ``path_weight`` (0 to 1) trades activated length against the length of each
    source's path (Prim-Dijkstra): joining the tree at a cell costs that share of
    the cell's distance to the root. 0 is the Steiner heuristic described above;
    1 gives the shortest-path tree. The spanning-tree step applies only at 0,
    because it would undo the path lengths.
    """
    if not 0 <= path_weight <= 1:
        raise ValueError("path_weight must be between 0 and 1")
    size = shape[0] * shape[1]
    tables = _tables(weights, shape)
    best = array("d", [math.inf]) * size
    depth = {root: 0.0}
    previous = array("i", [-1]) * size
    in_tree = bytearray(size)
    in_tree[root] = 1
    best[root] = 0.0
    queue = [(0.0, root)]
    pending = set(terminals) - {root}
    nodes = {root}
    edges: set[Edge] = set()
    inf = math.inf
    # Incremental multi-source search: cells added to the tree become new
    # sources at cost zero, so only the region they improve is searched again.
    while queue and pending:
        total, node = heapq.heappop(queue)
        if total > best[node]:
            continue
        if node in pending:
            branch = [node]
            while not in_tree[branch[-1]]:
                branch.append(previous[branch[-1]])
            for cell, parent in zip(branch[-2::-1], branch[:0:-1], strict=True):
                in_tree[cell] = 1
                nodes.add(cell)
                pending.discard(cell)
                edges.add((min(cell, parent), max(cell, parent)))
                depth[cell] = depth[parent] + edge_cost(tables, (cell, parent))
                best[cell] = path_weight * depth[cell]
                previous[cell] = -1
                heapq.heappush(queue, (best[cell], cell))
            continue
        for offset, table in tables:
            for other, step in ((node + offset, node), (node - offset, node - offset)):
                if not 0 <= other < size or step < 0:
                    continue
                weight = table[step]
                if weight == inf:
                    continue
                candidate = total + weight
                if candidate < best[other]:
                    best[other] = candidate
                    previous[other] = node
                    heapq.heappush(queue, (candidate, other))
    keep = (set(terminals) - pending) | {root}
    if not path_weight:
        edges = spanning_tree(tables, nodes)
    return prune(edges, keep), pending


def spanning_tree(tables: list, nodes: set[int]) -> set[Edge]:
    """Minimum spanning tree of the steps between the given (connected) cells."""
    steps = sorted(
        (table[a], a, a + offset)
        for offset, table in tables
        for a in nodes
        if a + offset in nodes and table[a] != math.inf
    )
    parent = {n: n for n in nodes}

    def find(n: int) -> int:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    out = set()
    for _, a, b in steps:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            out.add((a, b))
    return out


def adjacency(edges: Collection[Edge]) -> dict[int, set[int]]:
    out: dict[int, set[int]] = {}
    for a, b in edges:
        out.setdefault(a, set()).add(b)
        out.setdefault(b, set()).add(a)
    return out


def prune(edges: set[Edge], keep: set[int]) -> set[Edge]:
    """Remove branches that end in a cell with no source and no destination."""
    near = adjacency(edges)
    leaves = [n for n, v in near.items() if len(v) == 1 and n not in keep]
    while leaves:
        leaf = leaves.pop()
        if not near[leaf]:
            continue
        other = near[leaf].pop()
        near[other].discard(leaf)
        if len(near[other]) == 1 and other not in keep:
            leaves.append(other)
    return {(a, b) for a, b in edges if b in near[a]}


def rooted(edges: Collection[Edge], root: int) -> dict[int, int]:
    """Parent of every cell of a tree, in breadth-first order from the root."""
    near = adjacency(edges)
    parent = {root: -1}
    queue = [root]
    for node in queue:
        for other in near.get(node, ()):
            if other not in parent:
                parent[other] = node
                queue.append(other)
    if len(parent) - 1 != len(set(edges)):
        raise ValueError("edges are not a tree containing the root")
    return parent


def sources_served(parent: Mapping[int, int], units: Mapping[int, int]) -> dict:
    """Number of source units using the step from each cell towards the root."""
    served = {n: units.get(n, 0) for n in parent}
    for node in reversed(list(parent)):
        if parent[node] >= 0:
            served[parent[node]] += served[node]
    return {n: served[n] for n in parent if parent[n] >= 0}


def junctions_and_segments(
    parent: Mapping[int, int], units: Mapping[int, int]
) -> tuple[int, list[tuple[int, int]]]:
    """Junction count and (child, parent) end points of every segment.

    A segment runs between cells that are a junction, a leaf, a source or the
    destination; a junction is a cell where three or more steps meet.
    """
    degree = {n: int(p >= 0) for n, p in parent.items()}
    for p in parent.values():
        if p >= 0:
            degree[p] += 1
    key = {n for n, d in degree.items() if d != 2 or units.get(n, 0) or parent[n] < 0}
    segments = []
    for node in key:
        if parent[node] >= 0:
            end = parent[node]
            while end not in key:
                end = parent[end]
            segments.append((node, end))
    return sum(d >= 3 for d in degree.values()), segments
