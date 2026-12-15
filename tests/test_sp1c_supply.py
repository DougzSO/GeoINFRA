"""SP-1C supply tables: matching, scenario arithmetic and consistency."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/supply/sp1c"
SPEC = importlib.util.spec_from_file_location(
    "build_sp1c_supply", ROOT / "scripts/build_sp1c_supply.py"
)
supply = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(supply)


def read(name: str) -> list[dict]:
    with (OUT / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def record(key: str, city: str, a: int, h: int) -> dict:
    return {"key": key, "city": city, "a": a, "h": h}


def test_matching_is_one_to_one_and_leaves_ambiguity_unmatched() -> None:
    plants = [
        record("p1", "X", 100, 200),
        record("p2", "Y", 0, 50),
        record("p3", "Y", 0, 50),
    ]
    producers = [record("a1", "X", 100, 200), record("a2", "Y", 0, 50)]

    result = supply.match(plants, producers)

    assert result == {"p1": ("a1", "municipality_and_capacity")}


def test_superseded_registration_is_dropped() -> None:
    producers = [record("old", "X", 1, 2), record("new", "X", 1, 2)]

    assert supply.drop_superseded(producers, {"new"}) == producers[1:]
    assert supply.drop_superseded(producers, set()) == producers


def test_co2_factors_follow_the_stoichiometry() -> None:
    assert supply.CO2_PER_ETHANOL == pytest.approx(0.9553, abs=1e-4)
    assert supply.T_CO2_PER_M3["anhydrous"] == pytest.approx(0.751, abs=0.001)
    assert supply.T_CO2_PER_M3["hydrated"] == pytest.approx(0.722, abs=0.001)


def test_state_total_is_consistent_with_observed_production() -> None:
    for row in read("state_check.csv"):
        a, h = float(row["anhydrous_m3"]), float(row["hydrated_m3"])
        assert a + h == pytest.approx(float(row["production_m3"]), abs=2)
        assert float(row["fermentation_co2_gross_kt"]) == pytest.approx(
            supply.fermentation_co2_t(a, h) / 1000, abs=1
        )
        mass = float(row["ethanol_mass_kt"])
        assert float(row["fermentation_co2_gross_kt"]) == pytest.approx(
            mass * supply.CO2_PER_ETHANOL, abs=2
        )


def test_allocation_creates_no_supply() -> None:
    for row in read("sp2_balance.csv"):
        placed = float(row["located_plants_kt"]) + float(row["unlocated_plants_kt"])
        assert placed == pytest.approx(float(row["state_potential_supply_kt"]), abs=1)
        assert float(row["state_potential_supply_kt"]) <= float(row["state_gross_kt"])
        assert row["replan_receiving_capacity_kt"] == ""
    highest = max(
        float(r["fermentation_co2_gross_kt"]) for r in read("state_check.csv")
    )
    assert max(float(r["state_gross_kt"]) for r in read("sp2_balance.csv")) <= highest


def test_shares_add_to_one_and_peak_stays_separate() -> None:
    shares = [float(r["capacity_share"] or 0) for r in read("scenarios.csv")]
    assert sum(shares) == pytest.approx(1.0, abs=1e-4)
    factor = json.loads((OUT / "manifest.json").read_text("utf-8"))["july_peak_factor"]
    for row in read("sp2_supply.csv"):
        if row["class"] != "C":
            assert row["supply_central_kt"] == row["july_peak_central_t_per_d"] == ""
            continue
        daily = float(row["supply_central_kt"]) * 1000 / 365
        assert float(row["july_peak_central_t_per_d"]) == pytest.approx(
            daily * factor, abs=0.1
        )


def test_every_inventory_unit_is_individual_and_classified() -> None:
    with (ROOT / "data/networks/pilot_sp/plants.csv").open(encoding="utf-8") as handle:
        inventory = {r["plant_id"] for r in csv.DictReader(handle)}
    facilities = read("facilities.csv")
    ids = [r["facility_id"] for r in facilities]

    assert len(ids) == len(set(ids))
    assert inventory <= set(ids)
    assert {r["class"] for r in facilities} <= {"A", "B", "C", "D"}
    cnpj = [r["cnpj"] for r in facilities if r["cnpj"]]
    assert len(cnpj) == len(set(cnpj))


def test_no_value_is_left_empty_instead_of_zero() -> None:
    grades = {r["facility_id"]: r["class"] for r in read("facilities.csv")}

    for row in read("scenarios.csv"):
        value = row["supply_central_kt"]
        if grades[row["facility_id"]] == "D":
            assert value == ""
        else:
            assert float(value) > 0
    # No per-plant value is presented as observed or derived from activity.
    assert not {"A", "B"} & set(grades.values())


def test_unfounded_factors_have_no_value() -> None:
    rows = {r["factor_id"]: r for r in read("capture_factors.csv")}

    for factor in ("AVAILABILITY", "CONDITIONING", "COGEN-SHARE"):
        assert rows[factor]["low"] == rows[factor]["central"] == ""
        assert rows[factor]["status"] == "unknown"
    manifest = json.loads((OUT / "manifest.json").read_text("utf-8"))
    ferm = rows["FERM-CAPTURE"]
    assert [float(ferm[k]) for k in ("low", "central", "high")] == list(
        manifest["capture_fraction"].values()
    )


def test_coverage_totals_add_up() -> None:
    total = sum(float(r["supply_central_kt"] or 0) for r in read("scenarios.csv"))

    assert sum(
        float(r["supply_central_kt"]) for r in read("coverage.csv")
    ) == pytest.approx(total, abs=2)
