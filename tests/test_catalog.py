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