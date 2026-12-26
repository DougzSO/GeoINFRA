"""SP-1C: qualify the Sao Paulo CO2 supply and prepare the SP-2 inputs.

Reads local files only (nothing is downloaded): the SP-0 inventory, the IPR
attribute snapshot, ANP ethanol capacity and production and the IBGE municipal
mesh. It computes no flows, routes or costs.

Every per-plant quantity here is a scenario built from authorised capacity, not an
observed emission (quality class C), or is left empty (class D). The state total
computed from observed production (class B) is allocated by hydrated capacity, so
the plant values never add up to more than the state total.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import io
import json
import os
import re
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from geoinfra.paths import data_path

if TYPE_CHECKING:
    import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "data/networks/pilot_sp/plants.csv"
IPR = data_path("data/raw/ipr_ccus/2026-12-13/layer_0004/page_0000.json")
OUT = ROOT / "data/supply/sp1c"

ANP_PANEL = "raw/sp/supply/anp/pb-da-etanol.zip"
ANP_PRODUCTION = "raw/sp/supply/anp/producao-etanol-anidro-hidratado-m3-2012-2026.csv"
MESH = "raw/sp/supply/ibge/sp_municipios.geojson"
MESH_NAMES = "raw/sp/supply/ibge/sp_municipios_nomes.json"

# C6H12O6 -> 2 C2H5OH + 2 CO2: mass of CO2 per mass of ethanol.
CO2_PER_ETHANOL = 44.009 / 46.068
# t of pure ethanol per m3 of product: specific mass at 20 degC times ethanol mass
# fraction of the ANP fuel specification (anhydrous: limits 791.5 kg/m3 and 99.3%;
# hydrated: middle of 805.2-811.2 kg/m3 and 92.5-94.6%).
ETHANOL_T_PER_M3 = {"anhydrous": 0.7915 * 0.993, "hydrated": 0.8082 * 0.9355}
T_CO2_PER_M3 = {k: v * CO2_PER_ETHANOL for k, v in ETHANOL_T_PER_M3.items()}
YEARS = range(2021, 2026)
CAPTURE = {"low": 0.85, "central": 0.95, "high": 1.00}
LEVELS = tuple(CAPTURE)
MATCH_MONTH = "05/2022"  # ANP snapshot that reproduces the inventory capacities
BASE_MONTH = "12/2025"  # latest full year of production


def normalise(text: str) -> str:
    """Upper case without accents or punctuation, for name comparison."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", plain.upper()).split())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_capacity(path: Path) -> pd.DataFrame:
    """ANP authorised capacity per producer and month, Sao Paulo only."""
    import pandas as pd

    with zipfile.ZipFile(path) as archive:
        frame = pd.concat(
            pd.read_csv(io.BytesIO(archive.read(name)), encoding="utf-8-sig", dtype=str)
            for name in archive.namelist()
            if "Capacidade" in name
        )
    frame.columns = ["month", "name", "cnpj", "region", "state", "city", "a", "h"]
    for column in ("a", "h"):
        text = frame[column].str.replace(".", "", regex=False).str.replace(",", ".")
        frame[column] = pd.to_numeric(text, errors="coerce").fillna(0)
    return frame[frame.state == "São Paulo"].reset_index(drop=True)


def match(plants: list[dict], producers: list[dict]) -> dict[str, tuple[str, str]]:
    """One-to-one inventory-to-ANP matching; ambiguous cases stay unmatched.

    Each record needs ``key``, ``city`` (normalised), ``a`` and ``h``. A tier is
    applied only where its criterion points to exactly one record on each side.
    """
    tiers = (
        ("municipality_and_capacity", lambda r: (r["city"], r["a"], r["h"])),
        ("municipality_and_hydrated", lambda r: (r["city"], r["h"])),
        ("capacity_only", lambda r: (r["a"], r["h"])),
        ("municipality_only", lambda r: r["city"]),
    )
    result: dict[str, tuple[str, str]] = {}
    used: set[str] = set()
    for tier, key in tiers:
        left = [p for p in plants if p["key"] not in result and p["a"] + p["h"] > 0]
        right = [p for p in producers if p["key"] not in used]
        lc, rc = Counter(map(key, left)), Counter(map(key, right))
        lookup = {key(r): r for r in right if rc[key(r)] == 1}
        for plant in left:
            k = key(plant)
            if lc[k] == 1 and k in lookup and lookup[k]["key"] not in used:
                result[plant["key"]] = (lookup[k]["key"], tier)
                used.add(lookup[k]["key"])
    return result


