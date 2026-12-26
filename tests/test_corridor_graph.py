"""Corridor graph: engine rules and the builder run for SP and ES."""

import csv
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from geoinfra import corridor_graph as cg
from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
SP_LOCAL = [
    ROOT / "data/processed/pilot_sp/grid500/transport.npz",
    ROOT / "data/supply/sp2/alternatives/alt-sp2-v3-W1-131src/route_cells.npz",
]


def _builder():
    pytest.importorskip("pyproj")  # the builder reprojects; the CI has no geo extra
    spec = importlib.util.spec_from_file_location(
        "build_corridor_graph", ROOT / "scripts/build_corridor_graph.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _route(name, source, vertices, km=1.0, cost=2.0, ref=None):
    n = len(vertices) - 1
    return cg.Route(
        name,
        source,
        "D",
        "R0",
        vertices,
        np.full(n, km),
        np.full(n, cost),
        {"crossings_river": np.zeros(n)},
        ref,
    )


def test_junction_and_edges_from_shared_vertices() -> None:
    # A-1-2-3-D and B-4-2-3-D share 2-3-D; vertex 2 is the junction
    routes = [
        _route("a", "A", ["A", 1, 2, 3, "D"], ref=8.0),
        _route("b", "B", ["B", 4, 2, 3, "D"], ref=8.0),
    ]
    graph = cg.build_graph(routes)
    kinds = {n: d["kind"] for n, d in graph.nodes.items()}
    assert sorted(kinds.values()) == ["destination", "junction", "source", "source"]
    assert len(graph.edges) == 3
    assert sum(e.km for e in graph.edges) == pytest.approx(
        6.0
    )  # 4 + 2 steps; shared part once
    assert cg.isolated_nodes(graph) == []
    assert cg.coverage(graph)["sources_reaching_a_destination"] == 2
    assert cg.reference_check(graph)["max_relative_deviation"] == pytest.approx(0.0)


def test_proximity_never_connects_routes() -> None:
    # two routes whose vertices are different (even if "close") stay disconnected
    routes = [_route("a", "A", ["A", 1, "D"]), _route("b", "B", ["B", 2, "D2"])]
    routes[1].destination_id = "D2"
    graph = cg.build_graph(routes)
    assert cg.coverage(graph)["sources_reaching_a_destination"] == 2
    costs = cg.shortest_costs(graph, "A")
    assert "B" not in costs and "D2" not in costs


def test_conflicting_step_values_are_rejected() -> None:
    a = _route("a", "A", ["A", 1, "D"], cost=2.0)
    b = _route("b", "B", ["B", 1, "D"], cost=3.0)
    with pytest.raises(ValueError):
        cg.build_graph([a, b])


def test_reference_entry_only_from_computed_routes() -> None:
    routes = [_route("a", "A", ["A", 1, 2, 3, "D"])]
    graph = cg.build_graph(routes, {"PIPE": {2, 3}})
    entries = [d for d in graph.nodes.values() if d["kind"] == "reference_entry"]
    assert len(entries) == 2  # where the route enters and leaves the pipeline
    assert all(e["reference"] == ["PIPE"] for e in entries)


def test_road_distances_declares_access() -> None:
    road = np.zeros((10, 10), bool)
    road[5, :] = True  # a road along row 5
    out = cg.road_distances(road, 1.0, {"S": (2, 1)}, {"D": (5, 9)})
    entry = out["entries"][0]
    assert entry["road_km"] == pytest.approx(8.0)
    assert entry["access_off_road_km_source"] == pytest.approx(3.0)
    assert entry["total_km"] == pytest.approx(11.0)


def test_simplify_keeps_ends_and_tolerance() -> None:
    line = np.array([[0, 0], [50, 5], [100, 0], [100, 100.0]])
    out = cg.simplify_line(line, 10.0)
    assert (out[0] == line[0]).all() and (out[-1] == line[-1]).all()
    assert len(out) == 3


# --------------------------------------------------------------------------- #
# Builder: same script for both pilots
# --------------------------------------------------------------------------- #
def _check_outputs(out: Path, pilot: str, preset: str) -> tuple[dict, dict]:
    manifest = json.loads((out / pilot / f"manifest_{preset}.json").read_text("utf-8"))
    graph = json.loads((out / pilot / f"graph_{preset}.json").read_text("utf-8"))
    assert manifest["isolated_nodes"] == []
    cover = manifest["coverage"]
    assert cover["sources_reaching_a_destination"] == cover["sources_in_graph"]
    assert manifest["reference_check"]["max_relative_deviation"] <= 0.01
    for name, digest in manifest["outputs_sha256"].items():
        import hashlib

        assert hashlib.sha256((out / pilot / name).read_bytes()).hexdigest() == digest
    return manifest, graph


@pytest.mark.skipif(
    not data_path("data/raw/ipr_ccus").is_dir(), reason="local raw data are not in Git"
)
def test_es_graph_built_by_the_same_script(tmp_path: Path) -> None:
    builder = _builder()
    builder.build("es", "corridors-8E", tmp_path)
    manifest, graph = _check_outputs(tmp_path, "es", "corridors-8E")
    assert manifest["route_kind"] == "cells"
    assert manifest["coverage"]["sources_in_graph"] == 3
    # ADR-0036: surfaces differ per scenario, so no step carries a km-equivalent
    assert all(e["km_eq"] is None for e in graph["edges"])
    edges_with_routes = [e for e in graph["edges"] if e["routes"]]
    assert all("exposed_km" in e for e in edges_with_routes)
    assert {t["reference"] for t in graph["reference_network"]["trunks"]} == {
        "ES-GAS-8A"
    }
    road = json.loads(
        (tmp_path / "es/road_matrix_corridors-8E.json").read_text("utf-8")
    )
    assert road["enabled"] is True and road["entries"]
    assert road["destinations_without_single_cell"] == ["D1"]


def test_builder_has_no_pilot_specific_code() -> None:
    text = (ROOT / "scripts/build_corridor_graph.py").read_text("utf-8").lower()
    for token in ("espirito", "espírito", "replan", "'es'", '"es"', "'sp'", '"sp"'):
        assert token not in text


@pytest.mark.skipif(
    not all(p.exists() for p in SP_LOCAL), reason="local SP inputs absent"
)
def test_sp_base_graph(tmp_path: Path) -> None:
    builder = _builder()
    builder.build("sp", "W1-ibge", tmp_path)
    manifest, graph = _check_outputs(tmp_path, "sp", "W1-ibge")
    assert (tmp_path / "sp/graph_W1-ibge.json").stat().st_size < 5_000_000
    assert manifest["coverage"]["sources_reaching_a_destination"] == 131
    assert manifest["coverage"]["expected_sources"] == 131
    # exposures agree with the catalogue of the run (layers with a public equivalent)
    catalogue = {}
    base = ROOT / "data/supply/sp2/alternatives/alt-sp2-v3-W1-131src/catalogue.csv"
    with base.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            catalogue[row["route_id"].split("|", 1)[1]] = row
    edges = graph["edges"]
    checked = 0
    for route in graph["routes"][:60]:
        row = catalogue[route["id"]]
        totals = {"apa": 0.0, "urban": 0.0, "quilombola": 0.0, "river": 0}
        for code in route["edges"]:
            e = edges[code if code >= 0 else -code - 1]
            totals["apa"] += e["exposed_km"]["apa"]
            totals["urban"] += e["exposed_km"]["urban"]
            totals["quilombola"] += e["exposed_km"]["quilombola"]
            totals["river"] += e["crossings"]["river"]
        assert totals["apa"] == pytest.approx(
            float(row["exposed_km_apa_cover"]), abs=0.05
        )
        assert totals["urban"] == pytest.approx(
            float(row["exposed_km_urban_cover"]), abs=0.05
        )
        assert totals["quilombola"] == pytest.approx(
            float(row["exposed_km_quilombola"]), abs=0.05
        )
        assert totals["river"] == int(row["river_crossing_steps"])
        assert route["km"] == pytest.approx(float(row["length_km"]), abs=0.01)
        checked += 1
    assert checked == 60
    road = json.loads((tmp_path / "sp/road_matrix_W1-ibge.json").read_text("utf-8"))
    assert road["enabled"] is True and len(road["entries"]) == 131
    forbidden = ("cave", "cavid", "sitio", "palaeo", "forest", "landslide", "cpla")
    text = json.dumps(graph).lower()
    assert not any(word in text for word in forbidden)


def test_p_cpla_is_not_built() -> None:
    import yaml

    doc = yaml.safe_load((ROOT / "data/pilots/sp/pilot.yaml").read_text("utf-8"))
    preset = next(p for p in doc["spatial_presets"] if p["name"] == "P-cpla")
    assert preset["portal_graph"] is False
    with pytest.raises(SystemExit):
        _builder().build("sp", "P-cpla", Path("."))


def test_edge_reference_marks_only_chains_wholly_on_the_right_of_way() -> None:
    # A-1-2-3-4-D: the route runs along PIPE on vertices 2, 3 and 4 only
    routes = [_route("a", "A", ["A", 1, 2, 3, 4, "D"])]
    graph = cg.build_graph(routes, {"PIPE": {2, 3, 4}})
    along = [e for e in graph.edges if e.reference]
    assert [e.reference for e in along] == [["PIPE"]]
    assert along[0].vertices == [2, 3, 4]
    assert sum(1 for e in graph.edges if not e.reference) == len(graph.edges) - 1
    assert all(e.reference == [] for e in cg.build_graph(routes).edges)


def test_edge_reference_needs_both_ends_of_every_step() -> None:
    # vertex 3 is off the right of way: no chain is wholly on it
    routes = [_route("a", "A", ["A", 1, 2, 3, 4, "D"])]
    graph = cg.build_graph(routes, {"PIPE": {2, 4}})
    assert [e.reference for e in graph.edges] == [[]] * len(graph.edges)


# --- reference network (ADR-0034) -------------------------------------------------
def test_nearest_cell_and_trunk_tree_follow_the_right_of_way() -> None:
    cols = 10
    faixa = {0, 1, 2, 3, 4, 5}  # one row of six cells
    assert cg.nearest_cell(faixa, 9 * cols + 4, cols) == 4
    parent, dist = cg.trunk_tree(faixa, cols, 0, 0.5)
    assert parent == {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}
    assert dist[5] == pytest.approx(2.5)
    assert cg.trunk_paths(parent, 0) == [[5, 4, 3, 2, 1, 0]]
    # a cell outside the set is not an anchor; unreachable cells are left out
    with pytest.raises(ValueError):
        cg.trunk_tree(faixa, cols, 7, 0.5)
    parent, _ = cg.trunk_tree(faixa | {50}, cols, 0, 0.5)
    assert 50 not in parent


def test_trunk_marks_every_n_km() -> None:
    parent = {i: i - 1 for i in range(1, 11)}
    dist = {i: i * 1.0 for i in range(11)}
    assert cg.trunk_marks(parent, dist, 5.0) == {5, 10}
    with pytest.raises(ValueError):
        cg.trunk_marks(parent, dist, 0.0)


def test_extra_paths_become_edges_but_are_not_routes() -> None:
    route = _route("a", "A", ["A", 1, 2, "D"])
    ramal = cg.Route(
        "ramal-B", "B", "D", "R0", ["B", 5, 2], np.full(2, 1.0), np.full(2, 2.0),
        {"crossings_river": np.zeros(2)}, None, "ramal",
    )  # fmt: skip
    graph = cg.build_graph([route], extra=[ramal], marks={5})
    assert [r.route_id for r in graph.routes] == ["a"]
    assert len(graph.extra_edges) == 1 and graph.extra_edges[0]
    edges = {e.edge_id: e for e in graph.edges}
    ramal_edges = [edges[i if i >= 0 else -i - 1] for i in graph.extra_edges[0]]
    assert sum(e.km for e in ramal_edges) == pytest.approx(2.0)
    assert all(e.routes == [] for e in ramal_edges)  # an extra path is no route user
    assert any(n["kind"] == "trunk_mark" for n in graph.nodes.values())
