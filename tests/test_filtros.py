"""Filtros combináveis de GET /transacoes."""
import pytest


@pytest.fixture
def dados(client, criar_categoria, criar_transacao):
    """Conjunto conhecido. Retorna {apelido: id}."""
    alim = criar_categoria("Alimentação")["id"]
    transp = criar_categoria("Transporte")["id"]
    t = {
        "mercado_jul": criar_transacao("2026-07-28", "Mercado jul", 200, "saida", alim),
        "mercado_ago": criar_transacao("2026-08-05", "Mercado ago", 150, "saida", alim),
        "padaria_ago": criar_transacao("2026-08-10", "Padaria", 20, "saida", alim),
        "restaurante": criar_transacao("2026-08-20", "Restaurante", 90, "saida", alim),
        "uber_ago": criar_transacao("2026-08-12", "Uber", 100, "saida", transp),
        "salario": criar_transacao("2026-08-05", "Salário", 5000, "entrada"),
        "mercado_set": criar_transacao("2026-09-02", "Mercado set", 120, "saida", alim),
    }
    return {"alim": alim, "transp": transp, **{k: v["id"] for k, v in t.items()}}


def _ids(client, **params):
    r = client.get("/transacoes", params=params)
    assert r.status_code == 200, r.text
    return {t["id"] for t in r.json()}


def test_combinacao_de_todos_os_filtros(client, dados):
    ids = _ids(client, categoria="alimentacao", data_inicio="2026-08-01", data_fim="2026-08-31",
               valor_min=50, valor_max=150)
    assert ids == {dados["mercado_ago"], dados["restaurante"]}


def test_filtro_categoria(client, dados):
    assert _ids(client, categoria="transporte") == {dados["uber_ago"]}
    assert _ids(client, categoria=str(dados["transp"])) == {dados["uber_ago"]}


@pytest.mark.parametrize("nome", ["ALIMENTAÇÃO", "  alimentacao ", "Alimentação"])
def test_filtro_categoria_por_nome_normalizado(client, dados, nome):
    esperado = {dados[k] for k in ("mercado_jul", "mercado_ago", "padaria_ago",
                                   "restaurante", "mercado_set")}
    ids = _ids(client, categoria=nome)
    assert ids == esperado
    assert dados["salario"] not in ids  # transação sem categoria nunca entra no filtro


def test_filtro_valor_com_centavos_no_limite(client, criar_transacao):
    t = criar_transacao(valor=19.99)
    criar_transacao(valor=20)
    assert _ids(client, valor_min=19.99, valor_max=19.99) == {t["id"]}


def test_filtro_data_inicio(client, dados):
    assert _ids(client, data_inicio="2026-09-01") == {dados["mercado_set"]}


def test_filtro_data_fim(client, dados):
    assert _ids(client, data_fim="2026-07-31") == {dados["mercado_jul"]}


def test_filtro_valor_min(client, dados):
    assert _ids(client, valor_min=1000) == {dados["salario"]}


def test_filtro_valor_max(client, dados):
    assert _ids(client, valor_max=20) == {dados["padaria_ago"]}


def test_limites_sao_inclusivos(client, dados):
    assert _ids(client, data_inicio="2026-08-05", data_fim="2026-08-05") == {
        dados["mercado_ago"], dados["salario"]}
    assert _ids(client, valor_min=150, valor_max=150) == {dados["mercado_ago"]}


def test_sem_filtros_traz_tudo_em_ordem(client, dados):
    lista = client.get("/transacoes").json()
    assert len(lista) == 7
    datas = [t["data"] for t in lista]
    assert datas == sorted(datas, reverse=True)


def test_filtros_mantem_ordenacao(client, dados):
    lista = client.get("/transacoes", params={"categoria": "alimentacao"}).json()
    datas = [t["data"] for t in lista]
    assert datas == sorted(datas, reverse=True)


@pytest.mark.parametrize("params", [
    {"categoria": "inexistente"},
    {"categoria": "999"},
    {"categoria": "²"},          # dígito Unicode: antes dava 500
    {"categoria": "9" * 25},     # id maior que o INTEGER do SQLite: antes dava 500
    {"categoria": "transporte", "valor_min": 1000},
    {"data_inicio": "2030-01-01"},
])
def test_sem_resultado_retorna_lista_vazia(client, dados, params):
    r = client.get("/transacoes", params=params)
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.parametrize("params,mensagem", [
    ({"data_inicio": "2026-08-31", "data_fim": "2026-08-01"},
     "data_fim: deve ser maior ou igual a data_inicio"),
    ({"valor_min": 100, "valor_max": 10}, "valor_max: deve ser maior ou igual a valor_min"),
    ({"data_inicio": "01/08/2026"}, "data_inicio: deve ser uma data no formato YYYY-MM-DD"),
    ({"data_fim": "2026-02-30"}, "data_fim: data inexistente"),
    ({"valor_min": "abc"}, "valor_min: deve ser um número"),
    ({"valor_max": -1}, "valor_max: deve ser maior ou igual a 0"),
    ({"valor_min": "inf"}, "valor_min: deve ser um número"),
    ({"valor_min": "nan"}, "valor_min: deve ser um número"),
    ({"valor_min": ""}, "valor_min: deve ser um número"),
    ({"valor_min": -5}, "valor_min: deve ser maior ou igual a 0"),
    ({"data_inicio": ""}, "data_inicio: deve ser uma data no formato YYYY-MM-DD"),
])
def test_parametros_invalidos_retornam_422(client, params, mensagem):
    r = client.get("/transacoes", params=params)
    assert r.status_code == 422
    assert r.json() == {"erro": mensagem}


def test_parametro_com_sql_malicioso_e_tratado_como_texto(client, dados):
    r = client.get("/transacoes", params={"categoria": "x' OR '1'='1"})
    assert r.status_code == 200
    assert r.json() == []
    assert len(client.get("/transacoes").json()) == 7  # nada foi afetado
