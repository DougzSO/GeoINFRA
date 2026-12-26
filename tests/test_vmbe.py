"""Integrity of the VMBE criteria matrix, evidence register and source list."""

import csv
import hashlib
import json
from pathlib import Path

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
ASSUMPTIONS = ROOT / "data/assumptions"
PILOT = ROOT / "data/networks/pilot_es_hypothetical"
PARAMETERS = PILOT / "v8E/parameters.json"


def rows(name: str) -> list[dict]:
    with (ASSUMPTIONS / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parameters() -> dict:
    return json.loads(PARAMETERS.read_text("utf-8"))


def model_items() -> set[str]:
    data = parameters()
    return set(data["classes"]) | set(data["scenarios"]["S_coloc"]) & {
        "colocation_pipeline",
        "colocation_road_rail",
    }


def test_every_model_item_is_covered_once():
    ids = [row["criterio_id"] for row in rows("vmbe-criteria-matrix.csv")]
    assert len(ids) == len(set(ids))
    assert model_items() == {i for i in ids if not i.startswith("sup_")}
    registered = [row["criterio_id"] for row in rows("vmbe-evidence-register.csv")]
    assert sorted(registered) == sorted(model_items())


def test_register_matches_the_current_parameters():
    digest = hashlib.sha256(PARAMETERS.read_bytes()).hexdigest()
    data = parameters()
    base = data["scenarios"]["S_ref"]["penalties"]
    for row in rows("vmbe-evidence-register.csv"):
        assert row["parameters_sha256"] == digest
        if row["criterio_id"] in base:
            assert float(row["peso_atual"]) == base[row["criterio_id"]]


def test_no_foundation_claim_without_a_listed_source():
    known = {row["fonte_id"] for row in rows("vmbe-sources.csv")}
    for row in rows("vmbe-criteria-matrix.csv"):
        cited = {s for s in row["fontes"].split(";") if s}
        assert cited <= known, row["criterio_id"]
        assert row["status_fundamento"] in {
            "fundamentado",
            "parcial",
            "hipótese",
            "lacuna",
        }
        if row["status_fundamento"] == "fundamentado":
            assert cited, row["criterio_id"]
        assert row["classe_vmbe"] in set("123456")


def test_no_weight_is_presented_as_calibrated():
    for row in rows("vmbe-evidence-register.csv"):
        assert row["status_peso"] == "hipótese não calibrada"


def test_only_protected_areas_are_claimed_as_mandatory_exclusion():
    mandatory = {
        row["criterio_id"]
        for row in rows("vmbe-criteria-matrix.csv")
        if row["classe_vmbe"] == "1"
    }
    assert mandatory == {"uc_exclusao"}


def test_version_8e_splits_one_criterion_and_keeps_the_weights():
    old = json.loads((PILOT / "parameters.json").read_text("utf-8"))
    new = parameters()
    assert set(new["classes"]) - set(old["classes"]) == {"rppn"}
    assert (
        new["scenarios"]["S_ref"]["penalties"]
        == old["scenarios"]["S_base"]["penalties"]
    )
    with (ASSUMPTIONS / "vmbe-v0.1/vmbe-evidence-register.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        assert len(list(csv.DictReader(handle))) == 35


def test_local_source_copies_match_their_hash():
    for row in rows("vmbe-sources.csv"):
        path = data_path(row["arquivo_local"])
        if row["arquivo_local"] and path.is_file():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]


def test_version_8e_preserves_the_earlier_corridor_versions() -> None:
    manifest = json.loads(
        (ROOT / "data/networks/pilot_es_hypothetical/v8E/manifest.json").read_text(
            encoding="utf-8"
        )
    )
    for relative, expected in manifest["preserved_earlier_sha256"].items():
        content = (ROOT / relative).read_bytes()
        if relative.endswith((".csv", ".json", ".geojson", ".md")):
            content = content.replace(b"\r\n", b"\n")  # stable across checkouts
        assert hashlib.sha256(content).hexdigest() == expected, relative
