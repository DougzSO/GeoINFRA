"""SP-2.2: annual and monthly CO2 supply balance, by plant and aggregated.

Reads only data/supply/sp1c/ and writes data/supply/sp2/. It changes no input,
downloads nothing and computes no flows, routes, capacities or costs.

Quantities are potential supply of fermentation CO2 (a ceiling: availability and
conditioning are unknown and not applied). Individual plant values are scenarios
from authorised capacity (class C), not observations. Low and high are the
historical extremes of a five-year state series, not a statistical interval.

July is expressed two ways, from the state monthly share of annual production:
    Q_jul     = share_jul x Q_annual                  [kt/month]
    q_jul_avg = Q_jul x 1000 / 31                     [t/d, mean of the month]
The daily rate is a monthly mean, not an observed daily peak. The same share is
applied to every plant (state profile, not plant specific).
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/supply/sp1c"
OUT = ROOT / "data/supply/sp2"
SCENARIOS = ("low", "central", "high")
# Non-leap calendar: the profile is a multi-year mean share, not a specific year.
DAYS = {
    1: 31,
    2: 28,
    3: 31,
    4: 30,
    5: 31,
    6: 30,
    7: 31,
    8: 31,
    9: 30,
    10: 31,
    11: 30,
    12: 31,
}
YEAR_DAYS = sum(DAYS.values())
JULY = 7
INPUTS = (
    "sp2_supply.csv",
    "sp2_balance.csv",
    "seasonal_profile.csv",
    "replan.csv",
)


def read(name: str) -> list[dict[str, str]]:
    with (SRC / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write(name: str, rows: list[dict], fields: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def value(text: str) -> float | None:
    return float(text) if text.strip() else None


def r3(x: float) -> float:
    return round(x, 3)


def plant_status(row: dict[str, str]) -> str:
    """Role of a plant in the SP-2 problem; the rule is the audited SP-2.1 one."""
    has_estimate = value(row["supply_central_kt"]) is not None
    located = row["located"] == "yes"
    in_network = row["in_sp1b_network"] == "yes"
    if not has_estimate:
        return "no_estimate"
    if not located:
        return "unlocated_parcel"
    return "flow_candidate" if in_network else "located_off_network"


def plant_table(supply: list[dict[str, str]], share_jul: float) -> list[dict]:
    rows = []
    for r in supply:
        out = {
            "facility_id": r["facility_id"],
            "status": plant_status(r),
            "located": r["located"],
            "in_sp1b_network": r["in_sp1b_network"],
            "lat": r["lat"],
            "lon": r["lon"],
            "class": r["class"],
        }
        for s in SCENARIOS:
            annual = value(r[f"supply_{s}_kt"])
            out[f"annual_{s}_kt"] = "" if annual is None else r3(annual)
            july = None if annual is None else annual * share_jul
            out[f"july_{s}_kt_per_month"] = "" if july is None else r3(july)
            out[f"july_{s}_mean_t_per_d"] = (
                "" if july is None else r3(july * 1000 / DAYS[JULY])
            )
        rows.append(out)
    return rows


def sums(plants: list[dict]) -> dict[str, dict[str, float]]:
    """Annual kt by scenario: flow candidates, unlocated parcel, off-network."""
    result = {
        s: {"flow": 0.0, "unlocated": 0.0, "no_estimate": 0.0, "off": 0.0}
        for s in SCENARIOS
    }
    for p in plants:
        for s in SCENARIOS:
            v = p[f"annual_{s}_kt"]
            if v == "":
                continue
            key = {
                "flow_candidate": "flow",
                "unlocated_parcel": "unlocated",
                "located_off_network": "off",
            }[p["status"]]
            result[s][key] += float(v)
    return result


def annual_table(balance: dict, totals: dict, plants: list[dict]) -> list[dict]:
    rows = []
    n_flow = sum(p["status"] == "flow_candidate" for p in plants)
    n_unl = sum(p["status"] == "unlocated_parcel" for p in plants)
    for s in SCENARIOS:
        b = balance[s]
        gross = float(b["state_gross_kt"])
        frac = float(b["capture_fraction"])
        potential = float(b["state_potential_supply_kt"])
        flow, unl, off = totals[s]["flow"], totals[s]["unlocated"], totals[s]["off"]
        rows.append(
            {
                "scenario": s,
                "state_gross_kt": r3(gross),
                "capture_fraction": frac,
                "not_captured_kt": r3(gross - potential),
                "state_potential_kt": r3(potential),
                "flow_candidates_kt": r3(flow),
                "n_flow_candidates": n_flow,
                "unlocated_parcel_kt": r3(unl),
                "n_unlocated": n_unl,
                "located_off_network_kt": r3(off),
                "plant_sum_kt": r3(flow + unl + off),
                "residual_vs_potential_kt": r3(potential - (flow + unl + off)),
                "unlocated_share": round(unl / potential, 4),
                "replan_receiving_capacity_kt": "",
                "meaning": MEANING[s],
            }
        )
    return rows


MEANING = {
    "low": "historical minimum of the 5-year state series x capture 0.85; sensitivity",
    "central": "mean of the 5-year state series x capture 0.95; reference",
    "high": "historical maximum of the 5-year state series x capture 1.00; sensitivity",
}


def monthly_table(totals: dict, balance: dict, season: list[dict]) -> list[dict]:
    rows = []
    for s in SCENARIOS:
        annual_total = float(balance[s]["state_potential_supply_kt"])
        mean_daily = annual_total * 1000 / YEAR_DAYS
        for m in season:
            month = int(m["month"])
            share = float(m["share_of_annual"])
            kt = share * annual_total
            rows.append(
                {
                    "scenario": s,
                    "month": month,
                    "days": DAYS[month],
                    "share_of_annual": share,
                    "flow_candidates_kt": r3(share * totals[s]["flow"]),
                    "unlocated_parcel_kt": r3(share * totals[s]["unlocated"]),
                    "state_potential_kt": r3(kt),
                    "mean_t_per_d": r3(kt * 1000 / DAYS[month]),
                    "ratio_to_annual_mean_daily": round(
                        (kt * 1000 / DAYS[month]) / mean_daily, 3
                    ),
                }
            )
    return rows


def july_table(totals: dict, balance: dict, share_jul: float) -> list[dict]:
    rows = []
    for s in SCENARIOS:
        potential = float(balance[s]["state_potential_supply_kt"])
        for label, annual in (
            ("flow_candidates", totals[s]["flow"]),
            ("unlocated_parcel", totals[s]["unlocated"]),
            ("state_potential", potential),
        ):
            annual_mean = annual * 1000 / YEAR_DAYS
            jul_kt = share_jul * annual
            jul_mean = jul_kt * 1000 / DAYS[JULY]
            rows.append(
                {
                    "scenario": s,
                    "scope": label,
                    "annual_kt": r3(annual),
                    "annual_mean_t_per_d": r3(annual_mean),
                    "july_kt_per_month": r3(jul_kt),
                    "july_mean_t_per_d": r3(jul_mean),
                    "july_over_annual_mean": round(jul_mean / annual_mean, 3),
                    "reading": "monthly mean from a state share, not an observed peak",
                }
            )
    return rows


def rec(check_id, description, lhs, rhs, tol, note="") -> dict:
    diff = lhs - rhs
    return {
        "check_id": check_id,
        "description": description,
        "lhs": round(lhs, 4),
        "rhs": round(rhs, 4),
        "difference": round(diff, 4),
        "tolerance": tol,
        "status": "pass" if abs(diff) <= tol else "fail",
        "note": note,
    }


def reconciliation(
    supply, balance, season, plants, totals, annual, monthly, july
) -> list[dict]:
    out = []
    share_jul = float(
        next(m for m in season if int(m["month"]) == JULY)["share_of_annual"]
    )
    for a in annual:
        s = a["scenario"]
        out.append(
            rec(
                f"mass-gross-{s}",
                f"gross = captured potential + not captured ({s})",
                a["state_gross_kt"],
                a["state_potential_kt"] + a["not_captured_kt"],
                0.001,
            )
        )
        out.append(
            rec(
                f"mass-allocation-{s}",
                f"state potential = flow candidates + unlocated + off-network ({s})",
                a["state_potential_kt"],
                a["plant_sum_kt"],
                0.5,
                "published tables carry plant values rounded to 0.001-0.1 kt",
            )
        )
        pub = float(balance[s]["located_plants_kt"])
        out.append(
            rec(
                f"plants-vs-published-located-{s}",
                f"per-plant sum of located plants vs published balance ({s})",
                a["flow_candidates_kt"] + a["located_off_network_kt"],
                pub,
                0.5,
            )
        )
        months = [m for m in monthly if m["scenario"] == s]
        total_m = sum(m["state_potential_kt"] for m in months)
        out.append(
            rec(
                f"monthly-closure-{s}",
                f"sum of the 12 monthly values vs annual potential ({s})",
                total_m,
                a["state_potential_kt"],
                0.0005 * a["state_potential_kt"],
                "residual comes from monthly shares summing to "
                f"{sum(float(m['share_of_annual']) for m in season):.4f}, not to 1",
            )
        )
        jul = next(
            j for j in july if j["scenario"] == s and j["scope"] == "state_potential"
        )
        out.append(
            rec(
                f"july-share-{s}",
                f"July kt = {share_jul} x annual potential ({s})",
                jul["july_kt_per_month"],
                share_jul * a["state_potential_kt"],
                0.001,
            )
        )
        out.append(
            rec(
                f"july-rate-{s}",
                f"July t/d = July kt x 1000 / 31 ({s})",
                jul["july_mean_t_per_d"],
                jul["july_kt_per_month"] * 1000 / DAYS[JULY],
                0.02,
                "table kt carries 3 decimals; x1000/31 amplifies rounding to 0.016 t/d",
            )
        )
    out.append(
        rec(
            "july-ratio",
            "July mean daily rate over annual mean daily rate = share x 365 / 31",
            next(j for j in july if j["scope"] == "state_potential")[
                "july_over_annual_mean"
            ],
            share_jul * YEAR_DAYS / DAYS[JULY],
            0.001,
            "compatible with the 1.87 ratio in the seasonal profile",
        )
    )
    worst = 0.0
    for p, r in zip(plants, supply, strict=True):
        ref = value(r["july_peak_central_t_per_d"])
        mine = p["july_central_mean_t_per_d"]
        if ref is not None and mine != "":
            worst = max(worst, abs(float(mine) - ref))
    out.append(
        rec(
            "july-vs-sp1c-column",
            "largest per-plant difference to the SP-1c July column (t/d)",
            worst,
            0.0,
            0.5,
            "SP-1c column is named 'peak' but is a monthly mean; renamed here",
        )
    )
    flow_n = sum(p["status"] == "flow_candidate" for p in plants)
    out.append(
        rec("count-flow-candidates", "flow candidates", flow_n, 132, 0, "SP-2.1")
    )
    out.append(
        rec(
            "count-unlocated",
            "unlocated plants carrying supply",
            sum(p["status"] == "unlocated_parcel" for p in plants),
            11,
            0,
            "SP-2.1",
        )
    )
    out.append(
        rec(
            "count-no-estimate",
            "plants without estimate (carry no supply)",
            sum(p["status"] == "no_estimate" for p in plants),
            29,
            0,
            "SP-2.1",
        )
    )
    out.append(
        rec(
            "count-off-network-with-supply",
            "located plants with supply outside the network",
            sum(p["status"] == "located_off_network" for p in plants),
            0,
            0,
            "SP-2.1",
        )
    )
    return out


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    supply = read("sp2_supply.csv")
    balance = {r["scenario"]: r for r in read("sp2_balance.csv")}
    season = read("seasonal_profile.csv")
    share_jul = float(
        next(m for m in season if int(m["month"]) == JULY)["share_of_annual"]
    )
    plants = plant_table(supply, share_jul)
    totals = sums(plants)
    annual = annual_table(balance, totals, plants)
    monthly = monthly_table(totals, balance, season)
    july = july_table(totals, balance, share_jul)
    checks = reconciliation(
        supply, balance, season, plants, totals, annual, monthly, july
    )
    return {
        "plants": plants,
        "annual": annual,
        "monthly": monthly,
        "july": july,
        "checks": checks,
        "share_jul": share_jul,
        "share_sum": sum(float(m["share_of_annual"]) for m in season),
    }


def main() -> None:
    result = build()
    plant_fields = list(result["plants"][0])
    write("balance_by_plant.csv", result["plants"], plant_fields)
    write("balance_annual.csv", result["annual"], list(result["annual"][0]))
    write("balance_monthly.csv", result["monthly"], list(result["monthly"][0]))
    write("balance_july_vs_annual.csv", result["july"], list(result["july"][0]))
    write("balance_reconciliation.csv", result["checks"], list(result["checks"][0]))
    manifest = {
        "stage": "SP-2.2",
        "inputs_sha256": {n: sha256(SRC / n) for n in INPUTS},
        "assumptions": {
            "days_per_month": DAYS,
            "days_in_year": YEAR_DAYS,
            "july_share_of_annual": result["share_jul"],
            "monthly_share_sum": round(result["share_sum"], 4),
            "plant_estimates_class": "C",
            "low_high_meaning": "extremes of a 5-year series, not an interval",
            "cogeneration": "outside the base case",
            "replan_receiving_capacity": "unknown; no value assumed",
            "ceiling": "availability and conditioning unknown, not applied",
        },
        "outputs": [
            "balance_by_plant.csv",
            "balance_annual.csv",
            "balance_monthly.csv",
            "balance_july_vs_annual.csv",
            "balance_reconciliation.csv",
        ],
    }
    (OUT / "balance_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    checks = result["checks"]
    failed = [c for c in checks if c["status"] == "fail"]
    print(
        f"{len(checks)} reconciliation checks, {len(failed)} fail -> data/supply/sp2/"
    )
    for c in failed:
        print("[fail]", c["check_id"], c["lhs"], c["rhs"], c["difference"])


if __name__ == "__main__":
    main()
