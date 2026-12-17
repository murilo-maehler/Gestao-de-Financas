"""Schemas Pydantic dos relatórios (saldo e resumo mensal)."""
from pydantic import BaseModel


class Saldo(BaseModel):
    entradas: float
    saidas: float
    saldo: float


class ItemCategoria(BaseModel):
    categoria: str | None  # nome da categoria; None = transações sem categoria
    total: float


class Resumo(Saldo):
    mes: str
    por_categoria: list[ItemCategoria]
