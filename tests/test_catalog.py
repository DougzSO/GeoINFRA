from pathlib import Path

from geoinfra.catalog import load_catalog, validate_catalog

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "site" / "data" / "catalog" / "sources.yaml"


def test_initial_catalog_has_no_structural_errors() -> None:
    payload = load_catalog(CATALOG_PATH)
    assert validate_catalog(payload) == []


def test_catalog_rejects_duplicate_ids() -> None:
    payload = {
        "sources": [
            {
                "id": "same",
                "title": "A",
                "agency": "Org",
                "endpoint": "https://example.org/a",
                "status": "discovered",
            },
            {
                "id": "same",
                "title": "B",
                "agency": "Org",
                "endpoint": "https://example.org/b",
                "status": "discovered",
            },
        ]
    }
    assert any("ID duplicado" in error for error in validate_catalog(payload))


def test_catalog_maturity_dimensions_are_optional_and_validated() -> None:
    source = {
        "id": "sample",
        "title": "Sample",
        "agency": "Org",
        "endpoint": "https://example.org/service",
        "status": "tested",
    }
    payload = {"sources": [source]}

    assert validate_catalog(payload) == []

    source["metadata_status"] = "partially_inspected"
    source["access_status"] = "http_200"
    source["query_status"] = "feature_sampled"
    source["integration_status"] = "visual"
    source["content_validation_status"] = "sample_reviewed"
    source["operational_validation_status"] = "not_assessed"
    source["test_evidence"] = "One bounded sample was reviewed."
    assert validate_catalog(payload) == []

    source["access_status"] = "validated"
    assert any("access_status invalido" in error for error in validate_catalog(payload))


def test_catalog_record_kinds_and_map_ids_are_validated() -> None:
    record = {
        "id": "map-layer",
        "title": "Map layer",
        "agency": "Org",
        "endpoint": "https://example.org/layer",
        "status": "tested",
        "record_kind": "layer_dataset",
        "map_display_id": "roads",
    }
    portal = {
        "id": "portal",
        "title": "Portal",
        "agency": "Org",
        "endpoint": "https://example.org/",
        "status": "discovered",
        "record_kind": "source_portal",
    }
    payload = {"sources": [record, portal]}
    assert validate_catalog(payload) == []

    portal["record_kind"] = "unknown"
    assert any("record_kind invalido" in error for error in validate_catalog(payload))


def test_catalog_rejects_duplicate_map_display_ids() -> None:
    base = {
        "title": "Map layer",
        "agency": "Org",
        "endpoint": "https://example.org/layer",
        "status": "tested",
        "map_display_id": "roads",
    }
    payload = {
        "sources": [
            {"id": "first", **base},
            {"id": "second", **base},
        ]
    }

    assert any(
        "map_display_id duplicado" in error for error in validate_catalog(payload)
    )
