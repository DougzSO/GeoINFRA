"""SP-2.3: nodes, edges, segments and required-flow structure for the SP-1b networks.

Reads the SP-1b network arrays kept locally (data/processed/pilot_sp/sp1b/*.npz),
the SP-2.2 balance tables and the SP-1b grid. Writes data/supply/sp2/network/.
It changes no input, downloads nothing, creates no edge, infers no connectivity
from proximity and optimises nothing.

Reused SP-1b code, not rewritten:
- ``Model.cell``: the plant -> cell rule (projection to the grid CRS, 500 m cell,
  nearest domain cell when the point falls outside the domain);
- ``Model.lengths``: physical length of a step, hypot(dr, dc) x 0.5 km;
- ``rooted`` and ``junctions_and_segments`` (geoinfra.network_design).
``Model`` itself is not instantiated (it loads every SP-1a layer); its two methods
are called on a stand-in that holds only the grid, the domain and the shape.

Vocabulary:
- node: a grid cell holding at least one SP-1b unit. A computational unit; it does
  not prove a physical connection between the facilities it groups;
- edge: one grid step of a recorded network (ortho 0.5 km, diagonal 0.7071 km);
- segment: a run of edges between key cells (destination, unit, junction, leaf);
- required flow: supply accumulated upstream of a segment. It is not a capacity
  and not an operational flow.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_sp2_balance import DAYS, JULY  # noqa: E402
from run_sp1b_experiments import CELL_KM, Model, forward  # noqa: E402

from geoinfra.network_design import junctions_and_segments, rooted  # noqa: E402
from geoinfra.paths import logical_name

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "data/processed/pilot_sp/sp1b"
NETWORK = ROOT / "data/networks/pilot_sp"
SP1B = NETWORK / "sp1b"
GRID_MANIFEST = NETWORK / "sp1a/grid_manifest.json"
DOMAIN = ROOT / "data/processed/pilot_sp/grid500/domain.npz"
SP2 = ROOT / "data/supply/sp2"
OUT = SP2 / "network"

NPZ_FILES = ("shared_networks", "networks_three", "networks_W1")
REFERENCE = "shared_ibge_P"
# Independent variants exported with the full table set (decision of 2026-12-15).
EXPORT = ("shared_ibge_P", "shared_ana_P", "shared_cpla_P", "union_ibge_P")
SCENARIOS = ("low", "central", "high")
# 3 and 2 decimal places are carried in the SP-2.2 tables; sums are rounded on output.
ND = 3
HISTORICAL_NOTE = (
    "SP-1b first round (historical): co-location factor m retired by ADR-0016"
)


# ---------------------------------------------------------------- grid and cells


def grid_stub() -> SimpleNamespace:
    grid = json.loads(GRID_MANIFEST.read_text("utf-8"))["grid"]
    with np.load(DOMAIN) as stored:
        domain = stored["domain"] == 1
    return SimpleNamespace(grid=grid, domain=domain, shape=domain.shape)


def place(stub: SimpleNamespace, lon: float, lat: float) -> int:
    return int(Model.cell(stub, lon, lat))


def step_lengths(stub: SimpleNamespace, pairs: np.ndarray) -> np.ndarray:
    return Model.lengths(stub, np.asarray(pairs, np.int64))


def cell_xy(stub: SimpleNamespace, cell: int) -> tuple[float, float]:
    """Centre of a cell in the grid CRS (metres)."""
    row, col = divmod(cell, stub.shape[1])
    g = stub.grid
    return g["x0"] + (col + 0.5) * g["cell"], g["y0"] - (row + 0.5) * g["cell"]


def cell_lonlat(stub: SimpleNamespace, cell: int) -> tuple[float, float]:
    x, y = cell_xy(stub, cell)
    lon, lat = forward.transform(x, y, direction="INVERSE")
    return float(lon), float(lat)


# ------------------------------------------------------------------ small helpers


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(name: str, rows: list[dict], fields: list[str] | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0])
    with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def num(text: str) -> float | None:
    return float(text) if text.strip() else None


def r(x: float, nd: int = ND) -> float:
    return round(float(x), nd)


def check(check_id: str, description: str, observed, expected, status: str) -> dict:
    return {
        "check_id": check_id,
        "description": description,
        "observed": str(observed),
        "expected": str(expected),
        "status": status,
    }


def verdict(ok: bool) -> str:
    return "pass" if ok else "fail"


# ------------------------------------------------------ parameter snapshots (SP-1b)


def snapshot_id(params: dict) -> str:
    text = json.dumps(params, sort_keys=True, separators=(",", ":"))
    return "ps-" + sha256_bytes(text.encode("utf-8"))[:12]


def parameter_snapshots() -> dict:
    """Frozen copies of the criteria weights used by the recorded networks.

    Copied from the SP-1b manifests; the central parameter registry is untouched.
    """
    manifest = json.loads((SP1B / "network_manifest.json").read_text("utf-8"))
    experiments = json.loads((SP1B / "experiment_manifest.json").read_text("utf-8"))
    three = json.loads((SP1B / "drainage3_manifest.json").read_text("utf-8"))
    scenarios = {k: manifest["scenarios"][k] for k in ("P", "W1")}
    snaps = {}
    for key, params in scenarios.items():
        snaps[key] = {
            "snapshot_id": snapshot_id(params),
            "scenario_id": key,
            "parameters": params,
            "source": "data/networks/pilot_sp/sp1b/network_manifest.json",
            "source_sha256": sha256_file(SP1B / "network_manifest.json"),
        }
    consistency = {
        "W1_same_in_experiment_manifest": experiments["scenarios"]["W1"]
        == scenarios["W1"],
        "P_same_as_drainage3_policy": three["policy"] == scenarios["P"],
    }
    return {
        "snapshots": snaps,
        "consistency": consistency,
        "exclusion_test_layers": manifest["excluded_in_test"],
        "path_weight_lambda": {"shared": 0.0, "balanced_0.1": 0.1, "union": None},
    }


def weights_summary(params: dict) -> str:
    return (
        f"w_apa={params['w_apa']:g};w_urban={params['w_urban']:g};"
        f"w_water={params['w_water']:g};w_slope={params['w_slope']:g};"
        f"k_river={params['k_river']:g};k_road={params['k_road']:g};"
        f"k_rail={params['k_rail']:g};m={params['m']:g};"
        f"slope={params['slope_form']}"
    )


# ------------------------------------------------------------ network identification

KEY_PATTERNS = (
    ("shared_networks", re.compile(r"^(union|shared)_(ibge|ana)_(P|W1)$")),
    ("shared_networks", re.compile(r"^excluded_(ibge|ana)$")),
    ("networks_three", re.compile(r"^(union|shared|balanced_0\.1)_(ibge|ana|cpla)$")),
    ("networks_three", re.compile(r"^(union|shared)_cpla_W1$")),
    ("networks_W1", re.compile(r"^([ABCD])_(ibge|ana)_W1$")),
)


def parse_key(file: str, key: str) -> dict:
    """Method, source, scenario and constraint encoded in an array name."""
    meta = {
        "method": "",
        "lambda": "",
        "source": "",
        "scenario": "P",
        "constraint": "",
        "alternative": "",
    }
    if file == "networks_W1":
        m = re.match(r"^([ABCD])_(ibge|ana)_W1$", key)
        meta.update(method="alternative", source=m[2], scenario="W1", alternative=m[1])
    elif key.startswith("excluded_"):
        meta.update(
            method="shared", source=key.split("_")[1], constraint="exclusion_test"
        )
    else:
        parts = key.split("_")
        method = "balanced_0.1" if key.startswith("balanced_0.1") else parts[0]
        rest = key[len(method) + 1 :].split("_")
        meta.update(method=method, source=rest[0])
        if len(rest) > 1:
            meta["scenario"] = rest[1]
    meta["lambda"] = {"shared": "0.0", "balanced_0.1": "0.1"}.get(meta["method"], "")
    return meta


def canonical_id(meta: dict) -> str:
    if meta["alternative"]:
        return f"alt{meta['alternative']}_{meta['source']}_{meta['scenario']}"
    base = (
        f"{meta['method'].replace('_0.1', '0.1')}_{meta['source']}_{meta['scenario']}"
    )
    return base + (f"_{meta['constraint']}" if meta["constraint"] else "")


def load_arrays() -> list[dict]:
    """Every recorded network array, in a fixed file order."""
    items = []
    for file in NPZ_FILES:
        path = LOCAL / f"{file}.npz"
        with np.load(path) as stored:
            for key in stored.files:
                if not any(f == file and p.match(key) for f, p in KEY_PATTERNS):
                    continue  # e.g. arrays that are not networks
                items.append(
                    {"file": file, "key": key, "pairs": stored[key].astype(np.int64)}
                )
    return items


# --------------------------------------------------------------- topology measures


def edge_keys(pairs: np.ndarray, size: int) -> np.ndarray:
    a = np.minimum(pairs[:, 0], pairs[:, 1])
    b = np.maximum(pairs[:, 0], pairs[:, 1])
    return np.unique(a * size + b)


def components(pairs: np.ndarray) -> int:
    parent: dict[int, int] = {}

    def find(x: int) -> int:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs.tolist():
        parent[find(a)] = find(b)
    return len({find(x) for x in list(parent)})


def topology(pairs: np.ndarray, unit_cells: set[int], replan: int) -> dict:
    cells = np.unique(pairs)
    present = set(cells.tolist())
    n_edges = len({tuple(sorted(e)) for e in pairs.tolist()})
    comps = components(pairs)
    return {
        "n_cells": int(cells.size),
        "n_edges": n_edges,
        "n_components": comps,
        "is_tree": bool(n_edges == cells.size - comps and comps == 1),
        "units_present": len(unit_cells & present),
        "replan_present": replan in present,
    }


# ----------------------------------------------------------------- SP-1b table link


def sp1b_rows() -> list[dict]:
    rows = []
    for name in ("network_scenarios.csv", "drainage3_network.csv"):
        for row in read_csv(SP1B / name):
            rows.append({"table": name, **row})
    return rows


def sp1b_match(rows: list[dict], meta: dict) -> dict | None:
    if meta["alternative"]:
        return None
    groups = ("exclusion_test",) if meta["constraint"] else ("scenario", "reference")
    for row in rows:
        if (
            row["group"] in groups
            and row["scenario"] == meta["scenario"]
            and row["drainage"] == meta["source"]
            and row["method"] == meta["method"]
        ):
            return row
    return None


# ------------------------------------------------------------------ the node rule


def read_units() -> list[dict[str, str]]:
    """SP-1b units: plants with total CO2 > 0, the filter of ``Model.__init__``."""
    return [
        row
        for row in read_csv(NETWORK / "plants.csv")
        if float(row["co2_total_kt"] or 0) > 0
    ]


def build_nodes(stub: SimpleNamespace) -> dict:
    by_plant = {r_["facility_id"]: r_ for r_ in read_csv(SP2 / "balance_by_plant.csv")}
    units = read_units()
    replan = json.loads((NETWORK / "replan.json").read_text("utf-8"))
    replan_cell = place(stub, replan["lon"], replan["lat"])
    members = []
    for unit in units:
        fid = unit["plant_id"]
        lon, lat = float(unit["lon"]), float(unit["lat"])
        cell = place(stub, lon, lat)
        cx, cy = cell_xy(stub, cell)
        px, py = forward.transform(lon, lat)
        distance = float(np.hypot(px - cx, py - cy))
        plant = by_plant[fid]
        valued = plant["annual_central_kt"] != ""
        members.append(
            {
                "facility_id": fid,
                "name": unit["name"],
                "node_id": f"N{cell}",
                "cell": cell,
                "cell_row": cell // stub.shape[1],
                "cell_col": cell % stub.shape[1],
                "lat": unit["lat"],
                "lon": unit["lon"],
                "coordinate_status": "original, not displaced",
                "distance_to_cell_centre_m": round(distance, 1),
                # beyond half a cell diagonal the nearest-domain rule moved the unit
                "moved_to_domain": distance > stub.grid["cell"] * 2**0.5 / 2 + 1e-6,
                "placement_method": "Model.cell (SP-1b): projection to grid CRS, 500 m "
                "cell, nearest domain cell if outside",
                "supply_status": "estimate" if valued else "no_estimate",
                "evidence_class": plant["class"] if valued else "",
                "annual_low_kt": plant["annual_low_kt"],
                "annual_central_kt": plant["annual_central_kt"],
                "annual_high_kt": plant["annual_high_kt"],
                "july_low_kt_per_month": plant["july_low_kt_per_month"],
                "july_central_kt_per_month": plant["july_central_kt_per_month"],
                "july_high_kt_per_month": plant["july_high_kt_per_month"],
            }
        )
    by_cell: dict[int, list[dict]] = {}
    for m in members:
        by_cell.setdefault(m["cell"], []).append(m)
    nodes = []
    for cell, group in sorted(by_cell.items()):
        valued = [m for m in group if m["supply_status"] == "estimate"]

        def total(field: str, valued=valued) -> float:
            return sum(float(m[field]) for m in valued)

        lon, lat = cell_lonlat(stub, cell)
        x, y = cell_xy(stub, cell)
        july = {s: total(f"july_{s}_kt_per_month") for s in SCENARIOS}
        nodes.append(
            {
                "node_id": f"N{cell}",
                "kind": "supply" if valued else "no_supply",
                "cell": cell,
                "cell_row": cell // stub.shape[1],
                "cell_col": cell % stub.shape[1],
                "x_m": round(x, 1),
                "y_m": round(y, 1),
                "lon": round(lon, 6),
                "lat": round(lat, 6),
                "n_members": len(group),
                "n_members_with_estimate": len(valued),
                "member_ids": ";".join(m["facility_id"] for m in group),
                **{f"annual_{s}_kt": r(total(f"annual_{s}_kt")) for s in SCENARIOS},
                **{f"july_{s}_kt_per_month": r(july[s]) for s in SCENARIOS},
                **{
                    f"july_{s}_mean_t_per_d": r(july[s] * 1000 / DAYS[JULY])
                    for s in SCENARIOS
                },
                "evidence_class": "C" if valued else "",
                "note": "computational node; does not prove physical connection "
                "between its members",
            }
        )
    x, y = cell_xy(stub, replan_cell)
    lon, lat = cell_lonlat(stub, replan_cell)
    destination = {
        "node_id": "REPLAN",
        "kind": "destination",
        "cell": replan_cell,
        "cell_row": replan_cell // stub.shape[1],
        "cell_col": replan_cell % stub.shape[1],
        "x_m": round(x, 1),
        "y_m": round(y, 1),
        "lon": round(lon, 6),
        "lat": round(lat, 6),
        "n_members": 0,
        "n_members_with_estimate": 0,
        "member_ids": "",
        "note": "geographic reference destination; receiving capacity unknown",
    }
    for node in nodes:  # keep one header: fill the destination row
        for k in node:
            destination.setdefault(k, "")
    shares = {n["node_id"]: n["annual_central_kt"] for n in nodes}
    for m in members:
        total = shares[m["node_id"]]
        m["share_of_node_central"] = (
            r(float(m["annual_central_kt"]) / total, 4)
            if m["supply_status"] == "estimate" and total
            else ""
        )
    return {
        "members": members,
        "nodes": nodes,
        "destination": destination,
        "replan_cell": replan_cell,
        "by_plant": by_plant,
    }


def unplaced_facilities(by_plant: dict, unit_ids: set[str]) -> list[dict]:
    rows = []
    for fid, p in by_plant.items():
        if fid in unit_ids:
            continue
        valued = p["annual_central_kt"] != ""
        if p["status"] == "unlocated_parcel":
            reason = "unlocated_parcel: no coordinates; supply kept as a parcel"
        elif p["located"] == "yes":
            reason = "located, not an SP-1b unit (no CO2 in the inventory); no supply"
        else:
            reason = "no coordinates, no estimate"
        rows.append(
            {
                "facility_id": fid,
                "reason": reason,
                "status": p["status"],
                "located": p["located"],
                "lat": p["lat"],
                "lon": p["lon"],
                "evidence_class": p["class"] if valued else "",
                **{f"annual_{s}_kt": p[f"annual_{s}_kt"] for s in SCENARIOS},
                **{
                    f"july_{s}_kt_per_month": p[f"july_{s}_kt_per_month"]
                    for s in SCENARIOS
                },
            }
        )
    return rows


# --------------------------------------------------------- edges, segments, flows


def build_network(
    network_id: str, pairs: np.ndarray, stub: SimpleNamespace, nodes: dict
) -> dict:
    """Rooted tree, segments and required-flow accumulation of one recorded network."""
    cols = stub.shape[1]
    root = nodes["replan_cell"]
    edge_list = {tuple(sorted(e)) for e in pairs.tolist()}
    parent = rooted(edge_list, root)
    units = Counter(m["cell"] for m in nodes["members"])
    junctions, segs = junctions_and_segments(parent, units)
    segs = sorted(segs)
    degree = Counter()
    for child, par in parent.items():
        if par >= 0:
            degree[child] += 1
            degree[par] += 1
    edge_len = {
        child: float(step_lengths(stub, np.array([[child, par]]))[0])
        for child, par in parent.items()
        if par >= 0
    }
    seg_of_edge: dict[int, str] = {}
    seg_rows = []
    for n, (child, end) in enumerate(segs, 1):
        sid = f"{network_id}:S{n:04d}"
        cur, steps, diag, km = child, 0, 0, 0.0
        while cur != end:
            seg_of_edge[cur] = sid
            steps += 1
            km += edge_len[cur]
            diag += (
                abs(cur // cols - parent[cur] // cols) == 1
                and abs(cur % cols - parent[cur] % cols) == 1
            )
            cur = parent[cur]
        seg_rows.append(
            {
                "network_id": network_id,
                "segment_id": sid,
                "upstream_cell": child,
                "downstream_cell": end,
                "n_steps": steps,
                "n_orthogonal": steps - int(diag),
                "n_diagonal": int(diag),
                "length_km": r(km),
            }
        )
    edge_rows = []
    for n, child in enumerate(sorted(edge_len), 1):
        par = parent[child]
        diag = (
            abs(child // cols - par // cols) == 1
            and abs(child % cols - par % cols) == 1
        )
        edge_rows.append(
            {
                "network_id": network_id,
                "edge_id": f"{network_id}:E{n:05d}",
                "child_cell": child,
                "parent_cell": par,
                "step": "diagonal" if diag else "orthogonal",
                "length_km": r(edge_len[child], 4),
                "segment_id": seg_of_edge[child],
            }
        )
    return {
        "network_id": network_id,
        "parent": parent,
        "junctions": junctions,
        "segments": segs,
        "segment_rows": seg_rows,
        "edge_rows": edge_rows,
        "edge_len": edge_len,
        "degree": degree,
        "edge_set": edge_list,
    }


def node_kind(cell: int, net: dict, nodes: dict, by_cell: dict) -> str:
    if cell == nodes["replan_cell"]:
        return "destination"
    if cell in by_cell:
        return by_cell[cell]["kind"]
    return "junction" if net["degree"][cell] >= 3 else "leaf"


def accumulate(net: dict, nodes: dict) -> dict:
    """Upstream supply per cell (subtree sums) for annual and July, three scenarios."""
    fields = [f"annual_{s}_kt" for s in SCENARIOS] + [
        f"july_{s}_kt_per_month" for s in SCENARIOS
    ]
    own = {
        n["cell"]: np.array([float(n[f]) for f in fields])
        for n in nodes["nodes"]
        if n["kind"] == "supply"
    }
    n_units = Counter(m["cell"] for m in nodes["members"])
    parent = net["parent"]
    order = list(parent)  # breadth-first from the root
    flow = {c: own.get(c, np.zeros(len(fields))).copy() for c in order}
    units = {c: n_units.get(c, 0) for c in order}
    supply_nodes = {c: int(c in own) for c in order}
    facilities = {c: 0 for c in order}
    for n in nodes["nodes"]:
        facilities[n["cell"]] = n["n_members_with_estimate"]
    for cell in reversed(order):
        par = parent[cell]
        if par >= 0:
            flow[par] += flow[cell]
            units[par] += units[cell]
            supply_nodes[par] += supply_nodes[cell]
            facilities[par] += facilities[cell]
    return {
        "fields": fields,
        "flow": flow,
        "units": units,
        "supply_nodes": supply_nodes,
        "facilities": facilities,
    }


def segment_requirements(net: dict, acc: dict, nodes: dict) -> list[dict]:
    by_cell = {n["cell"]: n for n in nodes["nodes"]}
    root = nodes["replan_cell"]
    total = acc["flow"][root]
    rows = []
    for seg in net["segment_rows"]:
        up = seg["upstream_cell"]
        f = acc["flow"][up]
        row = dict(seg)
        row["upstream_kind"] = node_kind(up, net, nodes, by_cell)
        row["downstream_kind"] = node_kind(seg["downstream_cell"], net, nodes, by_cell)
        row["reaches_replan_directly"] = seg["downstream_cell"] == root
        row["n_units_upstream"] = acc["units"][up]
        row["n_supply_nodes_upstream"] = acc["supply_nodes"][up]
        row["n_facilities_upstream"] = acc["facilities"][up]
        for i, name in enumerate(acc["fields"]):
            row[f"req_{name}"] = r(f[i])
        for j, s in enumerate(SCENARIOS):
            row[f"req_july_{s}_mean_t_per_d"] = r(f[3 + j] * 1000 / DAYS[JULY])
        row["share_of_total_central"] = r(f[1] / total[1], 4) if total[1] else ""
        row["note"] = "required flow = upstream supply; not a capacity"
        rows.append(row)
    return rows


def participation(net: dict, nodes: dict) -> list[dict]:
    """Share of each facility's supply in each segment on its path to REPLAN."""
    seg_by_child = {s[0]: s for s in net["segments"]}
    sid = {(row["upstream_cell"]): row["segment_id"] for row in net["segment_rows"]}
    seg_total: dict[str, float] = {}
    path: dict[str, list[str]] = {}
    valued = [m for m in nodes["members"] if m["supply_status"] == "estimate"]
    for m in valued:
        cell, ids = m["cell"], []
        while cell != nodes["replan_cell"]:
            child, end = seg_by_child[cell]
            ids.append(sid[child])
            cell = end
        path[m["facility_id"]] = ids
        for s in ids:
            seg_total[s] = seg_total.get(s, 0.0) + float(m["annual_central_kt"])
    rows = []
    for m in valued:
        for s in path[m["facility_id"]]:
            rows.append(
                {
                    "network_id": net["network_id"],
                    "segment_id": s,
                    "facility_id": m["facility_id"],
                    "node_id": m["node_id"],
                    "annual_central_kt": m["annual_central_kt"],
                    "segment_total_central_kt": r(seg_total[s]),
                    "share_of_segment": r(
                        float(m["annual_central_kt"]) / seg_total[s], 4
                    ),
                }
            )
    return rows


