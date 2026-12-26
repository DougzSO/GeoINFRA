"""Shared definitions of the national free-OD products (ADR-0039).

Grid: IBGE-style Albers equal-area for Brazil (SIRGAS 2000 / GRS80), 1 km cells, padded to
a whole number of 256 x 256 blocks. Equal area keeps the cell share of a polygon layer
honest; distances are not exact (scale error is small inside Brazil and is not corrected).
"""

# ruff: noqa: E501  (long literal messages in manifests and docstrings)

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from pyproj import CRS, Transformer

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
RAW = data_path("data/raw/od")
INTERIM = ROOT / "data" / "interim" / "od"  # ignored by Git
OUT = ROOT / "site" / "static" / "data" / "od"

PROJ4 = (
    "+proj=aea +lat_1=-2 +lat_2=-22 +lat_0=-12 +lon_0=-54 +x_0=0 +y_0=0 "
    "+ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs"
)
CRS_OD = CRS.from_proj4(PROJ4)
GEO = CRS.from_epsg(4674)  # SIRGAS 2000, lon/lat
FWD = Transformer.from_crs(GEO, CRS_OD, always_xy=True)
INV = Transformer.from_crs(CRS_OD, GEO, always_xy=True)

CELL = 1000.0
BLOCK = 256
# Mainland bounding box (oceanic islands are outside the product): lon/lat degrees.
BBOX = (-74.1, -33.9, -34.6, 5.4)


def _extent() -> tuple[float, float, int, int]:
    minx, miny, maxx, maxy = BBOX
    t = np.linspace(0, 1, 400)
    lon = np.concatenate(
        [minx + (maxx - minx) * t] * 2 + [np.full(400, minx), np.full(400, maxx)]
    )
    lat = np.concatenate(
        [np.full(400, miny), np.full(400, maxy)] + [miny + (maxy - miny) * t] * 2
    )
    x, y = FWD.transform(lon, lat)
    x0 = math.floor(x.min() / CELL) * CELL
    y0 = math.ceil(y.max() / CELL) * CELL
    cols = math.ceil((x.max() - x0) / CELL)
    rows = math.ceil((y0 - y.min()) / CELL)
    cols = math.ceil(cols / BLOCK) * BLOCK
    rows = math.ceil(rows / BLOCK) * BLOCK
    return x0, y0, rows, cols


X0, Y0, ROWS, COLS = _extent()


def grid_dict() -> dict:
    return {
        "crs_proj4": PROJ4,
        "crs_note": "Albers equal-area, IBGE-style parameters, GRS80; distance scale error not corrected",
        "cell_m": CELL,
        "x0": X0,
        "y0": Y0,
        "rows": ROWS,
        "cols": COLS,
        "block": BLOCK,
        "origin": "upper-left corner; row grows south, column grows east",
    }


def index(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    col = np.floor((x - X0) / CELL).astype(np.int64)
    row = np.floor((Y0 - y) / CELL).astype(np.int64)
    ok = (row >= 0) & (row < ROWS) & (col >= 0) & (col < COLS)
    return row, col, ok


def cell_center(row: np.ndarray, col: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return X0 + (col + 0.5) * CELL, Y0 - (row + 0.5) * CELL
