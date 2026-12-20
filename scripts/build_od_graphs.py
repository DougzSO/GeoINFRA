"""Compact national graphs, terminal list and simplified sea network (ADR-0039).

* Road (IBGE BC250 ``rod_trecho_rodoviario_l``), rail (ANTT shapefile mar/2026 and IBGE
  BC250 ``fer_trecho_ferroviario_l``) and inland waterway (ANTAQ VEN 2022) graphs.
  Nodes are vertices that are line ends or are shared by two or more source lines
  (coordinate equality at 1e-6 degree, about 0.1 m). **No connection is made by
  proximity.** Degree-2 nodes between edges of the same class are contracted, so nodes are
  junctions and ends. Only the largest connected component is published; the fraction
  left out is reported. Edge length: geodesic on GRS80 from the source geometry.
* Terminals: ANTAQ installations, IPR rail terminals, Infra S.A. (ANTT) container
  terminals. Each gets the nearest road node and its straight-line distance (a screening
  filter, **not** a connection).
* Sea network: 5 km cells of sea (outside every country polygon of BC250), inside a band
  around Brazil, 8 neighbours; ports snap to the nearest sea cell; port-to-port distance
  matrix by Dijkstra. Distance only, no route, depth or draught.

Outputs in ``site/static/data/od/graphs/`` plus ``graphs_index.json``.
"""

# ruff: noqa: E501  (long literal messages in manifests and docstrings)

from __future__ import annotations

import gzip
import hashlib
import json
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyogrio
import shapely
from od_common import BBOX, COLS, FWD, INTERIM, OUT, RAW, ROWS, X0, Y0
from pyproj import Geod
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

BC250 = INTERIM / "bc250_2026-03-03.gpkg"
GEOD = Geod(ellps="GRS80")
OUTG = OUT / "graphs"
Q = 1e6  # coordinate rounding for node identity
UNIT = 1e5  # stored coordinates: integer units of 1e-5 degree (about 1.1 m)
SIMPLIFY_DEG = 0.0015  # about 165 m, display and snapping geometry only


# ------------------------------------------------------------------ graph building
def explode(geoms: np.ndarray, attrs: np.ndarray) -> tuple[list, np.ndarray]:
    parts, owner = shapely.get_parts(geoms, return_index=True)
    keep = ~shapely.is_empty(parts) & (shapely.get_type_id(parts) == 1)
    return list(parts[keep]), attrs[owner[keep]]


