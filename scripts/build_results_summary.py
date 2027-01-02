#!/usr/bin/env python
"""Runs the engine on the default configuration of each pilot and writes the results documents.

For every pilot with ``run_in_portal: true`` in ``data/pilots/<id>/pilot.yaml`` and every
spatial preset published in ``site/static/data/modelar/<id>/``, the script runs
``geoinfra.engine.run`` natively (the same code the browser runs under Pyodide) with the
default request of the page, and writes, all generated, nothing by hand:

* ``docs/results/<pilot>.md``   results document (Portuguese), with date, commit and hashes
* ``docs/results/<pilot>.csv``  one row per preset and alternative, real values
* ``docs/results/figures/<pilot>-*.svg``  map, LCOT bars, LCOT per source (plain SVG, no
  plotting dependency)
* ``data/private/sp/briefing-petrobras.md``  comparison with the funder's material; written
  only when the private inputs exist; the folder is git-ignored and never versioned.

Usage (from the repository root)::

    python scripts/build_results_summary.py            # writes docs/results and the private file
    python scripts/build_results_summary.py --out DIR  # elsewhere, e.g. to compare two runs

Two runs give the same files, except the volatile parts: the generation date, the commit line
and the solver wall-clock (``solve_s`` column and the final timing table). ``stable()``
removes exactly those, and is what the tests compare.

The default request is the one the page sends on load: SP runs configurations b, c, d and e with a
shortfall penalty of 1,000,000 per kt (DEFAULT_SHORTFALL_PENALTY of
``site/static/js/modelar-dynamic-core.js``); ES runs configuration a only (ADR-0030).
Nothing is estimated here: a status other than optimal is written as such, without figures.
"""

# ruff: noqa: E501  (long lines are Markdown table rows)
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import statistics
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import yaml  # noqa: E402

from geoinfra import engine, netopt  # noqa: E402
from geoinfra.costs.params import load_params  # noqa: E402
from geoinfra.hashing import sha256_value  # noqa: E402

DATA = ROOT / "site" / "static" / "data" / "modelar"
OUT_DEFAULT = ROOT / "docs" / "results"
PRIVATE_SP = ROOT / "data" / "private" / "sp"

# Default request of the page (``toRunRequest`` on the default values); see the module docstring.
DEFAULT_REQUEST: dict[str, tuple[list[str], dict[str, Any]]] = {
    "sp": (
        ["b", "c", "d", "e"],
        {"multiple_optima_check": False, "shortfall_penalty_per_kt": 1_000_000},
    ),
    "es": (["a"], {"multiple_optima_check": False}),
}
PILOT_TITLE = {"sp": "São Paulo", "es": "Espírito Santo"}
SOLVED = ("optimal", "feasible_not_proven")
NAVY, CYAN, ORANGE, GREY = "#0b3a66", "#3aa6bd", "#c0561b", "#8a96a3"
VOLATILE_MARK = "<!-- volatile -->"
CSV_COLUMNS = [
    "pilot",
    "preset",
    "alternative",
    "name",
    "status",
    "delivered_kt_per_year",
    "trunk_km",
    "branch_km",
    "capex_annualized",
    "opex",
    "shortfall_penalty",
    "annual_cost",
    "unserved_kt_per_year",
    "lcot",
    "currency",
    "base_year",
    "cost_partial",
    "mip_gap",
    "plants_by_modal",
    "seals",
    "params_sha256",
    "graph_sha256",
    "solve_s",
]


# --------------------------------------------------------------------------- formatting
def br(value: float | None, digits: int = 0) -> str:
    """pt-BR number: thousands with a dot, decimals with a comma; '—' when absent."""
    if value is None:
        return "—"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".")


def fixed(value: float | None, digits: int) -> str:
    return "" if value is None else f"{value:.{digits}f}"


def git(*args: str) -> str:
    try:
        done = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return ""
    return done.stdout.strip()


# --------------------------------------------------------------------------- engine runs
def pilots_to_run() -> list[str]:
    found = []
    for path in sorted((ROOT / "data" / "pilots").glob("*/pilot.yaml")):
        contract = yaml.safe_load(path.read_text("utf-8"))
        if contract.get("run_in_portal"):
            found.append(contract["pilot_id"])
    return found


def presets_of(pilot: str, contract: Mapping[str, Any]) -> list[str]:
    hidden = {
        p["name"]
        for p in contract.get("spatial_presets", [])
        if p.get("portal_graph") is False
    }
    names = [
        f.name.removeprefix("graph_").removesuffix(".json")
        for f in sorted((DATA / pilot).glob("graph_*.json"))
    ]
    order = [p["name"] for p in contract.get("spatial_presets", [])]
    ranked = sorted(
        names, key=lambda n: (order.index(n) if n in order else len(order), n)
    )
    return [n for n in ranked if n not in hidden]


