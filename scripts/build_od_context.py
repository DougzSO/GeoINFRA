"""Real points shown near the origin, the destination and the route (ADR-0044).

Reads the local IPR/PUCRS snapshot (emitting units, layers 2 to 6; already downloaded by
``snapshot_ipr_layers.py``, nothing is fetched here) and the terminal list the OD product
already publishes (ANTAQ installations, IPR rail terminals, Infra S.A. container
terminals). Writes one light file, ``site/static/data/od/context.json``, and the manifest
``data/od/context_manifest.json``.

What the file is not: an emitting unit is a **gross emission point**, not a capturable
supply; the IPR schema declares no base year or method and many CO2 values are zero
(IPR-EMIS-001), so no emission value is published. A point near a route is **not**
connected to it.

Use: ``python scripts/build_od_context.py [--snapshot DIR]``.
"""

# ruff: noqa: E501  (long literal messages)

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
from typing import Any

from geoinfra.paths import data_path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "static" / "data" / "od" / "context.json"
MANIFEST = ROOT / "data" / "od" / "context_manifest.json"
TERMINALS = ROOT / "site" / "static" / "data" / "od" / "graphs" / "terminals.json.gz"
BRAZIL = (-74.0, -34.0, -28.0, 6.0)  # lon min, lat min, lon max, lat max

IPR_CITATION = (
    "PUCRS. Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS CCUS Brasil. "
    "Porto Alegre: IPR, 2024."
)
IPR_SERVICE = (
    "https://services.arcgis.com/vEVoKw4XKeMwoN40/arcgis/rest/services/"
    "Database_05_set_publico_WFL1/FeatureServer"
)

# group -> (layer, label used in the popup, name field, detail field, place fields)
IPR_LAYERS: dict[int, dict[str, Any]] = {
    2: {
        "group": "emitter_industry",
        "label": "Cimento e outras indústrias de difícil abatimento",
        "name": ("Nome",),
        "detail": ("Subsetor",),
        "place": ("Municipio", "UF"),
    },
    3: {
        "group": "emitter_industry",
        "label": "Indústria",
        "name": ("Nome",),
        "detail": ("Subsetor",),
        "place": ("Municipio", "Estado"),
    },
    4: {
        "group": "emitter_biofuel",
        "label": "Biocombustíveis",
        "name": ("nome",),
        "detail": ("subsetor",),
        "place": (),
    },
    5: {
        "group": "emitter_energy",
        "label": "Energia (combustíveis)",
        "name": ("Nome",),
        "detail": ("Subsetor", "Combustive"),
        "place": ("Estado",),
    },
    6: {
        "group": "emitter_energy",
        "label": "Energia (sistemas isolados)",
        "name": ("NomeLocal",),
        "detail": ("Distribuid",),
        "place": ("Municipio", "UF"),
    },
}
GROUPS: list[dict[str, str]] = [
    {
        "id": "emitter_industry",
        "label": "Unidade emissora: indústria",
        "color": "#7c2d12",
        "kind": "emitter",
    },
    {
        "id": "emitter_biofuel",
        "label": "Unidade emissora: biocombustíveis",
        "color": "#15803d",
        "kind": "emitter",
    },
    {
        "id": "emitter_energy",
        "label": "Unidade emissora: energia",
        "color": "#a16207",
        "kind": "emitter",
    },
    {
        "id": "port",
        "label": "Porto ou instalação portuária",
        "color": "#1d4ed8",
        "kind": "terminal",
    },
    {
        "id": "rail_terminal",
        "label": "Terminal ferroviário",
        "color": "#0e7490",
        "kind": "terminal",
    },
]
TERMINAL_GROUP = {
    "port_installation": "port",
    "rail_terminal": "rail_terminal",
    "rail_container_terminal": "rail_terminal",
}


def clean(value: Any) -> str:
    """Text without the padding and the non-breaking spaces of the sources."""
    return " ".join(str(value or "").replace("\xa0", " ").split())


def inside_brazil(lon: float, lat: float) -> bool:
    return BRAZIL[0] <= lon <= BRAZIL[2] and BRAZIL[1] <= lat <= BRAZIL[3]


