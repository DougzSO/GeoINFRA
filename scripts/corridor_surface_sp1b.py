"""Cost and exposure surface of the SP-1b model, for ``build_corridor_graph.py``.

Declared in ``data/pilots/sp/pilot.yaml`` (``grid.surface.adapter``). It rebuilds,
for one preset, the step weights the SP-2 stage 2 run used (same SP-1b cost
function, parameter snapshot and drainage source) so that every grid step of a
stored route gets its physical km, its km-equivalent and its exposures.

Portal rule applied here: exposures are recomputed only from layers marked
``liberada`` in the pilot contract (the indigenous exposure uses IBGE alone;
the CPLA drainage, the forest inventory, landslide risk, caves and geological
sites are not used). The cost function itself reads only liberated layers.
Local inputs are read, nothing is written.
"""

# ruff: noqa: E501  (long literal messages in manifests)

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_sp1b_experiments import Model  # noqa: E402
from run_sp2_alternatives import snapshots  # noqa: E402

from geoinfra.alternatives import NEIGHBOUR_LENGTH  # noqa: E402
from geoinfra.exploratory import DIRECTIONS  # noqa: E402

# exposure layers allowed on the portal: model name -> (public name)
PUBLIC_EXPOSURE = {
    "park_reserve_station": "strict_protection_park_reserve_station",
    "rppn": "strict_protection_rppn",
    "monument_refuge": "strict_protection_monument_refuge",
    "other_sustainable_uc": "other_sustainable_use_uc",
    "quilombola": "quilombola",
    "ti_ibge": "indigenous_ibge",
    "apa_cover": "apa",
    "urban_cover": "urban",
    "water_cover": "water",
}
NOT_USED = [
    "cave and geological-site records (sensitive; never published)",
    "indigenous lands via DataGEO-SP (possible restriction; IBGE substitute used)",
    "native forest from the DataGEO-SP forest inventory 2020 (possible restriction, no substitute)",
    "landslide risk via DataGEO-SP (possible restriction, no substitute)",
    "CPLA drainage via DataGEO-SP (preset skipped)",
]

_MODEL: dict = {}


def _model() -> Model:
    if "model" not in _MODEL:
        model = Model()
        a = model.arrays
        domain = model.domain
        ti = np.clip(np.where(domain, a["ti_ibge"], 0).astype(float) / 25, 0, 1)
        model.exposure["ti_ibge"] = ti
        _MODEL["reference"] = {
            "OSBRA": set(np.flatnonzero(model.reference["A"].ravel()).tolist()),
            "GASBOL": set(np.flatnonzero(model.reference["B"].ravel()).tolist()),
        }
        model.arrays = {}
        _MODEL["model"] = model
    return _MODEL["model"]


class Surface:
    def __init__(self, pilot: dict, preset: dict, root: Path) -> None:
        cfg = pilot["grid"]["surface"]
        manifest = json.loads((root / cfg["network_manifest"]).read_text("utf-8"))
        known = snapshots(manifest)
        name = preset["parameter_set"]
        self.snapshot_id, params, _ = known[name]
        self.drainage = preset["drainage_source"]
        if self.drainage == "cpla":
            raise SystemExit("the CPLA drainage is not allowed in the portal graph")
        self.model = _model()
        self.cell_km = float(pilot["grid"]["cell_m"]) / 1000
        self.cols = self.model.shape[1]
        self.weights = self.model.weights(params, self.drainage, "D")
        layers = {
            "park_reserve_station": self.model.exposure["park_reserve_station"],
            "rppn": self.model.exposure["rppn"],
            "monument_refuge": self.model.exposure["monument_refuge"],
            "other_sustainable_uc": self.model.exposure["other_sustainable_uc"],
            "quilombola": self.model.exposure["quilombola"],
            "ti_ibge": self.model.exposure["ti_ibge"],
            "apa_cover": self.model.factors["apa"],
            "urban_cover": self.model.factors["urban"],
            "water_cover": self.model.factors["water"],
        }
        self.layers = {
            PUBLIC_EXPOSURE[k]: np.asarray(v).ravel() for k, v in layers.items()
        }
        self.events = {
            "river": self.model.events[self.drainage],
            "road": self.model.events["road"],
            "rail": self.model.events["rail"],
        }
        self.offsets = [dr * self.cols + dc for dr, dc in DIRECTIONS]

    def route_steps(self, cells: np.ndarray):
        p = np.asarray(cells, np.int64)
        a = np.minimum(p[:-1], p[1:])
        b = np.maximum(p[:-1], p[1:])
        direction = np.full(a.shape, -1, np.int64)
        for index, offset in enumerate(self.offsets):
            direction[(b - a) == offset] = index
        if (direction < 0).any():
            raise ValueError("route has cells that are not 8-neighbours")
        km = np.array(NEIGHBOUR_LENGTH)[direction] * self.cell_km
        cost = np.zeros(len(a))
        attrs: dict[str, np.ndarray] = {}
        for index in range(len(self.offsets)):
            chosen = direction == index
            cost[chosen] = self.weights[index][a[chosen]]
        for name, layer in self.layers.items():
            attrs[f"exposed_km_{name}"] = km * (layer[a] + layer[b]) / 2
        for name, masks in self.events.items():
            hit = np.zeros(len(a))
            for index, mask in enumerate(masks):
                chosen = direction == index
                hit[chosen] = np.asarray(mask).ravel()[a[chosen]]
            attrs[f"crossings_{name}"] = hit
        return km, cost, attrs

    def reference_vertices(self) -> dict[str, set[int]]:
        return _MODEL["reference"]

    def policy(self) -> dict:
        return {
            "adapter": "scripts/corridor_surface_sp1b.py",
            "parameter_snapshot_id": self.snapshot_id,
            "exposure_layers": sorted(self.layers),
            "not_used": NOT_USED,
            "exposure_basis": "step length x mean cover of both cells (cover share 0..1)",
        }


def open_surface(pilot: dict, preset: dict, root: Path) -> Surface:
    return Surface(pilot, preset, root)
