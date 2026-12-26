"""Single resolution point for the raw data kept outside the repository.

Versioned files keep naming raw inputs ``data/raw/...``. That is a logical name: the
file lives under ``$GEOINFRA_DATA_ROOT/raw/``.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VARIABLE = "GEOINFRA_DATA_ROOT"
# "<" and ">" are not valid in Windows file names, so any use of an unset root fails
# with the variable name in the error instead of falling back to another folder.
UNSET = f"<set {VARIABLE}>"


def raw_root() -> Path:
    """Folder that holds the raw data."""
    return Path(os.environ.get(VARIABLE) or UNSET) / "raw"


def data_path(name: str | Path) -> Path:
    """File for a repository-relative name."""
    text = Path(name).as_posix()
    if text == "data/raw" or text.startswith("data/raw/"):
        return raw_root() / text[len("data/raw/") :]
    return ROOT / name


def logical_name(path: Path) -> str:
    """Repository-relative name of a file, the inverse of ``data_path``."""
    raw = raw_root()
    if path.is_relative_to(raw):
        return (Path("data/raw") / path.relative_to(raw)).as_posix()
    return path.relative_to(ROOT).as_posix()
