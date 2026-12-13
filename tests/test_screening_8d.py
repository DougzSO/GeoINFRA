import json
from pathlib import Path

import pytest

from geoinfra.screening import APP_TEXT, CRITERIA, assess

CLEAR = {"length_km": 100.0, "km_uso_desconhecido": 0.0} | {
    criterion[0]: 0.0 for criterion in CRITERIA
}
SITE_DATA = Path(__file__).resolve().parents[1] / "site" / "static"


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({}, "NO_CONFLICT"),
        ({"app_car_km": 0.1}, "REQUIRES_ASSESSMENT"),
        ({"km_rppn": 1.0}, "REQUIRES_ASSESSMENT"),
        ({"km_uc_protecao_integral": 0.1}, "INCOMPATIBLE"),
        ({"km_uso_desconhecido": 6.0, "app_car_km": 1.0}, "INSUFFICIENT_DATA"),
    ],
)
def test_assessment_precedence(change, expected):
    assert assess(CLEAR | change)[0] == expected


def test_distance_to_indigenous_land_does_not_classify():
    assert assess(CLEAR | {"distance_ti_quilombola_km": 0.1})[0] == "NO_CONFLICT"


def test_declared_app_is_never_called_validated():
    reason = assess(CLEAR | {"app_car_km": 2.0})[1][0]
    assert reason["text"] == APP_TEXT
    assert "validação não confirmada" in reason["text"]


def test_missing_metric_raises():
    with pytest.raises(KeyError):
        assess({"length_km": 1.0, "km_uso_desconhecido": 0.0})


def test_public_files_hold_no_heritage_geometry_or_counts():
    for path in SITE_DATA.rglob("*.geojson"):
        for feature in json.loads(path.read_text("utf-8"))["features"]:
            properties = feature["properties"]
            assert properties.get("class") not in ("sitio_arqueologico", "caverna")
            assert not [k for k in properties if k.startswith(("n_sitios", "n_cav"))]
