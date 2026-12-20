"""Derived-results layer of the Explorar page: files agree with docs/results.

* ``pilots.geojson`` carries the totals of the default alternatives of SP (W1-ibge)
  and ES exactly as ``docs/results/sp.csv`` and ``es.csv`` have them;
* ``od-examples.geojson`` carries the LCOT of every alternative of
  ``docs/results/od.csv``;
* both are light, valid JSON (no NaN), labelled as derived screening results;
* the example pairs of the generator are the pairs of the browser smoke test.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "results"
DERIVED = ROOT / "site" / "static" / "data" / "derived"
MAX_BYTES = 1_500_000


def _load(name: str) -> dict:
    text = (DERIVED / name).read_text("utf-8")
    return json.loads(text, parse_constant=_reject)


def _reject(constant: str) -> None:
    raise ValueError(f"invalid JSON constant {constant}")


def _rows(name: str) -> list[dict[str, str]]:
    with (RESULTS / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("name", ["pilots.geojson", "od-examples.geojson"])
def test_files_are_light_valid_and_labelled(name: str) -> None:
    path = DERIVED / name
    assert path.stat().st_size < MAX_BYTES
    data = _load(name)
    assert data["type"] == "FeatureCollection" and data["features"]
    assert "triagem" in data["status"] and data["generated_by"].startswith("scripts/")
    for feature in data["features"]:
        geometry = feature["geometry"]
        coords = (
            [geometry["coordinates"]]
            if geometry["type"] == "Point"
            else geometry["coordinates"]
        )
        assert coords and all(-75 < c[0] < -30 and -35 < c[1] < 6 for c in coords)
        if geometry["type"] == "LineString":
            assert len(coords) >= 2


def test_pilot_layer_matches_the_results() -> None:
    data = _load("pilots.geojson")
    rows = {
        (r["pilot"], r["preset"], r["alternative"]): r
        for name in ("sp.csv", "es.csv")
        for r in _rows(name)
    }
    assert data["groups"], "no group"
    for g in data["groups"]:
        row = rows[(g["pilot"], g["preset"], g["alternative"])]
        assert g["lcot"] == pytest.approx(float(row["lcot"]), abs=0.005)
        assert g["delivered_kt_per_year"] == pytest.approx(
            float(row["delivered_kt_per_year"]), abs=0.001
        )
        assert g["currency"] == row["currency"]
        assert any(f["properties"]["group"] == g["group"] for f in data["features"])
    assert {g["pilot"] for g in data["groups"]} == {"sp", "es"}
    assert {g["preset"] for g in data["groups"] if g["pilot"] == "sp"} == {"W1-ibge"}
    assert next(g for g in data["groups"] if g["pilot"] == "es")["demonstration"]


def test_od_layer_matches_the_results() -> None:
    data = _load("od-examples.geojson")
    rows = _rows("od.csv")
    assert {g["pair"] for g in data["groups"]} == {r["pair"] for r in rows}
    for g in data["groups"]:
        expected = {
            r["alternative"]: float(r["lcot"]) for r in rows if r["pair"] == g["pair"]
        }
        got = {a["id"]: a["lcot"] for a in g["alternatives"]}
        assert got == pytest.approx(expected, abs=0.005)
        drawn = {
            f["properties"]["alternative"]
            for f in data["features"]
            if f["properties"].get("pair") == g["pair"]
            and f["properties"]["kind"] == "leg"
        }
        assert drawn == set(expected), "every alternative has a drawn leg"
        assert g["flow_kt_per_year"] == float(
            next(r for r in rows if r["pair"] == g["pair"])["flow_kt_per_year"]
        )


def test_example_pairs_are_the_smoke_test_pairs() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "tests" / "smoke"))
    pytest.importorskip("playwright")
    import build_od_examples as build
    import test_od_smoke as smoke

    assert [(n, o, d) for _k, n, o, d in build.PAIRS] == smoke.PAIRS


def test_od_markdown_is_the_csv_rendered() -> None:
    text = (RESULTS / "od.md").read_text("utf-8")
    for row in _rows("od.csv"):
        lcot = f"{float(row['lcot']):,.2f}".replace(",", "§")
        lcot = lcot.replace(".", ",").replace("§", ".")
        assert re.search(rf"\| {row['alternative']} \|.*\| {re.escape(lcot)} \|", text)
