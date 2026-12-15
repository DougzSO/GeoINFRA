"""Registry of transport modes. A new mode is one new entry, no engine change."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from geoinfra.costs.params import apply_overrides, load_params
from geoinfra.costs.types import NOT_INCLUDED, CostResult, Param

CostFunction = Callable[..., CostResult]


@dataclass(frozen=True)
class ModeSpec:
    """Everything the engine needs to know about one mode."""

    name: str
    cost_function: CostFunction  # (annual_t, distance_km, params, **options)
    param_ids: tuple[str, ...]
    domain: Mapping[str, Any]  # description of the validity domain (informative)
    not_included: tuple[str, ...]  # statements always attached to the result
    unpriced_items: tuple[str, ...] = ()  # item name -> parameter UNPRICED-<NAME>
    description: str = ""
    extras: Mapping[str, Any] = field(default_factory=dict)


MODES: dict[str, ModeSpec] = {}


def register_mode(spec: ModeSpec) -> ModeSpec:
    if spec.name in MODES:
        raise ValueError(f"Mode {spec.name!r} is already registered.")
    MODES[spec.name] = spec
    return spec


def positive_finite(annual_t: float, distance_km: float) -> None:
    if not all(v == v and 0 < v < float("inf") for v in (annual_t, distance_km)):
        raise ValueError("Annual volume and distance must be positive and finite.")


def unpriced_items(
    spec: ModeSpec, params: Mapping[str, Param]
) -> dict[str, float | None]:
    """Items without a source: the field exists, the value is None, never 0."""
    out: dict[str, float | None] = {}
    for item in spec.unpriced_items:
        param = params[f"UNPRICED-{item.upper().replace('_', '-')}"]
        out[item] = param.value  # None unless a source is registered later
    return out


def compute(
    mode: str,
    annual_t: float,
    distance_km: float,
    *,
    params: Mapping[str, Param] | None = None,
    overrides: Mapping[str, float] | None = None,
    **options: Any,
) -> CostResult:
    """Cost of ``mode`` for a segment, on the original monetary basis of its source."""
    if mode not in MODES:
        raise ValueError(f"Mode {mode!r} is not registered; known: {sorted(MODES)}.")
    positive_finite(annual_t, distance_km)
    base = dict(params) if params is not None else load_params()
    return MODES[mode].cost_function(
        annual_t, distance_km, apply_overrides(base, overrides), **options
    )


def describe(result: CostResult) -> dict[str, str]:
    """Human-readable rendering: not-included items are text, never 0."""
    return {
        k: (NOT_INCLUDED if v is None else f"{v:,.2f}") for k, v in result.items.items()
    }
