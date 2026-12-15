"""SP-2.2 balance: July formulas, roles of plants, mass closure and traceability."""

import csv
import importlib.util
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_sp2_balance", ROOT / "scripts/build_sp2_balance.py"
)
bal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bal)

needs_inputs = pytest.mark.skipif(
    not (bal.SRC / "sp2_supply.csv").exists(), reason="SP-1c tables not present"
)


def supply_row(**kw) -> dict[str, str]:
    base = {
        "facility_id": "X",
        "located": "yes",
        "lat": "-22.0",
        "lon": "-48.0",
        "class": "C",
        "in_sp1b_network": "yes",
        "supply_low_kt": "80",
        "supply_central_kt": "100",
        "supply_high_kt": "120",
        "july_peak_central_t_per_d": "",
    }
    base.update(kw)
    return base


def test_july_formulas_on_a_known_case() -> None:
    plants = bal.plant_table([supply_row()], share_jul=0.1588)
    p = plants[0]
    assert p["july_central_kt_per_month"] == pytest.approx(15.88)
    assert p["july_central_mean_t_per_d"] == pytest.approx(15.88 * 1000 / 31, abs=1e-3)
    # July daily mean over annual daily mean = share x 365 / 31 = 1.87
    ratio = p["july_central_mean_t_per_d"] / (100 * 1000 / 365)
    assert ratio == pytest.approx(1.87, abs=0.001)


def test_plant_roles_follow_the_audited_rule() -> None:
    assert bal.plant_status(supply_row()) == "flow_candidate"
    assert bal.plant_status(supply_row(located="no")) == "unlocated_parcel"
    assert bal.plant_status(supply_row(in_sp1b_network="no")) == "located_off_network"
    empty = supply_row(supply_low_kt="", supply_central_kt="", supply_high_kt="")
    assert bal.plant_status(empty) == "no_estimate"


def test_no_estimate_stays_empty_not_zero() -> None:
    empty = supply_row(supply_low_kt="", supply_central_kt="", supply_high_kt="")
    p = bal.plant_table([empty], share_jul=0.1588)[0]
    assert p["annual_central_kt"] == ""
    assert p["july_central_kt_per_month"] == ""


@needs_inputs
def test_published_inputs_reconcile_without_failure() -> None:
    result = bal.build()
    failed = [c["check_id"] for c in result["checks"] if c["status"] == "fail"]
    assert failed == []


@needs_inputs
def test_unlocated_parcel_is_explicit_and_not_placed() -> None:
    result = bal.build()
    central = next(a for a in result["annual"] if a["scenario"] == "central")
    assert central["n_unlocated"] == 11
    assert central["unlocated_parcel_kt"] == pytest.approx(435.4, abs=0.1)
    assert central["unlocated_share"] == pytest.approx(0.049, abs=0.001)
    unlocated = [p for p in result["plants"] if p["status"] == "unlocated_parcel"]
    assert len(unlocated) == 11
    assert all(p["lat"] == "" and p["lon"] == "" for p in unlocated)


@needs_inputs
def test_coincident_plants_keep_both_ids() -> None:
    ids = {p["facility_id"] for p in bal.build()["plants"]}
    assert {"SP-IPR4-340", "SP-IPR4-95"} <= ids


@needs_inputs
def test_replan_capacity_is_never_filled() -> None:
    annual = bal.build()["annual"]
    assert all(a["replan_receiving_capacity_kt"] == "" for a in annual)


@needs_inputs
def test_monthly_residual_is_the_share_rounding_only() -> None:
    result = bal.build()
    assert result["share_sum"] == pytest.approx(1.0002, abs=1e-6)
    for s in bal.SCENARIOS:
        months = [m for m in result["monthly"] if m["scenario"] == s]
        annual = next(a for a in result["annual"] if a["scenario"] == s)
        gap = (
            sum(m["state_potential_kt"] for m in months) - annual["state_potential_kt"]
        )
        assert gap == pytest.approx(0.0002 * annual["state_potential_kt"], rel=0.01)


@needs_inputs
def test_reconciliation_detects_a_broken_balance(tmp_path, monkeypatch) -> None:
    copy = tmp_path / "sp1c"
    shutil.copytree(bal.SRC, copy)
    path = copy / "sp2_balance.csv"
    path.write_text(
        path.read_text(encoding="utf-8").replace("8857.8", "9999.9"), encoding="utf-8"
    )
    monkeypatch.setattr(bal, "SRC", copy)
    failed = [c["check_id"] for c in bal.build()["checks"] if c["status"] == "fail"]
    assert "mass-allocation-central" in failed


@needs_inputs
def test_written_tables_exist_and_list_the_inputs() -> None:
    manifest = bal.OUT / "balance_manifest.json"
    if not manifest.exists():
        pytest.skip("run scripts/build_sp2_balance.py first")
    text = manifest.read_text(encoding="utf-8")
    assert "inputs_sha256" in text and "sp2_supply.csv" in text
    with (bal.OUT / "balance_annual.csv").open(encoding="utf-8", newline="") as h:
        assert [r["scenario"] for r in csv.DictReader(h)] == list(bal.SCENARIOS)
