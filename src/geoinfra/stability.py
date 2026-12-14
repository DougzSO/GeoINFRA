"""Stability of hypothetical corridors under weight changes (screening only).

The thresholds are project choices, not a scientific standard.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np

from geoinfra.parameters import default_value

if TYPE_CHECKING:
    import shapely

NEAR_M = default_value("sens.proximidade")
_LIMITS = default_value("sens.limiar")
THRESHOLDS = tuple(_LIMITS["report"])
STABLE_OVERLAP = _LIMITS["stable_overlap"]
RUN_SHARE = _LIMITS["run_share"]  # share of runs that must reach the overlap


def overlap(
    line: shapely.Geometry, reference: shapely.Geometry, metres: float = NEAR_M
) -> tuple[float, float]:
    """(share of ``line`` near the reference, share of the reference near ``line``)."""
    near_reference = line.intersection(reference.buffer(metres, quad_segs=4))
    near_line = reference.intersection(line.buffer(metres, quad_segs=4))
    return near_reference.length / line.length, near_line.length / reference.length


def summarise_runs(
    new_near_ref: Sequence[float],
    ref_near_new: Sequence[float],
    thresholds: Sequence[float] = THRESHOLDS,
    stable_overlap: float = STABLE_OVERLAP,
    run_share: float = RUN_SHARE,
) -> dict:
    """Percentiles of both overlaps and the share of runs at each threshold.

    A run meets a threshold only when both directions do.
    """
    a, b = np.asarray(new_near_ref, float), np.asarray(ref_near_new, float)
    if a.size == 0 or a.shape != b.shape:
        raise ValueError("overlap samples must be non-empty and paired")
    both = np.minimum(a, b)
    result: dict[str, float | bool] = {"runs": int(a.size)}
    for name, values in (("new_near_ref", a), ("ref_near_new", b)):
        for q in (5, 25, 50, 75, 95):
            result[f"{name}_p{q:02d}"] = round(float(np.percentile(values, q)), 3)
    for threshold in thresholds:
        label = f"runs_ge_{round(100 * threshold)}_pct"
        result[label] = round(100 * float((both >= threshold).mean()), 1)
    result["stable_90_90"] = bool((both >= stable_overlap).mean() >= run_share)
    return result
