"""Console entrypoints for a local workspace and the isolated fictional demo."""

import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

from prospectflow.runtime import parse_runtime_options


def main() -> None:
    options = parse_runtime_options()
    from prospectflow.app import run

    run(options)


def demo() -> None:
    from prospectflow.demo import main as run_demo

    with TemporaryDirectory(prefix="prospectflow-demo-home-") as folder:
        with patch.dict(os.environ, PROSPECTFLOW_HOME=folder):
            run_demo()
