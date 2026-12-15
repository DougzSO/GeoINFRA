"""Consistency of the Sao Paulo criteria matrix and the SP-1A records."""

import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SP1A = ROOT / "data/networks/pilot_sp/sp1a"
NATURES = {
    "mandatory_exclusion",
    "legal_procedural_trigger",
    "constraint_conditioning",
    "resistance_cost_factor",
    "data_uncertainty",
    "scenario_assumption",
}


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def split(value: str) -> list[str]:
    return [item.strip() for item in value.split(";") if item.strip()]


def test_criteria_are_classified_unique_and_unweighted() -> None:
    rows = read(ROOT / "data/assumptions/pilot-sp/criteria-matrix.csv")

    assert len({r["criterion_id"] for r in rows}) == len(rows)
    assert {r["nature"] for r in rows} <= NATURES
    assert not any("weight" in column for column in rows[0])
    assert {r["status"] for r in rows} == {"PROPOSED"}
    # No row claims a demonstrated legal prohibition.
    assert not [r for r in rows if r["nature"] == "mandatory_exclusion"]


def test_criteria_point_to_existing_layers_and_arrays() -> None:
    rows = read(ROOT / "data/assumptions/pilot-sp/criteria-matrix.csv")
    layers = {r["layer_id"] for r in read(SP1A / "layer_register.csv")}
    layers |= {"lote8b.cnuc_2025_08", "sp0.corridors", "sp0.state"}
    manifest = json.loads((SP1A / "grid_manifest.json").read_text("utf-8"))
    arrays = {a for p in manifest["products"].values() for a in p["arrays"]}

    for row in rows:
        assert set(split(row["layer_ids"])) <= layers, row["criterion_id"]
        assert set(split(row["grid_arrays"])) <= arrays, row["criterion_id"]


def test_the_fourteen_layers_match_the_service_counts() -> None:
    register = read(SP1A / "layer_register.csv")

    assert len(register) == 14
    assert all(r["count_matches"] == "True" for r in register)


def test_register_sources_exist_in_the_catalogue() -> None:
    catalogue = (ROOT / "site/data/catalog/sources.yaml").read_text("utf-8")

    for row in read(SP1A / "layer_register.csv"):
        assert f"- id: {row['source_id']}\n" in catalogue, row["layer_id"]


def test_es_matrix_matches_the_8e_configuration() -> None:
    rows = read(ROOT / "data/assumptions/pilot-es/criteria-matrix.csv")
    sp = read(ROOT / "data/assumptions/pilot-sp/criteria-matrix.csv")
    path = ROOT / "data/networks/pilot_es_hypothetical/v8E/parameters.json"
    classes = json.loads(path.read_text("utf-8"))["classes"]

    assert list(rows[0]) == list(sp[0])
    assert set(classes) <= {r["criterion_id"] for r in rows}
    blocked = {r["criterion_id"] for r in rows if r["parameter"] == "blocked in S_ref"}
    assert blocked == {k for k, v in classes.items() if v["group"] in ("A", "B")}
    assert not [r for r in rows if r["nature"] == "mandatory_exclusion"]


def test_review_states_and_readiness_cover_every_row() -> None:
    allowed = {
        "verified_primary_source",
        "partially_verified",
        "technical_review_required",
        "legal_review_required",
        "data_gap",
        "modeling_hypothesis",
    }
    for pilot in ("pilot-sp", "pilot-es"):
        rows = read(ROOT / "data/assumptions" / pilot / "criteria-matrix.csv")
        assert {r["review_status"] for r in rows} <= allowed
        for column in (
            "evidence",
            "competent_authority",
            "conditions_and_exceptions",
            "decision_owner",
        ):
            assert all(r[column] for r in rows), (pilot, column)
    sp = read(ROOT / "data/assumptions/pilot-sp/criteria-matrix.csv")
    ready = read(ROOT / "data/assumptions/pilot-sp/sp1b-readiness.csv")
    assert [r["criterion_id"] for r in ready] == [r["criterion_id"] for r in sp]
    assert all(r["sensitivity"] for r in ready)


def test_diagnostics_cover_only_exploratory_and_warning_criteria() -> None:
    ready = read(ROOT / "data/assumptions/pilot-sp/sp1b-readiness.csv")
    allowed = {
        r["criterion_id"]
        for r in ready
        if r["readiness"] in ("exploratory_ready", "warning_only")
    }
    rows = read(ROOT / "data/networks/pilot_sp/sp1b/coverage.csv")
    # SP23 is continuous and has its own distribution table.
    assert {r["criterion_id"] for r in rows} | {"SP23"} == allowed


@pytest.mark.parametrize("pilot", ["pilot-sp", "pilot-es"])
def test_restriction_classes_cover_the_matrix_without_adopting_blocks(pilot) -> None:
    folder = Path(__file__).parents[1] / "data/assumptions" / pilot

    def read(name: str) -> list[dict]:
        with (folder / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    classes = read("restriction-classes.csv")
    assert [r["criterion_id"] for r in classes] == [
        r["criterion_id"] for r in read("criteria-matrix.csv")
    ]
    assert {r["policy_class"] for r in classes} <= {
        "block",
        "penalty",
        "alert",
        "context",
    }
    # No block has all three: legal basis, identified situation, reliable geometry.
    assert not [r for r in classes if r["policy_class"] == "block"]
