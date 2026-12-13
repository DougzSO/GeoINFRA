from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from geoinfra.catalog import load_catalog, validate_catalog
from geoinfra.geospatial_assets import (
    Asset,
    AssetProvenance,
    AssetQuality,
    AssetValidation,
    LayerDataset,
    Source,
    asset_collection_to_dict,
    build_catalog_entities,
    canonical_asset_id,
    load_asset_collection,
    validate_asset,
    validate_asset_collection,
    validate_asset_references,
    validate_catalog_entities,
    write_asset_collection,
)

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "site" / "data" / "catalog" / "sources.yaml"
ASSET_PATH = ROOT / "site" / "data" / "catalog" / "assets.json"


def _asset(**overrides: Any) -> Asset:
    source_id = "source:example"
    layer_id = "roads-example"
    native_id = 9
    native_id_field = "feature_id"
    values: dict[str, Any] = {
        "asset_id": canonical_asset_id(source_id, layer_id, native_id_field, native_id),
        "source_id": source_id,
        "layer_id": layer_id,
        "native_id": native_id,
        "native_id_field": native_id_field,
        "identity_status": "stable",
        "modality": "rodoviario",
        "asset_type": "road_segment",
        "name": "Exemplo de teste",
        "geometry": {"type": "Point", "coordinates": [10.0, 20.0]},
        "geometry_reference": None,
        "geometry_type": "Point",
        "source_crs": "EPSG:4326",
        "geometry_crs": "EPSG:4326",
        "source_attributes": {"feature_id": native_id},
        "normalized_attributes": {},
        "provenance": AssetProvenance(
            producer="Órgão de exemplo",
            publisher="Publicador de exemplo",
            endpoint="https://example.org/layer",
            version=None,
            publication_date=None,
            reference_date=None,
            acquired_at="2026-12-04",
            license=None,
        ),
        "quality": AssetQuality(
            geometry_status="valid",
            identifier_status="stable",
            native_id_missing=False,
            duplicate_native_id=None,
            integrity_status="valid",
        ),
        "validation": AssetValidation(
            metadata_status="inspected",
            access_status="service_tested",
            query_status="feature_sampled",
            integration_status="not_integrated",
            content_status="sample_reviewed",
            operational_validation_status="not_assessed",
            evidence=("Fixture estrutural; não representa infraestrutura real.",),
        ),
        "operational_status": None,
        "geometry_transformation": None,
        "limitations": ("Fixture de teste sintética.",),
    }
    values.update(overrides)
    return Asset(**values)


def _registry() -> tuple[dict[str, Source], dict[str, LayerDataset]]:
    source = Source(source_id="source:example", name="Órgão de exemplo")
    layer = LayerDataset(
        layer_id="roads-example",
        source_id=source.source_id,
        title="Camada de teste",
        endpoint="https://example.org/layer",
        native_layer_id="roads",
        modality="rodoviario",
        geometry_type="Point",
        source_crs="EPSG:4326",
        geometry_crs="EPSG:4326",
        attributes=("feature_id",),
        coverage=None,
        version=None,
        publication_date=None,
        reference_date=None,
        update_frequency=None,
        license=None,
        access_status="service_tested",
        validation_evidence=(),
        producer="Órgão de exemplo",
        publisher="Publicador de exemplo",
        source_role="Fixture sintética",
    )
    return {source.source_id: source}, {layer.layer_id: layer}


def test_valid_asset_has_explicit_identity_geometry_and_statuses() -> None:
    asset = _asset()

    assert validate_asset(asset) == []


def test_asset_deserialization_reports_missing_required_fields() -> None:
    payload = _asset().to_dict()
    payload.pop("asset_id")

    with pytest.raises(ValueError, match="asset_id"):
        Asset.from_dict(payload)


@pytest.mark.parametrize("record_type", ["unknown", []])
def test_asset_collection_rejects_unknown_record_type(
    tmp_path: Path, record_type: Any
) -> None:
    payload = {
        "schema_version": "1.0.0",
        "record_type": record_type,
        "assets": [],
    }
    path = tmp_path / "assets.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="record_type"):
        load_asset_collection(path)