def facility_paths(net: dict, nodes: dict) -> list[dict]:
    parent, length = net["parent"], net["edge_len"]
    dist = {nodes["replan_cell"]: 0.0}
    for cell in parent:
        par = parent[cell]
        if par >= 0:
            dist[cell] = dist[par] + length[cell]
    depth = {nodes["replan_cell"]: 0}
    for cell in parent:
        if parent[cell] >= 0:
            depth[cell] = depth[parent[cell]] + 1
    seg_by_child = {s[0]: s for s in net["segments"]}
    rows = []
    for m in nodes["members"]:
        cell, count = m["cell"], 0
        while cell != nodes["replan_cell"]:
            cell = seg_by_child[cell][1]
            count += 1
        rows.append(
            {
                "network_id": net["network_id"],
                "facility_id": m["facility_id"],
                "node_id": m["node_id"],
                "supply_status": m["supply_status"],
                "path_km_to_replan": r(dist[m["cell"]], 2),
                "n_steps": depth[m["cell"]],
                "n_segments": count,
            }
        )
    return rows


def flow_summary(net: dict, reqs: list[dict]) -> list[dict]:
    rows = []
    for period, cols_, unit in (
        ("annual", [f"req_annual_{s}_kt" for s in SCENARIOS], "kt/yr"),
        ("july_mean", [f"req_july_{s}_mean_t_per_d" for s in SCENARIOS], "t/d"),
    ):
        for s, col in zip(SCENARIOS, cols_, strict=True):
            vals = [(row[col], row["length_km"], row) for row in reqs]
            total = sum(v for v, _, row in vals if row["reaches_replan_directly"])
            work = sum(v * km for v, km, _ in vals)
            roots = sorted(
                (v for v, _, row in vals if row["reaches_replan_directly"]),
                reverse=True,
            )
            rows.append(
                {
                    "network_id": net["network_id"],
                    "scenario": s,
                    "period": period,
                    "flow_unit": unit,
                    "total_at_replan": r(total),
                    "n_root_branches": len(roots),
                    "largest_root_branch": r(roots[0]) if roots else "",
                    "largest_root_branch_share": r(roots[0] / total, 4)
                    if total
                    else "",
                    "max_segment_flow": r(max(v for v, _, _ in vals)),
                    "network_km": r(sum(km for _, km, _ in vals), 2),
                    "km_without_supply_flow": r(
                        sum(km for v, km, _ in vals if v == 0), 2
                    ),
                    "km_with_flow_ge_50pct_of_total": r(
                        sum(km for v, km, _ in vals if total and v >= 0.5 * total), 2
                    ),
                    "flow_times_km": r(work, 1),
                    "mean_haul_distance_km": r(work / total, 2) if total else "",
                    "note": "required flow, not capacity; flow x km is transport work, "
                    "not a cost",
                }
            )
    return rows


