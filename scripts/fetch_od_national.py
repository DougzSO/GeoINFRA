"""Acquire the national layers of the free origin-destination product (OD livre, phase 1).

Writes raw files to ``data/raw/od/`` (ignored by Git; never modified afterwards) and a
manifest with URL, institution, access date (UTC), size and SHA-256 of every file.
Existing files of the expected size are kept (the run resumes). When a URL fails, the
declared official alternative is tried and the failure is recorded in the manifest.

    python scripts/fetch_od_national.py [--only srtm ibge territorios cnuc antaq antt ipr] [--root DIR]

Tracked output (small): ``data/od/acquisition_manifest.json``. See ADR-0039.
"""

# ruff: noqa: E501  (long literal messages in manifests and docstrings)

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
RAW = data_path("data/raw/od")
TRACKED = ROOT / "data" / "od" / "acquisition_manifest.json"
UA = "GeoINFRA-research/0.1 (od-livre phase 1)"

IBGE_URL = (
    "https://geoftp.ibge.gov.br/cartas_e_mapas/bases_cartograficas_continuas/bc250/"
    "versao2025/geopackage/bc250_gpkg_2026-03-03.zip"
)
IBGE_WFS = (
    "https://geoservicos.ibge.gov.br/geoserver/ows?service=WFS&version=2.0.0"
    "&request=GetFeature&outputFormat=application/json&srsName=EPSG:4674&typeNames="
)
CNUC_URL = (
    "https://dados.mma.gov.br/dataset/44b6dc8a-dc82-4a84-8d95-1b0da7c85dac/resource/"
    "6ba9a557-87e8-4882-acb7-b3e0f0ea192d/download/"
)
ANTAQ_PAGE = "https://www.gov.br/antaq/pt-br/central-de-conteudos/"
ANTT_RAIL_URL = (
    "https://www.gov.br/antt/pt-br/assuntos/ferrovias/declaracao-de-rede/"
    "declaracao-de-rede-2025/shapefile-mar-2026.zip/@@download/file"
)
INFRA = "https://geo.infrasa.gov.br/server/rest/services/Hosted"
IPR = "https://services.arcgis.com/vEVoKw4XKeMwoN40/arcgis/rest/services"
SRTM = "https://srtm.csi.cgiar.org/wp-content/uploads/files/srtm_5x5/TIFF/srtm_{x:02d}_{y:02d}.zip"
# 5-degree CGIAR-CSI tiles that cover Brazil (lon -74..-34, lat 5.3..-33.8)
SRTM_X = range(22, 31)
SRTM_Y = range(12, 19)


def now() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get(url: str, dest: Path, retries: int = 3) -> dict:
    """Stream ``url`` to ``dest`` (kept when already complete). Returns a status dict."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    last = ""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                total = int(r.headers.get("Content-Length") or 0)
                if dest.exists() and total and dest.stat().st_size == total:
                    return {"ok": True, "http": r.status, "reused": True}
                tmp = dest.with_suffix(dest.suffix + ".part")
                with tmp.open("wb") as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
                if total and tmp.stat().st_size != total:
                    raise OSError(f"incomplete: {tmp.stat().st_size} of {total} bytes")
                tmp.replace(dest)
                return {"ok": True, "http": r.status, "reused": False}
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (403, 404):
                break
        except Exception as e:  # noqa: BLE001 - recorded in the manifest
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 * (attempt + 1))
    return {"ok": False, "error": last}


def arcgis_layer(url: str, dest: Path, out_sr: int = 4326) -> dict:
    """Page an ArcGIS FeatureServer layer to one GeoJSON file."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return {"ok": True, "http": 200, "reused": True}
    feats: list = []
    offset = 0
    try:
        meta_req = urllib.request.Request(url + "?f=json", headers={"User-Agent": UA})
        with urllib.request.urlopen(meta_req, timeout=60) as r:
            oid = json.loads(r.read()).get("objectIdField") or "OBJECTID"
        while True:
            q = urllib.parse.urlencode(
                {
                    "where": "1=1",
                    "outFields": "*",
                    "returnGeometry": "true",
                    "outSR": out_sr,
                    "f": "geojson",
                    "resultOffset": offset,
                    "resultRecordCount": 1000,
                    "orderByFields": oid,
                }
            )
            req = urllib.request.Request(f"{url}/query?{q}", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                page = json.loads(r.read())
            if "error" in page:
                return {"ok": False, "error": json.dumps(page["error"])[:200]}
            feats += page.get("features", [])
            if (
                not page.get("features")
                or len(page["features"]) < 1000
                and not page.get("exceededTransferLimit")
            ):
                break
            offset += len(page["features"])
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    dest.write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8"
    )
    return {"ok": True, "http": 200, "reused": False, "features": len(feats)}


