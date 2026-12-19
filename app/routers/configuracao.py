"""Configuração que o dashboard precisa conhecer."""
from fastapi import APIRouter

from app import config
from app.repositories import transacoes as repo

router = APIRouter(tags=["configuracao"])


@router.get("/config")
def obter_config() -> dict:
    """`mes_inicial`: em modo demo, o último mês com dados; senão `null` (mês atual)."""
    mes_inicial = repo.ultimo_mes() if config.MODO_DEMO else None
    return {"modo_demo": config.MODO_DEMO, "mes_inicial": mes_inicial}
