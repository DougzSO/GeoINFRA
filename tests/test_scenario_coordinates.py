from geoinfra.scenarios import validate_scenario


def base_scenario() -> dict:
    return {
        "schema_version": "1.0",
        "scenario_id": "scn-coordinate-test",
        "title": "Coordinate test",
        "status": "draft",
        "fluid": {
            "phase": "unspecified",
            "components": [],
            "flow_rate": {"value": None, "unit": "t/year"},
        },
        "origin": {"label": "A"},
        "destination": {"label": "B"},
        "candidate_modes": [],
        "evidence": [],
    }


def test_valid_epsg4326_coordinates_are_accepted() -> None:
    payload = base_scenario()
    payload["origin"]["coordinates"] = {
        "latitude": -19.9,
        "longitude": -43.9,
        "crs": "EPSG:4326",
    }
    errors = validate_scenario(payload)
    assert not any("coordinates." in error for error in errors)


def test_out_of_range_coordinates_are_rejected() -> None:
    payload = base_scenario()
    payload["destination"]["coordinates"] = {
        "latitude": 95,
        "longitude": -43.9,
        "crs": "EPSG:4326",
    }
    errors = validate_scenario(payload)
    assert any("destination.coordinates.latitude" in error for error in errors)


def test_non_epsg4326_coordinate_reference_is_rejected() -> None:
    payload = base_scenario()
    payload["origin"]["coordinates"] = {
        "latitude": -19.9,
        "longitude": -43.9,
        "crs": "EPSG:4674",
    }
    errors = validate_scenario(payload)
    assert any("coordinates.crs must be EPSG:4326" in error for error in errors)
