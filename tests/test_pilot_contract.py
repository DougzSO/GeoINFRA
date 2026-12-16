"""The pilot contracts validate against schemas/pilot.schema.json."""

import copy
import json
import re
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/pilot.schema.json").read_text(encoding="utf-8"))
PILOTS = sorted((ROOT / "data/pilots").glob("*/pilot.yaml"))


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_schema_is_valid() -> None:
    Draft202012Validator.check_schema(SCHEMA)


def test_both_pilots_exist() -> None:
    assert {p.parent.name for p in PILOTS} >= {"sp", "es"}


@pytest.mark.parametrize("path", PILOTS, ids=lambda p: p.parent.name)
def test_pilot_validates(path: Path) -> None:
    doc = _load(path)
    errors = [e.message for e in Draft202012Validator(SCHEMA).iter_errors(doc)]
    assert errors == []
    assert doc["pilot_id"] == path.parent.name


@pytest.mark.parametrize("path", PILOTS, ids=lambda p: p.parent.name)
def test_referenced_inputs_exist(path: Path) -> None:
    doc = _load(path)
    if doc["grid"]["manifest"] != "ausente":
        assert (ROOT / doc["grid"]["manifest"]).is_file()
    assert (ROOT / doc["sources"]["table"]).is_file()


def test_es_runs_in_portal_only_as_a_labelled_screening_demo() -> None:
    """ADR-0030/0036: a to e with a fixed notice; LP stays blocked (ADR-0010)."""
    es = _load(ROOT / "data/pilots/es/pilot.yaml")
    assert es["run_in_portal"] is True
    assert es["portal_engine"]["allowed_configs"] == ["a", "b", "c", "d", "e"]
    assert "HYPOTHETICAL" in es["portal_engine"]["notice"]
    assert "BLOCKED" in es["run_in_portal_reason"]


def test_sp_registers_the_v3_runs() -> None:
    runs = {
        p.get("run_id")
        for p in _load(ROOT / "data/pilots/sp/pilot.yaml")["spatial_presets"]
    }
    expected = {
        f"alt-sp2-v3-{s}"
        for s in (
            "W1-131src",
            "W2-131src",
            "W3-131src",
            "ANA-131src",
            "CPLA-131src",
            "sens-W2-r2",
        )
    }
    assert expected <= runs


def test_mode_without_nodes_is_rejected() -> None:
    doc = copy.deepcopy(_load(ROOT / "data/pilots/sp/pilot.yaml"))
    doc["modes"]["rail"] = {"enabled": True, "nodes": []}
    assert list(Draft202012Validator(SCHEMA).iter_errors(doc))


def test_capacity_is_a_number_object_or_ausente() -> None:
    doc = copy.deepcopy(_load(ROOT / "data/pilots/sp/pilot.yaml"))
    doc["destinations"][0]["capacity"] = 100
    assert list(Draft202012Validator(SCHEMA).iter_errors(doc))


def test_no_hardcoded_pilot_in_new_engine_code() -> None:
    pattern = re.compile(r"replan|pilot_sp", re.IGNORECASE)
    hits = [
        str(p.relative_to(ROOT))
        for p in (ROOT / "src/geoinfra").rglob("*.py")
        if pattern.search(p.read_text(encoding="utf-8"))
    ]
    assert hits == []


def test_generic_pilot_scripts_hold_no_pilot_constants() -> None:
    """ADR-0036: ES joined the dynamic view through the contract, not through code."""
    pattern = re.compile(
        r"""==\s*["'](es|sp)["']|["'](es|sp)["']\s*:|replan|cacimbas|espirito""",
        re.IGNORECASE,
    )
    names = (
        "build_corridor_graph.py",
        "build_road_raster.py",
        "fetch_pilot_road_layer.py",
        "build_context_layers.py",
    )
    hits = [
        n
        for n in names
        if pattern.search((ROOT / "scripts" / n).read_text(encoding="utf-8"))
    ]
    assert hits == []


def test_public_catalogue_drops_sensitive_columns(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "export_public_catalogue", ROOT / "scripts/export_public_catalogue.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src, dst = tmp_path / "c.csv", tmp_path / "p.csv"
    src.write_text(
        "route_id,cells_with_cave_record,cells_with_geo_palaeo_record,length_km\nr1,3,2,10.5\n",
        encoding="utf-8",
    )
    assert mod.write_public(src, dst) == [
        "cells_with_cave_record",
        "cells_with_geo_palaeo_record",
    ]
    assert dst.read_text(encoding="utf-8") == "route_id,length_km\nr1,10.5\n"
