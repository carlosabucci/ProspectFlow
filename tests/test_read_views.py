"""Check local catalog views and event-stream cleanup with fictional input."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from prospectflow import app as server
from prospectflow.demo import demo_storage


class ReadViewsTest(TestCase):
    def test_catalog_has_a_stable_filtered_page_and_validates_pagination(self) -> None:
        with TemporaryDirectory() as folder, demo_storage(Path(folder)):
            client = server.app.test_client()
            self.assertEqual(client.get("/central").status_code, 200)
            self.assertEqual(client.get("/relatorio").status_code, 200)
            response = client.get("/api/leads/central?cidade=Londrina&page=2&per=2")
            self.assertEqual(response.status_code, 200)
            payload = response.json
            assert payload is not None
            self.assertEqual(payload["total"], 3)
            self.assertEqual(payload["pages"], 2)
            self.assertEqual(payload["page"], 2)
            self.assertEqual([row["nome"] for row in payload["leads"]], ["Oficina Ipê"])
            for query in ("per=0", "page=-1", "page=invalid", "per=invalid"):
                with self.subTest(query=query):
                    self.assertEqual(client.get(f"/api/leads/central?{query}").status_code, 400)

    def test_event_stream_disconnect_unregisters_subscriber_from_first_chunk(self) -> None:
        cases = (
            ("/api/stream", "_subscribers", {"type", "running", "stats", "progress"}),
            ("/api/send/stream", "_send_subscribers", {"type", "running", "stats", "progress"}),
            ("/api/autoconversa/stream", "_autoconv_subscribers", {"type", "running", "stats"}),
        )
        for route, registry, keys in cases:
            subscribers: list[object] = []
            with self.subTest(route=route), patch.object(server, registry, subscribers):
                client = server.app.test_client()
                with client.get(route, buffered=False) as response:
                    self.assertEqual(response.mimetype, "text/event-stream")
                    self.assertEqual(len(subscribers), 1)
                    chunk = next(iter(response.response))
                    assert isinstance(chunk, bytes)
                    first = chunk.decode("utf-8")
                    self.assertTrue(first.endswith("\n\n"))
                    event = json.loads(first.removeprefix("data: "))
                    self.assertEqual(set(event), keys)
                    self.assertEqual(event["type"], "init")
                self.assertEqual(len(subscribers), 0)
                with client.head(route) as response:
                    self.assertEqual(response.status_code, 200)
                self.assertEqual(len(subscribers), 0)
