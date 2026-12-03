"""Interface de linha de comando inicial do GeoINFRA."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from geoinfra.catalog import load_catalog, validate_catalog


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ferramentas do projeto GeoINFRA.")
    parser.add_argument(
        "--validate-catalog",
        action="store_true",
        help="valida a estrutura do catálogo YAML",
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=Path("site/data/catalog/sources.yaml"),
        help="caminho do catálogo (padrão: site/data/catalog/sources.yaml)",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()

    if not args.validate_catalog:
        print("GeoINFRA 0.1.0 - use --validate-catalog para validar as fontes.")
        return 0

    if not args.catalog.is_file():
        print(f"ERRO: catálogo não encontrado: {args.catalog}", file=sys.stderr)
        return 2

    try:
        payload = load_catalog(args.catalog)
    except (OSError, ValueError) as exc:
        print(f"ERRO ao ler catálogo: {exc}", file=sys.stderr)
        return 2

    errors = validate_catalog(payload)
    if errors:
        for error in errors:
            print(f"ERRO: {error}", file=sys.stderr)
        return 1

    source_count = len(payload.get("sources", []))
    print(f"Catálogo válido: {source_count} fonte(s) registrada(s).")
    print(
        "Validacao estrutural; nao comprova atualidade, licenca "
        "ou adequacao tecnica."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())