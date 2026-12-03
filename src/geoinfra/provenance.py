"""Validation helpers for traceable parameter and cost assumptions."""

from __future__ import annotations

import math
from typing import Any

REQUIRED_PARAMETER_FIELDS = (
    "parameter_id",
    "name",
    "value",
    "unit",
    "source_id",
    "reference_year",
    "geography",
    "technology",
)


def validate_parameter_record(record: dict[str, Any]) -> list[str]:
    """Validate a parameter record; this does not validate its scientific value."""
    errors: list[str] = []
    for field in REQUIRED_PARAMETER_FIELDS:
        value = record.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            errors.append(f"{field} is required.")
    value = record.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append("value must be numeric.")
    elif not math.isfinite(float(value)):
        errors.append("value must be finite.")
    year = record.get("reference_year")
    if isinstance(year, bool) or not isinstance(year, int) or year < 1900:
        errors.append("reference_year must be an integer >= 1900.")
    lower = record.get("lower_bound")
    upper = record.get("upper_bound")
    invalid_lower = lower is not None and (
        isinstance(lower, bool) or not isinstance(lower, (int, float))
    )
    invalid_upper = upper is not None and (
        isinstance(upper, bool) or not isinstance(upper, (int, float))
    )
    if isinstance(lower, (int, float)) and not math.isfinite(float(lower)):
        invalid_lower = True
    if isinstance(upper, (int, float)) and not math.isfinite(float(upper)):
        invalid_upper = True
    if invalid_lower:
        errors.append("lower_bound must be finite numeric or null.")
    if invalid_upper:
        errors.append("upper_bound must be finite numeric or null.")
    numeric_bounds = isinstance(lower, (int, float)) and isinstance(
        upper, (int, float)
    )
    if numeric_bounds and lower > upper:
        errors.append("lower_bound cannot exceed upper_bound.")
    currency = record.get("currency")
    invalid_currency = currency is not None and (
        not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha()
    )
    if invalid_currency:
        errors.append("currency must be a three-letter code or null.")
    return errors
