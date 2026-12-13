import pytest

from geoinfra.screening import classify

CLEAR = {
    "length_km": 100.0,
    "km_group_a": 0.0,
    "km_group_b": 0.0,
    "km_mining_concession": 0.0,
    "km_unknown": 0.0,
    "distance_ti_quilombola_km": 10.0,
}


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({}, "SCREENING_PASS"),
        ({"km_group_a": 0.1}, "REJECTED"),
        ({"km_group_b": 0.1}, "RESTRICTED"),
        ({"distance_ti_quilombola_km": 5.0}, "RESTRICTED"),
        ({"km_mining_concession": 1.0}, "RESTRICTED"),
        ({"km_unknown": 6.0, "km_group_b": 1.0}, "INSUFFICIENT_DATA"),
        ({"km_unknown": 6.0, "km_group_a": 1.0}, "REJECTED"),
    ],
)
def test_classification_precedence(change, expected):
    label, reasons = classify({**CLEAR, **change})
    assert label == expected
    assert bool(reasons) == (expected != "SCREENING_PASS")


def test_unevaluated_criterion_never_passes():
    with pytest.raises(KeyError):
        classify({"length_km": 1.0, "km_group_a": 0.0})
