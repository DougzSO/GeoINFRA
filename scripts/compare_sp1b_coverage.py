"""Spatial coverage and segmentation of the two drainage sources (SP-1b).

Coverage: share of grid steps that meet a mapped line, in 50 km tiles with at
least half of their cells in the state. Segmentation: mean length of a feature
of the downloaded layer (features are not clipped to the state).

Usage: python scripts/compare_sp1b_coverage.py
"""

from __future__ import annotations

import numpy as np
import shapely
from build_sp1a_grid import ROOT, pages
from diagnose_sp1b import load, write

LOCAL = ROOT / "data/processed/pilot_sp/sp1b"
TILE = 100  # cells of 500 m


def main() -> None:
    rows = []
    for name, layer in (("ibge", "ibge_river"), ("ana", "ana_bho_50k")):
        count, total = 0, 0.0
        for geometries, _ in pages(layer):
            count += len(geometries)
            total += float(shapely.length(geometries).sum()) / 1000
        rows.append(("mean_feature_length_km", name, "", round(total / count, 2)))

    arrays, _ = load()
    domain = arrays["domain"] == 1
    tiles = [
        (slice(r, r + TILE), slice(c, c + TILE))
        for r in range(0, domain.shape[0], TILE)
        for c in range(0, domain.shape[1], TILE)
    ]
    tiles = [t for t in tiles if domain[t].sum() >= TILE * TILE / 2]
    with np.load(LOCAL / "events.npz") as stored:
        for name in ("ibge", "ana"):
            flat = np.zeros(domain.size, bool)
            flat[stored[name].ravel()] = True
            cover = flat.reshape(domain.shape) & domain
            share = np.array([cover[t].sum() / domain[t].sum() * 100 for t in tiles])
            for label, q in (("min", 0), ("p10", 10), ("median", 50), ("p90", 90)):
                value = round(float(np.percentile(share, q)), 1)
                rows.append(("percent_of_cells_on_a_line_by_tile", name, label, value))
            rows.append(
                (
                    "percent_of_cells_on_a_line_by_tile",
                    name,
                    "max",
                    round(float(share.max()), 1),
                )
            )
    rows.append(("tiles_50_km", "", "", len(tiles)))
    keys = ("measure", "source", "group", "value")
    write("drainage_coverage.csv", [dict(zip(keys, r, strict=True)) for r in rows])
    for row in rows:
        print(*row)


if __name__ == "__main__":
    main()
