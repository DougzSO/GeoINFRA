"""Validate the 14 downloaded SP-1A layers and write their register.

Read only on data/raw. Writes layer_register.csv, ti_reconciliation.csv,
validation.json and a copy of the raw manifest to data/networks/pilot_sp/sp1a/.
"""

from __future__ import annotations

import collections
import csv
import gzip
import hashlib
import json
import math
import shutil
import unicodedata
from pathlib import Path

import numpy as np
import shapely
from build_sp1a_grid import RAW, SITE, TRACKED, project
from shapely.geometry import box, shape

IBGE_PAGE = "https://geoservicos.ibge.gov.br/geoserver/ows"
DATAGEO_PAGE = "https://datageo.ambiente.sp.gov.br/"
IBGE_TERMS = (
    "not verified; service capabilities state Fees NONE / AccessConstraints NONE"
)
DATAGEO_TERMS = IBGE_TERMS

# layer_id: source_id, title, institution, source page, reference date, terms,
# relevant fields, known limitations, purpose, sensitivity
LAYERS = {
    "dem": (
        "terrain-tiles-srtm",
        "Terrain Tiles, skadi HGT (SRTM and other sources)",
        "AWS Open Data / Tilezen",
        "https://registry.opendata.aws/terrain-tiles/",
        "composite; SRTM acquired 2000",
        "attribution required (tilezen/joerd attribution.md)",
        "elevation (m), 1 arc second, int16, void -32768",
        "Composite surface model, not bare earth; accuracy not assessed",
        "slope and elevation",
        "no",
    ),
    "ibge_ti": (
        "ibge-geoservicos-wfs",
        "Indigenous lands (CGMAT qg_2022_610)",
        "IBGE (limits from FUNAI)",
        IBGE_PAGE,
        "2022 census base",
        IBGE_TERMS,
        "nm_ti, cd_funai, fase",
        "Census snapshot; lands under study may be absent",
        "territorial constraint",
        "no",
    ),
    "ibge_quilombola": (
        "ibge-geoservicos-wfs",
        "Quilombola territories (CGMAT qg_2022_620)",
        "IBGE (limits from INCRA)",
        IBGE_PAGE,
        "2022 census base",
        IBGE_TERMS,
        "nm_tq, status",
        "Untitled or unmapped communities absent",
        "territorial constraint",
        "no",
    ),
    "ibge_rail": (
        "ibge-geoservicos-wfs",
        "Railway segments (BC250 2023)",
        "IBGE",
        IBGE_PAGE,
        "2023",
        IBGE_TERMS,
        "operacional, situacaofisica, bitola",
        "1:250,000; right-of-way width and availability unknown",
        "crossings and co-location",
        "no",
    ),
    "ibge_water": (
        "ibge-geoservicos-wfs",
        "Water bodies (BC250 2025)",
        "IBGE",
        IBGE_PAGE,
        "2025",
        IBGE_TERMS,
        "tipomassadagua, regime",
        "1:250,000; small bodies absent",
        "crossing constraint",
        "no",
    ),
    "ibge_urban": (
        "ibge-geoservicos-wfs",
        "Urbanised areas 2022 (AU_2026)",
        "IBGE",
        IBGE_PAGE,
        "imagery 2022",
        IBGE_TERMS,
        "Densidade, Tipo",
        "Imagery mapping; no population count or safety distance",
        "populated-area avoidance",
        "no",
    ),
    "ibge_road": (
        "ibge-geoservicos-wfs",
        "Road segments (BC250 2023)",
        "IBGE",
        IBGE_PAGE,
        "2023",
        IBGE_TERMS,
        "tipovia, jurisdicao, nrfaixas",
        "1:250,000; right-of-way width unknown",
        "crossings and co-location",
        "no",
    ),
    "ibge_river": (
        "ibge-geoservicos-wfs",
        "Drainage segments (BC250 2023)",
        "IBGE",
        IBGE_PAGE,
        "2023",
        IBGE_TERMS,
        "regime, larguramedia, navegavel",
        "1:250,000; no flow; width mostly unusable",
        "crossing detection",
        "no",
    ),
    "ana_bho_50k": (
        "ana-metadados",
        "Ottocoded hydrographic base BHO 2017 50K, reaches",
        "ANA",
        "https://metadados.snirh.gov.br/",
        "bho_2017_v_01_05_50k of 2018-06-22 (feature attribute)",
        "not verified; service copyright text: ANA",
        "NUSTRAHLER, NUORDEMCDA, COTRECHO, DEDOMINIAL",
        "Fewer reaches than IBGE; some reaches without Strahler order",
        "crossing size class",
        "no",
    ),
    "datageo_cavidades": (
        "datageo-sp-wfs",
        "Natural cavities, CECAV (pre-2015)",
        "ICMBio/CECAV via DataGEO-SP",
        DATAGEO_PAGE,
        "before 2015 (layer title)",
        DATAGEO_TERMS,
        "Nome, Litologia, Situacao",
        "Old compilation; incomplete; no influence area",
        "heritage screening",
        "yes: locations not published",
    ),
    "datageo_sitios": (
        "datageo-sp-wfs",
        "Geological and palaeontological sites (layer named SitiosArqueologicos)",
        "DataGEO-SP",
        DATAGEO_PAGE,
        "not informed",
        DATAGEO_TERMS,
        "Codigo, Nome, Poligono",
        "NOT archaeological sites despite the layer name; 15 points",
        "geoheritage screening",
        "yes: locations not published",
    ),
    "datageo_terras_indigenas": (
        "datageo-sp-wfs",
        "Indigenous lands in Sao Paulo (FUNAI)",
        "FUNAI via DataGEO-SP",
        DATAGEO_PAGE,
        "not informed",
        DATAGEO_TERMS,
        "Nome, Fase, Tipo",
        "Reference date unknown",
        "territorial constraint (cross-check)",
        "no",
    ),
    "datageo_escorregamento": (
        "datageo-sp-wfs",
        "Landslide risk areas, IG mapping 2014",
        "Instituto Geologico (SP) via DataGEO-SP",
        DATAGEO_PAGE,
        "layer 2014; area attribute Ano varies",
        DATAGEO_TERMS,
        "Risco, Municipio, Ano",
        "Mapped urban risk areas only; NOT a regional susceptibility map",
        "local geotechnical warning",
        "no",
    ),
    "datageo_inventario_florestal_2020": (
        "datageo-sp-wfs",
        "Forest Inventory 2020, native vegetation",
        "Instituto de Pesquisas Ambientais (SP) via DataGEO-SP",
        DATAGEO_PAGE,
        "2020",
        DATAGEO_TERMS,
        "FITOFISION (11 classes), IBGE (code), AREAHA",
        "Native vegetation only; no crops, pasture or planted forest; "
        "no successional stage",
        "native vegetation resistance and permitting",
        "no",
    ),
}


