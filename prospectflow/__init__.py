"""Allow legacy Python checkout commands to find the src-layout package."""

import sys
from pathlib import Path

_SOURCE = Path(__file__).resolve().parent.parent / "apps" / "api" / "src"
__path__.insert(0, str(_SOURCE / "prospectflow"))
if str(_SOURCE) not in sys.path:
    sys.path.insert(0, str(_SOURCE))
