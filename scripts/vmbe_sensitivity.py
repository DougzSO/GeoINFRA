"""Lote 8E-1: exploratory sensitivity of the S_base routing weights.

Each continuous penalty of S_base is multiplied by 0.5-2 (one at a time, then all
together with a fixed seed). This range is a robustness-test hypothesis, not a
confidence interval or a validated distribution. Exclusions, legal limits, buffers
and co-location factors are never perturbed.

Only metrics are written, to ``vmbe/``. ``parameters.json`` and the published
corridors are read, never changed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
from build_hypothetical_corridors import (
    INTERIM,
    IPR,
    OUTPUT,
    ROOT,
    Grid,
    cost_surface,
    esri_polygon,
    free_start,
    projector,
    resolve,
)
from shapely.geometry import LineString, Point

from geoinfra.arcgis_snapshot import read_features
from geoinfra.least_cost import least_cost_paths
from geoinfra.parameters import default_value

VMBE = OUTPUT / "vmbe"
CELL = 250
LOW, HIGH = default_value("sens.faixa")
SEED = default_value("sens.semente")
# Ordered families: joint sampling never inverts the order of the base weights.
FAMILIES = (
    ("travessia_menor", "travessia_media", "travessia_maior"),
    (
        "declividade_8_15",
        "declividade_15_30",
        "declividade_30_47",
        "declividade_25_45g",
        "declividade_45g",
    ),
    ("vegetacao_inicial", "vegetacao_nativa"),
    ("urbana_outras", "urbana_densa"),
)


def joint_weights(
    base: dict[str, float],
    rng: np.random.Generator,
    low: float = LOW,
    high: float = HIGH,
) -> dict:
    """Log-uniform multipliers in [low, high], order kept inside each family."""
    factors = np.exp(rng.uniform(np.log(low), np.log(high), len(base)))
    weights = {k: v * f for (k, v), f in zip(base.items(), factors, strict=True)}
    for family in FAMILIES:
        for name, value in zip(
            family, sorted(weights[n] for n in family), strict=True
        ):
            weights[name] = value
    return weights


def setup(parameters: dict):
    """Cached class grids plus origin cells and destination cells."""
    project = projector(parameters["crs_grid"])
    state = next(
        project(esri_polygon(f["geometry"]["rings"]))
        for f in read_features(IPR / "layer_0021")
        if f["attributes"]["Estado"] == "ES"
    )
    grid = Grid(state.bounds, CELL)
    stored = np.load(INTERIM / f"classes_{CELL}.npz")
    classes = {k[2:]: stored[k] for k in stored.files if k.startswith("c_")}
    near = {k[2:]: stored[k] for k in stored.files if k.startswith("n_")}
    grid.set_land(classes.pop("dominio"))

    with (ROOT / "data/networks/pilot_es/assets.csv").open(encoding="utf-8") as s:
        assets = {row["asset_id"]: row for row in csv.DictReader(s)}

    def asset_cell(asset_id: str) -> tuple[int, int]:
        row = assets[asset_id]
        point = project(Point(float(row["longitude"]), float(row["latitude"])))
        rows, cols = grid.index(np.array([point.x]), np.array([point.y]))
        return int(rows[0]), int(cols[0])

    onshore = {
        f["attributes"]["FID"]
        for f in read_features(IPR / "layer_0520")
        if str(f["attributes"].get("NOM_BACIA") or "").upper().startswith("ESP")
        and str(f["attributes"].get("AMBIENTE") or "").upper().startswith("T")
    }
    fields: set[tuple[int, int]] = set()
    for f in read_features(IPR / "layer_0520_geometry"):
        if f["attributes"]["FID"] in onshore:
            polygon = project(esri_polygon(f["geometry"]["rings"]))
            cells = np.nonzero(grid.touched([polygon]))
            fields.update(zip(*(c.tolist() for c in cells), strict=True))

    goals = {
        key: (
            sorted(fields)
            if value.get("kind") == "onshore_fields"
            else [asset_cell(value["asset_id"])]
        )
        for key, value in parameters["destinations"].items()
    }
    origins = {
        key: asset_cell(value["asset_id"])
        for key, value in parameters["origins"].items()
    }
    return grid, classes, near, origins, goals


def paths(context, parameters: dict, weights: dict[str, float]) -> dict:
    """Route every origin-destination pair on S_base with the given weights."""
    grid, classes, near, origins, goals = context
    scenario = {**resolve(parameters["scenarios"], "S_base"), "penalties": weights}
    cost = cost_surface(grid, classes, near, scenario, parameters["classes"])
    lines = {}
    for origin, cell in origins.items():
        start, _ = free_start(cost, cell, CELL)
        for destination, result in least_cost_paths(cost, start, goals).items():
            line = None
            if result is not None:
                rows, cols = np.array(result[1]).T
                line = LineString(np.column_stack([grid.x[cols], grid.y[rows]]))
            lines[f"{origin}-{destination}"] = line
    return lines


def compare(lines: dict, reference: dict, buffers: dict) -> list[dict]:
    rows = []
    for pair, line in lines.items():
        row = {"pair": pair, "length_km": "", "length_change_pct": ""}
        row["share_within_1km_of_base"] = ""
        if line is not None:
            base_km = reference[pair].length / 1000
            share = shapely.intersection(line, buffers[pair]).length / line.length
            row["length_km"] = round(line.length / 1000, 2)
            row["length_change_pct"] = round(
                100 * (line.length / 1000 - base_km) / base_km, 2
            )
            row["share_within_1km_of_base"] = round(share, 3)
        rows.append(row)
    return rows


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def summarise(rows: list[dict], experiment: str) -> list[dict]:
    summary = []
    for pair in sorted({r["pair"] for r in rows}):
        group = [r for r in rows if r["pair"] == pair]
        found = [r for r in group if r["length_km"] != ""]
        share = np.array([r["share_within_1km_of_base"] for r in found])
        length = np.array([r["length_km"] for r in found])
        summary.append(
            {
                "experiment": experiment,
                "pair": pair,
                "runs": len(group),
                "unreachable": len(group) - len(found),
                "length_km_min": round(float(length.min()), 1),
                "length_km_median": round(float(np.median(length)), 1),
                "length_km_max": round(float(length.max()), 1),
                "share_min": round(float(share.min()), 3),
                "share_median": round(float(np.median(share)), 3),
                "runs_share_ge_090_pct": round(100 * float((share >= 0.9).mean()), 1),
            }
        )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=200, help="joint sample size")
    parser.add_argument("--check", action="store_true", help="only reproduce S_base")
    args = parser.parse_args()

    source = OUTPUT / "parameters.json"
    parameters = json.loads(source.read_text("utf-8"))
    base = dict(resolve(parameters["scenarios"], "S_base")["penalties"])
    context = setup(parameters)
    reference = paths(context, parameters, base)

    with (OUTPUT / "corridors.csv").open(encoding="utf-8") as stream:
        published = {
            f"{r['origin_id']}-{r['destination_id']}": float(r["length_km"])
            for r in csv.DictReader(stream)
            if r["scenario"] == "S_base"
        }
    for pair, line in reference.items():
        got = line.length / 1000
        print(f"{pair}: {got:.1f} km (published {published[pair]:.1f})", flush=True)
        if abs(got - published[pair]) > 0.1:
            raise SystemExit("S_base not reproduced; sensitivity not run")
    if args.check:
        return

    VMBE.mkdir(exist_ok=True)
    buffers = {k: line.buffer(1000, quad_segs=4) for k, line in reference.items()}

    single = []
    for index, name in enumerate(base, start=1):
        for factor in (LOW, HIGH):
            weights = {**base, name: base[name] * factor}
            for row in compare(
                paths(context, parameters, weights), reference, buffers
            ):
                single.append({"weight": name, "multiplier": factor, **row})
        write(VMBE / "sensitivity_oat.csv", single)
        print(f"OAT {index}/{len(base)} {name}", flush=True)

    rng = np.random.default_rng(SEED)
    joint = []
    for run in range(1, args.runs + 1):
        weights = joint_weights(base, rng)
        for row in compare(paths(context, parameters, weights), reference, buffers):
            joint.append({"run": run, **row})
        if run % 10 == 0 or run == args.runs:
            write(VMBE / "sensitivity_joint.csv", joint)
            print(f"joint {run}/{args.runs}", flush=True)

    write(
        VMBE / "sensitivity_summary.csv",
        summarise(single, "one_at_a_time") + summarise(joint, "joint"),
    )
    manifest = {
        "status": "EXPLORATORY_ROBUSTNESS_TEST",
        "note": "Multiplier range is a test hypothesis, not a validated distribution.",
        "scenario": "S_base",
        "cell_m": CELL,
        "weights_tested": list(base),
        "multiplier_range": [LOW, HIGH],
        "joint_sampling": "independent log-uniform, order kept within families",
        "ordered_families": [list(f) for f in FAMILIES],
        "seed": SEED,
        "joint_runs": args.runs,
        "parameters_sha256_lf": digest(source),
        "classes_grid_sha256": hashlib.sha256(
            (INTERIM / f"classes_{CELL}.npz").read_bytes()
        ).hexdigest(),
        "outputs_sha256_lf": {
            p.name: digest(p) for p in sorted(VMBE.glob("sensitivity_*.csv"))
        },
    }
    (VMBE / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
