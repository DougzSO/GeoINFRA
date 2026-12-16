"""Build the plant -> engine node map for the dynamic map (which plants a run excludes).

Input (tracked, read-only): data/supply/sp2/network/nodes.csv (member_ids per node).
Output: site/static/data/modelar/pilot-sp-0/plant-nodes.json ({plant_id: node_id}).
A join of identifiers already in the engine input; no geometry or connectivity inferred.

    python scripts/build_plant_nodes.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODES = ROOT / "data/supply/sp2/network/nodes.csv"
OUT = ROOT / "site/static/data/modelar/pilot-sp-0/plant-nodes.json"


def build() -> dict[str, str]:
    mapping: dict[str, str] = {}
    with NODES.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["kind"] != "supply":
                continue
            for member in filter(None, row["member_ids"].split(";")):
                mapping[member] = row["node_id"]
    return dict(sorted(mapping.items()))


if __name__ == "__main__":
    table = build()
    OUT.write_text(
        json.dumps(table, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"{len(table)} plants -> {OUT.relative_to(ROOT)}")
