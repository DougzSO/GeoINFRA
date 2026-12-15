"""Immutable execution records (P1 of docs/architecture/parametrizacao.md).

One folder per execution, holding the frozen inputs, the results and a seal with
the SHA-256 of every file. A folder is created once and never reopened for
writing. The seal detects later changes; it is not a signature and does not stop
someone from rewriting both files and seal.

The engine is passed in as a callable, so this module needs no geo dependency.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import stat
import subprocess
import traceback
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geoinfra.parameters import (
    REGISTRY_PATH,
    ROOT,
    engine_settings,
    resolved_parameters,
    resolved_scenario,
    scenario_policy,
)
from geoinfra.pilots import LEGACY_PILOT_ID, runnable_pilot
from geoinfra.runs import validate_run

STORE = ROOT / "data" / "runs" / "local"  # ignored by Git
PROTECTED = tuple(ROOT / p for p in ("data/networks", "data/raw", "site"))
ENGINE_ID = "geoinfra.least_cost"
METHOD_ID = "vmbe-0.2-screening"
LIMITATIONS = (
    "HYPOTHETICAL routes: uncalibrated weights, no cost, no engineering or legal "
    "validation.",
    "A run holds routing results only: no screening classification, CAR APP or "
    "sensitivity.",
)

# (configuration copy, results folder, scenario, cells) -> routes, metrics, warnings
Engine = Callable[[Path, Path, str, Sequence[int]], Mapping[str, Any]]


def sha256_file(path: Path) -> str:
    """Hash of the exact bytes."""
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sha256_value(value: Any) -> str:
    """Hash of a JSON value, independent of key order and layout."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _relative(path: Path) -> str:
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def source_records(
    paths: Sequence[Path], recorded: Mapping[str, str]
) -> list[dict[str, Any]]:
    """Hash each source and compare with the hash recorded for it, if any."""
    records = []
    for path in paths:
        name = _relative(path)
        found = sha256_file(path) if Path(path).is_file() else None
        expected = recorded.get(name)
        if found is None:
            state = "missing"
        elif expected is None:
            state = "unrecorded"
        else:
            state = "as_recorded" if found == expected else "differs_from_record"
        records.append(
            {"path": name, "sha256": found, "recorded_sha256": expected, "state": state}
        )
    return records


def code_version(files: Sequence[Path]) -> dict[str, Any]:
    """Commit, tree state and hashes of the engine files.

    The file hashes identify the code even when the tree has uncommitted changes.
    """

    def git(*arguments: str) -> str | None:
        try:
            done = subprocess.run(
                ["git", "-C", str(ROOT), *arguments],
                capture_output=True,
                text=True,
                check=True,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout.strip()

    changes = git("status", "--porcelain")
    return {
        "commit": git("rev-parse", "HEAD"),
        "tree_dirty": None if changes is None else bool(changes),
        "files_sha256": {_relative(p): sha256_file(p) for p in files},
    }


def fingerprint(snapshot: Mapping[str, Any]) -> str:
    """Same inputs, same fingerprint: no date, identifier or commit enters."""
    return sha256_value(
        {
            "scenario_id": snapshot["scenario_id"],
            "cells_m": snapshot["cells_m"],
            "configuration_sha256": snapshot["configuration_sha256"],
            "registry_sha256": snapshot["registry_sha256"],
            "sources": [[s["path"], s["sha256"]] for s in snapshot["sources"]],
            "code": snapshot["code"]["files_sha256"],
        }
    )


def _write_json(path: Path, value: Any) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary, path)


def _new_folder(store: Path) -> Path:
    store = Path(store).resolve()
    if any(store.is_relative_to(p) for p in PROTECTED):
        raise ValueError(f"{store}: executions cannot be stored in a reference folder")
    store.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    folder = store / f"{stamp}-{secrets.token_hex(3)}"
    folder.mkdir(exist_ok=False)
    return folder


def _files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.name != "seal.json")


def _seal(folder: Path) -> None:
    files = {p.relative_to(folder).as_posix(): sha256_file(p) for p in _files(folder)}
    _write_json(folder / "seal.json", {"algorithm": "sha256", "files": files})
    for path in (*_files(folder), folder / "seal.json"):
        path.chmod(stat.S_IREAD)


