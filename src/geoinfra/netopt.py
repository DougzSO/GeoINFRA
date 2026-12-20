"""Alternative transport systems by source, decided by MILP (Modelar, track M).

Input: a corridor graph (``corridor-graph/1``), the road matrix, the cost
parameters and the pilot contract (``pilot.yaml``). The module knows nothing
about any pilot: node ids, destinations, enabled modes and capacities all come
from those four inputs.

Configurations (a configuration whose mode the pilot does not enable is not
generated):

* ``a`` independent routes: every served source pays its own shortest path;
* ``b`` shared network: pipeline only, edges shared, one capacity class per edge. By
default
  only the edges of the reference routes (R0, one per source) are candidates, which
  solves
  to optimality in a fraction of a second; ``network_scope="all_routes"`` offers every
  edge
  of the graph, which can exceed the time limit (``feasible_not_proven``, ADR-0028);
* ``c`` reference network (ADR-0034, ADR-0024): a ramal from each source to the right
  of way (one way, toward the trunk), the trunk along OSBRA/GASBOL (edges with the
  ``reference`` field) and the computed link to the destination, all from the graph's
  ``reference_network`` block. Trunk edges may carry a user reduction (default 0 %,
  origin HIPÓTESE, "exige acordo com o operador"); ``max_branch_km`` leaves out sources
  whose ramal is longer. Without that block (e.g. ES) c keeps the older meaning: trunk
  edges on top of the R0 routes. Unlike b, c is not solved in under 2 s (5 to 13 s on
  the SP base preset);
* ``d`` mixed: shared network plus truck/rail legs to the destination or to a
  declared hub, decided source by source, or exclusion;
* ``e`` truck only.

MILP (all network configurations)::

    min   sum_a km_a sum_k c_k y[a,k]  +  sum legs  +  penalty
    s.t.  sum_k y[a,k] <= 1                       one class per edge
          f+[a] + f-[a] <= sum_k cap_k y[a,k]     capacity of the chosen class
          out(n) - in(n) - inj(n) + absorb(n) = 0 mass balance
          xp[i] + sum_h z[i,h] <= 1               one decision per source
          sum_i s_i served_i = target             equality (or penalty)

Connectivity comes only from the edges of the graph (never from proximity).
Everything here is a screening alternative: not a route, not a feasibility or
engineering result, and the cost total is partial while items are "não incluído".
Flows are in kt CO2 per year; costs are in the currency/year of ``NetoptParams``.
"""

from __future__ import annotations

import heapq
import math
import re
import time
from collections import defaultdict, deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np
import scipy.sparse as sp

from geoinfra.hashing import sha256_value

try:  # scipy >= 1.9
    from scipy.optimize import Bounds, LinearConstraint, milp
except ImportError:  # pragma: no cover - the fallback below is used instead
    milp = None  # type: ignore[assignment]

CONFIGS: dict[str, str] = {
    "a": "rotas independentes",
    "b": "rede compartilhada",
    "c": "tronco pela infraestrutura de referência com ramais",
    "d": "misto (rede, caminhão ou ferrovia até o destino ou hub), por MILP",
    "e": "só caminhão",
}
ALLOCATIONS = ("flow_km", "flow")
# Candidate edges of the network configurations (ADR-0028): the reference routes only
# (fast)
# or every route of the graph (slow, may not prove the optimum within the time limit).
SCOPES = ("reference_routes", "all_routes")
REFERENCE_ROUTE = "R0"
# HIPÓTESE (no source): the shortfall penalty the portal starts from, 1,000 per t
# (about ten times the mean cost per tonne of the SP base preset). The engine itself has
# no default penalty: delivery stays an equality unless a caller passes one. The portal
# mirrors this value.
DEFAULT_SHORTFALL_PENALTY_PER_KT = 1_000_000.0
# d chooses between modes, so its relative MIP gap is capped (ADR-0038): with a
# shortfall penalty the objective is dominated by the penalty term, and a 1 % gap on it
# let the solver stop with a modal mix that costs more than truck only.
MIXED_MIP_REL_GAP = 1e-7
SCHEMA = "netopt/1"
TOL = 1e-6
REFERENCE_ALERT = "exige acordo com o operador; não é direito de passagem"
NOT_INCLUDED = "não incluído"
CONTEXT_TRANSFER = "transferência de contexto"
MODE_NAMES = {"pipeline": "duto", "road": "caminhão", "rail": "ferrovia"}
ITEM_COMPRESSION = "compressão"
ITEM_CONDITIONING = "condicionamento"
ITEM_LIQUEFACTION = "liquefação"
ITEM_HANDLING = "carga e descarga em hub"
ITEM_TERMINALS = "terminais"
ITEM_UNLOADING = "descarga, recondicionamento e ramal no destino"
OUT_OF_DOMAIN = "fora do domínio da fonte"
LIMITS = (
    "Alternativa de triagem exploratória: não é rota aprovada, viabilidade nem "
    "validação de engenharia.",
    "Conexões vêm só das arestas do grafo; proximidade geométrica não prova conexão.",
    "Custo por km físico do grafo; km_eq do roteamento não entra no custo.",
)
_UNIT_TO_KT = {"kt": 1.0, "mt": 1000.0, "t": 0.001}


class NetoptError(ValueError):
    """The inputs of an optimisation are inconsistent."""


# --------------------------------------------------------------------------- #
# Parameters
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class PipeClass:
    """One capacity class: cost priced at the upper bound (ADR-0027)."""

    index: int
    capacity_kt: float  # kt CO2 per year
    fixed_cost_per_km: float  # currency per km per year
    lower_kt: float = 0.0  # lower end of the source's flow domain, kt per year


@dataclass(frozen=True)
class Leg:
    """Linear truck or rail leg (Stolaroff et al.): no scale effect."""

    mode: str
    cost_per_kt_km: float
    handling_per_kt: float = 0.0


@dataclass(frozen=True)
class NetoptParams:
    classes: tuple[PipeClass, ...]
    currency: str = "USD"
    base_year: int | None = None
    legs: Mapping[str, Leg] = field(default_factory=dict)
    supply_case: str = "central"
    supply_override_kt: Mapping[str, float] | None = None  # origin USUÁRIO
    target_kt: float | None = None  # None: every servable source
    shortfall_penalty_per_kt: float | None = None  # None: delivery is an equality
    reference_reduction: float = 0.0  # ADR-0024; 0 % is the default
    allocation: str = "flow_km"
    network_scope: str = "reference_routes"
    max_branch_km: float | None = None  # c: longest ramal offered; None: no limit
    time_limit_s: float = 60.0
    mip_rel_gap: float = 1e-7  # ADR-0028: 1 % moved b and c by more than 0.1 %
    multiple_optima_check: bool = True
    origins: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    not_included: tuple[str, ...] = ()
    # Declared scope of each mode (ADR-0038): {mode: {"included": [...],
    # "missing": [...]}}. A mode without an entry has no declared scope.
    scope: Mapping[str, Mapping[str, Sequence[str]]] = field(default_factory=dict)
    include_liquefaction: bool = True  # truck only (ADR-0038)
    cost_basis: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.classes:
            raise NetoptError("at least one pipeline capacity class is required")
        caps = [c.capacity_kt for c in self.classes]
        if caps != sorted(caps) or min(caps) <= 0:
            raise NetoptError("classes must have increasing positive capacities")
        if not 0.0 <= self.reference_reduction < 1.0:
            raise NetoptError("reference_reduction must be in [0, 1)")
        if self.allocation not in ALLOCATIONS:
            raise NetoptError(f"allocation must be one of {ALLOCATIONS}")
        if self.network_scope not in SCOPES:
            raise NetoptError(f"network_scope must be one of {SCOPES}")
        if self.max_branch_km is not None and not self.max_branch_km >= 0:
            raise NetoptError("max_branch_km must not be negative")
        if self.target_kt is not None and self.target_kt < 0:
            raise NetoptError("target_kt must not be negative")
        if self.shortfall_penalty_per_kt is not None and (
            self.shortfall_penalty_per_kt < 0
        ):
            raise NetoptError("shortfall penalty must not be negative")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def params_hash(self) -> str:
        """Same parameters, same hash: key order and layout do not matter."""
        return sha256_value(self.to_dict())

    def model_origins(self) -> dict[str, str]:
        """Origins of the parameters defined here (ADR-0023)."""
        found = {
            "REFERENCE-REDUCTION": "HIPÓTESE"
            if self.reference_reduction == 0.0
            else "USUÁRIO"
        }
        if self.target_kt is not None:
            found["TARGET"] = "USUÁRIO"
        if self.shortfall_penalty_per_kt is not None:
            found["SHORTFALL-PENALTY"] = (
                "HIPÓTESE"
                if self.shortfall_penalty_per_kt == DEFAULT_SHORTFALL_PENALTY_PER_KT
                else "USUÁRIO"
            )
        if self.supply_override_kt:
            found["SUPPLY-OVERRIDE"] = "USUÁRIO"
        return found


