"""Freeze the existing HTTP surface independently of handler implementations."""

import json
from pathlib import Path
from unittest import TestCase

from prospectflow.app import app

FIXTURE = Path(__file__).with_name("fixtures") / "routes.json"


class RouteContractTest(TestCase):
    def test_existing_application_routes_keep_methods_and_endpoints(self) -> None:
        # Static mounts belong to the chosen frontend, not the public app API.
        actual = [
            {"endpoint": rule.endpoint, "path": rule.rule, "methods": sorted(rule.methods or [])}
            for rule in app.url_map.iter_rules()
            if not rule.rule.startswith(("/static/", "/ui-kit/"))
        ]
        actual.sort(key=lambda row: (str(row["path"]), str(row["endpoint"])))
        self.assertEqual(actual, json.loads(FIXTURE.read_text(encoding="utf-8")))

    def test_unrecognized_route_stays_not_found(self) -> None:
        with app.test_client() as client:
            self.assertEqual(client.get("/prospectflow-route-that-does-not-exist").status_code, 404)
            self.assertEqual(
                client.get("/api/prospectflow-route-that-does-not-exist").status_code, 404
            )
