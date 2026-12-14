"""Solve the synthetic validation network of Lote 10A."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

from geoinfra import lp

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "lp" / "synthetic"


def load_cases(path: Path) -> dict[str, lp.Problem]:
    """Build each case; refuses anything not declared as synthetic test data."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw.get("evidence_class") != "synthetic_test":
        raise ValueError("This runner only accepts synthetic_test networks.")
    base = lp.Problem(
        nodes=tuple(lp.Node(**n) for n in raw["nodes"]),
        arcs=tuple(lp.Arc(**a) for a in raw["arcs"]),
        target=raw["target"],
        flow_unit=raw["flow_unit"],
        cost_unit=raw["cost_unit"],
    )
    cases = {}
    for case in raw["cases"]:
        limits = case.get("limits", {})
        removed = set(case.get("remove_arcs", ()))
        capacities = case.get("capacities", {})
        cases[case["id"]] = replace(
            base,
            target=case.get("target", base.target),
            nodes=tuple(
                replace(n, limit=limits.get(n.id, n.limit)) for n in base.nodes
            ),
            arcs=tuple(
                replace(a, capacity=capacities.get(a.id, a.capacity))
                for a in base.arcs
                if a.id not in removed
            ),
        )
    return cases


def build(output: Path = DATA / "results.json") -> None:
    source = DATA / "network.json"
    results = {}
    for name, problem in load_cases(source).items():
        solution = lp.solve(problem)
        result = {"target": problem.target, **asdict(solution)}
        if solution.status == "optimal":
            result["violations"] = lp.violations(problem, solution)
            result["cost_optimal"] = lp.is_cost_optimal(problem, solution)
            result["capacity_value"] = {
                label: lp.capacity_value(problem, label, 1000.0)
                for label in solution.binding
                if label in solution.flows
            }
        results[name] = result
    content = source.read_bytes().replace(b"\r\n", b"\n")
    payload = {
        "evidence_class": "synthetic_test",
        "flow_unit": problem.flow_unit,
        "cost_unit": problem.cost_unit,
        "input_sha256": hashlib.sha256(content).hexdigest(),
        "cases": results,
    }
    output.write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build()