def params_from_costs(
    *,
    k: int | None = None,
    variant: str = "central",
    target_year: int | None = None,
    target_currency: str = "USD",
    cost_overrides: Mapping[str, float] | None = None,
    include_liquefaction: bool = True,
    **model_options: Any,
) -> NetoptParams:
    """Build parameters from ``geoinfra.costs`` on one harmonised basis.

    Pipeline classes and truck/rail rates have different source years; both are
    taken to ``target_year`` (default: the last complete year of the indices)
    and ``target_currency`` with the CPI-U/PTAX series of ADR-0023.
    """
    from geoinfra.costs import classes as cc
    from geoinfra.costs import pipeline as pl
    from geoinfra.costs.harmonize import Indices, harmonize
    from geoinfra.costs.params import apply_overrides, load_params

    params = apply_overrides(load_params(), cost_overrides)
    indices = Indices.load()
    year = indices.last_complete_year if target_year is None else target_year
    table = cc.pipeline_capacity_classes(
        k or cc.DEFAULT_K, variant=variant, params=params
    )

    def factor(base_year: int | None) -> float:
        return harmonize(1.0, "USD", base_year, indices, year, target_currency).value

    pipe_factor = factor(table.base_year)
    cf = params["PIPE-CF"].require()
    classes = tuple(
        PipeClass(
            c.index,
            c.capacity_t_per_year / 1000.0,
            c.fixed_cost_per_km_per_year * pipe_factor,
            c.flow_lower_t_per_day * pl.DAYS_PER_YEAR * cf / 1000.0,
        )
        for c in table.classes
    )
    stol_year = int(params["STOL-BASE-YEAR"].require())
    stol_factor = factor(stol_year)
    liq = params["LIQ-ZEP"]
    liq_factor = harmonize(
        1.0, str(liq.currency), liq.base_year, indices, year, target_currency
    ).value
    liq_per_kt = liq.require() * 1000.0 * liq_factor if include_liquefaction else 0.0
    legs = {
        "road": Leg(
            "road",
            params["TRUCK-RATE"].require() * 1000.0 * stol_factor,
            liq_per_kt,
        ),
        "rail": Leg(
            "rail",
            params["RAIL-RATE"].require() * 1000.0 * stol_factor,
            params["RAIL-HANDLING"].require() * 1000.0 * stol_factor,
        ),
    }
    s = variant.upper()
    pipe_ids = [f"PIPE-{n}-{s}" for n in "KAB"] + [
        "PIPE-CF",
        "PIPE-OM",
        "PIPE-CRF",
        "PIPE-FL",
        pl._FT_ID[variant],
    ]
    origins = {
        "pipeline": {i: params[i].origin for i in pipe_ids},
        "road": {
            i: params[i].origin
            for i in (
                "TRUCK-RATE",
                "STOL-BASE-YEAR",
                *(("LIQ-ZEP",) if include_liquefaction else ()),
            )
        },
        "rail": {
            i: params[i].origin
            for i in ("RAIL-RATE", "RAIL-HANDLING", "STOL-BASE-YEAR")
        },
    }
    scope = mode_scope(include_liquefaction)
    not_included = tuple(
        f"{MODE_NAMES[m]}: {', '.join(v['missing'])}" for m, v in scope.items()
    )
    basis = {
        "target": {"currency": target_currency, "year": year},
        "pipeline": {
            "original": {"currency": "USD", "base_year": table.base_year},
            "factor_to_target": pipe_factor,
            "variant": variant,
            "k": table.k,
            "spacing": table.spacing,
            "reference_length_km": table.reference_length_km,
            "max_relative_discretization_error": table.max_relative_error,
            "note": "custo anualizado por km no limite superior da classe "
            "(superestimativa); comprimento de referência da fonte",
        },
        "road_rail": {
            "original": {"currency": "USD", "base_year": stol_year},
            "factor_to_target": stol_factor,
        },
        "liquefaction": {
            "included_for_road": include_liquefaction,
            "original": {
                "value": liq.require(),
                "unit": liq.unit,
                "currency": liq.currency,
                "base_year": liq.base_year,
            },
            "factor_to_target": liq_factor,
            "value_per_t": liq.require() * liq_factor,
            "label": CONTEXT_TRANSFER,
        },
        "indices": {"last_complete_year": indices.last_complete_year},
    }
    return NetoptParams(
        classes=classes,
        currency=target_currency,
        base_year=year,
        legs=legs,
        origins=origins,
        not_included=not_included,
        scope=scope,
        include_liquefaction=include_liquefaction,
        cost_basis=basis,
        **model_options,
    )


def mode_scope(include_liquefaction: bool) -> dict[str, dict[str, list[str]]]:
    """What each mode's cost includes and what its chain needs but the cost lacks."""
    liq_in = [ITEM_LIQUEFACTION] if include_liquefaction else []
    liq_out = [] if include_liquefaction else [ITEM_LIQUEFACTION]
    return {
        "pipeline": {
            "included": ["duto (capital e O&M)"],
            "missing": [ITEM_COMPRESSION, ITEM_CONDITIONING],
        },
        "road": {
            "included": ["frete (retorno vazio embutido)", *liq_in],
            "missing": [*liq_out, ITEM_CONDITIONING, ITEM_HANDLING, ITEM_TERMINALS],
        },
        "rail": {
            "included": ["frete", "carregamento na origem"],
            "missing": [
                ITEM_LIQUEFACTION,
                ITEM_CONDITIONING,
                ITEM_UNLOADING,
                ITEM_HANDLING,
                ITEM_TERMINALS,
            ],
        },
    }


def scope_comparison(
    scope: Mapping[str, Mapping[str, Sequence[str]]], modes: Iterable[str]
) -> dict[str, Any]:
    """Declared scopes of the compared modes and the items that make them unequal.

    ``not_equivalent`` lists what is missing in one compared mode and not in all of
    them. ``declared`` is False when any compared mode has no scope entry.
    """
    compared = sorted(set(modes))
    missing = {m: set(scope[m]["missing"]) for m in compared if m in scope}
    different: set[str] = set()
    if len(missing) > 1:
        different = set().union(*missing.values()) - set.intersection(*missing.values())
    return {
        "modes": {
            m: {k: list(v) for k, v in scope[m].items()} for m in compared if m in scope
        },
        "compared": compared,
        "declared": all(m in scope for m in compared),
        "not_equivalent": [
            f"{item} (falta em: "
            + ", ".join(MODE_NAMES[m] for m in compared if item in missing[m])
            + ")"
            for item in sorted(different)
        ],
    }


def load_pilot(path: Path) -> dict[str, Any]:
    """The pilot contract as a dict (``data/pilots/<id>/pilot.yaml``)."""
    import yaml  # only the native path reads YAML; the browser reads compiled JSON

    document = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or "pilot_id" not in document:
        raise NetoptError(f"{path}: not a pilot contract")
    return document


def edge_geometry_from_geojson(collection: Mapping[str, Any]) -> dict[int, list]:
    """Edge id -> coordinates, from the GeoJSON written with the graph."""
    return {
        int(f["properties"]["id"]): f["geometry"]["coordinates"]
        for f in collection.get("features", ())
        if f.get("geometry", {}).get("type") == "LineString"
    }


# --------------------------------------------------------------------------- #
# MILP plumbing
# --------------------------------------------------------------------------- #
@dataclass
class _Outcome:
    status: str  # optimal | feasible_not_proven | infeasible | no_solution_in_time
    x: np.ndarray | None
    objective: float | None
    gap: float | None
    seconds: float
    message: str


class _Mip:
    """Sparse MILP builder; variables and rows are plain Python lists."""

    def __init__(self) -> None:
        self.cost: list[float] = []
        self.lb: list[float] = []
        self.ub: list[float] = []
        self.integer: list[int] = []
        self._r: list[int] = []
        self._c: list[int] = []
        self._v: list[float] = []
        self.rlo: list[float] = []
        self.rhi: list[float] = []

    def var(
        self, cost: float, lb: float = 0.0, ub: float = math.inf, integer: bool = False
    ) -> int:
        self.cost.append(cost)
        self.lb.append(lb)
        self.ub.append(ub)
        self.integer.append(1 if integer else 0)
        return len(self.cost) - 1

    def row(self, terms: Iterable[tuple[int, float]], lo: float, hi: float) -> None:
        index = len(self.rlo)
        for column, value in terms:
            if value != 0.0:
                self._r.append(index)
                self._c.append(column)
                self._v.append(value)
        self.rlo.append(lo)
        self.rhi.append(hi)

    def copy(self) -> _Mip:
        other = _Mip()
        for name in ("cost", "lb", "ub", "integer", "_r", "_c", "_v", "rlo", "rhi"):
            setattr(other, name, list(getattr(self, name)))
        return other

    @property
    def binaries(self) -> int:
        return sum(self.integer)

    def matrix(self) -> sp.csr_matrix:
        return sp.csr_matrix(
            (self._v, (self._r, self._c)), shape=(len(self.rlo), len(self.cost))
        )

    def solve(self, time_limit: float, gap: float) -> _Outcome:
        started = time.perf_counter()
        if not self.cost:
            return _Outcome("optimal", np.zeros(0), 0.0, 0.0, 0.0, "empty model")
        a = self.matrix()
        c = np.array(self.cost)
        if milp is None:  # pragma: no cover
            return _solve_highspy(self, a, time_limit, gap)
        result = milp(
            c,
            constraints=LinearConstraint(a, np.array(self.rlo), np.array(self.rhi))
            if len(self.rlo)
            else (),
            integrality=np.array(self.integer),
            bounds=Bounds(np.array(self.lb), np.array(self.ub)),
            options={"time_limit": time_limit, "mip_rel_gap": gap},
        )
        seconds = time.perf_counter() - started
        have = result.x is not None
        if result.status == 0:
            status = "optimal"
        elif result.status == 1:
            status = "feasible_not_proven" if have else "no_solution_in_time"
        elif result.status == 2:
            status = "infeasible"
        else:
            status = "no_solution_in_time" if not have else "feasible_not_proven"
        return _Outcome(
            status,
            result.x if have else None,
            float(result.fun) if have else None,
            getattr(result, "mip_gap", None),
            seconds,
            str(result.message),
        )


def _solve_highspy(
    mip: _Mip, a: sp.csr_matrix, time_limit: float, gap: float
) -> _Outcome:  # pragma: no cover - only when scipy has no milp
    """Fallback through highspy; same model, same statuses."""
    import highspy

    started = time.perf_counter()
    csc = a.tocsc()
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = len(mip.cost), len(mip.rlo)
    lp.col_cost_ = np.array(mip.cost)
    lp.col_lower_, lp.col_upper_ = np.array(mip.lb), np.array(mip.ub)
    lp.row_lower_, lp.row_upper_ = np.array(mip.rlo), np.array(mip.rhi)
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_ = csc.indptr, csc.indices
    lp.a_matrix_.value_ = csc.data
    lp.integrality_ = [
        highspy.HighsVarType.kInteger if i else highspy.HighsVarType.kContinuous
        for i in mip.integer
    ]
    highs = highspy.Highs()
    highs.setOptionValue("output_flag", False)
    highs.setOptionValue("time_limit", float(time_limit))
    highs.setOptionValue("mip_rel_gap", float(gap))
    highs.passModel(lp)
    highs.run()
    state = highs.getModelStatus()
    seconds = time.perf_counter() - started
    solution = np.array(highs.getSolution().col_value)
    if state == highspy.HighsModelStatus.kOptimal:
        return _Outcome(
            "optimal",
            solution,
            highs.getInfo().objective_function_value,
            0.0,
            seconds,
            "",
        )
    if state == highspy.HighsModelStatus.kInfeasible:
        return _Outcome("infeasible", None, None, None, seconds, "infeasible")
    if len(solution) == len(mip.cost) and np.isfinite(
        highs.getInfo().objective_function_value
    ):
        info = highs.getInfo()
        return _Outcome(
            "feasible_not_proven",
            solution,
            info.objective_function_value,
            info.mip_gap,
            seconds,
            str(state),
        )
    return _Outcome("no_solution_in_time", None, None, None, seconds, str(state))


