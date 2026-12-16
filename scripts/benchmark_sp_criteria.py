"""GeoINFRA side of the SP benchmark against a funder's preliminary study (read-only).

Prints JSON with GeoINFRA numbers only (no external values). Inputs, all tracked:
site/static/modelar/engine/criteria/sp.json (SP-1c supply + straight-line km),
data/networks/pilot_sp/summary.json (trunk km in SP), data/networks/pilot_sp/plants.csv
(IPR inventory base, used only as a labelled comparison base).

    python scripts/build_criteria_table.py && python scripts/benchmark_sp_criteria.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geoinfra.criteria import CriteriaRules, select_sources  # noqa: E402

TRUNKS = ("GASBOL", "OSBRA")


def _by_trunk(rows, selection, case_key):
    out = {t: {"units": 0, "supply_kt": 0.0} for t in TRUNKS}
    for row in selection.selected:
        trunk = selection.nearest_trunk[str(row["facility_id"])]
        out[trunk]["units"] += 1
        out[trunk]["supply_kt"] += float(row[case_key])
    return {
        t: {"units": v["units"], "supply_Mt": round(v["supply_kt"] / 1000, 3)}
        for t, v in out.items()
    }


def main() -> None:
    table = json.loads(
        (ROOT / "site/static/modelar/engine/criteria/sp.json").read_text("utf-8")
    )
    rows = table["rows"]
    summary = json.loads(
        (ROOT / "data/networks/pilot_sp/summary.json").read_text("utf-8")
    )
    result: dict[str, object] = {
        "trunk_length_in_sp_km": summary["trunk_length_in_sp_km"],
        "sp1c_rows": len(rows),
        "sp1c_rows_with_distance": sum(r["dist_gasbol_km"] is not None for r in rows),
        "sp1c_largest_kt": {
            c: max(r[f"supply_{c}_kt"] for r in rows)
            for c in ("low", "central", "high")
        },
        "sp1c_total_located_Mt": {
            c: round(
                sum(
                    r[f"supply_{c}_kt"] for r in rows if r["dist_gasbol_km"] is not None
                )
                / 1000,
                3,
            )
            for c in ("low", "central", "high")
        },
    }
    scenarios = {}
    for label, minimum in (
        ("preset_>200", 200),
        ("min_>150", 150),
        ("min_>100", 100),
        ("no_minimum", None),
    ):
        for case in ("central", "high"):
            rules = CriteriaRules(
                min_supply_kt_per_year=minimum,
                max_distance_to_right_of_way_km=100,
                trunks=TRUNKS,
            )
            sel = select_sources(rows, rules, case)
            scenarios[f"{label}|{case}"] = {
                "units": len(sel.selected),
                "supply_Mt": round(sel.total_supply_kt_per_year / 1000, 3),
                "straight_line_to_trunk_km": round(sel.straight_line_to_trunk_km, 1),
                "by_nearest_trunk": _by_trunk(rows, sel, f"supply_{case}_kt"),
                "without_distance": sel.without_distance,
            }
    result["sp1c_within_100km_of_trunks"] = scenarios
    within = {}
    for case in ("low", "central", "high"):
        sel = select_sources(
            rows, CriteriaRules(max_distance_to_destination_km=200), case
        )
        within[case] = {
            "units": len(sel.selected),
            "supply_Mt": round(sel.total_supply_kt_per_year / 1000, 3),
        }
    result["sp1c_within_200km_of_destination"] = within
    # IPR inventory base (SP-1b plants.csv): different base, comparison only.
    with (ROOT / "data/networks/pilot_sp/plants.csv").open(
        encoding="utf-8", newline=""
    ) as h:
        plants = list(csv.DictReader(h))
    ipr = {}
    for field in ("co2_total_kt", "co2_fermentation_kt"):
        pr = [
            {
                "facility_id": p["plant_id"],
                "supply_central_kt": float(p[field]),
                "dist_osbra_km": float(p["dist_osbra_km"]),
                "dist_gasbol_km": float(p["dist_gasbol_km"]),
                "dist_destination_km": float(p["dist_replan_km"]),
            }
            for p in plants
            if p[field] and p["dist_osbra_km"]
        ]
        sel = select_sources(pr, CriteriaRules(200, 100, None, TRUNKS))
        close = select_sources(pr, CriteriaRules(max_distance_to_destination_km=200))
        ipr[field] = {
            "units": len(sel.selected),
            "supply_Mt": round(sel.total_supply_kt_per_year / 1000, 3),
            "straight_line_to_trunk_km": round(sel.straight_line_to_trunk_km, 1),
            "by_nearest_trunk": _by_trunk(pr, sel, "supply_central_kt"),
            "within_200km_all_Mt": round(close.total_supply_kt_per_year / 1000, 3),
        }
    result["ipr_inventory_base"] = ipr
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
