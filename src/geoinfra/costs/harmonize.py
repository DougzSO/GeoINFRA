"""Monetary harmonization: CPI-U deflator and annual PTAX (ADR-0023).

Pivot: any amount is taken to USD of its own year (PTAX of that year when the
source currency is BRL), deflated by CPI-U to the target year, and converted to
the target currency with the PTAX of the target year. The original value always
travels next to the converted one.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from geoinfra.costs.params import INDICES_PATH
from geoinfra.costs.types import CostResult

CURRENCIES = ("USD", "BRL")


@dataclass(frozen=True)
class Indices:
    cpi_u: dict[int, float]  # annual average, index
    ptax: dict[int, float]  # BRL per USD, annual mean of daily values
    last_complete_year: int

    @classmethod
    def load(cls, path: Path = INDICES_PATH) -> Indices:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            cpi_u={
                int(k): float(v) for k, v in raw["cpi_u_annual_avg"]["values"].items()
            },
            ptax={
                int(k): float(v) for k, v in raw["ptax_annual_mean"]["values"].items()
            },
            last_complete_year=int(raw["last_complete_year"]),
        )


@dataclass(frozen=True)
class Harmonized:
    """A converted amount with its original basis kept alongside."""

    original: float
    original_currency: str
    original_year: int
    value: float
    currency: str
    year: int
    cpi_factor: float
    ptax_used: float | None


def _lookup(series: dict[int, float], year: int, name: str) -> float:
    if year not in series:
        raise ValueError(
            f"{name} has no value for {year}; available {min(series)}–{max(series)}."
        )
    return series[year]


def harmonize(
    amount: float,
    currency: str,
    year: int | None,
    indices: Indices,
    target_year: int | None = None,
    target_currency: str = "BRL",
) -> Harmonized:
    if currency not in CURRENCIES or target_currency not in CURRENCIES:
        raise ValueError(f"Currencies must be in {CURRENCIES}.")
    if year is None:
        raise ValueError("Source base year is unknown; it cannot be harmonized.")
    target = indices.last_complete_year if target_year is None else target_year
    usd = amount / _lookup(indices.ptax, year, "PTAX") if currency == "BRL" else amount
    cpi_factor = _lookup(indices.cpi_u, target, "CPI-U") / _lookup(
        indices.cpi_u, year, "CPI-U"
    )
    usd_target = usd * cpi_factor
    if target_currency == "USD":
        value, ptax = usd_target, None
    else:
        ptax = _lookup(indices.ptax, target, "PTAX")
        value = usd_target * ptax
    return Harmonized(
        amount, currency, year, value, target_currency, target, cpi_factor, ptax
    )


def harmonize_result(
    result: CostResult,
    indices: Indices,
    target_year: int | None = None,
    target_currencies: tuple[str, ...] = ("BRL", "USD"),
) -> dict[str, dict[str, Harmonized | None]]:
    """Total and every item in each target currency; None stays None."""
    out: dict[str, dict[str, Harmonized | None]] = {}
    amounts: dict[str, float | None] = {
        "annual_total": result.annual_total,
        **result.items,
    }
    for name, amount in amounts.items():
        out[name] = {
            cur: None
            if amount is None
            else harmonize(
                amount, result.currency, result.base_year, indices, target_year, cur
            )
            for cur in target_currencies
        }
    return out
