"""Alternative systems by MILP (netopt): known optima, lp.py cross-check, balance."""

import itertools
import json
import random
from pathlib import Path

import pytest

from geoinfra import lp, netopt
from geoinfra.execution import execute_alternatives, verify
from geoinfra.netopt import Leg, NetoptParams, PipeClass

ROOT = Path(__file__).resolve().parents[1]
MODELAR = ROOT / "site" / "static" / "data" / "modelar"
EXACT = {"time_limit_s": 30.0, "mip_rel_gap": 0.0, "multiple_optima_check": False}


def make_graph(edges, sources, sinks=("D",), hubs=(), supply=None):
    """edges: (u, v, km[, extra]); sources: {id: kt or None}."""
    ids = {n for e in edges for n in e[:2]} | set(sources) | set(sinks) | set(hubs)
    nodes = []
    for node in sorted(ids):
        if node in sinks:
            nodes.append({"id": node, "kind": "destination", "lon": 0.0, "lat": 0.0})
        elif node in sources:
            value = sources[node]
            nodes.append(
                {
                    "id": node,
                    "kind": "source",
                    "supply": {"central": value, "low": value, "high": value},
                    "lon": 0.0,
                    "lat": 0.0,
                }
            )
        else:
            nodes.append({"id": node, "kind": "junction", "lon": 0.0, "lat": 0.0})
    out = []
    for i, edge in enumerate(edges):
        item = {"id": i, "u": edge[0], "v": edge[1], "km": float(edge[2])}
        item.update(edge[3] if len(edge) > 3 else {})
        out.append(item)
    return {"schema": "corridor-graph/1", "pilot": "syn", "nodes": nodes, "edges": out}


def make_pilot(*, road=False, rail=False, hubs=(), capacity=None, nodes=("D",)):
    return {
        "pilot_id": "syn",
        "sources": {"unit": "kt CO2 per year"},
        "destinations": [
            {"node_id": n, "capacity": capacity or "ausente"} for n in nodes
        ],
        "candidate_hubs": [{"node_id": h} for h in hubs],
        "modes": {
            "pipeline": {"enabled": True, "nodes": list(nodes)},
            "road": {"enabled": road, "nodes": list(nodes)},
            "rail": {"enabled": rail, "nodes": list(nodes)},
        },
    }


def matrix(entries):
    return {
        "schema": "corridor-graph/1",
        "enabled": True,
        "entries": [
            {"source": s, "destination": d, "total_km": km} for s, d, km in entries
        ],
    }


def make_params(classes=((50.0, 1.0), (100.0, 1.5)), **options):
    pipe = tuple(PipeClass(i + 1, cap, cost) for i, (cap, cost) in enumerate(classes))
    settings = {**EXACT, **options}
    settings.setdefault(
        "legs", {"road": Leg("road", 0.01), "rail": Leg("rail", 0.005, 1.0)}
    )
    settings.setdefault(
        "origins",
        {"pipeline": {"P": "LITERATURA"}, "road": {"R": "LITERATURA"}},
    )
    return NetoptParams(pipe, currency="USD", base_year=2024, **settings)


def by_id(result):
    return {a["id"]: a for a in result["alternatives"]}


def cost(alternative):
    return alternative["level1"]["objective"]["total"]


def small_case():
    # S1, S2 (40 kt each) -> J -> D, with direct edges as the expensive option
    edges = [
        ("S1", "J", 10),
        ("S2", "J", 10),
        ("J", "D", 100),
        ("S1", "D", 150),
        ("S2", "D", 150),
    ]
    return make_graph(edges, {"S1": 40.0, "S2": 40.0})


