"""Fetch the CPI-U (BLS), PTAX (BCB), HICP (Eurostat) and USD/EUR (ECB) series used
to harmonize costs.

Output: ``data/assumptions/cost-indices.json`` (series + manifest with URL, access
date, SHA-256 of every raw response and which source answered). Raw responses go
to ``data/raw/cost-indices/`` (git-ignored). Run once; it never overwrites raw
files that already exist with different content (it stops instead).

Sources, in order:
- CPI-U, U.S. city average, all items, NSA (series CUUR0000SA0), annual average
  (period M13): BLS flat file; alternative: BLS Public Data API v1.
- PTAX (USD sell, BRL per USD), annual mean of daily values: BCB SGS series 1;
  alternative: BCB Olinda PTAX service (closing bulletin).
- HICP, euro area, all items, annual average index (Eurostat ``prc_hicp_aind``).
- USD per EUR, annual average of the ECB reference rate (series
  ``EXR.A.USD.EUR.SP00.A``).

``--eur-only`` adds the two euro series to the existing file and leaves CPI-U and
PTAX exactly as they were recorded.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import defaultdict
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import requests

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = data_path("data/raw/cost-indices")
OUTPUT = ROOT / "data" / "assumptions" / "cost-indices.json"
USER_AGENT = "GeoINFRA-cost-indices/1.0 (research; generic client)"
FIRST_YEAR = 2005
CPI_SERIES = "CUUR0000SA0"
BLS_FLAT = "https://download.bls.gov/pub/time.series/cu/cu.data.1.AllItems"
BLS_API = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
SGS_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"
OLINDA_URL = (
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
    "CotacaoDolarPeriodo(dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
)
MIN_DAYS_PER_YEAR = 240  # a complete year has ~250 business days
HICP_URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_aind"
    "?format=JSON&geo=EA&coicop=CP00&unit=INX_A_AVG"
)
ECB_URL = (
    "https://data-api.ecb.europa.eu/service/data/EXR/A.USD.EUR.SP00.A?format=csvdata"
)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


# ---- pure parsers -----------------------------------------------------------


def parse_bls_flat(text: str) -> dict[int, float]:
    """Annual averages (period M13) of series CUUR0000SA0 from the flat file."""
    out: dict[int, float] = {}
    for line in text.splitlines()[1:]:
        cells = [c.strip() for c in line.split("\t")]
        if len(cells) >= 4 and cells[0] == CPI_SERIES and cells[2] == "M13":
            out[int(cells[1])] = float(cells[3])
    return out


def parse_bls_api(payload: dict[str, Any]) -> dict[int, float]:
    """Annual average: period M13 when present; else mean of 12 monthly values.

    API v1 does not return M13, so the annual average (BLS definition: mean of the
    twelve monthly indices) is computed and rounded to the 3 decimals BLS publishes.
    Incomplete years are dropped.
    """
    monthly: dict[int, dict[int, float]] = defaultdict(dict)
    annual: dict[int, float] = {}
    for series in payload.get("Results", {}).get("series", []):
        for row in series.get("data", []):
            year, period = int(row["year"]), row["period"]
            if row["value"] in (
                "-",
                "",
            ):  # e.g. Oct 2025: data unavailable (lapse in appropriations)
                continue
            if period == "M13":
                annual[year] = float(row["value"])
            elif period.startswith("M"):
                monthly[year][int(period[1:])] = float(row["value"])
    for year, months in monthly.items():
        if year not in annual and len(months) == 12:
            annual[year] = round(sum(months.values()) / 12, 3)
    return annual


def annual_mean(
    daily: list[tuple[date, float]],
) -> tuple[dict[int, float], dict[int, int]]:
    by_year: dict[int, list[float]] = defaultdict(list)
    for day, value in daily:
        by_year[day.year].append(value)
    means = {y: sum(v) / len(v) for y, v in by_year.items()}
    return means, {y: len(v) for y, v in by_year.items()}


def parse_sgs(rows: list[dict[str, str]]) -> list[tuple[date, float]]:
    out = []
    for row in rows:
        day, month, year = row["data"].split("/")
        out.append((date(int(year), int(month), int(day)), float(row["valor"])))
    return out


def parse_olinda(rows: list[dict[str, Any]]) -> list[tuple[date, float]]:
    out = []
    for row in rows:
        out.append(
            (
                date.fromisoformat(row["dataHoraCotacao"][:10]),
                float(row["cotacaoVenda"]),
            )
        )
    return out


def parse_eurostat(payload: dict[str, Any]) -> dict[int, float]:
    """One-series JSON-stat: ``value`` is keyed by the position in ``time``."""
    index = payload["dimension"]["time"]["category"]["index"]
    values = payload["value"]
    return {int(y): float(values[str(i)]) for y, i in index.items() if str(i) in values}


def parse_ecb_csv(text: str) -> dict[int, float]:
    rows = csv.DictReader(io.StringIO(text))
    return {
        int(r["TIME_PERIOD"]): float(r["OBS_VALUE"]) for r in rows if r["OBS_VALUE"]
    }


# ---- network ----------------------------------------------------------------


def year_windows(last_year: int) -> list[tuple[int, int]]:
    """Windows of at most 10 calendar years (limit of both BLS v1 and BCB SGS)."""
    windows, start = [], FIRST_YEAR
    while start <= last_year:
        end = min(start + 9, last_year)
        windows.append((start, end))
        start = end + 1
    return windows


def get(url: str, params: dict[str, str] | None = None) -> bytes:
    response = requests.get(
        url, params=params, headers={"User-Agent": USER_AGENT}, timeout=(20, 180)
    )
    response.raise_for_status()
    return response.content


def save_raw(name: str, payload: bytes) -> str:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    digest = sha256(payload)
    if path.exists() and path.read_bytes() != payload:
        # Never overwrite an earlier raw file: keep both, tag the new one by hash.
        path = RAW_DIR / f"{path.stem}.{digest[:8]}{path.suffix}"
    path.write_bytes(payload)
    return digest


def fetch_cpi(last_year: int, accessed: str) -> tuple[dict[int, float], dict[str, Any]]:
    try:
        payload = get(BLS_FLAT)
        values = parse_bls_flat(payload.decode("utf-8"))
        manifest = {
            "source_used": "BLS flat file",
            "url": BLS_FLAT,
            "files": [
                {
                    "name": "cu.data.1.AllItems",
                    "sha256": save_raw("cu.data.1.AllItems", payload),
                }
            ],
            "fallback_reason": None,
        }
        if not all(y in values for y in range(FIRST_YEAR, last_year + 1)):
            raise ValueError("flat file lacks requested years")
    except Exception as error:  # noqa: BLE001 - any failure triggers the official fallback
        values, files = {}, []
        for start, end in year_windows(last_year):
            response = requests.post(
                BLS_API,
                json={
                    "seriesid": [CPI_SERIES],
                    "startyear": str(start),
                    "endyear": str(end),
                },
                headers={"User-Agent": USER_AGENT},
                timeout=(20, 180),
            )
            response.raise_for_status()
            name = f"bls_api_v1_{start}_{end}.json"
            files.append({"name": name, "sha256": save_raw(name, response.content)})
            values.update(parse_bls_api(response.json()))
        # Explicit year ranges carry no M13; the default "latest" response does.
        # Its published annual averages take precedence (and cross-check the mean).
        latest = requests.post(
            BLS_API,
            json={"seriesid": [CPI_SERIES]},
            headers={"User-Agent": USER_AGENT},
            timeout=(20, 180),
        )
        latest.raise_for_status()
        name = "bls_api_v1_latest.json"
        files.append({"name": name, "sha256": save_raw(name, latest.content)})
        published = parse_bls_api(latest.json())
        values.update(published)
        manifest = {
            "source_used": "BLS Public Data API v1",
            "url": BLS_API,
            "files": files,
            "fallback_reason": f"{type(error).__name__}: {error}",
            "annual_average_method": (
                "BLS-published M13 when returned; otherwise mean of 12 monthly values"
            ),
            "caveats": [
                "2025-10 has no value (BLS footnote X: lapse in appropriations); "
                "the 2025 annual "
                "average is whatever BLS publishes as M13 and rests on 11 months."
            ],
        }
    manifest.update(series_id=CPI_SERIES, accessed_on=accessed)
    return {y: v for y, v in values.items() if FIRST_YEAR <= y <= last_year}, manifest


def fetch_ptax(
    last_year: int, accessed: str
) -> tuple[dict[int, float], dict[str, Any], dict[int, int]]:
    windows = year_windows(last_year)
    files: list[dict[str, str]] = []
    try:
        daily: list[tuple[date, float]] = []
        for start, end in windows:
            payload = get(
                SGS_URL,
                {
                    "formato": "json",
                    "dataInicial": f"01/01/{start}",
                    "dataFinal": f"31/12/{end}",
                },
            )
            name = f"sgs1_{start}_{end}.json"
            files.append({"name": name, "sha256": save_raw(name, payload)})
            daily += parse_sgs(json.loads(payload))
        used, url, reason = "BCB SGS series 1", SGS_URL, None
    except Exception as error:  # noqa: BLE001
        daily, files = [], []
        for year in range(FIRST_YEAR, last_year + 1):
            payload = get(
                OLINDA_URL,
                {
                    "@dataInicial": f"'01-01-{year}'",
                    "@dataFinalCotacao": f"'12-31-{year}'",
                    "$format": "json",
                    "$top": "5000",
                },
            )
            name = f"olinda_ptax_{year}.json"
            files.append({"name": name, "sha256": save_raw(name, payload)})
            daily += parse_olinda(json.loads(payload)["value"])
        used, url, reason = (
            "BCB Olinda PTAX (closing bulletin)",
            OLINDA_URL,
            f"{type(error).__name__}: {error}",
        )
    means, counts = annual_mean(daily)
    complete = {
        y: m
        for y, m in means.items()
        if FIRST_YEAR <= y <= last_year and counts[y] >= MIN_DAYS_PER_YEAR
    }
    manifest = {
        "source_used": used,
        "url": url,
        "files": files,
        "fallback_reason": reason,
        "series_id": "SGS 1 (USD sell, BRL/USD)",
        "aggregation": "arithmetic mean of daily values in the calendar year",
        "accessed_on": accessed,
    }
    return complete, manifest, {y: counts[y] for y in complete}


def fetch_eur(last_year: int, accessed: str) -> dict[str, Any]:
    """The two euro sections of the output document."""
    sections: dict[str, Any] = {}
    for key, url, name, parse, unit, series in (
        (
            "hicp_ea_annual_avg",
            HICP_URL,
            "eurostat_prc_hicp_aind_ea.json",
            lambda b: parse_eurostat(json.loads(b)),
            "index 2015=100, euro area (changing composition)",
            "prc_hicp_aind, CP00, EA, INX_A_AVG",
        ),
        (
            "usd_per_eur_annual_mean",
            ECB_URL,
            "ecb_exr_a_usd_eur.csv",
            lambda b: parse_ecb_csv(b.decode("utf-8")),
            "USD per EUR",
            "EXR.A.USD.EUR.SP00.A",
        ),
    ):
        payload = get(url)
        values = {
            y: v for y, v in parse(payload).items() if FIRST_YEAR <= y <= last_year
        }
        missing = [y for y in range(FIRST_YEAR, last_year + 1) if y not in values]
        if missing:
            raise ValueError(f"{key}: no value for {missing}")
        sections[key] = {
            "unit": unit,
            "values": {str(y): round(v, 6) for y, v in sorted(values.items())},
            "manifest": {
                "url": url,
                "files": [{"name": name, "sha256": save_raw(name, payload)}],
                "series_id": series,
                "accessed_on": accessed,
            },
        }
    return sections


def write(document: dict[str, Any]) -> None:
    OUTPUT.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--last-year", type=int, default=2025)
    parser.add_argument("--eur-only", action="store_true")
    args = parser.parse_args()
    accessed = datetime.now(UTC).date().isoformat()
    if args.eur_only:
        document = json.loads(OUTPUT.read_text(encoding="utf-8"))
        document.update(fetch_eur(document["last_complete_year"], accessed))
        write(document)
        print(f"Added the euro series to {OUTPUT.relative_to(ROOT)}")
        return 0
    cpi, cpi_manifest = fetch_cpi(args.last_year, accessed)
    ptax, ptax_manifest, days = fetch_ptax(args.last_year, accessed)
    common = [
        y for y in range(FIRST_YEAR, args.last_year + 1) if y in cpi and y in ptax
    ]
    if not common or common != list(range(FIRST_YEAR, common[-1] + 1)):
        print(f"Series have gaps; common years: {common}", file=sys.stderr)
        return 1
    unavailable = {
        str(y): [
            name for name, series in (("CPI-U", cpi), ("PTAX", ptax)) if y not in series
        ]
        for y in range(common[-1] + 1, args.last_year + 1)
    }
    document = {
        "schema": "geoinfra.cost-indices/1",
        "last_complete_year": common[-1],
        "unavailable_years": unavailable,
        "cpi_u_annual_avg": {
            "unit": "index 1982-84=100",
            "values": {str(y): cpi[y] for y in common},
            "manifest": cpi_manifest,
        },
        "ptax_annual_mean": {
            "unit": "BRL per USD",
            "values": {str(y): round(ptax[y], 6) for y in common},
            "days_per_year": {str(y): days[y] for y in common},
            "manifest": ptax_manifest,
        },
    }
    document.update(fetch_eur(common[-1], accessed))
    write(document)
    print(
        f"Wrote {OUTPUT.relative_to(ROOT)}; CPI via {cpi_manifest['source_used']}; "
        f"PTAX via {ptax_manifest['source_used']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
