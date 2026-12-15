"""Onshore CO2 pipeline, McCollum and Ogden (2006). Compression is not included."""

from __future__ import annotations

from collections.abc import Mapping

from geoinfra.costs.params import load_document
from geoinfra.costs.registry import ModeSpec, register_mode, unpriced_items
from geoinfra.costs.types import ENVELOPE_LABEL, FLAG_OUT_OF_DOMAIN, CostResult, Param

DAYS_PER_YEAR = 365
VARIANTS = ("low", "central", "high")
_FT_ID = {"low": "PIPE-FT-LOW", "central": "PIPE-FT", "high": "PIPE-FT-HIGH"}
_DOMAINS = load_document()["domains"]
FLOW_DOMAIN = (
    _DOMAINS["pipeline_flow_t_per_day"]["min"],
    _DOMAINS["pipeline_flow_t_per_day"]["max"],
)
LENGTH_RANGE = (
    _DOMAINS["pipeline_length_km"]["min"],
    _DOMAINS["pipeline_length_km"]["max"],
)
_TERRAIN = load_document()["terrain_factors"]["values"]
FT_PUBLISHED = (min(_TERRAIN.values()), max(_TERRAIN.values()))


def design_flow_t_per_day(annual_t: float, params: Mapping[str, Param]) -> float:
    return annual_t / (DAYS_PER_YEAR * params["PIPE-CF"].require())


def capex_per_km(
    flow_t_per_day: float, length_km: float, variant: str, params: Mapping[str, Param]
) -> float:
    """Ccap = K * m^A * L^B, USD per km on the 2005 basis (no FL, FT)."""
    s = variant.upper()
    return float(
        params[f"PIPE-K-{s}"].require()
        * flow_t_per_day ** params[f"PIPE-A-{s}"].require()
        * length_km ** params[f"PIPE-B-{s}"].require()
    )


def pipeline_cost(
    annual_t: float,
    length_km: float,
    params: Mapping[str, Param],
    variant: str = "central",
    ft: float | None = None,
) -> CostResult:
    """Annualized CAPEX + O&M. ``ft`` edits the terrain factor (origin USUÁRIO)."""
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {VARIANTS}.")
    ft_param = (
        params[_FT_ID[variant]] if ft is None else params["PIPE-FT"].with_user_value(ft)
    )
    s = variant.upper()
    used = {p.id: p for p in (params[f"PIPE-{n}-{s}"] for n in "KAB")}
    for key in ("PIPE-CF", "PIPE-OM", "PIPE-CRF", "PIPE-FL"):
        used[key] = params[key]
    used["PIPE-FT"] = ft_param
    flow = design_flow_t_per_day(annual_t, params)
    capex = (
        used["PIPE-FL"].require()
        * ft_param.require()
        * length_km
        * capex_per_km(flow, length_km, variant, params)
    )
    capex_annual = capex * used["PIPE-CRF"].require()
    om_annual = capex * used["PIPE-OM"].require()
    flags: list[str] = []
    info: list[str] = []
    if not FLOW_DOMAIN[0] <= flow <= FLOW_DOMAIN[1]:
        flags.append(FLAG_OUT_OF_DOMAIN)
    if not LENGTH_RANGE[0] <= length_km <= LENGTH_RANGE[1]:
        info.append(
            f"comprimento fora de {LENGTH_RANGE[0]}–{LENGTH_RANGE[1]} km: "
            "faixa das figuras da fonte, não limite"
        )
    if not FT_PUBLISHED[0] <= ft_param.require() <= FT_PUBLISHED[1]:
        info.append(
            f"FT fora da lista publicada ({FT_PUBLISHED[0]:.2f}–{FT_PUBLISHED[1]:.2f})"
        )
    labels = (ENVELOPE_LABEL,) if variant in ("low", "high") else ()
    items: dict[str, float | None] = {"capex_annualized": capex_annual, "om": om_annual}
    items.update(unpriced_items(SPEC, params))
    return CostResult(
        mode="pipeline",
        variant=variant,
        annual_t=annual_t,
        distance_km=length_km,
        currency="USD",
        base_year=used[f"PIPE-K-{s}"].base_year,
        annual_total=capex_annual + om_annual,
        items=items,
        not_included=SPEC.not_included,
        flags=tuple(flags),
        info=tuple(info),
        labels=labels,
        origins={k: v.origin for k, v in used.items()},
        capex=capex,
    )


SPEC = register_mode(
    ModeSpec(
        name="pipeline",
        cost_function=pipeline_cost,
        param_ids=tuple(
            [f"PIPE-{n}-{v}" for v in ("CENTRAL", "LOW", "HIGH") for n in "KAB"]
            + [
                "PIPE-OM",
                "PIPE-CRF",
                "PIPE-CF",
                "PIPE-FL",
                "PIPE-FT",
                "PIPE-FT-LOW",
                "PIPE-FT-HIGH",
            ]
        ),
        domain={
            "flow_t_per_day": FLOW_DOMAIN,
            "length_km_figures": LENGTH_RANGE,
            "blocking": False,
        },
        not_included=("compressão não incluída", "condicionamento não incluído"),
        unpriced_items=("compression", "conditioning"),
        description="McCollum e Ogden (2006); linhas central, baixa e alta.",
    )
)
