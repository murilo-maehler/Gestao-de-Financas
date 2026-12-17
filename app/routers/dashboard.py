"""Mini-dashboard HTML estático (consome /saldo e /resumo pelo navegador)."""
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

_HTML = Path(__file__).resolve().parent.parent / "static" / "dashboard.html"


@router.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(_HTML, media_type="text/html")
