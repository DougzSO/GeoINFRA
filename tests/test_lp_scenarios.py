"""Lote 10B candidate scenarios: reproducible, labelled, no solver and no cost."""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_lp_scenarios as builder  # noqa: E402

sys.path.pop(0)


def test_committed_matrices_are_current(tmp_path):
    builder.build(tmp_path)
    for name in (*builder.OUTPUTS, "manifest.json"):
        assert builder.digest(tmp_path / name) == builder.digest(builder.OUTPUT / name)


def test_only_supported_sources_are_quantified():
    rows = {r["source_id"]: r for r in builder.read(builder.OUTPUT / "sources.csv")}
    assert [i for i, r in rows.items() if r["quantified"] == "True"] == ["O3"]
    for level, percent in (("low", 37), ("central", 63.5), ("high", 90)):
        value = rows["O3"][f"captured_kt_per_unstated_period_{level}"]
        assert float(value) == pytest.approx(620.53 * percent / 100, abs=0.05)
        assert rows["C2"][f"captured_kt_per_unstated_period_{level}"] == ""


def test_matrix_is_complete_and_never_exceeds_a_limit():
    with (builder.OUTPUT / "scenarios.csv").open(encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    assert len(rows) == 3 * 3 * 4 * 2  # capture, receiving, diameter, bound
    for row in rows:
        limits = ("offer_kt_a_assumed", "receiving_limit_kt_a", "duct_capacity_kt_a")
        assert float(row["deliverable_kt_a"]) == min(float(row[k]) for k in limits)


def test_previous_54_combinations_are_unchanged():
    old = builder.read(builder.OUTPUT / "v1-54" / "scenarios.csv")
    new = builder.read(builder.OUTPUT / "scenarios.csv")
    assert len(old) == 54
    assert all(row in new for row in old)


def test_approved_72_combinations_are_preserved():
    name = "scenarios.csv"
    old = builder.digest(builder.OUTPUT / "v2-72" / name)
    assert builder.digest(builder.OUTPUT / name) == old


def test_arc_is_logical_only():
    arcs = builder.read(builder.OUTPUT / "logical_arcs.csv")
    assert [(a["source_id"], a["destination_id"]) for a in arcs] == [("O3", "D-MUCURI")]
    assert set(arcs[0]) == {
        "source_id",
        "destination_id",
        "kind",
        "physical_connection",
    }
    assert arcs[0]["physical_connection"] == "not_demonstrated"


def test_no_lp_and_no_cost():
    manifest = json.loads((builder.OUTPUT / "manifest.json").read_text("utf-8"))
    assert manifest["lp_executed"] is False and manifest["cost_computed"] is False
    source = Path(builder.__file__).read_text("utf-8")
    assert "from geoinfra" not in source
