"""Results documents: generated, reproducible, the only source of numbers.

* ``docs/results/`` is what ``scripts/build_results_summary.py`` writes now;
* two runs of the script give the same values (wall-clock, date and commit aside);
* every number of ``docs/BRIEFING.md`` and ``docs/case-studies/*.md`` appears
  in ``docs/results/``;
* internal Markdown links of these documents and of METHODOLOGY.md resolve.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

DOCS = ROOT / "docs"
RESULTS = DOCS / "results"
PROSE = [DOCS / "BRIEFING.md", *sorted((DOCS / "case-studies").glob("*.md"))]
LINKED = [*PROSE, *sorted(RESULTS.glob("*.md")), DOCS / "METHODOLOGY.md"]

NUMBER = re.compile(
    r"(?<![\w\-./,])(\d[\d.]*(?:,\d+)?)(?![\w\-])(?:\s+(milhões|bilhões|Mt))?"
)
SCALE = {None: (1.0,), "milhões": (1e-6,), "bilhões": (1e-9,), "Mt": (1e-3,)}


def _clean(text: str) -> str:
    """Prose without what is not a result: code, link targets, dates, list numbering."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}", " ", text)
    text = re.sub(r"(?m)^\s*\d+\.\s", " ", text)
    return text


def numbers(text: str) -> list[tuple[str, float, int, str | None]]:
    """(token, value, decimals, unit word) for every pt-BR number in the text."""
    found = []
    for match in NUMBER.finditer(_clean(text)):
        token, unit = match.group(1).rstrip("."), match.group(2)
        if "," in token:
            decimals = len(token.split(",")[1])
            value = float(token.replace(".", "").replace(",", "."))
        elif re.fullmatch(r"\d{1,3}(\.\d{3})+", token):
            decimals, value = 0, float(token.replace(".", ""))
        else:
            decimals, value = 0, float(token)
        found.append((token, value, decimals, unit))
    return found


def result_values() -> list[float]:
    values: list[float] = []
    for path in RESULTS.glob("*.md"):
        values += [v for _, v, _, _ in numbers(path.read_text("utf-8"))]
    for path in RESULTS.glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            for row in csv.reader(f):
                for cell in row:
                    try:
                        values.append(float(cell))
                    except ValueError:
                        continue
    return values


def _allowed(token: str, value: float, decimals: int) -> bool:
    """Years and counts of steps/items up to ten are not results."""
    return decimals == 0 and (
        (1900 <= value <= 2100 and "." not in token) or 0 <= value <= 10
    )


def test_every_number_of_the_prose_comes_from_the_results() -> None:
    assert RESULTS.is_dir() and list(RESULTS.glob("*.csv")), (
        "run build_results_summary.py"
    )
    reference = result_values()
    loose = []
    for path in PROSE:
        for token, value, decimals, unit in numbers(path.read_text("utf-8")):
            if _allowed(token, value, decimals):
                continue
            ok = any(
                abs(round(abs(ref) * scale, decimals) - value) < 1e-9
                for ref in reference
                for scale in SCALE[unit]
            )
            if not ok:
                loose.append(f"{path.relative_to(ROOT)}: {token} {unit or ''}".strip())
    assert not loose, "numbers not found in docs/results/:\n" + "\n".join(loose)


def test_the_four_documents_and_the_results_exist() -> None:
    for name in (
        "BRIEFING.md",
        "case-studies/sp.md",
        "case-studies/es.md",
        "METHODOLOGY.md",
    ):
        assert (DOCS / name).is_file(), name
    for pilot in ("sp", "es"):
        assert (RESULTS / f"{pilot}.md").is_file() and (
            RESULTS / f"{pilot}.csv"
        ).is_file()
        assert (RESULTS / "figures" / f"{pilot}-lcot.svg").is_file()


@pytest.mark.parametrize("path", LINKED, ids=lambda p: str(p.relative_to(DOCS)))
def test_internal_links_resolve(path: Path) -> None:
    text = re.sub(r"```.*?```", " ", path.read_text("utf-8"), flags=re.S)
    broken = []
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        file = (path.parent / target.split("#")[0]).resolve()
        if not file.exists():
            broken.append(target)
    assert not broken, f"{path.name}: {broken}"


def test_prose_has_no_private_material() -> None:
    """The funder's internal figures stay in data/private (git-ignored)."""
    for path in PROSE:
        text = path.read_text("utf-8").lower()
        assert "briefing-petrobras" not in text and "slide" not in text, path.name


def test_default_request_matches_the_page() -> None:
    import build_results_summary as build

    js = (ROOT / "site/static/js/modelar-dynamic-core.js").read_text("utf-8")
    configs = re.search(r"DEFAULT_CONFIGS = \[(.*?)\]", js).group(1)
    penalty = re.search(r"DEFAULT_SHORTFALL_PENALTY = (\d+)", js).group(1)
    sp_configs, sp_options = build.DEFAULT_REQUEST["sp"]
    # The page marks nothing on load (ADR-0037); the reference run of docs/results
    # is b to e, the usual set.
    assert configs.strip() == ""
    assert sp_configs == ["b", "c", "d", "e"]
    assert sp_options["shortfall_penalty_per_kt"] == int(penalty)


def test_results_are_current_and_reproduce_in_two_runs(tmp_path: Path) -> None:
    """Regenerates twice: same values as each other and as the committed documents."""
    pytest.importorskip("scipy")
    import build_results_summary as build

    first, second = tmp_path / "a", tmp_path / "b"
    build.generate(first, "2000-01-01", "test", private=False)
    build.generate(second, "2000-01-02", "test", private=False)
    for pilot in ("sp", "es"):
        for ext in ("csv", "md"):
            a = build.stable((first / f"{pilot}.{ext}").read_text("utf-8"), ext)
            b = build.stable((second / f"{pilot}.{ext}").read_text("utf-8"), ext)
            committed = build.stable(
                (RESULTS / f"{pilot}.{ext}").read_text("utf-8"), ext
            )
            assert a == b, f"{pilot}.{ext}: two runs differ"
            assert a == committed, (
                f"{pilot}.{ext}: docs/results is stale; run the script"
            )
        for figure in sorted((first / "figures").glob(f"{pilot}-*.svg")):
            assert (
                figure.read_bytes() == (second / "figures" / figure.name).read_bytes()
            )
            assert (
                figure.read_bytes() == (RESULTS / "figures" / figure.name).read_bytes()
            )


def test_stable_ignores_solver_gap_noise_but_keeps_real_gaps() -> None:
    import build_results_summary as build

    head = "pilot,mip_gap,solve_s"
    a = build.stable(f"{head}\nsp,1.97e-15,1.0\nsp,8.73e-08,2.0", "csv")
    b = build.stable(f"{head}\nsp,0.00e+00,9.0\nsp,8.73e-08,3.0", "csv")
    assert a == b
    assert "8.73e-08" in a
    assert build.stable("gap 2,0e-15", "md") == build.stable("gap 0,0e+00", "md")
    assert build.stable("gap 8,7e-08", "md") != build.stable("gap 0,0e+00", "md")
