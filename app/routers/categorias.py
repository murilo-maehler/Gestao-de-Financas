"""Rotas de categorias."""
from fastapi import APIRouter

from app.errors import erro_validacao
from app.repositories import categorias as repo
from app.schemas.categoria import Categoria, CategoriaCriar

router = APIRouter(prefix="/categorias", tags=["categorias"])


@router.post("", status_code=201, response_model=Categoria)
def criar_categoria(dados: CategoriaCriar) -> dict:
    categoria = repo.criar(dados.nome)
    if categoria is None:
        raise erro_validacao("nome: categoria já existe")
    return categoria


@router.get("", response_model=list[Categoria])
def listar_categorias() -> list[dict]:
    return repo.listar()
