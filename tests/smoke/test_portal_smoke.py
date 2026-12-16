"""Browser smoke test of the Modelar page (Playwright + Chromium).

Loads the built portal, waits for the Pyodide engine and checks that every SP spatial preset and
the ES pilot end with a result row or a readable status, and with no page error. It exists
because the page once stayed on "Calculando" forever (the first worker message was dropped) and
nothing in the unit tests could see it.

Needs a Hugo build made for ``GEOINFRA_SMOKE_URL`` (default http://localhost:8766/):

    hugo --gc --minify --baseURL http://localhost:8766/     (in site/)
    GEOINFRA_REQUIRE_SMOKE=1 python -m pytest tests/smoke -v

Without GEOINFRA_REQUIRE_SMOKE the test is skipped when Playwright or the build is missing; CI
sets it, so there a missing piece fails instead of passing silently.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "site" / "public"
BASE = os.environ.get("GEOINFRA_SMOKE_URL", "http://localhost:8766/").rstrip("/") + "/"
REQUIRED = os.environ.get("GEOINFRA_REQUIRE_SMOKE") == "1"
ENGINE_WAIT_MS = 240_000  # Pyodide + numpy + scipy from the CDN, then the solve
BAD_TEXT = ("undefined", "NaN", "null", "[object")


def _unavailable(reason: str) -> None:
    if REQUIRED:
        pytest.fail(reason)
    pytest.skip(reason)


def _sp_presets() -> list[str]:
    contract = json.loads(
        (ROOT / "site/static/modelar/engine/pilots/sp.json").read_text(encoding="utf-8")
    )
    return [
        p["name"]
        for p in contract["spatial_presets"]
        if p.get("portal_graph") is not False
    ]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args: object) -> None:  # keep the test output readable
        pass


@pytest.fixture(scope="module")
def site() -> Iterator[str]:
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        _unavailable(
            "playwright is not installed (pip install playwright; playwright install chromium)"
        )
    if not (PUBLIC / "modelar" / "index.html").is_file():
        _unavailable("site/public is not built (hugo --baseURL " + BASE + ")")
    parsed = urlparse(BASE)
    if parsed.hostname not in ("localhost", "127.0.0.1"):
        yield BASE  # an already served site
        return
    handler = functools.partial(_Quiet, directory=str(PUBLIC))
    server = http.server.ThreadingHTTPServer(
        (parsed.hostname, parsed.port or 80), handler
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        html = (
            urllib.request.urlopen(BASE + "modelar/", timeout=10).read().decode("utf-8")
        )
        # relURL writes root-relative links: a build made for the GitHub Pages path cannot be served at /
        if "/js/modelar-dynamic.js?v=" not in html or "/GeoINFRA/js/" in html:
            _unavailable(f"site/public was not built with --baseURL {BASE}")
        yield BASE
    finally:
        server.shutdown()


class _Session:
    def __init__(self, page) -> None:
        self.page = page
        self.errors: list[str] = []
        page.on("pageerror", lambda e: self.errors.append(f"pageerror: {e}"))
        page.on(
            "console",
            lambda m: (
                self.errors.append(f"console.error: {m.text}")
                if m.type == "error"
                and "tile" not in m.text.lower()
                and "favicon" not in m.text
                else None
            ),
        )

    def open(self, url: str) -> None:
        self.page.goto(url)

    def wait_until_settled(self) -> str:
        """Waits for the engine and the render; returns the state line the page shows."""
        self.page.wait_for_function(
            """() => {
                const s = document.querySelector('[data-dyn=state]');
                const r = document.querySelector('[data-dyn=results]');
                return s && r && !r.hasAttribute('aria-busy')
                    && !s.textContent.startsWith('Calculando')
                    && !s.textContent.startsWith('Carregando');
            }""",
            timeout=ENGINE_WAIT_MS,
        )
        return self.page.inner_text("[data-dyn=state]")

    def rows(self) -> list[dict]:
        return self.page.eval_on_selector_all(
            "[data-dyn=table] tbody tr",
            """rows => rows.map(r => ({
                cls: r.className, status: r.dataset.status || '',
                text: r.innerText.replace(/\\s+/g, ' ').trim()}))""",
        )


@pytest.fixture(scope="module")
def browser_page(site: str) -> Iterator[_Session]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as error:  # noqa: BLE001 - a missing browser binary
            _unavailable(f"chromium is not installed ({error})")
        session = _Session(browser.new_page(viewport={"width": 1300, "height": 900}))
        session.open(site + "modelar/")
        yield session
        browser.close()


def _assert_readable(session: _Session, where: str) -> None:
    state = session.page.inner_text("[data-dyn=state]")
    assert not state.startswith("Falha"), f"{where}: {state}"
    rows = session.rows()
    assert rows, f"{where}: no result row and no status; state line: {state!r}"
    solved = [r for r in rows if "dyn-unsolved" not in r["cls"].split()]
    unsolved = [r for r in rows if r["cls"] == "dyn-unsolved"]
    assert solved or unsolved, f"{where}: rows without a result or a readable status"
    for row in rows:
        assert not any(bad in row["text"] for bad in BAD_TEXT), (
            f"{where}: {row['text']!r}"
        )
    for _ in unsolved:
        # the next row carries the engine's reason and a suggestion
        assert any("Motivo informado pelo motor" in r["text"] for r in rows), where
    assert session.errors == [], f"{where}: {session.errors}"


def test_default_load_shows_results_and_survives_f5(browser_page: _Session) -> None:
    state = browser_page.wait_until_settled()
    _assert_readable(browser_page, "first load")
    assert state.startswith("Resultado de"), state
    ids = [r["text"][:3] for r in browser_page.rows()]
    assert any(i.strip("▸▾ ").startswith(("b", "c")) for i in ids), ids
    browser_page.page.reload()  # F5: the first run must not be lost
    browser_page.wait_until_settled()
    _assert_readable(browser_page, "after F5")
    # criteria preset: all SP-1c sources, Petrobras still listed
    preset = browser_page.page.locator(
        "details select:has(option[value='petrobras-criteria'])"
    )
    assert preset.input_value() == "all-sp1c-sources"


@pytest.mark.parametrize("preset", _sp_presets())
def test_every_sp_preset_ends_in_a_result_or_a_readable_status(
    browser_page: _Session, preset: str
) -> None:
    page = browser_page.page
    page.select_option(f"[data-dyn=panel] select:has(option[value='{preset}'])", preset)
    page.click("[data-dyn=calc]")
    browser_page.wait_until_settled()
    _assert_readable(browser_page, preset)


def test_infeasible_equality_is_a_readable_row_with_reason_and_suggestion(
    browser_page: _Session,
) -> None:
    """W2 with delivery as an equality is infeasible on the reference routes: not a broken page."""
    page = browser_page.page
    page.select_option(
        "[data-dyn=panel] select:has(option[value='W2-ibge'])", "W2-ibge"
    )
    field = page.locator(
        ".dyn-field:has(.dyn-label:text('Penalidade de déficit')) input"
    )
    field.fill("")
    page.click("[data-dyn=calc]")
    browser_page.wait_until_settled()
    rows = browser_page.rows()
    bad = [r for r in rows if r["cls"] == "dyn-unsolved"]
    assert bad, rows
    assert any("inviável" in r["text"] for r in bad)
    text = " ".join(r["text"] for r in rows)
    assert "Motivo informado pelo motor" in text and "penalidade de déficit" in text
    assert browser_page.errors == []
    field.fill("1000000")  # leave the shared page as it was found


def test_es_pilot_loads_without_page_error(site: str, browser_page: _Session) -> None:
    # a second page of the same browser (one Playwright loop per process)
    session = _Session(
        browser_page.page.context.browser.new_page(
            viewport={"width": 1300, "height": 900}
        )
    )
    session.open(site + "modelar/")
    session.page.select_option("#modelar-pilot-select", "es")
    session.page.wait_for_function(
        "document.querySelector('[data-pilot]')?.dataset.pilot === 'es'", timeout=60_000
    )
    session.page.wait_for_timeout(4000)
    content = session.page.inner_text("main")
    assert "ES" in content or "Espírito" in content
    assert (
        session.page.locator("table tbody tr").count() >= 1
        or session.page.locator(".leaflet-container").count() >= 1
    )
    assert not any(bad in content for bad in BAD_TEXT[:2]), content[:300]
    assert session.errors == [], session.errors
    session.page.close()
