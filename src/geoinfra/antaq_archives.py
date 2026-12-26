from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PORTS = (
    data_path("data/raw/lote4/antaq-instalacoes-portuarias-2025.zip")
)
DEFAULT_VEN = data_path("data/raw/lote4/antaq-ven-2022.zip")
BRAZIL_ENVELOPE = (-75.0, -35.0, -25.0, 10.0)
REQUIRED_SHAPEFILE_COMPONENTS = {".shp", ".shx", ".dbf", ".prj"}
PORT_FIELDS = (
    "idi_tuaria",
    "cdi_tuaria",
    "nome",
    "tipo",
    "situacao",
    "gestao",
    "cidade",
    "estado",
    "latitude",
    "longitude",
    "loc_izacao",
    "fonte",
)


class ArchiveAuditError(ValueError):
    """Raised when an archive cannot be inspected safely."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def json_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def parse_coordinate(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace("°", "").replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def classify_port_outlier(properties: dict[str, Any]) -> tuple[str, str]:
    name = str(properties.get("nome") or "").strip()
    kind = str(properties.get("tipo") or "").strip().casefold()
    code = str(properties.get("cdi_tuaria") or "").strip().upper()

    if "airport" in name.casefold() or " apt" in name.casefold():
        return (
            "inconclusive",
            "Nome sugere aeroporto, enquanto o tipo cadastral é Porto Internacional; "
            "cidade/UF não informadas e a função do registro não foi confirmada.",
        )
    if kind == "porto internacional" and code and not code.startswith("BR") and name:
        return (
            "probable_international_reference",
            "O próprio registro indica Porto Internacional, código não iniciado por "
            "BR e nome preenchido; cidade/UF ausentes. Isso sugere nó de referência "
            "internacional, mas não confirma outorga ou operação pela ANTAQ.",
        )
    return (
        "inconclusive",
        "Os atributos disponíveis não permitem distinguir referência internacional "
        "legítima de erro de registro/coordenada.",
    )


def _shapefile_groups(names: list[str]) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, str]] = {}
    for name in names:
        path = PurePosixPath(name)
        if path.suffix.lower() not in REQUIRED_SHAPEFILE_COMPONENTS | {".cpg"}:
            continue
        key = str(path.with_suffix("")).casefold()
        groups.setdefault(key, {})[path.suffix.lower()] = name

    result: list[dict[str, Any]] = []
    for key in sorted(groups):
        components = groups[key]
        if ".shp" not in components:
            continue
        missing = sorted(REQUIRED_SHAPEFILE_COMPONENTS - components.keys())
        if missing:
            raise ArchiveAuditError(
                f"Componentes ausentes para {components['.shp']}: {missing}"
            )
        result.append(
            {
                "shp": components[".shp"],
                "components": components,
                "missing_components": [],
                "has_cpg": ".cpg" in components,
            }
        )
    if not result:
        raise ArchiveAuditError("O ZIP não contém um Shapefile com componentes.")
    return result


def _field_summaries(frame: Any) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    for name in frame.columns:
        if name == frame.geometry.name:
            continue
        column = frame[name]
        item: dict[str, Any] = {
            "name": name,
            "dtype": str(column.dtype),
            "null_count": int(column.isna().sum()),
            "unique_count": int(column.nunique(dropna=True)),
        }
        if column.dtype.kind in "iuf":
            non_null = column.dropna()
            if not non_null.empty:
                item["min"] = json_value(non_null.min())
                item["max"] = json_value(non_null.max())
        fields.append(item)
    return fields


def _identifier_summary(frame: Any, candidates: tuple[str, ...]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field in candidates:
        if field not in frame.columns:
            continue
        values = frame[field]
        non_null = values.dropna()
        duplicates = non_null[non_null.duplicated(keep=False)].value_counts()
        result[field] = {
            "null_count": int(values.isna().sum()),
            "unique_non_null_count": int(non_null.nunique()),
            "duplicate_value_count": int(len(duplicates)),
            "duplicate_values": {
                str(json_value(value)): int(count)
                for value, count in duplicates.items()
            },
        }
    return result


def _value_counts(frame: Any, fields: tuple[str, ...]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for field in fields:
        if field not in frame.columns:
            continue
        counts = frame[field].value_counts(dropna=False).head(30)
        result[field] = {
            ("<null>" if json_value(value) is None else str(json_value(value))): int(
                count
            )
            for value, count in counts.items()
        }
    return result


def _coordinate_checks(frame: Any) -> dict[str, Any] | None:
    if not {"latitude", "longitude"}.issubset(frame.columns):
        return None

    from pyproj import Geod

    geod = Geod(ellps="WGS84")
    rows: list[dict[str, Any]] = []
    for index, row in frame.iterrows():
        latitude = parse_coordinate(row["latitude"])
        longitude = parse_coordinate(row["longitude"])
        geometry = row[frame.geometry.name]
        if latitude is None or longitude is None or geometry is None:
            continue
        if geometry.is_empty or geometry.geom_type != "Point":
            continue
        _, _, distance = geod.inv(
            longitude,
            latitude,
            float(geometry.x),
            float(geometry.y),
        )
        item = {
            "row_index": int(index),
            "distance_m": round(float(distance), 3),
            "attribute_lon_lat": [longitude, latitude],
            "geometry_lon_lat": [float(geometry.x), float(geometry.y)],
        }
        for field in ("idi_tuaria", "cdi_tuaria", "nome"):
            if field in frame.columns:
                item[field] = json_value(row[field])
        rows.append(item)

    distances = [row["distance_m"] for row in rows]
    return {
        "attributes_present_and_parseable": len(rows),
        "within_1_m": sum(distance <= 1 for distance in distances),
        "within_100_m": sum(distance <= 100 for distance in distances),
        "over_100_m": sum(distance > 100 for distance in distances),
        "over_1_km": sum(distance > 1000 for distance in distances),
        "over_10_km": sum(distance > 10000 for distance in distances),
        "largest_mismatches": sorted(
            rows, key=lambda row: row["distance_m"], reverse=True
        )[:20],
    }


def _port_outliers(frame: Any) -> dict[str, Any] | None:
    if not {"idi_tuaria", "tipo"}.issubset(frame.columns):
        return None

    west, south, east, north = BRAZIL_ENVELOPE
    geometry = frame.geometry
    outside = (
        (geometry.x < west)
        | (geometry.x > east)
        | (geometry.y < south)
        | (geometry.y > north)
    )
    rows: list[dict[str, Any]] = []
    for index, row in frame.loc[outside].iterrows():
        properties = {
            field: json_value(row[field])
            for field in PORT_FIELDS
            if field in frame.columns
        }
        classification, rationale = classify_port_outlier(properties)
        point = row[frame.geometry.name]
        properties.update(
            {
                "row_index": int(index),
                "geometry_lon_lat": [float(point.x), float(point.y)],
                "classification": classification,
                "rationale": rationale,
            }
        )
        rows.append(properties)
    return {
        "envelope_lon_lat": [west, south, east, north],
        "feature_count": len(rows),
        "classifications": dict(Counter(row["classification"] for row in rows)),
        "features": rows,
    }


def _audit_layer(path: Path, member: str, archive_members: list[str]) -> dict[str, Any]:
    try:
        import geopandas as gpd
    except ImportError as exc:
        raise ArchiveAuditError(
            "GeoPandas e o extra geoespacial do projeto são necessários: "
            "pip install -e .[geo]"
        ) from exc

    uri = f"zip://{path.resolve().as_posix()}!{member}"
    frame = gpd.read_file(uri, engine="pyogrio")
    geometry = frame.geometry
    non_null = geometry.notna()
    invalid = non_null & ~geometry.is_valid
    empty = non_null & geometry.is_empty

    id_candidates = (
        "idi_tuaria",
        "cdi_tuaria",
        "idseq",
        "idhidrovia",
        "idantaq",
    )
    result: dict[str, Any] = {
        "shapefile": member,
        "feature_count": int(len(frame)),
        "crs": str(frame.crs) if frame.crs is not None else None,
        "geometry_types": {
            str(name): int(count)
            for name, count in frame.geometry.geom_type.value_counts(
                dropna=False
            ).items()
        },
        "extent": [json_value(value) for value in frame.total_bounds],
        "geometry_quality": {
            "null": int((~non_null).sum()),
            "empty": int(empty.sum()),
            "invalid": int(invalid.sum()),
        },
        "fields": _field_summaries(frame),
        "identifier_checks": _identifier_summary(frame, id_candidates),
        "attribute_value_counts": _value_counts(
            frame,
            ("tipo", "situacao", "gestao", "navegacao", "cla_icacao", "snv"),
        ),
    }
    if int(invalid.sum()):
        result["invalid_geometry_rows"] = [
            int(index) for index in frame.index[invalid][:20]
        ]
    result["coordinate_attribute_checks"] = _coordinate_checks(frame)
    result["outside_brazil_envelope"] = _port_outliers(frame)
    result["license_or_terms_files"] = [
        name
        for name in archive_members
        if PurePosixPath(name)
        .name.casefold()
        .startswith(("license", "licenca", "licença", "copying", "terms"))
    ]
    return result


def audit_archive(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(path)

    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                raise ArchiveAuditError(f"Falha CRC no membro {bad_member!r}.")
            members = [
                info.filename for info in archive.infolist() if not info.is_dir()
            ]
            shapefiles = _shapefile_groups(members)
    except zipfile.BadZipFile as exc:
        raise ArchiveAuditError(f"ZIP inválido: {path}") from exc

    return {
        "file": path.name,
        "path": str(path.resolve()),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "zip_integrity": "passed",
        "members": members,
        "shapefile_components": shapefiles,
        "layers": [_audit_layer(path, item["shp"], members) for item in shapefiles],
    }


def audit_archives(portos: Path, ven: Path) -> dict[str, Any]:
    return {
        "audit_version": "1.0",
        "audited_at_utc": datetime.now(UTC).isoformat(),
        "sources": [
            audit_archive(portos),
            audit_archive(ven),
        ],
        "limitations": [
            "A envolvente do Brasil é apenas um filtro exploratório, não uma "
            "fronteira oficial.",
            "Distâncias entre coordenadas tabulares e geometria indicam "
            "divergência, não identificam por si só qual representação está correta.",
            "A auditoria não confirma licença, outorga, operação, navegabilidade, "
            "capacidade ou adequação para transporte de CO2.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audita ZIPs locais de Shapefiles da ANTAQ sem alterar as fontes."
    )
    parser.add_argument("--portos", type=Path, default=DEFAULT_PORTS)
    parser.add_argument("--ven", type=Path, default=DEFAULT_VEN)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    try:
        report = audit_archives(args.portos, args.ven)
    except (ArchiveAuditError, FileNotFoundError, PermissionError) as exc:
        print(f"Erro na auditoria: {exc}", file=sys.stderr)
        return 2

    payload = json.dumps(report, ensure_ascii=True, indent=2) + "\n"
    if args.output is None:
        sys.stdout.write(payload)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
        print(f"Relatório JSON gravado em {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
