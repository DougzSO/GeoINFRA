"""Candidate controls of stage 2 (SP-2): unit, base value, range, source, sensitivity.

Reads one run of ``run_sp2_alternatives.py`` (its ``method_sensitivity.csv``) and
the SP-1b sensitivity table, and writes ``parameter_controls.csv`` into the run
folder. Values that no source supports are labelled as technical hypotheses;
none is an observed or normative value. The central parameter register and the
hashes of earlier runs are not touched.

Usage: python scripts/build_sp2_alternatives_controls.py <run_id>
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SP1B = ROOT / "data/networks/pilot_sp/sp1b"
RUNS = ROOT / "data/supply/sp2/alternatives"
MEASURES = ("network_km", "median_unit_path_km", "exposed_km_native_forest")
HYPOTHESIS = "technical hypothesis (not observed, not normative)"
SP1B_SOURCE = "SP-1b network_manifest.json / ADR-0016; levels are sensitivity values"


def sp1b_sensitivity() -> dict[str, dict[str, str]]:
    with (SP1B / "network_sensitivity.csv").open(encoding="utf-8") as handle:
        return {r["measure"]: r for r in csv.DictReader(handle)}


def cost_rows(table: dict[str, dict[str, str]]) -> list[dict]:
    spec = [
        (
            "w_apa",
            "km-eq per km at full cover",
            0.0,
            "0 to 4",
            "APA is an alert, not priced (P)",
        ),
        ("w_urban", "km-eq per km at full cover", 1.0, "0 to 4", "urban cover penalty"),
        ("w_water", "km-eq per km at full cover", 1.0, "0 to 4", "water-body penalty"),
        (
            "w_slope",
            "km-eq per km at full slope factor",
            1.0,
            "0 to 4",
            "slope penalty",
        ),
        (
            "k_river",
            "km-eq per crossing",
            0.5,
            "0 to 2",
            "charge per watercourse crossing",
        ),
        ("k_road", "km-eq per crossing", 0.5, "0 to 2", "charge per road crossing"),
        ("k_rail", "km-eq per crossing", 0.5, "0 to 2", "charge per railway crossing"),
    ]
    out = []
    for name, unit, base, rng, effect in spec:
        sens = "; ".join(
            f"Spearman {m}={table[m]['spearman_' + name]}" for m in MEASURES
        )
        out.append(
            {
                "control": name,
                "group": "cost function (changes the graph: new scenario)",
                "unit": unit,
                "base_value": base,
                "range_explored": rng,
                "source_or_justification": SP1B_SOURCE,
                "evidence_status": "sensitivity level, not calibrated",
                "sensitivity": sens + " (200 SP-1b draws, shared-tree network)",
                "effect_on_calculation": effect,
            }
        )
    out.append(
        {
            "control": "drainage_source",
            "group": "topology source (changes the graph: new scenario)",
            "unit": "category",
            "base_value": "ibge",
            "range_explored": "ibge, ana, cpla",
            "source_or_justification": "SP-1b crossing events per source; "
            "CPLA layers stay local",
            "evidence_status": "alternative sources, none shown superior",
            "sensitivity": "Spearman network_km="
            f"{table['network_km']['spearman_drainage_ana']} "
            "(ana vs ibge, SP-1b draws)",
            "effect_on_calculation": "which lines count as watercourse crossings",
        }
    )
    return out


def generation_rows(run: Path) -> list[dict]:
    with (run / "method_sensitivity.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r["variant"], []).append(r)

    def summary(label: str) -> str:
        items = by.get(label, [])
        if not items:
            return "not varied"
        produced = sum(int(i["produced"]) for i in items)
        ratio = sum(float(i["mean_cost_ratio"]) for i in items) / len(items)
        worst = max(float(i["max_overlap_between_kept"]) for i in items)
        return (
            f"produced {produced} of {sum(int(i['requested']) for i in items)}; "
            f"mean cost ratio {ratio:.3f}; max overlap kept {worst:.3f}"
        )

    spec = [
        (
            "k",
            "alternatives",
            4,
            "1 to 4 (4 requested)",
            "number requested, reference included",
            None,
        ),
        (
            "radius",
            "cells (0.5 km)",
            4,
            "2 to 6",
            "half-width of the corridor pushed away",
            ("radius=2", "radius=6"),
        ),
        (
            "penalty",
            "cost multiplier",
            3.0,
            "2 to 5",
            "cost factor inside the corridor (penalised only)",
            ("penalty=2.0", "penalty=5.0"),
        ),
        (
            "max_overlap",
            "share of length",
            0.7,
            "0.5 to 0.9",
            "largest share near a kept path",
            ("max_overlap=0.5", "max_overlap=0.9"),
        ),
        (
            "overlap_radius",
            "cells (0.5 km)",
            8,
            "not varied",
            "distance that counts as the same corridor",
            None,
        ),
        (
            "max_cost_ratio",
            "ratio to reference",
            1.6,
            "not varied",
            "cap on generalised cost",
            None,
        ),
        (
            "anchor",
            "cells (0.5 km)",
            6,
            "not varied",
            "zone around source and REPLAN left out of penalties and overlap",
            None,
        ),
        (
            "duplicate_share",
            "share of length",
            0.9,
            "not varied",
            "two methods' paths above this both ways are one corridor",
            None,
        ),
    ]
    out = []
    for name, unit, base, rng, effect, variants in spec:
        sens = "default: " + summary("default")
        if variants:
            sens += " | " + " | ".join(f"{v}: {summary(v)}" for v in variants)
        out.append(
            {
                "control": name,
                "group": "generation method (same graph, new alternatives)",
                "unit": unit,
                "base_value": base,
                "range_explored": rng,
                "source_or_justification": HYPOTHESIS,
                "evidence_status": "hypothesis; 2 probe sources, base scenario",
                "sensitivity": sens,
                "effect_on_calculation": effect,
            }
        )
    return out


def main() -> None:
    run = RUNS / sys.argv[1]
    rows = cost_rows(sp1b_sensitivity()) + generation_rows(run)
    path = run / "parameter_controls.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} controls written to {path}")


if __name__ == "__main__":
    main()
