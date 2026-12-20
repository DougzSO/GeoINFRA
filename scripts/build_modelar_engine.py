"""Build the browser engine wheel (costs, netopt, parameters, pilot reader).

The wheel is pure Python and deterministic: same sources, same bytes. It holds no
geospatial data and no pilot data; those are fetched by the page. Usage::

    python scripts/build_modelar_engine.py [--out site/static/modelar/engine]
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "geoinfra"
DIST = "geoinfra_engine"
VERSION = "0.1.0"
STAMP = (2026, 1, 1, 0, 0, 0)

MODULES = (
    "engine.py",
    "hashing.py",
    "netopt.py",
    "od_pricing.py",
    "parameters.py",
    "pilot_reader.py",
)
PACKAGES = ("costs",)
DATA = {  # file -> geoinfra/_data/<file>
    "cost-parameters.json": ROOT / "data" / "assumptions" / "cost-parameters.json",
    "cost-indices.json": ROOT / "data" / "assumptions" / "cost-indices.json",
    "parameter-registry.json": ROOT
    / "data"
    / "assumptions"
    / "parameter-registry.json",
}
INIT = '"""GeoINFRA browser engine (subset of geoinfra)."""\n\n__version__ = "%s"\n'


def _members() -> dict[str, bytes]:
    files: dict[str, bytes] = {"geoinfra/__init__.py": (INIT % VERSION).encode()}
    for name in MODULES:
        files[f"geoinfra/{name}"] = (SRC / name).read_bytes()
    for package in PACKAGES:
        for path in sorted((SRC / package).glob("*.py")):
            files[f"geoinfra/{package}/{path.name}"] = path.read_bytes()
    for name, path in DATA.items():
        files[f"geoinfra/_data/{name}"] = path.read_bytes()
    return files


def _record(files: dict[str, bytes], dist_info: str) -> bytes:
    lines = []
    for name, data in files.items():
        digest = (
            base64.urlsafe_b64encode(hashlib.sha256(data).digest())
            .rstrip(b"=")
            .decode()
        )
        lines.append(f"{name},sha256={digest},{len(data)}")
    lines.append(f"{dist_info}/RECORD,,")
    return ("\n".join(lines) + "\n").encode()


def compile_pilots(out: Path) -> dict[str, object]:
    """Compile ``data/pilots/<id>/pilot.yaml`` to JSON, only when run_in_portal is true.

    Pilots that may not run in the portal are listed with their reason and no JSON.
    """
    import yaml  # build-time only; the wheel and the browser never import it

    target = out / "pilots"
    target.mkdir(parents=True, exist_ok=True)
    compiled: dict[str, object] = {}
    blocked: dict[str, str] = {}
    for source in sorted((ROOT / "data" / "pilots").glob("*/pilot.yaml")):
        document = yaml.safe_load(source.read_text(encoding="utf-8"))
        pilot_id = document["pilot_id"]
        path = target / f"{pilot_id}.json"
        if document.get("run_in_portal") is not True:
            blocked[pilot_id] = " ".join(
                str(document.get("run_in_portal_reason", "")).split()
            )
            path.unlink(missing_ok=True)
            continue
        text = json.dumps(document, sort_keys=True, ensure_ascii=False, indent=1) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        compiled[pilot_id] = {
            "file": f"pilots/{path.name}",
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        }
    return {"compiled": compiled, "blocked": blocked}


def build(out: Path) -> Path:
    files = _members()
    dist_info = f"{DIST}-{VERSION}.dist-info"
    files[f"{dist_info}/METADATA"] = (
        f"Metadata-Version: 2.1\nName: {DIST}\nVersion: {VERSION}\n"
        "Summary: GeoINFRA browser engine (costs, netopt)\n"
        "Requires-Dist: numpy\nRequires-Dist: scipy\n"
    ).encode()
    files[f"{dist_info}/WHEEL"] = (
        b"Wheel-Version: 1.0\nGenerator: build_modelar_engine\n"
        b"Root-Is-Purelib: true\nTag: py3-none-any\n"
    )
    files[f"{dist_info}/RECORD"] = _record(files, dist_info)
    out.mkdir(parents=True, exist_ok=True)
    wheel = out / f"{DIST}-{VERSION}-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    # Same bytes as the wheel's copy: the page builds its parameter panel from it.
    costs = out / "cost-parameters.json"
    # LF always: the repository stores LF, so the hash is the same on every OS.
    costs.write_bytes(DATA["cost-parameters.json"].read_bytes().replace(b"\r\n", b"\n"))
    manifest = {
        "cost_parameters": {
            "file": costs.name,
            "sha256": hashlib.sha256(costs.read_bytes()).hexdigest(),
        },
        "wheel": wheel.name,
        "bytes": wheel.stat().st_size,
        "sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "version": VERSION,
        "pilots": compile_pilots(out),
        "contains": sorted(n for n in files if not n.startswith(dist_info)),
    }
    (out / "engine.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return wheel


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "site" / "static" / "modelar" / "engine"
    )
    wheel = build(parser.parse_args().out)
    print(f"{wheel} ({wheel.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
