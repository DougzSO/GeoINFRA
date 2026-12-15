"""SP-2.1 input audit: the SP-1c tables are consistent and the audit detects breaks."""

import importlib.util
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "audit_sp2_inputs", ROOT / "scripts/audit_sp2_inputs.py"
)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)

pytestmark = pytest.mark.skipif(
    not (audit.SRC / "sp2_supply.csv").exists(), reason="SP-1c tables not present"
)


def by_id(results: list[dict]) -> dict[str, dict]:
    return {r["check_id"]: r for r in results}


def test_published_inputs_have_no_failed_check() -> None:
    failed = [r["check_id"] for r in audit.run_checks() if r["status"] == "fail"]
    assert failed == []


def test_known_facts_are_carried_as_information() -> None:
    results = by_id(audit.run_checks())
    assert results["replan-capacity"]["status"] == "pass"
    assert results["class-estimates"]["status"] == "pass"
    assert results["unlocated-with-supply"]["observed"] == "11"


def test_audit_detects_a_broken_balance(tmp_path, monkeypatch) -> None:
    copy = tmp_path / "sp1c"
    shutil.copytree(audit.SRC, copy)
    balance = copy / "sp2_balance.csv"
    text = balance.read_text(encoding="utf-8").replace("8422.4", "9999.9")
    balance.write_text(text, encoding="utf-8")
    monkeypatch.setattr(audit, "SRC", copy)
    results = by_id(audit.run_checks())
    assert results["balance-located-central"]["status"] == "fail"
