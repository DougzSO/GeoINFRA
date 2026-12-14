"""Lote 10B-0: evidence traceability and the route-weight review record."""

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSUMPTIONS = ROOT / "data" / "assumptions"
PARAMETERS = ROOT / "data" / "networks" / "pilot_es_hypothetical" / "parameters.json"


def rows(name):
    with (ASSUMPTIONS / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_evidence_is_traceable():
    records = rows("lp-evidence-register.csv")
    assert len({r["evidence_id"] for r in records}) == len(records)
    for record in records:
        for field in ("unit", "source_id", "locator", "accessed_on", "reference_year"):
            assert record[field], (record["evidence_id"], field)
        assert record["source_url"].startswith("https://")
        assert record["status"] in {"checked", "extracted"}
        if record["value_low"]:
            assert float(record["value_low"]) <= float(record["value_high"])


def test_every_route_weight_has_one_reviewer_scope():
    data = json.loads(PARAMETERS.read_text("utf-8"))
    expected = set(data["classes"]) | {"colocation_pipeline", "colocation_road_rail"}
    listed = [i for r in rows("route-weight-review.csv") for i in r["items"].split()]
    assert sorted(listed) == sorted(expected)


def test_approval_needs_a_person_and_the_current_weights():
    current = hashlib.sha256(PARAMETERS.read_bytes().replace(b"\r\n", b"\n"))
    for record in rows("route-weight-review.csv"):
        assert record["status"] in {"pending", "approved"}
        if record["status"] == "approved":
            assert record["reviewer_name"] and record["reviewed_on"]
            assert record["parameters_sha256"] == current.hexdigest()


def test_no_layer_value_or_offer_is_presented_as_observed():
    folder = Path(__file__).resolve().parents[1] / "data" / "assumptions"
    with (folder / "lp-evidence-register.csv").open(encoding="utf-8", newline="") as h:
        register = {r["evidence_id"]: r for r in csv.DictReader(h)}
    assert register["EMIT-JOAO-SANTOS"]["value_class"] == "layer_value_unconfirmed"
    with (folder / "emitter-emission-classes.csv").open(
        encoding="utf-8", newline=""
    ) as h:
        matrix = list(csv.DictReader(h))
    for row in matrix:
        assert row["observed_total_emission"] == "unknown"
        assert row["qualified_quantitative_source"].startswith("no")
