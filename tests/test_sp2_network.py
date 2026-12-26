"""SP-2.3 network structure: nodes by cell, segments, flows, lengths and manifests."""

import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from geoinfra.paths import data_path

pytest.importorskip("geopandas")
pytest.importorskip("pyproj")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
SPEC = importlib.util.spec_from_file_location(
    "build_sp2_network", ROOT / "scripts/build_sp2_network.py"
)
net = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(net)

LOCAL_READY = (
    all((net.LOCAL / f"{f}.npz").exists() for f in net.NPZ_FILES)
    and (net.SP2 / "balance_by_plant.csv").exists()
)
needs_data = pytest.mark.skipif(
    not LOCAL_READY, reason="SP-1b local arrays or SP-2.2 tables not present"
)
OUT_READY = (net.OUT / "network_manifest.json").exists()
needs_outputs = pytest.mark.skipif(
    not OUT_READY, reason="run scripts/build_sp2_network.py first"
)


@pytest.fixture(scope="module")
def built() -> dict:
    return net.build(write=False)


def read(name: str) -> list[dict]:
    with (net.OUT / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# ------------------------------------------------------------ synthetic tree

# 5x5 grid, cells numbered row * 5 + col. Root 0 = (0,0).
#   0 - 1 - 2   source A at 2
#   |   \
#   5    7      source C at 7 (diagonal step from 1)
#   |
#   10          source B at 10
TOY_PAIRS = np.array([[0, 1], [1, 2], [1, 7], [0, 5], [5, 10]], np.int64)


def toy_stub() -> SimpleNamespace:
    grid = {"x0": 0.0, "y0": 2500.0, "cell": 500.0, "crs": "+units=m"}
    return SimpleNamespace(grid=grid, domain=np.ones((5, 5), bool), shape=(5, 5))


def toy_nodes() -> dict:
    supply = {2: 10.0, 10: 5.0, 7: 3.0}
    members = [
        {
            "facility_id": f"F{cell}",
            "node_id": f"N{cell}",
            "cell": cell,
            "supply_status": "estimate",
            "annual_central_kt": str(kt),
        }
        for cell, kt in supply.items()
    ]
    nodes = []
    for cell, kt in supply.items():
        row = {
            "node_id": f"N{cell}",
            "kind": "supply",
            "cell": cell,
            "n_members_with_estimate": 1,
        }
        for s in net.SCENARIOS:
            row[f"annual_{s}_kt"] = kt
            row[f"july_{s}_kt_per_month"] = kt * 0.1
        nodes.append(row)
    return {"members": members, "nodes": nodes, "replan_cell": 0}


def toy_network():
    stub, nodes = toy_stub(), toy_nodes()
    network = net.build_network("toy", TOY_PAIRS, stub, nodes)
    acc = net.accumulate(network, nodes)
    reqs = net.segment_requirements(network, acc, nodes)
    return stub, nodes, network, acc, reqs


def test_toy_segments_junction_and_physical_lengths() -> None:
    _, _, network, _, _ = toy_network()
    assert network["junctions"] == 1
    assert len(network["segments"]) == 4
    lengths = sorted(s["length_km"] for s in network["segment_rows"])
    assert lengths == pytest.approx([0.5, 0.5, 0.7071, 1.0], abs=1e-4)
    steps = {e["step"] for e in network["edge_rows"]}
    assert steps == {"orthogonal", "diagonal"}
    diag = [e for e in network["edge_rows"] if e["step"] == "diagonal"]
    assert [e["length_km"] for e in diag] == [pytest.approx(0.7071, abs=1e-4)]


def test_toy_every_edge_traces_to_one_segment() -> None:
    _, _, network, _, _ = toy_network()
    segment_ids = {s["segment_id"] for s in network["segment_rows"]}
    assert {e["segment_id"] for e in network["edge_rows"]} == segment_ids
    assert sum(s["n_steps"] for s in network["segment_rows"]) == len(
        network["edge_rows"]
    )


def test_toy_required_flow_conserves_mass_and_is_not_a_capacity() -> None:
    _, nodes, _, acc, reqs = toy_network()
    assert acc["flow"][0][1] == pytest.approx(18.0)
    by_up = {r["upstream_cell"]: r for r in reqs}
    assert by_up[2]["req_annual_central_kt"] == pytest.approx(10.0)
    assert by_up[7]["req_annual_central_kt"] == pytest.approx(3.0)
    assert by_up[1]["req_annual_central_kt"] == pytest.approx(13.0)
    assert by_up[10]["req_annual_central_kt"] == pytest.approx(5.0)
    roots = [r for r in reqs if r["reaches_replan_directly"]]
    assert sum(r["req_annual_central_kt"] for r in roots) == pytest.approx(18.0)
    assert all("not a capacity" in r["note"] for r in reqs)
    assert not any("capacity_" in k for k in reqs[0])
    del nodes


def test_toy_july_mean_rate_uses_31_days() -> None:
    _, _, _, _, reqs = toy_network()
    top = next(r for r in reqs if r["upstream_cell"] == 1)
    assert top["req_july_central_kt_per_month"] == pytest.approx(1.3)
    assert top["req_july_central_mean_t_per_d"] == pytest.approx(
        1.3 * 1000 / 31, abs=1e-3
    )


def test_toy_participation_shares_add_to_one_per_segment() -> None:
    _, nodes, network, _, _ = toy_network()
    rows = net.participation(network, nodes)
    totals: dict[str, float] = {}
    for row in rows:
        totals[row["segment_id"]] = (
            totals.get(row["segment_id"], 0.0) + row["share_of_segment"]
        )
    assert all(v == pytest.approx(1.0, abs=2e-4) for v in totals.values())
    trunk = [r for r in rows if r["segment_total_central_kt"] == 13.0]
    assert {r["facility_id"] for r in trunk} == {"F2", "F7"}


def test_toy_paths_reach_replan_and_haul_distance() -> None:
    _, nodes, network, _, _ = toy_network()
    paths = {p["facility_id"]: p for p in net.facility_paths(network, nodes)}
    assert paths["F2"]["path_km_to_replan"] == pytest.approx(1.0)
    assert paths["F7"]["path_km_to_replan"] == pytest.approx(0.5 + 0.7071, abs=0.01)
    assert paths["F10"]["path_km_to_replan"] == pytest.approx(1.0)
    assert paths["F10"]["n_segments"] == 1


def test_topology_detects_cycle_and_disconnection() -> None:
    cells = {2, 10, 7}
    tree = net.topology(TOY_PAIRS, cells, 0)
    assert tree["is_tree"] and tree["units_present"] == 3 and tree["replan_present"]
    cycle = np.vstack([TOY_PAIRS, [[2, 7]]])
    assert not net.topology(cycle, cells, 0)["is_tree"]
    split = np.array([[0, 1], [1, 2], [10, 15]], np.int64)
    result = net.topology(split, cells, 0)
    assert not result["is_tree"] and result["n_components"] == 2
    assert result["units_present"] == 2


def test_rooting_rejects_a_cycle() -> None:
    cycle = np.vstack([TOY_PAIRS, [[2, 7]]])
    with pytest.raises(ValueError):
        net.build_network("cycle", cycle, toy_stub(), toy_nodes())


def test_key_parsing_separates_source_scenario_and_constraint() -> None:
    a = net.parse_key("shared_networks", "shared_ana_W1")
    assert (a["method"], a["source"], a["scenario"]) == ("shared", "ana", "W1")
    b = net.parse_key("networks_three", "balanced_0.1_cpla")
    assert (b["method"], b["source"], b["lambda"]) == ("balanced_0.1", "cpla", "0.1")
    c = net.parse_key("shared_networks", "excluded_ibge")
    assert c["constraint"] == "exclusion_test"
    d = net.parse_key("networks_W1", "C_ana_W1")
    assert (d["alternative"], d["source"]) == ("C", "ana")


# ------------------------------------------------------------------ real data


@needs_data
def test_no_check_fails(built) -> None:
    failed = [c["check_id"] for c in built["checks"] if c["status"] == "fail"]
    assert failed == []


@needs_data
def test_cell_identity_uses_the_sp1b_function(built) -> None:
    stub = built["stub"]
    units = {u["plant_id"]: u for u in net.read_units()}
    for m in built["nodes"]["members"]:
        u = units[m["facility_id"]]
        assert m["cell"] == int(net.Model.cell(stub, float(u["lon"]), float(u["lat"])))
        assert m["node_id"] == f"N{m['cell']}"


@needs_data
def test_facility_ids_preserved_and_two_shared_cells(built) -> None:
    members = built["nodes"]["members"]
    ids = [m["facility_id"] for m in members]
    assert len(ids) == len(set(ids))
    cell_of = {m["facility_id"]: m["cell"] for m in members}
    assert cell_of["SP-IPR4-340"] == cell_of["SP-IPR4-95"]
    assert cell_of["SP-IPR4-161"] == cell_of["SP-IPR4-441"]
    assert cell_of["SP-IPR4-340"] != cell_of["SP-IPR4-161"]
    shared = [n for n in built["nodes"]["nodes"] if n["n_members"] > 1]
    assert {n["member_ids"] for n in shared} == {
        "SP-IPR4-161;SP-IPR4-441",
        "SP-IPR4-340;SP-IPR4-95",
    }


@needs_data
def test_node_supply_is_the_sum_of_valid_member_estimates(built) -> None:
    members = built["nodes"]["members"]
    for node in built["nodes"]["nodes"]:
        group = [m for m in members if m["cell"] == node["cell"]]
        valid = [m for m in group if m["supply_status"] == "estimate"]
        for s in net.SCENARIOS:
            expected = sum(float(m[f"annual_{s}_kt"]) for m in valid)
            assert node[f"annual_{s}_kt"] == pytest.approx(expected, abs=1e-3)
        assert node["n_members"] == len(group)


@needs_data
def test_no_supply_nodes_are_separate_and_empty(built) -> None:
    nodes = built["nodes"]["nodes"]
    empty = [n for n in nodes if n["kind"] == "no_supply"]
    assert empty and all(n["annual_central_kt"] == 0 for n in empty)
    assert all(n["n_members_with_estimate"] == 0 for n in empty)
    supplied = [n for n in nodes if n["kind"] == "supply"]
    assert all(n["n_members_with_estimate"] >= 1 for n in supplied)
    assert len(empty) + len(supplied) == len(nodes)


@needs_data
def test_mass_is_conserved_from_facilities_to_nodes_and_flows(built) -> None:
    balance = {r["scenario"]: r for r in read_balance()}
    members = built["nodes"]["members"]
    nodes = built["nodes"]["nodes"]
    for s in net.SCENARIOS:
        by_member = sum(
            float(m[f"annual_{s}_kt"])
            for m in members
            if m["supply_status"] == "estimate"
        )
        by_node = sum(n[f"annual_{s}_kt"] for n in nodes)
        assert by_node == pytest.approx(by_member, abs=0.01)
        assert by_node == pytest.approx(
            float(balance[s]["flow_candidates_kt"]), abs=0.01
        )
    for network in built["networks"].values():
        total = sum(
            r["req_annual_central_kt"]
            for r in network["reqs"]
            if r["reaches_replan_directly"]
        )
        assert total == pytest.approx(
            sum(n["annual_central_kt"] for n in nodes), abs=0.05
        )


def read_balance() -> list[dict]:
    with (net.SP2 / "balance_annual.csv").open(encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


@needs_data
def test_unlocated_parcel_is_recorded_apart_and_not_in_nodes(built) -> None:
    unplaced = built["unplaced"]
    parcel = [u for u in unplaced if u["status"] == "unlocated_parcel"]
    assert parcel and all(u["lat"] == "" for u in parcel)
    in_nodes = {m["facility_id"] for m in built["nodes"]["members"]}
    assert not in_nodes & {u["facility_id"] for u in unplaced}
    balance = {r["scenario"]: r for r in read_balance()}
    total = sum(float(u["annual_central_kt"]) for u in parcel)
    assert total == pytest.approx(
        float(balance["central"]["unlocated_parcel_kt"]), abs=0.01
    )


@needs_data
def test_every_segment_chain_reaches_replan(built) -> None:
    root = built["nodes"]["replan_cell"]
    for network in built["networks"].values():
        downstream = {
            s["upstream_cell"]: s["downstream_cell"] for s in network["segment_rows"]
        }
        for cell in downstream:
            seen = 0
            while cell != root:
                cell = downstream[cell]
                seen += 1
                assert seen <= len(downstream)


@needs_data
def test_exported_networks_are_trees_and_edges_come_from_the_arrays(built) -> None:
    by_key = {(a["file"], a["key"]): a for a in net.load_arrays()}
    size = built["stub"].domain.size
    for entry in built["registry"]:
        if not entry["exported_tables"]:
            continue
        assert entry["is_tree"] is True
        recorded = net.edge_keys(
            by_key[tuple(entry["array_ref"].split("::"))]["pairs"], size
        )
        network = built["networks"][entry["network_id"]]
        built_keys = net.edge_keys(np.array(sorted(network["edge_set"])), size)
        assert np.array_equal(recorded, built_keys)


@needs_data
def test_physical_length_is_separate_from_weighted_cost(built) -> None:
    for entry in built["registry"]:
        if entry["weighted_cost_km_eq"] == "":
            continue
        # km-equivalents weight terrain and crossings, so they exceed physical km
        assert float(entry["weighted_cost_km_eq"]) > entry["physical_km"]
        assert entry["sp1b_km_agrees"] == "pass"
    network = next(iter(built["networks"].values()))
    for row in (network["edge_rows"][0], network["segment_rows"][0]):
        assert not any("cost" in key for key in row)


@needs_data
def test_duplicates_keep_provenance_and_unique_ids(built) -> None:
    registry = built["registry"]
    assert len({e["network_id"] for e in registry}) == len(registry)
    dups = [e for e in registry if e["duplicate_of"]]
    assert dups
    for d in dups:
        first = next(e for e in registry if e["network_id"] == d["duplicate_of"])
        assert first["edge_set_sha256"] == d["edge_set_sha256"]
        assert d["array_ref"] != first["array_ref"]


@needs_data
def test_historical_non_tree_networks_are_flagged_not_trusted(built) -> None:
    historical = [e for e in built["registry"] if e["role"] == "historical_retired"]
    assert historical
    assert all(e["comparable_with_reference"] == "no" for e in historical)
    assert any(e["is_tree"] is False for e in historical)


@needs_data
def test_reference_is_shared_ibge_p_and_variants_stay_independent(built) -> None:
    registry = {e["network_id"]: e for e in built["registry"]}
    assert registry["shared_ibge_P"]["role"] == "reference"
    for nid in ("shared_ana_P", "shared_cpla_P", "union_ibge_P"):
        assert registry[nid]["catalogue_status"] == "independent_variant"
        assert registry[nid]["comparable_with_reference"] == "conditional"
    assert set(built["networks"]) == set(net.EXPORT)


@needs_outputs
def test_manifest_hashes_match_the_written_files() -> None:
    manifest = json.loads((net.OUT / "network_manifest.json").read_text("utf-8"))
    for name, expected in manifest["outputs_sha256"].items():
        assert hashlib.sha256((net.OUT / name).read_bytes()).hexdigest() == expected
    assert manifest["checks"]["fail"] == 0
    for rel, expected in manifest["inputs_sha256"].items():
        path = data_path(rel)
        if path.exists():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, rel


@needs_outputs
def test_written_tables_share_one_schema_across_variants() -> None:
    edges, segments = read("edges.csv"), read("segments.csv")
    assert {e["network_id"] for e in edges} == set(net.EXPORT)
    assert {s["network_id"] for s in segments} == set(net.EXPORT)
    registry = {r["network_id"]: r for r in read("network_registry.csv")}
    for nid in net.EXPORT:
        for field in ("source_id", "scenario_id", "parameter_snapshot_id"):
            assert registry[nid][field]
    assert {e["segment_id"] for e in edges} <= {s["segment_id"] for s in segments}
