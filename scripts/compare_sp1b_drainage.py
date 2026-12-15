"""IBGE versus ANA drainage, and crossing events per grid step (SP-1b).

The two sources are kept as separate variants; nothing is merged. Writes an
aggregated table to data/networks/pilot_sp/sp1b/ and the step events (also for
roads and railways) to data/processed/pilot_sp/sp1b/ (ignored by Git).
"""

from __future__ import annotations

import collections

import numpy as np
import shapely
from build_sp1a_grid import pages
from diagnose_sp1b import ROOT, TRACKED, state_outline, traces, write

from geoinfra.crossings import grid_events

LOCAL = ROOT / "data/processed/pilot_sp/sp1b"
SOURCES = {"ibge": "ibge_river", "ana": "ana_bho_50k"}
TOLERANCES_M = (100, 250, 500)
SAMPLE_M = 500
CHUNK = 16  # vertices per indexed sub-line


def load(layer: str) -> tuple[np.ndarray, list[dict]]:
    geometries, properties = [], []
    for part, props in pages(layer):
        lines, owner = shapely.get_parts(part, return_index=True)
        geometries.append(lines)
        properties += [props[i] for i in owner]
    return np.concatenate(geometries), properties


def segments(lines: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Start, end and line index of every straight segment."""
    xy, owner = shapely.get_coordinates(lines, return_index=True)
    same = owner[1:] == owner[:-1]
    return xy[:-1][same], xy[1:][same], owner[:-1][same]


def sublines(lines: np.ndarray) -> np.ndarray:
    """Short pieces of the lines, so that nearest-distance queries stay cheap."""
    xy, owner = shapely.get_coordinates(lines, return_index=True)
    starts = np.flatnonzero(np.r_[True, owner[1:] != owner[:-1]])
    pieces = []
    for first, last in zip(starts, np.r_[starts[1:], len(owner)], strict=True):
        for i in range(first, last - 1, CHUNK - 1):
            pieces.append(shapely.linestrings(xy[i : min(i + CHUNK, last)]))
    return np.array(pieces, dtype=object)


def samples(lines: np.ndarray, state) -> tuple[np.ndarray, np.ndarray]:
    """Points every SAMPLE_M along each line, inside the state, with line index."""
    length = shapely.length(lines)
    count = np.maximum(1, (length // SAMPLE_M).astype(int))
    owner = np.repeat(np.arange(len(lines)), count)
    step = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    along = (step + 0.5) / count[owner] * length[owner]
    points = shapely.line_interpolate_point(lines[owner], along)
    xy = shapely.get_coordinates(points)
    inside = shapely.contains_xy(state, xy[:, 0], xy[:, 1])
    return points[inside], owner[inside]


def nearest(points: np.ndarray, tree: shapely.STRtree) -> np.ndarray:
    out = np.empty(len(points))
    for start in range(0, len(points), 50_000):
        index, distance = tree.query_nearest(
            points[start : start + 50_000], return_distance=True, all_matches=False
        )
        out[start + index[0]] = distance
    return out


def main() -> None:
    import json

    LOCAL.mkdir(parents=True, exist_ok=True)
    state = state_outline()
    shapely.prepare(state)
    data = {name: load(layer) for name, layer in SOURCES.items()}
    rows: list[dict] = []

    def add(measure: str, source: str, value, group: str = "") -> None:
        rows.append(
            {"measure": measure, "source": source, "group": group, "value": value}
        )

    for name, (lines, props) in data.items():
        start, end, owner = segments(lines)
        middle = (start + end) / 2
        inside = shapely.contains_xy(state, middle[:, 0], middle[:, 1])
        km = np.hypot(*(end - start).T) / 1000 * inside
        per_line = np.bincount(owner, km, len(lines))
        add("features", name, len(lines))
        add("length_in_state_km", name, round(float(km.sum()), 0))
        if name == "ana":
            order = [p.get("NUSTRAHLER") or 0 for p in props]
            totals = collections.defaultdict(float)
            for o, value in zip(order, per_line, strict=True):
                totals[int(o)] += value
            for o in sorted(totals):
                add("length_km_by_strahler", name, round(totals[o], 0), str(o))
            declared = sum(p.get("NUCOMPTREC") or 0 for p in props)
            add("declared_reach_length_km_all_features", name, round(declared, 0))
            total = float(shapely.length(lines).sum()) / 1000
            add("geometry_length_all_features_km", name, round(total, 0))
            named = sum(bool(p.get("NORIOCOMP")) for p in props)
            add("features_with_river_name", name, named)
        else:
            regimes = collections.Counter(p.get("regime") for p in props)
            for regime, n in regimes.most_common():
                add("features_by_regime", name, n, str(regime))
            add(
                "features_with_width",
                name,
                sum(bool(p.get("larguramedia")) for p in props),
            )
            add("features_with_name", name, sum(bool(p.get("nome")) for p in props))

    meta = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    water = np.load(ROOT / "data/processed/pilot_sp/grid500/land.npz")["water_body"]

    def on_water(points: np.ndarray) -> np.ndarray:
        """Point falls in a 500 m cell with any IBGE water-body cover."""
        xy = shapely.get_coordinates(points)
        col = ((xy[:, 0] - meta["x0"]) // meta["cell"]).astype(int)
        row = ((meta["y0"] - xy[:, 1]) // meta["cell"]).astype(int)
        return (water[row, col] > 0) & (water[row, col] != 255)

    trees = {
        name: shapely.STRtree(sublines(lines)) for name, (lines, _) in data.items()
    }
    for name, other in (("ibge", "ana"), ("ana", "ibge")):
        lines, props = data[name]
        points, owner = samples(lines, state)
        distance = nearest(points, trees[other])
        for tolerance in TOLERANCES_M:
            share = 100 * float((distance <= tolerance).mean())
            add(f"percent_within_{tolerance}_m_of_{other}", name, round(share, 1))
        add(f"median_distance_to_{other}_m", name, round(float(np.median(distance)), 0))
        if name == "ana":
            order = np.array([p.get("NUSTRAHLER") or 0 for p in props])[owner]
            for o in sorted(set(order.tolist())):
                share = 100 * float((distance[order == o] <= 250).mean())
                add(
                    "percent_within_250_m_of_ibge_by_strahler",
                    name,
                    round(share, 1),
                    str(o),
                )
                add(
                    "percent_on_ibge_water_body_by_strahler",
                    name,
                    round(100 * float(on_water(points[order == o]).mean()), 1),
                    str(o),
                )

    lines_in_state = traces(state)
    for name, (lines, _) in data.items():
        tree = shapely.STRtree(lines)
        for trace, line in lines_in_state.items():
            found: set = set()
            for part in shapely.get_parts(line):
                hits = tree.query(part, predicate="intersects")
                xy = shapely.get_coordinates(shapely.intersection(lines[hits], part))
                found.update(map(tuple, np.round(xy).astype(int).tolist()))
            add("crossings_on_published_trace", name, len(found), trace)

    grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    domain = np.load(ROOT / "data/processed/pilot_sp/grid500/domain.npz")["domain"] == 1
    x = grid["x0"] + (np.arange(grid["cols"]) + 0.5) * grid["cell"]
    y = grid["y0"] - (np.arange(grid["rows"]) + 0.5) * grid["cell"]
    events = {}
    layers = {name: lines for name, (lines, _) in data.items()}
    layers |= {"road": load("ibge_road")[0], "rail": load("ibge_rail")[0]}
    for name, lines in layers.items():
        pairs, _ = grid_events(x, y, domain, [lines])
        events[name] = pairs
        add("grid_steps_with_a_crossing", name, len(pairs))
    both = {
        name: set((events[name][:, 0] * domain.size + events[name][:, 1]).tolist())
        for name in SOURCES
    }
    add("grid_steps_with_a_crossing", "both", len(both["ibge"] & both["ana"]))
    np.savez_compressed(LOCAL / "events.npz", **events)
    write("drainage_comparison.csv", rows)
    for row in rows:
        print(row["measure"], row["source"], row["group"], row["value"])


if __name__ == "__main__":
    main()
