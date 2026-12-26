"""First exploratory connection alternatives, plants to REPLAN (SP-1b).

HISTORICAL: this first round discounts distance beside OSBRA/GASBOL by a factor
``m`` that no evidence supports (retired on 2026-12-14, ADR-0016). Its outputs
are kept for traceability. ``Model`` without ``m`` is still used by the network
experiments.

A: trunk beside the OSBRA trace; B: beside GASBOL; C: the cheaper of A and B for
each unit, with no junction assumed; D: no imposed trunk. All values are
sensitivity levels, not approved weights. Blocked and unsourced criteria are not
in the cost: the exposure to them is reported instead. No alternative is
preferred and no path is a legally or technically viable route.

Usage: python scripts/run_sp1b_experiments.py [--draws 200]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np
from build_sp1a_grid import ROOT, forward
from diagnose_sp1b import TABLES, TRACKED, load, write
from map_sp1a import draw

from geoinfra.exploratory import (
    DIRECTIONS,
    event_masks,
    path_to,
    shortest_tree,
    step_weights,
)
from geoinfra.paths import logical_name

LOCAL = ROOT / "data/processed/pilot_sp/sp1b"
NETWORK = ROOT / "data/networks/pilot_sp"
SEED = 20261214
CELL_KM = 0.5

W_LEVELS = (0.0, 0.5, 1.0, 2.0, 4.0)
K_LEVELS = (0.0, 0.25, 0.5, 1.0, 2.0)
M_LEVELS = (1.0, 0.9, 0.75, 0.5)
AREA = ("apa", "urban", "water", "slope")
LINES = ("river", "road", "rail")

BASE = {f"w_{n}": 1.0 for n in AREA} | {f"k_{n}": 0.5 for n in LINES}
BASE |= {"m": 1.0, "slope_form": "linear"}
ZERO = {k: (0.0 if k[0] in "wk" else v) for k, v in BASE.items()}
SCENARIOS = {
    "W0": ZERO,
    "W1": BASE,
    "W2": BASE | {"w_urban": 4.0, "w_apa": 4.0},
    "W3": BASE | {"w_slope": 4.0} | {f"k_{n}": 2.0 for n in LINES},
    "W4": BASE | {"m": 0.5},
}


def one_at_a_time() -> dict[str, dict]:
    out = {}
    for name in AREA:
        for value in (0.0, 4.0):
            out[f"w_{name}={value:g}"] = BASE | {f"w_{name}": value}
    for name in LINES:
        for value in (0.0, 2.0):
            out[f"k_{name}={value:g}"] = BASE | {f"k_{name}": value}
    out["slope_form=steps"] = BASE | {"slope_form": "steps"}
    out["m=0.75"] = BASE | {"m": 0.75}
    return out


def discount(weights: list, multiplier: np.ndarray, cell_km: float) -> list:
    """Historical co-location factor: changes the distance term of each step only."""
    rows, cols = multiplier.shape
    for (dr, dc), flat in zip(DIRECTIONS, weights, strict=True):
        a = (slice(0, rows - dr), slice(max(0, -dc), cols - max(0, dc)))
        b = (slice(dr, rows), slice(max(0, dc), cols - max(0, -dc)))
        length = cell_km * math.hypot(dr, dc)
        value = length * ((multiplier[a] + multiplier[b]) / 2 - 1)
        flat.reshape(multiplier.shape)[a] += value
    return weights


class Model:
    def __init__(self) -> None:
        arrays, checks = load()
        if not all(all(v for k, v in c.items() if k != "array") for c in checks):
            raise SystemExit("array checks failed")
        self.arrays = arrays
        self.domain = arrays["domain"] == 1
        self.shape = self.domain.shape
        self.grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))[
            "grid"
        ]

        def share(*names: str) -> np.ndarray:
            total = sum(
                np.where(self.domain, arrays[n], 0).astype(float) for n in names
            )
            return np.clip(total / 25, 0, 1)

        slope = np.nan_to_num(arrays["slope_mean_pct"].astype(float))
        self.factors = {
            "apa": share("uc_apa"),
            "urban": share("urban_dense", "urban_sparse", "urban_vacant_lots"),
            "water": share("water_body"),
            "linear": np.clip(slope / 45, 0, 1),
            "steps": np.select(
                [slope >= 45, slope >= 20, slope >= 8], [1, 2 / 3, 1 / 3]
            ),
        }
        forest = [
            n
            for n in arrays
            if n.startswith("veg_") and "forest" in n and n != "veg_savanna_forested"
        ]
        self.exposure = {
            "park_reserve_station": share("uc_park_reserve_station"),
            "rppn": share("uc_rppn"),
            "monument_refuge": share("uc_monument_wildlife_refuge"),
            "other_sustainable_uc": share("uc_sustainable_use_other"),
            "indigenous_any_source": np.maximum(share("ti_ibge"), share("ti_datageo")),
            "quilombola": share("quilombola"),
            "native_forest": share(*forest),
            "savanna": share(*[n for n in arrays if n.startswith("veg_savanna")]),
            "fluvial_vegetation": share("veg_pioneer_fluvial_influence"),
        }
        # Aggregated counts only: positions are never written per unit or path.
        self.aggregate_only = {
            "cave_record": np.where(self.domain, arrays["cave_count"], 0) > 0,
            "geo_palaeo_record": np.where(
                self.domain, arrays["geo_palaeo_site_count"], 0
            )
            > 0,
        }
        with np.load(LOCAL / "events.npz") as stored:
            self.events = {k: event_masks(self.shape, stored[k]) for k in stored.files}
        self.reference = {
            "A": (arrays["ref_osbra"] == 1) & self.domain,
            "B": (arrays["ref_gasbol"] == 1) & self.domain,
        }
        with (NETWORK / "plants.csv").open(encoding="utf-8", newline="") as handle:
            plants = [
                r for r in csv.DictReader(handle) if float(r["co2_total_kt"] or 0) > 0
            ]
        self.plants = []
        for p in plants:
            cell = self.cell(float(p["lon"]), float(p["lat"]))
            self.plants.append((p["plant_id"], cell, float(p["co2_total_kt"])))
        replan = json.loads((NETWORK / "replan.json").read_text("utf-8"))
        self.replan = self.cell(replan["lon"], replan["lat"])

    def cell(self, lon: float, lat: float) -> int:
        """Flat index of the nearest domain cell."""
        x, y = forward.transform(lon, lat)
        col = int((x - self.grid["x0"]) // self.grid["cell"])
        row = int((self.grid["y0"] - y) // self.grid["cell"])
        if not self.domain[row, col]:
            rows, cols = np.nonzero(self.domain)
            i = np.argmin((rows - row) ** 2 + (cols - col) ** 2)
            row, col = int(rows[i]), int(cols[i])
        return row * self.shape[1] + col

    def weights(self, p: dict, drainage: str, alternative: str) -> list[np.ndarray]:
        penalty = (
            p["w_apa"] * self.factors["apa"]
            + p["w_urban"] * self.factors["urban"]
            + p["w_water"] * self.factors["water"]
            + p["w_slope"] * self.factors[p["slope_form"]]
        )
        multiplier = np.ones(self.shape)
        if alternative in self.reference:
            multiplier[self.reference[alternative]] = p["m"]
        events = {
            "river": self.events[drainage],
            "road": self.events["road"],
            "rail": self.events["rail"],
        }
        charges = {n: p[f"k_{n}"] for n in LINES}
        weights = step_weights(self.domain, penalty, CELL_KM, events, charges)
        return discount(weights, multiplier, CELL_KM)

    def solve(self, p: dict, drainage: str, alternative: str) -> dict:
        """Path of every unit to REPLAN: cells ordered from unit to refinery."""
        weights = self.weights(p, drainage, alternative)
        goals = [cell for _, cell, _ in self.plants]
        if alternative == "D":
            best, previous = shortest_tree(
                weights, self.shape, {self.replan: 0.0}, goals=goals
            )
            return {
                i: (best[c], path_to(previous, c))
                for i, c, _ in self.plants
                if math.isfinite(best[c])
            }
        trunk = np.flatnonzero(self.reference[alternative].ravel())
        cols = self.shape[1]
        rr, rc = divmod(self.replan, cols)
        gap = np.hypot(trunk // cols - rr, trunk % cols - rc)
        start = int(trunk[np.argmin(gap)])
        link = float(gap.min()) * CELL_KM
        only_trunk = [w.copy() for w in weights]
        off = ~self.reference[alternative].ravel()
        for (dr, dc), w in zip(
            ((0, 1), (1, 0), (1, 1), (1, -1)), only_trunk, strict=True
        ):
            w[off] = np.inf
            w[np.flatnonzero(off) - (dr * cols + dc)] = np.inf
        along, back = shortest_tree(only_trunk, self.shape, {start: link})
        seeds = {int(t): along[t] for t in trunk if math.isfinite(along[t])}
        best, previous = shortest_tree(
            weights, self.shape, seeds, fixed=seeds, goals=goals
        )
        out = {}
        for i, c, _ in self.plants:
            if math.isfinite(best[c]):
                branch = path_to(previous, c)
                out[i] = (
                    best[c],
                    branch + path_to(back, branch[-1])[1:] + [self.replan],
                )
        return out

    def network(self, paths: dict) -> np.ndarray:
        """Unique steps (a, b) of all paths, shared steps counted once."""
        pairs = set()
        for _, cells in paths.values():
            for a, b in zip(cells, cells[1:], strict=False):
                if a != b:
                    pairs.add((a, b) if a < b else (b, a))
        return np.array(sorted(pairs), np.int64)

    def lengths(self, pairs: np.ndarray) -> np.ndarray:
        cols = self.shape[1]
        ar, ac = np.divmod(pairs[:, 0], cols)
        br, bc = np.divmod(pairs[:, 1], cols)
        return np.hypot(ar - br, ac - bc) * CELL_KM

    def metrics(self, paths: dict, drainage: str) -> tuple[dict, set]:
        pairs = self.network(paths)
        length = self.lengths(pairs)
        cells = set(pairs.ravel().tolist())
        difference = pairs[:, 1] - pairs[:, 0]
        cols = self.shape[1]
        row = {
            "units_connected": len(paths),
            "network_km": round(float(length.sum()), 1),
        }
        each = [
            float(self.lengths(np.array([c[:-1], c[1:]]).T).sum())
            for _, c in paths.values()
        ]
        row["median_unit_path_km"] = round(float(np.median(each)), 1)
        row["max_unit_path_km"] = round(float(max(each)), 1)
        for name, key in (("river", drainage), ("road", "road"), ("rail", "rail")):
            count = 0
            for (dr, dc), mask in zip(
                ((0, 1), (1, 0), (1, 1), (1, -1)), self.events[key], strict=True
            ):
                count += int(mask[pairs[difference == dr * cols + dc, 0]].sum())
            row[f"{name}_crossing_steps"] = count
        for alternative, name in (("A", "osbra"), ("B", "gasbol")):
            on = self.reference[alternative].ravel()
            beside = on[pairs[:, 0]] & on[pairs[:, 1]]
            row[f"km_beside_{name}"] = round(float(length[beside].sum()), 1)
        for name in ("apa", "urban", "water", "linear"):
            values = self.factors[name].ravel()
            total = float(
                (length * (values[pairs[:, 0]] + values[pairs[:, 1]]) / 2).sum()
            )
            label = "mean_slope_factor" if name == "linear" else f"{name}_km"
            row[label] = (
                round(total / length.sum(), 4) if name == "linear" else round(total, 1)
            )
        co2 = {i: t for i, _, t in self.plants}
        all_co2 = sum(co2[i] for i in paths)
        for name, layer in self.exposure.items():
            values = layer.ravel()
            row[f"exposed_km_{name}"] = round(
                float((length * (values[pairs[:, 0]] + values[pairs[:, 1]]) / 2).sum()),
                1,
            )
            hit = [i for i, (_, c) in paths.items() if values[c].any()]
            row[f"units_touching_{name}"] = len(hit)
            row[f"co2_share_touching_{name}"] = round(
                sum(co2[i] for i in hit) / all_co2, 3
            )
        for name, layer in self.aggregate_only.items():
            values = layer.ravel()
            row[f"units_touching_{name}"] = sum(
                bool(values[c].any()) for _, c in paths.values()
            )
        return row, cells


def jaccard(a: set, b: set) -> float:
    return round(len(a & b) / len(a | b), 4) if a | b else 1.0


def cheaper(a: dict, b: dict) -> dict:
    out = {}
    for unit in a.keys() | b.keys():
        options = [
            (p[unit][0], n, p[unit]) for n, p in (("A", a), ("B", b)) if unit in p
        ]
        cost, name, value = min(options, key=lambda o: o[0])
        out[unit] = value
    return out


def spearman(x: list, y: list) -> float:
    def ranks(v):
        v = np.asarray(v, float)
        order = v.argsort(kind="stable")
        out = np.empty(len(v))
        out[order] = np.arange(len(v))
        for value in np.unique(v):
            out[v == value] = out[v == value].mean()
        return out

    a, b = ranks(x), ranks(y)
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return round(float(np.corrcoef(a, b)[0, 1]), 3)


def draw_maps(model: Model, networks: dict, frequency: np.ndarray) -> None:
    import map_sp1a

    map_sp1a.MAPS = LOCAL / "maps"
    cols = model.shape[1]
    x, y = model.replan % cols, model.replan // cols
    marker = (x // 2, y // 2)
    for name, pairs in networks.items():
        mask = np.zeros(model.domain.size, bool)
        mask[pairs.ravel()] = True
        layers = [("exploratory paths", (30, 55, 130), mask.reshape(model.shape))]
        draw(name, f"{name}: not a route", model.domain, layers, marker)
    shades = ((200, 215, 240), (110, 140, 205), (30, 55, 130))
    layers = [
        (
            "used in up to 1/3 of draws",
            shades[0],
            (frequency > 0) & (frequency <= 1 / 3),
        ),
        ("1/3 to 2/3", shades[1], (frequency > 1 / 3) & (frequency <= 2 / 3)),
        ("more than 2/3", shades[2], frequency > 2 / 3),
    ]
    draw(
        "use_frequency_D",
        "Alternative D: cell use across draws",
        model.domain,
        layers,
        marker,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--draws", type=int, default=200)
    args = parser.parse_args()
    started = time.time()
    model = Model()
    rows, units, networks = [], [], {}
    reference_cells: dict = {}

    def record(group, scenario, drainage, alternative, paths):
        row, cells = model.metrics(paths, drainage)
        base = reference_cells.get((alternative, drainage))
        head = {
            "group": group,
            "scenario": scenario,
            "drainage": drainage,
            "alternative": alternative,
            "jaccard_vs_W1": jaccard(cells, base) if base else "",
        }
        rows.append(head | row)
        return cells

    for drainage in ("ibge", "ana"):
        for scenario in ("W1", "W0", "W2", "W3", "W4"):
            solved = {
                a: model.solve(SCENARIOS[scenario], drainage, a)
                for a in ("A", "B", "D")
            }
            solved["C"] = cheaper(solved["A"], solved["B"])
            for alternative, paths in solved.items():
                cells = record("scenario", scenario, drainage, alternative, paths)
                if scenario == "W1":
                    reference_cells[alternative, drainage] = cells
                    rows[-1]["jaccard_vs_W1"] = 1.0
                    networks[f"{alternative}_{drainage}_W1"] = model.network(paths)
                    for unit, (cost, path) in paths.items():
                        length = model.lengths(np.array([path[:-1], path[1:]]).T).sum()
                        item = {
                            "plant_id": unit,
                            "drainage": drainage,
                            "alternative": alternative,
                            "path_km": round(float(length), 1),
                            "cost_km_eq": round(float(cost), 1),
                        }
                        for name, layer in model.exposure.items():
                            item[f"touches_{name}"] = int(layer.ravel()[path].any())
                        units.append(item)
            print(
                f"{drainage} {scenario} done, {time.time() - started:.0f} s", flush=True
            )

    for label, parameters in one_at_a_time().items():
        solved = {a: model.solve(parameters, "ibge", a) for a in ("A", "B", "D")}
        solved["C"] = cheaper(solved["A"], solved["B"])
        for alternative, paths in solved.items():
            record("one_at_a_time", label, "ibge", alternative, paths)
        print(f"{label} done, {time.time() - started:.0f} s", flush=True)

    rng = np.random.default_rng(SEED)
    frequency = np.zeros(model.domain.size)
    samples = []
    for n in range(args.draws):
        p = {f"w_{a}": float(rng.choice(W_LEVELS)) for a in AREA}
        p |= {f"k_{line}": float(rng.choice(K_LEVELS)) for line in LINES}
        p |= {"m": float(rng.choice(M_LEVELS))}
        p |= {"slope_form": str(rng.choice(("linear", "steps")))}
        drainage = str(rng.choice(("ibge", "ana")))
        solved = {a: model.solve(p, drainage, a) for a in ("A", "B", "D")}
        for alternative in ("A", "B", "D"):
            row, cells = model.metrics(solved[alternative], drainage)
            sample = {"draw": n, "drainage": drainage, "alternative": alternative} | p
            sample["jaccard_vs_W1"] = jaccard(
                cells, reference_cells[alternative, drainage]
            )
            sample |= row
            samples.append(sample)
            if alternative == "D":
                frequency[list(cells)] += 1
        winners = [
            solved["A"][i][0] <= solved["B"][i][0]
            for i, _, _ in model.plants
            if i in solved["A"] and i in solved["B"]
        ]
        samples[-1]["units_cheaper_by_A_than_B"] = int(sum(winners))
        if n % 10 == 0:
            print(f"draw {n}, {time.time() - started:.0f} s", flush=True)

    write("experiment_scenarios.csv", rows)
    write("experiment_units_W1.csv", units)
    write("experiment_draws.csv", samples)
    summary = []
    measures = (
        "network_km",
        "jaccard_vs_W1",
        "km_beside_osbra",
        "km_beside_gasbol",
        "exposed_km_park_reserve_station",
        "exposed_km_indigenous_any_source",
        "exposed_km_quilombola",
        "exposed_km_native_forest",
        "river_crossing_steps",
    )
    parameters = [f"w_{a}" for a in AREA] + [f"k_{line}" for line in LINES] + ["m"]
    for alternative in ("A", "B", "D"):
        chosen = [s for s in samples if s["alternative"] == alternative]
        for measure in measures:
            values = np.array([s[measure] for s in chosen], float)
            row = {
                "alternative": alternative,
                "measure": measure,
                "p05": round(float(np.percentile(values, 5)), 3),
                "median": round(float(np.median(values)), 3),
                "p95": round(float(np.percentile(values, 95)), 3),
            }
            for name in parameters:
                row[f"spearman_{name}"] = spearman([s[name] for s in chosen], values)
            row["spearman_drainage_ana"] = spearman(
                [s["drainage"] == "ana" for s in chosen], values
            )
            summary.append(row)
    write("experiment_sensitivity.csv", summary)

    if args.draws:
        frequency /= args.draws
        used = frequency[frequency > 0]
        write(
            "experiment_stability.csv",
            [
                {
                    "alternative": "D",
                    "draws": args.draws,
                    "cells_ever_used": int(used.size),
                    "cells_used_in_90pct_or_more": int((used >= 0.9).sum()),
                    "cells_used_in_under_10pct": int((used < 0.1).sum()),
                }
            ],
        )
    draw_maps(model, networks, frequency.reshape(model.shape))
    np.savez_compressed(LOCAL / "networks_W1.npz", **networks)

    inputs = [
        TRACKED / "grid_manifest.json",
        LOCAL / "events.npz",
        NETWORK / "plants.csv",
        NETWORK / "replan.json",
        ROOT / "src/geoinfra/exploratory.py",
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
        "cell_km": CELL_KM,
        "levels": {"w": W_LEVELS, "k": K_LEVELS, "m": M_LEVELS},
        "scenarios": SCENARIOS,
        "units": len(model.plants),
        "inputs_sha256": {
            logical_name(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in inputs
        },
        "wall_seconds": round(time.time() - started),
    }
    (TABLES / "experiment_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", "utf-8"
    )
    print(f"done in {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
