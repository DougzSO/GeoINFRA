from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
WFS_URL = "https://gishub.anp.gov.br/geoserver/BD_ANP/ows"
STATUS_CSV_URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
    "arquivos/arquivos-fase-de-desenvolvimento-e-producao/"
    "informacoes-sobre-pocos/situacao-pocos-1939-2026.csv"
)
LAYER_NAME = "BD_ANP:POCOS_SIRGAS"
MAX_DOCUMENTED_FEATURES = 40_000
USER_AGENT = "GeoINFRA/0.1 (research data audit; contact via project maintainers)"


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def request_bytes(
    url: str,
    params: dict[str, str] | None = None,
) -> tuple[bytes, dict[str, str]]:
    response = requests.get(
        url,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=(20, 180),
    )
    response.raise_for_status()
    content = response.content
    if not content:
        raise RuntimeError(f"Resposta vazia recebida de {response.url}")
    return content, dict(response.headers)


def validate_shapefile_zip(payload: bytes) -> list[str]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            members = [name for name in archive.namelist() if not name.endswith("/")]
            suffixes = {Path(name).suffix.lower() for name in members}
            required = {".shp", ".shx", ".dbf", ".prj"}
            missing = required - suffixes
            if missing:
                raise RuntimeError(
                    "O ZIP foi recebido, mas não contém todos os componentes "
                    f"esperados do shapefile: {', '.join(sorted(missing))}. "
                    f"Arquivos: {members[:20]}"
                )
            bad_member = archive.testzip()
            if bad_member:
                raise RuntimeError(f"Arquivo corrompido dentro do ZIP: {bad_member}")
            return members
    except zipfile.BadZipFile as exc:
        preview = payload[:1000].decode("utf-8", errors="replace")
        raise RuntimeError(
            "A resposta WFS não é um ZIP válido. Pode ser uma mensagem XML/HTML "
            f"de erro do serviço. Início da resposta: {preview}"
        ) from exc


def inspect_csv_header(payload: bytes) -> tuple[list[str], int, str]:
    text = payload.decode("utf-8-sig", errors="replace")
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    header = next(reader, [])
    row_count = sum(1 for _ in reader)
    return header, row_count, dialect.delimiter


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def fetch_wells(limit: int, output_dir: Path) -> Path:
    params = {
        "service": "WFS",
        "version": "1.0.0",
        "request": "GetFeature",
        "typeName": LAYER_NAME,
        "maxFeatures": str(limit),
        "outputFormat": "SHAPE-ZIP",
    }
    content, headers = request_bytes(WFS_URL, params)
    members = validate_shapefile_zip(content)

    output_path = output_dir / f"anp-wells-shapefile-limit-{limit}.zip"
    output_path.write_bytes(content)
    metadata = {
        "source": "ANP — Shapefile de Poços",
        "endpoint": WFS_URL,
        "layer": LAYER_NAME,
        "request_parameters": params,
        "requested_limit": limit,
        "archive_bytes": len(content),
        "sha256": sha256_bytes(content),
        "content_type": headers.get("Content-Type"),
        "zip_members": members,
        "retrieved_at_utc": datetime.now(UTC).isoformat(),
        "status": "downloaded_archive_not_yet_inspected_as_geospatial_data",
    }
    write_json(output_dir / "anp-wells-shapefile.metadata.json", metadata)
    print(f"WFS ZIP recebido: {len(content):,} bytes")
    print(f"Componentes: {', '.join(members)}")
    print(f"Arquivo local: {output_path}")
    return output_path


def fetch_status_csv(output_dir: Path) -> Path:
    content, headers = request_bytes(STATUS_CSV_URL)
    header, rows, delimiter = inspect_csv_header(content)
    output_path = output_dir / "anp-situacao-pocos-1939-2026.csv"
    output_path.write_bytes(content)
    metadata = {
        "source": "ANP — Situação de Poços (1939 a 2026)",
        "url": STATUS_CSV_URL,
        "bytes": len(content),
        "sha256": sha256_bytes(content),
        "content_type": headers.get("Content-Type"),
        "delimiter_detected": delimiter,
        "header": header,
        "data_rows": rows,
        "retrieved_at_utc": datetime.now(UTC).isoformat(),
        "status": "downloaded_for_schema_and_join_key_inspection",
    }
    write_json(output_dir / "anp-situacao-pocos.metadata.json", metadata)
    print(f"CSV Situação de Poços: {rows:,} linhas de dados; {len(header)} colunas")
    print(f"Cabeçalho: {header}")
    print(f"Arquivo local: {output_path}")
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Baixa amostra WFS oficial de poços ANP e a planilha pública de "
            "situação para auditoria local. Não publica nem interpreta os dados."
        )
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Limite de feições WFS (1 a 40000; padrão: 100).",
    )
    parser.add_argument(
        "--skip-status-csv",
        action="store_true",
        help="Não baixar a planilha Situação de Poços.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "samples" / "_local" / "anp_wells",
        help="Diretório local de saída (ignorado pelo Git por padrão).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not 1 <= args.limit <= MAX_DOCUMENTED_FEATURES:
        raise SystemExit(
            f"--limit deve estar entre 1 e {MAX_DOCUMENTED_FEATURES}."
        )
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Saída local: {output_dir}")
    fetch_wells(args.limit, output_dir)
    if not args.skip_status_csv:
        fetch_status_csv(output_dir)
    print(
        "Coleta concluída. Inspecione CRS, campos, identificadores, status e "
        "licença antes de converter, cruzar ou publicar as camadas."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
