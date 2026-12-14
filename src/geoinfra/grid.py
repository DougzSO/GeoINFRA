"""Aligned square grid and memory-bounded rasterisation of vector features.

Coordinates are projected metres. Polygon cover is sampled on a finer lattice
(``SUB`` x ``SUB`` points per cell) so that small features are kept as a cell
fraction instead of being lost to a cell-centre rule.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np

SUB = 5  # sample points per cell side
NODATA_U8 = 255


@dataclass(frozen=True)
class GridSpec:
    """North-up grid; ``x0``/``y0`` is the upper-left corner."""

    crs: str
    cell: float
    x0: float
    y0: float
    cols: int
    rows: int

    @classmethod
    def from_bounds(cls, crs: str, cell: float, bounds) -> GridSpec:
        """Cover the bounds, with edges snapped to multiples of the cell size."""
        minx, miny, maxx, maxy = bounds
        x0 = math.floor(minx / cell) * cell
        y0 = math.ceil(maxy / cell) * cell
        cols = math.ceil((maxx - x0) / cell)
        rows = math.ceil((y0 - miny) / cell)
        return cls(crs, cell, x0, y0, cols, rows)

    @property
    def shape(self) -> tuple[int, int]:
        return self.rows, self.cols

    def to_dict(self) -> dict:
        return asdict(self)

    def index(self, x, y) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Row and column of each point and a mask of the points inside."""
        col = np.floor((np.asarray(x) - self.x0) / self.cell).astype(np.int64)
        row = np.floor((self.y0 - np.asarray(y)) / self.cell).astype(np.int64)
        inside = (row >= 0) & (row < self.rows) & (col >= 0) & (col < self.cols)
        return row, col, inside

    def fine_lattice(self) -> np.ndarray:
        """Empty bit lattice used to accumulate polygon cover."""
        return np.zeros((self.rows * SUB, self.cols * SUB), np.uint16)


def mark_polygon(spec: GridSpec, fine: np.ndarray, geometry, bit: int) -> None:
    """Set ``bit`` on every sample point inside the geometry."""
    import shapely

    step = spec.cell / SUB
    minx, miny, maxx, maxy = geometry.bounds
    c0 = max(0, math.ceil((minx - spec.x0) / step - 0.5))
    c1 = min(fine.shape[1], math.floor((maxx - spec.x0) / step - 0.5) + 1)
    r0 = max(0, math.ceil((spec.y0 - maxy) / step - 0.5))
    r1 = min(fine.shape[0], math.floor((spec.y0 - miny) / step - 0.5) + 1)
    if c0 >= c1 or r0 >= r1:
        return
    shapely.prepare(geometry)
    x = spec.x0 + (np.arange(c0, c1) + 0.5) * step
    # Row blocks keep the coordinate arrays small for very large polygons.
    for top in range(r0, r1, 500):
        bottom = min(top + 500, r1)
        y = spec.y0 - (np.arange(top, bottom) + 0.5) * step
        xx, yy = np.meshgrid(x, y)
        inside = shapely.contains_xy(geometry, xx, yy)
        fine[top:bottom, c0:c1][inside] |= np.uint16(1 << bit)


def cover_count(spec: GridSpec, fine: np.ndarray, bit: int) -> np.ndarray:
    """Number of the ``SUB**2`` samples of each cell carrying ``bit``."""
    out = np.zeros(spec.shape, np.uint8)
    for top in range(0, spec.rows, 200):
        bottom = min(top + 200, spec.rows)
        block = (fine[top * SUB : bottom * SUB] >> bit) & 1
        block = block.reshape(bottom - top, SUB, spec.cols, SUB)
        out[top:bottom] = block.sum(axis=(1, 3), dtype=np.uint16)
    return out


def line_cells(spec: GridSpec, geometries) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cells touched by each line: rows, columns and the index of the line."""
    import shapely

    dense = shapely.segmentize(np.asarray(geometries, dtype=object), spec.cell / 10)
    xy, owner = shapely.get_coordinates(dense, return_index=True)
    row, col, inside = spec.index(xy[:, 0], xy[:, 1])
    return row[inside], col[inside], owner[inside]


def mask_outside(values: np.ndarray, domain: np.ndarray) -> np.ndarray:
    """Copy with NoData outside the study domain (255, or NaN for floats)."""
    out = values.astype(np.float32 if values.dtype.kind == "f" else np.uint8)
    out[~domain] = np.nan if out.dtype.kind == "f" else NODATA_U8
    return out
