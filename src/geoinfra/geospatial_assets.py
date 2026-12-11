"""Canonical source, layer, and geospatial asset records."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

MODALITIES = frozenset(
    {"dutoviario", "rodoviario", "ferroviario", "aquaviario", "portuario", "outro"}
)
IDENTITY_STATUSES = frozenset({"stable", "provisional", "unresolved"})
GEOMETRY_STATUSES = frozenset(
    {"valid", "invalid", "null", "empty", "not_materialized", "not_assessed"}
)
ACCESS_STATUSES = frozenset(
    {"not_tested", "service_tested", "http_200", "http_403", "blocked"}
)
METADATA_STATUSES = frozenset({"not_inspected", "partially_inspected", "inspected"})
QUERY_STATUSES = frozenset(
    {"not_tested", "service_sampled", "feature_sampled", "blocked"}
)
INTEGRATION_STATUSES = frozenset({"not_integrated", "visual"})
CONTENT_STATUSES = frozenset(
    {"not_assessed", "sample_reviewed", "partial", "validated"}
)
OPERATIONAL_VALIDATION_STATUSES = frozenset({"not_assessed", "partial", "validated"})
OPERATIONAL_STATES = frozenset({"operational", "non_operational", "planned", "retired"})
ASSET_COLLECTION_TYPES = frozenset(
    {"illustrative_asset_samples", "materialized_asset_collection"}
)
GEOJSON_TYPES = frozenset(
    {
        "Point",
        "MultiPoint",
        "LineString",
        "MultiLineString",
        "Polygon",
        "MultiPolygon",
        "GeometryCollection",
    }
)


def _json_compatible(value: Any) -> Any:
    if is_dataclass(value):
        return _json_compatible(asdict(value))
    if isinstance(value, dict):
        return {key: _json_compatible(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_compatible(item) for item in value]
    return value


@dataclass(frozen=True)
class Source:
    source_id: str
    name: str
    producer: str | None = None
    publisher: str | None = None
    portal_url: str | None = None
    documentation_url: str | None = None
    provenance: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Source:
        return _construct(cls, payload)


@dataclass(frozen=True)
class LayerDataset:
    layer_id: str
    source_id: str
    title: str
    endpoint: str
    native_layer_id: str | None
    modality: str
    geometry_type: str | None
    source_crs: str | None
    geometry_crs: str | None
    attributes: tuple[str, ...]
    coverage: str | None
    version: str | None
    publication_date: str | None
    reference_date: str | None
    update_frequency: str | None
    license: str | None
    access_status: str
    validation_evidence: tuple[str, ...]
    producer: str | None
    publisher: str | None
    source_role: str | None
    catalog_metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> LayerDataset:
        values = dict(payload)
        values["attributes"] = tuple(values.get("attributes", ()))
        values["validation_evidence"] = tuple(values.get("validation_evidence", ()))
        return _construct(cls, values)


@dataclass(frozen=True)
class NormalizedAttribute:
    value: Any
    unit: str | None
    definition: str | None
    source_field: str | None
    evidence_url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> NormalizedAttribute:
        return _construct(cls, payload)


@dataclass(frozen=True)
class AssetProvenance:
    producer: str | None
    publisher: str | None
    endpoint: str
    version: str | None
    publication_date: str | None
    reference_date: str | None
    acquired_at: str
    license: str | None

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> AssetProvenance:
        return _construct(cls, payload)


@dataclass(frozen=True)
class GeometryReference:
    service_endpoint: str
    layer_native_id: str
    native_id_field: str
    native_id: str | int

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> GeometryReference:
        return _construct(cls, payload)


@dataclass(frozen=True)
class AssetQuality:
    geometry_status: str
    identifier_status: str
    native_id_missing: bool
    duplicate_native_id: bool | None
    integrity_status: str
    issues: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> AssetQuality:
        values = dict(payload)
        values["issues"] = tuple(values.get("issues", ()))
        return _construct(cls, values)


@dataclass(frozen=True)
class AssetValidation:
    metadata_status: str
    access_status: str
    query_status: str
    integration_status: str
    content_status: str
    operational_validation_status: str
    evidence: tuple[str, ...] = ()
    operational_evidence: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> AssetValidation:
        values = dict(payload)
        values["evidence"] = tuple(values.get("evidence", ()))
        values["operational_evidence"] = tuple(values.get("operational_evidence", ()))
        return _construct(cls, values)


@dataclass(frozen=True)
class Asset:
    asset_id: str
    source_id: str
    layer_id: str
    native_id: str | int | None
    native_id_field: str | None
    identity_status: str
    modality: str
    asset_type: str
    name: str | None
    geometry: dict[str, Any] | None
    geometry_reference: GeometryReference | None
    geometry_type: str
    source_crs: str | None
    geometry_crs: str | None
    source_attributes: dict[str, Any]
    normalized_attributes: dict[str, NormalizedAttribute]
    provenance: AssetProvenance
    quality: AssetQuality
    validation: AssetValidation
    operational_status: str | None
    geometry_transformation: dict[str, Any] | None
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return _json_compatible(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Asset:
        values = dict(payload)
        reference = values.get("geometry_reference")
        values["geometry_reference"] = (
            GeometryReference.from_dict(reference) if reference is not None else None
        )
        values["normalized_attributes"] = {
            name: (
                NormalizedAttribute.from_dict(attribute)
                if isinstance(attribute, dict)
                else attribute
            )
            for name, attribute in values.get("normalized_attributes", {}).items()
        }
        for field_name, model in (
            ("provenance", AssetProvenance),
            ("quality", AssetQuality),
            ("validation", AssetValidation),
        ):
            nested = values.get(field_name)
            if isinstance(nested, dict):
                values[field_name] = model.from_dict(nested)
        values["limitations"] = tuple(values.get("limitations", ()))
        return _construct(cls, values)


def _construct(model: type[Any], payload: dict[str, Any]) -> Any:
    try:
        return model(**payload)
    except TypeError as exc:
        raise ValueError(f"Invalid {model.__name__} record: {exc}") from exc


def canonical_asset_id(
    source_id: str,
    layer_id: str,
    native_id_field: str,
    native_id: str | int,
) -> str:
    """Create a deterministic, collision-resistant ID from a native identity."""
    for label, value in (
        ("source_id", source_id),
        ("layer_id", layer_id),
        ("native_id_field", native_id_field),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string.")
    if isinstance(native_id, bool) or not isinstance(native_id, (str, int)):
        raise ValueError("native_id must be a non-empty string or integer.")
    if isinstance(native_id, str) and not native_id.strip():
        raise ValueError("native_id must be a non-empty string or integer.")

    native_type = "int" if isinstance(native_id, int) else "str"
    parts = (source_id, layer_id, native_id_field, native_type, str(native_id))
    return "asset:v1/" + "/".join(quote(part, safe="-._~") for part in parts)


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    if not slug:
        raise ValueError(f"Cannot create a source identifier from {value!r}.")
    return slug


def source_id_for_catalog_record(record: dict[str, Any]) -> str:
    """Derive a stable source reference from the catalog's institution label."""
    label = record.get("short_name") or record.get("agency")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("Catalog records require short_name or agency.")
    return f"source:{_slug(label)}"