def execute(
    *,
    scenario_id: str,
    configuration_path: Path,
    engine: Engine,
    sources: Callable[[Any], Sequence[Path]],
    code_files: Sequence[Path],
    recorded: Mapping[str, str] | None = None,
    cells: Sequence[int] | None = None,
    store: Path = STORE,
    diagnostic: bool = False,
    environment: Mapping[str, str] | None = None,
    pilot_id: str = LEGACY_PILOT_ID,
) -> tuple[Path, dict[str, Any]]:
    """Run once into a new folder; a failure is recorded, never raised away.

    ``sources`` receives the engine settings and lists the files the run reads.
    A non-operational scenario runs only with ``diagnostic=True``.
    """
    pilot = runnable_pilot(pilot_id)
    policy = scenario_policy(scenario_id)
    if policy["diagnostic_only"] and not diagnostic:
        raise ValueError(f"{scenario_id}: {policy['notice']} Use --diagnostic.")

    original = Path(configuration_path).read_bytes()
    registry_bytes = REGISTRY_PATH.read_bytes()
    folder = _new_folder(store)
    (folder / "inputs").mkdir()
    (folder / "results").mkdir()
    frozen = folder / "inputs" / "configuration.json"
    frozen.write_bytes(original)
    (folder / "inputs" / "parameter-registry.json").write_bytes(registry_bytes)

    now = datetime.now(UTC).isoformat()
    record: dict[str, Any] = {
        "run_id": folder.name,
        "pilot_id": pilot_id,
        "scenario_id": scenario_id,
        "status": "running",
        "created_at": now,
        "scenario_policy": policy,
        "inputs_snapshot": {
            "configuration_source": _relative(configuration_path),
            "configuration_sha256": hashlib.sha256(original).hexdigest(),
        },
        "execution": {
            "engine_id": ENGINE_ID,
            "method_id": METHOD_ID,
            "engine_version": None,
            "started_at": now,
            "finished_at": None,
        },
        "outputs": {"routes": [], "metrics": [], "artifacts": [], "warnings": []},
        "errors": [],
    }
    _write_json(folder / "run.json", record)
    warnings = record["outputs"]["warnings"]
    warnings.extend(LIMITATIONS)
    if policy["diagnostic_only"]:
        warnings.append(policy["notice"])

    try:
        configuration = json.loads(original)
        settings = engine_settings(configuration)
        cells = list(cells or settings.cells)
        if set(cells) - set(settings.cells):
            raise ValueError(f"resolutions available here: {list(settings.cells)}")
        paths = list(sources(settings))
        found = source_records(paths, recorded or {})
        code = code_version(code_files)
        snapshot = {
            "pilot_id": pilot_id,
            "data_version": pilot["data_version"],
            "scenario_id": scenario_id,
            "cells_m": cells,
            "configuration_sha256": record["inputs_snapshot"]["configuration_sha256"],
            "registry_sha256": hashlib.sha256(registry_bytes).hexdigest(),
            "registry_version": json.loads(registry_bytes).get("version"),
            "scenario": resolved_scenario(configuration, scenario_id),
            "parameters": resolved_parameters(configuration),
            "seed": settings.seed,
            "seed_note": "routing is deterministic; the seed applies to sensitivity",
            "sources": found,
            "code": code,
            "environment": dict(environment or {}),
        }
        snapshot["fingerprint"] = fingerprint(snapshot)
        _write_json(folder / "inputs" / "snapshot.json", snapshot)
        record["inputs_snapshot"]["snapshot"] = "inputs/snapshot.json"
        record["inputs_snapshot"]["fingerprint"] = snapshot["fingerprint"]
        record["execution"]["engine_version"] = code["commit"]

        missing = [s["path"] for s in found if s["state"] == "missing"]
        if missing:
            raise FileNotFoundError(f"required sources are absent: {missing}")
        warnings.extend(
            f"source differs from its recorded hash: {s['path']}"
            for s in found
            if s["state"] == "differs_from_record"
        )
        produced = engine(frozen, folder / "results", scenario_id, cells)
        if [s["sha256"] for s in source_records(paths, {})] != [
            s["sha256"] for s in found
        ]:
            raise RuntimeError("a source changed during the execution")
        record["outputs"]["routes"] = list(produced.get("routes", ()))
        record["outputs"]["metrics"] = list(produced.get("metrics", ()))
        warnings.extend(produced.get("warnings", ()))
        record["status"] = "completed"
    except KeyboardInterrupt:
        record["status"] = "cancelled"
        raise
    except Exception as error:  # the diagnosis is the result of a failed run
        record["status"] = "failed"
        record["errors"] = [f"{type(error).__name__}: {error}"]
        (folder / "error.log").write_text(traceback.format_exc(), "utf-8")
    finally:
        record["execution"]["finished_at"] = datetime.now(UTC).isoformat()
        record["outputs"]["artifacts"] = [
            {
                "path": p.relative_to(folder).as_posix(),
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
            }
            for p in _files(folder / "results")
        ]
        _write_json(folder / "run.json", record)
        _seal(folder)
    return folder, record


