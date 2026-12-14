"""Lote 8E-2: corrected criteria, methodological scenarios and sensitivity.

Writes metrics to ``vmbe/v8E/`` only. Earlier parameters and corridors are read,
never changed. Every result is HYPOTHETICAL and weights are not calibrated.
Values come from the configuration file and the parameter registry
(``geoinfra.parameters``); another configuration needs another ``--output``.

    python scripts/vmbe_v8e.py parameters   # write v8E/parameters.json
    python scripts/vmbe_v8e.py prepare      # class grids and crossing events
    python scripts/vmbe_v8e.py scenarios    # scenarios and diagnostics
    python scripts/vmbe_v8e.py sensitivity  # one-at-a-time and joint runs
"""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
from build_hypothetical_corridors import (
    INTERIM,
    IPR,
    OUTPUT,
    ROOT,
    Grid,
    build_classes,
    free_start,
    projector,
    read_cnuc,
    read_geojson,
    read_zip,
    resolve,
    vector_layers,
)
from shapely.geometry import LineString, Point
from vmbe_sensitivity import joint_weights

from geoinfra.arcgis_snapshot import read_features
from geoinfra.crossings import grid_events
from geoinfra.least_cost import edge_key, least_cost_paths
from geoinfra.parameters import engine_settings, load_configuration
from geoinfra.stability import overlap, summarise_runs

V8E = OUTPUT / "v8E"
METRICS = OUTPUT / "vmbe" / "v8E"
CONFIGURATION = V8E / "parameters.json"
REFERENCE = "S_ref"
CROSSINGS = ("travessia_menor", "travessia_media", "travessia_maior")
HERITAGE = ("sitio_arqueologico", "caverna")
PLAINS = {"planicie_inundacao": "R1a", "planicie_fluviomarinha": "R1d",
          "planicie_marinha": "R1e"}  # fmt: skip


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path: Path) -> str:
    content = path.read_bytes()
    if path.suffix in (".csv", ".json", ".geojson", ".md"):
        content = content.replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def recorded_sha256() -> str:
    """Hash of the 8E configuration behind the reference artefacts."""
    manifest = json.loads((V8E / "manifest.json").read_text("utf-8"))
    key = CONFIGURATION.relative_to(ROOT).as_posix()
    return manifest["outputs_sha256"][key]


def run_tag(configuration: Path) -> str:
    """Empty for the reference configuration, a short hash otherwise."""
    found = digest(configuration)
    return "" if found == recorded_sha256() else f"_{found[:10]}"


def protect(configuration: Path, output: Path, reference: Path) -> None:
    """Only the reference configuration writes into a reference folder."""
    if run_tag(configuration) and output.resolve() == reference.resolve():
        raise SystemExit(
            f"{configuration} differs from the 8E configuration; choose "
            "another output folder so the reference results are kept."
        )


# ---------------------------------------------------------------- parameters


