"""Synthetic cost surface for the free-OD timing prototype (ADR-less, timing only).

Writes a raw little-endian float32 array (rows*cols) to the path given. Values are
multipliers >= 1 (smooth noise) with ~5 % excluded cells (inf) in blobs. Not a
geographic product: it only exercises the shortest-path code at a given size.
usage: python make_surface.py <out.f32> <rows> <cols> [seed]
"""

from __future__ import annotations

import sys

import numpy as np


def surface(rows: int, cols: int, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noise = rng.random((rows // 8 + 2, cols // 8 + 2)).astype(np.float32)
    big = np.kron(noise, np.ones((8, 8), np.float32))[:rows, :cols]
    cost = (1.0 + 4.0 * big).astype(np.float32)
    block = np.kron(
        (rng.random((rows // 25 + 2, cols // 25 + 2)) < 0.05).astype(np.uint8),
        np.ones((25, 25), np.uint8),
    )[:rows, :cols].astype(bool)
    cost[block] = np.inf
    # free frame of 2 cells keeps the corners reachable
    cost[:2, :] = cost[-2:, :] = cost[:, :2] = cost[:, -2:] = 1.0
    return cost


if __name__ == "__main__":
    out, r, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    s = int(sys.argv[4]) if len(sys.argv) > 4 else 7
    surface(r, c, s).astype("<f4").tofile(out)
