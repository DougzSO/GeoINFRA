"""Inventory, nodes and edges of the Espírito Santo pilot (Lote 8A).

Reads the local IPR/PUCRS snapshot; no network access. Source: PUCRS. Instituto
do Petróleo e dos Recursos Naturais. Plataforma GIS CCUS Brasil. Porto Alegre:
IPR, 2024. Nothing here is a route, a capacity or a CO2 compatibility result.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
from typing import Any

from geoinfra.arcgis_snapshot import AreaIndex, read_features
from geoinfra.emissions import classify_co2
from geoinfra.paths import data_path
from geoinfra.pilot_network import (
    PipelineLayer,
    build_pipeline_network,
    connected_components,
    lifecycle_of,
    normalize_name,
    slug,
)

ROOT = Path(__file__).resolve().parents[1]
STATE = "ES"
BASIN_PREFIX = "ESPIRITO SANTO"
PIPELINES = (
    PipelineLayer(367, "gas", "ipr-ccus-gasodutos"),
    PipelineLayer(366, "oil", "ipr-ccus-oleodutos"),
)
# layer: (name field, subtype field, CO2 field, biogenic CO2 field, origin field)
EMITTERS = {
    2: ("Nome", "Subsetor", "CO2_kt_", None, "Fonte_CO2"),
    3: ("Nome", "Subsetor", "CO2_kt", None, "Fonte_CO2"),
    4: ("nome", "subsetor", None, "CO2tot_kt", None),
    5: ("Nome", "Subsetor", "CO2_kt", "CO2biog_kt", None),
    6: ("Nome", "Subsetor", "CO2_kt", "CO2bio_kt", None),
    1375: ("name", "fluido_pri", "CO2_kt", None, None),
}
LOGISTICS = {
    33: ("processing_or_delivery", "Tipo"),
    37: ("oil_gas_terminal", "Tipo"),
    319: ("port", "Tipo"),
    365: ("rail_terminal", "Ferrovia"),
}
# Hand-reviewed pairs that may be the same place but are NOT connected here.
ALIASES = (
    ("gas", "Estação de Cacimbas", "UTG-Cacimbas", "mesma localidade, TAG"),
    (
        "gas",
        "UTG-Cacimbas",
        "UNIDADE DE TRATAMENTO DE GAS DE CACIMBAS - UTGC",
        "sigla parecida; operadores diferentes",
    ),
    (
        "gas",
        "Estacao de Lagoa Parda",
        "Estacao Lagoa Parda",
        "grafias diferem pela preposição",
    ),
    (
        "gas",
        "Estacao Lagoa Parda",
        "ESTACAO COLETORA LAGOA PARDA",
        "tipo de estação diferente",
    ),
    (
        "gas",
        "ESTACAO COLETORA DE LAGOA SURUACA",
        "ESTACAO COLETORA LAGOA SURUACA",
        "grafias diferem pela preposição",
    ),
    (
        "gas",
        "ESTACAO LAGOA SURUACA",
        "ESTACAO COLETORA LAGOA SURUACA",
        "tipo de estação omitido",
    ),
    (
        "gas",
        "Area de Valvula SDV-02",
        "GASENE SDV-02",
        "mesmo código de válvula",
    ),
    (
        "gas",
        "GASCAV (km 216,5)",
        "Estação de Cabiúnas",
        "derivação declarada no GASCAV; o trecho não tem nó nesse km",
    ),
)

ASSET_FIELDS = (
    "asset_id role layer_id fid name subtype municipality longitude latitude "
    "lifecycle co2_kt co2_biogenic_kt co2_status co2_source environment "
    "inclusion_rule flags"
).split()


def _clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


def _asset(layer: int, fid: int, **values: Any) -> dict[str, Any]:
    row = dict.fromkeys(ASSET_FIELDS, "")
    row.update(
        asset_id=f"provisional:ipr-ccus/{layer}/FID/{fid}",
        layer_id=layer,
        fid=fid,
        **values,
    )
    if "�" in f"{row['name']}{row['subtype']}{row['municipality']}":
        row["flags"] = "source_text_has_replacement_char"
    return row


def build(snapshot: Path) -> dict[str, list[dict[str, Any]]]:
    def load(layer: int, suffix: str = "") -> list[dict]:
        return list(read_features(snapshot / f"layer_{layer:04d}{suffix}"))

    states = AreaIndex(
        (f["attributes"]["Estado"], f["geometry"]["rings"]) for f in load(21)
    )

    def in_state(feature: dict) -> bool:
        geometry = feature.get("geometry") or {}
        return "x" in geometry and states.locate(geometry["x"], geometry["y"]) == STATE

    def in_basin(name: Any) -> bool:
        return normalize_name(name).startswith(BASIN_PREFIX)

    assets: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []

    def point_node(row: dict, node_type: str, source_id: str) -> None:
        nodes.append(
            {
                "node_id": f"node:es/{node_type}/{row['layer_id']}-{row['fid']}",
                "label": row["name"],
                "node_type": node_type,
                "longitude": row["longitude"] or None,
                "latitude": row["latitude"] or None,
                "crs": "EPSG:4674",
                "source_id": source_id,
                "source_feature_id": str(row["fid"]),
                "validation_status": "source_observed",
                "endpoint_kind": row["subtype"],
                "geometry_check": "not_checkable",
            }
        )

    for layer, (name, subtype, main, bio, origin) in EMITTERS.items():
        for feature in load(layer):
            data = feature["attributes"]
            if layer == 1375:
                if not in_basin(data.get("nome_bacia")):
                    continue
                rule = "bacia declarada"
            elif in_state(feature):
                rule = "ponto dentro do estado"
            else:
                continue
            geometry = feature.get("geometry") or {}
            row = _asset(
                layer,
                data["FID"],
                role="emitter",
                name=_clean(data.get(name)),
                subtype=_clean(data.get(subtype)),
                municipality=_clean(data.get("Municipio")),
                longitude=geometry.get("x", ""),
                latitude=geometry.get("y", ""),
                co2_kt=data.get(main) if main else "",
                co2_biogenic_kt=data.get(bio) if bio else "",
                co2_status=classify_co2(
                    data.get(main) if main else None,
                    data.get(bio) if bio else None,
                    data.get("E1_tCO2e", data.get("E1_tCO2")),
                ),
                co2_source=_clean(data.get(origin)) if origin else "",
                inclusion_rule=rule,
            )
            assets.append(row)
            point_node(row, "origin", f"ipr-ccus-camada-{layer}")

    fields = {
        f["attributes"]["FID"]: f["attributes"]
        for f in load(520)
        if in_basin(f["attributes"].get("NOM_BACIA"))
    }
    for fid, data in sorted(fields.items()):
        row = _asset(
            520,
            fid,
            role="storage_candidate",
            name=_clean(data.get("NOM_CAMPO")),
            subtype=_clean(data.get("FLUIDO_PRI")),
            environment=_clean(data.get("AMBIENTE")),
            inclusion_rule="bacia declarada",
        )
        assets.append(row)
        point_node(row, "destination", "ipr-ccus-camada-520")

    for layer, (role, subtype) in LOGISTICS.items():
        for feature in load(layer):
            if not in_state(feature):
                continue
            data = feature["attributes"]
            assets.append(
                _asset(
                    layer,
                    data["FID"],
                    role=role,
                    name=_clean(data.get("Nome")),
                    subtype=_clean(data.get(subtype)),
                    municipality=_clean(data.get("Municipio")),
                    longitude=feature["geometry"]["x"],
                    latitude=feature["geometry"]["y"],
                    lifecycle=lifecycle_of({"Categoria": data.get("Classific")}),
                    inclusion_rule="ponto dentro do estado",
                )
            )

    edges: list[dict[str, Any]] = []
    for pipeline in PIPELINES:
        inside = [
            f
            for f in load(pipeline.layer_id)
            if STATE in states.locate_paths(f["geometry"]["paths"])
        ]
        pipe_nodes, pipe_edges, _ = build_pipeline_network(inside, pipeline)
        nodes += pipe_nodes
        edges += pipe_edges
        for feature in inside:
            data = feature["attributes"]
            assets.append(
                _asset(
                    pipeline.layer_id,
                    data["FID"],
                    role=f"{pipeline.service}_pipeline",
                    name=_clean(data.get("Nome")),
                    subtype=_clean(data.get("Classifica")),
                    lifecycle=lifecycle_of(data),
                    inclusion_rule="vértice dentro do estado",
                )
            )

    network: Counter[tuple[str, str]] = Counter()
    lengths: Counter[tuple[str, str]] = Counter()
    for feature in load(29):
        data = feature["attributes"]
        if _clean(data.get("UF")) != STATE:
            continue
        mode = _clean(data.get("Tipo_Via"))
        field = "Status" if normalize_name(mode) == "RODOVIARIA" else "Situacao"
        key = (mode, _clean(data.get(field)) or "nao_informado")
        network[key] += 1
        lengths[key] += data.get("Exten_km") or 0
    transport = [
        {
            "mode": mode,
            "status_as_declared": status,
            "segments": count,
            "declared_km": round(lengths[(mode, status)], 1),
            "edges_built": 0,
        }
        for (mode, status), count in sorted(network.items())
    ]

    return {
        "assets": assets,
        "nodes": nodes,
        "edges": edges,
        "candidate_links": _candidates(nodes, fields),
        "transport_summary": transport,
    }


def _candidates(nodes: list[dict], fields: dict[int, dict]) -> list[dict[str, str]]:
    """Unconfirmed relations, kept apart from the edges."""
    by_key = {n["node_id"]: n for n in nodes}

    def find(service: str, label: str) -> list[str]:
        prefix = f"node:es/{service}/{slug(label)}"
        found = [k for k in by_key if k == prefix or k.startswith(prefix + "--")]
        if not found:
            raise ValueError(f"Alias candidate without node: {label}")
        return found

    rows = [
        {
            "relation": "possible_same_place",
            "from_ref": a,
            "to_ref": b,
            "status": "unconfirmed",
            "basis": basis,
        }
        for service, left, right, basis in ALIASES
        for a in find(service, left)[:1]
        for b in find(service, right)[:1]
    ]
    field_ids = {
        normalize_name(data.get("NOM_CAMPO")): fid for fid, data in fields.items()
    }
    for node in nodes:
        declared = (node.get("declared_concessions") or "").split(" | ")
        for concession in dict.fromkeys(declared):
            fid = field_ids.get(normalize_name(concession))
            if fid is not None:
                rows.append(
                    {
                        "relation": "concession_named_like_field",
                        "from_ref": node["node_id"],
                        "to_ref": f"node:es/destination/520-{fid}",
                        "status": "unconfirmed",
                        "basis": f"apenas nome: concessão '{concession}'",
                    }
                )
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fields, lineterminator="\n", restval=""
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: str(v).lower() if isinstance(v, bool) else v
                    for k, v in row.items()
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="default: most recent")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "data" / "networks" / "pilot_es"
    )
    args = parser.parse_args()
    snapshot = (
        args.snapshot or sorted(data_path("data/raw/ipr_ccus").iterdir())[-1]
    )
    tables = build(snapshot)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        fieldnames = list(dict.fromkeys(key for row in rows for key in row))
        write_csv(args.output / f"{name}.csv", rows, fieldnames)

    edges = tables["edges"]
    print("assets", dict(sorted(Counter(r["role"] for r in tables["assets"]).items())))
    print("nodes", len(tables["nodes"]), "edges", len(edges))
    print("lifecycle", dict(Counter(e["lifecycle"] for e in edges)))
    for service in ("gas", "oil"):
        sizes = [
            len(c)
            for c in connected_components(e for e in edges if e["service"] == service)
        ]
        print(f"{service} components", len(sizes), sizes)
    print("checks", dict(Counter(n["geometry_check"] for n in tables["nodes"])))
    for node in tables["nodes"]:
        if node["geometry_check"] == "mismatch":
            print("  mismatch", node["label"], node["geometry_gap_km"])
    print("candidate links", len(tables["candidate_links"]))


if __name__ == "__main__":
    main()
