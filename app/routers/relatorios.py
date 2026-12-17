"""Rotas de relatórios: saldo total e resumo mensal."""
import re

from fastapi import APIRouter

from app.errors import erro_validacao
from app.repositories import relatorios as repo
from app.schemas.relatorio import Resumo, Saldo

router = APIRouter(tags=["relatorios"])

_MES = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


@router.get("/saldo", response_model=Saldo)
def obter_saldo() -> dict:
    return repo.totais()


@router.get("/resumo", response_model=Resumo)
def obter_resumo(mes: str) -> dict:
    if not _MES.fullmatch(mes):
        raise erro_validacao("mes: deve estar no formato YYYY-MM")
    return {"mes": mes, **repo.totais(mes), "por_categoria": repo.gastos_por_categoria(mes)}
