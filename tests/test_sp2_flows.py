"""SP-2.4 tests: required flows, hypothetical limits, solver cross-check.

A hand-computed toy tree checks the logic; the real-run tests read the latest
recorded run and skip when it is absent.

Toy tree (supply in kt/yr, central): A=10 and B=3 join at J; J reaches K, which
supplies 5; K and C (supply 7) enter the root R on two root segments.

    S1 A->J (10)   S2 B->J (3)   S3 J->K (13)   S4 K->R (18)   S5 C->R (7)
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_sp2_flows as flows  # noqa: E402

from geoinfra import lp  # noqa: E402
from geoinfra.paths import data_path  # noqa: E402

NET = flows.REFERENCE
LEVEL_FACTOR = {"low": 0.8, "central": 1.0, "high": 1.2}
BASE = {"10": 10.0, "12": 3.0, "15": 5.0, "16": 7.0}  # cell -> annual central kt
SUBTREE = {
    "S1": ("10",),
    "S2": ("12",),
    "S3": ("10", "12"),
    "S4": ("10", "12", "15"),
    "S5": ("16",),
}
EDGES = (  # id, child, parent, km, segment
    ("E1", "10", "11", 0.7071, "S1"),
    ("E2", "11", "13", 0.5, "S1"),
    ("E3", "12", "13", 0.5, "S2"),
    ("E4", "13", "14", 0.5, "S3"),
    ("E5", "14", "15", 0.7071, "S3"),
    ("E6", "15", "99", 0.5, "S4"),
    ("E7", "16", "99", 0.7071, "S5"),
)
SEGMENTS = (
    ("S1", "10", "13", 1),
    ("S2", "12", "13", 0),
    ("S3", "13", "15", 1),
    ("S4", "15", "99", 0),
    ("S5", "16", "99", 1),
)
PARCEL = 2.0  # unlocated parcel, annual central kt


def node_values(annual_central: float, level: str) -> dict[str, float]:
    annual = round(annual_central * LEVEL_FACTOR[level], 3)
    month = round(annual * 0.1588, 3)
    return {
        f"annual_{level}_kt": annual,
        f"july_{level}_kt_per_month": month,
        f"july_{level}_mean_t_per_d": round(month * 1000 / 31, 3),
    }


def toy_data() -> dict:
    nodes, members = [], []
    for cell, value in BASE.items():
        row = {"node_id": f"N{cell}", "kind": "supply", "cell": cell}
        for lv in flows.LEVELS:
            row.update(node_values(value, lv))
        nodes.append(row)
        members.append({"node_id": f"N{cell}", **row})
    nodes.append({"node_id": "N99", "kind": "destination", "cell": "99"})
    unplaced = [{"status": "unlocated_parcel"}]
    for lv in flows.LEVELS:
        unplaced[0].update(node_values(PARCEL, lv))
    balance = []
    for lv in flows.LEVELS:
        located = {
            col: sum(float(n[field]) for n in nodes if n["kind"] == "supply")
            for col, field in (
                ("annual_kt", f"annual_{lv}_kt"),
                ("july_kt_per_month", f"july_{lv}_kt_per_month"),
                ("july_mean_t_per_d", f"july_{lv}_mean_t_per_d"),
            )
        }
        parcel = {
            "annual_kt": unplaced[0][f"annual_{lv}_kt"],
            "july_kt_per_month": unplaced[0][f"july_{lv}_kt_per_month"],
            "july_mean_t_per_d": round(
                unplaced[0][f"july_{lv}_kt_per_month"] * 1000 / 31, 3
            ),
        }
        for scope, vals in (
            ("flow_candidates", located),
            ("unlocated_parcel", parcel),
            ("state_potential", {k: located[k] + parcel[k] for k in located}),
        ):
            balance.append({"scenario": lv, "scope": scope, **vals})
    requirements = []
    for seg, cells in SUBTREE.items():
        row = {
            "segment_id": seg,
            "length_km": 1.0,
            "n_supply_nodes_upstream": len(cells),
            "n_facilities_upstream": len(cells),
        }
        for lv in flows.LEVELS:
            vals = [node_values(BASE[c], lv) for c in cells]
            month = sum(v[f"july_{lv}_kt_per_month"] for v in vals)
            row[f"req_annual_{lv}_kt"] = sum(v[f"annual_{lv}_kt"] for v in vals)
            row[f"req_july_{lv}_kt_per_month"] = month
            row[f"req_july_{lv}_mean_t_per_d"] = round(month * 1000 / 31, 3)
        requirements.append(row)
    return {
        "nodes": nodes,
        "members": members,
        "unplaced": unplaced,
        "edges": {
            NET: [
                {
                    "edge_id": e[0],
                    "child_cell": e[1],
                    "parent_cell": e[2],
                    "length_km": e[3],
                    "segment_id": e[4],
                }
                for e in EDGES
            ]
        },
        "segments": {
            NET: [
                {
                    "segment_id": s,
                    "upstream_cell": up,
                    "downstream_cell": down,
                    "length_km": round(sum(e[3] for e in EDGES if e[4] == s), 3),
                    "n_diagonal": diag,
                }
                for s, up, down, diag in SEGMENTS
            ]
        },
        "requirements": {NET: requirements},
        "registry": {NET: {"role": "reference", "source_id": "toy"}},
        "summary": [],
        "balance": balance,
    }


@pytest.fixture(scope="module")
def tree() -> flows.Tree:
    data = toy_data()
    return flows.Tree(NET, data["edges"][NET], data["segments"][NET])


@pytest.fixture(scope="module")
def tables() -> dict:
    pytest.importorskip("scipy")
    return flows.run(toy_data(), (NET,), use_scipy=True, edge_lp=True)


def segment_flow(tables: dict, scenario: str) -> dict[str, float]:
    return {
        r["segment_id"]: float(r[f"flow_{scenario}"])
        for r in tables["segment_flows.csv"]
    }


# ---- tree and required flows -------------------------------------------------


def test_tree_has_one_root_and_exact_segment_lengths(tree):
    assert tree.root == "99"
    assert set(tree.root_segs) == {"S4", "S5"}
    assert tree.seg_km["S1"] == pytest.approx(1.2071)
    assert tree.dist["10"] == pytest.approx(1.2071 + 1.2071 + 0.5)  # S1 + S3 + S4


def test_two_roots_are_rejected():
    data = toy_data()
    rows = [dict(r) for r in data["edges"][NET]]
    rows[0]["parent_cell"] = "77"  # detach a subtree: a second root appears
    with pytest.raises(ValueError, match="one root"):
        flows.Tree(NET, rows, data["segments"][NET])


def test_required_flows_match_the_hand_values(tables):
    f = segment_flow(tables, "annual_central")
    assert f == {"S1": 10.0, "S2": 3.0, "S3": 13.0, "S4": 18.0, "S5": 7.0}


def test_required_flow_scales_with_the_supply_level(tables):
    low = segment_flow(tables, "annual_low")
    assert low["S4"] == pytest.approx(18.0 * 0.8)
    high = segment_flow(tables, "annual_high")
    assert high["S4"] == pytest.approx(18.0 * 1.2)


def test_july_monthly_and_daily_are_consistent(tables):
    month = segment_flow(tables, "july_month_central")
    day = segment_flow(tables, "july_day_central")
    assert month["S4"] == pytest.approx(
        round(10 * 0.1588, 3) + round(3 * 0.1588, 3) + round(5 * 0.1588, 3)
    )
    for seg in month:
        assert day[seg] == pytest.approx(month[seg] * 1000 / 31, abs=0.0165 * 3)


def test_lp_cost_is_flow_times_km(tables):
    run = next(
        r for r in tables["flow_runs.csv"] if r["supply_scenario"] == "annual_central"
    )
    km = {"S1": 1.2071, "S2": 0.5, "S3": 1.2071, "S4": 0.5, "S5": 0.7071}
    flow = {"S1": 10, "S2": 3, "S3": 13, "S4": 18, "S5": 7}
    assert float(run["lp_total_cost_tkm"]) == pytest.approx(
        sum(km[s] * flow[s] for s in km), rel=1e-6
    )


def test_every_node_conserves_mass(tables):
    rows = tables["node_balances.csv"]
    assert rows
    assert max(abs(float(r["residual"])) for r in rows) < 1e-6


def test_supply_into_replan_equals_located_supply(tables):
    for row in tables["flow_runs.csv"]:
        assert float(row["into_replan"]) == pytest.approx(float(row["total_supply"]))
        assert float(row["delivered_lp"]) == pytest.approx(float(row["total_supply"]))


def test_unlocated_parcel_is_not_distributed(tables):
    run = next(
        r for r in tables["flow_runs.csv"] if r["supply_scenario"] == "annual_central"
    )
    assert float(run["total_supply"]) == 25.0  # parcel 2.0 stays outside
    rec = [
        r
        for r in tables["balance_reconciliation.csv"]
        if r["scenario"] == "annual_central" and r["check_id"] == "potential"
    ]
    assert float(rec[0]["lhs"]) == pytest.approx(27.0)


def test_reconciliation_and_checks_pass(tables):
    for name in ("balance_reconciliation.csv", "run_checks.csv"):
        assert all(r["status"] == "pass" for r in tables[name]), name


# ---- internal solver versus SciPy ----------------------------------------------


def test_solvers_agree_on_every_required_case(tables):
    rows = [r for r in tables["solver_validation.csv"] if r["case"] == "required"]
    assert len(rows) == 9
    assert all(r["status"] == "pass" for r in rows)
    assert all(float(r["max_abs_edge_diff"]) < 1e-6 for r in rows)
    assert all(abs(float(r["objective_abs_diff"])) < 1e-3 for r in rows)


def test_compressed_and_edge_level_lp_agree(tables):
    row = next(
        r for r in tables["solver_validation.csv"] if r["case"].startswith("lp_edge")
    )
    assert row["status"] == "pass"
    assert float(row["max_abs_edge_diff"]) < 1e-6


def test_scipy_module_does_not_import_the_internal_solver():
    text = (ROOT / "scripts/sp2_flows_scipy.py").read_text(encoding="utf-8")
    assert "from geoinfra" not in text and "import geoinfra" not in text
    assert "import lp" not in text


# ---- hypothetical limits -----------------------------------------------------------


def supply_toy(level: str = "central") -> dict[str, float]:
    return {c: v * LEVEL_FACTOR[level] for c, v in BASE.items()}


def test_closed_form_with_a_uniform_limit(tree):
    supply = supply_toy()
    cap = dict.fromkeys(tree.seg_ids, 10.0)
    dp = flows.tree_max_flow(tree, supply, cap)
    assert dp["delivered"] == pytest.approx(17.0)
    assert dp["out"] == pytest.approx({"S1": 10, "S2": 3, "S3": 10, "S4": 10, "S5": 7})
    assert dp["excess"] == pytest.approx({"S3": 3.0, "S4": 5.0})
    assert dp["multiple_at"] == ["S3", "S4"]


def test_lp_and_scipy_deliver_the_same_under_the_limit(tree):
    pytest.importorskip("scipy")
    import sp2_flows_scipy as sps

    supply = supply_toy()
    cap = dict.fromkeys(tree.seg_ids, 10.0)
    sol = flows.solve_capacity(tree, supply, "kt/yr", cap)
    ref = sps.solve_capacity(tree.edge_pairs, supply, tree.root, [10.0] * 7)
    assert sol["solution"].status == "optimal" and not sol["violations"]
    assert sol["delivered"] == pytest.approx(17.0)
    assert ref["delivered"] == pytest.approx(17.0)
    assert ref["residual"] < 1e-9
    assert all(f <= 10.0 + 1e-9 for f in sol["seg_flow"].values())
    unmet = sum(supply.values()) - sol["delivered"]
    assert unmet == pytest.approx(8.0)


def test_minimum_cut_value_equals_the_delivered_total(tree):
    supply = supply_toy()
    cap = dict.fromkeys(tree.seg_ids, 10.0)
    sol = flows.solve_capacity(tree, supply, "kt/yr", cap)
    segments, sources, value = flows.min_cut(
        tree, supply, "kt/yr", cap, sol["delivered"]
    )
    assert value == pytest.approx(sol["delivered"])
    assert segments or sources


def test_source_ranges_expose_the_choice_between_optima(tree):
    supply = supply_toy()
    cap = dict.fromkeys(tree.seg_ids, 10.0)
    base = flows.tree_max_flow(tree, supply, cap)
    ranges = flows.source_ranges(tree, supply, cap, base)
    assert ranges["10"] == pytest.approx((2.0, 10.0))
    assert ranges["12"] == pytest.approx((0.0, 3.0))
    assert ranges["15"] == pytest.approx((0.0, 5.0))
    assert ranges["16"] == pytest.approx((7.0, 7.0))


def test_a_unique_optimum_is_detected(tree):
    supply = {"16": 7.0}  # one source: nothing to choose between
    cap = dict.fromkeys(tree.seg_ids, 4.0)
    dp = flows.tree_max_flow(tree, supply, cap)
    assert dp["delivered"] == pytest.approx(4.0)
    assert dp["excess"] and dp["multiple_at"] == []


def test_no_limit_means_no_curtailment(tree):
    cap = dict.fromkeys(tree.seg_ids, 1e9)
    dp = flows.tree_max_flow(tree, supply_toy(), cap)
    assert dp["excess"] == {} and dp["delivered"] == pytest.approx(25.0)


def test_zero_limit_delivers_nothing(tree):
    supply = supply_toy()
    cap = dict.fromkeys(tree.seg_ids, 0.0)
    sol = flows.solve_capacity(tree, supply, "kt/yr", cap)
    assert sol["delivered"] == pytest.approx(0.0)
    assert sol["solution"].status == "optimal"


def test_infeasible_target_is_reported_by_the_internal_solver(tree):
    supply = supply_toy()
    problem = flows.build_problem(tree, supply, "kt/yr", target=30.0)
    sol = lp.solve(problem)
    assert sol.status == "infeasible"
    assert sol.reason == "insufficient_supply"
    capped = flows.build_problem(
        tree, supply, "kt/yr", dict.fromkeys(tree.seg_ids, 10.0), 20.0, False
    )
    assert lp.solve(capped).reason == "insufficient_network_capacity"


def test_weighted_quantile():
    import numpy as np

    values = np.array([1.0, 2.0, 3.0])
    weights = np.array([1.0, 1.0, 2.0])
    assert flows.wquantile(values, weights, 0.5) == 2.0
    assert flows.wquantile(values, weights, 1.0) == 3.0


def test_whatif_table_flags_every_case_and_never_a_real_capacity(tables):
    rows = tables["capacity_whatif.csv"]
    assert rows and all(r["status"] == "pass" for r in rows)
    assert all(r["capacity_kind"] == "hypothetical sensitivity limit" for r in rows)
    assert all(r["cut_equals_delivered"] in (True, "True") for r in rows)
    levels = tables["capacity_levels.csv"]
    assert all("not a real" in r["caution"] for r in levels)


def test_july_limit_is_the_annual_rate_so_july_is_curtailed(tables):
    rows = [r for r in tables["capacity_whatif.csv"] if r["capacity_level"] == "MAX"]
    annual = next(r for r in rows if r["supply_scenario"] == "annual_central")
    july = next(r for r in rows if r["supply_scenario"] == "july_day_central")
    assert float(annual["fraction_delivered"]) == pytest.approx(1.0)
    assert float(july["fraction_delivered"]) < 1.0


# ---- dependency declaration ----------------------------------------------------------


def test_scipy_is_a_development_dependency_only():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    extras = project["project"]["optional-dependencies"]
    assert any(d.startswith("scipy") for d in extras["dev"])
    assert not any(d.startswith("scipy") for d in project["project"]["dependencies"])
    assert not any(d.startswith("scipy") for d in extras["geo"])


# ---- the recorded run ---------------------------------------------------------------


def latest_run() -> Path:
    index = flows.FLOWS / "runs_index.csv"
    if not index.exists():
        pytest.skip("no recorded SP-2.4 run (local data)")
    last = [r for r in csv.reader(index.open(encoding="utf-8")) if r][-1][0]
    folder = flows.FLOWS / last
    if not folder.exists():
        pytest.skip("recorded run folder missing")
    return folder


def read(folder: Path, name: str) -> list[dict]:
    return list(csv.DictReader((folder / name).open(encoding="utf-8")))


def test_recorded_run_manifest_matches_its_files():
    folder = latest_run()
    manifest = json.loads((folder / "flows_manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["outputs_sha256"].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest, name
    for rel, digest in manifest["inputs_sha256"].items():
        path = data_path(rel)
        if path.exists():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, rel


def test_recorded_run_is_complete_and_passes():
    folder = latest_run()
    runs = read(folder, "flow_runs.csv")
    assert len(runs) == 36  # 4 trees x 9 supply scenarios
    for name in (
        "solver_validation.csv",
        "capacity_whatif.csv",
        "balance_reconciliation.csv",
        "run_checks.csv",
    ):
        rows = read(folder, name)
        assert rows and all(r["status"] == "pass" for r in rows), name
    assert all(r["lp_cost_optimal"] == "True" for r in runs)
    assert all(int(r["lp_violations"]) == 0 for r in runs)


def test_recorded_run_reproduces_the_sp23_requirements():
    folder = latest_run()
    for row in read(folder, "flow_runs.csv"):
        assert float(row["max_diff_vs_sp23_requirements"]) < 0.05


def test_recorded_run_carries_provenance_and_the_unplaced_parcel_apart():
    folder = latest_run()
    runs = read(folder, "flow_runs.csv")
    assert all(r["parameter_snapshot_id"].startswith("ps-") for r in runs)
    assert all(len(r["edge_set_sha256"]) == 64 for r in runs)
    central = {
        r["network_id"]: float(r["total_supply"])
        for r in runs
        if r["supply_scenario"] == "annual_central"
    }
    assert set(central) == set(flows.EXPORT)
    # 132 located candidates; the 11 unlocated plants (435.4 kt) are not in it
    assert all(v == pytest.approx(8422.397, abs=1e-3) for v in central.values())


def test_recorded_run_edge_flows_fill_each_segment():
    folder = latest_run()
    seg = {
        (r["network_id"], r["segment_id"]): r["flow_annual_central"]
        for r in read(folder, "segment_flows.csv")
    }
    for row in read(folder, "edge_flows.csv"):
        assert seg[(row["network_id"], row["segment_id"])] == row["flow_annual_central"]


def test_recorded_run_balances_at_every_node():
    folder = latest_run()
    worst = max(abs(float(r["residual"])) for r in read(folder, "node_balances.csv"))
    assert worst < 1e-6
