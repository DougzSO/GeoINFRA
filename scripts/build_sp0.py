"""SP-0: inventory and first spatial base of the São Paulo pilot.

Reads only local snapshots (nothing is downloaded), writes the tables under
``data/networks/pilot_sp/`` and the portal files under
``site/static/data/modelar/pilot-sp-0/``. It routes nothing and costs nothing.
"""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pyogrio
import shapely
from pyproj import CRS, Geod, Transformer
from shapely.geometry import MultiLineString, Point, Polygon, box, mapping
from shapely.ops import nearest_points, unary_union

from geoinfra.paths import data_path, logical_name

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = data_path("data/raw/ipr_ccus/2026-12-13")
CNUC = data_path("data/raw/lote8b/layers/cnuc_2025_08.zip")
TABLES = ROOT / "data/networks/pilot_sp"
PORTAL = ROOT / "site/static/data/modelar/pilot-sp-0"
VERSION = "sp-1c"
# The published inventory adds anhydrous to hydrated ethanol capacity, so its CO2
# values are kept in the source table only and are not shown on the portal.
SUPPLY = ROOT / "data/supply/sp1c"
RETRIEVED = "2026-12-13"
GEOD = Geod(ellps="GRS80")


def features(layer: str) -> list[dict]:
    pages = sorted((SNAPSHOT / f"layer_{layer}").glob("page_*.json"))
    return [f for p in pages for f in json.loads(p.read_bytes())["features"]]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def length_km(geometry) -> float:
    return GEOD.geometry_length(geometry) / 1000


def distance_km(lon: float, lat: float, geometry) -> float:
    """Geodesic distance from a point, in an azimuthal projection centred on it."""
    local = CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +ellps=GRS80")
    project = Transformer.from_crs("EPSG:4674", local, always_xy=True).transform
    centred = shapely.transform(
        geometry, lambda c: np.column_stack(project(c[:, 0], c[:, 1]))
    )
    return centred.distance(Point(0, 0)) / 1000


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: object, indent: int | None = None) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=indent)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def collection(items: list[tuple[dict, object]], digits: int = 5) -> dict:
    def rounded(value):
        if isinstance(value, float):
            return round(value, digits)
        return [rounded(v) for v in value]

    out = []
    for properties, geometry in items:
        shape = mapping(geometry)
        shape["coordinates"] = rounded(shape["coordinates"])
        out.append({"type": "Feature", "properties": properties, "geometry": shape})
    return {"type": "FeatureCollection", "features": out}


def state_polygon():
    rings = next(f for f in features("0021") if f["attributes"]["Estado"] == "SP")[
        "geometry"
    ]["rings"]
    return unary_union([Polygon(r) for r in rings])


def corridors(state) -> list[tuple[dict, object]]:
    """OSBRA and GASBOL segments inside São Paulo, with their published attributes."""
    wanted = {
        "0366": lambda a: "(OSBRA)" in a["Nome"],
        "0367": lambda a: a["Nome"] == "Bolívia-Brasil",
    }
    out = []
    for layer, keep in wanted.items():
        for feature in features(layer):
            attributes = feature["attributes"]
            if not keep(attributes):
                continue
            line = MultiLineString(feature["geometry"]["paths"])
            inside = line.intersection(state)
            if inside.is_empty or length_km(inside) < 1:
                continue
            corridor = "OSBRA" if layer == "0366" else "GASBOL"
            ends = {attributes.get("Origem"), attributes.get("Destino")}
            # The trunk is the branch between Mato Grosso do Sul and Paulínia.
            trunk = corridor == "OSBRA" or ends == {"EMOP Corumbá", "EMED Paulínia"}
            out.append(
                (
                    {
                        "segment_id": f"IPR{int(layer)}-{attributes['FID']}",
                        "corridor": corridor,
                        "role": "trunk" if trunk else "other_branch",
                        "name": attributes["Nome"],
                        "origin": attributes.get("Origem"),
                        "destination": attributes.get("Destino"),
                        "diameter_in": str(attributes.get("Diam_Pol")),
                        "fluid": attributes.get("Fluido"),
                        "published_extent_km": str(attributes.get("Exten_Km")),
                        "length_in_sp_km": round(length_km(inside), 1),
                        "status": "EXISTING_PIPELINE_MAPPED",
                        "right_of_way": "não comprovada",
                        "co2_reuse": "não presumido",
                    },
                    inside,
                )
            )
    return out