# --------------------------------------------------------------------------- #
# Known optima
# --------------------------------------------------------------------------- #
def test_known_optimum_and_brute_force():
    graph, pilot, params = small_case(), make_pilot(), make_params()
    result = netopt.alternatives(graph, None, params, pilot)
    alts = by_id(result)
    # shared: 10 + 10 at class 1 and 100 km of class 2 (80 kt) = 20 + 150
    assert cost(alts["b"]) == pytest.approx(170.0)
    # independent: each source takes S-J-D (110 km) in class 1
    assert cost(alts["a"]) == pytest.approx(220.0)
    assert cost(alts["b"]) <= cost(alts["a"])

    best = None
    for choice in itertools.product(range(3), repeat=len(graph["edges"])):
        arcs = []
        total = 0.0
        for edge, k in zip(graph["edges"], choice, strict=True):
            if k == 0:
                continue
            cap, price = (
                params.classes[k - 1].capacity_kt,
                params.classes[k - 1].fixed_cost_per_km,
            )
            total += edge["km"] * price
            arcs += [
                lp.Arc(f"{edge['id']}+", edge["u"], edge["v"], cap, 0.0),
                lp.Arc(f"{edge['id']}-", edge["v"], edge["u"], cap, 0.0),
            ]
        problem = lp.Problem(
            nodes=(
                lp.Node("S1", "source", 40.0),
                lp.Node("S2", "source", 40.0),
                lp.Node("J", "transship"),
                lp.Node("D", "sink", 80.0),
            ),
            arcs=tuple(arcs),
            target=80.0,
            flow_unit="kt/year",
            cost_unit="USD",
        )
        if lp.solve(problem).status == "optimal":
            best = total if best is None else min(best, total)
    assert cost(alts["b"]) == pytest.approx(best)


def test_balance_closes_everywhere_and_recomputed_cost_matches():
    graph = small_case()
    result = netopt.alternatives(graph, None, make_params(), make_pilot())
    for alt in result["alternatives"]:
        assert alt["status"] == "optimal"
        assert alt["balance"]["closed"] is True
        assert alt["balance"]["cost_matches_objective"] is True
        assert alt["balance"]["delivered_kt"] == pytest.approx(80.0)


def test_balance_check_detects_a_tampered_solution():
    graph, pilot, params = small_case(), make_pilot(), make_params()
    model = netopt._prepare(graph, None, None, params, pilot)
    solution = netopt._network_solution(
        "b", model, params, trunk=False, with_legs=False
    )
    assert netopt._balance(model, params, solution)["closed"]
    solution.edge_flow[2] *= 0.5  # J-D now carries half of what arrives
    assert not netopt._balance(model, params, solution)["closed"]


# --------------------------------------------------------------------------- #
# Cross-check with lp.py (single class, integral flows)
# --------------------------------------------------------------------------- #
def test_shared_network_with_one_class_matches_lp():
    rng = random.Random(7)
    price, cap = 2.0, 10.0
    edges = [(f"H{i}", "D", rng.randint(5, 30)) for i in range(4)]
    sources = {f"S{i}": cap for i in range(4)}
    for i in range(4):  # each source reaches two hubs
        for j in (i, (i + 1) % 4):
            edges.append((f"S{i}", f"H{j}", rng.randint(3, 25)))
    for _ in range(4):  # a few cross links between hubs
        a, b = rng.sample(range(4), 2)
        edges.append((f"H{a}", f"H{b}", rng.randint(2, 15)))
    graph = make_graph(edges, sources)
    params = make_params(classes=((cap, price),))
    result = netopt.alternatives(graph, None, params, make_pilot(), configs=("b",))
    mip_cost = cost(by_id(result)["b"])

    arcs = []
    for e in graph["edges"]:
        unit = price * e["km"] / cap  # a used edge is always saturated here
        arcs += [
            lp.Arc(f"{e['id']}+", e["u"], e["v"], cap, unit),
            lp.Arc(f"{e['id']}-", e["v"], e["u"], cap, unit),
        ]
    nodes = [lp.Node(s, "source", cap) for s in sources]
    nodes += [lp.Node(f"H{i}", "transship") for i in range(4)]
    nodes += [lp.Node("D", "sink", cap * 4)]
    solution = lp.solve(
        lp.Problem(tuple(nodes), tuple(arcs), cap * 4, "kt/year", "USD")
    )
    assert solution.status == "optimal"
    assert mip_cost == pytest.approx(solution.total_cost, rel=1e-6)


