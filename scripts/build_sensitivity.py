"""M7 outputs: LCOT curves, breakeven distances and tornado tables and figures.

Writes ``docs/results/m7`` and the copy the portal shows (``site/data/m7.json`` and
``site/static/images/m7``). The flows, distances and reference cases below are
illustrative choices of this report, not project data.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geoinfra.sensitivity import Factor, crossings, lcot_curves, tornado  # noqa: E402

OUT = ROOT / "docs" / "results" / "m7"
BALANCE = ROOT / "data" / "supply" / "sp1c" / "sp2_balance.csv"
# t/yr: about the largest single plant, two intermediate sizes, the SP central total
FLOWS = (200_000.0, 1_000_000.0, 3_000_000.0)
KMS = tuple(float(k) for k in range(20, 801, 20))
REFERENCE_KMS = (100.0, 300.0)
NAMES = {"pipeline": "duto", "road": "caminhão", "rail": "ferrovia", "ship": "navio"}
COLOURS = {
    "pipeline": "#0b3d91",
    "road": "#c0392b",
    "rail": "#2e7d32",
    "ship": "#00838f",
}
EXCLUDED = (
    ("taxa de desconto (PIPE-CRF)", "sem faixa com fonte"),
    ("energia e compressão", "não estão no modelo de custo"),
    (
        "câmbio",
        "saída em USD; só a série do navio (EUR) e a harmonização dependem dele",
    ),
    ("uso de faixa existente (ADR-0024)", "sem faixa com fonte"),
    ("tarifas de caminhão, ferrovia e navio", "fonte dá um valor único"),
    ("fator de localização Brasil (PIPE-FL)", "sem faixa com fonte"),
)


def num(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def supply_total() -> dict[str, float]:
    with BALANCE.open(encoding="utf-8", newline="") as stream:
        return {
            r["scenario"]: float(r["state_potential_supply_kt"]) * 1000
            for r in csv.DictReader(stream)
        }


def factors(supply: dict[str, float]) -> list[Factor]:
    return [
        Factor(
            "vazão (cenários de oferta)",
            "SP-1c/SP-2, razão baixo/central e alto/central do total de SP",
            {"annual_t_factor": supply["low"] / supply["central"]},
            {"annual_t_factor": supply["high"] / supply["central"]},
        ),
        Factor(
            "linha de CAPEX do duto",
            "McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos)",
            {"variant": "low"},
            {"variant": "high"},
            modes=("pipeline",),
        ),
        Factor(
            "fator de terreno (PIPE-FT)",
            "HIPÓTESE registrada, 1,0 a 1,3",
            {"cost_overrides": {"PIPE-FT": 1.0}},
            {"cost_overrides": {"PIPE-FT": 1.3}},
            modes=("pipeline",),
        ),
        Factor(
            "liquefação na cadeia",
            "ADR-0038: opção com e sem liquefação",
            {"include_liquefaction": False},
            {"include_liquefaction": True},
            modes=("road", "rail", "ship"),
        ),
    ]


def csv_text(rows: Sequence[dict[str, Any]]) -> str:
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}
        )
    return stream.getvalue()


def svg(width: int, height: int, title: str, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="sans-serif" font-size="12">\n'
        f"<title>{title}</title>\n"
        f'<rect width="{width}" height="{height}" fill="#fff"/>\n'
        f'<text x="12" y="18" font-size="14">{title}</text>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def figure_curves(rows: Sequence[dict[str, Any]], annual_t: float) -> str:
    mine = [r for r in rows if r["annual_t"] == annual_t]
    top = 10 ** math.ceil(math.log10(max(r["lcot"] for r in mine)))
    bottom = 10 ** math.floor(math.log10(min(r["lcot"] for r in mine)))
    left, right, up, down = 60, 560, 40, 330

    def x(km: float) -> float:
        return left + (right - left) * km / KMS[-1]

    def y(value: float) -> float:
        span = math.log10(top) - math.log10(bottom)
        return down - (down - up) * (math.log10(value) - math.log10(bottom)) / span

    body = [
        f'<line x1="{left}" y1="{down}" x2="{right}" y2="{down}" stroke="#333"/>',
        f'<line x1="{left}" y1="{up}" x2="{left}" y2="{down}" stroke="#333"/>',
        f'<text x="{(left + right) // 2}" y="368" text-anchor="middle">km</text>',
        f'<text x="14" y="{up - 6}">USD/t (escala log)</text>',
    ]
    for km in range(0, int(KMS[-1]) + 1, 200):
        body.append(f'<text x="{x(km):.1f}" y="348" text-anchor="middle">{km}</text>')
    for power in range(int(math.log10(bottom)), int(math.log10(top)) + 1):
        for step in (1, 2, 5):
            tick = step * 10**power
            if bottom <= tick <= top:
                body.append(
                    f'<line x1="{left}" y1="{y(tick):.1f}" x2="{right}" '
                    f'y2="{y(tick):.1f}" stroke="#ddd"/>'
                    f'<text x="{left - 6}" y="{y(tick) + 4:.1f}" '
                    f'text-anchor="end">{tick:g}</text>'
                )
    for index, mode in enumerate(NAMES):
        points = [r for r in mine if r["mode"] == mode]
        for a, b in zip(points, points[1:], strict=False):
            dash = ' stroke-dasharray="4 4"' if b["out_of_domain"] else ""
            body.append(
                f'<line x1="{x(a["km"]):.1f}" y1="{y(a["lcot"]):.1f}" '
                f'x2="{x(b["km"]):.1f}" y2="{y(b["lcot"]):.1f}" '
                f'stroke="{COLOURS[mode]}" stroke-width="2"{dash}/>'
            )
        body.append(
            f'<rect x="580" y="{50 + 20 * index}" width="14" height="4" '
            f'fill="{COLOURS[mode]}"/>'
            f'<text x="600" y="{56 + 20 * index}">{NAMES[mode]}</text>'
        )
    body.append('<text x="580" y="150">tracejado: fora</text>')
    body.append('<text x="580" y="166">do domínio da fonte</text>')
    title = f"LCOT por distância, {num(annual_t / 1e6, 1)} Mt/ano"
    return svg(720, 380, title, body)


def figure_tornado(result: dict[str, Any]) -> str:
    bars = result["bars"]
    values = [result["lcot"]]
    for bar in bars:
        values += [bar["lcot_low"], bar["lcot_high"]]
    low, high = min(values) * 0.95, max(values) * 1.05
    left, right = 220, 640

    def x(value: float) -> float:
        return left + (right - left) * (value - low) / (high - low)

    base = result["lcot"]
    body = []
    for i, bar in enumerate(bars):
        top = 40 + 34 * i
        for value, colour in (
            (bar["lcot_low"], "#5b8def"),
            (bar["lcot_high"], "#e07b39"),
        ):
            start, end = sorted((x(base), x(value)))
            body.append(
                f'<rect x="{start:.1f}" y="{top}" width="{end - start:.1f}" '
                f'height="20" fill="{colour}"/>'
            )
        body.append(
            f'<text x="{left - 10}" y="{top + 14}" text-anchor="end">'
            f"{bar['factor']}</text>"
            f'<text x="{right + 8}" y="{top + 14}">'
            f"{num(bar['lcot_low'], 1)} a {num(bar['lcot_high'], 1)}</text>"
        )
    bottom = 40 + 34 * len(bars)
    body.append(
        f'<line x1="{x(base):.1f}" y1="34" x2="{x(base):.1f}" y2="{bottom}" '
        'stroke="#333"/>'
        f'<text x="{x(base):.1f}" y="{bottom + 16}" text-anchor="middle">'
        f"base {num(base, 1)} USD/t</text>"
        f'<text x="12" y="{bottom + 34}">azul: extremo baixo do fator; '
        "laranja: extremo alto</text>"
    )
    title = (
        f"Sensibilidade, {NAMES[result['mode']]}, "
        f"{num(result['annual_t'] / 1e6, 1)} Mt/ano, {result['km']:.0f} km"
    )
    return svg(760, bottom + 48, title, body)


def report(
    rows: Sequence[dict[str, Any]],
    found: Sequence[dict[str, Any]],
    results: Sequence[dict[str, Any]],
) -> str:
    year, currency = rows[0]["year"], rows[0]["currency"]
    lines = [
        "# M7: curvas de custo e sensibilidade",
        "",
        "> Gerado por `scripts/build_sensitivity.py`. Não editar à mão: "
        "rode o script de novo.",
        "> Custos de literatura estrangeira, parciais. "
        "Não são custos brasileiros validados.",
        "",
        f"Valores em {currency} de {year} por tonelada de CO₂. Vazões, distâncias e "
        "casos de referência são escolhas ilustrativas deste relatório.",
        "",
        "**Os modais não têm o mesmo escopo.** O duto não inclui compressão nem "
        "condicionamento. Caminhão, ferrovia e navio incluem liquefação, mas não "
        "terminais, e nenhum inclui condicionamento. A comparação entre modais é "
        "indicativa.",
        "",
        "## Curvas",
        "",
    ]
    for annual_t in FLOWS:
        lines += [
            f"![LCOT por distância, {num(annual_t / 1e6, 1)} Mt/ano]"
            f"(curvas-{int(annual_t / 1000)}kt.svg)",
            "",
        ]
    lines += [
        "## Distâncias de equilíbrio",
        "",
        "Interpoladas numa grade de 20 km. "
        "Um par que não aparece não se cruza entre 20 e 800 km.",
        "",
        "| Vazão (Mt/ano) | Mais barato abaixo | Mais barato acima | km "
        "| Fora do domínio |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {num(f['annual_t'] / 1e6, 1)} | {NAMES[f['cheaper_below']]} | "
        f"{NAMES[f['cheaper_above']]} | {num(f['km'], 0)} | "
        f"{'sim' if f['out_of_domain'] else 'não'} |"
        for f in found
    ]
    lines += ["", "## Sensibilidade (um fator por vez)", ""]
    for r in results:
        stem = f"tornado-{r['mode']}-{int(r['annual_t'] / 1000)}kt-{int(r['km'])}km"
        lines += [
            f"### {NAMES[r['mode']].capitalize()}, "
            f"{num(r['annual_t'] / 1e6, 1)} Mt/ano, "
            f"{r['km']:.0f} km: base {num(r['lcot'])}"
            + (" (fora do domínio da fonte)" if r["out_of_domain"] else ""),
            "",
            "| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |",
            "|---|---|---|---|---|",
        ]
        lines += [
            f"| {b['factor']} | {num(b['lcot_low'])} | {num(b['lcot_high'])} | "
            f"{num(b['swing'])} | {b['source']} |"
            for b in r["bars"]
        ]
        lines += ["", f"![tornado]({stem}.svg)", ""]
    lines += ["## Fora da sensibilidade", "", "| Fator | Motivo |", "|---|---|"]
    lines += [f"| {name} | {why} |" for name, why in EXCLUDED]
    return "\n".join(lines) + "\n"


def portal_data(
    found: Sequence[dict[str, Any]], results: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    """What the "Como calculamos" page shows: the 1 Mt/yr case and all crossings."""
    case = [r for r in results if r["annual_t"] == 1_000_000.0]
    return {
        "curves": [
            {
                "file": f"curvas-{int(t / 1000)}kt.svg",
                "label": f"LCOT por distância, {num(t / 1e6, 1)} Mt/ano",
            }
            for t in FLOWS
        ],
        "crossings": [
            {
                "flow": num(f["annual_t"] / 1e6, 1),
                "below": NAMES[f["cheaper_below"]],
                "above": NAMES[f["cheaper_above"]],
                "km": num(f["km"], 0),
                "out_of_domain": f["out_of_domain"],
            }
            for f in found
        ],
        "tornados": [
            {
                "file": f"tornado-pipeline-1000kt-{int(r['km'])}km.svg",
                "label": f"Sensibilidade do duto, 1,0 Mt/ano, {r['km']:.0f} km",
            }
            for r in case
            if r["mode"] == "pipeline"
        ],
        "other_modes": [
            {
                "mode": NAMES[r["mode"]],
                "km": f"{r['km']:.0f}",
                "base": num(r["lcot"]),
                "liquefaction": num(b["swing"]),
            }
            for r in case
            for b in r["bars"]
            if r["mode"] != "pipeline" and b["factor"] == "liquefação na cadeia"
        ],
        "excluded": [{"factor": name, "reason": why} for name, why in EXCLUDED],
    }


def generate(out: Path, site: Path | None = None) -> dict[str, int]:
    out.mkdir(parents=True, exist_ok=True)
    supply = supply_total()
    rows = lcot_curves(FLOWS, KMS)
    found = crossings(rows)
    results = [
        tornado(mode, flow, km, factors(supply))
        for flow in FLOWS[1:]
        for km in REFERENCE_KMS
        for mode in ("pipeline", "road", "rail")
    ]
    files = {
        "curvas.csv": csv_text(rows),
        "sensibilidade.csv": csv_text(
            [
                {"mode": r["mode"], "annual_t": r["annual_t"], "km": r["km"], **b}
                for r in results
                for b in r["bars"]
            ]
        ),
        "README.md": report(rows, found, results),
    }
    for annual_t in FLOWS:
        files[f"curvas-{int(annual_t / 1000)}kt.svg"] = figure_curves(rows, annual_t)
    for r in results:
        name = f"tornado-{r['mode']}-{int(r['annual_t'] / 1000)}kt-{int(r['km'])}km.svg"
        files[name] = figure_tornado(r)
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    if site is not None:
        data = portal_data(found, results)
        images = site / "static" / "images" / "m7"
        images.mkdir(parents=True, exist_ok=True)
        for figure in data["curves"] + data["tornados"]:
            (images / figure["file"]).write_text(
                files[figure["file"]], encoding="utf-8", newline="\n"
            )
        (site / "data").mkdir(parents=True, exist_ok=True)
        (site / "data" / "m7.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return {"rows": len(rows), "crossings": len(found), "files": len(files)}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--site", type=Path, default=ROOT / "site")
    args = parser.parse_args(argv)
    print(generate(args.out, args.site))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
