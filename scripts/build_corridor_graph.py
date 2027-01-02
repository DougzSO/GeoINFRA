"""Compact corridor graph (and road matrix) for any pilot, read from pilot.yaml.

Usage:
    python scripts/build_corridor_graph.py --pilot sp --preset W1-ibge
    python scripts/build_corridor_graph.py --pilot sp --preset all
    python scripts/build_corridor_graph.py --pilot es --preset corridors-8E

The script holds no pilot constants. Everything it needs is declared in
``data/pilots/<id>/pilot.yaml``: the grid, the route files of each preset
(``routes.kind`` is ``cells`` or ``geometry``), an optional surface adapter and
an optional road raster. Outputs go to ``site/static/data/modelar/<pilot>/``:

* ``graph_<preset>.json``      nodes, edges, routes (km and km-equivalent apart)
* ``graph_<preset>.geojson``   edge geometry simplified to a declared tolerance
* ``road_matrix_<preset>.json`` road-only km source x destination, or disabled
* ``manifest_<preset>.json``   SHA-256 of inputs and outputs, coverage, checks

Screening aid only: no route approval, feasibility, CAPEX or OPEX.
"""

# ruff: noqa: E501  (long literal messages in manifests)

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import yaml
from pyproj import Transformer

from geoinfra import corridor_graph as cg
from geoinfra.exploratory import path_to, shortest_tree
from geoinfra.paths import logical_name

ROOT = Path(__file__).resolve().parents[1]
OUT_CRS = "EPSG:4674"
SCHEMA_VERSION = "corridor-graph/1"
STATUS = "exploratory screening graph; not a route, feasibility or engineering result"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rel(path: Path) -> str:
    try:
        return logical_name(path.resolve())
    except ValueError:
        return path.as_posix()


def load_pilot(pilot_id: str) -> dict:
    return yaml.safe_load(
        (ROOT / f"data/pilots/{pilot_id}/pilot.yaml").read_text("utf-8")
    )


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def number(value: str | None) -> float | None:
    try:
        return None if value in (None, "") else float(value)
    except ValueError:
        return None


def read_supply(pilot: dict, preset: dict) -> dict[str, dict]:
    spec = (preset.get("routes") or {}).get("supply_table") or {
        "file": pilot["sources"]["table"],
        "id_column": pilot["sources"].get("id_column", "id"),
        "columns": pilot["sources"]["supply_columns"],
    }
    out = {}
    for row in read_csv(ROOT / spec["file"]):
        out[row[spec["id_column"]]] = {
            name: number(row.get(column)) for name, column in spec["columns"].items()
        }
    return out


def load_adapter(pilot: dict, preset: dict):
    cfg = (pilot["grid"].get("surface") or {}).get("adapter")
    if not cfg:
        return None
    path = ROOT / cfg
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.open_surface(pilot, preset, ROOT)


# --------------------------------------------------------------------------- #
# Route readers (selected by routes.kind)
# --------------------------------------------------------------------------- #
class CellGrid:
    def __init__(self, pilot: dict) -> None:
        grid = json.loads((ROOT / pilot["grid"]["manifest"]).read_text("utf-8"))["grid"]
        self.x0, self.y0, self.cell = grid["x0"], grid["y0"], grid["cell"]
        self.cols, self.rows = grid["cols"], grid["rows"]
        self.crs = grid["crs"]
        self.to_out = Transformer.from_crs(self.crs, OUT_CRS, always_xy=True)

    def xy(self, cell: int) -> tuple[float, float]:
        row, col = divmod(int(cell), self.cols)
        return self.x0 + (col + 0.5) * self.cell, self.y0 - (row + 0.5) * self.cell

    def lonlat(self, x: float, y: float) -> tuple[float, float]:
        return self.to_out.transform(x, y)


