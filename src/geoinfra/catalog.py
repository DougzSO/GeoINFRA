"""Leitura e validacao basica do catalogo geoespacial."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

REQUIRED_FIELDS = ("id", "title", "agency", "endpoint", "status")
VALID_STATUSES = {
    "discovered",
    "accessible",
    "tested",
    "validated",
    "unavailable",
    "restricted",
}
VALID_RECORD_KINDS = {"layer_dataset", "source_portal"}
MATURITY_FIELDS: dict[str, frozenset[str]] = {
    "metadata_status": frozenset({"not_inspected", "partially_inspected", "inspected"}),
    "access_status": frozenset(
        {"not_tested", "service_tested", "http_200", "http_403"}
    ),
    "query_status": frozenset(
        {"not_tested", "service_sampled", "feature_sampled", "blocked"}
    ),
    "integration_status": frozenset({"not_integrated", "visual"}),
    "content_validation_status": frozenset(
        {"not_assessed", "sample_reviewed", "partial", "validated"}
    ),
    "operational_validation_status": frozenset(
        {"not_assessed", "partial", "validated"}
    ),
}


def load_catalog(path: Path) -> dict[str, Any]:
    """Carrega um catálogo YAML UTF-8 e exige um objeto no nível superior."""
    try:
        with path.open("r", encoding="utf-8-sig", newline=None) as stream:
            payload = yaml.safe_load(stream)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ValueError(f"Arquivo YAML/UTF-8 invalido em {path}: {exc}") from exc

    if not isinstance(payload, dict):
        raise ValueError("O catalogo deve conter um objeto YAML no nível superior.")
    return payload


def validate_catalog(payload: dict[str, Any]) -> list[str]:
    """Retorna erros estruturais, sem presumir validade tecnica das fontes."""
    errors: list[str] = []
    sources = payload.get("sources")

    if not isinstance(sources, list):
        return ["O campo 'sources' deve ser uma lista."]

    seen_ids: set[str] = set()
    seen_map_display_ids: set[str] = set()
    for index, source in enumerate(sources):
        prefix = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} deve ser um objeto.")
            continue

        for field in REQUIRED_FIELDS:
            value = source.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}.{field} e obrigatório e deve ser texto.")

        record_kind = source.get("record_kind", "layer_dataset")
        if not isinstance(record_kind, str) or record_kind not in VALID_RECORD_KINDS:
            errors.append(
                f"{prefix}.record_kind invalido: {record_kind!r}. "
                f"Permitidos: {', '.join(sorted(VALID_RECORD_KINDS))}."
            )

        map_display_id = source.get("map_display_id")
        if map_display_id is not None:
            if not isinstance(map_display_id, str) or not map_display_id.strip():
                errors.append(f"{prefix}.map_display_id deve ser texto não vazio.")
            elif map_display_id in seen_map_display_ids:
                errors.append(f"map_display_id duplicado: {map_display_id}.")
            else:
                seen_map_display_ids.add(map_display_id)
            if record_kind != "layer_dataset":
                errors.append(
                    f"{prefix}.map_display_id exige record_kind layer_dataset."
                )

        source_id = source.get("id")
        if isinstance(source_id, str) and source_id:
            if source_id in seen_ids:
                errors.append(f"ID duplicado: {source_id}.")
            seen_ids.add(source_id)

        endpoint = source.get("endpoint")
        if isinstance(endpoint, str):
            parsed = urlparse(endpoint)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors.append(f"{prefix}.endpoint deve ser uma URL HTTP(S) válida.")

        status = source.get("status")
        if isinstance(status, str) and status not in VALID_STATUSES:
            allowed = ", ".join(sorted(VALID_STATUSES))
            errors.append(f"{prefix}.status invalido: {status}. Permitidos: {allowed}.")

        for field, allowed_values in MATURITY_FIELDS.items():
            value = source.get(field)
            if value is not None and (
                not isinstance(value, str) or value not in allowed_values
            ):
                allowed = ", ".join(sorted(allowed_values))
                errors.append(
                    f"{prefix}.{field} invalido: {value}. Permitidos: {allowed}."
                )

        test_evidence = source.get("test_evidence")
        if test_evidence is not None and not isinstance(test_evidence, str):
            errors.append(f"{prefix}.test_evidence deve ser texto ou null.")

    return errors
