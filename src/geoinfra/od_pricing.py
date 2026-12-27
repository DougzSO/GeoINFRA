"""Price the legs of a free origin-destination chain with ``geoinfra.costs`` (ADR-0040).

The page finds the legs (km per modal); this module prices them on one monetary basis.
It adds no cost logic of its own: each leg goes through ``costs.compute`` and is
harmonised with ``costs.harmonize``. Two chain-level items complete a multimodal
chain: one liquefaction per chain that has any non-pipeline leg (``LIQ-ZEP``, the
value the engine already uses for trucks) and one transfer per change of modal
(``TRANSFER-HANDLING``). The result is a draft screening, never a route, a CAPEX
estimate for decision or a feasibility statement.
"""

from __future__ import annotations

import functools
import json
import math
from collections.abc import Mapping, Sequence
from typing import Any

from geoinfra import costs
from geoinfra.costs.harmonize import Indices, harmonize
from geoinfra.costs.params import apply_overrides, load_params
from geoinfra.costs.types import FLAG_OUT_OF_DOMAIN, CostResult
from geoinfra.netopt import (
    ITEM_COMPRESSION,
    ITEM_CONDITIONING,
    ITEM_HANDLING,
    ITEM_LIQUEFACTION,
    ITEM_TERMINALS,
    ITEM_UNLOADING,
    MODE_NAMES,
    NetoptError,
)

OPTIONS = (
    "variant",
    "target_year",
    "target_currency",
    "cost_overrides",
    "include_liquefaction",
)
MODES = ("pipeline", "road", "rail", "ship")
NAMES = {**MODE_NAMES, "ship": "navio"}
ITEM_PORT = "carga e descarga em porto, terminais e taxas portuárias"
ITEM_TRANSFER = "transbordo (só carregamento, por troca de modal)"
EPS_KM = 1e-9


def od_mode_scope(include_liquefaction: bool) -> dict[str, dict[str, list[str]]]:
    """Declared scope of each OD mode (liquefaction: once per non-pipeline chain)."""
    liq_in = [ITEM_LIQUEFACTION] if include_liquefaction else []
    liq_out = [] if include_liquefaction else [ITEM_LIQUEFACTION]
    return {
        "pipeline": {
            "included": ["duto (capital e O&M)"],
            "missing": [ITEM_COMPRESSION, ITEM_CONDITIONING],
        },
        "road": {
            "included": ["frete (retorno vazio embutido)", *liq_in],
            "missing": [*liq_out, ITEM_CONDITIONING, ITEM_HANDLING, ITEM_TERMINALS],
        },
        "rail": {
            "included": ["frete", "carregamento na origem", *liq_in],
            "missing": [
                *liq_out,
                ITEM_CONDITIONING,
                ITEM_UNLOADING,
                ITEM_HANDLING,
                ITEM_TERMINALS,
            ],
        },
        "ship": {
            "included": ["frete marítimo (ZEP, Tabela 1)", *liq_in],
            "missing": [*liq_out, ITEM_CONDITIONING, ITEM_PORT],
        },
    }


def _money(
    amount: float | None,
    cr: CostResult,
    indices: Indices,
    year: int | None,
    currency: str,
) -> float | None:
    if amount is None:
        return None
    return harmonize(amount, cr.currency, cr.base_year, indices, year, currency).value


def _leg(
    mode: str,
    km: float,
    role: str,
    annual_t: float,
    params: Mapping[str, Any],
    indices: Indices,
    year: int,
    currency: str,
    variant: str,
) -> dict[str, Any]:
    options = {"variant": variant} if mode == "pipeline" else {}
    cr = costs.compute(mode, annual_t, km, params=params, **options)

    def conv(value: float | None) -> float | None:
        return _money(value, cr, indices, year, currency)

    items = {k: conv(v) for k, v in cr.items.items()}
    capex_annual = items.get("capex_annualized")
    # unit-rate modes (truck, rail, ship) have no separate capital: the rate is all-in
    opex = (items.get("om") or 0.0) if mode == "pipeline" else conv(cr.annual_total)
    return {
        "mode": mode,
        "role": role,
        "km": km,
        "annual_total": conv(cr.annual_total),
        "capex": conv(cr.capex),
        "capex_annualized": capex_annual,
        "opex": opex,
        "items": items,
        "flags": list(cr.flags),
        "info": list(cr.info),
        "origins": dict(cr.origins),
        "seal": list(cr.seal),
        "not_included": list(cr.not_included),
    }