# --------------------------------------------------------------------------- #
# Prepared model
# --------------------------------------------------------------------------- #
@dataclass
class _Entry:
    """One road/rail matrix entry usable as a leg."""

    source: str
    target: str  # destination or hub node id
    mode: str
    km: float


@dataclass
class _Model:
    node_ids: list[str]
    node_kind: dict[str, str]
    edges: list[dict[str, Any]]
    sources: dict[str, float]  # servable sources, kt per year
    sinks: dict[str, float | None]  # capacity kt per year, None: unregistered
    hubs: set[str]
    entries: list[_Entry]
    notes: list[str]
    excluded: dict[str, str]  # source -> reason
    modes: dict[str, bool]
    reference_edges: set[int]  # edge positions
    reference_route_edges: set[int]  # edges of the R0 routes (empty: graph has none)
    # Reference network of the graph (ADR-0034): ramais, trunk and link. Empty when the
    # graph has none; then c keeps the older meaning (R0 plus the reference edges).
    network_edges: set[int] = field(default_factory=set)
    branch_arcs: dict[int, tuple[str, str]] = field(default_factory=dict)
    branch_km: dict[str, float] = field(default_factory=dict)


def _unit_factor(unit: str) -> float:
    token = re.match(r"\s*([A-Za-z]+)", unit or "")
    key = token.group(1).lower() if token else ""
    if key not in _UNIT_TO_KT:
        raise NetoptError(f"supply unit {unit!r} is not kt, Mt or t")
    return _UNIT_TO_KT[key]


def _pilot_nodes(entry: Any) -> set[str]:
    return {str(n) for n in (entry or {}).get("nodes", []) or []}


def _hub_ids(pilot: Mapping[str, Any]) -> set[str]:
    hubs = set()
    for item in pilot.get("candidate_hubs") or []:
        hubs.add(str(item["node_id"] if isinstance(item, Mapping) else item))
    return hubs


def _prepare(
    graph: Mapping[str, Any],
    road: Mapping[str, Any] | None,
    rail: Mapping[str, Any] | None,
    params: NetoptParams,
    pilot: Mapping[str, Any],
) -> _Model:
    if graph.get("schema") != "corridor-graph/1":
        raise NetoptError("graph schema must be corridor-graph/1")
    notes: list[str] = []
    nodes = {n["id"]: n for n in graph["nodes"]}
    if len(nodes) != len(graph["nodes"]):
        raise NetoptError("node ids must be unique")
    edges = list(graph["edges"])
    if len({e["id"] for e in edges}) != len(edges):
        raise NetoptError("edge ids must be unique")
    for e in edges:
        if e["u"] not in nodes or e["v"] not in nodes or e["u"] == e["v"]:
            raise NetoptError(f"edge {e['id']}: unknown endpoints")
        if not e["km"] or e["km"] <= 0 or not math.isfinite(e["km"]):
            raise NetoptError(f"edge {e['id']}: km must be positive")

    modes_block = pilot.get("modes") or {}
    modes = {
        m: bool((modes_block.get(m) or {}).get("enabled"))
        for m in ("pipeline", "road", "rail")
    }
    factor = _unit_factor((pilot.get("sources") or {}).get("unit", ""))
    declared = {
        str(d["node_id"]): d.get("capacity") for d in pilot.get("destinations") or []
    }
    allowed_sinks = _pilot_nodes(modes_block.get("pipeline")) or set(declared)
    graph_sinks = [i for i, n in nodes.items() if n["kind"] == "destination"]
    sinks: dict[str, float | None] = {}
    for sink in graph_sinks:
        if allowed_sinks and sink not in allowed_sinks:
            continue
        capacity = declared.get(sink)
        if isinstance(capacity, bool) or not isinstance(capacity, (int, float)):
            sinks[sink] = None  # "ausente": no capacity constraint is applied
        else:
            sinks[sink] = float(capacity) * factor
    for missing in sorted(allowed_sinks - set(graph_sinks)):
        notes.append(f"destino {missing} do piloto sem corredor no grafo")

    sources: dict[str, float] = {}
    excluded: dict[str, str] = {}
    override = dict(params.supply_override_kt or {})
    for node_id, node in nodes.items():
        if node["kind"] != "source":
            continue
        value = override.get(node_id)
        if value is None:
            value = (node.get("supply") or {}).get(params.supply_case)
            value = None if value is None else float(value) * factor
        if value is None or not math.isfinite(value):
            excluded[node_id] = "sem oferta registrada (não estimada)"
        elif value <= 0:
            excluded[node_id] = "oferta nula"
        else:
            sources[node_id] = float(value)

    hubs = _hub_ids(pilot)
    entries: list[_Entry] = []
    for mode, matrix in (("road", road), ("rail", rail)):
        if not modes[mode]:
            continue
        if not matrix or not matrix.get("enabled", True) or not matrix.get("entries"):
            notes.append(f"modal {mode} habilitado no piloto, sem matriz: não gerado")
            modes[mode] = False
            continue
        allowed = _pilot_nodes(modes_block.get(mode))
        for item in matrix["entries"]:
            target = str(item["destination"])
            km = item.get("total_km", item.get("km"))
            if item["source"] not in sources or km is None or km <= 0:
                continue
            if target not in sinks and target not in hubs:
                notes.append(
                    f"{mode}: {target} não é destino nem hub declarado; ignorado"
                )
                continue
            if allowed and target not in allowed and target not in hubs:
                continue
            if target in hubs and target not in nodes:
                notes.append(f"{mode}: hub {target} fora do grafo; ignorado")
                continue
            entries.append(_Entry(item["source"], target, mode, float(km)))
    if not (modes["road"] or modes["rail"]):
        entries = []
    index = {e["id"]: i for i, e in enumerate(edges)}
    reference = {index[e["id"]] for e in edges if e.get("reference")}
    r0: set[int] = set()
    for route in graph.get("routes") or []:
        # signed ids: +id forward, -(id+1) reversed (corridor_graph.Graph.route_edges)
        used = {index[c if c >= 0 else -c - 1] for c in route.get("edges") or []}
        if route.get("alternative") == REFERENCE_ROUTE:
            r0 |= used
    network_edges: set[int] = set()
    branch_arcs: dict[int, tuple[str, str]] = {}
    branch_km: dict[str, float] = {}
    block = graph.get("reference_network") or {}
    for branch in block.get("branches") or []:
        branch_km[str(branch["source"])] = float(branch["km"])
        for code in branch.get("edges") or []:
            position = index[code if code >= 0 else -code - 1]
            e = edges[position]
            # a ramal is used only toward the trunk: the direction of its own path
            branch_arcs[position] = (e["u"], e["v"]) if code >= 0 else (e["v"], e["u"])
            network_edges.add(position)
    for link in block.get("links") or []:
        network_edges |= {
            index[c if c >= 0 else -c - 1] for c in link.get("edges") or []
        }
    if block:
        network_edges |= reference
    return _Model(
        node_ids=list(nodes),
        node_kind={i: n["kind"] for i, n in nodes.items()},
        edges=edges,
        sources=sources,
        sinks=sinks,
        hubs=hubs,
        entries=entries,
        notes=notes,
        excluded=excluded,
        modes=modes,
        reference_edges=reference,
        reference_route_edges=r0,
        network_edges=network_edges,
        branch_arcs=branch_arcs,
        branch_km=branch_km,
    )


def _with_branch_limit(model: _Model, params: NetoptParams) -> _Model:
    """The model of config c: sources whose ramal exceeds ``max_branch_km`` are out.

    A source without a ramal in the graph (none reached the trunk) is out too, but only
    when a limit is set; without one the solver simply finds no path for it.
    """
    limit = params.max_branch_km
    if limit is None or not model.branch_km:
        return model
    out: dict[str, str] = {}
    for source in model.sources:
        km = model.branch_km.get(source)
        if km is None:
            out[source] = "sem ramal até a faixa de referência no grafo"
        elif km > limit:
            out[source] = (
                f"ramal de {km:.1f} km excede o limite de {limit:g} km até a faixa"
            )
    if not out:
        return model
    return replace(
        model,
        sources={s: v for s, v in model.sources.items() if s not in out},
        excluded={**model.excluded, **out},
    )


def _candidate_edges(
    model: _Model, params: NetoptParams, trunk: bool
) -> set[int] | None:
    """Edge positions the MILP may use, or ``None`` for every edge of the graph.

    ``reference_routes`` keeps the R0 edges (plus, for the trunk configuration, the
    edges
    along the reference). A graph without R0 routes cannot be restricted and keeps every
    edge.
    """
    if params.network_scope == "all_routes":
        return None
    if trunk and model.network_edges:
        return model.network_edges
    if not model.reference_route_edges:
        return None
    if trunk:
        return model.reference_route_edges | model.reference_edges
    return model.reference_route_edges


def _arcs(model: _Model, trunk: bool) -> list[tuple[int, str, str]]:
    """Directed arcs (edge position, tail, head) a configuration may use.

    With ``trunk`` a non-reference edge cannot be used away from a node that
    touches the reference infrastructure: a branch never leaves the trunk.
    """
    touched: set[str] = set()
    if trunk:
        for i in model.reference_edges:
            touched |= {model.edges[i]["u"], model.edges[i]["v"]}
    arcs = []
    for i, e in enumerate(model.edges):
        for tail, head in ((e["u"], e["v"]), (e["v"], e["u"])):
            if trunk and i not in model.reference_edges and tail in touched:
                continue
            arcs.append((i, tail, head))
    return arcs


