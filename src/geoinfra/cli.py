"""Interface de linha de comando do GeoINFRA."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geoinfra.catalog import load_catalog, validate_catalog
from geoinfra.epe_ingestion import (
    DEFAULT_OUTPUT_PATH,
    EPE_LAYER_ID,
    EPEIngestionError,
    EPERequestError,
    audit_epe_metadata,
    fetch_epe_assets,
    ingest_epe_geojson_file,
)
from geoinfra.geospatial_assets import (
    LayerDataset,
    Source,
    build_catalog_entities,
    load_asset_collection,
    validate_asset_collection,
    validate_catalog_entities,
    write_asset_collection,
)
from geoinfra.ingestion import (
    IngestionBlockedError,
    IngestionScope,
    assess_license,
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
    source_actions = parser.add_mutually_exclusive_group()
    source_actions.add_argument(
        "--audit-source",
        metavar="LAYER_ID",
        help="audita metadados e escopos de licença de uma camada catalogada",
    )
    source_actions.add_argument(
        "--ingest-source",
        metavar="LAYER_ID",
        help="ingere uma camada para a coleção local, após preflight de licença",
    )
    source_actions.add_argument(
        "--ingest-epe-assets",
        dest="ingest_source",
        action="store_const",
        const=EPE_LAYER_ID,
        help="alias compatível para --ingest-source epe-gasodutos-transporte",
    )
    parser.add_argument(
        "--input-geojson",
        type=Path,
        help="GeoJSON local autorizado (disponível no adaptador EPE)",
    )
    parser.add_argument(
        "--scope",
        choices=[scope.value for scope in IngestionScope],
        default=IngestionScope.LOCAL_MATERIALIZATION.value,
        help="escopo de uso exigido para a ingestão",
    )
    parser.add_argument(
        "--report-json",
        type=Path,
        help="grava o relatório JSON de auditoria/ingestão neste caminho",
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


def _emit_report(report: dict[str, Any], output_path: Path | None) -> None:
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    print(serialized)
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(serialized + "\n", encoding="utf-8")


def _audit_catalog_layer(layer: LayerDataset) -> dict[str, Any]:
    decisions = {
        scope.value: assess_license(layer, scope).to_dict() for scope in IngestionScope
    }
    return {
        "report_version": "1.0.0",
        "audit_status": "completed",
        "audit_source": "catalog_only",
        "source_id": layer.source_id,
        "layer_id": layer.layer_id,
        "source_uri": layer.endpoint,
        "title": layer.title,
        "geometry_type": layer.geometry_type,
        "source_crs": layer.source_crs,
        "license": layer.license,
        "catalog_evidence": {
            key: layer.catalog_metadata[key]
            for key in (
                "layer_name",
                "feature_count",
                "identifier_fields",
                "reference_date",
                "last_checked",
                "test_evidence",
                "license_notes",
                "notes",
            )
            if key in layer.catalog_metadata
        },
        "license_scopes": decisions,
        "note": (
            "Catalog metadata only; this audit made no network request and does "
            "not infer rights from service accessibility."
        ),
    }


def _load_registry(
    payload: dict[str, Any],
) -> tuple[dict[str, Source], dict[str, LayerDataset]]:
    try:
        return build_catalog_entities(payload)
    except ValueError as exc:
        raise ValueError(f"ERRO ao adaptar o catálogo: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    has_action = any(
        (
            args.validate_catalog,
            args.validate_assets,
            args.audit_source,
            args.ingest_source,
        )
    )
    if not has_action:
        print(
            "GeoINFRA 0.1.0 - use --validate-catalog, --validate-assets, "
            "--audit-source ou --ingest-source."
        )
        return 0
    if args.input_geojson is not None and args.ingest_source is None:
        print("ERRO: --input-geojson exige uma opção de ingestão.", file=sys.stderr)
        return 2
    if args.report_json is not None and not (args.audit_source or args.ingest_source):
        print("ERRO: --report-json exige auditoria ou ingestão.", file=sys.stderr)
        return 2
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

    sources: dict[str, Any] = {}
    layers: dict[str, Any] = {}
    if args.validate_assets or args.audit_source or args.ingest_source:
        try:
            sources, layers = _load_registry(payload)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    if args.validate_assets:
        if not args.assets.is_file():
            print(
                f"ERRO: coleção de ativos não encontrada: {args.assets}",
                file=sys.stderr,
            )
            return 2
        try:
            assets = load_asset_collection(args.assets)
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

    if args.audit_source:
        layer = layers.get(args.audit_source)
        if layer is None:
            print(f"ERRO: camada não encontrada: {args.audit_source}", file=sys.stderr)
            return 2
        try:
            report = (
                audit_epe_metadata(layer)
                if layer.layer_id == EPE_LAYER_ID
                else _audit_catalog_layer(layer)
            )
            _emit_report(report, args.report_json)
        except (EPERequestError, OSError, ValueError) as exc:
            print(f"ERRO na auditoria da fonte: {exc}", file=sys.stderr)
            return 2

    if args.ingest_source:
        layer = layers.get(args.ingest_source)
        if layer is None:
            print(f"ERRO: camada não encontrada: {args.ingest_source}", file=sys.stderr)
            return 2
        if layer.layer_id != EPE_LAYER_ID:
            print(
                "ERRO: não há adaptador de ingestão implementado para "
                f"{layer.layer_id}; nenhuma consulta ou gravação foi feita.",
                file=sys.stderr,
            )
            return 2
        scope = IngestionScope(args.scope)
        if scope == IngestionScope.PROCESSING:
            print(
                "ERRO: a CLI materializa uma coleção local; use "
                "local_materialization ou redistribution.",
                file=sys.stderr,
            )
            return 2
        try:
            acquired_at = datetime.now(UTC).date().isoformat()
            if args.input_geojson is not None:
                assets, report = ingest_epe_geojson_file(
                    args.input_geojson,
                    layer,
                    acquired_at=acquired_at,
                    source=sources.get(layer.source_id),
                    scope=scope,
                )
            else:
                assets, report = fetch_epe_assets(
                    layer,
                    source=sources.get(layer.source_id),
                    scope=scope,
                )
            errors = validate_asset_collection(assets, sources, layers)
            if errors:
                for error in errors:
                    print(f"ERRO: {error}", file=sys.stderr)
                _emit_report(report.to_dict(), args.report_json)
                return 1
            output_path = Path(DEFAULT_OUTPUT_PATH)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            write_asset_collection(
                output_path,
                assets,
                record_type="materialized_asset_collection",
            )
            print(f"Ativos canônicos materializados: {len(assets)}")
            print(f"Coleção local: {output_path}")
            _emit_report(report.to_dict(), args.report_json)
        except IngestionBlockedError as exc:
            print(f"BLOQUEADO: {exc}", file=sys.stderr)
            _emit_report(exc.report.to_dict(), args.report_json)
            return 2
        except EPEIngestionError as exc:
            print(f"ERRO DE INGESTÃO: {exc}", file=sys.stderr)
            _emit_report(exc.report.to_dict(), args.report_json)
            return 1
        except (EPERequestError, OSError, ValueError) as exc:
            print(f"ERRO na ingestão: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
