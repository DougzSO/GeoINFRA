"""How far the alternative D network moves from W1 when one choice changes.

Cell-exact Jaccard counts a one-cell shift as a different path, so this reports
the share of each network lying within a tolerance of the other. The tolerances
are reporting aids, not legal or engineering buffers.

Usage: python scripts/measure_sp1b_overlap.py
"""

from __future__ import annotations

import numpy as np
from diagnose_sp1b import write
from run_sp1b_experiments import LOCAL, SCENARIOS, Model, one_at_a_time

TOLERANCE_CELLS = (0, 5, 10)  # 0, 2.5 and 5 km on the 500 m grid


def dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    """Cells within `radius` cells of the mask. Paths never reach the array edge."""
    out = mask.copy()
    for dr in range(-radius, radius + 1):
        for dc in range(-radius, radius + 1):
            if dr * dr + dc * dc <= radius * radius:
                out |= np.roll(mask, (dr, dc), (0, 1))
    return out


def within(a: np.ndarray, b: np.ndarray, radius: int) -> float:
    """Mean of the share of each network within `radius` cells of the other."""
    shares = (
        (a & dilate(b, radius)).sum() / a.sum(),
        (b & dilate(a, radius)).sum() / b.sum(),
    )
    return round(float(np.mean(shares)), 3)


def main() -> None:
    model = Model()
    with np.load(LOCAL / "networks_W1.npz") as stored:
        saved = {d: stored[f"D_{d}_W1"] for d in ("ibge", "ana")}

    def mask(pairs: np.ndarray) -> np.ndarray:
        flat = np.zeros(model.domain.size, bool)
        flat[pairs.ravel()] = True
        return flat.reshape(model.shape)

    base = {d: mask(p) for d, p in saved.items()}
    variants = [(n, p, "ibge") for n, p in SCENARIOS.items() if n != "W1"]
    variants += [(n, p, "ibge") for n, p in one_at_a_time().items()]
    variants += [("drainage=ana", SCENARIOS["W1"], "ana")]
    rows = []
    for label, parameters, drainage in variants:
        paths = model.solve(parameters, drainage, "D")
        other = mask(model.network(paths))
        row = {"alternative": "D", "variant": label, "reference": "W1 ibge"}
        for radius in TOLERANCE_CELLS:
            row[f"share_within_{radius * 0.5:g}_km"] = within(
                base["ibge"], other, radius
            )
        rows.append(row)
        print(row, flush=True)
    write("experiment_overlap.csv", rows)


if __name__ == "__main__":
    main()
