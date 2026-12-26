"""SP-2 stage 2.2: multi-scenario comparison of the stored alternative runs.

Reads only what earlier runs wrote (catalogues, overlaps, route cells) and the
four SP-1b trees (read-only). Writes ``alt-sp2-v3-report`` (local, immutable).
Parameter, drainage and method variations are kept in separate tables and are
never merged into one ranking. Overlap with a tree is a description, not a
verdict: a path far from a tree is neither better nor worse for that.

Usage: python scripts/build_sp2_alternatives_multiscenario.py
"""

from __future__ import annotations

import hashlib
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

import numpy as np
from build_sp1a_grid import ROOT
from build_sp2_alternatives_report import num, quality, read
from run_sp1b_experiments import LOCAL
from run_sp2_alternatives import write_csv

from geoinfra.alt_validation import matched_share, provenance_status
from geoinfra.alternatives import dilate, near_overlap, path_length_km, zone_of
from geoinfra.paths import data_path

ALT = ROOT / "data/supply/sp2/alternatives"
OUT = ALT / "alt-sp2-v3-report"
GRID = json.loads(
    (ROOT / "data/networks/pilot_sp/sp1a/grid_manifest.json").read_text("utf-8")
)["grid"]
SHAPE = (GRID["rows"], GRID["cols"])
# scenario -> (run id, kind of variation relative to the base)
RUNS = {
    "S0_P_ibge": ("alt-sp2-v1-base-131src", "base"),
    "S3_W3_ibge": ("alt-sp2-v3-W3-131src", "parameter"),
    "S2_W2_ibge": ("alt-sp2-v3-W2-131src", "parameter"),
    "S1_W1_ibge": ("alt-sp2-v3-W1-131src", "parameter"),
    "S5_P_cpla": ("alt-sp2-v3-CPLA-131src", "drainage_source"),
    "S4_P_ana": ("alt-sp2-v3-ANA-131src", "drainage_source"),
}
TREES = {  # tree name -> (file, key)
    "shared_ibge_P": ("shared_networks", "shared_ibge_P"),
    "shared_ibge_W1": ("shared_networks", "shared_ibge_W1"),
    "shared_ana_P": ("shared_networks", "shared_ana_P"),
    "shared_cpla": ("networks_three", "shared_cpla"),
}
METHODS = ("reference", "penalised")
OVERLAP_RADIUS = 8
ANCHOR = 6
SAMPLE_RUN = "alt-sp2-v2-validation"
FOCUS_ORIGIN = "N1170816"


def cells_of_run(run: str) -> dict[str, np.ndarray]:
    with np.load(ALT / run / "route_cells.npz") as stored:
        return {k: stored[k].astype(np.int64) for k in stored.files}


def route_key(scenario: str, node: str, tag: str) -> str:
    return f"{scenario}__{node}__{tag}"


