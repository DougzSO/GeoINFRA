"""Brazilian gas-pipeline comparison line of the M7 (ADR-0043)."""

from __future__ import annotations

import pytest

from geoinfra.costs.brazil_reference import BrazilReference
from geoinfra.costs.harmonize import Indices, harmonize
from geoinfra.sensitivity import chain_cost


@pytest.fixture(scope="module")
def reference() -> BrazilReference:
    return BrazilReference.load()


@pytest.fixture(scope="module")
def indices() -> Indices:
    return Indices.load()


def test_reference_keeps_source_values(reference: BrazilReference) -> None:
    # ANP NT 015/2019-SIM, Tabela 6: 11 gas pipelines, outliers excluded
    assert (reference.usd_per_metre_inch, reference.sd, reference.n) == (
        79.67,
        28.16,
        11,
    )
    assert reference.base_year == 2019
    assert "HIPÓTESE" in reference.origin


def test_capex_per_km_is_value_times_diameter_times_1000_m(
    reference: BrazilReference, indices: Indices
) -> None:
    same_year = reference.capex_per_km(12, indices, 2019)
    assert same_year == pytest.approx(79.67 * 12 * 1000)
    in_2024 = harmonize(
        79.67, "USD", 2019, indices, target_year=2024, target_currency="USD"
    ).value
    assert reference.capex_per_km(12, indices, 2024) == pytest.approx(
        in_2024 * 12 * 1000
    )


def test_spread_moves_one_standard_deviation(
    reference: BrazilReference, indices: Indices
) -> None:
    mid = reference.capex_per_km(8, indices, 2019)
    assert reference.capex_per_km(8, indices, 2019, spread=1) == pytest.approx(
        mid * (79.67 + 28.16) / 79.67
    )
    with pytest.raises(ValueError, match="zero or below"):
        reference.capex_per_km(8, indices, 2019, spread=-3)


@pytest.mark.parametrize("bad", [None, 0, -4, float("nan"), float("inf")])
def test_no_default_diameter(
    reference: BrazilReference, indices: Indices, bad: float | None
) -> None:
    with pytest.raises(ValueError, match="diameter_in is required"):
        reference.capex_per_km(bad, indices, 2024)


def test_equivalent_diameter_reproduces_the_model_cost_per_km(
    reference: BrazilReference, indices: Indices
) -> None:
    model = chain_cost("pipeline", 1e6, 100)
    per_km = model["capex"] / model["km_total"]
    diameter = reference.equivalent_diameter_in(per_km, indices, 2024)
    assert reference.capex_per_km(diameter, indices, 2024) == pytest.approx(per_km)


def test_pipeline_lcot_scales_with_capex_per_km() -> None:
    """The report scales the central LCOT by the CAPEX ratio; this needs a constant."""
    central = chain_cost("pipeline", 1e6, 100)
    low = chain_cost("pipeline", 1e6, 100, {"variant": "low"})
    assert low["annual_total"] / low["capex"] == pytest.approx(
        central["annual_total"] / central["capex"]
    )


def test_committed_m7_results_include_the_reference_line(tmp_path) -> None:
    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "build_sensitivity", root / "scripts" / "build_sensitivity.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    script.generate(tmp_path)
    for name in ("README.md", "referencia-brasileira.csv"):
        committed = (root / "docs" / "results" / "m7" / name).read_text("utf-8")
        assert committed == (tmp_path / name).read_text("utf-8"), name
