"""Resolve installed code and writable workspace paths separately."""

import os
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
CODE_ROOT = PACKAGE_ROOT.parent


def workspace_root() -> Path:
    override = os.environ.get("PROSPECTFLOW_HOME")
    if override:
        return Path(override).expanduser().resolve()
    # The source tree now lives under apps/api/src; persisted data stays at the checkout root.
    if CODE_ROOT.parts[-3:] == ("apps", "api", "src"):
        checkout = CODE_ROOT.parents[2]
        if (checkout / "pyproject.toml").is_file() and (checkout / "pnpm-workspace.yaml").is_file():
            return checkout
    return Path.home() / ".prospectflow"
