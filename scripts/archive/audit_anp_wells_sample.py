from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import struct
import unicodedata
import zipfile
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIR = ROOT / "data/samples/_local/anp_wells"

SHAPE_TYPES = {
    0: "Null Shape",
    1: "Point",
    3: "PolyLine",
    5: "Polygon",
    8: "MultiPoint",
    11: "PointZ",
    13: "PolyLineZ",
    15: "PolygonZ",
    18: "MultiPointZ",
    21: "PointM",
    23: "PolyLineM",
    25: "PolygonM",
    28: "MultiPointM",
    31: "MultiPatch",
}


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def normalize_field(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]", "", value)


def read_dbf_schema(payload: bytes) -> dict[str, Any]:
    if len(payload) < 33:
        raise ValueError("DBF muito pequeno para conter um cabeçalho válido.")
    record_count = struct.unpack_from("<I", payload, 4)[0]
    header_length = struct.unpack_from("<H", payload, 8)[0]
    record_length = struct.unpack_from("<H", payload, 10)[0]
    fields: list[dict[str, Any]] = []
    offset = 32
    while offset + 32 <= min(header_length, len(payload)):
        descriptor = payload[offset : offset + 32]
        if descriptor[0] == 0x0D:
            break
        raw_name = descriptor[:11].split(b"\x00", 1)[0]
        name = raw_name.decode("ascii", errors="replace").strip()
        if not name:
            break
        fields.append(
            {
                "name": name,
                "type": chr(descriptor[11]),
                "length": descriptor[16],
                "decimals": descriptor[17],
            }
        )
        offset += 32
    return {
        "record_count": record_count,
        "header_length": header_length,
        "record_length": record_length,
        "fields": fields,
    }


def csv_schema(payload: bytes) -> dict[str, Any]:
    text = payload.decode("utf-8-sig", errors="replace")
    sample = text[:16384]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    header = next(reader, [])
    rows = sum(1 for _ in reader)
    return {
        "encoding": "utf-8-sig (decode with replacement fallback)",
        "delimiter": dialect.delimiter,
        "columns": header,
        "data_rows": rows,
    }