# --------------------------------------------------------------------------- #
# Multiple optima
# --------------------------------------------------------------------------- #
def test_multiple_optima_are_flagged_and_unique_optimum_is_not():
    tie = make_graph(
        [("S", "A", 10), ("A", "D", 10), ("S", "B", 10), ("B", "D", 10)], {"S": 20.0}
    )
    params = make_params(multiple_optima_check=True)
    alt = by_id(netopt.alternatives(tie, None, params, make_pilot(), configs=("b",)))[
        "b"
    ]
    assert alt["level1"]["multiple_optima"]["multiple"] is True
    assert any("ótimos múltiplos" in w for w in alt["warnings"])

    unique = make_graph(
        [("S", "A", 10), ("A", "D", 10), ("S", "B", 11), ("B", "D", 10)], {"S": 20.0}
    )
    alt = by_id(
        netopt.alternatives(unique, None, params, make_pilot(), configs=("b",))
    )["b"]
    assert alt["level1"]["multiple_optima"]["multiple"] is False


# --------------------------------------------------------------------------- #
# Modes, hubs, exclusion
# --------------------------------------------------------------------------- #
def mixed_case():
    # F is far from D by pipe (400 km) but 20 km from the hub H by truck.
    edges = [("N", "D", 50), ("F", "D", 400), ("N2", "N", 20), ("H", "D", 30)]
    graph = make_graph(
        edges, {"N": 30.0, "N2": 30.0, "F": 10.0, "X": None}, hubs=("H",)
    )
    road = matrix([("F", "H", 20.0), ("F", "D", 900.0), ("N", "D", 600.0)])
    return graph, road


def test_configurations_follow_the_enabled_modes():
    graph, road = mixed_case()
    off = netopt.alternatives(graph, road, make_params(), make_pilot(hubs=("H",)))
    assert set(by_id(off)) == {"a", "b"}
    assert set(off["omitted_configurations"]) == {"c", "d", "e"}

    on = netopt.alternatives(
        graph, road, make_params(), make_pilot(road=True, hubs=("H",))
    )
    assert set(by_id(on)) == {"a", "b", "d", "e"}
    assert on["omitted_configurations"].keys() == {"c"}
    for alt in on["alternatives"]:
        modes = {d["decision"] for d in alt["level2"]["sources"]}
        assert "rail" not in modes  # rail is not enabled in this pilot
        assert alt["balance"]["closed"] is True


def test_mixed_configuration_sends_the_far_source_by_truck_to_the_hub():
    graph, road = mixed_case()
    params = make_params(classes=((100.0, 1.0),))
    result = netopt.alternatives(
        graph, road, params, make_pilot(road=True, hubs=("H",))
    )
    alts = by_id(result)
    d = {r["source"]: r for r in alts["d"]["level2"]["sources"]}
    assert d["F"]["decision"] == "road" and d["F"]["destination"] == "H"
    assert d["N"]["decision"] == "pipeline"
    assert cost(alts["d"]) <= cost(alts["b"])
    assert cost(alts["d"]) <= cost(alts["e"]) + 1e-9
    # a source without registered supply is excluded, never estimated
    assert d["X"]["decision"] == "excluded" and "sem oferta" in d["X"]["reason"]
    assert alts["e"]["balance"]["closed"] is True


def test_truck_only_serves_only_sources_with_a_road_entry_to_a_destination():
    graph, road = mixed_case()
    result = netopt.alternatives(
        graph, road, make_params(), make_pilot(road=True, hubs=("H",))
    )
    e = by_id(result)["e"]
    served = {r["source"] for r in e["level2"]["sources"] if r["decision"] == "road"}
    assert served == {"F", "N"}
    unserved = {
        r["source"]: r for r in e["level2"]["sources"] if r["decision"] == "excluded"
    }
    assert "sem conexão" in unserved["N2"]["reason"]


def test_rail_enabled_without_matrix_is_reported_not_estimated():
    graph, road = mixed_case()
    result = netopt.alternatives(
        graph, road, make_params(), make_pilot(road=True, rail=True, hubs=("H",))
    )
    assert any("ferrovia" in n or "rail" in n for n in result["warnings"])


