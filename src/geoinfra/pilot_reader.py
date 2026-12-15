"""Reader of the compiled pilot contract (pilot.yaml turned into JSON at build time).

The browser has no YAML parser. ``scripts/build_modelar_engine.py`` compiles each
pilot with ``run_in_portal: true`` to JSON; this module reads that JSON and checks only
the structure the engine needs. It validates nothing technical.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any


class PilotReadError(ValueError):
    """The compiled contract is not usable."""


def read_pilot(
    text: str | bytes | Mapping[str, Any], *, require_portal: bool = True
) -> dict[str, Any]:
    """The pilot contract as a dict, from JSON text or an already parsed mapping.

    ``require_portal=False`` is for test harnesses only (never for the page): it
    reads a contract that ADR-0010 keeps out of the portal, without changing it.
    """
    document = json.loads(text) if isinstance(text, (str, bytes)) else dict(text)
    if not isinstance(document, dict) or "pilot_id" not in document:
        raise PilotReadError("not a compiled pilot contract (no pilot_id)")
    if require_portal and document.get("run_in_portal") is not True:
        raise PilotReadError(f"{document['pilot_id']}: run_in_portal is not true")
    return document
