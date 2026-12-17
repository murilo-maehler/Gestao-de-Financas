"""Saldo e resumo mensal."""
import pytest


@pytest.fixture
def agosto(client, criar_categoria, criar_transacao):
    alim = criar_categoria("Alimentação")["id"]
    transp = criar_categoria("Transporte")["id"]
    sal = criar_categoria("Salário")["id"]
    criar_transacao("2026-08-05", "Salário", 5000, "entrada", sal)
    criar_transacao("2026-08-10", "Mercado", 300.10, "saida", alim)
    criar_transacao("2026-08-20", "Restaurante", 150.25, "saida", alim)
    criar_transacao("2026-08-15", "Uber", 80, "saida", transp)
    criar_transacao("2026-08-31", "Presente", 19.99, "saida")
    criar_transacao("2026-09-01", "Freela", 0.1, "entrada")
    criar_transacao("2026-09-02", "Freela", 0.2, "entrada")
    criar_transacao("2026-09-03", "Mercado", 100, "saida", alim)


def test_saldo_banco_vazio(client):
    assert client.get("/saldo").json() == {"entradas": 0.0, "saidas": 0.0, "saldo": 0.0}


def test_saldo_todas_as_transacoes(client, agosto):
    assert client.get("/saldo").json() == {"entradas": 5000.3, "saidas": 650.34, "saldo": 4349.96}


def test_resumo_do_mes(client, agosto):
    r = client.get("/resumo", params={"mes": "2026-08"})
    assert r.status_code == 200
    assert r.json() == {
        "mes": "2026-08", "entradas": 5000.0, "saidas": 550.34, "saldo": 4449.66,
        "por_categoria": [
            {"categoria": "Alimentação", "total": 450.35},
            {"categoria": "Transporte", "total": 80.0},
            {"categoria": None, "total": 19.99},
        ],
    }


def test_por_categoria_soma_igual_a_saidas(client, agosto):
    j = client.get("/resumo", params={"mes": "2026-08"}).json()
    assert round(sum(i["total"] for i in j["por_categoria"]), 2) == j["saidas"]


def test_resumo_nao_mistura_meses_e_arredonda(client, agosto):
    j = client.get("/resumo", params={"mes": "2026-09"}).json()
    assert (j["entradas"], j["saidas"], j["saldo"]) == (0.3, 100.0, -99.7)


def test_mes_sem_transacoes_retorna_zeros(client, agosto):
    r = client.get("/resumo", params={"mes": "2026-01"})
    assert r.status_code == 200
    assert r.json() == {"mes": "2026-01", "entradas": 0.0, "saidas": 0.0, "saldo": 0.0,
                        "por_categoria": []}


@pytest.mark.parametrize("mes", ["2026-8", "2026-13", "2026-00", "08-2026", "abc", "2026-08-01", ""])
def test_mes_malformado_retorna_422(client, mes):
    r = client.get("/resumo", params={"mes": mes})
    assert r.status_code == 422
    assert r.json() == {"erro": "mes: deve estar no formato YYYY-MM"}


def test_mes_obrigatorio(client):
    r = client.get("/resumo")
    assert r.status_code == 422
    assert r.json() == {"erro": "mes: campo obrigatório"}
