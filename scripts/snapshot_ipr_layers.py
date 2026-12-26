"""Download priority IPR/PUCRS layers and profile them locally.

Source: PUCRS. Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS
CCUS Brasil. Porto Alegre: IPR, 2024. Use is restricted to non-commercial
purposes with citation. Snapshots stay under data/raw/ (ignored by Git).
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path

from audit_ipr_services import PRIORITY_LAYERS, REFERENCE_SERVICE

from geoinfra.arcgis_audit import ArcGISQueryError, http_get
from geoinfra.arcgis_snapshot import profile_features, read_features, snapshot_layer
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
STATE_LAYER = 21
POLYGON_LAYERS = (52, 520, 65)
# Points and pipelines carry geometry; the national network and polygons are
# taken as attributes only to keep memory and volume small.
WITH_GEOMETRY = {2, 3, 4, 5, 6, 1375, 319, 365, 366, 367, 37, 33, 47, STATE_LAYER}


def paced_get(url: str, params: dict[str, str]) -> bytes:
    time.sleep(0.2)
    return http_get(url, params, attempts=2, timeout=75, pause=3)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory",
        type=Path,
        default=data_path("data/raw/ipr_ccus") / date.today().isoformat(),
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=ROOT / "data" / "interim" / "lote7a" / "ipr-layer-profile.json",
    )
    args = parser.parse_args()

    results: dict[str, dict] = {}
    for layer_id in (*PRIORITY_LAYERS, STATE_LAYER):
        target = args.directory / f"layer_{layer_id:04d}"
        # State limits are simplified (~100 m) and used only for classification.
        extra = {"maxAllowableOffset": "0.001"} if layer_id == STATE_LAYER else None
        try:
            manifest = snapshot_layer(
                paced_get,
                f"{REFERENCE_SERVICE}/{layer_id}",
                target,
                order_by="FID",
                geometry=layer_id in WITH_GEOMETRY,
                extra=extra,
            )
        except (ArcGISQueryError, ValueError) as exc:
            results[str(layer_id)] = {"error": str(exc)}
            print(f"layer {layer_id}: FAIL {exc}", flush=True)
            continue
        profile = profile_features(read_features(target), "FID")
        profile["retrieved_at"] = manifest["retrieved_at"]
        results[str(layer_id)] = profile
        print(f"layer {layer_id}: {profile['records']} records", flush=True)

    # Simplified polygons for point classification and reference distances:
    # saline reservoirs (Paraná), depleted fields and sedimentary basin limits.
    for layer_id in POLYGON_LAYERS:
        try:
            manifest = snapshot_layer(
                paced_get,
                f"{REFERENCE_SERVICE}/{layer_id}",
                args.directory / f"layer_{layer_id:04d}_geometry",
                order_by="FID",
                geometry=True,
                extra={"maxAllowableOffset": "0.005"},
            )
            print(f"polygons {layer_id}: {manifest['records']} records", flush=True)
        except (ArcGISQueryError, ValueError) as exc:
            print(f"polygons {layer_id}: FAIL {exc}", flush=True)

    args.profile.parent.mkdir(parents=True, exist_ok=True)
    args.profile.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"profile: {args.profile}")


if __name__ == "__main__":
    main()