def _reaching(model: _Model, arcs: Sequence[tuple[int, str, str]]) -> set[str]:
    """Nodes with a directed path to a destination over ``arcs``."""
    back: dict[str, list[str]] = defaultdict(list)
    for _, tail, head in arcs:
        back[head].append(tail)
    seen = set(model.sinks)
    queue = deque(seen)
    while queue:
        node = queue.popleft()
        for prev in back[node]:
            if prev not in seen:
                seen.add(prev)
                queue.append(prev)
    return seen


def _class_for(params: NetoptParams, flow_kt: float) -> int | None:
    for i, c in enumerate(params.classes):
        if flow_kt <= c.capacity_kt * (1 + 1e-9):
            return i
    return None


# --------------------------------------------------------------------------- #
# Solutions
# --------------------------------------------------------------------------- #
@dataclass
class _Solution:
    config: str
    outcome: _Outcome
    served: dict[str, dict[str, Any]] = field(default_factory=dict)
    edge_flow: dict[int, float] = field(default_factory=dict)  # signed, kt, u -> v
    edge_class: dict[int, int] = field(default_factory=dict)
    own_paths: dict[str, dict[str, Any]] = field(default_factory=dict)
    penalty_constant: float = 0.0
    target_kt: float | None = None
    multiple_optima: dict[str, Any] = field(default_factory=dict)
    reason: str = ""
    servable: dict[str, float] = field(default_factory=dict)
    skipped: dict[str, str] = field(default_factory=dict)
    n_binaries: int = 0
    n_rows: int = 0
    candidate_edges: int | None = None  # network configurations only
    scope: str | None = None


def _servable_total(
    model: _Model, reach: set[str], with_legs: bool
) -> dict[str, float]:
    ok = {s: v for s, v in model.sources.items() if s in reach}
    if with_legs:
        for entry in model.entries:
            ok.setdefault(entry.source, model.sources[entry.source])
    return ok


def _target_rule(
    params: NetoptParams, servable: Mapping[str, float]
) -> tuple[float | None, bool]:
    """(target in kt, every servable source is forced) for the delivery rule."""
    total = sum(servable.values())
    if params.shortfall_penalty_per_kt is not None:
        return None, False  # penalty: no equality row
    if params.target_kt is None:
        return total, True
    return params.target_kt, abs(params.target_kt - total) <= TOL * max(1.0, total)


def _no_good_cut(
    mip: _Mip, x: np.ndarray, bound_row: tuple[list[tuple[int, float]], float]
) -> None:
    """Forbid the exact assignment of every binary and bound the objective."""
    terms: list[tuple[int, float]] = []
    ones = 0
    for column, flag in enumerate(mip.integer):
        if not flag:
            continue
        if x[column] > 0.5:
            terms.append((column, 1.0))
            ones += 1
        else:
            terms.append((column, -1.0))
    mip.row(terms, -math.inf, ones - 1)
    mip.row(bound_row[0], -math.inf, bound_row[1])


def _check_multiple(
    mip: _Mip, outcome: _Outcome, params: NetoptParams
) -> dict[str, Any]:
    """Second solve: is there a different assignment at the same cost?"""
    if not params.multiple_optima_check:
        return {"checked": False, "reason": "verificação desligada"}
    if outcome.status != "optimal" or outcome.x is None or outcome.objective is None:
        return {"checked": False, "reason": "ótimo não provado"}
    objective_terms = [(i, c) for i, c in enumerate(mip.cost) if c != 0.0]
    slack = 1e-7 * max(1.0, abs(outcome.objective))
    again = mip.copy()
    _no_good_cut(again, outcome.x, (objective_terms, outcome.objective + slack))
    second = again.solve(params.time_limit_s, 0.0)
    if second.status == "infeasible":
        return {"checked": True, "multiple": False}
    if second.status in ("optimal", "feasible_not_proven") and second.x is not None:
        return {
            "checked": True,
            "multiple": True,
            "alternative_objective": second.objective,
            "note": "outro conjunto de decisões com o mesmo custo; a escolha "
            "reportada depende da ordem do solver",
        }
    return {"checked": False, "reason": "segunda resolução sem conclusão"}


def _nothing_to_serve(config: str, model: _Model) -> _Solution:
    """No source can be served: infeasible, with the reason, never an empty optimum."""
    reason = (
        "nenhuma fonte com oferta registrada"
        if not model.sources
        else "nenhuma fonte com conexão a um destino por este modal no grafo "
        "(conexão não inferida por proximidade)"
    )
    return _Solution(
        config, _Outcome("infeasible", None, None, None, 0.0, reason), reason=reason
    )


def _network_solution(
    config: str,
    model: _Model,
    params: NetoptParams,
    *,
    trunk: bool,
    with_legs: bool,
) -> _Solution:
    scope = _candidate_edges(model, params, trunk)
    # The branch rule needs the routes that join the trunk; on the reference routes
    # alone it
    # would exclude most sources, so it applies only when every edge is a candidate.
    arcs = [
        a
        for a in _arcs(model, trunk and scope is None)
        if (scope is None or a[0] in scope)
        # a ramal carries flow toward the trunk only, never away from it
        and (
            scope is None
            or not trunk
            or a[0] not in model.branch_arcs
            or model.branch_arcs[a[0]] == (a[1], a[2])
        )
    ]
    reach = _reaching(model, arcs)
    servable = _servable_total(model, reach, with_legs)
    entries = [e for e in model.entries if with_legs and e.source in servable]
    for entry in list(entries):
        # a leg into a hub is useful only if the hub reaches a destination
        if entry.target not in model.sinks and entry.target not in reach:
            entries.remove(entry)
    servable = {
        s: v
        for s, v in servable.items()
        if s in reach or any(e.source == s for e in entries)
    }
    if not servable:
        return _nothing_to_serve(config, model)
    target, forced = _target_rule(params, servable)
    penalty = params.shortfall_penalty_per_kt
    classes = params.classes
    total = sum(servable.values())
    used_classes = []
    for c in classes:
        used_classes.append(c)
        if c.capacity_kt >= total:
            break
    reduction = params.reference_reduction if trunk else 0.0

    candidates = range(len(model.edges)) if scope is None else sorted(scope)
    # Chains of candidate edges through nodes that only pass flow become one unit: same
    # flow and one class along the chain, so the model is smaller with the same optimum.
    special = (
        set(servable)
        | set(model.sinks)
        | {e.target for e in entries}
        | {e.source for e in entries}
    )
    units = _chains(model, candidates, arcs, special, reduction)
    bounds = None if entries else _orient_forest(units, model.sinks, servable)
    if bounds is not None:
        keep = [n for n, unit in enumerate(units) if unit.arcs]
        units = [units[n] for n in keep]
        bounds = [bounds[n] for n in keep]
    arcs = [(n, tail, head) for n, unit in enumerate(units) for tail, head in unit.arcs]

    mip = _Mip()
    flow: dict[tuple[int, str, str], int] = {}
    for arc in arcs:
        flow[arc] = mip.var(0.0)
    y: dict[tuple[int, int], int] = {}
    for n, unit in enumerate(units):
        for k, c in enumerate(used_classes):
            y[n, k] = mip.var(unit.cost_km * c.fixed_cost_per_km, 0.0, 1.0, True)
        mip.row([(y[n, k], 1.0) for k in range(len(used_classes))], -math.inf, 1.0)
    by_edge: dict[int, list[int]] = defaultdict(list)
    for (i, _, _), column in flow.items():
        by_edge[i].append(column)
    for i, columns in by_edge.items():
        terms = [(c, 1.0) for c in columns]
        terms += [
            # tight: never above the supply that can reach the edge
            (y[i, k], -min(c.capacity_kt, total if bounds is None else bounds[i]))
            for k, c in enumerate(used_classes)
        ]
        mip.row(terms, -math.inf, 0.0)

    xp: dict[str, int] = {}
    z: dict[tuple[str, str, str], int] = {}
    inject: dict[str, list[tuple[int, float]]] = defaultdict(list)
    served_terms: dict[str, list[int]] = defaultdict(list)
    for s, supply in servable.items():
        pen = -penalty * supply if penalty is not None else 0.0
        if s in reach:
            xp[s] = mip.var(pen, 0.0, 1.0, True)
            inject[s].append((xp[s], supply))
            served_terms[s].append(xp[s])
    for entry in entries:
        supply = servable[entry.source]
        leg = params.legs[entry.mode]
        cost = (leg.cost_per_kt_km * entry.km + leg.handling_per_kt) * supply
        pen = -penalty * supply if penalty is not None else 0.0
        column = mip.var(cost + pen, 0.0, 1.0, True)
        z[entry.source, entry.target, entry.mode] = column
        inject[entry.target].append((column, supply))
        served_terms[entry.source].append(column)
    for columns in served_terms.values():
        mip.row([(c, 1.0) for c in columns], 1.0 if forced else -math.inf, 1.0)
    if target is not None and not forced:
        mip.row(
            [(c, servable[s]) for s, cols in served_terms.items() for c in cols],
            target,
            target,
        )
    absorb: dict[str, int] = {}
    for sink, capacity in model.sinks.items():
        absorb[sink] = mip.var(0.0, 0.0, math.inf if capacity is None else capacity)
    # One pass over the arcs (same term order as scanning them for every node, which was
    # O(nodes x arcs) and dominated the run time).
    balance_terms: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for arc, column in flow.items():
        balance_terms[arc[1]].append((column, 1.0))
        balance_terms[arc[2]].append((column, -1.0))
    for node in model.node_ids:
        terms = list(balance_terms.get(node, ()))
        terms += [(c, -v) for c, v in inject.get(node, [])]
        if node in absorb:
            terms.append((absorb[node], 1.0))
        if terms:
            mip.row(terms, 0.0, 0.0)
    # a direct leg into a destination consumes its capacity through ``absorb``
    constant = penalty * sum(servable.values()) if penalty is not None else 0.0
    outcome = mip.solve(params.time_limit_s, params.mip_rel_gap)
    solution = _Solution(
        config,
        outcome,
        penalty_constant=constant,
        target_kt=target,
        servable=dict(servable),
        n_binaries=mip.binaries,
        n_rows=len(mip.rlo),
        candidate_edges=len(candidates),
        scope=params.network_scope if scope is not None else "all_routes",
    )
    if outcome.x is None:
        solution.reason = _no_solution_reason(outcome, model, params, servable, target)
        if scope is not None and outcome.status == "infeasible":
            solution.reason += (
                "; a rede está restrita às rotas de referência, que podem concentrar "
                "a oferta em poucos trechos de chegada: use network_scope=all_routes "
                "(lenta) ou uma penalidade de déficit"
            )
        return solution
    x = outcome.x
    for s, column in xp.items():
        if x[column] > 0.5:
            solution.served[s] = {"mode": "pipeline", "sink": None, "km": None}
    for (s, target_node, mode), column in z.items():
        if x[column] > 0.5:
            km = next(
                e.km
                for e in entries
                if (e.source, e.target, e.mode) == (s, target_node, mode)
            )
            solution.served[s] = {"mode": mode, "to": target_node, "km": km}
    by_unit: dict[int, float] = defaultdict(float)
    for (n, tail, _), column in flow.items():
        by_unit[n] += (1.0 if tail == units[n].start else -1.0) * x[column]
    for n, net in by_unit.items():
        if abs(net) > TOL:
            chosen = int(max(range(len(used_classes)), key=lambda k: x[y[n, k]]))
            for i, sign in units[n].members:  # every edge of the chain carries the flow
                solution.edge_flow[i] = sign * net
                solution.edge_class[i] = chosen
    solution.multiple_optima = _check_multiple(mip, outcome, params)
    return solution


