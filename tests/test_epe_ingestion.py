from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from geoinfra.catalog import load_catalog
from geoinfra.epe_ingestion import (
    EPE_LAYER_ID,
    EPEIngestionError,
    LicenseNotConfirmedError,
    assets_from_feature_collection,
    fetch_epe_assets,
)
from geoinfra.geospatial_assets import (
    build_catalog_entities,
    load_asset_collection,
    validate_asset_collection,
    write_asset_collection,
)
from geoinfra.ingestion import IngestionScope, LicenseStatus, assess_license

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "site" / "data" / "catalog" / "sources.yaml"
SYNTHETIC_LICENSE_URL = "https://example.org/synthetic-license"


def _epe_layer(*, licensed: bool = True):
    catalog = load_catalog(CATALOG_PATH)
    _, layers = build_catalog_entities(catalog)
    layer = layers[EPE_LAYER_ID]
    if not licensed:
        return layer
    metadata = dict(layer.catalog_metadata)
    metadata["license_evidence_url"] = SYNTHETIC_LICENSE_URL
    metadata["processing_authorized"] = True
    metadata["local_materialization_authorized"] = True
    metadata["redistribution_authorized"] = True
    return replace(
        layer,
        license="Synthetic test license; not an EPE term.",
        catalog_metadata=metadata,
    )


def _feature_collection(
    ids: tuple[Any, ...] = (21, 22, 23),
) -> dict[str, Any]:
    geometries = (
        {"type": "LineString", "coordinates": [[-46.6, -23.5], [-46.5, -23.4]]},
        {
            "type": "MultiLineString",
            "coordinates": [
                [[-47.0, -22.0], [-46.9, -21.9]],
                [[-46.8, -21.8], [-46.7, -21.7]],
            ],
        },
        None,
    )
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "OBJECTID_1": native_id,
                    "Nome_Dut_1": f"Synthetic pipeline {index}",
                    "P_Max_Op": None if index == 1 else "75",
                    "Original Attribute": "preserved",
                },
                "geometry": geometries[index - 1],
            }
            for index, native_id in enumerate(ids, start=1)
        ],
    }


def _ingest(payload: dict[str, Any]):
    return assets_from_feature_collection(
        payload,
        _epe_layer(),
        acquired_at="2026-12-04",
    )


def test_epe_license_gate_stops_before_feature_query(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    layer = _epe_layer(licensed=False)
    calls: list[str] = []
    metadata = {
        "geometryType": "esriGeometryPolyline",
        "sourceSpatialReference": {"wkid": 4674},
        "fields": [{"name": "OBJECTID_1", "type": "esriFieldTypeOID"}],
        "indexes": [{"fields": "OBJECTID_1", "isUnique": True}],
        "maxRecordCount": 2000,
        "licenseInfo": "",
    }

    def fake_request(url: str, params: dict[str, Any]) -> dict[str, Any]:
        calls.append(url)
        return metadata

    monkeypatch.setattr("geoinfra.epe_ingestion._request_json", fake_request)

    with pytest.raises(LicenseNotConfirmedError, match="license_not_confirmed"):
        fetch_epe_assets(layer)

    assert calls == []
    with pytest.raises(LicenseNotConfirmedError):
        assets_from_feature_collection(
            _feature_collection(),
            layer,
            acquired_at="2026-12-04",
        )


def test_epe_license_assessment_requires_scope_specific_permissions() -> None:
    layer = _epe_layer()
    metadata = dict(layer.catalog_metadata)
    metadata["redistribution_authorized"] = False
    layer = replace(layer, catalog_metadata=metadata)

    local_decision = assess_license(layer, IngestionScope.LOCAL_MATERIALIZATION)
    redistribution_decision = assess_license(layer, IngestionScope.REDISTRIBUTION)

    assert local_decision.status == LicenseStatus.LICENSE_CONFIRMED
    assert redistribution_decision.status == LicenseStatus.REDISTRIBUTION_NOT_AUTHORIZED


def test_ingestion_preserves_attributes_identity_crs_and_serialization(
    tmp_path: Path,
) -> None:
    payload = _feature_collection()
    assets, report = _ingest(payload)
    layer = _epe_layer()
    sources, layers = build_catalog_entities(load_catalog(CATALOG_PATH))
    repeated_assets, _ = assets_from_feature_collection(
        payload,
        layer,
        acquired_at="2026-12-04",
    )

    assert report.features_read == 3
    assert report.assets_created == 3
    assert report.null_geometries == 1
    assert assets[0].identity_status == "stable"
    assert assets[0].native_id_field == "OBJECTID_1"
    assert assets[0].source_attributes == payload["features"][0]["properties"]
    assert assets[0].normalized_attributes == {}
    assert assets[0].source_crs == "EPSG:4674"
    assert assets[0].geometry_crs == "EPSG:4326"
    assert assets[0].geometry_transformation is not None
    assert assets[2].geometry is None
    assert assets[2].geometry_reference is not None
    assert assets[2].quality.geometry_status == "null"
    assert repeated_assets == assets
    assert validate_asset_collection(assets, sources, layers) == []

    output = tmp_path / "synthetic-materialized-assets.json"
    write_asset_collection(
        output,
        assets,
        record_type="materialized_asset_collection",
    )
    serialized = json.loads(output.read_text(encoding="utf-8"))
    assert serialized["record_type"] == "materialized_asset_collection"
    assert load_asset_collection(output) == assets


def test_ingestion_refuses_missing_and_duplicate_native_ids() -> None:
    payload = _feature_collection(ids=(21, 21, None))

    with pytest.raises(EPEIngestionError) as error:
        _ingest(payload)

    assert error.value.report.features_read == 3
    assert error.value.report.missing_native_ids == 1
    assert error.value.report.duplicate_native_ids == 1
    assert error.value.report.assets_created == 0


def test_ingestion_refuses_structurally_invalid_geometry() -> None:
    payload = _feature_collection(ids=(21,))
    payload["features"][0]["geometry"] = {
        "type": "LineString",
        "coordinates": [[-46.6, -23.5]],
    }

    with pytest.raises(EPEIngestionError) as error:
        _ingest(payload)

    assert error.value.report.invalid_geometries == 1
    assert error.value.report.assets_created == 0
