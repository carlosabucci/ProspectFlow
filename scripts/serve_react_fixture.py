"""Serve the React browser tests against temporary CRM JSON and a fictional workbook."""

from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.serving import run_simple

from prospectflow.demo import demo_storage
from scripts.check_browser import crm_test_app


def main() -> None:
    with TemporaryDirectory(prefix="prospectflow-react-fixture-") as folder:
        with demo_storage(Path(folder)):
            run_simple("127.0.0.1", 5050, crm_test_app, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
