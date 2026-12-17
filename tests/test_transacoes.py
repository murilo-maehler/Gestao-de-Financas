"""Transações: criar, listar, buscar, editar, excluir e validações."""
import pytest

VALIDA = {"data": "2026-08-01", "descricao": "Mercado", "valor": 100, "tipo": "saida"}


def test_criar_retorna_201_com_id(client):
    r = client.post("/transacoes", json=VALIDA)
    assert r.status_code == 201
    corpo = r.json()
    assert isinstance(corpo["id"], int)
    assert corpo == {**VALIDA, "valor": 100.0, "categoria_id": None, "id": corpo["id"]}


def test_valor_arredondado_e_descricao_sem_espacos(client):
    r = client.post("/transacoes", json={**VALIDA, "valor": 10.456, "descricao": "  Luz  "})
    assert r.json()["valor"] == 10.46
    assert r.json()["descricao"] == "Luz"


def test_listar_mais_recentes_primeiro(client, criar_transacao):
    a = criar_transacao(data="2026-08-01")
    b = criar_transacao(data="2026-08-10")
    c = criar_transacao(data="2026-08-10")  # mesma data: a criada por último vem antes
    ids = [t["id"] for t in client.get("/transacoes").json()]
    assert ids == [c["id"], b["id"], a["id"]]


def test_buscar_por_id(client, criar_transacao):
    t = criar_transacao()
    r = client.get(f"/transacoes/{t['id']}")
    assert r.status_code == 200
    assert r.json() == t


def test_put_altera_e_reflete_na_lista(client, criar_transacao):
    t = criar_transacao()
    novo = {"data": "2026-08-05", "descricao": "Editada", "valor": 55.5, "tipo": "entrada"}
    r = client.put(f"/transacoes/{t['id']}", json=novo)
    assert r.status_code == 200
    esperado = {**novo, "categoria_id": None, "id": t["id"]}
    assert r.json() == esperado
    assert client.get("/transacoes").json() == [esperado]


def test_delete_remove_e_buscar_depois_da_404(client, criar_transacao):
    t = criar_transacao()
    r = client.delete(f"/transacoes/{t['id']}")
    assert r.status_code == 204
    assert r.content == b""
    r = client.get(f"/transacoes/{t['id']}")
    assert r.status_code == 404
    assert r.json() == {"erro": "transação não encontrada"}
    assert client.get("/transacoes").json() == []


@pytest.mark.parametrize("metodo,kwargs", [
    ("get", {}),
    ("put", {"json": VALIDA}),
    ("delete", {}),
])
def test_id_inexistente_retorna_404(client, metodo, kwargs):
    r = getattr(client, metodo)("/transacoes/999", **kwargs)
    assert r.status_code == 404
    assert r.json() == {"erro": "transação não encontrada"}


@pytest.mark.parametrize("mudanca,mensagem", [
    ({"valor": 0}, "valor: deve ser maior que 0"),
    ({"valor": -5}, "valor: deve ser maior que 0"),
    ({"valor": 0.001}, "valor: deve ser maior que 0"),
    ({"valor": "abc"}, "valor: deve ser um número"),
    ({"tipo": "xyz"}, "tipo: deve ser 'entrada' ou 'saida'"),
    ({"data": "15/12/2026"}, "data: deve ser uma data no formato YYYY-MM-DD"),
    ({"data": 20261215}, "data: deve ser uma data no formato YYYY-MM-DD"),
    ({"data": "2026-02-30"}, "data: data inexistente"),
    ({"descricao": ""}, "descricao: não pode ser vazia"),
    ({"descricao": "   "}, "descricao: não pode ser vazia"),
])
def test_validacao_422_em_post_e_put(client, criar_transacao, mudanca, mensagem):
    t = criar_transacao()
    corpo = {**VALIDA, **mudanca}
    for r in (client.post("/transacoes", json=corpo),
              client.put(f"/transacoes/{t['id']}", json=corpo)):
        assert r.status_code == 422
        assert r.json() == {"erro": mensagem}


def test_campo_obrigatorio_faltando(client):
    corpo = dict(VALIDA)
    del corpo["valor"]
    r = client.post("/transacoes", json=corpo)
    assert r.status_code == 422
    assert r.json() == {"erro": "valor: campo obrigatório"}


def test_put_com_corpo_invalido_e_id_inexistente_da_422(client):
    r = client.put("/transacoes/999", json={**VALIDA, "valor": 0})
    assert r.status_code == 422


def test_persistencia_entre_reinicios(tmp_path, monkeypatch):
    """As transações sobrevivem ao reinício da aplicação (mesmo arquivo de banco)."""
    from fastapi.testclient import TestClient

    from app import database
    from app.main import app

    monkeypatch.setattr(database, "DB_PATH", tmp_path / "persistente.db")
    with TestClient(app) as c:
        c.post("/transacoes", json=VALIDA)
    with TestClient(app) as c:
        assert len(c.get("/transacoes").json()) == 1
