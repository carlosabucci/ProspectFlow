"""Configuration for the explicit, local-only development entrypoint."""

from argparse import ArgumentParser, ArgumentTypeError
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimeOptions:
    host: str
    port: int
    open_browser: bool


def _port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise ArgumentTypeError("port must be a number") from exc
    if not 1 <= port <= 65535:
        raise ArgumentTypeError("port must be between 1 and 65535")
    return port


def parse_runtime_options(args: Sequence[str] | None = None) -> RuntimeOptions:
    parser = ArgumentParser(description="Start ProspectFlow in a private development environment.")
    parser.add_argument("--port", type=_port, default=5000)
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open a browser")
    parser.add_argument(
        "--lan",
        action="store_true",
        help="Allow access on a trusted local network with a generated startup token",
    )
    options = parser.parse_args(args)
    return RuntimeOptions(
        "0.0.0.0" if options.lan else "127.0.0.1", options.port, not options.no_browser
    )
