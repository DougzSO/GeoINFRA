"""Cost engine (geoinfra.costs): Lote 9 parity, audit points, propagation, classes."""

import csv
import importlib.util
import re
import sys
from pathlib import Path

import pytest

from geoinfra import costs, ttea
from geoinfra.costs import classes, pipeline
from geoinfra.costs.registry import ModeSpec, register_mode
from geoinfra.costs.types import FLAG_OUT_OF_DOMAIN, NOT_INCLUDED, ORIGINS

ROOT = Path(__file__).resolve().parents[1]
LOTE9 = ttea.load_parameters(ROOT / "data" / "assumptions")
INDICES = costs.Indices.load()


# ---- Lote 9 parity ------------------------------------------------------------


@pytest.mark.parametrize("variant", ["low", "central", "high"])
@pytest.mark.parametrize("annual_t", [100_000, 292_000, 1_500_000, 5_840_000])
@pytest.mark.parametrize("length_km", [50, 100, 300, 500, 900])
def test_pipeline_reproduces_lote9(variant, annual_t, length_km):
    old = ttea.pipeline_cost(annual_t, length_km, LOTE9, variant)
    new = costs.compute("pipeline", annual_t, length_km, variant=variant)
    assert new.annual_total == pytest.approx(old.annual_total, rel=1e-12)
    assert new.capex == pytest.approx(old.capex, rel=1e-12)
    assert new.items["capex_annualized"] == pytest.approx(old.capex_annual, rel=1e-12)
    assert new.items["om"] == pytest.approx(old.om_annual, rel=1e-12)
    assert (new.currency, new.base_year) == ("USD", 2005)
    assert (FLAG_OUT_OF_DOMAIN in new.flags) == (
        "flow_outside_source_range" in old.flags
    )


@pytest.mark.parametrize("mode", ["road", "rail"])
@pytest.mark.parametrize("annual_t", [10_000, 300_000])
@pytest.mark.parametrize("distance_km", [30, 400, 900])
def test_road_rail_reproduce_lote9(mode, annual_t, distance_km):
    old = ttea.unit_rate_cost(mode, annual_t, distance_km, LOTE9)
    new = costs.compute(mode, annual_t, distance_km)
    assert new.annual_total == pytest.approx(old.annual_total, rel=1e-12)
    assert new.currency == "USD"
    assert new.base_year == 2017  # HIPÓTESE; Lote 9 left the year as not_stated


# ---- equations at the points conferred in the audit (section 3.1, 3.2) --------


def test_equations_at_audit_points():
    # 1000 t/d, CF 0.8 -> annual 292,000 t. Ccap = K m^A L^B; Ctotal = FL FT L Ccap.
    for variant, (k, a, b, ft) in {
        "central": (9970, 0.35, 0.13, 1.1),
        "low": (8500, 0.35, 0.06, 1.0),
        "high": (4100, 0.5, 0.13, 1.3),
    }.items():
        for length in (100, 500):
            expected = 1.0 * ft * length * k * 1000**a * length**b
            got = costs.compute("pipeline", 292_000, length, variant=variant)
            assert got.capex == pytest.approx(expected, rel=1e-12)
            assert got.annual_total == pytest.approx(
                expected * (0.15 + 0.025), rel=1e-12
            )
    low, mid, high = (
        costs.compute("pipeline", 292_000, 100, variant=v, ft=1.1).annual_total
        for v in ("low", "central", "high")
    )
    assert low < mid < high  # order holds inside the domain (audit 3.1)
    road = costs.compute("road", 1000, 100)
    assert road.annual_total == pytest.approx(0.111 * 100 * 1000)
    rail = costs.compute("rail", 1000, 100)
    assert rail.annual_total == pytest.approx(0.044 * 100 * 1000 + 2 * 1000)


# ---- labels, domain, information flags -----------------------------------------


def test_envelope_label_only_on_low_and_high():
    assert costs.compute("pipeline", 292_000, 100).labels == ()
    for variant in ("low", "high"):
        labels = costs.compute("pipeline", 292_000, 100, variant=variant).labels
        assert labels == ("envelope de estudos, não intervalo de confiança",)


@pytest.mark.parametrize("annual_t", [100_000, 6_000_000])  # 342 and 20,548 t/d
def test_flow_outside_domain_is_computed_and_flagged(annual_t):
    result = costs.compute("pipeline", annual_t, 200)
    assert FLAG_OUT_OF_DOMAIN in result.flags
    assert result.annual_total > 0  # not blocked


