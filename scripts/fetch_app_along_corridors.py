"""CAR permanent preservation areas (APP) crossed by the HYPOTHETICAL corridors.

Queries the GeoBases-ES WFS only for polygons that intersect each line (the full
layer has more than 800 thousand). CAR data are self-declared and cover only
registered rural properties: no APP found does not mean no APP exists.

Defaults query the 8C corridors. Another version needs its own ``--output`` and
``--raw`` so that earlier answers and tables are kept.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from datetime import date
from pathlib import Path

import numpy as np
import requests
import shapely
from pyproj import Transformer
from shapely.geometry import shape

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "networks" / "pilot_es_hypothetical"
RAW = data_path("data/raw/lote8c/app")
WFS = "https://ide.geobases.es.gov.br/geoserver/ows"
LAYER = "geonode:APPS_1"


def fetch(line: shapely.Geometry) -> list[dict]:
    response = requests.post(
        WFS,
        data={
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeNames": LAYER,
            "outputFormat": "application/json",
            "count": 20000,
            "CQL_FILTER": f"INTERSECTS(the_geom, {line.wkt})",
        },
        timeout=300,
    )
    response.raise_for_status()
    payload = response.json()
    if payload["numberMatched"] > len(payload["features"]):
        raise ValueError("APP query truncated")
    return payload["features"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corridors", type=Path, default=OUTPUT / "corridors.geojson")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--raw", type=Path, default=RAW)
    args = parser.parse_args()
    if args.corridors.resolve() != (OUTPUT / "corridors.geojson").resolve() and (
        args.output.resolve() == OUTPUT.resolve() or args.raw.resolve() == RAW.resolve()
    ):
        parser.error("another corridor file needs its own --output and --raw")
    collection = json.loads(args.corridors.read_text("utf-8"))
    project = Transformer.from_crs("EPSG:4674", "EPSG:31984", always_xy=True).transform
    args.raw.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    rows, seen = [], {}
    for feature in collection["features"]:
        name = feature["properties"]["corridor_id"]
        line = shapely.transform(shape(feature["geometry"]), project, interleaved=False)
        line = shapely.set_precision(line, 1)
        # Keyed by geometry, so a recomputed route is queried again.
        cache = args.raw / f"{hashlib.sha256(line.wkb).hexdigest()[:16]}.json"
        if cache.exists():
            features = json.loads(cache.read_text("utf-8"))
        else:
            features = fetch(line)
            cache.write_text(json.dumps(features), "utf-8")
            time.sleep(1)
        areas = [
            f for f in features if str(f["properties"]["cod_tema"]).startswith("APP")
        ]
        geometries = shapely.make_valid(
            np.asarray([shape(f["geometry"]) for f in areas], dtype=object)
        )
        inside = line.intersection(shapely.union_all(geometries))
        for f, geometry in zip(areas, geometries, strict=True):
            seen[f["id"]] = geometry
        rows.append(
            {
                "corridor_id": name,
                "status": "HYPOTHETICAL",
                "car_app_features": len(areas),
                "car_app_km": round(inside.length / 1000, 2),
                "source": "GeoBases-ES APPS_1 (CAR, autodeclarado)",
            }
        )
        print(name, len(areas), rows[-1]["car_app_km"], flush=True)

    with (args.output / "app_intersections.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    np.save(
        args.raw / "union.npy",
        shapely.to_wkb(np.asarray(list(seen.values()), object)),
        allow_pickle=True,
    )
    answers = sorted(args.raw.glob("*.json"))
    record = {
        "source": "GeoBases-ES WFS (CAR, autodeclarado)",
        "url": WFS,
        "layer": LAYER,
        "retrieved": date.today().isoformat(),
        "corridors_sha256": hashlib.sha256(args.corridors.read_bytes()).hexdigest(),
        "query_crs": "EPSG:31984",
        "geometry_type": "polygon",
        "license": "not verified",
        "limitations": "self-declared; registered rural properties only; validation "
        "status not confirmed",
        "answers_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in answers
        },
    }
    (args.output / "app_source.json").write_text(
        json.dumps(record, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