def build_graph(lines: list, cls: np.ndarray, name: str, tol_m: float = 0.0) -> dict:
    """Topological graph from line geometries. ``cls`` is a uint8 class per line.

    ``tol_m`` > 0 treats vertices closer than ``tol_m`` metres as one (digitising noise of
    sources whose shared ends differ in the last digits); 0 means identical coordinates.
    """
    t0 = time.time()
    arr = np.asarray(lines, dtype=object)
    xy, li = shapely.get_coordinates(arr, return_index=True)
    # drop consecutive duplicate vertices of the same line
    same = np.zeros(len(xy), bool)
    same[1:] = (li[1:] == li[:-1]) & np.all(
        np.isclose(xy[1:], xy[:-1], atol=0.5 / Q, rtol=0), axis=1
    )
    xy, li = xy[~same], li[~same]
    if tol_m > 0:
        px, py = FWD.transform(xy[:, 0], xy[:, 1])
        pairs = cKDTree(np.column_stack([px, py])).query_pairs(
            tol_m, output_type="ndarray"
        )
        gm = coo_matrix(
            (np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(xy), len(xy))
        )
        _, inv = connected_components(gm, directed=False)
        cnt = np.bincount(inv)
    else:
        kx = np.rint((xy[:, 0] + 180) * Q).astype(np.int64)
        ky = np.rint((xy[:, 1] + 90) * Q).astype(np.int64)
        key = kx * 400_000_000 + ky
        uniq, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    first = np.ones(len(xy), bool)
    first[1:] = li[1:] != li[:-1]
    last = np.ones(len(xy), bool)
    last[:-1] = li[1:] != li[:-1]
    special = first | last | (cnt[inv] >= 2)
    # geodesic cumulative length along each line (km)
    step = np.zeros(len(xy))
    _, _, d = GEOD.inv(xy[:-1, 0], xy[:-1, 1], xy[1:, 0], xy[1:, 1])
    step[1:] = d / 1000.0
    step[first] = 0.0
    cum = np.cumsum(step)
    sv = np.flatnonzero(special)
    nid_of_key = {k: i for i, k in enumerate(np.unique(inv[sv]))}
    node_of_v = np.full(len(xy), -1, np.int64)
    node_of_v[sv] = np.array([nid_of_key[k] for k in inv[sv]])
    # consecutive special vertices of the same line form an edge
    a, b = sv[:-1], sv[1:]
    ok = li[a] == li[b]
    a, b = a[ok], b[ok]
    u, v = node_of_v[a], node_of_v[b]
    km = cum[b] - cum[a]
    keep = u != v
    loops = int((~keep).sum())
    seg = {
        "a": a[keep],
        "b": b[keep],
        "u": u[keep],
        "v": v[keep],
        "km": km[keep],
        "cls": cls[li[a[keep]]],
    }
    n_nodes = len(nid_of_key)
    node_xy = np.zeros((n_nodes, 2))
    node_xy[node_of_v[sv]] = xy[sv]
    stats = {
        "tolerance_m": tol_m,
        "source_lines": len(lines),
        "raw_nodes": n_nodes,
        "raw_edges": int(keep.sum()),
        "self_loops_dropped": loops,
    }

    # --- contract degree-2 nodes whose two edges share a class
    E = len(seg["u"])
    inc: dict[int, list[int]] = defaultdict(list)
    for e in range(E):
        inc[int(seg["u"][e])].append(e)
        inc[int(seg["v"][e])].append(e)
    removed = np.zeros(n_nodes, bool)
    parent = np.arange(E)

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for n, es in inc.items():
        if len(es) == 2 and es[0] != es[1] and seg["cls"][es[0]] == seg["cls"][es[1]]:
            removed[n] = True
            parent[find(es[0])] = find(es[1])
    groups: dict[int, list[int]] = defaultdict(list)
    for e in range(E):
        groups[find(e)].append(e)
    edges_u, edges_v, edges_km, edges_cls, edges_pieces = [], [], [], [], []
    for es in groups.values():
        if len(es) == 1:
            e = es[0]
            edges_u.append(int(seg["u"][e]))
            edges_v.append(int(seg["v"][e]))
            edges_km.append(float(seg["km"][e]))
            edges_cls.append(int(seg["cls"][e]))
            edges_pieces.append([(int(seg["a"][e]), int(seg["b"][e]), False)])
            continue
        # order the chain: start at an edge end that is a kept node
        ends = defaultdict(list)
        for e in es:
            ends[int(seg["u"][e])].append(e)
            ends[int(seg["v"][e])].append(e)
        starts = [n for n, lst in ends.items() if not removed[n]]
        if len(starts) < 1:  # a ring of removed nodes: keep as is (rare)
            for e in es:
                removed[int(seg["u"][e])] = removed[int(seg["v"][e])] = False
                edges_u.append(int(seg["u"][e]))
                edges_v.append(int(seg["v"][e]))
                edges_km.append(float(seg["km"][e]))
                edges_cls.append(int(seg["cls"][e]))
                edges_pieces.append([(int(seg["a"][e]), int(seg["b"][e]), False)])
            continue
        cur = starts[0]
        used: set[int] = set()
        pieces, total = [], 0.0
        while True:
            nxt = [e for e in ends[cur] if e not in used]
            if not nxt:
                break
            e = nxt[0]
            used.add(e)
            fwd = int(seg["u"][e]) == cur
            pieces.append((int(seg["a"][e]), int(seg["b"][e]), not fwd))
            total += float(seg["km"][e])
            cur = int(seg["v"][e]) if fwd else int(seg["u"][e])
            if not removed[cur]:
                break
        edges_u.append(starts[0])
        edges_v.append(cur)
        edges_km.append(total)
        edges_cls.append(int(seg["cls"][es[0]]))
        edges_pieces.append(pieces)
        # edges of the group not reached (branching through a removed node cannot occur at degree 2)
    eu, ev = np.array(edges_u), np.array(edges_v)
    ek, ec = np.array(edges_km), np.array(edges_cls, np.uint8)
    # --- largest connected component, renumbered
    N = n_nodes
    g = coo_matrix((np.ones(len(eu)), (eu, ev)), shape=(N, N))
    ncomp, lab = connected_components(g, directed=False)
    used_nodes = np.zeros(N, bool)
    used_nodes[eu] = used_nodes[ev] = True
    sizes = np.bincount(lab[used_nodes], minlength=ncomp)
    big = int(np.argmax(sizes))
    node_in = used_nodes & (lab == big)
    edge_in = node_in[eu]
    new_id = np.cumsum(node_in) - 1
    total_nodes = int(used_nodes.sum())
    order = np.sort(sizes)[::-1]
    stats |= {
        "nodes_after_contraction": total_nodes,
        "edges_after_contraction": int(len(eu)),
        "components": int((sizes > 0).sum()),
        "largest_component_nodes": int(sizes[big]),
        "largest_component_edges": int(edge_in.sum()),
        "second_largest_component_nodes": int(order[1]) if len(order) > 1 else 0,
        "fraction_nodes_outside_largest": float(1 - sizes[big] / total_nodes),
        "fraction_edges_outside_largest": float(1 - edge_in.sum() / len(eu)),
        "km_total_all_components": float(ek.sum()),
        "km_largest_component": float(ek[edge_in].sum()),
        "fraction_km_outside_largest": float(1 - ek[edge_in].sum() / ek.sum()),
    }
    nodes = node_xy[node_in]
    final_u, final_v = new_id[eu[edge_in]], new_id[ev[edge_in]]
    # simplified geometry per kept edge
    geom_off, geom_pts = [0], []
    for idx in np.flatnonzero(edge_in):
        pts = []
        for a_, b_, rev in edges_pieces[idx]:
            seq = xy[a_ : b_ + 1]
            pts.append(seq[::-1] if rev else seq)
        line = np.concatenate([p if i == 0 else p[1:] for i, p in enumerate(pts)])
        if len(line) > 2:
            s = shapely.simplify(shapely.linestrings(line), SIMPLIFY_DEG)
            line = shapely.get_coordinates(s)
        geom_pts.append(np.rint(line * UNIT).astype(np.int32))
        geom_off.append(geom_off[-1] + len(line))
    stats["seconds"] = round(time.time() - t0, 1)
    return {
        "name": name,
        "nodes": np.rint(nodes * UNIT).astype(np.int32),
        "u": final_u.astype(np.uint32),
        "v": final_v.astype(np.uint32),
        "km": ek[edge_in].astype(np.float32),
        "cls": ec[edge_in],
        "geom_offsets": np.array(geom_off, np.uint32),
        "geom_xy": np.concatenate(geom_pts) if geom_pts else np.zeros((0, 2), np.int32),
        "stats": stats,
    }


