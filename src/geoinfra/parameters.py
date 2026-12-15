"""Single parameter registry: definitions, validation and engine settings (P0).

``data/assumptions/parameter-registry.json`` defines every parameter. A value lives
in exactly one place, named by ``binding``: a configuration file (such as
``v8E/parameters.json``), ``default`` in the registry, or a CSV register. A
configuration may override registry defaults in ``engine``, keyed by parameter ID.

Validation is structural. It does not make any value technically validated.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
_WHEEL_DATA = Path(__file__).resolve().parent / "_data"  # browser wheel only
REGISTRY_PATH = (
    _WHEEL_DATA if _WHEEL_DATA.is_dir() else ROOT / "data/assumptions"
) / "parameter-registry.json"
ASSETS_PATH = ROOT / "data/networks/pilot_es/assets.csv"

CATEGORIES = ("editavel", "avancado", "fixo_protegido", "dado_externo", "derivado")
STATUSES = (
    "consumed",
    "consumed_by_ttea",
    "reserved",
    "portal_only",
    "external",
    "derived",
)
BLOCKED = "bloqueado"
REFERENCE_SCENARIOS = ("S_ref", "S_base")  # 8E and 8B/8C reference names
TOP_KEYS = frozenset(
    "status note version derived_from_sha256 domain crs_grid cell_m "
    "sensitivity_cell_m colocation_distance_m crossing_reference_length_m origins "
    "destinations classes scenarios engine justifications".split()
)
SCENARIO_KEYS = frozenset(
    "description extends block unblock penalties colocation_pipeline "
    "colocation_road_rail".split()
)


class ParameterError(ValueError):
    """Unknown, invalid or non-editable parameter."""


@dataclass(frozen=True)
class EngineSettings:
    """Values the spatial engine reads, resolved from one configuration."""

    crs: str
    cells: tuple[int, ...]
    colocation_distance_m: float
    slope_limits_pct: tuple[float, ...]
    strahler_orders: tuple[int, int]
    dedup_m: float
    crossing_reference_length_m: float | None
    floodplain_units: tuple[str, ...]
    origin_reach_m: float
    heritage_buffer_km: float
    seed: int
    runs: int
    multiplier_range: tuple[float, float]
    report_thresholds: tuple[float, ...]
    stable_overlap: float
    stable_run_share: float
    near_m: float

    def preparation(self) -> dict[str, Any]:
        """Parameters that change the rasterised grids."""
        return {
            "crs": self.crs,
            "colocation_distance_m": self.colocation_distance_m,
            "slope_limits_pct": list(self.slope_limits_pct),
            "strahler_orders": list(self.strahler_orders),
            "dedup_m": self.dedup_m,
            "floodplain_units": list(self.floodplain_units),
            "heritage_buffer_km": self.heritage_buffer_km,
        }

    def cache_suffix(self) -> str:
        """Empty for the preparation of the existing grids, a hash otherwise.

        The reference is a fixed record in the registry, so editing a default can
        never make an old grid pass for a new one.
        """
        current = self.preparation()
        if current == load_registry_document()["reference_preparation"]:
            return ""
        text = json.dumps(current, sort_keys=True)
        return "_" + hashlib.sha256(text.encode()).hexdigest()[:10]


@lru_cache(maxsize=1)
def load_registry_document() -> dict[str, Any]:
    return json.loads(REGISTRY_PATH.read_text("utf-8"))


@lru_cache(maxsize=1)
def registry() -> dict[str, dict[str, Any]]:
    """Definitions indexed by ID, rejecting duplicates and unknown classes."""
    result: dict[str, dict[str, Any]] = {}
    for entry in load_registry_document()["parameters"]:
        identifier = entry["id"]
        if identifier in result:
            raise ParameterError(f"duplicated parameter: {identifier}")
        if entry["category"] not in CATEGORIES or entry["status"] not in STATUSES:
            raise ParameterError(f"{identifier}: unknown category or status")
        if entry["binding"] == "default" and "default" not in entry:
            raise ParameterError(f"{identifier}: default is required")
        result[identifier] = entry
    return result


def definition(identifier: str) -> dict[str, Any]:
    try:
        return registry()[identifier]
    except KeyError:
        raise ParameterError(f"unknown parameter: {identifier}") from None


def default_value(identifier: str) -> Any:
    """Registry default of a parameter whose value lives in the registry."""
    entry = definition(identifier)
    if entry["binding"] != "default":
        raise ParameterError(f"{identifier}: the value does not live in the registry")
    return copy.deepcopy(entry["default"])


def _number(value: Any, identifier: str, *, positive: bool = False) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not math.isfinite(value)
    ):
        raise ParameterError(f"{identifier}: a finite number is required")
    if value < 0 or (positive and value == 0):
        sign = "positive" if positive else "zero or positive"
        raise ParameterError(f"{identifier}: value must be {sign}")
    return value


def asset_ids() -> set[str]:
    with ASSETS_PATH.open(encoding="utf-8", newline="") as stream:
        return {row["asset_id"] for row in csv.DictReader(stream)}


def check_value(identifier: str, value: Any, unit: str | None = None) -> None:
    """Type, unit and admissible values. No range is invented where none exists."""
    entry = definition(identifier)
    kind = entry["type"]
    if unit is not None and unit != entry["unit"]:
        raise ParameterError(f"{identifier}: unit must be {entry['unit']!r}")
    if "required_value" in entry and value != entry["required_value"]:
        raise ParameterError(f"{identifier}: fixed at {entry['required_value']}")
    if kind == "weight":
        _number(value, identifier)
    elif kind == "block":
        if value != BLOCKED:
            _number(value, identifier)
    elif kind == "factor":
        if _number(value, identifier, positive=True) > 1:
            raise ParameterError(f"{identifier}: factor must be in (0, 1]")
    elif kind == "positive":
        _number(value, identifier, positive=True)
    elif kind == "integer":
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ParameterError(f"{identifier}: a positive integer is required")
        if "options" in entry and value not in entry["options"]:
            raise ParameterError(f"{identifier}: options are {entry['options']}")
    elif kind == "increasing":
        if not isinstance(value, list | tuple) or len(value) != entry["length"]:
            raise ParameterError(f"{identifier}: {entry['length']} values required")
        numbers = [_number(v, identifier, positive=True) for v in value]
        if any(a >= b for a, b in zip(numbers, numbers[1:], strict=False)):
            raise ParameterError(f"{identifier}: values must increase")
    elif kind == "codes":
        if not value or not set(value) <= set(entry["options"]):
            raise ParameterError(f"{identifier}: options are {entry['options']}")
    elif kind == "thresholds":
        if not isinstance(value, Mapping) or set(value) != {
            "report",
            "stable_overlap",
            "run_share",
        }:
            raise ParameterError(f"{identifier}: report, stable_overlap, run_share")
        for share in (*value["report"], value["stable_overlap"], value["run_share"]):
            if _number(share, identifier, positive=True) > 1:
                raise ParameterError(f"{identifier}: shares must be in (0, 1]")
    elif kind == "assets":
        if not isinstance(value, Mapping) or not value:
            raise ParameterError(f"{identifier}: at least one entry is required")
        known = asset_ids()
        for key, item in value.items():
            if item.get("kind") != "onshore_fields" and item.get("asset_id") not in (
                known
            ):
                raise ParameterError(f"{identifier}: {key} is not a registered asset")
    elif kind == "string":
        if not isinstance(value, str) or not value:
            raise ParameterError(f"{identifier}: text is required")


def _resolve(scenarios: Mapping[str, Any], name: str, seen: tuple = ()) -> dict:
    if name not in scenarios or name in seen:
        raise ParameterError(f"scenario {name!r} is missing or extends itself")
    scenario = scenarios[name]
    if "extends" not in scenario:
        return dict(scenario)
    base = _resolve(scenarios, scenario["extends"], (*seen, name))
    merged = {**base, **scenario}
    merged["penalties"] = {**base["penalties"], **scenario.get("penalties", {})}
    return merged


def reference_scenario(configuration: Mapping[str, Any]) -> str:
    for name in REFERENCE_SCENARIOS:
        if name in configuration["scenarios"]:
            return name
    raise ParameterError(f"no reference scenario among {REFERENCE_SCENARIOS}")


def validate_configuration(configuration: Mapping[str, Any]) -> None:
    """Reject unknown keys, invalid values and weakened protected restrictions."""
    unknown = set(configuration) - TOP_KEYS
    if unknown:
        raise ParameterError(f"unknown configuration keys: {sorted(unknown)}")
    required = ("crs_grid", "cell_m", "sensitivity_cell_m", "colocation_distance_m",
                "origins", "destinations", "classes", "scenarios")  # fmt: skip
    missing = [key for key in required if key not in configuration]
    if missing:
        raise ParameterError(f"missing configuration keys: {missing}")
    check_value("malha.crs", configuration["crs_grid"])
    check_value("malha.resolucao", configuration["cell_m"])
    check_value("malha.resolucao", configuration["sensitivity_cell_m"])
    check_value("regra.coloc_distancia", configuration["colocation_distance_m"])
    if "crossing_reference_length_m" in configuration:
        check_value("regra.travessia_ref", configuration["crossing_reference_length_m"])
    check_value("cenario.origem", configuration["origins"])
    check_value("cenario.destino", configuration["destinations"])

    classes = configuration["classes"]
    for name, spec in classes.items():
        if spec.get("group") not in ("A", "B", "C", "D"):
            raise ParameterError(f"{name}: group must be A, B, C or D")
    scenarios = configuration["scenarios"]
    reference_scenario(configuration)
    for name in scenarios:
        extra = set(scenarios[name]) - SCENARIO_KEYS
        if extra:
            raise ParameterError(f"{name}: unknown keys {sorted(extra)}")
        scenario = _resolve(scenarios, name)
        unblock = set(scenario.get("unblock", ()))
        if unblock - set(classes):
            raise ParameterError(f"{name}: unblock refers to unknown classes")
        for key, weight in scenario.get("penalties", {}).items():
            if key not in classes:
                raise ParameterError(f"{name}: penalty for unknown class {key!r}")
            _number(weight, f"{name}.{key}")
        for factor in ("colocation_pipeline", "colocation_road_rail"):
            if factor in scenario:
                check_value(f"fator.{factor}", scenario[factor])
        for key, spec in classes.items():
            entry = registry().get(f"bloqueio.{key}")
            if not entry or entry["category"] != "fixo_protegido":
                continue
            blocked = spec["group"] in scenario["block"] and key not in unblock
            if not blocked and name not in entry.get("allowed_exceptions", ()):
                raise ParameterError(f"{name}: {key} is protected and must be blocked")
    for identifier, value in configuration.get("engine", {}).items():
        entry = definition(identifier)
        if entry["binding"] != "default" or entry["status"] != "consumed":
            raise ParameterError(f"{identifier}: cannot be set in 'engine'")
        if not entry["user_editable"]:
            raise ParameterError(f"{identifier}: protected, not editable")
        if entry["category"] == "avancado" and not configuration.get(
            "justifications", {}
        ).get(identifier):
            raise ParameterError(f"{identifier}: a justification is required")
        check_value(identifier, value)


def scenario_policy(name: str) -> dict[str, Any]:
    """How a scenario may be used; only listed scenarios are restricted."""
    policies = load_registry_document()["scenario_policies"]
    return copy.deepcopy(
        policies.get(name, {"role": "screening", "diagnostic_only": False})
    )


def resolved_scenario(configuration: Mapping[str, Any], name: str) -> dict[str, Any]:
    """A scenario with everything it inherits, as the engine applies it."""
    return copy.deepcopy(_resolve(configuration["scenarios"], name))


def resolved_parameters(configuration: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Every registry parameter with the value this configuration gives it.

    Class weights and exclusions are those of the reference scenario. TTEA,
    reserved, external and derived entries have no value here (``None``).
    """
    reference = reference_scenario(configuration)
    base = _resolve(configuration["scenarios"], reference)
    overrides = configuration.get("engine", {})

    def bound(identifier: str, binding: str | None) -> Any:
        if binding == "default":
            return copy.deepcopy(overrides.get(identifier, default_value(identifier)))
        if not binding or not binding.startswith("config:"):
            return None
        path = binding.removeprefix("config:").split("/")
        if path[:2] == ["reference", "block"]:
            name = path[2]
            if name not in configuration["classes"]:
                return None
            group = configuration["classes"][name]["group"]
            if group in base["block"] and name not in base.get("unblock", ()):
                return BLOCKED
            return base["penalties"].get(name, 0)
        value: Any = configuration
        if path[0] == "reference":
            value, path = base, path[1:]
        for key in path:
            if not isinstance(value, Mapping) or key not in value:
                return None
            value = value[key]
        return copy.deepcopy(value)

    return [
        {
            "id": identifier,
            "value": bound(identifier, entry["binding"]),
            "unit": entry["unit"],
            "category": entry["category"],
            "status": entry["status"],
        }
        for identifier, entry in registry().items()
    ]


