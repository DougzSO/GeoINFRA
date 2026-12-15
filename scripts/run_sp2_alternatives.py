"""SP-2 stage 2: exploratory alternative corridors from supply nodes to REPLAN.

Pilot configuration and export only; the generic engine is
``geoinfra.alternatives``. Each scenario is one graph: one parameter snapshot
(taken from the SP-1b manifest that produced ``shared_ibge_P``), one drainage
source, the SP-1b cost function and the same 500 m eligibility mask. The four
SP-1b trees are only read, as references for comparison; they are never merged
or used as the search graph (a tree has one path per pair of nodes).

Results are *geometric exploratory alternatives*, not routes: no ranking, no
preferred route, no feasibility, capacity or monetary value. ``mode`` is
``pipeline``. Outputs stay local (``data/supply/sp2/alternatives/<run_id>/``);
nothing here is committed or published.

Usage: python scripts/run_sp2_alternatives.py [--sources 5] [--k 4] [--dry-run]
"""

from __future__ import annotations

import argparse
import base64
import csv
import ctypes
import gc
import hashlib
import json
import math
import sys
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np
from build_sp1a_grid import ROOT
from map_sp1a import png
from run_sp1b_experiments import LOCAL, NETWORK, Model

from geoinfra.alternatives import (
    METHODS,
    MODE,
    STATUS,
    Settings,
    array_digest,
    digest,
    edge_overlap,
    edge_set,
    generate_alternatives,
    graph_identity,
    network_overlap,
    pairwise_overlap,
    path_cost,
    route_metrics,
)
from geoinfra.exploratory import event_masks, path_to, shortest_tree
from geoinfra.network_design import rooted

CELL_KM = 0.5
SP2 = ROOT / "data/supply/sp2"
SP1B = NETWORK / "sp1b"
OUT_ROOT = SP2 / "alternatives"
COST_FUNCTION = (
    "geoinfra.exploratory.step_weights v1: d*(1+mean(P_i,P_j)) + sum(k_x*e_x), "
    "km-equivalent; P = sum(w_f * factor_f); no co-location term"
)
# name -> (parameter set of the SP-1b manifest, drainage source, kind of variation)
SCENARIOS = {
    "S0_P_ibge": ("P", "ibge", "base"),
    "S1_W1_ibge": ("W1", "ibge", "parameter"),
    "S2_W2_ibge": ("W2", "ibge", "parameter"),
    "S3_W3_ibge": ("W3", "ibge", "parameter"),
    "S4_P_ana": ("P", "ana", "drainage_source"),
    "S5_P_cpla": ("P", "cpla", "drainage_source"),
}
# trees of SP-1b used only as references: (file, key) per scenario
OWN_TREES = {
    "S0_P_ibge": ("shared_networks", "shared_ibge_P", "union_ibge_P"),
    "S1_W1_ibge": ("shared_networks", "shared_ibge_W1", "union_ibge_W1"),
    "S4_P_ana": ("shared_networks", "shared_ana_P", "union_ana_P"),
    "S5_P_cpla": ("networks_three", "shared_cpla", "union_cpla"),
}
BASE_TREE = ("shared_networks", "shared_ibge_P")
DUPLICATE_SHARE = 0.9  # near-share, both ways, above which two paths are one corridor
STRICT = ("park_reserve_station", "rppn", "monument_refuge")
COLOURS = ["#0b3c8c", "#d55e00", "#00796b", "#a0267a", "#6d4c00", "#444444"]


# --------------------------------------------------------------------------- #
# Machine resources (Windows)
# --------------------------------------------------------------------------- #
class _Memory(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.DWORD),
        ("load", wintypes.DWORD),
        ("total", ctypes.c_uint64),
        ("free", ctypes.c_uint64),
        ("page_total", ctypes.c_uint64),
        ("page_free", ctypes.c_uint64),
        ("virtual_total", ctypes.c_uint64),
        ("virtual_free", ctypes.c_uint64),
        ("extended", ctypes.c_uint64),
    ]


class _Process(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("faults", wintypes.DWORD),
        ("peak", ctypes.c_size_t),
        ("working", ctypes.c_size_t),
        ("pool_peak", ctypes.c_size_t),
        ("pool", ctypes.c_size_t),
        ("nonpaged_peak", ctypes.c_size_t),
        ("nonpaged", ctypes.c_size_t),
        ("pagefile", ctypes.c_size_t),
        ("pagefile_peak", ctypes.c_size_t),
    ]


