"""Build the 500 m base grid of the Sao Paulo pilot (SP-1A).

Reads the local layers one page (or one elevation tile) at a time and writes one
array per layer. No weights, no resistance surface and no routing.

Outputs: data/processed/pilot_sp/grid500/ (ignored by Git) and the small
grid_manifest.json / grid_summary.csv in data/networks/pilot_sp/sp1a/.
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import hashlib
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import pyogrio
import shapely
from pyproj import CRS, Proj, Transformer
from shapely.geometry import shape

from geoinfra.grid import (
    NODATA_U8,
    SUB,
    GridSpec,
    cover_count,
    line_cells,
    mark_polygon,
    mask_outside,
)
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
RAW = data_path("data/raw/sp1a")
OUT = ROOT / "data/processed/pilot_sp/grid500"
TRACKED = ROOT / "data/networks/pilot_sp/sp1a"
SITE = ROOT / "site/static/data/modelar/pilot-sp-0"
CNUC = data_path("data/raw/lote8b/layers/cnuc_2025_08.zip")
SOURCE_CRS = "EPSG:4674"
GRID_CRS = (
    "+proj=lcc +lat_1=-20.8 +lat_2=-24.2 +lat_0=-22.5 +lon_0=-48.6 "
    "+x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs +type=crs"
)
CELL = 500.0

VEGETATION = {  # inventory class -> array name, original legend kept in manifest
    "Floresta Estacional Semidecidual": "veg_semideciduous_forest",
    "Floresta Estacional Decidual": "veg_deciduous_forest",
    "Floresta Ombrófila Densa": "veg_dense_rainforest",
    "Floresta Ombrófila Densa das Terras Baixas": "veg_dense_rainforest_lowland",
    "Floresta Ombrófila Mista": "veg_mixed_rainforest",
    "Savana Florestada": "veg_savanna_forested",
    "Savana Arborizada": "veg_savanna_wooded",
    "Savana Gramíneo-lenhosa": "veg_savanna_grassy",
    "Formação Pioneira com Influência Fluvial": "veg_pioneer_fluvial_influence",
    "Formação Pioneira com Influência Fluviomarinha": "veg_pioneer_fluviomarine",
    "Refúgio Ecológico": "veg_ecological_refuge",
}

forward = Transformer.from_crs(
    SOURCE_CRS, CRS.from_user_input(GRID_CRS), always_xy=True
)


def project(geometries):
    return shapely.transform(
        geometries,
        lambda xy: np.column_stack(forward.transform(xy[:, 0], xy[:, 1])),
    )


def pages(layer: str):
    """Yield (projected valid geometries, properties) one downloaded page at a time."""
    for path in sorted((RAW / layer).glob("page-*.geojson")):
        features = json.loads(path.read_text("utf-8"))["features"]
        features = [f for f in features if f["geometry"]]
        geometries = np.array([shape(f["geometry"]) for f in features], dtype=object)
        geometries = project(geometries)
        invalid = ~shapely.is_valid(geometries)
        if invalid.any():  # repaired in memory only; raw files stay untouched
            geometries[invalid] = shapely.make_valid(geometries[invalid])
        yield geometries, [f["properties"] for f in features]


def polygon_group(spec, domain, sources) -> dict[str, np.ndarray]:
    """Cover counts (0..25) for named groups of polygons sharing one lattice."""
    names: list[str] = []
    fine = spec.fine_lattice()
    for geometry, name in sources:
        if name not in names:
            names.append(name)
        for part in shapely.get_parts(geometry):
            if part.geom_type == "Polygon" and not part.is_empty:
                mark_polygon(spec, fine, part, names.index(name))
    return {
        name: mask_outside(cover_count(spec, fine, bit), domain)
        for bit, name in enumerate(names)
    }


def tagged(layer, name_of):
    for geometries, properties in pages(layer):
        for geometry, props in zip(geometries, properties, strict=True):
            yield geometry, name_of(props)


def presence(spec, domain, layer) -> np.ndarray:
    mask = np.zeros(spec.shape, np.uint8)
    for geometries, _ in pages(layer):
        rows, cols, _ = line_cells(spec, geometries)
        mask[rows, cols] = 1
    return mask_outside(mask, domain)


def rivers_ana(spec, domain) -> dict[str, np.ndarray]:
    order = np.zeros(spec.shape, np.uint8)
    missing = np.zeros(spec.shape, np.uint8)
    without = 0
    for geometries, properties in pages("ana_bho_50k"):
        values = np.array([p.get("NUSTRAHLER") or 0 for p in properties])
        without += int((values == 0).sum())
        rows, cols, owner = line_cells(spec, geometries)
        np.maximum.at(order, (rows, cols), values[owner].astype(np.uint8))
        gap = values[owner] == 0
        missing[rows[gap], cols[gap]] = 1
    print(f"  ANA reaches without Strahler order: {without}", flush=True)
    return {
        "ana_strahler_max": mask_outside(order, domain),
        "ana_order_missing": mask_outside(missing, domain),
    }


def point_counts(spec, domain, layer) -> np.ndarray:
    count = np.zeros(spec.shape, np.uint8)
    for geometries, _ in pages(layer):
        xy = shapely.get_coordinates(shapely.point_on_surface(geometries))
        rows, cols, inside = spec.index(xy[:, 0], xy[:, 1])
        np.add.at(count, (rows[inside], cols[inside]), 1)
    return mask_outside(count, domain)


def terrain(spec, domain) -> dict[str, np.ndarray]:
    """Mean slope and elevation per cell; 1 arcsec tiles averaged to 4 arcsec."""
    size = spec.rows * spec.cols
    slope_sum, slope_n = np.zeros(size), np.zeros(size)
    height_sum, height_n = np.zeros(size), np.zeros(size)
    for path in sorted((RAW / "dem").glob("*.hgt.gz")):
        lat, lon = -int(path.name[1:3]), -int(path.name[4:7])
        raw = np.frombuffer(gzip.decompress(path.read_bytes()), ">i2")
        dem = raw.reshape(3601, 3601)[:3600, :3600].astype(np.float32)
        del raw
        dem[dem < -100] = np.nan  # voids and bathymetry: missing, not zero
        blocks = dem.reshape(900, 4, 900, 4)
        good = np.isfinite(blocks)
        total = np.where(good, blocks, 0).sum(axis=(1, 3))
        number = good.sum(axis=(1, 3))
        coarse = np.full((900, 900), np.nan, np.float32)
        np.divide(total, number, out=coarse, where=number > 0)
        del dem, blocks, good
        step = 4 / 3600
        lats = lat + 1 - (np.arange(900) + 0.5) * step
        lons = lon + (np.arange(900) + 0.5) * step
        d_row, d_col = np.gradient(coarse, step * 110_900)
        d_col = d_col / (np.cos(np.radians(lats))[:, None] * (111_320 / 110_900))
        slope = 100 * np.hypot(d_row, d_col)
        x, y = forward.transform(*np.meshgrid(lons, lats))
        rows, cols, inside = spec.index(x, y)
        flat = rows[inside] * spec.cols + cols[inside]
        for values, total_, number_ in (
            (slope[inside], slope_sum, slope_n),
            (coarse[inside], height_sum, height_n),
        ):
            finite = np.isfinite(values)
            total_ += np.bincount(flat[finite], values[finite], size)
            number_ += np.bincount(flat[finite], minlength=size)

    def mean(total_, number_):
        out = np.full(size, np.nan)
        np.divide(total_, number_, out=out, where=number_ > 0)
        return mask_outside(out.reshape(spec.shape), domain)

    return {
        "slope_mean_pct": mean(slope_sum, slope_n),
        "elevation_mean_m": mean(height_sum, height_n),
        "dem_sample_count": mask_outside(
            np.minimum(slope_n, 254).astype(np.uint8).reshape(spec.shape), domain
        ),
    }


def cnuc_polygons():
    frame = pyogrio.read_dataframe(
        f"/vsizip/{CNUC.as_posix()}/cnuc_2025_08.shp",
        bbox=(-53.2, -25.4, -44.1, -19.7),
        columns=["grupo", "categoria"],
        encoding="latin-1",  # needed to read the DBF; values arrive already decoded
    )
    groups = {"Proteção Integral", "Uso Sustentável"}
    if not set(frame.grupo) <= groups:
        raise ValueError(f"unexpected CNUC groups: {set(frame.grupo) - groups}")

    geometries = shapely.make_valid(project(frame.geometry.to_numpy()))
    for geometry, row in zip(geometries, frame.itertuples(), strict=True):
        group, category = row.grupo, row.categoria
        if category.startswith("Reserva Particular"):
            name = "uc_rppn"
        elif category in ("Monumento Natural", "Refúgio de Vida Silvestre"):
            name = "uc_monument_wildlife_refuge"
        elif group == "Proteção Integral":
            name = "uc_park_reserve_station"
        elif category.startswith("Área de Proteção Ambiental"):
            name = "uc_apa"
        else:
            name = "uc_sustainable_use_other"
        yield geometry, name


def reference_pipelines(spec, domain) -> dict[str, np.ndarray]:
    features = json.loads((SITE / "corridors.geojson").read_text("utf-8"))["features"]
    out = {}
    for corridor in ("OSBRA", "GASBOL"):
        geometries = project(
            np.array(
                [
                    shape(f["geometry"])
                    for f in features
                    if f["properties"]["corridor"] == corridor
                    and f["properties"]["role"] == "trunk"
                ],
                dtype=object,
            )
        )
        mask = np.zeros(spec.shape, np.uint8)
        rows, cols, _ = line_cells(spec, geometries)
        mask[rows, cols] = 1
        out[f"ref_{corridor.lower()}"] = mask_outside(mask, domain)
    return out


def build_domain(spec, state) -> np.ndarray:
    x = spec.x0 + (np.arange(spec.cols) + 0.5) * spec.cell
    y = spec.y0 - (np.arange(spec.rows) + 0.5) * spec.cell
    shapely.prepare(state)
    return shapely.contains_xy(state, *np.meshgrid(x, y))


def digest(array: np.ndarray) -> str:
    head = f"{array.dtype}{array.shape}".encode()
    return hashlib.sha256(head + array.tobytes()).hexdigest()


def summarise(name, array, domain) -> dict:
    values = array[domain]
    missing = np.isnan(values) if array.dtype.kind == "f" else values == NODATA_U8
    good = values[~missing]
    return {
        "layer": name,
        "dtype": str(array.dtype),
        "domain_cells": int(domain.sum()),
        "nodata_cells_in_domain": int(missing.sum()),
        "nonzero_cells": int((good != 0).sum()),
        "min": round(float(good.min()), 3) if good.size else "",
        "max": round(float(good.max()), 3) if good.size else "",
        "mean": round(float(good.mean()), 4) if good.size else "",
    }


def main() -> None:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    TRACKED.mkdir(parents=True, exist_ok=True)
    state_lonlat = shapely.union_all(
        [
            shape(f["geometry"])
            for f in json.loads((SITE / "state.geojson").read_text("utf-8"))["features"]
        ]
    )
    state = project(state_lonlat)
    spec = GridSpec.from_bounds(GRID_CRS, CELL, state.bounds)
    domain = build_domain(spec, state)
    print(f"grid {spec.shape}, domain cells {int(domain.sum())}", flush=True)

    groups = {
        "domain": lambda: {"domain": domain.astype(np.uint8)},
        "terrain": lambda: terrain(spec, domain),
        "vegetation": lambda: polygon_group(
            spec,
            domain,
            tagged(
                "datageo_inventario_florestal_2020",
                lambda p: VEGETATION[p["FITOFISION"]],
            ),
        ),
        "land": lambda: {
            **polygon_group(spec, domain, tagged("ibge_water", lambda p: "water_body")),
            **polygon_group(
                spec,
                domain,
                tagged(
                    "ibge_urban",
                    lambda p: {
                        "Densa": "urban_dense",
                        "Pouco densa": "urban_sparse",
                        "Loteamento vazio": "urban_vacant_lots",
                    }[p["Densidade"]],
                ),
            ),
        },
        "territorial": lambda: {
            **polygon_group(spec, domain, tagged("ibge_ti", lambda p: "ti_ibge")),
            **polygon_group(
                spec, domain, tagged("datageo_terras_indigenas", lambda p: "ti_datageo")
            ),
            **polygon_group(
                spec, domain, tagged("ibge_quilombola", lambda p: "quilombola")
            ),
            **polygon_group(spec, domain, cnuc_polygons()),
        },
        "risk": lambda: polygon_group(
            spec,
            domain,
            tagged(
                "datageo_escorregamento",
                lambda p: (
                    "slide_risk_"
                    + {
                        "Baixo": "low",
                        "Médio": "medium",
                        "Alto": "high",
                        "Muito Alto": "very_high",
                    }[p["Risco"]]
                ),
            ),
        ),
        "hydrography": lambda: {
            "ibge_drainage": presence(spec, domain, "ibge_river"),
            **rivers_ana(spec, domain),
        },
        "transport": lambda: {
            "road": presence(spec, domain, "ibge_road"),
            "rail": presence(spec, domain, "ibge_rail"),
        },
        "sensitive": lambda: {
            "cave_count": point_counts(spec, domain, "datageo_cavidades"),
            "geo_palaeo_site_count": point_counts(spec, domain, "datageo_sitios"),
        },
        "reference": lambda: reference_pipelines(spec, domain),
    }

    products, summary = {}, []
    for group, build in groups.items():
        began = time.time()
        arrays = build()
        path = OUT / f"{group}.npz"
        np.savez_compressed(path, **arrays)
        with np.load(path) as stored:  # reopen and compare
            for name, array in arrays.items():
                if digest(stored[name]) != digest(array):
                    raise OSError(f"{name} does not reopen identically")
        products[group] = {
            "file": path.name,
            "bytes": path.stat().st_size,
            "arrays": {n: digest(a) for n, a in arrays.items()},
        }
        summary += [summarise(n, a, domain) for n, a in arrays.items()]
        print(f"{group}: {len(arrays)} arrays, {time.time() - began:.0f} s", flush=True)

    projection = Proj(GRID_CRS)
    border = shapely.get_coordinates(state_lonlat)
    factors = projection.get_factors(border[:, 0], border[:, 1])
    scale = np.asarray(factors.meridional_scale)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    manifest = {
        "grid": spec.to_dict(),
        "source_crs": SOURCE_CRS,
        "domain_rule": "cell centre inside the Sao Paulo state outline",
        "domain_cells": int(domain.sum()),
        "domain_area_km2": round(float(domain.sum()) * (CELL / 1000) ** 2, 1),
        "max_abs_scale_error_on_border": round(float(np.abs(scale - 1).max()), 6),
        "encoding": {
            "polygon_layers": f"uint8 count of {SUB * SUB} samples per cell (0..25)",
            "line_layers": "uint8 presence (1) of at least one line",
            "nodata": "255 for integers, NaN for floats, outside the domain",
            "ana_strahler_max": "0 = no ANA reach or reach without order; "
            "read with ana_order_missing",
        },
        "vegetation_legend": {v: k for k, v in VEGETATION.items()},
        "products": products,
        "inputs": {
            "raw_manifest_sha256": hashlib.sha256(
                (RAW / "manifest.json").read_bytes()
            ).hexdigest(),
            "cnuc_sha256": hashlib.sha256(CNUC.read_bytes()).hexdigest(),
        },
        "run": {
            "executed_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "git_head": head,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "wall_seconds": round(time.time() - started),
        },
    }
    (TRACKED / "grid_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", "utf-8"
    )
    with (TRACKED / "grid_summary.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"done in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
