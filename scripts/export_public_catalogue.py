"""Write catalogue_public.csv: the route catalogue without cave and site columns.

Cave and geological/palaeontological site counts are sensitive (METHODOLOGY E.1)
and never versioned. Every other column is copied unchanged. Only the
alt-sp2-v3-* run folders are processed; catalogue.csv itself is not modified.
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / "data/supply/sp2/alternatives"
SENSITIVE = ("cells_with_cave_record", "cells_with_geo_palaeo_record")


def write_public(src: Path, dst: Path) -> list[str]:
    """Copy ``src`` to ``dst`` without the sensitive columns; return those dropped."""
    with src.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        keep = [c for c in (reader.fieldnames or []) if c not in SENSITIVE]
        dropped = [c for c in SENSITIVE if c in (reader.fieldnames or [])]
        with dst.open("w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, fieldnames=keep, lineterminator="\n")
            writer.writeheader()
            for row in reader:
                writer.writerow({c: row[c] for c in keep})
    return dropped


def main() -> int:
    for folder in sorted(ALT.glob("alt-sp2-v3-*")):
        src = folder / "catalogue.csv"
        if src.is_file():
            dropped = write_public(src, folder / "catalogue_public.csv")
            print(f"{folder.name}: dropped {dropped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
