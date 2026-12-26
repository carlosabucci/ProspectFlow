"""Characterize existing Flask contracts without a server or providers."""

import io
import socket
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from openpyxl import load_workbook
from werkzeug.test import Client
from werkzeug.wrappers import Response

from prospectflow import app as server
from prospectflow.demo import DEMO_FILENAME, DEMO_HEADERS, DEMO_LEADS, demo_storage, read_only_demo


class OfflineContractTest(TestCase):
    def setUp(self) -> None:
        stack = ExitStack()
        self.addCleanup(stack.close)
        blocked = AssertionError("External network is forbidden during parity tests")
        for target in ("connect", "connect_ex"):
            stack.enter_context(patch.object(socket.socket, target, side_effect=blocked))
        stack.enter_context(patch.object(socket, "getaddrinfo", side_effect=blocked))
        stack.enter_context(patch.object(socket, "create_connection", side_effect=blocked))
        folder = Path(stack.enter_context(TemporaryDirectory(prefix="prospect flow parity ")))
        self.workbook = stack.enter_context(demo_storage(folder))
        stack.enter_context(patch.dict(server.app.config, {"TESTING": True}))
        self.client = server.app.test_client()

    def test_dashboard_and_catalog(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<div id="root"></div>', response.data)
        self.assertIn(b"/static/web/assets/index-", response.data)
        catalog = self.client.get("/api/data").json
        assert catalog is not None
        self.assertEqual(
            set(catalog), {"states_br", "states_us", "nichos_br", "nichos_us", "precos"}
        )
        self.assertIn("PR", catalog["states_br"])
        cities = self.client.get("/api/cities?estado=PR").json
        assert cities is not None
        self.assertIn("Londrina", cities["cities"])
        self.assertEqual(self.client.get("/api/cities?estado=ZZ").json, {"cities": []})

    def test_export_listing_preview_and_download(self) -> None:
        listing = self.client.get("/api/leads").json
        assert listing is not None
        files = listing["files"]
        self.assertEqual([entry["name"] for entry in files], [DEMO_FILENAME])
        self.assertEqual(files[0]["rows"], len(DEMO_LEADS))
        preview = self.client.get(f"/api/leads/preview/{DEMO_FILENAME}").json
        self.assertEqual(
            preview,
            {
                "headers": list(DEMO_HEADERS),
                "rows": list(map(list, DEMO_LEADS)),
                "total": len(DEMO_LEADS),
            },
        )
        with self.client.get(f"/api/leads/download/{DEMO_FILENAME}") as download:
            self.assertEqual(download.status_code, 200)
            self.assertIn(
                f"attachment; filename={DEMO_FILENAME}", download.headers["Content-Disposition"]
            )
            self.assertEqual(download.data, self.workbook.read_bytes())
            workbook = load_workbook(io.BytesIO(download.data), read_only=True)
            try:
                self.assertEqual(workbook["Leads"]["A2"].value, DEMO_LEADS[0][0])
            finally:
                workbook.close()
        for action in ("preview", "download"):
            self.assertEqual(self.client.get(f"/api/leads/{action}/missing.xlsx").status_code, 404)

    def test_lead_and_crm_endpoints_keep_their_route_names(self) -> None:
        expected = {
            "list_leads": "/api/leads",
            "preview_lead": "/api/leads/preview/<path:filename>",
            "download_lead": "/api/leads/download/<path:filename>",
            "crm_get": "/api/crm",
            "crm_update_status": "/api/crm/status",
        }
        actual = {route.endpoint: route.rule for route in server.app.url_map.iter_rules()}
        self.assertEqual({name: actual[name] for name in expected}, expected)

    def test_crm_status_persists(self) -> None:
        lead_id = DEMO_LEADS[0][5]
        before = self.client.get("/api/crm").json
        assert before is not None
        self.assertEqual(set(before), {"leads", "kanban", "total"})
        self.assertEqual(before["total"], len(DEMO_LEADS))
        self.assertEqual(before["leads"][0]["status"], "prospectado")
        self.assertEqual(
            set(before["leads"][0]),
            {
                "id",
                "nome",
                "nicho",
                "cidade",
                "wpp",
                "email",
                "site",
                "prioridade",
                "arquivo",
                "status",
                "notas",
                "ultima_atualizacao",
            },
        )
        self.assertEqual(
            list(before["kanban"]),
            sorted(
                [
                    "prospectado",
                    "contatado",
                    "interessado",
                    "proposta_enviada",
                    "fechado",
                    "perdido",
                ]
            ),
        )
        changed = self.client.patch(
            "/api/crm/status",
            json={"id": lead_id, "status": "interessado", "notas": "Synthetic note"},
        )
        self.assertEqual(changed.json, {"ok": True})
        after = self.client.get("/api/crm").json
        assert after is not None
        self.assertEqual(after["kanban"]["interessado"][0]["id"], lead_id)
        self.assertEqual(after["kanban"]["interessado"][0]["notas"], "Synthetic note")
        invalid = self.client.patch("/api/crm/status", json={"id": lead_id, "status": "unknown"})
        self.assertEqual(invalid.status_code, 400)

    def test_default_lead_score(self) -> None:
        response = self.client.post("/api/enrich/score", json={"lead": {"nome": "Synthetic Store"}})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json,
            {
                "score": 55,
                "prioridade": "MEDIA",
                "motivos": [
                    "Sem website (+35)",
                    "Sem redes sociais (+10)",
                    "Poucos reviews (0) (+10)",
                ],
            },
        )

    def test_standalone_proposal_generator_is_removed(self) -> None:
        dashboard = self.client.get("/")
        self.assertNotIn(b'id="page-proposta"', dashboard.data)
        self.assertEqual(self.client.get("/api/proposal/precos").status_code, 404)
        self.assertEqual(self.client.post("/api/proposal/gerar", json={}).status_code, 404)

    def test_demo_cannot_dispatch_writes_or_live_integrations(self) -> None:
        client = Client(read_only_demo, Response)
        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(client.get(f"/api/leads/preview/{DEMO_FILENAME}").status_code, 200)
        self.assertEqual(client.get("/api/stream").status_code, 204)
        self.assertEqual(client.get("/api/send/files").status_code, 404)
        for route in (
            "/api/start",
            "/api/send/start",
            "/api/autoconversa/start",
            "/api/enrich/site",
        ):
            self.assertEqual(client.post(route, json={}).status_code, 405)
        self.assertEqual(client.patch("/api/crm/status", json={}).status_code, 405)