def run_pilot(pilot: str) -> dict[str, Any]:
    contract = yaml.safe_load(
        (ROOT / "data/pilots" / pilot / "pilot.yaml").read_text("utf-8")
    )
    configs, options = DEFAULT_REQUEST[pilot]
    params = load_params()
    crf, om = params["PIPE-CRF"].require(), params["PIPE-OM"].require()
    runs = []
    for preset in presets_of(pilot, contract):
        graph = json.loads((DATA / pilot / f"graph_{preset}.json").read_text("utf-8"))
        matrix_file = DATA / pilot / f"road_matrix_{preset}.json"
        matrix = (
            json.loads(matrix_file.read_text("utf-8")) if matrix_file.exists() else None
        )
        result = engine.run(contract, graph, matrix, options, configs)
        runs.append({"preset": preset, "graph": graph, "result": result})
    return {
        "pilot": pilot,
        "contract": contract,
        "configs": configs,
        "options": options,
        "liquefaction": liquefaction_runs(pilot, contract),
        "crf": crf,
        "om": om,
        "runs": runs,
    }


# d and e are run with and without the truck liquefaction, in every pilot that has road
# (ADR-0038). Same penalty for both pilots, so the two settings are comparable.
LIQUEFACTION_OPTIONS = {
    "multiple_optima_check": False,
    "shortfall_penalty_per_kt": 1_000_000,
}
MODE_LABEL = {"pipeline": "duto", "road": "caminhão", "rail": "ferrovia"}


def liquefaction_runs(pilot: str, contract: Mapping[str, Any]) -> list[dict[str, Any]]:
    runs = []
    for preset in presets_of(pilot, contract):
        matrix_file = DATA / pilot / f"road_matrix_{preset}.json"
        if not matrix_file.exists():
            continue
        graph = json.loads((DATA / pilot / f"graph_{preset}.json").read_text("utf-8"))
        matrix = json.loads(matrix_file.read_text("utf-8"))
        on, off = (
            engine.run(
                contract,
                graph,
                matrix,
                {**LIQUEFACTION_OPTIONS, "include_liquefaction": flag},
                ["d", "e"],
            )
            for flag in (True, False)
        )
        runs.append({"preset": preset, "on": on, "off": off})
    return runs


def decisions_of(alt: Mapping[str, Any]) -> dict[str, str]:
    return {
        s["source"]: s["decision"] for s in (alt.get("level2") or {}).get("sources", [])
    }


def changed_plants(on: Mapping[str, Any], off: Mapping[str, Any]) -> int:
    """Plants whose decision (duto, caminhão, excluded) differs between two runs."""
    a, b = decisions_of(on), decisions_of(off)
    return sum(1 for s in a.keys() | b.keys() if a.get(s) != b.get(s))


def scope_section(*results: Mapping[str, Any]) -> list[str]:
    """Declared scope of each mode compared by the alternatives of the runs."""
    modes: dict[str, Any] = {}
    for alt in (a for r in results for a in r["alternatives"]):
        modes.update(((alt.get("level1") or {}).get("scope") or {}).get("modes", {}))
    lines = [
        "",
        "## Escopo do custo por modal",
        "",
        "| Modal | Inclui | Falta |",
        "|---|---|---|",
    ]
    for mode in sorted(modes):
        lines.append(
            f"| {MODE_LABEL[mode]} | {', '.join(modes[mode]['included'])} | "
            f"{', '.join(modes[mode]['missing'])} |"
        )
    unequal = netopt.scope_comparison(modes, modes)["not_equivalent"]
    if unequal:
        lines += ["", f"**Escopo não equivalente:** {'; '.join(unequal)}."]
    lines += ["", "Nenhum modal inclui captura."]
    return lines


