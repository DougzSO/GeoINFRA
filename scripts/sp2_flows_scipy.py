"""Independent SciPy formulation of the SP-2.4 flow problems (development only).

This module never imports ``geoinfra.lp`` and never receives the internal
solver's problem or solution. It rebuilds the model from the plain edge list
(child cell, parent cell, length), the offers and the root, and solves it with
``scipy.optimize.linprog`` (HiGHS). SciPy is a development dependency used only
to cross-check the internal solver; the platform runs without it.

Model (per tree, flows in the unit of the offers, edges directed child -> parent):

    required:  min  sum_e length_e x_e
               s.t. out(n) - in(n) - s_n = 0   for every non-root cell n
                    0 <= s_n <= offer_n,   sum_n s_n = sum_n offer_n,   x_e >= 0
    capacity:  max  sum_n s_n   (hypothetical per-edge limits, see the report)
               s.t. the same conservation rows, 0 <= x_e <= cap_e

The root row is implied by the other rows and the supply total; the reported
root residual is recomputed from the flows after the solution.
"""

from __future__ import annotations

import numpy as np
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack

Edge = tuple[str, str, float]  # child cell, parent cell, length_km


def versions() -> dict[str, str]:
    return {"scipy": scipy.__version__, "numpy": np.__version__}


def _model(edges: list[Edge], offers: dict[str, float], root: str):
    cells = sorted({e[0] for e in edges} | {e[1] for e in edges})
    row = {c: i for i, c in enumerate(c for c in cells if c != root)}
    sources = sorted(offers)
    n_e, n_s = len(edges), len(sources)
    rows, cols, vals = [], [], []
    for k, (child, parent, _) in enumerate(edges):
        if child != root:
            rows.append(row[child]), cols.append(k), vals.append(1.0)
        if parent != root:
            rows.append(row[parent]), cols.append(k), vals.append(-1.0)
    for j, cell in enumerate(sources):
        rows.append(row[cell]), cols.append(n_e + j), vals.append(-1.0)
    shape = (len(row), n_e + n_s)
    return sources, coo_matrix((vals, (rows, cols)), shape=shape).tocsr()


def balance_residual(
    edges: list[Edge], x: np.ndarray, supplied: dict[str, float], root: str
) -> float:
    """Largest |out - in - supplied| over all cells; root: |in - sum supplied|."""
    net: dict[str, float] = {}
    for (child, parent, _), flow in zip(edges, x, strict=True):
        net[child] = net.get(child, 0.0) + flow
        net[parent] = net.get(parent, 0.0) - flow
    worst = 0.0
    for cell, value in net.items():
        if cell == root:
            worst = max(worst, abs(-value - sum(supplied.values())))
        else:
            worst = max(worst, abs(value - supplied.get(cell, 0.0)))
    return worst


def _result(res, edges, sources, root) -> dict:
    ok = res.status == 0
    n_e = len(edges)
    x = np.asarray(res.x[:n_e]) if ok else np.zeros(n_e)
    s = (
        {c: float(v) for c, v in zip(sources, res.x[n_e:], strict=True)}
        if ok
        else dict.fromkeys(sources, 0.0)
    )
    into_root = float(sum(x[k] for k, e in enumerate(edges) if e[1] == root))
    return {
        "status": "optimal" if ok else "failed",
        "message": res.message,
        "x": x,
        "supplied": s,
        "delivered": into_root,
        "objective": float(res.fun) if ok else None,
        "residual": balance_residual(edges, x, s, root) if ok else None,
    }


def solve_required(edges: list[Edge], offers: dict[str, float], root: str) -> dict:
    """Minimum t.km flow that delivers every offer to the root."""
    sources, a_eq = _model(edges, offers, root)
    n_e = len(edges)
    cost = np.array([e[2] for e in edges] + [0.0] * len(sources))
    total_row = coo_matrix(
        ([1.0] * len(sources), ([0] * len(sources), range(n_e, n_e + len(sources)))),
        shape=(1, n_e + len(sources)),
    )
    b_eq = np.zeros(a_eq.shape[0] + 1)
    b_eq[-1] = sum(offers.values())
    res = linprog(
        cost,
        A_eq=vstack([a_eq, total_row]).tocsr(),
        b_eq=b_eq,
        bounds=[(0, None)] * n_e + [(0, offers[c]) for c in sources],
        method="highs",
    )
    return _result(res, edges, sources, root)


def solve_capacity(
    edges: list[Edge], offers: dict[str, float], root: str, caps: list[float]
) -> dict:
    """Maximum total delivered to the root under per-edge limits."""
    sources, a_eq = _model(edges, offers, root)
    n_e = len(edges)
    cost = np.array([0.0] * n_e + [-1.0] * len(sources))
    res = linprog(
        cost,
        A_eq=a_eq,
        b_eq=np.zeros(a_eq.shape[0]),
        bounds=[(0, c) for c in caps] + [(0, offers[c]) for c in sources],
        method="highs",
    )
    return _result(res, edges, sources, root)
