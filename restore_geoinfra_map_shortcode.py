#!/usr/bin/env python3
"""Restore the missing Hugo map shortcode invocation on /explorar/."""
from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path
from tempfile import gettempdir

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "site" / "content" / "explorar" / "index.md"
SHORTCODE = ROOT / "site" / "layouts" / "shortcodes" / "mapa.html"
TOKEN = "{{< mapa >}}"


def main() -> int:
    if not PAGE.is_file():
        print(f"ERRO: arquivo não encontrado: {PAGE}", file=sys.stderr)
        return 2
    if not SHORTCODE.is_file():
        print(f"ERRO: shortcode não encontrado: {SHORTCODE}", file=sys.stderr)
        return 2

    text = PAGE.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n")
    if TOKEN in normalized:
        print("OK: chamada do shortcode do mapa já existe; nenhum arquivo alterado.")
        return 0

    lines = normalized.splitlines()
    if not lines or lines[0].strip() != "+++":
        print("ERRO: front matter TOML não encontrado no início da página.", file=sys.stderr)
        return 2

    try:
        closing = lines.index("+++", 1)
    except ValueError:
        print("ERRO: fechamento do front matter TOML não encontrado.", file=sys.stderr)
        return 2

    front_matter = "\n".join(lines[: closing + 1])
    if "mapPage = true" not in front_matter:
        print("ERRO: a página não declara mapPage = true; nada foi alterado.", file=sys.stderr)
        return 2

    # Insert shortcode immediately after front matter, before explanatory text.
    body = lines[closing + 1 :]
    while body and not body[0].strip():
        body.pop(0)
    updated_lines = lines[: closing + 1] + ["", TOKEN, ""] + body
    updated = "\n".join(updated_lines).rstrip() + "\n"

    backup_dir = Path(gettempdir()) / f"GeoINFRA-map-shortcode-backup-{datetime.now():%Y%m%d-%H%M%S}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PAGE, backup_dir / "explorar-index.md")
    PAGE.write_text(updated, encoding="utf-8", newline="\n")

    print("CORRIGIDO: site/content/explorar/index.md")
    print(f"Shortcode inserido: {TOKEN}")
    print(f"Backup: {backup_dir / 'explorar-index.md'}")
    print("Nenhum outro arquivo foi alterado. Nenhum comando Git foi executado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
