"""Truck and rail by unit rate, Stolaroff et al. (2021). Linear, no scale effect."""

from __future__ import annotations

from collections.abc import Mapping

from geoinfra.costs.params import load_document
from geoinfra.costs.registry import ModeSpec, register_mode, unpriced_items
from geoinfra.costs.types import CostResult, Param

RAIL_SHORT_HAUL_KM = load_document()["domains"]["rail_short_haul_km"]["max"]


def _base_year(params: Mapping[str, Param]) -> tuple[int, Param]:
    param = params["STOL-BASE-YEAR"]
    return int(param.require()), param


def road_cost(
    annual_t: float, distance_km: float, params: Mapping[str, Param]
) -> CostResult:
    rate = params["TRUCK-RATE"]
    year, year_param = _base_year(params)
    total = rate.require() * distance_km * annual_t
    items: dict[str, float | None] = {"freight": total}
    items.update(unpriced_items(ROAD, params))
    return CostResult(
        mode="road",
        variant=None,
        annual_t=annual_t,
        distance_km=distance_km,
        currency="USD",
        base_year=year,
        annual_total=total,
        items=items,
        not_included=ROAD.not_included,
        info=(
            "taxa linear por t-km, sem efeito de escala; "
            "distância carregada em um sentido",
        ),
        origins={rate.id: rate.origin, year_param.id: year_param.origin},
    )


def rail_cost(
    annual_t: float, distance_km: float, params: Mapping[str, Param]
) -> CostResult:
    rate, handling = params["RAIL-RATE"], params["RAIL-HANDLING"]
    year, year_param = _base_year(params)
    freight = rate.require() * distance_km * annual_t
    loading = handling.require() * annual_t
    info = ["taxa linear por t-km, sem efeito de escala; valor dos EUA"]
    if distance_km >= RAIL_SHORT_HAUL_KM:
        info.append(
            f"distância ≥ {RAIL_SHORT_HAUL_KM} km: fora da categoria "
            "'short haul' da fonte (informativo)"
        )
    items: dict[str, float | None] = {"freight": freight, "origin_loading": loading}
    items.update(unpriced_items(RAIL, params))
    return CostResult(
        mode="rail",
        variant=None,
        annual_t=annual_t,
        distance_km=distance_km,
        currency="USD",
        base_year=year,
        annual_total=freight + loading,
        items=items,
        not_included=RAIL.not_included,
        info=tuple(info),
        origins={p.id: p.origin for p in (rate, handling, year_param)},
    )


ROAD = register_mode(
    ModeSpec(
        name="road",
        cost_function=road_cost,
        param_ids=("TRUCK-RATE", "STOL-BASE-YEAR"),
        domain={"note": "sem domínio numérico publicado"},
        not_included=(
            "liquefação não incluída",
            "condicionamento não incluído",
            "carga e descarga em hub não incluídas",
            "terminais não incluídos",
        ),
        unpriced_items=("conditioning", "hub_handling", "terminals"),
        description="Stolaroff et al. (2021), Tabela 2, caminhão criogênico.",
    )
)
RAIL = register_mode(
    ModeSpec(
        name="rail",
        cost_function=rail_cost,
        param_ids=("RAIL-RATE", "RAIL-HANDLING", "STOL-BASE-YEAR"),
        domain={"short_haul_km": RAIL_SHORT_HAUL_KM, "blocking": False},
        not_included=(
            "descarga, recondicionamento e ramal no destino não incluídos",
            "liquefação não incluída",
            "condicionamento não incluído",
            "carga e descarga em hub não incluídas",
            "terminais não incluídos",
        ),
        unpriced_items=("conditioning", "hub_handling", "terminals"),
        description="Stolaroff et al. (2021), Tabela 2, ferrovia criogênica.",
    )
)
