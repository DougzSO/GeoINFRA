"""Immutability of execution records (P1), with a stand-in engine (no geo libs)."""

import json
import os
import stat
from pathlib import Path

import jsonschema
import pytest

from geoinfra.execution import execute, latest_completed, sha256_file, verify
from geoinfra.parameters import (
    ParameterError,
    scenario_policy,
    set_parameter,
    validate_configuration,
)

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data/networks/pilot_es_hypothetical/v8E/parameters.json"
SCHEMA = json.loads((ROOT / "schemas/run-result.schema.json").read_text("utf-8"))


def stand_in(configuration: Path, results: Path, scenario: str, cells) -> dict:
    """A result that depends only on the frozen configuration."""
    weights = json.loads(configuration.read_text("utf-8"))["scenarios"]["S_ref"]
    rows = [
        {"cell_m": c, "scenario": scenario, "value": weights["penalties"]["brejo"]}
        for c in cells
    ]
    (results / "metrics.json").write_text(json.dumps(rows), "utf-8")
    return {"metrics": rows}


@pytest.fixture
def setup(tmp_path: Path) -> dict:
    configuration = tmp_path / "parameters.json"
    configuration.write_bytes(REFERENCE.read_bytes())
    source = tmp_path / "layer.bin"
    source.write_bytes(b"source")
    return {
        "configuration_path": configuration,
        "store": tmp_path / "runs",
        "sources": lambda settings: [source],
        "code_files": [ROOT / "src/geoinfra/execution.py"],
        "engine": stand_in,
        "scenario_id": "S_ref",
    }


def read(folder: Path, name: str = "run.json") -> dict:
    return json.loads((folder / name).read_text("utf-8"))


def hashes(folder: Path) -> dict[str, str]:
    return {
        p.relative_to(folder).as_posix(): sha256_file(p)
        for p in folder.rglob("*")
        if p.is_file()
    }


def artifacts(record: dict) -> list:
    return [(a["path"], a["sha256"]) for a in record["outputs"]["artifacts"]]


def test_same_inputs_give_two_isolated_runs_with_the_same_hashes(setup) -> None:
    first, a = execute(**setup)
    before = hashes(first)
    second, b = execute(**setup)
    assert first != second and a["run_id"] != b["run_id"]
    assert a["inputs_snapshot"]["fingerprint"] == b["inputs_snapshot"]["fingerprint"]
    assert artifacts(a) == artifacts(b) and artifacts(a)[0][0] == "results/metrics.json"
    assert hashes(first) == before
    assert verify(first) == verify(second) == []


def test_record_follows_the_run_schema_and_holds_the_snapshot(setup) -> None:
    folder, record = execute(**setup)
    jsonschema.validate(read(folder), SCHEMA)
    assert record["status"] == "completed" and record["errors"] == []
    snapshot = read(folder, "inputs/snapshot.json")
    values = {p["id"]: p for p in snapshot["parameters"]}
    assert len(values) == 96
    assert values["peso.brejo"]["unit"] and values["peso.brejo"]["value"] is not None
    assert values["bloqueio.caverna"]["value"] == "bloqueado"
    assert snapshot["scenario"]["block"] == ["A", "B"]
    assert snapshot["configuration_sha256"] == sha256_file(REFERENCE)
    assert snapshot["registry_version"] and snapshot["seed"] == 20261214
    assert snapshot["cells_m"] == [250, 500]
    assert snapshot["sources"][0]["sha256"] and snapshot["code"]["files_sha256"]


def test_a_changed_configuration_does_not_touch_earlier_runs(setup) -> None:
    first, a = execute(**setup)
    before = hashes(first)
    path = setup["configuration_path"]
    changed = set_parameter(json.loads(path.read_text("utf-8")), "peso.brejo", 20)
    path.write_text(json.dumps(changed), "utf-8")
    second, b = execute(**setup)
    assert a["inputs_snapshot"]["fingerprint"] != b["inputs_snapshot"]["fingerprint"]
    assert artifacts(a) != artifacts(b)
    assert hashes(first) == before and verify(first) == []
    frozen = read(first, "inputs/configuration.json")
    assert frozen["scenarios"]["S_ref"]["penalties"]["brejo"] != 20


def test_the_engine_reads_the_frozen_copy(setup) -> None:
    original = setup["configuration_path"]

    def engine(configuration, results, scenario, cells):
        assert configuration != original
        original.write_text("{}", "utf-8")  # an edit while the run is going
        return stand_in(configuration, results, scenario, cells)

    _, record = execute(**{**setup, "engine": engine})
    assert record["status"] == "completed"


