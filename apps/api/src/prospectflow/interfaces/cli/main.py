"""Parse command-line inputs for the local workspace and demo."""

from collections.abc import Callable

from prospectflow.interfaces.cli.options import RuntimeOptions, parse_runtime_options


def serve(run: Callable[[RuntimeOptions], None]) -> None:
    run(parse_runtime_options())
