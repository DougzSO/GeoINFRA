"""Single entry point of the browser engine (also used natively for parity).

``run`` takes already parsed JSON documents and returns the alternatives document of
``geoinfra.netopt``. It reads no file and writes none: the page fetches the pilot
contract, graph and matrix, and the worker hands them over. The result is a draft
screening, never an approved route (ADR-0028).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from geoinfra import netopt
from geoinfra.pilot_reader import read_pilot

# Options a caller may set; anything else is refused instead of ignored.
COST_OPTIONS = (
    "k",
    "variant",
    "target_year",
    "target_currency",
    "cost_overrides",
    "include_liquefaction",
)
MODEL_OPTIONS = (
    "supply_case",
    "supply_override_kt",
    "target_kt",
    "shortfall_penalty_per_kt",
    "reference_reduction",
    "allocation",
    "network_scope",
    "max_branch_km",
    "time_limit_s",
    "mip_rel_gap",
    "multiple_optima_check",
)
# Wall-clock fields: the only part of the result that differs between two runs.
VOLATILE = ("timing", "seconds")


def build_params(options: Mapping[str, Any] | None) -> netopt.NetoptParams:
    options = dict(options or {})
    unknown = sorted(set(options) - set(COST_OPTIONS) - set(MODEL_OPTIONS))
    if unknown:
        raise netopt.NetoptError(f"unknown option(s): {unknown}")
    return netopt.params_from_costs(**options)


def run(
    pilot: Mapping[str, Any] | str | bytes,
    graph: Mapping[str, Any],
    road_matrix: Mapping[str, Any] | None = None,
    options: Mapping[str, Any] | None = None,
    configs: Sequence[str] | None = None,
    *,
    require_portal: bool = True,
) -> dict[str, Any]:
    """The alternatives of one pilot preset (``graph``) under ``options``."""
    contract = read_pilot(pilot, require_portal=require_portal)
    limits = contract.get("portal_engine") or {}
    chosen = list(configs) if configs else None
    allowed = limits.get("allowed_configs")
    if allowed and require_portal:
        chosen = chosen if chosen is not None else list(allowed)
        refused = sorted(set(chosen) - set(allowed))
        if refused:
            raise netopt.NetoptError(
                f"{contract['pilot_id']}: configuration(s) {refused} are not allowed "
                f"in the portal (allowed: {sorted(allowed)}); see portal_engine"
            )
    result = netopt.alternatives(
        graph, road_matrix, build_params(options), contract, configs=chosen
    )
    if limits.get("notice"):
        notice = " ".join(str(limits["notice"]).split())
        result["portal_notice"] = notice
        result["warnings"] = [notice, *result["warnings"]]
    return result


def without_volatile(value: Any) -> Any:
    """``value`` without wall-clock fields, for comparing two runs."""
    if isinstance(value, dict):
        return {k: without_volatile(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [without_volatile(v) for v in value]
    return value


def run_json(
    pilot: str,
    graph: str,
    road_matrix: str | None,
    options: str | None,
    configs: str | None,
    require_portal: bool = True,
) -> str:
    """``run`` on JSON text, returning JSON text (the worker's only Python call)."""
    import json

    result = run(
        pilot,
        json.loads(graph),
        json.loads(road_matrix) if road_matrix else None,
        json.loads(options) if options else None,
        json.loads(configs) if configs else None,
        require_portal=require_portal,
    )
    return json.dumps(result, ensure_ascii=False, allow_nan=False)
