"""The spatial engine reads the parameters and reproduces 8E (P0).

Skipped without the geo dependencies; route tests also need the local grids.
The full reproduction is ``scripts/reproduce_8e.py``.
"""

import csv
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("geopandas")
pytest.importorskip("pyogrio")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import vmbe_v8e as run  # noqa: E402
from build_hypothetical_corridors import IPR, free_start  # noqa: E402

from geoinfra.parameters import set_parameter  # noqa: E402

needs_data = pytest.mark.skipif(
    not ((run.INTERIM / "classes_500.npz").exists() and IPR.exists()),
    reason="local raw and interim data are not in Git",
)


def test_historical_file_converts_to_the_8e_configuration() -> None:
    assert run.build_parameters() == run.load_parameters()


def test_only_the_reference_configuration_writes_reference_results(tmp_path) -> None:
    changed = set_parameter(run.load_parameters(), "peso.brejo", 20)
    other = tmp_path / "parameters.json"
    other.write_text(json.dumps(changed), "utf-8")
    assert run.run_tag(run.CONFIGURATION) == ""
    assert run.run_tag(other)
    with pytest.raises(SystemExit, match="differs"):
        run.protect(other, run.METRICS, run.METRICS)
    run.protect(other, tmp_path, run.METRICS)


def test_origin_reach_is_applied() -> None:
    cost = np.full((9, 9), np.inf)
    cost[4, 7] = 1.0
    assert free_start(cost, (4, 4), 250, 1000)[0] == (4, 7)
    assert free_start(cost, (4, 4), 250, 500)[0] == (4, 4)


@pytest.fixture(scope="module")
def context() -> "run.Context":
    return run.Context(500)


@needs_data
@pytest.mark.parametrize("name", ["S_ref", "S_coloc"])
def test_500_m_routes_match_the_historical_table(context, name: str) -> None:
    with (run.METRICS / "scenarios.csv").open(encoding="utf-8", newline="") as s:
        saved = {
            r["pair"]: r
            for r in csv.DictReader(s)
            if r["cell_m"] == "500" and r["scenario"] == name
        }
    found = context.route(context.scenario(name))
    assert set(found) == set(saved) and len(found) == 6
    for pair, entry in found.items():
        assert round(entry["line"].length / 1000, 2) == float(saved[pair]["length_km"])
        counts = context.crossing_counts(entry["cells"])
        assert {k: int(saved[pair][k]) for k in counts} == counts


@needs_data
def test_a_weight_changed_in_the_file_changes_the_route(context, tmp_path) -> None:
    changed = set_parameter(run.load_parameters(), "peso.planicie", 60)
    path = tmp_path / "parameters.json"
    path.write_text(json.dumps(changed), "utf-8")
    before = context.route(context.scenario("S_ref"))
    other = run.Context(500, path)
    after = other.route(other.scenario("S_ref"))
    again = other.route(other.scenario("S_ref"))
    assert any(not before[k]["line"].equals(after[k]["line"]) for k in before)
    assert all(after[k]["line"].equals_exact(again[k]["line"], 0) for k in after)


@needs_data
def test_p1_execution_reproduces_8e_without_touching_references(tmp_path) -> None:
    import geoinfra_run

    from geoinfra.execution import execute, sha256_file

    references = [*run.V8E.glob("*.*"), *run.METRICS.glob("*.*")]
    before = {p: sha256_file(p) for p in references}
    folder, record = execute(
        scenario_id="S_ref",
        configuration_path=run.CONFIGURATION,
        engine=geoinfra_run.engine,
        sources=geoinfra_run.grid_files,
        code_files=geoinfra_run.CODE_FILES,
        cells=[500],
        store=tmp_path / "runs",
    )
    assert record["status"] == "completed", record["errors"]
    assert geoinfra_run.compare(folder) == []
    assert {p: sha256_file(p) for p in references} == before
