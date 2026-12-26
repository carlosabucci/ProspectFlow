"""Workspace paths are stable in a checkout and writable when installed."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from prospectflow import paths


class WorkspacePathsTest(TestCase):
    def test_override_resolves_independently_of_installed_code(self) -> None:
        with TemporaryDirectory() as folder, patch.dict("os.environ", PROSPECTFLOW_HOME=folder):
            self.assertEqual(paths.workspace_root(), Path(folder).resolve())

    def test_source_checkout_keeps_its_existing_workspace(self) -> None:
        with patch.dict("os.environ", PROSPECTFLOW_HOME=""):
            self.assertEqual(paths.workspace_root(), Path(__file__).resolve().parents[1])

    def test_install_uses_the_home_workspace_by_default(self) -> None:
        with TemporaryDirectory() as folder, patch.dict("os.environ", PROSPECTFLOW_HOME=""):
            fake_code = Path(folder) / "site-packages"
            with patch.object(paths, "CODE_ROOT", fake_code):
                self.assertEqual(paths.workspace_root(), Path.home() / ".prospectflow")
