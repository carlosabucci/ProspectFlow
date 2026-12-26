"""Serialize workspace writes and replace only complete files, on Windows and POSIX."""

import json
import os
import shutil
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl


@contextmanager
def file_lock(path: Path, *, wait: bool = True) -> Iterator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(f".{path.name}.lock")
    with lock_path.open("a+b") as lock:
        if sys.platform == "win32":
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if sys.platform == "win32":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def replace_complete(path: Path, save: Callable[[Path], None]) -> None:
    with NamedTemporaryFile(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
    ) as stream:
        temporary = Path(stream.name)
    try:
        save(temporary)
        with temporary.open("r+b") as written:
            os.fsync(written.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _write_json(path: Path, data: Any) -> None:
    def save(file: Path) -> None:
        with file.open("w", encoding="utf-8") as destination:
            json.dump(data, destination, ensure_ascii=False, indent=2)

    replace_complete(path, save)


def schema_version(path: Path) -> int:
    marker = path.with_name(f".{path.name}.schema.json")
    if not marker.exists():
        return 0
    with marker.open(encoding="utf-8") as source:
        record = json.load(source)
    if (
        not isinstance(record, dict)
        or type(record.get("version")) is not int
        or record["version"] != 1
    ):
        raise ValueError("Unsupported workspace file schema")
    return 1


def mark_version_one(path: Path) -> None:
    """Version 1 keeps the legacy payload shape and backs up its exact bytes once."""
    if schema_version(path) == 1:
        return
    if path.exists():
        backup = path.with_name(f".{path.name}.v0.bak")
        if not backup.exists():

            def save_backup(file: Path) -> None:
                shutil.copyfile(path, file)

            replace_complete(backup, save_backup)
    _write_json(path.with_name(f".{path.name}.schema.json"), {"version": 1})


def save_json_locked(path: Path, data: Any) -> None:
    with file_lock(path):
        save_json_already_locked(path, data)


def save_json_already_locked(path: Path, data: Any) -> None:
    mark_version_one(path)
    _write_json(path, data)


def save_workbook(path: Path, writer: Callable[[str], None]) -> None:
    with file_lock(path):
        mark_version_one(path)
        replace_complete(path, lambda temporary: writer(str(temporary)))
