# Gestão de Finanças

Um dashboard para acompanhar o dinheiro do mês: quanto entrou, quanto saiu e com o que foi gasto. Por trás dele há uma API feita com FastAPI e SQLite.

**[Ver a demo](https://controle-gastos-pwxy.onrender.com)** (dados fictícios, só para consulta; pode levar 1 minuto para abrir)

![Dashboard](docs/dashboard.png)

## O que ele faz
- Mostra entradas, saídas e saldo do mês
- Separa os gastos por categoria em um gráfico
- Permite cadastrar, editar e excluir lançamentos (desligado na demo)
- Exporta o mês em CSV
- Na API, filtra por categoria, período e valor

## Tecnologias
Python, FastAPI, SQLite (SQL escrito à mão), Chart.js e pytest.

## Para rodar
Com Python 3.11 ou mais novo:

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

Abra http://127.0.0.1:8000. A documentação da API fica em `/docs`.

Para testar com dados de exemplo: `python seed.py` (apaga o que estiver no banco).

Para rodar os testes:

```bash
pip install -r requirements-dev.txt
pytest
```
