"""Load and structurally validate GeoINFRA scenario drafts."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import yaml

ALLOWED_STATUSES = {"draft", "ready_for_evaluation", "archived"}
ALLOWED_PHASES = {"unspecified", "gas", "dense", "liquid"}
ALLOWED_MODES = {"pipeline", "road", "rail", "waterway"}


def load_scenario(path: Path) -> dict[str, Any]:
    """Load one UTF-8 YAML scenario and require a mapping at the top level."""
    try:
        content = path.read_text(encoding="utf-8-sig")
        if path.suffix.lower() == ".json":
            payload = json.loads(content)
        else:
            payload = yaml.safe_load(content)
    except (OSError, UnicodeDecodeError, yaml.YAMLError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read scenario file at {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Scenario YAML must contain a mapping at the top level.")
    return payload


def validate_scenario(payload: dict[str, Any]) -> list[str]:
    """Validate the scenario contract without assessing physical feasibility.

    Drafts may intentionally contain empty values. A scenario marked
    ready_for_evaluation must contain the minimum inputs and traceable evidence.
    """
    errors: list[str] = []
    for field in ("schema_version", "scenario_id", "title", "status"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} is required and must be a non-empty string.")

    status = payload.get("status")
    if isinstance(status, str) and status not in ALLOWED_STATUSES:
        errors.append(f"status must be one of: {', '.join(sorted(ALLOWED_STATUSES))}.")

    fluid = payload.get("fluid")
    if not isinstance(fluid, dict):
        errors.append("fluid must be a mapping.")
        fluid = {}
    phase = fluid.get("phase", "unspecified")
    if not isinstance(phase, str) or phase not in ALLOWED_PHASES:
        allowed_phases = ", ".join(sorted(ALLOWED_PHASES))
        errors.append(f"fluid.phase must be one of: {allowed_phases}.")

    components = fluid.get("components", [])
    if not isinstance(components, list):
        errors.append("fluid.components must be a list.")
        components = []
    fractions: list[float] = []
    all_fractions_present = bool(components)
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            errors.append(f"fluid.components[{index}] must be a mapping.")
            all_fractions_present = False
            continue
        name = component.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"fluid.components[{index}].name must be a non-empty string.")
        fraction = component.get("fraction")
        if fraction is None:
            all_fractions_present = False
            continue
        if isinstance(fraction, bool) or not isinstance(fraction, (int, float)):
            errors.append(
                f"fluid.components[{index}].fraction must be numeric or null."
            )
            all_fractions_present = False
            continue
        fraction_value = float(fraction)
        if not 0.0 <= fraction_value <= 1.0:
            errors.append(
                f"fluid.components[{index}].fraction must be between 0 and 1."
            )
        fractions.append(fraction_value)

    basis = fluid.get("composition_basis", "mole_fraction")
    allowed_bases = {"mole_fraction", "mass_fraction", "unspecified"}
    if not isinstance(basis, str) or basis not in allowed_bases:
        errors.append(
            "fluid.composition_basis must be mole_fraction, mass_fraction, "
            "or unspecified."
        )
    if components and all_fractions_present and len(fractions) == len(components):
        if abs(sum(fractions) - 1.0) > 0.01:
            errors.append("Fluid component fractions must sum to 1.0 (tolerance 0.01).")

    flow = fluid.get("flow_rate", {})
    if not isinstance(flow, dict):
        errors.append("fluid.flow_rate must be a mapping.")
        flow = {}
    flow_value = flow.get("value")
    if flow_value is not None:
        invalid_flow = isinstance(flow_value, bool) or not isinstance(
            flow_value, (int, float)
        )
        if invalid_flow or not math.isfinite(float(flow_value)) or flow_value <= 0:
            errors.append(
                "fluid.flow_rate.value must be a positive number or null."
            )
        if not isinstance(flow.get("unit"), str) or not flow["unit"].strip():
            errors.append(
                "fluid.flow_rate.unit is required when a flow rate is supplied."
            )

    modes = payload.get("candidate_modes", [])
    if not isinstance(modes, list):
        errors.append("candidate_modes must be a list.")
        modes = []
    for mode in modes:
        if not isinstance(mode, str) or mode not in ALLOWED_MODES:
            errors.append(f"Unsupported transport mode: {mode!r}.")

    for field in ("origin", "destination"):
        endpoint = payload.get(field, {})
        if not isinstance(endpoint, dict):
            errors.append(f"{field} must be a mapping.")
            continue

        coordinates = endpoint.get("coordinates")
        if coordinates is None:
            continue
        if not isinstance(coordinates, dict):
            errors.append(f"{field}.coordinates must be an object or null.")
            continue

        latitude = coordinates.get("latitude")
        longitude = coordinates.get("longitude")
        crs = coordinates.get("crs")
        invalid_latitude = (
            isinstance(latitude, bool)
            or not isinstance(latitude, (int, float))
            or not math.isfinite(float(latitude))
            or not -90 <= float(latitude) <= 90
        )
        invalid_longitude = (
            isinstance(longitude, bool)
            or not isinstance(longitude, (int, float))
            or not math.isfinite(float(longitude))
            or not -180 <= float(longitude) <= 180
        )
        if invalid_latitude:
            errors.append(
                f"{field}.coordinates.latitude must be finite and "
                "between -90 and 90."
            )
        if invalid_longitude:
            errors.append(
                f"{field}.coordinates.longitude must be finite and "
                "between -180 and 180."
            )
        if crs != "EPSG:4326":
            errors.append(f"{field}.coordinates.crs must be EPSG:4326.")

    evidence = payload.get("evidence", [])
    if not isinstance(evidence, list):
        errors.append("evidence must be a list.")
        evidence = []
    for index, item in enumerate(evidence):
        if not isinstance(item, dict) or not item.get("source_id"):
            errors.append(f"evidence[{index}] must include source_id.")

    if status == "ready_for_evaluation":
        for field in ("origin", "destination"):
            endpoint = payload.get(field)
            endpoint_missing = not isinstance(endpoint, dict)
            label_missing = endpoint_missing or not str(
                endpoint.get("label", "")
            ).strip()
            if label_missing:
                errors.append(
                    f"{field}.label is required for ready_for_evaluation."
                )
        if phase == "unspecified":
            errors.append("fluid.phase must be specified before evaluation.")
        if flow_value is None:
            errors.append("fluid.flow_rate.value is required before evaluation.")
        if not modes:
            errors.append("At least one candidate mode is required before evaluation.")
        if not components or not all_fractions_present:
            errors.append("Fluid composition must be populated before evaluation.")
        if not evidence:
            errors.append(
                "At least one evidence reference is required before evaluation."
            )

    return errors