def validate_source(source: Source) -> list[str]:
    errors: list[str] = []
    if not isinstance(source.source_id, str) or not re.fullmatch(
        r"source:[a-z0-9-]+", source.source_id
    ):
        errors.append("source_id must use the source:<stable-slug> form.")
    if not isinstance(source.name, str) or not source.name.strip():
        errors.append("Source name must be non-empty.")
    for field_name in ("portal_url", "documentation_url"):
        value = getattr(source, field_name)
        if value is not None:
            if not isinstance(value, str):
                errors.append(f"{field_name} must be an HTTP(S) URL or null.")
                continue
            parsed = urlparse(value)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors.append(f"{field_name} must be an HTTP(S) URL or null.")
    return errors


def validate_layer_dataset(layer: LayerDataset) -> list[str]:
    errors: list[str] = []
    for field_name in ("layer_id", "source_id", "title", "endpoint", "modality"):
        value = getattr(layer, field_name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field_name} must be a non-empty string.")
    parsed = urlparse(layer.endpoint) if isinstance(layer.endpoint, str) else None
    if parsed is None or parsed.scheme not in {"http", "https"} or not parsed.netloc:
        errors.append("endpoint must be an HTTP(S) URL.")
    if layer.access_status not in ACCESS_STATUSES | {
        "discovered",
        "accessible",
        "tested",
        "validated",
        "unavailable",
        "restricted",
    }:
        errors.append(f"Unsupported layer access_status: {layer.access_status!r}.")
    return errors


