"""Stage 2.2: provenance, protection of local files and multi-scenario integrity.

Tests on stored runs skip themselves when the local outputs are absent (they are
git-ignored, so a fresh clone has none). Toy tests always run.
"""

import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from geoinfra.alt_validation import provenance_status

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / "data/supply/sp2/alternatives"
SCEN = {
    "S0_P_ibge": "alt-sp2-v1-base-131src",
    "S3_W3_ibge": "alt-sp2-v3-W3-131src",
    "S2_W2_ibge": "alt-sp2-v3-W2-131src",
    "S1_W1_ibge": "alt-sp2-v3-W1-131src",
    "S5_P_cpla": "alt-sp2-v3-CPLA-131src",
    "S4_P_ana": "alt-sp2-v3-ANA-131src",
}
have_runs = all((ALT / r / "catalogue.csv").exists() for r in SCEN.values())
needs_runs = pytest.mark.skipif(not have_runs, reason="local scenario runs absent")


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# ---- provenance (toy) ------------------------------------------------------ #
def test_provenance_marks_match_changed_missing_and_unrecorded():
    recorded = {"a.py": "1", "b.py": "2", "c.py": "3"}
    current = {"a.py": "1", "b.py": "9", "c.py": None, "d.py": "4"}
    status = {r["file"]: r["status"] for r in provenance_status(recorded, current)}
    assert status == {
        "a.py": "match",
        "b.py": "changed_after_run",
        "c.py": "missing_now",
        "d.py": "not_recorded",
    }


def test_provenance_never_rewrites_the_recorded_hash():
    recorded = {"a.py": "old"}
    out = provenance_status(recorded, {"a.py": "new"})
    assert out[0]["recorded"] == "old" and out[0]["current"] == "new"
    assert recorded == {"a.py": "old"}


# ---- protection of local files in git -------------------------------------- #
def ignored(path: str) -> bool:
    r = subprocess.run(
        ["git", "check-ignore", "-q", path], cwd=ROOT, capture_output=True
    )
    return r.returncode == 0


@pytest.mark.skipif(shutil.which("git") is None, reason="git not available")
def test_local_outputs_are_ignored_but_manifests_and_versioned_files_are_not():
    assert ignored("data/supply/sp2/alternatives/alt-x/catalogue.csv")
    assert ignored("data/supply/sp2/alternatives/alt-x/maps/a.svg")
    assert not ignored("data/supply/sp2/alternatives/alt-x/run_manifest.json")
    # Layer policy of 2026-12-15: v3 runs are versioned, except the raw catalogue.
    assert not ignored(
        "data/supply/sp2/alternatives/alt-sp2-v3-W1-131src/executive_table.csv"
    )
    assert not ignored(
        "data/supply/sp2/alternatives/alt-sp2-v3-W1-131src/catalogue_public.csv"
    )
    assert ignored("data/supply/sp2/alternatives/alt-sp2-v3-W1-131src/catalogue.csv")
    assert ignored("data/networks/pilot_sp/sp1b/reference.csv")
    for kept in ("README.md", "coverage.csv", "acquisition_register.csv"):
        assert not ignored(f"data/networks/pilot_sp/sp1b/{kept}")
    assert not ignored("data/networks/pilot_sp/sp1a/grid_manifest.json")


