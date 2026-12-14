"""Fixed-network, fixed-capacity transport LP (Lote 10A).

    min   sum_a c_a x_a
    s.t.  out(n) - in(n) = s_n - d_n        for every node n
          0 <= x_a <= u_a
          0 <= s_n <= offer_n    (sources)
          0 <= d_n <= receive_n  (sinks)
          sum_n d_n = target

Single commodity, so the LP is a minimum-cost flow and is solved exactly by
successive shortest paths. The solver knows nothing about files or the portal;
units are declared by the problem and only carried through.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

KINDS = ("source", "transship", "sink")
TOLERANCE = 1e-6  # in flow units
COST_TOLERANCE = 1e-12  # relative to the largest unit cost


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    limit: float | None = None  # offer of a source, receiving limit of a sink


@dataclass(frozen=True)
class Arc:
    id: str
    tail: str
    head: str
    capacity: float
    unit_cost: float


@dataclass(frozen=True)
class Problem:
    nodes: tuple[Node, ...]
    arcs: tuple[Arc, ...]
    target: float
    flow_unit: str
    cost_unit: str


@dataclass(frozen=True)
class Solution:
    status: str  # "optimal" or "infeasible"
    reason: str  # empty when optimal
    flows: dict[str, float]
    supplied: dict[str, float]
    delivered: dict[str, float]
    total_cost: float | None  # cost_unit x flow_unit; None when infeasible
    max_deliverable: float
    binding: tuple[str, ...]  # optimal: saturated limits; infeasible: minimum cut


class _Edge:
    __slots__ = ("tail", "head", "residual", "cost", "label")

    def __init__(self, tail, head, residual, cost, label):
        self.tail, self.head = tail, head
        self.residual, self.cost, self.label = residual, cost, label


_SOURCE, _SINK = ("super", "source"), ("super", "sink")


def validate(problem: Problem) -> None:
    ids = [n.id for n in problem.nodes]
    if len(set(ids)) != len(ids):
        raise ValueError("Node IDs must be unique.")
    if len({a.id for a in problem.arcs}) != len(problem.arcs):
        raise ValueError("Arc IDs must be unique.")
    if {a.id for a in problem.arcs} & set(ids):
        raise ValueError("Arc IDs must differ from node IDs.")
    if not problem.flow_unit or not problem.cost_unit:
        raise ValueError("flow_unit and cost_unit are required.")

    def check(value: float | None, label: str) -> None:
        if value is None or not math.isfinite(value) or value < 0:
            raise ValueError(f"{label} must be a finite non-negative number.")

    check(problem.target, "target")
    for node in problem.nodes:
        if node.kind not in KINDS:
            raise ValueError(f"{node.id}: kind must be one of {KINDS}.")
        if node.kind == "transship":
            if node.limit is not None:
                raise ValueError(f"{node.id}: transshipment nodes have no limit.")
        else:
            check(node.limit, f"{node.id} limit")
    known = set(ids)
    for arc in problem.arcs:
        if arc.tail not in known or arc.head not in known or arc.tail == arc.head:
            raise ValueError(f"{arc.id}: tail and head must be two known nodes.")
        check(arc.capacity, f"{arc.id} capacity")
        check(arc.unit_cost, f"{arc.id} unit_cost")


def _bounded_items(problem: Problem):
    """(label, tail, head, capacity, cost) of every bounded variable."""
    for node in sorted(problem.nodes, key=lambda n: n.id):
        if node.kind == "source":
            yield node.id, _SOURCE, node.id, node.limit, 0.0
        elif node.kind == "sink":
            yield node.id, node.id, _SINK, node.limit, 0.0
    for arc in sorted(problem.arcs, key=lambda a: a.id):
        yield arc.id, arc.tail, arc.head, arc.capacity, arc.unit_cost


def _residual(problem: Problem, amounts: dict[str, float]) -> list[_Edge]:
    """Residual graph edges for the given amount on each bounded variable."""
    edges = []
    for label, tail, head, capacity, cost in _bounded_items(problem):
        used = amounts.get(label, 0.0)
        edges.append(_Edge(tail, head, capacity - used, cost, label))
        edges.append(_Edge(head, tail, used, -cost, label))
    return edges


def _shortest_paths(edges, start_distances):
    """Bellman-Ford. Returns (distances, parent edge, still_improving)."""
    distance = dict(start_distances)
    parent: dict = {}
    nodes = {e.tail for e in edges} | {e.head for e in edges}
    # Scaled to the data: rounding must not look like a cheaper path or a cycle.
    slack = COST_TOLERANCE * max((abs(e.cost) for e in edges), default=0.0)
    improving = False
    for _ in range(len(nodes) + 1):
        improving = False
        for edge in edges:
            if edge.residual <= TOLERANCE or edge.tail not in distance:
                continue
            candidate = distance[edge.tail] + edge.cost
            if candidate < distance.get(edge.head, math.inf) - slack:
                distance[edge.head] = candidate
                parent[edge.head] = edge
                improving = True
        if not improving:
            break
    return distance, parent, improving


def solve(problem: Problem) -> Solution:
    """Cheapest way to deliver exactly ``target``, or why it cannot be done."""
    validate(problem)
    items = list(_bounded_items(problem))
    amounts = {label: 0.0 for label, *_ in items}
    edges = _residual(problem, amounts)
    pairs = dict(zip(edges[::2], edges[1::2], strict=True))
    twin = {**pairs, **{back: ahead for ahead, back in pairs.items()}}

    def augment(limit: float) -> float:
        """Push flow along the cheapest paths until ``limit`` or saturation."""
        sent = 0.0
        while limit - sent > TOLERANCE:
            _, parent, _ = _shortest_paths(edges, {_SOURCE: 0.0})
            if _SINK not in parent:
                break
            path, node = [], _SINK
            while node != _SOURCE:
                path.append(parent[node])
                node = parent[node].tail
            step = min(limit - sent, *(e.residual for e in path))
            for edge in path:
                edge.residual -= step
                twin[edge].residual += step
            sent += step
        return sent

    delivered_total = augment(problem.target)
    feasible = problem.target - delivered_total <= TOLERANCE
    for ahead, back in pairs.items():
        amounts[ahead.label] = back.residual
    max_deliverable = delivered_total + augment(math.inf)

    node_kind = {n.id: n.kind for n in problem.nodes}
    flows = {a.id: amounts[a.id] for a in sorted(problem.arcs, key=lambda a: a.id)}
    supplied = {i: amounts[i] for i, k in sorted(node_kind.items()) if k == "source"}
    delivered = {i: amounts[i] for i, k in sorted(node_kind.items()) if k == "sink"}
    if feasible:
        binding = tuple(
            label
            for label, _, _, capacity, _ in items
            if capacity - amounts[label] <= TOLERANCE
        )
        cost = sum(a.unit_cost * flows[a.id] for a in problem.arcs)
        return Solution(
            "optimal", "", flows, supplied, delivered, cost, max_deliverable, binding
        )

    # Minimum cut of the maximum flow: what actually limits delivery.
    reachable = set(
        _shortest_paths(
            [_Edge(e.tail, e.head, e.residual, 0.0, e.label) for e in edges],
            {_SOURCE: 0.0},
        )[0]
    )
    cut = tuple(
        label
        for label, tail, head, _, _ in items
        if tail in reachable and head not in reachable
    )
    offer = sum(n.limit for n in problem.nodes if n.kind == "source")
    receive = sum(n.limit for n in problem.nodes if n.kind == "sink")
    if problem.target - offer > TOLERANCE:
        reason = "insufficient_supply"
    elif problem.target - receive > TOLERANCE:
        reason = "insufficient_receiving"
    else:
        reason = "insufficient_network_capacity"
    empty = dict.fromkeys
    return Solution(
        "infeasible",
        reason,
        empty(flows, 0.0),
        empty(supplied, 0.0),
        empty(delivered, 0.0),
        None,
        max_deliverable,
        cut,
    )


def violations(problem: Problem, solution: Solution) -> list[str]:
    """Check an optimal solution from the model equations, not from the solver."""
    found = []
    balance = {n.id: 0.0 for n in problem.nodes}
    for arc in problem.arcs:
        flow = solution.flows[arc.id]
        if not -TOLERANCE <= flow <= arc.capacity + TOLERANCE:
            found.append(f"{arc.id}: flow outside [0, capacity]")
        balance[arc.tail] += flow
        balance[arc.head] -= flow
    for node in problem.nodes:
        injected = {
            "source": solution.supplied.get(node.id, 0.0),
            "sink": -solution.delivered.get(node.id, 0.0),
            "transship": 0.0,
        }[node.kind]
        if abs(balance[node.id] - injected) > TOLERANCE:
            found.append(f"{node.id}: mass not conserved")
        amount = -injected if node.kind == "sink" else injected
        if node.limit is not None and not (
            -TOLERANCE <= amount <= node.limit + TOLERANCE
        ):
            found.append(f"{node.id}: amount outside [0, limit]")
    for label, total in (
        ("delivered", sum(solution.delivered.values())),
        ("supplied", sum(solution.supplied.values())),
    ):
        if abs(total - problem.target) > TOLERANCE:
            found.append(f"total {label} differs from target")
    cost = sum(a.unit_cost * solution.flows[a.id] for a in problem.arcs)
    if solution.total_cost is None or not math.isclose(
        cost, solution.total_cost, rel_tol=1e-9, abs_tol=TOLERANCE
    ):
        found.append("total cost does not match flows")
    return found


def is_cost_optimal(problem: Problem, solution: Solution) -> bool:
    """Optimality certificate: feasible and no negative-cost residual cycle."""
    if solution.status != "optimal" or violations(problem, solution):
        return False
    amounts = {**solution.flows, **solution.supplied, **solution.delivered}
    edges = _residual(problem, amounts)
    start = {node: 0.0 for e in edges for node in (e.tail, e.head)}
    return not _shortest_paths(edges, start)[2]


def capacity_value(problem: Problem, arc_id: str, extra: float) -> float | None:
    """Cost saved per extra unit of capacity on one arc, by solving again."""
    if arc_id not in {a.id for a in problem.arcs}:
        raise ValueError(f"Unknown arc: {arc_id}")
    base = solve(problem)
    arcs = tuple(
        replace(a, capacity=a.capacity + extra) if a.id == arc_id else a
        for a in problem.arcs
    )
    relaxed = solve(replace(problem, arcs=arcs))
    if base.total_cost is None or relaxed.total_cost is None or extra <= 0:
        return None
    return (base.total_cost - relaxed.total_cost) / extra
