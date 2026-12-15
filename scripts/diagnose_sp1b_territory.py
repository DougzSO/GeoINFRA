"""Territorial diagnostics of the three-drainage networks (SP-1b). No weights.

Land cover is read on its own 1 km statistical grid (IBGE, 2020): each network
step is sampled along its length and nothing is resampled to 500 m. Protected
units crossed are listed by name; cave records appear only as totals.

Usage: python scripts/diagnose_sp1b_territory.py --root <external data root>
"""

from __future__ import annotations

import argparse
import collections
import json
import os
from pathlib import Path

import numpy as np
import pyogrio
import shapely
from build_sp1a_grid import CNUC, forward, project
from diagnose_sp1b import TRACKED, write
from pyproj import Transformer
from run_sp1b_experiments import LOCAL, Model
from shapely.geometry import shape

LAND = "raw/sp/land_cover/ibge_cobertura-uso-terra_sp_2020"
ALBERS = (
    "+proj=aea +lat_0=-12 +lon_0=-54 +lat_1=-2 +lat_2=-22 "
    "+x_0=5000000 +y_0=10000000 +ellps=GRS80 +units=m"
)
MOSAIC = ("Mosaico",)
PIECES = 10
STRICT = ("Parque", "Reserva Biológica", "Estação Ecológica", "Monumento", "Refúgio")


