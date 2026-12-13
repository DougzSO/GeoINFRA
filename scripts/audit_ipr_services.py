"""Audit the public IPR/PUCRS CCUS Feature Services (metadata and aggregates only).

Writes a JSON report under data/interim/ (ignored by Git) and a layer matrix CSV.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from datetime import date
from pathlib import Path

from geoinfra.arcgis_audit import (
    ArcGISQueryError,
    Fetch,
    audit_layer,
    http_fetch,
    inventory_service,
)

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://services.arcgis.com/vEVoKw4XKeMwoN40/arcgis/rest/services"
# Database_05 is the service referenced by the official Web Experience.
REFERENCE_SERVICE = f"{BASE}/Database_05_set_publico_WFL1/FeatureServer"
OTHER_SERVICE = f"{BASE}/Database_08_agosto_publico_WFL1/FeatureServer"
PRIORITY_LAYERS = (
    # emitting units and emissions
    2, 3, 4, 5, 6, 1375, 7, 8, 9, 10, 11, 12, 325, 1377,
    # transport network, terminals, ports and pipelines
    29, 365, 319, 366, 367, 37, 33,
    # storage information and CCUS projects
    47, 50, 885, 1057, 518, 520, 52,
    # environmental and territorial restrictions
    275, 281, 287, 293,
)  # fmt: skip


def cached_fetch(cache: Path, timeout: float, max_failures: int) -> Fetch:
    """Pace, log and cache requests so that a rerun resumes where it stopped.

    Only successful answers are cached. After ``max_failures`` consecutive failed
    queries, further uncached queries are skipped instead of sent to the service.
    """
    cache.mkdir(parents=True, exist_ok=True)
    total = 0
    failures = 0

    def fetch(url: str, params: dict[str, str]) -> dict:
        nonlocal total, failures
        total += 1
        key = json.dumps([url, params], sort_keys=True)
        entry = cache / f"{hashlib.sha256(key.encode()).hexdigest()}.json"
        label = f"#{total} {url.split('/services/')[-1]} {params.get('where', '')}"
        if entry.exists():
            print(f"{label} cached", flush=True)
            return json.loads(entry.read_text(encoding="utf-8"))
        is_query = url.endswith("/query")
        if is_query and failures >= max_failures:
            raise ArcGISQueryError("skipped: query endpoint unavailable in this run")
        time.sleep(0.2)
        started = time.monotonic()
        try:
            payload = http_fetch(url, params, attempts=1, timeout=timeout)
        except ArcGISQueryError as exc:
            payload = None
            problem: Exception = exc
        ok = payload is not None and "error" not in payload
        if is_query:
            failures = 0 if ok else failures + 1
        state = "ok" if ok else "FAIL"
        print(f"{label} {state} {time.monotonic() - started:.1f}s", flush=True)
        if payload is None:
            raise problem
        if ok:
            entry.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return payload

    return fetch


def write_matrix(
    path: Path, reference: list, other: list, layers: list, profile: dict
) -> None:
    """One row per layer of either service; counts only where actually obtained."""
    audited = {item["layer_id"]: item for item in layers if "fields" in item}
    reference_ids = {row["layer_id"] for row in reference}
    other_ids = {row["layer_id"] for row in other}
    rows = [*reference, *(r for r in other if r["layer_id"] not in reference_ids)]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "layer_id",
                "name",
                "geometry_type",
                "in_database_05",
                "in_database_08",
                "state",
                "feature_count_database_05",
            ]
        )
        for row in sorted(rows, key=lambda item: item["layer_id"]):
            layer_id = row["layer_id"]
            item = audited.get(layer_id)
            writer.writerow(
                [
                    layer_id,
                    row["name"],
                    row["geometry_type"],
                    layer_id in reference_ids,
                    layer_id in other_ids,
                    "features_queried"
                    if str(layer_id) in profile
                    else "metadata_inspected"
                    if item
                    else "identified",
                    profile.get(str(layer_id), {}).get("records")
                    or (item or {}).get("feature_count", ""),
                ]
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report",
        type=Path,
        default=ROOT / "data" / "interim" / "lote7a" / "ipr-audit-report.json",
    )
    parser.add_argument(
        "--matrix", type=Path, default=ROOT / "docs" / "data" / "ipr-layer-matrix.csv"
    )
    parser.add_argument(
        "--cache",
        type=Path,
        default=ROOT / "data" / "interim" / "lote7a" / "cache",
        help="delete this directory to force a new retrieval",
    )
    parser.add_argument("--timeout", type=float, default=65)
    parser.add_argument("--max-failures", type=int, default=3)
    parser.add_argument(
        "--aggregates",
        action="store_true",
        help="also request counts, object IDs, extents and missing values",
    )
    args = parser.parse_args()

    fetch = cached_fetch(args.cache, args.timeout, args.max_failures)
    reference = inventory_service(fetch, REFERENCE_SERVICE, with_counts=False)
    other = inventory_service(fetch, OTHER_SERVICE, with_counts=False)
    layers: list = []

    def save() -> None:
        report = {
            "retrieved": date.today().isoformat(),
            "reference_service": REFERENCE_SERVICE,
            "layers": layers,
        }
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        profile_path = args.report.parent / "ipr-layer-profile.json"
        profile = (
            json.loads(profile_path.read_text(encoding="utf-8"))
            if profile_path.exists()
            else {}
        )
        profile = {key: value for key, value in profile.items() if "records" in value}
        write_matrix(args.matrix, reference, other, layers, profile)

    for position, layer_id in enumerate(PRIORITY_LAYERS, start=1):
        layers.append(
            audit_layer(fetch, REFERENCE_SERVICE, layer_id, aggregates=args.aggregates)
        )
        save()
        print(
            f"== layer {layer_id} ({position}/{len(PRIORITY_LAYERS)}): "
            f"{len(layers[-1]['errors'])} error(s)",
            flush=True,
        )
    print(f"report: {args.report}\nmatrix: {args.matrix}")


if __name__ == "__main__":
    main()
