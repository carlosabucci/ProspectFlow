"""Persist CRM metadata atomically in the existing local JSON format."""

import json
from pathlib import Path
from typing import Any, cast

from prospectflow.application.ports.crm import CRMStorageError
from prospectflow.infrastructure.storage.atomic import (
    file_lock,
    save_json_already_locked,
    schema_version,
)


class JsonCRMStatusStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> dict[str, dict[str, Any]]:
        return load_status(self._path)

    def save(self, key: str, entry: dict[str, Any]) -> None:
        update_status(self._path, key, entry)


def load_status(path: Path) -> dict[str, dict[str, Any]]:
    return _load_status(path)


def _load_status(path: Path) -> dict[str, dict[str, Any]]:
    try:
        schema_version(path)
        with path.open(encoding="utf-8") as stream:
            entries = json.load(stream)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, ValueError) as exc:
        raise CRMStorageError("Unable to read the CRM state") from exc
    if not isinstance(entries, dict) or any(
        not isinstance(entry, dict) for entry in entries.values()
    ):
        raise CRMStorageError("CRM state must map lead IDs to records")
    return cast(dict[str, dict[str, Any]], entries)


def update_status(path: Path, lead_id: str, entry: dict[str, Any]) -> None:
    """Lock the read-modify-write across application and worker processes."""
    try:
        with file_lock(path):
            entries = _load_status(path)
            entries[lead_id] = entry
            save_json_already_locked(path, entries)
    except (OSError, ValueError, TypeError) as exc:
        raise CRMStorageError("Unable to store the CRM state") from exc
