"""Serve the prebuilt workspace without requiring Node in installed environments."""

from functools import lru_cache
from pathlib import Path

from flask import Response, request

from prospectflow.interfaces.http.locales import current_locale


@lru_cache(maxsize=2)
def _entry(static_directory: Path) -> str:
    return (static_directory / "web" / "index.html").read_text(encoding="utf-8")


def render_workspace(static_directory: Path) -> Response:
    locale = current_locale()
    demo = "true" if request.environ.get("prospectflow.demo") is True else "false"
    page = (
        _entry(static_directory)
        .replace('<html lang="pt-BR">', f'<html lang="{locale}" data-locale="{locale}">', 1)
        .replace(
            '<body class="ui-workspace">', f'<body class="ui-workspace" data-demo="{demo}">', 1
        )
    )
    return Response(page, mimetype="text/html")
