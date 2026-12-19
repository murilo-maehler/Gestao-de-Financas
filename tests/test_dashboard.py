"""Dashboard HTML e configuração por ambiente."""
import importlib

import pytest


def test_dashboard_servido_na_raiz(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    html = r.text
    assert '<canvas id="grafico"' in html
    assert "cdn.jsdelivr.net/npm/chart.js@" in html
    assert "/resumo?mes=" in html                  # cards e gastos por categoria do mês
    assert "/transacoes" in html                   # tabela do mês e formulário (POST/PUT/DELETE)
    assert "/categorias" in html                   # select de categoria do formulário
    assert "/export.csv" in html


def test_dashboard_fora_do_openapi_e_health_continua(client):
    assert "/" not in client.get("/openapi.json").json()["paths"]
    assert client.get("/health").json() == {"status": "ok"}


def test_config_le_variaveis_de_ambiente(monkeypatch):
    from app import config

    monkeypatch.setenv("PORT", "9123")
    monkeypatch.setenv("HOST", "0.0.0.0")
    monkeypatch.setenv("DATABASE_PATH", "/var/data/gastos.db")
    try:
        importlib.reload(config)
        assert (config.PORT, config.HOST, config.DATABASE_PATH) == (9123, "0.0.0.0", "/var/data/gastos.db")
    finally:
        monkeypatch.delenv("PORT")
        monkeypatch.delenv("HOST")
        monkeypatch.delenv("DATABASE_PATH")
        importlib.reload(config)


def test_config_padroes(monkeypatch):
    from app import config

    for var in ("PORT", "HOST", "DATABASE_PATH"):
        monkeypatch.delenv(var, raising=False)
    importlib.reload(config)
    assert (config.PORT, config.HOST, config.DATABASE_PATH) == (8000, "127.0.0.1", "gastos.db")


@pytest.mark.parametrize("porta", ["abc", "0", "70000"])
def test_config_porta_invalida(monkeypatch, porta):
    from app import config

    monkeypatch.setenv("PORT", porta)
    try:
        with pytest.raises(ValueError, match="PORT inválida"):
            importlib.reload(config)
    finally:
        monkeypatch.delenv("PORT")
        importlib.reload(config)