def verify(folder: Path) -> list[str]:
    """Problems found in a stored execution; empty means it is as sealed."""
    folder = Path(folder)
    try:
        sealed = json.loads((folder / "seal.json").read_text("utf-8"))["files"]
        record = json.loads((folder / "run.json").read_text("utf-8"))
    except (OSError, KeyError, json.JSONDecodeError) as error:
        return [f"unreadable execution: {error}"]
    present = {p.relative_to(folder).as_posix(): p for p in _files(folder)}
    problems = [f"missing file: {n}" for n in sealed if n not in present]
    problems += [f"file added after sealing: {n}" for n in present if n not in sealed]
    problems += [
        f"changed file: {n}"
        for n, path in present.items()
        if n in sealed and sha256_file(path) != sealed[n]
    ]
    problems += validate_run(record)
    problems += [
        f"artifact does not match the seal: {a['path']}"
        for a in record.get("outputs", {}).get("artifacts", [])
        if sealed.get(a["path"]) != a["sha256"]
    ]
    if record.get("run_id") != folder.name:
        problems.append("run_id does not match the folder")
    snapshot_path = folder / "inputs" / "snapshot.json"
    if snapshot_path.is_file():
        try:
            snapshot = json.loads(snapshot_path.read_text("utf-8"))
            if fingerprint(snapshot) != snapshot["fingerprint"]:
                problems.append("snapshot fingerprint does not match its content")
        except (KeyError, json.JSONDecodeError) as error:
            problems.append(f"unreadable snapshot: {error}")
    elif record.get("status") == "completed":
        problems.append("completed execution without a snapshot")
    return problems


def latest_completed(
    scenario_id: str, store: Path = STORE, pilot_id: str = LEGACY_PILOT_ID
) -> Path | None:
    """Newest completed and intact execution; failed ones never replace it."""
    for folder in sorted(Path(store).glob("*"), reverse=True):
        if not (folder / "run.json").is_file() or verify(folder):
            continue
        record = json.loads((folder / "run.json").read_text("utf-8"))
        if (
            record.get("pilot_id", LEGACY_PILOT_ID) == pilot_id
            and record["scenario_id"] == scenario_id
            and record["status"] == "completed"
        ):
            return folder
    return None


# --------------------------------------------------------------------------- #
# Alternative systems (netopt): same folder, snapshot and seal as ``execute``
# --------------------------------------------------------------------------- #
NETOPT_ENGINE_ID = "geoinfra.netopt"
NETOPT_METHOD_ID = "milp-alternatives-0.1"
NETOPT_LIMITATIONS = (
    "Exploratory screening alternatives: not an approved route, a feasibility "
    "claim or an engineering validation.",
    "Cost totals are partial while items are 'não incluído'.",
)


def netopt_code_files() -> list[Path]:
    """Files whose hashes identify the optimisation code of a run."""
    package = ROOT / "src" / "geoinfra"
    names = ("netopt.py", "costs/classes.py", "costs/pipeline.py", "costs/road_rail.py")
    names += ("costs/params.py", "costs/harmonize.py", "costs/registry.py")
    return [package / name for name in names]


