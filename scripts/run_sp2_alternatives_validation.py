"""SP-2 stage 2.1: validation of the alternative-route generation controls.

Reads the SP-1b/SP-2 inputs exactly as ``run_sp2_alternatives.py`` does and,
for a deterministic stratified sample of sources (default 24), runs the
generation controls listed in ``parameter_controls.csv`` one at a time around
the defaults, plus the reference-scenario comparison. It describes effects; it
never picks a "best" value and never ranks routes. Outputs stay local in
``data/supply/sp2/alternatives/<run_id>/`` (runs are immutable).

Usage: python scripts/run_sp2_alternatives_validation.py [--sources 24] [--dry-run]
"""

from __future__ import annotations

import argparse
import base64
import csv
import gc
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from build_sp1a_grid import ROOT
from map_sp1a import png
from run_sp1b_experiments import LOCAL, Model
from run_sp2_alternatives import (
    CELL_KM,
    COST_FUNCTION,
    OUT_ROOT,
    SCENARIOS,
    SP2,
    STRICT,
    free_ram_gb,
    peak_ram_gb,
    read_nodes,
    sha,
    snapshots,
    write_csv,
)

from geoinfra.alt_validation import (
    DUPLICATE_SHARE,
    bearing_sector,
    matched_share,
    rank_correlation,
    stratified_sample,
    summarise_source,
    tercile_labels,
)
from geoinfra.alternatives import (
    Settings,
    dilate,
    edge_set,
    generate_alternatives,
    near_overlap,
    path_cost,
    path_length_km,
    route_metrics,
    zone_of,
)
from geoinfra.exploratory import event_masks, path_to, shortest_tree

SEED = 20260101
SP1B = ROOT / "data/networks/pilot_sp/sp1b"
COLOURS = ["#0b3c8c", "#d55e00", "#00796b", "#a0267a", "#6d4c00", "#7a7a7a"]


def variants() -> dict[str, Settings]:
    """Controls of parameter_controls.csv, one at a time around the defaults.

    k is not swept: generation is sequential, so k=2..3 is a prefix of k=4.
    ``overlap_radius``, ``max_cost_ratio`` and ``anchor`` are 'not varied' there.
    """
    base = Settings(method="penalised")
    out = {"penalised_default": base}
    for name, values in (
        ("radius", (2, 6)),
        ("penalty", (2.0, 5.0)),
        ("max_overlap", (0.5, 0.9)),
    ):
        for v in values:
            out[f"{name}={v}"] = Settings(**(base.as_dict() | {name: v}))
    out["exclusion_default"] = Settings(method="exclusion")
    return out


