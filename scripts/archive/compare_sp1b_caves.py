"""Cave records: DataGEO-SP layer against ICMBio CANIE (May 2026), SP-1b.

Counts only: no coordinate, name, identifier or per-cell position is written or
printed. No influence area is derived, and no model weight or state changes.

Usage: python scripts/archive/compare_sp1b_caves.py --root <external data root>
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build_sp1a_grid import RAW, project
from diagnose_sp1b import state_outline, write
from shapely.geometry import shape

CANIE = "restricted/sp/heritage/icmbio_canie-cavidades_sp_2026-05"
DISTANCES_M = (10, 100, 500)


def load(folder: Path, state) -> tuple[np.ndarray, list[dict]]:
    features = [
        f
        for path in sorted(folder.glob("*.geojson"))
        for f in json.loads(path.read_text("utf-8"))["features"]
        if f["geometry"]
    ]
    geometries = project(
        np.array([shape(f["geometry"]) for f in features], dtype=object)
    )
    points = shapely.centroid(geometries)
    keep = np.flatnonzero(shapely.intersects(state, points))
    return shapely.get_coordinates(points[keep]), [
        features[i]["properties"] for i in keep
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=os.environ.get("GEOINFRA_DATA_ROOT"))
    args = parser.parse_args()
    if not args.root:
        parser.error("set --root or GEOINFRA_DATA_ROOT")
    state = state_outline()
    sources = {
        "datageo": load(RAW / "datageo_cavidades", state),
        "canie": load(Path(args.root) / CANIE, state),
    }
    rows: list[dict] = []

    def add(measure: str, source: str, value, group: str = "") -> None:
        rows.append(
            {"measure": measure, "source": source, "group": group, "value": value}
        )
        print(measure, source, group, value)

    for name, (xy, properties) in sources.items():
        add("records_in_state", name, len(xy))
        add(
            "records_at_a_repeated_position", name, len(xy) - len(np.unique(xy, axis=0))
        )
        for distance in (10, 100):
            gap = np.hypot(*(xy[:, None, :] - xy[None, :, :]).transpose(2, 0, 1))
            np.fill_diagonal(gap, np.inf)
            add(
                "records_with_another_within",
                name,
                int((gap.min(1) <= distance).sum()),
                f"{distance} m",
            )
        add("attribute_names", name, " ".join(sorted(properties[0])))
        lonlat = [p.get("longitude") for p in properties]
        if any(v is not None for v in lonlat):
            decimals = collections.Counter(
                min(len(str(v).partition(".")[2]), 6) for v in lonlat
            )
            for n, count in sorted(decimals.items()):
                add("records_by_coordinate_decimals", name, count, str(n))
        for field in ("nvl_valida", "Situacao"):
            values = collections.Counter(
                str(p[field]) for p in properties if field in p
            )
            for value, count in values.most_common():
                add(f"records_by_{field}", name, count, value)
    for name, other in (("datageo", "canie"), ("canie", "datageo")):
        xy, target = sources[name][0], sources[other][0]
        nearest = np.hypot(
            *(xy[:, None, :] - target[None, :, :]).transpose(2, 0, 1)
        ).min(1)
        for distance in DISTANCES_M:
            add(
                f"records_matched_in_{other}",
                name,
                int((nearest <= distance).sum()),
                f"{distance} m",
            )
        add(
            f"records_only_here_beyond_500_m_of_{other}",
            name,
            int((nearest > 500).sum()),
        )
    write("cave_comparison.csv", rows)


if __name__ == "__main__":
    main()
