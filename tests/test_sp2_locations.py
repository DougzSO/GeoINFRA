"""SP-2.5 / P3: location register of the 11 ANP producers without coordinates.

The tables are local (``data/supply/sp2/locations/*`` is ignored by Git); tests that
read them skip when they are absent. ``classify`` is tested on its own.
"""

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pyproj")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

LOC = ROOT / "data" / "supply" / "sp2" / "locations"
SP2 = ROOT / "data" / "supply" / "sp2"
SP1C = ROOT / "data" / "supply" / "sp1c"
needs_outputs = pytest.mark.skipif(
    not (LOC / "facility_locations_manifest.json").exists(),
    reason="local P3 outputs absent",
)


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def ev(**kw: str) -> dict[str, str]:
    base = {
        "attributed": "yes",
        "supports_class": "C",
        "independent_confirmation": "no",
    }
    return {**base, **kw}


# ----------------------------------------------------------------- pure rules


def test_classify_without_evidence_is_d() -> None:
    from build_sp2_locations import classify

    assert classify([])[0] == "D"
    assert classify([ev(attributed="no")])[0] == "D"
    assert classify([ev(attributed="n/a", supports_class="")])[0] == "D"


def test_classify_a_and_b_need_independent_confirmation() -> None:
    from build_sp2_locations import classify

    assert classify([ev(supports_class="A")])[0] == "C"
    assert classify([ev(supports_class="B")])[0] == "C"
    assert classify([ev(supports_class="A", independent_confirmation="yes")])[0] == "A"
    best = classify(
        [ev(supports_class="C"), ev(supports_class="B", independent_confirmation="yes")]
    )
    assert best[0] == "B"


def test_segment_distance_is_exact_on_a_toy_case() -> None:
    from build_sp2_locations import point_to_segments

    a = np.array([[0.0, 0.0], [10.0, 0.0]])
    b = np.array([[10.0, 0.0], [10.0, 10.0]])
    d = point_to_segments(np.array([5.0, 3.0]), a, b)
    assert d[0] == pytest.approx(3.0) and d[1] == pytest.approx(5.0)
    # beyond the end of a segment the distance is to the end point
    assert point_to_segments(np.array([-4.0, 3.0]), a[:1], b[:1])[0] == pytest.approx(
        5.0
    )


# ----------------------------------------------------------------- local outputs


@needs_outputs
def test_register_covers_the_11_unlocated_producers_once() -> None:
    reg = rows(LOC / "facility_location_register.csv")
    ids = [r["facility_id"] for r in reg]
    assert len(ids) == len(set(ids)) == 11
    parcel = {
        r["facility_id"]
        for r in rows(SP2 / "network" / "unplaced_facilities.csv")
        if r["status"] == "unlocated_parcel"
    }
    assert set(ids) == parcel
    assert all(r["location_class"] in "ABCD" and r["cnpj"] for r in reg)


@needs_outputs
def test_supply_is_unchanged_and_reconciles_with_the_parcel() -> None:
    reg = rows(LOC / "facility_location_register.csv")
    supply = {r["facility_id"]: r for r in rows(SP1C / "sp2_supply.csv")}
    for r in reg:
        for s in ("low", "central", "high"):
            assert r[f"supply_{s}_kt"] == supply[r["facility_id"]][f"supply_{s}_kt"]
        assert r["supply_class"] == supply[r["facility_id"]]["class"] == "C"
    balance = {
        r["scenario"]: float(r["unlocated_plants_kt"])
        for r in rows(SP1C / "sp2_balance.csv")
    }
    for s in ("low", "central", "high"):
        total = sum(float(r[f"supply_{s}_kt"]) for r in reg)
        assert total == pytest.approx(balance[s], abs=0.06)


@needs_outputs
def test_coordinates_follow_the_class() -> None:
    reg = rows(LOC / "facility_location_register.csv")
    evidence = rows(LOC / "facility_location_evidence.csv")
    for r in reg:
        eligible = r["location_class"] in ("A", "B")
        assert (r["integration_eligible"] == "yes") is eligible
        assert bool(r["lat"] and r["lon"]) is eligible
        assert bool(r["candidate_lat"]) is (r["location_class"] == "C")
        if r["location_class"] == "D":
            assert not (r["lat"] or r["candidate_lat"])
    for r in reg:
        if r["location_class"] in ("A", "B"):
            confirmed = [
                e
                for e in evidence
                if e["facility_id"] == r["facility_id"]
                and e["independent_confirmation"] == "yes"
            ]
            assert confirmed


@needs_outputs
def test_no_centroid_or_headquarters_point_is_accepted() -> None:
    evidence = rows(LOC / "facility_location_evidence.csv")
    banned = ("centroid", "headquarters", "office", "sede")
    for e in evidence:
        if e["attributed"] == "yes":
            text = (e["evidence_type"] + e["document_or_service"]).lower()
            assert not any(b in text for b in banned)


@needs_outputs
def test_proximity_only_where_the_evidence_allows_it() -> None:
    reg = {r["facility_id"]: r for r in rows(LOC / "facility_location_register.csv")}
    prox = rows(LOC / "facility_network_proximity.csv")
    networks = {"shared_ibge_P", "shared_ana_P", "shared_cpla_P", "union_ibge_P"}
    for p in prox:
        letter = reg[p["facility_id"]]["location_class"]
        assert letter in ("A", "B", "C") and p["location_class"] == letter
        assert p["network_id"] in networks
        expected = "potential_integration" if letter in "AB" else "indicative_candidate"
        assert p["basis"] == expected
        assert (p["needs_extension"] == "no") is (p["cell_in_network"] == "true")
        assert float(p["nearest_cell_distance_m"]) >= 0
    assert not {p["facility_id"] for p in prox} & {
        f for f, r in reg.items() if r["location_class"] == "D"
    }
    # every non-D facility has all four networks
    for f, r in reg.items():
        if r["location_class"] != "D":
            assert {p["network_id"] for p in prox if p["facility_id"] == f} == networks


@needs_outputs
def test_a_point_on_a_located_unit_is_not_attributed() -> None:
    for r in rows(LOC / "facility_location_register.csv"):
        near = r["nearest_located_facility_m"]
        if r["location_class"] in ("A", "B", "C") and near:
            assert float(near) > 500.0


@needs_outputs
def test_networks_are_untouched_and_no_edge_was_created() -> None:
    manifest = json.loads((LOC / "facility_locations_manifest.json").read_text("utf-8"))
    recorded = json.loads(
        (SP2 / "network" / "network_manifest.json").read_text("utf-8")
    )
    edges = SP2 / "network" / "edges.csv"
    if edges.exists():
        digest = hashlib.sha256(edges.read_bytes()).hexdigest()
        assert digest == recorded["outputs_sha256"]["edges.csv"]
        assert manifest["inputs_sha256"]["data/supply/sp2/network/edges.csv"] == digest
    assert "no edge created" in manifest["networks_untouched"]
    assert set(manifest["networks_used"]) == {
        "shared_ibge_P",
        "shared_ana_P",
        "shared_cpla_P",
        "union_ibge_P",
    }


@needs_outputs
def test_manifest_hashes_match_the_files() -> None:
    manifest = json.loads((LOC / "facility_locations_manifest.json").read_text("utf-8"))
    for name, digest in manifest["outputs_sha256"].items():
        assert hashlib.sha256((LOC / name).read_bytes()).hexdigest() == digest
    counts = manifest["counts"]
    assert counts["facilities"] == 11
    assert sum(counts[f"class_{c}"] for c in "ABCD") == 11