def test_a_failure_keeps_its_diagnosis_and_the_last_valid_run(setup) -> None:
    good, _ = execute(**setup)
    before = hashes(good)

    def broken(configuration, results, scenario, cells):
        (results / "partial.csv").write_text("half", "utf-8")
        raise RuntimeError("simulated failure")

    bad, record = execute(**{**setup, "engine": broken})
    assert record["status"] == "failed" and "simulated failure" in record["errors"][0]
    assert "simulated failure" in (bad / "error.log").read_text("utf-8")
    assert latest_completed("S_ref", setup["store"]) == good
    assert hashes(good) == before and verify(bad) == []


def test_invalid_configuration_and_missing_source_are_recorded(setup, tmp_path):
    absent = {**setup, "sources": lambda settings: [tmp_path / "absent.npz"]}
    folder, record = execute(**absent)
    assert record["status"] == "failed" and "absent" in record["errors"][0]
    assert read(folder, "inputs/snapshot.json")["sources"][0]["state"] == "missing"
    setup["configuration_path"].write_text("{}", "utf-8")
    folder, record = execute(**setup)
    assert record["status"] == "failed" and "ParameterError" in record["errors"][0]
    assert verify(folder) == []


def test_an_outdated_source_is_flagged(setup, tmp_path) -> None:
    name = str((tmp_path / "layer.bin").resolve())
    folder, record = execute(**setup, recorded={name: "0" * 64})
    assert read(folder, "inputs/snapshot.json")["sources"][0]["state"] == (
        "differs_from_record"
    )
    assert any("differs" in w for w in record["outputs"]["warnings"])


def test_a_source_changed_during_the_run_fails_it(setup, tmp_path) -> None:
    def engine(*arguments):
        (tmp_path / "layer.bin").write_bytes(b"other")
        return stand_in(*arguments)

    _, record = execute(**{**setup, "engine": engine})
    assert record["status"] == "failed" and "changed during" in record["errors"][0]


def unlock(path: Path) -> None:
    os.chmod(path, stat.S_IREAD | stat.S_IWRITE)


@pytest.mark.parametrize(
    "name",
    ["inputs/configuration.json", "results/metrics.json", "run.json"],
)
def test_later_changes_are_detected(setup, name: str) -> None:
    folder, _ = execute(**setup)
    target = folder / name
    with pytest.raises(PermissionError):
        target.write_text("x", "utf-8")
    unlock(target)
    target.write_bytes(target.read_bytes() + b" ")
    assert f"changed file: {name}" in verify(folder)
    assert latest_completed("S_ref", setup["store"]) is None


def test_added_and_removed_files_are_detected(setup) -> None:
    folder, _ = execute(**setup)
    (folder / "results" / "extra.csv").write_text("x", "utf-8")
    unlock(folder / "results" / "metrics.json")
    (folder / "results" / "metrics.json").unlink()
    problems = verify(folder)
    assert "file added after sealing: results/extra.csv" in problems
    assert "missing file: results/metrics.json" in problems


@pytest.mark.parametrize("folder", ["data/networks/x", "site/static/x", "data/raw/x"])
def test_reference_folders_cannot_hold_runs(setup, folder: str) -> None:
    with pytest.raises(ValueError, match="reference folder"):
        execute(**{**setup, "store": ROOT / folder})
    assert not (ROOT / folder).exists()


def test_s_perm_runs_only_as_a_diagnostic(setup) -> None:
    perm = {**setup, "scenario_id": "S_perm"}
    with pytest.raises(ValueError, match="diagnostic"):
        execute(**perm)
    assert not setup["store"].exists()
    _, record = execute(**perm, diagnostic=True)
    assert record["scenario_policy"]["compliance_evidence"] is False
    assert any("S_perm" in w for w in record["outputs"]["warnings"])


def test_only_s_perm_is_diagnostic_and_no_other_scenario_opens_heritage() -> None:
    configuration = json.loads(REFERENCE.read_text("utf-8"))
    names = configuration["scenarios"]
    assert [n for n in names if scenario_policy(n)["diagnostic_only"]] == ["S_perm"]
    configuration["scenarios"]["S_new"] = {"extends": "S_perm", "penalties": {}}
    with pytest.raises(ParameterError, match="protected"):
        validate_configuration(configuration)


def test_a_run_is_bound_to_its_pilot_and_data_version(setup) -> None:
    folder, record = execute(**setup)
    snapshot = json.loads((folder / "inputs" / "snapshot.json").read_text("utf-8"))
    assert record["pilot_id"] == snapshot["pilot_id"] == "es"
    assert snapshot["data_version"] == "8E"
    scenario, store = setup["scenario_id"], setup["store"]
    assert latest_completed(scenario, store, "es") == folder
    assert latest_completed(scenario, store, "sp") is None


def test_a_pilot_without_routing_inputs_is_refused_before_writing(setup) -> None:
    with pytest.raises(ValueError, match="no routing"):
        execute(**setup, pilot_id="sp")
    assert not setup["store"].exists()