def tree_zones() -> dict[str, dict[int, np.ndarray]]:
    zones = {}
    stores = {
        name: np.load(LOCAL / f"{name}.npz") for name in {f for f, _ in TREES.values()}
    }
    for tree, (file, key) in TREES.items():
        base = np.zeros(SHAPE[0] * SHAPE[1], bool)
        base[np.unique(stores[file][key])] = True
        base = base.reshape(SHAPE)
        zones[tree] = {0: base, 2: dilate(base, 2), 10: dilate(base, 10)}
    for handle in stores.values():
        handle.close()
    return zones


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT} exists: runs are immutable")
    quality_rows: dict[str, list[dict]] = {}
    executive: list[dict] = []
    runs_info: dict[str, dict] = {}
    for scenario, (run, kind) in RUNS.items():
        rows, _, ex = quality(ALT / run, METHODS)
        quality_rows[scenario] = [r for r in rows if r["scenario_id"] == scenario]
        executive += [r for r in ex if r["scenario"] == scenario]
        gen = [
            r
            for r in read(ALT / run / "generation_runs.csv")
            if r["scenario_id"] == scenario and r["method"] == "penalised"
        ]
        manifest = json.loads((ALT / run / "run_manifest.json").read_text("utf-8"))
        graph = next(
            r
            for r in read(ALT / run / "scenario_graphs.csv")
            if r["scenario_id"] == scenario
        )
        runs_info[scenario] = {
            "run": run,
            "kind": kind,
            "gen": {r["source_node"]: r for r in gen},
            "manifest": manifest,
            "graph": graph,
        }

    origins = sorted(runs_info["S0_P_ibge"]["gen"])
    # ---- coverage by origin ------------------------------------------------ #
    coverage = []
    for node in origins:
        row = {"source_node": node}
        for scenario in RUNS:
            g = runs_info[scenario]["gen"].get(node)
            q = next(
                (r for r in quality_rows[scenario] if r["source_node"] == node), None
            )
            if g is None or q is None:
                row[f"{scenario}_status"] = "no_reference"
                row[f"{scenario}_distinct_extra"] = ""
                continue
            n = int(q["distinct_extra"])
            row[f"{scenario}_distinct_extra"] = n
            stop = g["stop_reason"]
            row[f"{scenario}_status"] = (
                "no_additional_alternative"
                if n == 0
                else "complete"
                if stop == "requested_reached"
                else f"partial:{stop}"
            )
        coverage.append(row)

    # ---- per-scenario summary --------------------------------------------- #
    summary = []
    for scenario, info in runs_info.items():
        q = quality_rows[scenario]
        stops = defaultdict(int)
        for g in info["gen"].values():
            stops[g["stop_reason"]] += 1
        div = [r["diversity_mean"] for r in q if r["diversity_mean"] != ""]
        cost = [r["extra_cost_pct_mean"] for r in q if r["extra_cost_pct_mean"] != ""]
        km = [r["extra_km_pct_mean"] for r in q if r["extra_km_pct_mean"] != ""]
        summary.append(
            {
                "scenario_id": scenario,
                "variation_kind": info["kind"],
                "run_id": info["run"],
                "graph_id": info["graph"]["graph_id"],
                "parameter_snapshot_id": info["graph"]["parameter_snapshot_id"],
                "drainage_source": info["graph"]["drainage_source"],
                "references": len(q),
                "distinct_alternatives": sum(int(r["distinct_extra"]) for r in q),
                "distinct_extra_mean": round(
                    st.mean(int(r["distinct_extra"]) for r in q), 2
                ),
                "origins_without_additional": sum(
                    bool(r["without_additional_alternative"]) for r in q
                ),
                "origins_below_4_routes": sum(int(r["distinct_extra"]) < 3 for r in q),
                "repeated_total": sum(int(r["repeated"]) for r in q),
                "diversity_mean": round(st.mean(div), 3) if div else "",
                "diversity_lowest_origin_mean": round(min(div), 3) if div else "",
                "extra_km_pct_mean": round(st.mean(km), 2) if km else "",
                "extra_cost_pct_mean": round(st.mean(cost), 2) if cost else "",
                "extra_cost_pct_max": max(
                    (
                        r["extra_cost_pct_max"]
                        for r in q
                        if r["extra_cost_pct_max"] != ""
                    ),
                    default="",
                ),
                "strict_minus_ref_km_mean": round(
                    st.mean(
                        r["strict_minus_ref_km_mean"]
                        for r in q
                        if r["strict_minus_ref_km_mean"] != ""
                    ),
                    3,
                ),
                "native_forest_minus_ref_km_mean": round(
                    st.mean(
                        r["native_forest_minus_ref_km_mean"]
                        for r in q
                        if r["native_forest_minus_ref_km_mean"] != ""
                    ),
                    3,
                ),
                "stop_reasons": json.dumps(dict(stops), sort_keys=True),
                "disconnected_or_unreachable": stops.get("disconnected", 0)
                + stops.get("reference_unreachable", 0),
                "window_border_touched": sum(
                    g["window_touched_border"] == "True" for g in info["gen"].values()
                ),
                "seconds_total": round(
                    sum(num(g["seconds"]) for g in info["gen"].values()), 1
                ),
                "peak_ram_gb": info["manifest"].get("peak_working_set_gb", ""),
            }
        )

    # ---- routes vs the four SP-1b trees + route level table --------------- #
    zones = tree_zones()
    route_rows = []
    tree_acc = defaultdict(list)
    for scenario, (run, _) in RUNS.items():
        cells = cells_of_run(run)
        cat = [
            r
            for r in read(ALT / run / "catalogue.csv")
            if r["scenario_id"] == scenario
            and r["method"] in METHODS
            and not r["duplicate_of"]
        ]
        for r in cat:
            path = cells.get(r["route_id"].replace("|", "__"))
            if path is None:
                raise SystemExit(f"route cells missing for {r['route_id']}")
            row = {
                "scenario_id": scenario,
                "source_node": r["source_node"],
                "alternative": r["alternative"],
                "kind": "reference" if r["alternative"] == "R0" else "alternative",
                "length_km": r["length_km"],
                "cost_ratio": r["cost_ratio_to_reference"],
            }
            for tree, z in zones.items():
                for radius in (0, 2, 10):
                    value = round(near_overlap(path, z[radius], SHAPE), 4)
                    row[f"{tree}_within_{radius}"] = value
                tree_acc[(scenario, tree, row["kind"])].append(row[f"{tree}_within_2"])
            route_rows.append(row)
        del cells
    write_tree = [
        {
            "scenario_id": sc,
            "tree": tree,
            "kind": kind,
            "routes": len(v),
            "share_within_2_cells_mean": round(st.mean(v), 3),
            "share_within_2_cells_min": round(min(v), 3),
        }
        for (sc, tree, kind), v in sorted(tree_acc.items())
    ]

    # ---- contrasts, three kinds, kept apart -------------------------------- #
    refs = {}
    for scenario, (run, _) in RUNS.items():
        c = cells_of_run(run)
        refs[scenario] = {
            n: c[route_key(scenario, n, "R0")]
            for n in origins
            if route_key(scenario, n, "R0") in c
        }
        del c

    def contrast(a: str, b: str, kind: str) -> list[dict]:
        out = []
        for n in origins:
            pa, pb = refs[a].get(n), refs[b].get(n)
            if pa is None or pb is None:
                continue
            mask = np.zeros(SHAPE, bool)
            mask.ravel()[[pa[0], pa[-1]]] = True
            ignore = dilate(mask, ANCHOR)
            za, zb = (
                zone_of(pa, SHAPE, OVERLAP_RADIUS),
                zone_of(pb, SHAPE, OVERLAP_RADIUS),
            )
            out.append(
                {
                    "variation_kind": kind,
                    "base_scenario": a,
                    "other_scenario": b,
                    "source_node": n,
                    "reference_km_base": round(path_length_km(SHAPE, pa, 0.5), 1),
                    "reference_km_other": round(path_length_km(SHAPE, pb, 0.5), 1),
                    "near_share_other_in_base": round(
                        near_overlap(pb, za, SHAPE, ignore), 4
                    ),
                    "near_share_base_in_other": round(
                        near_overlap(pa, zb, SHAPE, ignore), 4
                    ),
                    "same_corridor_ge_0.9": min(
                        near_overlap(pb, za, SHAPE, ignore),
                        near_overlap(pa, zb, SHAPE, ignore),
                    )
                    >= 0.9,
                }
            )
        return out

    c_param = sum(
        (
            contrast("S0_P_ibge", s, "parameter")
            for s in ("S1_W1_ibge", "S2_W2_ibge", "S3_W3_ibge")
        ),
        [],
    )
    c_w23 = contrast("S2_W2_ibge", "S3_W3_ibge", "parameter (W2 vs W3)")
    c_drain = sum(
        (
            contrast("S0_P_ibge", s, "drainage_source")
            for s in ("S4_P_ana", "S5_P_cpla")
        ),
        [],
    )

    def summarise_contrast(rows: list[dict]) -> list[dict]:
        out = []
        for key in sorted({(r["base_scenario"], r["other_scenario"]) for r in rows}):
            sub = [r for r in rows if (r["base_scenario"], r["other_scenario"]) == key]
            sym = [
                min(r["near_share_other_in_base"], r["near_share_base_in_other"])
                for r in sub
            ]
            out.append(
                {
                    "variation_kind": sub[0]["variation_kind"],
                    "base_scenario": key[0],
                    "other_scenario": key[1],
                    "origins": len(sub),
                    "reference_same_corridor_origins": sum(
                        bool(r["same_corridor_ge_0.9"]) for r in sub
                    ),
                    "symmetric_near_share_mean": round(st.mean(sym), 3),
                    "symmetric_near_share_min": round(min(sym), 3),
                }
            )
        return out

    # method variation (S0 only: the one scenario that has both generators)
    base_run = ALT / "alt-sp2-v1-base-131src"
    all_rows, _, _ = quality(base_run)
    method = {
        "variation_kind": "method",
        "scenario_id": "S0_P_ibge",
        "origins": len(all_rows),
        "distinct_penalised_total": sum(int(r["distinct_penalised"]) for r in all_rows),
        "distinct_exclusion_only_total": sum(
            int(r["distinct_exclusion_only"]) for r in all_rows
        ),
        "repeated_total": sum(int(r["repeated"]) for r in all_rows),
        "note": "exclusion is diagnostic; not run for the other scenarios",
    }

    # ---- radius sensitivity (sample of stage 2.1) ---------------------------- #
    sample = json.loads(
        (ALT / SAMPLE_RUN / "validation_manifest.json").read_text("utf-8")
    )["sources"]
    sens = []
    v2 = read(ALT / SAMPLE_RUN / "variant_runs.csv")
    v2_routes = read(ALT / SAMPLE_RUN / "variant_routes.csv")
    stab = {
        r["variant_vs_default"]: r
        for r in read(ALT / SAMPLE_RUN / "parameter_stability.csv")
    }
    for rad, variant in ((2, "radius=2"), (4, "penalised_default"), (6, "radius=6")):
        rows = [r for r in v2 if r["variant"] == variant]
        rts = [
            r
            for r in v2_routes
            if r["variant"] == variant
            and r["is_reference"] == "False"
            and not r["duplicate_of"]
        ]
        row = sens_row("S0_P_ibge", rad, rows, "alt-sp2-v2-validation")
        row["extra_cost_pct_max"] = round(
            100 * (max(num(r["cost_ratio"]) for r in rts) - 1), 2
        )
        if variant in stab:
            row["default_alts_reproduced_ge_0.9"] = stab[variant][
                "share_default_alts_reproduced_ge_0.9"
            ]
        sens.append(row)
    paths_by = {}
    for scenario, tag in (("S2_W2_ibge", "W2"), ("S3_W3_ibge", "W3")):
        default_run = ALT / RUNS[scenario][0]
        d_rows, _, _ = quality(default_run, METHODS)
        d_rows = [r for r in d_rows if r["source_node"] in sample]
        sens.append(sens_row_q(scenario, 4, d_rows, RUNS[scenario][0]))
        for rad in (2, 6):
            run = f"alt-sp2-v3-sens-{tag}-r{rad}"
            q_rows, _, _ = quality(ALT / run, METHODS)
            sens.append(sens_row_q(scenario, rad, q_rows, run))
            paths_by[(scenario, rad)] = run
    # reproduced share: default alternatives found again at another radius
    for scenario in ("S2_W2_ibge", "S3_W3_ibge"):
        cd = cells_of_run(RUNS[scenario][0])
        for rad in (2, 6):
            co = cells_of_run(paths_by[(scenario, rad)])
            ms_all = []
            for n in sample:
                a = [
                    cd[k]
                    for k in cd
                    if k.startswith(f"{scenario}__{n}__") and not k.endswith("__R0")
                ]
                b = [co[k] for k in co if k.startswith(f"{scenario}__{n}__")]
                if not a:
                    continue
                mask = np.zeros(SHAPE, bool)
                mask.ravel()[[a[0][0], a[0][-1]]] = True
                ms_all += matched_share(
                    a, b, SHAPE, OVERLAP_RADIUS, dilate(mask, ANCHOR)
                )
            for r in sens:
                if r["scenario_id"] == scenario and r["radius_cells"] == rad:
                    r["default_alts_reproduced_ge_0.9"] = round(
                        sum(m >= 0.9 for m in ms_all) / max(1, len(ms_all)), 3
                    )
            del co
        del cd

    # ---- special reviews ------------------------------------------------------ #
    focus = []
    for scenario in RUNS:
        for r in quality_rows[scenario]:
            if r["source_node"] == FOCUS_ORIGIN:
                focus.append(
                    {"scenario_id": scenario}
                    | {k: v for k, v in r.items() if k != "scenario_id"}
                )
    union = []
    for scenario in ("S0_P_ibge", "S1_W1_ibge", "S4_P_ana", "S5_P_cpla"):
        run = RUNS[scenario][0]
        cat = [
            r
            for r in read(ALT / run / "catalogue.csv")
            if r["scenario_id"] == scenario
            and r["method"] in METHODS
            and not r["duplicate_of"]
        ]
        for kind, sel in (
            ("reference", lambda r: r["alternative"] == "R0"),
            ("alternative", lambda r: r["alternative"] != "R0"),
        ):
            v = [num(r["on_own_sp1b_union_share"]) for r in cat if sel(r)]
            e = [num(r["vs_own_tree_path_edge_share"]) for r in cat if sel(r)]
            union.append(
                {
                    "scenario_id": scenario,
                    "kind": kind,
                    "routes": len(v),
                    "own_sp1b_union_edge_share_mean": round(st.mean(v), 3),
                    "own_tree_path_edge_share_mean": round(st.mean(e), 3),
                    "note": "share of route edges on the own-scenario SP-1b union",
                }
            )

    # ---- provenance: hashes recorded vs files now (never rewritten) ---------- #
    prov, outputs = [], []
    run_dirs = [
        "alt-sp2-v1-5src",
        "alt-sp2-v1-base-131src",
        SAMPLE_RUN,
        *[i[0] for i in RUNS.values() if i[0] != "alt-sp2-v1-base-131src"],
        *sorted(p.name for p in ALT.glob("alt-sp2-v3-sens-*")),
    ]
    for run in run_dirs:
        d = ALT / run
        mf = d / (
            "validation_manifest.json" if run == SAMPLE_RUN else "run_manifest.json"
        )
        m = json.loads(mf.read_text("utf-8"))
        code = m.get("code_sha256") or m.get("code") or {}
        data = {**(m.get("data_versions") or {}), **(m.get("inputs") or {})}
        for kind, rec in (("code", code), ("data", data)):
            cur = {}
            for name in rec:
                f = data_path(name.split(" (")[0])
                cur[name] = sha(f) if f.exists() else None
            for r in provenance_status(rec, cur):
                prov.append({"run": run, "kind": kind} | r)
        if "outputs_sha256" in m:
            cur = {
                k: sha(d / k) if (d / k).exists() else None for k in m["outputs_sha256"]
            }
            for r in provenance_status(m["outputs_sha256"], cur):
                prov.append({"run": run, "kind": "outputs"} | r)
        else:  # the runner recorded none: register the hashes now (audit)
            for f in sorted(x for x in d.rglob("*") if x.is_file()):
                outputs.append(
                    {
                        "run": run,
                        "file": str(f.relative_to(d)).replace("\\", "/"),
                        "sha256_registered_now": sha(f),
                    }
                )

    # ---- write ---------------------------------------------------------------- #
    OUT.mkdir(parents=True)
    write_csv(OUT / "coverage_by_origin.csv", coverage)
    write_csv(OUT / "scenario_summary.csv", summary)
    write_csv(OUT / "executive_table_all_scenarios.csv", executive)
    write_csv(OUT / "routes_vs_sp1b_trees.csv", route_rows)
    write_csv(OUT / "tree_overlap_summary.csv", write_tree)
    write_csv(OUT / "contrast_parameter_by_origin.csv", c_param + c_w23)
    write_csv(
        OUT / "contrast_parameter_summary.csv",
        summarise_contrast(c_param) + summarise_contrast(c_w23),
    )
    write_csv(OUT / "contrast_drainage_by_origin.csv", c_drain)
    write_csv(OUT / "contrast_drainage_summary.csv", summarise_contrast(c_drain))
    write_csv(OUT / "contrast_method_summary.csv", [method])
    write_csv(OUT / "radius_sensitivity.csv", sens)
    write_csv(OUT / f"focus_origin_{FOCUS_ORIGIN}.csv", focus)
    write_csv(OUT / "sp1b_union_overlap.csv", union)
    write_csv(OUT / "provenance_register.csv", prov)
    write_csv(OUT / "outputs_hash_register.csv", outputs)
    inputs = {
        f"{info['run']}/{n}": sha(ALT / info["run"] / n)
        for info in runs_info.values()
        for n in (
            "catalogue.csv",
            "generation_runs.csv",
            "route_cells.npz",
            "run_manifest.json",
        )
    }
    (OUT / "report_manifest.json").write_text(
        json.dumps(
            {
                "stage": "SP-2 stage 2.2 multi-scenario comparison",
                "classification": {
                    "exploratory": "allowed",
                    "ranking": "not allowed",
                    "legal_viability": "not claimed",
                },
                "generator": "penalised",
                "variation_kinds_kept_separate": [
                    "parameter",
                    "drainage_source",
                    "method",
                ],
                "scenario_runs": {s: i["run"] for s, i in runs_info.items()},
                "inputs_sha256": inputs,
                "code": {
                    "scripts/build_sp2_alternatives_multiscenario.py": sha(
                        Path(__file__)
                    ),
                    "scripts/build_sp2_alternatives_report.py": sha(
                        ROOT / "scripts/build_sp2_alternatives_report.py"
                    ),
                    "src/geoinfra/alt_validation.py": sha(
                        ROOT / "src/geoinfra/alt_validation.py"
                    ),
                    "src/geoinfra/alternatives.py": sha(
                        ROOT / "src/geoinfra/alternatives.py"
                    ),
                },
            },
            indent=2,
        ),
        "utf-8",
    )
    print(f"wrote {OUT}: {len(summary)} scenarios, {len(route_rows)} routes vs 4 trees")


