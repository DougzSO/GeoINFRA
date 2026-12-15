"""Load and edit the parameter file ``data/assumptions/cost-parameters.json``."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from geoinfra.costs.types import Param

ROOT = Path(__file__).resolve().parents[3]
# The browser wheel ships these in geoinfra/_data; the repository keeps them in data/.
_WHEEL_DATA = Path(__file__).resolve().parents[1] / "_data"
_DATA = _WHEEL_DATA if _WHEEL_DATA.is_dir() else ROOT / "data" / "assumptions"
PARAMETERS_PATH = _DATA / "cost-parameters.json"
INDICES_PATH = _DATA / "cost-indices.json"


def load_document(path: Path = PARAMETERS_PATH) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def load_params(path: Path = PARAMETERS_PATH) -> dict[str, Param]:
    """Every parameter must carry unit, origin and an ABNT source reference."""
    params: dict[str, Param] = {}
    for identifier, raw in load_document(path)["parameters"].items():
        if not raw.get("source_ref") or not raw.get("unit"):
            raise ValueError(f"{identifier}: unit and source_ref are required.")
        params[identifier] = Param(
            id=identifier,
            value=raw["value"],
            unit=raw["unit"],
            origin=raw["origin"],
            source_ref=raw["source_ref"],
            base_year=raw.get("base_year"),
            currency=raw.get("currency"),
            note=raw.get("note", ""),
            lower_bound=raw.get("lower_bound"),
            upper_bound=raw.get("upper_bound"),
            source_url=raw.get("source_url"),
        )
    return params


def apply_overrides(
    params: Mapping[str, Param], overrides: Mapping[str, float] | None
) -> dict[str, Param]:
    """Return a copy where edited parameters have origin USUÁRIO."""
    edited = dict(params)
    for identifier, value in (overrides or {}).items():
        if identifier not in edited:
            raise KeyError(f"Unknown parameter {identifier!r}.")
        if edited[identifier].value is None:
            raise ValueError(
                f"{identifier} has no unit basis; it cannot be edited into a cost."
            )
        edited[identifier] = edited[identifier].with_user_value(value)
    return edited
