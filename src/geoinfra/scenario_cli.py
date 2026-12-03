"""Command-line validation for scenario YAML files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from geoinfra.scenarios import load_scenario, validate_scenario


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a GeoINFRA scenario draft.")
    parser.add_argument("scenario", type=Path, help="Path to scenario YAML")
    args = parser.parse_args()
    try:
        payload = load_scenario(args.scenario)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_scenario(payload)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(
        f"Scenario structure valid: {payload.get('scenario_id')} "
        f"({payload.get('status')})."
    )
    print(
        "Structural validation only; no route, physical feasibility, "
        "CAPEX or OPEX was calculated."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
