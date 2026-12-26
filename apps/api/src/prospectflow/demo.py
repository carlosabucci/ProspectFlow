"""Read-only ProspectFlow demo for localhost, populated with fictional leads."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from openpyxl import Workbook
from werkzeug.serving import run_simple
from werkzeug.wrappers import Request, Response

DEMO_FILENAME = "demo-leads.xlsx"
DEMO_HEADERS = ("Nome", "Nicho", "Cidade", "Site", "Prioridade", "Email", "WhatsApp")
DEMO_LEADS = (
    ("Ateliê Aurora", "Design", "Londrina", "", "Alta", "aurora@example.invalid", ""),
    ("Café Horizonte", "Cafeteria", "Londrina", "", "Média", "cafe@example.invalid", ""),
    ("Oficina Ipê", "Serviços", "Londrina", "", "Baixa", "ipe@example.invalid", ""),
    ("Estúdio Nuvem", "Fotografia", "Maringá", "", "Alta", "nuvem@example.invalid", ""),
)


def write_demo_workbook(folder: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Leads"
    sheet.append(DEMO_HEADERS)
    for lead in DEMO_LEADS:
        sheet.append(lead)
    path = folder / DEMO_FILENAME
    workbook.save(path)
    workbook.close()
    return path


@contextmanager
def demo_storage(folder: Path) -> Iterator[Path]:
    """Redirect all local storage used by the allowlisted demo routes."""
    from prospectflow import app as server

    path = write_demo_workbook(folder)
    with patch.multiple(
        server,
        LEADS_DIR=folder,
        LOGS_DIR=folder,
        _CRM_FILE=folder / "crm_status.json",
        _ENVIOS_LOG_FILE=folder / "envios.json",
    ):
        yield path


DEMO_READS = frozenset(
    {
        "/",
        "/central",
        "/relatorio",
        "/api/leads/filtros",
        "/api/leads/central",
        "/api/send/relatorio",
        "/api/data",
        "/api/cities",
        "/api/status",
        "/api/leads",
        f"/api/leads/preview/{DEMO_FILENAME}",
        f"/api/leads/download/{DEMO_FILENAME}",
        "/api/crm",
        "/api/autoconversa/status",
    }
)


@Request.application
def read_only_demo(request: Request) -> Response:
    if request.method not in {"GET", "HEAD"}:
        return Response("Read-only demo", status=405, headers={"Allow": "GET, HEAD"})
    if request.path in {"/api/stream", "/api/send/stream"}:
        return Response(status=204)  # A safe empty stream; no workers run.
    if request.path == "/api/captcha/status":
        return Response('{"pendente":false}', content_type="application/json")
    if request.path not in DEMO_READS and not request.path.startswith(("/static/", "/ui-kit/")):
        return Response("Not available in the demo", status=404)
    request.environ["prospectflow.demo"] = True
    from prospectflow import app as server

    return Response.from_app(server.app, request.environ)


def main() -> None:
    with TemporaryDirectory(prefix="prospectflow-demo-") as directory:
        with demo_storage(Path(directory)):
            print("Read-only demo with fictional leads: http://127.0.0.1:5050", flush=True)
            run_simple("127.0.0.1", 5050, read_only_demo, use_reloader=False, use_debugger=False)


if __name__ == "__main__":
    main()
