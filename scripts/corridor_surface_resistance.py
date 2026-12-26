"""Resistance-index surface of the hypothetical corridors (8E) for ``build_corridor_graph.py``.

Declared in ``data/pilots/<id>/pilot.yaml`` (``grid.surface.adapter``). It rebuilds, for
one preset, the step weights of the 8E reference scenario (``surface_scenario``): the
same classes, penalties, blocked groups and per-event watercourse charges that
``vmbe_v8e.Context.route`` uses, so every grid step of a stored route gets its physical
km, its km-equivalent public exposures and physical km; the resistance index is not reported per step.

The surface is cut to a window of the full grid that holds the onshore mainland
(``grid_manifest.json``); islands far from it are outside the portal graph.

Command line (local inputs are read; only the files named below are written)::

    python scripts/corridor_surface_resistance.py --pilot es --write-manifest
    python scripts/corridor_surface_resistance.py --pilot es --export-routes

* ``--write-manifest`` writes the tracked grid manifest declared in ``grid.manifest``.
* ``--export-routes`` re-routes every origin x destination x scenario with the 8E
  engine and writes ``route_cells.npz`` and ``catalogue.csv`` into the preset's
  ``routes.file`` folder (tracked, small). It checks each route length against
  ``corridors.csv`` of the preset (length_km).

Declared right of way: the gas lines of the 8A inventory. Where such a line crosses a
cell that the reference scenario blocks, the cell stays traversable at multiplier 1
(an existing line is not routed through again); the number of such cells is reported
by ``policy()``. Screening aid only: no route approval, feasibility, CAPEX or OPEX.
"""

# ruff: noqa: E501  (long literal messages in manifests)

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

import vmbe_v8e as run  # noqa: E402
from build_hypothetical_corridors import projector  # noqa: E402

from geoinfra.alternatives import NEIGHBOUR_LENGTH  # noqa: E402
from geoinfra.arcgis_snapshot import read_features  # noqa: E402
from geoinfra.exploratory import DIRECTIONS  # noqa: E402
from geoinfra.grid import GridSpec, line_cells  # noqa: E402
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
CELL_M = 250
PUBLIC_EXPOSURE = {"terra_indigena": "indigenous_ibge"}  # layers marked "liberada"
LEVELS = ("minor", "medium", "major")
NOT_USED = [
    "state units of IEMA and the GeoBases-ES layers (possible restriction, no substitute): not drawn as exposure",
    "conservation exclusion classes mix CNUC and IEMA: not published as an exposure",
]
_CONTEXT: dict = {}


def _context() -> run.Context:
    if "ctx" not in _CONTEXT:
        _CONTEXT["ctx"] = run.Context(CELL_M)
    return _CONTEXT["ctx"]


def read_window(manifest_path: Path) -> dict:
    grid = json.loads(manifest_path.read_text("utf-8"))["grid"]
    return grid


def mainland_columns(ctx: run.Context) -> int:
    """Columns (from the west edge) that hold the largest connected land mass."""
    from scipy import ndimage

    land = np.zeros(ctx.grid.rows * ctx.grid.cols, bool)
    land[ctx.grid._land] = True
    land = land.reshape(ctx.grid.shape)
    labels, count = ndimage.label(land, structure=np.ones((3, 3), int))
    sizes = ndimage.sum(land, labels, range(1, count + 1))
    main = labels == 1 + int(np.argmax(sizes))
    return int(np.flatnonzero(main.any(axis=0)).max()) + 1


def _reference_cells(pilot: dict, spec: dict, window: GridSpec, ctx) -> set[int]:
    """Cells of one declared pipeline (rows of a table, geometry from a snapshot)."""
    select = spec["select"]
    with (ROOT / spec["table"]).open(encoding="utf-8", newline="") as stream:
        rows = [
            r for r in csv.DictReader(stream) if r[select["column"]] == select["equals"]
        ]
    wanted = {int(r["asset_id"].rsplit("/", 1)[1]) for r in rows}
    project = projector(ctx.parameters["crs_grid"])
    lines = []
    for feature in read_features(data_path(spec["geometry"]["snapshot"])):
        if feature["attributes"]["FID"] in wanted:
            lines.extend(project(_line(path)) for path in feature["geometry"]["paths"])
    r, c, _ = line_cells(window, np.array(lines, dtype=object))
    return {int(a) * window.cols + int(b) for a, b in zip(r, c, strict=True)}


def _line(path):
    import shapely

    return shapely.LineString(path)