def _orient_forest(
    units: list[_Unit], sinks: Mapping[str, Any], servable: Mapping[str, float]
) -> list[float] | None:
    """Orient the units toward the destination when the candidate network is a forest.

    In a tree with one destination every flow runs toward it, so the other direction can
    never carry flow in a feasible solution: it is removed (exact, not a heuristic), and
    each unit gets the supply upstream of it, a tight bound for its capacity rows.
    Returns None, changing nothing, when the network has a cycle or a tree with two
    destinations (then the flow direction is a real decision).
    """
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for unit in units:
        a, b = find(unit.start), find(unit.end)
        if a == b:
            return None  # a cycle (or a parallel unit): not a forest
        parent[a] = b
    around: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for n, unit in enumerate(units):
        around[unit.start].append((n, unit.end))
        around[unit.end].append((n, unit.start))
    sinks_in: dict[str, list[str]] = defaultdict(list)
    for node in around:
        if node in sinks:
            sinks_in[find(node)].append(node)
    if any(len(v) > 1 for v in sinks_in.values()):
        return None
    bounds = [0.0] * len(units)
    for roots in sinks_in.values():
        root = roots[0]
        order = [root]
        up: dict[str, tuple[int, str] | None] = {root: None}  # node -> (unit, parent)
        for node in order:
            for n, other in around[node]:
                if other not in up:
                    up[other] = (n, node)
                    order.append(other)
        supply = {node: float(servable.get(node, 0.0)) for node in order}
        for node in reversed(order[1:]):
            n, above = up[node]  # type: ignore[misc]
            bounds[n] = supply[node]
            supply[above] += supply[node]
            unit = units[n]
            unit.arcs = [(node, above)] if (node, above) in unit.arcs else []
    for unit in units:  # trees without a destination cannot deliver anything
        if unit.arcs and find(unit.start) not in sinks_in:
            unit.arcs = []
    return bounds


@dataclass
class _Unit:
    """Candidate edges merged into one decision (a chain through pass-through nodes)."""

    members: list[tuple[int, float]]  # (edge position, +1 if u -> v follows the chain)
    start: str
    end: str
    cost_km: float  # km weighted by the reference reduction
    arcs: list[tuple[str, str]]


def _chains(
    model: _Model,
    candidates: Iterable[int],
    arcs: Sequence[tuple[int, str, str]],
    special: set[str],
    reduction: float,
) -> list[_Unit]:
    """Group candidate edges through nodes with exactly two candidate edges.

    A node is kept when it injects or absorbs flow, has other than two candidate edges,
    or joins edges of different reference status (their costs differ). A chain keeps an
    arc only when every edge of it allows that direction, which is the same set of paths
    the separate edges allowed.
    """
    allowed = set(arcs)
    candidate_list = sorted(candidates)
    incident: dict[str, list[int]] = defaultdict(list)
    for i in candidate_list:
        incident[model.edges[i]["u"]].append(i)
        incident[model.edges[i]["v"]].append(i)

    def factor(i: int) -> float:
        return 1.0 - (reduction if i in model.reference_edges else 0.0)

    def passes(node: str) -> bool:
        around = incident[node]
        return (
            node not in special
            and len(around) == 2
            and around[0] != around[1]
            and (around[0] in model.reference_edges)
            == (around[1] in model.reference_edges)
        )

    def other(i: int, node: str) -> str:
        e = model.edges[i]
        return e["v"] if e["u"] == node else e["u"]

    seen: set[int] = set()
    units: list[_Unit] = []
    for first in candidate_list:
        if first in seen:
            continue
        # back to the start of the chain: a kept node, or the loop closing on itself
        start, current = model.edges[first]["u"], first
        walked = {first}
        while passes(start):
            around = incident[start]
            nxt = around[0] if around[1] == current else around[1]
            if nxt in walked:
                break
            walked.add(nxt)
            current, start = nxt, other(nxt, start)
        # and forward from there
        members: list[tuple[int, float]] = []
        node, edge = start, current
        while True:
            seen.add(edge)
            members.append((edge, 1.0 if model.edges[edge]["u"] == node else -1.0))
            node = other(edge, node)
            if not passes(node):
                break
            around = incident[node]
            nxt = around[0] if around[1] == edge else around[1]
            if nxt in seen:
                break
            edge = nxt
        if node == start:
            continue  # a closed loop of pass-through nodes carries nothing useful
        pairs = []
        for tail, head in ((start, node), (node, start)):
            walker, ok = tail, True
            for i, _ in members if tail == start else reversed(members):
                nxt_node = other(i, walker)
                if (i, walker, nxt_node) not in allowed:
                    ok = False
                    break
                walker = nxt_node
            if ok:
                pairs.append((tail, head))
        units.append(
            _Unit(
                members,
                start,
                node,
                sum(model.edges[i]["km"] * factor(i) for i, _ in members),
                pairs,
            )
        )
    return units


def _no_solution_reason(
    outcome: _Outcome,
    model: _Model,
    params: NetoptParams,
    servable: Mapping[str, float],
    target: float | None,
) -> str:
    if outcome.status == "no_solution_in_time":
        return (
            f"nenhuma solução viável encontrada em {params.time_limit_s:g} s: "
            "isso não prova inviabilidade; aumente o limite ou reduza o problema"
        )
    return _infeasible_reason(model, params, servable, target)


def _infeasible_reason(
    model: _Model,
    params: NetoptParams,
    servable: Mapping[str, float],
    target: float | None,
) -> str:
    total = sum(servable.values())
    if not servable:
        return "nenhuma fonte com conexão e oferta registrada"
    if target is not None and target > total + TOL:
        return f"meta {target:.3f} kt/ano acima da oferta atendível {total:.3f}"
    top = params.classes[-1].capacity_kt
    approach = sum(
        1 for e in model.edges if e["u"] in model.sinks or e["v"] in model.sinks
    )
    bound = top * approach
    if target is not None and target > bound + TOL:
        return (
            f"meta {target:.3f} kt/ano acima de {bound:.3f} kt/ano: "
            f"{approach} aresta(s) de chegada na maior classe ({top:.3f} kt/ano)"
        )
    return (
        "sem solução viável: meta de igualdade, capacidade das classes ou "
        "capacidade de destino"
    )


def _choice_solution(
    config: str,
    model: _Model,
    params: NetoptParams,
    options: list[dict[str, Any]],
) -> _Solution:
    """Per-source choice among precomputed options (configs ``a`` and ``e``)."""
    servable = {o["source"]: model.sources[o["source"]] for o in options}
    if not servable:
        return _nothing_to_serve(config, model)
    target, forced = _target_rule(params, servable)
    penalty = params.shortfall_penalty_per_kt
    mip = _Mip()
    columns: list[int] = []
    by_source: dict[str, list[int]] = defaultdict(list)
    for option in options:
        supply = model.sources[option["source"]]
        pen = -penalty * supply if penalty is not None else 0.0
        column = mip.var(option["cost"] + pen, 0.0, 1.0, True)
        columns.append(column)
        by_source[option["source"]].append(column)
    for cols in by_source.values():
        mip.row([(c, 1.0) for c in cols], 1.0 if forced else -math.inf, 1.0)
    if target is not None and not forced:
        mip.row(
            [(c, servable[s]) for s, cols in by_source.items() for c in cols],
            target,
            target,
        )
    for sink, capacity in model.sinks.items():
        if capacity is None:
            continue
        mip.row(
            [
                (column, model.sources[o["source"]])
                for o, column in zip(options, columns, strict=True)
                if o["sink"] == sink
            ],
            -math.inf,
            capacity,
        )
    outcome = mip.solve(params.time_limit_s, params.mip_rel_gap)
    solution = _Solution(
        config,
        outcome,
        penalty_constant=penalty * sum(servable.values())
        if penalty is not None
        else 0.0,
        target_kt=target,
        servable=dict(servable),
        n_binaries=mip.binaries,
        n_rows=len(mip.rlo),
    )
    if outcome.x is None:
        solution.reason = _no_solution_reason(outcome, model, params, servable, target)
        return solution
    for option, column in zip(options, columns, strict=True):
        if outcome.x[column] > 0.5:
            solution.served[option["source"]] = option["decision"]
            if "path" in option:
                solution.own_paths[option["source"]] = option["path"]
    solution.multiple_optima = _check_multiple(mip, outcome, params)
    return solution


