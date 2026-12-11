from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from geoinfra import cli
from geoinfra.catalog import load_catalog
from geoinfra.cli import build_parser
from geoinfra.epe_ingestion import EPE_LAYER_ID, EPE_SOURCE_ID
from geoinfra.geospatial_assets import (
    LayerDataset,
    Source,
    asset_collection_to_dict,
    build_catalog_entities,
    load_asset_collection,
    write_asset_collection,
)
from geoinfra.ingestion import (
    AssetFieldMapping,
    AssetIngestionError,
    IngestionBlockedError,
    IngestionScope,
    LicenseNotConfirmedError,
    LicenseStatus,
    assess_license,
    ingest_feature_collection,
    load_authorized_geojson,
)

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_LICENSE_URL = "https://example.org/synthetic-license"


def _registry(*, permissions: dict[str, Any] | None = None):
    payload = load_catalog(ROOT / "site" / "data" / "catalog" / "sources.yaml")
    sources, layers = build_catalog_entities(payload)
    layer = layers[EPE_LAYER_ID]
    metadata = dict(layer.catalog_metadata)
    if permissions is not None:
        metadata.update(permissions)
        metadata["license_evidence_url"] = SYNTHETIC_LICENSE_URL
        layer = replace(
            layer,
            license="Synthetic test license; not an EPE term.",
            catalog_metadata=metadata,
        )
    return sources[EPE_SOURCE_ID], layer


def _authorized_layer(
    *,
    redistribution_authorized: bool = True,
) -> tuple[Source, LayerDataset]:
    return _registry(
        permissions={
            "processing_authorized": True,
            "local_materialization_authorized": True,
            "redistribution_authorized": redistribution_authorized,
        }
    )


def _mapping() -> AssetFieldMapping:
    return AssetFieldMapping(
        native_id_field="OBJECTID_1",
        asset_type="pipeline_segment",
        geometry_crs="EPSG:4326",
        name_field="Nome_Dut_1",
        geometry_transformation_method="Synthetic test transformation.",
        evidence=("Synthetic fixture only; not source data.",),
        limitations=("Synthetic fixture; not a real asset.",),
    )


def _fixture(ids: tuple[Any, ...] = (101, 102)) -> dict[str, Any]:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "OBJECTID_1": native_id,
                    "Nome_Dut_1": f"Synthetic asset {index}",
                    "original_field": f"value-{index}",
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [-46.6 + index * 0.1, -23.5],
                        [-46.5 + index * 0.1, -23.4],
                    ],
                },
            }
            for index, native_id in enumerate(ids, start=1)
        ],
    }


def _ingest(payload: dict[str, Any]):
    source, layer = _authorized_layer()
    return ingest_feature_collection(
        payload,
        source,
        layer,
        _mapping(),
        acquired_at="2026-12-04",
    )


def test_license_gate_precedes_local_file_read(tmp_path: Path) -> None:
    _, layer = _registry()
    missing_file = tmp_path / "not-read.geojson"

    with pytest.raises(LicenseNotConfirmedError) as error:
        load_authorized_geojson(
            missing_file,
            layer,
            IngestionScope.LOCAL_MATERIALIZATION,
        )

    assert error.value.report.ingestion_status == "ingestion_blocked"
    assert error.value.report.license_status == "license_not_confirmed"
    assert not missing_file.exists()


def test_processing_and_local_materialization_permissions_are_distinct() -> None:
    _, layer = _registry(
        permissions={
            "processing_authorized": True,
            "local_materialization_authorized": False,
            "redistribution_authorized": False,
        }
    )

    assert (
        assess_license(layer, IngestionScope.PROCESSING).status
        == LicenseStatus.LICENSE_CONFIRMED
    )
    with pytest.raises(IngestionBlockedError) as error:
        load_authorized_geojson(
            Path("unused.geojson"),
            layer,
            IngestionScope.LOCAL_MATERIALIZATION,
        )
    assert error.value.decision.status == LicenseStatus.PROCESSING_NOT_AUTHORIZED


