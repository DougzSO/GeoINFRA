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


def network_case():
    """Ramais S1->J (10 km) and S2->J (60 km), trunk J->D on the right of way, and a
    direct S1-D edge that is not part of the reference network (ADR-0034)."""
    edges = [
        ("S1", "J", 10),
        ("S2", "J", 60),
        ("J", "D", 100, {"reference": ["TRUNK"]}),
        ("S1", "D", 120),
    ]
    graph = make_graph(edges, {"S1": 40.0, "S2": 40.0})
    graph["reference_network"] = {
        "node_spacing_km": 10.0,
        "branches": [
            {"source": "S1", "entry": "J", "km": 10.0, "edges": [0]},
            {"source": "S2", "entry": "J", "km": 60.0, "edges": [1]},
        ],
        "links": [],
        "trunks": [],
        "unreached_sources": [],
    }  # fmt: skip
    return graph


def test_c_uses_ramais_and_trunk_only_and_ramais_are_one_way() -> None:
    graph = network_case()
    alts = by_id(netopt.alternatives(graph, None, make_params(), make_pilot()))
    c = alts["c"]
    assert c["status"] == "optimal"
    assert c["solver"]["candidate_edges"] == 3  # ramais + trunk, not the S1-D edge
    assert c["name"].endswith("(ramais até a faixa)")
    assert c["level1"]["pipeline_km_trunk"] == pytest.approx(100.0)
    assert c["level1"]["pipeline_km_branch"] == pytest.approx(70.0)
    assert any("rede de referência" in w for w in c["warnings"])


def test_max_branch_km_leaves_out_far_sources_with_a_reason() -> None:
    graph = network_case()
    params = make_params(max_branch_km=30.0, shortfall_penalty_per_kt=1e6)
    c = by_id(netopt.alternatives(graph, None, params, make_pilot()))["c"]
    assert c["status"] == "optimal"
    assert c["level1"]["delivered_kt_per_year"] == pytest.approx(40.0)
    assert c["level1"]["pipeline_km_branch"] == pytest.approx(10.0)
    assert "excede o limite de 30" in json.dumps(c, ensure_ascii=False)
    with pytest.raises(netopt.NetoptError):
        make_params(max_branch_km=-1.0)


def test_es_graph_has_a_reference_network_along_the_declared_gas_lines() -> None:
    """ADR-0036: ramais to the 8A gas lines, trunk along them, anchored at D2."""
    graph = json.loads(
        (ROOT / "site/static/data/modelar/es/graph_corridors-8E.json").read_text(
            "utf-8"
        )
    )
    block = graph["reference_network"]
    assert [t["reference"] for t in block["trunks"]] == ["ES-GAS-8A"]
    assert block["trunks"][0]["anchor"] == "D2"
    assert block["trunks"][0]["unreached_cells"] == 0
    assert {b["source"] for b in block["branches"]} == {"O1", "O2", "O3"}
    assert block["unreached_sources"] == []
    assert any(e.get("reference") for e in graph["edges"])
    # the km-equivalent is not reported: 11 scenarios have 11 different surfaces
    assert all(e["km_eq"] is None for e in graph["edges"])


def _portal_run(preset: str, **options):
    graph = json.loads((PORTAL / f"graph_{preset}.json").read_text("utf-8"))
    pilot = (ROOT / "site/static/modelar/engine/pilots/sp.json").read_text("utf-8")
    return by_id(engine.run(pilot, graph, None, options, ["a", "b", "c"]))


def test_sp_base_preset_solves_b_and_c_to_optimality() -> None:
    alts = _portal_run("W1-ibge")
    # ADR-0028: b is the fast result. ADR-0034: c is a larger MILP; only optimality,
    # balance and a loose bound are asserted (the measured time is in the ADR).
    assert alts["b"]["solver"]["seconds"] < 2.0
    assert alts["c"]["solver"]["seconds"] < 60.0
    for config in ("b", "c"):
        assert alts[config]["status"] == "optimal", config
        assert alts[config]["balance"]["closed"] is True
        assert alts[config]["level1"]["delivered_kt_per_year"] == pytest.approx(
            alts["a"]["level1"]["delivered_kt_per_year"]
        )
    # one shared network instead of independent routes
    assert alts["b"]["level1"]["pipeline_km"] < alts["a"]["level1"]["pipeline_km"] / 3


