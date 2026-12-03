from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
LAYER_URL = (
    "https://gisepeprd2.epe.gov.br/arcgis/rest/services/"
    "WMS_Webmap_EPE_Data/MapServer/55"
)
FIELDS = [
    "OBJECTID",
    "OBJECTID_1",
    "Nome_Dut_1",
    "Categoria",
    "Diam_Pol_x",
    "COMPRIM_KM",
    "MUNIC_ORIG",
    "MUNIC_DEST",
    "Fontes",
    "P_Max_Op",
    "Transporta",
]
USER_AGENT = "GeoINFRA/0.2 (EPE layer metadata and sample inspection)"


def request_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    response = requests.get(
        url,
        params=params,
        timeout=(10, 60),
        headers={"User-Agent": USER_AGENT},
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("A resposta do serviço não é um objeto JSON.")
    if "error" in payload:
        raise RuntimeError(f"Erro informado pelo ArcGIS: {payload['error']}")
    return payload


def fetch_sample(limit: int) -> tuple[dict[str, Any], int | None]:
    metadata = request_json(LAYER_URL, {"f": "json"})
    if metadata.get("geometryType") != "esriGeometryPolyline":
        raise ValueError(
            "A geometria declarada mudou: "
            f"{metadata.get('geometryType')!r}. Revise a rotina antes de prosseguir."
        )

    count_payload = request_json(
        f"{LAYER_URL}/query",
        {"where": "1=1", "returnCountOnly": "true", "f": "json"},
    )
    total_count = count_payload.get("count")

    geojson_response = requests.get(
        f"{LAYER_URL}/query",
        params={
            "where": "1=1",
            "outFields": ",".join(FIELDS),
            "returnGeometry": "true",
            "outSR": "4326",
            "f": "geojson",
            "resultRecordCount": limit,
            "orderByFields": "OBJECTID_1 ASC",
        },
        timeout=(10, 90),
        headers={"User-Agent": USER_AGENT},
    )
    geojson_response.raise_for_status()
    geojson = geojson_response.json()
    if not isinstance(geojson, dict) or geojson.get("type") != "FeatureCollection":
        raise ValueError(
            "A resposta não foi uma FeatureCollection GeoJSON. "
            f"Início da resposta: {geojson_response.text[:500]}"
        )
    if "error" in geojson:
        raise RuntimeError(f"Erro informado pelo ArcGIS: {geojson['error']}")
    return geojson, total_count if isinstance(total_count, int) else None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Baixa uma amostra local dos gasodutos de transporte da EPE."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=25,
        help="Número máximo de feições da amostra (1 a 2000; padrão: 25).",
    )
    args = parser.parse_args()
    if not 1 <= args.limit <= 2000:
        parser.error("--limit deve estar entre 1 e 2000.")

    geojson, total_count = fetch_sample(args.limit)
    output_dir = ROOT / "data" / "samples" / "_local"
    output_dir.mkdir(parents=True, exist_ok=True)
    geojson_path = output_dir / "epe_transmission_pipelines_sample.geojson"
    metadata_path = output_dir / "epe_transmission_pipelines_sample.metadata.json"
    geojson_path.write_text(
        json.dumps(geojson, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    features = geojson.get("features", [])
    metadata_record = {
        "source": "Empresa de Pesquisa Energética (EPE)",
        "layer_name": "Gasodutos de transporte",
        "layer_id": 55,
        "endpoint": LAYER_URL,
        "query_operation": f"{LAYER_URL}/query",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_limit": args.limit,
        "returned_features": len(features),
        "total_feature_count_reported_by_service": total_count,
        "output_crs": "EPSG:4326",
        "output_format": "GeoJSON FeatureCollection",
        "fields_requested": FIELDS,
        "note": (
            "Amostra exploratória local. Não é o conjunto completo. "
            "Não redistribuir publicamente antes de verificar as condições de uso. "
            "A camada representa gasodutos de transporte de gás natural; "
            "não comprova aptidão para transporte de CO2."
        ),
    }
    metadata_path.write_text(
        json.dumps(metadata_record, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Feições retornadas: {len(features)}")
    print(f"Total informado pelo serviço: {total_count}")
    print(f"GeoJSON: {geojson_path.relative_to(ROOT)}")
    print(f"Metadados: {metadata_path.relative_to(ROOT)}")
    print("Amostra local; revisar licença e qualidade antes de redistribuir.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