def replan() -> dict:
    record = next(
        f["attributes"] for f in features("0011") if "REPLAN" in f["attributes"]["Nome"]
    )
    return {
        "name": record["Nome"],
        "municipality": record["Municipio"],
        "lat": record["Latitude"],
        "lon": record["Longitude"],
        "source": "IPR-CCUS, camada 11 (Emissões - Refino)",
        "note": (
            "Ponto da refinaria; não representa recebimento, compressão, "
            "armazenamento ou injeção de CO₂."
        ),
    }


def plants(state, lines: list[tuple[dict, object]], target: dict) -> list[dict]:
    trunks = {
        name: unary_union(
            [g for p, g in lines if p["corridor"] == name and p["role"] == "trunk"]
        )
        for name in ("OSBRA", "GASBOL")
    }
    emissions = {f["attributes"]["FID"]: f["attributes"] for f in features("0007")}
    inside = [
        f
        for f in features("0004")
        if state.contains(Point(f["geometry"]["x"], f["geometry"]["y"]))
    ]
    names = Counter(f["attributes"]["nome"] for f in inside)
    rows = []
    for feature in inside:
        a = feature["attributes"]
        lon, lat = feature["geometry"]["x"], feature["geometry"]["y"]
        ferment, cogen, total = a["CO2fer_kt"], a["CO2cog_kt"], a["CO2tot_kt"]
        flags = []
        if abs(total - ferment - cogen) > 1:
            flags.append("total difere de fermentação + cogeração")
        if total == 0:
            flags.append("emissão zero ou não informada")
        if names[a["nome"]] > 1:
            flags.append("nome repetido em outro registro")
        other = emissions.get(a["FID"])
        if not other or other["nome"] != a["nome"] or other["CO2tot_kt"] != total:
            flags.append("camadas 4 e 7 divergem")
        rows.append(
            {
                "plant_id": f"SP-IPR4-{a['FID']}",
                "name": a["nome"],
                "subsector": a["subsetor"],
                "municipality": "",
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "co2_fermentation_kt": round(ferment, 2),
                "co2_cogeneration_kt": round(cogen, 2),
                "co2_total_kt": round(total, 2),
                "reference_year": "não informado",
                "capture_fraction": "não informada",
                "temporal_profile": "não informado",
                "ethanol_anhydrous_m3d": a["CpEtA_m3d"],
                "ethanol_hydrated_m3d": a["CpEtH_m3d"],
                "dist_replan_km": round(
                    distance_km(lon, lat, Point(target["lon"], target["lat"])), 1
                ),
                "dist_osbra_km": round(distance_km(lon, lat, trunks["OSBRA"]), 1),
                "dist_gasbol_km": round(distance_km(lon, lat, trunks["GASBOL"]), 1),
                "quality_flags": "; ".join(flags),
                "source": "IPR-CCUS, camadas 4 e 7",
                "retrieved": RETRIEVED,
            }
        )
    return sorted(rows, key=lambda r: (-r["co2_total_kt"], r["plant_id"]))


def conservation_units(state) -> list[tuple[dict, object]]:
    """CNUC polygons that intersect São Paulo, simplified for display only."""
    frame = pyogrio.read_dataframe(
        f"/vsizip/{CNUC.as_posix()}/cnuc_2025_08.shp",
        bbox=box(-53.2, -25.4, -44.1, -19.7).bounds,
        columns=["nome_uc", "grupo", "categoria"],
        # Needed to read the DBF; the values arrive already decoded.
        encoding="latin-1",
    )

    def text(value) -> str:
        return str(value or "")

    out = []
    for _, row in frame.iterrows():
        geometry = row.geometry.buffer(0).intersection(state)
        if geometry.is_empty or geometry.area < 1e-6:
            continue
        properties = {
            "name": text(row["nome_uc"]) or "sem nome",
            "group": text(row["grupo"]),
            "category": text(row["categoria"]),
        }
        out.append((properties, geometry.simplify(0.002)))
    return out


