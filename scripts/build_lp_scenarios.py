"""Build the Lote 10B candidate-scenario matrices. No LP, no cost, no solver.

Offers, receiving limits and duct capacities are compared arithmetically. Editable
choices live in ``data/lp/es_candidate/assumptions.json``.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = DATA / "lp" / "es_candidate"
ASSUMPTIONS = OUTPUT / "assumptions.json"
EVIDENCE = DATA / "assumptions" / "lp-evidence-register.csv"
PARAMETERS = DATA / "assumptions" / "parameter-register.csv"
ASSETS = DATA / "networks" / "pilot_es" / "assets.csv"
CORRIDORS = DATA / "networks" / "pilot_es_hypothetical" / "v8D" / "corridors.csv"
LEVELS = ("low", "central", "high")
# Domain of the pipeline cost equation (ADR-0009); used only to report coverage.
FLOW_T_PER_DAY = (1_000.0, 20_000.0)
LENGTH_KM = (100.0, 500.0)
OUTPUTS = (
    "sources.csv",
    "destinations.csv",
    "pipeline_capacity.csv",
    "scenarios.csv",
    "corridor_domain.csv",
    "logical_arcs.csv",
)


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path: Path) -> str:
    """SHA-256 of the content with LF endings, stable across checkouts."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def capture_levels(evidence: dict[str, str]) -> dict[str, float]:
    """Published bounds plus the midpoint, which is computed here, not published."""
    low, high = float(evidence["value_low"]), float(evidence["value_high"])
    return {"low": low, "central": (low + high) / 2, "high": high}


