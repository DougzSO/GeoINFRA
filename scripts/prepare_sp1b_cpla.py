"""CPLA state drainage beside IBGE and ANA: quality, overlap and crossing steps.

Nothing is merged. Lines are held as coordinate arrays and turned into
geometries one band of rows at a time, to bound memory. The IBGE crossing steps
are recomputed the same way and must equal the recorded ones. Writes an
aggregated table and the local CPLA step events (ignored by Git).

Usage: python scripts/prepare_sp1b_cpla.py --root <external data root>
"""

from __future__ import annotations

import argparse
import json
import os
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from build_sp1a_grid import ROOT, pages, project
from diagnose_sp1b import TRACKED, state_outline, traces, write
from shapely.geometry import shape

from geoinfra.crossings import grid_events

LOCAL = ROOT / "data/processed/pilot_sp/sp1b"
CPLA = "raw/sp/hydrology/datageo/datageo_rede-drenagem-cpla_sp_2013"
BAND = 60  # rows of 500 m cells
SAMPLE_M = 500
TOLERANCES_M = (100, 250, 500)
TILE = 100


def cpla_pages(root: Path) -> Iterator[np.ndarray]:
    for path in sorted((root / CPLA).glob("*.geojson")):
        features = json.loads(path.read_text("utf-8"))["features"]
        yield project(
            np.array(
                [shape(f["geometry"]) for f in features if f["geometry"]], dtype=object
            )
        )


class Lines:
    """Every segment of one source, as arrays."""

    def __init__(self, chunks) -> None:
        start, end, part, length = [], [], [], []
        features = parts = 0
        for geometries in chunks:
            features += len(geometries)
            pieces = shapely.get_parts(geometries)
            xy, owner = shapely.get_coordinates(pieces, return_index=True)
            same = owner[1:] == owner[:-1]
            start.append(xy[:-1][same])
            end.append(xy[1:][same])
            part.append(owner[:-1][same] + parts)
            length.append(shapely.length(pieces))
            parts += len(pieces)
        self.features, self.parts = features, parts
        self.a, self.b = np.concatenate(start), np.concatenate(end)
        self.part = np.concatenate(part)
        self.part_length = np.concatenate(length)
        self.seg_length = np.hypot(*(self.b - self.a).T)

    def inside(self, state) -> np.ndarray:
        middle = (self.a + self.b) / 2
        return np.concatenate(
            [
                shapely.contains_xy(state, *middle[i : i + 500_000].T)
                for i in range(0, len(middle), 500_000)
            ]
        )

    def window(self, low: float, high: float) -> np.ndarray:
        """Segments whose y range touches low..high, as geometries."""
        keep = (np.maximum(self.a[:, 1], self.b[:, 1]) >= low) & (
            np.minimum(self.a[:, 1], self.b[:, 1]) <= high
        )
        return shapely.linestrings(np.stack([self.a[keep], self.b[keep]], axis=1))

    def components(self) -> tuple[int, float]:
        """Groups of parts that share a vertex (to 1 m), and the largest length share.

        Lines that only cross, without a common vertex, are not joined.
        """
        xy = np.rint(np.concatenate([self.a, self.b])).astype(np.int64)
        key = xy[:, 0] * 10_000_019 + xy[:, 1]
        part = np.concatenate([self.part, self.part])
        order = np.argsort(key, kind="stable")
        key, part = key[order], part[order]
        link = (key[1:] == key[:-1]) & (part[1:] != part[:-1])
        root = np.arange(self.parts)
        a, b = part[:-1][link], part[1:][link]
        while True:  # label propagation to the smallest id, with pointer jumping
            low = np.minimum(root[a], root[b])
            before = root.copy()
            np.minimum.at(root, root[a], low)
            np.minimum.at(root, root[b], low)
            while True:
                jumped = root[root]
                if np.array_equal(jumped, root):
                    break
                root = jumped
            if np.array_equal(before, root):
                break
        total = np.bincount(root, self.part_length)
        return len(np.unique(root)), float(total.max() / total.sum())

    def samples(self, inside: np.ndarray) -> np.ndarray:
        """One point every SAMPLE_M of line inside the state."""
        a, b, length = self.a[inside], self.b[inside], self.seg_length[inside]
        total = np.cumsum(length)
        at = np.arange(SAMPLE_M / 2, total[-1], SAMPLE_M)
        i = np.searchsorted(total, at)
        share = (at - total[i] + length[i]) / length[i]
        return a[i] + (b[i] - a[i]) * share[:, None]


