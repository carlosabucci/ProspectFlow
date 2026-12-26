"""Storage contract for the existing CRM records."""

from typing import Any, Protocol


class CRMStorageError(Exception):
    """The existing data could not be read or the update was not stored."""


class CRMStatusStore(Protocol):
    def load(self) -> dict[str, dict[str, Any]]: ...

    def save(self, key: str, entry: dict[str, Any]) -> None: ...
