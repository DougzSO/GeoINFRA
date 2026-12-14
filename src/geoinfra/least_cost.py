"""Least-cost paths on a regular grid (screening only, not route engineering)."""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable, Mapping

import numpy as np

Cell = tuple[int, int]


def edge_key(a: int, b: int, size: int) -> int:
    """Direction-free key of the step between two flat cell indices."""
    return min(a, b) * size + max(a, b)


def least_cost_paths(
    cost: np.ndarray,
    start: Cell,
    goals: Mapping[str, Iterable[Cell]],
    edge_cost: Mapping[int, float] | None = None,
) -> dict[str, tuple[float, list[Cell]] | None]:
    """Cheapest path from ``start`` to any cell of each goal (8 neighbours).

    ``cost`` holds positive multipliers per cell; ``inf`` marks exclusion. A step
    costs its length in cells times the mean of both multipliers. A diagonal step
    cannot squeeze between two excluded cells. Unreachable goals map to ``None``.

    ``edge_cost`` adds a charge to single steps (for events such as watercourse
    crossings), keyed by :func:`edge_key` and given in cell units. It is added as
    is: the caller applies any preference factor beforehand.
    """
    rows, cols = cost.shape
    values = cost.ravel().tolist()
    wanted: dict[int, list[str]] = {}
    for name, cells in goals.items():
        for r, c in cells:
            wanted.setdefault(r * cols + c, []).append(name)
    result: dict[str, tuple[float, list[Cell]] | None] = dict.fromkeys(goals)
    pending = set(goals)

    source = start[0] * cols + start[1]
    if math.isinf(values[source]):
        return result
    best = [math.inf] * len(values)
    previous = [-1] * len(values)
    best[source] = 0.0
    queue = [(0.0, source)]
    steps = [
        (dr, dc, math.hypot(dr, dc))
        for dr in (-1, 0, 1)
        for dc in (-1, 0, 1)
        if dr or dc
    ]
    while queue and pending:
        total, node = heapq.heappop(queue)
        if total > best[node]:
            continue
        for name in wanted.get(node, ()):
            if name in pending:
                pending.discard(name)
                path = [node]
                while previous[path[-1]] >= 0:
                    path.append(previous[path[-1]])
                result[name] = (total, [divmod(i, cols) for i in reversed(path)])
        r, c = divmod(node, cols)
        for dr, dc, length in steps:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            other = nr * cols + nc
            if math.isinf(values[other]):
                continue
            if (
                dr
                and dc
                and math.isinf(values[r * cols + nc])
                and math.isinf(values[nr * cols + c])
            ):
                continue
            candidate = total + length * (values[node] + values[other]) / 2
            if edge_cost:
                key = edge_key(node, other, rows * cols)
                if key in edge_cost:
                    candidate += edge_cost[key]
            if candidate < best[other]:
                best[other] = candidate
                previous[other] = node
                heapq.heappush(queue, (candidate, other))
    return result