def read_cell_routes(pilot: dict, preset: dict):
    spec = preset["routes"]
    grid = CellGrid(pilot)
    surface = load_adapter(pilot, preset)
    if surface is None:
        raise SystemExit("routes.kind 'cells' needs grid.surface.adapter in pilot.yaml")
    base = ROOT / preset["outputs_path"]
    catalogue = {r["route_id"]: r for r in read_csv(base / spec["catalogue"])}
    key_fields = spec.get("key_fields") or ["scenario", "source", "alternative"]
    several = "destination" in key_fields  # the key names the destination of each route
    nodes = pilot["modes"]["pipeline"]["nodes"]
    if not several and len(nodes) != 1:
        raise SystemExit(
            "cell routes need exactly one pipeline destination in modes.pipeline"
        )
    destination = None if several else nodes[0]
    routes = []
    with np.load(base / spec["file"]) as stored:
        for key in stored.files:
            parts = key.split(spec.get("separator", "__"))
            named = dict(zip(key_fields, parts, strict=True))
            source, alt = named["source"], named["alternative"]
            target = named.get("destination", destination)
            cells = stored[key].astype(np.int64)
            km, cost, attrs = surface.route_steps(cells)
            row = catalogue.get("|".join(parts))
            routes.append(
                cg.Route(
                    route_id=f"{source}|{target}|{alt}"
                    if several
                    else f"{source}|{alt}",
                    source_id=source,
                    destination_id=target,
                    alternative=alt,
                    vertices=[int(c) for c in cells],
                    step_km=km,
                    step_cost=cost,
                    step_attrs=attrs,
                    reference_cost=number(row["cost_km_eq"]) if row else None,
                )
            )
    ends: dict[str, set[int]] = {}
    for r in routes:
        ends.setdefault(r.destination_id, set()).add(r.vertices[-1])
    return (
        grid,
        routes,
        surface,
        {
            "inputs": [base / spec["file"], base / spec["catalogue"]],
            "xy": grid.xy,
            "projected_crs": grid.crs,
            "cell_coords": {
                r.vertices[0]: divmod(r.vertices[0], grid.cols) for r in routes
            },
            # a destination whose routes end in several cells has no single road cell
            "destination_cell": {
                d: divmod(next(iter(v)), grid.cols)
                for d, v in ends.items()
                if len(v) == 1
            },
            "destinations_with_several_end_cells": sorted(
                d for d, v in ends.items() if len(v) > 1
            ),
            "source_cell": {
                r.source_id: divmod(r.vertices[0], grid.cols) for r in routes
            },
        },
    )


def read_geometry_routes(pilot: dict, preset: dict):
    spec = preset["routes"]
    path = ROOT / spec["file"]
    source_crs = spec["coordinate_crs"]
    projected = pilot["grid"]["crs"]
    to_proj = Transformer.from_crs(source_crs, projected, always_xy=True)
    to_out = Transformer.from_crs(source_crs, OUT_CRS, always_xy=True)
    document = json.loads(path.read_text("utf-8"))
    routes = []
    cache: dict[tuple, tuple[float, float]] = {}
    for feature in document["features"]:
        props = feature["properties"]
        coords = [tuple(c) for c in feature["geometry"]["coordinates"]]
        for c in coords:
            if c not in cache:
                cache[c] = to_proj.transform(*c)
        xy = np.array([cache[c] for c in coords])
        km = np.hypot(*np.diff(xy, axis=0).T) / 1000.0
        routes.append(
            cg.Route(
                route_id=str(props[spec["id_property"]]),
                source_id=str(props[spec["source_property"]]),
                destination_id=str(props[spec["destination_property"]]),
                alternative=str(props.get(spec.get("alternative_property", ""), "")),
                vertices=coords,
                step_km=km,
                reference_cost=number(
                    str(props.get(spec.get("reference_cost_property", ""), ""))
                ),
            )
        )

    class Geo:
        crs = projected

        @staticmethod
        def lonlat(x: float, y: float) -> tuple[float, float]:
            lon, lat = Transformer.from_crs(
                projected, OUT_CRS, always_xy=True
            ).transform(x, y)
            return lon, lat

    del to_out
    return (
        Geo,
        routes,
        None,
        {
            "inputs": [path],
            "xy": lambda v: cache[v],
            "projected_crs": projected,
            "source_cell": {},
            "destination_cell": {},
        },
    )