def components(lines: list[tuple[dict, object]], corridor: str) -> int:
    """Disjoint pieces of a trunk, joining ends closer than about 100 m."""
    trunk = unary_union(
        [g for p, g in lines if p["corridor"] == corridor and p["role"] == "trunk"]
    )
    merged = trunk.buffer(0.0005)
    return len(getattr(merged, "geoms", [merged]))


def replan_point(target: dict) -> Point:
    return Point(target["lon"], target["lat"])


def nearest_on(lon: float, lat: float, geometry) -> list[float]:
    """Closest point of a mapped trace, as [lon, lat]; a drawing aid only."""
    local = CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +ellps=GRS80")
    forward = Transformer.from_crs("EPSG:4674", local, always_xy=True)
    centred = shapely.transform(
        geometry, lambda c: np.column_stack(forward.transform(c[:, 0], c[:, 1]))
    )
    point = nearest_points(centred, Point(0, 0))[0]
    x, y = forward.transform(point.x, point.y, direction="INVERSE")
    return [round(x, 5), round(y, 5)]


def facilities(state) -> list[tuple[dict, object]]:
    """Refineries and oil-product terminals in São Paulo, shown as context."""
    out = []
    for feature in features("0011"):
        a = feature["attributes"]
        if a["UF"] == "SP":
            properties = {"name": a["Nome"], "type": "refinery"}
            out.append((properties, Point(a["Longitude"], a["Latitude"])))
    for feature in features("0037"):
        a = feature["attributes"]
        point = Point(feature["geometry"]["x"], feature["geometry"]["y"])
        if state.contains(point):
            out.append(({"name": a["Nome"], "type": "terminal"}, point))
    return out