class Surface:
    def __init__(self, pilot: dict, preset: dict, root: Path) -> None:
        cfg = pilot["grid"]
        grid = read_window(root / cfg["manifest"])
        ctx = _context()
        scenario_id = preset["surface_scenario"]
        scenario = ctx.scenario(scenario_id)
        self.scenario_id = scenario_id
        self.cell_km = float(cfg["cell_m"]) / 1000
        full_cols = ctx.grid.cols
        rows, cols = int(grid["rows"]), int(grid["cols"])
        self.cols = cols
        self.model = SimpleNamespace(shape=(rows, cols))
        window = GridSpec(grid["crs"], grid["cell"], grid["x0"], grid["y0"], cols, rows)

        definitions = ctx.parameters["classes"]
        unblock = set(scenario.get("unblock", ()))
        blocked = [
            k
            for k, v in definitions.items()
            if v["group"] in scenario["block"] and k not in unblock
        ]
        penalties = scenario["penalties"]
        cost = np.ones(ctx.grid.shape)
        for name, penalty in penalties.items():
            if name not in blocked and name not in run.CROSSINGS:
                cost += penalty * ctx.classes[name]
        factor = np.ones(ctx.grid.shape)
        for name, mask in ctx.near.items():
            factor[mask] = np.minimum(factor[mask], scenario.get(name, 1.0))
        cost *= factor
        for name in blocked:
            cost[ctx.classes[name]] = np.inf
        land = np.zeros(ctx.grid.rows * ctx.grid.cols, bool)
        land[ctx.grid._land] = True
        land = land.reshape(ctx.grid.shape)
        cost[~land] = np.inf
        cost, factor, land = cost[:, :cols], factor[:, :cols], land[:, :cols]

        # declared right of way: existing line cells stay traversable (see module doc)
        self._reference: dict[str, set[int]] = {}
        self.overridden: dict[str, int] = {}
        self.offshore: dict[str, int] = {}
        for pipeline in (pilot["reference_infrastructure"] or {}).get(
            "pipelines"
        ) or []:
            if not pipeline.get("geometry"):
                continue
            cells = _reference_cells(pilot, pipeline, window, ctx)
            flat_land = land.ravel()
            on_land = {c for c in cells if flat_land[c]}
            self.offshore[pipeline["id"]] = len(cells) - len(on_land)
            flat_cost = cost.ravel()
            fixed = [c for c in on_land if not np.isfinite(flat_cost[c])]
            flat_cost[fixed] = 1.0
            self.overridden[pipeline["id"]] = len(fixed)
            self._reference[pipeline["id"]] = on_land
        self.cost = cost

        size = ctx.grid.rows * ctx.grid.cols
        unit = ctx.parameters["crossing_reference_length_m"] / CELL_M
        level_weight = [penalties.get(name, 0) * unit for name in run.CROSSINGS]
        flat_factor = factor.ravel()
        self.weights = self._weights(rows, cols)
        offsets = [dr * cols + dc for dr, dc in DIRECTIONS]
        self.offsets = offsets
        self.event_level: dict[int, int] = {}
        for key, level in ctx.events.items():
            a_full, b_full = divmod(key, size)
            ra, ca = divmod(a_full, full_cols)
            rb, cb = divmod(b_full, full_cols)
            if ca >= cols or cb >= cols:
                continue
            a, b = ra * cols + ca, rb * cols + cb
            lo, hi = min(a, b), max(a, b)
            self.event_level[lo * rows * cols + hi] = level
            if not level_weight[level] or (hi - lo) not in offsets:
                continue
            charge = level_weight[level] * (flat_factor[lo] + flat_factor[hi]) / 2
            self.weights[offsets.index(hi - lo)][lo] += charge * self.cell_km
        self._size = rows * cols
        indigenous = ctx.classes["terra_indigena"][:, :cols].astype(float).ravel()
        self.layers = {PUBLIC_EXPOSURE["terra_indigena"]: indigenous}
        self._window = window

    def _weights(self, rows: int, cols: int) -> list[np.ndarray]:
        out = []
        cost = self.cost
        for (dr, dc), length in zip(DIRECTIONS, NEIGHBOUR_LENGTH, strict=True):
            weight = np.full(cost.shape, np.inf)
            a = (slice(0, rows - dr), slice(max(0, -dc), cols - max(0, dc)))
            b = (slice(dr, rows), slice(max(0, dc), cols - max(0, -dc)))
            weight[a] = length * self.cell_km * (cost[a] + cost[b]) / 2
            out.append(weight.ravel())
        return out

    def route_steps(self, cells: np.ndarray):
        p = np.asarray(cells, np.int64)
        a = np.minimum(p[:-1], p[1:])
        b = np.maximum(p[:-1], p[1:])
        direction = np.full(a.shape, -1, np.int64)
        for index, offset in enumerate(self.offsets):
            direction[(b - a) == offset] = index
        if (direction < 0).any():
            raise ValueError("route has cells that are not 8-neighbours")
        km = np.array(NEIGHBOUR_LENGTH)[direction] * self.cell_km
        attrs: dict[str, np.ndarray] = {}
        for name, layer in self.layers.items():
            attrs[f"exposed_km_{name}"] = km * (layer[a] + layer[b]) / 2
        levels = np.array(
            [
                self.event_level.get(int(x) * self._size + int(y), -1)
                for x, y in zip(a, b, strict=True)
            ]
        )
        for number, name in enumerate(LEVELS):
            attrs[f"crossings_watercourse_{name}"] = (levels == number).astype(float)
        # No km-equivalent: the 11 scenarios have 11 different surfaces, and a step shared
        # by routes of two scenarios has no single resistance. Lengths and exposures only.
        return km, None, attrs

    def reference_vertices(self) -> dict[str, set[int]]:
        return self._reference

    def policy(self) -> dict:
        return {
            "adapter": "scripts/corridor_surface_resistance.py",
            "surface_scenario": self.scenario_id,
            "exposure_layers": sorted(self.layers),
            "not_used": NOT_USED,
            "reference_cells_made_traversable": self.overridden,
            "reference_cells_off_land": self.offshore,
            "exposure_basis": "step length x mean cover of both cells (cover share 0..1)",
            "cost_unit": "km-equivalent of a resistance index; not a monetary or physical length",
        }


