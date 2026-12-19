from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import config
from app.database import init_db
from app.errors import registrar_handlers
from app.routers import categorias, configuracao, dashboard, exportacao, relatorios, transacoes
from seed import popular_se_vazio

_METODOS_DE_LEITURA = {"GET", "HEAD", "OPTIONS"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if config.MODO_DEMO:  # disco efêmero: repõe os dados fictícios se o banco estiver vazio
        popular_se_vazio()
    yield


app = FastAPI(title="Controle de Gastos Pessoais", lifespan=lifespan)
registrar_handlers(app)


@app.middleware("http")
async def somente_leitura(request: Request, call_next):
    """Em modo demo, recusa tudo que não seja leitura, antes de rota e validação."""
    if config.MODO_DEMO and request.method not in _METODOS_DE_LEITURA:
        return JSONResponse(status_code=403, content={"erro": "modo demo: somente leitura"})
    return await call_next(request)


app.include_router(transacoes.router)
app.include_router(categorias.router)
app.include_router(relatorios.router)
app.include_router(exportacao.router)
app.include_router(dashboard.router)
app.include_router(configuracao.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
