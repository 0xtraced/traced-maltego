"""Per-user settings of the local transforms: one file per brand (namespace), private to the user.

    {"site": "https://traced.sh", "brand": "Traced", "ns": "traced", "key": "sk_...", "maxResults": 12}

Read before client/config are imported: the brand's site, name and namespace reach config.py as
environment variables, exactly like on the server.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Optional

#: the settings folder is named after the package (traced-transform → ~/.config/traced-transform)
APP = __name__.split(".")[0].replace("_", "-")
DEFAULT_MAX_RESULTS = 12
#: the site draws at most 40 sources per graph, so more would change nothing
MAX_RESULTS = 40


def base_dir() -> Path:
    if sys.platform == "win32":
        root = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return root / APP


def clean_ns(ns: str) -> str:
    return re.sub(r"[^a-z0-9.]", "", (ns or "").lower()) or "traced"


def brand_dir(ns: str) -> Path:
    return base_dir() / clean_ns(ns)


def load(ns: str) -> Optional[dict[str, Any]]:
    try:
        data = json.loads((brand_dir(ns) / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def save(data: dict[str, Any]) -> Path:
    d = brand_dir(data["ns"])
    d.mkdir(parents=True, exist_ok=True)
    path = d / "settings.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if sys.platform != "win32":
        os.chmod(tmp, 0o600)  # the API key: readable by this user only
    tmp.replace(path)
    return path


def apply_env(data: dict[str, Any]) -> None:
    """Hands the brand to config.py (must run before it is imported)."""
    os.environ["TRACED_BASE_URL"] = str(data["site"]).rstrip("/")
    os.environ["TRACED_BRAND"] = str(data["brand"])
    os.environ["TRACED_NS"] = clean_ns(str(data["ns"]))
