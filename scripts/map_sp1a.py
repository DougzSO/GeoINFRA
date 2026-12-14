"""Check maps of the SP-1A grid: one SVG per theme with an embedded raster.

Local products only (data/processed/). Sensitive layers are not drawn.
"""

from __future__ import annotations

import base64
import json
import struct
import zlib

import numpy as np
from build_sp1a_grid import OUT, ROOT, TRACKED, forward

MAPS = OUT / "maps"
STEP = 2  # one pixel per 2x2 cells (1 km)


def png(rgb: np.ndarray) -> bytes:
    height, width, _ = rgb.shape
    rows = b"".join(b"\x00" + rgb[r].tobytes() for r in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


def reduce(mask: np.ndarray) -> np.ndarray:
    """True when any cell of the 2x2 block is set."""
    rows, cols = (s - s % STEP for s in mask.shape)
    blocks = mask[:rows, :cols].reshape(rows // STEP, STEP, cols // STEP, STEP)
    return blocks.any(axis=(1, 3))


def draw(name: str, title: str, domain, layers: list, marker) -> None:
    """``layers`` is a list of (label, colour, mask), painted in order."""
    base = reduce(domain)
    image = np.full(base.shape + (3,), 255, np.uint8)
    image[base] = (236, 236, 232)
    for _, colour, mask in layers:
        image[reduce(mask & domain)] = colour
    height, width = base.shape
    legend = "".join(
        f'<rect x="10" y="{height + 40 + 18 * i}" width="12" height="12" '
        f'fill="rgb{colour}"/><text x="28" y="{height + 51 + 18 * i}">{label}</text>'
        for i, (label, colour, _) in enumerate(layers)
    )
    x, y = marker
    total = height + 80 + 18 * len(layers)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total}" '
        f'font-family="sans-serif" font-size="12">'
        f'<rect width="100%" height="100%" fill="white"/>'
        f'<image width="{width}" height="{height}" href="data:image/png;base64,'
        f'{base64.b64encode(png(image)).decode()}"/>'
        f'<circle cx="{x}" cy="{y}" r="6" fill="none" stroke="black" stroke-width="2"/>'
        f'<text x="{x + 9}" y="{y + 4}">REPLAN</text>'
        f'<text x="10" y="{height + 22}" font-size="15">{title}</text>{legend}'
        f'<text x="10" y="{total - 12}">500 m grid shown at 1 km. SIRGAS 2000 Lambert '
        "conformal. Check map, not a result: no weights, no routes.</text></svg>"
    )
    (MAPS / f"{name}.svg").write_text(svg, "utf-8")


def main() -> None:
    MAPS.mkdir(parents=True, exist_ok=True)
    grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))["grid"]
    data: dict = {}
    for path in OUT.glob("*.npz"):
        with np.load(path) as stored:
            data.update({k: stored[k] for k in stored.files})
    domain = data["domain"] == 1

    def over(name: str, limit: int = 0) -> np.ndarray:
        return (data[name] > limit) & (data[name] != 255)

    replan = json.loads(
        (ROOT / "data/networks/pilot_sp/replan.json").read_text("utf-8")
    )
    x, y = forward.transform(replan["lon"], replan["lat"])
    marker = (
        int((x - grid["x0"]) / grid["cell"] / STEP),
        int((grid["y0"] - y) / grid["cell"] / STEP),
    )
    slope = data["slope_mean_pct"]
    draw(
        "1_terrain",
        "Mean slope per cell",
        domain,
        [
            ("below 8 %", (222, 235, 210), slope < 8),
            ("8 to 15 %", (253, 212, 121), (slope >= 8) & (slope < 15)),
            ("15 to 30 %", (222, 122, 55), (slope >= 15) & (slope < 30)),
            ("30 % or more", (130, 40, 25), slope >= 30),
            ("no elevation data", (200, 0, 200), np.isnan(slope)),
        ],
        marker,
    )
    forest = [n for n in data if n.startswith("veg_") and "forest" in n]
    savanna = [n for n in data if n.startswith("veg_savanna")]
    other = sorted(set(n for n in data if n.startswith("veg_")) - {*forest, *savanna})

    def half(names: list) -> np.ndarray:
        total = sum(
            np.where(data[n] == 255, 0, data[n]).astype(np.uint16) for n in names
        )
        return total >= 13

    draw(
        "2_vegetation",
        "Native vegetation covering at least half of the cell (display only)",
        domain,
        [
            ("forest classes", (38, 115, 60), half(forest)),
            ("savanna classes", (170, 140, 40), half(savanna)),
            ("fluvial influence, fluviomarine, refuge", (40, 150, 170), half(other)),
        ],
        marker,
    )
    draw(
        "3_water_urban_transport",
        "Water, urban areas and transport lines",
        domain,
        [
            ("IBGE drainage", (190, 215, 235), over("ibge_drainage")),
            (
                "ANA reach of Strahler 4 or more",
                (50, 110, 190),
                over("ana_strahler_max", 3),
            ),
            ("ANA reach without order", (230, 0, 200), over("ana_order_missing")),
            ("water body (any cover)", (20, 60, 140), over("water_body")),
            ("road", (150, 150, 150), over("road")),
            ("railway", (60, 60, 60), over("rail")),
            (
                "urban, dense or sparse",
                (200, 60, 60),
                over("urban_dense") | over("urban_sparse"),
            ),
        ],
        marker,
    )
    units = [n for n in data if n.startswith("uc_") and n != "uc_apa"]
    draw(
        "4_territorial_reference",
        "Protected areas, lands and reference pipelines",
        domain,
        [
            ("APA", (205, 230, 190), over("uc_apa")),
            (
                "other conservation units",
                (60, 140, 70),
                np.logical_or.reduce([over(n) for n in units]),
            ),
            (
                "indigenous land (either source)",
                (170, 80, 160),
                over("ti_ibge") | over("ti_datageo"),
            ),
            ("quilombola territory", (120, 70, 30), over("quilombola")),
            ("OSBRA (reference)", (0, 180, 200), over("ref_osbra")),
            ("GASBOL (reference)", (240, 130, 0), over("ref_gasbol")),
        ],
        marker,
    )
    print(f"4 maps in {MAPS}")


if __name__ == "__main__":
    main()