def entry(
    layer: str, institution: str, name: str, url: str, path: Path, **extra
) -> dict:
    return {
        "layer": layer,
        "institution": institution,
        "dataset": name,
        "url": url,
        "file": str(path.relative_to(RAW)).replace("\\", "/"),
        **extra,
    }


def plan(only: set[str]) -> list[dict]:
    jobs: list[dict] = []

    def want(k: str) -> bool:
        return not only or k in only

    if want("ibge"):
        jobs.append(
            entry(
                "ibge_bc250",
                "IBGE",
                "BC250 versao 2025, GeoPackage (roads, rail, hydrography, urban)",
                IBGE_URL,
                RAW / "ibge/bc250_gpkg_2026-03-03.zip",
                kind="http",
            )
        )
    if want("territorios"):
        for lid, layer, desc in (
            (
                "ibge_indigenous_land",
                "qg_2022_610_terraindigena__v02",
                "Terras indigenas, Censo 2022",
            ),
            (
                "ibge_quilombola",
                "qg_2022_620_territorioquilombola__v02",
                "Territorios quilombolas, Censo 2022",
            ),
        ):
            jobs.append(
                entry(
                    lid,
                    "IBGE",
                    desc,
                    IBGE_WFS + "CGMAT:" + layer,
                    RAW / f"territorios/{lid}.geojson",
                    kind="http",
                )
            )
    if want("cnuc"):
        jobs.append(
            entry(
                "cnuc",
                "MMA (CNUC)",
                "Poligono CNUC 2025_08 (latest direct link; 2026_03 and 2026_07 are on "
                "SharePoint, not scriptable)",
                CNUC_URL + "shp_cnuc_2025_08.zip",
                RAW / "cnuc/shp_cnuc_2025_08.zip",
                kind="http",
            )
        )
    if want("antaq"):
        for lid, fname, desc in (
            (
                "antaq_installations",
                "Instalaesporturias06052025.zip",
                "Instalacoes portuarias 2025-05-06",
            ),
            (
                "antaq_ven",
                "SHP_VEN2022completo.zip",
                "Vias Interiores Economicamente Navegadas 2022",
            ),
        ):
            jobs.append(
                entry(
                    lid,
                    "ANTAQ",
                    desc,
                    ANTAQ_PAGE + fname + "/@@download/file",
                    RAW / "antaq" / fname,
                    kind="http",
                )
            )
    if want("antt"):
        jobs.append(
            entry(
                "antt_rail_network",
                "ANTT",
                "Malha ferroviaria, Declaracao de Rede 2025 (shapefile mar/2026)",
                ANTT_RAIL_URL,
                RAW / "antt/shapefile-mar-2026.zip",
                kind="http",
                fallback={
                    "layer": "infra_antt_rail_concessions",
                    "institution": "Infra S.A. (mirror of ANTT concessions, Declaracao 2024)",
                    "dataset": "Concessoes ferroviarias em operacao, FeatureServer/13",
                    "url": f"{INFRA}/Concess%C3%B5es_ferrovi%C3%A1rias_em_Opera%C3%A7%C3%A3o/FeatureServer/13",
                    "file": "antt/infra_rail_concessions.geojson",
                    "kind": "arcgis",
                },
            )
        )
        jobs.append(
            entry(
                "infra_rail_yards",
                "Infra S.A. (ANTT yards)",
                "Patios ferroviarios, FeatureServer/18",
                f"{INFRA}/Patios_Ferroviarios/FeatureServer/18",
                RAW / "antt/infra_rail_yards.geojson",
                kind="arcgis",
            )
        )
        jobs.append(
            entry(
                "infra_rail_container_terminals",
                "Infra S.A. (ANTT)",
                "Terminais de conteiner, FeatureServer/28",
                f"{INFRA}/Terminais_de_Conteiner/FeatureServer/28",
                RAW / "antt/infra_container_terminals.geojson",
                kind="arcgis",
            )
        )
    if want("ipr"):
        jobs.append(
            entry(
                "ipr_rail_terminals",
                "IPR (Database_05_set_publico_WFL1)",
                "Terminais Ferroviarios, layer 365",
                f"{IPR}/Database_05_set_publico_WFL1/FeatureServer/365",
                RAW / "ipr/rail_terminals.geojson",
                kind="arcgis",
            )
        )
    if want("srtm"):
        for x in SRTM_X:
            for y in SRTM_Y:
                url = SRTM.format(x=x, y=y)
                jobs.append(
                    entry(
                        f"srtm_{x:02d}_{y:02d}",
                        "CGIAR-CSI (SRTM v4.1, 3 arc-second)",
                        "SRTM 90 m 5x5 degree tile",
                        url,
                        RAW / f"srtm/srtm_{x:02d}_{y:02d}.zip",
                        kind="http",
                        group="srtm",
                    )
                )
    return jobs


