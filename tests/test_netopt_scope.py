"""Candidate edges of the network configurations (ADR-0028): reference routes vs all."""

import json
from pathlib import Path

import pytest
from tests.test_netopt import by_id, make_graph, make_params, make_pilot

from geoinfra import engine, netopt

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / "site" / "static" / "data" / "modelar" / "sp"


def routed_case():
    """S1, S2 -> J -> D by R0; a cheaper-looking detour P1 exists for S2."""
    edges = [
        ("S1", "J", 10),
        ("S2", "J", 10),
        ("J", "D", 100, {"reference": ["TRUNK"]}),
        ("S2", "X", 5),
        ("X", "D", 20),
    ]
    graph = make_graph(edges, {"S1": 40.0, "S2": 40.0})
    # signed edge ids as written by the graph builder
    graph["routes"] = [
        {"id": "S1|R0", "source": "S1", "alternative": "R0", "edges": [0, 2]},
        {"id": "S2|R0", "source": "S2", "alternative": "R0", "edges": [1, 2]},
        {"id": "S2|P1", "source": "S2", "alternative": "P1", "edges": [3, 4]},
    ]
    return graph


def test_reference_routes_scope_offers_only_the_r0_edges() -> None:
    graph = routed_case()
    on = by_id(netopt.alternatives(graph, None, make_params(), make_pilot()))
    assert on["b"]["solver"]["candidate_edges"] == 3  # edges 0, 1, 2
    assert on["b"]["solver"]["network_scope"] == "reference_routes"
    assert on["b"]["name"].endswith("(rotas de referência)")
    assert any("rotas de referência" in w for w in on["b"]["warnings"])
    full = by_id(
        netopt.alternatives(
            graph, None, make_params(network_scope="all_routes"), make_pilot()
        )
    )
    assert full["b"]["solver"]["candidate_edges"] == 5
    assert full["b"]["solver"]["network_scope"] == "all_routes"
    assert full["b"]["name"].endswith("(todas as rotas)")
    # the full model can only be as good as the restricted one
    assert full["b"]["level1"]["objective"]["total"] <= (
        on["b"]["level1"]["objective"]["total"] + 1e-9
    )


def test_trunk_configuration_adds_the_reference_edges_and_reports_trunk_km() -> None:
    graph = routed_case()
    alts = by_id(netopt.alternatives(graph, None, make_params(), make_pilot()))
    assert alts["c"]["solver"]["candidate_edges"] == 3
    level1 = alts["c"]["level1"]
    assert level1["pipeline_km_trunk"] == pytest.approx(100.0)
    assert level1["pipeline_km_trunk"] + level1["pipeline_km_branch"] == pytest.approx(
        level1["pipeline_km"]
    )
    assert level1["objective"]["kind"] == "annualized"
    # independent routes report it too; here both shortest paths avoid the trunk edge
    assert alts["a"]["level1"]["pipeline_km_trunk"] == pytest.approx(0.0)


def test_graph_without_r0_routes_keeps_every_edge() -> None:
    graph = routed_case()
    graph["routes"] = []
    alts = by_id(netopt.alternatives(graph, None, make_params(), make_pilot()))
    assert alts["b"]["solver"]["candidate_edges"] == 5
    assert alts["b"]["solver"]["network_scope"] == "all_routes"


def test_unknown_scope_is_refused() -> None:
    with pytest.raises(netopt.NetoptError):
        make_params(network_scope="everything")
    assert "network_scope" in engine.MODEL_OPTIONS


def _portal_run(preset: str, **options):
    graph = json.loads((PORTAL / f"graph_{preset}.json").read_text("utf-8"))
    pilot = (ROOT / "site/static/modelar/engine/pilots/sp.json").read_text("utf-8")
    return by_id(engine.run(pilot, graph, None, options, ["a", "b", "c"]))


def test_sp_base_preset_solves_b_and_c_to_optimality_in_under_two_seconds() -> None:
    alts = _portal_run("W1-ibge")
    for config in ("b", "c"):
        assert alts[config]["status"] == "optimal", config
        assert alts[config]["solver"]["seconds"] < 2.0
        assert alts[config]["balance"]["closed"] is True
        assert alts[config]["level1"]["delivered_kt_per_year"] == pytest.approx(
            alts["a"]["level1"]["delivered_kt_per_year"]
        )
    # one shared network instead of independent routes
    assert alts["b"]["level1"]["pipeline_km"] < alts["a"]["level1"]["pipeline_km"] / 3
    assert alts["c"]["level1"]["objective"]["total"] <= (
        alts["b"]["level1"]["objective"]["total"] + 1e-6
    )


def test_sp_graphs_mark_the_reference_edges() -> None:
    graph = json.loads((PORTAL / "graph_W1-ibge.json").read_text("utf-8"))
    ref = [e for e in graph["edges"] if e.get("reference")]
    assert ref and {r for e in ref for r in e["reference"]} == {"OSBRA", "GASBOL"}


def test_reference_reduction_lowers_the_trunk_cost_only_in_c() -> None:
    base = _portal_run("W1-ibge")
    cut = _portal_run("W1-ibge", reference_reduction=0.3)
    cost = lambda a: a["level1"]["objective"]["total"]  # noqa: E731
    assert cost(cut["b"]) == pytest.approx(cost(base["b"]))
    assert cost(cut["c"]) <= cost(base["c"]) + 1e-6
    assert any(netopt.REFERENCE_ALERT in w for w in cut["c"]["warnings"])
