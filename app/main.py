from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.errors import registrar_handlers
from app.routers import categorias, dashboard, exportacao, relatorios, transacoes


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Controle de Gastos Pessoais", lifespan=lifespan)
registrar_handlers(app)
app.include_router(transacoes.router)
app.include_router(categorias.router)
app.include_router(relatorios.router)
app.include_router(exportacao.router)
app.include_router(dashboard.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