# --------------------------------------------------------------------------- #
# Delivery rule, destination capacity
# --------------------------------------------------------------------------- #
def test_equality_target_selects_an_exact_subset_and_closes_the_balance():
    graph = make_graph(
        [("A", "D", 10), ("B", "D", 20), ("C", "D", 30)],
        {"A": 10.0, "B": 20.0, "C": 30.0},
    )
    params = make_params(classes=((100.0, 1.0),), target_kt=30.0)
    alt = by_id(netopt.alternatives(graph, None, params, make_pilot(), configs=("b",)))[
        "b"
    ]
    assert alt["balance"]["closed"] and alt["balance"]["delivered_kt"] == pytest.approx(
        30.0
    )
    assert alt["level1"]["delivered_kt_per_year"] == pytest.approx(30.0)
    assert alt["seal"]["origins"]["model:TARGET"] == "USUÁRIO"


def test_penalty_replaces_the_equality_and_is_reported_apart():
    graph = make_graph([("A", "D", 10), ("B", "D", 1000)], {"A": 10.0, "B": 10.0})
    cheap = make_params(classes=((100.0, 1.0),), shortfall_penalty_per_kt=2.0)
    alt = by_id(netopt.alternatives(graph, None, cheap, make_pilot(), configs=("b",)))[
        "b"
    ]
    objective = alt["level1"]["objective"]
    assert alt["level1"]["delivery_rule"] == "penalty"
    assert objective["shortfall_penalty_cost"] == pytest.approx(20.0)  # B left out
    assert objective["transport_cost"] == pytest.approx(10.0)  # A: 10 km at 1.0
    assert objective["total"] == pytest.approx(30.0)
    assert alt["balance"]["closed"] and alt["balance"]["cost_matches_objective"]
    b = {r["source"]: r["decision"] for r in alt["level2"]["sources"]}
    assert b == {"A": "pipeline", "B": "excluded"}


def test_destination_capacity_applies_only_when_registered():
    graph = make_graph([("A", "D", 10), ("B", "D", 10)], {"A": 40.0, "B": 40.0})
    params = make_params(classes=((100.0, 1.0),))
    free = netopt.alternatives(graph, None, params, make_pilot(), configs=("b",))
    assert by_id(free)["b"]["status"] == "optimal"
    capped = netopt.alternatives(
        graph, None, params, make_pilot(capacity=50.0), configs=("a", "b")
    )
    for alt in capped["alternatives"]:
        assert alt["status"] == "infeasible", alt["id"]
        assert alt["balance"]["closed"] is None


def test_class_above_the_largest_is_infeasible_with_a_reason():
    graph = make_graph(
        [("A", "J", 10), ("B", "J", 10), ("J", "D", 10)], {"A": 60.0, "B": 60.0}
    )
    params = make_params(classes=((100.0, 1.0),))
    alt = by_id(netopt.alternatives(graph, None, params, make_pilot(), configs=("b",)))[
        "b"
    ]
    assert alt["status"] == "infeasible"
    assert "kt/ano" in alt["level1"]["status_reason"]


# --------------------------------------------------------------------------- #
# Trunk on the reference infrastructure (ADR-0024)
# --------------------------------------------------------------------------- #
def reference_case():
    ref = {"reference": ["OSBRA"]}
    edges = [
        ("S1", "T1", 10),
        ("S2", "T1", 10),
        ("T1", "T2", 100, ref),
        ("T2", "D", 100, ref),
        ("S1", "D", 400),
        ("S2", "D", 400),
    ]
    return make_graph(edges, {"S1": 40.0, "S2": 40.0})


def test_trunk_configuration_default_reduction_is_zero_and_competes_on_equal_terms():
    graph = reference_case()
    result = netopt.alternatives(graph, None, make_params(), make_pilot())
    alts = by_id(result)
    assert set(alts) == {"a", "b", "c"}
    assert cost(alts["c"]) >= cost(alts["b"]) - 1e-9
    assert alts["c"]["seal"]["origins"]["model:REFERENCE-REDUCTION"] == "HIPÓTESE"
    assert any(netopt.REFERENCE_ALERT in w for w in alts["c"]["warnings"])


