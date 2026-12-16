"""Build the public table the portal filters with criteria presets.

Inputs (tracked): data/supply/sp1c/sp2_supply.csv (SP-1c supply, classes C scenarios),
data/supply/sp1c/facilities.csv (names) and data/networks/pilot_sp/plants.csv
(straight-line distances to OSBRA, GASBOL and REPLAN, km).
Output: site/static/modelar/engine/criteria/sp.json. Read-only on inputs; one JSON out.

    python scripts/build_criteria_table.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site/static/modelar/engine/criteria/sp.json"


def _read(path: str, key: str) -> dict[str, dict[str, str]]:
    with (ROOT / path).open(encoding="utf-8", newline="") as handle:
        return {row[key]: row for row in csv.DictReader(handle)}


def build() -> dict[str, object]:
    supply = _read("data/supply/sp1c/sp2_supply.csv", "facility_id")
    names = _read("data/supply/sp1c/facilities.csv", "facility_id")
    plants = _read("data/networks/pilot_sp/plants.csv", "plant_id")
    rows = []
    for facility_id, record in supply.items():
        if not record["supply_central_kt"]:
            continue  # class D: no supply value, never read as zero
        plant = plants.get(facility_id, {})

        def km(column: str, plant: dict[str, str] = plant) -> float | None:
            return float(plant[column]) if plant.get(column) else None

        rows.append(
            {
                "facility_id": facility_id,
                "name": names[facility_id]["name_inventory"],
                "supply_low_kt": float(record["supply_low_kt"]),
                "supply_central_kt": float(record["supply_central_kt"]),
                "supply_high_kt": float(record["supply_high_kt"]),
                "dist_osbra_km": km("dist_osbra_km"),
                "dist_gasbol_km": km("dist_gasbol_km"),
                "dist_destination_km": km("dist_replan_km"),
            }
        )
    return {
        "pilot_id": "sp",
        "basis": "SP-1c (data/supply/sp1c/sp2_supply.csv), scenarios of class C",
        "supply_unit": "kt CO2/year",
        "distance_unit": (
            "km, straight line to the mapped trunk (plants.csv, SP-1b); "
            "no connectivity implied"
        ),
        "sources": [
            "data/supply/sp1c/sp2_supply.csv",
            "data/supply/sp1c/facilities.csv",
            "data/networks/pilot_sp/plants.csv",
        ],
        "rows": sorted(rows, key=lambda r: r["facility_id"]),
    }


if __name__ == "__main__":
    table = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(table, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"{len(table['rows'])} rows -> {OUT.relative_to(ROOT)}")
