"""Derived-results layer of the Explorar page, pilot part (SP and ES defaults).

Reads the default request of ``scripts/build_results_summary.py``
(``DEFAULT_REQUEST``), runs the engine in native Python and writes
``site/static/data/derived/pilots.geojson``: the used edges of the alternatives
that have a drawing (SP: b, c and e, preset W1-ibge; ES: a), with the totals of
each one in ``groups``. Alternatives with identical drawings are written once.
Nothing is typed by hand; every value is an engine output. The lines are the
schematic straight segments of the graph (not routes).

    python scripts/build_derived_pilots.py [--out PATH]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_results_summary as brs  # noqa: E402

OUT = brs.ROOT / "site" / "static" / "data" / "derived" / "pilots.geojson"
SP_PRESET = "W1-ibge"  # the default scenario of the briefing
SCHEMA = "geoinfra.derived-pilots/1"
STATUS = (
    "Resultado derivado de triagem: linhas esquemáticas entre nós do grafo, "
    "não são traçados nem infraestrutura observada; custo parcial, "
    "sem validação de engenharia"
)


def _round_coords(coords: Sequence[Sequence[float]]) -> list[list[float]]:
    return [[round(c[0], 4), round(c[1], 4)] for c in coords]


def build() -> dict[str, Any]:
    features: list[dict[str, Any]] = []
    groups: list[dict[str, Any]] = []
    seen: dict[
        str, dict[str, Any]
    ] = {}  # drawing -> group already written (d and e coincide)
    for pilot in brs.pilots_to_run():
        data = brs.run_pilot(pilot)
        rows = [
            r
            for run in data["runs"]
            for r in brs.rows_of(run, pilot, data["crf"], data["om"])
        ]
        for row in rows:
            alt = row["_alt"]
            if pilot == "sp" and row["preset"] != SP_PRESET:
                continue
            drawn = (alt.get("geojson") or {}).get("features", [])
            if not drawn:
                continue
            group = f"{pilot}-{row['alternative']}"
            drawing = json.dumps(
                [f["geometry"]["coordinates"] for f in drawn], separators=(",", ":")
            )
            if drawing in seen:
                seen[drawing].setdefault("same_drawing_as", []).append(
                    row["alternative"]
                )
                continue
            for f in drawn:
                features.append(
                    {
                        "type": "Feature",
                        "properties": {
                            "group": group,
                            "reference": bool(f["properties"].get("reference")),
                            "km": round(float(f["properties"]["km"]), 3),
                        },
                        "geometry": {
                            "type": "LineString",
                            "coordinates": _round_coords(f["geometry"]["coordinates"]),
                        },
                    }
                )
            seen[drawing] = entry = {
                "group": group,
                "pilot": pilot,
                "title": brs.PILOT_TITLE[pilot],
                "preset": row["preset"],
                "alternative": row["alternative"],
                "name": row["name"],
                "status": row["status"],
                "delivered_kt_per_year": row["delivered_kt_per_year"],
                "trunk_km": row["trunk_km"],
                "branch_km": row["branch_km"],
                "annual_cost": row["annual_cost"],
                "lcot": row["lcot"],
                "currency": row["currency"],
                "base_year": row["base_year"],
                "seals": row["seals"],
                "demonstration": pilot == "es",
            }
            groups.append(entry)
    return {
        "type": "FeatureCollection",
        "schema": SCHEMA,
        "crs_note": "lon/lat, EPSG:4674 (SIRGAS 2000), as in the pilot graphs",
        "status": STATUS,
        "generated_by": "scripts/build_derived_pilots.py",
        "groups": groups,
        "features": features,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    payload = build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n",
        encoding="utf-8",
        newline="",
    )
    print(
        f"{args.out}: {len(payload['groups'])} groups, "
        f"{len(payload['features'])} lines, "
        f"{args.out.stat().st_size / 1e3:.0f} kB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
