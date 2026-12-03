"""Command-line validation for GeoINFRA run-result records."""

from __future__ import annotations

import argparse
from pathlib import Path

from geoinfra.runs import load_run, validate_run


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a GeoINFRA run record.")
    parser.add_argument("path", type=Path, help="Path to the run JSON file.")
    args = parser.parse_args()
    try:
        payload = load_run(args.path)
    except ValueError as exc:
        parser.error(str(exc))
    errors = validate_run(payload)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(
        f"Run record structurally valid: {payload['run_id']} "
        f"({payload['status']})."
    )
    print("Structural validation only; no route or engineering result was verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