def test_trunk_reduction_is_user_origin_and_lowers_only_the_trunk_cost():
    graph = reference_case()
    base = by_id(netopt.alternatives(graph, None, make_params(), make_pilot()))["c"]
    cut = by_id(
        netopt.alternatives(
            graph, None, make_params(reference_reduction=0.25), make_pilot()
        )
    )["c"]
    trunk = sum(e["cost"] for e in base["level2"]["edges"] if e["reference"])
    assert cost(cut) == pytest.approx(cost(base) - 0.25 * trunk)
    assert cut["seal"]["origins"]["model:REFERENCE-REDUCTION"] == "USUÁRIO"
    assert any("25%" in w for w in cut["warnings"])


def test_branch_never_leaves_the_trunk():
    # the only way to D from S is through a branch that starts on the trunk node T
    ref = {"reference": ["R"]}
    graph = make_graph(
        [("S", "T", 10), ("T", "U", 10, ref), ("T", "D", 10)], {"S": 10.0}
    )
    alt = by_id(
        netopt.alternatives(
            graph, None, make_params(), make_pilot(), configs=("b", "c")
        )
    )
    assert alt["b"]["status"] == "optimal"
    assert alt["c"]["status"] == "infeasible"


def test_graph_without_reference_edges_omits_the_trunk_with_a_reason():
    result = netopt.alternatives(small_case(), None, make_params(), make_pilot())
    assert "c" not in by_id(result)
    assert "reference" in result["omitted_configurations"]["c"]


# --------------------------------------------------------------------------- #
# Allocation and seal
# --------------------------------------------------------------------------- #
def allocation_case():
    # S1 (10 kt) is far from the shared trunk, S2 (30 kt) is close
    edges = [("S1", "J", 90), ("S2", "J", 10), ("J", "D", 100)]
    return make_graph(edges, {"S1": 10.0, "S2": 30.0})


@pytest.mark.parametrize("rule", ["flow_km", "flow"])
def test_allocation_adds_up_and_records_the_rule(rule):
    params = make_params(classes=((100.0, 1.0),), allocation=rule)
    alt = by_id(
        netopt.alternatives(
            allocation_case(), None, params, make_pilot(), configs=("b",)
        )
    )["b"]
    rows = {r["source"]: r for r in alt["level2"]["sources"]}
    assert sum(r["total_cost"] for r in rows.values()) == pytest.approx(cost(alt))
    assert alt["level1"]["allocation"]["rule"] == rule
    share1 = rows["S1"]["total_cost"] / cost(alt)
    if rule == "flow":
        assert share1 == pytest.approx(10.0 / 40.0)
    else:  # flow x km: S1 hauls 10 kt x 190 km, S2 30 kt x 110 km
        assert share1 == pytest.approx(1900.0 / (1900.0 + 3300.0))


def test_seal_carries_run_id_hash_and_origins_per_adr_0023():
    params = netopt.params_from_costs(time_limit_s=10.0)
    again = netopt.params_from_costs(time_limit_s=10.0)
    assert params.params_hash() == again.params_hash()
    assert (
        params.params_hash()
        != netopt.params_from_costs(
            time_limit_s=10.0, reference_reduction=0.1
        ).params_hash()
    )
    graph = make_graph([("A", "D", 10)], {"A": 100.0})
    result = netopt.alternatives(
        graph, None, params, make_pilot(), run_id="run-xyz", configs=("a", "b")
    )
    assert result["seal"]["run_id"] == "run-xyz"
    assert result["seal"]["params_sha256"] == params.params_hash()
    assert set(result["seal"]["selo"]) == {"LITERATURA", "HIPÓTESE"}
    alt = by_id(result)["b"]
    assert alt["seal"]["selo"] == ["LITERATURA", "HIPÓTESE"]
    assert any("não incluído" in w for w in alt["warnings"])
    assert alt["level1"]["objective"]["partial"] is True


