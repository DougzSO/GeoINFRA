"""Isolation between pilots: registry, published data sets and the page scripts."""

import copy
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from geoinfra.pilots import (
    PORTAL_DATA,
    ROOT,
    PilotError,
    get_pilot,
    load_registry,
    runnable_pilot,
    validate_registry,
)

REGISTRY = load_registry()


def folder_text(folder: str) -> str:
    return "".join(
        p.read_text("utf-8")
        for p in sorted((PORTAL_DATA / folder).iterdir())
        if p.suffix in (".json", ".geojson")
    )


def test_registry_is_valid_and_its_folders_exist() -> None:
    assert validate_registry(REGISTRY) == []
    assert [p["id"] for p in REGISTRY["pilots"]] == ["sp", "es"]
    assert (REGISTRY["default_pilot"], REGISTRY["legacy_link_pilot"]) == ("sp", "es")
    for pilot in REGISTRY["pilots"]:
        for folder in pilot["data"].values():
            assert (PORTAL_DATA / folder).is_dir(), folder


def test_es_keeps_the_published_data_sets_it_used_before() -> None:
    assert get_pilot("es")["data"] == {
        "base": "pilot-es-8e-app/",
        "previous": "pilot-es-8d/",
        "shared": "pilot-es/",
    }


def test_a_shared_folder_or_a_broken_default_is_refused() -> None:
    broken = copy.deepcopy(REGISTRY)
    broken["pilots"][0]["data"]["base"] = "pilot-es/"
    broken["default_pilot"] = "xx"
    problems = validate_registry(broken)
    assert any("shared between pilots" in p for p in problems)
    assert any("default_pilot" in p for p in problems)


def test_unknown_pilot_never_falls_back_and_sp_cannot_run_yet() -> None:
    with pytest.raises(PilotError, match="unknown"):
        get_pilot("pr")
    with pytest.raises(PilotError, match="no routing"):
        runnable_pilot("sp")


def test_published_sets_do_not_carry_each_others_identifiers() -> None:
    sp = folder_text(get_pilot("sp")["data"]["base"])
    es = "".join(folder_text(f) for f in get_pilot("es")["data"].values())
    assert "HYP-ES" not in sp and "S_perm" not in sp
    assert "SP-IPR4" not in es


def test_sp_set_matches_the_registry_and_its_own_tables() -> None:
    pilot = get_pilot("sp")
    base = PORTAL_DATA / pilot["data"]["base"]
    meta = json.loads((base / "meta.json").read_text("utf-8"))
    assert (meta["pilot_id"], meta["version"]) == ("sp", pilot["data_version"])
    for layer in meta["layers"]:
        if layer["kind"] != "rings":  # drawn in the page, from no file
            assert (base / layer["file"]).is_file()
    plants = json.loads((base / "plants.geojson").read_text("utf-8"))["features"]
    tables = ROOT / "data/networks/pilot_sp"
    summary = json.loads((tables / "summary.json").read_text("utf-8"))
    assert len(plants) == summary["units"]
    assert len({f["properties"]["plant_id"] for f in plants}) == len(plants)
    ties = json.loads((base / "ties.json").read_text("utf-8"))
    assert set(ties) == {f["properties"]["plant_id"] for f in plants}
    assert meta["trunk_labels"] and meta["rings_km"]
    for column, _ in meta["table"]["columns"]:
        assert column in plants[0]["properties"]


def test_sp_outputs_are_the_ones_recorded_in_the_manifest() -> None:
    manifest = json.loads(
        (ROOT / "data/networks/pilot_sp/manifest.json").read_text("utf-8")
    )
    for name, expected in manifest["outputs"].items():
        data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == expected, name


def test_protected_material_stays_out_of_git() -> None:
    assert "/data/private/" in (ROOT / ".gitignore").read_text("utf-8").split()


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_page_scripts_cache_and_selection() -> None:
    script = Path(__file__).parent / "js" / "pilots.test.cjs"
    result = subprocess.run(
        ["node", "--test", str(script)], capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_every_pilot_explains_the_seven_sections_with_its_own_content() -> None:
    from geoinfra.pilots import EXPLAINER_SECTIONS

    by_id = {p["id"]: p for p in REGISTRY["pilots"]}
    for pilot in by_id.values():
        assert set(EXPLAINER_SECTIONS) <= set(pilot["explainer"])
    broken = json.loads(json.dumps(REGISTRY))
    broken["pilots"][0]["explainer"]["adjustable"] = []
    assert any("adjustable" in p for p in validate_registry(broken))
    # the Espirito Santo text must not borrow Sao Paulo numbers or sources
    es_text = json.dumps(by_id["es"]["explainer"], ensure_ascii=False)
    for sp_only in ("161", "1,87", "OSBRA", "GASBOL", "ANP", "REPLAN"):
        assert sp_only not in es_text
    sp_text = json.dumps(by_id["sp"]["explainer"], ensure_ascii=False)
    for es_only in ("HYP-ES", "UTGC", "Tubarão", "GeoBases-ES", "8E"):
        assert es_only not in sp_text


def test_adjustable_controls_listed_for_es_match_the_page() -> None:
    page = (ROOT / "site/layouts/shortcodes/modelar.html").read_text("utf-8")
    es_text = json.dumps(
        [p for p in REGISTRY["pilots"] if p["id"] == "es"][0]["explainer"][
            "adjustable"
        ],
        ensure_ascii=False,
    )
    for name in ("origin_id", "destination_id", "scenario", "reason"):
        assert f'data-filter="{name}"' in page
    for label in ("Origem", "Destino", "Cenário", "Condicionante"):
        assert label in es_text


@pytest.mark.parametrize("pilot_id", ["sp", "es"])
def test_modes_shown_on_the_page_match_pilot_yaml(pilot_id: str) -> None:
    """Modes listed on the page match pilot.yaml (the source of truth)."""
    import yaml

    declared = yaml.safe_load(
        (ROOT / "data" / "pilots" / pilot_id / "pilot.yaml").read_text("utf-8")
    )["modes"]
    shown = get_pilot(pilot_id)["modes"]
    assert set(shown) == set(declared)
    for mode, spec in declared.items():
        assert shown[mode]["enabled"] is spec["enabled"], mode
        assert shown[mode]["nodes"] == spec["nodes"], mode
        assert shown[mode]["note"], f"{mode}: the page needs a reason/note"