# --------------------------------------------------------------------------- #
def draw_map(path, title, notes, model, window, paths, marks, scale_km=20):
    """Map v2: reference drawn thick underneath, haloed labels, scale bar, notes."""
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
        ("strict-protection unit > 0", (243, 184, 184), STRICT),
    ]
    for _, colour, names in layers:
        cover = np.zeros(land.shape, bool)
        for n in names:
            cover |= model.exposure[n][r0:r1, c0:c1] > 0
        image[cover & land] = colour
    big = np.repeat(np.repeat(image, scale, axis=0), scale, axis=1)
    width, height = w * scale, h * scale
    svg_w = max(width, 760)
    lines = []
    for n, (_, colour, dash, cells) in enumerate(paths):
        rows, cols = np.divmod(np.asarray(cells), model.shape[1])
        pts = " ".join(
            f"{(c - c0 + 0.5) * scale:.1f},{(r - r0 + 0.5) * scale:.1f}"
            for r, c in zip(rows.tolist(), cols.tolist(), strict=True)
        )
        if n == 0:  # reference: wide, translucent, stays visible under copies
            lines.insert(
                0,
                f'<polyline points="{pts}" fill="none" stroke="#111" '
                f'stroke-opacity="0.45" stroke-width="6" stroke-linejoin="round"/>',
            )
        lines.append(
            f'<polyline points="{pts}" fill="none" stroke="{colour}" '
            f'stroke-width="2.4" stroke-dasharray="{dash}" '
            f'stroke-linejoin="round"/>'
        )
    halo = 'style="paint-order:stroke;stroke:#fff;stroke-width:3px"'
    pins = ""
    for i, (label, cell) in enumerate(marks):
        r, c = divmod(cell, model.shape[1])
        x, y = (c - c0 + 0.5) * scale, (r - r0 + 0.5) * scale
        dx = 9 if x < width - 90 else -9 - 7 * len(label)
        dy = -9 if i % 2 == 0 else 15
        pins += (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="white" stroke="black" '
            f'stroke-width="2"/><text x="{x + dx:.1f}" y="{y + dy:.1f}" {halo}>'
            f"{label}</text>"
        )
    bar = scale_km / CELL_KM * scale  # km -> cells -> px
    north = (
        f'<text x="{svg_w - 110}" y="24" font-size="14" {halo}>&#8593; N (grid)</text>'
    )
    y = height + 22
    text = f'<text x="10" y="{y}" font-size="15" font-weight="bold">{title}</text>'
    for note in notes:
        y += 17
        text += f'<text x="10" y="{y}">{note}</text>'
    y += 22
    scale_bar = (
        f'<line x1="12" y1="{y - 4}" x2="{12 + bar:.1f}" y2="{y - 4}" '
        f'stroke="black" stroke-width="3"/><text x="{20 + bar:.1f}" y="{y}">'
        f"{scale_km} km (scale bar)</text>"
    )
    y += 8
    legend = ""
    for label, colour, dash, _ in paths:
        y += 17
        legend += (
            f'<line x1="12" y1="{y - 4}" x2="40" y2="{y - 4}" stroke="{colour}" '
            f'stroke-width="2.4" stroke-dasharray="{dash}"/>'
            f'<text x="48" y="{y}">{label}</text>'
        )
    y += 6
    for label, colour, _ in layers:
        y += 17
        legend += (
            f'<rect x="12" y="{y - 11}" width="28" height="12" fill="rgb{colour}" '
            f'stroke="#999"/><text x="48" y="{y}">{label}</text>'
        )
    y += 22
    notes_foot = [
        "Grid 500 m, SIRGAS 2000 Lambert conformal (SP-1a grid); no basemap.",
        "Shading = SP-1b cover share > 0: known-layer limitation, not a legal block.",
        "Exploratory geometric alternatives: not routes, not ranked, no feasibility.",
    ]
    foot = "".join(
        f'<text x="10" y="{y + 14 * i}" font-size="11">{t.replace(">", "&gt;")}</text>'
        for i, t in enumerate(notes_foot)
    )
    y += 14 * (len(notes_foot) - 1)
    total = y + 24
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{total}" '
        f'font-family="sans-serif" font-size="12"><rect width="100%" height="100%" '
        f'fill="white"/><image width="{width}" height="{height}" '
        f'href="data:image/png;base64,{base64.b64encode(png(big)).decode()}"/>'
        f"{''.join(lines)}{pins}{north}{scale_bar}{text}{legend}{foot}</svg>",
        "utf-8",
    )


def window_of(cells_list, shape, pad=15):
    allc = np.concatenate(cells_list)
    rows, cols = np.divmod(allc, shape[1])
    return (
        max(0, rows.min() - pad),
        min(shape[0], rows.max() + pad + 1),
        max(0, cols.min() - pad),
        min(shape[1], cols.max() + pad + 1),
    )


def is_connected(cells, domain_flat, source, target, shape):
    """Start/end right, steps between 8-neighbours, every cell eligible."""
    c = np.asarray(cells)
    if c[0] != source or c[-1] != target or not domain_flat[c].all():
        return False
    rows, cols = np.divmod(c, shape[1])
    return bool(
        (np.abs(np.diff(rows)) <= 1).all() and (np.abs(np.diff(cols)) <= 1).all()
    )


