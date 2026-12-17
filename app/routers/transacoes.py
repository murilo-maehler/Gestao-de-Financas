"""Rotas de transações."""
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.errors import NaoEncontrado, erro_validacao
from app.repositories import categorias as repo_categorias
from app.repositories import transacoes as repo
from app.schemas.transacao import FiltrosTransacao, Transacao, TransacaoCriar

router = APIRouter(prefix="/transacoes", tags=["transacoes"])

_NAO_ENCONTRADA = "transação não encontrada"


def _validar_categoria(dados: TransacaoCriar) -> None:
    if dados.categoria_id is not None and not repo_categorias.existe(dados.categoria_id):
        raise erro_validacao("categoria_id: categoria inexistente")


@router.post("", status_code=201, response_model=Transacao)
def criar_transacao(dados: TransacaoCriar) -> dict:
    _validar_categoria(dados)
    return repo.criar(dados)


@router.get("", response_model=list[Transacao])
def listar_transacoes(filtros: Annotated[FiltrosTransacao, Query()]) -> list[dict]:
    """Filtros opcionais e combináveis: categoria (id ou nome), data_inicio, data_fim,
    valor_min, valor_max (limites inclusivos). Sem resultado → lista vazia."""
    return repo.listar(filtros)


@router.get("/{id}", response_model=Transacao)
def buscar_transacao(id: int) -> dict:
    transacao = repo.buscar(id)
    if transacao is None:
        raise NaoEncontrado(_NAO_ENCONTRADA)
    return transacao


@router.put("/{id}", response_model=Transacao)
def atualizar_transacao(id: int, dados: TransacaoCriar) -> dict:
    _validar_categoria(dados)  # corpo inválido (422) antes de id inexistente (404)
    transacao = repo.atualizar(id, dados)
    if transacao is None:
        raise NaoEncontrado(_NAO_ENCONTRADA)
    return transacao


@router.delete("/{id}", status_code=204)
def excluir_transacao(id: int) -> Response:
    if not repo.excluir(id):
        raise NaoEncontrado(_NAO_ENCONTRADA)
    return Response(status_code=204)
