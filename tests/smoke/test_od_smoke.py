"""Browser smoke test of the free origin-destination view (Playwright + Chromium, ADR-0040).

Opens the Modelar page, goes to the "Origem e destino livres" tab, and for three pairs of points
(inside SP, SP to ES, coast to interior) makes the two map clicks, types the flow and clicks
Calcular. Each pair must end with at least two alternatives or a readable reason, with no page
error and no "undefined"/"NaN" text. The route-calculation time shown by the page is printed
(``pytest -s``) and checked to be a number.

Same build and switches as ``test_portal_smoke.py``:

    hugo --gc --minify --baseURL http://localhost:8766/     (in site/)
    GEOINFRA_REQUIRE_SMOKE=1 python -m pytest tests/smoke/test_od_smoke.py -v -s
"""

from __future__ import annotations

import functools
import http.server
import os
import re
import threading
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "site" / "public"
BASE = os.environ.get("GEOINFRA_SMOKE_URL", "http://localhost:8766/").rstrip("/") + "/"
REQUIRED = os.environ.get("GEOINFRA_REQUIRE_SMOKE") == "1"
ENGINE_WAIT_MS = 240_000  # Pyodide + numpy + scipy from the CDN, then the pricing
BAD_TEXT = ("undefined", "NaN", "null", "[object")
FLOW_KT = 1000

# name, origin (lon, lat), destination (lon, lat)
PAIRS = [
    ("dentro de SP", (-47.15, -22.76), (-49.38, -20.82)),
    ("SP-ES", (-47.15, -22.76), (-40.34, -20.32)),
    ("litoral-interior", (-46.30, -23.96), (-47.93, -15.78)),
]

# Leaflet keeps no registry of its maps: the script wraps L.map to keep them, only in the test.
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


def _unavailable(reason: str) -> None:
    if REQUIRED:
        pytest.fail(reason)
    pytest.skip(reason)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture(scope="module")
def site() -> Iterator[str]:
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        _unavailable("playwright is not installed")
    if not (PUBLIC / "modelar" / "index.html").is_file():
        _unavailable("site/public is not built (hugo --baseURL " + BASE + ")")
    parsed = urlparse(BASE)
    if parsed.hostname not in ("localhost", "127.0.0.1"):
        yield BASE
        return
    handler = functools.partial(_Quiet, directory=str(PUBLIC))
    server = http.server.ThreadingHTTPServer(
        (parsed.hostname, parsed.port or 80), handler
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        html = (PUBLIC / "modelar" / "index.html").read_text(encoding="utf-8")
        if "/js/modelar-od.js?v=" not in html or "/GeoINFRA/js/" in html:
            _unavailable(f"site/public was not built with --baseURL {BASE}")
        yield BASE
    finally:
        server.shutdown()


def _click_point(page, lon: float, lat: float) -> None:
    """Centres the OD map on the point and clicks its centre: exactly that coordinate."""
    page.evaluate(
        "([lon, lat]) => window.__maps[window.__maps.length - 1].setView([lat, lon], 9, {animate: false})",
        [lon, lat],
    )
    page.locator("[data-od=map]").scroll_into_view_if_needed()
    box = page.locator("[data-od=map]").bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


def test_od_view_three_pairs(site: str) -> None:
    from playwright.sync_api import sync_playwright

    errors: list[str] = []
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as error:  # noqa: BLE001 - a missing browser binary
            _unavailable(f"chromium is not installed ({error})")
        page = browser.new_page(viewport={"width": 1300, "height": 900})
        page.add_init_script(INIT_SCRIPT)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on(
            "console",
            lambda m: (
                errors.append(f"console.error: {m.text}")
                if m.type == "error"
                and "tile" not in m.text.lower()
                and "favicon" not in m.text
                else None
            ),
        )
        page.goto(site + "modelar/?pilot=sp")
        page.click("button[data-view=od]")
        page.wait_for_selector("[data-od=map]")
        # nothing is calculated on load, and Calcular waits for points and flow
        assert page.is_disabled("[data-od=calc]")
        assert page.locator("[data-od=results] table").count() == 0

        report = []
        for name, (olon, olat), (dlon, dlat) in PAIRS:
            page.click("[data-od=clear]")
            page.fill(
                "[data-od-input=annual_kt]", ""
            )  # the flow is not remembered between pairs
            assert page.input_value("[data-od-input=origin-lon]") == ""
            _click_point(page, olon, olat)  # first click: origin
            assert (
                abs(float(page.input_value("[data-od-input=origin-lon]")) - olon) < 0.01
            )
            _click_point(page, dlon, dlat)  # second click: destination
            assert (
                abs(float(page.input_value("[data-od-input=dest-lat]")) - dlat) < 0.01
            )
            assert page.is_disabled("[data-od=calc]"), "no flow yet: Calcular stays off"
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
            state = page.inner_text("[data-od=state]")
            rows = page.locator("[data-od=table] tbody tr").count()
            reasons = page.locator("[data-od=reasons] li").all_inner_texts()
            timing = page.inner_text("[data-od=timing]")
            text = page.inner_text("[data-od=results]")
            assert not any(bad in text for bad in BAD_TEXT), f"{name}: {text[:400]}"
            assert rows >= 2 or (reasons and all(len(r) > 20 for r in reasons)), (
                f"{name}: {rows} rows, reasons {reasons}, state {state}"
            )
            match = re.search(r"cálculo de rota: ([\d.]+) ms", timing)
            assert match, timing
            # every row has its km per modal, CAPEX/OPEX cell, LCOT and seal
            for r in page.locator("[data-od=table] tbody tr").all():
                cells = r.locator("td").all_inner_texts()
                assert len(cells) == 14 and all(c.strip() for c in cells[2:]), cells
                assert float(r.locator("td.dyn-main-col").get_attribute("data-raw")) > 0
            assert (
                page.locator("[data-od=chart-distance] circle.dyn-point").count()
                == rows
            )
            # real points near the ends and the route (ADR-0044): box, notes, switches
            if rows:
                box = page.locator("[data-od=context]")
                assert box.is_visible(), f"{name}: no context box after Calcular"
                box_text = box.inner_text()
                assert "não significa estar conectado" in box_text, box_text
                assert "não é oferta capturável" in box_text, box_text
                assert page.locator("[data-ctx-group]").count() == 5
                assert page.input_value("[data-od-ctx=near]") == "10"
                assert page.input_value("[data-od-ctx=corridor]") == "2"
                assert not any(bad in box_text for bad in BAD_TEXT), box_text[:300]
                if name == "litoral-interior":  # Santos: ports near the origin
                    # the map is drawn on a canvas, so the count comes from the summary line
                    def points() -> int:
                        text = page.locator("[data-od=context] p").first.inner_text()
                        found = re.match(r"(\d+) ponto", text)
                        assert found, text
                        return int(found.group(1))

                    shown_points = points()
                    assert shown_points > 0, "Santos has ports within 10 km"
                    page.locator("[data-ctx-group=port]").uncheck()
                    assert points() < shown_points
                    page.locator("[data-ctx-group=port]").check()
                    assert points() == shown_points
                # moving an end hides the points of the previous calculation
                page.click("[data-od=clear]")
                assert page.locator("[data-od=context]").is_hidden()
            report.append((name, rows, len(reasons), match.group(1), state))
        browser.close()
    print("\n--- OD smoke: par | alternativas | motivos | rota (ms) | estado ---")
    for line in report:
        print(" | ".join(str(x) for x in line))
    assert not errors, errors