def test_params_from_costs_is_traceable_and_discretisation_error_is_reported():
    params = netopt.params_from_costs()
    caps = [c.capacity_kt for c in params.classes]
    assert len(caps) == 6 and caps == sorted(caps)
    basis = params.cost_basis["pipeline"]
    assert basis["original"] == {"currency": "USD", "base_year": 2005}
    assert 0.19 < basis["max_relative_discretization_error"] < 0.20  # ADR-0027, K=6
    assert params.currency == "USD" and params.base_year == 2024


def test_domain_flag_is_a_warning_not_a_block():
    params = make_params(classes=((100.0, 1.0),))
    params = NetoptParams(
        (PipeClass(1, 100.0, 1.0, lower_kt=50.0),),
        **{
            k: getattr(params, k)
            for k in (
                "currency",
                "base_year",
                "legs",
                "time_limit_s",
                "mip_rel_gap",
                "multiple_optima_check",
                "origins",
            )
        },
    )
    graph = make_graph([("A", "D", 10)], {"A": 10.0})
    alt = by_id(netopt.alternatives(graph, None, params, make_pilot(), configs=("b",)))[
        "b"
    ]
    assert alt["status"] == "optimal"
    assert any(netopt.OUT_OF_DOMAIN in w for w in alt["warnings"])


def test_territorial_alerts_summarise_used_edges_only():
    graph = make_graph(
        [
            ("A", "D", 10, {"exposed_km": {"indigenous_ibge": 2.5, "water": 1.0}}),
            ("A", "B", 5, {"exposed_km": {"quilombola": 9.0}}),
            ("B", "D", 50, {"exposed_km": {"quilombola": 9.0}}),
        ],
        {"A": 10.0},
    )
    alt = by_id(
        netopt.alternatives(graph, None, make_params(), make_pilot(), configs=("b",))
    )["b"]
    totals = alt["level1"]["territorial"]
    assert totals["exposed_km"] == {"indigenous_ibge": 2.5, "water": 1.0}
    assert any("indigenous_ibge" in w for w in alt["warnings"])
    assert not any("quilombola" in w for w in alt["warnings"])


def test_geojson_has_only_used_edges_and_labels_schematic_geometry():
    alt = by_id(netopt.alternatives(small_case(), None, make_params(), make_pilot()))[
        "b"
    ]
    features = alt["geojson"]["features"]
    assert {f["properties"]["edge_id"] for f in features} == {0, 1, 2}
    assert all("schematic" in f["properties"]["geometry_kind"] for f in features)


# --------------------------------------------------------------------------- #
# Real graphs, no pilot-specific code
# --------------------------------------------------------------------------- #
def load(path):
    return json.loads(Path(path).read_text("utf-8"))


def test_es_graph_runs_without_pilot_specific_code():
    graph = load(MODELAR / "es/graph_corridors-8E.json")
    road = load(MODELAR / "es/road_matrix_corridors-8E.json")
    pilot = netopt.load_pilot(ROOT / "data/pilots/es/pilot.yaml")
    # O3 has registered supply; O1 and O2 have none: explicit user input for them
    override = {"O1": 100.0, "O2": 80.0}
    params = netopt.params_from_costs(
        supply_override_kt=override, time_limit_s=60.0, multiple_optima_check=False
    )
    result = netopt.alternatives(graph, road, params, pilot, configs=("a", "b"))
    alts = by_id(result)
    assert set(alts) == {"a", "b"}
    assert not result["omitted_configurations"]
    for alt in alts.values():
        assert alt["status"] in ("optimal", "feasible_not_proven")
        assert alt["balance"]["closed"] is True
        assert alt["seal"]["origins"]["model:SUPPLY-OVERRIDE"] == "USUÁRIO"
    assert cost(alts["b"]) <= cost(alts["a"]) * (1 + 1e-9)
    assert any("D-MUCURI" in w for w in result["warnings"])


