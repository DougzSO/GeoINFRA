from geoinfra.scenarios import validate_scenario


def draft_payload() -> dict:
    return {
        "schema_version": "1.0",
        "scenario_id": "draft-001",
        "title": "Draft scenario",
        "status": "draft",
        "fluid": {
            "phase": "unspecified",
            "composition_basis": "mole_fraction",
            "components": [],
            "flow_rate": {"value": None, "unit": "t/year"},
        },
        "origin": {"label": "", "node_id": None},
        "destination": {"label": "", "node_id": None},
        "candidate_modes": [],
        "constraints": [],
        "assumptions": [],
        "evidence": [],
    }


def test_incomplete_draft_is_structurally_valid() -> None:
    assert validate_scenario(draft_payload()) == []


def test_fraction_sum_is_checked_when_all_fractions_are_present() -> None:
    payload = draft_payload()
    payload["fluid"]["components"] = [
        {"name": "CO2", "fraction": 0.8},
        {"name": "N2", "fraction": 0.1},
    ]
    assert any("sum to 1.0" in error for error in validate_scenario(payload))


def test_ready_scenario_requires_evidence_and_core_inputs() -> None:
    payload = draft_payload()
    payload["status"] = "ready_for_evaluation"
    errors = validate_scenario(payload)
    assert any("evidence reference" in error for error in errors)
    assert any("origin.label" in error for error in errors)
    assert any("flow_rate.value" in error for error in errors)


def test_invalid_phase_type_returns_validation_error() -> None:
    payload = draft_payload()
    payload["fluid"]["phase"] = ["unexpected"]
    assert any("fluid.phase" in error for error in validate_scenario(payload))
