"""Diagnostics of the SP-1b exploratory and warning-only criteria, one at a time.

No weights, no combined surface, no cost and no routing. Reads the local SP-1A
arrays and writes aggregated tables to data/networks/pilot_sp/sp1b/ and check
maps to data/processed/pilot_sp/sp1b/maps/ (ignored by Git).
"""

from __future__ import annotations

import csv
import json

import numpy as np
import shapely
from build_sp1a_grid import (
    OUT,
    ROOT,
    SITE,
    TRACKED,
    digest,
    forward,
    pages,
    project,
)
from map_sp1a import draw
from shapely.geometry import shape

TABLES = ROOT / "data/networks/pilot_sp/sp1b"
MAPS = ROOT / "data/processed/pilot_sp/sp1b/maps"
CELL_KM2 = 0.25

# criterion -> (array, kind). Point counts of sensitive or point layers are not mapped.
POLYGON = {
    "SP04": "uc_apa",
    "SP13": "urban_dense",
    "SP14": "urban_sparse",
    "SP15": "urban_vacant_lots",
    "SP16": "water_body",
    "SP21": "veg_pioneer_fluvial_influence",
    "SP22": ("veg_pioneer_fluviomarine", "veg_ecological_refuge"),
    "SP24": (
        "slide_risk_low",
        "slide_risk_medium",
        "slide_risk_high",
        "slide_risk_very_high",
    ),
}
PRESENCE = {
    "SP17": ("ibge_drainage",),
    "SP26": ("road", "rail"),
    "SP28": ("ref_osbra", "ref_gasbol"),
}
SLOPE_EDGES = (0, 3, 8, 20, 45, np.inf)  # descriptive intervals, not legal classes
BANDS_KM = (1, 5, 10, 25)  # descriptive distances, not buffers or rights-of-way


def load() -> tuple[dict, list[dict]]:
    """All arrays, with shape, range, NoData and digest checks."""
    manifest = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))
    arrays, checks = {}, []
    grid = manifest["grid"]
    for product in manifest["products"].values():
        with np.load(OUT / product["file"]) as stored:
            for name, expected in product["arrays"].items():
                arrays[name] = stored[name]
                ok = digest(arrays[name]) == expected
                checks.append({"array": name, "digest_ok": ok})
    domain = arrays["domain"] == 1
    for row in checks:
        values = arrays[row["array"]]
        row["shape_ok"] = values.shape == (grid["rows"], grid["cols"])
        inside = values[domain]
        if row["array"] == "domain":
            row["nodata_ok"], row["range_ok"] = True, True
            continue
        nodata = np.isnan(values) if values.dtype.kind == "f" else values == 255
        row["nodata_ok"] = bool(nodata[~domain].all() and not nodata[domain].any())
        sampled = ("uc_", "urban_", "water", "veg_", "slide_")
        top = 25 if row["array"].startswith(sampled) else None
        row["range_ok"] = bool(inside.min() >= 0 or values.dtype.kind == "f") and (
            top is None or bool(inside.max() <= top)
        )
    return arrays, checks


def names_of(spec) -> tuple[str, ...]:
    return (spec,) if isinstance(spec, str) else spec


def count_of(arrays, domain, spec) -> np.ndarray:
    total = np.zeros(domain.shape, np.int16)
    for name in names_of(spec):
        total[domain] += arrays[name][domain]
    return total


def coverage(arrays, domain) -> list[dict]:
    cells = int(domain.sum())
    rows = []
    for criterion, spec in POLYGON.items():
        count = count_of(arrays, domain, spec)[domain]
        touched = count[count > 0]
        area = float(touched.sum()) / 25 * CELL_KM2
        rows.append(
            {
                "criterion_id": criterion,
                "arrays": ";".join(names_of(spec)),
                "cells_touched": int(touched.size),
                "cells_half_or_more": int((count >= 13).sum()),
                "cells_full": int((count >= 25).sum()),
                "area_km2": round(area, 1),
                "percent_of_domain": round(100 * area / (cells * CELL_KM2), 3),
                "median_cover_in_touched": round(float(np.median(touched)) / 25, 2)
                if touched.size
                else "",
            }
        )
    for criterion, names in PRESENCE.items():
        for name in names:
            present = int((arrays[name][domain] == 1).sum())
            rows.append(
                {
                    "criterion_id": criterion,
                    "arrays": name,
                    "cells_touched": present,
                    "percent_of_domain": round(100 * present / cells, 3),
                }
            )
    rows.append(
        {
            "criterion_id": "SP11",
            "arrays": "geo_palaeo_site_count",
            "cells_touched": int((arrays["geo_palaeo_site_count"][domain] > 0).sum()),
        }
    )
    rows.append(
        {
            "criterion_id": "SP34",
            "arrays": "domain",
            "cells_touched": cells,
            "area_km2": round(cells * CELL_KM2, 1),
            "percent_of_domain": 100.0,
        }
    )
    return rows


