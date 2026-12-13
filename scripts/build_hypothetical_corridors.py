"""HYPOTHETICAL corridors for the Espírito Santo pilot (Lote 8B).

Reads local snapshots only. Outputs are screening alternatives: not built,
authorised, operating or validated infrastructure, and carry no cost estimate.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon

from geoinfra.arcgis_snapshot import read_features
from geoinfra.least_cost import least_cost_paths

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "networks" / "pilot_es_hypothetical"
IPR = ROOT / "data" / "raw" / "ipr_ccus" / "2026-12-13"
LAYERS = ROOT / "data" / "raw" / "lote8b" / "layers"
LAYER_CRS = "EPSG:4674"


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
        with zipfile.ZipFile(LAYERS / "cnuc_2025_08.zip") as archive:
            for suffix in ("shp", "shx", "dbf", "prj"):
                name = f"cnuc_2025_08.{suffix}"
                (Path(folder) / name).write_bytes(archive.read(name))
        (Path(folder) / "cnuc_2025_08.cpg").write_text("ISO-8859-1", encoding="ascii")
        frame = gpd.read_file(Path(folder) / "cnuc_2025_08.shp")
    for column in ("categoria", "grupo", "nome_uc"):
        frame[column] = frame[column].map(fix_text)
    return frame.to_crs(crs)


def read_geojson(name: str, crs: str) -> gpd.GeoDataFrame:
    return (
        gpd.read_file(LAYERS / name).set_crs(LAYER_CRS, allow_override=True).to_crs(crs)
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

    def polygons(self, geometries) -> np.ndarray:
        """Cells whose centre is inside, plus cells crossed by the boundary."""
        geometries = [g for g in geometries if g is not None and not g.is_empty]
        mask = self.lines([g.boundary for g in geometries])
        for geometry in geometries:
            left, bottom, right, top = geometry.bounds
            c0, c1 = np.searchsorted(self.x, [left, right])
            r0, r1 = np.searchsorted(-self.y, [-top, -bottom])
            if c1 > c0 and r1 > r0:
                xx, yy = np.meshgrid(self.x[c0:c1], self.y[r0:r1])
                shapely.prepare(geometry)
                mask[r0:r1, c0:c1] |= shapely.contains_xy(geometry, xx, yy)
        return mask


def slope_percent(grid: Grid, crs: str) -> np.ndarray:
    """Mean slope per cell from SRTM-derived 1 arcsec tiles averaged to ~120 m."""
    forward = Transformer.from_crs(LAYER_CRS, crs, always_xy=True)
    total = np.zeros(grid.rows * grid.cols)
    count = np.zeros_like(total)
    for path in sorted(LAYERS.glob("S*W*.hgt.gz")):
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
        raise FileNotFoundError(f"No elevation tiles in {LAYERS}")
    return (total / np.maximum(count, 1)).reshape(grid.shape)


def build_classes(parameters: dict) -> tuple[Grid, dict[str, np.ndarray], dict]:
    crs = parameters["crs_grid"]
    to_grid = Transformer.from_crs(LAYER_CRS, crs, always_xy=True).transform

    def project(geometry):
        return shapely.transform(geometry, to_grid, interleaved=False)

    state = next(
        project(esri_polygon(f["geometry"]["rings"]))
        for f in read_features(IPR / "layer_0021")
        if f["attributes"]["Estado"] == "ES"
    )
    grid = Grid(state.bounds, parameters["cell_m"])
    classes: dict[str, np.ndarray] = {}
    classes["fora_do_dominio"] = ~grid.polygons([state])

    uc = read_cnuc(crs)
    rppn = uc.categoria.str.startswith("Reserva Particular")
    integral = uc.grupo.str.startswith("Prote")
    apa = uc.categoria.str.endswith("Ambiental")
    classes["uc_protecao_integral"] = grid.polygons(uc[integral].geometry)
    classes["uc_rppn"] = grid.polygons(uc[rppn].geometry)
    classes["uc_apa"] = grid.polygons(uc[apa].geometry)
    classes["uc_uso_sustentavel_outras"] = grid.polygons(
        uc[~integral & ~rppn & ~apa].geometry
    )
    classes["terra_indigena"] = grid.polygons(
        read_geojson("ibge_ti.geojson", crs).geometry
    )
    classes["territorio_quilombola"] = grid.polygons(
        read_geojson("ibge_quilombola.geojson", crs).geometry
    )
    urban = read_geojson("ibge_urban.geojson", crs)
    dense = urban.Densidade == "Densa"
    classes["urbana_densa"] = grid.polygons(urban[dense].geometry)
    classes["urbana_outras"] = (
        grid.polygons(urban[~dense].geometry) & ~classes["urbana_densa"]
    )
    water = read_geojson("ibge_water.geojson", crs)
    classes["massa_dagua"] = grid.polygons(water.geometry)
    classes["travessia_drenagem"] = (
        grid.lines(read_geojson("ibge_river.geojson", crs).geometry)
        & ~classes["massa_dagua"]
    )
    slope = slope_percent(grid, crs)
    low, mid, high = parameters["slope_percent_breaks"]
    classes["declividade_8_15"] = (slope >= low) & (slope < mid)
    classes["declividade_15_30"] = (slope >= mid) & (slope < high)
    classes["declividade_30"] = slope >= high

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
    radius = parameters["colocation_distance_m"]
    near = {
        "colocation_pipeline": grid.polygons(
            shapely.buffer(np.asarray(pipelines, dtype=object), radius, quad_segs=2)
        ),
        "colocation_road_rail": grid.polygons(
            shapely.buffer(np.asarray(ways, dtype=object), radius, quad_segs=2)
        ),
    }
    return grid, classes, {"near": near, "project": project}


def cost_surface(
    classes: dict, near: dict, scenario: dict, exclusion: list
) -> np.ndarray:
    cost = np.ones(classes["fora_do_dominio"].shape)
    for name, penalty in scenario["penalties"].items():
        cost += penalty * classes[name]
    factor = np.ones_like(cost)
    for name, mask in near.items():
        factor[mask] = np.minimum(factor[mask], scenario[name])
    cost *= factor
    for name in exclusion:
        cost[classes[name]] = np.inf
    return cost


def cells_of(grid: Grid, geometry) -> list[tuple[int, int]]:
    if isinstance(geometry, Point):
        rows, cols = grid.index(np.array([geometry.x]), np.array([geometry.y]))
    else:
        rows, cols = np.nonzero(grid.polygons([geometry]))
    return list(zip(rows.tolist(), cols.tolist(), strict=True))


def build(parameters: dict) -> tuple[list[dict], list[dict], list[dict]]:
    grid, classes, extra = build_classes(parameters)
    near, project = extra["near"], extra["project"]
    with (ROOT / "data/networks/pilot_es/assets.csv").open(encoding="utf-8") as stream:
        assets = {row["asset_id"]: row for row in csv.DictReader(stream)}

    def asset_cell(asset_id: str) -> tuple[int, int]:
        row = assets[asset_id]
        point = project(Point(float(row["longitude"]), float(row["latitude"])))
        return cells_of(grid, point)[0]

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
            for cell in cells_of(grid, polygon):
                field_of[cell] = f"{onshore[fid]} (FID {fid})"

    goals = {}
    for key, destination in parameters["destinations"].items():
        if destination.get("kind") == "onshore_fields":
            goals[key] = list(field_of)
        else:
            goals[key] = [asset_cell(destination["asset_id"])]

    corridors, features = [], []
    lines: dict[tuple[str, str, str], LineString] = {}
    back = Transformer.from_crs(parameters["crs_grid"], LAYER_CRS, always_xy=True)
    for scenario_id, scenario in parameters["scenarios"].items():
        cost = cost_surface(classes, near, scenario, parameters["exclusion"])
        for origin_id, origin in parameters["origins"].items():
            found = least_cost_paths(cost, asset_cell(origin["asset_id"]), goals)
            for destination_id, result in found.items():
                destination = parameters["destinations"][destination_id]
                row = {
                    "corridor_id": f"HYP-ES-{origin_id}-{destination_id}-{scenario_id}",
                    "status": "HYPOTHETICAL",
                    "scenario": scenario_id,
                    "origin_ref": origin["asset_id"],
                    "origin_name": origin["name"],
                    "destination_ref": destination.get("asset_id", "onshore_fields"),
                    "destination_name": destination["name"],
                    "result": "no_path" if result is None else "path",
                }
                corridors.append(row)
                if result is None:
                    continue
                weighted, path = result
                if destination.get("kind") == "onshore_fields":
                    row["destination_name"] = field_of[path[-1]]
                r, c = np.array(path).T
                line = LineString(np.column_stack([grid.x[c], grid.y[r]]))
                lines[origin_id, destination_id, scenario_id] = line
                step_km = np.hypot(np.diff(r), np.diff(c)) * grid.cell / 1000
                row["length_km"] = round(float(step_km.sum()), 1)
                row["weighted_cost_km"] = round(weighted * grid.cell / 1000, 1)
                for name, mask in classes.items():
                    if name != "fora_do_dominio":
                        inside = mask[r, c].astype(float)
                        km = (step_km * (inside[1:] + inside[:-1]) / 2).sum()
                        row[f"km_{name}"] = round(float(km), 1)
                for name, mask in near.items():
                    row[f"share_{name}"] = round(float(mask[r, c].mean()), 2)
                xy = shapely.get_coordinates(line.simplify(grid.cell / 2))
                lon, lat = back.transform(xy[:, 0], xy[:, 1])
                features.append(
                    {
                        "type": "Feature",
                        "properties": {
                            k: row[k]
                            for k in (
                                "corridor_id",
                                "status",
                                "scenario",
                                "origin_name",
                                "destination_name",
                                "length_km",
                            )
                        },
                        "geometry": {
                            "type": "LineString",
                            "coordinates": np.column_stack([lon, lat])
                            .round(5)
                            .tolist(),
                        },
                    }
                )

    for row in corridors:
        parts = row["corridor_id"].split("-")
        key = (parts[2], parts[3], parts[4])
        base = lines.get((key[0], key[1], "S_base"))
        if key in lines and base is not None:
            shared = lines[key].intersection(base.buffer(1000)).length
            row["share_within_1km_of_base"] = round(shared / lines[key].length, 2)

    summary = [
        {
            "class": name,
            "role": "exclusion" if name in parameters["exclusion"] else "penalty",
            "onshore_area_km2": round(
                float((mask & ~classes["fora_do_dominio"]).sum())
                * (grid.cell / 1000) ** 2,
                1,
            ),
        }
        for name, mask in classes.items()
        if name != "fora_do_dominio"
    ]
    return corridors, features, summary


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, default=OUTPUT / "parameters.json")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    parameters = json.loads(args.parameters.read_text(encoding="utf-8"))
    corridors, features, summary = build(parameters)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "corridors.csv", corridors)
    write_csv(args.output / "constraint_classes.csv", summary)
    collection = {
        "type": "FeatureCollection",
        "name": "HYPOTHETICAL_corridors_pilot_es",
        "features": features,
    }
    (args.output / "corridors.geojson").write_text(
        json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    for row in summary:
        print(row["class"], row["role"], row["onshore_area_km2"])
    for row in corridors:
        print(
            row["corridor_id"],
            row["result"],
            row.get("length_km"),
            row.get("share_within_1km_of_base"),
            row["destination_name"],
        )


if __name__ == "__main__":
    main()