def build_parameters() -> dict:
    """v8E parameters derived from the historical file; no new weight values."""
    old = json.loads((OUTPUT / "parameters.json").read_text("utf-8"))
    new = copy.deepcopy(old)
    new["version"] = "8E"
    new["note"] = (
        "Resistance weights are exploratory, uncalibrated hypotheses. Crossing "
        "weights are charged per event, not per cell. Not a cost or feasibility "
        "measure."
    )
    new["derived_from_sha256"] = digest(OUTPUT / "parameters.json")
    new["crossing_reference_length_m"] = old["cell_m"]
    classes = new["classes"]
    classes["uc_exclusao"] = {
        "group": "A",
        "label": "Parque, reserva biológica e estação ecológica",
        "basis": "Lei 9.985/2000 art. 7 par. 1",
    }
    classes["rppn"] = {
        "group": "B",
        "label": "Reserva Particular do Patrimônio Natural (RPPN)",
        "basis": "Lei 9.985/2000 art. 14 VII e art. 21 par. 2 (só pesquisa e "
        "visitação); bloqueio é escolha de triagem",
    }
    classes["caverna"]["basis"] = (
        "Decreto 10.935/2022 (art. 12 revogou o Decreto 99.556/1990). ADPF 935: "
        "cautelar referendada em 26/04/2024 suspende o art. 4, I a IV, e o art. "
        "6, e restaura os efeitos apenas do art. 3 do Decreto 99.556; mérito "
        "não confirmado"
    )
    classes["planicie"] = {
        "group": "C",
        "label": "Planícies de inundação e flúvio-marinhas",
        "basis": "SGB geodiversidade, unidades R1a e R1d (sedimentos aluviais, "
        "turfa, argila orgânica); exclui a planície marinha arenosa (R1e); peso "
        "não calibrado",
    }
    classes["entorno_ti_quilombola"] = {
        "group": "C",
        "label": "Entorno de 5 km de terra indígena ou quilombo titulado",
        "basis": "Lei 15.190/2025 art. 43 I e Anexo; só em cenário de duto. Sem "
        "quilombo titulado nas camadas",
    }
    for name in CROSSINGS:
        classes[name]["unit"] = "por evento de travessia"

    base = dict(resolve(old["scenarios"], "S_base")["penalties"])

    def scaled(names: tuple[str, ...], factor: float = 3) -> dict:
        return {n: base[n] * factor for n in names}

    social = ("assentamento", "urbana_densa", "urbana_outras")
    engineering = (
        *CROSSINGS,
        "afloramento",
        "planicie",
        "escarpa",
        "setor_risco",
        "declividade_8_15",
        "declividade_15_30",
        "declividade_30_47",
        "declividade_25_45g",
        "declividade_45g",
    )
    group_b = [k for k, v in classes.items() if v["group"] == "B"]

    def variant(description: str, **changes) -> dict:
        return {"description": description, "extends": REFERENCE, **changes}

    new["scenarios"] = {
        "S_dist": old["scenarios"]["S_dist"],
        "S_ref": {
            "description": "Referência: A e B bloqueados, penalidades C e D",
            "block": ["A", "B"],
            "penalties": base,
        },
        "S_soc": variant("Prioridade socioterritorial (x3)", penalties=scaled(social)),
        "S_eng": variant(
            "Prioridade de engenharia (x3)", penalties=scaled(engineering)
        ),
        "S_amb": variant(
            "Prioridade ambiental (pesos do S_amb histórico)",
            penalties=old["scenarios"]["S_amb"]["penalties"],
        ),
        "S_igual": variant(
            "Penalidades iguais (mediana atual, 4)",
            penalties={k: float(np.median(list(base.values()))) for k in base},
        ),
        "S_sem_desconhecido": variant(
            "Sem penalidade de uso desconhecido (só teste)",
            penalties={"uso_desconhecido": 0},
        ),
        "S_rppn": variant(
            "RPPN separada: penalidade alta em vez de bloqueio",
            unblock=["rppn"],
            penalties={"rppn": 30},
        ),
        "S_duto": variant(
            "Implantação de duto: entorno legal de 5 km penalizado",
            penalties={"entorno_ti_quilombola": 30},
        ),
        "S_coloc": variant(
            "Preferência por faixas existentes",
            penalties={},
            colocation_pipeline=0.7,
            colocation_road_rail=0.85,
        ),
        "S_perm": {
            "description": "Só o grupo A bloqueado; B vira penalidade alta",
            "extends": REFERENCE,
            "block": ["A"],
            "penalties": {k: 30 for k in group_b},
        },
    }
    return new


def load_parameters(configuration: Path = CONFIGURATION) -> dict:
    return load_configuration(configuration)


# ---------------------------------------------------------------- preparation