def draw_all_maps(
    out, model, shape, chosen, kept, route_rows, scen_paths, cells_of, target
):
    """Per-source method map and scenario map (reads stored paths only)."""
    (out / "maps").mkdir(exist_ok=True)
    for node in chosen:
        pen, exc = (
            kept[("penalised_default", node)],
            kept[("exclusion_default", node)],
        )
        paths = [
            (
                f"R0 reference: {path_length_km(shape, pen[0], CELL_KM):.0f} km",
                "#111111",
                "",
                pen[0],
            )
        ]
        runs_meta = {
            r["alternative"]: r
            for r in route_rows
            if r["variant"] == "penalised_default" and r["source_node"] == node
        }
        n = 0
        for i, c in enumerate(pen[1:], 1):
            m = runs_meta.get(f"A{i}")
            if m and m["duplicate_of"] == "":
                paths.append(
                    (
                        (
                            f"penalty A{i}: {m['length_km']:.0f} km, "
                            f"cost x{m['cost_ratio']:.2f}, "
                            f"diversity {m['diversity_vs_reference']:.2f}"
                        ),
                        COLOURS[(n := n + 1) % 6],
                        "",
                        c,
                    )
                )
        ex_meta = {
            r["alternative"]: r
            for r in route_rows
            if r["variant"] == "exclusion_default" and r["source_node"] == node
        }
        for i, c in enumerate(exc[1:], 1):
            m = ex_meta.get(f"A{i}")
            if m and m["duplicate_of"] == "" and not m["same_corridor_as_penalised"]:
                paths.append(
                    (
                        (
                            f"exclusion A{i}: {m['length_km']:.0f} km, "
                            f"cost x{m['cost_ratio']:.2f}, "
                            f"diversity {m['diversity_vs_reference']:.2f}"
                        ),
                        COLOURS[(n := n + 1) % 6],
                        "7 4",
                        c,
                    )
                )
        draw_map(
            out / "maps" / f"{node}_methods.svg",
            f"S0_P_ibge, source {node}: reference and alternatives by method",
            [
                "Same graph and parameters; methods differ only in how "
                "the corridor is discouraged.",
                "Reference = wide black line; duplicates are not drawn.",
            ],
            model,
            window_of([c for _, _, _, c in paths], shape),
            paths,
            [("source", cells_of[node]), ("REPLAN", target)],
        )
        if scen_paths:
            sp = [
                (
                    f"{s}: "
                    f"{path_length_km(shape, scen_paths[s, node], CELL_KM):.0f} km",
                    "#111111" if k == 0 else COLOURS[k % 6],
                    "" if k < 3 else "7 4",
                    scen_paths[(s, node)],
                )
                for k, s in enumerate(SCENARIOS)
            ]
            draw_map(
                out / "maps" / f"{node}_scenarios.svg",
                f"Source {node}: reference path under each scenario",
                [
                    "Each line is the least-cost path of a different graph "
                    "(parameters or drainage source).",
                    "Costs are not comparable across graphs; only geometry.",
                ],
                model,
                window_of([c for _, _, _, c in sp], shape),
                sp,
                [("source", cells_of[node]), ("REPLAN", target)],
            )


