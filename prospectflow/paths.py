"""Resolve installed code and writable workspace paths separately."""

import os
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
CODE_ROOT = PACKAGE_ROOT.parent


def workspace_root() -> Path:
    override = os.environ.get("PROSPECTFLOW_HOME")
    if override:
        return Path(override).expanduser().resolve()
    # Editable installs and checkouts keep historically project-relative state.
    if (CODE_ROOT / "pyproject.toml").is_file() and (CODE_ROOT / "requirements.txt").is_file():
        return CODE_ROOT
    return Path.home() / ".prospectflow"
