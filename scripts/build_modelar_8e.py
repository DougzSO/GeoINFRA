"""Lote 8E-2: new corridor version 8E and its portal data (not published).

Runs after ``vmbe_v8e.py scenarios`` and ``sensitivity``. Writes only to ``v8E/``
and ``site/static/data/modelar/pilot-es-8e/``; earlier versions are read and
their hashes checked. Corridors are HYPOTHETICAL, uncosted and not preferred.

``--app <folder>`` adds the CAR APP answers of the same geometries (see
``fetch_app_along_corridors.py``). It needs its own ``--output`` and
``--portal``; the reference 8E files are not rewritten.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely
import vmbe_v8e as run
from audit_restrictions_benchmark import Context as Metrics
from build_hypothetical_corridors import INTERIM, OUTPUT, ROOT, projector
from export_modelar_data import geojson, write_png
from pyproj import Transformer

from geoinfra.parameters import default_value, engine_settings, scenario_policy
from geoinfra.screening import CATEGORY_LABELS, assess
from geoinfra.stability import overlap

PORTAL = ROOT / "site" / "static" / "data" / "modelar" / "pilot-es-8e"
PORTAL_8D = ROOT / "site" / "static" / "data" / "modelar" / "pilot-es-8d"
PIXEL_M = 250
NAMES = {
    "S_dist": "Menor distância",
    "S_ref": "Cenário de referência (8E)",
    "S_soc": "Prioridade socioterritorial",
    "S_eng": "Prioridade de engenharia",
    "S_amb": "Prioridade ambiental",
    "S_igual": "Pesos iguais",
    "S_sem_desconhecido": "Sem penalidade de uso desconhecido (teste)",
    "S_rppn": "RPPN tratada separadamente",
    "S_duto": "Implantação de duto (gatilhos legais)",
    "S_coloc": "Preferência por faixas existentes",
    "S_perm": "Somente proteção integral bloqueada",
}
DESCRIPTIONS = {
    "S_dist": "Só áreas bloqueadas, sem penalidades.",
    "S_ref": "Pesos anteriores, com RPPN separada, travessias por evento e planície "
    "restrita a várzeas e flúvio-marinhas.",
    "S_soc": "Assentamentos e áreas urbanizadas com penalidade triplicada.",
    "S_eng": "Declividade, relevo, risco e travessias com penalidade triplicada.",
    "S_amb": "Penalidades ambientais reforçadas.",
    "S_igual": "Todas as penalidades iguais a 4: testa o efeito da diferenciação.",
    "S_sem_desconhecido": "Teste de sensibilidade; não é recomendação.",
    "S_rppn": "RPPN recebe penalidade alta em vez de bloqueio.",
    "S_duto": "Vale só se o modal for duto: entorno de 5 km de terra indígena "
    "penalizado. O gatilho legal é manifestação de autoridade, não proibição.",
    "S_coloc": "Atração por dutos, rodovias e ferrovias existentes.",
    "S_perm": "Restrições fortes viram penalidade alta.",
}
# Version 8D scenario compared with each 8E scenario.
PREVIOUS = {"S_dist": "S_dist", "S_ref": "S_base", "S_amb": "S_amb",
            "S_coloc": "S_coloc", "S_perm": "S_perm", "S_duto": "S_afast"}  # fmt: skip
DESTINATIONS = {"D1": "Campo terrestre candidato", "D2": "UTGC Cacimbas"}
PERSISTENT_LABELS = {
    "travessia_menor": "travessia de curso d'água pequeno",
    "travessia_media": "travessia de curso d'água médio",
    "travessia_maior": "travessia de curso d'água grande",
}


def rows_of(path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def verify_previous() -> dict:
    """Hashes recorded by 8D must still match before anything is written."""
    manifest = json.loads((OUTPUT / "v8D" / "manifest.json").read_text("utf-8"))
    recorded = manifest["preserved_8b_8c_sha256"] | manifest["outputs_sha256"]
    changed = [p for p, h in recorded.items() if run.digest(ROOT / p) != h]
    if changed:
        raise SystemExit(f"Earlier versions changed: {changed}")
    return recorded


def pipeline_triggers(m: dict) -> list[str]:
    """Lei 15.190/2025 art. 43 situations that the layers can show."""
    found = []
    if m["dist_km_terra_indigena"] <= default_value("regra.entorno_duto"):
        found.append("terra indígena a até 5 km (art. 43, I)")
    protected = ("uc_protecao_integral", "uc_mona_rvs", "uc_us_outras", "rppn",
                 "zona_amortecimento")  # fmt: skip
    if any(m[f"km_{name}"] > 0 for name in protected):
        found.append("UC ou zona de amortecimento na área do traçado (art. 43, III)")
    return found


def frequency_png(context: run.Context, to_web, portal: Path, tag: str) -> list:
    """Cells used by the joint runs, any pair; returns Leaflet bounds."""
    stored = np.load(INTERIM / f"usage_{context.cell}{tag}.npz")
    usage = np.max([stored[k] for k in stored.files], axis=0)
    share = usage / context.settings.runs
    share = share.reshape(context.grid.shape)
    padded = np.pad(share, 1)
    share = np.max(  # widen one-cell lines so they survive resampling
        [
            padded[1 + dr : padded.shape[0] - 1 + dr, 1 + dc : padded.shape[1] - 1 + dc]
            for dr in (-1, 0, 1)
            for dc in (-1, 0, 1)
        ],
        axis=0,
    )
    grid = context.grid
    west, south, east, north = to_web.transform_bounds(
        grid.x0,
        grid.y0 - grid.rows * grid.cell,
        grid.x0 + grid.cols * grid.cell,
        grid.y0,
    )
    width, height = int((east - west) // PIXEL_M), int((north - south) // PIXEL_M)
    xx, yy = np.meshgrid(
        west + (np.arange(width) + 0.5) * (east - west) / width,
        north - (np.arange(height) + 0.5) * (north - south) / height,
    )
    back = Transformer.from_crs("EPSG:3857", context.parameters["crs_grid"],
                                always_xy=True)  # fmt: skip
    gx, gy = back.transform(xx, yy)
    col = np.floor((gx - grid.x0) / grid.cell).astype(int)
    row = np.floor((grid.y0 - gy) / grid.cell).astype(int)
    inside = (row >= 0) & (row < grid.rows) & (col >= 0) & (col < grid.cols)
    value = np.zeros((height, width))
    value[inside] = share[row[inside], col[inside]]
    image = np.zeros((height, width, 4), np.uint8)
    for low, colour in ((0.2, (158, 202, 225)), (0.5, (66, 146, 198)),
                        (0.9, (8, 48, 107))):  # fmt: skip
        image[value >= low] = (*colour, 220)
    write_png(portal / "frequency.png", image)
    geo = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    lon0, lat0 = geo.transform(west, south)
    lon1, lat1 = geo.transform(east, north)
    return [[lat0, lon0], [lat1, lon1]]


def dump(path, value, indent=None) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=indent,
                      separators=None if indent else (",", ":"))  # fmt: skip
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def rivers_geojson(portal: Path) -> None:
    """Valid JSON copy of the 8C rivers layer, whose unnamed rivers hold NaN."""
    source = PORTAL.parent / "pilot-es" / "rivers.geojson"
    text = source.read_text("utf-8").replace('"name":NaN', '"name":null')
    json.loads(text, parse_constant=lambda value: sys.exit(f"invalid {value}"))
    (portal / "rivers.geojson").write_text(text, "utf-8", newline="")


def manifest_hashes(configuration: Path, out: Path, portal: Path, with_app: bool):
    """Reference builds are keyed by canonical location, so two compare directly."""
    tables = ["corridors.csv", "corridors.geojson"]
    layers = ["corridors.geojson", "meta.json", "frequency.png", "rivers.geojson"]
    if with_app:
        tables += ["app_intersections.csv", "app_source.json"]
        layers += ["app.geojson"]
    pairs = [(out / n, out / n) for n in tables] + [
        (portal / n, portal / n) for n in layers
    ]
    if not with_app:
        pairs = [(run.CONFIGURATION, configuration)]
        pairs += [(run.V8E / n, out / n) for n in tables]
        pairs += [(PORTAL / n, portal / n) for n in layers]
    return {
        name.relative_to(ROOT).as_posix(): run.digest(written)
        for name, written in pairs
    }


def build(
    configuration: Path = run.CONFIGURATION,
    out: Path = run.V8E,
    portal: Path = PORTAL,
    results: Path = run.METRICS,
    app_tables: Path | None = None,
    app_union: Path | None = None,
) -> None:
    run.protect(configuration, out, run.V8E)
    run.protect(configuration, portal, PORTAL)
    computed = json.loads((results / "manifest.json").read_text("utf-8"))
    if computed["parameters_sha256"] != run.digest(configuration):
        raise SystemExit(f"{results} holds results of another configuration")
    queried: dict[str, float] = {}
    source: dict = {}
    if app_tables:
        if (
            app_union is None
            or run.V8E.resolve() == out.resolve()
            or (PORTAL.resolve() == portal.resolve())
        ):
            raise SystemExit("--app needs --app-union, --output and --portal")
        source = json.loads((app_tables / "app_source.json").read_text("utf-8"))
        traced = (run.V8E / "corridors.geojson").read_bytes()
        if source["corridors_sha256"] != hashlib.sha256(traced).hexdigest():
            raise SystemExit("APP answers belong to other geometries")
        queried = {
            r["corridor_id"]: float(r["car_app_km"])
            for r in rows_of(app_tables / "app_intersections.csv")
        }
    preserved = verify_previous()
    settings = engine_settings(run.load_parameters(configuration))
    fine, broad = (str(c) for c in (settings.cells[0], settings.cells[-1]))
    context = run.Context(settings.cells[0], configuration)
    metrics = Metrics()
    crs = context.parameters["crs_grid"]
    project = projector(crs)
    back = Transformer.from_crs(crs, "EPSG:4674", always_xy=True)
    old = json.loads((OUTPUT / "v8D" / "corridors.geojson").read_text("utf-8"))
    previous = {
        f["properties"]["corridor_id"].removeprefix("HYP-ES-"): (
            project(shapely.geometry.shape(f["geometry"])),
            f["properties"],
        )
        for f in old["features"]
    }
    published = run.published_lines(crs)
    apps = {
        r["corridor_id"].removeprefix("HYP-ES-"): float(r["car_app_km"])
        for r in rows_of(OUTPUT / "app_intersections.csv")
    }
    stability = {
        (r["cell_m"], r["pair"]): r
        for r in rows_of(results / "sensitivity_summary.csv")
    }
    frequency = {
        (r["cell_m"], r["pair"]): r for r in rows_of(results / "segment_frequency.csv")
    }
    persistent: dict[str, list[str]] = {}
    share_needed = 100 * settings.stable_run_share
    for r in rows_of(results / "criteria_persistence.csv"):
        if r["cell_m"] == fine and float(r["runs_pct"]) >= share_needed:
            persistent.setdefault(r["pair"], []).append(r["criterion"])
    scenario_rows = rows_of(results / "scenarios.csv")
    across = f"{broad}_vs_{fine}"
    resolution = {r["pair"]: r for r in scenario_rows if r["cell_m"] == across}

    definitions = context.parameters["classes"]
    reference = context.route(context.scenario(run.REFERENCE))
    features, table = [], []
    for scenario in context.parameters["scenarios"]:
        found = (
            reference
            if scenario == run.REFERENCE
            else context.route(context.scenario(scenario))
        )
        for pair, entry in found.items():
            line = entry["line"]
            name = f"HYP-ES-{pair}-{scenario}"
            if line is None:
                table.append({"corridor_id": name, "classification": "sem caminho"})
                continue
            origin, destination = pair.split("-")
            m = metrics.measure(line)
            counts = context.crossing_counts(entry["cells"])
            steps = entry["cells"]
            plain = context.classes["planicie"].ravel()[steps].mean()
            if app_tables:
                app = queried[name]  # every corridor must have been queried
            else:
                app = next(
                    (
                        apps[key]
                        for key, geometry in published.items()
                        if line.hausdorff_distance(geometry) < 1
                    ),
                    None,
                )
            values = {k: v for k, v in m.items() if k.startswith("km_")}
            values |= {"length_km": m["length_km"], "app_car_km": app or 0.0}
            code, reasons = assess(values)
            if app is None and code == "NO_CONFLICT":
                code = "INSUFFICIENT_DATA"
            length = m["length_km"]
            base_km = reference[pair]["line"].length / 1000
            near_ref, ref_near = overlap(line, reference[pair]["line"], settings.near_m)
            coords = shapely.get_coordinates(line.simplify(60))
            lon, lat = back.transform(coords[:, 0], coords[:, 1])
            geometry = {
                "type": "LineString",
                "coordinates": np.column_stack([lon, lat]).round(5).tolist(),
            }
            straight = shapely.LineString([line.coords[0], line.coords[-1]]).length
            penalties = context.scenario(scenario)["penalties"]
            properties = {
                "corridor_id": name,
                "status": "HYPOTHETICAL",
                "version": "8E",
                "origin_id": origin,
                "destination_id": destination,
                "scenario": scenario,
                "mode": "pipeline" if scenario == "S_duto" else "undefined",
                "classification": code,
                "reasons": reasons,
                "penalised": [
                    definitions[k]["label"]
                    for k, w in penalties.items()
                    if w
                    and k not in run.HERITAGE
                    and context.classes[k].ravel()[steps].any()
                    and k not in run.CROSSINGS
                ],
                "length_km": round(length, 1),
                "straight_km": round(straight / 1000, 1),
                "detour_factor": round(length * 1000 / straight, 2),
                "delta_km": round(length - base_km, 1),
                "delta_pct": round(100 * (length / base_km - 1), 1),
                "near_reference_pct": round(100 * near_ref),
                "reference_near_pct": round(100 * ref_near),
                "slope_mean_pct": round(m["declividade_media_pct"], 1),
                "slope_max_pct": round(m["declividade_max_pct"], 1),
                "km_slope_30": round(m["km_declividade_acima_30"], 2),
                "watercourse_crossings": sum(counts.values()),
                "crossings_minor": counts["travessia_menor"],
                "crossings_medium": counts["travessia_media"],
                "crossings_major": counts["travessia_maior"],
                "km_water": round(m["km_massa_dagua"], 1),
                "km_native_vegetation": round(
                    m["km_vegetacao_nativa"] + m["km_vegetacao_inicial"], 1
                ),
                "km_urban": round(m["km_urbana_densa"] + m["km_urbana_outras"], 1),
                "km_floodplain": round(float(plain) * length, 1),
                "km_risk_sector": round(m["km_setor_risco"], 1),
                "km_mining_research": round(m["km_min_pesquisa"], 1),
                "distance_ti_km": round(m["dist_km_terra_indigena"], 1),
                "distance_quilombo_km": round(m["dist_km_quilombola"], 1),
                "unknown_pct": round(100 * m["km_uso_desconhecido"] / length, 1),
                "car_app_km": "" if app is None else app,
                "pipeline_triggers": pipeline_triggers(m)
                if scenario == "S_duto"
                else [],
            }
            if scenario == run.REFERENCE:
                s, coarse = stability[fine, pair], stability[broad, pair]
                properties["robustness"] = {
                    "stable": s["stable_90_90"] == "True",
                    "runs_ge_80": float(s["runs_ge_80_pct"]),
                    "runs_ge_90": float(s["runs_ge_90_pct"]),
                    "runs_ge_95": float(s["runs_ge_95_pct"]),
                    "median_near": round(100 * float(s["new_near_ref_p50"])),
                    "length_p05": float(s["length_km_p05"]),
                    "length_p95": float(s["length_km_p95"]),
                    "cells_90": float(
                        frequency[fine, pair]["reference_cells_used_ge_90_pct"]
                    ),
                    "runs_ge_90_500m": float(coarse["runs_ge_90_pct"]),
                    "resolution_near": round(
                        100 * float(resolution[pair]["ref_near_new"])
                    ),
                    "resolution_length_pct": float(
                        resolution[pair]["length_change_pct"]
                    ),
                    "persistent": [
                        PERSISTENT_LABELS.get(k, definitions[k]["label"])
                        for k in persistent.get(pair, [])
                    ],
                }
            features.append(
                {"type": "Feature", "properties": properties, "geometry": geometry}
            )
            row = {
                k: v
                for k, v in properties.items()
                if k not in ("reasons", "penalised", "robustness", "pipeline_triggers")
            }
            row |= {
                f"reasons_{category}": "; ".join(
                    r["short"] for r in reasons if r["category"] == category
                )
                for category in CATEGORY_LABELS
            }
            row["pipeline_triggers"] = "; ".join(properties["pipeline_triggers"])
            if scenario in PREVIOUS:
                before, old_properties = previous[f"{pair}-{PREVIOUS[scenario]}"]
                new_near, old_near = overlap(line, before, settings.near_m)
                row |= {
                    "v8d_scenario": PREVIOUS[scenario],
                    "v8d_length_km": old_properties["length_km"],
                    "length_vs_v8d_km": round(length - old_properties["length_km"], 1),
                    "near_v8d": round(new_near, 3),
                    "v8d_near_new": round(old_near, 3),
                }
            table.append(row)
        print(scenario, flush=True)

    out.mkdir(parents=True, exist_ok=True)
    portal.mkdir(parents=True, exist_ok=True)
    collection = {"type": "FeatureCollection", "features": features}
    dump(out / "corridors.geojson", collection)
    dump(portal / "corridors.geojson", collection)
    run.write(out / "corridors.csv", table)
    to_web = Transformer.from_crs(crs, "EPSG:3857", always_xy=True)
    tag = run.run_tag(configuration)
    bounds = frequency_png(context, to_web, portal, tag)
    rivers_geojson(portal)

    if app_tables:
        areas = shapely.from_wkb(np.load(app_union, allow_pickle=True))
        layer = portal / "app.geojson"
        geojson(layer, [(g.simplify(15), {}) for g in areas], crs)
    meta = json.loads((PORTAL_8D / "meta.json").read_text("utf-8"))
    meta.update(
        version="8E",
        status="HYPOTHETICAL",
        destinations=DESTINATIONS,
        scenarios={
            k: {"name": NAMES[k], "description": DESCRIPTIONS[k]}
            for k in context.parameters["scenarios"]
        },
        reference_scenario=run.REFERENCE,
        frequency_bounds=bounds,
    )
    if app_tables:  # the published variant; the reference 8E files stay as they are
        meta["app_retrieved"] = source["retrieved"]
        for name, shown in meta["scenarios"].items():
            policy = scenario_policy(name)
            if policy["diagnostic_only"]:
                shown["name"] = "Diagnóstico permissivo (não é alternativa)"
                shown["description"] = policy["notice"]
    meta["legend"]["frequency"] = [
        ["Usado em 20% a 50% das rodadas", "#9ecae1"],
        ["50% a 90%", "#4292c6"],
        ["90% ou mais", "#08306b"],
    ]
    dump(portal / "meta.json", meta, indent=1)
    dump(
        out / "manifest.json",
        {
            "version": "8E",
            "method": "rerouted with VMBE 0.2; not published",
            "preserved_earlier_sha256": preserved,
            "outputs_sha256": manifest_hashes(
                configuration, out, portal, bool(app_tables)
            ),
        },
        indent=1,
    )
    print("corridors", len(features))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configuration", type=Path, default=run.CONFIGURATION)
    parser.add_argument("--output", type=Path, default=run.V8E)
    parser.add_argument("--portal", type=Path, default=PORTAL)
    parser.add_argument("--results", type=Path, default=run.METRICS)
    parser.add_argument("--app", type=Path, help="folder with the APP table")
    parser.add_argument("--app-union", type=Path, help="union.npy of the query")
    args = parser.parse_args()
    build(
        args.configuration.resolve(),
        args.output.resolve(),
        args.portal.resolve(),
        args.results.resolve(),
        args.app and args.app.resolve(),
        args.app_union and args.app_union.resolve(),
    )


if __name__ == "__main__":
    main()
