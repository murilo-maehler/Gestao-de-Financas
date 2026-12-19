"""Fixtures da suíte.

Isolamento: cada teste usa um banco SQLite novo em `tmp_path`; o `gastos.db` nunca é tocado.
"""
import pytest
from fastapi.testclient import TestClient

from app import config, database
from app.main import app


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    """Vale para TODO teste: o banco aponta para tmp_path, mesmo que o teste use TestClient direto."""
    caminho = tmp_path / "teste.db"
    monkeypatch.setattr(database, "DB_PATH", caminho)
    return caminho


@pytest.fixture(autouse=True)
def modo_demo_desligado(monkeypatch):
    """A suíte não depende de MODO_DEMO estar definida no terminal."""
    monkeypatch.setattr(config, "MODO_DEMO", False)


@pytest.fixture
def client(banco_temporario):
    with TestClient(app) as c:  # o context manager roda o lifespan (init_db)
        yield c


@pytest.fixture
def criar_categoria(client):
    def _criar(nome: str) -> dict:
        r = client.post("/categorias", json={"nome": nome})
        assert r.status_code == 201, r.text
        return r.json()

    return _criar


@pytest.fixture
def criar_transacao(client):
    def _criar(data="2026-08-01", descricao="Teste", valor=10.0, tipo="saida",
               categoria_id=None) -> dict:
        corpo = {"data": data, "descricao": descricao, "valor": valor, "tipo": tipo}
        if categoria_id is not None:
            corpo["categoria_id"] = categoria_id
        r = client.post("/transacoes", json=corpo)
        assert r.status_code == 201, r.text
        return r.json()

    return _criar
