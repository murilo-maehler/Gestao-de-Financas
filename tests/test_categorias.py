"""Categorias e associação a transações."""
import sqlite3

import pytest


def test_criar_e_listar(client):
    r = client.post("/categorias", json={"nome": "Transporte"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "nome": "Transporte"}
    client.post("/categorias", json={"nome": "Alimentação"})
    nomes = [c["nome"] for c in client.get("/categorias").json()]
    assert nomes == ["Alimentação", "Transporte"]  # ordenado pelo nome


@pytest.mark.parametrize("repetido", ["Alimentação", "alimentacao", "  ALIMENTAÇÃO  "])
def test_nome_repetido_retorna_422(client, criar_categoria, repetido):
    criar_categoria("Alimentação")
    r = client.post("/categorias", json={"nome": repetido})
    assert r.status_code == 422
    assert r.json() == {"erro": "nome: categoria já existe"}


def test_nome_vazio_retorna_422(client):
    r = client.post("/categorias", json={"nome": "   "})
    assert r.status_code == 422
    assert r.json() == {"erro": "nome: não pode ser vazio"}


def test_associar_categoria_em_post_e_put(client, criar_categoria, criar_transacao):
    alim = criar_categoria("Alimentação")
    transp = criar_categoria("Transporte")
    t = criar_transacao(categoria_id=alim["id"])
    assert t["categoria_id"] == alim["id"]
    r = client.put(f"/transacoes/{t['id']}", json={
        "data": t["data"], "descricao": t["descricao"], "valor": t["valor"], "tipo": t["tipo"],
        "categoria_id": transp["id"],
    })
    assert r.json()["categoria_id"] == transp["id"]


def test_categoria_opcional(client, criar_transacao):
    assert criar_transacao()["categoria_id"] is None


def test_categoria_id_inexistente_retorna_422(client, criar_transacao):
    corpo = {"data": "2026-08-01", "descricao": "X", "valor": 1, "tipo": "saida", "categoria_id": 999}
    r = client.post("/transacoes", json=corpo)
    assert r.status_code == 422
    assert r.json() == {"erro": "categoria_id: categoria inexistente"}
    t = criar_transacao()
    assert client.put(f"/transacoes/{t['id']}", json=corpo).status_code == 422


def test_migracao_de_banco_antigo(tmp_path, monkeypatch):
    """Banco antigo (sem categoria_id) é migrado; transações antigas ficam com null."""
    from fastapi.testclient import TestClient

    from app import database
    from app.main import app

    db = tmp_path / "antigo.db"
    conn = sqlite3.connect(db)
    conn.executescript("""
        CREATE TABLE transacoes (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL,
            descricao TEXT NOT NULL, valor REAL NOT NULL, tipo TEXT NOT NULL);
        INSERT INTO transacoes (data, descricao, valor, tipo) VALUES ('2026-01-01', 'Antiga', 5, 'saida');
    """)
    conn.commit()
    conn.close()
    monkeypatch.setattr(database, "DB_PATH", db)
    with TestClient(app) as c:
        assert c.get("/transacoes/1").json()["categoria_id"] is None
