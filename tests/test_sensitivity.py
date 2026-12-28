"""M7: curves, breakeven distances and tornado."""

import importlib.util
from pathlib import Path

import pytest

from geoinfra import sensitivity as s
from geoinfra.od_pricing import price


def _rows(mode, lcots):
    return [
        {"annual_t": 1.0, "mode": mode, "km": km, "lcot": v, "out_of_domain": False}
        for km, v in zip((0.0, 100.0, 200.0), lcots, strict=True)
    ]


def test_crossing_is_interpolated_and_only_listed_when_the_order_swaps() -> None:
    rows = _rows("a", (1.0, 3.0, 5.0)) + _rows("b", (2.0, 2.0, 2.0))
    rows += _rows("c", (9.0, 9.0, 9.0))
    (found,) = s.crossings(rows)
    assert (found["cheaper_below"], found["cheaper_above"]) == ("a", "b")
    assert found["km"] == pytest.approx(50.0)


def test_curve_point_is_the_price_the_portal_computes() -> None:
    (row,) = s.lcot_curves([1e6], [150.0], modes=["road"])
    leg = [{"id": "x", "legs": [{"mode": "road", "km": 150.0}]}]
    assert row["lcot"] == pytest.approx(price(1e6, leg)["alternatives"][0]["lcot"])


def test_tornado_orders_bars_and_skips_factors_of_other_modes() -> None:
    factors = [
        s.Factor("flow", "test", {"annual_t_factor": 0.5}, {"annual_t_factor": 2.0}),
        s.Factor(
            "terrain",
            "test",
            {"cost_overrides": {"PIPE-FT": 1.0}},
            {"cost_overrides": {"PIPE-FT": 1.3}},
            modes=("pipeline",),
        ),
    ]
    pipe = s.tornado("pipeline", 1e6, 200.0, factors)
    assert [b["factor"] for b in pipe["bars"]] == ["flow", "terrain"]
    terrain = pipe["bars"][1]
    assert terrain["lcot_low"] < pipe["lcot"] < terrain["lcot_high"]
    road = s.tornado("road", 1e6, 200.0, factors)
    assert [b["factor"] for b in road["bars"]] == ["flow"]
    assert road["bars"][0]["swing"] == pytest.approx(0.0)  # linear unit rate


def test_the_portal_copy_is_what_the_script_generates(tmp_path) -> None:
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "build_sensitivity", root / "scripts" / "build_sensitivity.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    script.generate(tmp_path / "docs", tmp_path / "site")
    made = sorted(p for p in (tmp_path / "site").rglob("*") if p.is_file())
    assert len(made) == 6  # m7.json, three curve figures and two tornados
    for path in made:
        committed = root / "site" / path.relative_to(tmp_path / "site")
        assert committed.read_text(encoding="utf-8") == path.read_text(encoding="utf-8")