def slope(arrays, domain) -> list[dict]:
    values = arrays["slope_mean_pct"][domain]
    rows = [
        {"statistic": f"percentile_{p}", "value_percent_slope": round(float(v), 2)}
        for p, v in zip(
            (10, 25, 50, 75, 90, 95, 99),
            np.percentile(values, (10, 25, 50, 75, 90, 95, 99)),
            strict=True,
        )
    ]
    for low, high in zip(SLOPE_EDGES, SLOPE_EDGES[1:], strict=False):
        share = float(((values >= low) & (values < high)).mean())
        label = f"share_cells_{low}_to_{'up' if high == np.inf else high}"
        rows.append({"statistic": label, "value_percent_slope": round(100 * share, 3)})
    return rows


def overlaps(arrays, domain) -> list[dict]:
    """Cells where both indicators occur. Co-occurrence, not shared area."""
    specs = {**POLYGON, "SP17": "ibge_drainage", "SP26": ("road", "rail")}
    masks = {k: count_of(arrays, domain, v)[domain] > 0 for k, v in specs.items()}
    steep = arrays["slope_mean_pct"][domain]
    masks["SP23_top_decile"] = steep >= np.percentile(steep, 90)
    keys = list(masks)
    rows = []
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            both = int((masks[a] & masks[b]).sum())
            union = int((masks[a] | masks[b]).sum())
            rows.append(
                {
                    "a": a,
                    "b": b,
                    "cells_both": both,
                    "jaccard": round(both / union, 4) if union else 0,
                    "share_of_a": round(both / int(masks[a].sum()), 4)
                    if masks[a].any()
                    else 0,
                }
            )
    return rows


def consistency(arrays, domain) -> list[dict]:
    """Source comparisons and overlaps between classes that should not overlap."""
    urban = ("urban_dense", "urban_sparse", "urban_vacant_lots")
    vegetation = tuple(n for n in arrays if n.startswith("veg_"))
    tests = {
        "urban classes overlapping (samples > 25)": count_of(arrays, domain, urban)
        > 25,
        "water and urban (samples > 25)": count_of(
            arrays, domain, urban + ("water_body",)
        )
        > 25,
        "vegetation classes overlapping (samples > 25)": count_of(
            arrays, domain, vegetation
        )
        > 25,
        "water and vegetation (samples > 25)": count_of(
            arrays, domain, vegetation + ("water_body",)
        )
        > 25,
    }
    rows = [{"check": k, "cells": int(v[domain].sum())} for k, v in tests.items()]
    for label, first, second in (
        ("drainage", "ibge_drainage", "ana_strahler_max"),
        ("indigenous land", "ti_ibge", "ti_datageo"),
    ):
        a, b = arrays[first][domain] > 0, arrays[second][domain] > 0
        if first == "ibge_drainage":
            b = b | (arrays["ana_order_missing"][domain] > 0)
        rows += [
            {"check": f"{label}: {first} and {second}", "cells": int((a & b).sum())},
            {"check": f"{label}: only {first}", "cells": int((a & ~b).sum())},
            {"check": f"{label}: only {second}", "cells": int((b & ~a).sum())},
        ]
    return rows


def state_outline():
    features = json.loads((SITE / "state.geojson").read_text("utf-8"))["features"]
    return project(shapely.union_all([shape(f["geometry"]) for f in features]))


def traces(state) -> dict:
    features = json.loads((SITE / "corridors.geojson").read_text("utf-8"))["features"]
    out = {}
    for name in ("OSBRA", "GASBOL"):
        lines = [
            shape(f["geometry"])
            for f in features
            if f["properties"]["corridor"] == name
            and f["properties"]["role"] == "trunk"
        ]
        merged = project(shapely.union_all(lines))
        out[name] = shapely.intersection(merged, state)
    return out