def _unique_catalog_value(records: list[dict[str, Any]], field_name: str) -> str | None:
    values = {
        value.strip()
        for record in records
        if isinstance(value := record.get(field_name), str) and value.strip()
    }
    return next(iter(values)) if len(values) == 1 else None


def build_catalog_entities(
    payload: dict[str, Any],
) -> tuple[dict[str, Source], dict[str, LayerDataset]]:
    """Adapt the legacy sources.yaml without dropping source-specific fields.

    The catalog's `id` remains the layer ID. Institutional Sources are grouped
    by the existing short_name; producer and publisher details stay on each
    LayerDataset when a single source-level value would be misleading.
    """
    records = payload.get("sources")
    if not isinstance(records, list):
        raise ValueError("Catalog field 'sources' must be a list.")

    grouped: dict[str, list[dict[str, Any]]] = {}
    layers: dict[str, LayerDataset] = {}
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"Catalog sources[{index}] must be an object.")
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError(f"Catalog sources[{index}].id must be non-empty.")

        source_id = source_id_for_catalog_record(record)
        grouped.setdefault(source_id, []).append(record)
        if record.get("record_kind", "layer_dataset") == "source_portal":
            continue
        raw_attributes = record.get("identifier_fields")
        if raw_attributes is None:
            attributes: tuple[str, ...] = ()
        elif isinstance(raw_attributes, list) and all(
            isinstance(value, str) for value in raw_attributes
        ):
            attributes = tuple(raw_attributes)
        else:
            raise ValueError(
                f"Catalog layer {record_id} identifier_fields must be a list "
                "of strings."
            )

        layers[record_id] = LayerDataset(
            layer_id=record_id,
            source_id=source_id,
            title=str(record.get("title", "")),
            endpoint=str(record.get("endpoint", "")),
            native_layer_id=record.get("layer_name"),
            modality=str(record.get("modality", "outro")),
            geometry_type=record.get("geometry"),
            source_crs=record.get("crs"),
            geometry_crs=record.get("geometry_crs"),
            attributes=attributes,
            coverage=record.get("coverage"),
            version=record.get("version"),
            publication_date=record.get("publication_date"),
            reference_date=record.get("reference_date"),
            update_frequency=record.get("update_frequency"),
            license=record.get("license"),
            access_status=str(record.get("access_status", "not_tested")),
            validation_evidence=tuple(
                item
                for item in (record.get("test_evidence"), record.get("notes"))
                if isinstance(item, str) and item.strip()
            ),
            producer=record.get("producer"),
            publisher=record.get("publisher"),
            source_role=record.get("source_role"),
            catalog_metadata=dict(record),
        )

    sources: dict[str, Source] = {}
    for source_id, source_records in grouped.items():
        first = source_records[0]
        sources[source_id] = Source(
            source_id=source_id,
            name=str(first.get("agency") or first.get("short_name")),
            producer=_unique_catalog_value(source_records, "producer"),
            publisher=_unique_catalog_value(source_records, "publisher"),
            portal_url=_unique_catalog_value(source_records, "portal_url"),
            documentation_url=_unique_catalog_value(
                source_records, "documentation_url"
            ),
            provenance={
                "catalog_record_ids": sorted(
                    str(record["id"]) for record in source_records
                ),
                "source_identity_basis": "existing catalog short_name",
            },
        )

    return sources, layers


def validate_catalog_entities(
    sources: dict[str, Source],
    layers: dict[str, LayerDataset],
) -> list[str]:
    errors: list[str] = []
    for source_id, source in sources.items():
        if source_id != source.source_id:
            errors.append(f"Source registry key does not match {source.source_id}.")
        errors.extend(
            f"source {source_id}: {error}" for error in validate_source(source)
        )
    for layer_id, layer in layers.items():
        if layer_id != layer.layer_id:
            errors.append(f"Layer registry key does not match {layer.layer_id}.")
        errors.extend(
            f"layer {layer_id}: {error}" for error in validate_layer_dataset(layer)
        )
        if layer.source_id not in sources:
            errors.append(
                f"Layer {layer_id} references unknown source_id {layer.source_id}."
            )
    return errors


