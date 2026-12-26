"""Persist CRM metadata atomically in the existing local JSON format."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Any, cast

from prospectflow.application.ports.crm import CRMStorageError

_STATE_LOCK = Lock()


class JsonCRMStatusStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> dict[str, dict[str, Any]]:
        return load_status(self._path)

    def save(self, key: str, entry: dict[str, Any]) -> None:
        update_status(self._path, key, entry)


def load_status(path: Path) -> dict[str, dict[str, Any]]:
    with _STATE_LOCK:
        return _load_status(path)


def _load_status(path: Path) -> dict[str, dict[str, Any]]:
    try:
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
    """Serialize read-modify-write within this process and replace only complete files."""
    with _STATE_LOCK:
        entries = _load_status(path)
        entries[lead_id] = entry
        temporary: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                json.dump(entries, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
        except (OSError, ValueError, TypeError) as exc:
            raise CRMStorageError("Unable to store the CRM state") from exc
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    # Cleanup failure must not mask the original storage error.
                    pass
