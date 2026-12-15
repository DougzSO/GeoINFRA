"""SP-2 stage 2.1: quality, coverage and expansion tables from stored runs.

Reads only CSVs that earlier runs wrote (no model, no search): the 131-source
base run (``alt-sp2-v1-base-131src``), the 5-source scenario run
(``alt-sp2-v1-5src``) and the stage 2.1 validation run. Writes
``alt-sp2-v2-report`` (local, immutable). Nothing here ranks routes or picks
parameter values.

Usage: python scripts/build_sp2_alternatives_report.py
"""

from __future__ import annotations

import csv
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

from build_sp1a_grid import ROOT
from run_sp2_alternatives import write_csv

ALT = ROOT / "data/supply/sp2/alternatives"
BASE131 = ALT / "alt-sp2-v1-base-131src"
FIVE = ALT / "alt-sp2-v1-5src"
VAL = ALT / "alt-sp2-v2-validation"
OUT = ALT / "alt-sp2-v2-report"
SCENARIOS = {
    "S0_P_ibge": "P/IBGE",
    "S1_W1_ibge": "W1",
    "S2_W2_ibge": "W2",
    "S3_W3_ibge": "W3",
    "S4_P_ana": "P/ANA",
    "S5_P_cpla": "P/CPLA",
}
TREE_SECONDS = 6.0  # measured: tree_seconds of scenario_graphs.csv (5.6-8)
PEAK_RAM_GB = 0.61  # measured peak of the 131-source run and the validation


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def num(value: str) -> float:
    return float(value) if value not in ("", None) else float("nan")


def quality(
    base: Path, methods: tuple[str, ...] | None = None
) -> tuple[list[dict], list[dict], list[dict]]:
    """Per-source quality of the base run, a summary and the executive table."""
    cat = read(base / "catalogue.csv")
    if methods:  # e.g. ("reference", "penalised"): drop other generators
        cat = [r for r in cat if r["method"] in methods]
    near = {
        (r["route_a"], r["route_b"]): num(r["near_share_a_near_b"])
        for r in read(base / "pairwise_overlap.csv")
    }
    by_source = defaultdict(list)
    for r in cat:
        by_source[(r["scenario_id"], r["source_node"])].append(r)
    rows, executive = [], []
    for (scen, node), routes in sorted(by_source.items()):
        ref = next(r for r in routes if r["alternative"] == "R0")
        ref_id = ref["route_id"]
        extras = [r for r in routes if r["alternative"] != "R0"]
        distinct = [r for r in extras if not r["duplicate_of"]]
        for r in distinct:
            r["_div"] = round(1 - near.get((r["route_id"], ref_id), 0.0), 4)
        by_method = {
            m: [r for r in distinct if r["method"] == m]
            for m in ("penalised", "exclusion")
        }
        km = [100 * (num(r["length_km"]) / num(ref["length_km"]) - 1) for r in distinct]
        cost = [100 * (num(r["cost_ratio_to_reference"]) - 1) for r in distinct]
        rows.append(
            {
                "scenario_id": scen,
                "source_node": node,
                "reference_km": ref["length_km"],
                "alternatives_listed": len(extras),
                "repeated": len(extras) - len(distinct),
                "distinct_extra": len(distinct),
                "distinct_penalised": len(by_method["penalised"]),
                "distinct_exclusion_only": len(by_method["exclusion"]),
                "without_additional_alternative": not distinct,
                "diversity_mean": round(st.mean(r["_div"] for r in distinct), 3)
                if distinct
                else "",
                "diversity_min": min((r["_div"] for r in distinct), default=""),
                "extra_km_pct_mean": round(st.mean(km), 2) if km else "",
                "extra_cost_pct_mean": round(st.mean(cost), 2) if cost else "",
                "extra_cost_pct_max": round(max(cost), 2) if cost else "",
                "strict_minus_ref_km_mean": round(
                    st.mean(
                        num(r["exposed_km_strict_protection"])
                        - num(ref["exposed_km_strict_protection"])
                        for r in distinct
                    ),
                    2,
                )
                if distinct
                else "",
                "native_forest_minus_ref_km_mean": round(
                    st.mean(
                        num(r["exposed_km_native_forest"])
                        - num(ref["exposed_km_native_forest"])
                        for r in distinct
                    ),
                    2,
                )
                if distinct
                else "",
            }
        )
        for r in [ref, *distinct]:
            executive.append(
                {
                    "source": node,
                    "scenario": scen,
                    "alternative": (
                        "reference" if r is ref else f"{r['method']}_{r['alternative']}"
                    ),
                    "length_km": r["length_km"],
                    "relative_cost": r["cost_ratio_to_reference"],
                    "diversity_vs_reference": 0.0 if r is ref else r["_div"],
                    "exposed_km_strict_indigenous_quilombola_sum": round(
                        num(r["exposed_km_strict_protection"])
                        + num(r["exposed_km_indigenous"])
                        + num(r["exposed_km_quilombola"]),
                        2,
                    ),
                }
            )
    summary = []
    for scen in sorted({r["scenario_id"] for r in rows}):
        sub = [r for r in rows if r["scenario_id"] == scen]
        d = [r for r in sub if r["diversity_mean"] != ""]
        c = [r for r in sub if r["extra_cost_pct_mean"] != ""]
        summary.append(
            {
                "scenario_id": scen,
                "origins": len(sub),
                "distinct_extra_mean": round(
                    st.mean(r["distinct_extra"] for r in sub), 2
                ),
                "origins_without_additional": sum(
                    bool(r["without_additional_alternative"]) for r in sub
                ),
                "origins_with_repeated": sum(r["repeated"] > 0 for r in sub),
                "repeated_total": sum(r["repeated"] for r in sub),
                "diversity_mean": round(st.mean(r["diversity_mean"] for r in d), 3)
                if d
                else "",
                "diversity_min": min((r["diversity_min"] for r in d), default=""),
                "extra_km_pct_mean": round(
                    st.mean(r["extra_km_pct_mean"] for r in c), 2
                )
                if c
                else "",
                "extra_cost_pct_mean": round(
                    st.mean(r["extra_cost_pct_mean"] for r in c), 2
                )
                if c
                else "",
                "extra_cost_pct_max": max(
                    (r["extra_cost_pct_max"] for r in c), default=""
                ),
            }
        )
    return rows, summary, executive


