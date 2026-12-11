"""Shared, license-gated conversion of authorized GeoJSON into Assets."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from geoinfra.geospatial_assets import (
    Asset,
    AssetProvenance,
    AssetQuality,
    AssetValidation,
    GeometryReference,
    LayerDataset,
    Source,
    canonical_asset_id,
    validate_asset_collection,
    validate_geojson_geometry,
    validate_layer_dataset,
    validate_source,
)


class IngestionScope(StrEnum):
    PROCESSING = "processing"
    LOCAL_MATERIALIZATION = "local_materialization"
    REDISTRIBUTION = "redistribution"


class LicenseStatus(StrEnum):
    LICENSE_NOT_CONFIRMED = "license_not_confirmed"
    PROCESSING_NOT_AUTHORIZED = "processing_not_authorized"
    REDISTRIBUTION_NOT_AUTHORIZED = "redistribution_not_authorized"
    LICENSE_CONFIRMED = "license_confirmed"


class IngestionStatus(StrEnum):
    INGESTION_BLOCKED = "ingestion_blocked"
    INGESTION_COMPLETED = "ingestion_completed"


@dataclass(frozen=True)
class LicenseDecision:
    status: LicenseStatus
    scope: IngestionScope
    license_name: str | None
    evidence_url: str | None
    reason: str

    @property
    def authorized(self) -> bool:
        return self.status == LicenseStatus.LICENSE_CONFIRMED

    def to_dict(self) -> dict[str, str | None]:
        return {
            "status": self.status.value,
            "scope": self.scope.value,
            "license": self.license_name,
            "evidence_url": self.evidence_url,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class AssetFieldMapping:
    native_id_field: str
    asset_type: str
    geometry_crs: str
    name_field: str | None = None
    geometry_transformation_method: str | None = None
    evidence: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    selection: str = "All features returned by the source query."


@dataclass(frozen=True)
class IngestionReport:
    source_id: str
    layer_id: str
    scope: str
    license_status: str
    ingestion_status: str
    source_uri: str
    license: str | None = None
    license_evidence_url: str | None = None
    acquired_at: str | None = None
    selection: str | None = None
    features_read: int = 0
    assets_created: int = 0
    missing_native_ids: int = 0
    duplicate_native_ids: int = 0
    null_geometries: int = 0
    invalid_geometries: int = 0
    missing_attributes: dict[str, int] = field(default_factory=dict)
    issues: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_version": "1.0.0",
            "source_id": self.source_id,
            "layer_id": self.layer_id,
            "scope": self.scope,
            "license_status": self.license_status,
            "ingestion_status": self.ingestion_status,
            "source_uri": self.source_uri,
            "license": self.license,
            "license_evidence_url": self.license_evidence_url,
            "acquired_at": self.acquired_at,
            "selection": self.selection,
            "features_read": self.features_read,
            "assets_created": self.assets_created,
            "missing_native_ids": self.missing_native_ids,
            "duplicate_native_ids": self.duplicate_native_ids,
            "null_geometries": self.null_geometries,
            "invalid_geometries": self.invalid_geometries,
            "missing_attributes": dict(sorted(self.missing_attributes.items())),
            "issues": list(self.issues),
        }


class IngestionBlockedError(RuntimeError):
    def __init__(
        self,
        decision: LicenseDecision,
        report: IngestionReport,
    ) -> None:
        super().__init__(
            f"{IngestionStatus.INGESTION_BLOCKED.value}: "
            f"{decision.status.value} for {decision.scope.value}: {decision.reason}"
        )
        self.decision = decision
        self.report = report


class LicenseNotConfirmedError(IngestionBlockedError):
    pass


class AssetIngestionError(ValueError):
    def __init__(self, message: str, report: IngestionReport) -> None:
        super().__init__(message)
        self.report = report


def assess_license(
    layer: LayerDataset,
    scope: IngestionScope | str,
) -> LicenseDecision:
    """Assess explicit license evidence and permissions for the requested scope."""
    requested_scope = IngestionScope(scope)
    metadata = layer.catalog_metadata
    license_name = layer.license
    evidence_url = metadata.get("license_evidence_url")
    parsed_url = urlparse(evidence_url) if isinstance(evidence_url, str) else None
    if (
        not isinstance(license_name, str)
        or not license_name.strip()
        or parsed_url is None
        or parsed_url.scheme not in {"http", "https"}
        or not parsed_url.netloc
    ):
        return LicenseDecision(
            status=LicenseStatus.LICENSE_NOT_CONFIRMED,
            scope=requested_scope,
            license_name=license_name if isinstance(license_name, str) else None,
            evidence_url=evidence_url if isinstance(evidence_url, str) else None,
            reason="No dataset-specific license and evidence URL are registered.",
        )

    required_permissions = {
        IngestionScope.PROCESSING: ("processing_authorized",),
        IngestionScope.LOCAL_MATERIALIZATION: (
            "processing_authorized",
            "local_materialization_authorized",
        ),
        IngestionScope.REDISTRIBUTION: (
            "processing_authorized",
            "local_materialization_authorized",
            "redistribution_authorized",
        ),
    }[requested_scope]
    for permission in required_permissions:
        value = metadata.get(permission)
        if value is False:
            status = (
                LicenseStatus.REDISTRIBUTION_NOT_AUTHORIZED
                if permission == "redistribution_authorized"
                else LicenseStatus.PROCESSING_NOT_AUTHORIZED
            )
            return LicenseDecision(
                status=status,
                scope=requested_scope,
                license_name=license_name.strip(),
                evidence_url=evidence_url,
                reason=f"Catalog evidence explicitly denies {permission}.",
            )
        if value is not True:
            return LicenseDecision(
                status=LicenseStatus.LICENSE_NOT_CONFIRMED,
                scope=requested_scope,
                license_name=license_name.strip(),
                evidence_url=evidence_url,
                reason=f"Catalog evidence does not establish {permission}.",
            )

    return LicenseDecision(
        status=LicenseStatus.LICENSE_CONFIRMED,
        scope=requested_scope,
        license_name=license_name.strip(),
        evidence_url=evidence_url,
        reason="License evidence explicitly authorizes the requested scope.",
    )


def _blocked_report(
    layer: LayerDataset,
    decision: LicenseDecision,
) -> IngestionReport:
    return IngestionReport(
        source_id=layer.source_id,
        layer_id=layer.layer_id,
        scope=decision.scope.value,
        license_status=decision.status.value,
        ingestion_status=IngestionStatus.INGESTION_BLOCKED.value,
        source_uri=layer.endpoint,
        license=decision.license_name,
        license_evidence_url=decision.evidence_url,
        issues=(decision.reason,),
    )


def require_license_scope(
    layer: LayerDataset,
    scope: IngestionScope | str,
) -> LicenseDecision:
    decision = assess_license(layer, scope)
    if decision.authorized:
        return decision
    report = _blocked_report(layer, decision)
    error_type = (
        LicenseNotConfirmedError
        if decision.status == LicenseStatus.LICENSE_NOT_CONFIRMED
        else IngestionBlockedError
    )
    raise error_type(decision, report)


def load_authorized_geojson(
    path: Path,
    layer: LayerDataset,
    scope: IngestionScope | str,
) -> dict[str, Any]:
    """Preflight use rights before reading a local GeoJSON file."""
    require_license_scope(layer, scope)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read GeoJSON input {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("GeoJSON input must be an object.")
    return payload


def _native_key(value: Any) -> tuple[str, str] | None:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return type(value).__name__, str(value)


def ingest_feature_collection(
    feature_collection: dict[str, Any],
    source: Source,
    layer: LayerDataset,
    mapping: AssetFieldMapping,
    *,
    acquired_at: str,
    scope: IngestionScope | str = IngestionScope.LOCAL_MATERIALIZATION,
) -> tuple[list[Asset], IngestionReport]:
    """Convert an authorized GeoJSON FeatureCollection into canonical Assets."""
    decision = require_license_scope(layer, scope)
    if layer.source_id != source.source_id:
        raise ValueError(
            f"Layer {layer.layer_id} references {layer.source_id}, not "
            f"source {source.source_id}."
        )
    source_errors = validate_source(source)
    layer_errors = validate_layer_dataset(layer)
    if source_errors or layer_errors:
        raise ValueError(
            "Invalid source/layer metadata: " + "; ".join(source_errors + layer_errors)
        )
    if mapping.native_id_field not in layer.attributes:
        raise ValueError(
            f"Native ID field {mapping.native_id_field!r} is not registered "
            "for this layer."
        )
    if not mapping.asset_type.strip() or not mapping.geometry_crs.strip():
        raise ValueError("asset_type and geometry_crs must be non-empty.")
    if not layer.source_crs:
        raise ValueError("The source layer must have an explicit source CRS.")
    try:
        date.fromisoformat(acquired_at)
    except (TypeError, ValueError) as exc:
        raise ValueError("acquired_at must be an ISO-8601 calendar date.") from exc
    if feature_collection.get("type") != "FeatureCollection":
        raise ValueError("Input must be a GeoJSON FeatureCollection.")
    features = feature_collection.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError(
            "GeoJSON FeatureCollection must contain a non-empty features list."
        )

    properties_by_feature: list[dict[str, Any]] = []
    native_keys: list[tuple[str, str] | None] = []
    geometries: list[dict[str, Any] | None] = []
    geometry_issues: list[tuple[str, ...]] = []
    null_geometries = 0
    invalid_geometries = 0
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"features[{index}] must be a GeoJSON Feature.")
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            raise ValueError(f"features[{index}].properties must be an object.")
        properties_by_feature.append(properties)
        native_keys.append(_native_key(properties.get(mapping.native_id_field)))
        geometry = feature.get("geometry")
        if geometry is None:
            geometries.append(None)
            geometry_issues.append(())
            null_geometries += 1
        elif not isinstance(geometry, dict):
            geometries.append(None)
            geometry_issues.append(("Geometry must be a GeoJSON object or null.",))
            invalid_geometries += 1
        else:
            geometries.append(geometry)
            issues = tuple(validate_geojson_geometry(geometry))
            geometry_issues.append(issues)
            if issues:
                invalid_geometries += 1

    native_id_counts = Counter(key for key in native_keys if key is not None)
    missing_native_ids = sum(key is None for key in native_keys)
    duplicate_native_ids = sum(
        count - 1 for count in native_id_counts.values() if count > 1
    )
    fields = sorted({key for attributes in properties_by_feature for key in attributes})
    missing_attributes = {
        field_name: sum(
            field_name not in attributes
            or attributes[field_name] is None
            or (
                isinstance(attributes.get(field_name), str)
                and not attributes[field_name].strip()
            )
            for attributes in properties_by_feature
        )
        for field_name in fields
    }
    missing_attributes = {
        field_name: count
        for field_name, count in missing_attributes.items()
        if count > 0
    }
    issues: list[str] = []
    if missing_native_ids:
        issues.append(
            f"{missing_native_ids} feature(s) lack {mapping.native_id_field}."
        )
    if duplicate_native_ids:
        issues.append(
            f"{duplicate_native_ids} duplicate {mapping.native_id_field} value(s)."
        )
    if null_geometries:
        issues.append(
            f"{null_geometries} feature(s) have null geometry; source references "
            "will be retained."
        )
    if invalid_geometries:
        issues.append(f"{invalid_geometries} feature(s) have invalid GeoJSON geometry.")
    report = IngestionReport(
        source_id=source.source_id,
        layer_id=layer.layer_id,
        scope=decision.scope.value,
        license_status=decision.status.value,
        ingestion_status=IngestionStatus.INGESTION_BLOCKED.value,
        source_uri=layer.endpoint,
        license=decision.license_name,
        license_evidence_url=decision.evidence_url,
        acquired_at=acquired_at,
        selection=mapping.selection,
        features_read=len(features),
        missing_native_ids=missing_native_ids,
        duplicate_native_ids=duplicate_native_ids,
        null_geometries=null_geometries,
        invalid_geometries=invalid_geometries,
        missing_attributes=missing_attributes,
        issues=tuple(issues),
    )
    if missing_native_ids or duplicate_native_ids or invalid_geometries:
        raise AssetIngestionError(
            "Feature data failed identity or geometry checks; "
            "no collection was written.",
            report,
        )
    if (
        layer.source_crs != mapping.geometry_crs
        and not mapping.geometry_transformation_method
    ):
        raise AssetIngestionError(
            "A declared geometry transformation is required when CRSs differ.",
            replace(
                report,
                issues=(
                    *report.issues,
                    "Geometry CRS differs from the source CRS without a method.",
                ),
            ),
        )

    assets: list[Asset] = []
    for properties, native_key, geometry, issues in zip(
        properties_by_feature, native_keys, geometries, geometry_issues, strict=True
    ):
        if native_key is None:
            raise AssertionError("Native IDs were checked before asset creation.")
        native_id = properties[mapping.native_id_field]
        geometry_type = (
            str(geometry["type"])
            if geometry is not None
            else layer.geometry_type or "Unknown"
        )
        has_geometry = geometry is not None
        asset_evidence = (
            *layer.validation_evidence,
            *mapping.evidence,
            f"License evidence: {decision.evidence_url}",
        )
        quality_issues = list(issues)
        if not has_geometry:
            quality_issues.append(
                "The source response has null geometry; its reference is retained."
            )
        assets.append(
            Asset(
                asset_id=canonical_asset_id(
                    source.source_id,
                    layer.layer_id,
                    mapping.native_id_field,
                    native_id,
                ),
                source_id=source.source_id,
                layer_id=layer.layer_id,
                native_id=native_id,
                native_id_field=mapping.native_id_field,
                identity_status="stable",
                modality=layer.modality,
                asset_type=mapping.asset_type,
                name=(
                    properties.get(mapping.name_field)
                    if mapping.name_field
                    and isinstance(properties.get(mapping.name_field), str)
                    else None
                ),
                geometry=geometry,
                geometry_reference=(
                    GeometryReference(
                        service_endpoint=layer.endpoint,
                        layer_native_id=layer.native_layer_id or layer.layer_id,
                        native_id_field=mapping.native_id_field,
                        native_id=native_id,
                    )
                    if not has_geometry
                    else None
                ),
                geometry_type=geometry_type,
                source_crs=layer.source_crs,
                geometry_crs=mapping.geometry_crs if has_geometry else None,
                source_attributes=dict(properties),
                normalized_attributes={},
                provenance=AssetProvenance(
                    producer=layer.producer,
                    publisher=layer.publisher,
                    endpoint=layer.endpoint,
                    version=layer.version,
                    publication_date=layer.publication_date,
                    reference_date=layer.reference_date,
                    acquired_at=acquired_at,
                    license=decision.license_name,
                ),
                quality=AssetQuality(
                    geometry_status="valid" if has_geometry else "null",
                    identifier_status="stable",
                    native_id_missing=False,
                    duplicate_native_id=False,
                    integrity_status="not_assessed",
                    issues=tuple(quality_issues),
                ),
                validation=AssetValidation(
                    metadata_status="inspected",
                    access_status="service_tested",
                    query_status="feature_sampled",
                    integration_status="not_integrated",
                    content_status="partial",
                    operational_validation_status="not_assessed",
                    evidence=asset_evidence,
                ),
                operational_status=None,
                geometry_transformation=(
                    {
                        "source_crs": layer.source_crs,
                        "target_crs": mapping.geometry_crs,
                        "method": mapping.geometry_transformation_method,
                        "executed_at": acquired_at,
                    }
                    if has_geometry and layer.source_crs != mapping.geometry_crs
                    else None
                ),
                limitations=mapping.limitations,
            )
        )

    validation_errors = validate_asset_collection(
        assets,
        {source.source_id: source},
        {layer.layer_id: layer},
    )
    if validation_errors:
        raise AssetIngestionError(
            "Generated assets failed canonical validation.",
            replace(
                report,
                issues=tuple((*report.issues, *validation_errors)),
            ),
        )
    return assets, replace(
        report,
        assets_created=len(assets),
        ingestion_status=IngestionStatus.INGESTION_COMPLETED.value,
    )