def engine_settings(configuration: Mapping[str, Any]) -> EngineSettings:
    """Validate a configuration and resolve every value the engine reads."""
    validate_configuration(configuration)
    overrides = configuration.get("engine", {})

    def get(identifier: str) -> Any:
        return overrides.get(identifier, default_value(identifier))

    thresholds = get("sens.limiar")
    return EngineSettings(
        crs=configuration["crs_grid"],
        cells=tuple(
            dict.fromkeys(
                (configuration["cell_m"], configuration["sensitivity_cell_m"])
            )
        ),
        colocation_distance_m=configuration["colocation_distance_m"],
        slope_limits_pct=tuple(get("regra.declividade_limites")),
        strahler_orders=tuple(get("regra.ordem_travessia")),
        dedup_m=get("regra.dedup_drenagem"),
        crossing_reference_length_m=configuration.get("crossing_reference_length_m"),
        floodplain_units=tuple(get("regra.planicie_unidades")),
        origin_reach_m=get("regra.origem_bloqueada"),
        heritage_buffer_km=default_value("regra.entorno_duto"),
        seed=get("sens.semente"),
        runs=get("sens.rodadas"),
        multiplier_range=tuple(get("sens.faixa")),
        report_thresholds=tuple(thresholds["report"]),
        stable_overlap=thresholds["stable_overlap"],
        stable_run_share=thresholds["run_share"],
        near_m=get("sens.proximidade"),
    )


