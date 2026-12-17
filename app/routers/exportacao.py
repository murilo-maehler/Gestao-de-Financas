"""Exportação do extrato em CSV (biblioteca padrão `csv`)."""
import csv
import io
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.repositories import transacoes as repo
from app.schemas.transacao import FiltrosTransacao

router = APIRouter(tags=["exportacao"])

COLUNAS = ["id", "data", "descricao", "valor", "tipo", "categoria_id"]


@router.get(
    "/export.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "Extrato em CSV"}},
)
def exportar_csv(filtros: Annotated[FiltrosTransacao, Query()]) -> Response:
    """Extrato em CSV; aceita os mesmos filtros de GET /transacoes."""
    buffer = io.StringIO()
    escritor = csv.writer(buffer, lineterminator="\n")
    escritor.writerow(COLUNAS)
    for t in repo.listar(filtros):
        escritor.writerow([
            t["id"],
            t["data"],
            t["descricao"],
            f"{t['valor']:.2f}",
            t["tipo"],
            "" if t["categoria_id"] is None else t["categoria_id"],
        ])
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="extrato.csv"'},
    )
