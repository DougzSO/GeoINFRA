"""Shared collection network to REPLAN against the union of independent paths.

No co-location factor: OSBRA and GASBOL are map references only. Two methods
(``union``, ``shared``), two drainage variants kept apart, sensitivity levels
that are not calibrated weights, and territorial exposure outside the cost. The
exclusion test is a hypothesis about candidate blocks, not an adopted block.
Nothing here is a route or a sized pipeline.

Usage: python scripts/run_sp1b_network.py [--draws 200]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import time
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from build_sp1a_grid import ROOT, pages
from diagnose_sp1b import TABLES, TRACKED, write
from measure_sp1b_overlap import within
from run_sp1b_experiments import (
    AREA,
    BASE,
    K_LEVELS,
    LINES,
    LOCAL,
    NETWORK,
    SCENARIOS,
    SEED,
    W_LEVELS,
    Model,
    spearman,
)

from geoinfra.network_design import (
    junctions_and_segments,
    network_cost,
    rooted,
    shared_tree,
    sources_served,
)
from geoinfra.paths import logical_name

DRAINAGE = ("ibge", "ana")
TRUNK_THRESHOLDS = (5, 10, 25)
# P: only factors classed as penalty (ADR-0016); APA is an alert, not priced.
P = BASE | {"w_apa": 0.0}
NAMED = {
    "P": P,
    "W1": BASE,
    "W0": SCENARIOS["W0"],
    "W2": SCENARIOS["W2"],
    "W3": SCENARIOS["W3"],
}
EXCLUDED = (
    "park_reserve_station",
    "monument_refuge",
    "rppn",
    "indigenous_any_source",
    "quilombola",
)
PHASES = (
    ("ibge_ti", "fase"),
    ("datageo_terras_indigenas", "Fase"),
    ("ibge_quilombola", "status"),
)


def one_at_a_time() -> dict[str, dict]:
    out = {"w_apa=1": P | {"w_apa": 1.0}, "w_apa=4": P | {"w_apa": 4.0}}
    for name in AREA[1:]:
        for value in (0.0, 4.0):
            out[f"w_{name}={value:g}"] = P | {f"w_{name}": value}
    for name in LINES:
        for value in (0.0, 2.0):
            out[f"k_{name}={value:g}"] = P | {f"k_{name}": value}
    out["slope_form=steps"] = P | {"slope_form": "steps"}
    return out


class Phases:
    """Cover share of network cells by legal stage, sampled like the grid (5x5)."""

    def __init__(self, model: Model) -> None:
        self.model = model
        self.groups = {}
        for layer, field in PHASES:
            by_phase: dict = {}
            for geometries, properties in pages(layer):
                for geometry, row in zip(geometries, properties, strict=True):
                    by_phase.setdefault(str(row[field]), []).append(geometry)
            for phase, items in by_phase.items():
                union = shapely.union_all(items)
                shapely.prepare(union)
                self.groups[layer, phase] = union
        self.cache: dict = {}

    def shares(self, cells: np.ndarray, key: tuple) -> np.ndarray:
        cache = self.cache.setdefault(key, {})
        new = np.array([c for c in cells.tolist() if c not in cache], np.int64)
        if new.size:
            grid, cols = self.model.grid, self.model.shape[1]
            row, col = np.divmod(new, cols)
            offsets = (np.arange(5) + 0.5) / 5
            x = (
                grid["x0"]
                + (col[:, None, None] + offsets[None, None, :]) * grid["cell"]
            )
            y = (
                grid["y0"]
                - (row[:, None, None] + offsets[None, :, None]) * grid["cell"]
            )
            x, y = np.broadcast_arrays(x, y)
            inside = shapely.contains_xy(self.groups[key], x, y)
            cache.update(zip(new.tolist(), inside.mean(axis=(1, 2)), strict=True))
        return np.array([cache[c] for c in cells.tolist()])

    def lengths(self, pairs: np.ndarray) -> dict:
        length = self.model.lengths(pairs)
        cells = np.unique(pairs)
        out = {}
        for key in self.groups:
            values = self.shares(cells, key)
            a = values[np.searchsorted(cells, pairs[:, 0])]
            b = values[np.searchsorted(cells, pairs[:, 1])]
            out[key] = round(float((length * (a + b) / 2).sum()), 1)
        return out


def solve(model: Model, p: dict, drainage: str, method: str):
    """Per-unit paths to REPLAN, the step weights and unreachable units."""
    weights = model.weights(p, drainage, "D")
    if method == "union":
        paths = model.solve(p, drainage, "D")
    else:
        cells = [c for _, c, _ in model.plants]
        edges, _ = shared_tree(weights, model.shape, model.replan, cells)
        parent = rooted(edges, model.replan)
        paths = {}
        for unit, cell, _ in model.plants:
            if cell in parent:
                path = [cell]
                while parent[path[-1]] >= 0:
                    path.append(parent[path[-1]])
                paths[unit] = (0.0, path)
    return paths, weights


def diagonal_crossings(pairs: np.ndarray, cols: int) -> int:
    """Pairs of diagonal steps crossing in one 2x2 block with no shared cell."""
    steps = set(map(tuple, pairs.tolist()))
    return sum(1 for a, b in steps if b - a == cols + 1 and (a + 1, a + cols) in steps)


def measure(model: Model, paths: dict, weights: list, drainage: str) -> tuple:
    row, _ = model.metrics(paths, drainage)
    pairs = model.network(paths)
    length = dict(zip(map(tuple, pairs.tolist()), model.lengths(pairs), strict=True))
    served: Counter = Counter()
    for _, cells in paths.values():
        for a, b in zip(cells, cells[1:], strict=False):
            served[(a, b) if a < b else (b, a)] += 1
    degree = Counter(c for pair in length for c in pair)
    extra = {
        "cost_km_eq": round(network_cost(weights, model.shape, list(length)), 1),
        "sources_connected": len(paths),
        "sources_disconnected": len(model.plants) - len(paths),
        "shared_km": round(sum(d for e, d in length.items() if served[e] >= 2), 1),
        "exclusive_km": round(sum(d for e, d in length.items() if served[e] == 1), 1),
    }
    for n in TRUNK_THRESHOLDS:
        extra[f"km_serving_{n}_or_more"] = round(
            sum(d for e, d in length.items() if served[e] >= n), 1
        )
    extra["junctions"] = sum(d >= 3 for d in degree.values())
    extra["diagonal_crossings_without_node"] = diagonal_crossings(pairs, model.shape[1])
    extra["segments_shared"] = extra["segments_exclusive"] = ""
    if len(pairs) == len(degree) - 1:  # a tree: segments are well defined
        parent = rooted(list(length), model.replan)
        units = Counter(c for i, c, _ in model.plants if i in paths)
        flows = sources_served(parent, units)
        _, segments = junctions_and_segments(parent, units)
        extra["segments_shared"] = sum(flows[a] >= 2 for a, _ in segments)
        extra["segments_exclusive"] = sum(flows[a] == 1 for a, _ in segments)
    for name in [k for k in model.events if k not in ("road", "rail")]:
        row.pop("river_crossing_steps", None)
        total = 0
        for (dr, dc), mask in zip(
            ((0, 1), (1, 0), (1, 1), (1, -1)), model.events[name], strict=True
        ):
            step = pairs[:, 1] - pairs[:, 0] == dr * model.shape[1] + dc
            total += int(mask[pairs[step, 0]].sum())
        extra[f"{name}_river_crossing_steps"] = total
    row.pop("units_connected")
    return extra | row, pairs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--draws", type=int, default=200)
    args = parser.parse_args()
    started = time.time()
    model = Model()
    phases = Phases(model)
    rows, stages, networks = [], [], {}

    def run(group, scenario, p, drainage, method):
        paths, weights = solve(model, p, drainage, method)
        row, pairs = measure(model, paths, weights, drainage)
        head = {
            "group": group,
            "scenario": scenario,
            "drainage": drainage,
            "method": method,
        }
        return head | row, pairs

    for drainage in DRAINAGE:
        for scenario, p in NAMED.items():
            for method in ("union", "shared"):
                row, pairs = run("scenario", scenario, p, drainage, method)
                rows.append(row)
                if scenario in ("P", "W1"):
                    networks[f"{method}_{drainage}_{scenario}"] = pairs
                    for (layer, phase), km in phases.lengths(pairs).items():
                        stages.append(
                            {
                                "scenario": scenario,
                                "drainage": drainage,
                                "method": method,
                                "layer": layer,
                                "stage": phase,
                                "network_km": km,
                            }
                        )
            print(f"{drainage} {scenario} {time.time() - started:.0f} s", flush=True)
    for drainage in DRAINAGE:
        for label, p in one_at_a_time().items():
            row, pairs = run("one_at_a_time", label, p, drainage, "shared")
            rows.append(row)
            if drainage == "ibge":
                networks[f"oat_{label}"] = pairs
        print(f"one at a time {drainage} {time.time() - started:.0f} s", flush=True)

    # Hypothetical exclusion of candidate blocks: does every source stay connected?
    domain = model.domain
    blocked = np.zeros(domain.shape, bool)
    for name in EXCLUDED:
        blocked |= model.exposure[name] > 0
    for cell in [model.replan, *(c for _, c, _ in model.plants)]:
        blocked.flat[cell] = False
    model.domain = domain & ~blocked
    for drainage in DRAINAGE:
        for scenario in ("P", "W1"):
            for method in ("union", "shared"):
                row, pairs = run(
                    "exclusion_test", scenario, NAMED[scenario], drainage, method
                )
                rows.append(row)
                if method == "shared" and scenario == "P":
                    networks[f"excluded_{drainage}"] = pairs
    model.domain = domain
    print(f"exclusion test {time.time() - started:.0f} s", flush=True)
    write("network_scenarios.csv", rows)
    write("network_exposure_stage.csv", stages)

    reference = networks["shared_ibge_P"]

    def mask(pairs: np.ndarray) -> np.ndarray:
        flat = np.zeros(domain.size, bool)
        flat[pairs.ravel()] = True
        return flat.reshape(model.shape)

    base = mask(reference)
    overlap = []
    others = {k[4:]: v for k, v in networks.items() if k.startswith("oat_")}
    others["drainage=ana"] = networks["shared_ana_P"]
    others["W1"] = networks["shared_ibge_W1"]
    others["union of paths (P)"] = networks["union_ibge_P"]
    others["exclusion test"] = networks["excluded_ibge"]
    for label, pairs in others.items():
        other = mask(pairs)
        overlap.append(
            {"variant": label, "reference": "shared P ibge"}
            | {
                f"share_within_{r * 0.5:g}_km": within(base, other, r)
                for r in (0, 5, 10)
            }
        )
    write("network_overlap.csv", overlap)
    np.savez_compressed(
        LOCAL / "shared_networks.npz",
        **{k: v for k, v in networks.items() if not k.startswith("oat_")},
    )

    rng = np.random.default_rng(SEED)
    samples, frequency = [], np.zeros(domain.size)
    for n in range(args.draws):
        p = {f"w_{a}": float(rng.choice(W_LEVELS)) for a in AREA}
        p |= {f"k_{line}": float(rng.choice(K_LEVELS)) for line in LINES}
        p |= {"m": 1.0, "slope_form": str(rng.choice(("linear", "steps")))}
        drainage = str(rng.choice(DRAINAGE))
        row, pairs = run("draw", str(n), p, drainage, "shared")
        frequency[np.unique(pairs)] += 1
        p.pop("m")
        samples.append(p | row)
        if n % 20 == 0:
            print(f"draw {n}, {time.time() - started:.0f} s", flush=True)
    if samples:
        write("network_draws.csv", samples)
        parameters = [f"w_{a}" for a in AREA] + [f"k_{line}" for line in LINES]
        measures = (
            "network_km",
            "shared_km",
            "median_unit_path_km",
            "exposed_km_park_reserve_station",
            "exposed_km_indigenous_any_source",
            "exposed_km_quilombola",
            "exposed_km_native_forest",
            "apa_km",
        )
        summary = []
        for name in measures:
            values = np.array([s[name] for s in samples], float)
            item = {
                "measure": name,
                "p05": round(float(np.percentile(values, 5)), 3),
                "median": round(float(np.median(values)), 3),
                "p95": round(float(np.percentile(values, 95)), 3),
            }
            for q in parameters:
                item[f"spearman_{q}"] = spearman([s[q] for s in samples], values)
            item["spearman_drainage_ana"] = spearman(
                [s["drainage"] == "ana" for s in samples], values
            )
            summary.append(item)
        write("network_sensitivity.csv", summary)
        share = frequency[frequency > 0] / len(samples)
        write(
            "network_stability.csv",
            [
                {
                    "draws": len(samples),
                    "cells_ever_used": int(share.size),
                    "cells_used_in_90pct_or_more": int((share >= 0.9).sum()),
                    "cells_used_in_under_10pct": int((share < 0.1).sum()),
                }
            ],
        )
        np.savez_compressed(
            LOCAL / "shared_frequency.npz",
            frequency=(frequency / len(samples)).astype(np.float32),
        )

    inputs = [
        TRACKED / "grid_manifest.json",
        LOCAL / "events.npz",
        NETWORK / "plants.csv",
        NETWORK / "replan.json",
        ROOT / "src/geoinfra/exploratory.py",
        ROOT / "src/geoinfra/network_design.py",
        ROOT / "scripts/run_sp1b_experiments.py",
        Path(__file__),
    ]
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    manifest = {
        "git_head": head.stdout.strip(),
        "uncommitted_code": True,
        "seed": SEED,
        "draws": args.draws,
        "colocation_factor": "none",
        "method": "Takahashi-Matsuyama heuristic, MST and pruning; not exact",
        "scenarios": NAMED,
        "units": len(model.plants),
        "excluded_in_test": EXCLUDED,
        "inputs_sha256": {
            logical_name(f): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in inputs
        },
        "wall_seconds": math.ceil(time.time() - started),
    }
    (TABLES / "network_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", "utf-8"
    )
    print(f"done in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
