from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

import pytest

from geoinfra.antaq_archives import (
    ArchiveAuditError,
    audit_archive,
    classify_port_outlier,
    parse_coordinate,
)


def test_coordinate_parser_handles_degree_marker_and_rejects_non_finite() -> None:
    assert parse_coordinate("-23,5°") == -23.5
    assert parse_coordinate("nan") is None
    assert parse_coordinate("not a coordinate") is None


def test_international_port_outlier_classification_is_cautious() -> None:
    status, reason = classify_port_outlier(
        {
            "nome": "Singapore",
            "tipo": "Porto Internacional",
            "cdi_tuaria": "SGSIN",
        }
    )
    assert status == "probable_international_reference"
    assert "não confirma outorga" in reason

    status, _ = classify_port_outlier(
        {
            "nome": "New Orleans International Apt",
            "tipo": "Porto Internacional",
            "cdi_tuaria": "USMSY",
        }
    )
    assert status == "inconclusive"


def _write_shapefile_zip(directory: Path) -> Path:
    geopandas = pytest.importorskip("geopandas")
    pytest.importorskip("pyogrio")
    from shapely.geometry import Point

    frame = geopandas.GeoDataFrame(
        {
            "idi_tuaria": [1, 2],
            "idseq": [0, 0],
            "cdi_tuaria": ["BRAAA", "SGSIN"],
            "nome": ["Porto local", "Singapore"],
            "tipo": ["Porto Público", "Porto Internacional"],
            "situacao": ["Operando", "Operando"],
            "gestao": ["Pública", "Desconhecida"],
            "cidade": ["Santos", None],
            "estado": ["SP", None],
            "latitude": ["-23.9600°", "1.26861°"],
            "longitude": ["-46.3300°", "103.846389°"],
            "loc_izacao": [None, None],
            "fonte": ["teste", "teste"],
        },
        geometry=[Point(-46.33, -23.96), Point(103.846389, 1.26861)],
        crs="EPSG:4674",
    )
    shapefile = directory / "fixture.shp"
    frame.to_file(shapefile, driver="ESRI Shapefile", engine="pyogrio", index=False)
    archive_path = directory / "fixture.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for item in directory.glob("fixture.*"):
            if item.suffix.lower() != ".zip":
                archive.write(item, item.name)
    return archive_path


def test_audit_archive_reports_integrity_ids_and_outlier(tmp_path: Path) -> None:
    archive_path = _write_shapefile_zip(tmp_path)
    original_hash = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    report = audit_archive(archive_path)

    assert report["zip_integrity"] == "passed"
    assert report["sha256"] == original_hash
    layer = report["layers"][0]
    assert layer["feature_count"] == 2
    assert layer["crs"] == "EPSG:4674"
    assert layer["geometry_quality"] == {"null": 0, "empty": 0, "invalid": 0}
    assert layer["identifier_checks"]["idseq"]["unique_non_null_count"] == 1
    assert layer["coordinate_attribute_checks"]["within_1_m"] == 2
    outliers = layer["outside_brazil_envelope"]
    assert outliers["feature_count"] == 1
    assert outliers["features"][0]["cdi_tuaria"] == "SGSIN"
    assert (
        outliers["features"][0]["classification"] == "probable_international_reference"
    )


def test_audit_archive_counts_invalid_geometries(tmp_path: Path) -> None:
    geopandas = pytest.importorskip("geopandas")
    pytest.importorskip("pyogrio")
    from shapely.geometry import Polygon

    frame = geopandas.GeoDataFrame(
        {"feature_id": [1]},
        geometry=[
            Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)]),
        ],
        crs="EPSG:4674",
    )
    shapefile = tmp_path / "invalid.shp"
    frame.to_file(shapefile, driver="ESRI Shapefile", engine="pyogrio", index=False)
    archive_path = tmp_path / "invalid.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for item in tmp_path.glob("invalid.*"):
            if item.suffix.lower() != ".zip":
                archive.write(item, item.name)

    report = audit_archive(archive_path)

    assert report["layers"][0]["geometry_quality"]["invalid"] == 1


def test_audit_archive_rejects_missing_shapefile_components(tmp_path: Path) -> None:
    archive_path = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("sample.shp", b"not a shapefile")

    with pytest.raises(ArchiveAuditError, match="Componentes ausentes"):
        audit_archive(archive_path)
