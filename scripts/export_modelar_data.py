"""Derived, small artifacts for the portal section Modelar (no raw data)."""

from __future__ import annotations

import csv
import json
import struct
import zlib
from pathlib import Path

import numpy as np
import shapely
from build_hypothetical_corridors import (
    OUTPUT,
    ROOT,
    build_classes,
    read_zip,
    vector_layers,
)
from pyproj import Transformer

SITE = ROOT / "site" / "static" / "data" / "modelar" / "pilot-es"
APP_UNION = ROOT / "data" / "raw" / "lote8c" / "app" / "union.npy"
PIXEL_M = 500

# Colours identify categories; they are not a cost scale.
LAND_USE = {
    "vegetacao_nativa": (27, 94, 89),
    "vegetacao_inicial": (108, 160, 156),
    "restinga_campo": (170, 196, 190),
    "brejo": (103, 169, 207),
    "mangue": (118, 42, 131),
    "massa_dagua": (33, 102, 172),
    "afloramento": (140, 107, 82),
    "urbana_outras": (150, 150, 150),
    "urbana_densa": (82, 82, 82),
}
SLOPE = {
    "declividade_8_15": (222, 210, 190),
    "declividade_15_30": (190, 164, 130),
    "declividade_30_47": (150, 116, 84),
    "declividade_25_45g": (104, 74, 52),
    "declividade_45g": (58, 38, 26),
}
OTHER = {
    "mineracao_concessao": (191, 129, 45),
    "planicie": (158, 188, 218),
    "setor_risco": (136, 65, 157),
}