def find_candidate_keys(
    dbf_fields: list[dict[str, Any]], csv_columns: list[str]
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for left in dbf_fields:
        left_name = normalize_field(left["name"])
        for right in csv_columns:
            right_name = normalize_field(right)
            score = SequenceMatcher(None, left_name, right_name).ratio()
            if score >= 0.48:
                candidates.append(
                    {
                        "shapefile_field": left["name"],
                        "csv_field": right,
                        "name_similarity": round(score, 3),
                        "join_verified": False,
                    }
                )
    return sorted(
        candidates,
        key=lambda item: item["name_similarity"],
        reverse=True,
    )[:20]


def audit(shapefile_zip: Path, csv_path: Path) -> dict[str, Any]:
    zip_bytes = shapefile_zip.read_bytes()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        by_suffix = {Path(name).suffix.lower(): name for name in names}
        required = {".shp", ".shx", ".dbf", ".prj"}
        missing = sorted(required - set(by_suffix))
        if missing:
            raise ValueError(f"Componentes ausentes no Shapefile ZIP: {missing}")

        shp_payload = archive.read(by_suffix[".shp"])
        shx_payload = archive.read(by_suffix[".shx"])
        dbf_payload = archive.read(by_suffix[".dbf"])
        prj_payload = archive.read(by_suffix[".prj"])

    if len(shp_payload) < 100 or len(shx_payload) < 100:
        raise ValueError("Cabeçalho SHP/SHX incompleto.")
    shape_type_id = struct.unpack_from("<i", shp_payload, 32)[0]
    bbox = struct.unpack_from("<4d", shp_payload, 36)
    shx_count = max(0, (len(shx_payload) - 100) // 8)
    dbf = read_dbf_schema(dbf_payload)
    prj = prj_payload.decode("utf-8-sig", errors="replace").strip()
    csv_info = csv_schema(csv_path.read_bytes())
    candidates = find_candidate_keys(dbf["fields"], csv_info["columns"])

    count_comparison = {
        "shx_geometry_records": shx_count,
        "dbf_attribute_records": dbf["record_count"],
        "counts_match": shx_count == dbf["record_count"],
    }
    warnings = [
        (
            "Esta é uma amostra limitada solicitada ao WFS; não representa "
            "necessariamente toda a camada."
        ),
        "Nenhuma junção shapefile-CSV foi executada.",
        (
            "Similaridade entre nomes de campos é apenas uma pista; não confirma "
            "chave de relacionamento."
        ),
        (
            "Situação 'em operação' inclui produção ou injeção conforme o cabeçalho "
            "do CSV; não identifica por si só o fluido injetado."
        ),
        (
            "A presença de um poço não comprova aptidão para armazenamento "
            "geológico de CO2."
        ),
        (
            "Verificar licença, atribuição e condições de redistribuição antes "
            "de publicar feições ou cópias."
        ),
    ]
    if not count_comparison["counts_match"]:
        warnings.append(
            "Contagem de registros SHX e DBF diverge; investigar a integridade "
            "do Shapefile."
        )

    return {
        "audit_version": "1.0",
        "audited_at_utc": datetime.now(UTC).isoformat(),
        "source": "ANP — Shapefile de Poços e CSV Situação de Poços",
        "shapefile_archive": {
            "file": shapefile_zip.name,
            "bytes": len(zip_bytes),
            "sha256": sha256(zip_bytes),
            "members": names,
            "shp_file": by_suffix[".shp"],
            "shape_type_id": shape_type_id,
            "shape_type": SHAPE_TYPES.get(shape_type_id, "Unknown"),
            "extent_xy": {
                "xmin": bbox[0],
                "ymin": bbox[1],
                "xmax": bbox[2],
                "ymax": bbox[3],
            },
            "record_counts": count_comparison,
            "dbf_fields": dbf["fields"],
            "prj_wkt": prj,
            "epsg_authority_hint": re.findall(
                r"(?:AUTHORITY|ID)\s*\[\s*\[?\s*['\"]EPSG['\"]\s*,\s*['\"]?(\d+)",
                prj,
                flags=re.IGNORECASE,
            ),
        },
        "status_csv": {
            "file": csv_path.name,
            "bytes": csv_path.stat().st_size,
            "sha256": sha256(csv_path.read_bytes()),
            **csv_info,
        },
        "possible_join_key_name_matches": candidates,
        "join_key_confirmed": False,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Audita cabeçalhos SHP/SHX/DBF/PRJ e esquema do CSV ANP "
            "sem transformar dados."
        )
    )
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIR)
    parser.add_argument(
        "--shapefile-zip",
        type=Path,
        default=None,
        help=(
            "ZIP específico; se omitido, escolhe o ZIP "
            "anp-wells-shapefile-limit-*.zip mais recente."
        ),
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="CSV específico; se omitido, procura anp-situacao-pocos-*.csv.",
    )
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()

    zips = (
        [args.shapefile_zip]
        if args.shapefile_zip
        else sorted(
            args.directory.glob("anp-wells-shapefile-limit-*.zip"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
    )
    csvs = (
        [args.csv]
        if args.csv
        else sorted(
            args.directory.glob("anp-situacao-pocos-*.csv"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
    )
    if not zips or not zips[0] or not zips[0].is_file():
        raise SystemExit(f"ZIP de poços não encontrado em: {args.directory}")
    if not csvs or not csvs[0] or not csvs[0].is_file():
        raise SystemExit(f"CSV Situação de Poços não encontrado em: {args.directory}")

    report = audit(zips[0], csvs[0])
    report_path = args.report or args.directory / "anp-wells-schema-audit.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    shp = report["shapefile_archive"]
    print(f"Geometria: {shp['shape_type']} (tipo {shp['shape_type_id']})")
    print(f"Contagem SHX/DBF: {shp['record_counts']}")
    print("Extensão XY:", shp["extent_xy"])
    print("Campos DBF:")
    for field in shp["dbf_fields"]:
        print(
            f"  {field['name']}: {field['type']} "
            f"(len={field['length']}, dec={field['decimals']})"
        )
    print("CSV:", report["status_csv"]["data_rows"], "linhas;")
    print("Colunas:", ", ".join(report["status_csv"]["columns"]))
    print("Possíveis correspondências nominais (não confirmadas):")
    for match in report["possible_join_key_name_matches"][:10]:
        print(
            f"  {match['shapefile_field']} <-> {match['csv_field']} "
            f"({match['name_similarity']})"
        )
    print(f"Relatório: {report_path}")
    print("Nenhuma junção, reprojeção ou publicação foi realizada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
