"""Checks of the published national OD products (ADR-0039): hashes, shape, connectivity."""

# ruff: noqa: E501  (long literal messages in manifests and docstrings)

from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
OD = ROOT / "site" / "static" / "data" / "od"
ACQ = ROOT / "data" / "od" / "acquisition_manifest.json"
sys.path.insert(0, str(ROOT / "scripts"))

pytestmark = pytest.mark.skipif(
    not (OD / "surface_index.json").exists(), reason="OD products not built"
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_acquisition_manifest_has_hash_for_every_acquired_file() -> None:
    manifest = json.loads(ACQ.read_text("utf-8"))
    layers = {r["layer"] for r in manifest["files"]}
    for required in (
        "ibge_bc250",
        "cnuc",
        "antaq_installations",
        "antaq_ven",
        "ipr_rail_terminals",
    ):
        assert required in layers
    for r in manifest["files"]:
        assert r["accessed_utc"]
        if r["result"]["ok"] or r.get("fallback_used", {}).get("result", {}).get("ok"):
            assert len(r["sha256"]) == 64 and r["bytes"] > 0
        else:  # only sea-only SRTM tiles may be absent
            assert r["layer"].startswith("srtm_") and "404" in r["result"]["error"]
    assert (
        sum(
            1
            for r in manifest["files"]
            if r["layer"].startswith("srtm_") and r["result"]["ok"]
        )
        >= 50
    )


def test_surface_blocks_match_index_and_cover_brazil() -> None:
    index = json.loads((OD / "surface_index.json").read_text("utf-8"))
    grid = index["grid"]
    assert grid["cell_m"] == 1000.0 and grid["block"] == 256
    land = 0
    for b in index["blocks"]:
        path = OD / "surface" / b["file"]
        assert _sha(path) == b["sha256_gz"]
        tile = np.frombuffer(gzip.decompress(path.read_bytes()), np.uint8)
        assert tile.size == 256 * 256
        assert tile.max() <= 254
        assert int((tile > 0).sum()) == b["land_cells"]
        land += b["land_cells"]
    # Brazil is about 8.5 million km2; allow the coastline and the 1 km sampling
    assert 8.3e6 < land < 8.7e6
    assert index["info"]["domain_cells"] == land


def _graph(index: dict, name: str) -> dict:
    return next(g for g in index["graphs"] if g["name"] == name)


def _read(name: str, key: str, g: dict, dtype: str) -> np.ndarray:
    f = g["files"][key]
    path = OD / "graphs" / f["file"]
    assert _sha(path) == f["sha256_gz"]
    return np.frombuffer(gzip.decompress(path.read_bytes()), dtype)


@pytest.mark.parametrize("name", ["road", "rail_ibge", "waterway_ven"])
def test_graphs_are_consistent_and_connected(name: str) -> None:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    index = json.loads((OD / "graphs_index.json").read_text("utf-8"))
    g = _graph(index, name)
    nodes = _read(name, "nodes", g, "<i4").reshape(-1, 2)
    u, v = _read(name, "u", g, "<u4"), _read(name, "v", g, "<u4")
    km = _read(name, "km", g, "<f4")
    assert len(nodes) == g["n_nodes"] and len(u) == len(v) == len(km) == g["n_edges"]
    assert u.max() < len(nodes) and v.max() < len(nodes)
    assert (km >= 0).all()
    mat = coo_matrix((np.ones(len(u)), (u, v)), shape=(len(nodes), len(nodes)))
    n_comp, _ = connected_components(mat, directed=False)
    assert n_comp == 1  # only the largest component is published
    stats = g["stats"]
    assert 0 <= stats["fraction_nodes_outside_largest"] < 1
    if name == "road":
        assert g["n_nodes"] > 50_000
        assert stats["fraction_nodes_outside_largest"] < 0.05


def test_terminals_and_sea_matrix() -> None:
    index = json.loads((OD / "graphs_index.json").read_text("utf-8"))
    path = OD / "graphs" / index["terminals"]["file"]
    assert _sha(path) == index["terminals"]["sha256_gz"]
    items = json.loads(gzip.decompress(path.read_bytes()))["items"]
    assert len(items) == index["terminals"]["count"]
    assert {t["kind"] for t in items} == {
        "port_installation",
        "rail_terminal",
        "rail_container_terminal",
    }
    n = index["sea"]["ports_maritime"]
    f = index["sea"]["matrix"]
    mat = np.frombuffer(
        gzip.decompress((OD / "graphs" / f["file"]).read_bytes()), "<u2"
    ).reshape(n, n)
    assert (np.diag(mat) == 0).all()
    assert (mat == mat.T).all()
    assert sum(1 for t in items if "maritime_index" in t) == n
