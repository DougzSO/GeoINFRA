"""Screening indicators for the pilot region comparison (Lote 7B).

Reads the local IPR/PUCRS snapshot and writes aggregated indicators only.
Source: PUCRS. Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS
CCUS Brasil. Porto Alegre: IPR, 2024. Nothing here is a route, a capacity or a
feasibility result.
"""

from __future__ import annotations

import argparse
import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from geoinfra.arcgis_snapshot import AreaIndex, distance_to_rings_km, read_features
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
STATES = ("ES", "PR")
PARANA_BASIN = "Bacia do Paraná"
# Unit layers only: the "Emissões" layers repeat these records by theme.
# layer_id: (sector, main CO2 field, separately declared biogenic CO2 field)
EMITTERS = {
    2: ("industria_dificil_abatimento", "CO2_kt_", None),
    3: ("outras_industrias", "CO2_kt", None),
    4: ("usinas_biocombustivel_biogenico", "CO2tot_kt", None),
    5: ("termeletricas", "CO2_kt", "CO2biog_kt"),
    6: ("sistema_isolado", "CO2_kt", "CO2bio_kt"),
    1375: ("producao_oleo_gas", "CO2_kt", None),
}
# Storage basin names as written by the source, per comparison region.
BASINS = {"ES": ("espirito santo", "espírito santo"), "PR": ("paran",)}


def in_basin(name: str | None, region: str) -> bool:
    lowered = (name or "").strip().lower()
    return any(token in lowered for token in BASINS[region])


def quartiles(values: list[float]) -> tuple[float, float, float]:
    ordered = sorted(values)
    return ordered[0], statistics.median(ordered), ordered[-1]


