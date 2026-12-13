"""Lote 8D: relabel the 8C corridors without rerouting or reading raw data.

Reads 8C tables, the stage 1 metrics and the 8C portal metadata; writes only to
``v8D/`` and ``site/static/data/modelar/pilot-es-8d/``.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

from geoinfra.screening import (
    CATEGORY_LABELS,
    CLASSIFICATION_LABELS,
    assess,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "networks" / "pilot_es_hypothetical"
OUT = DATA / "v8D"
PORTAL_8C = ROOT / "site" / "static" / "data" / "modelar" / "pilot-es"
PORTAL = ROOT / "site" / "static" / "data" / "modelar" / "pilot-es-8d"
INTERNAL_8C = ROOT / "data" / "interim" / "pilot_es" / "portal_8C"
REFERENCE = "S_base"
HERITAGE = ("sitio_arqueologico", "caverna")

SCENARIOS = {
    "S_dist": (
        "Menor distância",
        "Evita UC restritivas, terras indígenas, quilombos, manguezal e outras "
        "áreas bloqueadas; sem as demais penalidades.",
    ),
    "S_base": (
        "Cenário de referência",
        "Áreas bloqueadas e penalidades para uso do solo, relevo, travessias, "
        "mineração e outras áreas protegidas.",
    ),
    "S_amb": (
        "Peso ambiental reforçado",
        "Cenário de referência com penalidades ambientais triplicadas.",
    ),
    "S_coloc": (
        "Preferência por faixas existentes",
        "Cenário de referência com atração por dutos, rodovias e ferrovias. Não "
        "define o modal.",
    ),
    "S_afast": (
        "Afastamento de terras indígenas e quilombolas",
        "Cenário de referência penalizando o entorno de 5 km (escolha de "
        "planejamento, não exigência legal).",
    ),
    "S_perm": (
        "Somente exclusões documentadas bloqueadas",
        "Só parques, reservas, estações ecológicas e RPPN bloqueados; demais "
        "restrições fortes viram penalidade alta.",
    ),
}
DESTINATIONS = {"D1": "Campo Lagoa Parda (candidato)", "D2": "UTGC Cacimbas"}
MARKERS = {"O1": "1", "O2": "2", "O3": "3", "D1": "A", "D2": "B"}
NOT_AVAILABLE = [
    "Geotecnia, suscetibilidade a movimentos de massa e inundação",
    "Situação fundiária e faixas de servidão",
    "Validação das APP declaradas no CAR",
    "Terras indígenas pela fonte primária (FUNAI)",
    "Densidade populacional e classe de locação (RTDT)",
    "Cruzamentos de rodovias e ferrovias",
    "Custos, capacidade e desempenho do transporte",
]
ADI_7913 = {
    "consulted": "2026-12-13",
    "url": "https://portal.stf.jus.br/processos/detalhe.asp?incidente=7468448",
    "status": "Andamento não confirmado: o portal do STF recusou o acesso "
    "automatizado (HTTP 403). Não se afirma que exista ou não decisão.",
}


def read_csv(path: Path) -> dict[str, dict]:
    with path.open(encoding="utf-8") as stream:
        return {row["corridor_id"]: row for row in csv.DictReader(stream)}


def sha256(path: Path) -> str:
    """Hash as stored by Git: text files with LF endings, binaries untouched."""
    content = path.read_bytes()
    if path.suffix in (".csv", ".json", ".geojson", ".md"):
        content = content.replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def haversine_km(a: list[float], b: list[float]) -> float:
    lon0, lat0, lon1, lat1 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat1 - lat0) / 2) ** 2
        + math.cos(lat0) * math.cos(lat1) * math.sin((lon1 - lon0) / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def dump(path: Path, value: object, indent: int | None = None) -> None:
    text = json.dumps(
        value,
        ensure_ascii=False,
        indent=indent,
        separators=None if indent else (",", ":"),
    )
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def redact_constraints() -> dict:
    """Public constraint layer without heritage geometries.

    The 8C file that held them is kept, ignored by Git, in ``data/interim``; on a
    machine without it the already redacted public file is left untouched.
    """
    source, target = INTERNAL_8C / "constraints.geojson", PORTAL / "constraints.geojson"
    record = {
        "removed_classes": list(HERITAGE),
        "internal_copy": source.relative_to(ROOT).as_posix(),
        "replaces": (PORTAL_8C / "constraints.geojson").relative_to(ROOT).as_posix(),
        "original_commit": "329917c",
    }
    if not source.exists():
        return record
    features = json.loads(source.read_text("utf-8"))["features"]
    public = [f for f in features if f["properties"]["class"] not in HERITAGE]
    dump(target, {"type": "FeatureCollection", "features": public})
    return record | {
        "original_sha256": sha256(source),
        "removed_features": len(features) - len(public),
        "public_features": len(public),
    }


def main() -> None:
    corridors = read_csv(DATA / "corridors.csv")
    metrics = read_csv(DATA / "audit_etapa1" / "corridor_metrics.csv")
    app = read_csv(DATA / "app_intersections.csv")
    collection = json.loads((DATA / "corridors.geojson").read_text("utf-8"))
    meta_8c = json.loads((PORTAL_8C / "meta.json").read_text("utf-8"))
    parameters = json.loads((DATA / "parameters.json").read_text("utf-8"))

    def penalties(name: str) -> dict:
        scenario = parameters["scenarios"][name]
        parent = penalties(scenario["extends"]) if "extends" in scenario else {}
        return parent | scenario.get("penalties", {})

    reference = {
        (r["origin_id"], r["destination_id"]): float(r["length_km"])
        for r in corridors.values()
        if r["scenario"] == REFERENCE
    }
    features, rows = [], []
    for feature in collection["features"]:
        name = feature["properties"]["corridor_id"]
        old, measured = corridors[name], metrics[name]
        values = {k: float(v) for k, v in measured.items() if k.startswith("km_")}
        values["length_km"] = float(measured["length_km"])
        values["app_car_km"] = float(app[name]["car_app_km"])
        code, reasons = assess(values)
        origin, destination = old["origin_id"], old["destination_id"]
        length = float(old["length_km"])
        base = reference[origin, destination]
        line = feature["geometry"]["coordinates"]
        straight = haversine_km(line[0], line[-1])
        penalised = [
            parameters["classes"][k]["label"]
            for k in penalties(old["scenario"])
            if k not in HERITAGE and float(old.get(f"km_{k}") or 0) > 0
        ]
        crossings = sum(
            int(measured[f"n_travessia_{size}"]) for size in ("menor", "media", "maior")
        )
        properties = {
            "corridor_id": name,
            "status": "HYPOTHETICAL",
            "version": "8D",
            "origin_id": origin,
            "destination_id": destination,
            "scenario": old["scenario"],
            "mode": "undefined",
            "classification": code,
            "reasons": reasons,
            "penalised": penalised,
            "length_km": length,
            "straight_km": round(straight, 1),
            "detour_factor": round(length / straight, 2),
            "delta_km": round(length - base, 1),
            "delta_pct": round(100 * (length / base - 1), 1),
            "slope_mean_pct": round(float(measured["declividade_media_pct"]), 1),
            "slope_max_pct": round(float(measured["declividade_max_pct"]), 1),
            "km_slope_30": values["km_declividade_acima_30"],
            "watercourse_crossings": crossings,
            "km_native_vegetation": round(
                values["km_vegetacao_nativa"] + values["km_vegetacao_inicial"], 1
            ),
            "km_urban": round(
                values["km_urbana_densa"] + values["km_urbana_outras"], 1
            ),
            "km_floodplain": round(values["km_planicie"], 1),
            "km_risk_sector": round(values["km_setor_risco"], 1),
            "km_mining_research": round(values["km_min_pesquisa"], 1),
            "distance_ti_km": round(float(measured["dist_km_terra_indigena"]), 1),
            "distance_quilombo_km": round(float(measured["dist_km_quilombola"]), 1),
            "unknown_pct": round(
                100 * values["km_uso_desconhecido"] / values["length_km"], 1
            ),
            "car_app_km": values["app_car_km"],
        }
        features.append(
            {
                "type": "Feature",
                "properties": properties,
                "geometry": feature["geometry"],
            }
        )
        rows.append(
            {
                "corridor_id": name,
                "origin": parameters["origins"][origin]["name"],
                "destination": DESTINATIONS[destination],
                "scenario": SCENARIOS[old["scenario"]][0],
                "mode": "Ainda não definido",
                "length_km": length,
                "delta_vs_reference_km": properties["delta_km"],
                "classification_8c": old["classification"],
                "classification_8d": CLASSIFICATION_LABELS[code],
                **{
                    f"reasons_{category}": "; ".join(
                        r["short"] for r in reasons if r["category"] == category
                    )
                    for category in CATEGORY_LABELS
                },
                "spatial_penalties": "; ".join(penalised),
            }
        )

    OUT.mkdir(exist_ok=True)
    PORTAL.mkdir(parents=True, exist_ok=True)
    redaction = redact_constraints()
    result = {"type": "FeatureCollection", "features": features}
    dump(OUT / "corridors.geojson", result)
    dump(PORTAL / "corridors.geojson", result)
    with (OUT / "corridors.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    points = [p | {"marker": MARKERS[p["id"]]} for p in meta_8c["points"]]
    meta = {
        "version": "8D",
        "status": parameters["status"],
        "bounds": meta_8c["bounds"],
        "points": points,
        "origins": meta_8c["origins"],
        "destinations": DESTINATIONS,
        "scenarios": {
            key: {"name": name, "description": text}
            for key, (name, text) in SCENARIOS.items()
        },
        "reference_scenario": REFERENCE,
        "classifications": CLASSIFICATION_LABELS,
        "categories": CATEGORY_LABELS,
        "not_available": NOT_AVAILABLE,
        "adi_7913": ADI_7913,
        "legend": meta_8c["legend"],
    }
    dump(PORTAL / "meta.json", meta, indent=1)

    frozen = [
        *sorted((DATA / "baseline_8B").iterdir()),
        *sorted(p for p in DATA.iterdir() if p.is_file() and p.name != "README.md"),
        *sorted(p for p in PORTAL_8C.iterdir()),
    ]
    dump(
        OUT / "manifest.json",
        {
            "version": "8D",
            "base_commit": "329917c",
            "method": "relabel only; corridor geometries identical to 8C",
            "heritage_redaction": redaction,
            "preserved_8b_8c_sha256": {
                p.relative_to(ROOT).as_posix(): sha256(p) for p in frozen
            },
            "outputs_sha256": {
                p.relative_to(ROOT).as_posix(): sha256(p)
                for p in [
                    OUT / "corridors.csv",
                    OUT / "corridors.geojson",
                    *sorted(PORTAL.iterdir()),
                ]
            },
        },
        indent=1,
    )
    labels = [f["properties"]["classification"] for f in features]
    print({k: labels.count(k) for k in set(labels)}, "corridors:", len(features))


if __name__ == "__main__":
    main()
