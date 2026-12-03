from geoinfra.runs import validate_run


def sample_run() -> dict:
    return {
        "run_id": "run-test-001",
        "scenario_id": "scn-test-001",
        "status": "not_executed",
        "created_at": "2026-12-03T00:00:00Z",
        "inputs_snapshot": {"scenario_id": "scn-test-001"},
        "execution": {
            "engine_id": None,
            "method_id": None,
            "engine_version": None,
        },
        "outputs": {
            "routes": [],
            "metrics": [],
            "artifacts": [],
            "warnings": ["No execution has been performed."],
        },
    }


def test_not_executed_run_is_structurally_valid() -> None:
    assert validate_run(sample_run()) == []


def test_not_executed_run_cannot_contain_results() -> None:
    payload = sample_run()
    payload["outputs"]["routes"] = [{"route_id": "fake-route"}]
    assert any("cannot contain" in item for item in validate_run(payload))


def test_completed_run_requires_engine_and_method() -> None:
    payload = sample_run()
    payload["status"] = "completed"
    assert any("engine_id and method_id" in item for item in validate_run(payload))


def test_invalid_status_is_rejected() -> None:
    payload = sample_run()
    payload["status"] = "unknown"
    assert any("status must be one of" in item for item in validate_run(payload))
