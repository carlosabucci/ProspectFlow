"""Wire the historically named console scripts to their local runtimes."""

import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

from prospectflow.interfaces.cli.main import serve
from prospectflow.interfaces.cli.options import RuntimeOptions


def main() -> None:
    def start(options: RuntimeOptions) -> None:
        from prospectflow.app import run

        run(options)

    serve(start)


def demo() -> None:
    from prospectflow.demo import main as run_demo

    with TemporaryDirectory(prefix="prospectflow-demo-home-") as folder:
        with patch.dict(os.environ, PROSPECTFLOW_HOME=folder):
            run_demo()
