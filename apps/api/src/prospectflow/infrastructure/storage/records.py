"""Read and update JSON files without overwriting corrupt workspace data."""

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from prospectflow.infrastructure.storage.atomic import (
    file_lock,
    save_json_already_locked,
    schema_version,
)


class JsonRecords:
    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> dict[str, Any]:
        schema_version(self._path)
        with self._path.open(encoding="utf-8") as source:
            record = json.load(source)
        if not isinstance(record, dict):
            raise ValueError("Workspace records must be an object")
        return dict(record)

    def update(self, transform: Callable[[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]:
        with file_lock(self._path):
            try:
                previous = self.read()
            except FileNotFoundError:
                previous = {}
            values = transform(previous)
            save_json_already_locked(self._path, values)
            return values

    def write(self, values: Mapping[str, Any]) -> None:
        self.update(lambda _: dict(values))
