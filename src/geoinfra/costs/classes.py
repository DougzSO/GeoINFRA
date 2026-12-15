"""Pipeline capacity classes for the MILP (fixed annualized cost per km).

Cost per km at design flow q is FL*FT*K*q^A*L^B*(CRF+OM). Within a class
(q_lo, q_up] the cost is priced at q_up (upper bound), so the class never
under-states the cost. The relative error against the true curve is largest at
q_lo and equals (q_up/q_lo)^A - 1, independent of K-free factors (FL, FT, L, CRF).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from geoinfra.costs import pipeline as pl
from geoinfra.costs.params import load_document, load_params
from geoinfra.costs.types import Param

_DEFAULTS = load_document()["defaults"]
DEFAULT_K = int(_DEFAULTS["classes_k"])
DEFAULT_REFERENCE_LENGTH_KM = float(_DEFAULTS["classes_reference_length_km"])


@dataclass(frozen=True)
class CapacityClass:
    index: int
    flow_lower_t_per_day: float
    flow_upper_t_per_day: float
    capacity_t_per_year: float  # upper bound x 365 x CF
    fixed_cost_per_km_per_year: float  # USD/km/year, 2005 basis, at the upper bound
    max_relative_error: float
    max_absolute_error_per_km_per_year: float


@dataclass(frozen=True)
class ClassTable:
    k: int
    variant: str
    spacing: str
    reference_length_km: float
    currency: str
    base_year: int | None
    classes: tuple[CapacityClass, ...]
    max_relative_error: float
    max_absolute_error_per_km_per_year: float


def class_edges(
    q_min: float, q_max: float, k: int, spacing: str = "geometric"
) -> list[float]:
    if k < 1 or not 0 < q_min < q_max:
        raise ValueError("Need k >= 1 and 0 < q_min < q_max.")
    if spacing == "geometric":
        return [q_min * (q_max / q_min) ** (i / k) for i in range(k + 1)]
    if spacing == "linear":
        return [q_min + (q_max - q_min) * i / k for i in range(k + 1)]
    raise ValueError("spacing must be 'geometric' or 'linear'.")


def pipeline_capacity_classes(
    k: int = DEFAULT_K,
    *,
    variant: str = "central",
    spacing: str = "geometric",
    reference_length_km: float = DEFAULT_REFERENCE_LENGTH_KM,
    flow_range: tuple[float, float] = pl.FLOW_DOMAIN,
    ft: float | None = None,
    params: Mapping[str, Param] | None = None,
) -> ClassTable:
    """Discretize the design flow into ``k`` classes and report the error."""
    p = load_params() if params is None else params
    s = variant.upper()
    exponent = p[f"PIPE-A-{s}"].require()
    ft_param = p[pl._FT_ID[variant]] if ft is None else p["PIPE-FT"].with_user_value(ft)
    annualize = p["PIPE-CRF"].require() + p["PIPE-OM"].require()
    factor = p["PIPE-FL"].require() * ft_param.require() * annualize
    edges = class_edges(flow_range[0], flow_range[1], k, spacing)
    cap_to_annual = pl.DAYS_PER_YEAR * p["PIPE-CF"].require()
    classes = []
    for i in range(k):
        lo, up = edges[i], edges[i + 1]
        cost_up = factor * pl.capex_per_km(up, reference_length_km, variant, p)
        cost_lo = factor * pl.capex_per_km(lo, reference_length_km, variant, p)
        classes.append(
            CapacityClass(
                index=i + 1,
                flow_lower_t_per_day=lo,
                flow_upper_t_per_day=up,
                capacity_t_per_year=up * cap_to_annual,
                fixed_cost_per_km_per_year=cost_up,
                max_relative_error=(up / lo) ** exponent - 1,
                max_absolute_error_per_km_per_year=cost_up - cost_lo,
            )
        )
    return ClassTable(
        k=k,
        variant=variant,
        spacing=spacing,
        reference_length_km=reference_length_km,
        currency="USD",
        base_year=p[f"PIPE-K-{s}"].base_year,
        classes=tuple(classes),
        max_relative_error=max(c.max_relative_error for c in classes),
        max_absolute_error_per_km_per_year=max(
            c.max_absolute_error_per_km_per_year for c in classes
        ),
    )


def discretization_error_report(
    ks: tuple[int, ...] = (4, 6, 8), variants: tuple[str, ...] = pl.VARIANTS
) -> dict[tuple[str, int], float]:
    """Maximum relative error per (variant, K) with the declared defaults."""
    return {
        (v, k): pipeline_capacity_classes(k, variant=v).max_relative_error
        for v in variants
        for k in ks
    }
