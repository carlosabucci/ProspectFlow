"""Check Flask's bundled React app against a disposable, read-only demo."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from werkzeug.serving import make_server
from werkzeug.wrappers import Request, Response

from prospectflow import app as server
from prospectflow.demo import demo_storage, read_only_demo
from scripts.check_package import verify_react_browser


@Request.application
def crm_test_app(request: Request) -> Response:
    if (request.method, request.path) in {
        ("GET", "/"),
        ("GET", "/central"),
        ("GET", "/relatorio"),
        ("GET", "/api/leads/filtros"),
        ("GET", "/api/leads/central"),
        ("GET", "/api/send/relatorio"),
        ("GET", "/api/send/files"),
        ("PATCH", "/api/crm/status"),
    }:
        return Response.from_app(server.app, request.environ)
    return Response.from_app(read_only_demo, request.environ)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Use an installed Chromium/Chrome executable")
    parser.add_argument("--output", type=Path, help="Optional directory for PNG evidence")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="prospectflow-browser-") as directory:
        with demo_storage(Path(directory)):
            service = make_server("127.0.0.1", 0, read_only_demo, threaded=True)
            worker = Thread(target=service.serve_forever, daemon=True)
            worker.start()
            try:
                for width in (1280, 390, 320):
                    verify_react_browser(
                        f"http://127.0.0.1:{service.server_port}",
                        demo=True,
                        chrome=args.browser,
                        output=args.output,
                        width=width,
                    )
            finally:
                service.shutdown()
                worker.join()
                service.server_close()


if __name__ == "__main__":
    main()
