"""Central registry of pilot studies, shared with the Modelar page.

The registry says which data, configuration and runs belong to each pilot. It
defines no parameter: definitions stay in the parameter registry.
"""

import json
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PORTAL_DATA = ROOT / "site" / "static" / "data" / "modelar"
REGISTRY_PATH = PORTAL_DATA / "pilots.json"
# Executions sealed before the registry existed have no pilot and belong to this one.
LEGACY_PILOT_ID = "es"
REQUIRED = (
    "id",
    "name",
    "description",
    "status",
    "priority",
    "view",
    "data_version",
    "crs",
    "data",
    "modules",
    "runs",
    "validation",
    "limitations",
)


# Sections every pilot explains above its map (see site/static/js/modelar-shell.js).
EXPLAINER_SECTIONS = (
    "identification",
    "implemented",
    "limitations",
    "adjustable",
    "protected",
    "status",
    "next",
)


class PilotError(ValueError):
    """The registry or a request for a pilot is inconsistent."""


def validate_registry(document: dict[str, Any]) -> list[str]:
    """Structural problems of a registry; isolation of data folders included."""
    problems: list[str] = []
    pilots = document.get("pilots") or []
    ids = [p.get("id") for p in pilots]
    if len(ids) != len(set(ids)):
        problems.append("pilot ids must be unique")
    for field in ("default_pilot", "legacy_link_pilot"):
        if document.get(field) not in ids:
            problems.append(f"{field} is not a registered pilot")
    section_ids = [x.get("id") for x in document.get("explainer_sections") or []]
    if len(section_ids) != len(EXPLAINER_SECTIONS) or set(section_ids) != set(
        EXPLAINER_SECTIONS
    ):
        problems.append("explainer_sections must list the seven standard sections")
    owners: dict[str, str] = {}
    for pilot in pilots:
        name = pilot.get("id")
        explainer = pilot.get("explainer") or {}
        for section in EXPLAINER_SECTIONS:
            items = explainer.get(section)
            if not items or not all(isinstance(t, str) and t.strip() for t in items):
                problems.append(f"{name}: explainer section {section} is empty")
        problems += [f"{name}: {f} is missing" for f in REQUIRED if f not in pilot]
        for folder in (pilot.get("data") or {}).values():
            path = PurePosixPath(folder)
            if path.is_absolute() or ".." in path.parts:
                problems.append(f"{name}: data folder leaves the registry: {folder}")
            if owners.setdefault(path.as_posix(), name) != name:
                problems.append(f"{name}: data folder shared between pilots: {folder}")
    return problems


def load_registry(path: Path = REGISTRY_PATH) -> dict[str, Any]:
    document = json.loads(Path(path).read_text("utf-8"))
    problems = validate_registry(document)
    if problems:
        raise PilotError("; ".join(problems))
    return document


def get_pilot(pilot_id: str, path: Path = REGISTRY_PATH) -> dict[str, Any]:
    """The registered pilot; an unknown id never falls back to another one."""
    for pilot in load_registry(path)["pilots"]:
        if pilot["id"] == pilot_id:
            return pilot
    raise PilotError(f"unknown pilot: {pilot_id}")


def runnable_pilot(pilot_id: str) -> dict[str, Any]:
    """A pilot the routing engine may execute."""
    pilot = get_pilot(pilot_id)
    if "routing_runs" not in pilot["modules"]:
        raise PilotError(f"{pilot_id}: no routing inputs or scenarios yet")
    return pilot
