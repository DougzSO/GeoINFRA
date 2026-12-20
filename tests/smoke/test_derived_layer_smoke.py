"""Browser smoke test of the "Resultados derivados" layer of the Explorar page.

Opens /explorar/, opens the section, ticks one pilot alternative and one OD example and
checks: the layer draws dashed lines (not the observed-data style), the popup says it is a
derived screening result, the legend appears, and the links to the Modelar answer 200 and
open the Modelar page. Same build and switches as ``test_od_smoke.py``:

    hugo --gc --minify --baseURL http://localhost:8766/     (in site/)
    GEOINFRA_REQUIRE_SMOKE=1 python -m pytest tests/smoke/test_derived_layer_smoke.py -v
"""

from __future__ import annotations

import functools
import http.server
import os
import threading
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "site" / "public"
BASE = os.environ.get("GEOINFRA_SMOKE_URL", "http://localhost:8766/").rstrip("/") + "/"
REQUIRED = os.environ.get("GEOINFRA_REQUIRE_SMOKE") == "1"
BAD_TEXT = ("undefined", "NaN", "null", "[object")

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
    if not (PUBLIC / "explorar" / "index.html").is_file():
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
        html = (PUBLIC / "explorar" / "index.html").read_text(encoding="utf-8")
        if "/js/derived-layer.js?v=" not in html or "/GeoINFRA/js/" in html:
            _unavailable(f"site/public was not built with --baseURL {BASE}")
        yield BASE
    finally:
        server.shutdown()


def test_derived_layer_in_explorar(site: str) -> None:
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
        page.goto(site + "explorar/")
        section = page.locator("#derived-section")
        section.locator("summary").click()
        page.wait_for_selector("#derived-layer-list input[type=checkbox]")
        toggles = page.locator("#derived-layer-list input[type=checkbox]")
        # SP b, c, d and e share drawings by pairs: b, c, e (d = e) + ES a + 3 examples
        assert toggles.count() == 7, toggles.count()
        assert page.inner_text("[data-count-for=derivados]").startswith("0 ")
        assert page.locator("[data-legend-id=derived]").is_hidden()

        page.check("#layer-derived-sp-c")
        page.check("#layer-derived-par-2")
        assert page.inner_text("[data-count-for=derivados]").startswith("2 ")
        assert page.locator("[data-legend-id=derived]").is_visible()
        # the Explorar map draws on canvas: read the Leaflet layers, not SVG paths
        info = page.evaluate(
            """() => {
                const map = window.__maps[0];
                const lines = Object.values(map._layers).filter(
                    (l) => l instanceof L.Polyline && !(l instanceof L.Polygon));
                return {
                    lines: lines.length,
                    dashed: lines.filter((l) => l.options.dashArray).length,
                    colors: [...new Set(lines.map((l) => l.options.color))],
                };
            }"""
        )
        assert info["lines"] >= 10, info
        assert info["dashed"] == info["lines"], f"every derived line is dashed: {info}"
        assert set(info["colors"]) <= {"#b5179e", "#7b3fbf", "#3a0ca3", "#5e60ce"}, info

        popup = page.evaluate(
            """() => {
                const map = window.__maps[0];
                const layer = Object.values(map._layers).find(
                    (l) => l instanceof L.Polyline && l.options.color === '#3a0ca3' && l.getPopup());
                const node = layer.getPopup().getContent();
                return node.textContent;
            }"""
        )
        assert "RESULTADO DERIVADO" in popup and "não é infraestrutura" in popup.lower()
        assert not any(bad in popup for bad in BAD_TEXT), popup

        for name in ("sp", "es", "od"):
            href = page.get_attribute(f"#derived-link-{name}", "href")
            assert "modelar/" in href, href
            response = page.request.get(site.rstrip("/") + href)
            assert response.status == 200, (href, response.status)

        page.uncheck("#layer-derived-sp-c")
        page.uncheck("#layer-derived-par-2")
        assert page.inner_text("[data-count-for=derivados]").startswith("0 ")
        assert page.locator("[data-legend-id=derived]").is_hidden()
        page.click("#derived-link-od")
        page.wait_for_selector("button[data-view=od]", timeout=60_000)
        browser.close()
    assert not errors, errors
