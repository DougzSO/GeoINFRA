"""Lote 10A: the LP solver on synthetic networks only."""

import itertools
import json
import random
import sys
from pathlib import Path

import pytest

from geoinfra import lp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_lp_synthetic as runner  # noqa: E402

sys.path.pop(0)
CASES = runner.load_cases(runner.DATA / "network.json")


def problem(nodes, arcs, target):
    return lp.Problem(
        tuple(lp.Node(*n) for n in nodes),
        tuple(lp.Arc(*a) for a in arcs),
        target,
        "t/a",
        "UM/t",
    )


def test_optimum_worked_by_hand():
    # Cheap path holds 6; the remaining 4 must take the dear one: 6*1 + 4*3.
    case = problem(
        [("S", "source", 10), ("D", "sink", 10)],
        [("cheap", "S", "D", 6, 1), ("dear", "S", "D", 10, 3)],
        10,
    )
    solution = lp.solve(case)
    assert solution.status == "optimal"
    assert solution.flows == {"cheap": 6, "dear": 4}
    assert solution.total_cost == 18
    assert solution.binding == ("D", "S", "cheap")
    assert lp.capacity_value(case, "cheap", 1) == pytest.approx(2)


def test_synthetic_base_case_is_feasible_conserving_and_optimal():
    case = CASES["base"]
    solution = lp.solve(case)
    assert solution.status == "optimal"
    assert lp.violations(case, solution) == []
    assert lp.is_cost_optimal(case, solution)
    assert sum(solution.delivered.values()) == pytest.approx(case.target)
    assert solution == lp.solve(case)  # reproducible
    worse = {**solution.flows, "A01": solution.flows["A01"] - 1}
    broken = lp.Solution(**{**solution.__dict__, "flows": worse})
    assert any("conserved" in v for v in lp.violations(case, broken))


@pytest.mark.parametrize(
    "name,reason",
    [
        ("network_shortfall", "insufficient_network_capacity"),
        ("supply_shortfall", "insufficient_supply"),
        ("receiving_shortfall", "insufficient_receiving"),
        ("disconnected", "insufficient_network_capacity"),
    ],
)
def test_infeasible_cases_report_why_and_return_no_cost(name, reason):
    case = CASES[name]
    solution = lp.solve(case)
    assert (solution.status, solution.reason) == ("infeasible", reason)
    assert solution.total_cost is None
    assert set(solution.flows.values()) <= {0.0}
    assert solution.max_deliverable < case.target
    # Max-flow equals min-cut: the reported limits add up to what fits.
    limits = {n.id: n.limit for n in case.nodes} | {a.id: a.capacity for a in case.arcs}
    assert sum(limits[i] for i in solution.binding) == pytest.approx(
        solution.max_deliverable
    )


def test_verifiers_reject_bad_solutions():
    case = problem(
        [("S", "source", 10), ("R", "source", 10), ("D", "sink", 10)],
        [("a", "S", "R", 10, 1), ("b", "R", "D", 10, 3), ("c", "S", "D", 10, 1)],
        5,
    )

    def claimed(flows, supplied, cost):
        return lp.Solution("optimal", "", flows, supplied, {"D": 5}, cost, 10, ())

    absorbing = claimed({"a": 10, "b": 5, "c": 0}, {"S": 10, "R": -5}, 25)
    assert any("outside" in v for v in lp.violations(case, absorbing))
    dear = claimed({"a": 0, "b": 5, "c": 0}, {"S": 0, "R": 5}, 15)
    assert lp.violations(case, dear) == []
    assert not lp.is_cost_optimal(case, dear)
    short = lp.solve(problem([("S", "source", 1), ("D", "sink", 1)], [], 1))
    assert not lp.is_cost_optimal(case, short)
    with pytest.raises(ValueError, match="Unknown arc"):
        lp.capacity_value(case, "D", 1)


def balances(case, solution):
    """Outflow minus inflow per node, computed here and not by the solver."""
    out = {n.id: 0.0 for n in case.nodes}
    for arc in case.arcs:
        out[arc.tail] += solution.flows[arc.id]
        out[arc.head] -= solution.flows[arc.id]
    return out


def test_mass_is_conserved_at_sources_intermediate_nodes_and_sinks():
    case = CASES["base"]
    solution = lp.solve(case)
    out = balances(case, solution)
    for node in case.nodes:
        expected = solution.supplied.get(node.id, 0.0)
        expected -= solution.delivered.get(node.id, 0.0)
        assert out[node.id] == pytest.approx(expected), node.id
    assert all(out[n.id] == 0 for n in case.nodes if n.kind == "transship")


def test_zero_costs_and_zero_cost_cycles():
    case = problem(
        [("S", "source", 5), ("M", "transship"), ("N", "transship"), ("D", "sink", 5)],
        [
            ("in", "S", "M", 5, 0),
            ("go", "M", "N", 5, 0),
            ("back", "N", "M", 5, 0),
            ("out", "N", "D", 5, 0),
        ],
        5,
    )
    solution = lp.solve(case)
    assert (solution.status, solution.total_cost) == ("optimal", 0)
    assert solution.flows == {"back": 0, "go": 5, "in": 5, "out": 5}
    assert lp.is_cost_optimal(case, solution)


def test_multiple_optima_give_one_certified_answer_regardless_of_order():
    nodes = [("S", "source", 4), ("D", "sink", 4)]
    arcs = [("a", "S", "D", 4, 2), ("b", "S", "D", 4, 2)]
    case = problem(nodes, arcs, 4)
    solution = lp.solve(case)
    assert solution.total_cost == 8
    assert lp.is_cost_optimal(case, solution)
    assert solution == lp.solve(problem(nodes[::-1], arcs[::-1], 4))
    other = lp.Solution(**{**solution.__dict__, "flows": {"a": 1, "b": 3}})
    assert other.flows != solution.flows and lp.is_cost_optimal(case, other)