class LandCover:
    """The 1 km cells as a lattice in the IBGE Albers projection."""

    def __init__(self, root: Path) -> None:
        to_albers = Transformer.from_crs("EPSG:4674", ALBERS, always_xy=True)
        cells: dict = {}
        offsets = []
        for path in sorted((root / LAND).glob("*.geojson")):
            for f in json.loads(path.read_text("utf-8"))["features"]:
                ring = f["geometry"]["coordinates"]
                while isinstance(ring[0][0], list):
                    ring = ring[0]
                x, y = to_albers.transform(*np.array(ring[:-1]).T)
                cx, cy = float(np.mean(x)), float(np.mean(y))
                key = (int(cx // 1000), int(cy // 1000))
                offsets.append((cx % 1000, cy % 1000))
                cells[key] = f["properties"]["classe"]
        spread = np.array(offsets)
        # Cells clipped at the state border move their centre; most must not.
        aligned = float((np.abs(spread - 500) < 20).all(1).mean())
        if aligned < 0.95:
            raise SystemExit(f"land cover is not a 1 km lattice: {aligned:.2f}")
        self.cells, self.aligned = cells, aligned
        self.from_grid = Transformer.from_crs(
            forward.target_crs, ALBERS, always_xy=True
        )
        self.edge = {
            key
            for key, value in cells.items()
            if any(
                cells.get((key[0] + i, key[1] + j), value) != value
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
            )
        }

    def keys(self, xy: np.ndarray) -> list[tuple[int, int]]:
        x, y = self.from_grid.transform(*xy.T)
        return list(zip((x // 1000).astype(int), (y // 1000).astype(int), strict=True))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=os.environ.get("GEOINFRA_DATA_ROOT"))
    args = parser.parse_args()
    if not args.root:
        parser.error("set --root or GEOINFRA_DATA_ROOT")
    model = Model()
    grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    cols = model.shape[1]
    land = LandCover(Path(args.root))

    def centres(cells: np.ndarray) -> np.ndarray:
        row, col = np.divmod(cells, cols)
        return np.column_stack(
            [
                grid["x0"] + (col + 0.5) * grid["cell"],
                grid["y0"] - (row + 0.5) * grid["cell"],
            ]
        )

    with np.load(LOCAL / "networks_three.npz") as stored:
        networks = {k: stored[k] for k in stored.files if not k.endswith("_W1")}

    table = pyogrio.read_dataframe(
        f"/vsizip/{CNUC.as_posix()}/cnuc_2025_08.shp",
        bbox=(-53.2, -25.4, -44.1, -19.7),
        columns=["nome_uc", "categoria", "esfera", "pl_manejo"],
        encoding="latin-1",  # needed to read the DBF; values arrive already decoded
    )
    strict = table.categoria.str.startswith(STRICT) | table.categoria.str.contains(
        "Particular"
    )
    table = table[strict].reset_index(drop=True)
    units = shapely.make_valid(project(table.geometry.to_numpy()))

    cover_rows, unit_rows, cave_rows = [], [], []
    for name, pairs in networks.items():
        method, drainage = name.rsplit("_", 1)
        length = model.lengths(pairs)
        a, b = centres(pairs[:, 0]), centres(pairs[:, 1])
        km: collections.Counter = collections.Counter()
        edge = 0.0
        for piece in range(PIECES):
            keys = land.keys(a + (b - a) * (piece + 0.5) / PIECES)
            for key, step in zip(keys, length / PIECES, strict=True):
                km[land.cells.get(key, "no cell")] += step
                edge += step * (key in land.edge)
        total = float(length.sum())
        head = {"drainage": drainage, "method": method}
        for label, value in km.most_common():
            cover_rows.append(
                head
                | {
                    "class": label,
                    "km": round(float(value), 1),
                    "percent": round(100 * float(value) / total, 1),
                }
            )
        mosaic = sum(v for k, v in km.items() if k.startswith(MOSAIC))
        for label, value in (
            ("(mixed class: mosaic)", mosaic),
            ("(in a cell beside another class)", edge),
        ):
            cover_rows.append(
                head
                | {
                    "class": label,
                    "km": round(float(value), 1),
                    "percent": round(100 * float(value) / total, 1),
                }
            )

        lines = shapely.multilinestrings(shapely.linestrings(np.stack([a, b], axis=1)))
        for j in shapely.STRtree(units).query(lines, predicate="intersects"):
            inside = float(shapely.length(shapely.intersection(lines, units[j]))) / 1000
            if inside:
                unit_rows.append(
                    head
                    | {
                        "unit": table.nome_uc[j],
                        "category": table.categoria[j],
                        "sphere": table.esfera[j],
                        "management_plan_field": table.pl_manejo[j],
                        "km": round(inside, 1),
                    }
                )
        cells = np.unique(pairs)
        datageo = model.aggregate_only["cave_record"].ravel()
        cave_rows.append(
            head
            | {
                "layer": "datageo",
                "network_cells_with_a_record": int(datageo[cells].sum()),
            }
        )

    # CANIE cells: counted against the same grid, only totals leave this function.
    features = [
        f
        for path in sorted(
            (Path(args.root) / "restricted/sp/heritage").rglob("*.geojson")
        )
        for f in json.loads(path.read_text("utf-8"))["features"]
    ]
    xy = shapely.get_coordinates(
        shapely.centroid(
            project(np.array([shape(f["geometry"]) for f in features], dtype=object))
        )
    )
    col = ((xy[:, 0] - grid["x0"]) // grid["cell"]).astype(int)
    row = ((grid["y0"] - xy[:, 1]) // grid["cell"]).astype(int)
    keep = (col >= 0) & (col < cols) & (row >= 0) & (row < model.shape[0])
    canie = np.zeros(model.domain.size, bool)
    canie[row[keep] * cols + col[keep]] = True
    canie &= model.domain.ravel()
    for name, pairs in networks.items():
        method, drainage = name.rsplit("_", 1)
        cave_rows.append(
            {"drainage": drainage, "method": method, "layer": "canie"}
            | {"network_cells_with_a_record": int(canie[np.unique(pairs)].sum())}
        )

    # Agreement of the two vegetation sources at the 500 m cell centres.
    forest = model.exposure["native_forest"].ravel()
    inside = np.flatnonzero(model.domain.ravel())
    keys = land.keys(centres(inside))
    classes = np.array([land.cells.get(k, "no cell") for k in keys])
    veg_rows = []
    for label, mask in (
        ("inventory forest share above 0.5", forest[inside] > 0.5),
        ("inventory forest share 0", forest[inside] == 0),
    ):
        for value, count in collections.Counter(classes[mask]).most_common():
            veg_rows.append(
                {
                    "inventory_2020": label,
                    "ibge_2020_class": value,
                    "percent_of_cells": round(100 * count / int(mask.sum()), 1),
                }
            )
    write("landcover_exposure.csv", cover_rows)
    write("landcover_vegetation_agreement.csv", veg_rows)
    write("protected_units_crossed.csv", unit_rows)
    write("cave_exposure.csv", cave_rows)
    print(f"land cover cells {len(land.cells)}, aligned {land.aligned:.3f}")


if __name__ == "__main__":
    main()