def test_sp_graphs_mark_the_reference_edges() -> None:
    graph = json.loads((PORTAL / "graph_W1-ibge.json").read_text("utf-8"))
    ref = [e for e in graph["edges"] if e.get("reference")]
    assert ref and {r for e in ref for r in e["reference"]} == {"OSBRA", "GASBOL"}


def test_sp_graphs_carry_the_reference_network_with_every_source_branched() -> None:
    graph = json.loads((PORTAL / "graph_W1-ibge.json").read_text("utf-8"))
    net = graph["reference_network"]
    sources = {n["id"] for n in graph["nodes"] if n["kind"] == "source"}
    assert {b["source"] for b in net["branches"]} == sources
    assert not net["unreached_sources"]
    assert net["node_spacing_km"] > 0
    link_edges = [e for link in net["links"] for e in link["edges"]]
    assert len(link_edges) == len(set(link_edges))  # links do not share edges


def test_c_follows_the_right_of_way_for_most_of_the_trunk() -> None:
    graph = json.loads((PORTAL / "graph_W1-ibge.json").read_text("utf-8"))
    ref_km = sum(e["km"] for e in graph["edges"] if e.get("reference"))
    alt = _portal_run("W1-ibge")["c"]
    assert alt["status"] == "optimal"
    used = alt["level1"]["pipeline_km_trunk"]
    assert used > 0.5 * ref_km


def test_branch_limit_excludes_far_sources() -> None:
    alts = _portal_run("W1-ibge", max_branch_km=100)
    c = alts["c"]
    assert c["status"] == "optimal"
    assert c["balance"]["closed"] is True
    # sources whose ramal exceeds the limit are out of the network, not silently kept
    assert (
        c["level1"]["delivered_kt_per_year"]
        < (alts["a"]["level1"]["delivered_kt_per_year"])
    )


def test_reference_reduction_lowers_the_trunk_cost_only_in_c() -> None:
    base = _portal_run("W1-ibge")
    cut = _portal_run("W1-ibge", reference_reduction=0.3)
    cost = lambda a: a["level1"]["objective"]["total"]  # noqa: E731
    assert cost(cut["b"]) == pytest.approx(cost(base["b"]))
    assert cost(cut["c"]) <= cost(base["c"]) + 1e-6
    assert any(netopt.REFERENCE_ALERT in w for w in cut["c"]["warnings"])


# --------------------------------------------------------------------------- #
# One skeleton for every status: a missing key never breaks a reader
# --------------------------------------------------------------------------- #
def _skeleton(value, path=""):
    """Dotted key paths of the fixed part of an alternative (not the row lists)."""
    keys: set[str] = set()
    if isinstance(value, dict) and path not in ("seal.origins", "level1.decisions"):
        for key, inner in value.items():
            keys.add(f"{path}.{key}" if path else key)
            keys |= _skeleton(inner, f"{path}.{key}" if path else key)
    return keys


FIXED = ("level1", "balance")


def _fixed(alt):
    return {k for k in _skeleton({n: alt[n] for n in FIXED}) if not _variable(k)}


def _variable(key: str) -> bool:
    """Keys that are labels of the data (classes, categories, destinations)."""
    return key.split(".")[-2:-1] in (
        ["pipeline_km_by_class"],
        ["exposed_km"],
        ["crossings"],
    ) or ("delivered_by_destination_kt." in key)


def _statuses(monkeypatch):
    """One alternative ``b`` per status; the time-limit ones fake HiGHS' answer."""
    import types

    out = {}
    graph = routed_case()
    out["optimal"] = by_id(
        netopt.alternatives(graph, None, make_params(), make_pilot())
    )["b"]
    out["infeasible"] = by_id(
        netopt.alternatives(graph, None, make_params(target_kt=1e6), make_pilot())
    )["b"]
    real = netopt.milp

    def fake(status, keep_x):
        def run(*args, **kwargs):
            result = real(*args, **kwargs)
            return types.SimpleNamespace(
                status=status,
                x=result.x if keep_x else None,
                fun=result.fun if keep_x else None,
                mip_gap=0.04,
                message="time limit",
            )

        return run

    for name, keep in (("feasible_not_proven", True), ("no_solution_in_time", False)):
        monkeypatch.setattr(netopt, "milp", fake(1, keep))
        out[name] = by_id(
            netopt.alternatives(
                graph, None, make_params(multiple_optima_check=False), make_pilot()
            )
        )["b"]
    monkeypatch.setattr(netopt, "milp", real)
    return out


