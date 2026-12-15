"""Exploratory least-cost trees with a dimensionally explicit cost (SP-1b).

Cost of one grid step between cells ``i`` and ``j``, in kilometre-equivalents::

    d * (1 + mean(P_i, P_j)) + sum_x k_x * e_x

``d``   step length [km]
``P``   sum of level * normalised factor at a cell, dimensionless (a level is
        km-equivalent per km at full cover, a factor is 0..1)
``k_x`` charge per crossing event of type x [km-equivalent per event]
``e_x`` 1 when the step crosses a line of type x, else 0

Levels and charges are sensitivity values, not calibrated coefficients. There
is no co-location term: proximity to an existing pipeline earns no discount.
Results are screening aids, not routes.
"""

from __future__ import annotations

import heapq
import math
from array import array
from collections.abc import Collection, Mapping

import numpy as np

# Same order as geoinfra.crossings: each undirected neighbour pair once.
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def event_masks(shape: tuple[int, int], pairs: np.ndarray) -> list[np.ndarray]:
    """One flat boolean array per direction from the (cell, cell) event pairs."""
    cols = shape[1]
    size = shape[0] * cols
    masks = []
    difference = pairs[:, 1] - pairs[:, 0]
    for dr, dc in DIRECTIONS:
        mask = np.zeros(size, bool)
        mask[pairs[difference == dr * cols + dc, 0]] = True
        masks.append(mask)
    return masks


def step_weights(
    domain: np.ndarray,
    penalty: np.ndarray,
    cell_km: float,
    events: Mapping[str, list[np.ndarray]] | None = None,
    charges: Mapping[str, float] | None = None,
) -> list[np.ndarray]:
    """Cost of every step, per direction, indexed by its first cell (inf: none)."""
    if (penalty[domain] < 0).any():
        raise ValueError("penalties must be >= 0")
    if charges and min(charges.values()) < 0:
        raise ValueError("event charges must be >= 0")
    rows, cols = domain.shape
    node = np.where(domain, 1.0 + penalty, 0.0)
    out = []
    for index, (dr, dc) in enumerate(DIRECTIONS):
        weight = np.full(domain.shape, np.inf)
        a = (slice(0, rows - dr), slice(max(0, -dc), cols - max(0, dc)))
        b = (slice(dr, rows), slice(max(0, dc), cols - max(0, -dc)))
        length = cell_km * math.hypot(dr, dc)
        value = length * (node[a] + node[b]) / 2
        weight[a] = np.where(domain[a] & domain[b], value, np.inf)
        flat = weight.ravel()
        for name, charge in (charges or {}).items():
            flat[events[name][index]] += charge
        out.append(flat)
    return out


def shortest_tree(
    weights: list[np.ndarray],
    shape: tuple[int, int],
    seeds: Mapping[int, float],
    fixed: Collection[int] = (),
    goals: Collection[int] = (),
) -> tuple[array, array]:
    """Cost and predecessor of each cell, from one or several seeded cells.

    ``fixed`` cells keep their seeded cost and predecessor: no path may enter
    them from outside. The search stops once every goal is settled.
    """
    cols = shape[1]
    size = shape[0] * cols
    tables = [
        (dr * cols + dc, array("d", w.astype(np.float64).tobytes()))
        for (dr, dc), w in zip(DIRECTIONS, weights, strict=True)
    ]
    best = array("d", [math.inf]) * size
    previous = array("i", [-1]) * size
    queue = []
    for cell, cost in seeds.items():
        best[cell] = cost
        queue.append((cost, cell))
    heapq.heapify(queue)
    blocked = bytearray(size)
    for cell in fixed:
        blocked[cell] = 1
    pending = set(goals)
    stop_early = bool(pending)
    inf = math.inf
    while queue:
        total, node = heapq.heappop(queue)
        if total > best[node]:
            continue
        if stop_early:
            pending.discard(node)
            if not pending:
                break
        for offset, table in tables:
            for other, step in ((node + offset, node), (node - offset, node - offset)):
                if not 0 <= other < size or step < 0:
                    continue
                weight = table[step]
                if weight == inf or blocked[other]:
                    continue
                candidate = total + weight
                if candidate < best[other]:
                    best[other] = candidate
                    previous[other] = node
                    heapq.heappush(queue, (candidate, other))
    return best, previous


def path_to(previous: array, cell: int) -> list[int]:
    """Cells from ``cell`` back to its seed."""
    path = [cell]
    while previous[path[-1]] >= 0:
        path.append(previous[path[-1]])
    return path
