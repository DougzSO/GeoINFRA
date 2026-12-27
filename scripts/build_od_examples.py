"""Results of the free origin-destination view for three example pairs (ADR-0040).

Drives the real page (Playwright + Chromium) so that the numbers are the ones the
portal produces: route search in JavaScript, costs by ``geoinfra.costs`` in Pyodide.
For each pair it clicks origin and destination, types the flow and clicks
Calcular, then reads the JSON export of the page. It writes

* ``docs/results/od.csv`` and ``docs/results/od.md`` (the only source of numbers
  for the prose, like ``sp`` and ``es``);
* ``site/static/data/derived/od-examples.geojson`` (legs with a drawing, for the
  derived-results layer of the Explorar page).

Needs the site built for the local address and network access to the Pyodide CDN
(the same switches as ``tests/smoke/test_od_smoke.py``)::

    hugo --gc --minify --baseURL http://localhost:8766/     (in site/)
    python scripts/build_od_examples.py

Run it with an interpreter that has Playwright (``pip install playwright``). The
flow is an illustrative input of this document, not a project datum.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import functools
import http.server
import io
import json
import subprocess
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "site" / "public"
OUT_DOCS = ROOT / "docs" / "results"
OUT_GEOJSON = ROOT / "site" / "static" / "data" / "derived" / "od-examples.geojson"
BASE = "http://localhost:8766/"
ENGINE_WAIT_MS = 240_000
FLOW_KT = 1000  # kt/a, illustrative; the page has no default for it
VOLATILE_MARK = "<!-- volatile -->"
SCHEMA = "geoinfra.derived-od-examples/1"
STATUS = (
    "Resultado derivado de triagem: superfície W1 (HIPÓTESE), grafos IBGE e ANTAQ "
    "e terminais em linha reta; sem rota validada, sem prova de ligação ou de "
    "manuseio de CO₂; vazão ilustrativa"
)

# key, name, origin (lon, lat), destination (lon, lat): the pairs of the smoke test
PAIRS = [
    ("par-1", "dentro de SP", (-47.15, -22.76), (-49.38, -20.82)),
    ("par-2", "SP-ES", (-47.15, -22.76), (-40.34, -20.32)),
    ("par-3", "litoral-interior", (-46.30, -23.96), (-47.93, -15.78)),
]
COMBO_NAME = {
    "ship": "Caminhão + navio + caminhão",
    "pipeline_ship": "Duto + navio + caminhão",
}
CSV_COLUMNS = [
    "pair",
    "alternative",
    "combination",
    "transfers",
    "km_total",
    "km_pipeline",
    "km_road",
    "km_rail",
    "km_ship",
    "capex_annualized",
    "opex",
    "annual_total",
    "lcot",
    "currency",
    "base_year",
    "flow_kt_per_year",
    "seals",
    "out_of_domain",
    "straight_km",
    "origin_lon",
    "origin_lat",
    "dest_lon",
    "dest_lat",
]
# Leaflet keeps no registry of its maps: wrap L.map to keep them (as in the smoke test)
INIT_SCRIPT = """
(() => {
  let current;
  Object.defineProperty(window, 'L', {
    configurable: true,
    get() { return current; },
    set(value) {
      current = value;
      if (value && value.map && !value.__wrapped) {
        const original = value.map;
        value.map = function (...args) {
          const map = original.apply(this, args);
          (window.__maps = window.__maps || []).push(map);
          return map;
        };
        value.__wrapped = true;
      }
    },
  });
})();
"""


def br(value: float | None, digits: int = 0) -> str:
    """pt-BR number: thousands with a dot, decimals with a comma."""
    if value is None:
        return "—"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".")


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args: object) -> None:
        pass


@contextmanager
def serve() -> Iterator[None]:
    if not (PUBLIC / "modelar" / "index.html").is_file():
        raise SystemExit("site/public is not built: hugo --baseURL " + BASE)
    html = (PUBLIC / "modelar" / "index.html").read_text(encoding="utf-8")
    if "/js/modelar-od.js?v=" not in html or "/GeoINFRA/js/" in html:
        raise SystemExit("site/public was not built with --baseURL " + BASE)
    parsed = urlparse(BASE)
    handler = functools.partial(_Quiet, directory=str(PUBLIC))
    server = http.server.ThreadingHTTPServer((parsed.hostname, parsed.port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield
    finally:
        server.shutdown()


def _click_point(page: Any, lon: float, lat: float) -> None:
    """Centres the OD map on the point and clicks its centre: that coordinate."""
    page.evaluate(
        "([lon, lat]) => window.__maps[window.__maps.length - 1]"
        ".setView([lat, lon], 9, {animate: false})",
        [lon, lat],
    )
    page.locator("[data-od=map]").scroll_into_view_if_needed()
    box = page.locator("[data-od=map]").bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


def collect() -> list[dict[str, Any]]:
    """The JSON export of the page, one per pair."""
    from playwright.sync_api import sync_playwright

    exports = []
    with serve(), sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1300, "height": 900})
        page.add_init_script(INIT_SCRIPT)
        page.goto(BASE + "modelar/?pilot=sp")
        page.click("button[data-view=od]")
        page.wait_for_selector("[data-od=map]")
        for key, _name, (olon, olat), (dlon, dlat) in PAIRS:
            page.click("[data-od=clear]")
            page.fill("[data-od-input=annual_kt]", "")
            _click_point(page, olon, olat)
            _click_point(page, dlon, dlat)
            page.fill("[data-od-input=annual_kt]", str(FLOW_KT))
            page.wait_for_function(
                "() => !document.querySelector('[data-od=calc]').disabled",
                timeout=ENGINE_WAIT_MS,
            )
            page.click("[data-od=calc]")
            page.wait_for_function(
                """() => {
                    const s = document.querySelector('[data-od=state]').textContent;
                    return !s.startsWith('Calculando') && !s.startsWith('Rotas em')
                        && document.querySelector('[data-od=timing]');
                }""",
                timeout=ENGINE_WAIT_MS,
            )
            with page.expect_download() as download:
                page.click("[data-od=json]")
            data = json.loads(Path(download.value.path()).read_text("utf-8"))
            data["_pair"] = key
            exports.append(data)
        browser.close()
    return exports


def rows_of(exports: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for data in exports:
        request = data["request"]
        straight = data["timings"]["straight_km"]
        for alt in data["alternatives"]:
            price = alt["price"]
            km = price["km_by_mode"]
            rows.append(
                {
                    "pair": data["_pair"],
                    "alternative": alt["id"],
                    "combination": alt["name"],
                    "transfers": alt["transfers"],
                    "km_total": round(price["km_total"], 1),
                    "km_pipeline": round(km.get("pipeline", 0), 1),
                    "km_road": round(km.get("road", 0), 1),
                    "km_rail": round(km.get("rail", 0), 1),
                    "km_ship": round(km.get("ship", 0), 1),
                    "capex_annualized": round(price["capex_annualized"]),
                    "opex": round(price["opex"]),
                    "annual_total": round(price["annual_total"]),
                    "lcot": round(price["lcot"], 2),
                    "currency": price["currency"],
                    "base_year": price["year"],
                    "flow_kt_per_year": request["annual_kt"],
                    "seals": "+".join(price["seal"]),
                    "out_of_domain": bool(price["out_of_domain"]),
                    "straight_km": round(straight, 1),
                    "origin_lon": request["origin"][0],
                    "origin_lat": request["origin"][1],
                    "dest_lon": request["dest"][0],
                    "dest_lat": request["dest"][1],
                }
            )
    return rows


def csv_text(rows: Sequence[dict[str, Any]]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def markdown(
    exports: Sequence[dict[str, Any]],
    rows: Sequence[dict[str, Any]],
    date: str,
    commit: str,
) -> str:
    names = {key: name for key, name, _o, _d in PAIRS}
    first = exports[0]
    basis = first["basis"]
    lines = [
        "# Resultados da origem-destino livre: três pares de exemplo",
        "",
        "> Gerado por `scripts/build_od_examples.py`. Não editar à mão: rode o script de novo.",
        "> Triagem exploratória; não são rotas aprovadas, viabilidade nem engenharia.",
        "",
        f"Data de geração: {date}",
        f"Commit do código: {commit}",
        "",
        "## Entradas comuns",
        "",
        f"- Vazão: {br(FLOW_KT)} kt/ano, **valor ilustrativo deste documento**; a página não tem vazão padrão.",
        f"- Moeda e ano-base: {basis['currency']} de {basis['year']}; variante de oferta: {basis['variant']}.",
        f"- Liquefação do caminhão e do trecho não-duto: {'incluída' if basis['include_liquefaction'] else 'não incluída'} (ADR-0038).",
        "- Superfície de custo nacional de 1 km, preset W1 (HIPÓTESE); sem cobrança por travessia; o duto desvia de áreas restritas (ADR-0042).",
        "- Caminhão: grafo rodoviário IBGE BC250. Ferrovia: malha IBGE BC250 (a malha ANTT não é roteável). "
        "Navio: distância na rede marítima de 5 km, sem calado nem rota real.",
        '- Terminal ou porto "próximo" é filtro em linha reta, não prova de conexão nem de manuseio de CO₂.',
        "- Parâmetros HIPÓTESE editáveis na página: margem da janela, distância máxima a terminal ou porto e acesso máximo (valores abaixo, por par).",
        "",
        "Coordenadas em EPSG:4674 (lon, lat), as que a página registrou ao clicar no mapa.",
        "",
    ]
    for data in exports:
        key = data["_pair"]
        req = data["request"]
        pair_rows = [r for r in rows if r["pair"] == key]
        lines += [
            f"## {key}: {names[key]}",
            "",
            f"Origem {br(req['origin'][0], 5)}; {br(req['origin'][1], 5)} "
            f"· destino {br(req['dest'][0], 5)}; {br(req['dest'][1], 5)}"
            f" · distância em linha reta {br(data['timings']['straight_km'], 1)} km"
            f" · margem {br(req['marginKm'])} km · terminal ou porto a até {br(req['maxTerminalKm'])} km"
            f" · acesso até {br(req['maxAccessKm'])} km.",
            "",
            "| Alt. | Combinação | Total (km) | Duto | Caminhão | Ferrovia | Navio | CAPEX anualizado | OPEX | Custo anual | LCOT | Selos | Fora do domínio |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in pair_rows:
            lines.append(
                f"| {r['alternative']} | {r['combination']} | {br(r['km_total'], 1)} | {br(r['km_pipeline'], 1)} "
                f"| {br(r['km_road'], 1)} | {br(r['km_rail'], 1)} | {br(r['km_ship'], 1)} "
                f"| {br(r['capex_annualized'])} | {br(r['opex'])} | {br(r['annual_total'])} "
                f"| {br(r['lcot'], 2)} | {r['seals']} | {'sim' if r['out_of_domain'] else 'não'} |"
            )
        lines += [
            "",
            f"Valores anuais em {basis['currency']} de {basis['year']}; LCOT em {basis['currency']}/t. "
            "Custo parcial: no caminhão e na ferrovia faltam condicionamento, carga e descarga em hub "
            "e terminais; no duto faltam compressão e condicionamento; o LCOT não inclui captura.",
            "",
        ]
        if data["reasons"]:
            lines += ["Combinações que não existem neste par:", ""]
            lines += [
                f"- {COMBO_NAME.get(r['combo'], r['combo'])}: {r['reason']}"
                for r in data["reasons"]
            ]
            lines.append("")
        notes = sorted({n for a in data["alternatives"] for n in a.get("notes", [])})
        if notes:
            lines += ["Notas das alternativas:", ""] + [f"- {n}" for n in notes] + [""]
    lines += [
        "## Como ler",
        "",
        "- Cada linha é a alternativa de menor LCOT da sua combinação; o motor de custos é o mesmo do Python.",
        "- Comparar LCOT entre combinações só vale dentro de um mesmo par e com o mesmo escopo de custo; "
        "o escopo difere entre os modais.",
        "- O custo do navio vem de uma tabela europeia (ZEP, 2011), sem calibração para o Brasil.",
        "- Os tempos de cálculo no navegador variam por máquina e não entram neste documento.",
        "",
        VOLATILE_MARK,
        "",
    ]
    return "\n".join(lines)


def geojson_payload(
    exports: Sequence[dict[str, Any]], rows: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    names = {key: name for key, name, _o, _d in PAIRS}
    by_alt = {(r["pair"], r["alternative"]): r for r in rows}
    features: list[dict[str, Any]] = []
    groups = []
    for data in exports:
        key = data["_pair"]
        req = data["request"]
        for role, point in (("origem", req["origin"]), ("destino", req["dest"])):
            features.append(
                {
                    "type": "Feature",
                    "properties": {"pair": key, "kind": "point", "role": role},
                    "geometry": {"type": "Point", "coordinates": point},
                }
            )
        alternatives = []
        for alt in data["alternatives"]:
            row = by_alt[(key, alt["id"])]
            alternatives.append(
                {
                    "id": alt["id"],
                    "name": alt["name"],
                    "combo": alt["combo"],
                    "km_total": row["km_total"],
                    "lcot": row["lcot"],
                    "annual_total": row["annual_total"],
                }
            )
            for leg in alt["legs"]:
                if not leg.get("coords"):
                    continue  # straight access segments are not drawn
                features.append(
                    {
                        "type": "Feature",
                        "properties": {
                            "pair": key,
                            "kind": "leg",
                            "alternative": alt["id"],
                            "combo": alt["combo"],
                            "mode": leg["mode"],
                            "km": round(leg["km"], 1),
                            "role": leg["role"],
                        },
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [
                                [round(c[1], 4), round(c[0], 4)] for c in leg["coords"]
                            ],
                        },
                    }
                )
        groups.append(
            {
                "pair": key,
                "name": names[key],
                "origin": req["origin"],
                "dest": req["dest"],
                "flow_kt_per_year": req["annual_kt"],
                "currency": data["basis"]["currency"],
                "base_year": data["basis"]["year"],
                "alternatives": alternatives,
                "reasons": [r["reason"] for r in data["reasons"]],
            }
        )
    return {
        "type": "FeatureCollection",
        "schema": SCHEMA,
        "crs_note": "lon/lat, EPSG:4674; legs without drawing (straight access) are omitted",
        "status": STATUS,
        "generated_by": "scripts/build_od_examples.py",
        "groups": groups,
        "features": features,
    }


def stable(text: str, kind: str) -> str:
    """The text without its volatile parts (date and commit)."""
    if kind == "csv":
        return text
    text = text.split(VOLATILE_MARK)[0]
    return "\n".join(
        line
        for line in text.splitlines()
        if not line.startswith(("Data de geração:", "Commit do código:"))
    )


def generate(
    out: Path, geojson: Path | None, date: str, commit: str
) -> list[dict[str, Any]]:
    exports = collect()
    rows = rows_of(exports)
    out.mkdir(parents=True, exist_ok=True)
    (out / "od.csv").write_text(csv_text(rows), encoding="utf-8", newline="")
    (out / "od.md").write_text(
        markdown(exports, rows, date, commit), encoding="utf-8", newline=""
    )
    if geojson is not None:
        geojson.parent.mkdir(parents=True, exist_ok=True)
        geojson.write_text(
            json.dumps(
                geojson_payload(exports, rows),
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
            newline="",
        )
    return rows


def current_commit() -> str:
    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
        )
        return done.stdout.strip()

    dirty = git(
        "status", "--porcelain", "--", "src", "site/static/js", "site/static/data/od"
    )
    short = git("rev-parse", "--short", "HEAD")
    return f"{short}{' (com alterações locais)' if dirty else ''}" or "desconhecido"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT_DOCS)
    parser.add_argument("--geojson", type=Path, default=OUT_GEOJSON)
    parser.add_argument("--date", default=dt.date.today().isoformat())
    args = parser.parse_args(argv)
    rows = generate(args.out, args.geojson, args.date, current_commit())
    print(f"{len(rows)} alternatives written to {args.out} and {args.geojson}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
