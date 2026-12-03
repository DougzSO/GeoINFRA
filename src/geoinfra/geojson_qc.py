"""Structural quality checks for GeoJSON FeatureCollections."""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterator
from pathlib import Path
from typing import Any

DEFAULT_REQUIRED_FIELDS = ("Nome_Dut_1", "Categoria")
DEFAULT_LINE_TYPES = {"LineString", "MultiLineString"}


def _positions(value: Any) -> Iterator[tuple[int | float, int | float]]:
    if not isinstance(value, list):
        return
    if (
        len(value) >= 2
        and isinstance(value[0], (int, float))
        and not isinstance(value[0], bool)
        and isinstance(value[1], (int, float))
        and not isinstance(value[1], bool)
    ):
        yield value[0], value[1]
        return
    for item in value:
        yield from _positions(item)


def audit_feature_collection(
    payload: Any,
    *,
    required_fields: tuple[str, ...] = DEFAULT_REQUIRED_FIELDS,
    expected_geometry_types: set[str] | None = None,
) -> dict[str, Any]:
    """Return structural counts and issues; this is not a topology validator."""
    expected = expected_geometry_types or DEFAULT_LINE_TYPES
    issues: list[str] = []
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        return {
            "status": "invalid",
            "features_total": 0,
            "issues": ["Root object must be a GeoJSON FeatureCollection."],
        }

    features = payload.get("features")
    if not isinstance(features, list):
        return {
            "status": "invalid",
            "features_total": 0,
            "issues": ["FeatureCollection.features must be a list."],
        }

    geometry_counts: dict[str, int] = {}
    missing_counts = {field: 0 for field in required_fields}
    seen_ids: set[str] = set()
    duplicate_ids: list[str] = []
    empty_geometries = 0
    invalid_geometries = 0
    coordinate_pairs = 0
    invalid_coordinate_pairs = 0
    features_with_geometry = 0

    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            issues.append(f"features[{index}] is not a GeoJSON Feature.")
            continue
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            properties = {}
            issues.append(f"features[{index}].properties is not an object.")
        for field in required_fields:
            value = properties.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                missing_counts[field] += 1

        feature_id = feature.get("id", properties.get("OBJECTID"))
        if feature_id is not None:
            string_id = str(feature_id)
            if string_id in seen_ids:
                duplicate_ids.append(string_id)
            seen_ids.add(string_id)

        geometry = feature.get("geometry")
        if not isinstance(geometry, dict):
            empty_geometries += 1
            continue
        geometry_type = geometry.get("type")
        if isinstance(geometry_type, str):
            geometry_counts[geometry_type] = geometry_counts.get(geometry_type, 0) + 1
        if geometry_type not in expected:
            invalid_geometries += 1
        positions = list(_positions(geometry.get("coordinates")))
        if not positions:
            empty_geometries += 1
            continue
        features_with_geometry += 1
        for longitude, latitude in positions:
            coordinate_pairs += 1
            invalid_pair = (
                not math.isfinite(float(longitude))
                or not math.isfinite(float(latitude))
                or not -180 <= longitude <= 180
                or not -90 <= latitude <= 90
            )
            if invalid_pair:
                invalid_coordinate_pairs += 1

    if invalid_geometries:
        issues.append(
            f"{invalid_geometries} feature(s) have unexpected geometry types."
        )
    if empty_geometries:
        issues.append(
            f"{empty_geometries} feature(s) have missing or empty geometries."
        )
    if invalid_coordinate_pairs:
        issues.append(
            f"{invalid_coordinate_pairs} coordinate pair(s) are outside "
            "EPSG:4326 bounds or non-finite."
        )
    if duplicate_ids:
        duplicates = ", ".join(sorted(set(duplicate_ids)))
        issues.append(f"Duplicate feature IDs found: {duplicates}.")
    for field, count in missing_counts.items():
        if count:
            issues.append(
                f"{count} feature(s) are missing required attribute {field!r}."
            )

    return {
        "status": "passed" if not issues else "issues_found",
        "features_total": len(features),
        "features_with_geometry": features_with_geometry,
        "geometry_types": geometry_counts,
        "coordinate_pairs": coordinate_pairs,
        "invalid_coordinate_pairs": invalid_coordinate_pairs,
        "empty_geometries": empty_geometries,
        "unexpected_geometry_features": invalid_geometries,
        "duplicate_feature_ids": sorted(set(duplicate_ids)),
        "missing_required_attributes": missing_counts,
        "expected_geometry_types": sorted(expected),
        "coordinate_assumption": "EPSG:4326 longitude/latitude bounds",
        "issues": issues,
        "limitations": [
            "Does not validate topology, self-intersections, network connectivity, "
            "engineering suitability, or source license.",
            "Coordinate range checks assume the GeoJSON coordinates are EPSG:4326.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit a GeoJSON FeatureCollection structurally."
    )
    parser.add_argument("geojson", type=Path, help="GeoJSON file to inspect")
    parser.add_argument(
        "--report", type=Path, help="Optional path to write the JSON report"
    )
    args = parser.parse_args()
    try:
        payload = json.loads(args.geojson.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        parser.error(f"Could not read GeoJSON: {exc}")
    report = audit_feature_collection(payload)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
        print(f"Audit report written: {args.report}")
    else:
        print(rendered)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
