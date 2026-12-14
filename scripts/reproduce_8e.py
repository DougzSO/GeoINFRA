"""Reproduce the 8E references through the parameter registry (P0 acceptance).

Everything is written to ``--work``; reference files are only read. Expected hashes
and tables are the ones recorded when 8E was produced. Needs the local raw and
interim data, which are not in Git.

    python scripts/reproduce_8e.py --work <empty folder> grids scenarios \\
        corridors sensitivity-sample
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import build_modelar_8e
import numpy as np
import vmbe_v8e as run
from build_hypothetical_corridors import INTERIM
from vmbe_sensitivity import joint_weights

SAMPLE_RUNS = 5


def grids(work: Path) -> list[str]:
    """Rasterise again from the raw data and compare every array."""
    target = work / "grids"
    target.mkdir(parents=True, exist_ok=True)
    run.prepare(run.CONFIGURATION, target)
    failures = []
    for rebuilt in sorted(target.glob("*.npz")):
        new, old = np.load(rebuilt), np.load(INTERIM / rebuilt.name)
        if set(new.files) != set(old.files):
            failures.append(f"{rebuilt.name}: arrays differ in name")
            continue
        different = [k for k in new.files if not np.array_equal(new[k], old[k])]
        print(f"{rebuilt.name}: {len(new.files)} arrays, different: {different}")
        failures += [f"{rebuilt.name}:{k}" for k in different]
    return failures


def scenarios(work: Path) -> list[str]:
    """All scenarios and variants, six pairs, both resolutions."""
    target = work / "results"
    run.run_scenarios(run.CONFIGURATION, target)
    recorded = json.loads((run.METRICS / "manifest.json").read_text("utf-8"))
    failures = []
    for name in ("scenarios.csv", "variants.csv"):
        found = run.digest(target / name)
        same = found == recorded["outputs_sha256"][name]
        print(f"{name}: {found[:12]} {'identical' if same else 'DIFFERENT'}")
        failures += [] if same else [name]
    return failures


def corridors(work: Path) -> list[str]:
    """The 66 published-format corridors and portal files."""
    out, portal = work / "v8E", work / "portal"
    build_modelar_8e.build(out=out, portal=portal)
    new = json.loads((out / "manifest.json").read_text("utf-8"))["outputs_sha256"]
    old = json.loads((run.V8E / "manifest.json").read_text("utf-8"))["outputs_sha256"]
    failures = []
    for path, expected in old.items():
        same = new.get(path) == expected
        print(f"{path}: {'identical' if same else 'DIFFERENT'}")
        failures += [] if same else [path]
    return failures


def sensitivity_sample(work: Path) -> list[str]:
    """First joint runs and first one-at-a-time weight against the saved rows."""
    del work

    def saved(name: str, keys: tuple[str, ...]) -> dict:
        with (run.METRICS / name).open(encoding="utf-8", newline="") as stream:
            return {tuple(r[k] for k in keys): r for r in csv.DictReader(stream)}

    joint = saved("sensitivity_joint.csv", ("cell_m", "run", "pair"))
    single = saved("sensitivity_oat.csv", ("weight", "multiplier", "pair"))
    failures, checked = [], 0

    def check(row: dict, expected: dict, label: tuple) -> None:
        nonlocal checked
        checked += 1
        if any(str(v) != expected[k] for k, v in row.items() if k in expected):
            failures.append(str(label))

    for cell in run.engine_settings(run.load_parameters()).cells:
        context = run.Context(cell)
        settings = context.settings
        scenario = context.scenario(run.REFERENCE)
        base = dict(scenario["penalties"])
        reference = context.route(scenario)
        rng = np.random.default_rng(settings.seed)
        for number in range(1, SAMPLE_RUNS + 1):
            weights = joint_weights(base, rng, *settings.multiplier_range)
            found = context.route({**scenario, "penalties": weights})
            for pair, entry in found.items():
                row = run.compare(entry, reference[pair], settings.near_m)
                key = (str(cell), str(number), pair)
                check(row, joint[key], key)
        if cell == settings.cells[0]:
            name = next(iter(base))
            for multiplier in settings.multiplier_range:
                weights = {**base, name: base[name] * multiplier}
                found = context.route({**scenario, "penalties": weights})
                for pair, entry in found.items():
                    row = run.compare(entry, reference[pair], settings.near_m)
                    key = (name, str(multiplier), pair)
                    check(row, single[key], key)
    print(f"sensitivity sample: {checked} saved rows, {len(failures)} different")
    return failures


STEPS = {
    "grids": grids,
    "scenarios": scenarios,
    "corridors": corridors,
    "sensitivity-sample": sensitivity_sample,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("steps", nargs="+", choices=STEPS)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    failures = []
    for step in args.steps:
        print(f"== {step}", flush=True)
        failures += STEPS[step](args.work)
    if failures:
        raise SystemExit(f"8E NOT reproduced: {failures}")
    print("8E reproduced:", ", ".join(args.steps))


if __name__ == "__main__":
    main()
