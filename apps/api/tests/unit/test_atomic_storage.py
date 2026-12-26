"""Exercise concurrent writes and recovery without real workspace data."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from prospectflow.infrastructure.storage.atomic import save_workbook
from prospectflow.infrastructure.storage.records import JsonRecords


class AtomicStorageTest(TestCase):
    def test_concurrent_updates_keep_all_records_and_original_backup(self) -> None:
        with TemporaryDirectory() as directory:
            file = Path(directory) / "state.json"
            legacy = b'{"original":true}\n'
            file.write_bytes(legacy)
            store = JsonRecords(file)

            def insert(index: int) -> None:
                store.update(lambda entries: {**entries, str(index): index})

            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(insert, range(30)))
            self.assertEqual(store.read(), {"original": True, **{str(i): i for i in range(30)}})
            self.assertEqual(file.with_name(".state.json.v0.bak").read_bytes(), legacy)
            self.assertEqual(
                json.loads(file.with_name(".state.json.schema.json").read_bytes()), {"version": 1}
            )

    def test_corrupt_json_is_not_replaced(self) -> None:
        with TemporaryDirectory() as directory:
            file = Path(directory) / "state.json"
            file.write_bytes(b"incomplete")
            with self.assertRaises(ValueError):
                JsonRecords(file).write({"replacement": True})
            self.assertEqual(file.read_bytes(), b"incomplete")

    def test_failed_workbook_save_leaves_last_complete_file(self) -> None:
        with TemporaryDirectory() as directory:
            file = Path(directory) / "leads.xlsx"
            file.write_bytes(b"existing-workbook")

            def interrupted(target: str) -> None:
                Path(target).write_bytes(b"incomplete-workbook")
                raise OSError("simulated disk failure")

            with self.assertRaises(OSError):
                save_workbook(file, interrupted)
            self.assertEqual(file.read_bytes(), b"existing-workbook")
            self.assertEqual(
                file.with_name(".leads.xlsx.v0.bak").read_bytes(), b"existing-workbook"
            )
