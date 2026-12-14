"""Build the Lote 9 TTEA tables from the registers (no network, no raw data)."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from geoinfra import ttea

ROOT = Path(__file__).resolve().parents[1]
ASSUMPTIONS = ROOT / "data" / "assumptions"
OUTPUT = ROOT / "data" / "ttea"

# Experiment grid: hypotheses, not emitter data or routes.
VOLUMES_MTPA = (0.1, 0.5, 1.0, 2.5, 5.0)
DISTANCES_KM = (10, 25, 50, 100, 150, 200, 300, 500)

COLUMNS = (
    "mode variant annual_mtpa distance_km currency reference_year source_id "
    "capex capex_annual om_annual handling_annual annual_total lcot_per_t "
    "lcot_per_tkm flags"
).split()


def to_row(cost: ttea.TransportCost, variant: str) -> dict[str, object]:
    def money(amount: float | None) -> str:
        return "" if amount is None else f"{amount:.0f}"

    return {
        "mode": cost.mode,
        "variant": variant,
        "annual_mtpa": cost.annual_t / 1e6,
        "distance_km": cost.distance_km,
        "currency": cost.basis.currency,
        "reference_year": cost.basis.year or "",
        "source_id": cost.basis.source_id,
        "capex": money(cost.capex),
        "capex_annual": money(cost.capex_annual),
        "om_annual": money(cost.om_annual),
        "handling_annual": money(cost.handling_annual),
        "annual_total": money(cost.annual_total),
        "lcot_per_t": f"{cost.lcot:.3f}",
        "lcot_per_tkm": f"{cost.lcot_per_tkm:.5f}",
        "flags": ";".join(cost.flags),
    }


def write(path: Path, columns: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(output: Path = OUTPUT) -> None:
    parameters = ttea.load_parameters(ASSUMPTIONS)
    output.mkdir(parents=True, exist_ok=True)
    zep_crf = ttea.capital_recovery_factor(
        float(parameters["ZEP-RATE"]["value"]), float(parameters["ZEP-LIFE"]["value"])
    )

    curves = []
    for mtpa in VOLUMES_MTPA:
        for distance in DISTANCES_KM:
            tonnes = mtpa * 1e6
            for variant in ttea.VARIANTS:
                cost = ttea.pipeline_cost(tonnes, distance, parameters, variant)
                curves.append(to_row(cost, variant))
            sensitivity = ttea.pipeline_cost(tonnes, distance, parameters, crf=zep_crf)
            curves.append(to_row(sensitivity, "central_crf_8pct_40y"))
            for mode in ("road", "rail"):
                cost = ttea.unit_rate_cost(mode, tonnes, distance, parameters)
                curves.append(to_row(cost, "published_rate"))
    write(output / "lcot_curves.csv", COLUMNS, curves)

    series = ttea.published_series(
        ttea.read_rows(ASSUMPTIONS / "published-unit-costs.csv")
    )
    # Table 1 reports liquefaction apart; Table 2 already includes it in ship.
    series[("ship", 2.5)] = {
        distance: value + series[("liquefaction", 2.5)][distance]
        for distance, value in series[("ship", 2.5)].items()
    }

    even = []

    def add_even(
        pair: str,
        mtpa: object,
        distance: float | None,
        method: str,
        domain: str,
        caveat: str,
    ) -> None:
        even.append(
            {
                "pair": pair,
                "annual_mtpa": mtpa,
                "break_even_km": "" if distance is None else f"{distance:.0f}",
                "method": method,
                "domain_km": domain,
                "caveat": caveat,
            }
        )

    for mtpa in (2.5, 20.0):
        add_even(
            "offshore_pipeline x ship+liquefaction (ZEP, EUR 2009)",
            mtpa,
            ttea.crossing_from_points(
                series[("offshore_pipeline", mtpa)], series[("ship", mtpa)]
            ),
            "linear interpolation between published points",
            "180-1500",
            "pipeline excludes capture compression; ship includes liquefaction",
        )
    # Unit rates do not depend on volume.
    add_even(
        "road x rail (Stolaroff, USD year not stated)",
        "any",
        ttea.break_even_km(
            lambda d: ttea.unit_rate_cost("road", 1e6, d, parameters),
            lambda d: ttea.unit_rate_cost("rail", 1e6, d, parameters),
            1,
            800,
        ),
        "bisection on unit rates",
        "1-800",
        "boundaries not equivalent: 2 USD/t handling on rail only; not for decisions",
    )
    write(output / "break_even.csv", list(even[0]), even)

    inputs = [
        ASSUMPTIONS / name
        for name in (
            "cost-assumptions.csv",
            "parameter-register.csv",
            "published-unit-costs.csv",
        )
    ]

    def digest(path: Path) -> str:
        """SHA-256 of the content with LF endings, stable across checkouts."""
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    manifest = {
        "status": "SCREENING",
        "boundary": "transport only; capture, storage and injection excluded",
        "volumes_and_distances": "hypothetical grid, not emitter or route data",
        "not_evaluated": {
            "barge": "no parameter source registered",
            "pipeline_compression": "not implemented",
            "cross_mode_ranking": "monetary bases differ and are not normalized",
        },
        "inputs_sha256": {path.name: digest(path) for path in inputs},
        "outputs_sha256": {
            name: digest(output / name)
            for name in ("lcot_curves.csv", "break_even.csv")
        },
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build()
