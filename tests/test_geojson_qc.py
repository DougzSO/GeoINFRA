from geoinfra.geojson_qc import audit_feature_collection


def feature(object_id: int, coordinates: list[list[int | float]]) -> dict:
    return {
        "type": "Feature",
        "properties": {
            "OBJECTID": object_id,
            "Nome_Dut_1": f"Duto {object_id}",
            "Categoria": "Existente",
        },
        "geometry": {"type": "LineString", "coordinates": coordinates},
    }


def test_valid_line_feature_collection_passes() -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [feature(1, [[-45, -20], [-44, -21]])],
    }
    report = audit_feature_collection(payload)
    assert report["status"] == "passed"
    assert report["features_total"] == 1
    assert report["coordinate_pairs"] == 2


def test_invalid_coordinate_bounds_are_reported() -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [feature(1, [[250, -20], [-44, -21]])],
    }
    report = audit_feature_collection(payload)
    assert report["invalid_coordinate_pairs"] == 1
    assert report["status"] == "issues_found"


def test_duplicate_feature_ids_are_reported() -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            feature(1, [[-45, -20], [-44, -21]]),
            feature(1, [[-43, -20], [-42, -21]]),
        ],
    }
    report = audit_feature_collection(payload)
    assert report["duplicate_feature_ids"] == ["1"]


def test_wrong_root_type_returns_invalid_status() -> None:
    report = audit_feature_collection({"type": "Feature", "geometry": None})
    assert report["status"] == "invalid"
