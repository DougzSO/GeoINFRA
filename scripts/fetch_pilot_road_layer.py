"""Download the IBGE road layer of one pilot, as declared in its pilot.yaml.

Usage: ``python scripts/fetch_pilot_road_layer.py --pilot <id>``

Reads ``grid.road_raster.source`` (raw_folder, wfs_layer, extent) and reuses the
paged WFS reader of ``fetch_sp1a.py``, so the SP and every other pilot are fetched
by the same code. The layer is cut by the rectangle of the declared extent file.
Existing pages are kept (a new run resumes). A manifest with URL, date, feature
count and SHA-256 is written next to the pages.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import fetch_sp1a
import shapely
import yaml
from shapely.geometry import shape

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", required=True)
    args = parser.parse_args()
    pilot = yaml.safe_load(
        (ROOT / f"data/pilots/{args.pilot}/pilot.yaml").read_text("utf-8")
    )
    source = (pilot["grid"].get("road_raster") or {}).get("source")
    if not source:
        raise SystemExit("grid.road_raster.source is not declared in pilot.yaml")
    folder = data_path(source["raw_folder"])
    extent = json.loads((ROOT / source["extent"]).read_text("utf-8"))["features"]
    bounds = shapely.union_all([shape(f["geometry"]) for f in extent]).bounds
    fetch_sp1a.OUT = folder.parent
    record = fetch_sp1a.wfs_layer(
        folder.name, fetch_sp1a.IBGE, source["wfs_layer"], 5000, bounds
    )
    record["retrieved_at"] = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    record["extent_bounds_epsg4674"] = [round(v, 5) for v in bounds]
    (folder / "manifest.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False), "utf-8"
    )
    print(
        f"{folder.name}: {record['features']}/{record['expected']}"
        f" complete={record['complete']}"
    )
    return 0 if record["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
