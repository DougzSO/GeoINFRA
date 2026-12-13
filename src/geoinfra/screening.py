"""Screening classification of HYPOTHETICAL corridors (not a feasibility result)."""

from __future__ import annotations

from collections.abc import Mapping

SCREENING_PASS = "SCREENING_PASS"
RESTRICTED = "RESTRICTED"
REJECTED = "REJECTED"
INSUFFICIENT_DATA = "INSUFFICIENT_DATA"

# Lei 15.190/2025, Anexo: new pipelines outside the Amazônia biome (art. 43, I:
# consultation trigger, not an exclusion). Constitutional challenges are pending.
TI_QUILOMBOLA_KM = 5.0
UNKNOWN_SHARE_LIMIT = 0.05


def classify(metrics: Mapping[str, float]) -> tuple[str, list[str]]:
    """Return the class and every reason that applies.

    ``metrics`` needs ``length_km``, ``km_group_a``, ``km_group_b``,
    ``km_mining_concession``, ``km_unknown`` and ``distance_ti_quilombola_km``.
    A missing key raises: an unevaluated criterion must never count as passed.
    """
    reasons: list[str] = []
    rejected = metrics["km_group_a"] > 0
    if rejected:
        reasons.append("cruza exclusão obrigatória (grupo A)")
    insufficient = metrics["km_unknown"] > UNKNOWN_SHARE_LIMIT * metrics["length_km"]
    if insufficient:
        reasons.append("uso do solo desconhecido em parte relevante do traçado")
    restricted = False
    if metrics["km_group_b"] > 0:
        restricted = True
        reasons.append("cruza área de forte restrição (grupo B)")
    if metrics["distance_ti_quilombola_km"] <= TI_QUILOMBOLA_KM:
        restricted = True
        reasons.append("a 5 km ou menos de terra indígena ou quilombola")
    if metrics["km_mining_concession"] > 0:
        restricted = True
        reasons.append("cruza concessão de lavra ou licenciamento mineral")
    if rejected:
        return REJECTED, reasons
    if insufficient:
        return INSUFFICIENT_DATA, reasons
    if restricted:
        return RESTRICTED, reasons
    return SCREENING_PASS, reasons
