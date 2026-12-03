from geoinfra.provenance import validate_parameter_record


def test_parameter_record_with_traceability_fields_is_valid() -> None:
    record = {
        "parameter_id": "example-parameter",
        "name": "Example parameter",
        "value": 1.0,
        "unit": "example-unit",
        "source_id": "source-001",
        "reference_year": 2025,
        "geography": "Brazil",
        "technology": "not-specified",
        "currency": None,
    }
    assert validate_parameter_record(record) == []


def test_missing_source_is_rejected() -> None:
    record = {
        "parameter_id": "x",
        "name": "x",
        "value": 1.0,
        "unit": "u",
        "reference_year": 2025,
        "geography": "Brazil",
        "technology": "x",
    }
    assert "source_id is required." in validate_parameter_record(record)
