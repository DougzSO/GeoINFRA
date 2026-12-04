"""Interface de linha de comando inicial do GeoINFRA."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from geoinfra.catalog import load_catalog, validate_catalog
from geoinfra.geospatial_assets import (
    build_catalog_entities,
    load_asset_collection,
    validate_asset_collection,
    validate_catalog_entities,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ferramentas do projeto GeoINFRA.")
    parser.add_argument(
        "--validate-catalog",
        action="store_true",
        help="valida a estrutura do catálogo YAML",
    )
    parser.add_argument(
        "--validate-assets",
        action="store_true",
        help="valida ativos e suas referências ao catálogo",
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=Path("site/data/catalog/sources.yaml"),
        help="caminho do catálogo (padrão: site/data/catalog/sources.yaml)",
    )
    parser.add_argument(
        "--assets",
        type=Path,
        default=Path("site/data/catalog/assets.json"),
        help="coleção JSON de ativos (padrão: site/data/catalog/assets.json)",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()

    if not args.validate_catalog and not args.validate_assets:
        print(
            "GeoINFRA 0.1.0 - use --validate-catalog ou --validate-assets "
            "para validar os registros."
        )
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

    record_count = len(payload.get("sources", []))
    print(f"Catálogo válido: {record_count} registro(s) de fonte/camada.")
    print(
        "Validacao estrutural; nao comprova atualidade, licenca ou adequacao tecnica."
    )

    if args.validate_assets:
        if not args.assets.is_file():
            print(
                f"ERRO: coleção de ativos não encontrada: {args.assets}",
                file=sys.stderr,
            )
            return 2
        try:
            assets = load_asset_collection(args.assets)
            sources, layers = build_catalog_entities(payload)
        except (OSError, ValueError) as exc:
            print(f"ERRO ao ler ativos/catálogo: {exc}", file=sys.stderr)
            return 2
        errors = validate_catalog_entities(sources, layers)
        errors.extend(validate_asset_collection(assets, sources, layers))
        if errors:
            for error in errors:
                print(f"ERRO: {error}", file=sys.stderr)
            return 1
        print(
            f"Ativos válidos: {len(assets)}; "
            f"fontes institucionais derivadas: {len(sources)}; "
            f"camadas/conjuntos: {len(layers)}."
        )
        print(
            "Validação estrutural e referencial; não comprova geometria, "
            "operação ou aptidão logística."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
