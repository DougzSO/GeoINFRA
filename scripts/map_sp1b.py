"""Local check maps of the SP-1b networks: raster here, text by render_map.ps1.

Cave, site and heritage layers are never drawn. Products stay in
data/processed/ (DataGEO-SP licences are not established).

Usage: python scripts/map_sp1b.py
"""

from __future__ import annotations

import csv
import json
import subprocess

import numpy as np
from build_sp1a_grid import OUT, ROOT, TRACKED, forward
from map_sp1a import png

from geoinfra.network_design import rooted, sources_served

LOCAL = ROOT / "data/processed/pilot_sp/sp1b"
MAPS = LOCAL / "maps_network"
NETWORK = ROOT / "data/networks/pilot_sp"
OUTSIDE, LAND, BORDER = (255, 255, 255), (238, 238, 234), (90, 90, 90)


def grow(mask: np.ndarray, radius: int) -> np.ndarray:
    out = mask.copy()
    for dr in range(-radius, radius + 1):
        for dc in range(-radius, radius + 1):
            out |= np.roll(mask, (dr, dc), (0, 1))
    return out


class Canvas:
    def __init__(self) -> None:
        grid = json.loads((TRACKED / "grid_manifest.json").read_text("utf-8"))
        self.grid = grid["grid"]
        self.data: dict = {}
        wanted = ("domain", "uc_", "ti_", "quilombola", "ref_", "veg_")
        for path in sorted(OUT.glob("*.npz")):
            with np.load(path) as stored:
                for key in stored.files:
                    if key.startswith(wanted):
                        self.data[key] = stored[key]
        self.domain = self.data["domain"] == 1
        self.shape = self.domain.shape
        inner = self.domain.copy()
        for axis in (0, 1):
            for step in (1, -1):
                inner &= np.roll(self.domain, step, axis)
        self.border = self.domain & ~inner

        with (NETWORK / "plants.csv").open(encoding="utf-8", newline="") as handle:
            plants = [
                r for r in csv.DictReader(handle) if float(r["co2_total_kt"] or 0) > 0
            ]
        self.plants = [self.cell(r["lon"], r["lat"]) for r in plants]
        replan = json.loads((NETWORK / "replan.json").read_text("utf-8"))
        self.replan = self.cell(replan["lon"], replan["lat"])

    def cell(self, lon, lat) -> tuple[int, int]:
        x, y = forward.transform(float(lon), float(lat))
        col = int((x - self.grid["x0"]) // self.grid["cell"])
        row = int((self.grid["y0"] - y) // self.grid["cell"])
        if not self.domain[row, col]:
            rows, cols = np.nonzero(self.domain)
            i = np.argmin((rows - row) ** 2 + (cols - col) ** 2)
            row, col = int(rows[i]), int(cols[i])
        return row, col

    def over(self, name: str) -> np.ndarray:
        values = self.data[name]
        return (values > 0) & (values != 255) & self.domain

    def cells(self, pairs: np.ndarray) -> np.ndarray:
        flat = np.zeros(self.domain.size, bool)
        flat[pairs.ravel()] = True
        return flat.reshape(self.shape)

    def save(self, name: str, title: str, layers: list, notes: list) -> None:
        """``layers``: (label, colour, mask, line radius), painted in order."""
        image = np.full(self.shape + (3,), 255, np.uint8)
        image[self.domain] = LAND
        legend = [{"label": "outside the study domain (no data)", "rgb": OUTSIDE}]
        legend.append({"label": "study domain (state)", "rgb": LAND})
        legend.append({"label": "state boundary", "rgb": BORDER})
        for label, colour, mask, radius in layers:
            image[grow(mask, radius) if radius else mask] = colour
            legend.append({"label": label, "rgb": colour})
        image[grow(self.border, 1)] = BORDER
        yy, xx = np.ogrid[-9:10, -9:10]
        disk = xx**2 + yy**2
        for row, col in self.plants:
            window = image[row - 9 : row + 10, col - 9 : col + 10]
            if window.shape[:2] == disk.shape:
                window[disk <= 20] = (20, 20, 20)
                window[disk <= 10] = (255, 210, 0)
        row, col = self.replan
        window = image[row - 9 : row + 10, col - 9 : col + 10]
        window[disk <= 81] = (0, 0, 0)
        window[disk <= 36] = (230, 0, 60)
        legend.append({"label": "source unit (152 with CO2 > 0)", "rgb": (255, 210, 0)})
        legend.append({"label": "REPLAN (destination point)", "rgb": (230, 0, 60)})
        (MAPS / f"{name}.raster.png").write_bytes(png(image))
        spec = {
            "title": title,
            "legend": legend,
            "replan": [col, row],
            "pixels_per_100_km": int(100_000 / self.grid["cell"]),
            "notes": notes
            + [
                "500 m grid, 1 pixel per cell; lines widened for reading. Grid north.",
                "SIRGAS 2000, Lambert conformal conic (parallels 20.8 S and 24.2 S, "
                "meridian 48.6 W).",
                "EXPLORATORY CHECK MAP - not a route, not existing or approved "
                "infrastructure. Local use only.",
            ],
        }
        (MAPS / f"{name}.json").write_text(json.dumps(spec), "utf-8")


def main() -> None:
    MAPS.mkdir(parents=True, exist_ok=True)
    canvas = Canvas()
    with np.load(LOCAL / "shared_networks.npz") as stored:
        nets = {k: stored[k] for k in stored.files}
    cols = canvas.shape[1]
    root = canvas.replan[0] * cols + canvas.replan[1]
    units: dict = {}
    for row, col in canvas.plants:
        units[row * cols + col] = units.get(row * cols + col, 0) + 1
    references = [
        ("OSBRA (geographic reference only)", (0, 170, 200), canvas.over("ref_osbra")),
        (
            "GASBOL (geographic reference only)",
            (240, 140, 0),
            canvas.over("ref_gasbol"),
        ),
    ]
    refs = [(a, b, c, 1) for a, b, c in references]
    sens = "Levels are sensitivity values, not calibrated weights."

    canvas.save(
        "1_union_ibge_P",
        "Union of independent least-cost paths (IBGE drainage, policy P)",
        refs
        + [("union of paths", (40, 60, 140), canvas.cells(nets["union_ibge_P"]), 1)],
        [sens],
    )

    for drainage in ("ibge", "ana"):
        pairs = nets[f"shared_{drainage}_P"]
        parent = rooted([tuple(e) for e in pairs.tolist()], root)
        served = sources_served(parent, units)
        layers = list(refs)
        for label, colour, low, high, radius in (
            ("serves 1 source (branch)", (130, 170, 220), 1, 1, 1),
            ("serves 2 to 4", (60, 110, 190), 2, 4, 2),
            ("serves 5 to 24", (40, 40, 140), 5, 24, 3),
            ("serves 25 or more", (110, 0, 90), 25, 10**6, 4),
        ):
            mask = np.zeros(canvas.domain.size, bool)
            for node, count in served.items():
                if low <= count <= high:
                    mask[node] = mask[parent[node]] = True
            layers.append((label, colour, mask.reshape(canvas.shape), radius))
        canvas.save(
            f"2_shared_{drainage}_P",
            f"Shared collection network, heuristic ({drainage.upper()} drainage, P)",
            layers,
            [sens],
        )

    ibge = canvas.cells(nets["shared_ibge_P"])
    ana = canvas.cells(nets["shared_ana_P"])
    canvas.save(
        "3_drainage_variants",
        "Shared network: IBGE against ANA drainage (policy P)",
        [
            ("only with IBGE", (200, 60, 30), ibge & ~grow(ana, 1), 2),
            ("only with ANA", (30, 130, 60), ana & ~grow(ibge, 1), 2),
            ("same cells or adjacent (500 m)", (50, 50, 50), ibge & grow(ana, 1), 2),
        ],
        [sens],
    )
    union = canvas.cells(nets["union_ibge_P"])
    canvas.save(
        "4_union_vs_shared",
        "Union of independent paths against the shared network (IBGE, P)",
        [
            ("only in the union of paths", (170, 170, 210), union & ~ibge, 1),
            ("only in the shared network", (220, 80, 0), ibge & ~union, 2),
            ("in both", (30, 30, 90), ibge & union, 2),
        ],
        [sens],
    )
    other = np.logical_or.reduce(
        [canvas.over(n) for n in canvas.data if n.startswith("uc_") and n != "uc_apa"]
    )
    forest = np.zeros(canvas.shape, np.uint16)
    for name, values in canvas.data.items():
        if name.startswith("veg_"):
            forest += np.where(values == 255, 0, values).astype(np.uint16)
    territory = [
        ("APA (alert)", (205, 232, 190), canvas.over("uc_apa"), 0),
        ("native vegetation, half the cell or more", (150, 190, 140), forest >= 13, 0),
        ("other conservation units (alert)", (40, 120, 60), other, 0),
        (
            "indigenous land, any stage (alert)",
            (190, 60, 170),
            canvas.over("ti_ibge") | canvas.over("ti_datageo"),
            1,
        ),
        (
            "quilombola territory, any stage (alert)",
            (140, 70, 20),
            canvas.over("quilombola"),
            1,
        ),
    ]
    canvas.save(
        "5_exposure",
        "Shared network over territorial layers (IBGE, P)",
        territory + [("shared network", (20, 20, 20), ibge, 1)],
        ["Caves, sites and heritage are not drawn. Empty does not mean unrestricted."],
    )
    canvas.save(
        "6_exclusion_test",
        "Hypothetical exclusion test (IBGE, P): not an adopted block",
        territory[2:]
        + [
            ("network without exclusion", (150, 150, 200), ibge, 1),
            (
                "network with candidate blocks excluded",
                (220, 80, 0),
                canvas.cells(nets["excluded_ibge"]),
                1,
            ),
        ],
        ["Test only, not a block: parks and similar, RPPN, indigenous, quilombola."],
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
