"""Browser smoke test of the Modelar page (Playwright + Chromium).

Loads the built portal, waits for the Pyodide engine and checks that every SP spatial preset and
the ES pilot (dynamic view and corridors tab) end with a result row or a readable status, and with no page error. It exists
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


# (preset, displayed value, alternatives, raw values): every group of bars that show the same
# number, with the raw engine values they were drawn from. Printed by the run (pytest -s).
EQUAL_VALUE_CHECKS: list[tuple[str, str, list[str], list[str]]] = []


def _assert_legible(session: _Session, where: str) -> None:
    """No undefined/NaN/empty label; every bar has its number; modal visible everywhere."""
    page = session.page
    bars = page.eval_on_selector_all(
        ".dyn-bar-row",
        """rows => rows.map(r => ({
            alt: r.dataset.alt, raw: r.dataset.raw,
            label: r.querySelector('.dyn-bar-label').innerText.trim(),
            value: r.querySelector('.dyn-bar-value').innerText.trim(),
            segments: r.querySelectorAll('.dyn-seg').length}))""",
    )
    for bar in bars:
        text = f"{bar['label']} {bar['value']}"
        assert not any(bad in text for bad in BAD_TEXT), f"{where}: {bar}"
        assert bar["label"] and bar["value"], f"{where}: empty label or value {bar}"
        if bar["raw"]:  # solved: a number in the label column and a drawn bar
            assert any(c.isdigit() for c in bar["value"]), f"{where}: {bar}"
            assert bar["segments"] >= 1, f"{where}: bar without a segment {bar}"
        assert "(" in bar["label"] and ")" in bar["label"], (
            f"{where}: modal missing {bar}"
        )
    # equal numbers on the chart must come from equal engine values (rounding never hides a gap)
    by_value: dict[str, list[dict]] = {}
    for bar in bars:
        if bar["raw"]:
            by_value.setdefault(bar["value"], []).append(bar)
    for shown, group in by_value.items():
        if len(group) > 1:
            raws = [float(b["raw"]) for b in group]
            EQUAL_VALUE_CHECKS.append(
                (where, shown, [b["alt"] for b in group], [b["raw"] for b in group])
            )
            for r in raws[1:]:
                # same text means the same value to the displayed precision (2 decimals: gap < 0.005);
                # a real near tie (ES: b and d/e differ by 0.004 USD/t) may share the label
                assert abs(r - raws[0]) < 0.005, (
                    f"{where}: bars show {shown!r} but the raw values differ: {group}"
                )
    rows = page.eval_on_selector_all(
        "[data-dyn=table] tbody tr:not(.dyn-unsolved-detail)",
        """rows => rows.filter(r => r.cells.length >= 6 && !r.querySelector('table')).map(r => ({
            modal: (r.cells[3] || {}).innerText || '', cls: r.className}))""",
    )
    assert rows, where
    for row in rows:
        assert row["modal"].strip(), f"{where}: row without modal {row}"
    header = page.inner_text("[data-dyn=table] thead")
    assert "Modal" in header and "LCOT" in header, header
    modes = page.inner_text(".modelar-modes")
    assert "Modais analisados" in modes and "Modais não habilitados" in modes, modes
    assert "Rodoviário" in modes and "porque" in modes, modes
    assert (
        "Modal dos trechos" in page.inner_text("[data-dyn=legend-alternatives]")
        or not bars
    )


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
    _assert_legible(session, where)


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
    page = browser_page.page
    # the map is at least 75% of the window; the long texts are in a collapsed block
    assert (
        page.eval_on_selector("[data-dyn=map]", "m => m.getBoundingClientRect().height")
        >= 0.75 * 900
    )
    assert page.eval_on_selector(".modelar-about", "d => d.open") is False
    # LCOT is the default metric of the chart; the annual cost is one click away
    assert page.locator("input[name=dyn-chart-metric]:checked").input_value() == "lcot"
    page.check("input[name=dyn-chart-metric][value=annual]")
    _assert_legible(browser_page, "annual metric")
    page.check("input[name=dyn-chart-metric][value=lcot]")
    # the parameters panel collapses and the map keeps working
    page.click("[data-dyn=toggle-panel]")
    assert page.is_hidden("[data-dyn=panel]")
    page.click("[data-dyn=toggle-panel]")
    assert page.is_visible("[data-dyn=panel]")
    shot = os.environ.get("GEOINFRA_SCREENSHOT")
    if shot:  # docs/figures/... of the default SP page (run by hand, not by CI)
        page.wait_for_timeout(2500)  # basemap tiles
        page.screenshot(path=shot, full_page=True)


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


def test_es_pilot_runs_the_dynamic_view_and_keeps_the_corridors_tab(
    site: str, browser_page: _Session
) -> None:
    """ADR-0036: ES opens on the dynamic view with a fixed notice; corridors stay one click away."""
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
    state = session.wait_until_settled()
    page = session.page
    assert state.startswith("Resultado de"), state
    _assert_readable(session, "es dynamic")
    # the fixed notice is on the page, and it is the pilot's own text
    notice = page.inner_text("[data-dyn=notice]")
    assert "HYPOTHETICAL DEMONSTRATION" in notice and "ADR-0036" in notice, notice
    # a to e come from the same engine; the unpriced and excluded sources stay visible
    ids = " ".join(r["text"][:4] for r in session.rows())
    assert "c" in ids and "e" in ids, ids
    layers = page.inner_text("[data-dyn=context-layers]")
    for name in ("Emissores", "Dutos declarados", "Portos", "Terminais", "Campos"):
        assert name in layers, (name, layers)
    modes = page.inner_text(".modelar-modes")
    assert "Rodoviário" in modes and "UTGC Cacimbas" in modes, modes
    tabs = page.locator(".modelar-view-tabs button")
    assert tabs.count() == 2
    assert session.errors == [], session.errors
    # the corridors view of 8E, as published, is the second tab
    tabs.nth(1).click()
    page.wait_for_timeout(4000)
    content = page.inner_text("main")
    assert "Espírito" in content
    assert page.locator(".leaflet-container").count() >= 1
    assert not any(bad in content for bad in BAD_TEXT[:2]), content[:300]
    assert session.errors == [], session.errors
    assert page.eval_on_selector(".modelar-about", "d => d.open") is False
    assert page.locator(".modelar-warning-line").count() == 1
    assert "Modal" in page.inner_text(".modelar-table thead")
    body = page.inner_text(".modelar-table tbody")
    assert not any(bad in body for bad in BAD_TEXT), body[:300]
    page.close()


def test_zz_equal_value_bars_were_checked_against_the_raw_results() -> None:
    """Records which alternatives showed the same number and that their raw values are equal."""
    for where, shown, alts, raws in EQUAL_VALUE_CHECKS:
        print(f"EQUAL BARS [{where}] {shown}: {alts} raw={raws}")