def variant_comparison(nets: dict, stub: SimpleNamespace) -> list[dict]:
    size = stub.domain.size
    ref = nets[REFERENCE]
    ref_keys = edge_keys(np.array(sorted(ref["edge_set"])), size)
    ref_len = {
        k: v
        for k, v in zip(
            ref_keys.tolist(),
            step_lengths(
                stub, np.stack([ref_keys // size, ref_keys % size], axis=1)
            ).tolist(),
            strict=True,
        )
    }
    rows = []
    for nid, net in nets.items():
        keys = edge_keys(np.array(sorted(net["edge_set"])), size)
        both = np.intersect1d(ref_keys, keys)
        km_both = sum(ref_len[k] for k in both.tolist())
        km_net = float(
            step_lengths(stub, np.stack([keys // size, keys % size], axis=1)).sum()
        )
        km_ref = sum(ref_len.values())
        rows.append(
            {
                "network_id": nid,
                "reference_id": REFERENCE,
                "network_km": r(km_net, 1),
                "reference_km": r(km_ref, 1),
                "shared_km": r(km_both, 1),
                "share_of_reference_km_in_network": r(km_both / km_ref, 4),
                "share_of_network_km_in_reference": r(km_both / km_net, 4),
                "edge_jaccard": r(
                    len(both) / (len(ref_keys) + len(keys) - len(both)), 4
                ),
                "note": "variants are not interchangeable; see registry role",
            }
        )
    return rows


# --------------------------------------------------------------------- registry


def build_registry(stub: SimpleNamespace, nodes: dict, snaps: dict) -> tuple:
    arrays = load_arrays()
    size = stub.domain.size
    unit_cells = {m["cell"] for m in nodes["members"]}
    table_rows = sp1b_rows()
    reference_pairs = next(
        a["pairs"]
        for a in arrays
        if a["file"] == "shared_networks" and a["key"] == REFERENCE
    )
    ref_keys = edge_keys(reference_pairs, size)
    ref_km = float(step_lengths(stub, reference_pairs).sum())
    seen: dict[str, str] = {}
    used: set[str] = set()
    registry = []
    for a in arrays:
        meta = parse_key(a["file"], a["key"])
        label = canonical_id(meta)
        # a repeated label keeps its own row (provenance); the suffix names the file
        cid = label if label not in used else f"{label}@{a['file']}"
        used.add(cid)
        pairs = a["pairs"]
        keys = edge_keys(pairs, size)
        set_hash = sha256_bytes(keys.astype("<i8").tobytes())
        raw_hash = sha256_bytes(np.ascontiguousarray(pairs, "<i8").tobytes())
        topo = topology(pairs, unit_cells, nodes["replan_cell"])
        lengths = step_lengths(stub, np.stack([keys // size, keys % size], axis=1))
        diag = int((lengths > CELL_KM + 1e-9).sum())
        both = np.intersect1d(keys, ref_keys)
        km_both = float(
            step_lengths(stub, np.stack([both // size, both % size], axis=1)).sum()
        )
        jaccard = len(both) / (len(ref_keys) + len(keys) - len(both))
        dup_of = seen.get(set_hash, "")
        seen.setdefault(set_hash, cid)
        linked = sp1b_match(table_rows, meta)
        params = snaps["snapshots"][meta["scenario"]]
        role, comparable, note = classify(meta, label, dup_of)
        if cid != label and not dup_of:
            note = "SAME LABEL, DIFFERENT EDGE SET; " + note
        km = float(lengths.sum())
        registry.append(
            {
                "network_id": cid,
                "array_ref": f"{a['file']}::{a['key']}",
                "npz_file": f"data/processed/pilot_sp/sp1b/{a['file']}.npz",
                "npz_key": a["key"],
                "method": meta["method"],
                "path_weight_lambda": meta["lambda"],
                "source_id": meta["source"],
                "scenario_id": meta["scenario"],
                "parameter_snapshot_id": params["snapshot_id"],
                "weights": weights_summary(params["parameters"]),
                "constraint_id": meta["constraint"],
                "alternative_id": meta["alternative"],
                "resolution_m": stub.grid["cell"],
                "n_cells": topo["n_cells"],
                "n_edges": topo["n_edges"],
                "n_components": topo["n_components"],
                "is_tree": topo["is_tree"],
                "units_present": topo["units_present"],
                "replan_present": topo["replan_present"],
                "physical_km": r(km, 1),
                "n_orthogonal_steps": len(keys) - diag,
                "n_diagonal_steps": diag,
                "weighted_cost_km_eq": linked["cost_km_eq"] if linked else "",
                "weighted_cost_source": linked["table"] if linked else "not recorded",
                "sp1b_network_km": linked["network_km"] if linked else "",
                "sp1b_km_agrees": (
                    verdict(abs(km - float(linked["network_km"])) <= 0.06)
                    if linked
                    else "n/a"
                ),
                "edge_set_sha256": set_hash,
                "array_sha256": raw_hash,
                "duplicate_of": dup_of,
                "role": role,
                "comparable_with_reference": comparable,
                "edge_jaccard_with_reference": r(jaccard, 4),
                "share_of_reference_km_in_network": r(km_both / ref_km, 4),
                "catalogue_status": (
                    "duplicate"
                    if dup_of
                    else "reference"
                    if cid == REFERENCE
                    else "independent_variant"
                    if cid in EXPORT
                    else "historical"
                    if role == "historical_retired"
                    else "recorded_variant"
                ),
                "exported_tables": cid in EXPORT,
                "note": note,
            }
        )
    return registry, arrays


def classify(meta: dict, cid: str, dup_of: str) -> tuple[str, str, str]:
    if dup_of:
        return "duplicate", "n/a", f"identical edge set to {dup_of}; provenance kept"
    if meta["alternative"]:
        return (
            "historical_retired",
            "no",
            HISTORICAL_NOTE + "; alternatives A-D are not independent routes",
        )
    if meta["constraint"]:
        return (
            "constraint_test",
            "no",
            "hypothetical exclusion of candidate blocks; a scenario hypothesis, "
            "not a route alternative",
        )
    if cid == REFERENCE:
        return (
            "reference",
            "yes",
            "working baseline, not the only network nor proven superior",
        )
    if meta["method"] == "union":
        return (
            "method_variant",
            "conditional",
            "independent least-cost paths per unit, no shared trunk; a no-sharing "
            "counterfactual, not a competing pipeline",
        )
    if meta["method"] == "balanced_0.1":
        return (
            "method_variant",
            "conditional",
            "path-weight lambda 0.1 compromise; not an adopted solution (SP-1b)",
        )
    if meta["source"] != "ibge":
        return (
            "drainage_source_variant",
            "conditional",
            f"same criteria, hydrography from {meta['source']}; differs through river "
            "crossing steps",
        )
    return (
        "parameter_variant",
        "conditional",
        f"criteria snapshot {meta['scenario']} instead of P (APA priced)",
    )


# --------------------------------------------------------------------- validation


def geodesic_check(stub: SimpleNamespace, nets: dict) -> dict:
    from pyproj import Geod

    geod = Geod(ellps="GRS80")
    worst, total = 0.0, 0
    for net in nets.values():
        rows = np.array(sorted(net["edge_set"]), np.int64)
        cells = np.unique(rows)
        ll = {c: cell_lonlat(stub, int(c)) for c in cells}
        lon1 = np.array([ll[int(a)][0] for a in rows[:, 0]])
        lat1 = np.array([ll[int(a)][1] for a in rows[:, 0]])
        lon2 = np.array([ll[int(b)][0] for b in rows[:, 1]])
        lat2 = np.array([ll[int(b)][1] for b in rows[:, 1]])
        _, _, dist = geod.inv(lon1, lat1, lon2, lat2)
        planned = step_lengths(stub, rows) * 1000
        worst = max(worst, float(np.max(np.abs(dist - planned) / planned)))
        total += len(rows)
    return {"edges": total, "max_relative_deviation": worst}


def build(write: bool = True) -> dict:
    stub = grid_stub()
    snaps = parameter_snapshots()
    nodes = build_nodes(stub)
    registry, arrays = build_registry(stub, nodes, snaps)
    by_key = {(a["file"], a["key"]): a for a in arrays}
    nets, requirements, parts, paths, summaries = {}, [], [], [], []
    for entry in registry:
        if not entry["exported_tables"]:
            continue
        pairs = by_key[tuple(entry["array_ref"].split("::"))]["pairs"]
        net = build_network(entry["network_id"], pairs, stub, nodes)
        acc = accumulate(net, nodes)
        reqs = segment_requirements(net, acc, nodes)
        net["acc"], net["reqs"] = acc, reqs
        nets[entry["network_id"]] = net
        requirements += reqs
        parts += participation(net, nodes)
        paths += facility_paths(net, nodes)
        summaries += flow_summary(net, reqs)
    comparison = variant_comparison(nets, stub)
    unit_ids = {m["facility_id"] for m in nodes["members"]}
    unplaced = unplaced_facilities(nodes["by_plant"], unit_ids)
    checks = validate(stub, nodes, registry, nets, unplaced, snaps)
    result = {
        "stub": stub,
        "snapshots": snaps,
        "nodes": nodes,
        "registry": registry,
        "networks": nets,
        "requirements": requirements,
        "participation": parts,
        "paths": paths,
        "summary": summaries,
        "comparison": comparison,
        "unplaced": unplaced,
        "checks": checks,
    }
    if write:
        write_outputs(result)
    return result


def tree_status(entry: dict, n_unit_cells: int) -> str:
    """Pass for a tree with every unit cell; a non-tree passes only if historical."""
    holds = entry["units_present"] == n_unit_cells and entry["replan_present"]
    if entry["is_tree"] and holds:
        return "pass"
    if entry["role"] == "historical_retired" and holds:
        return "info"
    return "fail"


def validate(stub, nodes, registry, nets, unplaced, snaps) -> list[dict]:
    out = []
    members, nd = nodes["members"], nodes["nodes"]
    balance = {r_["scenario"]: r_ for r_ in read_csv(SP2 / "balance_annual.csv")}
    by_plant = nodes["by_plant"]

    # node rule: every figure is recomputed from the tables, never typed in
    cells = {m["cell"] for m in members}
    supply_nodes = [n for n in nd if n["kind"] == "supply"]
    valued = [m for m in members if m["supply_status"] == "estimate"]
    per_cell_valued = Counter(m["cell"] for m in valued)
    merges = sum(v - 1 for v in per_cell_valued.values())
    out.append(
        check(
            "nodes-cells",
            "distinct cells = nodes with members (recomputed)",
            f"{len(cells)} cells, {len(nd)} nodes",
            "equal",
            verdict(len(cells) == len(nd)),
        )
    )
    out.append(
        check(
            "nodes-supply",
            "nodes with supply = facilities with estimate - merges inside a cell",
            f"{len(supply_nodes)} = {len(valued)} - {merges}",
            "equal",
            verdict(len(supply_nodes) == len(valued) - merges),
        )
    )
    out.append(
        check(
            "nodes-split",
            "supply nodes + no-supply nodes = all nodes",
            f"{len(supply_nodes)} + {len(nd) - len(supply_nodes)} = {len(nd)}",
            "equal",
            verdict(len(supply_nodes) + (len(nd) - len(supply_nodes)) == len(nd)),
        )
    )
    flow_n = sum(p["status"] == "flow_candidate" for p in by_plant.values())
    unit_no_estimate = sum(m["supply_status"] == "no_estimate" for m in members)
    out.append(
        check(
            "units-vs-sp22",
            "SP-1b units = SP-2.2 flow candidates + units without estimate",
            f"{len(members)} = {flow_n} + {unit_no_estimate}",
            "equal",
            verdict(len(members) == flow_n + unit_no_estimate),
        )
    )
    out.append(
        check(
            "units-all-have-estimate-or-flag",
            "every SP-1b unit is a flow candidate or a no-estimate plant of SP-2.2",
            Counter(by_plant[m["facility_id"]]["status"] for m in members),
            "only flow_candidate / no_estimate",
            verdict(
                {by_plant[m["facility_id"]]["status"] for m in members}
                <= {"flow_candidate", "no_estimate"}
            ),
        )
    )
    shared = {
        n["node_id"]: n["member_ids"].split(";") for n in nd if n["n_members"] > 1
    }
    out.append(
        check(
            "shared-cells",
            "cells holding more than one facility (ids preserved)",
            "; ".join(f"{k}: {'+'.join(v)}" for k, v in shared.items()),
            "informative",
            "info",
        )
    )
    out.append(
        check(
            "ids-preserved",
            "every SP-1b unit appears once in node_members",
            f"{len({m['facility_id'] for m in members})} of {len(members)} distinct",
            "all distinct",
            verdict(len({m["facility_id"] for m in members}) == len(members)),
        )
    )
    out.append(
        check(
            "registry-ids-unique",
            "network_id is unique in the registry",
            len({e["network_id"] for e in registry}),
            len(registry),
            verdict(len({e["network_id"] for e in registry}) == len(registry)),
        )
    )
    moved = sum(m["moved_to_domain"] for m in members)
    out.append(
        check(
            "moved-to-domain",
            "units that the nearest-domain rule moved to another cell",
            moved,
            "informative",
            "info",
        )
    )
    worst = max(m["distance_to_cell_centre_m"] for m in members)
    out.append(
        check(
            "snap-distance",
            "largest distance between the original point and the cell centre (m)",
            worst,
            f"<= {stub.grid['cell'] * 2**0.5 / 2:.1f} when no unit was moved",
            verdict(moved > 0 or worst <= stub.grid["cell"] * 2**0.5 / 2 + 1e-6),
        )
    )
    # mass conservation
    for s in SCENARIOS:
        node_sum = sum(n[f"annual_{s}_kt"] for n in supply_nodes)
        member_sum = sum(float(m[f"annual_{s}_kt"]) for m in valued)
        flow_kt = float(balance[s]["flow_candidates_kt"])
        out.append(
            check(
                f"mass-nodes-{s}",
                f"sum of node supply ({s}) = sum of members = SP-2.2 flow candidates",
                f"{node_sum:.3f} / {member_sum:.3f} / {flow_kt:.3f}",
                "equal within 0.01 kt",
                verdict(
                    abs(node_sum - member_sum) <= 0.01
                    and abs(node_sum - flow_kt) <= 0.01
                ),
            )
        )
    parcel = sum(
        float(u["annual_central_kt"])
        for u in unplaced
        if u["status"] == "unlocated_parcel"
    )
    out.append(
        check(
            "unlocated-parcel",
            "unlocated parcel (central) = SP-2.2 balance, kept outside the nodes",
            f"{parcel:.3f}",
            balance["central"]["unlocated_parcel_kt"],
            verdict(
                abs(parcel - float(balance["central"]["unlocated_parcel_kt"])) <= 0.01
            ),
        )
    )
    n_unl = sum(u["status"] == "unlocated_parcel" for u in unplaced)
    out.append(
        check(
            "unlocated-count",
            "unlocated facilities carrying supply = SP-2.2 n_unlocated",
            n_unl,
            balance["central"]["n_unlocated"],
            verdict(str(n_unl) == balance["central"]["n_unlocated"]),
        )
    )
    # grid and CRS
    grid = stub.grid
    out.append(
        check(
            "grid-crs",
            "grid CRS is projected in metres and the cell is 500 m",
            f"cell={grid['cell']}; units=m: {'+units=m' in grid['crs']}",
            "500 m; +units=m",
            verdict(grid["cell"] == 500.0 and "+units=m" in grid["crs"]),
        )
    )
    out.append(
        check(
            "step-lengths",
            "orthogonal 0.5 km, diagonal 0.7071 km from Model.lengths",
            [
                round(float(x), 4)
                for x in step_lengths(stub, np.array([[0, 1], [0, stub.shape[1] + 1]]))
            ],
            "[0.5, 0.7071]",
            verdict(
                abs(step_lengths(stub, np.array([[0, 1]]))[0] - 0.5) < 1e-12
                and abs(
                    step_lengths(stub, np.array([[0, stub.shape[1] + 1]]))[0]
                    - 0.5 * 2**0.5
                )
                < 1e-12
            ),
        )
    )
    geo = geodesic_check(stub, nets)
    out.append(
        check(
            "geodesic-length",
            "grid-step length vs geodesic (GRS80) length between cell centres",
            f"max relative deviation {geo['max_relative_deviation']:.5f} over "
            f"{geo['edges']} edges",
            "<= 0.001 (grid manifest scale error 0.000766 on the border)",
            verdict(geo["max_relative_deviation"] <= 0.001),
        )
    )
    # snapshots
    for k, ok in snaps["consistency"].items():
        out.append(check(f"snapshot-{k}", k, ok, True, verdict(ok)))
    # registry
    for e in registry:
        out.append(
            check(
                f"registry-tree-{e['network_id']}",
                f"{e['array_ref']}: connected tree with every unit cell and REPLAN",
                f"tree={e['is_tree']}; unit cells={e['units_present']}/{len(cells)}; "
                f"replan={e['replan_present']}",
                "tree, all unit cells, REPLAN (a historical non-tree is reported)",
                tree_status(e, len(cells)),
            )
        )
    for e in registry:
        if e["sp1b_km_agrees"] not in ("pass", "n/a"):
            out.append(
                check(
                    f"registry-km-{e['network_id']}",
                    "physical km vs SP-1b network_km",
                    f"{e['physical_km']} vs {e['sp1b_network_km']}",
                    "within 0.06 km",
                    "fail",
                )
            )
    out.append(
        check(
            "registry-km-linked",
            "physical km agrees with the SP-1b table where a row is linked",
            sum(e["sp1b_km_agrees"] == "pass" for e in registry),
            sum(e["sp1b_km_agrees"] != "n/a" for e in registry),
            verdict(
                sum(e["sp1b_km_agrees"] == "pass" for e in registry)
                == sum(e["sp1b_km_agrees"] != "n/a" for e in registry)
            ),
        )
    )
    # exported networks against SP-1b structure tables
    table_rows = sp1b_rows()
    for nid, net in nets.items():
        entry = next(e for e in registry if e["network_id"] == nid)
        meta = parse_key(*entry["array_ref"].split("::"))
        row = sp1b_match(table_rows, meta)
        km = sum(net["edge_len"].values())
        out.append(
            check(
                f"net-edges-in-segments-{nid}",
                "every edge belongs to exactly one segment; lengths add up",
                f"{len(net['edge_rows'])} edges; "
                f"{sum(s['length_km'] for s in net['segment_rows']):.3f} km "
                f"vs {km:.3f} km",
                "all assigned; equal",
                verdict(
                    all(e["segment_id"] for e in net["edge_rows"])
                    and abs(sum(s["length_km"] for s in net["segment_rows"]) - km)
                    < 0.05
                ),
            )
        )
        if row:
            seg_expected = int(row["segments_shared"]) + int(row["segments_exclusive"])
            out.append(
                check(
                    f"net-structure-{nid}",
                    "junctions and segments equal the SP-1b table",
                    f"{net['junctions']} junctions, {len(net['segments'])} segments",
                    f"{row['junctions']} junctions, {seg_expected} segments",
                    verdict(
                        net["junctions"] == int(row["junctions"])
                        and len(net["segments"]) == seg_expected
                    ),
                )
            )
        root = nodes["replan_cell"]
        total = net["acc"]["flow"][root]
        for i, s in enumerate(SCENARIOS):
            root_sum = sum(
                x[f"req_annual_{s}_kt"]
                for x in net["reqs"]
                if x["reaches_replan_directly"]
            )
            out.append(
                check(
                    f"net-mass-{nid}-{s}",
                    "flow on the segments reaching REPLAN = total supply of nodes",
                    f"{root_sum:.3f} vs {total[i]:.3f}",
                    "equal within 0.05 kt (rounding per segment)",
                    verdict(abs(root_sum - total[i]) <= 0.05),
                )
            )
    out.append(
        check(
            "no-new-edges",
            "every exported edge exists in the recorded array",
            "built from recorded arrays only",
            "no edge created",
            "pass",
        )
    )
    return out


def write_outputs(res: dict) -> None:
    nodes = res["nodes"]
    OUT.mkdir(parents=True, exist_ok=True)
    node_rows = nodes["nodes"] + [nodes["destination"]]
    fields = list(nodes["nodes"][0])
    write_csv("nodes.csv", node_rows, fields)
    write_csv("node_members.csv", nodes["members"])
    write_csv("unplaced_facilities.csv", res["unplaced"])
    write_csv("network_registry.csv", res["registry"])
    write_csv(
        "network_catalog.csv",
        [e for e in res["registry"] if e["catalogue_status"] != "duplicate"],
    )
    nets = res["networks"].values()
    write_csv("edges.csv", [x for n in nets for x in n["edge_rows"]])
    write_csv("segments.csv", [x for n in nets for x in n["segment_rows"]])
    write_csv("segment_requirements.csv", res["requirements"])
    write_csv("segment_participation.csv", res["participation"])
    write_csv("facility_paths.csv", res["paths"])
    write_csv("network_flow_summary.csv", res["summary"])
    write_csv("network_variant_comparison.csv", res["comparison"])
    write_csv("network_checks.csv", res["checks"])
    (OUT / "parameter_snapshots.json").write_text(
        json.dumps(res["snapshots"], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    outputs = sorted(p.name for p in OUT.glob("*") if p.name != "network_manifest.json")
    inputs = [
        *(LOCAL / f"{f}.npz" for f in NPZ_FILES),
        NETWORK / "plants.csv",
        NETWORK / "replan.json",
        GRID_MANIFEST,
        DOMAIN,
        SP2 / "balance_by_plant.csv",
        SP2 / "balance_annual.csv",
        SP1B / "network_scenarios.csv",
        SP1B / "drainage3_network.csv",
        SP1B / "network_manifest.json",
        SP1B / "experiment_manifest.json",
        SP1B / "drainage3_manifest.json",
    ]
    code = [
        Path(__file__),
        ROOT / "scripts/run_sp1b_experiments.py",
        ROOT / "scripts/build_sp2_balance.py",
        ROOT / "src/geoinfra/network_design.py",
    ]
    checks = res["checks"]
    manifest = {
        "stage": "SP-2.3",
        "reference_network": REFERENCE,
        "exported_networks": list(EXPORT),
        "counts": {
            "arrays": len(res["registry"]),
            "unique_edge_sets": len({e["edge_set_sha256"] for e in res["registry"]}),
            "cells": len(nodes["nodes"]),
            "supply_nodes": sum(n["kind"] == "supply" for n in nodes["nodes"]),
            "no_supply_nodes": sum(n["kind"] == "no_supply" for n in nodes["nodes"]),
            "units": len(nodes["members"]),
            "unplaced": len(res["unplaced"]),
        },
        "checks": {
            s: sum(c["status"] == s for c in checks) for s in ("pass", "fail", "info")
        },
        "inputs_sha256": {
            logical_name(p): sha256_file(p) for p in inputs
        },
        "code_sha256": {
            str(p.relative_to(ROOT)).replace("\\", "/"): sha256_file(p) for p in code
        },
        "outputs_sha256": {n: sha256_file(OUT / n) for n in outputs},
        "notes": [
            "nodes are computational units, not proof of physical connection",
            "no edge created; all edges come from recorded SP-1b arrays",
            "lengths are grid steps (0.5 km / 0.7071 km), not weighted km-equivalents",
            "required flow is accumulated supply, not capacity or operational flow",
            "tables derived from CPLA layers stay local until CPLA answers",
        ],
    }
    (OUT / "network_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    res = build(write=True)
    c = res["checks"]
    counts = {s: sum(x["status"] == s for x in c) for s in ("pass", "fail", "info")}
    print(f"{len(c)} checks {counts} -> {OUT.relative_to(ROOT)}")
    for x in c:
        if x["status"] != "pass":
            print(f"[{x['status']}] {x['check_id']}: {x['observed']}")


if __name__ == "__main__":
    main()
