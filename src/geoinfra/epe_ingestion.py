"""EPE-specific acquisition for the shared, license-gated asset ingestor."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

from geoinfra.geospatial_assets import Asset, LayerDataset, Source
from geoinfra.ingestion import (
    AssetFieldMapping,
    AssetIngestionError,
    IngestionReport,
    IngestionScope,
    IngestionStatus,
    LicenseNotConfirmedError,
    assess_license,
    ingest_feature_collection,
    load_authorized_geojson,
    require_license_scope,
)

EPE_LAYER_ID = "epe-gasodutos-transporte"
EPE_SOURCE_ID = "source:epe"
EPE_LAYER_URL = (
    "https://gisepeprd2.epe.gov.br/arcgis/rest/services/"
    "WMS_Webmap_EPE_Data/MapServer/55"
)
EPE_QUERY_URL = f"{EPE_LAYER_URL}/query"
NATIVE_ID_FIELD = "OBJECTID_1"
SOURCE_CRS = "EPSG:4674"
OUTPUT_CRS = "EPSG:4326"
DEFAULT_OUTPUT_PATH = "data/samples/_local/epe_transmission_pipeline_assets.json"
USER_AGENT = "GeoINFRA/0.3 (license-gated geospatial asset ingestion)"

EPEIngestionError = AssetIngestionError

__all__ = [
    "DEFAULT_OUTPUT_PATH",
    "EPEIngestionError",
    "EPE_LAYER_ID",
    "EPE_LAYER_URL",
    "EPE_QUERY_URL",
    "EPE_SOURCE_ID",
    "EPERequestError",
    "LicenseNotConfirmedError",
    "NATIVE_ID_FIELD",
    "OUTPUT_CRS",
    "SOURCE_CRS",
    "assets_from_feature_collection",
    "audit_epe_metadata",
    "fetch_epe_assets",
    "ingest_epe_geojson_file",
]


class EPERequestError(RuntimeError):
    """Raised when the official ArcGIS service cannot return a valid response."""


def _validate_layer(layer: LayerDataset) -> None:
    if (
        layer.source_id != EPE_SOURCE_ID
        or layer.layer_id != EPE_LAYER_ID
        or layer.endpoint != EPE_LAYER_URL
    ):
        raise ValueError("The ingestion adapter only accepts the catalogued EPE layer.")
    if NATIVE_ID_FIELD not in layer.attributes:
        raise ValueError(
            f"The catalog must identify {NATIVE_ID_FIELD} as the EPE native key."
        )
    if layer.source_crs != SOURCE_CRS:
        raise ValueError(f"The EPE source CRS must be recorded as {SOURCE_CRS}.")


def _epe_source(layer: LayerDataset) -> Source:
    return Source(
        source_id=layer.source_id,
        name="Empresa de Pesquisa Energética (EPE)",
        producer=layer.producer,
        publisher=layer.publisher,
    )


def _epe_mapping() -> AssetFieldMapping:
    return AssetFieldMapping(
        native_id_field=NATIVE_ID_FIELD,
        asset_type="pipeline_segment",
        geometry_crs=OUTPUT_CRS,
        name_field="Nome_Dut_1",
        geometry_transformation_method="ArcGIS REST query with outSR=4326.",
        evidence=(
            f"Layer metadata: {EPE_LAYER_URL}?f=pjson",
            f"Feature query: {EPE_QUERY_URL} (GeoJSON outSR={OUTPUT_CRS}).",
            f"Native key: unique OID index on {NATIVE_ID_FIELD}.",
        ),
        limitations=(
            "Native OID is unique in the inspected source snapshot; persistence "
            "across future source revisions is not documented.",
            "The source does not establish operational status, capacity, "
            "connectivity, or suitability for CO2 transport.",
        ),
        selection="All source features, ordered by OBJECTID_1.",
    )


def _request_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        response = requests.get(
            url,
            params=params,
            timeout=(5, 20),
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, json.JSONDecodeError, ValueError) as exc:
        raise EPERequestError(f"ArcGIS request failed for {url}: {exc}") from exc

    if not isinstance(payload, dict):
        raise EPERequestError(f"ArcGIS response from {url} is not a JSON object.")
    if "error" in payload:
        raise EPERequestError(f"ArcGIS reported an error for {url}: {payload['error']}")
    return payload


def _validate_service_metadata(payload: dict[str, Any]) -> int:
    if payload.get("geometryType") != "esriGeometryPolyline":
        raise ValueError("The EPE layer geometry type changed; ingestion stopped.")
    spatial_reference = payload.get("sourceSpatialReference")
    if not isinstance(spatial_reference, dict):
        extent = payload.get("extent")
        spatial_reference = (
            extent.get("spatialReference") if isinstance(extent, dict) else None
        )
    if not isinstance(spatial_reference, dict) or spatial_reference.get("wkid") != 4674:
        raise ValueError("The EPE layer source CRS changed; ingestion stopped.")

    fields = payload.get("fields")
    if not isinstance(fields, list):
        raise ValueError("EPE layer metadata has no valid fields list.")
    native_field = next(
        (
            field
            for field in fields
            if isinstance(field, dict) and field.get("name") == NATIVE_ID_FIELD
        ),
        None,
    )
    if (
        not isinstance(native_field, dict)
        or native_field.get("type") != "esriFieldTypeOID"
    ):
        raise ValueError(f"{NATIVE_ID_FIELD} is no longer an ArcGIS OID field.")

    indexes = payload.get("indexes")
    has_unique_native_index = isinstance(indexes, list) and any(
        isinstance(index, dict)
        and index.get("fields") == NATIVE_ID_FIELD
        and index.get("isUnique") is True
        for index in indexes
    )
    if not has_unique_native_index:
        raise ValueError(f"{NATIVE_ID_FIELD} no longer has a unique native index.")

    max_record_count = payload.get("maxRecordCount")
    if (
        isinstance(max_record_count, bool)
        or not isinstance(max_record_count, int)
        or max_record_count < 1
    ):
        raise ValueError("EPE metadata has no valid maxRecordCount.")
    return max_record_count


def audit_epe_metadata(layer: LayerDataset) -> dict[str, Any]:
    """Read service metadata only; this audit does not authorize ingestion."""
    _validate_layer(layer)
    payload = _request_json(layer.endpoint, {"f": "pjson"})
    extent = payload.get("extent")
    extent_reference = (
        extent.get("spatialReference") if isinstance(extent, dict) else None
    )
    scope_decisions = {
        scope.value: assess_license(layer, scope).to_dict() for scope in IngestionScope
    }
    return {
        "source_id": layer.source_id,
        "layer_id": layer.layer_id,
        "source_uri": layer.endpoint,
        "metadata_response": "received",
        "name": payload.get("name"),
        "description": payload.get("description"),
        "geometry_type": payload.get("geometryType"),
        "spatial_reference": payload.get("sourceSpatialReference") or extent_reference,
        "fields": payload.get("fields"),
        "indexes": payload.get("indexes"),
        "max_record_count": payload.get("maxRecordCount"),
        "copyright_text": payload.get("copyrightText"),
        "license_info": payload.get("licenseInfo"),
        "license_scopes": scope_decisions,
        "note": (
            "Public accessibility and attribution do not establish processing "
            "or redistribution rights."
        ),
    }


def assets_from_feature_collection(
    feature_collection: dict[str, Any],
    layer: LayerDataset,
    *,
    acquired_at: str,
    source: Source | None = None,
    scope: IngestionScope | str = IngestionScope.LOCAL_MATERIALIZATION,
) -> tuple[list[Asset], IngestionReport]:
    """Convert authorized source GeoJSON through the shared Asset mapping."""
    _validate_layer(layer)
    return ingest_feature_collection(
        feature_collection,
        source or _epe_source(layer),
        layer,
        _epe_mapping(),
        acquired_at=acquired_at,
        scope=scope,
    )


def ingest_epe_geojson_file(
    path: Path,
    layer: LayerDataset,
    *,
    acquired_at: str,
    source: Source | None = None,
    scope: IngestionScope | str = IngestionScope.LOCAL_MATERIALIZATION,
) -> tuple[list[Asset], IngestionReport]:
    """Ingest an explicitly authorized local GeoJSON file after license preflight."""
    _validate_layer(layer)
    feature_collection = load_authorized_geojson(
        path=path,
        layer=layer,
        scope=scope,
    )
    return assets_from_feature_collection(
        feature_collection,
        layer,
        acquired_at=acquired_at,
        source=source,
        scope=scope,
    )


def fetch_epe_assets(
    layer: LayerDataset,
    *,
    source: Source | None = None,
    scope: IngestionScope | str = IngestionScope.LOCAL_MATERIALIZATION,
) -> tuple[list[Asset], IngestionReport]:
    """Fetch and convert the EPE layer, refusing all requests before licensing."""
    _validate_layer(layer)
    require_license_scope(layer, scope)
    metadata = _request_json(layer.endpoint, {"f": "pjson"})
    max_record_count = _validate_service_metadata(metadata)

    count_payload = _request_json(
        EPE_QUERY_URL,
        {"where": "1=1", "returnCountOnly": "true", "f": "json"},
    )
    total_count = count_payload.get("count")
    if (
        isinstance(total_count, bool)
        or not isinstance(total_count, int)
        or total_count < 0
    ):
        raise EPERequestError("EPE returned an invalid total feature count.")
    if total_count == 0:
        decision = require_license_scope(layer, scope)
        report = IngestionReport(
            source_id=layer.source_id,
            layer_id=layer.layer_id,
            scope=decision.scope.value,
            license_status=decision.status.value,
            ingestion_status=IngestionStatus.INGESTION_BLOCKED.value,
            source_uri=layer.endpoint,
            license=decision.license_name,
            license_evidence_url=decision.evidence_url,
            issues=("EPE returned no features.",),
        )
        raise AssetIngestionError(
            "EPE returned no features; no collection was written.",
            report,
        )

    features: list[dict[str, Any]] = []
    for offset in range(0, total_count, max_record_count):
        page = _request_json(
            EPE_QUERY_URL,
            {
                "where": "1=1",
                "outFields": "*",
                "returnGeometry": "true",
                "outSR": 4326,
                "f": "geojson",
                "orderByFields": f"{NATIVE_ID_FIELD} ASC",
                "resultOffset": offset,
                "resultRecordCount": min(max_record_count, total_count - offset),
            },
        )
        page_features = page.get("features")
        if page.get("type") != "FeatureCollection" or not isinstance(
            page_features, list
        ):
            raise EPERequestError(
                "EPE feature query did not return a FeatureCollection."
            )
        if page.get("exceededTransferLimit"):
            raise EPERequestError(
                f"EPE page at offset {offset} exceeded the transfer limit."
            )
        features.extend(page_features)
        if not page_features:
            break
    if len(features) != total_count:
        raise EPERequestError(
            f"EPE count was {total_count}, but only {len(features)} features "
            "were retrieved."
        )

    return assets_from_feature_collection(
        {"type": "FeatureCollection", "features": features},
        layer,
        acquired_at=datetime.now(UTC).date().isoformat(),
        source=source,
        scope=scope,
    )