def events(lines: Lines, x, y, domain) -> np.ndarray:
    rows, cols = domain.shape
    cell = x[1] - x[0]
    out = []
    for top in range(0, rows, BAND):
        band_y = y[top : top + BAND + 1]
        segments = lines.window(band_y[-1] - cell, band_y[0] + cell)
        if not len(segments):
            continue
        pairs, _ = grid_events(x, band_y, domain[top : top + BAND + 1], [segments])
        pairs = pairs[pairs[:, 0] // cols < BAND]
        out.append(pairs + top * cols)
    return np.concatenate(out)


def within(points: np.ndarray, target: Lines, reach: float = 2000) -> np.ndarray:
    """Distance from each point to the target, capped at ``reach``."""
    out = np.full(len(points), reach)
    edges = np.arange(points[:, 1].min(), points[:, 1].max() + 30_000, 30_000)
    for low, high in zip(edges[:-1], edges[1:], strict=True):
        chosen = np.flatnonzero((points[:, 1] >= low) & (points[:, 1] < high))
        segments = target.window(low - reach, high + reach)
        if not len(chosen) or not len(segments):
            continue
        tree = shapely.STRtree(segments)
        for start in range(0, len(chosen), 50_000):
            batch = chosen[start : start + 50_000]
            index, distance = tree.query_nearest(
                shapely.points(points[batch]),
                max_distance=reach,
                return_distance=True,
                all_matches=False,
            )
            out[batch[index[0]]] = distance
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=os.environ.get("GEOINFRA_DATA_ROOT"))
    args = parser.parse_args()
    if not args.root:
        parser.error("set --root or GEOINFRA_DATA_ROOT")
    state = state_outline()
    shapely.prepare(state)
    meta = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    x = meta["x0"] + (np.arange(meta["cols"]) + 0.5) * meta["cell"]
    y = meta["y0"] - (np.arange(meta["rows"]) + 0.5) * meta["cell"]
    domain = np.load(ROOT / "data/processed/pilot_sp/grid500/domain.npz")["domain"] == 1
    area = state.area / 1e6
    rows: list[dict] = []

    def add(measure: str, source: str, value, group: str = "") -> None:
        rows.append(
            {"measure": measure, "source": source, "group": group, "value": value}
        )
        print(measure, source, group, value, flush=True)

    loaders = {
        "ibge": lambda: (g for g, _ in pages("ibge_river")),
        "ana": lambda: (g for g, _ in pages("ana_bho_50k")),
        "cpla": lambda: cpla_pages(Path(args.root)),
    }
    data, points, covered = {}, {}, {}
    tiles = [
        (slice(r, r + TILE), slice(c, c + TILE))
        for r in range(0, domain.shape[0], TILE)
        for c in range(0, domain.shape[1], TILE)
    ]
    tiles = [t for t in tiles if domain[t].sum() >= TILE * TILE / 2]
    with np.load(LOCAL / "events.npz") as stored:
        recorded = {name: stored[name] for name in ("ibge", "ana")}
    crossing: dict = dict(recorded)
    published = traces(state)

    for name, loader in loaders.items():
        lines = data[name] = Lines(loader())
        inside = lines.inside(state)
        km = float(lines.seg_length[inside].sum()) / 1000
        add("features", name, lines.features)
        add("line_parts", name, lines.parts)
        add("length_in_state_km", name, round(km))
        add("density_km_per_km2", name, round(km / area, 3))
        add("mean_part_length_km", name, round(lines.part_length.mean() / 1000, 3))
        add("parts_shorter_than_10_m", name, int((lines.part_length < 10).sum()))
        add("vertices_per_km", name, round(len(lines.a) / lines.seg_length.sum() * 1e3))
        unique = np.unique(
            np.column_stack(
                [
                    np.bincount(lines.part, lines.a[:, 0]),
                    np.bincount(lines.part, lines.a[:, 1]),
                    lines.part_length,
                ]
            ).round(1),
            axis=0,
        )
        add("repeated_parts", name, lines.parts - len(unique))
        count, share = lines.components()
        add("connected_groups", name, count)
        add("length_percent_in_largest_group", name, round(100 * share, 1))
        points[name] = lines.samples(inside)
        if name != "ana":
            found = events(lines, x, y, domain)
            if name == "ibge":
                same = set(map(tuple, found.tolist())) == set(
                    map(tuple, recorded["ibge"].tolist())
                )
                if not same:
                    raise SystemExit("banded IBGE crossings differ from recorded")
                add("banded_method_reproduces_recorded", name, "yes")
            else:
                crossing[name] = found
        add("grid_steps_with_a_crossing", name, len(crossing[name]))
        flat = np.zeros(domain.size, bool)
        flat[crossing[name].ravel()] = True
        covered[name] = flat.reshape(domain.shape) & domain
        share = [covered[name][t].sum() / domain[t].sum() * 100 for t in tiles]
        for label, q in (("p10", 10), ("median", 50), ("p90", 90)):
            add(
                "percent_of_cells_on_a_line_by_tile",
                name,
                round(float(np.percentile(share, q)), 1),
                label,
            )
        segments = lines.window(-np.inf, np.inf) if name != "cpla" else None
        for trace, line in published.items():
            found_points: set = set()
            for part in shapely.get_parts(line):
                if segments is None:
                    _, low, _, high = part.bounds
                    near = lines.window(low, high)
                else:
                    near = segments
                hits = shapely.STRtree(near).query(part, predicate="intersects")
                xy = shapely.get_coordinates(shapely.intersection(near[hits], part))
                found_points.update(map(tuple, np.rint(xy).astype(int).tolist()))
            add("crossings_on_published_trace", name, len(found_points), trace)

    for name in data:
        for other in data:
            if name == other:
                continue
            distance = within(points[name], data[other])
            for tolerance in TOLERANCES_M:
                share = 100 * float((distance <= tolerance).mean())
                add(
                    f"percent_of_length_within_{tolerance}_m_of_{other}",
                    name,
                    round(share, 1),
                )
            both = int((covered[name] & covered[other]).sum())
            add(
                f"percent_of_line_cells_shared_with_{other}",
                name,
                round(100 * both / int(covered[name].sum()), 1),
            )
    np.savez_compressed(LOCAL / "events_cpla.npz", cpla=crossing["cpla"])
    write("drainage3_comparison.csv", rows)


if __name__ == "__main__":
    main()
