"""HYPOTHETICAL corridors for the Espírito Santo pilot (Lotes 8B and 8C).

Reads local snapshots only. Outputs are screening alternatives: not built,
authorised, operating or validated infrastructure, and carry no cost estimate.
The criteria, groups and exploratory weights live in ``parameters.json``.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import tempfile
import zipfile
from collections.abc import Iterator
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyogrio
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon

from geoinfra.arcgis_snapshot import read_features
from geoinfra.least_cost import least_cost_paths
from geoinfra.parameters import (
    EngineSettings,
    default_value,
    engine_settings,
    load_configuration,
)
from geoinfra.paths import data_path
from geoinfra.screening import classify

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "networks" / "pilot_es_hypothetical"
INTERIM = ROOT / "data" / "interim" / "pilot_es"
IPR = data_path("data/raw/ipr_ccus/2026-12-13")
L8B = data_path("data/raw/lote8b/layers")
L8C = data_path("data/raw/lote8c/layers")
LAYER_CRS = "EPSG:4674"

LAND_USE = {
    "Mata Nativa": "vegetacao_nativa",
    "Mata Nativa em Estágio Inicial de Regeneração": "vegetacao_inicial",
    "Restinga": "restinga_campo",
    "Campo Rupestre/Altitude": "restinga_campo",
    "Mangue": "mangue",
    "Brejo": "brejo",
    "Massa D'Água": "massa_dagua",
    "Área Edificada": "urbana_outras",
    "Afloramento Rochoso": "afloramento",
}
MINING_CONCESSION = (
    "CONCESSÃO DE LAVRA",
    "LICENCIAMENTO",
    "LAVRA GARIMPEIRA",
    "REGISTRO DE EXTRAÇÃO",
)


def esri_polygon(rings: list) -> shapely.Geometry:
    """Even-odd union of Esri rings (holes and islands)."""
    geometry: shapely.Geometry = Polygon()
    for ring in rings:
        geometry = geometry.symmetric_difference(shapely.make_valid(Polygon(ring)))
    return geometry


def fix_text(value: object) -> str:
    """CNUC attributes are UTF-8 truncated by the DBF; decode what survives."""
    return str(value).encode("latin-1", "replace").decode("utf-8", "replace")


def read_cnuc(crs: str) -> gpd.GeoDataFrame:
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(L8B / "cnuc_2025_08.zip") as archive:
            for suffix in ("shp", "shx", "dbf", "prj"):
                name = f"cnuc_2025_08.{suffix}"
                (Path(folder) / name).write_bytes(archive.read(name))
        (Path(folder) / "cnuc_2025_08.cpg").write_text("ISO-8859-1", encoding="ascii")
        frame = gpd.read_file(Path(folder) / "cnuc_2025_08.shp")
    for column in ("categoria", "grupo", "nome_uc"):
        frame[column] = frame[column].map(fix_text)
    return frame.to_crs(crs)


def read_geojson(name: str, crs: str) -> gpd.GeoDataFrame:
    frame = gpd.read_file(L8B / name)
    return frame.set_crs(LAYER_CRS, allow_override=True).to_crs(crs)


def zipped_layer(name: str) -> str:
    path = L8C / f"{name}.zip"
    with zipfile.ZipFile(path) as archive:
        member = next(n for n in archive.namelist() if n.endswith(".shp"))
    return f"/vsizip/{path.resolve().as_posix()}/{member}"


def read_zip(
    name: str, columns: list[str] | None = None, encoding: str = "utf-8"
) -> gpd.GeoDataFrame:
    """GeoBases-ES shapefiles, mostly UTF-8 and SIRGAS 2000 / UTM 24S."""
    return pyogrio.read_dataframe(
        zipped_layer(name), columns=columns, encoding=encoding
    )


def land_use_pages(size: int = 40_000) -> Iterator[gpd.GeoDataFrame]:
    """IJSN land use has more than half a million polygons; read it in pages."""
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(L8C / "ijsn_uso_solo_2019.zip") as archive:
            stems = [
                n
                for n in archive.namelist()
                if n.split(".")[-1] in ("shp", "shx", "dbf")
            ]
            for name in stems:
                archive.extract(name, folder)
        path = next(Path(folder).glob("*.shp"))
        total = pyogrio.read_info(path, force_feature_count=True)["features"]
        for start in range(0, total, size):
            yield pyogrio.read_dataframe(
                path,
                columns=["classe"],
                skip_features=start,
                max_features=size,
                encoding="utf-8",
            )


class Grid:
    def __init__(self, bounds: tuple[float, float, float, float], cell: float):
        self.cell = cell
        self.x0, self.y0 = bounds[0], bounds[3]
        self.cols = int(np.ceil((bounds[2] - bounds[0]) / cell))
        self.rows = int(np.ceil((bounds[3] - bounds[1]) / cell))
        self.shape = (self.rows, self.cols)
        self.x = self.x0 + (np.arange(self.cols) + 0.5) * cell
        self.y = self.y0 - (np.arange(self.rows) + 0.5) * cell
        self._land: np.ndarray | None = None
        self._tree: shapely.STRtree | None = None

    def index(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        col = np.floor((x - self.x0) / self.cell).astype(int)
        row = np.floor((self.y0 - y) / self.cell).astype(int)
        keep = (row >= 0) & (row < self.rows) & (col >= 0) & (col < self.cols)
        return row[keep], col[keep]

    def lines(self, geometries) -> np.ndarray:
        mask = np.zeros(self.shape, bool)
        dense = shapely.segmentize(np.asarray(geometries, dtype=object), self.cell / 4)
        xy = shapely.get_coordinates(dense)
        if len(xy):
            mask[self.index(xy[:, 0], xy[:, 1])] = True
        return mask

    def set_land(self, land: np.ndarray) -> None:
        self._land = np.flatnonzero(land.ravel())
        rows, cols = np.divmod(self._land, self.cols)
        self._tree = shapely.STRtree(shapely.points(self.x[cols], self.y[rows]))

    def centres(self, geometries) -> np.ndarray:
        """Land cells whose centre lies in any geometry."""
        mask = np.zeros(self.shape, bool)
        geometries = np.asarray(geometries, dtype=object)
        if len(geometries):
            hits = self._tree.query(geometries, predicate="intersects")[1]
            mask.ravel()[self._land[np.unique(hits)]] = True
        return mask

    def touched(self, geometries) -> np.ndarray:
        """Centres plus boundary cells: conservative, used for groups A and B."""
        geometries = [g for g in geometries if g is not None and not g.is_empty]
        return self.centres(geometries) | self.lines([g.boundary for g in geometries])


def slope_percent(grid: Grid, crs: str) -> np.ndarray:
    """Mean slope per cell from SRTM-derived 1 arcsec tiles averaged to ~120 m."""
    forward = Transformer.from_crs(LAYER_CRS, crs, always_xy=True)
    total = np.zeros(grid.rows * grid.cols)
    count = np.zeros_like(total)
    for path in sorted(L8B.glob("S*W*.hgt.gz")):
        lat, lon = -int(path.name[1:3]), -int(path.name[4:7])
        raw = np.frombuffer(gzip.decompress(path.read_bytes()), ">i2")
        dem = raw.reshape(3601, 3601)[:3600, :3600].astype(np.float32)
        dem[dem < -100] = 0  # bathymetry and voids are outside the onshore domain
        dem = dem.reshape(900, 4, 900, 4).mean(axis=(1, 3))
        step = 4 / 3600
        lats = lat + 1 - (np.arange(900) + 0.5) * step
        lons = lon + (np.arange(900) + 0.5) * step
        dz_row, dz_col = np.gradient(dem, step * 110_900)
        dz_col /= np.cos(np.radians(lats))[:, None] * (111_320 / 110_900)
        slope = 100 * np.hypot(dz_row, dz_col)
        lon2d, lat2d = np.meshgrid(lons, lats)
        x, y = forward.transform(lon2d, lat2d)
        col = np.floor((x - grid.x0) / grid.cell).astype(int)
        row = np.floor((grid.y0 - y) / grid.cell).astype(int)
        keep = (row >= 0) & (row < grid.rows) & (col >= 0) & (col < grid.cols)
        flat = row[keep] * grid.cols + col[keep]
        total += np.bincount(flat, weights=slope[keep], minlength=total.size)
        count += np.bincount(flat, minlength=total.size)
    if not count.any():
        raise FileNotFoundError(f"No elevation tiles in {L8B}")
    return (total / np.maximum(count, 1)).reshape(grid.shape)


def projector(crs: str):
    to_grid = Transformer.from_crs(LAYER_CRS, crs, always_xy=True).transform

    def project(geometry):
        return shapely.transform(geometry, to_grid, interleaved=False)

    return project


def vector_layers(crs: str) -> dict[str, shapely.Geometry]:
    """Exact geometries of the criteria that trigger a class, plus the state."""
    project = projector(crs)
    uc = read_cnuc(crs)
    rppn = uc.categoria.str.startswith("Reserva Particular")
    mona = uc.categoria.str.startswith(("Monumento", "Ref"))
    exclusion = (uc.grupo.str.startswith("Prote") & ~mona) | rppn
    indigenous = read_geojson("ibge_ti.geojson", crs)
    quilombola = [
        *read_geojson("ibge_quilombola.geojson", crs).geometry,
        *read_zip("incra_quilombolas_es_31984").geometry,
    ]
    mining = read_zip("anm_proc_minerarios_es_31984", ["fase"])
    concession = mining.fase.str.upper().str.contains(
        "|".join(MINING_CONCESSION)
    ) & ~mining.fase.str.upper().str.startswith("REQUERIMENTO")

    def union(geometries) -> shapely.Geometry:
        return shapely.union_all(shapely.make_valid(np.asarray(geometries, object)))

    # IEMA state units add to CNUC; the union keeps the more restrictive reading.
    iema = read_zip(
        "_2019_10_25_iema_ucs_estaduais", ["TIP_UNIDAD"], encoding="ISO-8859-1"
    )
    iema_exclusion = iema.TIP_UNIDAD.str.startswith(("Parque", "Reserva Biol", "Esta"))
    iema_mona = iema.TIP_UNIDAD.str.startswith(("Monumento", "Ref"))
    iema_apa = iema.TIP_UNIDAD.str.endswith("Ambiental")

    state = next(
        project(esri_polygon(f["geometry"]["rings"]))
        for f in read_features(IPR / "layer_0021")
        if f["attributes"]["Estado"] == "ES"
    )
    return {
        "state": state,
        "uc_exclusao": union([*uc[exclusion].geometry, *iema[iema_exclusion].geometry]),
        "uc_mona_rvs": union([*uc[mona].geometry, *iema[iema_mona].geometry]),
        "uc_apa": union(
            [
                *uc[uc.categoria.str.endswith("Ambiental")].geometry,
                *iema[iema_apa].geometry,
            ]
        ),
        "uc_uso_sustentavel": union(
            [
                *uc[
                    ~exclusion & ~mona & ~uc.categoria.str.endswith("Ambiental")
                ].geometry,
                *iema[~iema_exclusion & ~iema_mona & ~iema_apa].geometry,
            ]
        ),
        "zona_amortecimento": union(
            read_zip("zn_amortecimento_ucs_estaduais", ["oid"]).geometry
        ),
        "assentamento": union(
            read_zip("incra_assentamentos_es_31984", ["cd_sipra"]).geometry
        ),
        "terra_indigena": union(indigenous.geometry),
        "quilombola": union(quilombola),
        "mineracao_concessao": union(mining[concession].geometry),
    }


def build_classes(
    crs: str,
    cell: float,
    vectors: dict,
    settings: EngineSettings | None = None,
    interim: Path = INTERIM,
) -> tuple[Grid, dict, dict]:
    """Rasterise the criteria, or read them back for the same preparation.

    ``settings`` defaults to the historical ``parameters.json``. A preparation
    that differs from the reference one is cached under its own name.
    """
    if settings is None:
        settings = engine_settings(load_configuration(OUTPUT / "parameters.json"))
    cache = interim / f"classes_{int(cell)}{settings.cache_suffix()}.npz"
    grid = Grid(vectors["state"].bounds, cell)
    if cache.exists():
        stored = np.load(cache)
        classes = {k[2:]: stored[k] for k in stored.files if k.startswith("c_")}
        near = {k[2:]: stored[k] for k in stored.files if k.startswith("n_")}
        grid.set_land(classes.pop("dominio"))
        return grid, classes, near

    project = projector(crs)
    land = grid.lines([vectors["state"].boundary])
    xx, yy = np.meshgrid(grid.x, grid.y)
    shapely.prepare(vectors["state"])
    land |= shapely.contains_xy(vectors["state"], xx, yy)
    grid.set_land(land)

    classes: dict[str, np.ndarray] = {}
    for name in ("uc_exclusao", "uc_mona_rvs", "terra_indigena", "quilombola"):
        classes[name] = grid.touched(shapely.get_parts(vectors[name]))
    for name in (
        "uc_apa",
        "uc_uso_sustentavel",
        "mineracao_concessao",
        "zona_amortecimento",
        "assentamento",
    ):
        classes[name] = grid.centres(shapely.get_parts(vectors[name]))

    urban = read_geojson("ibge_urban.geojson", crs)
    dense = urban.Densidade == "Densa"
    classes["urbana_densa"] = grid.centres(urban[dense].geometry)
    classes["urbana_outras"] = grid.centres(urban[~dense].geometry)
    classes["massa_dagua"] = grid.touched(
        read_geojson("ibge_water.geojson", crs).geometry
    )

    used = {name: np.zeros(grid.shape, bool) for name in set(LAND_USE.values())}
    mapped = np.zeros(grid.shape, bool)
    for page in land_use_pages():
        mapped |= grid.centres(page.geometry)
        for label, name in LAND_USE.items():
            selected = page.geometry[page.classe == label]
            used[name] |= grid.centres(selected)
    for name, mask in used.items():
        classes[name] = classes.get(name, np.zeros(grid.shape, bool)) | mask
    classes["urbana_outras"] &= ~classes["urbana_densa"]
    classes["uso_desconhecido"] = land & ~mapped

    # Watercourse crossings: ANA BHO stream order plus IBGE drainage.
    drainage = read_zip("geoft_bho_trecho_drenagem_es", ["nustrahler"])
    order = drainage.nustrahler.fillna(0)
    ibge = grid.lines(read_geojson("ibge_river.geojson", crs).geometry)
    second, third = settings.strahler_orders
    major = grid.lines(drainage[order >= third].geometry)
    between = (order >= second) & (order < third)
    medium = grid.lines(drainage[between].geometry) & ~major
    lowest = grid.lines(drainage[order < second].geometry)
    minor = (ibge | lowest) & ~major & ~medium
    classes["travessia_maior"] = major
    classes["travessia_media"] = medium
    classes["travessia_menor"] = minor

    relief = read_zip("sgb_un_geologico_ambientais_es_epsg_31984", ["RELEVO"])
    text = relief.RELEVO.fillna("")
    classes["planicie"] = grid.centres(relief[text.str.startswith("Planície")].geometry)
    classes["escarpa"] = grid.centres(
        relief[text.str.startswith(("Escarpa", "Inselberg"))].geometry
    )
    classes["setor_risco"] = grid.touched(
        read_zip("cprm_setores_de_risco_es_epsg_31984", ["grau_risco"]).geometry
    )

    classes["entorno_ti_quilombola"] = grid.centres(
        shapely.buffer(
            shapely.get_parts(
                shapely.union(vectors["terra_indigena"], vectors["quilombola"])
            ),
            settings.heritage_buffer_km * 1000,
        )
    )

    # Point records mark their cell; no buffer radius is assumed.
    sites = read_zip("iphan_sitios_arq_area_epsg_31984", ["id_bem"])
    classes["sitio_arqueologico"] = grid.touched(sites.geometry) | grid.lines(
        read_zip("iphan_sitios_arq_ponto_epsg_31984", ["id_bem"]).geometry
    )
    caves = read_zip("_2020_01_icmbio_cecav_cavernas_es", ["Caverna"])
    classes["caverna"] = grid.lines(caves.to_crs(crs).geometry)

    slope = slope_percent(grid, crs)
    edges = [*settings.slope_limits_pct, np.inf]
    names = [
        "declividade_8_15",
        "declividade_15_30",
        "declividade_30_47",
        "declividade_25_45g",
        "declividade_45g",
    ]
    for name, low, high in zip(names, edges[:-1], edges[1:], strict=True):
        classes[name] = (slope >= low) & (slope < high)

    pipelines = [
        project(LineString(path))
        for layer in (366, 367)
        for f in read_features(IPR / f"layer_{layer:04d}")
        for path in f["geometry"]["paths"]
        if len(path) > 1
    ]
    roads = read_geojson("ibge_road.geojson", crs)
    rails = read_geojson("ibge_rail.geojson", crs)
    ways = [
        *roads[roads.situacaofisica != "Abandonada"].geometry,
        *rails[rails.situacaofisica != "Abandonada"].geometry,
    ]

    def corridor_mask(lines: list) -> np.ndarray:
        buffers = shapely.buffer(
            np.asarray(lines, dtype=object),
            settings.colocation_distance_m,
            quad_segs=2,
        )
        return grid.centres(buffers)

    near = {
        "colocation_pipeline": corridor_mask(pipelines),
        "colocation_road_rail": corridor_mask(ways),
    }
    for name in classes:
        classes[name] &= land
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        cache,
        c_dominio=land,
        **{f"c_{k}": v for k, v in classes.items()},
        **{f"n_{k}": v for k, v in near.items()},
    )
    return grid, classes, near


def resolve(scenarios: dict, name: str) -> dict:
    scenario = scenarios[name]
    if "extends" not in scenario:
        return scenario
    base = resolve(scenarios, scenario["extends"])
    merged = {**base, **scenario}
    merged["penalties"] = {**base["penalties"], **scenario.get("penalties", {})}
    return merged


def cost_surface(grid, classes, near, scenario, definitions) -> np.ndarray:
    cost = np.ones(grid.shape)
    blocked = [k for k, v in definitions.items() if v["group"] in scenario["block"]]
    for name, penalty in scenario["penalties"].items():
        if name not in blocked:
            cost += penalty * classes[name]
    factor = np.ones(grid.shape)
    for name, mask in near.items():
        factor[mask] = np.minimum(factor[mask], scenario.get(name, 1.0))
    cost *= factor
    for name in blocked:
        cost[classes[name]] = np.inf
    land = np.zeros(grid.rows * grid.cols, bool)
    land[grid._land] = True
    cost[~land.reshape(grid.shape)] = np.inf
    return cost


def free_start(
    cost: np.ndarray,
    start: tuple[int, int],
    cell: float,
    reach_m: float = default_value("regra.origem_bloqueada"),
):
    """Nearest passable cell within ``reach_m`` when the origin is blocked."""
    if np.isfinite(cost[start]):
        return start, 0.0
    reach = int(reach_m // cell)
    options = [
        (np.hypot(dr, dc) * cell / 1000, (start[0] + dr, start[1] + dc))
        for dr in range(-reach, reach + 1)
        for dc in range(-reach, reach + 1)
        if np.isfinite(cost[start[0] + dr, start[1] + dc])
    ]
    if not options:
        return start, 0.0
    distance, cell_index = min(options)
    return cell_index, round(float(distance), 2)


def route(parameters: dict, cell: float, vectors: dict) -> tuple[dict, Grid, dict]:
    crs = parameters["crs_grid"]
    project = projector(crs)
    settings = engine_settings(parameters)
    grid, classes, near = build_classes(crs, cell, vectors, settings)
    with (ROOT / "data/networks/pilot_es/assets.csv").open(encoding="utf-8") as stream:
        assets = {row["asset_id"]: row for row in csv.DictReader(stream)}

    def asset_cell(asset_id: str) -> tuple[int, int]:
        row = assets[asset_id]
        point = project(Point(float(row["longitude"]), float(row["latitude"])))
        rows, cols = grid.index(np.array([point.x]), np.array([point.y]))
        return int(rows[0]), int(cols[0])

    onshore = {
        f["attributes"]["FID"]: f["attributes"]["NOM_CAMPO"]
        for f in read_features(IPR / "layer_0520")
        if str(f["attributes"].get("NOM_BACIA") or "").upper().startswith("ESP")
        and str(f["attributes"].get("AMBIENTE") or "").upper().startswith("T")
    }
    field_of: dict[tuple[int, int], str] = {}
    for f in read_features(IPR / "layer_0520_geometry"):
        fid = f["attributes"]["FID"]
        if fid in onshore:
            polygon = project(esri_polygon(f["geometry"]["rings"]))
            for r, c in zip(*np.nonzero(grid.touched([polygon])), strict=True):
                field_of[int(r), int(c)] = f"{onshore[fid]} (FID {fid})"

    goals = {
        key: (
            list(field_of)
            if value.get("kind") == "onshore_fields"
            else [asset_cell(value["asset_id"])]
        )
        for key, value in parameters["destinations"].items()
    }
    results: dict[tuple[str, str, str], dict] = {}
    for scenario_id in parameters["scenarios"]:
        scenario = resolve(parameters["scenarios"], scenario_id)
        cost = cost_surface(grid, classes, near, scenario, parameters["classes"])
        for origin_id, origin in parameters["origins"].items():
            start, moved = free_start(
                cost,
                asset_cell(origin["asset_id"]),
                cell,
                settings.origin_reach_m,
            )
            found = least_cost_paths(cost, start, goals)
            for destination_id, result in found.items():
                key = (origin_id, destination_id, scenario_id)
                entry = {"origin_offset_km": moved, "line": None}
                destination = parameters["destinations"][destination_id]
                entry["destination_name"] = destination["name"]
                if result is not None:
                    weighted, path = result
                    r, c = np.array(path).T
                    entry["line"] = LineString(np.column_stack([grid.x[c], grid.y[r]]))
                    entry["resistance_index_km"] = round(weighted * cell / 1000, 1)
                    if destination.get("kind") == "onshore_fields":
                        entry["destination_name"] = field_of[path[-1]]
                results[key] = entry
    return results, grid, classes


def measure(line: LineString, grid: Grid, classes: dict, vectors: dict, parameters):
    """Kilometres per class along a line, sampled every 25 m, and exact triggers."""
    steps = max(int(line.length // 25), 1)
    offsets = (np.arange(steps) + 0.5) * (line.length / steps)
    xy = shapely.get_coordinates(shapely.line_interpolate_point(line, offsets))
    rows, cols = grid.index(xy[:, 0], xy[:, 1])
    unit = line.length / steps / 1000
    km = {name: float(mask[rows, cols].sum()) * unit for name, mask in classes.items()}
    exact = {
        name: line.intersection(vectors[name]).length / 1000
        for name, spec in parameters["classes"].items()
        if name in vectors
    }
    km.update(exact)  # polygons available as vectors are measured exactly
    metrics = {
        "length_km": line.length / 1000,
        "km_group_a": sum(
            km[k] for k, v in parameters["classes"].items() if v["group"] == "A"
        ),
        "km_group_b": sum(
            exact.get(k, km[k])
            for k, v in parameters["classes"].items()
            if v["group"] == "B"
        ),
        "km_mining_concession": exact["mineracao_concessao"],
        "km_unknown": km["uso_desconhecido"],
        "distance_ti_quilombola_km": min(
            line.distance(vectors["terra_indigena"]),
            line.distance(vectors["quilombola"]),
        )
        / 1000,
    }
    label, reasons = classify(metrics)
    crossings = {
        name: int(
            np.diff(np.r_[0, classes[name][rows, cols].astype(int)]).clip(0).sum()
        )
        for name in ("travessia_menor", "travessia_media", "travessia_maior")
    }
    return label, reasons, metrics, km, sum(crossings.values())


def share_within(line: LineString, other: LineString, metres: float = 1000) -> float:
    return line.intersection(other.buffer(metres, quad_segs=4)).length / line.length


def table(results: dict, grid, classes, vectors, parameters, originals) -> list[dict]:
    rows = []
    for (origin, destination, scenario), entry in results.items():
        corridor = f"HYP-ES-{origin}-{destination}-{scenario}"
        row = {
            "corridor_id": corridor,
            "status": "HYPOTHETICAL",
            "scenario": scenario,
            "origin_id": origin,
            "destination_id": destination,
            "origin_name": parameters["origins"][origin]["name"],
            "destination_name": entry["destination_name"],
            "origin_offset_km": entry["origin_offset_km"],
        }
        line = entry["line"]
        if line is None:
            row.update(classification="INSUFFICIENT_DATA", reasons="sem caminho")
            rows.append(row)
            continue
        label, reasons, metrics, km, crossings = measure(
            line, grid, classes, vectors, parameters
        )
        row.update(
            classification=label,
            reasons="; ".join(reasons),
            length_km=round(metrics["length_km"], 1),
            resistance_index_km=entry.get("resistance_index_km", ""),
            watercourse_crossings=crossings,
            distance_ti_quilombola_km=round(metrics["distance_ti_quilombola_km"], 1),
            distance_uc_km=round(
                min(
                    line.distance(vectors[k])
                    for k in ("uc_exclusao", "uc_mona_rvs", "uc_uso_sustentavel")
                )
                / 1000,
                1,
            ),
            km_group_a=round(metrics["km_group_a"], 2),
            km_group_b=round(metrics["km_group_b"], 2),
            **{f"km_{k}": round(km[k], 1) for k in parameters["classes"]},
        )
        original = originals.get(corridor)
        if original is not None:
            row["original_length_km"] = round(original.length / 1000, 1)
            row["length_change_pct"] = round(
                100 * (line.length / original.length - 1), 1
            )
            row["share_within_1km_of_original"] = round(share_within(line, original), 2)
            row["hausdorff_to_original_km"] = round(
                line.hausdorff_distance(original) / 1000, 1
            )
        rows.append(row)

    lines = {
        f"HYP-ES-{o}-{d}-{s}": e["line"]
        for (o, d, s), e in results.items()
        if e["line"] is not None
    }
    for row in rows:
        line = lines.get(row["corridor_id"])
        if line is None:
            continue
        shares = {
            other: share_within(line, geometry)
            for other, geometry in lines.items()
            if other != row["corridor_id"]
        }
        row["redundant_with"] = " ".join(
            sorted(
                other.removeprefix("HYP-ES-")
                for other, share in shares.items()
                if share >= 0.95 and share_within(lines[other], line) >= 0.95
            )
        )
        other_origin = [
            share
            for other, share in shares.items()
            if other.split("-")[2] != row["origin_id"]
        ]
        row["share_with_other_origins"] = round(max(other_origin, default=0), 2)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_geojson(path: Path, rows: list[dict], lines: dict, crs: str) -> None:
    back = Transformer.from_crs(crs, LAYER_CRS, always_xy=True)
    features = []
    for row in rows:
        line = lines.get(row["corridor_id"])
        if line is None:
            continue
        xy = shapely.get_coordinates(line.simplify(60))
        lon, lat = back.transform(xy[:, 0], xy[:, 1])
        features.append(
            {
                "type": "Feature",
                "properties": {
                    k: row[k] for k in ("corridor_id", "status", "scenario")
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": np.column_stack([lon, lat]).round(5).tolist(),
                },
            }
        )
    path.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, default=OUTPUT / "parameters.json")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    parameters = load_configuration(args.parameters)
    crs = parameters["crs_grid"]
    vectors = vector_layers(crs)

    baseline = json.loads(
        (OUTPUT / "baseline_8B" / "corridors.geojson").read_text(encoding="utf-8")
    )
    project = projector(crs)
    originals = {
        f["properties"]["corridor_id"]: project(shapely.geometry.shape(f["geometry"]))
        for f in baseline["features"]
    }

    results, grid, classes = route(parameters, parameters["cell_m"], vectors)
    rows = table(results, grid, classes, vectors, parameters, originals)

    coarse, coarse_grid, coarse_classes = route(
        parameters, parameters["sensitivity_cell_m"], vectors
    )
    for row in rows:
        key = (row["origin_id"], row["destination_id"], row["scenario"])
        line, other = results[key]["line"], coarse[key]["line"]
        if line is None or other is None:
            continue
        row["length_coarse_km"] = round(other.length / 1000, 1)
        row["share_coarse_within_1km"] = round(share_within(other, line), 2)
        row["classification_coarse"] = measure(
            other, coarse_grid, coarse_classes, vectors, parameters
        )[0]

    evaluation = []
    for corridor, line in originals.items():
        label, reasons, metrics, km, crossings = measure(
            line, grid, classes, vectors, parameters
        )
        evaluation.append(
            {
                "corridor_id": corridor,
                "status": "HYPOTHETICAL",
                "classification": label,
                "reasons": "; ".join(reasons),
                "length_km": round(metrics["length_km"], 1),
                "km_group_a": round(metrics["km_group_a"], 2),
                "km_group_b": round(metrics["km_group_b"], 2),
                "watercourse_crossings": crossings,
            }
        )

    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "corridors.csv", rows)
    write_csv(args.output / "original_evaluation.csv", evaluation)
    lines = {
        f"HYP-ES-{o}-{d}-{s}": e["line"]
        for (o, d, s), e in results.items()
        if e["line"] is not None
    }
    write_geojson(args.output / "corridors.geojson", rows, lines, crs)
    area = (grid.cell / 1000) ** 2
    write_csv(
        args.output / "constraint_classes.csv",
        [
            {
                "class": name,
                **spec,
                "onshore_area_km2": round(float(classes[name].sum()) * area, 1),
            }
            for name, spec in parameters["classes"].items()
        ],
    )
    for row in rows:
        print(
            row["corridor_id"],
            row["classification"],
            row.get("length_km"),
            row.get("length_change_pct"),
            row.get("classification_coarse"),
            row["destination_name"],
        )
    print(
        "originals",
        {
            r: sum(e["classification"] == r for e in evaluation)
            for r in {e["classification"] for e in evaluation}
        },
    )


if __name__ == "__main__":
    main()
