"""Persist CRM metadata in the existing local JSON format."""

import json
from pathlib import Path
from typing import Any, cast


def load_status(path: Path) -> dict[str, dict[str, Any]]:
    try:
        if path and path.exists():
            with open(path, encoding="utf-8") as f:
                return cast(dict[str, dict[str, Any]], json.load(f))
    except Exception:
        pass
    return {}


def save_status(path: Path, crm: dict[str, dict[str, Any]]) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(crm, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