def sens_row(scenario: str, radius: int, rows: list[dict], run: str) -> dict:
    def col(k):
        v = [num(r[k]) for r in rows]
        return [x for x in v if x == x]

    return {
        "scenario_id": scenario,
        "radius_cells": radius,
        "half_width_km": radius * 0.5,
        "origins": len(rows),
        "source_run": run,
        "distinct_extra_mean": round(st.mean(col("distinct_extra")), 2),
        "diversity_mean": round(st.mean(col("diversity_mean")), 3),
        "extra_km_pct_mean": round(st.mean(col("extra_km_pct_mean")), 2),
        "extra_cost_pct_mean": round(st.mean(col("extra_cost_pct_mean")), 2),
        "extra_cost_pct_max": round(max(col("extra_cost_pct_mean")), 2),
        "default_alts_reproduced_ge_0.9": "" if radius == 4 else "see below",
    }


def sens_row_q(scenario: str, radius: int, rows: list[dict], run: str) -> dict:
    def col(k):
        return [r[k] for r in rows if r[k] != ""]

    return {
        "scenario_id": scenario,
        "radius_cells": radius,
        "half_width_km": radius * 0.5,
        "origins": len(rows),
        "source_run": run,
        "distinct_extra_mean": round(
            st.mean(int(r["distinct_extra"]) for r in rows), 2
        ),
        "diversity_mean": round(st.mean(col("diversity_mean")), 3),
        "extra_km_pct_mean": round(st.mean(col("extra_km_pct_mean")), 2),
        "extra_cost_pct_mean": round(st.mean(col("extra_cost_pct_mean")), 2),
        "extra_cost_pct_max": round(max(col("extra_cost_pct_max")), 2),
        "default_alts_reproduced_ge_0.9": "" if radius == 4 else "see below",
    }


if __name__ == "__main__":
    main()
