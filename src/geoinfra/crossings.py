"""Watercourse crossings counted as events on grid steps (screening only).

A step between two neighbouring cell centres is an event when the straight
segment intersects a drainage line. Each step holds at most one event, of the
highest class it intersects. Order class is the only attribute: width, flow and
crossing method are unknown.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import shapely

# Offsets (row, column) that visit every 8-neighbour pair exactly once.
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def grid_events(
    x: np.ndarray,
    y: np.ndarray,
    land: np.ndarray,
    layers: Sequence[Sequence[shapely.Geometry]],
    band: int = 60,
) -> tuple[np.ndarray, np.ndarray]:
    """Flat cell pairs that cross a drainage line, and the class of each.

    ``x`` and ``y`` are cell-centre coordinates of columns and rows. ``layers``
    are ordered from the lowest to the highest class (returned as 0, 1, ...).
    Work is done in bands of rows to bound memory.
    """
    rows, cols = land.shape
    lines = [np.asarray(layer, dtype=object) for layer in layers]
    trees = [shapely.STRtree(layer) for layer in lines]
    pairs: list[np.ndarray] = []
    classes: list[np.ndarray] = []
    for top in range(0, rows, band):
        starts, ends = [], []
        for dr, dc in DIRECTIONS:
            r, c = np.nonzero(land[top : top + band])
            r = r + top
            nr, nc = r + dr, c + dc
            keep = (nr < rows) & (nc >= 0) & (nc < cols)
            keep[keep] &= land[nr[keep], nc[keep]]
            starts.append(r[keep] * cols + c[keep])
            ends.append(nr[keep] * cols + nc[keep])
        a, b = np.concatenate(starts), np.concatenate(ends)
        if not len(a):
            continue
        ar, ac = np.divmod(a, cols)
        br, bc = np.divmod(b, cols)
        xy = np.stack(
            [np.column_stack([x[ac], y[ar]]), np.column_stack([x[bc], y[br]])], axis=1
        )
        segments = shapely.linestrings(xy)
        segment_tree = shapely.STRtree(segments)
        found = np.full(len(a), -1, np.int8)
        window = shapely.total_bounds(segments)
        for level, (layer, tree) in enumerate(zip(lines, trees, strict=True)):
            near = layer[tree.query(shapely.box(*window))]
            if len(near):
                hits = segment_tree.query(near, predicate="intersects")[1]
                found[np.unique(hits)] = level
        hit = found >= 0
        pairs.append(np.column_stack([a[hit], b[hit]]))
        classes.append(found[hit])
    if not pairs:
        return np.empty((0, 2), np.int64), np.empty(0, np.int8)
    return np.concatenate(pairs), np.concatenate(classes)
