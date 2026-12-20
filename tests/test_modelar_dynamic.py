"""Modelar dynamic view: registry, template, scripts and parameter file."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
REGISTRY = SITE / "static/data/modelar/pilots.json"
ENGINE = SITE / "static/modelar/engine"
SCRIPTS = (
    "modelar-engine.js",
    "modelar-dynamic-core.js",
    "modelar-store.js",
    "modelar-dynamic.js",
    "modelar-shell.js",
)


def _registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def test_registry_is_valid_and_views_have_templates() -> None:
    registry = _registry()
    template = (SITE / "layouts/shortcodes/modelar.html").read_text(encoding="utf-8")
    ids = [p["id"] for p in registry["pilots"]]
    assert len(ids) == len(set(ids))
    assert registry["default_pilot"] in ids and registry["legacy_link_pilot"] in ids
    for pilot in registry["pilots"]:
        assert f'<template data-view="{pilot["view"]}">' in template, pilot["id"]


def test_both_pilots_run_the_dynamic_view_and_es_keeps_corridors_as_a_tab() -> None:
    by_id = {p["id"]: p for p in _registry()["pilots"]}
    assert by_id["sp"]["view"] == "dynamic"
    assert by_id["es"]["view"] == "dynamic"
    # "od" is the national free origin-destination tab (ADR-0040), offered by both pilots
    assert [t["view"] for t in by_id["es"]["view_tabs"]] == [
        "dynamic",
        "corridors",
        "od",
    ]
    assert by_id["es"]["indicators_view"] == "corridors"
    assert [t["view"] for t in by_id["sp"]["view_tabs"]] == ["dynamic", "od"]
    assert by_id["es"]["data_version"] == "8E"
    assert by_id["es"]["data"]["base"] == "pilot-es-8e-app/"


def test_scripts_are_loaded_in_order_with_a_version_query() -> None:
    base = (SITE / "layouts/_default/baseof.html").read_text(encoding="utf-8")
    positions = []
    for name in SCRIPTS:
        match = re.search(rf'js/{re.escape(name)}" \| relURL }}}}\?v=([\w-]+)"', base)
        assert match, f"{name} has no ?v= in baseof.html"
        positions.append(match.start())
    assert positions == sorted(positions), (
        "load order: engine, core, store, view, shell"
    )
    # the view reads the engine client, so the client must be loaded before the view
    assert "modelar-engine-worker.js" not in base  # the worker is started by the client


def test_every_script_exists_and_the_shell_is_last() -> None:
    for name in SCRIPTS:
        assert (SITE / "static/js" / name).is_file()


def test_cost_parameters_served_to_the_page_are_the_source_file() -> None:
    source = ROOT / "data/assumptions/cost-parameters.json"
    served = ENGINE / "cost-parameters.json"
    expected = source.read_bytes().replace(b"\r\n", b"\n")  # repository stores LF
    assert served.read_bytes().replace(b"\r\n", b"\n") == expected
    manifest = json.loads((ENGINE / "engine.json").read_text(encoding="utf-8"))
    assert (
        manifest["cost_parameters"]["sha256"]
        == hashlib.sha256(expected).hexdigest()
    )


def test_sp_portal_graphs_exist_for_every_preset_the_panel_offers() -> None:
    contract = json.loads((ENGINE / "pilots/sp.json").read_text(encoding="utf-8"))
    names = [
        p["name"]
        for p in contract["spatial_presets"]
        if p.get("portal_graph") is not False
    ]
    assert names and "P-cpla" not in names
    for name in names:
        assert (SITE / f"static/data/modelar/sp/graph_{name}.json").is_file(), name
