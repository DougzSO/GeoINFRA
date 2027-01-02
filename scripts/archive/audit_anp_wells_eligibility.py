from __future__ import annotations

import argparse
import json
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from audit_anp_wells_join import (  # noqa: E402
    normalize_value,
    read_csv_rows,
    read_dbf,
    sha256,
)

DEFAULT_ZIP = (
    ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "full"
    / "anp-wells-shapefile-limit-40000.zip"
)
DEFAULT_CSV = (
    ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "anp-situacao-pocos-1939-2026.csv"
)
DEFAULT_REPORT = (
    ROOT
    / "data"
    / "samples"
    / "_local"
    / "anp_wells"
    / "anp-wells-eligibility-audit.json"
)

FIELDS_OF_INTEREST = (
    "TITULARIDA",
    "CADASTRO",
    "POCO",
    "SITUACAO",
    "CATEGORIA",
    "TIPO",
    "TERRA_MAR",
    "DATUM_HORI",
    "TIPO_COORD",
    "ESTADO",
    "BACIA",
)


def clean(value: Any) -> str:
    return str(value if value is not None else "").strip()


def distribution(records: list[dict[str, Any]], field: str) -> dict[str, Any]:
    values = [clean(row.get(field)) for row in records]
    nonempty = [value for value in values if value]
    counts = Counter(nonempty)
    return {
        "non_empty": len(nonempty),
        "empty": len(values) - len(nonempty),
        "unique_non_empty": len(counts),
        "values": [
            {"value": value, "count": count} for value, count in counts.most_common()
        ],
    }


def uniqueness(records: list[dict[str, Any]], field: str) -> dict[str, Any]:
    values = [clean(row.get(field)) for row in records]
    nonempty = [value for value in values if value]
    counts = Counter(nonempty)
    duplicates = [
        {"value": value, "count": count} for value, count in counts.items() if count > 1
    ]
    return {
        "non_empty": len(nonempty),
        "unique_non_empty": len(counts),
        "duplicate_value_count": len(duplicates),
        "duplicate_record_excess": sum(item["count"] - 1 for item in duplicates),
        "duplicate_examples": duplicates[:20],
    }