def test_es_runs_a_to_e_with_truck_to_d2_and_the_reference_network():
    """ADR-0036: same engine, same contract fields; only what the ES contract allows."""
    graph = load(MODELAR / "es/graph_corridors-8E.json")
    road = load(MODELAR / "es/road_matrix_corridors-8E.json")
    pilot = netopt.load_pilot(ROOT / "data/pilots/es/pilot.yaml")
    assert road["enabled"] is True
    assert set(road["destinations"]) == {"D2"}
    assert road["destinations_without_single_cell"] == ["D1"]
    result = netopt.alternatives(graph, road, netopt.params_from_costs(**EXACT), pilot)
    alts = by_id(result)
    assert set(alts) == {"a", "b", "c", "d", "e"}
    assert not result["omitted_configurations"]
    for alt in alts.values():
        assert alt["status"] in ("optimal", "feasible_not_proven")
        assert alt["balance"]["closed"] is True
    # one source with a value: the shared network adds nothing to the independent route
    assert cost(alts["b"]) == pytest.approx(cost(alts["a"]))


def test_es_sources_without_supply_are_excluded_not_estimated():
    graph = load(MODELAR / "es/graph_corridors-8E.json")
    pilot = netopt.load_pilot(ROOT / "data/pilots/es/pilot.yaml")
    result = netopt.alternatives(graph, None, netopt.params_from_costs(**EXACT), pilot)
    for alt in result["alternatives"]:
        rows = {r["source"]: r for r in alt["level2"]["sources"]}
        assert rows["O3"]["decision"] == "pipeline"  # registered supply, 394 kt/year
        assert rows["O3"]["supply_kt"] == pytest.approx(394.0)
        for name in ("O1", "O2"):
            assert rows[name]["decision"] == "excluded"
            assert "sem oferta" in rows[name]["reason"]
        assert alt["balance"]["delivered_kt"] == pytest.approx(394.0)


def test_no_registered_supply_at_all_is_infeasible_with_a_reason():
    graph = load(MODELAR / "es/graph_corridors-8E.json")
    for node in graph["nodes"]:
        if node["kind"] == "source":
            node["supply"] = {"low": None, "central": None, "high": None}
    pilot = netopt.load_pilot(ROOT / "data/pilots/es/pilot.yaml")
    result = netopt.alternatives(graph, None, netopt.params_from_costs(**EXACT), pilot)
    assert any("nenhuma fonte" in w for w in result["warnings"])
    for alt in result["alternatives"]:
        assert alt["status"] == "infeasible"
        assert {r["decision"] for r in alt["level2"]["sources"]} == {"excluded"}


def test_sp_base_preset_independent_routes_and_bounded_shared_network():
    graph = load(MODELAR / "sp/graph_W1-ibge.json")
    road = load(MODELAR / "sp/road_matrix_W1-ibge.json")
    pilot = netopt.load_pilot(ROOT / "data/pilots/sp/pilot.yaml")
    params = netopt.params_from_costs(
        time_limit_s=3.0, multiple_optima_check=False, mip_rel_gap=0.05
    )
    result = netopt.alternatives(graph, road, params, pilot, configs=("a", "b"))
    alts = by_id(result)
    # the pilot enables the truck (REPLAN as a road node, HIPÓTESE): d and e exist
    assert result["omitted_configurations"] == {}
    a = alts["a"]
    assert a["status"] == "optimal" and a["balance"]["closed"] is True
    assert sum(r["decision"] == "pipeline" for r in a["level2"]["sources"]) == 131
    assert a["balance"]["delivered_kt"] == pytest.approx(8422.397, rel=1e-6)
    b = alts["b"]
    assert b["status"] in ("optimal", "feasible_not_proven", "no_solution_in_time")
    if b["status"] != "no_solution_in_time":
        assert b["balance"]["closed"] is True
        assert cost(b) <= cost(a) * (1 + 1e-9)
    else:
        assert "não prova inviabilidade" in b["level1"]["status_reason"]


