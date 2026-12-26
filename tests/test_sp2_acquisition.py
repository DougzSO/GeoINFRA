"""SP-2.5: the acquisition register stays in step with the central one."""

import csv
import importlib.util
from pathlib import Path

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
CENTRAL = ROOT / "data" / "supply" / "sp2" / "missing_parameters.csv"
ACQ_DIR = ROOT / "data" / "supply" / "sp2" / "acquisition"
REGISTER = ACQ_DIR / "acquisition_register.csv"
CONSULT = ACQ_DIR / "consultations_register.csv"
SCRIPT = ROOT / "scripts" / "build_sp2_acquisition.py"

STATES = {
    "verified", "candidate_not_verified", "not_found", "requires_request",
    "internally_available", "restricted",
}  # fmt: skip
RESOLUTIONS = {"resolved", "partial", "absent", "external_response"}
INHERITED = [
    "param_id", "name", "value_status", "evidence_class", "priority", "impact_level",
    "dependent_stage", "blocking_or_refining", "responsible_entity",
]  # fmt: skip
EXTERNAL_FOLDERS = {
    "D:p1_replan", "D:p2_co2_stream", "D:p3_locations",
    "D:p4_territorial", "D:p5_supply",
}  # fmt: skip


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _module():
    spec = importlib.util.spec_from_file_location("build_sp2_acquisition", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_31_ids_match_the_central_register_with_no_duplicates() -> None:
    central = [r["param_id"] for r in _read(CENTRAL)]
    acquisition = [r["param_id"] for r in _read(REGISTER)]
    assert len(central) == 31
    assert len(acquisition) == len(set(acquisition)) == 31
    assert acquisition == central


def test_inherited_fields_are_identical_to_the_central_register() -> None:
    central = {r["param_id"]: r for r in _read(CENTRAL)}
    for row in _read(REGISTER):
        for field in INHERITED:
            expected = central[row["param_id"]][field]
            assert row[field] == expected, (row["param_id"], field)


def test_states_and_resolutions_are_controlled_and_consistent() -> None:
    for row in _read(REGISTER):
        assert row["acquisition_state"] in STATES, row["param_id"]
        assert row["resolution"] in RESOLUTIONS, row["param_id"]
        if row["resolution"] == "external_response":
            assert row["acquisition_state"] == "requires_request", row["param_id"]
        parts = (s.strip() for s in row["secondary_states"].split(";"))
        for secondary in filter(None, parts):
            assert secondary.split(" ")[0] in STATES, (row["param_id"], secondary)


def test_every_row_says_what_is_blocked_and_what_next() -> None:
    for row in _read(REGISTER):
        for field in ("current_value_or_state", "evidence_available", "what_is_blocked",
                      "validation_method", "next_action", "candidate_sources",
                      "evidence_refs"):  # fmt: skip
            assert row[field].strip(), (row["param_id"], field)
        if row["acquisition_state"] != "not_found":
            assert row["reading_grade"].strip(), row["param_id"]


def test_evidence_references_are_known_folders_or_existing_files() -> None:
    for row in _read(REGISTER):
        for ref in (r.strip() for r in row["evidence_refs"].split(";")):
            if ref.startswith("repo:"):
                assert data_path(ref[5:]).exists(), (row["param_id"], ref)
            else:
                assert ref in EXTERNAL_FOLDERS, (row["param_id"], ref)


def test_producer_coordinates_record_p3_and_leave_the_central_row() -> None:
    rows = _read(REGISTER)
    row = next(r for r in rows if r["param_id"] == "SP2-P-008")
    for text in ("0 class A", "0 class B", "1 class C", "10 class D", "435.404"):
        assert text in row["current_value_or_state"]
    central = next(r for r in _read(CENTRAL) if r["param_id"] == "SP2-P-008")
    assert central["value_status"] == "absent" and not central["current_value"]


def test_every_enquiry_is_not_sent_and_has_no_address() -> None:
    ids = {r["param_id"] for r in _read(CENTRAL)}
    rows = _read(CONSULT)
    assert len({r["consultation_id"] for r in rows}) == len(rows) > 0
    for row in rows:
        assert row["status"] == "NOT_SENT" and not row["sent_date"]
        assert row["recipient_address"].startswith("not set")
        assert row["draft_questions"].strip() and row["justification"].strip()
        assert set(row["related_params"].split(";")) <= ids, row["consultation_id"]


def test_files_equal_what_the_script_builds() -> None:
    module = _module()
    assert module.build_register() == _read(REGISTER)
    assert module.build_consultations() == _read(CONSULT)
