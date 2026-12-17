"""Schemas Pydantic de categoria."""
import unicodedata

from pydantic import BaseModel, field_validator


def normalizar_nome(texto: str) -> str:
    """Chave de comparação: sem acentos, minúscula e com espaços colapsados.

    "  Alimentação " -> "alimentacao"
    """
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return " ".join(sem_acento.casefold().split())


class CategoriaCriar(BaseModel):
    nome: str

    @field_validator("nome")
    @classmethod
    def _nome_nao_vazio(cls, v: str) -> str:
        v = v.strip()
        if not normalizar_nome(v):
            raise ValueError("não pode ser vazio")
        return v


class Categoria(BaseModel):
    id: int
    nome: str
