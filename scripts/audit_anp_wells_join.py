from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ZIP = (
    DEFAULT_ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "anp-wells-shapefile-limit-100.zip"
)
DEFAULT_CSV = (
    DEFAULT_ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "anp-situacao-pocos-1939-2026.csv"
)
DEFAULT_REPORT = (
    DEFAULT_ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "anp-wells-join-audit.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_value(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def decode_bytes(value: bytes) -> str:
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return value.decode(encoding).rstrip("\x00 ")
        except UnicodeDecodeError:
            continue
    return value.decode("latin-1", errors="replace").rstrip("\x00 ")


def read_dbf(data: bytes) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if len(data) < 33:
        raise ValueError("DBF muito pequeno ou inválido.")

    declared_records = int.from_bytes(data[4:8], "little")
    header_length = int.from_bytes(data[8:10], "little")
    record_length = int.from_bytes(data[10:12], "little")

    fields: list[dict[str, Any]] = []
    offset = 32
    while offset < len(data) and data[offset] != 0x0D:
        descriptor = data[offset : offset + 32]
        if len(descriptor) < 32:
            raise ValueError("Descritor DBF truncado.")
        name = descriptor[:11].split(b"\x00", 1)[0].decode("ascii", errors="replace")
        fields.append(
            {
                "name": name,
                "type": chr(descriptor[11]),
                "length": descriptor[16],
                "decimals": descriptor[17],
            }
        )
        offset += 32

    if header_length <= 0 or record_length <= 0:
        raise ValueError("Cabeçalho DBF contém comprimentos inválidos.")

    records: list[dict[str, Any]] = []
    offset = header_length
    physically_read = 0
    for _ in range(declared_records):
        raw = data[offset : offset + record_length]
        if len(raw) < record_length:
            break
        offset += record_length
        physically_read += 1
        if raw[0:1] == b"*":
            continue

        record: dict[str, Any] = {}
        cursor = 1
        for field in fields:
            width = int(field["length"])
            value = raw[cursor : cursor + width]
            cursor += width
            decoded = decode_bytes(value).strip()
            if field["type"] in {"N", "F"} and decoded:
                try:
                    record[field["name"]] = (
                        float(decoded) if "." in decoded else int(decoded)
                    )
                except ValueError:
                    record[field["name"]] = decoded
            else:
                record[field["name"]] = decoded or None
        records.append(record)

    header = {
        "declared_records": declared_records,
        "physically_read_records": physically_read,
        "non_deleted_records": len(records),
        "header_length": header_length,
        "record_length": record_length,
        "fields": fields,
    }
    return [header], records


def read_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]], str]:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with path.open("r", encoding=encoding, newline="") as stream:
                sample = stream.read(8192)
                stream.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
                except csv.Error:
                    dialect = csv.excel
                reader = csv.DictReader(stream, dialect=dialect)
                rows = list(reader)
                return list(reader.fieldnames or []), rows, encoding
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError(f"Não foi possível decodificar o CSV: {last_error}")


def values_summary(
    records: list[dict[str, Any]], field: str, limit: int = 12
) -> dict[str, Any]:
    values = [str(row.get(field) or "").strip() for row in records]
    nonempty = [value for value in values if value]
    counts = Counter(nonempty)
    return {
        "non_empty": len(nonempty),
        "unique_non_empty": len(counts),
        "top_values": [
            {"value": value, "count": count}
            for value, count in counts.most_common(limit)
        ],
    }


