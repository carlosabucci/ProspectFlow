"""Keep the existing JSON filenames and on-disk layout."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast


class JsonRecords:
    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> dict[str, Any]:
        with self._path.open(encoding="utf-8") as source:
            return cast(dict[str, Any], json.load(source))

    def write(self, values: Mapping[str, Any]) -> None:
        with self._path.open("w", encoding="utf-8") as destination:
            json.dump(values, destination, ensure_ascii=False, indent=2)
