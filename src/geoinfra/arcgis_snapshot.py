"""Paged record snapshots of ArcGIS layers and their local profiling.

Snapshots keep the response bytes exactly as received, are never overwritten
and are listed in a manifest with SHA-256 hashes. Profiling and point-in-polygon
classification run locally on those files.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geoinfra.arcgis_audit import ArcGISQueryError

FetchBytes = Callable[[str, dict[str, str]], bytes]
Rings = list[list[list[float]]]


def snapshot_layer(
    fetch: FetchBytes,
    layer_url: str,
    directory: Path,
    *,
    order_by: str,
    geometry: bool,
    page_size: int = 2000,
    extra: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Download all records of a layer page by page; reuse a complete snapshot.

    The manifest is written only after the last page, so a directory without it
    is incomplete and its pages are fetched again.
    """
    manifest_path = directory / "manifest.json"
    if manifest_path.exists():
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    directory.mkdir(parents=True, exist_ok=True)
    params = {
        "where": "1=1",
        "outFields": "*",
        "returnGeometry": "true" if geometry else "false",
        "orderByFields": order_by,
        "resultRecordCount": str(page_size),
        "f": "json",
        **(extra or {}),
    }
    if geometry:
        params.setdefault("outSR", "4674")

    pages: list[dict[str, Any]] = []
    offset = 0
    while True:
        body = fetch(f"{layer_url}/query", {**params, "resultOffset": str(offset)})
        payload = json.loads(body)
        if "error" in payload or "features" not in payload:
            raise ArcGISQueryError(
                f"{layer_url}: {payload.get('error', 'no features')}"
            )
        received = len(payload["features"])
        name = f"page_{len(pages):04d}.json"
        (directory / name).write_bytes(body)
        pages.append(
            {
                "file": name,
                "records": received,
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        )
        offset += received
        if not received or not payload.get("exceededTransferLimit"):
            break

    manifest = {
        "url": layer_url,
        "parameters": params,
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "records": offset,
        "pages": pages,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def read_features(directory: Path) -> Iterator[dict[str, Any]]:
    """Yield features of a complete snapshot, verifying each page hash."""
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for page in manifest["pages"]:
        body = (directory / page["file"]).read_bytes()
        if hashlib.sha256(body).hexdigest() != page["sha256"]:
            raise ValueError(f"Hash mismatch in {directory / page['file']}.")
        yield from json.loads(body)["features"]


def _points(geometry: dict[str, Any]) -> Iterable[list[float]]:
    if "x" in geometry:
        return [[geometry["x"], geometry["y"]]]
    parts = geometry.get("paths") or geometry.get("rings") or []
    return (point for part in parts for point in part)


def profile_features(
    features: Iterable[dict[str, Any]], id_field: str
) -> dict[str, Any]:
    """Count records, ID integrity, missing values, null geometries and extent."""
    records = 0
    ids: Counter[Any] = Counter()
    missing: Counter[str] = Counter()
    fields: set[str] = set()
    without_geometry = 0
    has_geometry = False
    extent: list[float] | None = None

    for feature in features:
        records += 1
        attributes = feature["attributes"]
        ids[attributes.get(id_field)] += 1
        for name, value in attributes.items():
            fields.add(name)
            if value is None or (isinstance(value, str) and not value.strip()):
                missing[name] += 1
        if "geometry" not in feature:
            without_geometry += 1
            continue
        has_geometry = True
        for x, y, *_ in _points(feature["geometry"] or {}):
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue
            if extent is None:
                extent = [x, y, x, y]
            else:
                extent = [
                    min(extent[0], x),
                    min(extent[1], y),
                    max(extent[2], x),
                    max(extent[3], y),
                ]

    return {
        "records": records,
        "unique_ids": len(ids) - (1 if None in ids else 0),
        "null_ids": ids.get(None, 0),
        "missing_values": {name: missing[name] for name in sorted(fields)},
        "records_without_geometry": without_geometry if has_geometry else None,
        "extent": extent,
    }


def point_in_rings(x: float, y: float, rings: Rings) -> bool:
    """Even-odd test over all rings, so holes and multipart polygons work."""
    inside = False
    for ring in rings:
        for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:], strict=False):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


def distance_to_rings_km(x: float, y: float, rings: Rings) -> float:
    """Approximate geodesic distance from a lon/lat point to a polygon.

    Zero inside the polygon; otherwise the distance to the nearest edge on a
    local equirectangular projection, adequate as a screening baseline only.
    """
    if point_in_rings(x, y, rings):
        return 0.0
    kx = 111.32 * math.cos(math.radians(y))
    ky = 110.57
    best = math.inf
    for ring in rings:
        for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:], strict=False):
            ax, ay = (x1 - x) * kx, (y1 - y) * ky
            dx, dy = (x2 - x1) * kx, (y2 - y1) * ky
            length = dx * dx + dy * dy
            t = 0.0 if not length else max(0.0, min(1.0, -(ax * dx + ay * dy) / length))
            best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


class _Area:
    """Polygon with a bounding box and edges bucketed into latitude bands."""

    BANDS = 256

    def __init__(self, name: str, rings: Rings) -> None:
        self.name = name
        xs = [point[0] for ring in rings for point in ring]
        ys = [point[1] for ring in rings for point in ring]
        self.box = (min(xs), min(ys), max(xs), max(ys))
        self._step = (self.box[3] - self.box[1]) / self.BANDS or 1.0
        self._bands: list[list[tuple[float, float, float, float]]] = [
            [] for _ in range(self.BANDS)
        ]
        for ring in rings:
            for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:], strict=False):
                for band in range(self._band(min(y1, y2)), self._band(max(y1, y2)) + 1):
                    self._bands[band].append((x1, y1, x2, y2))

    def _band(self, y: float) -> int:
        return min(self.BANDS - 1, max(0, int((y - self.box[1]) / self._step)))

    def contains(self, x: float, y: float) -> bool:
        west, south, east, north = self.box
        if not (west <= x <= east and south <= y <= north):
            return False
        inside = False
        for x1, y1, x2, y2 in self._bands[self._band(y)]:
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                inside = not inside
        return inside


class AreaIndex:
    """Named polygons for point and polyline lookup."""

    def __init__(self, areas: Iterable[tuple[str, Rings]]) -> None:
        self._areas = [_Area(name, rings) for name, rings in areas]

    def locate(self, x: float, y: float) -> str | None:
        """Return the single containing area, or None if outside or ambiguous."""
        found = [area.name for area in self._areas if area.contains(x, y)]
        return found[0] if len(found) == 1 else None

    def locate_paths(self, paths: list[list[list[float]]]) -> set[str]:
        """Areas containing at least one vertex of a polyline."""
        found: set[str] = set()
        pending = list(self._areas)
        for path in paths:
            for x, y, *_ in path:
                for area in [area for area in pending if area.contains(x, y)]:
                    found.add(area.name)
                    pending.remove(area)
                if not pending:
                    return found
        return found