@pytest.mark.skipif(shutil.which("git") is None, reason="git not available")
def test_no_local_alternative_output_is_tracked():
    r = subprocess.run(
        ["git", "ls-files", "data/supply/sp2/alternatives"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    tracked = [
        f
        for f in r.stdout.split()
        if not f.endswith("_manifest.json") and "/alt-sp2-v3-" not in f
    ]
    assert tracked == []
    assert not [f for f in r.stdout.split() if f.endswith("/catalogue.csv")]


# ---- stored runs ----------------------------------------------------------- #
@needs_runs
def test_every_scenario_covers_all_131_origins_with_one_reference_each():
    base = {
        r["source_node"] for r in rows(ALT / SCEN["S0_P_ibge"] / "generation_runs.csv")
    }
    assert len(base) == 131
    for scenario, run in SCEN.items():
        cat = [
            r for r in rows(ALT / run / "catalogue.csv") if r["scenario_id"] == scenario
        ]
        refs = [r for r in cat if r["alternative"] == "R0"]
        assert {r["source_node"] for r in refs} == base, scenario
        assert len(refs) == 131


@needs_runs
def test_no_duplicate_route_among_listed_distinct_routes():
    for scenario, run in SCEN.items():
        with np.load(ALT / run / "route_cells.npz") as cells:
            seen: dict[tuple, str] = {}
            for r in rows(ALT / run / "catalogue.csv"):
                if r["scenario_id"] != scenario or r["duplicate_of"]:
                    continue
                if r["method"] not in ("reference", "penalised"):
                    continue
                key = (
                    r["source_node"],
                    hash(cells[r["route_id"].replace("|", "__")].tobytes()),
                )
                assert key not in seen, (scenario, r["route_id"], seen[key])
                seen[key] = r["route_id"]


@needs_runs
def test_diversity_and_cost_limits_hold_in_every_scenario():
    for scenario, run in SCEN.items():
        for r in rows(ALT / run / "catalogue.csv"):
            if r["scenario_id"] != scenario or r["method"] not in (
                "reference",
                "penalised",
            ):
                continue
            ratio = float(r["cost_ratio_to_reference"])
            assert 1.0 - 1e-9 <= ratio <= 1.6 + 1e-9, r["route_id"]
            if r["alternative"] == "R0":
                assert ratio == pytest.approx(1.0)

        # The generator enforces max_overlap only between a candidate and the
        # alternatives accepted BEFORE it. The catalogue column is the worst case
        # in both directions (the share is asymmetric), so test the accepted order.
        order = {"R0": 0, "P1": 1, "P2": 2, "P3": 3}
        kept = {
            r["route_id"]
            for r in rows(ALT / run / "catalogue.csv")
            if r["scenario_id"] == scenario
            and r["method"] in ("reference", "penalised")
            and not r["duplicate_of"]
        }
        if scenario == "S0_P_ibge":  # S0 mixes generators
            continue
        for p in rows(ALT / run / "pairwise_overlap.csv"):
            a, b = p["route_a"], p["route_b"]
            if p["scenario_id"] != scenario or a not in kept or b not in kept:
                continue
            if order[a.rsplit("|", 1)[1]] > order[b.rsplit("|", 1)[1]]:
                assert float(p["near_share_a_near_b"]) <= 0.7 + 1e-9, (a, b)


@needs_runs
def test_paths_are_connected_from_origin_to_replan():
    for scenario, run in SCEN.items():
        with np.load(ALT / run / "route_cells.npz") as cells:
            ends = set()
            for key in cells.files[:: max(1, len(cells.files) // 400)]:
                p = cells[key].astype(np.int64)
                rr, cc = np.divmod(p, 1839)
                assert (np.abs(np.diff(rr)) <= 1).all() and (
                    np.abs(np.diff(cc)) <= 1
                ).all()
                ends.add(int(p[-1]))
            assert len(ends) == 1, scenario  # one common destination (REPLAN)


@needs_runs
def test_scenarios_are_kept_separate():
    graphs, snaps = {}, {}
    for scenario, run in SCEN.items():
        row = next(
            r
            for r in rows(ALT / run / "scenario_graphs.csv")
            if r["scenario_id"] == scenario
        )
        graphs[scenario] = row["graph_id"]
        snaps[scenario] = (row["parameter_snapshot_id"], row["drainage_source"])
        cat = rows(ALT / run / "catalogue.csv")
        assert {r["scenario_id"] for r in cat} == {scenario}
        assert {r["graph_id"] for r in cat} == {row["graph_id"]}
    assert len(set(graphs.values())) == 6
    assert len({v for v in snaps.values()}) == 6


@needs_runs
def test_run_manifests_record_settings_and_hashes():
    for run in SCEN.values():
        m = json.loads((ALT / run / "run_manifest.json").read_text("utf-8"))
        s = m["settings"]["penalised"]
        assert s["radius"] == 4 and s["penalty"] == 3.0 and s["max_overlap"] == 0.7
        assert m["sp1b_trees_unchanged"] is True
        assert m["code_sha256"] and m["data_versions"]


@needs_runs
def test_validation_run_outputs_match_their_manifest():
    d = ALT / "alt-sp2-v2-validation"
    m = json.loads((d / "validation_manifest.json").read_text("utf-8"))
    for name, h in m["outputs_sha256"].items():
        assert hashlib.sha256((d / name).read_bytes()).hexdigest() == h, name
