from __future__ import annotations

import argparse
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
WFS_URL = "https://gishub.anp.gov.br/geoserver/BD_ANP/ows"
TYPE_NAME = "BD_ANP:POCOS_SIRGAS"
DEFAULT_REPORT = (
    ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "anp-wfs-probe.json"
)
USER_AGENT = "GeoINFRA/0.3 (ANP WFS metadata/feature probe)"


def normalize(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def request(params: dict[str, str]) -> requests.Response:
    response = requests.get(
        WFS_URL,
        params=params,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/xml",
        },
        timeout=(15, 60),
    )
    response.raise_for_status()
    return response


def read_schema() -> dict[str, Any]:
    response = request(
        {
            "service": "WFS",
            "version": "1.0.0",
            "request": "DescribeFeatureType",
            "typeName": TYPE_NAME,
        }
    )
    root = ET.fromstring(response.content)
    fields = []
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] == "element":
            name = element.attrib.get("name")
            field_type = element.attrib.get("type")
            if name:
                fields.append({"name": name, "type": field_type})
    title_fields = [
        item["name"] for item in fields if "TITULAR" in item["name"].upper()
    ]
    status_fields = [
        item["name"]
        for item in fields
        if "SITUACAO" in normalize(item["name"])
    ]
    return {
        "http_status": response.status_code,
        "content_type": response.headers.get("Content-Type"),
        "fields": fields,
        "titularidade_fields": title_fields,
        "situacao_fields": status_fields,
    }


def test_public_filter(field_name: str) -> dict[str, Any]:
    filter_expression = f"{field_name} IN ('Público','Publico')"
    response = request(
        {
            "service": "WFS",
            "version": "1.0.0",
            "request": "GetFeature",
            "typeName": TYPE_NAME,
            "maxFeatures": "5",
            "outputFormat": "application/json",
            "srsName": "EPSG:4326",
            "cql_filter": filter_expression,
        }
    )
    content_type = response.headers.get("Content-Type", "")
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "O WFS não retornou JSON. Início da resposta: "
            + response.text[:500].replace("\n", " ")
        ) from exc
    features = payload.get("features")
    if not isinstance(features, list):
        raise RuntimeError(
            "A resposta não contém 'features'. "
            + json.dumps(payload, ensure_ascii=False)[:500]
        )
    if not features:
        raise RuntimeError(
            "O filtro de titularidade pública não retornou feições; "
            "confira nome do campo e sintaxe CQL antes de integrar ao mapa."
        )
    values = []
    for feature in features:
        props = feature.get("properties") or {}
        raw = props.get("TITULARIDADE", props.get("TITULARIDA"))
        values.append({"raw": raw, "normalized": normalize(raw)})
    non_public = [item for item in values if item["normalized"] != "PUBLICO"]
    if non_public:
        raise RuntimeError(
            "O filtro CQL retornou valores que não normalizam para PUBLICO; "
            "não use esta consulta na camada pública."
        )
    return {
        "http_status": response.status_code,
        "content_type": content_type,
        "filter": filter_expression,
        "feature_count": len(features),
        "only_public_values_returned": True,
        "returned_titularidade_values": values,
        "sample_property_names": sorted(
            (features[0].get("properties") or {}).keys()
        ) if features else [],
        "sample_geometry_type": (
            features[0].get("geometry", {}).get("type") if features else None
        ),
        "sample_coordinates": (
            features[0].get("geometry", {}).get("coordinates")
            if features
            else None
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Testa schema WFS e filtro de titularidade pública da ANP."
    )
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    schema = read_schema()
    candidates = schema["titularidade_fields"]
    if not candidates:
        raise SystemExit(
            "DescribeFeatureType não retornou campo TITULARIDADE/TITULARIDA."
        )
    field_name = next(
        (name for name in candidates if normalize(name) == "TITULARIDADE"),
        candidates[0],
    )
    feature_test = test_public_filter(field_name)
    report = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "endpoint": WFS_URL,
        "type_name": TYPE_NAME,
        "schema": schema,
        "public_filter_test": feature_test,
        "limitations": [
            "Probe only; no features were joined, transformed or published.",
            "Public status is checked in the returned sample, not assumed.",
            "Browser CORS availability must still be tested on the deployed portal.",
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("WFS DescribeFeatureType: OK")
    print(f"Campos de titularidade: {candidates}")
    print(f"Campo usado no CQL: {field_name}")
    print(f"GetFeature GeoJSON: {feature_test['feature_count']} feições de amostra")
    print(
        "Somente titularidade pública: "
        f"{feature_test['only_public_values_returned']}"
    )
    print(f"Campos de atributos: {feature_test['sample_property_names']}")
    print(f"Relatório: {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