def test_every_status_returns_the_same_skeleton_with_null_figures(monkeypatch) -> None:
    alts = _statuses(monkeypatch)
    assert {k: v["status"] for k, v in alts.items()} == {k: k for k in alts}
    reference = _fixed(alts["optimal"])
    assert "level1.objective.total" in reference and "balance.delivered_kt" in reference
    for status, alt in alts.items():
        missing = reference - _fixed(alt)
        assert not missing, (status, sorted(missing))
        for key in (
            "level1",
            "level2",
            "balance",
            "geojson",
            "solver",
            "seal",
            "warnings",
        ):
            assert key in alt, (status, key)
    for status in ("infeasible", "no_solution_in_time"):
        level1 = alts[status]["level1"]
        assert level1["status_reason"]
        assert level1["objective"]["total"] is None
        assert level1["pipeline_km"] is None and level1["delivered_kt_per_year"] is None
        assert alts[status]["balance"]["delivered_kt"] is None
        assert alts[status]["level2"]["edges"] == []
    assert alts["optimal"]["level1"]["status_reason"] is None
    assert alts["feasible_not_proven"]["level1"]["objective"]["total"] is not None


def test_the_portal_default_penalty_is_declared_a_hypothesis_and_mirrored_in_js() -> (
    None
):
    import re

    js = (ROOT / "site/static/js/modelar-dynamic-core.js").read_text(encoding="utf-8")
    match = re.search(r"DEFAULT_SHORTFALL_PENALTY = ([\d_]+);", js)
    assert match and float(match.group(1)) == netopt.DEFAULT_SHORTFALL_PENALTY_PER_KT
    default = netopt.NetoptParams(
        classes=make_params().classes,
        shortfall_penalty_per_kt=netopt.DEFAULT_SHORTFALL_PENALTY_PER_KT,
    )
    assert default.model_origins()["SHORTFALL-PENALTY"] == "HIPÓTESE"
    edited = netopt.NetoptParams(
        classes=make_params().classes, shortfall_penalty_per_kt=5.0
    )
    assert edited.model_origins()["SHORTFALL-PENALTY"] == "USUÁRIO"
    # with the default, a delivery that does not fit is a result, not infeasible
    result = netopt.alternatives(
        routed_case(),
        None,
        make_params(shortfall_penalty_per_kt=netopt.DEFAULT_SHORTFALL_PENALTY_PER_KT),
        make_pilot(),
    )
    assert {a["status"] for a in result["alternatives"]} == {"optimal"}


def test_scope_is_declared_and_liquefaction_moves_between_lists() -> None:
    on = netopt.mode_scope(True)
    off = netopt.mode_scope(False)
    assert "liquefação" in on["road"]["included"]
    assert "liquefação" in off["road"]["missing"]
    both = netopt.scope_comparison(on, ["pipeline", "road"])
    assert both["declared"]
    assert any(i.startswith("compressão") for i in both["not_equivalent"])
    assert not any(i.startswith("condicionamento") for i in both["not_equivalent"])
    assert not netopt.scope_comparison({"road": on["road"]}, ["pipeline", "road"])[
        "declared"
    ]


def test_liquefaction_is_a_fixed_cost_per_tonne_of_the_truck_only() -> None:
    on = netopt.params_from_costs()
    off = netopt.params_from_costs(include_liquefaction=False)
    per_t = on.cost_basis["liquefaction"]["value_per_t"]
    assert on.legs["road"].handling_per_kt == pytest.approx(per_t * 1000)
    assert off.legs["road"].handling_per_kt == 0
    assert on.legs["rail"] == off.legs["rail"]
    assert on.classes == off.classes
    assert "LIQ-ZEP" in on.origins["road"] and "LIQ-ZEP" not in off.origins["road"]
