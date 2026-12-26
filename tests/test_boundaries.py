"""Keep local storage independent of the web and application entrypoint."""

import ast
from collections.abc import Iterator
from pathlib import Path
from unittest import TestCase

PACKAGE = Path(__file__).resolve().parents[1] / "apps" / "api" / "src" / "prospectflow"


def imported_modules(source: Path) -> Iterator[str]:
    for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                package = ("prospectflow", *source.relative_to(PACKAGE).parent.parts)
                prefix = package[: len(package) - node.level + 1]
                module = ".".join((*prefix, module)) if module else ".".join(prefix)
            yield module
            yield from (f"{module}.{alias.name}" for alias in node.names)


class DependencyBoundaryTest(TestCase):
    def test_package_never_imports_server(self) -> None:
        for source in PACKAGE.rglob("*.py"):
            with self.subTest(file=source.name):
                self.assertNotIn("server", set(imported_modules(source)))

    def test_storage_does_not_import_http_adapters_or_frameworks(self) -> None:
        for source in (PACKAGE / "infrastructure" / "storage").rglob("*.py"):
            with self.subTest(file=source.name):
                forbidden = ("flask", "werkzeug", "prospectflow.interfaces")
                self.assertFalse(
                    [
                        name
                        for name in imported_modules(source)
                        if any(name == label or name.startswith(f"{label}.") for label in forbidden)
                    ]
                )
