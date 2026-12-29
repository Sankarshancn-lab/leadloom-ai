"""Render a self-contained offline dashboard from the verified aggregate payload."""

import json
import re
from pathlib import Path

from leadloom_fpr.submission import write_text


def safe_json(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def render_page(root: Path, payload: dict, identifiers: set[str]) -> str:
    folder = root / "week-12"
    template = (folder / "templates/dashboard.html").read_text(encoding="utf-8")
    replacements = {
        "@@DATA@@": safe_json(payload),
        "@@CSS@@": (folder / "assets/dashboard.css").read_text(encoding="utf-8"),
        "@@CORE@@": (folder / "assets/dashboard_core.js").read_text(encoding="utf-8"),
        "@@UI@@": (folder / "assets/dashboard_ui.js").read_text(encoding="utf-8"),
    }
    for key, value in replacements.items():
        if template.count(key) != 1:
            raise ValueError(f"Dashboard template token not unique: {key}")
        template = template.replace(key, value)
    if re.search(r"@@[A-Z]+@@", template):
        raise ValueError("Unresolved dashboard template token")
    identifiers_in_page = set(re.findall(r"[A-Za-z0-9_-]+", template)) & identifiers
    if identifiers_in_page:
        raise ValueError("Dashboard contains row-level identifiers")
    return template


def write_dashboard(root: Path, payload: dict, identifiers: set[str]) -> Path:
    destination = root / "week-12/dashboard/index.html"
    write_text(destination, render_page(root, payload, identifiers))
    return destination