def combined_hash(files: list) -> str:
    joined = "".join(f["sha256"] for f in files)
    return hashlib.sha256(joined.encode()).hexdigest()


def verify_files(layer: str, record: dict) -> int:
    for item in record["files"]:
        digest = hashlib.sha256()
        with (RAW / layer / item["name"]).open("rb") as handle:
            while block := handle.read(1 << 20):
                digest.update(block)
        if digest.hexdigest() != item["sha256"]:
            raise ValueError(f"{layer}/{item['name']} differs from the manifest")
    return len(record["files"])


def check_vector(layer: str, state) -> dict:
    ids: set = set()
    shapes: set = set()
    types: collections.Counter = collections.Counter()
    reasons: collections.Counter = collections.Counter()
    fields: set = set()
    crs: set = set()
    features = empty = invalid = duplicates = in_state = 0
    bounds = np.array([np.inf, np.inf, -np.inf, -np.inf])
    shapely.prepare(state)
    for path in sorted((RAW / layer).glob("page-*.geojson")):
        page = json.loads(path.read_text("utf-8"))
        crs.add(page.get("crs", {}).get("properties", {}).get("name", "not declared"))
        geometries = []
        for number, feature in enumerate(page["features"]):
            features += 1
            ids.add(feature.get("id", f"{path.name}:{number}"))
            fields.update(feature["properties"])
            if feature["geometry"] is None:
                empty += 1
                continue
            geometries.append(shape(feature["geometry"]))
        geometries = np.array(geometries, dtype=object)
        if not len(geometries):
            continue
        types.update(g.geom_type for g in geometries)
        empty += int(shapely.is_empty(geometries).sum())
        bad = geometries[~shapely.is_valid(geometries)]
        invalid += len(bad)
        reasons.update(r.split("[")[0] for r in shapely.is_valid_reason(bad))
        for wkb in shapely.to_wkb(geometries):
            key = hashlib.sha1(wkb).digest()
            duplicates += key in shapes
            shapes.add(key)
        in_state += int(shapely.intersects(state, geometries).sum())
        limits = shapely.total_bounds(geometries)
        bounds[:2] = np.minimum(bounds[:2], limits[:2])
        bounds[2:] = np.maximum(bounds[2:], limits[2:])
    return {
        "features": features,
        "unique_ids": len(ids),
        "geometry_types": dict(types),
        "empty_or_null_geometries": empty,
        "invalid_geometries": invalid,
        "invalid_reasons": dict(reasons),
        "duplicate_geometries": duplicates,
        "features_intersecting_state": in_state,
        "bounds_lonlat": [round(float(v), 5) for v in bounds],
        "declared_crs": sorted(crs),
        "fields": sorted(fields),
    }