def coverage_and_cost() -> tuple[list[dict], list[dict]]:
    base_runs = read(BASE131 / "generation_runs.csv")
    five_runs = read(FIVE / "generation_runs.csv")
    val_runs = read(VAL / "variant_runs.csv") if VAL.exists() else []
    val_scen = (
        read(VAL / "scenario_differences.csv")
        if (VAL / "scenario_differences.csv").exists()
        else []
    )
    sources_val = len({r["source_node"] for r in val_runs})
    rows, cost = [], []
    for scen, label in SCENARIOS.items():
        b = [r for r in base_runs if r["scenario_id"] == scen]
        f = [r for r in five_runs if r["scenario_id"] == scen]
        for method in ("penalised", "exclusion"):
            nb = len({r["source_node"] for r in b if r["method"] == method})
            nf = len({r["source_node"] for r in f if r["method"] == method})
            rows.append(
                {
                    "scenario": label,
                    "scenario_id": scen,
                    "method": method,
                    "alternatives_131_origins": "yes" if nb == 131 else "no",
                    "alternatives_origins_run": nb or nf,
                    "coverage": (
                        "FULL (131)"
                        if nb == 131
                        else f"SAMPLE ({nf} origins, v1 prototype)"
                        if nf
                        else "not run"
                    ),
                    "reference_paths_origins": len(
                        {r["source_node"] for r in val_scen if r["scenario_id"] == scen}
                    )
                    or "",
                    "reference_paths_note": "stage 2.1 sample" if val_scen else "",
                    "control_sweep_origins": (
                        sources_val
                        if scen == "S0_P_ibge" and method == "penalised"
                        else ""
                    ),
                }
            )
        sec = [num(r["seconds"]) for r in (b or f) if r["method"] == "penalised"]
        mean_s = st.mean(sec)
        cost.append(
            {
                "scenario": label,
                "scenario_id": scen,
                "seconds_per_origin_penalised_measured": round(mean_s, 2),
                "measured_on_origins": len(sec),
                "tree_seconds": TREE_SECONDS,
                "estimated_seconds_131_penalised": round(TREE_SECONDS + 131 * mean_s),
                "estimated_minutes_131_penalised": round(
                    (TREE_SECONDS + 131 * mean_s) / 60, 1
                ),
                "peak_ram_gb_measured": PEAK_RAM_GB,
                "basis": "measured on 131 origins"
                if b
                else "extrapolated from 5 origins (0.6-12 s per origin by path length)",
            }
        )
    return rows, cost


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT} exists: runs are immutable")
    rows, summary, executive = quality(BASE131)
    five_rows, five_summary, _ = quality(FIVE)
    cover, cost = coverage_and_cost()
    OUT.mkdir(parents=True)
    write_csv(OUT / "quality_by_origin_131_base.csv", rows)
    write_csv(OUT / "quality_summary_131_base.csv", summary)
    write_csv(OUT / "quality_by_origin_5src_scenarios.csv", five_rows)
    write_csv(OUT / "quality_summary_5src_scenarios.csv", five_summary)
    write_csv(OUT / "executive_table_131_base.csv", executive)
    write_csv(OUT / "coverage_matrix.csv", cover)
    write_csv(OUT / "expansion_cost_estimate.csv", cost)
    (OUT / "report_manifest.json").write_text(
        json.dumps(
            {
                "inputs": [str(p.relative_to(ROOT)) for p in (BASE131, FIVE, VAL)],
                "note": "tables only; no search was run; no ranking",
            },
            indent=2,
        ),
        "utf-8",
    )
    print(f"wrote {OUT}: {len(rows)} origin rows, {len(executive)} executive rows")


if __name__ == "__main__":
    main()
