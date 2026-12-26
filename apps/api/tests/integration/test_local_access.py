"""Verify the allowed local origins and authorization policy with no provider calls."""

from unittest import TestCase
from unittest.mock import patch

from prospectflow.app import app


class LocalAccessTest(TestCase):
    def test_html_accepts_bound_loopback_names_only(self) -> None:
        with patch.dict(app.config, {"LOCAL_BIND_PORT": 5000}):
            client = app.test_client()
            self.assertEqual(client.get("/", base_url="http://127.0.0.1:5000").status_code, 200)
            self.assertEqual(client.get("/", base_url="http://localhost:5000").status_code, 200)
            self.assertEqual(client.get("/", base_url="http://localhost:5001").status_code, 400)
            self.assertEqual(
                client.get("/", base_url="http://example.invalid:5000").status_code, 400
            )

    def test_origin_and_fetch_metadata_checked_before_request_handler(self) -> None:
        client = app.test_client()
        for headers in ({"Origin": "http://example.invalid"}, {"Sec-Fetch-Site": "cross-site"}):
            result = client.post("/api/start", json={}, headers=headers)
            self.assertEqual(result.status_code, 403)
        result = client.post(
            "/api/start",
            json={},
            headers={"Origin": "http://localhost", "Sec-Fetch-Site": "same-origin"},
        )
        self.assertEqual(result.status_code, 400)
        self.assertIn("Selecione", result.get_json()["error"])

    def test_lan_token_is_required_on_html_and_api(self) -> None:
        with patch.dict(app.config, {"LOCAL_LAN_TOKEN": "synthetic-test-only"}):
            client = app.test_client()
            for path in ("/", "/api/data"):
                response = client.get(path)
                self.assertEqual(response.status_code, 401)
                self.assertIn("Basic", response.headers["WWW-Authenticate"])
                result = client.get(path, auth=("prospectflow", "synthetic-test-only"))
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.headers["Cache-Control"], "no-store")
                self.assertNotIn(b"synthetic-test-only", result.data)
