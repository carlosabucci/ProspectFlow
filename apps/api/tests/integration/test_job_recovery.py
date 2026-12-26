"""A restart reflects interruption and never launches a provider."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from prospectflow import app as server
from prospectflow.infrastructure.storage.jobs import JobJournal


class JobRecoveryTest(TestCase):
    def test_restart_marks_previous_outreach_interrupted_without_launching_any_worker(self) -> None:
        with TemporaryDirectory() as directory:
            home = Path(directory)
            journal = JobJournal(home / "data" / "logs" / "jobs.json")
            journal.mark("outreach", "running")
            state = {"running": False, "stats": {}, "progress": {}, "logs": []}
            with (
                patch.multiple(server, BASE_DIR=home, _send_state=state),
                patch.dict(server._state),
                patch.dict(server._autoconv_state),
                patch.object(server.threading, "Thread") as runner,
            ):
                server._recover_job_states()
                status = server.app.test_client().get("/api/send/status").get_json()
                self.assertIs(status["running"], False)
                self.assertIs(status["interrupted"], True)
                self.assertEqual(journal.recover(), {"outreach"})
                runner.assert_not_called()
