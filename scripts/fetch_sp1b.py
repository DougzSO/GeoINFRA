"""Download the SP-1b acquisition layers into an external data root.

The root is given by --root or GEOINFRA_DATA_ROOT and lies outside the
repository. One WFS page at a time is streamed to disk; existing pages are kept,
so a new run resumes an interrupted one. A layer whose files match its manifest is
not requested again, and a file that no longer matches stops the layer without
being overwritten. Each layer is checked against the count the service reports,
every geometry is inspected, and one manifest per layer is written under
manifests/sp1b/. ``--register`` checks the hashes and writes the register.
Heritage layers go under restricted/ and no position is printed or summarised.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import urllib.parse
from collections import Counter
from pathlib import Path

from fetch_sp1a import DATAGEO, IBGE, describe, fetch, get_text, read_page
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
ICMBIO = "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows"
# State rectangle used to cut the national layers (lon/lat, SIRGAS 2000).
SP_BBOX = "-53.2,-25.4,-44.1,-19.7,EPSG:4674"
NO_LICENCE = (
    "Licence not located. WFS capabilities: Fees and AccessConstraints NONE, which "
    "is not a licence. Internal evaluation only; no redistribution."
)
IBGE_TERMS = (
    "No named licence. Federal open data (Decree 8777/2016, art. 4); WFS "
    "capabilities: Fees and AccessConstraints NONE. Cite IBGE."
)
SERVICES = {
    DATAGEO: "DataGEO-SP (Sistema Ambiental Paulista)",
    IBGE: "IBGE geoservices",
    ICMBIO: "ICMBio through INDE",
}


# How far each set of terms goes. None of these classes grants publication here.
OPEN_DATA = "open-data declaration; attribution required"
PUBLIC_ACCESS = (
    "public consultation, no redistribution licence located; internal use only"
)
CONFLICTING = (
    "source page allows redistribution with citation; ICMBio open-data plan "
    "2021-2023 lists it as confidential; restricted until CECAV confirms"
)
DATAGEO_REVIEW = (
    "SEMIL note of 2017-11-09 states unrestricted consultation and use in GIS "
    "software; no redistribution licence located. Written confirmation not requested."
)
CANIE_REVIEW = (
    "CANIE page on gov.br allows passing on the files, publishing them and using "
    "them in commercial products with citation of CANIE; it warns of cartographic "
    "imprecision and pending field validation. The 2021-2023 open-data plan marks "
    "the database as not open and with confidential content."
)


def layer(folder, service, name, producer, scale, terms, limits, **extra):
    return dict(
        folder=folder,
        service=service,
        layer=name,
        producer=producer,
        scale=scale,
        terms=terms,
        limitations=limits,
        **extra,
    )


LAYERS = {
    "datageo_rede-drenagem-cpla_sp_2013": layer(
        "raw/sp/hydrology/datageo",
        DATAGEO,
        "datageo:REDE_DRENAGEM_CPLA_2013_LN",
        "CPLA / Sistema Ambiental Paulista",
        "not stated in the layer; SEMIL announces a 1:50,000 base, match unconfirmed",
        NO_LICENCE,
        "No river width, order or regime attributes; APP width cannot be derived.",
        terms_class=PUBLIC_ACCESS,
        review=DATAGEO_REVIEW,
        year=2013,
    ),
    "ana_hidrografia-datageo_sp_2013": layer(
        "raw/sp/hydrology/ana",
        DATAGEO,
        "datageo:HIDROGRAFIA_ESP_ANA_2013_LN",
        "ANA, redistributed by DataGEO-SP",
        "not stated",
        NO_LICENCE,
        "Attributes are name and domain only.",
        terms_class=PUBLIC_ACCESS,
        review=DATAGEO_REVIEW,
        year=2013,
    ),
    "ibge_bc250-barragem_sp_2025": layer(
        "raw/sp/hydrology/ibge",
        IBGE,
        "CCAR:BC250_2025_hid_barragem_l",
        "IBGE",
        "1:250,000",
        IBGE_TERMS,
        "Generalised to 1:250,000.",
        cut=True,
        terms_class=OPEN_DATA,
        year=2025,
    ),
    "ibge_bc250-canal_sp_2025": layer(
        "raw/sp/hydrology/ibge",
        IBGE,
        "CCAR:BC250_2025_hid_canal_l",
        "IBGE",
        "1:250,000",
        IBGE_TERMS,
        "Generalised to 1:250,000.",
        cut=True,
        terms_class=OPEN_DATA,
        year=2025,
    ),
    "ibge_bc250-terreno-inundavel_sp_2025": layer(
        "raw/sp/hydrology/ibge",
        IBGE,
        "CCAR:BC250_2025_hid_terreno_sujeito_inundacao_a",
        "IBGE",
        "1:250,000",
        IBGE_TERMS,
        "Not a flood hazard map.",
        cut=True,
        terms_class=OPEN_DATA,
        year=2025,
    ),
    "ibge_cobertura-uso-terra_sp_2020": layer(
        "raw/sp/land_cover",
        IBGE,
        "CREN:Cobertura_uso_terra_2020_SP_serie_revisada",
        "IBGE",
        "statistical grid cells; see the validation block",
        IBGE_TERMS,
        "One dominant class per cell; not a parcel or field map.",
        sort="id",  # the service rejects paging without a sort key
        terms_class=OPEN_DATA,
        year=2020,
    ),
    "icmbio_canie-cavidades_sp_2026-05": layer(
        "restricted/sp/heritage",
        ICMBIO,
        "ICMBio:canie_052026_p",
        "ICMBio / CECAV",
        "points with a validation level",
        "Terms not located. WFS capabilities: Fees and AccessConstraints NONE. "
        "Internal use only.",
        "Point records; no influence area. Absence does not mean absence of caves.",
        cut=True,
        sensitive=True,
        terms_class=CONFLICTING,
        review=CANIE_REVIEW,
        year=2026,
    ),
}


def inspect(features: list, types: Counter, totals: Counter, bounds: list) -> None:
    for feature in features:
        if not feature.get("geometry"):
            totals["empty"] += 1
            continue
        geometry = shape(feature["geometry"])
        types[geometry.geom_type] += 1
        totals["invalid"] += not geometry.is_valid
        x0, y0, x1, y1 = geometry.bounds
        bounds[:] = [
            min(bounds[0], x0),
            min(bounds[1], y0),
            max(bounds[2], x1),
            max(bounds[3], y1),
        ]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest_path(root: Path, key: str) -> Path:
    return root / "manifests/sp1b" / f"{key}.json"


def verify(root: Path, manifest: dict) -> tuple[list[str], list[str]]:
    """Names of manifest files that are missing and that changed on disk."""
    missing, changed = [], []
    for item in manifest["files"]:
        path = root / manifest["directory"] / item["name"]
        if not path.exists():
            missing.append(item["name"])
        elif sha256(path) != item["sha256"]:
            changed.append(item["name"])
    return missing, changed


def acquire(root: Path, key: str, spec: dict, page: int) -> dict:
    folder = root / spec["folder"] / key
    if folder.resolve().is_relative_to(ROOT):
        raise ValueError("the target folder is inside the repository")
    known: dict = {}
    if manifest_path(root, key).exists():
        previous = json.loads(manifest_path(root, key).read_text("utf-8"))
        missing, changed = verify(root, previous)
        if changed:
            raise ValueError(f"files differ from the manifest: {changed}")
        if previous["complete"] and not missing:
            return previous
        known = {item["name"]: item["sha256"] for item in previous["files"]}
    folder.mkdir(parents=True, exist_ok=True)
    cut = {"bbox": SP_BBOX} if spec.get("cut") else {}
    base = dict(
        service="WFS",
        request="GetFeature",
        srsName="EPSG:4674",
        **cut,
    )
    hits = dict(base, version="1.1.0", typeName=spec["layer"], resultType="hits")
    answer = get_text(f"{spec['service']}?{urllib.parse.urlencode(hits)}")
    expected = int(re.search(r'numberOf(?:Features|Matched)="(\d+)"', answer).group(1))
    query = dict(
        base,
        version="2.0.0",
        typeNames=spec["layer"],
        outputFormat="application/json",
        count=page,
    )
    if "sort" in spec:
        query["sortBy"] = spec["sort"]
    seen, files, types, totals = set(), [], Counter(), Counter()
    bounds = [180.0, 90.0, -180.0, -90.0]
    fields: set = set()
    for number in range(math.ceil(expected / page)):
        target = folder / f"{key}_p{number:04d}.geojson"
        paging = {"startIndex": number * page} if expected > page else {}
        if not target.exists():
            url = f"{spec['service']}?{urllib.parse.urlencode({**query, **paging})}"
            fetch(url, target)
        if known.get(target.name, sha256(target)) != sha256(target):
            raise ValueError(f"{target.name} no longer matches the earlier download")
        features = read_page(target)
        seen.update(feature["id"] for feature in features)
        for feature in features[:1]:
            fields.update(feature["properties"])
        inspect(features, types, totals, bounds)
        files.append(describe(target))
        print(f"  {key}: {len(seen)}/{expected}", flush=True)
    record = dict(
        source_id=key,
        producer=spec["producer"],
        distributor=SERVICES[spec["service"]],
        url=spec["service"],
        layer=spec["layer"],
        query=query,
        retrieved_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        license_or_terms=spec["terms"],
        format="GeoJSON pages",
        crs="EPSG:4674 (requested from the service)",
        coverage="Sao Paulo state rectangle" if cut else "Sao Paulo (layer as served)",
        scale_or_resolution=spec["scale"],
        limitations=spec["limitations"],
        sensitivity="restricted" if spec.get("sensitive") else "ordinary",
        directory=folder.relative_to(root).as_posix(),
        expected=expected,
        features=len(seen),
        complete=len(seen) == expected,
        bytes=sum(item["bytes"] for item in files),
        validation=dict(
            geometry_types=dict(types),
            invalid_geometries=totals["invalid"],
            empty_geometries=totals["empty"],
            extent_lonlat=None
            if spec.get("sensitive")
            else [round(v, 4) for v in bounds],
            fields=sorted(fields),
        ),
        files=files,
    )
    target = manifest_path(root, key)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2, ensure_ascii=False), "utf-8")
    return record


def register(root: Path, table: Path) -> list[dict]:
    """One row per manifest, after checking every file against its hash."""
    rows = []
    for key, spec in LAYERS.items():
        path = manifest_path(root, key)
        if not path.exists():
            continue
        m = json.loads(path.read_text("utf-8"))
        missing, changed = verify(root, m)
        if missing or changed:
            raise ValueError(f"{key}: missing {missing}, changed {changed}")
        joined = "".join(item["sha256"] for item in m["files"])
        rows.append(
            {
                "source_id": key,
                "producer": m["producer"],
                "distributor": m["distributor"],
                "service_url": m["url"],
                "layer": m["layer"],
                "reference_year": spec["year"],
                "retrieved_at_utc": m["retrieved_at"],
                "terms_class": spec["terms_class"],
                "license_or_terms": m["license_or_terms"],
                "terms_review_2026_12_14": spec.get("review", ""),
                "integrity_check": "passed",
                "content_validation": "not done",
                "internal_use": "yes",
                "redistribution_release": "not released",
                "format": m["format"],
                "crs": m["crs"],
                "coverage": m["coverage"],
                "scale_or_resolution": m["scale_or_resolution"],
                "features": m["features"],
                "expected": m["expected"],
                "invalid_geometries": m["validation"]["invalid_geometries"],
                "bytes": m["bytes"],
                "files": len(m["files"]),
                "sha256_of_file_hashes": hashlib.sha256(joined.encode()).hexdigest(),
                "manifest_sha256": sha256(path),
                "sensitivity": m["sensitivity"],
                "limitations": m["limitations"],
                "directory": m["directory"],
            }
        )
    if rows:
        with table.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=os.environ.get("GEOINFRA_DATA_ROOT"))
    parser.add_argument("--only", nargs="*", choices=list(LAYERS))
    parser.add_argument("--page", type=int, default=5000)
    parser.add_argument("--register", type=Path, help="write the register and exit")
    args = parser.parse_args(argv)
    if not args.root:
        parser.error("set --root or GEOINFRA_DATA_ROOT")
    root = Path(args.root).resolve()
    if root.is_relative_to(ROOT):
        parser.error("the data root must lie outside the repository")
    if args.register:
        print(f"{len(register(root, args.register))} layers verified")
        return 0
    root.mkdir(parents=True, exist_ok=True)
    failed = []
    for key in args.only or LAYERS:
        if shutil.disk_usage(root).free < 20e9:
            raise SystemExit("less than 20 GB free on the data drive")
        print(f"{key} ...", flush=True)
        try:
            record = acquire(root, key, LAYERS[key], args.page)
        except Exception as error:  # record the gap and go on to the next layer
            print(f"{key}: FAILED {type(error).__name__}: {error}"[:600], flush=True)
            failed.append(key)
            continue
        print(
            f"{key}: {'ok' if record['complete'] else 'INCOMPLETE'} "
            f"{record['features']}/{record['expected']} {record['bytes']} bytes",
            flush=True,
        )
        if not record["complete"]:
            failed.append(key)
    print(f"done; incomplete: {failed or 'none'}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