def test_length_outside_figure_range_is_information_only():
    for length in (20, 900):
        result = costs.compute("pipeline", 292_000, length)
        assert result.flags == ()
        assert any("faixa das figuras" in i for i in result.info)


def test_terrain_factor_is_editable_and_marked_user():
    default = costs.compute("pipeline", 292_000, 100)
    edited = costs.compute("pipeline", 292_000, 100, ft=1.5)
    assert edited.annual_total == pytest.approx(default.annual_total * 1.5 / 1.1)
    assert (
        edited.origins["PIPE-FT"] == "USUÁRIO"
        and default.origins["PIPE-FT"] == "HIPÓTESE"
    )
    assert any(
        "FT fora da lista" in i
        for i in costs.compute("pipeline", 292_000, 100, ft=1.8).info
    )


def test_seal_rule_adr_0023():
    result = costs.compute("pipeline", 292_000, 100)
    assert result.seal == ("LITERATURA", "HIPÓTESE")  # both coexist
    edited = costs.compute("pipeline", 292_000, 100, overrides={"PIPE-FL": 1.2})
    assert edited.origins["PIPE-FL"] == "USUÁRIO"
    all_user = costs.compute(
        "road", 1000, 10, overrides={"TRUCK-RATE": 0.2, "STOL-BASE-YEAR": 2020}
    )
    assert all_user.seal == ()  # only USUÁRIO parameters entered


# ---- "não incluído" propagation ------------------------------------------------


def test_unpriced_items_are_none_never_zero():
    for mode in ("pipeline", "road", "rail"):
        result = costs.compute(mode, 292_000, 100)
        assert not result.complete
        spec = costs.MODES[mode]
        for item in spec.unpriced_items:
            assert result.items[item] is None
        shown = costs.registry.describe(result)
        assert all(shown[i] == NOT_INCLUDED for i in spec.unpriced_items)
        included = sum(v for v in result.items.values() if v is not None)
        assert result.annual_total == pytest.approx(included)


def test_mandatory_not_included_statements():
    assert "liquefação não incluída" in costs.compute("road", 1000, 100).not_included
    rail = costs.compute("rail", 1000, 100).not_included
    assert "descarga, recondicionamento e ramal no destino não incluídos" in rail
    assert (
        "compressão não incluída"
        in costs.compute("pipeline", 292_000, 100).not_included
    )


def test_unpriced_parameters_cannot_be_edited_into_cost():
    with pytest.raises(ValueError):
        costs.compute("pipeline", 292_000, 100, overrides={"UNPRICED-COMPRESSION": 5})


def test_not_included_survives_harmonization():
    result = costs.compute("pipeline", 292_000, 100)
    converted = costs.harmonize_result(result, INDICES)
    assert (
        converted["compression"]["BRL"] is None
        and converted["conditioning"]["USD"] is None
    )
    assert converted["annual_total"]["BRL"].original == result.annual_total


# ---- registry -------------------------------------------------------------------


def test_new_mode_needs_only_a_registry_entry():
    def barge(annual_t, distance_km, params):
        return costs.CostResult(
            "barge_test", None, annual_t, distance_km, "USD", 2020, 1.0, {}, ("tudo",)
        )

    register_mode(ModeSpec("barge_test", barge, (), {}, ("tudo",)))
    try:
        assert costs.compute("barge_test", 10, 10, params={}).annual_total == 1.0
        with pytest.raises(ValueError):
            register_mode(ModeSpec("barge_test", barge, (), {}, ()))
    finally:
        costs.MODES.pop("barge_test")
    with pytest.raises(ValueError):
        costs.compute("barge_test", 10, 10)


