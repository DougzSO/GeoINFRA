"""Build a pilot's context GeoJSON files from ``portal.context_build`` (pilot.yaml).

Usage: ``python scripts/build_context_layers.py --pilot <id>``

Each entry of ``portal.context_build`` names an output (relative to
``site/static/data/modelar/``), a ``kind`` and the local inputs:

* ``points``  rows of a table with longitude and latitude columns;
* ``lines``   rows of a table matched by FID (end of ``asset_id``) to the polyline
              features of a local ArcGIS snapshot;
* ``areas``   the same, for polygon features.

Optional ``clip`` (GeoJSON, relative to the portal data folder) cuts lines and areas to
that outline and ``simplify_deg`` thins them (Douglas-Peucker, degrees) to keep the
published file small; both are recorded in the output properties.

``where`` filters rows (column -> allowed values), ``properties`` maps output property
names to table columns and ``join`` adds the supply columns of the pilot's source table
(matched on ``asset_id``). A ``node_map`` entry writes ``{feature id: engine node id}``.
Nothing here is a route, a connection or a validated asset: reference geography only.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import shapely
import yaml
from shapely.geometry import mapping, shape

from geoinfra.arcgis_snapshot import read_features
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / "site/static/data/modelar"


def rows_of(spec: dict) -> list[dict]:
    with (ROOT / spec["table"]).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for column, allowed in (spec.get("where") or {}).items():
        rows = [r for r in rows if r[column] in allowed]
    return rows


def number(value: str | None) -> float | None:
    try:
        return None if value in (None, "") else float(value)
    except ValueError:
        return None


def properties(row: dict, spec: dict, joined: dict | None) -> dict:
    out = {name: row[column] for name, column in spec["properties"].items()}
    if joined is not None:
        out.update(joined)
    return out


def joined_supply(pilot: dict, spec: dict) -> dict[str, dict]:
    join = spec.get("join")
    if not join:
        return {}
    sources = pilot["sources"]
    out = {}
    with (ROOT / sources["table"]).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            values = {
                f"supply_{case}_kt": number(row.get(column))
                for case, column in sources["supply_columns"].items()
            }
            out[row[join["key"]]] = {
                **values,
                "evidence_class": join["evidence_class"],
                "source_id": row[sources["id_column"]],
                "offer_note": row.get(sources["class_column"], ""),
            }
    return out


def build(pilot: dict, spec: dict) -> dict:
    rows = rows_of(spec)
    kind = spec["kind"]
    supply = joined_supply(pilot, spec)
    features = []
    ids_to_nodes = {}
    if kind == "points":
        for row in rows:
            lon, lat = number(row["longitude"]), number(row["latitude"])
            if lon is None or lat is None:
                continue
            extra = None
            if spec.get("join"):
                extra = supply.get(row["asset_id"]) or {
                    f"supply_{c}_kt": None for c in pilot["sources"]["supply_columns"]
                } | {"evidence_class": spec["join"]["evidence_class_missing"]}
            props = properties(row, spec, extra)
            props[spec["id_field"]] = row["asset_id"]
            if extra and "source_id" in extra:
                ids_to_nodes[row["asset_id"]] = extra["source_id"]
            props["lon"], props["lat"] = round(lon, 5), round(lat, 5)
            features.append(
                {
                    "type": "Feature",
                    "properties": props,
                    "geometry": {
                        "type": "Point",
                        "coordinates": [round(lon, 5), round(lat, 5)],
                    },
                }
            )
    else:
        by_fid = {(str(r["layer_id"]), int(r["fid"])): r for r in rows if r["fid"]}
        key, part = ("paths", "LineString") if kind == "lines" else ("rings", "Polygon")
        for snapshot in spec["snapshots"]:
            for feature in read_features(data_path(snapshot)):
                layer = str(spec["layer_by_snapshot"][snapshot])
                row = by_fid.get((layer, feature["attributes"]["FID"]))
                if row is None:
                    continue
                parts = feature["geometry"][key]
                coords = [[[round(x, 5), round(y, 5)] for x, y in p] for p in parts]
                if kind == "lines":
                    geometry = (
                        {"type": part, "coordinates": coords[0]}
                        if len(coords) == 1
                        else {"type": "MultiLineString", "coordinates": coords}
                    )
                else:
                    geometry = {"type": part, "coordinates": coords}
                props = properties(row, spec, None)
                props[spec["id_field"]] = row["asset_id"]
                features.append(
                    {"type": "Feature", "properties": props, "geometry": geometry}
                )
    if spec.get("clip") and kind != "points":
        outline = shapely.union_all(
            [
                shape(f["geometry"])
                for f in json.loads((PORTAL / spec["clip"]).read_text("utf-8"))[
                    "features"
                ]
            ]
        )
        kept = []
        for feature in features:
            geometry = shape(feature["geometry"]).intersection(outline)
            if spec.get("simplify_deg"):
                geometry = geometry.simplify(spec["simplify_deg"])
            if geometry.is_empty:
                continue
            feature["geometry"] = json.loads(
                json.dumps(mapping(shapely.set_precision(geometry, 1e-5)))
            )
            kept.append(feature)
        features = kept
    features.sort(key=lambda f: f["properties"][spec["id_field"]])
    document = {
        "type": "FeatureCollection",
        "name": Path(spec["file"]).stem,
        "properties": {
            "crs": "EPSG:4674",
            "source": spec["source"],
            "status": (
                "reference geography; not a route, a connection or a validated asset"
            ),
            "clipped_to": spec.get("clip"),
            "simplified_deg": spec.get("simplify_deg"),
        },
        "features": features,
    }
    target = PORTAL / spec["file"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(document, separators=(",", ":"), ensure_ascii=False), "utf-8"
    )
    if spec.get("node_map"):
        (PORTAL / spec["node_map"]).write_text(
            json.dumps(
                dict(sorted(ids_to_nodes.items())), indent=1, ensure_ascii=False
            ),
            "utf-8",
        )
    return {
        "file": spec["file"],
        "features": len(features),
        "bytes": target.stat().st_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", required=True)
    args = parser.parse_args()
    pilot = yaml.safe_load(
        (ROOT / f"data/pilots/{args.pilot}/pilot.yaml").read_text("utf-8")
    )
    for spec in (pilot.get("portal") or {}).get("context_build") or []:
        print(json.dumps(build(pilot, spec), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
