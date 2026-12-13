import csv
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from geoinfra.network import shortest_path
from geoinfra.pilot_network import (
    PipelineLayer,
    build_pipeline_network,
    connected_components,
    endpoint_kind,
)

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "data" / "networks" / "pilot_es"
LAYER = PipelineLayer(367, "gas", "ipr-ccus-gasodutos")


def pipe(fid, origin, destination, *, path=None, name=None, category="Existente"):
    return {
        "attributes": {
            "FID": fid,
            "Nome": name or f"P{fid}",
            "Origem": origin,
            "Destino": destination,
            "Categoria": category,
            "Exten_Km": 5,
        },
        "geometry": {"paths": [path or [[-40.0, -20.0], [-40.1, -20.0]]]},
    }


def build(*features):
    return build_pipeline_network(features, LAYER)


def test_declared_station_is_shared_and_makes_a_path() -> None:
    nodes, edges, skipped = build(
        pipe(1, "ESTACAO COLETORA A", "ESTACAO COLETORA B"),
        pipe(2, "Estação Coletora B", "ESTACAO COLETORA C"),
    )
    assert skipped == []
    assert len(nodes) == 3
    path = shortest_path(
        [{**edge, "weight": 1} for edge in edges],
        "node:es/gas/estacao-coletora-a",
        "node:es/gas/estacao-coletora-c",
    )
    assert path is not None and len(path.edges) == 2


def test_touching_geometry_and_similar_names_do_not_connect() -> None:
    same_line = [[-40.0, -20.0], [-40.1, -20.0]]
    _, edges, _ = build(
        pipe(1, "ESTACAO COLETORA A", "ESTACAO COLETORA B", path=same_line),
        pipe(2, "ESTACAO COLETORA DE B", "ESTACAO COLETORA C", path=same_line),
    )
    assert len(connected_components(edges)) == 2


def test_field_areas_and_generic_codes_are_not_merged() -> None:
    _, edges, _ = build(
        pipe(1, "CAMPO DE PRODUCAO X", "ESTACAO COLETORA A"),
        pipe(2, "ESTACAO COLETORA B", "CAMPO DE PRODUCAO X"),
        pipe(3, "PLEM-1", "PLEM-1"),
    )
    assert len(connected_components(edges)) == 3
    assert all(edge["from_node"] != edge["to_node"] for edge in edges)
    assert endpoint_kind("VALVULA DE BLOQUEIO 03") == "valve"


def test_feature_without_both_endpoints_builds_nothing() -> None:
    nodes, edges, skipped = build(pipe(7, "ESTACAO COLETORA A", " "))
    assert (nodes, edges, skipped) == ([], [], [7])


def test_grouped_features_keep_every_id_and_no_length() -> None:
    _, edges, _ = build(
        pipe(1, "ESTACAO A", "ESTACAO B", name="L"),
        pipe(2, "ESTACAO A", "ESTACAO B", name="L"),
    )
    assert len(edges) == 1
    assert edges[0]["source_feature_id"] == "1;2"
    assert edges[0]["length_value"] is None


def test_lifecycle_is_only_what_the_source_declares() -> None:
    _, edges, _ = build(
        pipe(1, "ESTACAO A", "ESTACAO B", category="Indicativo"),
        pipe(2, "ESTACAO C", "ESTACAO D", category=""),
    )
    assert [e["lifecycle"] for e in edges] == ["indicative", "not_declared"]


def test_distant_geometry_is_reported_not_repaired() -> None:
    nodes, _, _ = build(
        pipe(1, "ESTACAO A", "ESTACAO B", path=[[-40.0, -20.0], [-40.1, -20.0]]),
        pipe(2, "ESTACAO B", "ESTACAO C", path=[[-41.0, -20.0], [-41.1, -20.0]]),
    )
    shared = next(n for n in nodes if n["label"] == "ESTACAO B")
    assert shared["geometry_check"] == "mismatch"
    assert shared["geometry_gap_km"] > 50


def read(name: str) -> list[dict[str, str]]:
    with (PILOT / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def typed(row: dict[str, str]) -> dict:
    """Restore the JSON types that CSV loses, for schema validation."""
    result: dict = {k: v for k, v in row.items()}
    for key in ("longitude", "latitude", "length_value", "weight"):
        if key in result:
            result[key] = float(result[key]) if result[key] else None
    for key in ("length_unit", "weight_unit"):
        if key in result:
            result[key] = result[key] or None
    if "directed" in result:
        result["directed"] = result["directed"] == "true"
    return result


def test_versioned_pilot_tables_are_consistent() -> None:
    nodes, edges = read("nodes"), read("edges")
    for rows, schema_name in ((nodes, "network-node"), (edges, "network-edge")):
        schema = json.loads(
            (ROOT / "schemas" / f"{schema_name}.schema.json").read_text("utf-8")
        )
        validator = Draft202012Validator(schema)
        for row in rows:
            validator.validate(typed(row))
    ids = [n["node_id"] for n in nodes]
    assert len(ids) == len(set(ids))
    assert len({e["edge_id"] for e in edges}) == len(edges)
    for edge in edges:
        assert {edge["from_node"], edge["to_node"]} <= set(ids)
        assert edge["connectivity_evidence"] == "source_declared_endpoints"
    connected = {e[k] for e in edges for k in ("from_node", "to_node")}
    # No source or storage candidate is documented as connected to a pipeline.
    assert not any(
        n["node_id"] in connected
        for n in nodes
        if n["node_type"] in ("origin", "destination")
    )
    assert all(c["status"] == "unconfirmed" for c in read("candidate_links"))
