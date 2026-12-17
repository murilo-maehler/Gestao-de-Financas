"""Padronização de erros.

- Validação: HTTP 422 com {"erro": "<campo>: <mensagem em português>"}.
- Recurso inexistente: HTTP 404 com {"erro": "<mensagem>"}.
"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ErroValidacao(Exception):
    """Lançada pelas rotas para validações manuais (regras de negócio)."""

    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


class NaoEncontrado(Exception):
    """Lançada pelas rotas quando o recurso pedido não existe (HTTP 404)."""

    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


def erro_validacao(mensagem: str) -> ErroValidacao:
    """Atalho: `raise erro_validacao("mensagem")`."""
    return ErroValidacao(mensagem)


_MENSAGENS = {
    "missing": "campo obrigatório",
    "greater_than": "deve ser maior que 0",
    "greater_than_equal": "deve ser maior ou igual a 0",
    "float_parsing": "deve ser um número",
    "float_type": "deve ser um número",
    "finite_number": "deve ser um número",
    "literal_error": "deve ser 'entrada' ou 'saida'",
    "int_parsing": "deve ser um número inteiro",
    "int_type": "deve ser um número inteiro",
    "string_type": "deve ser um texto",
    "json_invalid": "JSON inválido",
    "model_attributes_type": "o corpo deve ser um objeto JSON",
}


def _traduzir(erro: dict) -> str:
    tipo = erro.get("type", "")
    if tipo == "value_error":  # mensagens dos validators em app/schemas
        ctx_erro = erro.get("ctx", {}).get("error")
        return str(ctx_erro) if ctx_erro else "valor inválido"
    return _MENSAGENS.get(tipo, "valor inválido")


def _formatar(exc: RequestValidationError) -> str:
    erros = exc.errors()
    if not erros:
        return "requisição inválida"
    primeiro = erros[0]
    campo = ".".join(
        str(p) for p in primeiro.get("loc", []) if p not in ("body", "query", "path")
    )
    msg = _traduzir(primeiro)
    if not campo:
        if primeiro.get("type") == "missing":
            return "o corpo da requisição é obrigatório"
        return msg
    return f"{campo}: {msg}"


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def _validacao(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"erro": _formatar(exc)})

    @app.exception_handler(ErroValidacao)
    async def _validacao_manual(_: Request, exc: ErroValidacao) -> JSONResponse:
        return JSONResponse(status_code=422, content={"erro": exc.mensagem})

    @app.exception_handler(NaoEncontrado)
    async def _nao_encontrado(_: Request, exc: NaoEncontrado) -> JSONResponse:
        return JSONResponse(status_code=404, content={"erro": exc.mensagem})