def write_gz(path: Path, arr: np.ndarray) -> dict:
    gz = gzip.compress(np.ascontiguousarray(arr).tobytes(), 9, mtime=0)
    path.write_bytes(gz)
    return {
        "file": path.name,
        "dtype": str(arr.dtype),
        "shape": list(arr.shape),
        "bytes_gz": len(gz),
        "bytes_raw": int(arr.nbytes),
        "sha256_gz": hashlib.sha256(gz).hexdigest(),
    }


def write_graph(g: dict, extra: dict) -> dict:
    files = {}
    for k in ("nodes", "u", "v", "km", "cls", "geom_offsets", "geom_xy"):
        arr = g[k]
        if k == "geom_xy":  # delta-coded within the whole array to compress better
            arr = (
                np.vstack([arr[:1], np.diff(arr, axis=0)]).astype(np.int32)
                if len(arr)
                else arr
            )
            files["geom_xy_delta"] = write_gz(
                OUTG / f"{g['name']}_geom_xy_delta.i32.gz", arr
            )
        else:
            suffix = {
                "nodes": "i32",
                "u": "u32",
                "v": "u32",
                "km": "f32",
                "cls": "u8",
                "geom_offsets": "u32",
            }[k]
            files[k] = write_gz(OUTG / f"{g['name']}_{k}.{suffix}.gz", arr)
    return {
        "name": g["name"],
        "n_nodes": int(len(g["nodes"])),
        "n_edges": int(len(g["u"])),
        "files": files,
        "bytes_gz_total": sum(f["bytes_gz"] for f in files.values()),
        "stats": g["stats"],
        **extra,
    }


# ------------------------------------------------------------------ layer readers
def zip_shp(zpath: Path, contains: str | None = None, nth: int = 0) -> str:
    names = [n for n in zipfile.ZipFile(zpath).namelist() if n.lower().endswith(".shp")]
    if contains:
        names = [n for n in names if contains in n]
    return f"/vsizip/{zpath.as_posix()}/{names[nth]}"


def read_lines(path: str, layer: str | None = None, columns=None):
    kw = {"layer": layer} if layer else {}
    df = pyogrio.read_dataframe(path, columns=columns, **kw)
    return df