def open_surface(pilot: dict, preset: dict, root: Path) -> Surface:
    return Surface(pilot, preset, root)


# --------------------------------------------------------------------------- #
# Command line
# --------------------------------------------------------------------------- #
def write_manifest(pilot: dict) -> Path:
    ctx = _context()
    cols = mainland_columns(ctx)
    cols = min(cols + 2, ctx.grid.cols)
    manifest = {
        "schema": "grid-manifest/1",
        "note": (
            "Window of the 8E resistance grid (bounds of the IPR layer 21 ES polygon in "
            "EPSG:31984, origin at the upper-left bound, not snapped) that holds the onshore "
            "mainland: the east edge is cut after the largest land mass plus two cells. "
            "Cells have the same indices as data/interim/pilot_es/classes_250.npz in the "
            "kept columns; islands east of the window are outside the portal graph."
        ),
        "grid": {
            "crs": pilot["grid"]["crs"],
            "cell": float(pilot["grid"]["cell_m"]),
            "x0": ctx.grid.x0,
            "y0": ctx.grid.y0,
            "cols": cols,
            "rows": ctx.grid.rows,
        },
        "full_grid": {"cols": ctx.grid.cols, "rows": ctx.grid.rows},
    }
    path = ROOT / pilot["grid"]["manifest"]
    path.write_text(json.dumps(manifest, indent=2) + "\n", "utf-8")
    return path


def export_routes(pilot: dict, preset: dict) -> dict:
    ctx = _context()
    manifest = read_window(ROOT / pilot["grid"]["manifest"])
    cols = int(manifest["cols"])
    spec = preset["routes"]
    folder = ROOT / preset["outputs_path"]
    reference = {}
    with (ROOT / preset["outputs_path"] / "corridors.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        for row in csv.DictReader(stream):
            reference[(row["origin_id"], row["destination_id"], row["scenario"])] = (
                float(row["length_km"] or "nan")
            )
    arrays: dict[str, np.ndarray] = {}
    catalogue = []
    worst = 0.0
    for scenario_id in sorted(ctx.parameters["scenarios"]):
        found = ctx.route(ctx.scenario(scenario_id))
        for pair, entry in sorted(found.items()):
            origin, destination = pair.split("-", 1)
            if entry.get("line") is None:
                continue
            full = np.asarray(entry["cells"], np.int64)
            r, c = np.divmod(full, ctx.grid.cols)
            if (c >= cols).any():
                raise SystemExit(f"{pair}/{scenario_id}: route leaves the grid window")
            cells = r * cols + c
            key = f"{origin}__{destination}__{scenario_id}"
            arrays[key] = cells.astype(np.int64)
            expected = reference.get((origin, destination, scenario_id))
            delta = (
                abs(round(entry["line"].length / 1000, 1) - expected)
                if expected == expected
                else None
            )
            worst = max(worst, delta or 0.0)
            catalogue.append(
                {
                    "route_id": f"{origin}|{destination}|{scenario_id}",
                    "origin_id": origin,
                    "destination_id": destination,
                    "scenario": scenario_id,
                    "cells": len(cells),
                    "cost_km_eq": entry["index_km"],
                    "corridors_csv_length_km": expected,
                    "origin_offset_km": entry["moved_km"],
                }
            )
    (folder / spec["file"]).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / spec["file"], **arrays)
    with (folder / spec["catalogue"]).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(catalogue[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(catalogue)
    digest = hashlib.sha256((folder / spec["catalogue"]).read_bytes()).hexdigest()
    return {
        "routes": len(arrays),
        "max_abs_length_difference_km": worst,
        "catalogue_sha256": digest,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", required=True)
    parser.add_argument("--preset", default=None)
    parser.add_argument("--write-manifest", action="store_true")
    parser.add_argument("--export-routes", action="store_true")
    args = parser.parse_args()
    pilot = yaml.safe_load(
        (ROOT / f"data/pilots/{args.pilot}/pilot.yaml").read_text("utf-8")
    )
    if args.write_manifest:
        print(write_manifest(pilot))
    if args.export_routes:
        preset = next(
            p
            for p in pilot["spatial_presets"]
            if p["name"] == (args.preset or pilot["spatial_presets"][0]["name"])
        )
        print(json.dumps(export_routes(pilot, preset)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