def test_flow_limits():
    nodes = [("S", "source", 5), ("D", "sink", 5)]
    arcs = [("zero", "S", "D", 0, 0), ("open", "S", "D", 5, 1)]
    exact = lp.solve(problem(nodes, arcs, 5))
    assert exact.status == "optimal" and exact.flows == {"open": 5, "zero": 0}
    empty = lp.solve(problem(nodes, arcs, 0))
    assert (empty.status, empty.total_cost) == ("optimal", 0)
    assert set(empty.flows.values()) == {0}
    over = lp.solve(problem(nodes, arcs, 5.00001))
    assert over.status == "infeasible" and over.max_deliverable == 5


def test_large_unit_costs_do_not_loop_on_rounding():
    # An absolute tolerance turned rounding noise into a negative cycle here.
    rng = random.Random(1)
    kinds = [("S", "source"), ("R", "source"), ("M", "transship")]
    kinds += [("N", "transship"), ("D", "sink"), ("E", "sink")]
    for _ in range(300):
        nodes = [
            (n, k, None if k == "transship" else rng.random() * 5e7) for n, k in kinds
        ]
        pairs = [(t, h) for t, _ in kinds for h, _ in kinds if t != h]
        arcs = [
            (f"a{i}", t, h, rng.random() * 4e7, rng.choice((0.0, rng.random() * 7e8)))
            for i, (t, h) in enumerate(p for p in pairs if rng.random() < 0.4)
        ]
        case = problem(nodes, arcs, rng.random() * 6e7)
        solution = lp.solve(case)
        if solution.status == "optimal":
            assert lp.is_cost_optimal(case, solution)


def brute_force(case):
    """Cheapest integer flow by enumeration (integral data, integral optimum)."""
    best = None
    for flows in itertools.product(*(range(int(a.capacity) + 1) for a in case.arcs)):
        out = {n.id: 0 for n in case.nodes}
        for arc, flow in zip(case.arcs, flows, strict=True):
            out[arc.tail] += flow
            out[arc.head] -= flow
        feasible = all(
            (n.kind == "transship" and out[n.id] == 0)
            or (n.kind == "source" and 0 <= out[n.id] <= n.limit)
            or (n.kind == "sink" and 0 <= -out[n.id] <= n.limit)
            for n in case.nodes
        )
        sent = sum(out[n.id] for n in case.nodes if n.kind == "source")
        if feasible and sent == case.target:
            cost = sum(a.unit_cost * f for a, f in zip(case.arcs, flows, strict=True))
            best = cost if best is None else min(best, cost)
    return best


def test_matches_exhaustive_search_on_random_networks():
    rng = random.Random(20261213)
    nodes = [("S", "source", 4), ("M", "transship"), ("N", "transship")]
    nodes.append(("D", "sink", 4))
    pairs = [("S", "M"), ("S", "N"), ("M", "N"), ("N", "M"), ("M", "D"), ("N", "D")]
    outcomes = set()
    for _ in range(150):
        arcs = [
            (f"a{i}", tail, head, rng.randint(0, 3), rng.randint(0, 6))
            for i, (tail, head) in enumerate(pairs)
        ]
        case = problem(nodes, arcs, rng.randint(1, 4))
        solution, expected = lp.solve(case), brute_force(case)
        outcomes.add(solution.status)
        if expected is None:
            assert solution.status == "infeasible"
        else:
            assert solution.total_cost == pytest.approx(expected)
    assert outcomes == {"optimal", "infeasible"}


def test_matches_exhaustive_search_with_two_sources_and_two_sinks():
    rng = random.Random(20261214)
    nodes = [("S", "source", 3), ("R", "source", 2), ("M", "transship")]
    nodes += [("D", "sink", 3), ("E", "sink", 2)]
    pairs = [("S", "M"), ("R", "M"), ("M", "D"), ("M", "E"), ("S", "D"), ("R", "E")]
    for _ in range(150):
        arcs = [
            (f"a{i}", tail, head, rng.randint(0, 3), rng.randint(0, 3))
            for i, (tail, head) in enumerate(pairs)
        ]
        case = problem(nodes, arcs, rng.randint(1, 5))
        solution, expected = lp.solve(case), brute_force(case)
        if expected is None:
            assert solution.status == "infeasible"
        else:
            assert solution.total_cost == pytest.approx(expected)
            assert lp.violations(case, solution) == []


@pytest.mark.parametrize(
    "nodes,arcs,target",
    [
        ([("S", "source", 1), ("S", "sink", 1)], [], 1),
        ([("S", "source", None)], [], 1),
        ([("S", "source", 1)], [("a", "S", "X", 1, 1)], 1),
        ([("S", "source", 1), ("D", "sink", 1)], [("a", "S", "D", -1, 1)], 1),
        ([("S", "source", 1), ("D", "sink", 1)], [("a", "S", "D", 1, -1)], 1),
        ([("S", "source", 1)], [], float("nan")),
    ],
)
def test_invalid_input_is_rejected(nodes, arcs, target):
    with pytest.raises(ValueError):
        lp.solve(problem(nodes, arcs, target))


def test_runner_refuses_non_synthetic_data(tmp_path):
    raw = json.loads((runner.DATA / "network.json").read_text("utf-8"))
    raw["evidence_class"] = "observed"
    path = tmp_path / "network.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="synthetic"):
        runner.load_cases(path)


def test_committed_results_are_current(tmp_path):
    runner.build(tmp_path / "results.json")
    committed = (runner.DATA / "results.json").read_text("utf-8")
    assert json.loads((tmp_path / "results.json").read_text("utf-8")) == json.loads(
        committed
    )
