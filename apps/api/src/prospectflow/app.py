"""Compatibility module for `prospectflow.app` and the historical WSGI object."""

import sys
from typing import Any

from prospectflow.bootstrap import server
from prospectflow.bootstrap.server import app as app
from prospectflow.bootstrap.server import run as run


def __getattr__(name: str) -> Any:
    return getattr(server, name)


if __name__ == "__main__":
    server.main()
else:
    # Preserve module identity for tools that replace the workspace paths or job hooks.
    sys.modules[__name__] = server
