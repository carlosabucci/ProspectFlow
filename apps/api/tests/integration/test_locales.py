"""Locale changes are presentation-only and stay on the supported allowlist."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from prospectflow.app import app
from prospectflow.demo import demo_storage
from prospectflow.infrastructure.i18n.catalog import messages_for
from prospectflow.interfaces.http.locales import COOKIE_NAME


class LocalesTest(TestCase):
    def test_default_language_and_selection_persist_only_for_html(self) -> None:
        client = app.test_client()
        self.assertIn(b'<html lang="pt-BR">', client.get("/").data)
        before = client.get("/api/data").json
        english = client.get("/?lang=en")
        self.assertIn(b'<html lang="en">', english.data)
        self.assertIn(b">Spreadsheets</span></button>", english.data)
        self.assertIn(b">Lead CRM</h2>", english.data)
        self.assertIn(COOKIE_NAME + "=en", english.headers["Set-Cookie"])
        self.assertIn("SameSite=Lax", english.headers["Set-Cookie"])
        self.assertIn("HttpOnly", english.headers["Set-Cookie"])
        self.assertIn("Cookie", english.headers["Vary"])
        self.assertIn(b">Lead catalog</h1>", client.get("/central").data)
        self.assertIn(b">Outreach report</h1>", client.get("/relatorio").data)
        api = client.get("/api/data?lang=pt-BR")
        self.assertEqual(before, api.json)
        self.assertNotIn("Set-Cookie", api.headers)
        self.assertIn(b'<html lang="en">', client.get("/?lang=invalid").data)
        self.assertIn(b'<html lang="pt-BR">', client.get("/?lang=pt-BR").data)

    def test_fixture_data_and_identifiers_do_not_depend_on_language(self) -> None:
        with TemporaryDirectory() as folder, demo_storage(Path(folder)):
            client = app.test_client()
            before = client.get("/api/crm").json
            client.get("/?lang=en")
            self.assertEqual(before, client.get("/api/crm").json)
            self.assertTrue(messages_for("en")["Proposta enviada"])
            self.assertFalse(messages_for("pt-BR"))