def test_stable_identity_requires_native_id_and_field() -> None:
    asset = _asset(
        native_id=None,
        native_id_field=None,
        quality=AssetQuality(
            geometry_status="valid",
            identifier_status="stable",
            native_id_missing=True,
            duplicate_native_id=None,
            integrity_status="valid",
        ),
    )

    assert any("Stable identity requires" in error for error in validate_asset(asset))


def test_native_identity_is_scoped_by_source_and_layer() -> None:
    first = canonical_asset_id("source:a", "layer", "OBJECTID", 1)
    same_source = canonical_asset_id("source:a", "layer", "OBJECTID", 1)
    other_source = canonical_asset_id("source:b", "layer", "OBJECTID", 1)

    assert first == same_source
    assert first != other_source


def test_collection_detects_duplicate_asset_and_native_ids() -> None:
    asset = _asset()
    sources, layers = _registry()

    errors = validate_asset_collection([asset, asset], sources, layers)

    assert any("duplicate asset_id" in error for error in errors)
    assert any("duplicate stable native identity" in error for error in errors)


def test_provisional_identity_is_accepted_without_stable_id_claim() -> None:
    asset = load_asset_collection(ASSET_PATH)[0]

    assert asset.identity_status == "provisional"
    assert asset.asset_id.startswith("provisional:")
    assert asset.geometry is None
    assert asset.geometry_reference is not None
    assert validate_asset(asset) == []


def test_missing_or_unrecorded_crs_is_rejected_for_stored_geometry() -> None:
    asset = _asset(geometry_crs=None)

    assert any("geometry_crs is required" in error for error in validate_asset(asset))

    reprojected = _asset(
        geometry_crs="EPSG:4674",
        geometry_transformation=None,
    )
    assert any("CRS change requires" in error for error in validate_asset(reprojected))


def test_recorded_crs_transformation_is_accepted() -> None:
    asset = _asset(
        geometry_crs="EPSG:4674",
        geometry_transformation={
            "source_crs": "EPSG:4326",
            "target_crs": "EPSG:4674",
            "method": "transformation declared by fixture",
        },
    )

    assert validate_asset(asset) == []


def test_null_and_invalid_geometry_remain_explicit_quality_issues() -> None:
    referenced = load_asset_collection(ASSET_PATH)[0]
    without_reference = replace(referenced, geometry_reference=None)
    assert any(
        "requires geometry or geometry_reference" in error
        for error in validate_asset(without_reference)
    )

    invalid_geometry = {"type": "Point", "coordinates": ["not-x", 20]}
    invalid = _asset(
        geometry=invalid_geometry,
        quality=AssetQuality(
            geometry_status="invalid",
            identifier_status="stable",
            native_id_missing=False,
            duplicate_native_id=None,
            integrity_status="invalid",
            issues=("Coordinate value is not numeric.",),
        ),
    )
    assert invalid.geometry is invalid_geometry
    assert any("finite GeoJSON position" in error for error in validate_asset(invalid))


def test_missing_source_and_layer_references_are_reported() -> None:
    asset = _asset()

    errors = validate_asset_references(asset, {}, {})

    assert any("Unknown source_id" in error for error in errors)
    assert any("Unknown layer_id" in error for error in errors)


def test_layer_source_mismatch_is_reported() -> None:
    asset = _asset(source_id="source:other")
    sources, layers = _registry()

    errors = validate_asset_references(asset, sources, layers)

    assert any("belongs to source:example" in error for error in errors)


def test_asset_json_round_trip_and_collection_io(tmp_path: Path) -> None:
    asset = _asset()
    path = tmp_path / "assets.json"

    write_asset_collection(path, [asset])

    assert load_asset_collection(path) == [asset]
    assert Asset.from_dict(asset.to_dict()) == asset


def test_source_and_layer_serialization_is_json_compatible() -> None:
    sources, layers = _registry()
    source = next(iter(sources.values()))
    layer = next(iter(layers.values()))

    assert json.loads(json.dumps(source.to_dict())) == source.to_dict()
    assert json.loads(json.dumps(layer.to_dict())) == layer.to_dict()
    assert isinstance(layer.to_dict()["attributes"], list)
    assert isinstance(layer.to_dict()["validation_evidence"], list)


