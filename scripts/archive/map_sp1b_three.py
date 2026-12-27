"""Local check maps of the three drainage variants and territorial diagnostics.

Network lines are thin and reference pipelines and protected-area outlines are
drawn above them, so that neither hides the other. Cave positions are never
drawn: only record counts in 25 km tiles. The earlier maps are left in place.

Usage: python scripts/archive/map_sp1b_three.py --root <external data root>
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import map_sp1b
import numpy as np
import shapely
from build_sp1a_grid import ROOT, project
from diagnose_sp1b_territory import LandCover
from map_sp1b import LOCAL, Canvas, grow
from shapely.geometry import shape

MAPS = LOCAL / "maps_three"
TILE = 50  # cells: 25 km
NOTE = "Levels are sensitivity values, not calibrated weights."


def outline(mask: np.ndarray) -> np.ndarray:
    inner = mask.copy()
    for axis in (0, 1):
        for step in (1, -1):
            inner &= np.roll(mask, step, axis)
    return mask & ~inner


def dashed(mask: np.ndarray) -> np.ndarray:
    row, col = np.indices(mask.shape)
    return mask & (((row + col) // 6) % 2 == 0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=os.environ.get("GEOINFRA_DATA_ROOT"))
    args = parser.parse_args()
    if not args.root:
        parser.error("set --root or GEOINFRA_DATA_ROOT")
    MAPS.mkdir(parents=True, exist_ok=True)
    map_sp1b.MAPS = MAPS
    canvas = Canvas()
    size, cols = canvas.domain.size, canvas.shape[1]
    with np.load(LOCAL / "networks_three.npz") as stored:
        nets = {k: canvas.cells(stored[k]) for k in stored.files}
    lines = {}
    with np.load(LOCAL / "events.npz") as stored:
        for name in ("ibge", "ana"):
            lines[name] = canvas.cells(stored[name])
    with np.load(LOCAL / "events_cpla.npz") as stored:
        lines["cpla"] = canvas.cells(stored["cpla"])

    references = [
        ("OSBRA, dashed (geographic reference)", (0, 160, 190), "ref_osbra"),
        ("GASBOL, dashed (geographic reference)", (235, 130, 0), "ref_gasbol"),
    ]
    refs = [
        (label, colour, dashed(grow(canvas.over(name), 1)), 0)
        for label, colour, name in references
    ]

    canvas.save(
        "1_drainage_sources",
        "Cells with a mapped watercourse: three sources",
        [
            ("CPLA only", (190, 215, 245), lines["cpla"] & ~lines["ibge"], 0),
            ("IBGE (with or without CPLA)", (80, 130, 200), lines["ibge"], 0),
            ("ANA trunk network", (20, 30, 90), lines["ana"], 0),
        ],
        ["Density depends on each source's selection rule, not on its accuracy."],
    )

    trio = [nets[f"shared_{n}"] for n in ("ibge", "ana", "cpla")]
    near = [grow(m, 2) for m in trio]
    every = np.logical_or.reduce(trio)
    votes = sum((every & m).astype(np.uint8) for m in near)
    canvas.save(
        "2_shared_three_drainages",
        "Shared network under IBGE, ANA and CPLA drainage (policy P)",
        [
            ("IBGE network", (200, 60, 30), trio[0] & (votes == 1), 1),
            ("ANA network", (30, 130, 60), trio[1] & (votes == 1), 1),
            ("CPLA network", (40, 90, 200), trio[2] & (votes == 1), 1),
            ("two of the three within 1 km", (150, 110, 160), every & (votes == 2), 1),
            ("all three within 1 km", (30, 30, 30), every & (votes == 3), 1),
        ]
        + refs,
        [NOTE],
    )

    canvas.save(
        "3_tradeoff",
        "Union, shortest shared network and compromise (IBGE, P)",
        [
            ("union of own paths", (185, 185, 205), nets["union_ibge"], 0),
            ("shared, path weight 0", (220, 90, 0), nets["shared_ibge"], 2),
            ("shared, path weight 0.1", (25, 40, 120), nets["balanced_0.1_ibge"], 0),
        ],
        [
            "Path weight 0.1 is a variant, not a choice: 2% more length, "
            "25% shorter median path.",
        ],
    )

    land = LandCover(Path(args.root))
    meta = canvas.grid
    row, col = np.nonzero(canvas.domain)
    centres = np.column_stack(
        [
            meta["x0"] + (col + 0.5) * meta["cell"],
            meta["y0"] - (row + 0.5) * meta["cell"],
        ]
    )
    classes = np.full(canvas.shape, "", dtype=object)
    classes[row, col] = [land.cells.get(k, "") for k in land.keys(centres)]
    palette = (
        ("Área Agrícola", (246, 225, 140)),
        ("Pastagem com Manejo", (225, 200, 160)),
        ("Mosaico de Ocupações em Área Florestal", (170, 200, 120)),
        ("Vegetação Florestal", (50, 130, 70)),
        ("Silvicultura", (110, 160, 150)),
        ("Mosaico de Ocupações em Área Campestre", (205, 215, 160)),
        ("Vegetação Campestre", (180, 180, 90)),
        ("Área Artificial", (200, 80, 90)),
        ("Corpo d´Água Continental", (120, 170, 230)),
    )
    covered = [(label, colour, classes == label, 0) for label, colour in palette]
    canvas.save(
        "4_land_cover",
        "IBGE land cover 2020 (1 km cells) and shared network",
        covered + [("shared network (IBGE, P)", (10, 10, 10), nets["shared_ibge"], 0)],
        ["Source cells are about 1 km: no 500 m precision. Not priced, not a block."],
    )

    features = [
        f
        for path in sorted(
            (Path(args.root) / "restricted/sp/heritage").rglob("*.geojson")
        )
        for f in json.loads(path.read_text("utf-8"))["features"]
    ]
    xy = shapely.get_coordinates(
        shapely.centroid(
            project(np.array([shape(f["geometry"]) for f in features], dtype=object))
        )
    )
    c = ((xy[:, 0] - meta["x0"]) // meta["cell"]).astype(int)
    r = ((meta["y0"] - xy[:, 1]) // meta["cell"]).astype(int)
    keep = (c >= 0) & (c < cols) & (r >= 0) & (r < canvas.shape[0])
    keep[keep] &= canvas.domain.ravel()[r[keep] * cols + c[keep]]
    tiles = np.zeros((canvas.shape[0] // TILE + 1, cols // TILE + 1), int)
    np.add.at(tiles, (r[keep] // TILE, c[keep] // TILE), 1)
    count = np.kron(tiles, np.ones((TILE, TILE), int))[: canvas.shape[0], :cols]
    assert count.size == size
    canvas.save(
        "5_caves_by_tile",
        "Cave records (CANIE) per 25 km tile and shared network",
        [
            ("1 to 4 records", (240, 220, 190), canvas.domain & (count >= 1), 0),
            ("5 to 19 records", (220, 160, 110), canvas.domain & (count >= 5), 0),
            ("20 or more records", (170, 90, 60), canvas.domain & (count >= 20), 0),
            ("shared network (IBGE, P)", (20, 20, 20), nets["shared_ibge"], 0),
        ],
        ["Aggregated counts; no position. An empty tile does not mean no caves."],
    )

    protected = np.logical_or.reduce(
        [canvas.over(n) for n in canvas.data if n.startswith("uc_") and n != "uc_apa"]
    )
    forest = np.zeros(canvas.shape, np.uint16)
    for name, values in canvas.data.items():
        if name.startswith("veg_"):
            forest += np.where(values == 255, 0, values).astype(np.uint16)
    canvas.save(
        "6_exposure",
        "Shared network and territorial layers (IBGE, P)",
        [
            ("APA (alert)", (205, 232, 190), canvas.over("uc_apa"), 0),
            (
                "native vegetation, half the cell or more",
                (150, 190, 140),
                forest >= 13,
                0,
            ),
            (
                "indigenous or quilombola, any stage (alert)",
                (190, 60, 170),
                canvas.over("ti_ibge")
                | canvas.over("ti_datageo")
                | canvas.over("quilombola"),
                1,
            ),
            ("shared network", (20, 20, 20), nets["shared_ibge"], 0),
            (
                "other conservation units, outline (alert)",
                (200, 0, 0),
                outline(protected),
                0,
            ),
        ],
        ["Caves, sites and heritage are not drawn. Empty does not mean unrestricted."],
    )
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "scripts/render_map.ps1"),
            str(MAPS),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