# --------------------------------------------------------------------------- #
# Build
# --------------------------------------------------------------------------- #
def reference_paths(pilot: dict, surface, ctx, routes, reference, spacing_km=None):
    """Trunk, link and branch paths of the reference network (ADR-0034), or None.

    Only for pilots that declare reference pipelines AND whose surface adapter returns
    their cells. Everything is computed on the surface of the preset: the trunk is a
    path through the reference cells, each branch is the least-cost path from a source to
    the nearest trunk cell (multi-target search), and the link runs from the trunk cell
    nearest to the destination to the destination, as a computed corridor.
    """
    declared = {
        p["id"]
        for p in ((pilot.get("reference_infrastructure") or {}).get("pipelines") or [])
    }
    refs = {k: v for k, v in (reference or {}).items() if k in declared and v}
    if surface is None or not refs:
        return None
    config = (pilot["reference_infrastructure"].get("network")) or {}
    spacing = float(
        spacing_km or config.get("node_spacing_km") or cg.DEFAULT_NODE_SPACING_KM
    )
    cols = surface.cols
    shape = surface.model.shape
    chosen = next(
        (r for r in routes if r.destination_id == config.get("destination")), routes[0]
    )
    destination_cell = int(chosen.vertices[-1])
    extra: list[cg.Route] = []
    marks: set[int] = set()
    anchors: dict[str, int] = {}
    cells_of: dict[str, set[int]] = {}
    unreached_cells: dict[str, int] = {}
    destination_id = chosen.destination_id
    link_cells: set[int] = set()

    def make(role, route_id, source_id, target_id, alternative, path):
        km, cost, attrs = surface.route_steps(np.array(path, np.int64))
        return cg.Route(
            route_id, source_id, target_id, alternative, [int(c) for c in path],
            km, cost, attrs, role=role,
        )  # fmt: skip

    for ref_id, cells in sorted(refs.items()):
        anchor = cg.nearest_cell(cells, destination_cell, cols)
        parent, dist = cg.trunk_tree(cells, cols, anchor, surface.cell_km)
        anchors[ref_id] = anchor
        cells_of[ref_id] = set(dist)
        unreached_cells[ref_id] = len(cells) - len(dist)
        marks |= cg.trunk_marks(parent, dist, spacing)
        for path in cg.trunk_paths(parent, anchor):
            extra.append(
                make(
                    "trunk", f"{ref_id}|TRUNK|{path[0]}", ref_id, ref_id, "TRUNK", path
                )
            )
        if anchor != destination_cell:
            # one corridor per right of way, none through another's cells: two
            # pipelines into the destination are two lines, not one shared last edge
            best_link, previous_link = shortest_tree(
                surface.weights, shape, {anchor: 0.0},
                fixed=link_cells - {anchor, destination_cell}, goals=[destination_cell],
            )  # fmt: skip
            link = (
                np.array(path_to(previous_link, destination_cell)[::-1], np.int64)
                if np.isfinite(best_link[destination_cell])
                else None
            )
            if link is not None:
                link_cells |= set(link.tolist())
            if link is None:
                raise SystemExit(
                    f"{ref_id}: no corridor from the right of way to {destination_id}"
                )
            extra.append(make("link", f"{ref_id}|LINK", ref_id, destination_id, "LINK", link.tolist()))  # fmt: skip
    seeds = {c: 0.0 for cells in cells_of.values() for c in cells}
    source_cells = {
        s: int(r) * cols + int(c) for s, (r, c) in ctx["source_cell"].items()
    }
    best, previous = shortest_tree(
        surface.weights, shape, seeds, goals=set(source_cells.values())
    )
    unreached_sources = []
    arrival: dict[str, tuple[str | None, int]] = {}
    for source, cell in sorted(source_cells.items()):
        if not np.isfinite(best[cell]):
            unreached_sources.append(source)
            continue
        path = path_to(previous, cell)
        end = path[-1]
        holder = next((r for r, c in sorted(cells_of.items()) if end in c), None)
        arrival[source] = (holder, len(path))
        if len(path) > 1:
            extra.append(
                make("ramal", f"{source}|RAMAL", source, "TRUNK", "RAMAL", path)
            )
    return {
        "extra": extra, "marks": marks, "spacing": spacing, "anchors": anchors,
        "unreached_cells": unreached_cells, "unreached_sources": unreached_sources,
        "arrival": arrival, "source_cells": source_cells,
    }  # fmt: skip


