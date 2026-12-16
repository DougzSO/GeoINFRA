"""The browser engine wheel imports without YAML, requests or the full package."""

import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("scipy")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_modelar_engine as build_engine  # noqa: E402

PROBE = """
import sys, zipfile
sys.path.insert(0, sys.argv[1])
import geoinfra, geoinfra.netopt as n, geoinfra.costs as c, geoinfra.pilot_reader as r
assert geoinfra.__file__.startswith(sys.argv[1]), geoinfra.__file__
assert 'yaml' not in sys.modules and 'requests' not in sys.modules
assert 'geoinfra.execution' not in sys.modules
assert c.load_params()
import geoinfra.parameters as p
assert p.load_registry_document()
print('ok')
"""


def test_wheel_is_deterministic_and_self_contained(tmp_path: Path) -> None:
    first = build_engine.build(tmp_path / "a").read_bytes()
    second = build_engine.build(tmp_path / "b").read_bytes()
    assert first == second
    wheel = (
        tmp_path / "a" / f"{build_engine.DIST}-{build_engine.VERSION}-py3-none-any.whl"
    )
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(wheel) as archive:
        archive.extractall(unpacked)
        names = archive.namelist()
    assert "geoinfra/execution.py" not in names
    assert not any(n.endswith((".geojson", ".csv")) for n in names)
    result = subprocess.run(
        [sys.executable, "-I", "-c", PROBE, str(unpacked)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_only_run_in_portal_pilots_are_compiled(tmp_path: Path) -> None:
    import json

    import yaml

    from geoinfra.pilot_reader import PilotReadError, read_pilot

    build_engine.build(tmp_path)
    manifest = json.loads((tmp_path / "engine.json").read_text(encoding="utf-8"))
    for source in (ROOT / "data" / "pilots").glob("*/pilot.yaml"):
        document = yaml.safe_load(source.read_text(encoding="utf-8"))
        pilot_id = document["pilot_id"]
        compiled = tmp_path / "pilots" / f"{pilot_id}.json"
        if document["run_in_portal"] is True:
            assert pilot_id in manifest["pilots"]["compiled"]
            assert read_pilot(compiled.read_text(encoding="utf-8")) == document
        else:
            assert not compiled.exists()
            assert pilot_id in manifest["pilots"]["blocked"]
            with pytest.raises(PilotReadError):
                read_pilot(document)


def test_engine_runs_a_small_sp_preset_and_refuses_unknown_options(
    tmp_path: Path,
) -> None:
    import json

    from geoinfra import engine, netopt

    manifest_dir = tmp_path / "out"
    build_engine.build(manifest_dir)
    pilot = (manifest_dir / "pilots" / "sp.json").read_text(encoding="utf-8")
    base = ROOT / "site" / "static" / "data" / "modelar" / "sp"
    graph = (base / "graph_W2-ibge-sensitivity-r2.json").read_text(encoding="utf-8")
    matrix = (base / "road_matrix_W2-ibge-sensitivity-r2.json").read_text("utf-8")
    text = engine.run_json(pilot, graph, matrix, '{"time_limit_s": 10}', '["a"]')
    assert [a["status"] for a in json.loads(text)["alternatives"]] == ["optimal"]
    with pytest.raises(netopt.NetoptError):
        engine.run_json(pilot, graph, matrix, '{"capex": 1}', '["a"]')


def test_es_in_portal_runs_a_to_e_with_a_fixed_notice(
    tmp_path: Path,
) -> None:
    import json

    from geoinfra import engine, netopt

    build_engine.build(tmp_path)
    pilot = (tmp_path / "pilots" / "es.json").read_text(encoding="utf-8")
    base = ROOT / "site" / "static" / "data" / "modelar" / "es"
    graph = (base / "graph_corridors-8E.json").read_text(encoding="utf-8")
    matrix = (base / "road_matrix_corridors-8E.json").read_text(encoding="utf-8")
    result = json.loads(engine.run_json(pilot, graph, matrix, None, None))
    # ADR-0036: the reference network and the road matrix are declared, so a to e run
    assert [a["id"] for a in result["alternatives"]] == ["a", "b", "c", "d", "e"]
    assert {a["status"] for a in result["alternatives"]} <= {
        "optimal",
        "feasible_not_proven",
    }
    assert result["portal_notice"].startswith("HYPOTHETICAL")
    assert result["warnings"][0] == result["portal_notice"]
    with pytest.raises(netopt.NetoptError, match="not allowed"):
        engine.run_json(pilot, graph, matrix, None, '["a", "z"]')