def road_graph() -> dict:
    df = read_lines(
        str(BC250),
        "rod_trecho_rodoviario_l",
        ["jurisdicao", "revestimento", "operacional", "situacaofisica", "tipovia"],
    )
    n0 = len(df)
    bad_phys = df.situacaofisica.isin(
        ["Abandonada", "Em construção", "Planejada", "Destruída", "Não aplicável"]
    )
    keep = ~(bad_phys | (df.operacional == "Não"))
    df = df[keep]
    jur = (
        df.jurisdicao.map({"Federal": 1, "Estadual/Distrital": 2, "Municipal": 3})
        .fillna(0)
        .to_numpy(np.uint8)
    )
    pav = (
        df.revestimento.map(
            {
                "Pavimentado": 1,
                "Revestimento primário (solto)": 2,
                "Sem revestimento (leito natural)": 3,
            }
        )
        .fillna(0)
        .to_numpy(np.uint8)
    )
    cls = (jur * 4 + pav).astype(np.uint8)
    lines, c = explode(df.geometry.to_numpy(), cls)
    g = build_graph(lines, c, "road")
    g["stats"]["source_features"] = n0
    g["stats"]["excluded_not_operating_or_not_built"] = int(n0 - len(df))
    return g


def rail_graphs() -> list[dict]:
    out = []
    antt = zip_shp(RAW / "antt/shapefile-mar-2026.zip", "Linha")
    df = read_lines(
        antt,
        columns=["CodigoFerr", "NumeroExte"],
    )
    # the ANTT shapefile has no .prj: lon/lat in degrees inside Brazil, taken as EPSG:4674 (HYPOTHESIS)
    lines, c = explode(
        df.geometry.to_numpy(),
        np.minimum(df.CodigoFerr.fillna(0).to_numpy(), 255).astype(np.uint8),
    )
    g = build_graph(lines, c, "rail_antt", tol_m=1.0)
    g["stats"]["declared_extension_km_sum"] = float(df.NumeroExte.sum())
    g["stats"]["crs_assumed"] = (
        "EPSG:4674 (the shapefile has no CRS file; bounds are degrees inside Brazil)"
    )
    out.append(g)
    ib = read_lines(
        str(BC250),
        "fer_trecho_ferroviario_l",
        ["situacaofisica", "operacional", "tipotrechoferrov"],
    )
    n0 = len(ib)
    ib = ib[
        ~ib.situacaofisica.isin(["Abandonada", "Destruída"])
        & (ib.operacional != "Não")
        & (ib.tipotrechoferrov != "Trecho para metrô")
    ]
    lines, c = explode(ib.geometry.to_numpy(), np.zeros(len(ib), np.uint8))
    g2 = build_graph(lines, c, "rail_ibge")
    g2["stats"]["source_features"] = n0
    out.append(g2)
    return out


def waterway_graph() -> dict:
    p = zip_shp(RAW / "antaq/SHP_VEN2022completo.zip")
    df = read_lines(p, columns=["idhidrovia", "navegacao"])
    lines, c = explode(df.geometry.to_numpy(), np.zeros(len(df), np.uint8))
    return build_graph(lines, c, "waterway_ven", tol_m=1.0)


# ------------------------------------------------------------------ terminals and sea
def terminals() -> list[dict]:
    rows: list[dict] = []
    p = zip_shp(RAW / "antaq/Instalaesporturias06052025.zip")
    df = read_lines(p)
    for _, r in df.iterrows():
        if r.geometry is None or r.geometry.is_empty:
            continue
        rows.append(
            {
                "id": f"antaq:{r.get('idi_tuaria')}",
                "kind": "port_installation",
                "source": "ANTAQ installations 2025-05-06",
                "name": r.get("nome"),
                "type": r.get("tipo"),
                "situation": r.get("situacao"),
                "management": r.get("gestao"),
                "uf": r.get("estado"),
                "municipality": r.get("cidade"),
                "lon": float(r.geometry.x),
                "lat": float(r.geometry.y),
            }
        )
    ipr = json.loads((RAW / "ipr/rail_terminals.geojson").read_text("utf-8"))
    for f in ipr["features"]:
        x, y = f["geometry"]["coordinates"][:2]
        pr = f["properties"]
        rows.append(
            {
                "id": f"ipr:{pr.get('FID')}",
                "kind": "rail_terminal",
                "source": "IPR platform layer 365",
                "name": pr.get("Nome"),
                "type": pr.get("Terminal"),
                "railway": pr.get("Ferrovia"),
                "lon": x,
                "lat": y,
            }
        )
    ct = json.loads((RAW / "antt/infra_container_terminals.geojson").read_text("utf-8"))
    for i, f in enumerate(ct["features"]):
        x, y = f["geometry"]["coordinates"][:2]
        rows.append(
            {
                "id": f"infra-antt-ct:{f.get('id', i)}",
                "kind": "rail_container_terminal",
                "source": "Infra S.A. mirror of ANTT, layer 28",
                "name": next(
                    (v for k, v in f["properties"].items() if "nome" in k.lower()), None
                ),
                "lon": x,
                "lat": y,
            }
        )
    return rows


