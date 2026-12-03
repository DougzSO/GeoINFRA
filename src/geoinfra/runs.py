"""Structural validation for GeoINFRA scenario execution records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ALLOWED_RUN_STATUSES = {
    "not_executed", "running", "completed", "failed", "cancelled"
}


def load_run(path: Path) -> dict[str, Any]:
    """Load a UTF-8 JSON run record and require an object at the top level."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read run record at {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Run record must contain a JSON object at the top level.")
    return payload


def validate_run(payload: dict[str, Any]) -> list[str]:
    """Validate run-record structure; do not infer that a model was executed."""
    errors: list[str] = []
    for field in ("run_id", "scenario_id", "status", "created_at"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} is required and must be a non-empty string.")
    status = payload.get("status")
    if isinstance(status, str) and status not in ALLOWED_RUN_STATUSES:
        errors.append(
            "status must be one of: "
            + ", ".join(sorted(ALLOWED_RUN_STATUSES))
            + "."
        )
    snapshot = payload.get("inputs_snapshot")
    if not isinstance(snapshot, dict):
        errors.append("inputs_snapshot must be an object.")
    execution = payload.get("execution")
    if not isinstance(execution, dict):
        errors.append("execution must be an object.")
    outputs = payload.get("outputs")
    if not isinstance(outputs, dict):
        errors.append("outputs must be an object.")
    else:
        for field in ("routes", "metrics", "artifacts", "warnings"):
            if not isinstance(outputs.get(field), list):
                errors.append(f"outputs.{field} must be a list.")
    if status == "not_executed" and isinstance(outputs, dict):
        if outputs.get("routes") or outputs.get("metrics"):
            errors.append(
                "not_executed records cannot contain route or metric results."
            )
    if status == "completed" and isinstance(execution, dict):
        if not execution.get("engine_id") or not execution.get("method_id"):
            errors.append(
                "completed records require execution.engine_id and method_id."
            )
    return errors