def build_rows(snapshot: Path) -> list[tuple[str, str, str, float, str]]:
    def load(layer: int, suffix: str = "") -> list[dict]:
        return list(read_features(snapshot / f"layer_{layer:04d}{suffix}"))

    rows: list[tuple[str, str, str, float, str]] = []

    def add(region: str, theme: str, metric: str, value: float, unit: str) -> None:
        rows.append((region, theme, metric, round(value, 1), unit))

    limits = load(21)
    states = AreaIndex(
        (f["attributes"]["Estado"], f["geometry"]["rings"]) for f in limits
    )
    targets = AreaIndex(
        (f["attributes"]["Estado"], f["geometry"]["rings"])
        for f in limits
        if f["attributes"]["Estado"] in STATES
    )
    basin = AreaIndex(
        (PARANA_BASIN, f["geometry"]["rings"])
        for f in load(65, "_geometry")
        if f["attributes"]["Bacia_Sed"].strip() == PARANA_BASIN
    )
    saline = [f["geometry"]["rings"] for f in load(52, "_geometry")]
    fields = load(520, "_geometry")
    sinks = {
        ("PR", "agua_salina_parana"): saline,
        ("PR", "campo_depletado_mais_proximo"): [
            f["geometry"]["rings"] for f in fields
        ],
        ("ES", "campo_depletado_mais_proximo"): [
            f["geometry"]["rings"] for f in fields
        ],
    }

    emitters: dict[tuple[str, str], Counter] = defaultdict(Counter)
    points: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for layer, (sector, main, biogenic) in EMITTERS.items():
        for feature in load(layer):
            geometry = feature.get("geometry") or {}
            if "x" not in geometry:
                continue
            x, y = geometry["x"], geometry["y"]
            value = feature["attributes"].get(main) or 0
            regions = [states.locate(x, y), basin.locate(x, y)]
            for region in regions:
                if region not in (*STATES, PARANA_BASIN):
                    continue
                tally = emitters[(region, sector)]
                tally["units"] += 1
                tally["zero"] += not value
                tally["co2"] += value
                tally["bio"] += feature["attributes"].get(biogenic) or 0
                # Oil and gas units sit on the fields themselves and would bias
                # the reference distance towards zero.
                if region in STATES and value > 0 and layer != 1375:
                    points[region].append((x, y))

    for (region, sector), tally in sorted(emitters.items()):
        add(region, f"emissores:{sector}", "unidades", tally["units"], "unidades")
        add(
            region,
            f"emissores:{sector}",
            "unidades_co2_zero",
            tally["zero"],
            "unidades",
        )
        add(
            region, f"emissores:{sector}", "co2", tally["co2"], "kt (ano não declarado)"
        )
        if tally["bio"]:
            add(region, f"emissores:{sector}", "co2_biogenico", tally["bio"], "kt")

    for (region, sink), polygons in sinks.items():
        distances = [
            min(distance_to_rings_km(x, y, rings) for rings in polygons)
            for x, y in points[region]
        ]
        if distances:
            for label, value in zip(
                ("minima", "mediana", "maxima"), quartiles(distances), strict=True
            ):
                add(region, f"distancia:{sink}", label, value, "km geodésicos")

    for layer, label in ((366, "oleodutos"), (367, "gasodutos")):
        tally = Counter()
        for feature in load(layer):
            paths = (feature.get("geometry") or {}).get("paths") or []
            for region in targets.locate_paths(paths):
                kind = (
                    feature["attributes"].get("Classifica", "").strip() or "sem_classe"
                )
                tally[(region, kind)] += 1
        for (region, kind), count in sorted(tally.items()):
            add(region, label, kind.lower(), count, "feições que tocam o estado")

    for layer, label in (
        (319, "instalacoes_portuarias"),
        (365, "terminais_ferroviarios"),
        (37, "terminais_oleo_gas"),
        (33, "processamento_gas"),
    ):
        tally = Counter()
        for feature in load(layer):
            geometry = feature.get("geometry") or {}
            if "x" in geometry:
                tally[states.locate(geometry["x"], geometry["y"])] += 1
        for region in STATES:
            add(region, "nos_logisticos", label, tally[region], "pontos")

    network = Counter()
    for feature in load(29):
        data = feature["attributes"]
        region = (data.get("UF") or "").strip()
        if region not in STATES:
            continue
        mode = data["Tipo_Via"]
        # Planned or studied segments are never mixed with existing ones.
        if mode == "Rodoviária":
            existing = (data.get("Status") or "").strip() not in ("", "Planejada")
        elif mode == "Ferroviária":
            existing = data.get("Situacao") == "Em Operação"
        else:
            existing = None
        state = {
            True: "existente",
            False: "outros_status",
            None: "status_nao_informado",
        }
        network[(region, f"{mode.lower()}_{state[existing]}")] += (
            data.get("Exten_km") or 0
        )
    for (region, label), length in sorted(network.items()):
        add(region, "rede", label, length, "km declarados")

    for feature in load(518):
        data = feature["attributes"]
        for region in STATES:
            if in_basin(data["NOM_BACIA"], region):
                add(region, "armazenamento", "depletados_co2", data["QteCO2_kt"], "kt")
    for layer, theme in ((520, "campos_depletados"), (1057, "recursos_prospectivos")):
        tally = Counter()
        for feature in load(layer):
            data = feature["attributes"]
            name = data.get("NOM_BACIA") or data.get("Bacia_Sed")
            for region in STATES:
                if in_basin(name, region):
                    tally[(region, data.get("Classe") or "registros")] += 1
        for (region, kind), count in sorted(tally.items()):
            add(region, theme, kind.lower(), count, "registros na bacia")
    add("PR", "armazenamento", "poligonos_agua_salina", len(saline), "polígonos")
    add("ES", "armazenamento", "poligonos_agua_salina", 0, "polígonos")

    projects = Counter(f["attributes"].get("UF") for f in load(47))
    for region in STATES:
        add(region, "projetos_ccus", "registrados", projects[region], "projetos")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="default: most recent")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "docs" / "research" / "pilot-region-indicators.csv",
    )
    args = parser.parse_args()
    snapshot = (
        args.snapshot or sorted(data_path("data/raw/ipr_ccus").iterdir())[-1]
    )

    rows = build_rows(snapshot)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["region", "theme", "metric", "value", "unit"])
        writer.writerows(rows)
    for row in rows:
        print(*row, sep=" | ")


if __name__ == "__main__":
    main()