def reference_network_doc(graph, plan, r3):
    """JSON block: trunks, links and branches in terms of node and edge ids."""
    name_of = {v: n for n, v in graph.vertex_of.items()}
    by_route = dict(
        zip((r.route_id for r in graph.extra), graph.extra_edges, strict=True)
    )
    trunks = []
    for ref_id, anchor in plan["anchors"].items():
        along = [e for e in graph.edges if ref_id in e.reference]
        trunks.append(
            {
                "reference": ref_id,
                "anchor": name_of[anchor],
                "km": r3(sum(e.km for e in along)),
                "edges": [e.edge_id for e in along],
                "unreached_cells": plan["unreached_cells"][ref_id],
            }
        )
    links = [
        {
            "reference": r.source_id,
            "from": name_of[r.vertices[0]],
            "to": name_of[r.vertices[-1]],
            "km": r3(r.step_km.sum()),
            "km_eq": r3(r.step_cost.sum()) if r.step_cost is not None else None,
            "edges": by_route[r.route_id],
        }
        for r in graph.extra
        if r.role == "link"
    ]
    ramais = {r.source_id: r for r in graph.extra if r.role == "ramal"}
    branches = []
    for source, (holder, _size) in sorted(plan["arrival"].items()):
        route = ramais.get(source)
        branches.append(
            {
                "source": source,
                "entry": name_of[route.vertices[-1]] if route else source,
                "reference": holder,
                "km": r3(route.step_km.sum()) if route else 0.0,
                "km_eq": r3(route.step_cost.sum())
                if route is not None and route.step_cost is not None
                else (0.0 if route is None else None),
                "edges": by_route[route.route_id] if route else [],
            }
        )
    return {
        "node_spacing_km": plan["spacing"],
        "trunks": trunks,
        "links": links,
        "branches": branches,
        "unreached_sources": plan["unreached_sources"],
    }


def r3(value: float | None) -> float | None:
    return None if value is None else round(float(value), 3)


