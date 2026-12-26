"""Check local catalog views and event-stream cleanup with fictional input."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from werkzeug.wrappers import Response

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
                    event = json.loads(
                        next(line[6:] for line in first.splitlines() if line.startswith("data: "))
                    )
                    self.assertEqual(set(event), keys)
                    self.assertEqual(event["type"], "init")
                self.assertEqual(len(subscribers), 0)
                with client.head(route) as response:
                    self.assertEqual(response.status_code, 200)
                self.assertEqual(len(subscribers), 0)

    def test_sse_reconnect_replays_only_new_events_and_can_reset_stale_cursor(self) -> None:
        state = {"running": False, "stats": {}, "progress": {}, "logs": []}
        journal = server.ReplayWindow(capacity=2)
        subscribers: list[object] = []

        def read_frame(response: Response) -> tuple[str, dict[str, object]]:
            chunk = next(iter(response.response))
            assert isinstance(chunk, bytes)
            lines = chunk.decode("utf-8").splitlines()
            data = json.loads(next(line[6:] for line in lines if line.startswith("data: ")))
            cursor = next((line[4:] for line in lines if line.startswith("id: ")), "")
            return cursor, data

        with patch.multiple(
            server, _state=state, _subscribers=subscribers, _prospecting_events=journal
        ):
            client = server.app.test_client()
            with client.get("/api/stream", buffered=False) as response:
                cursor, snapshot = read_frame(response)
                self.assertNotEqual(cursor, "")
                self.assertEqual(snapshot["type"], "init")
            server._log("First while disconnected")
            server._log("Second while disconnected")
            with client.get(
                "/api/stream", headers={"Last-Event-ID": cursor}, buffered=False
            ) as resumed:
                first_cursor, first = read_frame(resumed)
                second_cursor, second = read_frame(resumed)
                self.assertNotEqual(first_cursor, second_cursor)
                self.assertEqual(first["msg"], "First while disconnected")
                self.assertEqual(second["msg"], "Second while disconnected")
                server._log("Live after replay")
                _, live = read_frame(resumed)
                self.assertEqual(live["msg"], "Live after replay")
            with client.get(
                "/api/stream", headers={"Last-Event-ID": cursor}, buffered=False
            ) as stale:
                _, replacement = read_frame(stale)
                self.assertEqual(replacement["type"], "init")
            self.assertEqual(subscribers, [])
