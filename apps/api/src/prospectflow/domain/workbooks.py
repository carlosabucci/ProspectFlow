"""Data returned by the existing read-only workbook views."""

from typing import TypedDict


class WorkbookSummary(TypedDict):
    name: str
    nicho: str
    cidade: str
    size: str
    date: str
    rows: str | int


class WorkbookPreview(TypedDict):
    headers: list[object]
    rows: list[list[str]]
    total: int


def format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1048576:
        return f"{size / 1024:.1f} KB"
    return f"{size / 1048576:.1f} MB"
