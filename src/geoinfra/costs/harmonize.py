"""Monetary harmonization: CPI-U deflator and annual PTAX (ADR-0023).

A euro source (ADR-0038) is deflated in euros by the euro area HICP and converted to
USD with the ECB annual rate of the target year.

Pivot: any amount is taken to USD of its own year (PTAX of that year when the
source currency is BRL), deflated by CPI-U to the target year, and converted to
the target currency with the PTAX of the target year. The original value always
travels next to the converted one.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from geoinfra.costs.params import INDICES_PATH
from geoinfra.costs.types import CostResult

CURRENCIES = ("USD", "BRL")
SOURCE_CURRENCIES = (*CURRENCIES, "EUR")


@dataclass(frozen=True)
class Indices:
    cpi_u: dict[int, float]  # annual average, index
    ptax: dict[int, float]  # BRL per USD, annual mean of daily values
    last_complete_year: int
    hicp_ea: dict[int, float] = field(default_factory=dict)  # annual average, index
    usd_per_eur: dict[int, float] = field(default_factory=dict)  # annual mean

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
            **{
                name: {int(k): float(v) for k, v in raw[key]["values"].items()}
                for name, key in (
                    ("hicp_ea", "hicp_ea_annual_avg"),
                    ("usd_per_eur", "usd_per_eur_annual_mean"),
                )
            },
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
    if currency not in SOURCE_CURRENCIES or target_currency not in CURRENCIES:
        raise ValueError(
            f"Source currency must be in {SOURCE_CURRENCIES}, target in {CURRENCIES}."
        )
    if year is None:
        raise ValueError("Source base year is unknown; it cannot be harmonized.")
    target = indices.last_complete_year if target_year is None else target_year
    if currency == "EUR":
        # deflator of the source currency first; cpi_factor then holds the HICP factor
        cpi_factor = _lookup(indices.hicp_ea, target, "HICP") / _lookup(
            indices.hicp_ea, year, "HICP"
        )
        rate = _lookup(indices.usd_per_eur, target, "USD/EUR")
        usd_target = amount * cpi_factor * rate
    else:
        usd = (
            amount / _lookup(indices.ptax, year, "PTAX")
            if currency == "BRL"
            else amount
        )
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