def maps_only(source_run: str, out_name: str) -> None:
    """Redraw the maps from the stored paths of a finished run (no search)."""
    src = OUT_ROOT / source_run
    out = OUT_ROOT / out_name
    if out.exists():
        raise SystemExit(f"{out} exists: runs are immutable")
    model = Model()
    shape = model.shape
    supply, destination = read_nodes()
    cells_of = {r["node_id"]: int(r["cell"]) for r in supply}
    target = int(destination["cell"])
    model.arrays = {}
    gc.collect()
    manifest = json.loads((src / "validation_manifest.json").read_text("utf-8"))
    rows = []
    with (src / "variant_routes.csv").open(encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            for key in ("length_km", "cost_ratio", "diversity_vs_reference"):
                r[key] = float(r[key])
            r["same_corridor_as_penalised"] = (
                r.get("same_corridor_as_penalised") == "True"
            )
            rows.append(r)
    kept: dict = {}
    scen_paths: dict = {}
    with np.load(src / "route_cells.npz") as stored:
        for key in stored.files:
            parts = key.split("__")
            arr = stored[key].astype(np.int64)
            if parts[0] == "scen":
                scen_paths[(parts[1], parts[2])] = arr
            else:
                kept.setdefault((parts[0], parts[1]), {})[int(parts[2])] = arr
    kept = {k: [v[i] for i in sorted(v)] for k, v in kept.items()}
    out.mkdir(parents=True)
    draw_all_maps(
        out, model, shape, manifest["sources"], kept, rows, scen_paths, cells_of, target
    )
    print(f"maps redrawn from {source_run} into {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=int, default=24)
    parser.add_argument("--min-free-gb", type=float, default=0.30)
    parser.add_argument("--skip-maps", action="store_true")
    parser.add_argument("--skip-scenarios", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--maps-only", default="", help="redraw maps of this run id")
    parser.add_argument("--maps-out", default="alt-sp2-v2-maps")
    parser.add_argument("--run-id", default="alt-sp2-v2-validation")
    args = parser.parse_args()
    if args.maps_only:
        return maps_only(args.maps_only, args.maps_out)
    started = time.time()
    free = free_ram_gb()
    print(f"free RAM {free:.2f} GB", flush=True)
    if free < args.min_free_gb:
        raise SystemExit(f"free RAM below {args.min_free_gb} GB; stopping")
    out = OUT_ROOT / args.run_id
    if out.exists():
        raise SystemExit(f"{out} exists: runs are immutable; choose another --run-id")
    runs = variants()
    if args.dry_run:
        print(f"would write {out}; variants {list(runs)}; sources {args.sources}")
        return

    manifest = json.loads((SP1B / "network_manifest.json").read_text("utf-8"))
    snaps = snapshots(manifest)
    model = Model()
    with np.load(LOCAL / "events_cpla.npz") as stored:
        model.events["cpla"] = event_masks(model.shape, stored["cpla"])
    shape = model.shape
    supply, destination = read_nodes()
    target = int(destination["cell"])
    cells_of = {r["node_id"]: int(r["cell"]) for r in supply}
    row_of = {r["node_id"]: r for r in supply}
    layers = dict(model.exposure)
    layers |= {
        "apa_cover": model.factors["apa"],
        "urban_cover": model.factors["urban"],
        "water_cover": model.factors["water"],
    }
    domain_flat = model.domain.ravel()
    model.arrays = {}
    gc.collect()

    # ---- S0 references of the 131 nodes and the stratified sample ---------- #
    pset, drainage, _ = SCENARIOS["S0_P_ibge"]
    params = snaps[pset][1]
    weights = model.weights(params, drainage, "D")
    best, previous = shortest_tree(
        weights, shape, {target: 0.0}, goals=list(cells_of.values())
    )
    ref = {
        n: np.array(path_to(previous, c), np.int64)
        for n, c in cells_of.items()
        if math.isfinite(best[c])
    }
    edge_use = Counter(e for p in ref.values() for e in edge_set(p))
    shared = {
        n: float(np.mean([edge_use[e] >= 2 for e in edge_set(p)]))
        for n, p in ref.items()
    }
    dest = destination
    dist = {
        n: math.hypot(
            float(row_of[n]["x_m"]) - float(dest["x_m"]),
            float(row_of[n]["y_m"]) - float(dest["y_m"]),
        )
        / 1000
        for n in ref
    }
    strata_dist = tercile_labels(dist)
    strata_kt = tercile_labels({n: float(row_of[n]["annual_central_kt"]) for n in ref})
    strata_pos = tercile_labels(shared)
    strata = {
        n: {
            "sector": bearing_sector(
                float(row_of[n]["x_m"]) - float(dest["x_m"]),
                float(row_of[n]["y_m"]) - float(dest["y_m"]),
            ),
            "distance": strata_dist[n],
            "supply": strata_kt[n],
            "tree_position": strata_pos[n],
        }
        for n in ref
    }
    chosen = stratified_sample(strata, args.sources, SEED)
    sel_rows = [
        {
            "node_id": n,
            "selected": n in chosen,
            "dist_to_replan_km": round(dist[n], 1),
            "annual_central_kt": row_of[n]["annual_central_kt"],
            "share_of_path_on_shared_edges": round(shared[n], 3),
            "reference_length_km": round(len(ref[n]) * CELL_KM, 1),
        }
        | strata[n]
        for n in sorted(ref)
    ]
    out.mkdir(parents=True)
    write_csv(out / "sample_selection.csv", sel_rows)
    marg = []
    for dim in ("sector", "distance", "supply", "tree_position"):
        for cls in sorted({s[dim] for s in strata.values()}):
            marg.append(
                {
                    "dimension": dim,
                    "class": cls,
                    "n_all": sum(s[dim] == cls for s in strata.values()),
                    "n_sample": sum(strata[n][dim] == cls for n in chosen),
                }
            )
    write_csv(out / "sample_marginals.csv", marg)
    print(f"sample {len(chosen)}; S0 tree ok {time.time() - started:.0f} s", flush=True)

    # ---- sweep -------------------------------------------------------------- #
    summary_rows, route_rows, kept = [], [], {}
    seconds_by = Counter()
    for n_i, node in enumerate(chosen):
        src = cells_of[node]
        mask = np.zeros(shape, bool)
        mask.ravel()[[src, target]] = True
        for label, st in runs.items():
            t1 = time.time()
            res = generate_alternatives(
                weights, shape, src, target, st, CELL_KM, ref[node]
            )
            sec = time.time() - t1
            seconds_by[label] += sec
            s = summarise_source(res, shape, CELL_KM, st.overlap_radius, st.anchor)
            per = {p["list_pos"]: p for p in s.pop("per_alt")}
            summary_rows.append(
                {"variant": label, "source_node": node} | s | {"seconds": round(sec, 2)}
            )
            kept[(label, node)] = [a.cells for a in res.alternatives]
            for pos, alt in enumerate(res.alternatives):
                ex = route_metrics(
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
                p = per.get(pos, {})
                route_rows.append(
                    {
                        "variant": label,
                        "source_node": node,
                        "alternative": f"{'R' if pos == 0 else 'A'}{pos}",
                        "is_reference": pos == 0,
                        "duplicate_of": p.get("duplicate_of", ""),
                        "length_km": round(alt.length_km, 2),
                        "cost_km_eq": round(alt.cost, 2),
                        "cost_ratio": round(alt.cost_ratio, 4),
                        "diversity_vs_reference": p.get("diversity_vs_reference", 0.0),
                        "connected": is_connected(
                            alt.cells, domain_flat, src, target, shape
                        ),
                        "cost_recomputed_ok": abs(
                            path_cost(weights, shape, alt.cells) - alt.cost
                        )
                        <= 1e-6 * max(alt.cost, 1),
                        "exposed_km_strict": round(
                            sum(ex[f"exposed_km_{k}"] for k in STRICT), 2
                        ),
                        "exposed_km_indigenous": round(
                            ex["exposed_km_indigenous_any_source"], 2
                        ),
                        "exposed_km_quilombola": round(ex["exposed_km_quilombola"], 2),
                        "exposed_km_native_forest": round(
                            ex["exposed_km_native_forest"], 2
                        ),
                        "exposed_km_apa_cover": round(ex["exposed_km_apa_cover"], 2),
                        "exposed_km_urban_cover": round(
                            ex["exposed_km_urban_cover"], 2
                        ),
                        "river_crossing_steps": ex["crossings_river"],
                        "road_crossing_steps": ex["crossings_road"],
                        "rail_crossing_steps": ex["crossings_rail"],
                    }
                )
        print(
            f"{n_i + 1}/{len(chosen)} {node} {time.time() - started:.0f} s "
            f"peak {peak_ram_gb():.2f} GB free {free_ram_gb():.2f} GB",
            flush=True,
        )
        if free_ram_gb() < 0.15:
            raise SystemExit(
                "free RAM below 0.15 GB: stopping before the machine swaps"
            )

    write_csv(out / "variant_runs.csv", summary_rows)

    # ---- aggregates --------------------------------------------------------- #
    def col(rows, key):
        return np.array([r[key] for r in rows], float)

    sens, stab = [], []
    base_rows = {
        r["source_node"]: r for r in summary_rows if r["variant"] == "penalised_default"
    }
    base_ref_alt = {  # exposure of the reference, for deltas
        r["source_node"]: r
        for r in route_rows
        if r["variant"] == "penalised_default" and r["is_reference"]
    }
    for label, st in runs.items():
        rows = [r for r in summary_rows if r["variant"] == label]
        rts = [
            r
            for r in route_rows
            if r["variant"] == label
            and not r["is_reference"]
            and r["duplicate_of"] == ""
        ]
        ecost = col(rows, "extra_cost_pct_mean")
        sens.append(
            {
                "variant": label,
                "method": st.method,
                "radius": st.radius,
                "penalty": st.penalty,
                "max_overlap": st.max_overlap,
                "sources": len(rows),
                "produced_mean": round(float(col(rows, "produced").mean()), 2),
                "distinct_extra_mean": round(
                    float(col(rows, "distinct_extra").mean()), 2
                ),
                "sources_without_extra": int((col(rows, "distinct_extra") == 0).sum()),
                "duplicates_total": int(col(rows, "duplicates").sum()),
                "diversity_mean": round(
                    float(np.nanmean(col(rows, "diversity_mean"))), 3
                ),
                "diversity_min_any": round(
                    float(np.nanmin(col(rows, "diversity_min"))), 3
                )
                if np.isfinite(col(rows, "diversity_min")).any()
                else "",
                "extra_km_pct_mean": round(
                    float(np.nanmean(col(rows, "extra_km_pct_mean"))), 2
                ),
                "extra_cost_pct_mean": round(float(np.nanmean(ecost)), 2),
                "extra_cost_pct_p90": round(float(np.nanpercentile(ecost, 90)), 2),
                "extra_cost_pct_max": round(float(np.nanmax(ecost)), 2),
                "max_pairwise_near_mean": round(
                    float(np.nanmean(col(rows, "max_pairwise_near"))), 3
                ),
                "max_pairwise_near_max": round(
                    float(np.nanmax(col(rows, "max_pairwise_near"))), 3
                ),
                "extra_routes_n": len(rts),
                "all_connected": all(
                    r["connected"] for r in route_rows if r["variant"] == label
                ),
                "all_costs_recomputed": all(
                    r["cost_recomputed_ok"] for r in route_rows if r["variant"] == label
                ),
                "stop_reasons": json.dumps(
                    dict(Counter(r["stop_reason"] for r in rows))
                ),
                "window_border_touched": int(
                    sum(bool(r["window_touched"]) for r in rows)
                ),
                "seconds_mean_per_source": round(seconds_by[label] / len(rows), 2),
                "extra_minus_ref_km_strict_mean": round(
                    float(
                        np.mean(
                            [
                                r["exposed_km_strict"]
                                - base_ref_alt[r["source_node"]]["exposed_km_strict"]
                                for r in rts
                            ]
                        )
                    ),
                    2,
                )
                if rts
                else "",
                "extra_minus_ref_km_native_forest_mean": round(
                    float(
                        np.mean(
                            [
                                r["exposed_km_native_forest"]
                                - base_ref_alt[r["source_node"]][
                                    "exposed_km_native_forest"
                                ]
                                for r in rts
                            ]
                        )
                    ),
                    2,
                )
                if rts
                else "",
            }
        )
        if label == "penalised_default":
            continue
        ms_all, same = [], 0
        for node in chosen:
            a, b = kept[("penalised_default", node)][1:], kept[(label, node)]
            if not a:
                continue
            mask = np.zeros(shape, bool)
            mask.ravel()[[cells_of[node], target]] = True
            ms = matched_share(
                a, b, shape, Settings().overlap_radius, dilate(mask, Settings().anchor)
            )
            ms_all += ms
            same += sum(m >= DUPLICATE_SHARE for m in ms)
        vrows = {r["source_node"]: r for r in rows}
        stab.append(
            {
                "variant_vs_default": label,
                "default_alternatives_compared": len(ms_all),
                "matched_share_mean": round(float(np.mean(ms_all)), 3)
                if ms_all
                else "",
                "matched_share_min": round(float(np.min(ms_all)), 3) if ms_all else "",
                "share_default_alts_reproduced_ge_0.9": round(same / len(ms_all), 3)
                if ms_all
                else "",
                "spearman_extra_cost_pct_across_sources": round(
                    rank_correlation(
                        [base_rows[n]["extra_cost_pct_mean"] for n in chosen],
                        [vrows[n]["extra_cost_pct_mean"] for n in chosen],
                    ),
                    3,
                ),
                "spearman_diversity_across_sources": round(
                    rank_correlation(
                        [base_rows[n]["diversity_mean"] for n in chosen],
                        [vrows[n]["diversity_mean"] for n in chosen],
                    ),
                    3,
                ),
                "delta_distinct_extra_mean": round(
                    float(
                        col(rows, "distinct_extra").mean()
                        - col(list(base_rows.values()), "distinct_extra").mean()
                    ),
                    3,
                ),
                "delta_extra_cost_pct_mean": round(
                    float(
                        np.nanmean(ecost)
                        - np.nanmean(
                            col(list(base_rows.values()), "extra_cost_pct_mean")
                        )
                    ),
                    3,
                ),
            }
        )
    write_csv(out / "parameter_sensitivity.csv", sens)
    write_csv(out / "parameter_stability.csv", stab)

    # method comparison: do exclusion alternatives add corridors penalty lacks?
    comp = []
    for node in chosen:
        pen = base_rows[node]
        exc = next(
            r
            for r in summary_rows
            if r["variant"] == "exclusion_default" and r["source_node"] == node
        )
        pa, ea = (
            kept[("penalised_default", node)],
            kept[("exclusion_default", node)][1:],
        )
        mask = np.zeros(shape, bool)
        mask.ravel()[[cells_of[node], target]] = True
        ms = (
            matched_share(
                ea,
                pa,
                shape,
                Settings().overlap_radius,
                dilate(mask, Settings().anchor),
            )
            if ea
            else []
        )
        for pos, m in enumerate(ms, start=1):  # same corridor as a penalty one?
            for r in route_rows:
                if (
                    r["variant"] == "exclusion_default"
                    and r["source_node"] == node
                    and r["alternative"] == f"A{pos}"
                ):
                    r["same_corridor_as_penalised"] = m >= DUPLICATE_SHARE
        comp.append(
            {
                "source_node": node,
                "pen_distinct_extra": pen["distinct_extra"],
                "exc_distinct_extra": exc["distinct_extra"],
                "pen_diversity_mean": round(pen["diversity_mean"], 3)
                if pen["diversity_mean"] == pen["diversity_mean"]
                else "",
                "exc_diversity_mean": round(exc["diversity_mean"], 3)
                if exc["diversity_mean"] == exc["diversity_mean"]
                else "",
                "pen_extra_cost_pct_mean": round(pen["extra_cost_pct_mean"], 2)
                if pen["extra_cost_pct_mean"] == pen["extra_cost_pct_mean"]
                else "",
                "exc_extra_cost_pct_mean": round(exc["extra_cost_pct_mean"], 2)
                if exc["extra_cost_pct_mean"] == exc["extra_cost_pct_mean"]
                else "",
                "pen_stop": pen["stop_reason"],
                "exc_stop": exc["stop_reason"],
                "exc_alts_already_in_penalised_ge_0.9": sum(
                    m >= DUPLICATE_SHARE for m in ms
                ),
                "exc_alts_new_vs_penalised": sum(m < DUPLICATE_SHARE for m in ms),
            }
        )
    write_csv(out / "method_comparison.csv", comp)
    write_csv(out / "variant_routes.csv", route_rows)

    # executive table (seven columns), default settings, S0 only, no duplicates
    ex_rows = []
    for r in route_rows:
        if (
            r["variant"] not in ("penalised_default", "exclusion_default")
            or r["duplicate_of"] != ""
        ):
            continue
        if r["variant"] == "exclusion_default" and (
            r["is_reference"] or r.get("same_corridor_as_penalised")
        ):
            continue
        ex_rows.append(
            {
                "source": r["source_node"],
                "scenario": "S0_P_ibge",
                "alternative": (
                    "reference"
                    if r["is_reference"]
                    else f"{'penalty' if r['variant'][:3] == 'pen' else 'exclusion'}_"
                    f"{r['alternative']}"
                ),
                "length_km": r["length_km"],
                "relative_cost": r["cost_ratio"],
                "diversity_vs_reference": r["diversity_vs_reference"],
                "exposed_km_strict_indigenous_quilombola_sum": round(
                    r["exposed_km_strict"]
                    + r["exposed_km_indigenous"]
                    + r["exposed_km_quilombola"],
                    2,
                ),
            }
        )
    write_csv(out / "executive_table.csv", ex_rows)

    # ---- scenario differences for the sample -------------------------------- #
    scen_rows, scen_paths = [], {}
    del weights
    gc.collect()
    if not args.skip_scenarios:
        s0_paths = {n: ref[n] for n in chosen}
        for scen, (ps, dr, kind) in SCENARIOS.items():
            w = model.weights(snaps[ps][1], dr, "D")
            b, prev = shortest_tree(
                w, shape, {target: 0.0}, goals=[cells_of[n] for n in chosen]
            )
            for node in chosen:
                p = np.array(path_to(prev, cells_of[node]), np.int64)
                scen_paths[(scen, node)] = p
                mask = np.zeros(shape, bool)
                mask.ravel()[[cells_of[node], target]] = True
                ign = dilate(mask, Settings().anchor)
                s0 = s0_paths[node]
                own = path_cost(w, shape, p)
                s0_here = path_cost(w, shape, s0)
                ex = route_metrics(
                    p,
                    shape,
                    CELL_KM,
                    layers,
                    {
                        "river": model.events[dr],
                        "road": model.events["road"],
                        "rail": model.events["rail"],
                    },
                    model.aggregate_only,
                )
                scen_rows.append(
                    {
                        "scenario_id": scen,
                        "variation_kind": kind,
                        "source_node": node,
                        "length_km": round(path_length_km(shape, p, CELL_KM), 2),
                        "own_cost_km_eq": round(own, 2),
                        "s0_path_cost_under_this_graph": round(s0_here, 2),
                        "s0_path_extra_cost_pct_vs_own_optimum": round(
                            100 * (s0_here / own - 1), 3
                        ),
                        "near_share_vs_s0_reference": round(
                            near_overlap(
                                p,
                                zone_of(s0, shape, Settings().overlap_radius),
                                shape,
                                ign,
                            ),
                            4,
                        ),
                        "exposed_km_strict": round(
                            sum(ex[f"exposed_km_{k}"] for k in STRICT), 2
                        ),
                        "exposed_km_native_forest": round(
                            ex["exposed_km_native_forest"], 2
                        ),
                    }
                )
            del w, b, prev
            gc.collect()
            print(f"scenario {scen} {time.time() - started:.0f} s", flush=True)
        write_csv(out / "scenario_differences.csv", scen_rows)

    np.savez_compressed(
        out / "route_cells.npz",
        **{
            f"{lab}__{n}__{i}": c.astype(np.int32)
            for (lab, n), cs in kept.items()
            for i, c in enumerate(cs)
        },
        **{f"scen__{s}__{n}": p.astype(np.int32) for (s, n), p in scen_paths.items()},
    )

    # ---- maps ---------------------------------------------------------------- #
    if not args.skip_maps:
        draw_all_maps(
            out, model, shape, chosen, kept, route_rows, scen_paths, cells_of, target
        )
        print(f"maps done {time.time() - started:.0f} s", flush=True)

    # ---- manifest ------------------------------------------------------------ #
    files = {
        p.name if p.parent == out else f"{p.parent.name}/{p.name}": sha(p)
        for p in sorted(out.rglob("*"))
        if p.is_file()
    }
    (out / "validation_manifest.json").write_text(
        json.dumps(
            {
                "run_id": args.run_id,
                "stage": "SP-2 stage 2.1 validation of generation controls",
                "classification": {
                    "exploratory": "allowed",
                    "viability_ranking": "not allowed",
                    "preferred_route": "not allowed",
                    "calibrated_parameters": "none",
                },
                "seed": SEED,
                "sources": chosen,
                "n_sources": len(chosen),
                "scenario_of_sweep": "S0_P_ibge",
                "cost_function": COST_FUNCTION,
                "variants": {k: v.as_dict() for k, v in runs.items()},
                "code": {
                    "src/geoinfra/alternatives.py": sha(
                        ROOT / "src/geoinfra/alternatives.py"
                    ),
                    "src/geoinfra/alt_validation.py": sha(
                        ROOT / "src/geoinfra/alt_validation.py"
                    ),
                    "scripts/run_sp2_alternatives_validation.py": sha(Path(__file__)),
                },
                "inputs": {
                    "data/supply/sp2/network/nodes.csv": sha(SP2 / "network/nodes.csv"),
                    "data/networks/pilot_sp/sp1b/network_manifest.json": sha(
                        SP1B / "network_manifest.json"
                    ),
                },
                "outputs_sha256": files,
                "wall_seconds": round(time.time() - started, 1),
                "peak_ram_gb": round(peak_ram_gb(), 3),
                "k_note": "k not swept: k=2..3 are prefixes of k=4",
            },
            indent=2,
        ),
        "utf-8",
    )
    print(
        f"done {time.time() - started:.0f} s; peak {peak_ram_gb():.2f} GB", flush=True
    )


if __name__ == "__main__":
    sys.exit(main())
