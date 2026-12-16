"""Criteria presets: strict rules and the Petrobras preset on SP-1c (ADR-0025)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from geoinfra.criteria import CriteriaRules, select_sources

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "site/static/modelar/engine/criteria/sp.json"


def _preset(name: str) -> CriteriaRules:
    document = yaml.safe_load(
        (ROOT / "data/pilots/sp/pilot.yaml").read_text(encoding="utf-8")
    )
    rules = next(p["rules"] for p in document["criteria_presets"] if p["name"] == name)
    return CriteriaRules.from_mapping(rules)


def _rows() -> list[dict]:
    return json.loads(TABLE.read_text(encoding="utf-8"))["rows"]


def test_comparisons_are_strict_and_absent_rules_are_off() -> None:
    rows = [
        {"facility_id": "a", "supply_central_kt": 200.0, "dist_gasbol_km": 50.0},
        {"facility_id": "b", "supply_central_kt": 200.1, "dist_gasbol_km": 100.0},
        {"facility_id": "c", "supply_central_kt": 200.1, "dist_gasbol_km": 99.9},
    ]
    rules = CriteriaRules(
        min_supply_kt_per_year=200,
        max_distance_to_right_of_way_km=100,
        trunks=("GASBOL",),
    )
    assert [r["facility_id"] for r in select_sources(rows, rules).selected] == ["c"]
    assert len(select_sources(rows, CriteriaRules()).selected) == 3


def test_missing_distance_is_excluded_never_zero() -> None:
    rows = [{"facility_id": "a", "supply_central_kt": 300.0, "dist_gasbol_km": None}]
    rules = CriteriaRules(max_distance_to_right_of_way_km=100, trunks=("GASBOL",))
    out = select_sources(rows, rules)
    assert out.selected == () and out.without_distance == 1


def test_unknown_rule_and_bad_value_are_rejected() -> None:
    with pytest.raises(ValueError, match="unknown"):
        CriteriaRules.from_mapping({"min_kt": 1})
    with pytest.raises(ValueError, match="non-negative"):
        CriteriaRules.from_mapping({"min_supply_kt_per_year": -1})


def test_petrobras_preset_selects_zero_on_sp1c_and_the_threshold_is_adjustable() -> (
    None
):
    rules = _preset("petrobras-criteria")
    assert rules.trunks == ("GASBOL", "OSBRA") and rules.destinations == ("REPLAN",)
    rows = _rows()
    assert (
        select_sources(rows, rules).selected == ()
    )  # largest central plant 194.232 kt/a
    relaxed = CriteriaRules(
        min_supply_kt_per_year=150,
        max_distance_to_right_of_way_km=100,
        trunks=("GASBOL", "OSBRA"),
    )
    assert len(select_sources(rows, relaxed).selected) > 0
    assert (
        len(select_sources(rows, rules, "high").selected) > 0
    )  # high case reaches 221 kt/a