def read_table(name: str) -> list[dict]:
    with (SUPPLY / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def portal_plants(rows: list[dict]) -> list[dict]:
    """Inventory records with the SP-1c scenario estimate instead of its CO2."""
    estimates = {r["facility_id"]: r for r in read_table("sp2_supply.csv")}
    out = []
    for row in rows:
        estimate = estimates[row["plant_id"]]
        public = {k: v for k, v in row.items() if not k.startswith("co2_")}
        for level in ("central", "low", "high"):
            value = estimate[f"supply_{level}_kt"]
            public[f"supply_{level}_kt"] = round(float(value), 1) if value else None
        public["evidence_class"] = estimate["class"]
        public["supply_method"] = (
            "estimativa de cenário: total estadual (produção ANP 2021-2025) "
            "repartido pela capacidade de hidratado autorizada em 12/2025"
            if estimate["class"] == "C"
            else "sem estimativa: capacidade efetiva não demonstrada"
        )
        public["source"] = "IPR-CCUS (localização); ANP (capacidade e produção)"
        out.append(public)
    return sorted(out, key=lambda r: (-(r["supply_central_kt"] or 0), r["plant_id"]))


def state_indicators() -> list[list]:
    checks = read_table("state_check.csv")
    balance = {r["scenario"]: r for r in read_table("sp2_balance.csv")}

    def spread(key: str, scale: float) -> str:
        values = [float(r[key]) / scale for r in checks]
        text = f"{min(values):.1f} a {max(values):.1f}"
        return text.replace(".", ",")

    def mt(value: str) -> str:
        return f"{float(value) / 1000:.1f}".replace(".", ",")

    supply = [mt(balance[k]["state_potential_supply_kt"]) for k in balance]
    return [
        [
            "Produção de etanol em SP, 2021-2025 (ANP, observada; não é CO₂)",
            spread("production_m3", 1e6),
            "milhões m³/ano",
        ],
        [
            "CO₂ bruto teórico da fermentação, estado, 2021-2025 (calculado)",
            spread("fermentation_co2_gross_kt", 1e3),
            "Mt/ano",
        ],
        [
            "Oferta potencial no estado: cenário central (baixo "
            f"{supply[0]}, alto {supply[2]}); hipotético",
            supply[1],
            "Mt/ano",
        ],
        ["Capacidade de recebimento de CO₂ na REPLAN", "não documentada", ""],
    ]


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    PORTAL.mkdir(parents=True, exist_ok=True)
    state = state_polygon()
    lines = corridors(state)
    target = replan()
    rows = plants(state, lines, target)
    units = conservation_units(state)
    trunks = {
        name: unary_union(
            [g for p, g in lines if p["corridor"] == name and p["role"] == "trunk"]
        )
        for name in ("OSBRA", "GASBOL")
    }
    ties = {
        r["plant_id"]: {n: nearest_on(r["lon"], r["lat"], g) for n, g in trunks.items()}
        for r in rows
    }
    # Where each trunk trace ends inside the state: nearest and farthest from REPLAN.
    endpoints = {}
    for name, geometry in trunks.items():
        parts = getattr(geometry, "geoms", [geometry])
        ends = [Point(part.coords[i]) for part in parts for i in (0, -1)]
        far = sorted(ends, key=lambda e: distance_km(e.x, e.y, replan_point(target)))
        endpoints[name] = {
            "at_replan_side": [round(far[0].x, 4), round(far[0].y, 4)],
            "farthest": [round(far[-1].x, 4), round(far[-1].y, 4)],
        }
    around = facilities(state)

    write_csv(TABLES / "plants.csv", rows)
    write_csv(TABLES / "corridor_segments.csv", [p for p, _ in lines])
    write_json(TABLES / "replan.json", target, indent=2)

    def total(key: str) -> float:
        return round(sum(r[key] for r in rows), 1)

    trunk_km = {
        name: round(
            sum(
                p["length_in_sp_km"]
                for p, _ in lines
                if p["corridor"] == name and p["role"] == "trunk"
            ),
            1,
        )
        for name in ("OSBRA", "GASBOL")
    }
    target_point = (target["lon"], target["lat"])
    summary = {
        "version": VERSION,
        "units": len(rows),
        "by_subsector": dict(Counter(r["subsector"] for r in rows)),
        "units_with_emissions": sum(r["co2_total_kt"] > 0 for r in rows),
        "units_flagged": sum(bool(r["quality_flags"]) for r in rows),
        "co2_fermentation_kt": total("co2_fermentation_kt"),
        "co2_cogeneration_kt": total("co2_cogeneration_kt"),
        "co2_total_kt": total("co2_total_kt"),
        "trunk_length_in_sp_km": trunk_km,
        "trunk_components": {n: components(lines, n) for n in trunk_km},
        "replan_to_trunk_km": {
            n: round(
                distance_km(
                    *target_point,
                    unary_union(
                        [
                            g
                            for p, g in lines
                            if p["corridor"] == n and p["role"] == "trunk"
                        ]
                    ),
                ),
                2,
            )
            for n in trunk_km
        },
        "conservation_units": len(units),
        "trunk_endpoints_lon_lat": endpoints,
        "context_facilities": dict(Counter(p["type"] for p, _ in around)),
    }
    write_json(TABLES / "summary.json", summary, indent=2)

    public = portal_plants(rows)
    write_json(
        PORTAL / "plants.geojson",
        collection([(r, Point(r["lon"], r["lat"])) for r in public]),
    )
    write_json(
        PORTAL / "corridors.geojson",
        collection([(p, g.simplify(0.0005)) for p, g in lines]),
    )
    write_json(PORTAL / "conservation.geojson", collection(units, digits=4))
    write_json(PORTAL / "state.geojson", collection([({}, state.simplify(0.005))], 4))

    write_json(PORTAL / "ties.json", ties)
    write_json(PORTAL / "facilities.geojson", collection(around))

    trunk_labels = []
    for name, geometry in trunks.items():
        parts = getattr(geometry, "geoms", [geometry])
        longest = max(parts, key=lambda part: part.length)
        middle = longest.interpolate(0.6, normalized=True)
        text = f"Tronco {name}: {trunk_km[name]} km em SP (medido)".replace(".", ",")
        trunk_labels.append([round(middle.y, 4), round(middle.x, 4), text])

    meta = {
        "pilot_id": "sp",
        "version": VERSION,
        "retrieved": RETRIEVED,
        "crs": "EPSG:4674 (SIRGAS 2000); distâncias geodésicas no elipsoide GRS80",
        "destination": target,
        "indicators": [
            ["Unidades de biocombustíveis em SP (inventário)", summary["units"], ""],
            [
                "Unidades no mapa com oferta estimada (classe C)",
                sum(r["evidence_class"] == "C" for r in public),
                "",
            ],
            [
                "Unidades no mapa sem estimativa (classe D)",
                sum(r["evidence_class"] == "D" for r in public),
                "",
            ],
            *state_indicators(),
            [
                "OSBRA medido em SP, de Paulínia à divisa com MG",
                trunk_km["OSBRA"],
                "km",
            ],
            [
                "GASBOL medido em SP, da divisa com MS a Paulínia",
                trunk_km["GASBOL"],
                "km",
            ],
        ],
        "rings_km": [100, 200, 300],
        "highlight_default": 25,
        "trunk_labels": trunk_labels,
        "layers": [
            {
                "id": "plants",
                "file": "plants.geojson",
                "kind": "points",
                "label": "Usinas e outras unidades (área ∝ oferta estimada, classe C)",
                "color": "#e0a800",
                "on": True,
            },
            {
                "id": "ties",
                "file": "ties.json",
                "kind": "ties",
                "label": "Ligações esquemáticas em reta até o duto (não são traçado)",
                "color": "#6a1b9a",
                "on": True,
            },
            {
                "id": "corridors",
                "file": "corridors.geojson",
                "kind": "lines",
                "label": "Dutos existentes OSBRA e GASBOL (referência geográfica)",
                "on": True,
                "styles": {
                    "OSBRA": ["#0097a7", "OSBRA: oleoduto existente"],
                    "GASBOL": ["#e07b00", "GASBOL: gasoduto existente"],
                },
                "style_key": "corridor",
            },
            {
                "id": "rings",
                "kind": "rings",
                "label": "Anéis de distância da REPLAN",
                "color": "#5f6b7a",
                "on": True,
            },
            {
                "id": "facilities",
                "file": "facilities.geojson",
                "kind": "facilities",
                "label": "Refinarias e terminais (contexto)",
                "color": "#b3261e",
                "on": True,
            },
            {
                "id": "conservation",
                "file": "conservation.geojson",
                "kind": "areas",
                "label": "Unidades de conservação (CNUC 2025-08)",
                "color": "#4a1486",
                "on": False,
            },
        ],
        "table": {
            "layer": "plants",
            "id": "plant_id",
            "title": "name",
            "columns": [
                ["name", "Unidade"],
                ["subsector", "Tipo"],
                ["supply_central_kt", "Oferta estimada central (kt/ano, classe C)"],
                ["supply_low_kt", "Baixa (kt/ano)"],
                ["supply_high_kt", "Alta (kt/ano)"],
                ["evidence_class", "Classe"],
                ["dist_osbra_km", "Até OSBRA (km)"],
                ["dist_gasbol_km", "Até GASBOL (km)"],
                ["dist_replan_km", "Até REPLAN (km)"],
                ["quality_flags", "Ressalvas"],
            ],
        },
        "selection": {
            "emission_fields": [
                ["supply_central_kt", "Central"],
                ["supply_low_kt", "Baixo"],
                ["supply_high_kt", "Alto"],
            ],
            "distance_fields": [
                [["dist_osbra_km", "dist_gasbol_km"], "OSBRA ou GASBOL"],
                [["dist_osbra_km"], "OSBRA"],
                [["dist_gasbol_km"], "GASBOL"],
                [["dist_replan_km"], "REPLAN"],
            ],
        },
    }
    write_json(PORTAL / "meta.json", meta, indent=2)

    inputs = [
        SNAPSHOT / f"layer_{n}" / p.name
        for n in ("0004", "0007", "0011", "0021", "0037", "0366", "0367")
        for p in sorted((SNAPSHOT / f"layer_{n}").glob("page_*.json"))
    ] + [CNUC]
    outputs = sorted(
        p
        for d in (TABLES, PORTAL)
        for p in d.iterdir()
        if p.is_file() and p.name not in ("manifest.json", "sources.csv", "README.md")
    )
    write_json(
        TABLES / "manifest.json",
        {
            "pilot_id": "sp",
            "data_version": VERSION,
            "script": "scripts/build_sp0.py",
            "inputs": {logical_name(p): sha256(p) for p in inputs},
            "outputs": {p.relative_to(ROOT).as_posix(): sha256(p) for p in outputs},
        },
        indent=2,
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
