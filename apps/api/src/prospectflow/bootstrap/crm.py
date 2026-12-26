"""Wire the local workbook and JSON implementations into the CRM use cases."""

from collections.abc import Callable
from functools import partial
from pathlib import Path

from prospectflow.application.use_cases.crm import CRMService
from prospectflow.infrastructure.excel.crm_workbooks import read_crm_leads
from prospectflow.infrastructure.storage.crm_state import JsonCRMStatusStore


def build_crm(
    leads_dir: Path, state_file: Path, read_legacy_send_log: Callable[[], object]
) -> CRMService:
    return CRMService(
        JsonCRMStatusStore(state_file), partial(read_crm_leads, leads_dir), read_legacy_send_log
    )