def _position_errors(position: Any, path: str) -> list[str]:
    if (
        not isinstance(position, list)
        or len(position) < 2
        or any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not float("-inf") < float(value) < float("inf")
            for value in position
        )
    ):
        return [f"{path} must be a finite GeoJSON position."]
    return []


def _line_errors(coordinates: Any, path: str) -> list[str]:
    if not isinstance(coordinates, list) or len(coordinates) < 2:
        return [f"{path} must contain at least two positions."]
    return [
        error
        for index, position in enumerate(coordinates)
        for error in _position_errors(position, f"{path}[{index}]")
    ]


def validate_geojson_geometry(geometry: dict[str, Any]) -> list[str]:
    """Check GeoJSON geometry structure; this is not a topology validation."""
    if not isinstance(geometry, dict):
        return ["geometry must be a GeoJSON object."]
    geometry_type = geometry.get("type")
    if geometry_type not in GEOJSON_TYPES:
        return [f"Unsupported GeoJSON geometry type: {geometry_type!r}."]
    if geometry_type == "GeometryCollection":
        geometries = geometry.get("geometries")
        if not isinstance(geometries, list):
            return ["GeometryCollection.geometries must be a list."]
        return [
            f"GeometryCollection.geometries[{index}]: {error}"
            for index, item in enumerate(geometries)
            for error in validate_geojson_geometry(item)
        ]

    coordinates = geometry.get("coordinates")
    if geometry_type == "Point":
        return _position_errors(coordinates, "coordinates")
    if geometry_type == "MultiPoint":
        if not isinstance(coordinates, list) or not coordinates:
            return ["MultiPoint.coordinates must be a non-empty list."]
        return [
            error
            for index, position in enumerate(coordinates)
            for error in _position_errors(position, f"coordinates[{index}]")
        ]
    if geometry_type == "LineString":
        return _line_errors(coordinates, "coordinates")
    if geometry_type == "MultiLineString":
        if not isinstance(coordinates, list) or not coordinates:
            return ["MultiLineString.coordinates must be a non-empty list."]
        return [
            error
            for index, line in enumerate(coordinates)
            for error in _line_errors(line, f"coordinates[{index}]")
        ]
    if geometry_type == "Polygon":
        polygons = [coordinates]
    else:
        if not isinstance(coordinates, list) or not coordinates:
            return ["MultiPolygon.coordinates must be a non-empty list."]
        polygons = coordinates

    errors = []
    for polygon_index, rings in enumerate(polygons):
        if not isinstance(rings, list) or not rings:
            errors.append(f"Polygon coordinates[{polygon_index}] must contain a ring.")
            continue
        for ring_index, ring in enumerate(rings):
            ring_path = f"coordinates[{polygon_index}][{ring_index}]"
            errors.extend(_line_errors(ring, ring_path))
            if isinstance(ring, list) and len(ring) >= 4 and ring[0] != ring[-1]:
                errors.append(f"{ring_path} must be closed.")
    return errors


