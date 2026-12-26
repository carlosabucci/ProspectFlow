"""Exercise job requests without running any worker or network provider."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from prospectflow import app as server


class JobContractTest(TestCase):
    def test_discovery_preserves_start_payload_and_workspace_config(self) -> None:
        state = {"running": False, "stats": {"total": 4}}
        with (
            TemporaryDirectory() as directory,
            patch.multiple(server, BASE_DIR=Path(directory), _state=state),
            patch("prospectflow.app.threading.Thread") as thread,
        ):
            client = server.app.test_client()
            response = client.post(
                "/api/start", json={"cidades": ["Londrina"], "nichos": ["Oficina"]}
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json, {"ok": True, "total": 1})
            self.assertEqual(state["stats"], {"total": 0})
            self.assertEqual(
                json.loads((Path(directory) / "config.json").read_text(encoding="utf-8")),
                {"moeda": "BRL", "precos": {}, "max_leads": 30, "auto_save": 5},
            )
            self.assertIs(thread.call_args.kwargs["target"], server._worker)
            self.assertTrue(thread.call_args.kwargs["daemon"])
            request = thread.call_args.kwargs["args"][0]
            self.assertEqual(request["retype_prioridades"], ["Alta"])
            self.assertEqual(request["nichos"], ["Oficina"])
            thread.return_value.start.assert_called_once_with()
            self.assertEqual(client.post("/api/start", json={}).status_code, 400)

    def test_outreach_and_conversation_preserve_guard_and_thread_arguments(self) -> None:
        send_state = {"running": False, "stats": {"total": 2}, "rate": {}}
        conversation_state = {"running": False, "stats": {"respondidos": 1}}
        with (
            TemporaryDirectory() as directory,
            patch.multiple(
                server,
                LEADS_DIR=Path(directory),
                _ENVIOS_LOG_FILE=Path(directory) / "sent.json",
                BASE_DIR=Path(directory),
                _send_state=send_state,
                _autoconv_state=conversation_state,
            ),
            patch("prospectflow.app.threading.Thread") as thread,
        ):
            client = server.app.test_client()
            self.assertEqual(client.post("/api/send/start", json={}).status_code, 400)
            thread.assert_not_called()
            (Path(directory) / "demo.xlsx").touch()
            response = client.post(
                "/api/send/start", json={"files": ["demo.xlsx"], "channels": ["email"]}
            )
            self.assertEqual(response.json, {"ok": True})
            self.assertIs(thread.call_args.kwargs["target"], server._send_worker)
            params = thread.call_args.kwargs["args"][0]
            self.assertEqual(params["max_sends"], 20)
            self.assertEqual(params["channels"], ["email"])
            blocked = client.post("/api/autoconversa/start", json={})
            self.assertEqual(blocked.status_code, 400)
            send_state["running"] = False
            send_state["worker_active"] = False
            response = client.post("/api/autoconversa/start", json={"intervalo": 50})
            self.assertEqual(response.json, {"ok": True, "modelo": "llama3", "intervalo": 50})
            self.assertIs(thread.call_args.kwargs["target"], server._autoconv_worker)
            self.assertEqual(thread.call_args.kwargs["args"][0]["pausa"], 5)
