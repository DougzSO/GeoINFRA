"""Stage 2.1: validation helpers for the exploratory alternative-route engine.

Pure functions (no I/O, no pilot data): deterministic stratified sampling of
sources, per-source quality summaries, and stability of alternatives between
two parameter settings. They describe what the generator produced; they do not
rank routes and do not choose parameter values.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence

import numpy as np

from geoinfra.alternatives import (
    SourceResult,
    near_overlap,
    pairwise_overlap,
    zone_of,
)

DUPLICATE_SHARE = 0.9
NAN = float("nan")


# --------------------------------------------------------------------------- #
# Stratified, deterministic sample of sources
# --------------------------------------------------------------------------- #
def tercile_labels(values: Mapping[str, float]) -> dict[str, str]:
    """Label each key low/mid/high by rank (ties broken by key, so stable)."""
    order = sorted(values, key=lambda k: (values[k], k))
    n = len(order)
    return {
        k: ("low", "mid", "high")[min(2, 3 * i // max(n, 1))]
        for i, k in enumerate(order)
    }


def bearing_sector(dx: float, dy: float) -> str:
    """Quadrant of the vector destination -> source (x east, y north)."""
    if dx == 0 and dy == 0:
        return "same_cell"
    angle = math.degrees(math.atan2(dy, dx)) % 360
    return ("E", "N", "W", "S")[int(((angle + 45) % 360) // 90)]


def _tie(seed: int, key: str) -> str:
    return hashlib.sha256(f"{seed}|{key}".encode()).hexdigest()


def stratified_sample(
    strata: Mapping[str, Mapping[str, str]], count: int, seed: int = 20260101
) -> list[str]:
    """Pick ``count`` keys so that every stratum dimension is balanced.

    ``strata[key][dimension]`` is the class of a source on that dimension.
    Greedy: at each step take the source whose classes are least represented
    so far over all dimensions; ties break by a seeded hash. Deterministic and
    independent of input order.
    """
    keys = sorted(strata)
    if count >= len(keys):
        return keys
    dims = sorted({d for s in strata.values() for d in s})
    seen: dict[str, dict[str, int]] = {d: {} for d in dims}
    chosen: list[str] = []
    pool = set(keys)
    for _ in range(count):
        best = min(
            pool,
            key=lambda k: (
                sum(seen[d].get(strata[k].get(d, ""), 0) for d in dims),
                _tie(seed, k),
            ),
        )
        chosen.append(best)
        pool.discard(best)
        for d in dims:
            c = strata[best].get(d, "")
            seen[d][c] = seen[d].get(c, 0) + 1
    return chosen


# --------------------------------------------------------------------------- #
# Per-source quality
# --------------------------------------------------------------------------- #
def summarise_source(
    result: SourceResult,
    shape: tuple[int, int],
    cell_km: float,
    overlap_radius: int,
    anchor: int,
    duplicate_share: float = DUPLICATE_SHARE,
) -> dict:
    """Distinctness, diversity and extra length/cost of one source's alternatives.

    ``diversity`` of an alternative = 1 - share of its length within
    ``overlap_radius`` cells of the reference (anchor zones excluded). A
    duplicate is an alternative that follows an earlier kept one in both
    directions at ``duplicate_share`` or more.
    """
    alts = result.alternatives
    base = {
        "produced": len(alts),
        "requested": result.requested,
        "distinct_extra": 0,
        "duplicates": 0,
        "diversity_mean": NAN,
        "diversity_min": NAN,
        "extra_km_pct_mean": NAN,
        "extra_cost_pct_mean": NAN,
        "max_pairwise_near": NAN,
        "stop_reason": result.stop_reason,
        "window_touched": result.window_touched,
        "per_alt": [],
    }
    if len(alts) < 2:
        return base
    paths = {i: a.cells for i, a in enumerate(alts)}
    pair = pairwise_overlap(paths, shape, overlap_radius, cell_km, anchor=anchor)
    near = {(p["alt_a"], p["alt_b"]): p["near_share"] for p in pair}
    dup: dict[int, int] = {}
    for j in paths:
        for i in range(j):
            if i not in dup and min(near[(i, j)], near[(j, i)]) >= duplicate_share:
                dup[j] = i
                break
    ref = alts[0]
    per_alt = []
    for j, alt in enumerate(alts[1:], start=1):
        per_alt.append(
            {
                "list_pos": j,
                "index": alt.index,
                "duplicate_of": dup.get(j, ""),
                "diversity_vs_reference": round(1.0 - near[(j, 0)], 4),
                "extra_km_pct": round(100 * (alt.length_km / ref.length_km - 1), 2),
                "extra_cost_pct": round(100 * (alt.cost_ratio - 1), 2),
                "length_km": round(alt.length_km, 2),
                "cost_ratio": round(alt.cost_ratio, 4),
            }
        )
    keep = [p for p in per_alt if p["duplicate_of"] == ""]
    kept_idx = [0] + [j for j in range(1, len(alts)) if j not in dup]
    worst = max(
        (near[(i, j)] for i in kept_idx for j in kept_idx if i != j), default=0.0
    )

    def mean(field: str) -> float:
        return float(np.mean([p[field] for p in keep])) if keep else NAN

    return base | {
        "distinct_extra": len(keep),
        "duplicates": len(per_alt) - len(keep),
        "diversity_mean": mean("diversity_vs_reference"),
        "diversity_min": min((p["diversity_vs_reference"] for p in keep), default=NAN),
        "extra_km_pct_mean": mean("extra_km_pct"),
        "extra_cost_pct_mean": mean("extra_cost_pct"),
        "max_pairwise_near": round(worst, 4),
        "per_alt": per_alt,
    }


def matched_share(
    base_paths: Sequence[np.ndarray],
    other_paths: Sequence[np.ndarray],
    shape: tuple[int, int],
    radius: int,
    ignore: np.ndarray | None = None,
) -> list[float]:
    """For each base path, the best symmetric near-overlap with any other path.

    1.0 = the other setting produced the same corridor; 0.0 = nothing alike.
    Used as stability of an alternative when a control changes. ``ignore`` is
    the 2-D anchor mask (cells around source and destination).
    """
    if not other_paths:
        return [0.0 for _ in base_paths]
    zb = [zone_of(p, shape, radius) for p in base_paths]
    zo = [zone_of(p, shape, radius) for p in other_paths]
    out = []
    for pa, za in zip(base_paths, zb, strict=True):
        best = 0.0
        for pb, zother in zip(other_paths, zo, strict=True):
            sym = min(
                near_overlap(pa, zother, shape, ignore),
                near_overlap(pb, za, shape, ignore),
            )
            best = max(best, sym)
        out.append(round(best, 4))
    return out


def rank_correlation(x: Sequence[float], y: Sequence[float]) -> float:
    """Spearman rho by average ranks; nan when undefined (n < 3 or constant)."""
    a, b = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    if len(a) < 3:
        return NAN

    def ranks(v: np.ndarray) -> np.ndarray:
        order = np.argsort(v, kind="mergesort")
        r = np.empty(len(v))
        r[order] = np.arange(len(v), dtype=float)
        for value in np.unique(v):
            same = v == value
            r[same] = r[same].mean()
        return r

    ra, rb = ranks(a), ranks(b)
    if ra.std() == 0 or rb.std() == 0:
        return NAN
    return float(np.corrcoef(ra, rb)[0, 1])


# --------------------------------------------------------------------------- #
# Provenance
# --------------------------------------------------------------------------- #
def provenance_status(
    recorded: Mapping[str, str], current: Mapping[str, str | None]
) -> list[dict]:
    """Compare hashes recorded in a manifest with the hashes of the files now.

    Never rewrites the record: a file edited after the run is reported as
    ``changed_after_run``, not attributed retroactively to the old run.
    """
    rows = []
    for name in sorted(recorded):
        now = current.get(name)
        status = (
            "missing_now"
            if now is None
            else "match"
            if now == recorded[name]
            else "changed_after_run"
        )
        rows.append(
            {
                "file": name,
                "recorded": recorded[name],
                "current": now or "",
                "status": status,
            }
        )
    for name in sorted(set(current) - set(recorded)):
        rows.append(
            {
                "file": name,
                "recorded": "",
                "current": current[name] or "",
                "status": "not_recorded",
            }
        )
    return rows