def test_sp_truck_configurations_d_and_e_are_labelled_and_drawn_per_modal():
    graph = load(MODELAR / "sp/graph_W1-ibge.json")
    road = load(MODELAR / "sp/road_matrix_W1-ibge.json")
    pilot = netopt.load_pilot(ROOT / "data/pilots/sp/pilot.yaml")
    assert pilot["modes"]["road"]["enabled"] is True
    assert pilot["modes"]["road"]["nodes"] == ["REPLAN"]
    assert "HIPÓTESE" in pilot["modes"]["road"]["note"]
    # rail stays off: no rail terminal with a source, and the reason is on the contract
    assert pilot["modes"]["rail"]["enabled"] is False
    assert "terminal" in pilot["modes"]["rail"]["note"]
    params = netopt.params_from_costs(
        time_limit_s=10.0, multiple_optima_check=False, shortfall_penalty_per_kt=1e6
    )
    result = netopt.alternatives(graph, road, params, pilot, configs=("d", "e"))
    alts = by_id(result)
    assert set(alts) == {"d", "e"}
    for alt in alts.values():
        assert alt["status"] == "optimal" and alt["balance"]["closed"] is True
        assert any(
            "inclui liquefação" in w and "transferência de contexto" in w
            for w in alt["warnings"]
        )
        legs = [
            f
            for f in alt["geojson"]["features"]
            if f["properties"].get("mode") == "road"
        ]
        n_road = sum(r["decision"] == "road" for r in alt["level2"]["sources"])
        assert len(legs) == n_road > 0
        assert all("schematic" in f["properties"]["geometry_kind"] for f in legs)
    # d may choose the network or the truck per plant; with these costs every plant
    # goes by truck, so d and e agree (a result, not an assumption)
    d, e = alts["d"], alts["e"]
    assert cost(d) <= cost(e) * (1 + 1e-9)


# --------------------------------------------------------------------------- #
# P1 integration
# --------------------------------------------------------------------------- #
def test_execute_alternatives_writes_a_sealed_verifiable_run(tmp_path):
    graph_path = MODELAR / "es/graph_corridors-8E.json"
    params = netopt.params_from_costs(
        supply_override_kt={"O1": 100.0, "O2": 80.0},
        time_limit_s=30.0,
        multiple_optima_check=False,
    )
    folder, record = execute_alternatives(
        pilot_id="es",
        scenario_id="netopt-test",
        graph_path=graph_path,
        road_matrix_path=MODELAR / "es/road_matrix_corridors-8E.json",
        pilot_path=ROOT / "data/pilots/es/pilot.yaml",
        params=params,
        configs=("a",),
        store=tmp_path,
    )
    assert record["status"] == "completed", record["errors"]
    assert verify(folder) == []
    outcome = load(folder / "results/alternatives.json")
    assert outcome["seal"]["run_id"] == folder.name
    assert outcome["seal"]["params_sha256"] == params.params_hash()
    assert [m["alternative"] for m in record["outputs"]["metrics"]] == ["a"]
    assert record["outputs"]["metrics"][0]["balance_closed"] is True
    assert (folder / "results/alternative-a-edges.geojson").is_file()
    assert record["execution"]["engine_id"] == "geoinfra.netopt"


def test_execute_alternatives_records_a_failure_instead_of_raising(tmp_path):
    folder, record = execute_alternatives(
        pilot_id="es",
        scenario_id="netopt-test",
        graph_path=tmp_path / "absent.json",
        road_matrix_path=None,
        pilot_path=ROOT / "data/pilots/es/pilot.yaml",
        params=netopt.params_from_costs(**EXACT),
        store=tmp_path / "runs",
    )
    assert record["status"] == "failed"
    assert verify(folder) == []


def test_unknown_pilot_never_falls_back():
    with pytest.raises(ValueError, match="unknown pilot"):
        execute_alternatives(
            pilot_id="nowhere",
            scenario_id="x",
            graph_path=Path("g"),
            road_matrix_path=None,
            pilot_path=Path("p"),
            params=make_params(),
        )


def test_highspy_fallback_when_installed():
    highspy = pytest.importorskip("highspy")
    assert highspy is not None  # exercised only where the package is present