def match_diagnostics(
    records: list[dict[str, Any]], csv_rows: list[dict[str, str]], field: str
) -> dict[str, Any]:
    csv_index: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in csv_rows:
        key = normalize_value(row.get("Nome_poço_anp", ""))
        if key:
            csv_index[key].append(row)

    matched = 0
    one_to_one = 0
    one_to_many = 0
    unmatched = 0
    match_by_title = Counter()
    sample_unmatched: list[str] = []

    for record in records:
        value = clean(record.get(field))
        key = normalize_value(value)
        if not key:
            continue
        matches = csv_index.get(key, [])
        if not matches:
            unmatched += 1
            if len(sample_unmatched) < 20:
                sample_unmatched.append(value)
            continue
        matched += 1
        if len(matches) == 1:
            one_to_one += 1
        else:
            one_to_many += 1
        title = normalize_value(record.get("TITULARIDA")) or "EMPTY_OR_UNKNOWN"
        match_by_title[title] += 1

    return {
        "shapefile_field": field,
        "csv_field": "Nome_poço_anp",
        "matched_records": matched,
        "one_to_one_records": one_to_one,
        "one_to_many_records": one_to_many,
        "unmatched_nonempty_records": unmatched,
        "matched_by_titularida_normalized": dict(match_by_title),
        "unmatched_examples": sample_unmatched,
        "method": "Unicode accent/punctuation/space normalization; diagnostic only",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Audita titularidade, identificadores e atributos da base ANP de poços."
        )
    )
    parser.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    if not args.zip.is_file():
        raise SystemExit(f"Shapefile ZIP não encontrado: {args.zip}")
    if not args.csv.is_file():
        raise SystemExit(f"CSV de situação não encontrado: {args.csv}")

    with zipfile.ZipFile(args.zip) as archive:
        dbf_name = next(
            (name for name in archive.namelist() if name.lower().endswith(".dbf")),
            None,
        )
        prj_name = next(
            (name for name in archive.namelist() if name.lower().endswith(".prj")),
            None,
        )
        if not dbf_name:
            raise SystemExit("O ZIP não contém DBF.")
        dbf_header_list, records = read_dbf(archive.read(dbf_name))
        dbf_header = dbf_header_list[0]
        prj_wkt = (
            archive.read(prj_name).decode("utf-8", errors="replace")
            if prj_name
            else None
        )

    csv_fields, csv_rows, csv_encoding = read_csv_rows(args.csv)
    available_fields = set(records[0]) if records else set()
    fields = {
        field: distribution(records, field)
        for field in FIELDS_OF_INTEREST
        if field in available_fields
    }
    unique_fields = {
        field: uniqueness(records, field)
        for field in ("CADASTRO", "POCO")
        if field in available_fields
    }
    join = (
        match_diagnostics(records, csv_rows, "POCO")
        if "POCO" in available_fields and "Nome_poço_anp" in csv_fields
        else None
    )

    titularidade = fields.get("TITULARIDA", {})
    normalized_titles: Counter[str] = Counter()
    for item in titularidade.get("values", []):
        normalized_titles[normalize_value(item["value"])] += int(item["count"])
    known_public = normalized_titles.get("PUBLICO", 0)
    known_confidential = normalized_titles.get("CONFIDENCIAL", 0)
    unknown_title_count = titularidade.get("empty", 0) + sum(
        count
        for value, count in normalized_titles.items()
        if value not in {"PUBLICO", "CONFIDENCIAL"}
    )

    report = {
        "audit_version": "1.0",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "scope": "local metadata and publication-eligibility audit only",
        "inputs": {
            "shapefile_zip": str(args.zip),
            "shapefile_sha256": sha256(args.zip),
            "csv": str(args.csv),
            "csv_sha256": sha256(args.csv),
            "csv_encoding": csv_encoding,
            "csv_rows": len(csv_rows),
            "dbf_entry": dbf_name,
            "dbf_declared_records": dbf_header["declared_records"],
            "dbf_non_deleted_records": dbf_header["non_deleted_records"],
            "prj_wkt": prj_wkt,
        },
        "field_distributions": fields,
        "identifier_uniqueness": unique_fields,
        "poco_to_status_csv_diagnostic": join,
        "titularidade_assessment": {
            "dbf_field": "TITULARIDA",
            "public_count_if_semantics_confirmed": known_public,
            "confidential_count_if_semantics_confirmed": known_confidential,
            "empty_or_unrecognized_count": unknown_title_count,
            "official_table_metadata_reference": (
                "ANP metadata defines TITULARIDADE as indicating whether a well "
                "is confidential (under secrecy period) or public. Confirm that "
                "DBF field TITULARIDA is the truncated equivalent before applying."
            ),
            "publication_decision": "REVIEW_REQUIRED",
        },
        "limitations": [
            "No records were joined, transformed, filtered, or published.",
            (
                "CADASTRO is treated as a candidate permanent asset key "
                "based on ANP metadata; uniqueness is measured here."
            ),
            (
                "POCO-to-Nome_poço_anp is a normalized name match, "
                "not a permanent-ID join."
            ),
            (
                "The TITULARIDA DBF field's equivalence to TITULARIDADE "
                "must be confirmed before filtering or publication."
            ),
            (
                "No well was classified as a CO2 source, sink, producer, "
                "or injector by this audit."
            ),
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"DBF: {dbf_header['non_deleted_records']} registros")
    print("Distribuições relevantes:")
    for field in ("TITULARIDA", "SITUACAO", "CATEGORIA", "TIPO", "TERRA_MAR"):
        if field in fields:
            print(f"  {field}: {fields[field]['values']}")
    print("Unicidade:")
    for field, result in unique_fields.items():
        print(
            f"  {field}: {result['unique_non_empty']} únicos / "
            f"{result['non_empty']} não vazios; "
            f"duplicados={result['duplicate_value_count']}"
        )
    if join:
        print(
            "POCO -> CSV: "
            f"{join['matched_records']} correspondências; "
            f"não correspondentes={join['unmatched_nonempty_records']}"
        )
    print(
        "TITULARIDA: "
        f"público candidato={known_public}; confidencial candidato="
        f"{known_confidential}; vazio/desconhecido={unknown_title_count}"
    )
    print(f"Relatório: {args.report}")
    print("Nenhum dado foi juntado, transformado ou publicado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