def build(output: Path = OUTPUT) -> None:
    choices = json.loads(ASSUMPTIONS.read_text(encoding="utf-8"))
    evidence = {r["evidence_id"]: r for r in read(EVIDENCE)}
    assets = {r["asset_id"]: r for r in read(ASSETS)}
    capture = {
        sector: capture_levels(evidence[spec["evidence_id"]])
        for sector, spec in choices["capture_percent"].items()
    }
    output.mkdir(parents=True, exist_ok=True)

    sources = []
    offer = dict.fromkeys(LEVELS, 0.0)
    for source in choices["sources"]:
        asset = assets[source["asset_id"]]
        row: dict[str, object] = {
            "source_id": source["id"],
            "name": source["name"],
            "asset_id": source["asset_id"],
            "sector": source["sector"],
            "set": source["set"],
            "layer_co2_kt": asset["co2_kt"],
            "layer_source_label": asset["co2_source"],
            "period": "not_stated",
            "quantified": source["quantified"],
            "reason": source["reason"],
        }
        for level in LEVELS:
            percent = capture[source["sector"]][level]
            row[f"capture_percent_{level}"] = f"{percent:g}"
            captured = ""
            if source["quantified"]:
                amount = float(asset["co2_kt"]) * percent / 100
                offer[level] += amount
                captured = f"{amount:.1f}"
            row[f"captured_kt_per_unstated_period_{level}"] = captured
        row["central_is"] = "computed midpoint"
        row["layer_value_class"] = "unconfirmed layer value, not an observed emission"
        row["annualisation"] = "assumed" if source["quantified"] else "none"
        row["offer_class"] = (
            "estimated, hypothesis only" if source["quantified"] else "unknown"
        )
        sources.append(row)
    write(output / "sources.csv", sources)

    storage = evidence[choices["destination"]["evidence_id"]]
    shares = choices["receiving_limit_share_of_offer"]
    write(
        output / "destinations.csv",
        [
            {
                "destination_id": choices["destination"]["id"],
                "kind": "regional candidate saline aquifer (Mucuri Member)",
                "theoretical_storage_Gt": storage["value_low"],
                "injection_rate": "not_available",
                "geometry_in_repository": "none",
                "capture_level": level,
                "receiving_share": share,
                "receiving_limit_kt_a_hypothetical": f"{share * offer[level]:.1f}",
                "limit_basis": "artificial sensitivity; not capacity or injectivity",
            }
            for level in LEVELS
            for share in shares
        ],
    )

    ducts = []
    for inches in choices["diameters_in"]:
        record = evidence[f"PIPE-CAPACITY-{inches}IN"]
        for bound, column in (("lower", "value_low"), ("upper", "value_high")):
            ducts.append(
                {
                    "diameter_in": inches,
                    "bound": bound,
                    "capacity_kt_a": f"{float(record[column]) * 1000:.0f}",
                    "source_id": record["source_id"],
                    "reference_year": record["reference_year"],
                    "pressure": "1200-2700 psi, dense phase",
                    "limitation": "US design estimate; no hydraulics; no route length",
                }
            )
    write(output / "pipeline_capacity.csv", ducts)

    scenarios = []
    for level in LEVELS:
        for share in shares:
            for duct in ducts:
                limit, capacity = share * offer[level], float(duct["capacity_kt_a"])
                deliverable = min(offer[level], limit, capacity)
                binding = [
                    name
                    for name, value in (
                        ("offer", offer[level]),
                        ("receiving_limit", limit),
                        ("duct_capacity", capacity),
                    )
                    if value - deliverable < 1e-9
                ]
                scenarios.append(
                    {
                        "capture_level": level,
                        "receiving_share": share,
                        "diameter_in": duct["diameter_in"],
                        "capacity_bound": duct["bound"],
                        "offer_kt_a_assumed": f"{offer[level]:.1f}",
                        "receiving_limit_kt_a": f"{limit:.1f}",
                        "duct_capacity_kt_a": duct["capacity_kt_a"],
                        "deliverable_kt_a": f"{deliverable:.1f}",
                        "offer_not_delivered_kt_a": f"{offer[level] - deliverable:.1f}",
                        "duct_utilisation": f"{deliverable / capacity:.3f}",
                        "binding": ";".join(binding),
                    }
                )
    write(output / "scenarios.csv", scenarios)

    factor = next(r for r in read(PARAMETERS) if r["parameter_id"] == "PIPE-CF")
    origins = {
        s["corridor_origin"]: s
        for s in choices["sources"]
        if s["quantified"] and "corridor_origin" in s
    }
    domain = []
    for corridor in read(CORRIDORS):
        source = origins.get(corridor["origin"])
        if source is None:
            continue
        length = float(corridor["length_km"])
        row = {
            "corridor_id": corridor["corridor_id"],
            "source_id": source["id"],
            "length_km": corridor["length_km"],
            "length_in_cost_domain": LENGTH_KM[0] <= length <= LENGTH_KM[1],
        }
        amount = float(assets[source["asset_id"]]["co2_kt"])
        for level in LEVELS:
            captured = amount * capture[source["sector"]][level] / 100
            flow = captured * 1000 / (365 * float(factor["value"]))
            row[f"design_flow_t_d_{level}"] = f"{flow:.0f}"
            inside = FLOW_T_PER_DAY[0] <= flow <= FLOW_T_PER_DAY[1]
            row[f"flow_in_cost_domain_{level}"] = inside
        row["reaches_destination"] = "not_established"
        row["cost"] = "not_computed"
        domain.append(row)
    write(output / "corridor_domain.csv", domain)

    # A logical arc carries no geometry, length or cost on purpose.
    write(
        output / "logical_arcs.csv",
        [
            {
                "source_id": arc["from"],
                "destination_id": arc["to"],
                "kind": arc["kind"],
                "physical_connection": arc["physical_connection"],
            }
            for arc in choices["logical_arcs"]
        ],
    )

    inputs = (ASSUMPTIONS, EVIDENCE, PARAMETERS, ASSETS, CORRIDORS)
    manifest = {
        "status": choices["status"],
        "evidence_class": choices["evidence_class"],
        "lp_executed": False,
        "lp_execution": choices["lp_execution"],
        "cost_computed": False,
        "inputs_sha256": {p.name: digest(p) for p in inputs},
        "outputs_sha256": {name: digest(output / name) for name in OUTPUTS},
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build()
