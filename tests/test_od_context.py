"""Real points near the ends and the route of the OD view (ADR-0044)."""

from __future__ import annotations

import gzip
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / "site" / "static" / "data" / "od" / "context.json"
MANIFEST = ROOT / "data" / "od" / "context_manifest.json"
TERMINALS = ROOT / "site" / "static" / "data" / "od" / "graphs" / "terminals.json.gz"


def _script():
    spec = importlib.util.spec_from_file_location(
        "build_od_context", ROOT / "scripts" / "build_od_context.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def payload() -> dict:
    return json.loads(CONTEXT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_file_is_light_and_declares_what_it_is_not(payload: dict) -> None:
    assert payload["schema"] == "geoinfra.od.context/1"
    assert CONTEXT.stat().st_size < 1_000_000
    note = payload["note"]
    assert "não é oferta capturável" in note and "NÃO está conectado" in note
    assert "PUCRS" in payload["citations"]["ipr"]


def test_no_emission_value_is_published(payload: dict) -> None:
    # IPR-EMIS-001: no base year, no method, many zeros
    assert payload["fields"] == [
        "group",
        "lon",
        "lat",
        "name",
        "detail",
        "place",
        "source",
    ]
    for row in payload["items"]:
        assert len(row) == len(payload["fields"])
        assert isinstance(row[3], str) and row[3]
        assert not any(isinstance(v, (int, float)) for v in row[3:])


def test_coordinates_are_inside_brazil_and_groups_are_known(payload: dict) -> None:
    groups = payload["groups"]
    for row in payload["items"]:
        assert 0 <= row[0] < len(groups)
        assert -74 <= row[1] <= -28 and -34 <= row[2] <= 6


def test_manifest_matches_the_file(payload: dict, manifest: dict) -> None:
    ids = [g["id"] for g in payload["groups"]]
    counts = {i: 0 for i in ids}
    for row in payload["items"]:
        counts[ids[row[0]]] += 1
    assert counts == manifest["counts_by_group"]
    assert len(payload["items"]) == manifest["emitters"] + manifest["terminals"]
    assert manifest["output_bytes"] == CONTEXT.stat().st_size
    for layer in manifest["ipr_layers"].values():
        assert layer["kept"] + layer["dropped"] == layer["records"]


def test_terminals_are_the_ones_the_engine_already_uses(
    payload: dict, manifest: dict
) -> None:
    items = json.loads(gzip.open(TERMINALS).read())["items"]
    kinds = ("port_installation", "rail_terminal", "rail_container_terminal")
    wanted = [t for t in items if t["kind"] in kinds]
    inside = [t for t in wanted if -74 <= t["lon"] <= -28 and -34 <= t["lat"] <= 6]
    terminal_groups = {
        i for i, g in enumerate(payload["groups"]) if g["kind"] == "terminal"
    }
    assert sum(1 for r in payload["items"] if r[0] in terminal_groups) == len(inside)
    # the ones with a coordinate outside Brazil are counted, not drawn
    assert manifest["terminals_dropped_outside_brazil"] == len(wanted) - len(inside)


def test_rebuild_from_the_snapshot_is_identical(payload: dict) -> None:
    script = _script()
    try:
        snapshot = script.latest_snapshot()
    except (SystemExit, OSError):
        pytest.skip("IPR snapshot not available (GEOINFRA_DATA_ROOT)")
    rebuilt, _ = script.build(snapshot)
    assert rebuilt == payload


def test_clean_drops_padding_and_non_breaking_spaces() -> None:
    script = _script()
    assert script.clean("  Angra dos Reis \xa0") == "Angra dos Reis"
    assert script.clean(None) == ""
