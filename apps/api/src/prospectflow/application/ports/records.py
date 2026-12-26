"""Read and write the legacy JSON records without depending on local files."""

from collections.abc import Callable, Mapping
from typing import Any, Protocol


class Records(Protocol):
    def read(self) -> dict[str, Any]: ...

    def write(self, values: Mapping[str, Any]) -> None: ...

    def update(self, transform: Callable[[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]: ...