def check_dem(state) -> dict:
    edges, voids, low, high, names = {}, 0, 32767, -32768, []
    for path in sorted((RAW / "dem").glob("*.hgt.gz")):
        raw = np.frombuffer(gzip.decompress(path.read_bytes()), ">i2")
        if raw.size != 3601 * 3601:
            raise ValueError(f"{path.name}: unexpected size")
        tile = raw.reshape(3601, 3601)
        lat, lon = -int(path.name[1:3]), -int(path.name[4:7])
        names.append((lat, lon))
        valid = tile[tile > -32768]
        voids += int(tile.size - valid.size)
        low, high = min(low, int(valid.min())), max(high, int(valid.max()))
        edges[lat, lon] = [e.copy() for e in (tile[0], tile[-1], tile[:, 0])]
        edges[lat, lon].append(tile[:, -1].copy())
    pairs = different = 0
    for (lat, lon), (north, _, _, east) in edges.items():
        if (lat + 1, lon) in edges:  # north edge equals south edge of the tile above
            pairs += 1
            different += int((north != edges[lat + 1, lon][1]).sum())
        if (lat, lon + 1) in edges:
            pairs += 1
            different += int((east != edges[lat, lon + 1][2]).sum())
    cover = shapely.union_all([box(lon, lat, lon + 1, lat + 1) for lat, lon in names])
    return {
        "tiles": len(names),
        "resolution": "1 arc second (about 30 m)",
        "unit": "metre",
        "nodata": -32768,
        "void_samples": voids,
        "min_m": low,
        "max_m": high,
        "adjacent_tile_pairs": pairs,
        "shared_edge_samples_that_differ": different,
        "overlap": "one shared row or column between neighbours, dropped on reading",
        "state_area_without_tile_deg2": float(state.difference(cover).area),
        "declared_crs": ["EPSG:4326 (HGT convention)"],
    }


def normal(name: str) -> str:
    text = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore")
    return " ".join(text.decode().lower().split())


def load_lands(layer: str, name_key: str, phase_key: str) -> list:
    out = []
    for path in sorted((RAW / layer).glob("page-*.geojson")):
        for feature in json.loads(path.read_text("utf-8"))["features"]:
            geometry = shapely.make_valid(project(shape(feature["geometry"])))
            properties = feature["properties"]
            out.append(
                (feature["id"], properties[name_key], properties[phase_key], geometry)
            )
    return out


