"""Pricing of free origin-destination chains (ADR-0040): ship mode, chain items, parity.

``geoinfra.od_pricing`` prices legs found by the page with ``geoinfra.costs``. The
browser runs the same module under Pyodide; the parity test needs Node and
``npm ci`` in ``tests/parity`` and is skipped without them, unless
``GEOINFRA_REQUIRE_PARITY=1``.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from geoinfra import costs, od_pricing
from geoinfra.costs.params import load_params
from geoinfra.costs.types import FLAG_OUT_OF_DOMAIN
from geoinfra.netopt import NetoptError

ROOT = Path(__file__).resolve().parents[1]
PARITY = ROOT / "tests" / "parity"
sys.path.insert(0, str(ROOT / "scripts"))
import build_modelar_engine as build_engine  # noqa: E402

CASES = json.loads((PARITY / "od_price_cases.json").read_text(encoding="utf-8"))
REL = CASES["tolerance_relative"]
ROAD, RAIL = "road", "rail"


def _leg(mode: str, km: float) -> dict[str, Any]:
    return {"mode": mode, "km": km}


def test_ship_mode_reproduces_the_published_points() -> None:
    params = load_params()
    for km, eur in ((180, 8.2), (500, 9.5), (750, 10.6), (1500, 14.5)):
        r = costs.compute("ship", 2.5e6, km, params=params)
        assert r.annual_total == pytest.approx(eur * 2.5e6)
        assert r.currency == "EUR"
        assert r.base_year == 2009
        assert FLAG_OUT_OF_DOMAIN not in r.flags


def test_ship_mode_interpolates_and_flags_outside_the_source_domain() -> None:
    params = load_params()
    mid = costs.compute("ship", 2.5e6, 625, params=params)
    assert mid.annual_total / 2.5e6 == pytest.approx((9.5 + 10.6) / 2)
    far = costs.compute("ship", 2.5e6, 2000, params=params)
    assert FLAG_OUT_OF_DOMAIN in far.flags
    assert far.annual_total / 2.5e6 > 14.5  # the last segment is prolonged
    small = costs.compute("ship", 100_000, 500, params=params)
    assert FLAG_OUT_OF_DOMAIN in small.flags  # below the source scale: flagged ...
    assert small.annual_total / 100_000 == pytest.approx(9.5)  # ... and never rescaled


def test_ship_mode_has_no_priced_unsourced_items() -> None:
    r = costs.compute("ship", 2.5e6, 500)
    assert r.items["conditioning"] is None
    assert r.items["terminals"] is None
    assert r.items["hub_handling"] is None
    assert any("liquefação" in text for text in r.not_included)


def _price(
    alt: dict[str, Any], annual_t: float = 1e6, **options: Any
) -> dict[str, Any]:
    return od_pricing.price(annual_t, [alt], options)["alternatives"][0]


def test_pipeline_chain_has_capex_and_no_chain_items() -> None:
    chain = _price({"id": "a", "legs": [_leg("pipeline", 300)]})
    assert chain["capex"] > 0
    assert chain["chain_items"] == {}
    assert chain["annual_total"] == pytest.approx(
        chain["capex_annualized"] + chain["opex"]
    )
    assert chain["lcot"] == pytest.approx(chain["annual_total"] / 1e6)


def test_road_legs_add_up_and_have_no_capex() -> None:
    chain = _price({"id": "a", "legs": [_leg(ROAD, 12), _leg(ROAD, 500)]})
    assert chain["capex"] is None  # a unit rate has no separate capital
    one = _price({"id": "a", "legs": [_leg(ROAD, 512)]})
    assert chain["annual_total"] == pytest.approx(one["annual_total"])  # linear in km
    assert "liquefaction" in chain["chain_items"]


def test_liquefaction_once_per_chain_and_only_with_a_cryogenic_leg() -> None:
    legs = [_leg(ROAD, 10), _leg(RAIL, 100), _leg(ROAD, 10)]
    on = _price({"id": "a", "legs": legs, "transfers": 2})
    off = _price({"id": "a", "legs": legs, "transfers": 2}, include_liquefaction=False)
    assert "liquefaction" in on["chain_items"]
    assert "liquefaction" not in off["chain_items"]
    assert on["annual_total"] > off["annual_total"]
    pipe = _price({"id": "a", "legs": [_leg("pipeline", 300)]})
    assert "liquefaction" not in pipe["chain_items"]


def test_transfer_is_charged_per_change_and_is_editable() -> None:
    legs = [_leg(ROAD, 10), _leg(RAIL, 100), _leg(ROAD, 10)]
    base = {"id": "a", "legs": legs}
    none = _price({**base, "transfers": 0}, include_liquefaction=False)
    two = _price({**base, "transfers": 2}, include_liquefaction=False)
    step = two["annual_total"] - none["annual_total"]
    assert step > 0
    big = _price(
        {**base, "transfers": 2},
        include_liquefaction=False,
        cost_overrides={"TRANSFER-HANDLING": 4.0},
    )
    assert big["annual_total"] - none["annual_total"] == pytest.approx(2 * step)
    assert "USUÁRIO" in big["seal"]
    assert "USUÁRIO" not in two["seal"]
    assert two["chain_items"]["transfer"]["count"] == 2


def test_scope_and_seals_are_declared_per_modal() -> None:
    chain = _price(
        {"id": "a", "legs": [_leg(ROAD, 5), _leg("ship", 500)], "transfers": 1}
    )
    assert set(chain["scope"]) == {ROAD, "ship"}
    assert chain["scope"]["ship"]["missing"]
    assert any(text.startswith("navio:") for text in chain["not_included"])
    assert chain["seal"][0] == "LITERATURA"
    assert chain["partial"] is True


def test_a_zero_length_leg_is_dropped_never_priced_as_zero() -> None:
    chain = _price({"id": "a", "legs": [_leg(ROAD, 0), _leg(ROAD, 40)]})
    assert len(chain["legs"]) == 1


def test_invalid_requests_are_refused() -> None:
    with pytest.raises(NetoptError):
        od_pricing.price(1e6, [{"id": "a", "legs": [_leg("plane", 5)]}])
    with pytest.raises(NetoptError):
        od_pricing.price(1e6, [], {"nonsense": 1})
    with pytest.raises(NetoptError):
        od_pricing.price(float("nan"), [])
    with pytest.raises(NetoptError):
        _price({"id": "a", "legs": [_leg(ROAD, -3)]})


def _same(a: Any, b: Any, path: str = "") -> list[str]:
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None:
        return [] if a == b else [f"{path}: {a!r} != {b!r}"]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        diff = abs(a - b)
        ok = diff <= 1e-12 or diff / max(abs(a), abs(b)) <= REL
        return [] if ok else [f"{path}: {a!r} vs {b!r}"]
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return [f"{path}: keys differ {sorted(set(a) ^ set(b))}"]
        return [d for k in a for d in _same(a[k], b[k], f"{path}/{k}")]
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} != {len(b)}"]
        pairs = enumerate(zip(a, b, strict=True))
        return [d for i, (x, y) in pairs for d in _same(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {a!r} != {b!r}"]


def _skip_or_fail(reason: str) -> None:
    if os.environ.get("GEOINFRA_REQUIRE_PARITY") == "1":
        pytest.fail(reason)
    pytest.skip(reason)


def test_browser_pricing_matches_native_python(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        _skip_or_fail("node is not installed")
    if not (PARITY / "node_modules" / "pyodide").is_dir():
        _skip_or_fail("run `npm ci` in tests/parity first")
    engine_dir = tmp_path / "engine"
    build_engine.build(engine_dir)
    out = tmp_path / "price.json"
    cases_file = PARITY / "od_price_cases.json"
    done = subprocess.run(
        [
            str(node),
            "run_price_pyodide.mjs",
            str(cases_file),
            str(engine_dir),
            str(out),
        ],
        cwd=PARITY,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    browser = json.loads(out.read_text("utf-8"))
    for case in CASES["cases"]:
        request = {k: case[k] for k in ("annual_t", "alternatives", "options")}
        native = json.loads(od_pricing.price_json(json.dumps(request)))
        diffs = _same(native, browser[case["id"]], case["id"])
        assert not diffs, "\n".join(diffs[:10])
        assert math.isfinite(native["alternatives"][0]["lcot"])