def build(pilot_id: str, preset_name: str, out_root: Path) -> dict:
    pilot = load_pilot(pilot_id)
    preset = next(p for p in pilot["spatial_presets"] if p["name"] == preset_name)
    if preset.get("portal_graph") is False:
        raise SystemExit(
            f"{preset_name}: skipped by pilot.yaml ({preset.get('portal_graph_reason')})"
        )
    if not preset.get("routes"):
        raise SystemExit(
            f"{preset_name}: the preset declares no 'routes' in pilot.yaml"
        )
    kind = preset["routes"]["kind"]
    reader = {"cells": read_cell_routes, "geometry": read_geometry_routes}[kind]
    grid, routes, surface, ctx = reader(pilot, preset)

    supply = read_supply(pilot, preset)
    reference = surface.reference_vertices() if surface else None
    plan = (
        reference_paths(pilot, surface, ctx, routes, reference)
        if kind == "cells"
        else None
    )
    graph = cg.build_graph(
        routes,
        reference,
        supply,
        extra=plan["extra"] if plan else (),
        marks=plan["marks"] if plan else (),
    )
    has_cost = all(r.step_cost is not None for r in routes)
    weight = "km_eq" if has_cost else "km"

    to_proj = ctx["xy"]
    transformer = Transformer.from_crs(ctx["projected_crs"], OUT_CRS, always_xy=True)

    def lonlat(vertex) -> tuple[float, float]:
        lon, lat = transformer.transform(*to_proj(vertex))
        return round(lon, 5), round(lat, 5)

    nodes_out = []
    for node_id in sorted(graph.nodes):
        node = dict(graph.nodes[node_id])
        lon, lat = lonlat(graph.vertex_of[node_id])
        node.update(lon=lon, lat=lat)
        if not node["reference"]:
            node.pop("reference")
        nodes_out.append(node)

    edges_out, features = [], []
    for edge in graph.edges:
        crossings = {
            k[10:]: int(round(v))
            for k, v in edge.attrs.items()
            if k.startswith("crossings_")
        }
        exposed = {
            k[11:]: r3(v) for k, v in edge.attrs.items() if k.startswith("exposed_km_")
        }
        entry = {
            "id": edge.edge_id,
            "u": edge.u,
            "v": edge.v,
            "km": r3(edge.km),
            "km_eq": r3(edge.km_eq),
            "routes": edge.routes,
        }
        if edge.reference:
            entry["reference"] = edge.reference  # chain along OSBRA/GASBOL (ADR-0024)
        if crossings:
            entry["crossings"] = crossings
        if exposed:
            entry["exposed_km"] = exposed
        edges_out.append(entry)
        xy = np.array([to_proj(v) for v in edge.vertices], float)
        line = cg.simplify_line(xy, cg.SIMPLIFY_TOLERANCE_M)
        coords = [[round(c, 5) for c in transformer.transform(x, y)] for x, y in line]
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": edge.edge_id,
                    "u": edge.u,
                    "v": edge.v,
                    "km": r3(edge.km),
                    "km_eq": r3(edge.km_eq),
                },
                "geometry": {"type": "LineString", "coordinates": coords},
            }
        )

    routes_out = []
    for route, sequence in zip(graph.routes, graph.route_edges, strict=True):
        routes_out.append(
            {
                "id": route.route_id,
                "source": route.source_id,
                "destination": route.destination_id,
                "alternative": route.alternative,
                "km": r3(route.step_km.sum()),
                "km_eq": r3(route.step_cost.sum())
                if route.step_cost is not None
                else None,
                "edges": sequence,
            }
        )

    cover = cg.coverage(graph, weight)
    check = cg.reference_check(graph, weight)
    expected = preset.get("sources_count")
    unit_km = (
        "km (physical length on the grid, 8-neighbour steps)"
        if kind == "cells"
        else "km (projected length in the grid CRS)"
    )
    graph_doc = {
        "schema": SCHEMA_VERSION,
        "pilot": pilot_id,
        "preset": preset_name,
        "status": STATUS,
        "pilot_status": pilot["status"],
        "crs": OUT_CRS,
        "units": {
            "km": unit_km,
            "km_eq": "km-equivalent of the source cost function; not a monetary or physical length"
            if has_cost
            else None,
            "supply": pilot["sources"].get("unit"),
        },
        "cost_weight_used_for_checks": weight,
        "nodes": nodes_out,
        "edges": edges_out,
        "routes": routes_out,
        **(
            {"reference_network": reference_network_doc(graph, plan, r3)}
            if plan
            else {}
        ),
        "notes": [
            "Nodes are route endpoints, junctions shared by computed routes, and entries to reference infrastructure.",
            "An edge with a reference field runs along that right of way (every step on it); this is not proof that the right of way is available or reusable.",
            "Connectivity comes only from routes already computed, never from proximity.",
            "reference_network: the trunk is a path through the cells of the declared right of way, each branch is a least-cost path on the preset surface from a source to the trunk, and the link is a computed corridor from the trunk to the destination (ADR-0034).",
            "Exposures are screening values from portal layers; not recomputed where an edge lists none.",
        ],
    }
    out = out_root / pilot_id
    out.mkdir(parents=True, exist_ok=True)
    graph_path = out / f"graph_{preset_name}.json"
    geo_path = out / f"graph_{preset_name}.geojson"
    graph_path.write_text(
        json.dumps(graph_doc, separators=(",", ":"), ensure_ascii=False), "utf-8"
    )
    geo_doc = {
        "type": "FeatureCollection",
        "name": f"{pilot_id}-{preset_name}-edges",
        "properties": {
            "crs": OUT_CRS,
            "simplification": f"Douglas-Peucker, tolerance {cg.SIMPLIFY_TOLERANCE_M:g} m in the grid CRS",
            "status": STATUS,
        },
        "features": features,
    }
    geo_path.write_text(json.dumps(geo_doc, separators=(",", ":")), "utf-8")

    road_doc = road_matrix(pilot, preset_name, routes, ctx, grid)
    road_path = out / f"road_matrix_{preset_name}.json"
    road_path.write_text(json.dumps(road_doc, indent=1, ensure_ascii=False), "utf-8")

    manifest = {
        "schema": SCHEMA_VERSION,
        "generated": date.today().isoformat(),
        "pilot": pilot_id,
        "preset": preset_name,
        "route_kind": kind,
        "status": STATUS,
        "inputs_sha256": {rel(p): sha256(p) for p in ctx["inputs"]},
        "pilot_yaml_sha256": sha256(ROOT / f"data/pilots/{pilot_id}/pilot.yaml"),
        "code_sha256": {
            "scripts/build_corridor_graph.py": sha256(Path(__file__)),
            "src/geoinfra/corridor_graph.py": sha256(
                ROOT / "src/geoinfra/corridor_graph.py"
            ),
        },
        "outputs_sha256": {
            p.name: sha256(p) for p in (graph_path, geo_path, road_path)
        },
        "output_bytes": {
            p.name: p.stat().st_size for p in (graph_path, geo_path, road_path)
        },
        "counts": {
            "nodes": len(nodes_out),
            "edges": len(edges_out),
            "routes": len(routes_out),
            "nodes_by_kind": {
                k: sum(n["kind"] == k for n in nodes_out)
                for k in sorted({n["kind"] for n in nodes_out})
            },
        },
        "coverage": {
            **cover,
            "expected_sources": expected,
            "supply_table_ids": len(supply),
        },
        "reference_check": {
            "weight": weight,
            "pairs": check["pairs"],
            "max_relative_deviation": round(check["max_relative_deviation"], 6),
            "tolerance": 0.01,
        },
        "simplification_tolerance_m": cg.SIMPLIFY_TOLERANCE_M,
        "exposure_policy": surface.policy()
        if surface
        else "none: no portal raster layers for this pilot; edges carry no exposures",
        "road_matrix": {
            "enabled": road_doc["enabled"],
            "reason": road_doc.get("reason"),
        },
        "isolated_nodes": cg.isolated_nodes(graph),
    }
    (out / f"manifest_{preset_name}.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False), "utf-8"
    )
    return manifest


