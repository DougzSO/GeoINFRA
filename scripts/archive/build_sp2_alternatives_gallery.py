# ruff: noqa: E501  (the embedded HTML/JS page has long lines)
"""SP-2 stage 2.2: local map gallery for the project lead's visual review.

Redraws, from stored paths only (no search), a deterministic selection of
origins for the six scenarios, plus one scenario-comparison map per origin, and
writes a static ``index.html`` (no server, no network, no tiles). It does not
approve anything: cartographic approval is the project lead's, after looking.

Usage: python scripts/archive/build_sp2_alternatives_gallery.py [--origins 14]
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build_sp1a_grid import ROOT
from build_sp2_alternatives_multiscenario import RUNS, route_key
from build_sp2_alternatives_report import num, quality, read
from run_sp1b_experiments import Model
from run_sp2_alternatives import (
    CELL_KM,
    SCENARIOS,
    SP1B,
    read_nodes,
    sha,
    snapshots,
    write_csv,
)
from run_sp2_alternatives_validation import COLOURS, draw_map, window_of

from geoinfra.alternatives import path_cost, path_length_km

ALT = ROOT / "data/supply/sp2/alternatives"
REPORT = ALT / "alt-sp2-v3-report"
OUT = ALT / "alt-sp2-v3-gallery"
SAMPLE = ALT / "alt-sp2-v2-validation"
METHODS = ("reference", "penalised")
FIXED_FIRST = "N1170816"  # the origin that had no additional alternative


def select_origins(count: int) -> list[tuple[str, str]]:
    """(node, reason) in priority order, deterministic, without repeats."""
    sel = read(SAMPLE / "sample_selection.csv")
    by = {r["node_id"]: r for r in sel}
    dist = {n: num(r["dist_to_replan_km"]) for n, r in by.items()}
    s0, _, _ = quality(ALT / RUNS["S0_P_ibge"][0], METHODS)
    s0 = {r["source_node"]: r for r in s0}
    contrast = read(REPORT / "contrast_parameter_by_origin.csv")
    w23 = [
        r
        for r in contrast
        if r["other_scenario"] == "S3_W3_ibge" and r["base_scenario"] == "S2_W2_ibge"
    ]
    w23.sort(
        key=lambda r: (
            min(num(r["near_share_other_in_base"]), num(r["near_share_base_in_other"])),
            r["source_node"],
        )
    )
    div = sorted(
        (n for n, r in s0.items() if r["diversity_mean"] != ""),
        key=lambda n: (s0[n]["diversity_mean"], n),
    )
    order = sorted(dist, key=lambda n: (dist[n], n))
    south = [n for n in order if by[n]["sector"] == "S"]
    north = [n for n in order if by[n]["sector"] == "N"]
    west = [n for n in order if by[n]["sector"] == "W"]
    cand: list[tuple[str, str]] = [
        (FIXED_FIRST, "no additional alternative (shortest reference)")
    ]
    cand += [(n, "close to REPLAN") for n in order[1:3]]
    cand += [(n, "far from REPLAN") for n in order[-2:]]
    cand += [(n, "sector S") for n in south]
    cand += [
        (n, "sector N (median distance)")
        for n in north[len(north) // 2 : len(north) // 2 + 2]
    ]
    cand += [
        (n, "sector W (median distance)")
        for n in west[len(west) // 2 : len(west) // 2 + 2]
    ]
    cand += [(n, "lowest mean diversity, base scenario") for n in div[:2]]
    cand += [(r["source_node"], "largest W2 vs W3 geometric change") for r in w23[:2]]
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for n, why in cand:
        if n in by and n not in seen:
            seen.add(n)
            out.append((n, why))
        elif n in seen:
            out = [(m, w if m != n else f"{w}; {why}") for m, w in out]
    for n in order:  # fill, spread over distance
        if len(out) >= count:
            break
        if n not in seen and len(out) < count and order.index(n) % 9 == 0:
            seen.add(n)
            out.append((n, "fill: spread over distance"))
    return out[:count]


def route_label(row: dict) -> str:
    tag = (
        "R0 reference"
        if row["alternative"] == "reference"
        else row["alternative"].replace("penalised_", "")
    )
    if row["alternative"] == "reference":
        return f"{tag}: {num(row['length_km']):.0f} km"
    return (
        f"{tag}: {num(row['length_km']):.0f} km, cost x{num(row['relative_cost']):.2f}, "
        f"diversity {num(row['diversity_vs_reference']):.2f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--origins", type=int, default=14)
    args = parser.parse_args()
    if OUT.exists():
        raise SystemExit(f"{OUT} exists: runs are immutable")
    chosen = select_origins(args.origins)
    nodes = [n for n, _ in chosen]
    print("selection:", chosen, flush=True)
    model = Model()
    shape = model.shape
    supply, destination = read_nodes()
    cells_of = {r["node_id"]: int(r["cell"]) for r in supply}
    target = int(destination["cell"])
    model.arrays = {}
    gc.collect()
    OUT.mkdir(parents=True)
    entries, scen_refs = [], {n: {} for n in nodes}
    cost_rows = []
    snaps = snapshots(json.loads((SP1B / "network_manifest.json").read_text("utf-8")))
    run_meta = {}
    for scenario, (run, kind) in RUNS.items():
        rows, _, executive = quality(ALT / run, METHODS)
        manifest = json.loads((ALT / run / "run_manifest.json").read_text("utf-8"))
        graph = next(
            r
            for r in read(ALT / run / "scenario_graphs.csv")
            if r["scenario_id"] == scenario
        )
        settings = manifest["settings"]["penalised"]
        run_meta[scenario] = {
            "run_id": run,
            "variation_kind": kind,
            "graph_id": graph["graph_id"],
            "parameter_snapshot_id": graph["parameter_snapshot_id"],
            "drainage_source": graph["drainage_source"],
            "settings": settings,
        }
        with np.load(ALT / run / "route_cells.npz") as stored:
            cells = {k: stored[k].astype(np.int64) for k in stored.files}
        (OUT / "maps" / scenario).mkdir(parents=True)
        pset, drainage, _ = SCENARIOS[scenario]
        weights = model.weights(snaps[pset][1], drainage, "D")
        stored_cost = {
            r["route_id"]: num(r["cost_km_eq"])
            for r in read(ALT / run / "catalogue.csv")
            if r["scenario_id"] == scenario and r["source_node"] in nodes
        }
        for node in nodes:
            ex = [
                r
                for r in executive
                if r["scenario"] == scenario and r["source"] == node
            ]
            paths = []
            for i, r in enumerate(ex):
                tag = (
                    "R0"
                    if r["alternative"] == "reference"
                    else r["alternative"].replace("penalised_", "")
                )
                c = cells[route_key(scenario, node, tag)]
                rid = f"{scenario}|{node}|{tag}"
                again = path_cost(weights, shape, c)
                cost_rows.append(
                    {
                        "route_id": rid,
                        "cost_stored": stored_cost[rid],
                        "cost_recomputed": round(again, 2),
                        "match": abs(again - stored_cost[rid]) <= 0.006,
                        "connected_8neighbour": bool(
                            c[0] == cells_of[node]
                            and c[-1] == target
                            and (np.abs(np.diff(np.divmod(c, shape[1])[0])) <= 1).all()
                            and (np.abs(np.diff(np.divmod(c, shape[1])[1])) <= 1).all()
                        ),
                    }
                )
                paths.append(
                    (route_label(r), "#111111" if i == 0 else COLOURS[i % 6], "", c)
                )
            scen_refs[node][scenario] = paths[0][3]
            file = f"maps/{scenario}/{node}.svg"
            draw_map(
                OUT / file,
                f"{scenario}, source {node}: reference and alternatives (penalty)",
                [
                    f"Settings: {settings['method']}, radius {settings['radius']} cells, "
                    f"penalty {settings['penalty']}, max overlap {settings['max_overlap']}.",
                    "Reference = wide black line; repeated paths are not drawn.",
                ],
                model,
                window_of([p[3] for p in paths], shape),
                paths,
                [("source", cells_of[node]), ("REPLAN", target)],
            )
            entries.append(
                {
                    "kind": "alternatives",
                    "scenario": scenario,
                    "node": node,
                    "file": file,
                    "routes": [{k: r[k] for k in r if k != "scenario"} for r in ex],
                }
            )
        del cells, weights
        gc.collect()
        print(f"maps {scenario} done", flush=True)
    write_csv(OUT / "cost_recomputation.csv", cost_rows)
    if not all(r["match"] and r["connected_8neighbour"] for r in cost_rows):
        raise SystemExit("recomputed cost or connectivity differs from the catalogue")
    (OUT / "maps" / "scenarios").mkdir()
    for node in nodes:
        sp = [
            (
                f"{s}: {path_length_km(shape, scen_refs[node][s], CELL_KM):.0f} km",
                "#111111" if k == 0 else COLOURS[k % 6],
                "" if k < 3 else "7 4",
                scen_refs[node][s],
            )
            for k, s in enumerate(RUNS)
        ]
        file = f"maps/scenarios/{node}.svg"
        draw_map(
            OUT / file,
            f"Source {node}: reference path under each scenario",
            [
                "Each line is the least-cost path of a different graph.",
                "Parameter, drainage and method variations are not ranked; geometry only.",
            ],
            model,
            window_of([p[3] for p in sp], shape),
            sp,
            [("source", cells_of[node]), ("REPLAN", target)],
        )
        entries.append(
            {
                "kind": "scenarios",
                "scenario": "all",
                "node": node,
                "file": file,
                "routes": [],
            }
        )
    sample_maps = sorted(
        p.name for p in (ALT / "alt-sp2-v2-maps-final/maps").glob("*.svg")
    )
    data = {
        "origins": [
            {
                "node": n,
                "why": why,
                "sector": next(
                    (
                        r["sector"]
                        for r in read(SAMPLE / "sample_selection.csv")
                        if r["node_id"] == n
                    ),
                    "",
                ),
                "dist_km": next(
                    (
                        r["dist_to_replan_km"]
                        for r in read(SAMPLE / "sample_selection.csv")
                        if r["node_id"] == n
                    ),
                    "",
                ),
            }
            for n, why in chosen
        ],
        "scenarios": run_meta,
        "entries": entries,
        "validation_maps": sample_maps,
    }
    (OUT / "index.html").write_text(page(data), "utf-8")
    files = {
        str(p.relative_to(OUT)).replace("\\", "/"): sha(p)
        for p in sorted(OUT.rglob("*"))
        if p.is_file()
    }
    (OUT / "gallery_manifest.json").write_text(
        json.dumps(
            {
                "stage": "SP-2 stage 2.2 local gallery (review aid, not an approval)",
                "selection": chosen,
                "scenario_runs": run_meta,
                "cartographic_approval": "not given; pending the project lead's visual review",
                "code": {
                    "scripts/archive/build_sp2_alternatives_gallery.py": sha(
                        Path(__file__)
                    ),
                    "scripts/run_sp2_alternatives_validation.py (draw_map)": sha(
                        ROOT / "scripts/run_sp2_alternatives_validation.py"
                    ),
                },
                "files_sha256": files,
            },
            indent=2,
        ),
        "utf-8",
    )
    print(f"gallery: {OUT / 'index.html'} ({len(entries)} maps)")


def page(data: dict) -> str:
    blob = json.dumps(data).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>GeoINFRA SP-2 alternative routes: local review gallery</title>
<style>
body{{font-family:Manrope,Arial,sans-serif;margin:0;color:#0b2447;background:#f4f7fa}}
header{{background:#0b2447;color:#fff;padding:12px 20px}}
header small{{color:#9fe3f2}}
main{{display:flex;gap:16px;padding:16px;align-items:flex-start;flex-wrap:wrap}}
.panel{{background:#fff;border:1px solid #cfd8e3;border-radius:6px;padding:12px;min-width:300px;max-width:420px}}
.view{{flex:1;min-width:640px}}
img{{max-width:100%;border:1px solid #cfd8e3;background:#fff}}
select{{font-size:14px;padding:3px;margin:2px 0 8px;width:100%}}
table{{border-collapse:collapse;font-size:12px;width:100%}}
td,th{{border-bottom:1px solid #e3e9f0;padding:3px 4px;text-align:left}}
code,.mono{{font-family:'DM Mono',monospace;font-size:12px}}
.warn{{background:#fff6e0;border:1px solid #e8c868;border-radius:6px;padding:8px;font-size:13px}}
</style></head><body>
<header><b>GeoINFRA SP-2: exploratory alternative routes</b><br>
<small>Local review gallery. Not published. No cartographic approval is given here.</small></header>
<main>
<section class="panel">
<label>View<select id="kind"><option value="alternatives">Reference and alternatives, one scenario</option>
<option value="scenarios">Reference path of all scenarios</option>
<option value="validation">Stage 2.1 validation maps (24 origins, base scenario)</option></select></label>
<label id="scLabel">Scenario<select id="scenario"></select></label>
<label>Origin<select id="origin"></select></label>
<div id="meta"></div>
<div id="routes"></div>
<div class="warn"><b>Limitations.</b> Exploratory geometric alternatives on a 500 m grid, not routes:
no ranking, no preferred route, no feasibility, capacity, cost or legal viability. Cost is a
generalised, non-monetary, km-equivalent value of the SP-1b surface (not calibrated). The corridor
radius (4 cells = 2 km half-width) is a hypothesis, not a physical corridor width. Shading shows
SP-1b cover share &gt; 0 from incomplete layers; a path with no shaded cells is not free of
restrictions. No basemap or tiles. Parameter, drainage-source and method variations are different
things and are never combined. The reviewer, not this page, decides whether a map is acceptable.</div>
</section>
<section class="view"><div id="title"></div><img id="map" alt="map"></section>
</main>
<script>
const D={blob};
const $=id=>document.getElementById(id);
const kind=$('kind'),sc=$('scenario'),og=$('origin');
Object.keys(D.scenarios).forEach(s=>sc.add(new Option(s,s)));
D.origins.forEach(o=>og.add(new Option(o.node+' ('+o.sector+', '+o.dist_km+' km): '+o.why,o.node)));
function esc(t){{return String(t).replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c]))}}
function render(){{
  const k=kind.value; $('scLabel').style.display=k==='alternatives'?'':'none';
  if(k==='validation'){{
    if(og.dataset.mode!=='validation'){{og.innerHTML='';D.validation_maps.forEach(f=>og.add(new Option(f,f)));og.dataset.mode='validation';}}
    $('map').src='../alt-sp2-v2-maps-final/maps/'+og.value;$('title').textContent=og.value;
    $('meta').innerHTML='<p>Maps of stage 2.1 (base scenario P/IBGE, 24 stratified origins).</p>';$('routes').innerHTML='';return;}}
  if(og.dataset.mode!==k){{og.innerHTML='';D.origins.forEach(o=>og.add(new Option(o.node+' ('+o.sector+', '+o.dist_km+' km): '+o.why,o.node)));}}
  og.dataset.mode=k;
  const s=k==='alternatives'?sc.value:'all';
  const e=D.entries.find(x=>x.kind===k&&x.scenario===s&&x.node===og.value); if(!e)return;
  $('map').src=e.file;$('title').innerHTML='<h3>'+esc(e.node)+' &middot; '+esc(s)+'</h3>';
  const m=D.scenarios[sc.value];
  $('meta').innerHTML=k==='alternatives'?'<p class="mono">run '+m.run_id+'<br>graph '+m.graph_id+'<br>snapshot '+m.parameter_snapshot_id+'<br>drainage '+m.drainage_source+' &middot; '+m.variation_kind+'<br>method '+m.settings.method+', k '+m.settings.k+', radius '+m.settings.radius+', penalty '+m.settings.penalty+', max overlap '+m.settings.max_overlap+', max cost ratio '+m.settings.max_cost_ratio+'</p>':'<p>All six graphs, same origin. Costs are not comparable across graphs.</p>';
  $('routes').innerHTML=e.routes.length?'<table><tr><th>route</th><th>km</th><th>cost</th><th>diversity</th><th>exposed km*</th></tr>'+e.routes.map(r=>'<tr><td>'+esc(r.alternative)+'</td><td>'+r.length_km+'</td><td>'+r.relative_cost+'</td><td>'+r.diversity_vs_reference+'</td><td>'+r.exposed_km_strict_indigenous_quilombola_sum+'</td></tr>').join('')+'</table><small>*strict protection + indigenous + quilombola layers summed (may overlap); known layers only.</small>':'';
}}
[kind,sc,og].forEach(x=>x.addEventListener('change',render));render();
</script></body></html>"""


if __name__ == "__main__":
    main()
