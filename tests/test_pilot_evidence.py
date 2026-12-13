"""Checks on the versioned Lote 8B tables: hypotheses stay apart from evidence."""

import csv
import json
from pathlib import Path

NETWORKS = Path(__file__).resolve().parents[1] / "data" / "networks"
EXISTING = NETWORKS / "pilot_es"
HYPOTHETICAL = NETWORKS / "pilot_es_hypothetical"


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def test_connectivity_claims_are_classified_and_sourced():
    for row in read(EXISTING / "connectivity_evidence.csv"):
        assert row["classification"] in {"CONFIRMED", "CONTRADICTED", "UNRESOLVED"}
        assert row["evidence"]
        if row["classification"] != "UNRESOLVED":
            assert row["urls"]


def test_corridors_are_hypothetical_and_respect_exclusions():
    parameters = json.loads((HYPOTHETICAL / "parameters.json").read_text("utf-8"))
    corridors = read(HYPOTHETICAL / "corridors.csv")
    assert corridors
    for row in corridors:
        assert row["status"] == "HYPOTHETICAL"
        assert row["corridor_id"].startswith("HYP-")
        assert not any("cost_brl" in k or "capex" in k.lower() for k in row)
        for name in parameters["exclusion"]:
            assert float(row.get(f"km_{name}") or 0) == 0
    features = json.loads((HYPOTHETICAL / "corridors.geojson").read_text("utf-8"))
    assert all(
        f["properties"]["status"] == "HYPOTHETICAL" for f in features["features"]
    )


def test_hypothetical_ids_never_enter_the_existing_network():
    for name in ("nodes.csv", "edges.csv", "assets.csv"):
        assert "HYP-" not in (EXISTING / name).read_text("utf-8")