def _shortest_paths(model: _Model, sink: str) -> tuple[dict[str, float], dict]:
    """Dijkstra by physical km from ``sink`` over the undirected edges."""
    adjacent: dict[str, list[tuple[str, int, float]]] = defaultdict(list)
    for i, e in enumerate(model.edges):
        adjacent[e["u"]].append((e["v"], i, e["km"]))
        adjacent[e["v"]].append((e["u"], i, e["km"]))
    dist = {sink: 0.0}
    prev: dict[str, tuple[str, int]] = {}
    heap = [(0.0, sink)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist.get(node, math.inf):
            continue
        for other, i, km in adjacent[node]:
            nd = d + km
            if nd < dist.get(other, math.inf) - 1e-12:
                dist[other] = nd
                prev[other] = (node, i)
                heapq.heappush(heap, (nd, other))
    return dist, prev


def _independent_solution(model: _Model, params: NetoptParams) -> _Solution:
    options: list[dict[str, Any]] = []
    skipped: dict[str, str] = {}
    for sink in model.sinks:
        dist, prev = _shortest_paths(model, sink)
        for s, supply in model.sources.items():
            if s not in dist:
                continue
            k = _class_for(params, supply)
            if k is None:
                skipped[s] = (
                    f"oferta {supply:.3f} kt/ano acima da maior classe "
                    f"({params.classes[-1].capacity_kt:.3f} kt/ano)"
                )
                continue
            path: list[int] = []
            node = s
            while node != sink:
                node, i = prev[node]
                path.append(i)
            path_nodes = [s]
            for i in path:
                e = model.edges[i]
                path_nodes.append(e["v"] if e["u"] == path_nodes[-1] else e["u"])
            km = sum(model.edges[i]["km"] for i in path)
            options.append(
                {
                    "source": s,
                    "sink": sink,
                    "cost": km * params.classes[k].fixed_cost_per_km,
                    "decision": {"mode": "pipeline", "sink": sink, "km": km},
                    "path": {
                        "sink": sink,
                        "edges": path,
                        "nodes": path_nodes,
                        "class": k,
                        "km": km,
                    },
                }
            )
    # one option per source: the cheapest sink; the others only matter for capacity
    options.sort(key=lambda o: (o["source"], o["cost"], o["sink"]))
    if not any(model.sinks.get(s) is not None for s in model.sinks):
        seen: set[str] = set()
        options = [
            o for o in options if not (o["source"] in seen or seen.add(o["source"]))
        ]
    solution = _choice_solution("a", model, params, options)
    solution.skipped = skipped
    return solution


def _truck_solution(model: _Model, params: NetoptParams) -> _Solution:
    options = []
    for entry in model.entries:
        if entry.target not in model.sinks:
            continue
        supply = model.sources[entry.source]
        leg = params.legs[entry.mode]
        options.append(
            {
                "source": entry.source,
                "sink": entry.target,
                "cost": (leg.cost_per_kt_km * entry.km + leg.handling_per_kt) * supply,
                "decision": {"mode": entry.mode, "to": entry.target, "km": entry.km},
            }
        )
    return _choice_solution("e", model, params, options)


def decisions_modes(solution: _Solution) -> set[str]:
    """The modes some source was actually sent by."""
    return {d["mode"] for d in solution.served.values()}


# --------------------------------------------------------------------------- #
# Attribution, balance and assembly
# --------------------------------------------------------------------------- #
def _attribute(
    model: _Model, solution: _Solution, injections: Mapping[str, Mapping[str, float]]
) -> tuple[dict[str, float], bool]:
    """Tonne-km per source, assuming perfect mixing at the nodes.

    Returns ``(kt_km by source, acyclic)``; with a cycle the attribution is not
    defined and the caller falls back to the tonnage rule.
    """
    arcs: dict[str, list[tuple[str, float, float]]] = defaultdict(list)
    indegree: dict[str, int] = defaultdict(int)
    outflow: dict[str, float] = defaultdict(float)
    for i, net in solution.edge_flow.items():
        e = model.edges[i]
        tail, head = (e["u"], e["v"]) if net > 0 else (e["v"], e["u"])
        arcs[tail].append((head, abs(net), e["km"]))
        indegree[head] += 1
        outflow[tail] += abs(net)
    amount: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for node, parts in injections.items():
        for s, value in parts.items():
            amount[node][s] += value
    queue = deque(n for n in arcs if indegree[n] == 0)
    kt_km: dict[str, float] = defaultdict(float)
    done = 0
    while queue:
        node = queue.popleft()
        done += 1
        total_out = outflow[node]
        for head, flow, km in arcs[node]:
            share = flow / total_out if total_out > 0 else 0.0
            for s, value in amount[node].items():
                moved = value * share
                amount[head][s] += moved
                kt_km[s] += moved * km
            indegree[head] -= 1
            if indegree[head] == 0 and head in arcs:
                queue.append(head)
    return dict(kt_km), done == len(arcs)


def _injections(model: _Model, solution: _Solution) -> dict[str, dict[str, float]]:
    inj: dict[str, dict[str, float]] = defaultdict(dict)
    for s, decision in solution.served.items():
        supply = model.sources[s]
        node = s if decision["mode"] == "pipeline" else decision["to"]
        inj[node][s] = inj[node].get(s, 0.0) + supply
    return inj


def _balance(
    model: _Model, params: NetoptParams, solution: _Solution
) -> dict[str, Any]:
    """Mass balance rebuilt from the decisions, not read from the solver."""
    checks: list[str] = []
    served_kt = sum(model.sources[s] for s in solution.served)
    residual = 0.0
    delivered: dict[str, float] = defaultdict(float)
    if solution.config in ("a", "e"):
        for s, decision in solution.served.items():
            sink = decision.get("sink") or decision.get("to")
            delivered[sink] += model.sources[s]
            path = solution.own_paths.get(s)
            if path is not None:
                ok = (
                    path["nodes"][0] == s
                    and path["nodes"][-1] == sink
                    and len(path["nodes"]) == len(path["edges"]) + 1
                )
                if not ok:
                    checks.append(f"{s}: path is not continuous")
                if model.sources[s] > params.classes[path["class"]].capacity_kt + TOL:
                    checks.append(f"{s}: flow above its class capacity")
    else:
        net_at: dict[str, float] = defaultdict(float)
        for i, flow in solution.edge_flow.items():
            e = model.edges[i]
            net_at[e["u"]] += flow
            net_at[e["v"]] -= flow
            cap = params.classes[solution.edge_class[i]].capacity_kt
            if abs(flow) > cap + TOL * max(1.0, cap):
                checks.append(f"edge {e['id']}: flow above class capacity")
        for node, parts in _injections(model, solution).items():
            net_at[node] -= sum(parts.values())
        for node in model.node_ids:
            value = net_at.get(node, 0.0)
            if node in model.sinks:
                delivered[node] = -value
                if value > TOL * max(1.0, served_kt):
                    checks.append(f"{node}: destination emits mass")
            else:
                residual = max(residual, abs(value))
        for s, decision in solution.served.items():
            if decision["mode"] != "pipeline" and decision["to"] not in (
                *model.sinks,
                *model.hubs,
            ):
                checks.append(f"{s}: leg ends outside destinations and hubs")
    for sink, value in delivered.items():
        capacity = model.sinks.get(sink)
        if capacity is not None and value > capacity + TOL * max(1.0, capacity):
            checks.append(f"{sink}: destination capacity exceeded")
    delivered_kt = sum(delivered.values())
    tolerance = TOL * max(1.0, served_kt)
    if residual > tolerance:
        checks.append("transshipment nodes do not conserve mass")
    if abs(delivered_kt - served_kt) > tolerance:
        checks.append("delivered differs from the supply of served sources")
    if solution.target_kt is not None and (
        abs(served_kt - solution.target_kt) > tolerance
    ):
        checks.append("delivered differs from the target (equality)")
    return {
        "closed": not checks,
        "max_residual_kt": residual,
        "supplied_served_kt": served_kt,
        "delivered_kt": delivered_kt,
        "delivered_by_destination_kt": dict(delivered),
        "failures": checks,
    }


def _alert_totals(model: _Model, edge_ids: Iterable[int]) -> dict[str, Any]:
    exposed: dict[str, float] = defaultdict(float)
    crossings: dict[str, float] = defaultdict(float)
    has_data = False
    for i in edge_ids:
        e = model.edges[i]
        for name, value in (e.get("exposed_km") or {}).items():
            has_data = True
            exposed[name] += float(value or 0.0)
        for name, value in (e.get("crossings") or {}).items():
            has_data = True
            crossings[name] += float(value or 0.0)
    if not has_data:
        return {"evaluated": False, "note": "arestas sem exposição ou cruzamentos"}
    return {
        "evaluated": True,
        "exposed_km": {k: round(v, 3) for k, v in sorted(exposed.items())},
        "crossings": {k: round(v, 3) for k, v in sorted(crossings.items())},
        "note": "valores de triagem das camadas do portal; não são validação",
    }


def _display_name(config: str, solution: _Solution, network: bool = False) -> str:
    """Configuration name, with the candidate-edge scope for the network
    configurations."""
    name = CONFIGS[config]
    if network and solution.scope == "reference_routes":
        return f"{name} (ramais até a faixa)"
    if solution.scope == "reference_routes":
        return f"{name} (rotas de referência)"
    if solution.scope == "all_routes" and config in ("b", "c", "d"):
        return f"{name} (todas as rotas)"
    return name


def _unsolved_level1(
    reason: str, params: NetoptParams, solution: _Solution, modes: Iterable[str]
) -> dict[str, Any]:
    """Same keys as a solved ``level1``, every figure ``None`` (no key is dropped)."""
    return {
        "status_reason": reason,
        "scope": scope_comparison(params.scope, modes),
        "objective": {
            "total": None,
            "transport_cost": None,
            "network_cost": None,
            "direct_leg_cost": None,
            "shortfall_penalty_cost": None,
            "currency": params.currency,
            "base_year": params.base_year,
            "per": "year",
            "kind": "annualized",
            "partial": bool(params.not_included),
        },
        "delivered_kt_per_year": None,
        "target_kt_per_year": solution.target_kt,
        "delivery_rule": "penalty"
        if params.shortfall_penalty_per_kt is not None
        else "equality",
        "unserved_kt_per_year": None,
        "cost_per_t": None,
        "decisions": None,
        "pipeline_km": None,
        "pipeline_km_trunk": None,
        "pipeline_km_branch": None,
        "pipeline_km_by_class": None,
        "allocation": {"rule": None, "requested": params.allocation},
        "territorial": {
            "evaluated": False,
            "exposed_km": None,
            "crossings": None,
            "note": "sem solução: nada a avaliar",
        },
        "multiple_optima": {"checked": False, "reason": "sem solução"},
    }


def _unsolved_balance() -> dict[str, Any]:
    return {
        "closed": None,
        "note": "sem solução para conferir",
        "cost_matches_objective": None,
        "delivered_kt": None,
        "delivered_by_destination_kt": None,
        "supplied_served_kt": None,
        "max_residual_kt": None,
        "failures": None,
    }


def _compared_modes(model: _Model, config: str) -> set[str]:
    """The modes a configuration chooses between, whatever it ended up choosing."""
    if config == "e":
        return {"road"}
    if config == "d":
        return {"pipeline", *(e.mode for e in model.entries)}
    return {"pipeline"}


def _assemble(
    model: _Model,
    params: NetoptParams,
    solution: _Solution,
    geometry: Mapping[int, Any] | None,
    nodes: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    config = solution.config
    uses_pipe = any(d["mode"] == "pipeline" for d in solution.served.values())
    groups = {"pipeline"} if config != "e" else set()
    groups |= {d["mode"] for d in solution.served.values() if d["mode"] != "pipeline"}
    origins: dict[str, str] = {}
    for g in sorted(groups):
        origins.update({f"{g}:{k}": v for k, v in params.origins.get(g, {}).items()})
    if config == "c":
        origins["model:REFERENCE-REDUCTION"] = params.model_origins()[
            "REFERENCE-REDUCTION"
        ]
    for key, value in params.model_origins().items():
        if key != "REFERENCE-REDUCTION":
            origins[f"model:{key}"] = value
    selo = [o for o in ("LITERATURA", "HIPÓTESE") if o in origins.values()]

    warnings: list[str] = []
    result: dict[str, Any] = {
        "id": config,
        "name": _display_name(
            config, solution, bool(model.network_edges) and config == "c"
        ),
        "status": solution.outcome.status,
        "solver": {
            "seconds": round(solution.outcome.seconds, 4),
            "mip_gap": solution.outcome.gap,
            "binaries": solution.n_binaries,
            "rows": solution.n_rows,
            "message": solution.outcome.message,
            "candidate_edges": solution.candidate_edges,
            "network_scope": solution.scope,
        },
        "seal": {"origins": origins, "selo": selo},
        "warnings": warnings,
    }
    network = config == "c" and bool(model.network_edges)
    if network and solution.scope == "reference_routes":
        warnings.append(
            "rede de referência (ADR-0034): ramais de cada fonte até a faixa, tronco "
            "ao longo da faixa e ligação final calculada até o destino; "
            f"{solution.candidate_edges} trechos candidatos; rotas alternativas não "
            "consideradas (opção network_scope=all_routes, lenta)"
        )
    elif solution.scope == "reference_routes":
        warnings.append(
            "rede restrita às rotas de referência (R0"
            + (" e trechos da faixa" if config == "c" else "")
            + f"): {solution.candidate_edges} trechos candidatos; rotas alternativas "
            "não foram consideradas (opção network_scope=all_routes, lenta)"
            + (
                "; regra 'ramal não sai do tronco' não aplicada"
                if config == "c"
                else ""
            )
        )
    if solution.outcome.status == "feasible_not_proven":
        warnings.append(
            f"ótimo não provado: folga de {solution.outcome.gap:.2%} no limite de "
            f"tempo de {params.time_limit_s:g} s"
        )
    if solution.outcome.x is None:
        reason = solution.reason or "sem solução"
        result["level1"] = _unsolved_level1(
            reason, params, solution, _compared_modes(model, config)
        )
        result["level2"] = {
            "sources": [
                {
                    "source": source,
                    "supply_kt": model.sources.get(source),
                    "decision": "excluded",
                    "reason": model.excluded.get(source, "alternativa sem solução"),
                }
                for source in sorted({*model.sources, *model.excluded})
            ],
            "edges": [],
            "legs": [],
        }
        result["geojson"] = {"type": "FeatureCollection", "features": []}
        result["balance"] = _unsolved_balance()
        warnings.append(reason)
        return result

    balance = _balance(model, params, solution)
    injections = _injections(model, solution)

    # --- cost and allocation ------------------------------------------------
    edge_rows: list[dict[str, Any]] = []
    network_cost = 0.0
    reduction = params.reference_reduction if config == "c" else 0.0
    out_of_domain: list[int] = []
    pipe_km_by_class: dict[int, float] = defaultdict(float)
    used_edges: list[int] = []
    attribution_ok = True
    kt_km: dict[str, float] = {}
    if config == "a":
        counts: dict[int, int] = defaultdict(int)
        edge_cost: dict[int, float] = defaultdict(float)
        for s, path in solution.own_paths.items():
            k = path["class"]
            for i in path["edges"]:
                counts[i] += 1
                edge_cost[i] += (
                    model.edges[i]["km"] * params.classes[k].fixed_cost_per_km
                )
                pipe_km_by_class[k] += model.edges[i]["km"]
                if model.sources[s] < params.classes[0].lower_kt:
                    out_of_domain.append(i)
            kt_km[s] = model.sources[s] * path["km"]
        network_cost = sum(edge_cost.values())
        for i in sorted(counts):
            e = model.edges[i]
            edge_rows.append(
                {
                    "edge_id": e["id"],
                    "u": e["u"],
                    "v": e["v"],
                    "km": e["km"],
                    "independent_routes": counts[i],
                    "cost": edge_cost[i],
                    "reference": bool(e.get("reference")),
                }
            )
        used_edges = sorted(counts)
    elif config != "e":
        for i, net in sorted(solution.edge_flow.items()):
            e = model.edges[i]
            k = solution.edge_class[i]
            cls = params.classes[k]
            factor = 1.0 - (reduction if i in model.reference_edges else 0.0)
            cost = e["km"] * cls.fixed_cost_per_km * factor
            network_cost += cost
            pipe_km_by_class[k] += e["km"]
            if abs(net) < cls.lower_kt - TOL:
                out_of_domain.append(i)
            edge_rows.append(
                {
                    "edge_id": e["id"],
                    "u": e["u"],
                    "v": e["v"],
                    "km": e["km"],
                    "direction": "u->v" if net > 0 else "v->u",
                    "flow_kt": abs(net),
                    "class": cls.index,
                    "class_capacity_kt": cls.capacity_kt,
                    "utilisation": abs(net) / cls.capacity_kt,
                    "cost": cost,
                    "reference": i in model.reference_edges,
                }
            )
        used_edges = sorted(solution.edge_flow)
        kt_km, attribution_ok = _attribute(model, solution, injections)

    pipe_sources = [s for s, d in solution.served.items() if d["mode"] == "pipeline"]
    rule = params.allocation
    if config in ("a", "e") or not pipe_sources:
        weights = {s: 1.0 for s in pipe_sources}
        rule_used = "direct"
    elif rule == "flow_km" and attribution_ok and all(s in kt_km for s in pipe_sources):
        weights = {s: kt_km[s] for s in pipe_sources}
        rule_used = "flow_km"
    else:
        weights = {s: model.sources[s] for s in pipe_sources}
        rule_used = "flow"
        if rule == "flow_km":
            warnings.append(
                "fluxo × km indefinido (ciclo no fluxo): custo repartido por fluxo"
            )
    weight_total = sum(weights.values()) or 1.0

    source_rows: list[dict[str, Any]] = []
    direct_total = 0.0
    legs_rows: list[dict[str, Any]] = []
    for s in sorted(model.sources):
        supply = model.sources[s]
        decision = solution.served.get(s)
        row: dict[str, Any] = {"source": s, "supply_kt": supply}
        if decision is None:
            row.update(
                decision="excluded",
                reason="não atendida nesta alternativa (custo, meta ou capacidade)"
                if s in solution.servable
                else "sem conexão com um destino por este modal no grafo "
                "(conexão não inferida por proximidade)",
            )
        elif decision["mode"] == "pipeline":
            if config == "a":
                shared = 0.0
                cost = sum(
                    model.edges[i]["km"]
                    * params.classes[solution.own_paths[s]["class"]].fixed_cost_per_km
                    for i in solution.own_paths[s]["edges"]
                )
                direct = cost
            else:
                shared = network_cost * weights[s] / weight_total
                direct = 0.0
            row.update(
                decision="pipeline",
                destination=decision.get("sink"),
                shared_cost=shared,
                direct_cost=direct,
                total_cost=shared + direct,
            )
            if config == "a":
                row["km"] = decision["km"]
            if config != "a" and kt_km.get(s) is not None:
                row["mean_haul_km"] = kt_km[s] / supply
        else:
            leg = params.legs[decision["mode"]]
            cost = (leg.cost_per_kt_km * decision["km"] + leg.handling_per_kt) * supply
            direct_total += cost
            row.update(
                decision=decision["mode"],
                destination=decision["to"],
                km=decision["km"],
                direct_cost=cost,
                shared_cost=0.0,
                total_cost=cost,
            )
            legs_rows.append(
                {
                    "source": s,
                    "mode": decision["mode"],
                    "to": decision["to"],
                    "km": decision["km"],
                    "kt": supply,
                    "cost": cost,
                    "to_kind": "destination"
                    if decision["to"] in model.sinks
                    else "hub",
                }
            )
        if row["decision"] != "excluded":
            row["cost_per_t"] = row["total_cost"] / (supply * 1000.0)
        source_rows.append(row)
    for s, why in model.excluded.items():
        source_rows.append(
            {"source": s, "supply_kt": None, "decision": "excluded", "reason": why}
        )
    transport = network_cost + direct_total
    penalty_cost = 0.0
    if params.shortfall_penalty_per_kt is not None:
        unserved_servable = sum(
            v for s, v in solution.servable.items() if s not in solution.served
        )
        penalty_cost = params.shortfall_penalty_per_kt * unserved_servable

    # --- optimum check ------------------------------------------------------
    objective = solution.outcome.objective + solution.penalty_constant
    recomputed = transport + penalty_cost
    if solution.outcome.status == "optimal":
        cost_match = math.isclose(recomputed, objective, rel_tol=1e-6, abs_tol=1e-3)
    else:
        # an unproven incumbent may pay for edges it does not use: the reported
        # cost is the one rebuilt from the decisions, never above the solver's
        cost_match = recomputed <= objective * (1 + 1e-6) + 1e-3
        result["solver"]["objective"] = objective
    balance["cost_matches_objective"] = cost_match
    if not cost_match:
        balance["closed"] = False
        balance["failures"].append("cost recomputed from decisions differs from solver")
    if solution.multiple_optima.get("multiple"):
        warnings.append("ótimos múltiplos: " + solution.multiple_optima["note"])
    for s, why in solution.skipped.items():
        warnings.append(f"{s}: sem opção de rota independente ({why})")

    # --- warnings -----------------------------------------------------------
    if out_of_domain:
        warnings.append(
            f"{OUT_OF_DOMAIN}: {len(set(out_of_domain))} trecho(s) com vazão abaixo "
            f"do domínio da fonte ({params.classes[0].lower_kt:.1f} kt/ano); "
            "calculado e sinalizado, não bloqueado"
        )
    if (
        solution.served
        and any(e.get("reference") for e in edge_rows)
        and (config == "c" or reduction > 0)
    ):
        warnings.append(f"faixa de referência: {REFERENCE_ALERT} (ADR-0024)")
    if config == "c" and reduction > 0:
        warnings.append(
            f"redução por faixa compartilhada de {reduction:.0%} aplicada "
            f"(origem {params.model_origins()['REFERENCE-REDUCTION']})"
        )
    if params.not_included:
        warnings.append(f"{NOT_INCLUDED}: " + "; ".join(params.not_included))
    if "road" in decisions_modes(solution):
        warnings.append(
            (
                "caminhão: inclui liquefação (ZEP, 2011, valor de navio, Europa, EUR "
                f"2009; {CONTEXT_TRANSFER}); terminais não incluídos"
                if params.include_liquefaction
                else "caminhão: liquefação e terminais não incluídos"
            )
            + " (frete: Stolaroff et al., 2021, CO₂ criogênico)"
        )
    unequal = scope_comparison(params.scope, _compared_modes(model, config))
    if unequal["not_equivalent"]:
        warnings.append(
            "escopo não equivalente: " + "; ".join(unequal["not_equivalent"])
        )
    territorial = _alert_totals(model, used_edges)
    if territorial.get("evaluated"):
        hot = {
            k: v for k, v in territorial["exposed_km"].items() if v > 0 and k != "water"
        }
        if hot:
            warnings.append(
                "alerta territorial (triagem): "
                + ", ".join(f"{k} {v:g} km" for k, v in hot.items())
            )
    else:
        warnings.append("alerta territorial não avaliado: arestas sem exposição")
    if not uses_pipe and config in ("a", "b", "c"):
        warnings.append("nenhuma fonte atendida por duto nesta alternativa")

    # Trunk km: pipeline on edges that run along OSBRA/GASBOL; branch km: the rest. In
    # configuration a every independent route counts its own km, as in pipeline_km.
    trunk_km = sum(
        row["km"] * row.get("independent_routes", 1)
        for row in edge_rows
        if row.get("reference")
    )
    decisions: dict[str, int] = defaultdict(int)
    for row in source_rows:
        decisions[row["decision"]] += 1
    delivered_kt = balance["delivered_kt"]
    unserved_kt = sum(v for s, v in model.sources.items() if s not in solution.served)
    result["level1"] = {
        "status_reason": None,
        "objective": {
            "total": transport + penalty_cost,
            "transport_cost": transport,
            "network_cost": network_cost,
            "direct_leg_cost": direct_total,
            "shortfall_penalty_cost": penalty_cost,
            "currency": params.currency,
            "base_year": params.base_year,
            "per": "year",
            "kind": "annualized",
            "partial": bool(params.not_included),
        },
        "delivered_kt_per_year": delivered_kt,
        "target_kt_per_year": solution.target_kt,
        "delivery_rule": "penalty"
        if params.shortfall_penalty_per_kt is not None
        else "equality",
        "unserved_kt_per_year": unserved_kt,
        "cost_per_t": transport / (delivered_kt * 1000.0) if delivered_kt else None,
        "decisions": dict(sorted(decisions.items())),
        "pipeline_km": sum(pipe_km_by_class.values()),
        "pipeline_km_trunk": trunk_km,
        "pipeline_km_branch": sum(pipe_km_by_class.values()) - trunk_km,
        "pipeline_km_by_class": {
            str(params.classes[k].index): round(v, 3)
            for k, v in sorted(pipe_km_by_class.items())
        },
        "allocation": {"rule": rule_used, "requested": rule},
        "scope": scope_comparison(params.scope, _compared_modes(model, config)),
        "territorial": territorial,
        "multiple_optima": solution.multiple_optima,
    }
    result["level2"] = {
        "sources": source_rows,
        "edges": edge_rows,
        "legs": legs_rows,
    }
    result["balance"] = balance
    result["geojson"] = _geojson(model, used_edges, edge_rows, geometry, nodes)
    result["geojson"]["features"].extend(_leg_features(legs_rows, nodes))
    return result


def _leg_features(
    legs: Sequence[Mapping[str, Any]], nodes: Mapping[str, Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """One schematic line per truck or rail leg, from the source to its destination.

    The road matrix holds kilometres, not geometry: the line is a straight segment
    between the two nodes and says so. It is not a road route.
    """
    features = []
    for leg in legs:
        a, b = nodes.get(leg["source"], {}), nodes.get(leg["to"], {})
        if a.get("lon") is None or b.get("lon") is None:
            continue
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "mode": leg["mode"],
                    "source": leg["source"],
                    "to": leg["to"],
                    "km": leg["km"],
                    "kt": leg["kt"],
                    "cost": leg["cost"],
                    "geometry_kind": "straight line source to destination "
                    "(schematic; km come from the road matrix, not from this line)",
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[a["lon"], a["lat"]], [b["lon"], b["lat"]]],
                },
            }
        )
    return features


