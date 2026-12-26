"""Verify workbook scope with disposable, provider-free fixtures."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from prospectflow.infrastructure.excel.workbooks import LocalWorkbookStore, outreach_workbook


class WorkbookAccessTest(TestCase):
    def test_selected_workbook_must_belong_to_a_supported_directory(self) -> None:
        with TemporaryDirectory() as work:
            folder = Path(work)
            leads = folder / "leads"
            leads.mkdir()
            selected = leads / "São José.xlsx"
            selected.touch()
            other = folder / "other.xlsx"
            other.touch()
            notes = leads / "notes.txt"
            notes.touch()
            store = LocalWorkbookStore(leads)
            self.assertEqual(store.download(selected.name), selected.resolve())
            self.assertIsNone(store.download(notes.name))
            self.assertIsNone(store.download(str(other)))
            self.assertEqual(outreach_workbook(str(selected), leads), selected.resolve())
            self.assertIsNone(outreach_workbook(str(other), leads))
            self.assertEqual(outreach_workbook(str(other), leads, folder), other.resolve())
