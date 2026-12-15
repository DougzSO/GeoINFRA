"""SP-2.1: audit the SP-1c tables that feed SP-2.

Reads only data/supply/sp1c/ and writes data/supply/sp2/input_checks.csv. It
changes no input, downloads nothing and computes no flows, routes or costs. Each
check records what was observed, what was expected and a status:

- pass: observed matches the expectation;
- fail: observed contradicts the expectation (must be explained before SP-2.2);
- info: a fact SP-2 must carry forward, with no expectation to test.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/supply/sp1c"
OUT = ROOT / "data/supply/sp2"
SCENARIOS = ("low", "central", "high")
TOL_KT = 0.5  # published tables are rounded to 0.1 kt per plant
# Bounding box of the state of Sao Paulo, WGS84 degrees (generous, sanity only).
SP_BBOX = (-25.5, -19.5, -53.5, -44.0)  # lat_min, lat_max, lon_min, lon_max
MOJIBAKE = re.compile("[ÃÂ][\u0080-¿£¡§©ª³µº]")


def read(name: str) -> list[dict[str, str]]:
    with (SRC / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def num(text: str) -> float | None:
    return float(text) if text.strip() else None


def check(
    check_id: str, description: str, observed, expected, status: str
) -> dict[str, str]:
    return {
        "check_id": check_id,
        "description": description,
        "observed": str(observed),
        "expected": str(expected),
        "status": status,
    }


def passfail(ok: bool) -> str:
    return "pass" if ok else "fail"


def run_checks() -> list[dict[str, str]]:
    supply = read("sp2_supply.csv")
    balance = {r["scenario"]: r for r in read("sp2_balance.csv")}
    facilities = read("facilities.csv")
    scenarios = read("scenarios.csv")
    readiness = read("readiness.csv")
    state = read("state_check.csv")
    season = read("seasonal_profile.csv")
    replan = {r["attribute"]: r for r in read("replan.csv")}
    out: list[dict[str, str]] = []

    # --- identity of the facility set across tables
    sets = {
        "sp2_supply": {r["facility_id"] for r in supply},
        "facilities": {r["facility_id"] for r in facilities},
        "scenarios": {r["facility_id"] for r in scenarios},
        "readiness": {r["facility_id"] for r in readiness},
    }
    out.append(
        check(
            "ids-unique",
            "facility_id is unique in sp2_supply",
            len(sets["sp2_supply"]),
            len(supply),
            passfail(len(sets["sp2_supply"]) == len(supply)),
        )
    )
    same = all(s == sets["facilities"] for s in sets.values())
    out.append(
        check(
            "ids-same-set",
            "sp2_supply, facilities, scenarios and readiness list the same plants",
            {k: len(v) for k, v in sets.items()},
            "one identical set",
            passfail(same),
        )
    )

    # --- coverage of estimates and coordinates
    with_value = [r for r in supply if num(r["supply_central_kt"]) is not None]
    located = [r for r in supply if r["located"] == "yes"]
    out.append(
        check(
            "coverage-estimate",
            "plants with a supply estimate; the rest stay without estimate",
            f"{len(with_value)} with, {len(supply) - len(with_value)} without",
            "29 without estimate (SP-1c decision)",
            passfail(len(supply) - len(with_value) == 29),
        )
    )
    out.append(
        check(
            "coverage-coordinates",
            "plants without coordinates (ANP-only producers)",
            len(supply) - len(located),
            "11 (SP-1c decision)",
            passfail(len(supply) - len(located) == 11),
        )
    )
    unlocated_valued = [r for r in with_value if r["located"] != "yes"]
    out.append(
        check(
            "unlocated-with-supply",
            "plants that carry supply but have no coordinates",
            len(unlocated_valued),
            "informs the unlocated parcel in the balance",
            "info",
        )
    )

    # --- ordering low <= central <= high per plant
    bad_order = [
        r["facility_id"]
        for r in with_value
        if not (
            float(r["supply_low_kt"])
            <= float(r["supply_central_kt"])
            <= float(r["supply_high_kt"])
        )
    ]
    out.append(
        check(
            "scenario-order",
            "low <= central <= high for every plant with an estimate",
            f"{len(bad_order)} violations",
            "0",
            passfail(not bad_order),
        )
    )
    partial = [
        r["facility_id"]
        for r in supply
        if len({r[f"supply_{s}_kt"].strip() == "" for s in SCENARIOS}) > 1
    ]
    out.append(
        check(
            "scenario-complete",
            "a plant has either all three scenario values or none",
            f"{len(partial)} partial",
            "0",
            passfail(not partial),
        )
    )
    negative = [
        r["facility_id"]
        for r in with_value
        for s in SCENARIOS
        if float(r[f"supply_{s}_kt"]) < 0
    ]
    out.append(
        check(
            "non-negative",
            "no negative supply value",
            len(negative),
            "0",
            passfail(not negative),
        )
    )

    # --- plant sums against the published balance
    for s in SCENARIOS:
        total = sum(float(r[f"supply_{s}_kt"]) for r in located if r[f"supply_{s}_kt"])
        total_all = sum(float(r[f"supply_{s}_kt"]) for r in with_value)
        located_kt = float(balance[s]["located_plants_kt"])
        unlocated_kt = float(balance[s]["unlocated_plants_kt"])
        out.append(
            check(
                f"balance-located-{s}",
                f"sum of located plants ({s}) vs balance located_plants_kt",
                round(total, 1),
                located_kt,
                passfail(abs(total - located_kt) <= TOL_KT),
            )
        )
        out.append(
            check(
                f"balance-total-{s}",
                f"located + unlocated + unallocated ({s}) vs state potential",
                round(
                    located_kt + unlocated_kt + float(balance[s]["unallocated_kt"]), 1
                ),
                float(balance[s]["state_potential_supply_kt"]),
                passfail(
                    abs(
                        located_kt
                        + unlocated_kt
                        + float(balance[s]["unallocated_kt"])
                        - float(balance[s]["state_potential_supply_kt"])
                    )
                    <= TOL_KT
                ),
            )
        )
        out.append(
            check(
                f"balance-plants-{s}",
                f"sum of every plant with an estimate ({s}) vs located + unlocated",
                round(total_all, 1),
                round(located_kt + unlocated_kt, 1),
                passfail(abs(total_all - (located_kt + unlocated_kt)) <= TOL_KT),
            )
        )
        gross = float(balance[s]["state_gross_kt"])
        frac = float(balance[s]["capture_fraction"])
        potential = float(balance[s]["state_potential_supply_kt"])
        out.append(
            check(
                f"balance-capture-{s}",
                f"gross x capture fraction ({s}) vs state potential",
                round(gross * frac, 1),
                potential,
                passfail(abs(gross * frac - potential) <= TOL_KT),
            )
        )
        out.append(
            check(
                f"balance-share-{s}",
                f"unlocated share of the state potential ({s})",
                f"{unlocated_kt / potential:.1%}",
                "carried as a parcel, not placed on the map",
                "info",
            )
        )

    # --- gross central against the observed state series
    gross_series = [float(r["fermentation_co2_gross_kt"]) for r in state]
    mean_gross = sum(gross_series) / len(gross_series)
    out.append(
        check(
            "state-gross-central",
            "central gross vs mean of the state fermentation series (class B)",
            f"{mean_gross:.0f} kt over {len(gross_series)} years",
            balance["central"]["state_gross_kt"],
            passfail(
                abs(mean_gross - float(balance["central"]["state_gross_kt"])) <= 1
            ),
        )
    )
    out.append(
        check(
            "state-gross-range",
            "low and high gross lie at or beyond the observed series range",
            f"series {min(gross_series):.0f}-{max(gross_series):.0f} kt; "
            f"low {balance['low']['state_gross_kt']}, "
            f"high {balance['high']['state_gross_kt']}",
            "low <= min and high >= max, else the bounds are not observed extremes",
            passfail(
                float(balance["low"]["state_gross_kt"]) <= min(gross_series)
                and float(balance["high"]["state_gross_kt"]) >= max(gross_series)
            ),
        )
    )

    # --- July peak: seasonal share and plant sums
    july = next(r for r in season if r["month"] == "7")
    share = sum(float(r["share_of_annual"]) for r in season)
    out.append(
        check(
            "season-shares",
            "monthly shares of the seasonal profile sum to 1",
            round(share, 4),
            1.0,
            passfail(abs(share - 1.0) <= 0.001),
        )
    )
    implied = [
        float(r["july_peak_central_t_per_d"])
        * 31
        / (float(r["supply_central_kt"]) * 1000)
        for r in with_value
        if r["july_peak_central_t_per_d"]
    ]
    spread = max(implied) - min(implied) if implied else float("nan")
    out.append(
        check(
            "july-share-uniform",
            "implied July share is the same for every plant (state profile)",
            f"{min(implied):.4f}-{max(implied):.4f} (profile "
            f"{float(july['share_of_annual']):.4f})",
            "uniform and equal to the profile (state profile, not plant specific)",
            passfail(spread <= 0.0005),
        )
    )

    # --- coordinates
    la0, la1, lo0, lo1 = SP_BBOX
    outside = [
        r["facility_id"]
        for r in located
        if not (la0 <= float(r["lat"]) <= la1 and lo0 <= float(r["lon"]) <= lo1)
    ]
    out.append(
        check(
            "coords-bbox",
            "located plants fall inside the State of Sao Paulo bounding box",
            f"{len(outside)} outside",
            "0",
            passfail(not outside),
        )
    )
    coords = [(r["lat"], r["lon"]) for r in located]
    out.append(
        check(
            "coords-duplicates",
            "plants that share exactly the same coordinates",
            len(coords) - len(set(coords)),
            "exact equality only; node identity is the 500 m grid cell (SP-2.3)",
            "info",
        )
    )
    blank = [r["facility_id"] for r in supply if r["located"] != "yes" and r["lat"]]
    out.append(
        check(
            "coords-consistent",
            "no coordinates on plants flagged as not located",
            len(blank),
            "0",
            passfail(not blank),
        )
    )

    # --- evidence class and network link
    classes = {r["class"] for r in with_value}
    out.append(
        check(
            "class-estimates",
            "every individual estimate is class C (scenario, not observation)",
            sorted(classes),
            "['C']",
            passfail(classes == {"C"}),
        )
    )
    off_net = [r for r in located if r["in_sp1b_network"] != "yes"]
    off_net_valued = [r for r in off_net if r["supply_central_kt"].strip()]
    out.append(
        check(
            "network-link-supply",
            "located plants WITH a supply estimate that lie outside the SP-1b network",
            len(off_net_valued),
            "0, otherwise supply would have no node to enter the network",
            passfail(not off_net_valued),
        )
    )
    out.append(
        check(
            "network-link-unvalued",
            "located plants WITHOUT an estimate that lie outside the SP-1b network",
            len(off_net),
            "carry no supply; kept out of the flow problem",
            "info",
        )
    )

    # --- text encoding of names
    garbled = [
        r["facility_id"]
        for r in facilities
        if MOJIBAKE.search(r["name_inventory"] + r["municipality"])
    ]
    out.append(
        check(
            "text-encoding",
            "facility names or municipalities with mis-decoded characters",
            len(garbled),
            "0; names are labels only, never join keys",
            "info" if garbled else "pass",
        )
    )

    # --- destination
    cap = replan.get("co2_receiving_capacity", {})
    out.append(
        check(
            "replan-capacity",
            "REPLAN CO2 receiving capacity",
            repr(cap.get("value", "")) or "''",
            "empty: no value may be assumed",
            passfail(not cap.get("value", "").strip()),
        )
    )
    cap_empty = [
        r for r in balance.values() if r["replan_receiving_capacity_kt"].strip()
    ]
    out.append(
        check(
            "balance-replan-capacity",
            "balance scenarios that state a REPLAN receiving capacity",
            len(cap_empty),
            "0",
            passfail(not cap_empty),
        )
    )
    return out


def main() -> None:
    results = run_checks()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "input_checks.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["check_id", "description", "observed", "expected", "status"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(results)
    counts = {
        s: sum(r["status"] == s for r in results) for s in ("pass", "fail", "info")
    }
    print(f"{len(results)} checks -> {path.relative_to(ROOT)}  {counts}")
    for row in results:
        if row["status"] != "pass":
            print(f"[{row['status']}] {row['check_id']}: {row['observed']}")


if __name__ == "__main__":
    main()
