"""SP-2.5 / P3: location register of the 11 ANP producers without coordinates.

Reads the SP-1c/SP-2 tables (read only), the hand-written evidence input
``data/supply/sp2/locations/evidence_input.csv`` and, for cadastral facts, the raw
registry JSON kept outside the repository. Writes ``data/supply/sp2/locations/``.

Rules (project lead, 2026-12-15):

- classes A (confirmed), B (strongly corroborated), C (approximate), D (not located);
  A and B need an attributed point plus an independent confirmation, otherwise the
  point is demoted to C;
- the original coordinates are never moved; the 500 m cell comes from
  ``Model.cell`` (the SP-1b rule, via the SP-2.3 helpers) and the distance from the
  point to the cell centre is recorded because ``Model.cell`` snaps silently;
- proximity to the four recorded networks uses the SP-2.3 ``edges.csv`` (no NPZ):
  A/B give a potential-integration distance, C only an indicative diagnostic, D none;
- no edge is created, no supply value is changed, no network is touched.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_sp2_network as net  # noqa: E402

from geoinfra.paths import data_path

ROOT = net.ROOT
SP2 = net.SP2
LOC = SP2 / "locations"
NETWORKS = net.EXPORT
GRADE = {"A": 3, "B": 2, "C": 1}
STATUS = {
    "A": "confirmed",
    "B": "strongly_corroborated",
    "C": "approximate_candidate",
    "D": "not_located",
}
GRAPH = {
    "A": "eligible for spatial integration; no edge created",
    "B": "eligible for spatial integration; no edge created",
    "C": "diagnostic only; outside the spatial graph",
    "D": "outside the spatial graph; kept in the state aggregate balance",
}
TOLERANCE_KT = 0.06  # sp2_balance.csv carries one decimal
COINCIDENT_M = (
    500.0  # one grid cell: closer than this, two units are not distinguishable
)
SCENARIOS = ("low", "central", "high")

REGISTER_FIELDS = [
    "facility_id", "name_anp", "municipality", "cnpj", "supply_class",
    "supply_low_kt", "supply_central_kt", "supply_high_kt", "location_class",
    "location_status", "lat", "lon", "candidate_lat", "candidate_lon",
    "candidate_source", "position_crs", "position_uncertainty",
    "integration_eligible", "graph_status", "cadastral_situation",
    "cadastral_situation_date", "cadastral_reference_date",
    "cadastral_address_registered", "operation_evidence", "operation_note",
    "evidence_ids", "unassigned_candidates", "classification_note",
    "nearest_located_facility_id", "nearest_located_facility_m", "next_action",
]  # fmt: skip
PROXIMITY_FIELDS = [
    "facility_id", "location_class", "basis", "network_id", "point_x_m",
    "point_y_m", "cell", "point_to_cell_centre_m", "snapped_to_domain",
    "cell_in_network", "nearest_network_cell", "nearest_cell_distance_m",
    "nearest_edge_id", "nearest_edge_distance_m", "needs_extension",
    "interpretation",
]  # fmt: skip


# ------------------------------------------------------------------ small helpers


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def git_head() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
        )
        return out.stdout.strip()
    except OSError:
        return ""


def resolve(file_ref: str, data_root: Path) -> Path | None:
    if file_ref.startswith("repo:"):
        return data_path(file_ref[5:])
    if file_ref.startswith("data:"):
        return data_root / file_ref[5:]
    return None


def cadastral(data_root: Path, cnpj: str) -> dict[str, str]:
    """Only the fields needed; partner (QSA) data are never read."""
    path = data_root / "sp2_5_docs/p3_locations/cnpj_raw" / f"{cnpj}.json"
    raw = json.loads(path.read_text("utf-8"))
    address = ", ".join(
        str(raw.get(k) or "").strip()
        for k in ("descricao_tipo_de_logradouro", "logradouro", "numero", "bairro")
        if str(raw.get(k) or "").strip()
    )
    return {
        "situation": str(raw["descricao_situacao_cadastral"]),
        "situation_date": str(raw["data_situacao_cadastral"]),
        "address": f"{address}, {raw['municipio']}/{raw['uf']}, CEP {raw['cep']}",
    }


# ------------------------------------------------------------------ classification


def classify(rows: list[dict[str, str]]) -> tuple[str, dict[str, str] | None, str]:
    """Return (class, evidence row carrying the point, note). Pure function."""
    best: tuple[int, dict[str, str], str] | None = None
    for row in rows:
        if row["attributed"] != "yes" or row["supports_class"] not in GRADE:
            continue
        grade, note = row["supports_class"], ""
        if grade in ("A", "B") and row["independent_confirmation"] != "yes":
            grade, note = "C", "demoted: no independent confirmation recorded"
        if best is None or GRADE[grade] > best[0]:
            best = (GRADE[grade], row, grade + "|" + note)
    if best is None:
        return "D", None, ""
    letter, _, note = best[2].partition("|")
    return letter, best[1], note


# ------------------------------------------------------------------ geometry


def network_geometry(net_id: str, edges: list[dict[str, str]], stub) -> dict:
    sel = [e for e in edges if e["network_id"] == net_id]
    child = np.array([int(e["child_cell"]) for e in sel], np.int64)
    parent = np.array([int(e["parent_cell"]) for e in sel], np.int64)
    cells = np.unique(np.concatenate([child, parent]))
    xy = {int(c): net.cell_xy(stub, int(c)) for c in cells}
    a = np.array([xy[int(c)] for c in child])
    b = np.array([xy[int(c)] for c in parent])
    return {
        "cells": cells, "cell_set": set(cells.tolist()), "xy": xy,
        "a": a, "b": b, "edge_ids": [e["edge_id"] for e in sel],
    }  # fmt: skip


def point_to_segments(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ab = b - a
    denom = np.maximum((ab**2).sum(axis=1), 1e-12)
    t = np.clip(((p - a) * ab).sum(axis=1) / denom, 0.0, 1.0)
    proj = a + t[:, None] * ab
    return np.hypot(*(p - proj).T)


def locate(stub, lon: float, lat: float) -> dict:
    x, y = net.forward.transform(lon, lat)
    g = stub.grid
    col = int((x - g["x0"]) // g["cell"])
    row = int((g["y0"] - y) // g["cell"])
    inside = 0 <= row < stub.shape[0] and 0 <= col < stub.shape[1]
    raw_in_domain = bool(inside and stub.domain[row, col])
    cell = net.place(stub, lon, lat)
    cx, cy = net.cell_xy(stub, cell)
    return {
        "x": x, "y": y, "cell": cell, "d_cell": float(np.hypot(x - cx, y - cy)),
        "snapped": not raw_in_domain,
    }  # fmt: skip


def proximity_rows(fid: str, letter: str, point: dict, geoms: dict, stub) -> list[dict]:
    basis = "potential_integration" if letter in ("A", "B") else "indicative_candidate"
    meaning = (
        "spatial distance of a verified position to a recorded network; not a "
        "connection, ramal length or route"
        if letter in ("A", "B")
        else "indicative only: based on a candidate position of class C; not a "
        "connection distance and not a ramal extension"
    )
    out = []
    here = np.array([point["x"], point["y"]])
    for net_id, geom in geoms.items():
        centres = np.array([geom["xy"][int(c)] for c in geom["cells"]])
        dc = np.hypot(*(centres - here).T)
        i = int(dc.argmin())
        de = point_to_segments(here, geom["a"], geom["b"])
        j = int(de.argmin())
        in_net = point["cell"] in geom["cell_set"]
        out.append({
            "facility_id": fid, "location_class": letter, "basis": basis,
            "network_id": net_id, "point_x_m": round(point["x"], 1),
            "point_y_m": round(point["y"], 1), "cell": point["cell"],
            "point_to_cell_centre_m": round(point["d_cell"], 1),
            "snapped_to_domain": str(point["snapped"]).lower(),
            "cell_in_network": str(in_net).lower(),
            "nearest_network_cell": int(geom["cells"][i]),
            "nearest_cell_distance_m": round(float(dc[i]), 1),
            "nearest_edge_id": geom["edge_ids"][j],
            "nearest_edge_distance_m": round(float(de[j]), 1),
            "needs_extension": "no" if in_net else "yes",
            "interpretation": meaning,
        })  # fmt: skip
    return out


# ------------------------------------------------------------------ main


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", required=True, type=Path)
    data_root = parser.parse_args().data_root
    started = time.time()

    sp1c = ROOT / "data/supply/sp1c"
    inputs = {
        "data/supply/sp1c/facilities.csv": sp1c / "facilities.csv",
        "data/supply/sp1c/sp2_supply.csv": sp1c / "sp2_supply.csv",
        "data/supply/sp1c/sp2_balance.csv": sp1c / "sp2_balance.csv",
        "data/supply/sp2/network/unplaced_facilities.csv": (
            net.OUT / "unplaced_facilities.csv"
        ),
        "data/supply/sp2/network/edges.csv": net.OUT / "edges.csv",
        "data/supply/sp2/network/network_manifest.json": (
            net.OUT / "network_manifest.json"
        ),
        "data/networks/pilot_sp/sp1a/grid_manifest.json": net.GRID_MANIFEST,
        "data/processed/pilot_sp/grid500/domain.npz": net.DOMAIN,
        "data/supply/sp2/locations/evidence_input.csv": LOC / "evidence_input.csv",
    }  # fmt: skip
    hashes_in = {k: sha256(v) for k, v in inputs.items()}

    # The four recorded networks must be exactly those of SP-2.3.
    recorded = json.loads(
        inputs["data/supply/sp2/network/network_manifest.json"].read_text("utf-8")
    )["outputs_sha256"]["edges.csv"]
    if hashes_in["data/supply/sp2/network/edges.csv"] != recorded:
        raise SystemExit("edges.csv differs from the SP-2.3 manifest; stop")

    facilities = {
        r["facility_id"]: r for r in read_csv(inputs["data/supply/sp1c/facilities.csv"])
    }
    supply = {
        r["facility_id"]: r for r in read_csv(inputs["data/supply/sp1c/sp2_supply.csv"])
    }
    unplaced = read_csv(inputs["data/supply/sp2/network/unplaced_facilities.csv"])
    targets = sorted(
        r["facility_id"] for r in unplaced if r["status"] == "unlocated_parcel"
    )
    evidence_in = read_csv(LOC / "evidence_input.csv")
    stub = net.grid_stub()
    edges = read_csv(inputs["data/supply/sp2/network/edges.csv"])
    geoms = {n: network_geometry(n, edges, stub) for n in NETWORKS}

    placed = [
        r
        for r in facilities.values()
        if r["located"] == "yes" and r["lat"] and r["lon"]
    ]
    located_ids = [r["facility_id"] for r in placed]
    px, py = net.forward.transform(
        [float(r["lon"]) for r in placed], [float(r["lat"]) for r in placed]
    )
    located_xy = np.column_stack([px, py])

    register, proximity, evidence_out = [], [], []
    for fid in targets:
        fac, sup = facilities[fid], supply[fid]
        rows = [e for e in evidence_in if e["facility_id"] == fid]
        letter, carrier, note = classify(rows)
        cad = cadastral(data_root, fac["cnpj"])
        point, near_id, near_m = None, "", ""
        candidates = [
            f"{e['document_or_service']} (not attributed)"
            for e in rows
            if e["evidence_type"] == "candidate_unassigned_inventory_point"
        ]
        if carrier is not None:
            point = locate(stub, float(carrier["lon"]), float(carrier["lat"]))
            # Duplicate guard: a point that coincides with an inventory unit that is
            # already located cannot be told apart from that unit.
            xy_here = np.array([point["x"], point["y"]])
            dist = np.hypot(*(located_xy - xy_here).T)
            k = int(dist.argmin())
            near_id, near_m = located_ids[k], round(float(dist[k]), 1)
            if letter != "D" and dist[k] <= COINCIDENT_M:
                candidates.append(
                    f"{carrier['entity']} point lies {near_m} m from {near_id}, "
                    "an inventory unit already located (not attributed)"
                )
                note = (
                    f"demoted to D: point coincides with located unit {near_id} "
                    f"({near_m} m)"
                )
                letter, carrier = "D", None
            else:
                proximity += proximity_rows(fid, letter, point, geoms, stub)
        eligible = letter in ("A", "B")
        notes = [
            e["limitation"] for e in rows if e["evidence_type"] == "operation_note"
        ]
        register.append({
            "facility_id": fid, "name_anp": fac["name_anp"],
            "municipality": fac["municipality"], "cnpj": fac["cnpj"],
            "supply_class": sup["class"], "supply_low_kt": sup["supply_low_kt"],
            "supply_central_kt": sup["supply_central_kt"],
            "supply_high_kt": sup["supply_high_kt"], "location_class": letter,
            "location_status": STATUS[letter],
            "lat": carrier["lat"] if eligible else "",
            "lon": carrier["lon"] if eligible else "",
            "candidate_lat": carrier["lat"] if letter == "C" else "",
            "candidate_lon": carrier["lon"] if letter == "C" else "",
            "candidate_source": carrier["entity"] if letter == "C" else "",
            "position_crs": carrier["crs"] if carrier else "",
            "position_uncertainty": (
                "not quantified by the source" if carrier else ""
            ),
            "integration_eligible": "yes" if eligible else "no",
            "graph_status": GRAPH[letter], "cadastral_situation": cad["situation"],
            "cadastral_situation_date": cad["situation_date"],
            "cadastral_reference_date": "2026-12-15",
            "cadastral_address_registered": cad["address"],
            "operation_evidence": "none collected",
            "operation_note": " | ".join(notes),
            "evidence_ids": ";".join(e["evidence_id"] for e in rows),
            "unassigned_candidates": "; ".join(candidates),
            "classification_note": note,
            "nearest_located_facility_id": near_id,
            "nearest_located_facility_m": near_m,
            "next_action": {
                "C": "verify with an official source before any use in routes",
                "D": "no further search planned in this round",
            }.get(letter, "validate and keep the stated uncertainty"),
        })  # fmt: skip

    for e in evidence_in:
        ref = resolve(e["file_ref"], data_root) if e["file_ref"] else None
        e = dict(e)
        e["file_status"] = (
            "not_applicable" if ref is None else "found" if ref.exists() else "missing"
        )
        e["sha256"] = sha256(ref) if ref is not None and ref.exists() else ""
        evidence_out.append(e)

    # Supply reconciliation against the SP-2.2 / SP-1c parcel (read only).
    balance = {
        r["scenario"]: float(r["unlocated_plants_kt"])
        for r in read_csv(inputs["data/supply/sp1c/sp2_balance.csv"])
    }
    sums = {
        s: round(sum(float(r[f"supply_{s}_kt"]) for r in register), 3)
        for s in SCENARIOS
    }
    for s in SCENARIOS:
        if abs(sums[s] - balance[s]) > TOLERANCE_KT:
            raise SystemExit(f"parcel {s}: {sums[s]} vs {balance[s]}")

    # Summary by municipality and class, plus class totals.
    summary = []
    for r in register:
        summary.append({
            "municipality": r["municipality"], "location_class": r["location_class"],
            "n_facilities": 1, "supply_central_kt": r["supply_central_kt"],
            "integration_eligible": r["integration_eligible"],
        })  # fmt: skip
    for letter in "ABCD":
        sel = [r for r in register if r["location_class"] == letter]
        summary.append({
            "municipality": "ALL", "location_class": letter, "n_facilities": len(sel),
            "supply_central_kt": round(
                sum(float(r["supply_central_kt"]) for r in sel), 3
            ),
            "integration_eligible": "yes" if letter in "AB" else "no",
        })  # fmt: skip

    LOC.mkdir(parents=True, exist_ok=True)
    outputs = {
        "facility_location_register.csv": (register, REGISTER_FIELDS),
        "facility_location_evidence.csv": (
            evidence_out,
            list(evidence_in[0]) + ["file_status", "sha256"],
        ),
        "facility_network_proximity.csv": (proximity, PROXIMITY_FIELDS),
        "facility_location_summary.csv": (summary, list(summary[0])),
    }
    for name, (rows, fields) in outputs.items():
        write_csv(LOC / name, rows, fields)

    manifest = {
        "stage": "SP-2.5/P3",
        "executed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git_head": git_head(),
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
        },
        "counts": {
            "facilities": len(register),
            **{
                f"class_{c}": sum(r["location_class"] == c for r in register)
                for c in "ABCD"
            },
            "proximity_rows": len(proximity),
            "evidence_rows": len(evidence_out),
        },
        "supply_parcel_kt": {"computed": sums, "sp1c_balance": balance},
        "networks_used": list(NETWORKS),
        "networks_untouched": (
            "edges.csv hash equals the SP-2.3 manifest; no edge created"
        ),
        "inputs_sha256": hashes_in,
        "code_sha256": {
            "scripts/build_sp2_locations.py": sha256(Path(__file__)),
            "scripts/build_sp2_network.py": sha256(
                ROOT / "scripts/build_sp2_network.py"
            ),
        },
        "outputs_sha256": {n: sha256(LOC / n) for n in outputs},
        "external_files": [
            {"evidence_id": e["evidence_id"], "sha256": e["sha256"]}
            for e in evidence_out
            if e["sha256"]
        ],
        "wall_seconds": round(time.time() - started, 2),
        "notes": [
            "coordinates stay local; nothing here is published",
            "class C positions are diagnostic and never enter the graph",
            "a cadastral situation is not evidence of operation",
            "supply values are copied from SP-1c unchanged",
        ],
    }
    (LOC / "facility_locations_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest["counts"]), sums, balance)


if __name__ == "__main__":
    main()