def execute_alternatives(
    *,
    pilot_id: str,
    scenario_id: str,
    graph_path: Path,
    road_matrix_path: Path | None,
    pilot_path: Path,
    params: Any,
    rail_matrix_path: Path | None = None,
    geometry_path: Path | None = None,
    configs: Sequence[str] | None = None,
    store: Path = STORE,
    diagnostic: bool = False,
    recorded: Mapping[str, str] | None = None,
    environment: Mapping[str, str] | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Solve the alternative systems once into a new sealed folder (P1).

    ``params`` is a ``geoinfra.netopt.NetoptParams``. The run holds the frozen
    inputs, ``results/alternatives.json`` (levels 1 and 2, seal, warnings) and
    one GeoJSON of the used edges per alternative. A failure is recorded.
    """
    from geoinfra import netopt  # local: execution stays free of solver imports
    from geoinfra.pilots import get_pilot

    get_pilot(pilot_id)  # an unknown pilot never falls back to another one
    policy = scenario_policy(scenario_id)
    if policy["diagnostic_only"] and not diagnostic:
        raise ValueError(f"{scenario_id}: {policy['notice']} Use --diagnostic.")

    folder = _new_folder(store)
    inputs = folder / "inputs"
    (folder / "results").mkdir()
    inputs.mkdir()
    named = {
        "graph.json": graph_path,
        "road-matrix.json": road_matrix_path,
        "rail-matrix.json": rail_matrix_path,
        "edge-geometry.geojson": geometry_path,
        "pilot.yaml": pilot_path,
    }
    frozen: dict[str, Path] = {}
    parameters = params.to_dict()
    _write_json(inputs / "netopt-parameters.json", parameters)
    params_hash = params.params_hash()

    now = datetime.now(UTC).isoformat()
    record: dict[str, Any] = {
        "run_id": folder.name,
        "pilot_id": pilot_id,
        "scenario_id": scenario_id,
        "status": "running",
        "created_at": now,
        "scenario_policy": policy,
        "inputs_snapshot": {
            "configuration_source": "inputs/netopt-parameters.json",
            "configuration_sha256": params_hash,
        },
        "execution": {
            "engine_id": NETOPT_ENGINE_ID,
            "method_id": NETOPT_METHOD_ID,
            "engine_version": None,
            "started_at": now,
            "finished_at": None,
        },
        "outputs": {"routes": [], "metrics": [], "artifacts": [], "warnings": []},
        "errors": [],
    }
    _write_json(folder / "run.json", record)
    warnings = record["outputs"]["warnings"]
    warnings.extend(NETOPT_LIMITATIONS)
    try:
        for name, source in named.items():
            if source is not None:
                frozen[name] = Path(source)
        missing_inputs = [str(p) for p in frozen.values() if not p.is_file()]
        if missing_inputs:
            raise FileNotFoundError(f"required inputs are absent: {missing_inputs}")
        for name, source in frozen.items():
            (inputs / name).write_bytes(source.read_bytes())
        paths = list(frozen.values())
        found = source_records(paths, recorded or {})
        code = code_version(netopt_code_files())
        snapshot = {
            "kind": "netopt",
            "pilot_id": pilot_id,
            "scenario_id": scenario_id,
            "cells_m": [],  # not a grid run; kept so that verify() recomputes it
            "configuration_sha256": params_hash,
            "registry_sha256": sha256_file(pilot_path),  # the pilot contract
            "registry_version": None,
            "parameters": parameters,
            "configurations": list(configs) if configs else None,
            "sources": found,
            "code": code,
            "environment": dict(environment or {}),
        }
        snapshot["fingerprint"] = fingerprint(snapshot)
        _write_json(inputs / "snapshot.json", snapshot)
        record["inputs_snapshot"]["snapshot"] = "inputs/snapshot.json"
        record["inputs_snapshot"]["fingerprint"] = snapshot["fingerprint"]
        record["execution"]["engine_version"] = code["commit"]
        missing = [s["path"] for s in found if s["state"] == "missing"]
        if missing:
            raise FileNotFoundError(f"required inputs are absent: {missing}")
        warnings.extend(
            f"input differs from its recorded hash: {s['path']}"
            for s in found
            if s["state"] == "differs_from_record"
        )

        def load(path: Path | None) -> Any:
            return None if path is None else json.loads(Path(path).read_text("utf-8"))

        geometry = load(geometry_path)
        outcome = netopt.alternatives(
            load(graph_path),
            load(road_matrix_path),
            params,
            netopt.load_pilot(pilot_path),
            rail_matrix=load(rail_matrix_path),
            edge_geometry=None
            if geometry is None
            else netopt.edge_geometry_from_geojson(geometry),
            run_id=folder.name,
            configs=configs,
        )
        for alternative in outcome["alternatives"]:
            name = f"alternative-{alternative['id']}-edges.geojson"
            _write_json(folder / "results" / name, alternative.pop("geojson"))
            alternative["geojson_file"] = name
        _write_json(folder / "results" / "alternatives.json", outcome)
        record["outputs"]["metrics"] = [
            {
                "alternative": a["id"],
                "name": a["name"],
                "status": a["status"],
                "total_cost": a["level1"].get("objective", {}).get("total"),
                "currency": a["level1"].get("objective", {}).get("currency"),
                "delivered_kt_per_year": a["level1"].get("delivered_kt_per_year"),
                "balance_closed": a["balance"].get("closed"),
                "selo": a["seal"]["selo"],
            }
            for a in outcome["alternatives"]
        ]
        warnings.extend(outcome["warnings"])
        record["status"] = "completed"
    except KeyboardInterrupt:
        record["status"] = "cancelled"
        raise
    except Exception as error:  # the diagnosis is the result of a failed run
        record["status"] = "failed"
        record["errors"] = [f"{type(error).__name__}: {error}"]
        (folder / "error.log").write_text(traceback.format_exc(), "utf-8")
    finally:
        record["execution"]["finished_at"] = datetime.now(UTC).isoformat()
        record["outputs"]["artifacts"] = [
            {
                "path": p.relative_to(folder).as_posix(),
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
            }
            for p in _files(folder / "results")
        ]
        _write_json(folder / "run.json", record)
        _seal(folder)
    return folder, record
