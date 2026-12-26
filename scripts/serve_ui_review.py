"""Serve read-only fictional UI states for against-baseline screenshot comparisons."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werkzeug.serving import run_simple
from werkzeug.wrappers import Request, Response

from prospectflow import app as server
from prospectflow.demo import demo_storage
from scripts.check_browser import crm_test_app


@Request.application
def review_app(request: Request) -> Response:
    if request.method not in {"GET", "HEAD"}:
        return Response("Read-only review", status=405, headers={"Allow": "GET, HEAD"})
    if request.path == "/api/send/files":
        return Response.from_app(server.app, request.environ)
    return Response.from_app(crm_test_app, request.environ)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5066)
    args = parser.parse_args()
    logs = [
        {"msg": "Fixture: confirmação de envio de exemplo", "level": "success", "ts": "16:00:00"}
    ]
    stats = {"total": 3, "emails": 2, "whatsapp": 1, "errors": 0}
    with TemporaryDirectory(prefix="prospectflow-review-") as data, demo_storage(Path(data)):
        with patch.dict(server._send_state, {"logs": logs, "stats": stats}):
            run_simple("127.0.0.1", args.port, review_app, threaded=True)


if __name__ == "__main__":
    main()