def ipr_items(snapshot: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    items: list[dict[str, Any]] = []
    report: dict[str, Any] = {}
    for layer, spec in IPR_LAYERS.items():
        folder = snapshot / f"layer_{layer:04d}"
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        kept = dropped = 0
        for page in manifest["pages"]:
            text = (folder / page["file"]).read_bytes()
            if hashlib.sha256(text).hexdigest() != page["sha256"]:
                raise ValueError(
                    f"layer {layer}: {page['file']} does not match its manifest"
                )
            for feature in json.loads(text)["features"]:
                geometry, attrs = feature.get("geometry") or {}, feature["attributes"]
                lon, lat = geometry.get("x"), geometry.get("y")
                if lon is None or lat is None or not inside_brazil(lon, lat):
                    dropped += 1
                    continue
                name = clean(attrs.get(spec["name"][0]))
                if not name:
                    dropped += 1
                    continue
                place = ", ".join(
                    p for p in (clean(attrs.get(f)) for f in spec["place"]) if p
                )
                detail = " · ".join(
                    p for p in (clean(attrs.get(f)) for f in spec["detail"]) if p
                )
                items.append(
                    {
                        "group": spec["group"],
                        "lon": round(lon, 5),
                        "lat": round(lat, 5),
                        "name": name,
                        "detail": detail or spec["label"],
                        "place": place,
                        "source": f"IPR, camada {layer}",
                    }
                )
                kept += 1
        report[str(layer)] = {
            "records": manifest["records"],
            "kept": kept,
            "dropped": dropped,
            "retrieved_at": manifest["retrieved_at"],
        }
    return items, report


def terminal_items() -> tuple[list[dict[str, Any]], int]:
    payload = json.loads(gzip.open(TERMINALS).read())
    items = []
    dropped = 0
    for t in payload["items"]:
        group = TERMINAL_GROUP.get(t["kind"])
        if group is None:
            continue
        if not inside_brazil(t["lon"], t["lat"]):
            dropped += 1  # coordinate outside Brazil: counted, never drawn
            continue
        place = ", ".join(
            p for p in (clean(t.get("municipality")), clean(t.get("uf"))) if p
        )
        items.append(
            {
                "group": group,
                "lon": round(t["lon"], 5),
                "lat": round(t["lat"], 5),
                "name": clean(t["name"]),
                "detail": clean(t.get("type")) or t["kind"],
                "place": place,
                "source": clean(t["source"]),
            }
        )
    return items, dropped


def build(snapshot: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    emitters, report = ipr_items(snapshot)
    terminals, terminals_outside_brazil = terminal_items()
    items = sorted(
        emitters + terminals, key=lambda i: (i["group"], i["lat"], i["lon"], i["name"])
    )
    order = {g["id"]: n for n, g in enumerate(GROUPS)}
    payload = {
        "schema": "geoinfra.od.context/1",
        "note": "Pontos reais conhecidos, para contexto. Unidade emissora = ponto de emissão bruta, não é oferta capturável (o IPR não declara ano-base nem método e muitos valores de CO₂ são zero, IPR-EMIS-001). Porto ou terminal a certa distância de uma rota NÃO está conectado a ela: vale só a distância em linha reta.",
        "crs": "EPSG:4674 (lon, lat)",
        "citations": {
            "ipr": IPR_CITATION,
            "terminals": "ANTAQ, instalações (2025-05-06); IPR, terminais ferroviários; Infra S.A. (espelho ANTT), terminais de contêiner. Ver data/od/acquisition_manifest.json.",
        },
        "groups": GROUPS,
        "fields": ["group", "lon", "lat", "name", "detail", "place", "source"],
        "items": [
            [
                order[i["group"]],
                i["lon"],
                i["lat"],
                i["name"],
                i["detail"],
                i["place"],
                i["source"],
            ]
            for i in items
        ],
    }
    manifest = {
        "schema": "geoinfra.od.context_manifest/1",
        "snapshot": snapshot.name,
        "ipr_service": IPR_SERVICE,
        "ipr_layers": report,
        "emitters": len(emitters),
        "terminals": len(terminals),
        "terminals_dropped_outside_brazil": terminals_outside_brazil,
        "counts_by_group": {
            g["id"]: sum(1 for i in items if i["group"] == g["id"]) for g in GROUPS
        },
        "licence_note": "IPR/PUCRS: uso não comercial com citação; decisão do responsável de 13/12/2026 autoriza o uso no portal (docs/data/ipr-ccus-platform.md). Nenhum valor de emissão é publicado.",
        "output": str(OUT.relative_to(ROOT).as_posix()),
    }
    return payload, manifest


def latest_snapshot() -> Path:
    base = data_path("data/raw/ipr_ccus")
    found = sorted(
        p for p in base.iterdir() if p.is_dir() and (p / "layer_0002").is_dir()
    )
    if not found:
        raise SystemExit(
            f"no IPR snapshot under {base}; run scripts/snapshot_ipr_layers.py first"
        )
    return found[-1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=None)
    args = parser.parse_args()
    payload, manifest = build(args.snapshot or latest_snapshot())
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    manifest["output_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    manifest["output_bytes"] = len(text.encode("utf-8"))
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        json.dumps(
            {
                "items": len(payload["items"]),
                "bytes": manifest["output_bytes"],
                **manifest["counts_by_group"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
