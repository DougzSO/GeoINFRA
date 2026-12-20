"""National 1 km cost surface for the free-OD product (preset W1 as a HYPOTHESIS; ADR-0039).

Same function as the SP pilot (``scripts/run_sp1b_experiments.py``, ``Context.weights``):
    multiplier = 1 + w_apa*apa + w_urban*urban + w_water*water + w_slope*min(slope%/45, 1)
with the W1 weights (all 1.0, linear slope), each factor being the cell share (0..1) of the
layer. Cells outside Brazil are NoData (0). Encoding (uint8): q = 0 NoData, q in 1..254 maps
linearly to multiplier 1..5 (``mult = 1 + (q - 1) * 4 / 253``). Not included, unlike the
pilot: river, road and rail crossing charges (k = 0.5 in W1), which need event layers.

Inputs: ``data/raw/od`` (acquired) and ``data/interim/od`` (BC250 extracted, slope grid).
Outputs: ``site/static/data/od/surface/b_<row>_<col>.u8.gz`` and ``surface_index.json``.
"""

# ruff: noqa: E501  (long literal messages in manifests and docstrings)

from __future__ import annotations

import gzip
import hashlib
import json
import math
import time

import numpy as np
import pyogrio
import shapely
from od_common import BLOCK, CELL, COLS, FWD, INTERIM, OUT, RAW, ROWS, X0, Y0, grid_dict

SUB = 4
BC250 = INTERIM / "bc250_2026-03-03.gpkg"
W1 = {
    "w_apa": 1.0,
    "w_urban": 1.0,
    "w_water": 1.0,
    "w_slope": 1.0,
    "slope_form": "linear",
}
SLOPE_FULL = 45.0
SCALE = 253  # q-1 spans 0..253 for multiplier 1..5 (max penalty 4)


def project(geoms) -> np.ndarray:
    arr = np.asarray(geoms, dtype=object)

    def fn(xy: np.ndarray) -> np.ndarray:
        x, y = FWD.transform(xy[:, 0], xy[:, 1])
        return np.column_stack([x, y])

    return shapely.transform(arr, fn)


def cover(geoms: np.ndarray) -> np.ndarray:
    """Share (0..1, float32) of each national cell covered by the (projected) polygons."""
    fine = np.zeros((ROWS * SUB, COLS * SUB), np.uint8)
    step = CELL / SUB
    for g in geoms:
        if g is None or g.is_empty:
            continue
        minx, miny, maxx, maxy = g.bounds
        c0 = max(0, math.ceil((minx - X0) / step - 0.5))
        c1 = min(fine.shape[1], math.floor((maxx - X0) / step - 0.5) + 1)
        r0 = max(0, math.ceil((Y0 - maxy) / step - 0.5))
        r1 = min(fine.shape[0], math.floor((Y0 - miny) / step - 0.5) + 1)
        if c0 >= c1 or r0 >= r1:
            continue
        shapely.prepare(g)
        x = X0 + (np.arange(c0, c1) + 0.5) * step
        for top in range(r0, r1, 400):
            bottom = min(top + 400, r1)
            y = Y0 - (np.arange(top, bottom) + 0.5) * step
            xx, yy = np.meshgrid(x, y)
            fine[top:bottom, c0:c1] |= shapely.contains_xy(g, xx, yy).astype(np.uint8)
    out = np.zeros((ROWS, COLS), np.float32)
    for top in range(0, ROWS, 256):
        blk = fine[top * SUB : (top + 256) * SUB].reshape(256, SUB, COLS, SUB)
        out[top : top + 256] = blk.sum(axis=(1, 3), dtype=np.uint16) / (SUB * SUB)
    return out


