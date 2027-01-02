"""Brazilian gas-pipeline cost per metre-inch, a comparison line for the M7.

The value comes from ANP Nota Técnica 015/2019-SIM (gas pipelines, declared costs,
ADR-0043). It is not a location factor, not a CO2 cost and not part of the cost
engine: nothing here changes a result. There is no default diameter; the caller must
give one.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from geoinfra.costs.harmonize import Indices, harmonize
from geoinfra.costs.params import ROOT

REFERENCE_PATH = ROOT / "data" / "assumptions" / "brazil-pipeline-reference.json"
STATISTIC = "mean_without_outliers"


@dataclass(frozen=True)
class BrazilReference:
    usd_per_metre_inch: float  # USD of base_year per metre-inch
    sd: float
    n: int
    base_year: int
    illustrative_diameters_in: tuple[float, ...]
    source_ref: str
    origin: str

    @classmethod
    def load(cls, path: Path = REFERENCE_PATH) -> BrazilReference:
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        stat = raw["statistics"][STATISTIC]
        return cls(
            usd_per_metre_inch=float(stat["value"]),
            sd=float(stat["sd"]),
            n=int(stat["n"]),
            base_year=int(raw["base_year"]),
            illustrative_diameters_in=tuple(
                float(d) for d in raw["illustrative_diameters_in"]
            ),
            source_ref=raw["source_ref"],
            origin=raw["origin"],
        )

    def capex_per_km(
        self,
        diameter_in: float | None,
        indices: Indices,
        target_year: int,
        spread: float = 0.0,
    ) -> float:
        """USD per km of the target year: value x diameter x 1000 m.

        ``spread`` moves the value by that many standard deviations (the source's own
        dispersion; it is not a confidence interval).
        """
        if diameter_in is None or not (math.isfinite(diameter_in) and diameter_in > 0):
            raise ValueError(
                "diameter_in is required and must be positive: there is no default "
                "diameter for CO2 in dense phase (ADR-0043)."
            )
        per_metre_inch = self.usd_per_metre_inch + spread * self.sd
        if per_metre_inch <= 0:
            raise ValueError("the spread takes the unit cost to zero or below")
        in_target_year = harmonize(
            per_metre_inch,
            "USD",
            self.base_year,
            indices,
            target_year=target_year,
            target_currency="USD",
        ).value
        return in_target_year * diameter_in * 1000.0

    def equivalent_diameter_in(
        self, model_capex_per_km: float, indices: Indices, target_year: int
    ) -> float:
        """Diameter at which the reference costs as much per km as the model."""
        one_inch = self.capex_per_km(1.0, indices, target_year)
        return model_capex_per_km / one_inch