def _chain(
    alt: Mapping[str, Any],
    annual_t: float,
    params: Mapping[str, Any],
    indices: Indices,
    year: int,
    currency: str,
    variant: str,
    include_liquefaction: bool,
) -> dict[str, Any]:
    legs = []
    for raw in alt["legs"]:
        mode, km = raw["mode"], float(raw["km"])
        if mode not in MODES:
            raise NetoptError(f"{alt.get('id')}: unknown mode {mode!r}")
        if not math.isfinite(km) or km < 0:
            raise NetoptError(f"{alt.get('id')}: invalid km for a {mode} leg")
        if km <= EPS_KM:
            continue  # a zero-length access leg is not priced
        legs.append(
            _leg(
                mode,
                km,
                raw.get("role", "trunk"),
                annual_t,
                params,
                indices,
                year,
                currency,
                variant,
            )
        )
    modes = sorted({leg["mode"] for leg in legs})
    chain_items: dict[str, dict[str, Any]] = {}
    origins: dict[str, str] = {}
    if include_liquefaction and any(m != "pipeline" for m in modes):
        liq = params["LIQ-ZEP"]
        amount = liq.require() * annual_t
        chain_items["liquefaction"] = {
            "annual_total": harmonize(
                amount, str(liq.currency), liq.base_year, indices, year, currency
            ).value,
            "note": "uma liquefação por cadeia; transferência de contexto "
            "(ZEP, Europa, 2,5 Mt/ano)",
        }
        origins["LIQ-ZEP"] = liq.origin
    transfers = int(alt.get("transfers", 0))
    if transfers:
        tr = params["TRANSFER-HANDLING"]
        base = params["STOL-BASE-YEAR"]
        amount = tr.require() * annual_t * transfers
        chain_items["transfer"] = {
            "annual_total": harmonize(
                amount, "USD", int(base.require()), indices, year, currency
            ).value,
            "count": transfers,
            "note": "carregamento por troca de modal; "
            "descarga, tempo e espera não cobertos",
        }
        origins["TRANSFER-HANDLING"] = tr.origin
    for leg in legs:
        origins.update(leg["origins"])
    capex_legs = [leg["capex"] for leg in legs if leg["capex"] is not None]
    capex_annual = sum(leg["capex_annualized"] or 0.0 for leg in legs)
    opex = sum(leg["opex"] or 0.0 for leg in legs) + sum(
        c["annual_total"] for c in chain_items.values()
    )
    annual = capex_annual + opex
    scope = od_mode_scope(include_liquefaction)
    km_by_mode = {m: sum(leg["km"] for leg in legs if leg["mode"] == m) for m in modes}
    flags = sorted({f for leg in legs for f in leg["flags"]})
    return {
        "id": alt["id"],
        "legs": legs,
        "chain_items": chain_items,
        "km_total": sum(leg["km"] for leg in legs),
        "km_by_mode": km_by_mode,
        "capex": sum(capex_legs) if capex_legs else None,
        "capex_scope": "só trechos de duto; caminhão, ferrovia e navio usam "
        "tarifa por t-km (sem CAPEX separado)",
        "capex_annualized": capex_annual,
        "opex": opex,
        "annual_total": annual,
        "lcot": annual / annual_t,
        "currency": currency,
        "year": year,
        "flags": flags,
        "out_of_domain": FLAG_OUT_OF_DOMAIN in flags,
        "seal": [
            o for o in ("LITERATURA", "HIPÓTESE", "USUÁRIO") if o in origins.values()
        ],
        "origins": origins,
        "scope": {m: scope[m] for m in modes},
        "not_included": [
            f"{NAMES[m]}: {', '.join(scope[m]['missing'])}" for m in modes
        ],
        "partial": True,
    }


@functools.lru_cache(maxsize=1)
def _tables() -> tuple[Mapping[str, Any], Indices]:
    """Parameters and price indices, read once: the portal prices many flows a click."""
    return load_params(), Indices.load()


def price(
    annual_t: float,
    alternatives: Sequence[Mapping[str, Any]],
    options: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Price each alternative (legs and a count of transfers) at ``annual_t`` t/yr."""
    options = dict(options or {})
    unknown = sorted(set(options) - set(OPTIONS))
    if unknown:
        raise NetoptError(f"unknown option(s): {unknown}")
    if not (math.isfinite(annual_t) and annual_t > 0):
        raise NetoptError("annual_t must be positive and finite")
    currency = options.get("target_currency", "USD")
    variant = options.get("variant", "central")
    include_liq = bool(options.get("include_liquefaction", True))
    loaded, indices = _tables()
    params = apply_overrides(loaded, options.get("cost_overrides"))  # a copy
    year = options.get("target_year") or indices.last_complete_year
    return {
        "basis": {
            "currency": currency,
            "year": int(year),
            "annual_t": annual_t,
            "variant": variant,
            "include_liquefaction": include_liq,
        },
        "alternatives": [
            _chain(
                a, annual_t, params, indices, int(year), currency, variant, include_liq
            )
            for a in alternatives
        ],
    }


def price_json(request: str) -> str:
    """``price`` on JSON text, returning JSON text (the worker's pricing call)."""
    req = json.loads(request)
    out = price(float(req["annual_t"]), req["alternatives"], req.get("options"))
    return json.dumps(out, ensure_ascii=False, allow_nan=False)
