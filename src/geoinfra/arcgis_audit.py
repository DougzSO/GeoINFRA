"""Metadata-only audit of ArcGIS Feature Services.

Only service/layer metadata and server-side aggregates (counts, object IDs,
extents, group statistics) are requested. No feature attributes or geometries
are downloaded.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

Fetch = Callable[[str, dict[str, str]], dict[str, Any]]

USER_AGENT = "metadata-audit-client/1.0"
_GEOMETRY_FIELD_NAMES = {"shape__area", "shape__length"}


class ArcGISQueryError(RuntimeError):
    """Raised when a service answers with an error payload or not at all."""


def http_get(
    url: str,
    params: dict[str, str],
    *,
    attempts: int = 3,
    timeout: float = 90,
    pause: float = 5,
) -> bytes:
    """GET a response body, retrying transient failures a bounded number of times.

    Access refusals (HTTP 401/403) are never retried.
    """
    request = urllib.request.Request(
        f"{url}?{urllib.parse.urlencode(params)}",
        headers={"User-Agent": USER_AGENT},
    )
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except OSError as exc:
            refused = getattr(exc, "code", None) in {401, 403}
            if refused or attempt == attempts:
                raise ArcGISQueryError(f"{url}: {exc}") from exc
            time.sleep(pause)
    raise ArcGISQueryError(f"{url}: no attempt was made")


def http_fetch(url: str, params: dict[str, str], **options: Any) -> dict[str, Any]:
    """``http_get`` decoded as a JSON document."""
    try:
        return json.loads(http_get(url, params, **options))
    except ValueError as exc:
        raise ArcGISQueryError(f"{url}: {exc}") from exc


def _get(fetch: Fetch, url: str, params: dict[str, str]) -> dict[str, Any]:
    payload = fetch(url, {**params, "f": "json"})
    if "error" in payload:
        raise ArcGISQueryError(f"{url}: {payload['error']}")
    return payload


def _count(fetch: Fetch, layer_url: str, where: str) -> int:
    payload = _get(
        fetch, f"{layer_url}/query", {"where": where, "returnCountOnly": "true"}
    )
    return int(payload["count"])


def inventory_service(
    fetch: Fetch, service_url: str, *, with_counts: bool = True
) -> list[dict[str, Any]]:
    """List every layer and table of a service, optionally with feature counts.

    A failed count is recorded as ``None`` plus the error; it is never zero.
    """
    root = _get(fetch, service_url, {})
    records = []
    for layer in [*root.get("layers", []), *root.get("tables", [])]:
        record: dict[str, Any] = {
            "layer_id": layer["id"],
            "name": layer.get("name"),
            "geometry_type": layer.get("geometryType"),
            "feature_count": None,
            "error": None,
        }
        if with_counts:
            try:
                record["feature_count"] = _count(
                    fetch, f"{service_url}/{layer['id']}", "1=1"
                )
            except ArcGISQueryError as exc:
                record["error"] = str(exc)
        records.append(record)
    return records


def audit_layer(
    fetch: Fetch, service_url: str, layer_id: int, *, aggregates: bool = True
) -> dict[str, Any]:
    """Collect the schema of a layer and, optionally, its query aggregates.

    Aggregates are counts, ID integrity, extent and missing values.
    """
    layer_url = f"{service_url}/{layer_id}"
    report: dict[str, Any] = {"layer_id": layer_id, "url": layer_url, "errors": []}

    def attempt(step: str, action: Callable[[], Any]) -> Any:
        try:
            return action()
        except (ArcGISQueryError, KeyError) as exc:
            report["errors"].append(f"{step}: {exc}")
            return None

    meta = attempt("metadata", lambda: _get(fetch, layer_url, {}))
    if meta is None:
        return report

    fields = meta.get("fields") or []
    oid_field = meta.get("objectIdField")
    edited = (meta.get("editingInfo") or {}).get("dataLastEditDate")
    reference = (meta.get("extent") or {}).get("spatialReference") or {}
    report.update(
        name=meta.get("name"),
        geometry_type=meta.get("geometryType"),
        source_wkid=reference.get("latestWkid") or reference.get("wkid"),
        object_id_field=oid_field,
        data_last_edit=(
            datetime.fromtimestamp(edited / 1000, UTC).date().isoformat()
            if edited
            else None
        ),
        fields=[
            {
                "name": field["name"],
                "type": field["type"].removeprefix("esriFieldType"),
                "alias": field.get("alias"),
            }
            for field in fields
        ],
    )
    if not aggregates:
        return report
    report["feature_count"] = attempt("count", lambda: _count(fetch, layer_url, "1=1"))

    ids = attempt(
        "object_ids",
        lambda: _get(
            fetch, f"{layer_url}/query", {"where": "1=1", "returnIdsOnly": "true"}
        )["objectIds"],
    )
    if ids is not None:
        report["object_ids"] = {"returned": len(ids), "unique": len(set(ids))}

    report["extent_sirgas2000"] = attempt(
        "extent",
        lambda: _get(
            fetch,
            f"{layer_url}/query",
            {"where": "1=1", "returnExtentOnly": "true", "outSR": "4674"},
        )["extent"],
    )

    missing: dict[str, int | None] = {}
    for field in fields:
        name = field["name"]
        if name == oid_field or name.lower() in _GEOMETRY_FIELD_NAMES:
            continue
        where = f"{name} IS NULL"
        if field["type"] == "esriFieldTypeString":
            where += f" OR {name} = ''"
        missing[name] = attempt(
            f"missing:{name}", lambda where=where: _count(fetch, layer_url, where)
        )
    report["missing_values"] = missing

    state_field = next((f["name"] for f in fields if f["name"].lower() == "uf"), None)
    if state_field and oid_field:
        statistics = json.dumps(
            [
                {
                    "statisticType": "count",
                    "onStatisticField": oid_field,
                    "outStatisticFieldName": "n",
                }
            ]
        )
        rows = attempt(
            "count_by_state",
            lambda: _get(
                fetch,
                f"{layer_url}/query",
                {
                    "where": "1=1",
                    "groupByFieldsForStatistics": state_field,
                    "outStatistics": statistics,
                },
            )["features"],
        )
        if rows is not None:
            report["count_by_state"] = {
                str(row["attributes"].get(state_field)): row["attributes"]["n"]
                for row in rows
            }
    return report
