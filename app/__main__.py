"""Ponto de entrada: `python -m app` sobe o servidor com HOST/PORT das variáveis de ambiente."""
import uvicorn

from app import config

if __name__ == "__main__":
    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT)
