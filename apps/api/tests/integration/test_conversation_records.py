"""Use temporary JSON to check the existing configuration and history responses."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from prospectflow import app as server


class ConversationRecordsTest(TestCase):
    def test_settings_and_conversation_history_keep_existing_formats(self) -> None:
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            settings = folder / "agente_config.json"
            history = folder / "conversa_historico.json"
            sent = folder / "enviados_log.json"
            settings.write_text('{"future_field": "keep"}', encoding="utf-8")
            history.write_text(
                json.dumps({"554300000000": {"mensagens": [{"de": "eles", "texto": "Teste"}]}}),
                encoding="utf-8",
            )
            sent.write_text(
                json.dumps(
                    {
                        "whatsapp": {
                            "4300000000": {"nome": "Oficina Teste", "ts": "2026-01-01T12:00:00"}
                        }
                    }
                ),
                encoding="utf-8",
            )
            with patch.multiple(
                server, LOGS_DIR=folder, _ENVIOS_LOG_FILE=sent, _autoconv_agente=None
            ):
                client = server.app.test_client()
                before = client.get("/api/autoconversa/config").json
                assert before is not None
                self.assertEqual(before["future_field"], "keep")
                self.assertEqual(
                    client.post(
                        "/api/autoconversa/config", json={"empresa": "Oficina", "ignore": 1}
                    ).json,
                    {"ok": True},
                )
                config = json.loads(settings.read_text(encoding="utf-8"))
                self.assertEqual(config["empresa"], "Oficina")
                self.assertEqual(config["future_field"], "keep")
                self.assertNotIn("ignore", config)
                result = client.get("/api/autoconversa/historico").json
                assert result is not None
                self.assertEqual(result["total"], 1)
                (first,) = result["conversas"]
                self.assertEqual(first["nome"], "Oficina Teste")
                self.assertEqual(first["total_eles"], 1)
                self.assertEqual(first["ultima_msg"], "Teste")
                outreach = client.get("/api/leads/historico").json
                assert outreach is not None
                self.assertEqual(outreach["historico"][0]["canal"], "whatsapp")
