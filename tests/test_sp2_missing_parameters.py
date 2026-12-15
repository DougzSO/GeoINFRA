"""SP-2.5: the register of missing parameters is complete, typed and invents nothing."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data" / "supply" / "sp2" / "missing_parameters.csv"
FIELDS = [
    "param_id", "name", "description", "unit", "current_value", "value_status",
    "evidence_class", "source", "reference_date", "geography",
    "uncertainty_or_range", "modelling_effect", "dependent_stage", "priority",
    "responsible_entity", "blocking_or_refining", "impact_level",
    "potential_sources",
]  # fmt: skip
STATUSES = {"known", "estimated", "hypothetical", "absent", "pending"}
REQUIRED_TOPICS = [
    "REPLAN receiving capacity", "CO2 stream specification", "Capture availability",
    "Conditioning losses", "Supply per facility", "Individual seasonality",
    "Coordinates of 11 producers", "Pipeline capacity", "Pipeline diameter",
    "Operating pressure", "CAPEX", "OPEX", "Land and right-of-way",
    "Environmental and legal status", "Modal transfer costs",
    "Transfer terminals", "Road transport", "Rail transport", "Waterborne transport",
]  # fmt: skip


def rows() -> list[dict[str, str]]:
    with REGISTER.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == FIELDS
        return list(reader)


def test_ids_are_unique_and_every_field_is_filled_where_required() -> None:
    data = rows()
    ids = [r["param_id"] for r in data]
    assert len(ids) == len(set(ids)) and all(i.startswith("SP2-P-") for i in ids)
    for row in data:
        for field in ("name", "description", "unit", "source", "modelling_effect",
                      "responsible_entity", "uncertainty_or_range"):  # fmt: skip
            assert row[field].strip(), (row["param_id"], field)
        assert row["value_status"] in STATUSES
        assert row["priority"] in {"P1", "P2", "P3"}
        assert row["impact_level"] in {"high", "medium", "low"}
        assert row["potential_sources"].endswith("[candidates, not verified]")
        assert row["blocking_or_refining"] in {"blocking", "refining"}
        stages = set(row["dependent_stage"].split(";"))
        assert stages <= {"1", "2", "3", "4", "5"} and stages != {""}


def test_absent_parameters_carry_no_value_and_no_evidence_class() -> None:
    for row in rows():
        if row["value_status"] == "absent":
            assert row["current_value"] == "" or "not available" in row["current_value"]
            assert row["evidence_class"] == "none"
        if row["value_status"] in {"estimated", "hypothetical"}:
            assert row["current_value"].strip() and row["reference_date"].strip()


def test_cost_parameters_are_not_filled_in() -> None:
    for row in rows():
        if row["name"].startswith(("CAPEX", "OPEX")):
            assert row["value_status"] == "absent" and row["current_value"] == ""


def test_the_minimum_topics_are_covered() -> None:
    names = " | ".join(r["name"] for r in rows())
    for topic in REQUIRED_TOPICS:
        assert topic in names, topic


def test_published_figures_match_the_balance_tables() -> None:
    by_name = {r["name"]: r for r in rows()}
    value = by_name["Supply per facility (annual)"]
    with (ROOT / "data/supply/sp2/balance_annual.csv").open(encoding="utf-8") as h:
        balance = {r["scenario"]: r for r in csv.DictReader(h)}
    assert f"{float(balance['central']['plant_sum_kt']):.3f}" in value["current_value"]
    assert (
        f"{float(balance['low']['plant_sum_kt']):.3f}" in value["uncertainty_or_range"]
    )
    assert (
        f"{float(balance['high']['plant_sum_kt']):.3f}" in value["uncertainty_or_range"]
    )
    assert (
        f"{float(balance['central']['unlocated_parcel_kt']):.3f}"
        in by_name["Coordinates of 11 producers"]["modelling_effect"]
    )


def test_blocking_p1_parameters_have_high_impact() -> None:
    for row in rows():
        if row["priority"] == "P1" and row["blocking_or_refining"] == "blocking":
            assert row["impact_level"] == "high", row["param_id"]


def test_the_matrix_document_is_in_sync_with_the_register() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_sp2_matrix", ROOT / "scripts" / "build_sp2_matrix.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    document = (ROOT / "docs/research/pilot-sp-sp2-5-matrix.md").read_text("utf-8")
    assert document == module.render(module.load())
