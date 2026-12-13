"""Reading of CO2 values as published by a source, without correcting them."""

from __future__ import annotations

from typing import Any

# Screening hypothesis, not a physical rule: a reported CO2 value below this share
# of the scope 1 total of the same record is flagged for documentary review.
INCONSISTENCY_SHARE = 0.01


def classify_co2(main: Any, biogenic: Any = None, scope1_t: Any = None) -> str:
    """Classify a CO2 value in kt; ``scope1_t`` is in tCO2e from the same record.

    No status confirms a true zero: the source has no field that states one.
    """
    values = [v for v in (main, biogenic) if v is not None and str(v).strip() != ""]
    scope1_kt = (scope1_t or 0) / 1000
    if not values:
        return "not_reported"
    if (main or 0) > 0:
        if main < INCONSISTENCY_SHARE * scope1_kt:
            return "inconsistent_with_record"
        return "reported_value"
    if (biogenic or 0) > 0:
        return "biogenic_only"
    return "zero_contradicted" if scope1_kt > 0 else "zero_unverified"
