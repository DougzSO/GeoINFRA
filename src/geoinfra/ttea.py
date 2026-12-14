"""Techno-economic screening of CO2 transport (Lote 9).

Every number comes from the CSV registers in ``data/assumptions``. Results are
screening estimates for hypothetical volumes and distances, not project costs.
The boundary is transport only: capture, storage and injection are excluded.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from geoinfra.parameters import default_value

DAYS_PER_YEAR = 365
# Flow and length ranges over which the pipeline equation was derived.
PIPELINE_FLOW_T_PER_DAY = tuple(default_value("dominio.duto_vazao"))
PIPELINE_LENGTH_KM = tuple(default_value("dominio.duto_comprimento"))
RAIL_MAX_KM = default_value("dominio.trem_distancia")
VARIANTS = ("low", "central", "high")
VERIFIED = ("checked", "approved")
# Year confirmed as absent from the source document.
NOT_STATED = "not_stated"
UNVERIFIED_FLAG = "unverified_parameter"


@dataclass(frozen=True)
class Basis:
    """Monetary basis of a result. ``year`` is None when the source omits it."""

    currency: str
    year: int | None
    source_id: str


@dataclass(frozen=True)
class TransportCost:
    """Annual cost of one alternative. ``None`` means "not reported", not zero."""

    mode: str
    annual_t: float
    distance_km: float
    basis: Basis
    annual_total: float
    capex: float | None = None
    capex_annual: float | None = None
    om_annual: float | None = None
    handling_annual: float | None = None
    flags: tuple[str, ...] = ()

    @property
    def lcot(self) -> float:
        """Currency per tonne of CO2 delivered."""
        return self.annual_total / self.annual_t

    @property
    def lcot_per_tkm(self) -> float:
        return self.lcot / self.distance_km


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_parameters(directory: Path) -> dict[str, dict[str, str]]:
    """Index cost and non-cost parameters by ID, requiring traceability."""
    records: dict[str, dict[str, str]] = {}
    for name, key in (
        ("cost-assumptions.csv", "cost_id"),
        ("parameter-register.csv", "parameter_id"),
    ):
        for row in read_rows(directory / name):
            identifier = row[key]
            if identifier in records:
                raise ValueError(f"Duplicated parameter ID: {identifier}")
            for field in ("value", "unit", "source_id", "status"):
                if not row[field]:
                    raise ValueError(f"{identifier}: {field} is required.")
            verified = row["status"] in VERIFIED
            if verified and not row["reference_year"]:
                raise ValueError(f"{identifier}: checked values need reference_year.")
            if verified and row["source_id"].startswith("geoinfra-hypothesis"):
                raise ValueError(f"{identifier}: a hypothesis cannot be verified.")
            records[identifier] = row
    return records


def capital_recovery_factor(rate: float, years: float) -> float:
    """CRF(r, n) = r(1+r)^n / ((1+r)^n - 1)."""
    if years <= 0 or rate < 0:
        raise ValueError("years must be positive and rate non-negative.")
    if rate == 0:
        return 1 / years
    growth = (1 + rate) ** years
    return rate * growth / (growth - 1)


def _require_positive(annual_t: float, distance_km: float) -> None:
    if not all(math.isfinite(v) and v > 0 for v in (annual_t, distance_km)):
        raise ValueError("Annual volume and distance must be positive and finite.")


def _unverified(parameters: dict[str, dict[str, str]], *identifiers: str) -> bool:
    """True when a published value was not confirmed in its source document.

    Declared hypotheses are not published values; they are reported as limitations.
    """
    return any(
        parameters[i]["status"] not in VERIFIED
        and not parameters[i]["source_id"].startswith("geoinfra-hypothesis")
        for i in identifiers
    )


def pipeline_cost(
    annual_t: float,
    length_km: float,
    parameters: dict[str, dict[str, str]],
    variant: str = "central",
    crf: float | None = None,
) -> TransportCost:
    """Onshore pipeline, McCollum & Ogden (2006); compression excluded."""
    _require_positive(annual_t, length_km)
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {VARIANTS}.")

    def value(identifier: str, column: str = "value") -> float:
        return float(parameters[identifier][column])

    suffix = variant.upper()
    terrain_column = {"low": "lower_bound", "high": "upper_bound"}.get(variant, "value")
    factors = value("PIPE-FL") * value("PIPE-FT", terrain_column)
    flow = annual_t / (DAYS_PER_YEAR * value("PIPE-CF"))  # design t/day
    cost_per_km = (
        value(f"PIPE-K-{suffix}")
        * flow ** value(f"PIPE-A-{suffix}")
        * length_km ** value(f"PIPE-B-{suffix}")
    )
    capex = factors * length_km * cost_per_km
    capex_annual = capex * (value("PIPE-CRF") if crf is None else crf)
    om_annual = capex * value("PIPE-OM")
    flags = []
    if not PIPELINE_FLOW_T_PER_DAY[0] <= flow <= PIPELINE_FLOW_T_PER_DAY[1]:
        flags.append("flow_outside_source_range")
    if not PIPELINE_LENGTH_KM[0] <= length_km <= PIPELINE_LENGTH_KM[1]:
        flags.append("length_outside_source_range")
    used = [f"PIPE-{name}-{suffix}" for name in ("K", "A", "B")]
    used += ["PIPE-CF", "PIPE-OM", "PIPE-FL", "PIPE-FT"]
    used += ["PIPE-CRF"] if crf is None else []
    if _unverified(parameters, *used):
        flags.append(UNVERIFIED_FLAG)
    record = parameters[f"PIPE-K-{suffix}"]
    basis = Basis(
        record["currency"], int(record["reference_year"]), record["source_id"]
    )
    return TransportCost(
        mode="pipeline",
        annual_t=annual_t,
        distance_km=length_km,
        basis=basis,
        annual_total=capex_annual + om_annual,
        capex=capex,
        capex_annual=capex_annual,
        om_annual=om_annual,
        flags=tuple(flags),
    )


def unit_rate_cost(
    mode: str,
    annual_t: float,
    distance_km: float,
    parameters: dict[str, dict[str, str]],
) -> TransportCost:
    """Truck or rail by linear unit rate: no CAPEX split, no scale effect."""
    _require_positive(annual_t, distance_km)
    if mode not in ("road", "rail"):
        raise ValueError(f"No unit rate registered for mode {mode!r}.")
    used = ["TRUCK-RATE"] if mode == "road" else ["RAIL-RATE", "RAIL-HANDLING"]
    record = parameters[used[0]]
    handling = float(parameters["RAIL-HANDLING"]["value"]) if mode == "rail" else None
    handling_annual = None if handling is None else handling * annual_t
    year = record["reference_year"]
    stated = year not in ("", NOT_STATED)
    flags = [] if stated else ["reference_year_unknown"]
    flags += [
        "liquefaction_not_confirmed",
        "linear_rate_no_scale_effect",
    ]
    if mode == "rail" and distance_km >= RAIL_MAX_KM:
        flags.append("length_outside_source_range")
    if _unverified(parameters, *used):
        flags.append(UNVERIFIED_FLAG)
    return TransportCost(
        mode=mode,
        annual_t=annual_t,
        distance_km=distance_km,
        basis=Basis(
            record["currency"], int(year) if stated else None, record["source_id"]
        ),
        annual_total=float(record["value"]) * distance_km * annual_t
        + (handling_annual or 0.0),
        handling_annual=handling_annual,
        flags=tuple(flags),
    )


def comparable(first: Basis, second: Basis) -> bool:
    """Same currency and year; an unknown year only matches its own source."""
    if first.currency != second.currency or first.year != second.year:
        return False
    return first.year is not None or first.source_id == second.source_id


def break_even_km(
    first: Callable[[float], TransportCost],
    second: Callable[[float], TransportCost],
    low_km: float,
    high_km: float,
    tolerance_km: float = 0.01,
) -> float | None:
    """Distance where two LCOT curves cross inside the domain, else None."""

    def difference(distance: float) -> float:
        one, two = first(distance), second(distance)
        if UNVERIFIED_FLAG in one.flags + two.flags:
            raise ValueError("Unverified parameters cannot be used in comparisons.")
        if not comparable(one.basis, two.basis):
            raise ValueError("Curves have different monetary bases.")
        return one.lcot - two.lcot

    low_value, high_value = difference(low_km), difference(high_km)
    if low_value * high_value > 0:
        return None
    while high_km - low_km > tolerance_km:
        middle = (low_km + high_km) / 2
        value = difference(middle)
        if low_value * value <= 0:
            high_km = middle
        else:
            low_km, low_value = middle, value
    return (low_km + high_km) / 2


def published_series(
    rows: list[dict[str, str]],
) -> dict[tuple[str, float], dict[float, float]]:
    """Published points by (mode, Mt/a); all verified and on one monetary basis."""
    if any(row["status"] not in VERIFIED for row in rows):
        raise ValueError("Unverified published points cannot be compared.")
    bases = {(r["source_id"], r["unit"], r["reference_year"]) for r in rows}
    if len(bases) != 1:
        raise ValueError("Published points have different monetary bases.")
    series: dict[tuple[str, float], dict[float, float]] = {}
    for row in rows:
        key = (row["mode"], float(row["capacity_mtpa"]))
        series.setdefault(key, {})[float(row["distance_km"])] = float(row["value"])
    return series


def crossing_from_points(
    first: dict[float, float], second: dict[float, float]
) -> float | None:
    """First crossing of two published series, by linear interpolation.

    Only distances present in both series are used; nothing is extrapolated.
    """
    shared = sorted(set(first) & set(second))
    for start, end in zip(shared, shared[1:], strict=False):
        before = first[start] - second[start]
        after = first[end] - second[end]
        if before == 0:
            return start
        if before * after <= 0:
            return start + (end - start) * before / (before - after)
    return None
