import json

from geoinfra.scenarios import load_scenario


def test_load_scenario_accepts_browser_exported_json(tmp_path) -> None:
    payload = {
        "schema_version": "1.0",
        "scenario_id": "scn-json-test",
        "title": "JSON test",
        "status": "draft",
        "fluid": {"phase": "unspecified"},
        "origin": {"label": "A"},
        "destination": {"label": "B"},
        "candidate_modes": [],
        "evidence": [],
    }
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert load_scenario(path)["scenario_id"] == "scn-json-test"