def sea_network(ports: list[dict]) -> tuple[dict, np.ndarray, list[int]]:
    t0 = time.time()
    cell = 5000.0
    pad_e = 400_000.0
    cols = int((COLS * 1000 + pad_e) / cell)
    rows = int(ROWS * 1000 / cell)
    xs = X0 + (np.arange(cols) + 0.5) * cell
    ys = Y0 - (np.arange(rows) + 0.5) * cell
    xx, yy = np.meshgrid(xs, ys)
    pais = pyogrio.read_dataframe(BC250, layer="lml_pais_a")
    land = np.zeros(xx.shape, bool)
    br_land = np.zeros(xx.shape, bool)
    for _, r in pais.iterrows():
        g = shapely.transform(
            r.geometry, lambda c: np.column_stack(FWD.transform(c[:, 0], c[:, 1]))
        )
        shapely.prepare(g)
        m = shapely.contains_xy(g, xx, yy)
        land |= m
        if r["sigla"] == "BR":
            br_land |= m
    ly, lx = np.nonzero(br_land)
    tree = cKDTree(np.column_stack([xx[br_land], yy[br_land]]))
    dist, _ = tree.query(np.column_stack([xx.ravel(), yy.ravel()]))
    dist = dist.reshape(xx.shape)
    lon, lat = FWD.transform(xx, yy, direction="INVERSE")
    sea = (
        ~land
        & (dist <= 450_000)
        & (lon <= -28.0)
        & (lon >= BBOX[0] - 1)
        & (lat >= BBOX[1] - 1.5)
        & (lat <= BBOX[3] + 1.5)
    )
    # keep only the sea cells connected to the Atlantic (largest component of the sea mask)
    idx = -np.ones(sea.shape, np.int64)
    idx[sea] = np.arange(sea.sum())
    r_, c_ = np.nonzero(sea)
    src, dst, w = [], [], []
    for dr, dc, L in ((0, 1, 1.0), (1, 0, 1.0), (1, 1, 2**0.5), (1, -1, 2**0.5)):
        r2, c2 = r_ + dr, c_ + dc
        okk = (r2 < rows) & (c2 >= 0) & (c2 < cols)
        okk[okk] &= sea[r2[okk], c2[okk]]
        src.append(idx[r_[okk], c_[okk]])
        dst.append(idx[r2[okk], c2[okk]])
        w.append(np.full(okk.sum(), L * cell / 1000.0))
    src, dst, w = np.concatenate(src), np.concatenate(dst), np.concatenate(w)
    n = int(sea.sum())
    G = coo_matrix((w, (src, dst)), shape=(n, n)).tocsr()
    G = G + G.T
    nc, lab = connected_components(G, directed=False)
    big = np.argmax(np.bincount(lab))
    sx, sy = xx[sea], yy[sea]
    in_big = lab == big
    # snap every port to the nearest sea cell of the big component
    tree2 = cKDTree(np.column_stack([sx[in_big], sy[in_big]]))
    big_ids = np.flatnonzero(in_big)
    px, py = FWD.transform([p["lon"] for p in ports], [p["lat"] for p in ports])
    d_port, j = tree2.query(np.column_stack([px, py]))
    port_cell = big_ids[j]
    access_km = d_port / 1000.0
    coastal = access_km <= 30.0
    sel = np.flatnonzero(coastal)
    # distinct cells only for the Dijkstra, then map back
    cells = np.unique(port_cell[sel])
    D = dijkstra(G, directed=False, indices=cells)
    cell_pos = {int(c): i for i, c in enumerate(cells)}
    mat = np.full((len(sel), len(sel)), 65535, np.uint16)
    for a_i, pa in enumerate(sel):
        row = D[cell_pos[int(port_cell[pa])]]
        vals = row[port_cell[sel]]
        mat[a_i] = np.where(
            np.isfinite(vals), np.minimum(np.rint(vals), 65534), 65535
        ).astype(np.uint16)
    info = {
        "cell_km": cell / 1000.0,
        "sea_cells_total": n,
        "sea_cells_main_component": int(in_big.sum()),
        "band_km_from_brazil_land": 450,
        "port_snap_max_km": 30,
        "ports_input": len(ports),
        "ports_maritime": int(len(sel)),
        "distinct_sea_cells_used": int(len(cells)),
        "matrix_dtype": "uint16 km, 65535 = unreachable, rows/cols = ports_maritime order",
        "distance_basis": "sum of 5 km cell steps (8 neighbours); excludes the port access distance (see access_km)",
        "seconds": round(time.time() - t0, 1),
    }
    return info, mat, sel.tolist(), access_km


