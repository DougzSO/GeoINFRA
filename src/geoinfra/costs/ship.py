"""CO2 ship transport by distance, ZEP (2011), Table 1.

Scale 2.5 Mt/yr, Europe, liquefaction excluded. The source publishes four points (180,
500, 750 and 1500 km). The cost between them is a linear interpolation; outside
180-1500 km the nearest segment is extended and the result is flagged "fora do
domínio". The series has a scale effect that the source gives only at 2.5 and 20
Mt/yr: a flow outside that range is flagged, never rescaled. Liquefaction
(``LIQ-ZEP``), port charges, terminals and conditioning are not part of this cost.
"""

from __future__ import annotations

from collections.abc import Mapping

from geoinfra.costs.params import load_document
from geoinfra.costs.registry import ModeSpec, register_mode, unpriced_items
from geoinfra.costs.types import FLAG_OUT_OF_DOMAIN, CostResult, Param

SHIP_POINTS_KM = (180, 500, 750, 1500)
_IDS = tuple(f"SHIP-ZEP-{km}" for km in SHIP_POINTS_KM)
_DOMAINS = load_document()["domains"]
CAPACITY_MT = (
    _DOMAINS["ship_capacity_mt_per_year"]["min"],
    _DOMAINS["ship_capacity_mt_per_year"]["max"],
)


def eur_per_t(distance_km: float, params: Mapping[str, Param]) -> float:
    """Piecewise-linear unit cost (original basis of the source) at ``distance_km``."""
    xs = SHIP_POINTS_KM
    ys = [params[i].require() for i in _IDS]
    k = 0
    while k < len(xs) - 2 and distance_km > xs[k + 1]:
        k += 1
    slope = (ys[k + 1] - ys[k]) / (xs[k + 1] - xs[k])
    return float(ys[k] + slope * (distance_km - xs[k]))


def ship_cost(
    annual_t: float, distance_km: float, params: Mapping[str, Param]
) -> CostResult:
    unit = eur_per_t(distance_km, params)
    first = params[_IDS[0]]
    flags: list[str] = []
    info = [
        "série da Tabela 1 da fonte (2,5 Mt/ano, Europa), interpolada linearmente "
        "na distância; sem liquefação (LIQ-ZEP à parte)"
    ]
    if not SHIP_POINTS_KM[0] <= distance_km <= SHIP_POINTS_KM[-1]:
        flags.append(FLAG_OUT_OF_DOMAIN)
        info.append(
            f"distância fora de {SHIP_POINTS_KM[0]}–{SHIP_POINTS_KM[-1]} km: "
            "segmento extremo prolongado"
        )
    mt = annual_t / 1e6
    if not CAPACITY_MT[0] <= mt <= CAPACITY_MT[1]:
        flags.append(FLAG_OUT_OF_DOMAIN)
        info.append(
            f"vazão fora de {CAPACITY_MT[0]}–{CAPACITY_MT[1]} Mt/ano: escala da fonte; "
            "o custo unitário tende a ser maior em escala menor"
        )
    total = unit * annual_t
    items: dict[str, float | None] = {"freight": total}
    items.update(unpriced_items(SPEC, params))
    return CostResult(
        mode="ship",
        variant=None,
        annual_t=annual_t,
        distance_km=distance_km,
        currency=str(first.currency),
        base_year=first.base_year,
        annual_total=total,
        items=items,
        not_included=SPEC.not_included,
        flags=tuple(dict.fromkeys(flags)),
        info=tuple(info),
        origins={p: params[p].origin for p in _IDS},
    )


SPEC = register_mode(
    ModeSpec(
        name="ship",
        cost_function=ship_cost,
        param_ids=_IDS,
        domain={
            "distance_km": (SHIP_POINTS_KM[0], SHIP_POINTS_KM[-1]),
            "capacity_mt_per_year": CAPACITY_MT,
            "blocking": False,
        },
        not_included=(
            "liquefação não incluída",
            "condicionamento não incluído",
            "carga e descarga em porto não incluídas",
            "terminais e taxas portuárias não incluídos",
        ),
        unpriced_items=("conditioning", "hub_handling", "terminals"),
        description="ZEP (2011), Tabela 1, navio, 2,5 Mt/ano, Europa.",
    )
)
