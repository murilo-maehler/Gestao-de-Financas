"""Modo demo: somente leitura, seed automático e /config."""
import importlib

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app

TRANSACAO = {"data": "2026-08-01", "descricao": "Teste", "valor": 10.0, "tipo": "saida"}
LEITURAS = [
    "/", "/health", "/config", "/transacoes", "/transacoes/1", "/categorias",
    "/saldo", "/resumo?mes=2026-12", "/export.csv",
]


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(config, "MODO_DEMO", True)


@pytest.fixture
def client_demo(demo, client):
    return client


@pytest.mark.parametrize("metodo,url,corpo", [
    ("POST", "/transacoes", TRANSACAO),
    ("POST", "/transacoes", {}),  # 403 vem antes da validação
    ("POST", "/categorias", {"nome": "Nova"}),
    ("PUT", "/transacoes/1", TRANSACAO),
    ("PUT", "/transacoes/99999", TRANSACAO),  # 403 vem antes do 404
    ("DELETE", "/transacoes/1", None),
    ("PATCH", "/transacoes/1", TRANSACAO),
    ("TRACE", "/transacoes", None),
])
def test_demo_recusa_escrita(client_demo, metodo, url, corpo):
    antes = client_demo.get("/export.csv").text
    categorias = client_demo.get("/categorias").json()

    r = client_demo.request(metodo, url, json=corpo)

    assert r.status_code == 403
    assert r.json() == {"erro": "modo demo: somente leitura"}
    assert client_demo.get("/export.csv").text == antes
    assert client_demo.get("/categorias").json() == categorias


@pytest.mark.parametrize("metodo", ["HEAD", "OPTIONS"])
def test_demo_nao_bloqueia_head_e_options(client_demo, metodo):
    assert client_demo.request(metodo, "/transacoes").status_code != 403


def test_escrita_normal_com_modo_desligado(client):
    assert client.post("/categorias", json={"nome": "Nova"}).status_code == 201
    r = client.post("/transacoes", json=TRANSACAO)
    assert r.status_code == 201
    url = f"/transacoes/{r.json()['id']}"
    assert client.put(url, json=TRANSACAO).status_code == 200
    assert client.delete(url).status_code == 204


@pytest.mark.parametrize("ligado", [True, False])
@pytest.mark.parametrize("url", LEITURAS)
def test_leitura_funciona_nos_dois_modos(monkeypatch, client, criar_transacao, ligado, url):
    criar_transacao()
    monkeypatch.setattr(config, "MODO_DEMO", ligado)
    assert client.get(url).status_code == 200


def test_demo_popula_banco_vazio_sem_duplicar_ao_reiniciar(demo):
    with TestClient(app) as c:
        primeira = c.get("/transacoes").json()
        categorias = c.get("/categorias").json()
    assert primeira and len(categorias) == 8
    with TestClient(app) as c:
        assert c.get("/transacoes").json() == primeira
        assert c.get("/categorias").json() == categorias


@pytest.mark.parametrize("recurso,corpo", [
    ("/transacoes", TRANSACAO),
    ("/categorias", {"nome": "Lazer"}),  # nome que também existe no seed
])
def test_demo_nao_mexe_em_banco_com_dados(monkeypatch, recurso, corpo):
    with TestClient(app) as c:
        assert c.post(recurso, json=corpo).status_code == 201
        antes = (c.get("/transacoes").json(), c.get("/categorias").json())
    monkeypatch.setattr(config, "MODO_DEMO", True)
    with TestClient(app) as c:
        assert (c.get("/transacoes").json(), c.get("/categorias").json()) == antes


def test_modo_desligado_nao_popula(client):
    assert client.get("/transacoes").json() == []
    assert client.get("/categorias").json() == []


def test_config_em_modo_demo_aponta_o_ultimo_mes_com_dados(client_demo):
    assert client_demo.get("/config").json() == {"modo_demo": True, "mes_inicial": "2026-12"}


def test_config_com_modo_desligado(client, criar_transacao):
    criar_transacao()
    assert client.get("/config").json() == {"modo_demo": False, "mes_inicial": None}


@pytest.mark.parametrize("valor,esperado", [
    (None, False), ("", False), ("0", False), ("true", False), ("1", True),
])
def test_variavel_modo_demo(monkeypatch, valor, esperado):
    with monkeypatch.context() as m:
        if valor is None:
            m.delenv("MODO_DEMO", raising=False)
        else:
            m.setenv("MODO_DEMO", valor)
        lido = importlib.reload(config).MODO_DEMO
    importlib.reload(config)
    assert lido is esperado