def test_redistribution_is_blocked_while_local_materialization_is_allowed() -> None:
    _, layer = _authorized_layer(redistribution_authorized=False)

    assert (
        assess_license(layer, IngestionScope.LOCAL_MATERIALIZATION).status
        == LicenseStatus.LICENSE_CONFIRMED
    )
    decision = assess_license(layer, IngestionScope.REDISTRIBUTION)
    assert decision.status == LicenseStatus.REDISTRIBUTION_NOT_AUTHORIZED


def test_shared_ingestion_preserves_source_data_and_is_reproducible(
    tmp_path: Path,
) -> None:
    source, layer = _authorized_layer()
    payload = _fixture()
    source_file = tmp_path / "synthetic-fixture.geojson"
    source_file.write_text(json.dumps(payload), encoding="utf-8")
    loaded = load_authorized_geojson(
        source_file,
        layer,
        IngestionScope.LOCAL_MATERIALIZATION,
    )

    assets, report = ingest_feature_collection(
        loaded,
        source,
        layer,
        _mapping(),
        acquired_at="2026-12-04",
    )
    repeated_assets, repeated_report = _ingest(payload)

    assert len(assets) == report.assets_created == 2
    assert report.to_dict() == repeated_report.to_dict()
    assert assets == repeated_assets
    assert assets[0].source_attributes == payload["features"][0]["properties"]
    assert assets[0].identity_status == "stable"
    assert assets[0].asset_id.endswith("/OBJECTID_1/int/101")
    assert assets[0].geometry_crs == "EPSG:4326"
    assert assets[0].source_crs == "EPSG:4674"
    assert assets[0].provenance.license == "Synthetic test license; not an EPE term."
    assert assets[0].provenance.endpoint == layer.endpoint
    assert assets[0].provenance.producer == layer.producer
    assert assets[0].provenance.publisher == layer.publisher
    assert assets[0].provenance.acquired_at == "2026-12-04"
    assert assets[0].validation.evidence[-1] == (
        f"License evidence: {SYNTHETIC_LICENSE_URL}"
    )
    assert report.license_evidence_url == SYNTHETIC_LICENSE_URL

    output = tmp_path / "synthetic-assets.json"
    write_asset_collection(
        output,
        assets,
        record_type="materialized_asset_collection",
    )
    serialized = json.loads(output.read_text(encoding="utf-8"))
    assert load_asset_collection(output) == assets

    jsonschema = pytest.importorskip("jsonschema")
    referencing = pytest.importorskip("referencing")
    schema = json.loads(
        (ROOT / "schemas" / "asset-collection.schema.json").read_text(encoding="utf-8")
    )
    asset_schema = json.loads(
        (ROOT / "schemas" / "geospatial-asset.schema.json").read_text(encoding="utf-8")
    )
    registry = referencing.Registry().with_resource(
        asset_schema["$id"],
        referencing.Resource.from_contents(asset_schema),
    )
    validator = jsonschema.Draft202012Validator(
        schema,
        registry=registry,
        format_checker=jsonschema.FormatChecker(),
    )
    validator.validate(
        asset_collection_to_dict(
            assets,
            record_type="materialized_asset_collection",
        ),
    )
    assert serialized["record_type"] == "materialized_asset_collection"


@pytest.mark.parametrize(
    ("ids", "expected_missing", "expected_duplicates"),
    [
        ((101, None), 1, 0),
        ((101, 101), 0, 1),
    ],
)
def test_shared_ingestion_rejects_missing_or_duplicate_ids(
    ids: tuple[Any, ...],
    expected_missing: int,
    expected_duplicates: int,
) -> None:
    with pytest.raises(AssetIngestionError) as error:
        _ingest(_fixture(ids))

    assert error.value.report.missing_native_ids == expected_missing
    assert error.value.report.duplicate_native_ids == expected_duplicates
    assert error.value.report.assets_created == 0