def load_configuration(path: Path) -> dict[str, Any]:
    configuration = json.loads(Path(path).read_text("utf-8"))
    validate_configuration(configuration)
    return configuration


def set_parameter(
    configuration: Mapping[str, Any],
    identifier: str,
    value: Any,
    *,
    unit: str | None = None,
    justification: str | None = None,
) -> dict[str, Any]:
    """Return a new validated configuration with one parameter changed.

    Protected, external, derived, reserved and portal-only parameters are
    refused. TTEA values are changed in their CSV register, not here.
    """
    entry = definition(identifier)
    if not entry["user_editable"]:
        raise ParameterError(
            f"{identifier}: not editable ({entry['category']}, {entry['status']})"
        )
    check_value(identifier, value, unit)
    if entry["category"] == "avancado" and not justification:
        raise ParameterError(f"{identifier}: a justification is required")

    new = copy.deepcopy(dict(configuration))
    if justification:
        new.setdefault("justifications", {})[identifier] = justification
    binding = entry["binding"]
    if binding == "default":
        new.setdefault("engine", {})[identifier] = copy.deepcopy(value)
    else:
        path = binding.removeprefix("config:").split("/")
        if path[0] == "reference":
            name = path[-1]
            if name not in new["classes"]:
                raise ParameterError(f"{identifier}: class absent from configuration")
            scenario = new["scenarios"][reference_scenario(new)]
            if path[1] == "penalties":
                scenario["penalties"][name] = value
            else:  # block: a number trades the exclusion for that penalty
                unblock = set(scenario.get("unblock", ()))
                if value == BLOCKED:
                    unblock.discard(name)
                    scenario["penalties"].pop(name, None)
                else:
                    unblock.add(name)
                    scenario["penalties"][name] = value
                scenario["unblock"] = sorted(unblock)
        else:
            target = new
            for key in path[:-1]:
                if key not in target:
                    raise ParameterError(f"{identifier}: {key!r} is absent")
                target = target[key]
            target[path[-1]] = copy.deepcopy(value)
    validate_configuration(new)
    return new