def test_invalid_inputs():
    for bad in (0, -1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            costs.compute("pipeline", bad, 100)
    with pytest.raises(ValueError):
        costs.compute("pipeline", 1000, 100, variant="max")


# ---- traceability --------------------------------------------------------------


def test_every_parameter_has_origin_unit_and_abnt_source():
    for param in costs.load_params().values():
        assert param.origin in ORIGINS and param.unit and param.source_ref
        if param.id.startswith(
            "UNPRICED-"
        ):  # no source by definition; value stays None
            assert param.value is None
            continue
        assert re.match(r"^(Mc)?[A-ZÀ-Ú]{3,}", param.source_ref), (
            param.id
        )  # ABNT (SURNAME)
        if param.origin == "LITERATURA":
            assert param.source_url, param.id
            assert "Acesso em:" in param.source_ref, param.id
    assert costs.load_params()["STOL-BASE-YEAR"].origin == "HIPÓTESE"
    assert costs.load_params()["PIPE-FL"].origin == "HIPÓTESE"


def test_parameter_file_agrees_with_lote9_registers():
    params = costs.load_params()
    for name, key in (
        ("cost-assumptions.csv", "cost_id"),
        ("parameter-register.csv", "parameter_id"),
    ):
        with (ROOT / "data" / "assumptions" / name).open(
            encoding="utf-8", newline=""
        ) as handle:
            for row in csv.DictReader(handle):
                ident = row[key]
                if ident in params and ident != "PIPE-FT":
                    assert params[ident].value == pytest.approx(float(row["value"])), (
                        ident
                    )
    assert (params["PIPE-FT"].lower_bound, params["PIPE-FT"].upper_bound) == (1.0, 1.3)


# ---- currency and deflator ------------------------------------------------------


def test_indices_have_manifest_sha_and_cover_years():
    import json

    raw = json.loads(
        (ROOT / "data" / "assumptions" / "cost-indices.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        INDICES.last_complete_year == 2024
    )  # no complete 2025 CPI-U (Oct 2025 missing)
    assert {2005, 2017, 2024} <= set(INDICES.cpi_u) & set(INDICES.ptax)
    for key in ("cpi_u_annual_avg", "ptax_annual_mean"):
        manifest = raw[key]["manifest"]
        assert manifest["accessed_on"] and manifest["url"] and manifest["files"]
        assert all(len(f["sha256"]) == 64 for f in manifest["files"])


def test_harmonize_usd_to_brl_by_hand():
    out = costs.harmonize(1000.0, "USD", 2005, INDICES, 2024, "BRL")
    expected = 1000 * INDICES.cpi_u[2024] / INDICES.cpi_u[2005] * INDICES.ptax[2024]
    assert out.value == pytest.approx(expected)
    assert (out.original, out.original_currency, out.original_year) == (
        1000.0,
        "USD",
        2005,
    )
    usd = costs.harmonize(1000.0, "USD", 2005, INDICES, 2024, "USD")
    assert usd.value == pytest.approx(1000 * INDICES.cpi_u[2024] / INDICES.cpi_u[2005])
    assert out.value == pytest.approx(usd.value * INDICES.ptax[2024])


def test_harmonize_published_index_values():
    # BLS CPI-U annual averages and BCB PTAX annual means, as fetched (checked by hand).
    assert INDICES.cpi_u[2005] == pytest.approx(195.292)
    assert INDICES.cpi_u[2017] == pytest.approx(245.120)
    assert INDICES.cpi_u[2024] == pytest.approx(313.689)
    assert 5.3 < INDICES.ptax[2024] < 5.5


def test_harmonize_round_trip_and_same_basis():
    there = costs.harmonize(500.0, "USD", 2017, INDICES, 2024, "BRL")
    back = costs.harmonize(there.value, "BRL", 2024, INDICES, 2024, "USD")
    assert back.value == pytest.approx(
        500.0 * INDICES.cpi_u[2024] / INDICES.cpi_u[2017]
    )
    same = costs.harmonize(500.0, "USD", 2024, INDICES, 2024, "USD")
    assert same.value == pytest.approx(500.0)


def test_harmonize_defaults_unknown_year_and_bad_currency():
    default = costs.harmonize(1.0, "USD", 2005, INDICES)
    assert (default.year, default.currency) == (2024, "BRL")
    with pytest.raises(ValueError):
        costs.harmonize(1.0, "USD", None, INDICES)
    with pytest.raises(ValueError):
        costs.harmonize(1.0, "USD", 1999, INDICES)
    with pytest.raises(ValueError):
        costs.harmonize(1.0, "GBP", 2005, INDICES)


def test_harmonized_result_keeps_both_bases():
    result = costs.compute("road", 100_000, 200)
    both = costs.harmonize_result(result, INDICES, 2024)["annual_total"]
    assert set(both) == {"BRL", "USD"}
    assert (
        both["USD"].original == result.annual_total
        and both["USD"].original_year == 2017
    )
    assert both["BRL"].value == pytest.approx(both["USD"].value * INDICES.ptax[2024])


# ---- capacity classes -----------------------------------------------------------


def test_classes_cover_domain_and_price_at_upper_bound():
    table = costs.pipeline_capacity_classes(6)
    assert table.k == 6 and table.classes[0].flow_lower_t_per_day == pytest.approx(1000)
    assert table.classes[-1].flow_upper_t_per_day == pytest.approx(20000)
    params = costs.load_params()
    for cls in table.classes:
        cost = pipeline.capex_per_km(cls.flow_upper_t_per_day, 300, "central", params)
        assert cls.fixed_cost_per_km_per_year == pytest.approx(1.0 * 1.1 * cost * 0.175)
        assert cls.capacity_t_per_year == pytest.approx(
            cls.flow_upper_t_per_day * 365 * 0.8
        )
    caps = [c.capacity_t_per_year for c in table.classes]
    assert caps == sorted(caps)


@pytest.mark.parametrize("variant", ["low", "central", "high"])
@pytest.mark.parametrize("k", [4, 6, 8])
def test_discretization_error_matches_brute_force(variant, k):
    table = costs.pipeline_capacity_classes(k, variant=variant)
    params = costs.load_params()
    exponent = params[f"PIPE-A-{variant.upper()}"].value
    worst = 0.0
    for cls in table.classes:
        for step in range(201):
            q = cls.flow_lower_t_per_day * (
                cls.flow_upper_t_per_day / cls.flow_lower_t_per_day
            ) ** (step / 200)
            true = pipeline.capex_per_km(q, 300, variant, params)
            priced = pipeline.capex_per_km(
                cls.flow_upper_t_per_day, 300, variant, params
            )
            assert priced >= true  # upper bound never under-states
            worst = max(worst, priced / true - 1)
    assert table.max_relative_error == pytest.approx(worst, rel=1e-9)
    assert table.max_relative_error == pytest.approx((20.0 ** (1 / k)) ** exponent - 1)


def test_error_shrinks_with_k_and_is_reported(capsys):
    report = classes.discretization_error_report((4, 6, 8))
    for variant in pipeline.VARIANTS:
        assert report[(variant, 4)] > report[(variant, 6)] > report[(variant, 8)] > 0
    with capsys.disabled():
        print("\nmax relative error of the discretization (upper-bound pricing):")
        for (variant, k), error in sorted(report.items()):
            print(f"  {variant:8s} K={k}: {error:.1%}")


def test_class_inputs_are_validated():
    with pytest.raises(ValueError):
        costs.pipeline_capacity_classes(0)
    with pytest.raises(ValueError):
        classes.class_edges(1000, 20000, 4, "log")
    linear = costs.pipeline_capacity_classes(4, spacing="linear")
    assert (
        linear.max_relative_error
        > costs.pipeline_capacity_classes(4).max_relative_error
    )


# ---- acquisition script parsers (no network) -----------------------------------


def _script():
    spec = importlib.util.spec_from_file_location(
        "fetch_cost_indices", ROOT / "scripts" / "fetch_cost_indices.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["fetch_cost_indices"] = module
    spec.loader.exec_module(module)
    return module


def test_fetch_parsers():
    mod = _script()
    months = [
        {"year": "2020", "period": f"M{m:02d}", "value": "100.0"} for m in range(1, 13)
    ]
    months.append({"year": "2021", "period": "M10", "value": "-"})  # missing month
    months += [
        {"year": "2021", "period": f"M{m:02d}", "value": "110.0"} for m in (1, 2)
    ]
    payload = {"Results": {"series": [{"data": months}]}}
    assert mod.parse_bls_api(payload) == {2020: 100.0}  # incomplete 2021 is dropped
    payload["Results"]["series"][0]["data"].append(
        {"year": "2021", "period": "M13", "value": "321.9"}
    )
    assert mod.parse_bls_api(payload)[2021] == 321.9  # published average wins
    flat = (
        "series_id\tyear\tperiod\tvalue\n"
        "CUUR0000SA0\t2005\tM13\t195.292\n"
        "CUUR0000SA0\t2005\tM01\t190.7\n"
    )
    assert mod.parse_bls_flat(flat) == {2005: 195.292}
    daily = mod.parse_sgs(
        [{"data": "03/01/2005", "valor": "2.0"}, {"data": "04/01/2005", "valor": "4.0"}]
    )
    means, counts = mod.annual_mean(daily)
    assert means == {2005: 3.0} and counts == {2005: 2}
    assert mod.year_windows(2025) == [(2005, 2014), (2015, 2024), (2025, 2025)]


def test_euro_source_is_deflated_by_hicp_and_converted_at_the_target_year():
    got = costs.harmonize(5.3, "EUR", 2009, INDICES, 2024, "USD")
    factor = INDICES.hicp_ea[2024] / INDICES.hicp_ea[2009]
    assert got.value == pytest.approx(5.3 * factor * INDICES.usd_per_eur[2024])
    with pytest.raises(ValueError):
        costs.harmonize(1.0, "USD", 2024, INDICES, 2024, "EUR")
