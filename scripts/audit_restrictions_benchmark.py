"""Stage 1 audit: restriction metrics for corridors and existing pipelines.

Read-only on every input: reuses the cached 250 m class grid, never reroutes and
writes only to ``audit_etapa1/``. The proposed classes are a proposal for review,
not a legal opinion, and do not replace ``geoinfra.screening``.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import shapely
from build_hypothetical_corridors import (
    INTERIM,
    IPR,
    OUTPUT,
    build_classes,
    projector,
    read_cnuc,
    read_zip,
    slope_percent,
    vector_layers,
    write_csv,
)
from shapely.geometry import LineString, shape

from geoinfra.arcgis_snapshot import read_features

AUDIT = OUTPUT / "audit_etapa1"
STEP_M = 25
SITE_NEAR_M = 250  # planning hypothesis; no legal influence radius for sites
CAVE_AREA_M = 250  # CONAMA 347/2004 art. 4 par. 3, provisional default
ON_POINT_M = 50

GRID_CLASSES = (
    "mangue",
    "brejo",
    "vegetacao_nativa",
    "vegetacao_inicial",
    "urbana_densa",
    "urbana_outras",
    "massa_dagua",
    "planicie",
    "escarpa",
    "setor_risco",
    "uso_desconhecido",
)
CROSSINGS = ("travessia_menor", "travessia_media", "travessia_maior")
MINING_PHASES = {
    "titulo_producao": (
        "CONCESSÃO DE LAVRA",
        "LICENCIAMENTO",
        "LAVRA GARIMPEIRA",
        "REGISTRO DE EXTRAÇÃO",
    ),
    "requerimento_lavra": (
        "REQUERIMENTO DE LAVRA",
        "REQUERIMENTO DE LICENCIAMENTO",
        "REQUERIMENTO DE REGISTRO DE EXTRAÇÃO",
        "REQUERIMENTO DE LAVRA GARIMPEIRA",
        "DIREITO DE REQUERER A LAVRA",
    ),
    "pesquisa": ("AUTORIZAÇÃO DE PESQUISA", "REQUERIMENTO DE PESQUISA"),
    "disponibilidade": ("DISPONIBILIDADE", "APTO PARA DISPONIBILIDADE"),
}


def rows_of(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def union(geometries) -> shapely.Geometry:
    values = [g for g in geometries if g is not None and not g.is_empty]
    if not values:
        return shapely.GeometryCollection()
    return shapely.union_all(shapely.make_valid(np.asarray(values, object)))


def mining_group(phase: str) -> str:
    text = str(phase).strip().upper()
    for group, names in MINING_PHASES.items():
        if text in names:
            return group
    return "outra_fase"


def categories(crs: str) -> dict[str, shapely.Geometry]:
    """Protected areas split by legal category, mining by process phase."""
    uc = read_cnuc(crs)
    iema = read_zip(
        "_2019_10_25_iema_ucs_estaduais", ["TIP_UNIDAD"], encoding="ISO-8859-1"
    )
    kind = [*uc.categoria, *iema.TIP_UNIDAD]
    geometry = [*uc.geometry, *iema.geometry]

    def pick(test) -> shapely.Geometry:
        return union([g for k, g in zip(kind, geometry, strict=True) if test(str(k))])

    def is_rppn(k: str) -> bool:
        return k.startswith("Reserva Particular")

    def is_mona(k: str) -> bool:
        return k.startswith(("Monumento", "Ref"))

    def is_full(k: str) -> bool:
        return k.startswith(("Parque", "Reserva Biol", "Esta"))

    def is_apa(k: str) -> bool:
        return k.endswith("Ambiental")

    mining = read_zip("anm_proc_minerarios_es_31984", ["fase"])
    groups = mining.fase.map(mining_group)
    if not (groups == "titulo_producao").any():
        raise ValueError(f"Unreadable mining phases: {set(mining.fase)}")

    layers = {
        "uc_protecao_integral": pick(is_full),
        "rppn": pick(is_rppn),
        "uc_mona_rvs": pick(is_mona),
        "uc_apa": pick(is_apa),
        "uc_us_outras": pick(
            lambda k: not (is_full(k) or is_rppn(k) or is_mona(k) or is_apa(k))
        ),
    }
    for group in (*MINING_PHASES, "outra_fase"):
        layers[f"min_{group}"] = union(mining[groups == group].geometry)
    return layers


class Context:
    def __init__(self) -> None:
        parameters = json.loads((OUTPUT / "parameters.json").read_text("utf-8"))
        self.crs = parameters["crs_grid"]
        cache = INTERIM / f"classes_{parameters['cell_m']}.npz"
        if not cache.exists():
            raise FileNotFoundError(f"{cache}: the audit does not rebuild the grid")
        vectors = vector_layers(self.crs)
        self.state = vectors["state"]
        self.grid, self.classes, _ = build_classes(
            self.crs, parameters["cell_m"], vectors
        )
        self.areas = categories(self.crs)
        for name in ("zona_amortecimento", "terra_indigena", "quilombola"):
            self.areas[name] = vectors[name]
        self.near = {
            name: shapely.buffer(vectors[name], 5000, quad_segs=8)
            for name in ("terra_indigena", "quilombola")
        }
        for geometry in (*self.areas.values(), *self.near.values()):
            shapely.prepare(geometry)
        self.slope = slope_percent(self.grid, self.crs)
        self.sites = [
            g
            for name in (
                "iphan_sitios_arq_area_epsg_31984",
                "iphan_sitios_arq_ponto_epsg_31984",
            )
            for g in read_zip(name, ["id_bem"]).geometry
            if g is not None
        ]
        caves = read_zip("_2020_01_icmbio_cecav_cavernas_es", ["Caverna"])
        self.caves = list(caves.to_crs(self.crs).geometry)

    def measure(self, line: shapely.Geometry) -> dict[str, float]:
        """Metrics of a (multi)line. Feature counts never expose site positions."""
        km = line.length / 1000
        row: dict[str, float] = {"length_km": km}
        samples: list[np.ndarray] = []
        crossings = dict.fromkeys(CROSSINGS, 0)
        for part in shapely.get_parts(line):
            steps = max(int(part.length // STEP_M), 1)
            offsets = (np.arange(steps) + 0.5) * (part.length / steps)
            xy = shapely.get_coordinates(shapely.line_interpolate_point(part, offsets))
            rows, cols = self.grid.index(xy[:, 0], xy[:, 1])
            samples.append(np.stack([rows, cols]))
            for name in CROSSINGS:
                values = self.classes[name][rows, cols].astype(int)
                crossings[name] += int(np.diff(np.r_[0, values]).clip(0).sum())
        rows, cols = np.concatenate(samples, axis=1)
        for name in GRID_CLASSES:
            row[f"km_{name}"] = float(self.classes[name][rows, cols].mean()) * km
        row["declividade_media_pct"] = float(self.slope[rows, cols].mean())
        row["declividade_max_pct"] = float(self.slope[rows, cols].max())
        row["km_declividade_acima_30"] = float(
            (self.slope[rows, cols] >= 30).mean() * km
        )
        row.update({f"n_{k}": v for k, v in crossings.items()})
        for name, area in self.areas.items():
            row[f"km_{name}"] = line.intersection(area).length / 1000
        for name, area in self.near.items():
            row[f"km_ate_5km_{name}"] = line.intersection(area).length / 1000
            row[f"dist_km_{name}"] = line.distance(self.areas[name]) / 1000
        row["n_sitios_intersecao"] = sum(
            line.distance(g) <= (0 if g.area else ON_POINT_M) for g in self.sites
        )
        row["n_sitios_ate_250m"] = sum(
            line.distance(g) <= SITE_NEAR_M for g in self.sites
        )
        row["n_cavernas_ate_250m"] = sum(
            line.distance(g) <= CAVE_AREA_M for g in self.caves
        )
        return row


def specific_interferences(m: dict) -> list[str]:
    """Proposed drivers of 'requires specific assessment' (not generic conditions)."""
    tests = {
        "sobreposição com terra indígena": m["km_terra_indigena"] > 0,
        "sobreposição com território quilombola": m["km_quilombola"] > 0,
        "RPPN": m["km_rppn"] > 0,
        "monumento natural ou refúgio": m["km_uc_mona_rvs"] > 0,
        "APA": m["km_uc_apa"] > 0,
        "outra UC de uso sustentável": m["km_uc_us_outras"] > 0,
        "zona de amortecimento estadual": m["km_zona_amortecimento"] > 0,
        "manguezal": m["km_mangue"] > 0,
        "sítio arqueológico interceptado": m["n_sitios_intersecao"] > 0,
        "caverna a até 250 m": m["n_cavernas_ate_250m"] > 0,
        "título minerário de produção": m["km_min_titulo_producao"] > 0,
        "requerimento de lavra ou licenciamento": m["km_min_requerimento_lavra"] > 0,
    }
    return [name for name, hit in tests.items() if hit]


def proposed_class(m: dict, app_km: float | None = None) -> str:
    """With ``app_km``, crossing a CAR-declared APP also requires assessment."""
    if m["km_uc_protecao_integral"] > 0:
        return "Incompatível com critério de exclusão"
    if m["km_uso_desconhecido"] > 0.05 * m["length_km"]:
        return "Dados insuficientes"
    if specific_interferences(m) or (app_km or 0) > 0:
        return "Requer avaliação específica"
    return "Sem conflito identificado nesta triagem"


def corridor_lines(context: Context) -> dict[str, shapely.Geometry]:
    collection = json.loads((OUTPUT / "corridors.geojson").read_text("utf-8"))
    project = projector(context.crs)
    return {
        f["properties"]["corridor_id"]: project(shape(f["geometry"]))
        for f in collection["features"]
    }


def pipelines(context: Context) -> list[tuple[str, dict, shapely.Geometry]]:
    """Onshore part of the existing ES pipelines in the IPR snapshot."""
    project = projector(context.crs)
    shapely.prepare(context.state)
    found = []
    for layer, fluid in ((366, "oleo"), (367, "gas")):
        for feature in read_features(IPR / f"layer_{layer:04d}"):
            attributes = feature["attributes"]
            paths = (feature.get("geometry") or {}).get("paths") or []
            parts = [project(LineString(p)) for p in paths if len(p) > 1]
            if not parts or not context.state.intersects(
                shapely.multilinestrings(parts)
            ):
                continue
            category = str(attributes.get("Categoria") or "").strip()
            klass = str(attributes.get("Classifica") or "").strip()
            if fluid == "oleo":
                group = "oleoduto"
            elif category == "Indicativo" or klass == "Indicativo":
                group = "excluido_indicativo"
            elif klass in ("Transporte", "Escoamento"):
                group = f"gasoduto_{klass.lower()}"
            else:
                group = "excluido_distribuicao"
            line = shapely.line_merge(
                shapely.multilinestrings(parts).intersection(context.state)
            )
            found.append((group, attributes, line))
    return found


def same_trace(a: shapely.Geometry, b: shapely.Geometry, metres: float = 30) -> bool:
    """Each line lies at least 95% within ``metres`` of the other."""
    return all(
        x.intersection(y.buffer(metres, quad_segs=2)).length >= 0.95 * x.length
        for x, y in ((a, b), (b, a))
    )


def summarise(group: str, rows: list[dict]) -> dict:
    total = sum(r["length_km"] for r in rows)
    out = {"grupo": group, "trechos": len(rows), "km_terrestres": round(total, 1)}
    for key in rows[0]:
        if key.startswith(("km_", "n_")):
            value = 100 * sum(r[key] for r in rows) / total
            out[f"{key}_por_100km"] = round(value, 2)
    out["declividade_media_pct"] = round(
        sum(r["declividade_media_pct"] * r["length_km"] for r in rows) / total, 1
    )
    out["declividade_max_pct"] = round(max(r["declividade_max_pct"] for r in rows), 1)
    for name in ("terra_indigena", "quilombola"):
        out[f"trechos_ate_5km_{name}"] = sum(r[f"dist_km_{name}"] <= 5 for r in rows)
    out["trechos_com_sobreposicao_ti_ou_quilombo"] = sum(
        r["km_terra_indigena"] + r["km_quilombola"] > 0 for r in rows
    )
    out["trechos_com_titulo_minerario"] = sum(
        r["km_min_titulo_producao"] > 0 for r in rows
    )
    out["trechos_em_protecao_integral"] = sum(
        r["km_uc_protecao_integral"] > 0 for r in rows
    )
    return out


def without_heritage(row: dict) -> dict:
    return {
        k: v for k, v in row.items() if not k.startswith(("n_sitios", "n_cavernas"))
    }


def rounded(row: dict) -> dict:
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()}


def main() -> None:
    context = Context()
    AUDIT.mkdir(exist_ok=True)

    app = {r["corridor_id"]: r for r in rows_of(OUTPUT / "app_intersections.csv")}
    current = {r["corridor_id"]: r for r in rows_of(OUTPUT / "corridors.csv")}
    corridors, comparison = [], []
    for name, line in corridor_lines(context).items():
        metrics = context.measure(line)
        old = current[name]
        scenario = old["scenario"]
        corridors.append({"corridor_id": name, "scenario": scenario, **metrics})
        comparison.append(
            {
                "corridor_id": name,
                "scenario": scenario,
                "classificacao_atual": old["classification"],
                "motivos_atuais": old["reasons"],
                "proposta_so_interferencias_especificas": proposed_class(metrics),
                "classificacao_proposta": proposed_class(
                    metrics, float(app[name]["car_app_km"])
                ),
                "dist_ti_km": round(metrics["dist_km_terra_indigena"], 2),
                "interferencias_especificas": "; ".join(
                    specific_interferences(metrics)
                ),
                "motivo_5km_removido_como_regra": float(
                    old["distance_ti_quilombola_km"]
                )
                <= 5,
                "se_dutoviario_ti_ate_5km": metrics["dist_km_terra_indigena"] <= 5,
                "app_car_km": float(app[name]["car_app_km"]),
            }
        )

    benchmark: list[dict] = []
    traces: list[tuple[str, object, shapely.Geometry]] = []
    for group, attributes, line in pipelines(context):
        if group.startswith("excluido") or line.length < 100:
            continue
        fid = attributes.get("FID")
        twin = next(
            (i for g, i, other in traces if g == group and same_trace(line, other)),
            None,
        )
        if twin is not None:
            # Same trace recorded twice (or parallel pipes): count the trace once.
            print(f"traçado repetido: {group} FID {fid} = FID {twin}")
            continue
        traces.append((group, fid, line))
        benchmark.append(
            {
                "grupo": group,
                "fid": attributes.get("FID"),
                "nome": attributes.get("Nome"),
                "categoria_fonte": str(attributes.get("Categoria") or "").strip(),
                "diametro_pol": str(attributes.get("Diam_Pol") or "").strip(),
                **context.measure(line),
            }
        )

    summary = [
        summarise(group, [r for r in benchmark if r["grupo"] == group])
        for group in ("gasoduto_transporte", "gasoduto_escoamento", "oleoduto")
    ]
    summary.append(
        summarise(
            "corredores_referencia_modal_indefinido",
            [r for r in corridors if r["scenario"] == "S_base"],
        )
    )
    summary.append(
        summarise(
            "corredores_sem_cenario_de_colocalizacao",
            [r for r in corridors if r["scenario"] != "S_coloc"],
        )
    )

    # Per-line heritage counts could locate records: full tables stay internal.
    internal = INTERIM / "audit_etapa1_full"
    internal.mkdir(parents=True, exist_ok=True)
    for name, table in (
        ("corridor_metrics.csv", corridors),
        ("benchmark_pipelines.csv", benchmark),
    ):
        write_csv(internal / name, [rounded(r) for r in table])
        write_csv(AUDIT / name, [rounded(without_heritage(r)) for r in table])
    write_csv(AUDIT / "benchmark_summary.csv", summary)
    write_csv(AUDIT / "classification_comparison.csv", comparison)

    keys = [k for k in corridors[0] if k.startswith(("km_", "n_"))]
    print("corredores que atendem cada condição (de 36):")
    print({k: sum(r[k] > 0 for r in corridors) for k in keys})
    for row in summary:
        print(json.dumps(row, ensure_ascii=False))
    for label in (
        "proposta_so_interferencias_especificas",
        "classificacao_proposta",
        "interferencias_especificas",
    ):
        values = [r[label] for r in comparison]
        print({v: values.count(v) for v in set(values)})


if __name__ == "__main__":
    main()
