"""Parity: the browser engine (Pyodide, Node) against native Python.

Each case runs ``geoinfra.engine.run_json`` natively and inside Pyodide with the
built wheel, and every number must agree within 1e-9 (relative). Wall-clock fields
are the only ones left out. The exception is a configuration listed in a case's
``summary_configs`` (c, ADR-0034): its MILP has co-optimal networks, so two HiGHS builds
may pick different ones within the gap; there status, delivered kt, balance and the
objective (1e-5) must agree, not the edge-by-edge result. Needs Node and
``npm ci`` in ``tests/parity``; without
them the test is skipped, unless ``GEOINFRA_REQUIRE_PARITY=1`` (CI), which fails.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("scipy")
ROOT = Path(__file__).resolve().parents[1]
PARITY = ROOT / "tests" / "parity"
sys.path.insert(0, str(ROOT / "scripts"))
import build_modelar_engine as build_engine  # noqa: E402

from geoinfra import engine  # noqa: E402

SPEC = json.loads((PARITY / "cases.json").read_text(encoding="utf-8"))
CASES = SPEC["cases"]
REL = SPEC["tolerance_relative"]
FLOOR = SPEC["tolerance_absolute_floor"]
DATA = ROOT / "site" / "static" / "data" / "modelar"


def _skip_or_fail(reason: str) -> None:
    if os.environ.get("GEOINFRA_REQUIRE_PARITY") == "1":
        pytest.fail(reason)
    pytest.skip(reason)


def compare(a: Any, b: Any, path: str, stats: dict[str, Any]) -> list[str]:
    """Differences between two JSON values; numbers by relative difference."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None:
        return [] if a == b else [f"{path}: {a!r} != {b!r}"]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        scale = max(abs(a), abs(b))
        diff = abs(a - b)
        if diff <= FLOOR:
            return []
        rel = diff / scale
        stats["max_rel"] = max(stats["max_rel"], rel)
        stats["numbers"] += 1
        return [] if rel <= REL else [f"{path}: {a!r} vs {b!r} (rel {rel:.3e})"]
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return [f"{path}: keys differ {sorted(set(a) ^ set(b))}"]
        found: list[str] = []
        for key in a:
            found += compare(a[key], b[key], f"{path}/{key}", stats)
        return found
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} != {len(b)}"]
        found = []
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            found += compare(x, y, f"{path}[{i}]", stats)
        return found
    return [] if a == b else [f"{path}: {a!r} != {b!r}"]


@pytest.fixture(scope="module")
def pyodide_results(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    node = shutil.which("node")
    if node is None:
        _skip_or_fail("node is not installed")
    if not (PARITY / "node_modules" / "pyodide").is_dir():
        _skip_or_fail("run `npm ci` in tests/parity first")
    work = tmp_path_factory.mktemp("parity")
    engine_dir = work / "engine"
    build_engine.build(engine_dir)
    out = work / "out"
    done = subprocess.run(
        [
            node,
            "run_pyodide.mjs",
            str(PARITY / "cases.json"),
            str(engine_dir),
            str(out),
        ],
        cwd=PARITY,
        capture_output=True,
        text=True,
        timeout=1500,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    results = {
        c["id"]: json.loads((out / f"{c['id']}.json").read_text("utf-8")) for c in CASES
    }
    results["_timings"] = json.loads((out / "_timings.json").read_text("utf-8"))
    results["_engine_dir"] = engine_dir
    return results


def _native(case: dict[str, Any], engine_dir: Path) -> dict[str, Any]:
    import yaml

    contract = yaml.safe_load(
        (ROOT / f"data/pilots/{case['pilot']}/pilot.yaml").read_text("utf-8")
    )
    base = DATA / case["pilot"]
    graph = (base / f"graph_{case['preset']}.json").read_text(encoding="utf-8")
    matrix_file = base / f"road_matrix_{case['preset']}.json"
    text = engine.run_json(
        json.dumps(contract),
        graph,
        matrix_file.read_text(encoding="utf-8") if matrix_file.exists() else None,
        json.dumps(case["options"]),
        json.dumps(case["configs"]),
        require_portal=not case.get("harness_only", False),  # b is outside ADR-0030
    )
    return json.loads(text)


def _check_summaries(
    native: dict[str, Any], browser: dict[str, Any], configs: set[str], label: str
) -> None:
    by_id = {a["id"]: a for a in browser["alternatives"]}
    for alt in native["alternatives"]:
        if alt["id"] not in configs:
            continue
        other = by_id[alt["id"]]
        where = f"{label}/{alt['id']}"
        assert alt["status"] == other["status"], where
        assert alt["balance"]["closed"] == other["balance"]["closed"], where
        one, two = alt["level1"], other["level1"]
        assert one["delivered_kt_per_year"] == pytest.approx(
            two["delivered_kt_per_year"], rel=1e-9
        ), where
        assert one["objective"]["total"] == pytest.approx(
            two["objective"]["total"], rel=1e-5
        ), where


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_pyodide_matches_native(
    case: dict[str, Any], pyodide_results: dict[str, Any]
) -> None:
    native = engine.without_volatile(_native(case, pyodide_results["_engine_dir"]))
    browser = engine.without_volatile(pyodide_results[case["id"]])
    summary = set(case.get("summary_configs", []))
    if summary:
        _check_summaries(native, browser, summary, case["id"])
        for doc in (native, browser):
            doc["alternatives"] = [
                a for a in doc["alternatives"] if a["id"] not in summary
            ]
    stats = {"max_rel": 0.0, "numbers": 0}
    differences = compare(native, browser, case["id"], stats)
    print(f"{case['id']}: numbers={stats['numbers']} max_rel={stats['max_rel']:.3e}")
    assert not differences, "\n".join(differences[:15])
    assert math.isfinite(stats["max_rel"])
    assert summary or native["alternatives"]  # at least one alternative


def test_shared_networks_solve_after_the_engine_loads(
    pyodide_results: dict[str, Any],
) -> None:
    """ADR-0028: b solves in under two seconds once Pyodide is loaded. ADR-0034: c
    (ramais + trunk on the right of way) is larger; it must be optimal and finish
    within a generous bound, and its time is recorded, not promised."""
    timings = pyodide_results["_timings"]
    print(f"engine load: {timings['load']}")
    t = timings["cases"]["sp-W1-ibge-b"]
    print(f"sp-W1-ibge-b: {t}")
    assert t["solve_ms"] < 2000, t
    assert pyodide_results["sp-W1-ibge-b"]["alternatives"][0]["status"] == "optimal"
    for case in ("sp-W1-ibge-bc", "sp-W1-ibge-bc-reduction"):
        t = timings["cases"][case]
        print(f"{case}: {t}")
        assert t["solve_ms"] < 90000, (case, t)
        statuses = {a["id"]: a["status"] for a in pyodide_results[case]["alternatives"]}
        assert statuses == {"b": "optimal", "c": "optimal"}