def reconcile_lands(state) -> tuple[list, dict]:
    """Match the two indigenous land layers by overlap; nothing is merged."""
    state_m = project(state)
    ibge = load_lands("ibge_ti", "nm_ti", "fase")
    other = load_lands("datageo_terras_indigenas", "Nome", "Fase")
    inside = lambda g: g.intersection(state_m).area / 1e6  # noqa: E731
    matched: set = set()
    rows = []
    pairs = []
    for i, (_, _, _, a) in enumerate(ibge):
        for j, (_, _, _, b) in enumerate(other):
            common = a.intersection(b).area
            if common > 0:
                pairs.append((common / a.union(b).area, i, j))
    best: dict = {}
    for iou, i, j in sorted(pairs, reverse=True):
        if i not in best and j not in matched:
            best[i] = (j, iou)
            matched.add(j)
    for i, (identifier, name, phase, geometry) in enumerate(ibge):
        row = {
            "ibge_feature_id": identifier,
            "ibge_name": name,
            "ibge_phase": phase,
            "ibge_area_km2": round(geometry.area / 1e6, 2),
            "ibge_area_in_sp_km2": round(inside(geometry), 2),
        }
        if i in best:
            j, iou = best[i]
            d_id, d_name, d_phase, d_geometry = other[j]
            status = "equivalent_iou_ge_0.90" if iou >= 0.9 else "boundary_divergence"
            row |= {
                "datageo_feature_id": d_id,
                "datageo_name": d_name,
                "datageo_phase": d_phase,
                "datageo_area_km2": round(d_geometry.area / 1e6, 2),
                "iou": round(iou, 3),
                "name_match": normal(name) == normal(d_name),
                "status": status,
            }
        else:
            where = "in_sp" if row["ibge_area_in_sp_km2"] >= 0.01 else "outside_sp"
            row["status"] = f"only_ibge_{where}"
        rows.append(row)
    for j, (identifier, name, phase, geometry) in enumerate(other):
        if j not in matched:
            rows.append(
                {
                    "datageo_feature_id": identifier,
                    "datageo_name": name,
                    "datageo_phase": phase,
                    "datageo_area_km2": round(geometry.area / 1e6, 2),
                    "status": "only_datageo",
                }
            )
    summary = collections.Counter(r["status"] for r in rows)
    return rows, {
        "ibge_features": len(ibge),
        "datageo_features": len(other),
        "status": dict(summary),
        "overlapping_pairs": len(pairs),
        "matching_rule": "greedy one-to-one by intersection over union",
    }


def write_csv(path: Path, rows: list) -> None:
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    TRACKED.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((RAW / "manifest.json").read_text("utf-8"))
    state = shapely.union_all(
        [
            shape(f["geometry"])
            for f in json.loads((SITE / "state.geojson").read_text("utf-8"))["features"]
        ]
    )
    if set(manifest) != set(LAYERS):
        raise ValueError("manifest and register describe different layers")
    validation, register = {}, []
    for layer, meta in LAYERS.items():
        record = manifest[layer]
        files = verify_files(layer, record)
        result = check_dem(state) if layer == "dem" else check_vector(layer, state)
        count = result["tiles"] if layer == "dem" else result["features"]
        result |= {
            "files_hash_verified": files,
            "service_count": record["expected"],
            "count_matches_service": count == record["expected"],
        }
        validation[layer] = result
        (source, title, institution, page, date, terms, fields, limits, use, secret) = (
            meta
        )
        extent = result.get("bounds_lonlat")
        if extent and secret.startswith("yes"):  # never reveal extreme locations
            extent = [math.floor(v) for v in extent[:2]]
            extent += [math.ceil(v) for v in result["bounds_lonlat"][2:]]
            result["bounds_lonlat"] = extent
        query = record.get("query", {})
        register.append(
            {
                "source_id": source,
                "layer_id": f"sp1a.{layer}",
                "title": title,
                "institution": institution,
                "source_page": page,
                "endpoint": record["url"],
                "service_layer": record["layer"],
                "spatial_filter": query.get("bbox", "none"),
                "retrieved_at_utc": record["retrieved_at"],
                "reference_date": date,
                "license_or_terms": terms,
                "format": "HGT gzip" if layer == "dem" else "GeoJSON pages",
                "source_crs": "EPSG:4326" if layer == "dem" else "EPSG:4674",
                "processing_crs": "SIRGAS 2000 Lambert conformal (grid_manifest.json)",
                "service_count": record["expected"],
                "downloaded_count": count,
                "count_matches": count == record["expected"],
                "bytes": sum(f["bytes"] for f in record["files"]),
                "files": files,
                "sha256_of_file_hashes": combined_hash(record["files"]),
                "geometry_types": ";".join(result.get("geometry_types", {}))
                or "raster",
                "invalid_geometries": result.get("invalid_geometries", ""),
                "extent_lonlat": " ".join(map(str, extent)) if extent else "tiles",
                "relevant_fields": fields,
                "limitations": limits,
                "purpose": use,
                "sensitive": secret,
            }
        )
        print(f"{layer}: {count} ok={count == record['expected']}", flush=True)
    rows, lands = reconcile_lands(state)
    validation["indigenous_lands_reconciliation"] = lands
    write_csv(TRACKED / "layer_register.csv", register)
    write_csv(TRACKED / "ti_reconciliation.csv", rows)
    (TRACKED / "validation.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False) + "\n", "utf-8"
    )
    shutil.copyfile(RAW / "manifest.json", TRACKED / "raw_manifest.json")
    print(json.dumps(lands, ensure_ascii=False))


if __name__ == "__main__":
    main()