def run_job(job: dict) -> dict:
    t0 = time.time()
    path = RAW / job["file"]
    fn = get if job["kind"] == "http" else arcgis_layer
    res = fn(job["url"], path)
    out = {**job, "accessed_utc": now(), "result": res}
    out.pop("fallback", None)
    if not res["ok"] and "fallback" in job:
        fb = job["fallback"]
        fres = arcgis_layer(fb["url"], RAW / fb["file"])
        out["fallback_used"] = {**fb, "accessed_utc": now(), "result": fres}
        res, path = fres, RAW / fb["file"]
        out["file_effective"] = fb["file"]
    if res["ok"] and path.exists():
        out["bytes"] = path.stat().st_size
        out["sha256"] = sha256(path)
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    jobs = plan(set(a.only))
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.workers) as ex:
        results = list(ex.map(run_job, jobs))
    old, runs = {}, []
    if TRACKED.exists():
        prev = json.loads(TRACKED.read_text("utf-8"))
        old = {r["layer"]: r for r in prev["files"]}
        runs = prev.get("runs", [])
    for r in results:
        old[r["layer"]] = r
    TRACKED.parent.mkdir(parents=True, exist_ok=True)
    TRACKED.write_text(
        json.dumps(
            {
                "schema": "geoinfra.od.acquisition/1",
                "note": "Raw files live in data/raw/od/ (ignored by Git). 404 on an SRTM "
                "tile means a tile without land (sea only).",
                "runs": runs
                + [
                    {
                        "only": a.only or "all",
                        "wall_seconds": round(time.time() - t0, 1),
                        "finished_utc": now(),
                    }
                ],
                "files": sorted(old.values(), key=lambda r: r["layer"]),
            },
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    bad = [
        r["layer"]
        for r in results
        if not r["result"]["ok"]
        and not r.get("fallback_used", {}).get("result", {}).get("ok")
    ]
    srtm_bad = [b for b in bad if b.startswith("srtm_")]
    print(
        f"{len(results)} jobs, {len(bad)} failed ({len(srtm_bad)} SRTM, maybe sea tiles)"
    )
    for b in bad:
        print(" failed:", b)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
