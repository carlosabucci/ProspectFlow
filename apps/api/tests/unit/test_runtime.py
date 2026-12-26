"""Characterize safer startup options without starting providers or a browser."""

import io
from contextlib import redirect_stderr
from unittest import TestCase

from prospectflow.interfaces.cli.options import RuntimeOptions, parse_runtime_options


class RuntimeTest(TestCase):
    def test_defaults_to_loopback(self) -> None:
        self.assertEqual(parse_runtime_options([]), RuntimeOptions("127.0.0.1", 5000, True))

    def test_lan_is_explicit_and_keeps_headless_and_custom_port_options(self) -> None:
        options = parse_runtime_options(["--lan", "--port", "5051", "--no-browser"])
        self.assertEqual(options, RuntimeOptions("0.0.0.0", 5051, False))

    def test_invalid_port_is_rejected(self) -> None:
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parse_runtime_options(["--port", "65536"])