def compare_values(
    shapefile_records: list[dict[str, Any]],
    csv_rows: list[dict[str, str]],
    shp_field: str,
    csv_field: str,
) -> dict[str, Any]:
    csv_index: dict[str, list[int]] = {}
    for index, row in enumerate(csv_rows):
        normalized = normalize_value(row.get(csv_field, ""))
        if normalized:
            csv_index.setdefault(normalized, []).append(index)

    comparisons: list[dict[str, Any]] = []
    matched = 0
    one_to_one = 0
    one_to_many = 0
    unmatched: list[str] = []
    duplicate_matches: list[dict[str, Any]] = []

    for row in shapefile_records:
        original = str(row.get(shp_field) or "").strip()
        normalized = normalize_value(original)
        if not normalized:
            continue
        matches = csv_index.get(normalized, [])
        if matches:
            matched += 1
            if len(matches) == 1:
                one_to_one += 1
            else:
                one_to_many += 1
                if len(duplicate_matches) < 10:
                    duplicate_matches.append(
                        {"shapefile_value": original, "csv_match_count": len(matches)}
                    )
        elif len(unmatched) < 15:
            unmatched.append(original)

    return {
        "shapefile_field": shp_field,
        "csv_field": csv_field,
        "comparison": (
            "exact after Unicode accent removal and punctuation/space removal"
        ),
        "shapefile_nonempty_values": sum(
            bool(normalize_value(row.get(shp_field))) for row in shapefile_records
        ),
        "matched_shapefile_records": matched,
        "unique_one_to_one_matches": one_to_one,
        "one_to_many_matches": one_to_many,
        "unmatched_examples": unmatched,
        "duplicate_csv_match_examples": duplicate_matches,
        "interpretation": (
            "Diagnostic only. This does not establish an authoritative join key. "
            "Confirm identifier semantics with ANP metadata before merging datasets."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Auditoria local do Shapefile ANP e diagnóstico de correspondência com CSV."
        )
    )
    parser.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    if not args.zip.is_file():
        raise SystemExit(f"ZIP não encontrado: {args.zip}")
    if not args.csv.is_file():
        raise SystemExit(f"CSV não encontrado: {args.csv}")

    with zipfile.ZipFile(args.zip) as archive:
        names = archive.namelist()
        dbf_name = next((name for name in names if name.lower().endswith(".dbf")), None)
        prj_name = next((name for name in names if name.lower().endswith(".prj")), None)
        shx_name = next((name for name in names if name.lower().endswith(".shx")), None)
        request_name = next(
            (name for name in names if name.lower().endswith("wfsrequest.txt")),
            None,
        )
        if not dbf_name:
            raise SystemExit("O ZIP não contém arquivo DBF.")

        dbf_header_list, shp_records = read_dbf(archive.read(dbf_name))
        dbf_header = dbf_header_list[0]
        prj_text = (
            archive.read(prj_name).decode("utf-8", errors="replace")
            if prj_name
            else None
        )
        wfs_request = (
            archive.read(request_name).decode("utf-8", errors="replace")
            if request_name
            else None
        )
        shx_bytes = archive.read(shx_name) if shx_name else None
        shx_records = (
            (len(shx_bytes) - 100) // 8
            if shx_bytes and len(shx_bytes) >= 100
            else None
        )

    csv_fields, csv_rows, csv_encoding = read_csv_rows(args.csv)

    field_summaries = {
        field: values_summary(shp_records, field)
        for field in (
            "POCO",
            "CADASTRO",
            "POCO_OPERA",
            "POS_ANP",
            "OPERADOR",
            "ESTADO",
            "BACIA",
            "SIG_CAMPO",
            "CAMPO",
            "TIPO",
            "CATEGORIA",
            "SITUACAO",
            "DATUM_HORI",
            "TIPO_COORD",
        )
        if any(field in row for row in shp_records)
    }

    join_checks: list[dict[str, Any]] = []
    candidates = (
        ("POCO", "Nome_poço_anp"),
        ("POCO_OPERA", "Nome_poço_anp"),
        ("CAMPO", "Campo"),
        ("OPERADOR", "Operador_atual"),
    )
    for shp_field, csv_field in candidates:
        if any(shp_field in row for row in shp_records) and csv_field in csv_fields:
            join_checks.append(
                compare_values(shp_records, csv_rows, shp_field, csv_field)
            )

    report = {
        "audit_version": "1.0",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "scope": (
            "local diagnostic; no join, reprojection, transformation or publication"
        ),
        "shapefile_zip": {
            "path": str(args.zip),
            "sha256": sha256(args.zip),
            "entries": names,
            "dbf_entry": dbf_name,
            "shx_entry": shx_name,
            "prj_entry": prj_name,
            "dbf": dbf_header,
            "shx_geometry_records": shx_records,
            "prj_wkt": prj_text,
            "wfs_request": wfs_request,
            "field_value_summaries": field_summaries,
        },
        "situation_csv": {
            "path": str(args.csv),
            "sha256": sha256(args.csv),
            "encoding_used": csv_encoding,
            "row_count": len(csv_rows),
            "columns": csv_fields,
            "sample_rows": [
                {
                    key: row.get(key)
                    for key in (
                        "Nome_poço_anp",
                        "Campo",
                        "Bacia",
                        "Operador_atual",
                        "Em_operação_(produção_ou_injeção)",
                        "Situação_do_poço",
                        "Data_de_referência_situação",
                        "Data_atualização_da_situação",
                    )
                    if key in row
                }
                for row in csv_rows[:5]
            ],
        },
        "value_level_join_diagnostics": join_checks,
        "limitations": [
            (
                "A amostra espacial contém apenas os registros retornados "
                "pela consulta limitada."
            ),
            "Correspondência textual não comprova identidade de poço.",
            "Campos como campo e operador não são chaves únicas de poço.",
            (
                "Não inferir produção/injeção ativa apenas de um campo semântico "
                "sem consultar metadados."
            ),
            (
                "Aprovação de CRS depende da leitura do WKT PRJ e da conferência "
                "com metadados ANP."
            ),
            "Não foi realizada junção, reprojeção, conversão GeoJSON ou publicação.",
        ],
    }

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"DBF records declarados: {dbf_header['declared_records']}")
    print(f"DBF records lidos (não excluídos): {dbf_header['non_deleted_records']}")
    print(f"SHX geometries: {shx_records}")
    print("PRJ WKT:")
    print(prj_text or "[PRJ ausente]")
    print(f"CSV linhas: {len(csv_rows)}; encoding: {csv_encoding}")
    print("Diagnósticos por valores:")
    for check in join_checks:
        print(
            f"  {check['shapefile_field']} <-> {check['csv_field']}: "
            f"{check['matched_shapefile_records']}/"
            f"{check['shapefile_nonempty_values']} correspondências; "
            f"1:1={check['unique_one_to_one_matches']}; "
            f"1:n={check['one_to_many_matches']}"
        )
    print(f"Relatório: {args.report}")
    print("Nenhuma junção, reprojeção ou publicação foi realizada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
