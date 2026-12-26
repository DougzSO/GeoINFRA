"""Transport time of CO2 along a chain of legs (ADR-0041, proposed).

Every physical input is required: no speed, density, diameter or handling time has a
default, because none has a registered source yet. Not wired to the portal or to the
cost engine.
"""

from __future__ import annotations

import math
from collections.abc import Iterable


def _positive(name: str, value: float) -> float:
    if not (math.isfinite(value) and value > 0):
        raise ValueError(f"{name} must be positive and finite")
    return value


def _non_negative(name: str, value: float) -> float:
    if not (math.isfinite(value) and value >= 0):
        raise ValueError(f"{name} must be zero or positive and finite")
    return value


def vehicle_leg_hours(
    distance_km: float, speed_kmh: float, loading_h: float, unloading_h: float
) -> float:
    """One-way time of a truck, train or ship shipment, without queues or storage."""
    moving = _non_negative("distance_km", distance_km) / _positive(
        "speed_kmh", speed_kmh
    )
    return (
        moving
        + _non_negative("loading_h", loading_h)
        + _non_negative("unloading_h", unloading_h)
    )


def pipeline_residence_hours(
    distance_km: float,
    mass_flow_t_per_h: float,
    inner_diameter_m: float,
    density_kg_m3: float,
) -> float:
    """Time for a fluid parcel to cross a full pipe in steady single-phase flow.

    This is the residence time, not a delivery delay: a full pipeline delivers at the
    outlet while it is fed at the inlet.
    """
    area_m2 = math.pi * _positive("inner_diameter_m", inner_diameter_m) ** 2 / 4
    volume_m3_per_h = (
        _positive("mass_flow_t_per_h", mass_flow_t_per_h)
        * 1000
        / _positive("density_kg_m3", density_kg_m3)
    )
    velocity_km_per_h = volume_m3_per_h / area_m2 / 1000
    return _non_negative("distance_km", distance_km) / velocity_km_per_h


def chain_hours(leg_hours: Iterable[float]) -> float:
    """Sum of the legs of one chain, in order; waiting between legs is not included."""
    return sum(_non_negative("leg_hours", h) for h in leg_hours)
