"""Defensive checks for local CRM data integrity and HTTP save errors."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from prospectflow import app as server
from prospectflow.demo import demo_storage
from prospectflow.infrastructure.storage.crm_state import load_status


class CRMStorageTest(TestCase):
    def test_bad_existing_json_is_not_overwritten(self) -> None:
        with TemporaryDirectory() as folder, demo_storage(Path(folder)):
            path = Path(folder) / "crm_status.json"
            damaged = "incomplete backup data"
            path.write_text(damaged, encoding="utf-8")
            client = server.app.test_client()
            response = client.patch(
                "/api/crm/status", json={"id": "lead@example.invalid", "status": "interessado"}
            )
            self.assertEqual(response.status_code, 503)
            self.assertEqual(path.read_text(encoding="utf-8"), damaged)
            self.assertEqual(client.get("/api/crm").status_code, 503)

    def test_write_failure_does_not_claim_success(self) -> None:
        with TemporaryDirectory() as folder, demo_storage(Path(folder)):
            (Path(folder) / "crm_status.json").mkdir()
            response = server.app.test_client().patch(
                "/api/crm/status", json={"id": "lead@example.invalid", "status": "interessado"}
            )
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("ok", response.json or {})

    def test_parallel_updates_to_different_leads_are_preserved(self) -> None:
        with TemporaryDirectory() as folder, demo_storage(Path(folder)):

            def update(index: int) -> int:
                return (
                    server.app.test_client()
                    .patch(
                        "/api/crm/status",
                        json={"id": f"lead-{index}@example.invalid", "status": "contatado"},
                    )
                    .status_code
                )

            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(list(pool.map(update, range(12))), [200] * 12)
            self.assertEqual(len(load_status(Path(folder) / "crm_status.json")), 12)
