"""Schemas Pydantic de transação (validação centralizada aqui)."""
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_serializer, field_validator, model_validator

TipoTransacao = Literal["entrada", "saida"]

_DATA_ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def validar_data_iso(v):
    """Aceita só texto `YYYY-MM-DD` com data existente (ou um `date` já pronto)."""
    if isinstance(v, date):
        return v
    if not isinstance(v, str) or not _DATA_ISO.fullmatch(v):
        raise ValueError("deve ser uma data no formato YYYY-MM-DD")
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ValueError("data inexistente") from None


class TransacaoCriar(BaseModel):
    """Corpo de POST e PUT (todos os campos obrigatórios, exceto categoria_id)."""

    data: date
    descricao: str
    valor: float = Field(gt=0, allow_inf_nan=False)
    tipo: TipoTransacao
    categoria_id: int | None = None  # opcional (decisão de projeto)

    @field_validator("data", mode="before")
    @classmethod
    def _data_iso(cls, v):
        return validar_data_iso(v)

    @field_validator("descricao")
    @classmethod
    def _descricao_nao_vazia(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("não pode ser vazia")
        return v

    @field_validator("valor")
    @classmethod
    def _valor_2_casas(cls, v: float) -> float:
        v = round(v, 2)
        if v <= 0:  # ex.: 0.001 passa no gt=0 mas vira 0.00
            raise ValueError("deve ser maior que 0")
        return v


class Transacao(TransacaoCriar):
    id: int

    @field_serializer("valor")
    def _serializar_valor(self, valor: float) -> float:
        return round(valor, 2)


class FiltrosTransacao(BaseModel):
    """Parâmetros de query de GET /transacoes (todos opcionais, combinados por E)."""

    categoria: str | None = None
    data_inicio: date | None = None
    data_fim: date | None = None
    valor_min: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    valor_max: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @field_validator("data_inicio", "data_fim", mode="before")
    @classmethod
    def _datas_iso(cls, v):
        return None if v is None else validar_data_iso(v)

    @model_validator(mode="after")
    def _intervalos(self):
        if self.data_inicio and self.data_fim and self.data_inicio > self.data_fim:
            raise ValueError("data_fim: deve ser maior ou igual a data_inicio")
        if (self.valor_min is not None and self.valor_max is not None
                and self.valor_min > self.valor_max):
            raise ValueError("valor_max: deve ser maior ou igual a valor_min")
        return self
