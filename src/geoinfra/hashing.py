"""Content hash of a JSON value; no dependencies, shared by the browser engine."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def sha256_value(value: Any) -> str:
    """Hash of a JSON value, independent of key order and layout."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