def reference(arrays, domain, lines) -> list[dict]:
    """Geometry of the published traces: length, mutual distance, crossings, bands.

    A crossing is a distinct intersection point, rounded to 1 m. The traces are
    cartographic, so counts describe the drawing, not a surveyed pipeline.
    """
    points = {
        (t, layer): set()
        for t in lines
        for layer in ("ibge_river", "ibge_road", "ibge_rail")
    }
    for layer in ("ibge_river", "ibge_road", "ibge_rail"):
        for geometries, _ in pages(layer):
            tree = shapely.STRtree(geometries)
            for name, line in lines.items():
                for part in shapely.get_parts(line):
                    hits = tree.query(part, predicate="intersects")
                    if hits.size:
                        found = shapely.intersection(geometries[hits], part)
                        xy = shapely.get_coordinates(found)
                        points[name, layer].update(
                            map(tuple, np.round(xy).astype(int).tolist())
                        )
    rows = []
    for name, line in lines.items():
        km = line.length / 1000
        rows.append(
            {"trace": name, "measure": "length_in_state_km", "value": round(km, 1)}
        )
        for layer in ("ibge_river", "ibge_road", "ibge_rail"):
            n = len(points[name, layer])
            rows.append({"trace": name, "measure": f"crossings_{layer}", "value": n})
            rows.append(
                {
                    "trace": name,
                    "measure": f"crossings_{layer}_per_100km",
                    "value": round(100 * n / km, 1),
                }
            )
    rows.append(
        {
            "trace": "OSBRA-GASBOL",
            "measure": "minimum_distance_km",
            "value": round(shapely.distance(lines["OSBRA"], lines["GASBOL"]) / 1000, 2),
        }
    )
    for name in lines:
        cells = arrays[f"ref_{name.lower()}"] == 1
        rows.append(
            {"trace": name, "measure": "cells", "value": int(cells[domain].sum())}
        )
    return rows


def bands(arrays, domain, lines) -> list[dict]:
    """Share of domain cell centres within descriptive distances of each trace."""
    grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    rows_, cols = np.nonzero(domain)
    x = grid["x0"] + (cols + 0.5) * grid["cell"]
    y = grid["y0"] - (rows_ + 0.5) * grid["cell"]
    out = []
    for name, line in lines.items():
        segments = []
        for part in shapely.get_parts(line):
            c = shapely.get_coordinates(part)
            segments += list(shapely.linestrings(np.stack([c[:-1], c[1:]], axis=1)))
        tree = shapely.STRtree(segments)
        nearest = np.empty(x.size)
        for start in range(0, x.size, 100_000):
            points = shapely.points(
                x[start : start + 100_000], y[start : start + 100_000]
            )
            index, distance = tree.query_nearest(
                points, return_distance=True, all_matches=False
            )
            nearest[start + index[0]] = distance
        for km in BANDS_KM:
            out.append(
                {
                    "trace": name,
                    "measure": f"percent_domain_within_{km}_km",
                    "value": round(100 * float((nearest <= km * 1000).mean()), 2),
                }
            )
    return out


def maps(arrays, domain) -> None:
    MAPS.mkdir(parents=True, exist_ok=True)
    marker = forward.transform(-47.135, -22.73)
    grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    pixel = (
        (marker[0] - grid["x0"]) / (2 * grid["cell"]),
        (grid["y0"] - marker[1]) / (2 * grid["cell"]),
    )
    shades = ((200, 215, 240), (110, 140, 205), (30, 55, 130))
    for criterion, spec in POLYGON.items():
        count = count_of(arrays, domain, spec)
        layers = [
            ("cover up to 1/3", shades[0], (count > 0) & (count <= 8)),
            ("cover 1/3 to 2/3", shades[1], (count > 8) & (count <= 16)),
            ("cover above 2/3", shades[2], count > 16),
        ]
        draw(f"{criterion}", f"{criterion} {names_of(spec)[0]}", domain, layers, pixel)
    for criterion, names in PRESENCE.items():
        layers = [
            (name, shades[2 - i], (arrays[name] == 1) & domain)
            for i, name in enumerate(names)
        ]
        draw(f"{criterion}", f"{criterion} presence", domain, layers, pixel)
    steep = arrays["slope_mean_pct"]
    layers = [
        (f"mean slope {low}-{high} %", colour, domain & (steep >= low) & (steep < high))
        for (low, high), colour in zip(
            ((8, 20), (20, 45), (45, 1000)), shades, strict=True
        )
    ]
    draw("SP23", "SP23 mean slope (descriptive intervals)", domain, layers, pixel)


def write(name: str, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (TABLES / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    import map_sp1a

    TABLES.mkdir(parents=True, exist_ok=True)
    arrays, checks = load()
    failed = [c for c in checks if not all(v for k, v in c.items() if k != "array")]
    if failed:
        raise SystemExit(f"array checks failed: {failed}")
    domain = arrays["domain"] == 1
    write("array_checks.csv", checks)
    write("coverage.csv", coverage(arrays, domain))
    write("slope_distribution.csv", slope(arrays, domain))
    write("overlaps.csv", overlaps(arrays, domain))
    write("consistency.csv", consistency(arrays, domain))
    lines = traces(state_outline())
    write(
        "reference.csv", reference(arrays, domain, lines) + bands(arrays, domain, lines)
    )
    map_sp1a.MAPS = MAPS
    maps(arrays, domain)
    print(f"{len(checks)} arrays checked; tables in {TABLES}")


if __name__ == "__main__":
    main()
