"""Activated length against source path length, under policy P (SP-1b).

One parameter, ``path_weight``, moves the shared network from the Steiner
heuristic (0) to the shortest-path tree (1). No flows or capacities are
assumed, so no value of the parameter is preferred.

Usage: python scripts/archive/run_sp1b_tradeoff.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build_sp1a_grid import ROOT
from diagnose_sp1b import TABLES, write
from run_sp1b_experiments import LOCAL, Model
from run_sp1b_network import DRAINAGE, P

from geoinfra.network_design import rooted, shared_tree

PATH_WEIGHTS = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0)


def main() -> None:
    model = Model()
    terminals = [c for _, c, _ in model.plants]
    with np.load(LOCAL / "shared_networks.npz") as stored:
        recorded = {d: stored[f"shared_{d}_P"] for d in DRAINAGE}
    rows = []
    for drainage in DRAINAGE:
        weights = model.weights(P, drainage, "D")
        for value in PATH_WEIGHTS:
            edges, missing = shared_tree(
                weights, model.shape, model.replan, terminals, path_weight=value
            )
            pairs = np.array(sorted(edges), np.int64)
            if value == 0 and not np.array_equal(pairs, recorded[drainage]):
                raise SystemExit("path_weight 0 differs from the recorded network")
            parent = rooted(edges, model.replan)
            paths = {}
            for unit, cell, _ in model.plants:
                if cell in parent:
                    path = [cell]
                    while parent[path[-1]] >= 0:
                        path.append(parent[path[-1]])
                    paths[unit] = (0.0, path)
            row, _ = model.metrics(paths, drainage)
            keep = (
                "network_km",
                "median_unit_path_km",
                "max_unit_path_km",
                "exposed_km_park_reserve_station",
                "units_touching_park_reserve_station",
                "exposed_km_indigenous_any_source",
                "exposed_km_quilombola",
                "exposed_km_native_forest",
            )
            rows.append(
                {
                    "drainage": drainage,
                    "path_weight": value,
                    "sources_disconnected": len(missing),
                }
                | {k: row[k] for k in keep}
            )
            print(*rows[-1].values(), flush=True)
    write("network_tradeoff.csv", rows)
    module = ROOT / "src/geoinfra/network_design.py"
    note = {
        "network_design_sha256": hashlib.sha256(module.read_bytes()).hexdigest(),
        "note": "path_weight added after the main run; at 0 the recorded P "
        "networks are reproduced cell for cell",
    }
    (TABLES / "network_tradeoff_manifest.json").write_text(
        json.dumps(note, indent=2) + "\n", "utf-8"
    )


if __name__ == "__main__":
    main()
