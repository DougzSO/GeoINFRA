"""Lote 9: units, cost boundaries and traceability of the TTEA."""

import csv
import json
from pathlib import Path

import pytest

from geoinfra import ttea

ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = ttea.load_parameters(ROOT / "data" / "assumptions")


def test_capital_recovery_factor():
    assert ttea.capital_recovery_factor(0.08, 40) == pytest.approx(0.083860, 1e-5)
    assert ttea.capital_recovery_factor(0, 20) == pytest.approx(0.05)
    with pytest.raises(ValueError):
        ttea.capital_recovery_factor(0.08, 0)


def test_pipeline_matches_source_equation():
    # 1000 t/d at CF 0.8 over 100 km, FT 1.10, worked from the source equation.
    cost = ttea.pipeline_cost(292_000, 100, PARAMETERS)
    capex = 1.10 * 100 * 9970 * 1000**0.35 * 100**0.13
    assert cost.capex == pytest.approx(capex)
    assert cost.capex_annual == pytest.approx(0.15 * capex)
    assert cost.om_annual == pytest.approx(0.025 * capex)
    assert cost.lcot == pytest.approx(0.175 * capex / 292_000)
    assert cost.lcot_per_tkm == pytest.approx(cost.lcot / 100)
    assert cost.flags == ()
    assert (cost.basis.currency, cost.basis.year) == ("USD", 2005)


def test_pipeline_scale_effects_variants_and_flags():
    small = ttea.pipeline_cost(0.5e6, 200, PARAMETERS)
    large = ttea.pipeline_cost(5e6, 200, PARAMETERS)
    assert large.lcot < small.lcot
    low, high = (
        ttea.pipeline_cost(2.5e6, 200, PARAMETERS, v).lcot for v in ("low", "high")
    )
    assert low < ttea.pipeline_cost(2.5e6, 200, PARAMETERS).lcot < high
    assert ttea.pipeline_cost(0.1e6, 10, PARAMETERS).flags == (
        "flow_outside_source_range",
        "length_outside_source_range",
    )


def test_unit_rates_do_not_invent_capex():
    rail = ttea.unit_rate_cost("rail", 1e6, 100, PARAMETERS)
    assert rail.lcot == pytest.approx(6.4)
    assert rail.capex is None and rail.om_annual is None
    assert "reference_year_unknown" in rail.flags
    assert ttea.unit_rate_cost("road", 1e6, 100, PARAMETERS).lcot == pytest.approx(11.1)
    with pytest.raises(ValueError):
        ttea.unit_rate_cost("barge", 1e6, 100, PARAMETERS)
    with pytest.raises(ValueError):
        ttea.unit_rate_cost("road", 0, 100, PARAMETERS)


def test_break_even_only_on_comparable_bases():
    def curve(mode):
        return lambda d: ttea.unit_rate_cost(mode, 1e6, d, PARAMETERS)

    assert ttea.break_even_km(curve("road"), curve("rail"), 1, 800) == pytest.approx(
        2 / 0.067, abs=0.02
    )
    assert ttea.break_even_km(curve("road"), curve("rail"), 100, 800) is None
    with pytest.raises(ValueError):
        ttea.break_even_km(
            curve("road"),
            lambda d: ttea.pipeline_cost(1e6, d, PARAMETERS),
            10,
            500,
        )


def test_pipeline_length_limits_are_inclusive():
    def flagged(km):
        flags = ttea.pipeline_cost(2.5e6, km, PARAMETERS).flags
        return "length_outside_source_range" in flags

    assert [flagged(km) for km in (99.9, 100, 500, 500.1)] == [True, False, False, True]


def test_unverified_parameters_block_comparisons():
    records = {k: dict(v) for k, v in PARAMETERS.items()}
    records["RAIL-HANDLING"]["status"] = "extracted"

    def curve(mode):
        return lambda d: ttea.unit_rate_cost(mode, 1e6, d, records)

    assert ttea.UNVERIFIED_FLAG in curve("rail")(100).flags
    assert ttea.UNVERIFIED_FLAG not in curve("road")(100).flags
    with pytest.raises(ValueError, match="Unverified"):
        ttea.break_even_km(curve("road"), curve("rail"), 1, 800)


@pytest.mark.parametrize(
    "change,message",
    [
        ({"status": "extracted"}, "Unverified"),
        ({"reference_year": "2018"}, "different monetary bases"),
        ({"unit": "USD/t"}, "different monetary bases"),
    ],
)
def test_published_points_need_one_verified_basis(change, message):
    rows = ttea.read_rows(ROOT / "data" / "assumptions" / "published-unit-costs.csv")
    with pytest.raises(ValueError, match=message):
        ttea.published_series([{**rows[0], **change}, *rows[1:]])


def test_crossing_from_published_points():
    pipe = {180: 9.3, 500: 20.4}
    ship = {180: 13.5, 500: 14.8}
    assert ttea.crossing_from_points(pipe, ship) == pytest.approx(317.14, abs=0.01)
    assert ttea.crossing_from_points({180: 1, 500: 2}, ship) is None


def test_every_parameter_is_traceable():
    for identifier, record in PARAMETERS.items():
        assert record["source_id"], identifier
        assert record["unit"], identifier
        if record["source_id"] != "geoinfra-hypothesis":
            assert record["source_url"].startswith("https://"), identifier
            assert record["accessed_on"], identifier


def test_hypotheses_are_never_marked_as_verified(tmp_path):
    for identifier in ("PIPE-FL", "PIPE-FT"):
        assert PARAMETERS[identifier]["status"] == "to_research"
    for name in ("cost-assumptions.csv", "parameter-register.csv"):
        rows = (ROOT / "data" / "assumptions" / name).read_text("utf-8").split("\n")
        rows = [
            r.replace(",to_research", ",checked") if r.startswith("PIPE-FL,") else r
            for r in rows
        ]
        (tmp_path / name).write_text("\n".join(rows), encoding="utf-8")
    with pytest.raises(ValueError, match="hypothesis"):
        ttea.load_parameters(tmp_path)


def test_committed_outputs_are_current(tmp_path):
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import run_ttea
    finally:
        sys.path.pop(0)
    run_ttea.build(tmp_path)
    committed = ROOT / "data" / "ttea"
    for name in ("lcot_curves.csv", "break_even.csv"):
        with (tmp_path / name).open(encoding="utf-8", newline="") as new:
            with (committed / name).open(encoding="utf-8", newline="") as old:
                assert list(csv.reader(new)) == list(csv.reader(old)), name
    assert json.loads((tmp_path / "manifest.json").read_text("utf-8")) == json.loads(
        (committed / "manifest.json").read_text("utf-8")
    )
