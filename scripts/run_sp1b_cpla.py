"""Shared network under three drainage variants: IBGE, ANA and CPLA (SP-1b).

Same sources, destination, grid, levels (policy P) and method for the three;
only the drainage that charges a crossing changes. IBGE and ANA networks must
reproduce the recorded ones. ``path_weight`` 0.1 is kept as a compromise
variant, not as an adopted solution. Nothing here is a route.

Usage: python scripts/run_sp1b_cpla.py   (after prepare_sp1b_cpla.py)
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
from build_sp1a_grid import ROOT
from diagnose_sp1b import TABLES, write
from measure_sp1b_overlap import within
from run_sp1b_experiments import LOCAL, Model
from run_sp1b_network import EXCLUDED, NAMED, P, measure, one_at_a_time

from geoinfra.exploratory import event_masks
from geoinfra.network_design import rooted, shared_tree
from geoinfra.paths import logical_name

DRAINAGE = ("ibge", "ana", "cpla")
PATH_WEIGHTS = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0)
METHODS = {"union": None, "shared": 0.0, "balanced_0.1": 0.1}


def solve(model: Model, p: dict, drainage: str, path_weight: float | None) -> tuple:
    """Paths to REPLAN and step weights; ``None`` is the union of own paths."""
    weights = model.weights(p, drainage, "D")
    if path_weight is None:
        return model.solve(p, drainage, "D"), weights
    edges, _ = shared_tree(
        weights,
        model.shape,
        model.replan,
        [c for _, c, _ in model.plants],
        path_weight=path_weight,
    )
    parent = rooted(edges, model.replan)
    paths = {}
    for unit, cell, _ in model.plants:
        if cell in parent:
            path = [cell]
            while parent[path[-1]] >= 0:
                path.append(parent[path[-1]])
            paths[unit] = (0.0, path)
    return paths, weights


def p90(model: Model, paths: dict) -> float:
    each = [model.lengths(np.array([c[:-1], c[1:]]).T).sum() for _, c in paths.values()]
    return round(float(np.percentile(each, 90)), 1)


def main() -> None:
    started = time.time()
    model = Model()
    with np.load(LOCAL / "events_cpla.npz") as stored:
        model.events["cpla"] = event_masks(model.shape, stored["cpla"])
    with np.load(LOCAL / "shared_networks.npz") as stored:
        recorded = {k: stored[k] for k in stored.files}
    networks: dict = {}

    def run(group, scenario, p, drainage, method, value) -> tuple:
        paths, weights = solve(model, p, drainage, value)
        row, pairs = measure(model, paths, weights, drainage)
        head = {
            "group": group,
            "scenario": scenario,
            "drainage": drainage,
            "method": method,
            "p90_unit_path_km": p90(model, paths),
        }
        print(group, scenario, drainage, method, f"{time.time() - started:.0f} s")
        return head | row, pairs

    rows = []
    for drainage in DRAINAGE:
        for method, value in METHODS.items():
            row, pairs = run("reference", "P", P, drainage, method, value)
            rows.append(row)
            networks[f"{method}_{drainage}"] = pairs
            old = recorded.get(f"{method}_{drainage}_P")
            if old is not None and not np.array_equal(pairs, old):
                raise SystemExit(f"{method} {drainage} differs from the recorded one")
    for method in ("union", "shared"):
        row, networks[f"{method}_cpla_W1"] = run(
            "scenario", "W1", NAMED["W1"], "cpla", method, METHODS[method]
        )
        rows.append(row)
    for label, p in one_at_a_time().items():
        rows.append(run("one_at_a_time", label, p, "cpla", "shared", 0.0)[0])

    tradeoff = []
    for value in PATH_WEIGHTS:
        paths, _ = solve(model, P, "cpla", value)
        row, _ = model.metrics(paths, "cpla")
        keep = (
            "network_km",
            "median_unit_path_km",
            "max_unit_path_km",
            "exposed_km_park_reserve_station",
            "units_touching_park_reserve_station",
            "exposed_km_native_forest",
        )
        tradeoff.append(
            {"drainage": "cpla", "path_weight": value}
            | {"p90_unit_path_km": p90(model, paths)}
            | {k: row[k] for k in keep}
        )

    # Hypothetical exclusion of candidate blocks, as in the IBGE and ANA runs.
    domain = model.domain
    blocked = np.zeros(domain.shape, bool)
    for name in EXCLUDED:
        blocked |= model.exposure[name] > 0
    for cell in [model.replan, *(c for _, c, _ in model.plants)]:
        blocked.flat[cell] = False
    model.domain = domain & ~blocked
    for method in ("union", "shared"):
        rows.append(run("exclusion_test", "P", P, "cpla", method, METHODS[method])[0])
    model.domain = domain

    def mask(pairs: np.ndarray) -> np.ndarray:
        flat = np.zeros(domain.size, bool)
        flat[pairs.ravel()] = True
        return flat.reshape(model.shape)

    overlap = []
    for method in METHODS:
        for a, b in (("ibge", "ana"), ("ibge", "cpla"), ("ana", "cpla")):
            one, two = mask(networks[f"{method}_{a}"]), mask(networks[f"{method}_{b}"])
            overlap.append(
                {"method": method, "first": a, "second": b}
                | {
                    f"share_within_{r * 0.5:g}_km": within(one, two, r)
                    for r in (0, 5, 10)
                }
            )
    write("drainage3_network.csv", rows)
    write("drainage3_tradeoff.csv", tradeoff)
    write("drainage3_overlap.csv", overlap)
    np.savez_compressed(LOCAL / "networks_three.npz", **networks)
    inputs = [
        LOCAL / "events.npz",
        LOCAL / "events_cpla.npz",
        ROOT / "src/geoinfra/network_design.py",
        ROOT / "scripts/run_sp1b_network.py",
        Path(__file__),
    ]
    manifest = {
        "uncommitted_code": True,
        "policy": P,
        "ibge_and_ana_reproduce_recorded_networks": True,
        "inputs_sha256": {
            logical_name(f): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in inputs
        },
        "wall_seconds": round(time.time() - started),
    }
    (TABLES / "drainage3_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", "utf-8"
    )


if __name__ == "__main__":
    main()