def test_existing_catalog_adapts_without_losing_legacy_metadata() -> None:
    payload = load_catalog(CATALOG_PATH)
    sources, layers = build_catalog_entities(payload)

    assert validate_catalog(payload) == []
    assert validate_catalog_entities(sources, layers) == []
    assert len(payload["sources"]) == 67
    assert len(layers) == 55
    assert layers["epe-gasodutos-transporte"].source_id == "source:epe"
    assert layers["epe-gasodutos-transporte"].attributes == ("OBJECTID_1",)
    assert layers["epe-gasodutos-transporte"].catalog_metadata == payload["sources"][0]
    assert all(layer.source_id in sources for layer in layers.values())


def test_catalog_records_distinguish_portals_and_map_layers() -> None:
    payload = load_catalog(CATALOG_PATH)
    records = payload["sources"]

    assert sum(item.get("record_kind") == "source_portal" for item in records) == 12
    assert len([item for item in records if item.get("map_display_id")]) == 6
    assert (
        len({item["map_display_id"] for item in records if item.get("map_display_id")})
        == 6
    )


def test_multimodal_map_uses_catalog_layer_ids_and_endpoints() -> None:
    payload = load_catalog(CATALOG_PATH)
    map_ids = {
        item["map_display_id"]
        for item in payload["sources"]
        if item.get("map_display_id")
    }
    script = (ROOT / "site" / "static" / "js" / "multimodal-layers.js").read_text(
        encoding="utf-8"
    )
    settings = re.search(
        r"const displaySettings = \{(?P<body>.*?)\n  \};", script, re.DOTALL
    )
    assert settings is not None
    configured_ids = set(
        re.findall(r"^\s{4}([a-z]+): \{", settings["body"], re.MULTILINE)
    )

    assert configured_ids == map_ids
    assert "const OWS =" not in script
    assert "fetch(`${item.endpoint}?" in script


def test_anp_browser_integration_does_not_query_generic_wfs() -> None:
    script = (ROOT / "site" / "static" / "js" / "map.js").read_text(encoding="utf-8")

    assert "ANP_WFS_URL" not in script
    assert "BD_ANP:POCOS_SIRGAS" not in script
    assert "BD_ANP:Pocos_Publicos" in script
    assert "feições vetoriais WFS não são consultadas" in script


def test_catalog_and_sample_validate_against_versioned_json_schemas() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    referencing = pytest.importorskip("referencing")
    payload = load_catalog(CATALOG_PATH)
    sources, layers = build_catalog_entities(payload)
    sample = load_asset_collection(ASSET_PATH)[0]

    schema_dir = ROOT / "schemas"
    schemas = {
        name: json.loads((schema_dir / name).read_text(encoding="utf-8"))
        for name in (
            "source.schema.json",
            "layer-dataset.schema.json",
            "geospatial-asset.schema.json",
            "asset-collection.schema.json",
        )
    }
    for schema in schemas.values():
        jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(
        next(iter(sources.values())).to_dict(),
        schemas["source.schema.json"],
        format_checker=jsonschema.FormatChecker(),
    )
    jsonschema.validate(
        layers["epe-gasodutos-transporte"].to_dict(),
        schemas["layer-dataset.schema.json"],
        format_checker=jsonschema.FormatChecker(),
    )
    jsonschema.validate(
        sample.to_dict(),
        schemas["geospatial-asset.schema.json"],
        format_checker=jsonschema.FormatChecker(),
    )
    asset_schema = schemas["geospatial-asset.schema.json"]
    registry = referencing.Registry().with_resource(
        asset_schema["$id"],
        referencing.Resource.from_contents(asset_schema),
    )
    validator = jsonschema.Draft202012Validator(
        schemas["asset-collection.schema.json"],
        registry=registry,
        format_checker=jsonschema.FormatChecker(),
    )
    collection = json.loads(ASSET_PATH.read_text(encoding="utf-8"))
    validator.validate(collection)
    materialized = asset_collection_to_dict(
        [_asset()],
        record_type="materialized_asset_collection",
    )
    validator.validate(materialized)
