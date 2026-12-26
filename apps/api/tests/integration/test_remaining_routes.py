"""Cover preserved mutation and provider adapter routes without connecting a provider."""

from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest import TestCase
from unittest.mock import Mock, patch

from prospectflow import app as server
from prospectflow.application.ports.enrichment import EnrichmentProvider
from prospectflow.application.use_cases.enrichment import EnrichmentService
from prospectflow.demo import DEMO_FILENAME, demo_storage


class RemainingRoutesTest(TestCase):
    def test_enrichment_routes_use_the_provider_port_with_no_network(self) -> None:
        provider = Mock(spec=EnrichmentProvider)
        provider.analisar_website.return_value = {"synthetic": True}
        provider.analisar_seo.return_value = {"synthetic": True}
        provider.buscar_redes_sociais.return_value = {"synthetic": True}
        provider.extrair_emails_do_site.return_value = ["fixture@example.invalid"]
        provider.buscar_dono_telefone.return_value = {"synthetic": True}
        provider.enriquecer_cnpj.return_value = {"synthetic": True}
        site = "https://fixture.example.invalid"
        cases: tuple[tuple[str, Mapping[str, Any]], ...] = (
            ("site", {"url": site}),
            ("seo", {"url": site}),
            ("redes", {"nome": "Fixture"}),
            ("emails", {"url": site}),
            ("telefone", {"numero": "123456"}),
            ("cnpj", {"cnpj": "12345678901234"}),
            ("score", {"lead": {"nome": "Fixture"}}),
            ("completo", {"lead": {"website": site}, "opcoes": {"site": True}}),
        )
        with patch.object(server, "_enrichment", EnrichmentService(provider)):
            client = server.app.test_client()
            for route, payload in cases:
                with self.subTest(route=route):
                    response = client.post(f"/api/enrich/{route}", json=payload)
                    self.assertEqual(response.status_code, 200)
                    self.assertIsInstance(response.get_json(), dict)
            self.assertEqual(provider.analisar_website.call_count, 2)
            provider.analisar_seo.assert_called_once_with(site, "", "")
            provider.buscar_redes_sociais.assert_called_once_with("Fixture", "", "")
            provider.extrair_emails_do_site.assert_called_once_with(site)
            provider.buscar_dono_telefone.assert_called_once_with("123456")
            provider.enriquecer_cnpj.assert_called_once_with("12345678901234")
            provider.analisar_website.side_effect = RuntimeError("synthetic-private-error")
            failed = client.post("/api/enrich/site", json={"url": site})
            self.assertEqual(failed.status_code, 500)
            self.assertNotIn(b"synthetic-private-error", failed.data)

    def test_control_routes_and_read_views_with_an_idle_workspace(self) -> None:
        with TemporaryDirectory() as directory:
            home = Path(directory)
            with (
                demo_storage(home),
                patch.multiple(server, BASE_DIR=home, _autoconv_agente=None),
                patch.dict(
                    server._state,
                    {
                        "logs": [],
                        "running": False,
                        "captcha_pendente": False,
                        "captcha_evento": None,
                    },
                ),
                patch.dict(server._send_state, {"logs": [], "running": False}),
                patch.dict(server._autoconv_state, {"logs": [], "running": False}),
                patch.object(server.threading, "Thread") as worker,
            ):
                client = server.app.test_client()
                files = client.get("/api/send/files").get_json()["files"]
                self.assertIn(DEMO_FILENAME, {item["name"] for item in files})
                facets = client.get("/api/leads/filtros")
                self.assertEqual(facets.status_code, 200)
                self.assertIn(b"Londrina", facets.data)
                self.assertEqual(client.get("/api/captcha/status").get_json()["aguardando"], False)
                self.assertEqual(client.post("/api/captcha/resolvido").get_json(), {"ok": True})
                # No active challenge or provider exists in this fixture.
                for prefix in ("", "/send", "/autoconversa"):
                    self.assertIs(client.get(f"/api{prefix}/status").get_json()["running"], False)
                    self.assertEqual(client.post(f"/api{prefix}/stop").get_json(), {"ok": True})
                self.assertEqual(client.get("/api/send/relatorio").get_json()["logs"], [])
                worker.assert_not_called()
