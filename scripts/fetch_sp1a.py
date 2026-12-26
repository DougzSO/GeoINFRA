"""Download the public layers of the Sao Paulo pilot (SP-1a) into data/raw/sp1a/.

One layer at a time, streamed to disk. Existing files are kept, so a new run
resumes an interrupted one. Each layer is checked against the feature count the
service reports and recorded in manifest.json with URL, date and SHA-256.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import shutil
import time
import urllib.parse
import urllib.request
from pathlib import Path

import shapely
from shapely.geometry import box, shape

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
OUT = data_path("data/raw/sp1a")
STATE = ROOT / "site/static/data/modelar/pilot-sp-0/state.geojson"
IBGE = "https://geoservicos.ibge.gov.br/geoserver/ows"
DATAGEO = "https://datageo.ambiente.sp.gov.br/geoserver/datageo/ows"
ANA = "https://www.snirh.gov.br/arcgis/rest/services/SPR/BHO2017_50K_TRECHODRENAGEM/MapServer/0"
DEM = "https://s3.amazonaws.com/elevation-tiles-prod/skadi"

# name, service, layer identifier, page size
WFS_LAYERS = [
    ("ibge_ti", IBGE, "CGMAT:qg_2022_610_terraindigena__v02", 1000),
    ("ibge_quilombola", IBGE, "CGMAT:qg_2022_620_territorioquilombola__v02", 1000),
    ("ibge_rail", IBGE, "CCAR:BC250_2023_Trecho_Ferroviario_L", 2000),
    ("ibge_water", IBGE, "CCAR:BC250_2025_hid_massa_dagua_a", 500),
    ("ibge_urban", IBGE, "CGEO:AU_2026_AreasUrbanizadas2022_Brasil", 5000),
    ("ibge_road", IBGE, "CCAR:BC250_2023_Trecho_Rodoviario_L", 5000),
    ("ibge_river", IBGE, "CCAR:BC250_2023_Trecho_Drenagem_L", 5000),
    ("datageo_cavidades", DATAGEO, "datageo:CavidadesCecav", 1000),
    ("datageo_sitios", DATAGEO, "datageo:SitiosArqueologicos", 1000),
    ("datageo_terras_indigenas", DATAGEO, "datageo:TERRASINDIGENAS", 1000),
    (
        "datageo_escorregamento",
        DATAGEO,
        "datageo:VWM_AREA_RISCO_ESCORREGAMENTO_IG_2014_POL",
        1000,
    ),
    (
        "datageo_inventario_florestal_2020",
        DATAGEO,
        "datageo:InventarioFlorestal2020",
        5000,
    ),
]


def fetch(url: str, target: Path, data: bytes | None = None) -> None:
    """Stream a response to target, through a .part file, with three attempts."""
    part = target.with_name(target.name + ".part")
    for attempt in range(1, 4):
        try:
            request = urllib.request.Request(
                url, data=data, headers={"User-Agent": "research-client"}
            )
            with (
                urllib.request.urlopen(request, timeout=300) as response,
                part.open("wb") as handle,
            ):
                shutil.copyfileobj(response, handle, 1 << 20)
                length = response.headers.get("Content-Length")
            if length and part.stat().st_size != int(length):
                raise OSError("truncated response")
            part.replace(target)
            return
        except OSError as error:
            print(f"  attempt {attempt} failed: {error}", flush=True)
            if attempt == 3:
                raise
            time.sleep(10 * attempt)


def get_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "research-client"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read().decode("utf-8", "replace")


def describe(path: Path) -> dict:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1 << 20):
            digest.update(block)
    return {
        "name": path.name,
        "bytes": path.stat().st_size,
        "sha256": digest.hexdigest(),
    }


def read_page(path: Path) -> list:
    try:
        return json.loads(path.read_text(encoding="utf-8"))["features"]
    except (ValueError, KeyError) as error:
        head = path.read_bytes()[:300]
        path.unlink()
        raise OSError(f"response is not a feature collection: {head!r}") from error


def wfs_layer(name: str, service: str, layer: str, page: int, bounds: tuple) -> dict:
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    extent = {}
    if service == IBGE:  # national layers: cut by the state rectangle
        extent = {"bbox": ",".join(f"{v:.5f}" for v in bounds) + ",EPSG:4674"}
    hits_query = dict(
        service="WFS",
        version="1.1.0",
        request="GetFeature",
        typeName=layer,
        resultType="hits",
        srsName="EPSG:4674",
        **extent,
    )
    hits = get_text(f"{service}?{urllib.parse.urlencode(hits_query)}")
    expected = int(re.search(r'numberOf(?:Features|Matched)="(\d+)"', hits).group(1))
    seen: set = set()
    files = []
    base = dict(
        service="WFS",
        version="2.0.0",
        request="GetFeature",
        typeNames=layer,
        outputFormat="application/json",
        srsName="EPSG:4674",
        count=page,
        **extent,
    )
    for number in range(math.ceil(expected / page)):
        target = folder / f"page-{number:04d}.geojson"
        # Paging needs a primary key; several small layers answer 400 to startIndex.
        paging = {"startIndex": number * page} if expected > page else {}
        url = f"{service}?{urllib.parse.urlencode({**base, **paging})}"
        if not target.exists():
            fetch(url, target)
        seen.update(feature["id"] for feature in read_page(target))
        files.append(describe(target))
        print(f"  {name}: {len(seen)}/{expected}", flush=True)
    return {
        "url": service,
        "layer": layer,
        "query": base,
        "expected": expected,
        "features": len(seen),
        "complete": len(seen) == expected,
        "files": files,
    }


def ana_layer(bounds: tuple) -> dict:
    folder = OUT / "ana_bho_50k"
    folder.mkdir(parents=True, exist_ok=True)
    where = dict(
        where="1=1",
        geometry=",".join(f"{v:.5f}" for v in bounds),
        geometryType="esriGeometryEnvelope",
        inSR=4674,
        spatialRel="esriSpatialRelIntersects",
        returnIdsOnly="true",
        f="json",
    )
    ids = sorted(
        json.loads(get_text(f"{ANA}/query?{urllib.parse.urlencode(where)}"))[
            "objectIds"
        ]
    )
    count, files = 0, []
    for number, start in enumerate(range(0, len(ids), 500)):
        target = folder / f"page-{number:04d}.geojson"
        body = dict(
            objectIds=",".join(map(str, ids[start : start + 500])),
            outFields="*",
            outSR=4674,
            f="geojson",
        )
        if not target.exists():
            fetch(f"{ANA}/query", target, urllib.parse.urlencode(body).encode())
        count += len(read_page(target))
        files.append(describe(target))
        print(f"  ana_bho_50k: {count}/{len(ids)}", flush=True)
    return {
        "url": ANA,
        "layer": "BHO2017_50K_TRECHODRENAGEM",
        "expected": len(ids),
        "features": count,
        "complete": count == len(ids),
        "files": files,
    }


def dem_tiles(state: shapely.Geometry) -> dict:
    folder = OUT / "dem"
    folder.mkdir(parents=True, exist_ok=True)
    x0, y0, x1, y1 = state.bounds
    names = [
        f"S{-lat:02d}W{-lon:03d}"
        for lat in range(math.floor(y0), math.ceil(y1))
        for lon in range(math.floor(x0), math.ceil(x1))
        if state.intersects(box(lon, lat, lon + 1, lat + 1))
    ]
    files = []
    for name in names:
        target = folder / f"{name}.hgt.gz"
        if not target.exists():
            fetch(f"{DEM}/{name[:3]}/{name}.hgt.gz", target)
        files.append(describe(target))
        print(f"  dem: {len(files)}/{len(names)}", flush=True)
    return {
        "url": DEM,
        "layer": "skadi",
        "expected": len(names),
        "features": len(files),
        "complete": len(files) == len(names),
        "files": files,
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    geometries = [
        shape(f["geometry"]) for f in json.loads(STATE.read_text("utf-8"))["features"]
    ]
    state = shapely.union_all(geometries)
    manifest_path = OUT / "manifest.json"
    manifest = (
        json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    )
    jobs = [("dem", lambda: dem_tiles(state))]
    jobs += [
        (n, lambda n=n, s=s, lyr=lyr, p=p: wfs_layer(n, s, lyr, p, state.bounds))
        for n, s, lyr, p in WFS_LAYERS
    ]
    jobs.insert(8, ("ana_bho_50k", lambda: ana_layer(state.bounds)))
    failed = []
    for name, job in jobs:
        if manifest.get(name, {}).get("complete"):
            continue
        print(f"{name} ...", flush=True)
        try:
            record = job()
        except Exception as error:  # record the gap and go on to the next layer
            record = {
                "complete": False,
                "error": f"{type(error).__name__}: {error}"[:500],
            }
        record["retrieved_at"] = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        manifest[name] = record
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8"
        )
        if not record["complete"]:
            failed.append(name)
        print(f"{name}: {'ok' if record['complete'] else 'INCOMPLETE'}", flush=True)
    print(f"done; incomplete: {failed or 'none'}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
