"""Rasterise the downloaded road layer of one pilot on its own grid.

Usage: ``python scripts/build_road_raster.py --pilot <id>``

Reads ``grid`` of ``data/pilots/<id>/pilot.yaml``: the grid manifest (origin, cell,
size, CRS) and ``road_raster`` (output file, array name, raw folder). Writes one
uint8 array, 1 where a mapped road segment touches the cell and 0 elsewhere, using
the same ``geoinfra.grid.line_cells`` as the SP grid. A rasterisation of mapped
lines, not a verified road network. Output stays in ``data/processed`` (ignored).
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
import yaml
from pyproj import Transformer
from shapely.geometry import shape

from geoinfra.grid import GridSpec, line_cells
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CRS = "EPSG:4674"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", required=True)
    args = parser.parse_args()
    pilot = yaml.safe_load(
        (ROOT / f"data/pilots/{args.pilot}/pilot.yaml").read_text("utf-8")
    )
    spec = pilot["grid"].get("road_raster") or {}
    if not spec.get("source"):
        raise SystemExit("grid.road_raster.source is not declared in pilot.yaml")
    grid = json.loads((ROOT / pilot["grid"]["manifest"]).read_text("utf-8"))["grid"]
    cells = GridSpec(
        grid["crs"], grid["cell"], grid["x0"], grid["y0"], grid["cols"], grid["rows"]
    )
    forward = Transformer.from_crs(SOURCE_CRS, cells.crs, always_xy=True)
    mask = np.zeros(cells.shape, np.uint8)
    pages = sorted(data_path(spec["source"]["raw_folder"]).glob("page-*.geojson"))
    if not pages:
        raise SystemExit("no downloaded pages; run fetch_pilot_road_layer.py first")
    segments = 0
    for path in pages:
        features = [
            f for f in json.loads(path.read_text("utf-8"))["features"] if f["geometry"]
        ]
        geometries = np.array([shape(f["geometry"]) for f in features], dtype=object)
        geometries = shapely.transform(
            geometries,
            lambda xy: np.column_stack(forward.transform(xy[:, 0], xy[:, 1])),
        )
        rows, cols, _ = line_cells(cells, geometries)
        mask[rows, cols] = 1
        segments += len(features)
    target = ROOT / spec["file"]
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target, **{spec["array"]: mask})
    print(
        json.dumps(
            {
                "file": spec["file"],
                "array": spec["array"],
                "segments": segments,
                "road_cells": int(mask.sum()),
                "shape": list(mask.shape),
                "sha256_of_array": hashlib.sha256(mask.tobytes()).hexdigest(),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