def liquefaction_section(runs: Sequence[Mapping[str, Any]]) -> list[str]:
    if not runs:
        return []
    value = runs[0]["on"]["cost_basis"]["liquefaction"]
    lines = [
        "",
        "## d e e com e sem liquefação no caminhão",
        "",
        f"Liquefação: {br(value['original']['value'], 1)} EUR/t de {value['original']['base_year']} "
        "(Zero Emissions Platform, 2011, valor da cadeia de navio, Europa), convertida pelo IHPC da área "
        f"do euro e pela taxa USD/EUR do BCE para {br(value['value_per_t'], 2)} "
        f"{runs[0]['on']['cost_basis']['target']['currency']}/t de {runs[0]['on']['cost_basis']['target']['year']}. "
        f"Origem LITERATURA, **{value['label']}**. Ligada por padrão. "
        "Penalidade de déficit de 1.000.000 por kt (HIPÓTESE) nas duas opções.",
        "",
        "| Preset | Alt. | Liquefação | Status | Usinas por duto | Usinas por caminhão | Não atendidas | LCOT | Escopo não equivalente |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    changes = []
    for run in runs:
        off_alts = {a["id"]: a for a in run["off"]["alternatives"]}
        for alt in run["on"]["alternatives"]:
            other = off_alts[alt["id"]]
            for label, a in (("com", alt), ("sem", other)):
                level1 = a.get("level1") or {}
                scope = level1.get("scope") or {}
                solved = a["status"] in SOLVED and scope.get("declared")
                counts = level1.get("decisions") or {}
                lines.append(
                    f"| {run['preset']} | {a['id']} | {label} | {a['status']} | "
                    + (
                        f"{counts.get('pipeline', 0)} | {counts.get('road', 0)} | "
                        f"{counts.get('excluded', 0)} | {br(level1.get('cost_per_t'), 2)}"
                        if solved
                        else "— | — | — | —"
                    )
                    + f" | {'; '.join(scope.get('not_equivalent', [])) or 'um só modal comparado'} |"
                )
            if alt["status"] in SOLVED and other["status"] in SOLVED:
                changes.append(
                    f"| {run['preset']} | {alt['id']} | {changed_plants(alt, other)} |"
                )
    lines += [
        "",
        "Usinas que mudam de decisão (duto, caminhão ou não atendida) ao ligar ou desligar a liquefação:",
        "",
        "| Preset | Alt. | Usinas que mudam |",
        "|---|---|---|",
        *changes,
    ]
    return lines


def modal_counts(alt: Mapping[str, Any]) -> str:
    """``mode:plants`` pairs of the served sources, e.g. ``pipeline:12|road:119``."""
    found: dict[str, int] = {}
    for s in (alt.get("level2") or {}).get("sources", []):
        if s.get("decision") not in (None, "excluded"):
            found[s["decision"]] = found.get(s["decision"], 0) + 1
    return "|".join(f"{k}:{v}" for k, v in sorted(found.items()))


def modal_section(
    rows: Sequence[Mapping[str, Any]], contract: Mapping[str, Any]
) -> list[str]:
    """Modal per plant for every alternative, plus the reason when d keeps one modal only."""
    label = {"pipeline": "duto", "road": "caminhão", "rail": "ferrovia"}
    lines = [
        "",
        "## Modal por usina",
        "",
        "| Preset | Alt. | Usinas por modal | LCOT por modal (moeda/t) |",
        "|---|---|---|---|",
    ]
    for r in rows:
        if r["lcot"] is None:
            continue
        by: dict[str, list[float]] = {}
        kt: dict[str, float] = {}
        cost: dict[str, float] = {}
        for s in (r["_alt"].get("level2") or {}).get("sources", []):
            if s.get("decision") in (None, "excluded"):
                continue
            by.setdefault(s["decision"], []).append(s["cost_per_t"])
            kt[s["decision"]] = kt.get(s["decision"], 0.0) + s["supply_kt"]
            cost[s["decision"]] = cost.get(s["decision"], 0.0) + s["total_cost"]
        plants = " + ".join(
            f"{label.get(m, m)}: {len(v)}" for m, v in sorted(by.items())
        )
        lcots = " · ".join(
            f"{label.get(m, m)} {br(cost[m] / (kt[m] * 1000), 2)}" for m in sorted(by)
        )
        lines.append(f"| {r['preset']} | {r['alternative']} | {plants} | {lcots} |")
    single = [
        r
        for r in rows
        if r["alternative"] == "d"
        and r["lcot"] is not None
        and "|" not in r["plants_by_modal"]
    ]
    if single:
        mine = single[0]["preset"]
        base = {
            r["alternative"]: r
            for r in rows
            if r["preset"] == mine and r["lcot"] is not None
        }
        others = "; ".join(
            f"{k} {br(base[k]['lcot'], 2)}" for k in ("b", "c", "e") if k in base
        )
        lines += [
            "",
            "**Por que d tem um só modal.** O MILP de d escolhe, por usina, o menor custo "
            "entre a rede compartilhada e o caminhão até a REPLAN. Em "
            f"{', '.join(sorted({r['preset'] for r in single}))} o caminhão saiu mais barato "
            f"para todas as usinas atendidas (modal único: {label.get(single[0]['plants_by_modal'].split(':')[0], 'ver tabela')}); "
            f"no preset {mine} o LCOT de d é {br(single[0]['lcot'], 2)} USD/t "
            f"(demais alternativas: {others}). Isto não mostra que o caminhão é melhor: o custo "
            "do caminhão é uma taxa linear por t-km de Stolaroff et al. (2021), CO₂ criogênico, "
            "com a liquefação de um valor de navio europeu (transferência de contexto) e "
            "**sem terminal**; o da rede não tem compressão; o escopo não é equivalente "
            "e nenhuma das duas inclui captura. O recebimento por caminhão "
            "na REPLAN é HIPÓTESE (sem terminal documentado). Os km rodoviários vêm da "
            "matriz sobre as rodovias do IBGE rasterizadas, não de uma rede viária verificada.",
        ]
    rail = (contract.get("modes") or {}).get("rail") or {}
    if rail.get("enabled") is False and rail.get("note"):
        lines += [
            "",
            "**Ferrovia não habilitada** (sem terminal ferroviário com fonte no contrato do piloto). "
            "Nota do contrato: " + " ".join(str(rail["note"]).split()),
        ]
    return lines


def rows_of(
    run: Mapping[str, Any], pilot: str, crf: float, om: float
) -> list[dict[str, Any]]:
    result = run["result"]
    rows = []
    for alt in result["alternatives"]:
        level1 = alt.get("level1") or {}
        objective = level1.get("objective") or {}
        solved = alt["status"] in SOLVED and objective.get("total") is not None
        network = objective.get("network_cost") or 0.0
        legs = objective.get("direct_leg_cost") or 0.0
        penalty = objective.get("shortfall_penalty_cost") or 0.0
        rows.append(
            {
                "pilot": pilot,
                "preset": run["preset"],
                "alternative": alt["id"],
                "name": alt["name"],
                "status": alt["status"],
                "delivered_kt_per_year": level1.get("delivered_kt_per_year")
                if solved
                else None,
                "trunk_km": level1.get("pipeline_km_trunk") if solved else None,
                "branch_km": level1.get("pipeline_km_branch") if solved else None,
                "capex_annualized": network * crf / (crf + om) if solved else None,
                "opex": network * om / (crf + om) + legs if solved else None,
                "shortfall_penalty": penalty if solved else None,
                "annual_cost": objective.get("total") if solved else None,
                "unserved_kt_per_year": level1.get("unserved_kt_per_year")
                if solved
                else None,
                "lcot": level1.get("cost_per_t") if solved else None,
                "currency": objective.get("currency", ""),
                "base_year": objective.get("base_year", ""),
                "cost_partial": bool(objective.get("partial")) if solved else "",
                "mip_gap": (alt.get("solver") or {}).get("mip_gap"),
                "plants_by_modal": modal_counts(alt) if solved else "",
                "seals": "+".join((alt.get("seal") or {}).get("selo", [])),
                "params_sha256": result["seal"]["params_sha256"],
                "graph_sha256": result["seal"]["graph_sha256"],
                "solve_s": (alt.get("solver") or {}).get("seconds"),
                "_alt": alt,
            }
        )
    return rows


def csv_text(rows: Sequence[Mapping[str, Any]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for r in rows:
        writer.writerow(
            [
                r["pilot"],
                r["preset"],
                r["alternative"],
                r["name"],
                r["status"],
                fixed(r["delivered_kt_per_year"], 3),
                fixed(r["trunk_km"], 3),
                fixed(r["branch_km"], 3),
                fixed(r["capex_annualized"], 0),
                fixed(r["opex"], 0),
                fixed(r["shortfall_penalty"], 0),
                fixed(r["annual_cost"], 0),
                fixed(r["unserved_kt_per_year"], 3),
                fixed(r["lcot"], 2),
                r["currency"],
                r["base_year"],
                r["cost_partial"],
                "" if r["mip_gap"] is None else f"{r['mip_gap']:.2e}",
                r["plants_by_modal"],
                r["seals"],
                r["params_sha256"],
                r["graph_sha256"],
                fixed(r["solve_s"], 2),
            ]
        )
    return out.getvalue()


# --------------------------------------------------------------------------- SVG figures
def _svg(width: int, height: int, body: str, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{title}" '
        f'font-family="Helvetica, Arial, sans-serif" font-size="12">'
        f'<title>{title}</title><rect width="100%" height="100%" fill="#ffffff"/>{body}</svg>\n'
    )


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def figure_bars(rows: Sequence[Mapping[str, Any]], pilot: str) -> str:
    solved = [r for r in rows if r["lcot"] is not None]
    if not solved:
        return _svg(
            600,
            60,
            '<text x="10" y="30">Nenhuma alternativa com solução.</text>',
            "LCOT",
        )
    currency = solved[0]["currency"]
    top = max(r["lcot"] for r in solved)
    left, bar_w, row_h = 560, 300, 26
    body = [
        f'<text x="10" y="20" font-weight="bold">LCOT por alternativa ({currency} por t de CO₂ entregue)</text>'
    ]
    for i, r in enumerate(solved):
        y = 40 + i * row_h
        w = max(1.0, bar_w * r["lcot"] / top)
        color = NAVY if r["alternative"] == "c" else CYAN
        label = f"{r['preset']} · {r['alternative']} · {r['name']}"
        if r["unserved_kt_per_year"]:
            label += " · entrega parcial"
        body.append(
            f'<text x="{left - 8}" y="{y + 14}" text-anchor="end">{_esc(label)}</text>'
        )
        body.append(
            f'<rect x="{left}" y="{y}" width="{w:.1f}" height="18" fill="{color}"/>'
        )
        body.append(
            f'<text x="{left + w + 6:.1f}" y="{y + 14}">{br(r["lcot"], 2)}</text>'
        )
    height = 50 + len(solved) * row_h
    return _svg(
        left + bar_w + 90,
        height,
        "".join(body),
        f"LCOT por alternativa, piloto {pilot}",
    )


def _geometry_points(alt: Mapping[str, Any]) -> list[tuple[float, float]]:
    points = []
    for feature in (alt.get("geojson") or {}).get("features", []):
        points += [(c[0], c[1]) for c in feature["geometry"]["coordinates"]]
    return points


def figure_map(run: Mapping[str, Any], pilot: str) -> str:
    """Used edges of the alternatives of one preset on plain lon/lat (no basemap)."""
    nodes = run["graph"]["nodes"]
    drawn = [a for a in run["result"]["alternatives"] if a.get("geojson")]
    pts = [(n["lon"], n["lat"]) for n in nodes if n.get("lon") is not None]
    if not pts:
        return _svg(600, 60, '<text x="10" y="30">Sem coordenadas.</text>', "Mapa")
    lon0, lon1 = min(p[0] for p in pts), max(p[0] for p in pts)
    lat0, lat1 = min(p[1] for p in pts), max(p[1] for p in pts)
    import math

    kx = math.cos(math.radians((lat0 + lat1) / 2))
    width = 820
    scale = (width - 20) / max((lon1 - lon0) * kx, 1e-9)
    height = int((lat1 - lat0) * scale) + 90

    def xy(lon: float, lat: float) -> tuple[float, float]:
        return 10 + (lon - lon0) * kx * scale, 40 + (lat1 - lat) * scale

    body = [
        f'<text x="10" y="20" font-weight="bold">Trechos usados, preset {_esc(run["preset"])} '
        f"(linhas esquemáticas do grafo; não são traçados)</text>"
    ]
    shown = next((a for a in drawn if a["id"] == "c"), drawn[0] if drawn else None)
    for feature in (shown or {}).get("geojson", {}).get("features", []):
        coords = [xy(*c) for c in feature["geometry"]["coordinates"]]
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
        ref = feature["properties"].get("reference")
        body.append(
            f'<polyline points="{d}" fill="none" stroke="{ORANGE if ref else NAVY}" '
            f'stroke-width="{2.2 if ref else 1.0}" stroke-opacity="0.85"/>'
        )
    for n in nodes:
        if n["kind"] == "source":
            x, y = xy(n["lon"], n["lat"])
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{GREY}"/>')
        elif n["kind"] == "destination":
            x, y = xy(n["lon"], n["lat"])
            body.append(
                f'<rect x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" fill="#b3261e"/>'
            )
    legend_y = height - 40
    for k, text in enumerate(
        (
            "cinza: fontes · quadrado vermelho: destino · laranja: trecho da faixa de referência · azul: ramais e ligação",
            "coordenadas lon/lat; escala horizontal corrigida pelo cosseno da latitude média; sem mapa-base",
        )
    ):
        body.append(f'<text x="10" y="{legend_y + 18 * k}">{text}</text>')
    return _svg(width, height, "".join(body), f"Mapa esquemático, piloto {pilot}")


def source_lcots(alt: Mapping[str, Any]) -> list[float]:
    return sorted(
        s["cost_per_t"]
        for s in (alt.get("level2") or {}).get("sources", [])
        if s.get("cost_per_t") is not None and s.get("decision") != "excluded"
    )


def figure_sources(run: Mapping[str, Any], pilot: str) -> str | None:
    best = next(
        (
            a
            for a in run["result"]["alternatives"]
            if a["id"] == "c" and a["status"] in SOLVED
        ),
        next((a for a in run["result"]["alternatives"] if a["status"] in SOLVED), None),
    )
    if best is None:
        return None
    values = source_lcots(best)
    if not values:
        return None
    currency = best["level1"]["objective"]["currency"]
    width, height, left, top, plot_h = 820, 330, 70, 50, 220
    peak = max(values)
    step = (width - left - 20) / len(values)
    body = [
        f'<text x="10" y="20" font-weight="bold">LCOT por fonte, alternativa {best["id"]}, '
        f"preset {_esc(run['preset'])} ({currency}/t, ordem crescente)</text>",
        f'<line x1="{left}" y1="{top + plot_h}" x2="{width - 10}" y2="{top + plot_h}" stroke="#444"/>',
        f'<text x="{left - 6}" y="{top + 10}" text-anchor="end">{br(peak, 1)}</text>',
        f'<text x="{left - 6}" y="{top + plot_h}" text-anchor="end">0</text>',
    ]
    for i, v in enumerate(values):
        h = plot_h * v / peak
        body.append(
            f'<rect x="{left + i * step:.2f}" y="{top + plot_h - h:.1f}" '
            f'width="{max(step - 0.6, 0.5):.2f}" height="{h:.1f}" fill="{NAVY}"/>'
        )
    mid = statistics.median(values)
    body.append(
        f'<text x="{left}" y="{top + plot_h + 28}">{len(values)} fontes · mínimo {br(values[0], 2)} · '
        f"mediana {br(mid, 2)} · máximo {br(peak, 2)} {currency}/t</text>"
    )
    body.append(
        f'<text x="{left}" y="{top + plot_h + 48}">cada barra é uma fonte do grafo (id anônimo); '
        f"custo direto + parte do custo compartilhado, repartido por fluxo × km</text>"
    )
    return _svg(width, height, "".join(body), f"LCOT por fonte, piloto {pilot}")


# --------------------------------------------------------------------------- documents
def input_facts(run: Mapping[str, Any]) -> dict[str, Any]:
    nodes = run["graph"]["nodes"]
    sources = [n for n in nodes if n["kind"] == "source"]
    supply = {
        case: sum((n.get("supply") or {}).get(case) or 0.0 for n in sources)
        for case in ("low", "central", "high")
    }
    return {
        "sources": len(sources),
        "with_supply": sum(
            1 for n in sources if (n.get("supply") or {}).get("central") is not None
        ),
        "destinations": [n["id"] for n in nodes if n["kind"] == "destination"],
        "nodes": len(nodes),
        "edges": len(run["graph"]["edges"]),
        "supply": supply,
    }


def supply_base(contract: Mapping[str, Any]) -> dict[str, Any]:
    """Counts read from the supply table named in the pilot contract (nothing estimated)."""
    spec = contract.get("sources", {})
    table = ROOT / str(spec.get("table", ""))
    info: dict[str, Any] = {
        "unit": spec.get("unit", ""),
        "note": " ".join(str(spec.get("note", "")).split()),
    }
    if table.is_file():
        with table.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        info["rows"] = len(rows)
        counts: dict[str, int] = {}
        for r in rows:
            counts[r.get(spec.get("class_column", ""), "")] = (
                counts.get(r.get(spec.get("class_column", ""), ""), 0) + 1
            )
        info["classes"] = dict(sorted(counts.items()))
        column = (spec.get("supply_columns") or {}).get("central", "")
        values = [float(r[column]) for r in rows if r.get(column) not in (None, "")]
        if values:
            info["max_central"] = max(values)
            info["above"] = {}
            for preset in contract.get("criteria_presets", []):
                floor = (preset.get("rules") or {}).get("min_supply_kt_per_year")
                if floor is not None:
                    info["above"][preset["name"]] = (
                        floor,
                        sum(1 for v in values if v > floor),
                        (preset.get("rules") or {}).get(
                            "max_distance_to_right_of_way_km"
                        ),
                    )
        if rows and "located" in rows[0]:
            info["located"] = sum(1 for r in rows if r["located"] == "yes")
    return info


def results_markdown(
    data: Mapping[str, Any], rows: Sequence[Mapping[str, Any]], date: str, commit: str
) -> str:
    pilot = data["pilot"]
    contract_hash = sha256_value(data["contract"])
    configs, options = data["configs"], data["options"]
    lines = [
        f"# Resultados do piloto {PILOT_TITLE[pilot]}",
        "",
        "> Gerado por `scripts/build_results_summary.py`. Não editar à mão: rode o script de novo.",
        "> Alternativas de triagem exploratória; não são rotas aprovadas, viabilidade nem engenharia.",
        "",
        f"Data de geração: {date}",
        f"Commit do código: {commit}",
        f"Hash do contrato do piloto (`pilot.yaml`, JSON canônico): `{contract_hash[:16]}`",
        f"Configurações executadas: {', '.join(configs)} · opções: "
        f"`{json.dumps(options, sort_keys=True)}`",
        f"Parâmetros de custo: PIPE-CRF {br(data['crf'], 4)} · PIPE-OM {br(data['om'], 4)} "
        "(a divisão CAPEX/OPEX deriva do custo da rede com estes dois valores; não é saída separada do motor)",
        "",
        "## Dados de entrada por preset",
        "",
        "| Preset | Fontes (com oferta) | Destino | Oferta baixa (kt/ano) | Oferta central (kt/ano) | Oferta alta (kt/ano) | Nós | Arestas | Hash dos parâmetros | Hash do grafo |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for run in data["runs"]:
        f = input_facts(run)
        seal = run["result"]["seal"]
        lines.append(
            f"| {run['preset']} | {f['with_supply']} de {f['sources']} | {', '.join(f['destinations'])} | "
            f"{br(f['supply']['low'], 1)} | {br(f['supply']['central'], 1)} | {br(f['supply']['high'], 1)} | "
            f"{br(f['nodes'])} | {br(f['edges'])} | `{seal['params_sha256'][:12]}` | `{seal['graph_sha256'][:12]}` |"
        )
    base = supply_base(data["contract"])
    grid = data["contract"].get("grid", {})
    network = data["contract"].get("reference_infrastructure", {}).get("network", {})
    lines += ["", "## Base de oferta e grade (lidas do contrato do piloto)", ""]
    if "rows" in base:
        classes = ", ".join(f"classe {k}: {v}" for k, v in base["classes"].items())
        located = f"; com coordenadas: {base['located']}" if "located" in base else ""
        lines.append(
            f"- Tabela de oferta: {base['rows']} registros ({classes}){located}."
        )
    if "max_central" in base:
        lines.append(
            f"- Maior oferta individual (cenário central): {br(base['max_central'], 1)} kt por unidade e período declarado."
        )
    for name, (floor, count, dist) in base.get("above", {}).items():
        near = (
            f", a menos de {br(dist)} km do tronco (linha reta)"
            if dist is not None
            else ""
        )
        lines.append(
            f"- Preset de critérios `{name}`: oferta acima de {br(floor)} kt/ano{near} (estrito); "
            f"unidades da tabela acima do limiar de oferta: {count}."
        )
    lines.append(f"- Unidade da oferta no contrato: {base['unit']}. {base['note']}")
    lines.append(f"- Grade: células de {grid.get('cell_m', '—')} m.")

    if network.get("node_spacing_km"):
        lines.append(
            f"- Rede de referência (ADR-0034): um nó de tronco a cada {br(network['node_spacing_km'])} km."
        )
    lines += [
        "",
        "## Resultados por alternativa",
        "",
        "Valores anuais em USD de 2024 (moeda e ano-base na tabela). LCOT = custo anualizado de "
        "transporte do sistema dividido pelo CO₂ entregue; é parcial (itens não incluídos abaixo) "
        "e não inclui captura. O LCOT não inclui a penalidade de déficit: uma alternativa que entrega "
        'menos (coluna "Não atendido") não é comparável com outra que entrega tudo.',
        "",
        "| Preset | Alt. | Status | Entregue (kt/ano) | Não atendido (kt/ano) | Tronco (km) | Ramal (km) | CAPEX anualizado | OPEX | Penalidade de déficit | Custo anual (com penalidade) | LCOT | Moeda · ano | Selos |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r["lcot"] is None and r["delivered_kt_per_year"] is None:
            lines.append(
                f"| {r['preset']} | {r['alternative']} | {r['status']} | — | — | — | — | — | — | — | — | — | — | {r['seals']} |"
            )
            continue
        lines.append(
            f"| {r['preset']} | {r['alternative']} | {r['status']} | {br(r['delivered_kt_per_year'], 1)} | "
            f"{br(r['unserved_kt_per_year'], 1)} | {br(r['trunk_km'], 1)} | {br(r['branch_km'], 1)} | "
            f"{br(r['capex_annualized'])} | {br(r['opex'])} | {br(r['shortfall_penalty'])} | "
            f"{br(r['annual_cost'])} | {br(r['lcot'], 2)} | {r['currency']} · {r['base_year']} | {r['seals']} |"
        )
    lines += [
        "",
        "## Dispersão do LCOT entre as fontes",
        "",
        "| Preset | Alt. | Fontes atendidas | LCOT mínimo | LCOT mediano | LCOT máximo |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        values = source_lcots(r["_alt"]) if r["lcot"] is not None else []
        if values:
            lines.append(
                f"| {r['preset']} | {r['alternative']} | {len(values)} | {br(values[0], 2)} | "
                f"{br(statistics.median(values), 2)} | {br(values[-1], 2)} |"
            )
    if any(r["plants_by_modal"] for r in rows):
        lines += modal_section(rows, data["contract"])
    lines += scope_section(
        data["runs"][0]["result"], *(r["on"] for r in data["liquefaction"][:1])
    )
    lines += liquefaction_section(data["liquefaction"])
    default = data["runs"][0]["preset"]
    lines += [
        "",
        "## Figuras",
        "",
        f"![LCOT por alternativa](figures/{pilot}-lcot.svg)",
        "",
        f"![Trechos usados no preset {default}](figures/{pilot}-mapa.svg)",
        "",
    ]
    if any(figure_sources(run, pilot) for run in data["runs"][:1]):
        lines += [f"![LCOT por fonte](figures/{pilot}-lcot-fontes.svg)", ""]
    lines += [
        "## Limites",
        "",
        "- Linhas retas esquemáticas entre nós do grafo; conexão vem só das arestas do grafo, nunca de proximidade.",
        "- Custos de literatura convertidos por índices dos EUA (ADR-0023) e, na liquefação, da área do euro (ADR-0038); não são custos brasileiros validados.",
        *(
            [f"- {notice}"]
            if (notice := data["runs"][0]["result"].get("portal_notice"))
            else [
                "- Oferta de CO₂ por unidade é estimativa de cenário (classe C), não medição nem fluxo garantido."
            ]
        ),
        "- Selos de origem: LITERATURA e HIPÓTESE indicam que pelo menos um parâmetro desses tipos entrou no resultado.",
        "",
        VOLATILE_MARK,
        "## Tempo de solução (informativo; varia entre execuções e máquinas)",
        "",
        "| Preset | Alt. | Solução (s) | Folga MIP |",
        "|---|---|---|---|",
    ]
    for r in rows:
        gap = "—" if r["mip_gap"] is None else f"{r['mip_gap']:.1e}".replace(".", ",")
        lines.append(
            f"| {r['preset']} | {r['alternative']} | {br(r['solve_s'], 2)} | {gap} |"
        )
    return "\n".join(lines) + "\n"


def _gap_noise_to_zero(value: str) -> str:
    """A MIP gap below 1e-12 is floating-point noise of the solver build, not a gap."""
    try:
        return "0.00e+00" if abs(float(value.replace(",", "."))) < 1e-12 else value
    except ValueError:
        return value


def stable(text: str, kind: str) -> str:
    """The text without its volatile parts: date, commit, solver wall-clock and gap noise."""
    if kind == "csv":
        reader = list(csv.reader(io.StringIO(text)))
        index = reader[0].index("solve_s")
        gap = reader[0].index("mip_gap")
        return "\n".join(
            ",".join(
                _gap_noise_to_zero(c) if i == gap and n else c
                for i, c in enumerate(row)
                if i != index
            )
            for n, row in enumerate(reader)
        )
    text = text.split(VOLATILE_MARK)[0]
    text = re.sub(r"\b\d,\de-(?:1[2-9]|[2-9]\d)\b", "0,0e+00", text)
    return "\n".join(
        line
        for line in text.splitlines()
        if not line.startswith(("Data de geração:", "Commit do código:"))
    )


# --------------------------------------------------------------------------- private briefing
def trunk_km_in_sp() -> dict[str, float]:
    """Mapped length inside SP of each trunk, from the corridor segments register."""
    totals: dict[str, float] = {}
    with (ROOT / "data/networks/pilot_sp/corridor_segments.csv").open(
        encoding="utf-8"
    ) as f:
        for row in csv.DictReader(f):
            if row["role"] == "trunk":
                totals[row["corridor"]] = totals.get(row["corridor"], 0.0) + float(
                    row["length_in_sp_km"]
                )
    return totals


def private_briefing(sp_rows: Sequence[Mapping[str, Any]], date: str) -> str | None:
    ref_file, screening_file = (
        PRIVATE_SP / "petrobras_reference.json",
        PRIVATE_SP / "screening.json",
    )
    if not (ref_file.exists() and screening_file.exists()):
        return None
    ref = json.loads(ref_file.read_text("utf-8"))
    scr = json.loads(screening_file.read_text("utf-8"))
    value = {v["id"]: v["original_value"] for v in ref["values"]}
    default = [r for r in sp_rows if r["alternative"] == "c" and r["lcot"] is not None]
    c = default[0] if default else None
    in_sp = trunk_km_in_sp()
    total, ferm = scr["co2_total_kt"], scr["co2_fermentation_kt"]
    lines = [
        "# INTERNO — não publicar, não versionar",
        "",
        "Confronto do material Petrobras (slide interno, sem memória de cálculo) com o inventário público e "
        f"com o resultado do motor. Gerado por `scripts/build_results_summary.py` em {date}. Nada aqui foi verificado pela fonte.",
        "",
        "| Item do slide | Slide | GeoINFRA | Leitura |",
        "|---|---|---|---|",
        f"| Tronco OSBRA | ~{br(value['osbra_trunk_length'])} km | duto mapeado em SP: {br(in_sp.get('OSBRA'), 1)} km (IPR, trechos do tronco) | OSBRA segue para MG, não MS: provável troca de rótulo |",
        f"| Tronco GASBOL | ~{br(value['gasbol_trunk_length'])} km | duto mapeado em SP: {br(in_sp.get('GASBOL'), 1)} km (IPR, trechos do tronco) | base do slide desconhecida |",
        f"| Volume GASBOL + OSBRA | {br(value['gasbol_co2'], 1)} + {br(value['osbra_co2'], 1)} Mt/ano | "
        f"total {br(total['by_nearest_corridor']['gasbol']['co2_Mt'], 2)} + {br(total['by_nearest_corridor']['osbra']['co2_Mt'], 2)} Mt; "
        f"fermentação {br(ferm['by_nearest_corridor']['gasbol']['co2_Mt'], 2)} + {br(ferm['by_nearest_corridor']['osbra']['co2_Mt'], 2)} Mt (usinas com mais de 200 kt/ano e menos de 100 km) | grandeza do slide não definida |",
        f"| A menos de 200 km da REPLAN | {br(value['co2_within_200km'], 1)} Mt/ano | todas as usinas: total {br(total['within_200km_replan_all_units_Mt'], 2)} Mt; fermentação {br(ferm['within_200km_replan_all_units_Mt'], 2)} Mt | pode se sobrepor aos troncos |",
        f"| Coleta | ~{br(value['gathering_length'])} km | soma de retas até o duto: {br(ferm['sum_straight_line_to_nearest_km'], 0)} km (fermentação) / {br(total['sum_straight_line_to_nearest_km'], 0)} km (total) | não comparável: soma de ramais sem compartilhamento |",
    ]
    if c:
        lines.append(
            f"| Resultado do motor (config. c, preset {c['preset']}) | — | tronco {br(c['trunk_km'], 1)} km, ramais {br(c['branch_km'], 1)} km, "
            f"LCOT {br(c['lcot'], 2)} {c['currency']}/t, entregue {br(c['delivered_kt_per_year'], 1)} kt/ano | todas as fontes do grafo; sem os critérios do slide |"
        )
    lines += [
        "",
        "## A confirmar com a Petrobras",
        "",
        "1. Grandeza dos volumes (fermentação, total ou capturável) e ano-base.",
        "2. Lista completa das usinas e o critério que as escolheu.",
        '3. Se "MS" no tronco OSBRA é MG.',
        "4. Como foram medidos os 640 km e os 100 km (reta ou rota).",
        "5. Papel do etanolduto e do terminal LOGUM de Ribeirão Preto.",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- main
def generate(out: Path, date: str, commit: str, private: bool = True) -> dict[str, Any]:
    (out / "figures").mkdir(parents=True, exist_ok=True)
    written: dict[str, Any] = {}
    sp_rows: list[dict[str, Any]] = []
    for pilot in pilots_to_run():
        if pilot not in DEFAULT_REQUEST:
            raise SystemExit(f"no default request registered for pilot {pilot!r}")
        data = run_pilot(pilot)
        rows = [
            r
            for run in data["runs"]
            for r in rows_of(run, pilot, data["crf"], data["om"])
        ]
        (out / f"{pilot}.csv").write_text(csv_text(rows), encoding="utf-8", newline="")
        (out / f"{pilot}.md").write_text(
            results_markdown(data, rows, date, commit), encoding="utf-8", newline=""
        )
        (out / "figures" / f"{pilot}-lcot.svg").write_text(
            figure_bars(rows, pilot), encoding="utf-8", newline=""
        )
        first = data["runs"][0]
        (out / "figures" / f"{pilot}-mapa.svg").write_text(
            figure_map(first, pilot), encoding="utf-8", newline=""
        )
        sources = figure_sources(first, pilot)
        if sources:
            (out / "figures" / f"{pilot}-lcot-fontes.svg").write_text(
                sources, encoding="utf-8", newline=""
            )
        written[pilot] = rows
        if pilot == "sp":
            sp_rows = rows
    if private and sp_rows:
        text = private_briefing(sp_rows, date)
        if text:
            PRIVATE_SP.mkdir(parents=True, exist_ok=True)
            (PRIVATE_SP / "briefing-petrobras.md").write_text(
                text, encoding="utf-8", newline=""
            )
    return written


def current_commit() -> str:
    short = git("rev-parse", "--short", "HEAD")
    dirty = git(
        "status",
        "--porcelain",
        "--",
        "src",
        "scripts",
        "data/pilots",
        "data/assumptions",
        "site/static/data/modelar",
    )
    return f"{short}{' (com alterações locais)' if dirty else ''}" or "desconhecido"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT_DEFAULT)
    parser.add_argument("--date", default=dt.date.today().isoformat())
    parser.add_argument(
        "--no-private", action="store_true", help="do not write data/private"
    )
    args = parser.parse_args(argv)
    generate(args.out, args.date, current_commit(), private=not args.no_private)
    print(f"written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