def main() -> None:
    t0 = time.time()
    info: dict = {}

    def lap(msg: str) -> None:
        print(f"{msg} ({time.time() - t0:.0f}s)", flush=True)

    pais = pyogrio.read_dataframe(BC250, layer="lml_pais_a")
    br = project(pais[pais.sigla == "BR"].geometry.to_numpy())
    domain_share = cover(br)
    domain = domain_share > 0
    info["domain_cells"] = int(domain.sum())
    lap(f"domain {info['domain_cells']} cells")

    cnuc_path = (
        f"/vsizip/{(RAW / 'cnuc/shp_cnuc_2025_08.zip').as_posix()}/cnuc_2025_08.shp"
    )
    uc = pyogrio.read_dataframe(cnuc_path, columns=["categoria", "grupo", "nome_uc"])
    is_apa = uc.categoria.str.contains("Prote", na=False) & uc.categoria.str.contains(
        "Ambiental", na=False
    )
    info["cnuc_features"] = len(uc)
    info["cnuc_apa_features"] = int(is_apa.sum())
    apa = cover(project(uc[is_apa].geometry.to_numpy()))
    other_uc = cover(project(uc[~is_apa].geometry.to_numpy()))
    lap("cnuc")

    urb = pyogrio.read_dataframe(BC250, layer="lml_area_densamente_edificada_a")
    urban = cover(project(urb.geometry.to_numpy()))
    lap("urban")
    wat = pyogrio.read_dataframe(BC250, layer="hid_massa_dagua_a")
    water = cover(project(wat.geometry.to_numpy()))
    lap("water")

    slope = np.load(INTERIM / "slope_mean_pct.npy")
    no_slope = domain & np.isnan(slope)
    info["domain_cells_without_slope"] = int(no_slope.sum())
    slope = np.nan_to_num(slope)  # as in the SP code (nan_to_num); counted above

    f = {
        "apa": np.where(domain, apa, 0),
        "urban": np.where(domain, urban, 0),
        "water": np.where(domain, water, 0),
        "slope": np.clip(slope / SLOPE_FULL, 0, 1),
    }
    penalty = (
        W1["w_apa"] * f["apa"]
        + W1["w_urban"] * f["urban"]
        + W1["w_water"] * f["water"]
        + W1["w_slope"] * f["slope"]
    )
    penalty = np.where(domain, penalty, 0)
    q = np.zeros((ROWS, COLS), np.uint8)
    q[domain] = np.clip(np.rint(penalty[domain] / 4 * SCALE) + 1, 1, 254).astype(
        np.uint8
    )
    np.save(INTERIM / "surface_q.npy", q)
    np.save(INTERIM / "domain.npy", domain)

    d = OUT / "surface"
    d.mkdir(parents=True, exist_ok=True)
    blocks = []
    for br_ in range(ROWS // BLOCK):
        for bc in range(COLS // BLOCK):
            tile = q[br_ * BLOCK : (br_ + 1) * BLOCK, bc * BLOCK : (bc + 1) * BLOCK]
            if not tile.any():
                continue
            raw = tile.tobytes()
            gz = gzip.compress(raw, 9, mtime=0)
            name = f"b_{br_:02d}_{bc:02d}.u8.gz"
            (d / name).write_bytes(gz)
            blocks.append(
                {
                    "file": name,
                    "row": br_,
                    "col": bc,
                    "bytes_gz": len(gz),
                    "sha256_gz": hashlib.sha256(gz).hexdigest(),
                    "land_cells": int((tile > 0).sum()),
                }
            )
    lap(f"{len(blocks)} blocks")

    stats = {
        "mean_multiplier_domain": float(1 + penalty[domain].mean()),
        "share_cells_apa_gt0": float((f["apa"][domain] > 0).mean()),
        "share_cells_urban_gt0": float((f["urban"][domain] > 0).mean()),
        "share_cells_water_gt0": float((f["water"][domain] > 0).mean()),
        "mean_slope_pct_domain": float(slope[domain].mean()),
        "share_cells_other_uc_gt0_not_in_surface": float((other_uc[domain] > 0).mean()),
    }
    index = {
        "schema": "geoinfra.od.surface/1",
        "status": "HYPOTHESIS: preset W1 weights and the SP factors applied to national layers; "
        "screening surface, not validated; not comparable cell by cell with the 500 m pilots",
        "grid": grid_dict(),
        "encoding": {
            "dtype": "uint8",
            "block_file": "gzip of row-major uint8, 256 x 256, row 0 = north",
            "q0": "NoData (outside Brazil)",
            "q_1_254": "multiplier = 1 + (q - 1) * 4 / 253  (1 = no penalty, 5 = all four factors at maximum)",
            "scale_denominator": SCALE,
        },
        "function": "multiplier = 1 + w_apa*apa + w_urban*urban + w_water*water + w_slope*min(slope_pct/45,1)",
        "preset": {"name": "W1", **W1, "status": "HYPOTHESIS"},
        "step_cost_rule": "8 neighbours, step = length_km * (m_a + m_b) / 2, as geoinfra.exploratory.step_weights",
        "not_included": [
            "river, road and rail crossing charges (k=0.5 in W1)",
            "exclusion classes (parks, indigenous land, quilombola): not used by W1 in the pilot either",
            "CNUC categories other than APA (counted in stats, not in the multiplier)",
        ],
        "sources": [
            "SRTM v4.1 3 arc-second (slope, mean of every 2nd pixel per cell)",
            "IBGE BC250 2025 (country, densely built-up areas, water bodies)",
            "CNUC 2025_08 (APA = category 'Area de Protecao Ambiental')",
        ],
        "stats": stats,
        "info": info,
        "blocks": blocks,
        "totals": {
            "blocks": len(blocks),
            "bytes_gz": sum(b["bytes_gz"] for b in blocks),
            "grid_blocks": (ROWS // BLOCK) * (COLS // BLOCK),
        },
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "surface_index.json").write_text(
        json.dumps(index, indent=1), encoding="utf-8"
    )
    lap(f"done: {index['totals']['bytes_gz'] / 1e6:.2f} MB gz in {len(blocks)} blocks")


if __name__ == "__main__":
    main()