def test_missing_attributes_are_reported_without_imputation() -> None:
    payload = _fixture(ids=(101,))
    payload["features"][0]["properties"]["Nome_Dut_1"] = None

    assets, report = _ingest(payload)

    assert report.missing_attributes == {"Nome_Dut_1": 1}
    assert assets[0].name is None
    assert assets[0].source_attributes["Nome_Dut_1"] is None


def test_shared_ingestion_rejects_invalid_geometry_and_missing_crs() -> None:
    payload = _fixture(ids=(101,))
    payload["features"][0]["geometry"]["coordinates"] = [[-46.6, -23.5]]

    with pytest.raises(AssetIngestionError) as error:
        _ingest(payload)
    assert error.value.report.invalid_geometries == 1

    source, layer = _authorized_layer()
    with pytest.raises(ValueError, match="explicit source CRS"):
        ingest_feature_collection(
            _fixture(ids=(101,)),
            source,
            replace(layer, source_crs=None),
            _mapping(),
            acquired_at="2026-12-04",
        )


def test_epe_legacy_ingestion_command_remains_available() -> None:
    args = build_parser().parse_args(["--ingest-epe-assets"])
    assert args.ingest_source == EPE_LAYER_ID

    audit_args = build_parser().parse_args(["--audit-source", EPE_LAYER_ID])
    assert audit_args.audit_source == EPE_LAYER_ID


def test_cli_blocks_epe_before_request_or_asset_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    asset_path = tmp_path / "assets.json"
    report_path = tmp_path / "ingestion-report.json"
    calls: list[tuple[str, dict[str, Any]]] = []

    def fake_request(url: str, params: dict[str, Any]) -> dict[str, Any]:
        calls.append((url, params))
        return {}

    monkeypatch.setattr(cli, "DEFAULT_OUTPUT_PATH", str(asset_path))
    monkeypatch.setattr(
        "geoinfra.epe_ingestion._request_json",
        fake_request,
    )

    result = cli.main(
        [
            "--ingest-epe-assets",
            "--catalog",
            str(ROOT / "site" / "data" / "catalog" / "sources.yaml"),
            "--report-json",
            str(report_path),
        ]
    )

    assert result == 2
    assert calls == []
    assert not asset_path.exists()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["license_status"] == "license_not_confirmed"
    assert report["ingestion_status"] == "ingestion_blocked"
    assert "BLOQUEADO" in capsys.readouterr().err


def test_catalog_audit_cli_reports_unconfirmed_rights_as_json(
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "dnit-audit.json"
    result = cli.main(
        [
            "--audit-source",
            "dnit-snv-rodovias-202610a",
            "--catalog",
            str(ROOT / "site" / "data" / "catalog" / "sources.yaml"),
            "--report-json",
            str(report_path),
        ]
    )

    assert result == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["audit_source"] == "catalog_only"
    assert report["license_scopes"]["redistribution"]["status"] == (
        "license_not_confirmed"
    )


def test_cli_rejects_processing_scope_for_materialized_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    asset_path = tmp_path / "assets.json"
    calls: list[tuple[str, dict[str, Any]]] = []

    def fake_request(url: str, params: dict[str, Any]) -> dict[str, Any]:
        calls.append((url, params))
        return {}

    monkeypatch.setattr(cli, "DEFAULT_OUTPUT_PATH", str(asset_path))
    monkeypatch.setattr("geoinfra.epe_ingestion._request_json", fake_request)

    result = cli.main(
        [
            "--ingest-source",
            EPE_LAYER_ID,
            "--scope",
            IngestionScope.PROCESSING.value,
            "--catalog",
            str(ROOT / "site" / "data" / "catalog" / "sources.yaml"),
        ]
    )

    assert result == 2
    assert calls == []
    assert not asset_path.exists()
    assert "materializa uma coleção local" in capsys.readouterr().err