def free_ram_gb() -> float:
    info = _Memory()
    info.length = ctypes.sizeof(_Memory)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info))
    return info.free / 2**30


def peak_ram_gb() -> float:
    info = _Process()
    info.cb = ctypes.sizeof(_Process)
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(handle), ctypes.byref(info), info.cb
    )
    return info.peak / 2**30


# --------------------------------------------------------------------------- #
# Inputs
# --------------------------------------------------------------------------- #
def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_nodes() -> tuple[list[dict], dict]:
    with (SP2 / "network/nodes.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    supply = [r for r in rows if r["kind"] == "supply"]
    destination = next(r for r in rows if r["kind"] == "destination")
    return supply, destination


def snapshots(manifest: dict) -> dict:
    """Parameter sets of the SP-1b manifest, with the SP-2.3 snapshot id if any."""
    recorded = json.loads((SP2 / "network/parameter_snapshots.json").read_text("utf-8"))
    out = {}
    for name, params in manifest["scenarios"].items():
        known = recorded["snapshots"].get(name)
        if known:
            if known["parameters"] != params:
                raise SystemExit(f"snapshot {name} differs from the SP-1b manifest")
            out[name] = (known["snapshot_id"], params, "recorded_sp2_3")
        else:  # local id, the central register is not touched
            out[name] = (f"ps-local-{digest(params)[:12]}", params, "local_new")
    return out


def pick_sources(reference: dict, count: int) -> list[str]:
    """Deterministic sample: nodes at evenly spaced ranks of reference cost."""
    order = sorted(reference, key=lambda n: (reference[n][0], n))
    if count >= len(order):
        return order
    ranks = np.linspace(0, len(order) - 1, count).round().astype(int)
    return [order[i] for i in ranks]


# --------------------------------------------------------------------------- #
# Maps (numpy PNG inside SVG, as in map_sp1a; no basemap, no tiles)
# --------------------------------------------------------------------------- #
def draw_map(
    path: Path, title: str, note: str, model: Model, window, paths: list, marks: list
) -> None:
    r0, r1, c0, c1 = window
    h, w = r1 - r0, c1 - c0
    scale = max(1, min(5, 1100 // max(h, w)))
    image = np.full((h, w, 3), 255, np.uint8)
    land = model.domain[r0:r1, c0:c1]
    image[land] = (240, 240, 236)
    layers = [
        ("native forest cover > 0", (221, 238, 214), ("native_forest",)),
        ("quilombola territory > 0", (214, 200, 236), ("quilombola",)),
        ("indigenous land > 0", (250, 232, 160), ("indigenous_any_source",)),
        (
            "strict-protection conservation unit > 0",
            (243, 184, 184),
            STRICT,
        ),
    ]
    for _, colour, names in layers:
        cover = np.zeros(land.shape, bool)
        for name in names:
            cover |= model.exposure[name][r0:r1, c0:c1] > 0
        image[cover & land] = colour
    big = np.repeat(np.repeat(image, scale, axis=0), scale, axis=1)
    lines = []
    for _, colour, dash, cells in paths:
        rows, cols = np.divmod(np.asarray(cells), model.shape[1])
        points = " ".join(
            f"{(c - c0 + 0.5) * scale:.1f},{(r - r0 + 0.5) * scale:.1f}"
            for r, c in zip(rows.tolist(), cols.tolist(), strict=True)
        )
        lines.append(
            f'<polyline points="{points}" fill="none" stroke="{colour}" '
            f'stroke-width="2.2" stroke-dasharray="{dash}" stroke-linejoin="round"/>'
        )
    pins = ""
    for label, cell in marks:
        r, c = divmod(cell, model.shape[1])
        x, y = (c - c0 + 0.5) * scale, (r - r0 + 0.5) * scale
        pins += (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="white" stroke="black" '
            f'stroke-width="2"/><text x="{x + 8:.1f}" y="{y + 4:.1f}">{label}</text>'
        )
    width, height = w * scale, h * scale
    legend_items = [(p[0], p[1], p[2]) for p in paths]
    legend = "".join(
        f'<line x1="12" y1="{height + 58 + 17 * i}" x2="40" '
        f'y2="{height + 58 + 17 * i}" '
        f'stroke="{colour}" stroke-width="2.2" stroke-dasharray="{dash}"/>'
        f'<text x="48" y="{height + 62 + 17 * i}">{label}</text>'
        for i, (label, colour, dash) in enumerate(legend_items)
    )
    base_y = height + 62 + 17 * len(legend_items)
    legend += "".join(
        f'<rect x="12" y="{base_y + 17 * i - 8}" width="28" height="12" '
        f'fill="rgb{colour}" stroke="#999"/><text x="48" y="{base_y + 17 * i + 2}">'
        f"{label}</text>"
        for i, (label, colour, _) in enumerate(layers)
    )
    total = base_y + 17 * len(layers) + 30
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{max(width, 720)}" '
        f'height="{total}" font-family="sans-serif" font-size="12">'
        f'<rect width="100%" height="100%" fill="white"/>'
        f'<image width="{width}" height="{height}" href="data:image/png;base64,'
        f'{base64.b64encode(png(big)).decode()}"/>{"".join(lines)}{pins}'
        f'<text x="10" y="{height + 20}" font-size="15" font-weight="bold">{title}'
        f'</text><text x="10" y="{height + 38}">{note}</text>{legend}'
        f'<text x="10" y="{total - 8}" font-size="11">500 m grid, SIRGAS 2000 '
        "Lambert conformal; no basemap. Exposure shading is SP-1b cover "
        "(any share &gt; 0), not a legal block. Exploratory geometric "
        "alternatives: not routes, not ranked.</text></svg>"
    )
    path.write_text(svg, "utf-8")


# --------------------------------------------------------------------------- #
def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    names = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, names, restval="")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=int, default=5)
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--scenarios", default="all")
    parser.add_argument("--min-free-gb", type=float, default=0.30)
    parser.add_argument("--skip-sensitivity", action="store_true")
    parser.add_argument("--skip-maps", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--run-id", default="")
    parser.add_argument(
        "--radius", type=int, default=4, help="corridor half-width, cells"
    )
    parser.add_argument(
        "--sample-from", default="", help="run id whose manifest lists the sources"
    )
    args = parser.parse_args()
    started = time.time()
    free = free_ram_gb()
    cells = 2_250_000
    estimate = (4 * 8 + 9 * 8 + 12) * cells / 2**30  # weights + factors + search
    print(f"free RAM {free:.2f} GB; rough need {estimate:.2f} GB beyond the model")
    if free < args.min_free_gb:
        raise SystemExit(f"free RAM below {args.min_free_gb} GB; stopping before load")
    if args.dry_run:
        print(f"free disk C: ok; scenarios {list(SCENARIOS)}; no data written")
        return

    manifest = json.loads((SP1B / "network_manifest.json").read_text("utf-8"))
    snaps = snapshots(manifest)
    model = Model()
    with np.load(LOCAL / "events_cpla.npz") as stored:
        model.events["cpla"] = event_masks(model.shape, stored["cpla"])
    shape = model.shape
    supply, destination = read_nodes()
    target = int(destination["cell"])
    if target != model.replan or int(supply[0]["cell"]) // shape[1] != int(
        supply[0]["cell_row"]
    ):
        raise SystemExit("nodes of SP-2.3 do not match the grid of the model")
    cells_of = {r["node_id"]: int(r["cell"]) for r in supply}
    kt = {r["node_id"]: float(r["annual_central_kt"]) for r in supply}
    layers = dict(model.exposure)
    layers |= {
        "apa_cover": model.factors["apa"],
        "urban_cover": model.factors["urban"],
        "water_cover": model.factors["water"],
    }
    model.arrays = {}
    gc.collect()
    trees = {}
    for name in ("shared_networks", "networks_three"):
        with np.load(LOCAL / f"{name}.npz") as stored:
            trees[name] = {k: stored[k] for k in stored.files}
    tree_before = {
        (f, k): array_digest(v) for f, d in trees.items() for k, v in d.items()
    }
    names = list(SCENARIOS) if args.scenarios == "all" else args.scenarios.split(",")
    data_versions = {
        "data/networks/pilot_sp/sp1a/grid_manifest.json": sha(
            NETWORK / "sp1a/grid_manifest.json"
        ),
        "data/processed/pilot_sp/sp1b/events.npz": sha(LOCAL / "events.npz"),
        "data/processed/pilot_sp/sp1b/events_cpla.npz": sha(LOCAL / "events_cpla.npz"),
        "data/supply/sp2/network/nodes.csv": sha(SP2 / "network/nodes.csv"),
        "src/geoinfra/exploratory.py": sha(ROOT / "src/geoinfra/exploratory.py"),
    }
    code = {
        "src/geoinfra/alternatives.py": sha(ROOT / "src/geoinfra/alternatives.py"),
        "scripts/run_sp2_alternatives.py": sha(Path(__file__)),
    }
    identities, settings_by_method = {}, {}
    for scenario in names:
        pset, drainage, _ = SCENARIOS[scenario]
        snapshot_id, params, origin = snaps[pset]
        identity = graph_identity(
            scenario_id=scenario,
            parameters=params,
            drainage_source=drainage,
            domain=model.domain,
            cost_function=COST_FUNCTION,
            data_versions=data_versions,
        )
        identity |= {
            "parameter_set": pset,
            "sp2_snapshot_id": snapshot_id,
            "snapshot_origin": origin,
            "drainage_source": drainage,
        }
        identities[scenario] = identity
    for method in METHODS:
        settings_by_method[method] = Settings(
            method=method, k=args.k, radius=args.radius
        )
    run_id = args.run_id or "alt-" + digest(
        {
            "graphs": {s: i["graph_id"] for s, i in identities.items()},
            "settings": {m: s.as_dict() for m, s in settings_by_method.items()},
            "sources": args.sources,
            "code": code,
        }
    )
    out = OUT_ROOT / run_id
    if out.exists():
        raise SystemExit(f"{out} exists: runs are immutable; choose another --run-id")
    print(f"run {run_id}; scenarios {names}", flush=True)

    catalog, executive, runs, overlaps, scenario_rows = [], [], [], [], []
    saved, map_data = {}, {}
    chosen: list[str] = []
    for scenario in names:
        t0 = time.time()
        pset, drainage, kind = SCENARIOS[scenario]
        params = snaps[pset][1]
        weights = model.weights(params, drainage, "D")
        goals = list(cells_of.values())
        best, previous = shortest_tree(weights, shape, {target: 0.0}, goals=goals)
        reference = {
            n: (best[c], np.array(path_to(previous, c), np.int64))
            for n, c in cells_of.items()
            if math.isfinite(best[c])
        }
        for n, (cost, cells_path) in reference.items():  # tree vs path cost check
            if abs(path_cost(weights, shape, cells_path) - cost) > 1e-6 * max(cost, 1):
                raise SystemExit(f"reference cost mismatch at {n}")
        if not chosen:
            if args.sample_from:
                listed = json.loads(
                    (
                        OUT_ROOT / args.sample_from / "validation_manifest.json"
                    ).read_text("utf-8")
                )["sources"]
                chosen = [n for n in listed if n in reference]
            else:
                chosen = pick_sources(reference, args.sources)
        own = OWN_TREES.get(scenario)
        union_edges = set()
        if own:
            pairs = trees[own[0]][own[2]]
            union_edges = {(int(a), int(b)) for a, b in pairs}
            ref_edges = set().union(*(edge_set(reference[n][1]) for n in reference))
            fidelity = len(ref_edges & union_edges) / len(ref_edges)
        else:
            fidelity = ""
        scenario_rows.append(
            identities[scenario]
            | {
                "variation_kind": kind,
                "nodes_with_reference": len(reference),
                "reference_edges_in_own_sp1b_union": (
                    round(fidelity, 4)
                    if fidelity != ""
                    else "no SP-1b tree for this scenario"
                ),
                "tree_seconds": round(time.time() - t0, 1),
            }
        )
        methods = METHODS if kind == "base" else METHODS[:1]
        for node in chosen:
            ref_path = reference[node][1]
            found = {}
            for method in methods:
                t1 = time.time()
                settings = settings_by_method[method]
                result = generate_alternatives(
                    weights, shape, cells_of[node], target, settings, CELL_KM, ref_path
                )
                seconds = time.time() - t1
                found[method] = result
                runs.append(
                    {
                        "scenario_id": scenario,
                        "variation_kind": kind if method == "penalised" else "method",
                        "source_node": node,
                        "method": method,
                        "requested": result.requested,
                        "produced_including_reference": result.produced,
                        "attempts": result.attempts,
                        "rejected_overlap": sum(
                            r["reason"] == "overlap" for r in result.rejected
                        ),
                        "stop_reason": result.stop_reason,
                        "window_touched_border": result.window_touched,
                        "window_rows_cols": f"{result.window[1] - result.window[0]}x"
                        f"{result.window[3] - result.window[2]}",
                        "seconds": round(seconds, 1),
                        "settings": json.dumps(settings.as_dict()),
                        "graph_id": identities[scenario]["graph_id"],
                        "parameter_snapshot_id": identities[scenario][
                            "parameter_snapshot_id"
                        ],
                    }
                )
            # all alternatives of this source, labelled; the reference appears once
            items = [(0, "reference", found[methods[0]].alternatives[0])]
            for method, result in found.items():
                items += [(a.index, method, a) for a in result.alternatives[1:]]
            labelled = {}
            for index, method, alt in items:
                tag = "R0" if method == "reference" else f"{method[0].upper()}{index}"
                labelled[tag] = (method, alt)
            paths = {i: a.cells for i, (_, a) in enumerate(labelled.values())}
            tags = list(labelled)
            pair = pairwise_overlap(
                paths,
                shape,
                settings_by_method["penalised"].overlap_radius,
                CELL_KM,
                anchor=settings_by_method["penalised"].anchor,
            )
            # an alternative of another method that follows an earlier one almost
            # exactly (both directions) is the same corridor, not a new solution
            near = {(p["alt_a"], p["alt_b"]): p["near_share"] for p in pair}
            duplicate_of = {}
            for j in paths:
                for i in range(j):
                    if (
                        i not in duplicate_of
                        and min(near.get((i, j), 0), near.get((j, i), 0))
                        >= DUPLICATE_SHARE
                    ):
                        duplicate_of[j] = tags[i]
                        break
            worst = {i: 0.0 for i in paths}
            for p in pair:
                if p["alt_a"] in duplicate_of or p["alt_b"] in duplicate_of:
                    continue
                worst[p["alt_a"]] = max(worst[p["alt_a"]], p["near_share"])
            for p in pair:
                overlaps.append(
                    {
                        "scenario_id": scenario,
                        "source_node": node,
                        "route_a": f"{scenario}|{node}|{tags[p['alt_a']]}",
                        "route_b": f"{scenario}|{node}|{tags[p['alt_b']]}",
                        "edge_share_a_on_b": p["edge_share"],
                        "near_share_a_near_b": p["near_share"],
                    }
                )
            own_path = None
            if own:
                parent = rooted(
                    list(map(tuple, trees[own[0]][own[1]].tolist())), target
                )
                walk = [cells_of[node]]
                while parent.get(walk[-1], -1) >= 0:
                    walk.append(parent[walk[-1]])
                own_path = np.array(walk, np.int64) if walk[-1] == target else None
            base_pairs = trees[BASE_TREE[0]][BASE_TREE[1]]
            for i, (tag, (method, alt)) in enumerate(labelled.items()):
                route_id = f"{scenario}|{node}|{tag}"
                exposure = route_metrics(
                    alt.cells,
                    shape,
                    CELL_KM,
                    layers,
                    {
                        "river": model.events[drainage],
                        "road": model.events["road"],
                        "rail": model.events["rail"],
                    },
                    model.aggregate_only,
                )
                strict = sum(exposure[f"exposed_km_{n}"] for n in STRICT)
                base_overlap = network_overlap(alt.cells, base_pairs, shape)
                row = {
                    "route_id": route_id,
                    "scenario_id": scenario,
                    "variation_kind": kind if method != "exclusion" else "method",
                    "graph_id": identities[scenario]["graph_id"],
                    "parameter_snapshot_id": identities[scenario][
                        "parameter_snapshot_id"
                    ],
                    "sp2_snapshot_id": identities[scenario]["sp2_snapshot_id"],
                    "drainage_source": drainage,
                    "source_node": node,
                    "source_annual_central_kt": kt[node],
                    "alternative": tag,
                    "method": method,
                    "mode": MODE,
                    "status": STATUS,
                    "length_km": round(alt.length_km, 2),
                    "cost_km_eq": round(alt.cost, 2),
                    "cost_ratio_to_reference": round(alt.cost_ratio, 3),
                    "attempt": alt.attempt,
                    "duplicate_of": duplicate_of.get(i, ""),
                    "max_overlap_with_other_alternatives": worst[i],
                    "exposed_km_strict_protection": round(strict, 2),
                    "exposed_km_indigenous": round(
                        exposure["exposed_km_indigenous_any_source"], 2
                    ),
                    "exposed_km_quilombola": round(
                        exposure["exposed_km_quilombola"], 2
                    ),
                    "exposed_km_native_forest": round(
                        exposure["exposed_km_native_forest"], 2
                    ),
                    "exposed_km_apa_cover": round(exposure["exposed_km_apa_cover"], 2),
                    "exposed_km_urban_cover": round(
                        exposure["exposed_km_urban_cover"], 2
                    ),
                    "river_crossing_steps": exposure["crossings_river"],
                    "road_crossing_steps": exposure["crossings_road"],
                    "rail_crossing_steps": exposure["crossings_rail"],
                    "cells_with_cave_record": exposure["cells_with_cave_record"],
                    "cells_with_geo_palaeo_record": exposure[
                        "cells_with_geo_palaeo_record"
                    ],
                    "vs_shared_ibge_P_within_0": base_overlap["share_within_0_cells"],
                    "vs_shared_ibge_P_within_2": base_overlap["share_within_2_cells"],
                    "vs_shared_ibge_P_within_10": base_overlap["share_within_10_cells"],
                    "vs_own_tree_path_edge_share": (
                        round(edge_overlap(alt.cells, own_path, shape, CELL_KM), 4)
                        if own_path is not None
                        else ""
                    ),
                    "on_own_sp1b_union_share": (
                        round(
                            sum(e in union_edges for e in edge_set(alt.cells))
                            / max(1, len(edge_set(alt.cells))),
                            4,
                        )
                        if own
                        else ""
                    ),
                }
                catalog.append(row)
                saved[route_id] = alt.cells
                if i not in duplicate_of:
                    map_data.setdefault((scenario, node), []).append((tag, method, alt))
            print(
                f"{scenario} {node} {[r.produced for r in found.values()]} "
                f"{time.time() - started:.0f} s, peak {peak_ram_gb():.2f} GB",
                flush=True,
            )
        del weights, best, previous
        gc.collect()

    # executive table: only what a reader compares; provenance stays in the catalogue
    for r in catalog:
        if r["duplicate_of"]:
            continue
        executive.append(
            {
                k: r[k]
                for k in (
                    "scenario_id",
                    "source_node",
                    "route_id",
                    "length_km",
                    "cost_km_eq",
                    "exposed_km_strict_protection",
                    "exposed_km_indigenous",
                    "exposed_km_quilombola",
                    "exposed_km_native_forest",
                    "max_overlap_with_other_alternatives",
                    "method",
                )
            }
        )
    # SP-1b trees must be untouched
    for (f, k), before in tree_before.items():
        if array_digest(trees[f][k]) != before:
            raise SystemExit("an SP-1b tree changed in memory")

    out.mkdir(parents=True)
    write_csv(out / "executive_table.csv", executive)
    write_csv(out / "catalogue.csv", catalog)
    write_csv(out / "generation_runs.csv", runs)
    write_csv(out / "pairwise_overlap.csv", overlaps)
    write_csv(out / "scenario_graphs.csv", scenario_rows)
    np.savez_compressed(
        out / "route_cells.npz", **{k.replace("|", "__"): v for k, v in saved.items()}
    )

    if not args.skip_maps:
        maps = out / "maps"
        maps.mkdir()
        for (scenario, node), items in map_data.items():
            if scenario != names[0]:
                continue
            allc = np.concatenate([a.cells for _, _, a in items])
            rows, cols = np.divmod(allc, shape[1])
            window = (
                max(0, rows.min() - 15),
                min(shape[0], rows.max() + 16),
                max(0, cols.min() - 15),
                min(shape[1], cols.max() + 16),
            )
            styles = {
                "reference": ("", 0),
                "penalised": ("", 1),
                "exclusion": ("6 4", 1),
            }
            paths = []
            for n, (tag, method, alt) in enumerate(items):
                paths.append(
                    (
                        f"{tag} {method}: {alt.length_km:.0f} km, "
                        f"cost x{alt.cost_ratio:.2f}",
                        COLOURS[n % len(COLOURS)],
                        styles[method][0],
                        alt.cells,
                    )
                )
            draw_map(
                maps / f"{scenario}_{node}_alternatives.svg",
                f"{scenario}, source {node}: exploratory geometric alternatives",
                "Same graph and parameters; paths differ by generation method only.",
                model,
                window,
                paths,
                [("source", cells_of[node]), ("REPLAN", target)],
            )
        for node in chosen:  # reference path of every scenario, one map per source
            members = [
                (s, [a for _, _, a in map_data[(s, node)] if a.index == 0][0])
                for s in names
                if (s, node) in map_data
            ]
            allc = np.concatenate([a.cells for _, a in members])
            rows, cols = np.divmod(allc, shape[1])
            window = (
                max(0, rows.min() - 15),
                min(shape[0], rows.max() + 16),
                max(0, cols.min() - 15),
                min(shape[1], cols.max() + 16),
            )
            paths = [
                (f"{s}: {a.length_km:.0f} km", COLOURS[n % len(COLOURS)], "", a.cells)
                for n, (s, a) in enumerate(members)
            ]
            draw_map(
                maps / f"scenarios_{node}_reference_paths.svg",
                f"Source {node}: reference path under each scenario",
                "Different parameters or drainage sources; each line is a "
                "separate graph.",
                model,
                window,
                paths,
                [("source", cells_of[node]), ("REPLAN", target)],
            )

    sensitivity = []
    if not args.skip_sensitivity and "S0_P_ibge" in names:
        pset, drainage, _ = SCENARIOS["S0_P_ibge"]
        weights = model.weights(snaps[pset][1], drainage, "D")
        best, previous = shortest_tree(
            weights, shape, {target: 0.0}, goals=list(cells_of.values())
        )
        probes = [chosen[1], chosen[3]] if len(chosen) >= 4 else chosen[:1]
        base = Settings(method="penalised", k=args.k)
        variants = {"default": base}
        for field_name, values in (
            ("radius", (2, 6)),
            ("penalty", (2.0, 5.0)),
            ("max_overlap", (0.5, 0.9)),
        ):
            for v in values:
                variants[f"{field_name}={v}"] = Settings(
                    **(base.as_dict() | {field_name: v})
                )
        for label, settings in variants.items():
            for node in probes:
                t1 = time.time()
                res = generate_alternatives(
                    weights,
                    shape,
                    cells_of[node],
                    target,
                    settings,
                    CELL_KM,
                    np.array(path_to(previous, cells_of[node]), np.int64),
                )
                alts = res.alternatives
                sensitivity.append(
                    {
                        "variant": label,
                        "source_node": node,
                        "requested": res.requested,
                        "produced": res.produced,
                        "attempts": res.attempts,
                        "stop_reason": res.stop_reason,
                        "mean_cost_ratio": round(
                            float(np.mean([a.cost_ratio for a in alts])), 3
                        ),
                        "max_overlap_between_kept": round(
                            max(a.overlap_max for a in alts), 3
                        ),
                        "seconds": round(time.time() - t1, 1),
                    }
                )
            print(f"sensitivity {label} {time.time() - started:.0f} s", flush=True)
        write_csv(out / "method_sensitivity.csv", sensitivity)

    run_manifest = {
        "run_id": run_id,
        "stage": "SP-2 stage 2 prototype (exploratory)",
        "classification": {
            "exploratory": "allowed",
            "preliminary_comparison": "allowed with limits",
            "viability_ranking": "not allowed (SP2-P-008, 018, 019 absent)",
            "preferred_route": "not allowed",
            "operational_feasibility": "not allowed",
        },
        "mode": MODE,
        "scenarios": scenario_rows,
        "sources": chosen,
        "source_rule": f"{args.sources} nodes at evenly spaced ranks of the base "
        "reference cost",
        "settings": {m: s.as_dict() for m, s in settings_by_method.items()},
        "data_versions": data_versions,
        "code_sha256": code,
        "sp1b_trees_unchanged": True,
        "wall_seconds": math.ceil(time.time() - started),
        "peak_working_set_gb": round(peak_ram_gb(), 3),
        "free_ram_gb_at_start": round(free, 2),
        "python": sys.version.split()[0],
    }
    (out / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", "utf-8"
    )
    print(
        f"done {run_id} in {time.time() - started:.0f} s; peak {peak_ram_gb():.2f} GB"
    )


if __name__ == "__main__":
    main()
