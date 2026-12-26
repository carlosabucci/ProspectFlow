"""Compatibility import for callers of the former provider module."""

import sys

from prospectflow.infrastructure.providers import enrichment

sys.modules[__name__] = enrichment
