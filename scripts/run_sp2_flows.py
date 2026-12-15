"""SP-2.4: required flows on the four exported trees, solver cross-check, what-if.

What this does (and does not):

* Reads only the validated SP-2.2 balance and SP-2.3 network tables; it never
  touches the SP-1b rasters or arrays and invents no input.
* Solves the single-commodity transport problem with ``geoinfra.lp`` on each
  tree, compressed to its segments (series edges carry one flow; see the
  limits in docs/research/pilot-sp-sp2.md), and expands the flows to edges.
* Re-solves every case independently on the edge-level tree with SciPy
  (``sp2_flows_scipy.py``, development dependency) and compares the two.
* On a tree the path of every source is fixed by topology, so the LP chooses no
  route: the required flow is the supply accumulated upstream. It is not a
  capacity, not an operational flow, and REPLAN has no documented receiving
  capacity.
* The capacity what-if applies *hypothetical, uniform* per-segment limits taken
  from the flow distribution of the reference tree. They are a sensitivity
  test, not a design or real capacity, and carry no cost.

Results go to ``data/supply/sp2/flows/<run_id>/``; an existing run is never
overwritten.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from geoinfra import lp  # noqa: E402

SP2 = ROOT / "data/supply/sp2"
NETDIR = SP2 / "network"
FLOWS = SP2 / "flows"
REFERENCE = "shared_ibge_P"
EXPORT = ("shared_ibge_P", "shared_ana_P", "shared_cpla_P", "union_ibge_P")
LEVELS = ("low", "central", "high")
JULY_DAYS, YEAR_DAYS = 31, 365
# (id, level, period kind, flow unit, nodes.csv field, requirements.csv field,
#  balance_july_vs_annual.csv column)
SCENARIOS = tuple(
    (f"{kind}_{lv}", lv, kind, unit, node_f.format(lv), req_f.format(lv), bal)
    for kind, unit, node_f, req_f, bal in (
        ("annual", "kt/yr", "annual_{}_kt", "req_annual_{}_kt", "annual_kt"),
        (
            "july_month",
            "kt/month",
            "july_{}_kt_per_month",
            "req_july_{}_kt_per_month",
            "july_kt_per_month",
        ),
        (
            "july_day",
            "t/d",
            "july_{}_mean_t_per_d",
            "req_july_{}_mean_t_per_d",
            "july_mean_t_per_d",
        ),
    )
    for lv in LEVELS
)
WHATIF = ("annual_central", "july_day_central")
QUANTILES = (0.50, 0.75, 0.90, 0.95)
FRACTIONS = (0.90, 0.75, 0.50, 0.25)  # of the reference's largest segment flow
TOL_ABS = 1e-6
TOL_REL = 1e-7
ROUNDING_T_PER_D = 0.0165  # worst rounding of one 3-decimal kt/month value in t/d
CLASSES = (
    ("zero", 0.0, 0.0),
    ("(0,1%]", 0.0, 0.01),
    ("(1,5%]", 0.01, 0.05),
    ("(5,25%]", 0.05, 0.25),
    ("(25,50%]", 0.25, 0.50),
    (">50%", 0.50, math.inf),
)
CAUTION = (
    "hypothetical uniform per-segment limit for a sensitivity test; "
    "not a real or design capacity; real capacity unknown"
)


# --------------------------------------------------------------------------
# input


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def group(rows: list[dict], key: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        out[row[key]].append(row)
    return dict(out)


def load_data(root: Path = ROOT) -> dict:
    net, sp2 = root / "data/supply/sp2/network", root / "data/supply/sp2"
    return {
        "nodes": read_csv(net / "nodes.csv"),
        "members": read_csv(net / "node_members.csv"),
        "unplaced": read_csv(net / "unplaced_facilities.csv"),
        "edges": group(read_csv(net / "edges.csv"), "network_id"),
        "segments": group(read_csv(net / "segments.csv"), "network_id"),
        "requirements": group(read_csv(net / "segment_requirements.csv"), "network_id"),
        "registry": {
            r["network_id"]: r for r in read_csv(net / "network_registry.csv")
        },
        "summary": read_csv(net / "network_flow_summary.csv"),
        "balance": read_csv(sp2 / "balance_july_vs_annual.csv"),
    }


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------
# tree


class Tree:
    """A recorded tree, rooted at REPLAN, with its segment-compressed form."""

    def __init__(self, network_id: str, edge_rows: list[dict], seg_rows: list[dict]):
        self.id = network_id
        self.edges = [
            (
                e["edge_id"],
                e["child_cell"],
                e["parent_cell"],
                float(e["length_km"]),
                e["segment_id"],
            )
            for e in edge_rows
        ]
        roots = {e[2] for e in self.edges} - {e[1] for e in self.edges}
        if len(roots) != 1:
            raise ValueError(f"{network_id}: expected one root, found {len(roots)}")
        self.root = roots.pop()
        self.seg_ids = [s["segment_id"] for s in seg_rows]
        self.seg_up = {s["segment_id"]: s["upstream_cell"] for s in seg_rows}
        self.seg_down = {s["segment_id"]: s["downstream_cell"] for s in seg_rows}
        # Exact sum of the edge lengths (4 decimals); the segment table rounds to 3.
        self.seg_km: dict[str, float] = defaultdict(float)
        for edge in self.edges:
            self.seg_km[edge[4]] += edge[3]
        for row in seg_rows:
            slack = 0.0006 + 7e-6 * float(row["n_diagonal"])  # 4-decimal diagonal steps
            if abs(self.seg_km[row["segment_id"]] - float(row["length_km"])) > slack:
                raise ValueError(f"{row['segment_id']}: length differs from its edges")
        self.out_seg = {up: sid for sid, up in self.seg_up.items()}
        if len(self.out_seg) != len(self.seg_ids):
            raise ValueError(f"{network_id}: a cell starts more than one segment")
        self.nodes = set(self.seg_up.values()) | set(self.seg_down.values())
        children: dict[str, list[str]] = defaultdict(list)
        for sid, down in self.seg_down.items():
            children[down].append(sid)
        self.bfs = [self.root]
        self.dist = {self.root: 0.0}
        for cell in self.bfs:
            for sid in children.get(cell, []):
                up = self.seg_up[sid]
                self.dist[up] = self.dist[cell] + self.seg_km[sid]
                self.bfs.append(up)
        if len(self.bfs) != len(self.nodes):
            raise ValueError(f"{network_id}: segments do not form one tree")
        self.root_segs = [s for s in self.seg_ids if self.seg_down[s] == self.root]
        self.edge_pairs = [(e[1], e[2], e[3]) for e in self.edges]

    def branch_of(self, cell: str) -> str:
        """Segment that enters the root on the path of ``cell``."""
        while True:
            sid = self.out_seg[cell]
            if self.seg_down[sid] == self.root:
                return sid
            cell = self.seg_down[sid]

    def path(self, cell: str) -> list[str]:
        out = []
        while cell != self.root:
            sid = self.out_seg[cell]
            out.append(sid)
            cell = self.seg_down[sid]
        return out


def supply_of(data: dict, field: str) -> dict[str, float]:
    return {n["cell"]: float(n[field]) for n in data["nodes"] if n["kind"] == "supply"}


def expand(tree: Tree, seg_flow: dict[str, float]) -> np.ndarray:
    return np.array([seg_flow[e[4]] for e in tree.edges])


# --------------------------------------------------------------------------
# internal solver (geoinfra.lp) on the compressed tree


def build_problem(
    tree: Tree,
    supply: dict[str, float],
    unit: str,
    caps: dict[str, float] | None = None,
    target: float | None = None,
    km_cost: bool = True,
) -> lp.Problem:
    """Required flow: cost = km (t.km), no binding limit. What-if: cost 0.

    The sink limit and the default arc capacity equal the total offer: they are
    technical upper bounds that never bind, not capacities of the system.
    """
    total = sum(supply.values())
    nodes = []
    for cell in sorted(tree.nodes):
        if cell == tree.root:
            nodes.append(lp.Node(f"n{cell}", "sink", total))
        elif cell in supply:
            nodes.append(lp.Node(f"n{cell}", "source", supply[cell]))
        else:
            nodes.append(lp.Node(f"n{cell}", "transship"))
    arcs = tuple(
        lp.Arc(
            sid,
            f"n{tree.seg_up[sid]}",
            f"n{tree.seg_down[sid]}",
            total if caps is None else caps[sid],
            tree.seg_km[sid] if km_cost else 0.0,
        )
        for sid in tree.seg_ids
    )
    return lp.Problem(
        tuple(nodes),
        arcs,
        total if target is None else target,
        unit,
        "km" if km_cost else "none",
    )


def solve_required(tree: Tree, supply: dict[str, float], unit: str) -> dict:
    problem = build_problem(tree, supply, unit)
    start = time.perf_counter()
    sol = lp.solve(problem)
    seconds = time.perf_counter() - start
    return {
        "problem": problem,
        "solution": sol,
        "seg_flow": dict(sol.flows),
        "delivered": sum(sol.delivered.values()),
        "violations": lp.violations(problem, sol) if sol.status == "optimal" else ["-"],
        "certified": lp.is_cost_optimal(problem, sol),
        "seconds": seconds,
    }


def solve_capacity(
    tree: Tree, supply: dict[str, float], unit: str, caps: dict[str, float]
) -> dict:
    """Maximise the delivered total: one solve for the value, one for the flows."""
    start = time.perf_counter()
    best = lp.solve(build_problem(tree, supply, unit, caps, 0.0, False))
    problem = build_problem(tree, supply, unit, caps, best.max_deliverable, False)
    sol = lp.solve(problem)
    return {
        "problem": problem,
        "solution": sol,
        "seg_flow": dict(sol.flows),
        "delivered": sum(sol.delivered.values()),
        "violations": lp.violations(problem, sol) if sol.status == "optimal" else ["-"],
        "certified": lp.is_cost_optimal(problem, sol),
        "seconds": time.perf_counter() - start,
    }


def edge_level_problem(tree: Tree, supply: dict[str, float], unit: str) -> lp.Problem:
    total = sum(supply.values())
    cells = {e[1] for e in tree.edges} | {e[2] for e in tree.edges}
    nodes = tuple(
        lp.Node(f"n{c}", "sink", total)
        if c == tree.root
        else lp.Node(f"n{c}", "source", supply[c])
        if c in supply
        else lp.Node(f"n{c}", "transship")
        for c in sorted(cells)
    )
    arcs = tuple(lp.Arc(e[0], f"n{e[1]}", f"n{e[2]}", total, e[3]) for e in tree.edges)
    return lp.Problem(nodes, arcs, total, unit, "km")


# --------------------------------------------------------------------------
# closed form on the tree (third, solver-free reference for the what-if)


def tree_max_flow(
    tree: Tree, supply: dict[str, float], cap: dict[str, float], skip: str = ""
) -> dict:
    """Bottom-up maximum flow of a tree: out(s) = min(cap(s), inflow at its head)."""
    inflow = {c: (0.0 if c == skip else supply.get(c, 0.0)) for c in tree.nodes}
    contributors = {c: int(inflow[c] > TOL_ABS) for c in tree.nodes}
    out, excess = {}, {}
    for cell in reversed(tree.bfs):
        if cell == tree.root:
            continue
        sid = tree.out_seg[cell]
        out[sid] = min(cap[sid], inflow[cell])
        if inflow[cell] - cap[sid] > TOL_ABS:
            excess[sid] = inflow[cell] - cap[sid]
        down = tree.seg_down[sid]
        inflow[down] += out[sid]
        contributors[down] += int(out[sid] > TOL_ABS)
    multiple = sorted(s for s in excess if contributors[tree.seg_up[s]] >= 2)
    return {
        "out": out,
        "inflow": inflow,
        "delivered": inflow[tree.root],
        "excess": excess,
        "multiple_at": multiple,
    }


def min_cut(
    tree: Tree,
    supply: dict[str, float],
    unit: str,
    caps: dict[str, float],
    delivered: float,
) -> tuple[set[str], set[str], float]:
    """Source-side minimum cut of the maximum flow, taken from ``geoinfra.lp``.

    Asking for more than can be delivered makes the solver return the minimum
    cut. By max-flow = min-cut its value (segment limits plus the offers of the
    cut sources) must equal the maximum delivered: a duality check on the result.
    Equal limits in series are a tie; the cut nearest the sources is reported.
    """
    total = sum(supply.values())
    probe = lp.solve(
        build_problem(tree, supply, unit, caps, delivered + max(1.0, total), False)
    )
    segments = {s for s in probe.binding if s in caps}
    sources = {c for c in supply if f"n{c}" in probe.binding}
    value = sum(caps[s] for s in segments) + sum(supply[c] for c in sources)
    return segments, sources, value


def source_ranges(
    tree: Tree, supply: dict[str, float], cap: dict[str, float], base: dict
) -> dict[str, tuple[float, float]]:
    """Range of what each source can deliver among the maximum-flow solutions."""
    ranges = {}
    for cell, offer in supply.items():
        hi = min([offer] + [cap[s] for s in tree.path(cell)])
        if not base["excess"]:
            ranges[cell] = (offer, offer)
            continue
        without = tree_max_flow(tree, supply, cap, skip=cell)["delivered"]
        ranges[cell] = (max(0.0, base["delivered"] - without), hi)
    return ranges


# --------------------------------------------------------------------------
# statistics


def wquantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values, kind="stable")
    cum = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(cum, q * cum[-1] - 1e-12)])


def concentration(tree: Tree, seg_flow: dict[str, float], total: float) -> dict:
    flows = np.array([seg_flow[s] for s in tree.seg_ids])
    km = np.array([tree.seg_km[s] for s in tree.seg_ids])
    near = np.array([tree.dist[tree.seg_down[s]] < 100.0 for s in tree.seg_ids])
    roots = sorted((seg_flow[s] for s in tree.root_segs), reverse=True)
    share = flows / total if total else flows
    return {
        "n_segments": len(flows),
        "network_km": km.sum(),
        "median_segment_flow": float(np.median(flows)),
        "mean_segment_flow": float(flows.mean()),
        "p90_segment_flow": float(np.percentile(flows, 90)),
        "max_segment_flow": float(flows.max()),
        "km_weighted_mean_flow": float((flows * km).sum() / km.sum()),
        "km_weighted_p90_flow": wquantile(flows, km, 0.90),
        "n_root_branches": len(roots),
        "largest_root_branch_share": roots[0] / total if total else 0.0,
        "km_flow_ge_50pct": float(km[share >= 0.5].sum()),
        "km_flow_ge_90pct": float(km[share >= 0.9].sum()),
        "km_without_flow": float(km[flows <= TOL_ABS].sum()),
        "tkm_share_on_trunk": float(
            (flows * km)[share >= 0.5].sum() / (flows * km).sum()
        ),
        "km_within_100km_of_replan": float(km[near].sum()),
        "mean_flow_share_within_100km": float(share[near].mean())
        if near.any()
        else 0.0,
        "flow_times_km": float((flows * km).sum()),
        "mean_haul_km": float((flows * km).sum() / total) if total else 0.0,
    }


def class_rows(tree: Tree, seg_flow: dict[str, float], total: float) -> list[dict]:
    rows = []
    for name, low, high in CLASSES:
        picked = [
            s
            for s in tree.seg_ids
            if (
                seg_flow[s] <= TOL_ABS
                if name == "zero"
                else low < seg_flow[s] / total <= high and seg_flow[s] > TOL_ABS
            )
        ]
        rows.append(
            {
                "flow_class": name,
                "n_segments": len(picked),
                "km": sum(tree.seg_km[s] for s in picked),
            }
        )
    return rows


# --------------------------------------------------------------------------
# helpers for rows


def r6(x: float | None) -> float | str:
    return "" if x is None else round(float(x), 6)


def verdict(ok: bool) -> str:
    return "pass" if ok else "fail"


def flow_tol(total: float) -> float:
    return TOL_ABS + TOL_REL * total


def quantity_tol(scen: tuple, n: int) -> float:
    """Rounding bound of a sum of ``n`` node values (3-decimal kt, t/d from kt)."""
    return 0.0006 * n if scen[2] != "july_day" else ROUNDING_T_PER_D * n + 0.0006 * n


def provenance(registry: dict, net: str, run_id: str) -> dict:
    row = registry.get(net, {})
    return {
        "run_id": run_id,
        "network_id": net,
        "edge_set_sha256": row.get("edge_set_sha256", ""),
        "source_id": row.get("source_id", ""),
        "scenario_id": row.get("scenario_id", ""),
        "parameter_snapshot_id": row.get("parameter_snapshot_id", ""),
    }


# --------------------------------------------------------------------------
# the run


def run(
    data: dict,
    networks: tuple[str, ...] = EXPORT,
    use_scipy: bool = True,
    edge_lp: bool = True,
    run_id: str = "run-test",
) -> dict[str, list[dict]]:
    """Solve every network and scenario; returns the tables by file name."""
    if use_scipy:
        import sp2_flows_scipy as sps
    out: dict[str, list[dict]] = defaultdict(list)
    registry = data["registry"]
    trees = {n: Tree(n, data["edges"][n], data["segments"][n]) for n in networks}
    ref_rows = data["requirements"][REFERENCE]
    supply_cells = {n["cell"] for n in data["nodes"] if n["kind"] == "supply"}

    def check(cid, desc, observed, expected, ok, note=""):
        out["run_checks.csv"].append(
            {
                "check_id": cid,
                "description": desc,
                "observed": observed,
                "expected": expected,
                "status": verdict(ok) if ok is not None else "info",
                "note": note,
            }
        )

    for net, tree in trees.items():
        check(
            f"tree-{net}",
            "edges form one tree rooted at REPLAN and every supply cell is a node",
            f"{len(tree.edges)} edges, {len(tree.nodes)} nodes",
            "supply cells subset of nodes, one root",
            supply_cells <= tree.nodes and len(tree.bfs) == len(tree.nodes),
        )

    # ---- reconciliation of the supply chain (per scenario, network independent)
    by_scope = {(b["scenario"], b["scope"]): b for b in data["balance"]}
    members_by = group(data["members"], "node_id")
    for scen in SCENARIOS:
        sid, level, kind, unit, node_f, _, bal = scen
        supply = supply_of(data, node_f)
        n_nodes = len(supply)
        located = sum(supply.values())

        def member_value(m: dict, kind=kind, level=level, node_f=node_f) -> float:
            """Facility value in the scenario unit (t/d is derived from kt/month)."""
            if kind == "july_day":
                return float(m[f"july_{level}_kt_per_month"] or 0.0) * 1000 / JULY_DAYS
            return float(m[node_f] or 0.0)

        member_sum = sum(member_value(m) for m in data["members"])
        cand = float(by_scope[(level, "flow_candidates")][bal])
        unl = float(by_scope[(level, "unlocated_parcel")][bal])
        pot = float(by_scope[(level, "state_potential")][bal])
        if kind == "july_day":
            parcel = (
                sum(
                    float(u[f"july_{level}_kt_per_month"] or 0.0)
                    for u in data["unplaced"]
                    if u["status"] == "unlocated_parcel"
                )
                * 1000
                / JULY_DAYS
            )
            tol_n, tol_u = quantity_tol(scen, n_nodes), quantity_tol(scen, 11)
            tol_p = 0.01 * 1000 / JULY_DAYS
        else:
            parcel = sum(
                float(u[node_f] or 0.0)
                for u in data["unplaced"]
                if u["status"] == "unlocated_parcel"
            )
            tol_n, tol_u, tol_p = (
                quantity_tol(scen, n_nodes),
                quantity_tol(scen, 11),
                0.01,
            )
        shared_ok = True
        for node in data["nodes"]:
            if node["kind"] != "supply":
                continue
            parts = sum(member_value(m) for m in members_by[node["node_id"]])
            tol_node = ROUNDING_T_PER_D if kind == "july_day" else 1e-6
            shared_ok &= abs(parts - float(node[node_f])) <= tol_node
        rows = (
            (
                "nodes-vs-members",
                "sum of node supply vs sum of facility values",
                located,
                member_sum,
                # t/d node values are rounded to 3 decimals, members converted exactly
                0.0005 * n_nodes + 1e-6 * max(1.0, located)
                if kind == "july_day"
                else 1e-6 * max(1.0, located),
            ),
            (
                "nodes-vs-flow-candidates",
                "sum of node supply vs SP-2.2 flow candidates",
                located,
                cand,
                tol_n,
            ),
            (
                "parcel-vs-balance",
                "unlocated parcel (unplaced table) vs SP-2.2",
                parcel,
                unl,
                tol_u,
            ),
            (
                "potential",
                "flow candidates + unlocated parcel vs state potential",
                located + parcel,
                pot,
                tol_p + tol_n,
            ),
        )
        for cid, desc, lhs, rhs, tol in rows:
            out["balance_reconciliation.csv"].append(
                {
                    "scenario": sid,
                    "unit": unit,
                    "check_id": cid,
                    "description": desc,
                    "lhs": r6(lhs),
                    "rhs": r6(rhs),
                    "difference": r6(lhs - rhs),
                    "tolerance": r6(tol),
                    "status": verdict(abs(lhs - rhs) <= tol),
                    "note": "published tables carry rounded values",
                }
            )
        out["balance_reconciliation.csv"].append(
            {
                "scenario": sid,
                "unit": unit,
                "check_id": "shared-cells",
                "description": "node supply equals the sum of its members (all nodes)",
                "lhs": "",
                "rhs": "",
                "difference": "",
                "tolerance": 1e-6,
                "status": verdict(shared_ok),
                "note": "includes SP-IPR4-340/95 and SP-IPR4-161/441",
            }
        )

    # ---- required flows
    results: dict[tuple[str, str], dict] = {}
    for net, tree in trees.items():
        reqs = {r["segment_id"]: r for r in data["requirements"][net]}
        prov = provenance(registry, net, run_id)
        for scen in SCENARIOS:
            sid, level, kind, unit, node_f, req_f, _ = scen
            supply = supply_of(data, node_f)
            total = sum(supply.values())
            sol = solve_required(tree, supply, unit)
            seg_flow = sol["seg_flow"]
            x_lp = expand(tree, seg_flow)
            results[(net, sid)] = {"seg_flow": seg_flow, "total": total}
            # identity with the SP-2.3 accumulation
            worst = 0.0
            ok_id = True
            for seg, row in reqs.items():
                tol = quantity_tol(scen, int(row["n_supply_nodes_upstream"]))
                diff = abs(seg_flow[seg] - float(row[req_f]))
                worst = max(worst, diff)
                ok_id &= diff <= tol + 0.0005
            into_root = sum(seg_flow[s] for s in tree.root_segs)
            supplied = {c[1:]: v for c, v in sol["solution"].supplied.items()}
            res_lp = (
                sps.balance_residual(tree.edge_pairs, x_lp, supplied, tree.root)
                if use_scipy
                else None
            )
            row = {
                **prov,
                "supply_scenario": sid,
                "period": kind,
                "unit": unit,
                "n_sources": len(supply),
                "total_supply": r6(total),
                "delivered_lp": r6(sol["delivered"]),
                "into_replan": r6(into_root),
                "lp_status": sol["solution"].status,
                "lp_violations": len(sol["violations"]),
                "lp_cost_optimal": sol["certified"],
                "lp_seconds": round(sol["seconds"], 2),
                "tkm": r6(sum(seg_flow[s] * tree.seg_km[s] for s in tree.seg_ids)),
                "lp_total_cost_tkm": r6(sol["solution"].total_cost),
                "max_diff_vs_sp23_requirements": r6(worst),
            }
            out["flow_runs.csv"].append(row)
            val = {
                **prov,
                "supply_scenario": sid,
                "case": "required",
                "unit": unit,
                "lp_status": sol["solution"].status,
                "lp_node_residual_edge_level": r6(res_lp),
            }
            ok_all = (
                sol["solution"].status == "optimal"
                and not sol["violations"]
                and sol["certified"]
                and ok_id
                and abs(into_root - total) <= flow_tol(total)
            )
            if use_scipy:
                ref = sps.solve_required(tree.edge_pairs, supply, tree.root)
                x_sp = ref["x"]
                dx = float(np.abs(x_sp - x_lp).max())
                seg_sp = {}
                for k, e in enumerate(tree.edges):
                    seg_sp.setdefault(e[4], []).append(x_sp[k])
                dseg = max(abs(max(v) - seg_flow[s]) for s, v in seg_sp.items())
                constant = max(max(v) - min(v) for v in seg_sp.values())
                dobj = abs(ref["objective"] - sol["solution"].total_cost)
                tol = flow_tol(total)
                tol_obj = TOL_REL * max(1.0, abs(ref["objective"])) + TOL_ABS
                ok_all &= (
                    ref["status"] == "optimal"
                    and dx <= tol
                    and dseg <= tol
                    and constant <= tol
                    and dobj <= tol_obj
                    and ref["residual"] <= tol
                    and (res_lp or 0.0) <= tol
                    and abs(ref["delivered"] - total) <= tol
                )
                val.update(
                    {
                        "scipy_status": ref["status"],
                        "max_abs_edge_diff": r6(dx),
                        "max_abs_segment_diff": r6(dseg),
                        "max_in_segment_spread_scipy": r6(constant),
                        "delivered_scipy": r6(ref["delivered"]),
                        "objective_lp": r6(sol["solution"].total_cost),
                        "objective_scipy": r6(ref["objective"]),
                        "objective_abs_diff": r6(dobj),
                        "scipy_node_residual": r6(ref["residual"]),
                        "tolerance_flow": r6(tol),
                    }
                )
            val["status"] = verdict(ok_all)
            out["solver_validation.csv"].append(val)

    # ---- direct edge-level check of the compression (one slow solve)
    if edge_lp and REFERENCE in trees:
        tree = trees[REFERENCE]
        scen = next(s for s in SCENARIOS if s[0] == "annual_central")
        supply = supply_of(data, scen[4])
        problem = edge_level_problem(tree, supply, scen[3])
        start = time.perf_counter()
        sol = lp.solve(problem)
        seconds = time.perf_counter() - start
        diff = max(
            abs(sol.flows[e[0]] - results[(REFERENCE, scen[0])]["seg_flow"][e[4]])
            for e in tree.edges
        )
        out["solver_validation.csv"].append(
            {
                **provenance(registry, REFERENCE, run_id),
                "supply_scenario": scen[0],
                "case": "lp_edge_level_vs_compressed",
                "unit": scen[3],
                "lp_status": sol.status,
                "max_abs_edge_diff": r6(diff),
                "objective_lp": r6(sol.total_cost),
                "lp_edge_level_seconds": round(seconds, 1),
                "tolerance_flow": r6(flow_tol(sum(supply.values()))),
                "status": verdict(
                    sol.status == "optimal"
                    and not lp.violations(problem, sol)
                    and diff <= flow_tol(sum(supply.values()))
                ),
            }
        )

    # ---- per-edge, per-segment, per-node tables and concentration
    ref_totals = {}
    for net, tree in trees.items():
        prov = provenance(registry, net, run_id)
        by_seg = {r["segment_id"]: r for r in data["requirements"][net]}
        for sid, *_ in SCENARIOS:
            res = results[(net, sid)]
            conc = concentration(tree, res["seg_flow"], res["total"])
            out["flow_concentration.csv"].append(
                {**prov, "supply_scenario": sid, **{k: r6(v) for k, v in conc.items()}}
            )
            for row in class_rows(tree, res["seg_flow"], res["total"]):
                out["flow_by_class.csv"].append(
                    {
                        **prov,
                        "supply_scenario": sid,
                        **{
                            k: r6(v) if isinstance(v, float) else v
                            for k, v in row.items()
                        },
                    }
                )
            if net == REFERENCE:
                ref_totals[sid] = conc
        for sid_ in tree.seg_ids:
            row = {
                "network_id": net,
                "segment_id": sid_,
                "upstream_cell": tree.seg_up[sid_],
                "downstream_cell": tree.seg_down[sid_],
                "length_km": tree.seg_km[sid_],
                "distance_to_replan_km": r6(tree.dist[tree.seg_down[sid_]]),
                "n_facilities_upstream": by_seg[sid_]["n_facilities_upstream"],
            }
            for sc in SCENARIOS:
                row[f"flow_{sc[0]}"] = r6(results[(net, sc[0])]["seg_flow"][sid_])
            row["share_of_total_central"] = r6(
                results[(net, "annual_central")]["seg_flow"][sid_]
                / results[(net, "annual_central")]["total"]
            )
            row["note"] = "required flow = upstream supply; not a capacity"
            out["segment_flows.csv"].append(row)
        for e in tree.edges:
            row = {
                "network_id": net,
                "edge_id": e[0],
                "segment_id": e[4],
                "child_cell": e[1],
                "parent_cell": e[2],
                "length_km": e[3],
            }
            for sc in SCENARIOS:
                row[f"flow_{sc[0]}"] = r6(results[(net, sc[0])]["seg_flow"][e[4]])
            out["edge_flows.csv"].append(row)
        # node balances on the compressed nodes
        for sc in SCENARIOS:
            sid, _, _, unit, node_f, _, _ = sc
            supply = supply_of(data, node_f)
            flow = results[(net, sid)]["seg_flow"]
            inflow: dict[str, float] = defaultdict(float)
            for s in tree.seg_ids:
                inflow[tree.seg_down[s]] += flow[s]
            for cell in sorted(tree.nodes):
                own = supply.get(cell, 0.0)
                outflow = (
                    inflow[cell] if cell == tree.root else flow[tree.out_seg[cell]]
                )
                out["node_balances.csv"].append(
                    {
                        "network_id": net,
                        "supply_scenario": sid,
                        "unit": unit,
                        "cell": cell,
                        "role": "destination"
                        if cell == tree.root
                        else "supply"
                        if cell in supply
                        else "other",
                        "supply": r6(own),
                        "inflow_from_upstream": r6(inflow[cell]),
                        "outflow": r6(outflow),
                        "residual": r6(own + inflow[cell] - outflow)
                        if cell != tree.root
                        else r6(inflow[cell] - outflow),
                    }
                )
        # sources
        supply = supply_of(data, "annual_central_kt")
        total = sum(supply.values())
        for cell, offer in sorted(supply.items(), key=lambda kv: int(kv[0])):
            km = tree.dist[cell]
            out["source_summary.csv"].append(
                {
                    "network_id": net,
                    "cell": cell,
                    "annual_central_kt": r6(offer),
                    "share_of_located_supply": r6(offer / total),
                    "path_km_to_replan": r6(km),
                    "root_branch_segment": tree.branch_of(cell),
                    "kt_km": r6(offer * km),
                    "n_segments_on_path": len(tree.path(cell)),
                }
            )

    # ---- comparison of the trees (required flows)
    conc_rows = {
        (r["network_id"], r["supply_scenario"]): r
        for r in out["flow_concentration.csv"]
    }
    for (net, sid), row in conc_rows.items():
        ref = conc_rows.get((REFERENCE, sid))
        res = results[(net, sid)]
        out["network_comparison.csv"].append(
            {
                "network_id": net,
                "supply_scenario": sid,
                "role": registry.get(net, {}).get("role", ""),
                "total_supply_located": r6(res["total"]),
                "network_km": row["network_km"],
                "n_root_branches": row["n_root_branches"],
                "largest_root_branch_share": row["largest_root_branch_share"],
                "max_segment_flow": row["max_segment_flow"],
                "km_flow_ge_50pct": row["km_flow_ge_50pct"],
                "mean_haul_km": row["mean_haul_km"],
                "flow_times_km": row["flow_times_km"],
                "delta_network_km_vs_reference": r6(
                    row["network_km"] - ref["network_km"]
                )
                if ref
                else "",
                "delta_mean_haul_km_vs_reference": r6(
                    row["mean_haul_km"] - ref["mean_haul_km"]
                )
                if ref
                else "",
                "reading": (
                    "topological variants; required flow, not capacity; "
                    "no variant is declared better"
                ),
            }
        )

    # ---- capacity what-if
    if REFERENCE in data["requirements"]:
        values = np.array([float(r["req_annual_central_kt"]) for r in ref_rows])
        weights = np.array([float(r["length_km"]) for r in ref_rows])
        levels = [
            (f"Q{int(q * 100)}", q, wquantile(values, weights, q)) for q in QUANTILES
        ] + [("MAX", 1.0, float(values.max()))]
        levels += [(f"F{int(f * 100)}", f, f * float(values.max())) for f in FRACTIONS]
    else:
        levels = []
    for lid, q, value in levels:
        out["capacity_levels.csv"].append(
            {
                "level_id": lid,
                "quantile_km_weighted": q,
                "capacity_kt_per_yr": r6(value),
                "capacity_t_per_d_equivalent": r6(value * 1000 / YEAR_DAYS),
                "capacity_kt_per_month_equivalent_july": r6(
                    value * JULY_DAYS / YEAR_DAYS
                ),
                "derivation": (
                    f"km-weighted quantile {q} of the required annual central "
                    f"segment flows of {REFERENCE}"
                    if lid.startswith("Q")
                    else f"{q} x the largest required segment flow of {REFERENCE} "
                    "(equal to its total located supply: one entry into REPLAN)"
                ),
                "caution": CAUTION,
            }
        )
    for net, tree in trees.items():
        prov = provenance(registry, net, run_id)
        for sid in WHATIF:
            scen = next(s for s in SCENARIOS if s[0] == sid)
            _, _, kind, unit, node_f, _, _ = scen
            supply = supply_of(data, node_f)
            total = sum(supply.values())
            scale = {
                "annual": 1.0,
                "july_month": JULY_DAYS / YEAR_DAYS,
                "july_day": 1000 / YEAR_DAYS,
            }[kind]
            for lid, _, value in levels:
                cap_val = value * scale
                caps = dict.fromkeys(tree.seg_ids, cap_val)
                dp = tree_max_flow(tree, supply, caps)
                sol = solve_capacity(tree, supply, unit, caps)
                seg_flow = sol["seg_flow"]
                x_lp = expand(tree, seg_flow)
                tol = flow_tol(total)
                unique = not dp["multiple_at"]
                curtailing = sorted(dp["excess"])
                ok = (
                    sol["solution"].status == "optimal"
                    and not sol["violations"]
                    and abs(sol["delivered"] - dp["delivered"]) <= tol
                    and all(seg_flow[s] <= cap_val + tol for s in tree.seg_ids)
                )
                cut_segments, cut_sources, cut_value = min_cut(
                    tree, supply, unit, caps, sol["delivered"]
                )
                ok &= abs(cut_value - sol["delivered"]) <= tol
                if unique:
                    ok &= all(
                        abs(seg_flow[s] - dp["out"][s]) <= tol for s in tree.seg_ids
                    )
                row = {
                    **prov,
                    "supply_scenario": sid,
                    "unit": unit,
                    "capacity_level": lid,
                    "capacity_per_segment": r6(cap_val),
                    "capacity_kind": "hypothetical sensitivity limit",
                    "total_supply_located": r6(total),
                    "delivered_lp": r6(sol["delivered"]),
                    "delivered_closed_form": r6(dp["delivered"]),
                    "unmet": r6(total - sol["delivered"]),
                    "fraction_delivered": r6(sol["delivered"] / total),
                    "n_limiting_segments": len(curtailing),
                    "n_cut_segments": len(cut_segments),
                    "n_cut_sources_fully_delivered": len(cut_sources),
                    "min_cut_value": r6(cut_value),
                    "cut_equals_delivered": abs(cut_value - sol["delivered"]) <= tol,
                    "cut_segments": ";".join(sorted(cut_segments)),
                    "limiting_km": r6(sum(tree.seg_km[s] for s in curtailing)),
                    "n_segments_saturated_lp": sum(
                        1 for s in tree.seg_ids if seg_flow[s] >= cap_val - tol
                    ),
                    "multiple_optimal_solutions": not unique,
                    "n_curtailing_segments_with_choice": len(dp["multiple_at"]),
                    "lp_status": sol["solution"].status,
                    "lp_violations": len(sol["violations"]),
                    "lp_cost_optimal": sol["certified"],
                    "lp_seconds": round(sol["seconds"], 2),
                }
                if use_scipy:
                    ref = sps.solve_capacity(
                        tree.edge_pairs, supply, tree.root, [cap_val] * len(tree.edges)
                    )
                    ok &= (
                        ref["status"] == "optimal"
                        and abs(ref["delivered"] - sol["delivered"]) <= tol
                        and ref["residual"] <= tol
                        and float(ref["x"].max()) <= cap_val + tol
                    )
                    row.update(
                        {
                            "delivered_scipy": r6(ref["delivered"]),
                            "scipy_status": ref["status"],
                            "scipy_node_residual": r6(ref["residual"]),
                            "delivered_abs_diff": r6(
                                abs(ref["delivered"] - sol["delivered"])
                            ),
                        }
                    )
                    if unique:
                        ok &= float(np.abs(ref["x"] - x_lp).max()) <= tol
                        row["max_abs_edge_diff_scipy"] = r6(
                            float(np.abs(ref["x"] - x_lp).max())
                        )
                row["status"] = verdict(ok)
                out["capacity_whatif.csv"].append(row)
                out["solver_validation.csv"].append(
                    {
                        **prov,
                        "supply_scenario": sid,
                        "case": f"capacity_{lid}",
                        "unit": unit,
                        "lp_status": sol["solution"].status,
                        "scipy_status": row.get("scipy_status", ""),
                        "delivered_scipy": row.get("delivered_scipy", ""),
                        "max_abs_edge_diff": row.get("max_abs_edge_diff_scipy", ""),
                        "tolerance_flow": r6(tol),
                        "status": row["status"],
                    }
                )
                for s in curtailing:
                    out["capacity_bottlenecks.csv"].append(
                        {
                            **prov,
                            "supply_scenario": sid,
                            "capacity_level": lid,
                            "segment_id": s,
                            "length_km": tree.seg_km[s],
                            "upstream_inflow_if_unlimited": r6(
                                dp["out"][s] + dp["excess"][s]
                            ),
                            "capacity_per_segment": r6(cap_val),
                            "excess_over_limit": r6(dp["excess"][s]),
                            "lp_flow": r6(seg_flow[s]),
                            "in_min_cut": s in cut_segments,
                            "choice_among_sources": s in dp["multiple_at"],
                            "caution": CAUTION,
                        }
                    )
                if curtailing:
                    exposed_paths = {c: set(tree.path(c)) for c in supply}
                    ranges = source_ranges(tree, supply, caps, dp)
                else:
                    exposed_paths, ranges = {}, {}
                for cell, offer in supply.items():
                    lo, hi = ranges.get(cell, (offer, offer))
                    out["capacity_sources.csv"].append(
                        {
                            "network_id": net,
                            "supply_scenario": sid,
                            "capacity_level": lid,
                            "cell": cell,
                            "offer": r6(offer),
                            "delivered_in_lp_solution": r6(
                                sol["solution"].supplied[f"n{cell}"]
                            ),
                            "delivered_min_among_optima": r6(lo),
                            "delivered_max_among_optima": r6(hi),
                            "crosses_limiting_segment": bool(
                                exposed_paths.get(cell, set()) & set(curtailing)
                            ),
                            "crosses_cut_segment": bool(
                                exposed_paths.get(cell, set()) & cut_segments
                            ),
                            "reading": (
                                "the LP solution is one of several optima when "
                                "multiple_optimal_solutions; use min/max"
                            ),
                        }
                    )
    # capacity comparison across trees
    pivot: dict[tuple, dict] = {}
    for row in out["capacity_whatif.csv"]:
        key = (row["supply_scenario"], row["capacity_level"])
        pivot.setdefault(
            key,
            {
                "supply_scenario": key[0],
                "capacity_level": key[1],
                "capacity_per_segment": row["capacity_per_segment"],
                "unit": row["unit"],
                "caution": CAUTION,
            },
        )[f"fraction_delivered_{row['network_id']}"] = row["fraction_delivered"]
    out["capacity_comparison.csv"] = list(pivot.values())
    out["_levels"] = [
        {"level_id": a, "q": b, "value_kt_per_yr": c} for a, b, c in levels
    ]
    return dict(out)


# --------------------------------------------------------------------------
# outputs


def fieldnames(rows: list[dict]) -> list[str]:
    names: list[str] = []
    for row in rows:
        for key in row:
            if key not in names:
                names.append(key)
    return names


def write_tables(tables: dict[str, list[dict]], folder: Path) -> dict[str, str]:
    folder.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name, rows in sorted(tables.items()):
        if name.startswith("_"):
            continue
        path = folder / name
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=fieldnames(rows), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
        hashes[name] = sha256_file(path)
    return hashes


def git_head() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def input_hashes() -> dict[str, str]:
    files = [
        NETDIR / n
        for n in (
            "nodes.csv",
            "node_members.csv",
            "edges.csv",
            "segments.csv",
            "segment_requirements.csv",
            "unplaced_facilities.csv",
            "network_registry.csv",
            "network_flow_summary.csv",
            "network_manifest.json",
        )
    ] + [SP2 / "balance_july_vs_annual.csv", SP2 / "balance_manifest.json"]
    return {str(p.relative_to(ROOT)).replace("\\", "/"): sha256_file(p) for p in files}


def code_hashes() -> dict[str, str]:
    files = [
        ROOT / "scripts/run_sp2_flows.py",
        ROOT / "scripts/sp2_flows_scipy.py",
        ROOT / "src/geoinfra/lp.py",
    ]
    return {str(p.relative_to(ROOT)).replace("\\", "/"): sha256_file(p) for p in files}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--networks", nargs="*", default=list(EXPORT))
    parser.add_argument("--no-scipy", action="store_true")
    parser.add_argument("--skip-edge-lp", action="store_true")
    parser.add_argument("--out-root", type=Path, default=FLOWS)
    args = parser.parse_args(argv)
    settings = {
        "networks": args.networks,
        "scipy": not args.no_scipy,
        "edge_lp": not args.skip_edge_lp,
    }
    inputs, code = input_hashes(), code_hashes()
    run_id = (
        "sp2-4-"
        + hashlib.sha256(
            json.dumps([inputs, code, settings], sort_keys=True).encode()
        ).hexdigest()[:12]
    )
    folder = args.out_root / run_id
    if folder.exists():
        print(f"{run_id} already exists; nothing overwritten: {folder}")
        return 0
    start = time.perf_counter()
    data = load_data()
    tables = run(
        data,
        tuple(args.networks),
        use_scipy=not args.no_scipy,
        edge_lp=not args.skip_edge_lp,
        run_id=run_id,
    )
    summary = defaultdict(int)
    for name in (
        "run_checks.csv",
        "solver_validation.csv",
        "capacity_whatif.csv",
        "balance_reconciliation.csv",
    ):
        for row in tables.get(name, []):
            summary[f"{name}:{row['status']}"] += 1
    hashes = write_tables(tables, folder)
    versions = {"python": platform.python_version(), "numpy": np.__version__}
    if not args.no_scipy:
        import sp2_flows_scipy as sps

        versions.update(sps.versions())
    manifest = {
        "stage": "SP-2.4",
        "run_id": run_id,
        "created": datetime.now().isoformat(timespec="seconds"),
        "git_head": git_head(),
        "settings": settings,
        "versions": versions,
        "solver_internal": "geoinfra.lp (successive shortest paths, pure Python)",
        "solver_independent": "scipy.optimize.linprog, method=highs"
        if not args.no_scipy
        else "not run",
        "tolerances": {
            "flow_abs": TOL_ABS,
            "flow_rel": TOL_REL,
            "july_t_per_d_rounding_per_node": ROUNDING_T_PER_D,
        },
        "capacity_levels": tables.get("_levels", []),
        "capacity_caution": CAUTION,
        "inputs_sha256": inputs,
        "code_sha256": code,
        "outputs_sha256": hashes,
        "summary": dict(summary),
        "runtime_seconds": round(time.perf_counter() - start, 1),
        "interpretation": (
            "required flow = supply accumulated upstream on a fixed tree; not a "
            "capacity or operational flow; REPLAN receiving capacity unknown"
        ),
    }
    (folder / "flows_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with (args.out_root / "runs_index.csv").open(
        "a", encoding="utf-8", newline=""
    ) as h:
        csv.writer(h, lineterminator="\n").writerow(
            [
                run_id,
                manifest["created"],
                manifest["git_head"],
                json.dumps(dict(summary)),
            ]
        )
    print(run_id, dict(summary), f"{manifest['runtime_seconds']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
