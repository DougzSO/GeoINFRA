"""LCOT curves, breakeven distances and one-at-a-time sensitivity (M7).

Every price comes from ``od_pricing.price`` (one chain with one leg), the same call the
portal makes. No parameter is added here, and a factor enters the sensitivity only with
a range that the caller supplies together with its source.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any

from geoinfra.od_pricing import MODES, price


@dataclass(frozen=True)
class Factor:
    """One tornado bar: the changes applied at the low and at the high end."""

    name: str
    source: str
    low: Mapping[str, Any] = field(default_factory=dict)  # annual_t_factor, options
    high: Mapping[str, Any] = field(default_factory=dict)
    modes: tuple[str, ...] = MODES


def chain_cost(
    mode: str, annual_t: float, km: float, options: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    result = price(
        annual_t, [{"id": mode, "legs": [{"mode": mode, "km": km}]}], options
    )
    return {**result["alternatives"][0], "basis": result["basis"]}


def lcot_curves(
    annual_ts: Sequence[float],
    kms: Sequence[float],
    modes: Sequence[str] = MODES,
    options: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    rows = []
    for annual_t in annual_ts:
        for mode in modes:
            for km in kms:
                chain = chain_cost(mode, annual_t, km, options)
                rows.append(
                    {
                        "annual_t": annual_t,
                        "mode": mode,
                        "km": km,
                        "lcot": chain["lcot"],
                        "currency": chain["currency"],
                        "year": chain["year"],
                        "out_of_domain": chain["out_of_domain"],
                    }
                )
    return rows


def crossings(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Distances where two curves of the same flow swap order.

    Linear interpolation between grid points; a pair that never swaps is not listed.
    """
    curves: dict[tuple[float, str], list[tuple[float, float, bool]]] = {}
    for row in rows:
        curves.setdefault((row["annual_t"], row["mode"]), []).append(
            (row["km"], row["lcot"], row["out_of_domain"])
        )
    found = []
    for annual_t in sorted({k[0] for k in curves}):
        modes = [m for a, m in curves if a == annual_t]
        for first, second in combinations(modes, 2):
            a = sorted(curves[annual_t, first])
            b = sorted(curves[annual_t, second])
            if [p[0] for p in a] != [p[0] for p in b]:
                raise ValueError("curves must share the distance grid")
            for i in range(len(a) - 1):
                d0, d1 = a[i][1] - b[i][1], a[i + 1][1] - b[i + 1][1]
                if d0 == 0 or d0 * d1 >= 0:
                    continue
                km = a[i][0] + (a[i + 1][0] - a[i][0]) * d0 / (d0 - d1)
                found.append(
                    {
                        "annual_t": annual_t,
                        "cheaper_below": first if d0 < 0 else second,
                        "cheaper_above": second if d0 < 0 else first,
                        "km": km,
                        "out_of_domain": any(
                            p[2] for p in (a[i], a[i + 1], b[i], b[i + 1])
                        ),
                    }
                )
    return found


def tornado(
    mode: str,
    annual_t: float,
    km: float,
    factors: Sequence[Factor],
    options: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """LCOT at both ends of each factor, one at a time, widest bar first."""
    base_options = dict(options or {})
    base = chain_cost(mode, annual_t, km, base_options)

    def end(changes: Mapping[str, Any]) -> tuple[float, bool]:
        extra = dict(changes)
        flow = annual_t * extra.pop("annual_t_factor", 1.0)
        chain = chain_cost(mode, flow, km, {**base_options, **extra})
        return chain["lcot"], chain["out_of_domain"]

    bars = []
    for factor in factors:
        if mode not in factor.modes:
            continue
        (low, low_out), (high, high_out) = end(factor.low), end(factor.high)
        bars.append(
            {
                "factor": factor.name,
                "lcot_low": low,
                "lcot_high": high,
                "swing": abs(high - low),
                "out_of_domain": low_out or high_out,
                "source": factor.source,
            }
        )
    bars.sort(key=lambda bar: (-bar["swing"], bar["factor"]))
    return {
        "mode": mode,
        "annual_t": annual_t,
        "km": km,
        "lcot": base["lcot"],
        "currency": base["currency"],
        "year": base["year"],
        "out_of_domain": base["out_of_domain"],
        "bars": bars,
    }