def main() -> None:
    t0 = time.time()
    OUTG.mkdir(parents=True, exist_ok=True)
    index: dict = {
        "schema": "geoinfra.od.graphs/1",
        "graphs": [],
        "coordinate_unit": "integer, 1e-5 degree (EPSG:4674 lon, lat)",
    }
    graphs = [
        road_graph(),
        *rail_graphs(),
        waterway_graph(),
    ]  # rail_graphs: ANTT (evaluated) and IBGE
    evaluated = [g for g in graphs if g["name"] == "rail_antt"]
    graphs = [g for g in graphs if g["name"] != "rail_antt"]
    index["evaluated_not_published"] = [
        {
            "name": g["name"],
            "reason": "not routable: stake-to-stake segments leave gaps; the largest component holds a tiny share of the km",
            "stats": g["stats"],
        }
        for g in evaluated
    ]
    for g in graphs:
        index["graphs"].append(
            write_graph(
                g,
                {
                    "class_legend": {
                        "road": "cls = jurisdiction*4 + pavement; jurisdiction 0 unknown/other, 1 federal, 2 state, 3 municipal; pavement 0 unknown, 1 paved, 2 primary (loose), 3 natural bed",
                        "rail_ibge": "0",
                        "waterway_ven": "0",
                    }[g["name"]]
                },
            )
        )
        print(g["name"], g["stats"], flush=True)
    road = graphs[0]
    rn = road["nodes"] / UNIT
    rx, ry = FWD.transform(rn[:, 0], rn[:, 1])
    rtree = cKDTree(np.column_stack([rx, ry]))
    terms = terminals()
    tx, ty = FWD.transform([t["lon"] for t in terms], [t["lat"] for t in terms])
    dr, jr = rtree.query(np.column_stack([tx, ty]))
    for t, d_, j_ in zip(terms, dr, jr, strict=True):
        t["nearest_road_node"] = int(j_)
        t["straight_line_to_road_node_km"] = round(float(d_) / 1000, 2)
    ports = [t for t in terms if t["kind"] == "port_installation"]
    sea_info, mat, sel, access = sea_network(ports)
    for k, pi in enumerate(sel):
        ports[pi]["maritime_index"] = k
        ports[pi]["sea_access_km"] = round(float(access[pi]), 1)
    (OUTG / "terminals.json").write_text(
        json.dumps(
            {
                "status": "candidate list; terminal handling of CO2 is not established; nearest_road_node is a straight-line screening filter, not a connection",
                "items": terms,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    gz = gzip.compress((OUTG / "terminals.json").read_bytes(), 9, mtime=0)
    (OUTG / "terminals.json.gz").write_bytes(gz)
    (OUTG / "terminals.json").unlink()
    index["terminals"] = {
        "file": "terminals.json.gz",
        "count": len(terms),
        "by_kind": {
            k: sum(1 for t in terms if t["kind"] == k)
            for k in {t["kind"] for t in terms}
        },
        "bytes_gz": len(gz),
        "sha256_gz": hashlib.sha256(gz).hexdigest(),
    }
    index["sea"] = {**sea_info, "matrix": write_gz(OUTG / "sea_matrix.u16.gz", mat)}
    index["seconds_total"] = round(time.time() - t0, 1)
    index["bytes_gz_total"] = (
        sum(g["bytes_gz_total"] for g in index["graphs"])
        + index["terminals"]["bytes_gz"]
        + index["sea"]["matrix"]["bytes_gz"]
    )
    (OUT / "graphs_index.json").write_text(
        json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    print(
        "total gz MB", index["bytes_gz_total"] / 1e6, "seconds", index["seconds_total"]
    )


if __name__ == "__main__":
    main()
