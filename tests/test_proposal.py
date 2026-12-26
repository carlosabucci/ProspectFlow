"""Test the generated proposal and quote amounts without contacting providers."""

from unittest import TestCase

import server


class ProposalContractTest(TestCase):
    def setUp(self) -> None:
        self.client = server.app.test_client()

    def test_preview_honors_selected_services_and_prices(self) -> None:
        response = self.client.post(
            "/api/proposal/gerar",
            json={
                "lead": {
                    "nome": "Rafa",
                    "empresa": "Estúdio Aurora & Filhos",
                    "cidade": "Londrina",
                },
                "servicos": ["site", "consultoria", "site"],
                "precos": {"site": "1450.50", "consultoria": "550"},
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json
        assert data is not None
        self.assertTrue(data["ok"])
        html = data["html"]
        self.assertIn("Estúdio Aurora &amp; Filhos", html)
        self.assertIn("Consultoria digital", html)
        self.assertIn("R$ 1.450,50", html)
        self.assertIn("R$ 2.000,50", html)
        self.assertNotIn("R$ 3.451", html)

    def test_api_preserves_the_default_service_selection(self) -> None:
        response = self.client.post("/api/proposal/gerar", json={"lead": {"nome": "Fixture"}})
        self.assertEqual(response.status_code, 200)
        data = response.json
        assert data is not None
        self.assertIn("Site institucional profissional", data["html"])
        self.assertIn("R$ 2.690", data["html"])

    def test_rejects_invalid_and_negative_prices(self) -> None:
        invalid_prices: tuple[object, ...] = ("-1", "1.234", "NaN", "sem preço", True, {})
        for price in invalid_prices:
            with self.subTest(price=price):
                response = self.client.post(
                    "/api/proposal/gerar", json={"servicos": ["seo"], "precos": {"seo": price}}
                )
                self.assertEqual(response.status_code, 400)
        response = self.client.post("/api/proposal/gerar", json={"servicos": ["inexistente"]})
        self.assertEqual(response.status_code, 400)