def _geojson(
    model: _Model,
    used: Sequence[int],
    rows: Sequence[Mapping[str, Any]],
    geometry: Mapping[int, Any] | None,
    nodes: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    by_id = {r["edge_id"]: r for r in rows}
    features = []
    for i in used:
        e = model.edges[i]
        coordinates = (geometry or {}).get(e["id"])
        kind = "simplified line of the graph"
        if coordinates is None:
            a, b = nodes[e["u"]], nodes[e["v"]]
            if a.get("lon") is None or b.get("lon") is None:
                continue
            coordinates = [[a["lon"], a["lat"]], [b["lon"], b["lat"]]]
            kind = "straight line between nodes (schematic, not a route)"
        features.append(
            {
                "type": "Feature",
                "properties": {**by_id[e["id"]], "geometry_kind": kind},
                "geometry": {"type": "LineString", "coordinates": coordinates},
            }
        )
    return {"type": "FeatureCollection", "features": features}


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def alternatives(
    graph: Mapping[str, Any],
    road_matrix: Mapping[str, Any] | None,
    params: NetoptParams,
    pilot: Mapping[str, Any],
    *,
    rail_matrix: Mapping[str, Any] | None = None,
    edge_geometry: Mapping[int, Any] | None = None,
    run_id: str | None = None,
    configs: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Every alternative the pilot's enabled modes allow, ready to publish."""
    started = time.perf_counter()
    model = _prepare(graph, road_matrix, rail_matrix, params, pilot)
    nodes = {n["id"]: n for n in graph["nodes"]}
    warnings = list(LIMITS) + list(model.notes)
    omitted: dict[str, str] = {}
    plan: list[str] = []
    pipeline = model.modes["pipeline"]
    legs = model.modes["road"] or model.modes["rail"]
    if pipeline:
        plan += ["a", "b"]
        if model.reference_edges:
            plan.append("c")
        else:
            omitted["c"] = (
                "grafo sem arestas marcadas como infraestrutura de referência "
                "(campo 'reference' por aresta); trecho-tronco não é inferido "
                "pela posição dos nós de entrada"
            )
    else:
        for c in "abc":
            omitted[c] = "modal duto não habilitado no piloto"
    if pipeline and legs and model.entries:
        plan.append("d")
    else:
        omitted["d"] = "exige duto e caminhão ou ferrovia habilitados, com matriz"
    if any(e.mode == "road" and e.target in model.sinks for e in model.entries):
        plan.append("e")
    else:
        omitted["e"] = "caminhão não habilitado no piloto ou sem matriz rodoviária"
    if configs is not None:
        plan = [c for c in plan if c in configs]
    if not model.sources:
        warnings.append("nenhuma fonte com oferta registrada: nada a otimizar")

    results = []
    for config in plan:
        used = _with_branch_limit(model, params) if config == "c" else model
        if config == "a":
            solution = _independent_solution(model, params)
        elif config == "e":
            solution = _truck_solution(model, params)
        else:
            solution = _network_solution(
                config,
                used,
                replace(
                    params,
                    mip_rel_gap=min(params.mip_rel_gap, MIXED_MIP_REL_GAP),
                )
                if config == "d"
                else params,
                trunk=config == "c",
                with_legs=config == "d",
            )
        results.append(_assemble(used, params, solution, edge_geometry, nodes))
    origins: dict[str, str] = {}
    for r in results:
        origins.update(r["seal"]["origins"])
    return {
        "schema": SCHEMA,
        "pilot_id": pilot.get("pilot_id"),
        "preset": graph.get("preset"),
        "status": "alternativas de triagem exploratória; sem rota aprovada",
        "seal": {
            "run_id": run_id,
            "params_sha256": params.params_hash(),
            "graph_sha256": sha256_value(graph),
            "origins": origins,
            "selo": [o for o in ("LITERATURA", "HIPÓTESE") if o in origins.values()],
        },
        "units": {
            "flow": "kt CO2 per year",
            "cost": f"{params.currency} of {params.base_year} per year",
            "cost_per_t": f"{params.currency} per t CO2",
        },
        "cost_basis": params.cost_basis,
        "allocation": {
            "rule": params.allocation,
            "description": "custo da rede compartilhada repartido entre as fontes "
            "atendidas por duto, em proporção a fluxo × km (t·km, mistura "
            "perfeita nos nós) ou ao fluxo; trechos de caminhão e ferrovia são "
            "atribuídos diretamente à fonte",
        },
        "alternatives": results,
        "omitted_configurations": omitted,
        "warnings": warnings,
        "timing": {"total_seconds": round(time.perf_counter() - started, 4)},
    }