def drop_superseded(producers: list[dict], current: set[str]) -> list[dict]:
    """Remove a registration that duplicates one still authorised.

    During company transfers ANP lists the same installation under two CNPJs
    (same municipality and capacities).
    """
    kept = {(p["city"], p["a"], p["h"]) for p in producers if p["key"] in current}
    return [
        p
        for p in producers
        if p["key"] in current or (p["city"], p["a"], p["h"]) not in kept
    ]


def fermentation_co2_t(anhydrous_m3: float, hydrated_m3: float) -> float:
    """Theoretical gross CO2 (t) of the fermentation that made these volumes."""
    return (
        anhydrous_m3 * T_CO2_PER_M3["anhydrous"]
        + hydrated_m3 * T_CO2_PER_M3["hydrated"]
    )


def state_check(production: pd.DataFrame, capacity: pd.DataFrame) -> list[dict]:
    """Observed state production, its CO2 and the authorised capacity, by year."""
    rows = []
    for year in YEARS:
        month = capacity[capacity.month.str.endswith(str(year))]
        hydrated = month.groupby("month").h.sum().mean()
        values = production[production.year == year]
        volume = values.groupby("product").volume.sum()
        anhydrous, wet = volume["anhydrous"], volume["hydrated"]
        mass = sum(volume[k] * ETHANOL_T_PER_M3[k] for k in ETHANOL_T_PER_M3)
        rows.append(
            {
                "year": year,
                "anhydrous_m3": round(anhydrous),
                "hydrated_m3": round(wet),
                "production_m3": round(anhydrous + wet),
                "ethanol_mass_kt": round(mass / 1000),
                "fermentation_co2_gross_kt": round(
                    fermentation_co2_t(anhydrous, wet) / 1000
                ),
                "mean_hydrated_capacity_m3d": round(hydrated),
                "effective_days_on_hydrated": round((anhydrous + wet) / hydrated, 1),
                "class": "B (state total only)",
                "source": "ANP production and capacity; fermentation stoichiometry",
            }
        )
    return rows


def state_levels(checks: list[dict]) -> dict[str, dict[str, float]]:
    """Low, central and high state totals (kt/y) from the observed years."""
    gross = [r["fermentation_co2_gross_kt"] for r in checks]
    values = {
        "low": min(gross),
        "central": sum(gross) / len(gross),
        "high": max(gross),
    }
    return {
        "gross": values,
        "supply": {k: v * CAPTURE[k] for k, v in values.items()},
    }


def seasonal(production: pd.DataFrame) -> list[dict]:
    values = production[production.year.isin(YEARS)]
    by_month = values.groupby("month").volume.sum() / values.volume.sum()
    return [
        {
            "month": int(month),
            "share_of_annual": round(float(share), 4),
            "rate_over_annual_mean": round(
                float(share) * 365 / calendar.monthrange(2025, int(month))[1], 2
            ),
            "basis": "SP ethanol production 2021-2025 (ANP)",
        }
        for month, share in by_month.items()
    ]


def allocate(capacity: float, total: float, levels: dict) -> dict[str, float]:
    """One plant's share of the state totals, by authorised hydrated capacity."""
    share = capacity / total
    row = {"capacity_share": round(share, 6)}
    for kind, values in levels.items():
        for name in LEVELS:
            row[f"{kind}_{name}_kt"] = round(values[name] * share, 3)
    return row


