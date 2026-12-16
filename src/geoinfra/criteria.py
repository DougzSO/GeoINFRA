"""Selection-criteria presets for supply sources (ADR-0025, ADR-0032).

A preset is a set of optional rules read from ``pilot.yaml`` (``criteria_presets``).
Applying it only *filters* a supply table; it computes no route, cost or feasibility.
Distances are straight-line distances to the mapped right of way (no connectivity is
inferred from them). Comparisons are strict ("more than", "less than"), as in the
funder's slide; an absent rule is off.

Units: supply in kt CO2/year, distances in km (straight line, WGS84 great circle as
published by the pilot data tables).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

SUPPLY_CASES = ("low", "central", "high")
RULE_KEYS = (
    "min_supply_kt_per_year",
    "max_distance_to_right_of_way_km",
    "max_distance_to_destination_km",
    "trunks",
    "destinations",
)


@dataclass(frozen=True)
class CriteriaRules:
    """Optional rules of a preset. ``None`` or an empty tuple means the rule is off."""

    min_supply_kt_per_year: float | None = None
    max_distance_to_right_of_way_km: float | None = None
    max_distance_to_destination_km: float | None = None
    trunks: tuple[str, ...] = ()
    destinations: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, rules: Mapping[str, Any]) -> CriteriaRules:
        unknown = set(rules) - set(RULE_KEYS)
        if unknown:
            raise ValueError(f"unknown criteria rule(s): {sorted(unknown)}")

        def limit(key: str) -> float | None:
            value = rules.get(key)
            if value is None:
                return None
            if (
                isinstance(value, bool)
                or not isinstance(value, int | float)
                or value < 0
            ):
                raise ValueError(f"{key} must be a non-negative number, got {value!r}")
            return float(value)

        return cls(
            min_supply_kt_per_year=limit("min_supply_kt_per_year"),
            max_distance_to_right_of_way_km=limit("max_distance_to_right_of_way_km"),
            max_distance_to_destination_km=limit("max_distance_to_destination_km"),
            trunks=tuple(str(t) for t in rules.get("trunks", ())),
            destinations=tuple(str(d) for d in rules.get("destinations", ())),
        )


@dataclass(frozen=True)
class Selection:
    """Result of a preset on a table: what passed and why the others did not."""

    selected: tuple[Mapping[str, Any], ...]
    considered: int
    without_distance: int
    total_supply_kt_per_year: float
    nearest_trunk: Mapping[str, str]
    straight_line_to_trunk_km: float


def trunk_column(trunk: str) -> str:
    return f"dist_{trunk.lower()}_km"


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def select_sources(
    rows: Iterable[Mapping[str, Any]],
    rules: CriteriaRules,
    supply_case: str = "central",
    destination_column: str = "dist_destination_km",
) -> Selection:
    """Apply ``rules`` to ``rows``.

    Row keys: ``facility_id``, ``supply_<case>_kt``, ``dist_<trunk>_km``.

    A row lacking a distance that an active rule needs is excluded and counted in
    ``without_distance``: a missing value is never read as zero.
    """
    if supply_case not in SUPPLY_CASES:
        raise ValueError(
            f"supply_case must be one of {SUPPLY_CASES}, got {supply_case!r}"
        )
    supply_key = f"supply_{supply_case}_kt"
    selected: list[Mapping[str, Any]] = []
    nearest: dict[str, str] = {}
    missing = 0
    considered = 0
    line_km = 0.0
    for row in rows:
        considered += 1
        supply = _number(row.get(supply_key))
        if supply is None:
            missing += 1
            continue
        if (
            rules.min_supply_kt_per_year is not None
            and not supply > rules.min_supply_kt_per_year
        ):
            continue
        best: tuple[float, str] | None = None
        if rules.max_distance_to_right_of_way_km is not None:
            distances = [
                (d, trunk)
                for trunk in rules.trunks
                if (d := _number(row.get(trunk_column(trunk)))) is not None
            ]
            if not distances:
                missing += 1
                continue
            best = min(distances)
            if not best[0] < rules.max_distance_to_right_of_way_km:
                continue
        if rules.max_distance_to_destination_km is not None:
            to_destination = _number(row.get(destination_column))
            if to_destination is None:
                missing += 1
                continue
            if not to_destination < rules.max_distance_to_destination_km:
                continue
        selected.append(row)
        if best is not None:
            nearest[str(row["facility_id"])] = best[1]
            line_km += best[0]
    return Selection(
        selected=tuple(selected),
        considered=considered,
        without_distance=missing,
        total_supply_kt_per_year=sum(float(r[supply_key]) for r in selected),
        nearest_trunk=nearest,
        straight_line_to_trunk_km=line_km,
    )
