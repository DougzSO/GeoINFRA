"""Run one scenario as an immutable execution (P1), verify it or compare it with 8E.

    python scripts/geoinfra_run.py run --scenario S_ref
    python scripts/geoinfra_run.py run --scenario S_perm --diagnostic
    python scripts/geoinfra_run.py verify data/runs/local/<run_id>
    python scripts/geoinfra_run.py compare data/runs/local/<run_id>

Executions go to ``data/runs/local/`` (not in Git). Grids must exist: for a
configuration with another preparation, run ``vmbe_v8e.py prepare`` first.
Routing only; the engine is the one in ``vmbe_v8e.py``.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

import numpy as np
import shapely
import vmbe_v8e as run
from build_hypothetical_corridors import INTERIM, IPR, ROOT
from pyproj import Transformer

from geoinfra.execution import STORE, execute, verify
from geoinfra.paths import data_path
from geoinfra.pilots import LEGACY_PILOT_ID

RAW = data_path("data/raw")
CODE_FILES = [
    *(
        ROOT / "src" / "geoinfra" / f"{name}.py"
        for name in (
            "parameters",
            "execution",
            "least_cost",
            "crossings",
            "stability",
            "arcgis_snapshot",
        )
    ),
    *(
        ROOT / "scripts" / f"{name}.py"
        for name in (
            "geoinfra_run",
            "vmbe_v8e",
            "vmbe_sensitivity",
            "build_hypothetical_corridors",
        )
    ),
]
IPR_LAYERS = ("layer_0021", "layer_0520", "layer_0520_geometry")


def grid_files(settings, interim: Path = INTERIM) -> list[Path]:
    return [
        interim / f"{stem}_{cell}{settings.cache_suffix()}.npz"
        for cell in settings.cells
        for stem in ("classes", "classes_v8e", "events")
    ]


def upstream_files() -> dict[str, str]:
    """Raw layers behind the grids, with the hashes recorded at retrieval."""
    with (run.OUTPUT / "layers_inventory.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return {
        f"data/raw/{r['file']}": r["sha256"]
        for r in rows
        if r.get("file") and r.get("sha256") and (RAW / r["file"]).suffix
    }


def recorded_hashes() -> dict[str, str]:
    manifest = json.loads((run.METRICS / "manifest.json").read_text("utf-8"))
    grids = {
        f"data/interim/pilot_es/{name}": value
        for name, value in manifest["class_grids_sha256"].items()
    }
    return grids | upstream_files()


def sources(settings) -> list[Path]:
    """What a run reads, plus the raw layers present on this machine."""
    direct = [*grid_files(settings), ROOT / "data/networks/pilot_es/assets.csv"]
    for name in IPR_LAYERS:
        folder = IPR / name
        direct += sorted(p for p in folder.rglob("*") if p.is_file()) or [folder]
    return direct + [data_path(p) for p in upstream_files() if data_path(p).is_file()]


def environment() -> dict[str, str]:
    found = {p: version(p) for p in ("numpy", "shapely", "pyproj", "geopandas")}
    return {"python": sys.version.split()[0], **found}


def engine(
    configuration: Path, results: Path, scenario: str, cells: Sequence[int]
) -> dict:
    """Route the six pairs; geometry as published (EPSG:4674, 60 m simplification)."""
    routes, rows, artifacts_crs = [], [], "EPSG:4674"
    for cell in cells:
        context = run.Context(cell, configuration)
        back = Transformer.from_crs(
            context.parameters["crs_grid"], artifacts_crs, always_xy=True
        )
        features = []
        found = context.route(context.scenario(scenario))
        for pair, entry in found.items():
            line = entry["line"]
            row = {"cell_m": cell, "scenario": scenario, "pair": pair}
            row |= {"reachable": line is not None, "moved_km": entry["moved_km"]}
            if line is not None:
                row |= {
                    "length_km": round(line.length / 1000, 2),
                    "index_km": entry["index_km"],
                    "field": entry["field"],
                    **context.crossing_counts(entry["cells"]),
                }
                xy = shapely.get_coordinates(line.simplify(60))
                lon, lat = back.transform(xy[:, 0], xy[:, 1])
                features.append(
                    {
                        "type": "Feature",
                        "properties": {
                            "corridor_id": f"HYP-ES-{pair}-{scenario}",
                            "status": "HYPOTHETICAL",
                            "cell_m": cell,
                        },
                        "geometry": {
                            "type": "LineString",
                            "coordinates": np.column_stack([lon, lat])
                            .round(5)
                            .tolist(),
                        },
                    }
                )
            rows.append(row)
        name = f"routes_{cell}.geojson"
        (results / name).write_text(
            json.dumps({"type": "FeatureCollection", "features": features}) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        routes.append(
            {"cell_m": cell, "file": f"results/{name}", "count": len(features)}
        )
    run.write(results / "metrics.csv", rows)
    return {"routes": routes, "metrics": rows}


def compare(folder: Path) -> list[str]:
    """Differences between an execution and the recorded 8E results."""
    problems = verify(folder)
    record = json.loads((folder / "run.json").read_text("utf-8"))
    scenario = record["scenario_id"]
    if record["status"] != "completed":
        return [*problems, f"execution is {record['status']}"]
    with (run.METRICS / "scenarios.csv").open(encoding="utf-8", newline="") as stream:
        saved = {
            (r["cell_m"], r["pair"]): r
            for r in csv.DictReader(stream)
            if r["scenario"] == scenario
        }
    compared = 0
    for row in record["outputs"]["metrics"]:
        expected = saved[str(row["cell_m"]), row["pair"]]
        compared += 1
        for key in ("length_km", "reachable", *run.CROSSINGS):
            if str(row.get(key, "")) != expected.get(key, ""):
                problems.append(f"{row['cell_m']} {row['pair']}: {key} differs")
    published = json.loads((run.V8E / "corridors.geojson").read_text("utf-8"))
    lines = {
        f["properties"]["corridor_id"]: f["geometry"] for f in published["features"]
    }
    fine = folder / "results" / "routes_250.geojson"
    geometries = 0
    if fine.is_file():
        for feature in json.loads(fine.read_text("utf-8"))["features"]:
            name = feature["properties"]["corridor_id"]
            geometries += 1
            if feature["geometry"] != lines.get(name):
                problems.append(f"{name}: geometry differs")
    print(f"{scenario}: {compared} saved rows, {geometries} published geometries")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("run", help="execute one scenario")
    start.add_argument("--scenario", required=True)
    start.add_argument("--pilot", default=LEGACY_PILOT_ID)
    start.add_argument("--configuration", type=Path, default=run.CONFIGURATION)
    start.add_argument("--cell", type=int, action="append", help="default: all")
    start.add_argument("--store", type=Path, default=STORE)
    start.add_argument(
        "--diagnostic", action="store_true", help="required by diagnostic scenarios"
    )
    for name in ("verify", "compare"):
        commands.add_parser(name).add_argument("folder", type=Path)
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")

    if args.command == "run":
        try:
            folder, record = execute(
                scenario_id=args.scenario,
                configuration_path=args.configuration.resolve(),
                engine=engine,
                sources=sources,
                code_files=CODE_FILES,
                recorded=recorded_hashes(),
                cells=args.cell,
                store=args.store,
                diagnostic=args.diagnostic,
                environment=environment(),
                pilot_id=args.pilot,
            )
        except ValueError as refused:  # refused before any folder is created
            parser.error(str(refused))
        print(f"{record['status']}: {folder}")
        print(f"fingerprint {record['inputs_snapshot'].get('fingerprint')}")
        if record["errors"]:
            raise SystemExit(record["errors"][0])
        return
    check = verify if args.command == "verify" else compare
    problems = check(args.folder.resolve())
    if problems:
        raise SystemExit("\n".join(problems))
    print("intact" if args.command == "verify" else "identical to 8E")


if __name__ == "__main__":
    main()