def drainage_layers(crs: str, settings) -> list[np.ndarray]:
    """Minor, medium and major drainage lines; IBGE copies of ANA rivers dropped."""
    ana = read_zip("geoft_bho_trecho_drenagem_es", ["nustrahler"])
    order = ana.nustrahler.fillna(0)
    ana_lines = shapely.get_parts(ana.geometry.values)
    tree = shapely.STRtree(ana_lines)
    kept: list[shapely.Geometry] = []
    ibge = read_geojson("ibge_river.geojson", crs)
    for part in shapely.get_parts(ibge.geometry.values):
        xy = shapely.get_coordinates(shapely.segmentize(part, 60))
        near = np.zeros(len(xy), bool)
        near[
            tree.query(
                shapely.points(xy), predicate="dwithin", distance=settings.dedup_m
            )[0]
        ] = True
        edges = np.flatnonzero(np.diff(np.r_[True, near, True].astype(int)))
        for start, stop in zip(edges[::2], edges[1::2], strict=True):
            if stop - start > 1:
                kept.append(LineString(xy[start:stop]))
    parts = lambda mask: shapely.get_parts(ana.geometry.values[mask.to_numpy()])  # noqa: E731
    second, third = settings.strahler_orders
    return [
        np.r_[parts(order < second), np.asarray(kept, object)],
        parts((order >= second) & (order < third)),
        parts(order >= third),
    ]


def prepare(configuration: Path = CONFIGURATION, interim: Path = INTERIM) -> None:
    settings = engine_settings(load_parameters(configuration))
    suffix = settings.cache_suffix()
    crs = settings.crs
    project = projector(crs)
    vectors = vector_layers(crs)

    uc = read_cnuc(crs)
    iema = read_zip(
        "_2019_10_25_iema_ucs_estaduais", ["TIP_UNIDAD"], encoding="ISO-8859-1"
    )
    kinds = [*uc.categoria, *iema.TIP_UNIDAD]
    shapes = [*uc.geometry, *iema.geometry]

    def pick(prefixes: tuple[str, ...]) -> list:
        return [
            g for k, g in zip(kinds, shapes, strict=True) if str(k).startswith(prefixes)
        ]

    full = pick(("Parque", "Reserva Biol", "Esta"))
    private = pick(("Reserva Particular",))
    relief = read_zip("sgb_un_geologico_ambientais_es_epsg_31984", ["COD_REL"])
    code = relief.COD_REL.fillna("")
    buffers = shapely.buffer(
        shapely.get_parts(vectors["terra_indigena"]),
        settings.heritage_buffer_km * 1000,
    )
    layers = drainage_layers(crs, settings)
    del project

    for cell in settings.cells:
        grid, classes, _ = build_classes(crs, cell, vectors, settings, interim)
        land = np.zeros(grid.shape, bool)
        land.ravel()[grid._land] = True
        extra = {
            "uc_exclusao": grid.touched(
                shapely.get_parts(shapely.union_all(shapely.make_valid(full)))
            ),
            "rppn": grid.touched(
                shapely.get_parts(shapely.union_all(shapely.make_valid(private)))
            ),
            "entorno_ti_quilombola": grid.centres(buffers),
        }
        for name, prefix in PLAINS.items():
            extra[name] = grid.centres(relief[code.str.startswith(prefix)].geometry)
        extra["planicie_todas"] = classes["planicie"]
        units = settings.floodplain_units
        extra["planicie"] = grid.centres(relief[code.str.startswith(units)].geometry)
        for name in extra:
            extra[name] = extra[name] & land
        np.savez_compressed(interim / f"classes_v8e_{cell}{suffix}.npz", **extra)
        pairs, levels = grid_events(grid.x, grid.y, land, layers)
        np.savez_compressed(
            interim / f"events_{cell}{suffix}.npz", pairs=pairs, levels=levels
        )
        print(
            cell,
            {k: int(v.sum()) for k, v in extra.items()},
            "events",
            np.bincount(levels, minlength=3).tolist(),
            flush=True,
        )


# ---------------------------------------------------------------- routing