def road_matrix(pilot: dict, preset_name: str, routes, ctx, grid) -> dict:
    spec = pilot["grid"].get("road_raster")
    base = {"schema": SCHEMA_VERSION, "pilot": pilot["pilot_id"], "preset": preset_name}
    if not spec or not ctx["source_cell"]:
        return base | {
            "enabled": False,
            "reason": "no road raster declared for this pilot (or routes without grid cells); truck mode disabled, nothing estimated",
            "entries": [],
        }
    with np.load(ROOT / spec["file"]) as stored:
        road = stored[spec["array"]] == 1
    result = cg.road_distances(
        road, grid.cell / 1000, ctx["source_cell"], ctx["destination_cell"]
    )
    return base | {
        "enabled": True,
        "unit": "km",
        "basis": "Dijkstra on 8-neighbour contact of cells that hold a mapped road segment "
        f"({spec['file']}:{spec['array']}); a rasterisation of mapped lines, not a verified road network",
        "off_road_access": "straight line between cell centres from the source to the nearest road cell of the "
        "destination's road component; counted in 'access_off_road_km_*' and in 'total_km'",
        "contract_note": f"modes.road.enabled is {pilot['modes']['road']['enabled']} in pilot.yaml; this matrix does not enable the mode",
        "hubs": [h["node_id"] for h in pilot.get("candidate_hubs", [])],
        "road_cells": result["cells_road"],
        "destinations_without_single_cell": ctx.get(
            "destinations_with_several_end_cells", []
        ),
        "destinations": result["destinations"],
        "entries": result["entries"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", required=True)
    parser.add_argument("--preset", required=True, help="preset name or 'all'")
    parser.add_argument("--out-root", default=str(ROOT / "site/static/data/modelar"))
    args = parser.parse_args()
    pilot = load_pilot(args.pilot)
    if args.preset == "all":
        names = [
            p["name"]
            for p in pilot["spatial_presets"]
            if p.get("routes") and p.get("portal_graph") is not False
        ]
    else:
        names = [args.preset]
    for name in names:
        manifest = build(args.pilot, name, Path(args.out_root))
        cover = manifest["coverage"]
        print(
            f"{args.pilot}/{name}: {manifest['counts']['nodes']} nodes, {manifest['counts']['edges']} edges, "
            f"sources {cover['sources_reaching_a_destination']}/{cover['sources_in_graph']} "
            f"(expected {cover['expected_sources']}), ref dev {manifest['reference_check']['max_relative_deviation']:.4%}, "
            f"graph {manifest['output_bytes'][f'graph_{name}.json'] / 1e6:.2f} MB",
            flush=True,
        )


if __name__ == "__main__":
    main()
