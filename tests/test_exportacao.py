"""Exportação CSV."""
import csv
import io

import pytest

CABECALHO = ["id", "data", "descricao", "valor", "tipo", "categoria_id"]


def _ler_csv(resposta) -> list[list[str]]:
    return list(csv.reader(io.StringIO(resposta.text)))


@pytest.fixture
def dados(client, criar_categoria, criar_transacao):
    alim = criar_categoria("Alimentação")["id"]
    transp = criar_categoria("Transporte")["id"]
    criar_transacao("2026-08-05", "Mercado", 150.5, "saida", alim)
    criar_transacao("2026-08-12", "Uber", 30, "saida", transp)
    criar_transacao("2026-09-01", "Salário", 5000, "entrada")
    return {"alim": alim, "transp": transp}


def test_csv_sem_filtros(client, dados):
    r = client.get("/export.csv")
    assert r.status_code == 200
    assert r.headers["content-type"] == "text/csv; charset=utf-8"
    assert r.headers["content-disposition"] == 'attachment; filename="extrato.csv"'
    linhas = _ler_csv(r)
    assert linhas[0] == CABECALHO
    assert linhas[1:] == [  # mesma ordem de GET /transacoes: data DESC
        ["3", "2026-09-01", "Salário", "5000.00", "entrada", ""],
        ["2", "2026-08-12", "Uber", "30.00", "saida", str(dados["transp"])],
        ["1", "2026-08-05", "Mercado", "150.50", "saida", str(dados["alim"])],
    ]


def test_csv_bate_com_a_listagem_json(client, dados):
    linhas = _ler_csv(client.get("/export.csv"))[1:]
    assert [int(l[0]) for l in linhas] == [t["id"] for t in client.get("/transacoes").json()]


@pytest.mark.parametrize("params,descricoes", [
    ({"categoria": "alimentacao"}, ["Mercado"]),
    ({"data_inicio": "2026-09-01"}, ["Salário"]),
    ({"data_fim": "2026-08-31", "valor_max": 100}, ["Uber"]),
    ({"categoria": "transporte", "data_inicio": "2026-08-01", "data_fim": "2026-08-31",
      "valor_min": 10, "valor_max": 50}, ["Uber"]),
    ({"categoria": "inexistente"}, []),
])
def test_filtros_afetam_o_conteudo(client, dados, params, descricoes):
    linhas = _ler_csv(client.get("/export.csv", params=params))
    assert linhas[0] == CABECALHO
    assert [l[2] for l in linhas[1:]] == descricoes


@pytest.mark.parametrize("params,mensagem", [
    ({"data_inicio": "2026-08-31", "data_fim": "2026-08-01"},
     "data_fim: deve ser maior ou igual a data_inicio"),
    ({"valor_min": "abc"}, "valor_min: deve ser um número"),
])
def test_filtro_invalido_retorna_422(client, params, mensagem):
    r = client.get("/export.csv", params=params)
    assert r.status_code == 422
    assert r.json() == {"erro": mensagem}


def test_banco_vazio_so_cabecalho(client):
    assert _ler_csv(client.get("/export.csv")) == [CABECALHO]


def test_descricao_com_virgula_aspas_e_quebra_de_linha(client, criar_transacao):
    descricao = 'Jantar, "especial"\nsegunda linha'
    criar_transacao(descricao=descricao)
    linhas = _ler_csv(client.get("/export.csv"))
    assert len(linhas) == 2
    assert linhas[1][2] == descricao
