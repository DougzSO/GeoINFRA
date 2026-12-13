import pytest

from geoinfra.emissions import classify_co2


@pytest.mark.parametrize(
    ("main", "biogenic", "scope1_t", "expected"),
    [
        (620.53, None, 0, "reported_value"),
        (5.3, None, 14_752_268.8, "inconsistent_with_record"),
        (0, None, 374_243.5, "zero_contradicted"),
        (0, 260.9, None, "biogenic_only"),
        (None, 145.5, None, "biogenic_only"),
        (0, 0, None, "zero_unverified"),
        (None, None, None, "not_reported"),
        ("", None, None, "not_reported"),
    ],
)
def test_classify_co2(main, biogenic, scope1_t, expected):
    assert classify_co2(main, biogenic, scope1_t) == expected