def write_png(path: Path, image: np.ndarray) -> None:
    height, width = image.shape[:2]
    raw = b"".join(b"\x00" + image[row].tobytes() for row in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data)
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def geojson(path: Path, items: list[tuple[shapely.Geometry, dict]], crs: str) -> None:
    back = Transformer.from_crs(crs, "EPSG:4674", always_xy=True).transform
    features = []
    for geometry, properties in items:
        if geometry is None or geometry.is_empty:
            continue
        moved = shapely.transform(geometry, back, interleaved=False)
        moved = shapely.set_precision(moved, 0.0001)
        if not moved.is_empty:
            features.append(
                {
                    "type": "Feature",
                    "properties": properties,
                    "geometry": json.loads(shapely.to_geojson(moved)),
                }
            )
    path.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def main() -> None:
    parameters = json.loads((OUTPUT / "parameters.json").read_text("utf-8"))
    crs = parameters["crs_grid"]
    vectors = vector_layers(crs)
    grid, classes, _ = build_classes(crs, parameters["cell_m"], vectors)
    SITE.mkdir(parents=True, exist_ok=True)

    # Display the mainland only: the state polygon includes oceanic islands.
    mainland = max(shapely.get_parts(vectors["state"]), key=shapely.area)

    # Raster overlays in Web Mercator, which is how Leaflet stretches images.
    to_web = Transformer.from_crs(crs, "EPSG:3857", always_xy=True)
    west, south, east, north = to_web.transform_bounds(*mainland.bounds)
    width = int((east - west) // PIXEL_M)
    height = int((north - south) // PIXEL_M)
    xs = west + (np.arange(width) + 0.5) * (east - west) / width
    ys = north - (np.arange(height) + 0.5) * (north - south) / height
    xx, yy = np.meshgrid(xs, ys)
    gx, gy = Transformer.from_crs("EPSG:3857", crs, always_xy=True).transform(xx, yy)
    col = np.floor((gx - grid.x0) / grid.cell).astype(int)
    row = np.floor((grid.y0 - gy) / grid.cell).astype(int)
    inside = (row >= 0) & (row < grid.rows) & (col >= 0) & (col < grid.cols)
    for name, palette in (("land_use", LAND_USE), ("slope", SLOPE), ("other", OTHER)):
        image = np.zeros((height, width, 4), np.uint8)
        for key, colour in palette.items():
            hit = np.zeros((height, width), bool)
            hit[inside] = classes[key][row[inside], col[inside]]
            image[hit] = (*colour, 210)
        write_png(SITE / f"{name}.png", image)
    to_geo = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    lon0, lat0 = to_geo.transform(west, south)
    lon1, lat1 = to_geo.transform(east, north)

    def simple(geometry: shapely.Geometry, metres: float = 100):
        return shapely.simplify(geometry, metres, preserve_topology=True)

    # National layers: keep what lies in or within 10 km of the state.
    window = shapely.box(*shapely.buffer(mainland, 10_000).bounds)
    constraints = [
        (simple(part), {"class": name, **parameters["classes"][name]})
        for name in (
            "uc_exclusao",
            "uc_mona_rvs",
            "uc_apa",
            "uc_uso_sustentavel",
            "terra_indigena",
            "quilombola",
            "zona_amortecimento",
            "assentamento",
        )
        # Union slivers below 1 ha are invisible at map scale (display only).
        for part in shapely.get_parts(shapely.intersection(vectors[name], window))
        if part.area >= 10_000
    ]
    # Sites and caves are small: draw the source geometries, not the grid cells.
    for name, layers in (
        (
            "sitio_arqueologico",
            ("iphan_sitios_arq_area_epsg_31984", "iphan_sitios_arq_ponto_epsg_31984"),
        ),
        ("caverna", ("_2020_01_icmbio_cecav_cavernas_es",)),
    ):
        for layer in layers:
            for shape_ in read_zip(layer, []).to_crs(crs).geometry:
                if shape_.geom_type == "Point":
                    shape_ = shape_.buffer(parameters["cell_m"] / 2, quad_segs=2)
                constraints.append(
                    (simple(shape_, 20), {"class": name, **parameters["classes"][name]})
                )
    geojson(SITE / "constraints.geojson", constraints, crs)

    rivers = read_zip(
        "geoft_bho_trecho_drenagem_es", ["nustrahler", "noriocomp"]
    ).query("nustrahler >= 4")
    geojson(
        SITE / "rivers.geojson",
        [
            (
                simple(r.geometry, 150),
                {"name": r.noriocomp or "", "strahler": r.nustrahler},
            )
            for r in rivers.itertuples()
        ],
        crs,
    )
    geojson(SITE / "state.geojson", [(simple(mainland, 250), {})], crs)

    app = shapely.from_wkb(np.load(APP_UNION, allow_pickle=True))
    geojson(SITE / "app.geojson", [(simple(g, 15), {}) for g in app], crs)

    apps = {r["corridor_id"]: r for r in read_csv(OUTPUT / "app_intersections.csv")}
    lines = json.loads((OUTPUT / "corridors.geojson").read_text("utf-8"))
    table = {r["corridor_id"]: r for r in read_csv(OUTPUT / "corridors.csv")}
    for feature in lines["features"]:
        name = feature["properties"]["corridor_id"]
        feature["properties"] = {
            **table[name],
            "car_app_km": apps[name]["car_app_km"],
        }
    (SITE / "corridors.geojson").write_text(
        json.dumps(lines, ensure_ascii=False, separators=(",", ":")), "utf-8"
    )
    original = json.loads(
        (OUTPUT / "baseline_8B" / "corridors.geojson").read_text("utf-8")
    )
    evaluation = {
        r["corridor_id"]: r for r in read_csv(OUTPUT / "original_evaluation.csv")
    }
    for feature in original["features"]:
        feature["properties"] = evaluation[feature["properties"]["corridor_id"]]
    (SITE / "original.geojson").write_text(
        json.dumps(original, ensure_ascii=False, separators=(",", ":")), "utf-8"
    )

    points = []
    assets = {
        r["asset_id"]: r
        for r in read_csv(ROOT / "data" / "networks" / "pilot_es" / "assets.csv")
    }
    for group, kind in (("origins", "origin"), ("destinations", "destination")):
        for key, value in parameters[group].items():
            asset = assets.get(value.get("asset_id", ""))
            if asset:
                points.append(
                    {
                        "id": key,
                        "kind": kind,
                        "name": value["name"],
                        "lat": float(asset["latitude"]),
                        "lon": float(asset["longitude"]),
                    }
                )
    meta = {
        "status": parameters["status"],
        "note": parameters["note"],
        "bounds": [[lat0, lon0], [lat1, lon1]],
        "points": points,
        "origins": {k: v["name"] for k, v in parameters["origins"].items()},
        "destinations": {k: v["name"] for k, v in parameters["destinations"].items()},
        "scenarios": parameters["scenarios"],
        "classes": parameters["classes"],
        "legend": {
            name: [
                [parameters["classes"][key]["label"], "#" + bytes(colour).hex()]
                for key, colour in palette.items()
            ]
            for name, palette in (
                ("land_use", LAND_USE),
                ("slope", SLOPE),
                ("other", OTHER),
            )
        },
    }
    (SITE / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), "utf-8"
    )
    for path in sorted(SITE.iterdir()):
        print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