def build(data_root: Path, out: Path) -> dict:
    import pandas as pd
    import shapely
    from shapely.geometry import Point, shape

    out.mkdir(parents=True, exist_ok=True)
    capacity = read_capacity(data_root / ANP_PANEL)

    raw = pd.read_csv(
        data_root / ANP_PRODUCTION, sep=";", encoding="utf-8-sig", decimal=","
    )
    raw = raw[raw["UNIDADE DA FEDERAÇÃO"] == "SÃO PAULO"]
    months = "JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split()
    production = pd.DataFrame(
        {
            "year": raw.ANO.astype(int),
            "month": raw["MÊS"].map({m: i + 1 for i, m in enumerate(months)}),
            "product": raw["PRODUTO"].map(
                lambda v: "anhydrous" if "ANIDRO" in normalise(v) else "hydrated"
            ),
            "volume": pd.to_numeric(raw["PRODUÇÃO"], errors="coerce"),
        }
    )

    checks = state_check(production, capacity)
    levels = state_levels(checks)
    profile = seasonal(production)
    peak = max(r["rate_over_annual_mean"] for r in profile)

    names = {
        str(m["id"]): m["nome"]
        for m in json.loads((data_root / MESH_NAMES).read_text("utf-8"))
    }
    mesh = [
        (names[str(f["properties"]["codarea"])], shape(f["geometry"]))
        for f in json.loads((data_root / MESH).read_text("utf-8"))["features"]
    ]
    tree = shapely.STRtree([g for _, g in mesh])

    def municipality(lon: float, lat: float) -> str:
        point = Point(lon, lat)
        hits = tree.query(point, predicate="intersects")
        index = int(hits[0]) if len(hits) else int(tree.nearest(point))
        return mesh[index][0]

    attributes = {
        f["attributes"]["FID"]: f["attributes"]
        for f in json.loads(IPR.read_text("utf-8"))["features"]
    }
    with INVENTORY.open(encoding="utf-8", newline="") as stream:
        inventory = list(csv.DictReader(stream))

    reference = capacity[capacity.month == MATCH_MONTH].set_index("cnpj")
    latest = capacity[capacity.month == BASE_MONTH].set_index("cnpj")
    producers = [
        {"key": cnpj, "city": normalise(r.city), "a": int(r.a), "h": int(r.h)}
        for cnpj, r in reference.iterrows()
    ]
    producers = drop_superseded(producers, set(latest.index))
    total_h = float(latest.h.sum())
    plants = []
    for row in inventory:
        a = attributes[int(row["plant_id"].split("-")[-1])]
        lon, lat = float(row["lon"]), float(row["lat"])
        plants.append(
            {
                "key": row["plant_id"],
                "city": normalise(municipality(lon, lat)),
                "city_name": municipality(lon, lat),
                "a": int(a["CpEtA_m3d"]),
                "h": int(a["CpEtH_m3d"]),
                "power_kw": a["Pot_Cog"],
                "power_source": a["Fonte_Cog"].strip(),
                "row": row,
            }
        )
    matches = match(plants, producers)

    positions = Counter((p["row"]["lat"], p["row"]["lon"]) for p in plants)
    repeated = Counter(p["row"]["name"] for p in plants)
    facilities, emissions, scenarios, readiness = [], [], [], []

    def add_emission(key, stream, value, year, method, source, grade):
        emissions.append(
            {
                "facility_id": key,
                "stream": stream,
                "value_kt_co2": value,
                "base_year": year,
                "method": method,
                "source": source,
                "class": grade,
            }
        )

    for plant in plants:
        row, key = plant["row"], plant["key"]
        cnpj, tier = matches.get(key, ("", "unmatched"))
        current = latest.loc[cnpj] if cnpj in latest.index else None
        ethanol = row["subsector"] == "Etanol"
        hydrated = None
        basis = ""
        if current is not None and current.h > 0:
            hydrated, basis = float(current.h), f"ANP {BASE_MONTH}"
        elif not cnpj and ethanol and plant["h"] > 0:
            basis = "inventory capacity only; not confirmed in ANP, not estimated"
        flags = [f for f in (row["quality_flags"],) if f]
        if repeated[row["name"]] > 1 and row["quality_flags"] == "":
            flags.append("repeated name")
        if cnpj and current is not None and current.a > current.h:
            flags.append("anhydrous capacity above hydrated (not used)")
        if positions[(row["lat"], row["lon"])] > 1:
            flags.append("position shared with another record")
        if cnpj and current is None:
            flags.append(f"no ANP authorisation in {BASE_MONTH}")
        grade = "C" if hydrated else "D"
        facilities.append(
            {
                "facility_id": key,
                "name_inventory": row["name"],
                "name_anp": reference.loc[cnpj]["name"] if cnpj else "",
                "cnpj": cnpj,
                "municipality": plant["city_name"],
                "lat": row["lat"],
                "lon": row["lon"],
                "subsector": row["subsector"],
                "capacity_hydrated_m3d": hydrated if hydrated else "",
                "capacity_basis": basis,
                "inventory_anhydrous_m3d": plant["a"],
                "inventory_hydrated_m3d": plant["h"],
                "cogeneration_power_kw": plant["power_kw"] or "",
                "cogeneration_power_source": plant["power_source"],
                "anp_match": tier,
                "located": "yes",
                "flags": "; ".join(flags),
                "class": grade,
            }
        )
        if float(row["co2_fermentation_kt"]) > 0:
            add_emission(
                key,
                "fermentation (inventory)",
                row["co2_fermentation_kt"],
                "capacity of about 2022; no emission year",
                "127.09 t per m3/d of A+H capacity (reconstructed); "
                "double counts, withdrawn from use",
                "IPR CCUS Brasil, layers 4 and 7",
                "D",
            )
        if float(row["co2_cogeneration_kt"]) > 0:
            add_emission(
                key,
                "cogeneration combustion (inventory)",
                row["co2_cogeneration_kt"],
                "unknown",
                "1.443 t per kW installed (reconstructed); method not documented",
                "IPR CCUS Brasil, layers 4 and 7",
                "D",
            )
        if not float(row["co2_fermentation_kt"]) and float(row["co2_total_kt"]) > 0:
            if not float(row["co2_cogeneration_kt"]):
                add_emission(
                    key,
                    "other (inventory total only)",
                    row["co2_total_kt"],
                    "unknown",
                    "not documented",
                    "IPR CCUS Brasil, layers 4 and 7",
                    "D",
                )
        record = {"facility_id": key, "class": grade, "capacity_basis": basis}
        empty = dict.fromkeys(allocate(0, total_h, levels), "")
        record.update(allocate(hydrated, total_h, levels) if hydrated else empty)
        scenarios.append(record)
        readiness.append(
            {
                "facility_id": key,
                "located": "yes",
                "in_sp1b_network": "yes" if float(row["co2_total_kt"]) > 0 else "no",
                "capacity": "yes" if hydrated else "no",
                "scenario": "yes" if hydrated else "no",
                "sp2_use": "scenario supply" if hydrated else "no supply value",
            }
        )

    matched = {cnpj for cnpj, _ in matches.values()}
    for cnpj, r in latest.iterrows():
        if cnpj in matched or r.h <= 0:
            continue
        key = f"SP-ANP-{cnpj}"
        facilities.append(
            {
                "facility_id": key,
                "name_inventory": "",
                "name_anp": r["name"],
                "cnpj": cnpj,
                "municipality": r.city,
                "lat": "",
                "lon": "",
                "subsector": "Etanol",
                "capacity_hydrated_m3d": float(r.h),
                "capacity_basis": f"ANP {BASE_MONTH}",
                "inventory_anhydrous_m3d": "",
                "inventory_hydrated_m3d": "",
                "cogeneration_power_kw": "",
                "cogeneration_power_source": "",
                "anp_match": "anp_only",
                "located": "no",
                "flags": "possible counterpart among unmatched inventory units",
                "class": "C",
            }
        )
        record = {"facility_id": key, "class": "C"}
        record["capacity_basis"] = f"ANP {BASE_MONTH}"
        record.update(allocate(float(r.h), total_h, levels))
        scenarios.append(record)
        readiness.append(
            {
                "facility_id": key,
                "located": "no",
                "in_sp1b_network": "no",
                "capacity": "yes",
                "scenario": "yes",
                "sp2_use": "state total only until located",
            }
        )

    write_csv(out / "facilities.csv", facilities)
    write_csv(out / "emissions.csv", emissions)
    write_csv(out / "scenarios.csv", scenarios)
    write_csv(out / "readiness.csv", readiness)
    write_csv(out / "state_check.csv", checks)
    write_csv(out / "seasonal_profile.csv", profile)

    by_id = {r["facility_id"]: r for r in scenarios}
    nodes = {r["facility_id"] for r in readiness if r["in_sp1b_network"] == "yes"}
    supply_rows = []
    for f in facilities:
        value = by_id[f["facility_id"]]
        central = value["supply_central_kt"]
        supply_rows.append(
            {
                "facility_id": f["facility_id"],
                "located": f["located"],
                "lat": f["lat"],
                "lon": f["lon"],
                "class": f["class"],
                "in_sp1b_network": "yes" if f["facility_id"] in nodes else "no",
                "supply_low_kt": value["supply_low_kt"],
                "supply_central_kt": central,
                "supply_high_kt": value["supply_high_kt"],
                "july_peak_central_t_per_d": ""
                if central == ""
                else round(central * 1000 / 365 * peak, 1),
                "production_years": "2021-2025",
                "capacity_month": BASE_MONTH,
                "peak_factor_scope": "state profile, not plant specific",
            }
        )
    write_csv(out / "sp2_supply.csv", supply_rows)

    balance = []
    for name in LEVELS:
        placed = {
            flag: sum(
                r[f"supply_{name}_kt"]
                for r in supply_rows
                if r["located"] == flag and r["class"] == "C"
            )
            for flag in ("yes", "no")
        }
        balance.append(
            {
                "scenario": name,
                "state_gross_kt": round(levels["gross"][name], 1),
                "capture_fraction": CAPTURE[name],
                "state_potential_supply_kt": round(levels["supply"][name], 1),
                "located_plants_kt": round(placed["yes"], 1),
                "unlocated_plants_kt": round(placed["no"], 1),
                "unallocated_kt": round(
                    levels["supply"][name] - placed["yes"] - placed["no"], 1
                )
                + 0.0,
                "replan_receiving_capacity_kt": "",
            }
        )
    write_csv(out / "sp2_balance.csv", balance)

    groups = {
        "inventory, ANP-matched": lambda f: f["located"] == "yes" and f["cnpj"],
        "inventory, not matched": lambda f: f["located"] == "yes" and not f["cnpj"],
        "ANP only, not located": lambda f: f["located"] == "no",
    }
    coverage = []
    for label, keep in groups.items():
        chosen = [f for f in facilities if keep(f)]
        with_value = [f for f in chosen if f["class"] == "C"]
        row = {"group": label, "facilities": len(chosen)}
        row["with_scenario"] = len(with_value)
        row["without_value"] = len(chosen) - len(with_value)
        for name in LEVELS:
            column = f"supply_{name}_kt"
            row[column] = round(
                sum(by_id[f["facility_id"]][column] for f in with_value)
            )
        coverage.append(row)
    write_csv(out / "coverage.csv", coverage)

    manifest = {
        "script": "scripts/build_sp1c_supply.py",
        "allocation": "state total by authorised hydrated capacity",
        "capture_fraction": CAPTURE,
        "t_co2_per_m3": {k: round(v, 4) for k, v in T_CO2_PER_M3.items()},
        "state_hydrated_capacity_m3d": total_h,
        "july_peak_factor": peak,
        "match_month": MATCH_MONTH,
        "base_month": BASE_MONTH,
        "match_tiers": dict(Counter(f["anp_match"] for f in facilities)),
        "inputs": {
            **{
                p: sha256(data_root / p)
                for p in (ANP_PANEL, ANP_PRODUCTION, MESH, MESH_NAMES)
            },
            "data/networks/pilot_sp/plants.csv": sha256(INVENTORY),
        },
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return {"coverage": coverage, "manifest": manifest, "checks": checks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=os.environ.get("GEOINFRA_DATA_ROOT"))
    args = parser.parse_args(argv)
    if not args.root:
        parser.error("set --root or GEOINFRA_DATA_ROOT")
    result = build(Path(args.root), OUT)
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