class Context:
    def __init__(
        self, cell: int, configuration: Path = CONFIGURATION, interim: Path = INTERIM
    ):
        self.cell = cell
        self.parameters = load_parameters(configuration)
        self.settings = engine_settings(self.parameters)
        suffix = self.settings.cache_suffix()
        self.grid_files = [
            interim / f"{stem}_{cell}{suffix}.npz"
            for stem in ("classes", "classes_v8e", "events")
        ]
        missing = [p.name for p in self.grid_files if not p.exists()]
        if missing:
            raise FileNotFoundError(f"{missing}: run 'prepare' for this configuration")
        project = projector(self.parameters["crs_grid"])
        stored = np.load(self.grid_files[0])
        self.classes = {k[2:]: stored[k] for k in stored.files if k.startswith("c_")}
        self.near = {k[2:]: stored[k] for k in stored.files if k.startswith("n_")}
        domain = self.classes.pop("dominio")
        extra = np.load(self.grid_files[1])
        self.original = {
            k: self.classes[k] for k in ("uc_exclusao", "planicie", *CROSSINGS)
        }
        self.original["entorno_ti_quilombola"] = self.classes["entorno_ti_quilombola"]
        self.classes.update({k: extra[k] for k in extra.files})

        from build_hypothetical_corridors import esri_polygon

        state = next(
            project(esri_polygon(f["geometry"]["rings"]))
            for f in read_features(IPR / "layer_0021")
            if f["attributes"]["Estado"] == "ES"
        )
        self.grid = Grid(state.bounds, cell)
        self.grid.set_land(domain)
        size = self.grid.rows * self.grid.cols
        events = np.load(self.grid_files[2])
        self.events = {
            edge_key(int(a), int(b), size): int(level)
            for (a, b), level in zip(events["pairs"], events["levels"], strict=True)
        }

        with (ROOT / "data/networks/pilot_es/assets.csv").open(encoding="utf-8") as s:
            assets = {row["asset_id"]: row for row in csv.DictReader(s)}

        def asset_cell(asset_id: str) -> tuple[int, int]:
            row = assets[asset_id]
            point = project(Point(float(row["longitude"]), float(row["latitude"])))
            rows, cols = self.grid.index(np.array([point.x]), np.array([point.y]))
            return int(rows[0]), int(cols[0])

        onshore = {
            f["attributes"]["FID"]: f["attributes"]["NOM_CAMPO"]
            for f in read_features(IPR / "layer_0520")
            if str(f["attributes"].get("NOM_BACIA") or "").upper().startswith("ESP")
            and str(f["attributes"].get("AMBIENTE") or "").upper().startswith("T")
        }
        self.field_of: dict[tuple[int, int], str] = {}
        for f in read_features(IPR / "layer_0520_geometry"):
            fid = f["attributes"]["FID"]
            if fid in onshore:
                polygon = project(esri_polygon(f["geometry"]["rings"]))
                for r, c in zip(*np.nonzero(self.grid.touched([polygon])), strict=True):
                    self.field_of[int(r), int(c)] = f"{onshore[fid]} (FID {fid})"
        self.goals = {
            key: (
                sorted(self.field_of)
                if value.get("kind") == "onshore_fields"
                else [asset_cell(value["asset_id"])]
            )
            for key, value in self.parameters["destinations"].items()
        }
        self.origins = {
            key: asset_cell(value["asset_id"])
            for key, value in self.parameters["origins"].items()
        }

    def scenario(self, name: str) -> dict:
        return resolve(self.parameters["scenarios"], name)

    def route(
        self, scenario: dict, per_event: bool = True, classes: dict | None = None
    ) -> dict[str, dict]:
        """Route every pair. ``per_event=False`` keeps the historical cell masks."""
        classes = {**self.classes, **(classes or {})}
        definitions = self.parameters["classes"]
        unblock = set(scenario.get("unblock", ()))
        blocked = [
            k
            for k, v in definitions.items()
            if v["group"] in scenario["block"] and k not in unblock
        ]
        penalties = scenario["penalties"]
        cost = np.ones(self.grid.shape)
        for name, penalty in penalties.items():
            if name not in blocked and not (per_event and name in CROSSINGS):
                cost += penalty * classes[name]
        factor = np.ones(self.grid.shape)
        for name, mask in self.near.items():
            factor[mask] = np.minimum(factor[mask], scenario.get(name, 1.0))
        cost *= factor
        for name in blocked:
            cost[classes[name]] = np.inf
        land = np.zeros(self.grid.rows * self.grid.cols, bool)
        land[self.grid._land] = True
        cost[~land.reshape(self.grid.shape)] = np.inf

        edges: dict[int, float] | None = None
        if per_event:
            size = self.grid.rows * self.grid.cols
            unit = self.parameters["crossing_reference_length_m"] / self.cell
            weight = [penalties.get(name, 0) * unit for name in CROSSINGS]
            flat = factor.ravel()
            edges = {
                key: weight[level] * (flat[key // size] + flat[key % size]) / 2
                for key, level in self.events.items()
                if weight[level]
            }
        result = {}
        for origin, cell in self.origins.items():
            start, moved = free_start(
                cost, cell, self.cell, self.settings.origin_reach_m
            )
            for destination, found in least_cost_paths(
                cost, start, self.goals, edges
            ).items():
                pair = f"{origin}-{destination}"
                if found is None:
                    result[pair] = {"line": None, "moved_km": moved}
                    continue
                weighted, path = found
                rows, cols = np.array(path).T
                result[pair] = {
                    "line": LineString(
                        np.column_stack([self.grid.x[cols], self.grid.y[rows]])
                    ),
                    "cells": rows * self.grid.cols + cols,
                    "index_km": round(weighted * self.cell / 1000, 1),
                    "moved_km": moved,
                    "field": self.field_of.get(path[-1], ""),
                }
        return result

    def crossing_counts(self, cells: np.ndarray) -> dict[str, int]:
        size = self.grid.rows * self.grid.cols
        counts = dict.fromkeys(CROSSINGS, 0)
        for a, b in zip(cells[:-1].tolist(), cells[1:].tolist(), strict=True):
            level = self.events.get(edge_key(a, b, size))
            if level is not None:
                counts[CROSSINGS[level]] += 1
        return counts


def published_lines(cell_crs: str = "EPSG:31984") -> dict[str, LineString]:
    """S_base corridors as published (8C geometries, kept by 8D)."""
    project = projector(cell_crs)
    data = json.loads((OUTPUT / "corridors.geojson").read_text("utf-8"))
    return {
        f["properties"]["corridor_id"].removeprefix("HYP-ES-"): project(
            shapely.geometry.shape(f["geometry"])
        )
        for f in data["features"]
    }


def compare(found: dict, reference: dict, near_m: float) -> dict:
    line = found["line"]
    if line is None:
        return {"length_km": "", "reachable": False}
    near_ref, ref_near = overlap(line, reference["line"], near_m)
    return {
        "length_km": round(line.length / 1000, 2),
        "reachable": True,
        "length_change_pct": round(
            100 * (line.length / reference["line"].length - 1), 2
        ),
        "new_near_ref": round(near_ref, 3),
        "ref_near_new": round(ref_near, 3),
    }


def run_scenarios(configuration: Path = CONFIGURATION, output: Path = METRICS) -> None:
    protect(configuration, output, METRICS)
    settings = engine_settings(load_parameters(configuration))
    fine, near_m = settings.cells[0], settings.near_m
    rows, variants = [], []
    base_lines = {}
    for cell in settings.cells:
        context = Context(cell, configuration)
        reference = context.route(context.scenario(REFERENCE))
        base_lines[cell] = reference
        published = published_lines()
        for name in context.parameters["scenarios"]:
            found = (
                reference
                if name == REFERENCE
                else context.route(context.scenario(name))
            )
            for pair, entry in found.items():
                row = {"cell_m": cell, "scenario": name, "pair": pair}
                row.update(compare(entry, reference[pair], near_m))
                if entry["line"] is not None:
                    row.update(context.crossing_counts(entry["cells"]))
                rows.append(row)
            print(cell, name, flush=True)

        # Diagnostics: one correction at a time, then the plain alternatives.
        historical = {**context.scenario(REFERENCE), "block": ["A", "B"]}
        old = context.original
        plain = lambda mask: {"planicie": mask}  # noqa: E731
        cases = {
            "H_celula_planicie_total": (False, old),
            "V_so_eventos": (True, plain(context.classes["planicie_todas"])),
            "V_so_planicie": (False, {**old, **plain(context.classes["planicie"])}),
            "P_atual_todas": (True, plain(context.classes["planicie_todas"])),
            "P_zero": (True, plain(np.zeros(context.grid.shape, bool))),
            "P_so_inundacao": (True, plain(context.classes["planicie_inundacao"])),
            "P_so_fluviomarinha": (
                True,
                plain(context.classes["planicie_fluviomarinha"]),
            ),
        }
        for label, (per_event, classes) in cases.items():
            found = context.route(historical, per_event=per_event, classes=classes)
            for pair, entry in found.items():
                row = {"cell_m": cell, "variant": label, "pair": pair}
                row.update(compare(entry, reference[pair], near_m))
                if entry["line"] is not None:
                    row.update(context.crossing_counts(entry["cells"]))
                    if cell == fine:
                        near, far = overlap(
                            entry["line"], published[f"{pair}-S_base"], near_m
                        )
                        row["near_published"] = round(near, 3)
                        row["published_near_new"] = round(far, 3)
                        row["published_km"] = round(
                            published[f"{pair}-S_base"].length / 1000, 2
                        )
                variants.append(row)
            print(cell, label, flush=True)

    for coarse in settings.cells[1:]:
        compare_resolutions(rows, base_lines, fine, coarse, near_m)
    write(output / "scenarios.csv", rows)
    write(output / "variants.csv", variants)


def compare_resolutions(
    rows: list, base_lines: dict, fine: int, coarse: int, near_m: float
) -> None:
    for pair, entry in base_lines[coarse].items():
        near_ref, ref_near = overlap(
            entry["line"], base_lines[fine][pair]["line"], near_m
        )
        rows.append(
            {
                "cell_m": f"{coarse}_vs_{fine}",
                "scenario": REFERENCE,
                "pair": pair,
                "length_km": round(entry["line"].length / 1000, 2),
                "reachable": True,
                "length_change_pct": round(
                    100
                    * (
                        entry["line"].length / base_lines[fine][pair]["line"].length - 1
                    ),
                    2,
                ),
                "new_near_ref": round(near_ref, 3),
                "ref_near_new": round(ref_near, 3),
            }
        )


# ---------------------------------------------------------------- sensitivity


def present(context: Context, entry: dict) -> set[str]:
    """Criteria touched by a route; heritage records are never reported."""
    found = {
        name
        for name in context.parameters["classes"]
        if name not in HERITAGE
        and name not in CROSSINGS
        and name != "entorno_ti_quilombola"
        and context.classes[name].ravel()[entry["cells"]].any()
    }
    return found | {k for k, v in context.crossing_counts(entry["cells"]).items() if v}


def run_sensitivity(
    configuration: Path = CONFIGURATION, output: Path = METRICS
) -> None:
    protect(configuration, output, METRICS)
    settings = engine_settings(load_parameters(configuration))
    low, high = settings.multiplier_range
    runs, near_m = settings.runs, settings.near_m
    single, joint, summary, persistent, frequency = [], [], [], [], []
    grid_files = []
    for cell in settings.cells:
        context = Context(cell, configuration)
        grid_files += context.grid_files
        reference_scenario = context.scenario(REFERENCE)
        base = dict(reference_scenario["penalties"])
        reference = context.route(reference_scenario)

        def routed(weights: dict, scenario=reference_scenario, ctx=context) -> dict:
            return ctx.route({**scenario, "penalties": weights})

        if cell == settings.cells[0]:
            for index, name in enumerate(base, start=1):
                for multiplier in (low, high):
                    found = routed({**base, name: base[name] * multiplier})
                    for pair, entry in found.items():
                        single.append(
                            {"weight": name, "multiplier": multiplier, "pair": pair}
                            | compare(entry, reference[pair], near_m)
                        )
                write(output / "sensitivity_oat.csv", single)
                print(f"OAT {index}/{len(base)} {name}", flush=True)

        rng = np.random.default_rng(settings.seed)
        size = context.grid.rows * context.grid.cols
        usage = {pair: np.zeros(size, np.uint16) for pair in reference}
        touched = {pair: {} for pair in reference}
        for run in range(1, runs + 1):
            weights = joint_weights(base, rng, low, high)
            for pair, entry in routed(weights).items():
                joint.append(
                    {"cell_m": cell, "run": run, "pair": pair}
                    | compare(entry, reference[pair], near_m)
                )
                if entry["line"] is None:
                    continue
                usage[pair][entry["cells"]] += 1
                for name in present(context, entry):
                    touched[pair][name] = touched[pair].get(name, 0) + 1
            if run % 10 == 0 or run == runs:
                write(output / "sensitivity_joint.csv", joint)
                print(f"joint {cell} {run}/{runs}", flush=True)

        for pair, entry in reference.items():
            group = [r for r in joint if r["cell_m"] == cell and r["pair"] == pair]
            reached = [r for r in group if r["reachable"]]
            lengths = np.array([r["length_km"] for r in reached])
            summary.append(
                {"cell_m": cell, "pair": pair}
                | {"reference_km": round(entry["line"].length / 1000, 2)}
                | {"unreachable": len(group) - len(reached)}
                | {
                    f"length_km_p{q:02d}": round(float(np.percentile(lengths, q)), 1)
                    for q in (5, 50, 95)
                }
                | summarise_runs(
                    [r["new_near_ref"] for r in reached],
                    [r["ref_near_new"] for r in reached],
                    settings.report_thresholds,
                    settings.stable_overlap,
                    settings.stable_run_share,
                )
            )
            share = usage[pair][entry["cells"]] / runs
            frequency.append(
                {"cell_m": cell, "pair": pair}
                | {
                    f"reference_cells_used_ge_{t}_pct": round(
                        100 * float((share >= t / 100).mean()), 1
                    )
                    for t in (
                        50,
                        *(round(100 * v) for v in settings.report_thresholds),
                    )
                }
            )
            for name, count in sorted(touched[pair].items()):
                persistent.append(
                    {
                        "cell_m": cell,
                        "pair": pair,
                        "criterion": name,
                        "runs_pct": round(100 * count / runs, 1),
                        "in_reference": name in present(context, entry),
                    }
                )
        np.savez_compressed(
            INTERIM / f"usage_{cell}{run_tag(configuration)}.npz",
            **{k.replace("-", "_"): v for k, v in usage.items()},
        )
        write(output / "sensitivity_summary.csv", summary)
        write(output / "segment_frequency.csv", frequency)
        write(output / "criteria_persistence.csv", persistent)

    manifest = {
        "version": "8E",
        "status": "EXPLORATORY_ROBUSTNESS_TEST",
        "note": "Multiplier range and thresholds are project choices, not a validated "
        "distribution or a scientific standard.",
        "seed": settings.seed,
        "joint_runs": runs,
        "multiplier_range": [low, high],
        "cells_m": list(settings.cells),
        "parameters_sha256": digest(configuration),
        "class_grids_sha256": {p.name: digest(p) for p in sorted(grid_files)},
        "outputs_sha256": {p.name: digest(p) for p in sorted(output.glob("*.csv"))},
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "step", choices=("parameters", "prepare", "scenarios", "sensitivity")
    )
    parser.add_argument("--configuration", type=Path, default=CONFIGURATION)
    parser.add_argument("--output", type=Path, default=METRICS)
    args = parser.parse_args()
    step = args.step
    if step == "parameters":
        V8E.mkdir(exist_ok=True)
        (V8E / "parameters.json").write_text(
            json.dumps(build_parameters(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    elif step == "prepare":
        prepare(args.configuration)
    elif step == "scenarios":
        run_scenarios(args.configuration, args.output)
    else:
        run_sensitivity(args.configuration, args.output)


if __name__ == "__main__":
    main()