def validate_asset(asset: Asset) -> list[str]:
    """Return structural and reference-independent validation errors."""
    errors: list[str] = []
    for name in (
        "asset_id",
        "source_id",
        "layer_id",
        "asset_type",
        "geometry_type",
    ):
        value = getattr(asset, name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{name} must be a non-empty string.")

    if asset.modality not in MODALITIES:
        errors.append(f"Unsupported modality: {asset.modality!r}.")
    if asset.identity_status not in IDENTITY_STATUSES:
        errors.append(f"Unsupported identity_status: {asset.identity_status!r}.")
    if asset.quality.identifier_status != asset.identity_status:
        errors.append("quality.identifier_status must match identity_status.")
    if asset.identity_status == "stable":
        if asset.native_id is None or not asset.native_id_field:
            errors.append("Stable identity requires native_id and native_id_field.")
        elif isinstance(asset.native_id, bool) or not isinstance(
            asset.native_id, (str, int)
        ):
            errors.append("Stable identity native_id must be a string or integer.")
        else:
            expected_id = canonical_asset_id(
                asset.source_id,
                asset.layer_id,
                asset.native_id_field,
                asset.native_id,
            )
            if asset.asset_id != expected_id:
                errors.append("asset_id does not match the canonical native identity.")
    else:
        prefix = f"{asset.identity_status}:"
        if not asset.asset_id.startswith(prefix):
            errors.append(
                f"{asset.identity_status} asset_id must start with {prefix!r}."
            )

    if asset.quality.geometry_status not in GEOMETRY_STATUSES:
        errors.append(
            f"Unsupported quality.geometry_status: {asset.quality.geometry_status!r}."
        )
    if asset.geometry is None:
        if asset.geometry_reference is None:
            errors.append("Asset requires geometry or geometry_reference.")
        elif asset.quality.geometry_status not in {
            "not_materialized",
            "not_assessed",
            "null",
        }:
            errors.append(
                "A missing stored geometry must be marked not_materialized, "
                "not_assessed, or null."
            )
        if asset.geometry_crs is not None:
            errors.append("geometry_crs must be null when geometry is not stored.")
    else:
        geometry_errors = validate_geojson_geometry(asset.geometry)
        errors.extend(geometry_errors)
        if asset.geometry_type != asset.geometry.get("type"):
            errors.append("geometry_type does not match the GeoJSON geometry type.")
        if not asset.source_crs:
            errors.append("source_crs is required when geometry is stored.")
        if not asset.geometry_crs:
            errors.append("geometry_crs is required when geometry is stored.")
        if asset.geometry_crs and asset.source_crs:
            if asset.geometry_crs != asset.source_crs:
                transform = asset.geometry_transformation
                if not isinstance(transform, dict):
                    errors.append(
                        "A CRS change requires a recorded geometry_transformation."
                    )
                elif (
                    transform.get("source_crs") != asset.source_crs
                    or transform.get("target_crs") != asset.geometry_crs
                    or not transform.get("method")
                ):
                    errors.append(
                        "geometry_transformation must record matching source_crs, "
                        "target_crs, and method."
                    )
        if asset.quality.geometry_status in {
            "null",
            "empty",
            "not_materialized",
        }:
            errors.append("Stored geometry conflicts with its quality status.")

    if asset.geometry_reference is not None:
        reference = asset.geometry_reference
        if (
            not reference.service_endpoint.strip()
            or not reference.layer_native_id.strip()
        ):
            errors.append("geometry_reference requires service_endpoint and layer ID.")
        if not reference.native_id_field.strip():
            errors.append("geometry_reference requires native_id_field.")
        if asset.native_id is not None and reference.native_id != asset.native_id:
            errors.append("geometry_reference native_id does not match the asset.")
        if (
            asset.native_id_field is not None
            and reference.native_id_field != asset.native_id_field
        ):
            errors.append(
                "geometry_reference native_id_field does not match the asset."
            )

    if asset.native_id is None and not asset.quality.native_id_missing:
        errors.append("Missing native_id must be recorded in quality.")
    if asset.native_id is not None and asset.quality.native_id_missing:
        errors.append("quality.native_id_missing conflicts with a present native_id.")
    if asset.operational_status is not None:
        if asset.operational_status not in OPERATIONAL_STATES:
            errors.append(
                f"Unsupported operational_status: {asset.operational_status!r}."
            )
        elif not asset.validation.operational_evidence:
            errors.append(
                "A documented operational_status requires operational_evidence."
            )

    status_sets = (
        ("metadata_status", asset.validation.metadata_status, METADATA_STATUSES),
        ("access_status", asset.validation.access_status, ACCESS_STATUSES),
        ("query_status", asset.validation.query_status, QUERY_STATUSES),
        (
            "integration_status",
            asset.validation.integration_status,
            INTEGRATION_STATUSES,
        ),
        ("content_status", asset.validation.content_status, CONTENT_STATUSES),
        (
            "operational_validation_status",
            asset.validation.operational_validation_status,
            OPERATIONAL_VALIDATION_STATUSES,
        ),
    )
    for name, value, allowed in status_sets:
        if value not in allowed:
            errors.append(f"Unsupported validation.{name}: {value!r}.")
    return errors


def validate_asset_references(
    asset: Asset,
    sources: dict[str, Source],
    layers: dict[str, LayerDataset],
) -> list[str]:
    errors: list[str] = []
    source = sources.get(asset.source_id)
    layer = layers.get(asset.layer_id)
    if source is None:
        errors.append(f"Unknown source_id: {asset.source_id}.")
    if layer is None:
        errors.append(f"Unknown layer_id: {asset.layer_id}.")
    if layer is not None:
        if layer.source_id != asset.source_id:
            errors.append(
                f"Layer {asset.layer_id} belongs to {layer.source_id}, "
                f"not {asset.source_id}."
            )
        if (
            layer.modality not in {"multimodal", "energetico"}
            and layer.modality != asset.modality
        ):
            errors.append(
                f"Asset modality {asset.modality} does not match "
                f"layer modality {layer.modality}."
            )
        if (
            asset.geometry_reference is not None
            and layer.native_layer_id is not None
            and asset.geometry_reference.layer_native_id != layer.native_layer_id
        ):
            errors.append(
                f"Geometry reference layer ID does not match layer {asset.layer_id}."
            )
    return errors


def validate_asset_collection(
    assets: list[Asset],
    sources: dict[str, Source],
    layers: dict[str, LayerDataset],
) -> list[str]:
    errors: list[str] = []
    seen_asset_ids: set[str] = set()
    seen_native_ids: set[tuple[str, str, str, str]] = set()
    for index, asset in enumerate(assets):
        prefix = f"assets[{index}]"
        errors.extend(f"{prefix}: {error}" for error in validate_asset(asset))
        errors.extend(
            f"{prefix}: {error}"
            for error in validate_asset_references(asset, sources, layers)
        )
        if asset.asset_id in seen_asset_ids:
            errors.append(f"{prefix}: duplicate asset_id {asset.asset_id}.")
        seen_asset_ids.add(asset.asset_id)
        if (
            asset.identity_status == "stable"
            and asset.native_id is not None
            and asset.native_id_field
        ):
            key = (
                asset.source_id,
                asset.layer_id,
                asset.native_id_field,
                f"{type(asset.native_id).__name__}:{asset.native_id}",
            )
            if key in seen_native_ids:
                errors.append(
                    f"{prefix}: duplicate stable native identity "
                    f"{asset.native_id_field}={asset.native_id!r}."
                )
            seen_native_ids.add(key)
    return errors


def asset_collection_to_dict(
    assets: list[Asset],
    record_type: str = "illustrative_asset_samples",
) -> dict[str, Any]:
    if not isinstance(record_type, str) or record_type not in ASSET_COLLECTION_TYPES:
        raise ValueError(f"Unsupported asset collection record_type: {record_type!r}.")
    return {
        "schema_version": "1.0.0",
        "record_type": record_type,
        "assets": [asset.to_dict() for asset in assets],
    }


def assets_from_collection(payload: dict[str, Any]) -> list[Asset]:
    if payload.get("schema_version") != "1.0.0":
        raise ValueError("Asset collection schema_version must be '1.0.0'.")
    record_type = payload.get("record_type")
    if not isinstance(record_type, str) or record_type not in ASSET_COLLECTION_TYPES:
        allowed = ", ".join(sorted(ASSET_COLLECTION_TYPES))
        raise ValueError(f"Asset collection record_type must be one of: {allowed}.")
    records = payload.get("assets")
    if not isinstance(records, list):
        raise ValueError("Asset collection field 'assets' must be a list.")
    assets: list[Asset] = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"assets[{index}] must be an object.")
        try:
            assets.append(Asset.from_dict(record))
        except ValueError as exc:
            raise ValueError(f"Invalid assets[{index}]: {exc}") from exc
    return assets


def load_asset_collection(path: Path) -> list[Asset]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read asset collection {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Asset collection must be a JSON object.")
    return assets_from_collection(payload)


def write_asset_collection(
    path: Path,
    assets: list[Asset],
    record_type: str = "illustrative_asset_samples",
) -> None:
    path.write_text(
        json.dumps(
            asset_collection_to_dict(assets, record_type),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
