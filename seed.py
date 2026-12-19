"""Popula o banco com dados fictícios (out–dez/2026) para testar a API e o dashboard.

Uso:  python seed.py
Apaga TODOS os dados do banco configurado (DATABASE_PATH, padrão gastos.db) e recria do zero.
Reproduzível: random com seed fixa (42).
"""
import calendar
import random
import sqlite3

from app.database import get_connection, init_db
from app.schemas.categoria import normalizar_nome

SEED = 42
ANO = 2026
MESES = [10, 11, 12]

CATEGORIAS = [
    "Moradia", "Alimentação", "Transporte", "Lazer",
    "Saúde", "Educação", "Salário", "Freelance",
]

DESCRICOES = {
    "Freelance": [
        "Freelance - site institucional", "Freelance - landing page",
        "Freelance - manutenção de sistema", "Freelance - consultoria em dados",
        "Freelance - automação de planilhas", "Freelance - API para cliente",
    ],
    "Alimentação": [
        "Mercado - compra semanal", "Mercado - reposição", "Supermercado Pão de Açúcar",
        "Atacadão - compra do mês", "Hortifruti - frutas e verduras", "Padaria e frios",
        "Açougue - carnes da semana", "Feira livre", "Mercadinho do bairro",
        "Mercado - itens de limpeza",
    ],
    "Transporte": [
        "Uber para o centro", "Uber para o trabalho", "99 - volta para casa",
        "Recarga do bilhete único", "Combustível - posto Shell", "Estacionamento shopping",
        "Combustível - posto Ipiranga", "Uber para o aeroporto",
    ],
    "Lazer": [
        "Netflix", "Spotify", "Cinema com amigos", "Barzinho sexta-feira",
        "Show no fim de semana", "Restaurante japonês", "Ingresso do jogo",
        "Livraria - livro novo", "Pizza no sábado",
    ],
    "Saúde": [
        "Consulta médica", "Farmácia - remédios", "Exame de sangue",
        "Dentista - limpeza", "Academia - mensalidade", "Fisioterapia",
    ],
    "Educação": [
        "Curso online de Python", "Mensalidade curso de inglês", "Udemy - curso de IA",
        "Alura - assinatura mensal", "Livros técnicos",
    ],
}


def _data(mes: int, dia: int | None = None) -> str:
    ultimo = calendar.monthrange(ANO, mes)[1]
    dia = dia if dia is not None else random.randint(1, ultimo)
    return f"{ANO}-{mes:02d}-{min(dia, ultimo):02d}"


def _valor(minimo: float, maximo: float) -> float:
    return round(random.uniform(minimo, maximo), 2)


def gerar_transacoes(ids: dict[str, int]) -> list[tuple]:
    """Retorna tuplas (data, descricao, valor, tipo, categoria_id)."""
    t: list[tuple] = []

    def add(mes, dia, descricao, valor, tipo, categoria):
        t.append((_data(mes, dia), descricao, valor, tipo, ids[categoria]))

    def varias(mes, qtd, categoria, minimo, maximo):
        for _ in range(qtd):
            add(mes, None, random.choice(DESCRICOES[categoria]), _valor(minimo, maximo),
                "saida", categoria)

    for mes in MESES:
        add(mes, 5, "Salário", _valor(3400, 3600), "entrada", "Salário")
        for _ in range(random.randint(1, 2)):
            add(mes, None, random.choice(DESCRICOES["Freelance"]), _valor(500, 1500),
                "entrada", "Freelance")
        add(mes, 10, "Aluguel do apartamento", _valor(1150, 1250), "saida", "Moradia")

        varias(mes, random.randint(8, 12), "Alimentação", 50, 250)
        varias(mes, random.randint(4, 6), "Transporte", 15, 80)
        varias(mes, random.randint(2, 4), "Lazer", 30, 150)
        varias(mes, random.randint(1, 2), "Saúde", 50, 300)
        varias(mes, 1, "Educação", 100, 200)

    t.sort(key=lambda x: x[0])  # ids crescem com a data
    return t


def inserir_dados(conn: sqlite3.Connection) -> None:
    """Insere categorias e transações fictícias (sem commit: quem chama confirma)."""
    random.seed(SEED)
    ids: dict[str, int] = {}
    for nome in CATEGORIAS:
        cur = conn.execute(
            "INSERT INTO categorias (nome, chave) VALUES (?, ?)", (nome, normalizar_nome(nome))
        )
        ids[nome] = cur.lastrowid

    conn.executemany(
        "INSERT INTO transacoes (data, descricao, valor, tipo, categoria_id)"
        " VALUES (?, ?, ?, ?, ?)",
        gerar_transacoes(ids),
    )


def popular_se_vazio() -> bool:
    """Popula só se não houver transações nem categorias; nunca apaga nada."""
    conn = get_connection()
    try:
        tem_dados = conn.execute(
            "SELECT EXISTS(SELECT 1 FROM transacoes) OR EXISTS(SELECT 1 FROM categorias)"
        ).fetchone()[0]
        if tem_dados:
            return False
        inserir_dados(conn)
        conn.commit()
        return True
    finally:
        conn.close()


def main() -> None:
    # Limpa tudo: derruba as tabelas e deixa init_db() recriá-las (ids voltam a 1).
    init_db()
    conn = get_connection()
    try:
        conn.execute("DROP TABLE IF EXISTS transacoes")
        conn.execute("DROP TABLE IF EXISTS categorias")
        conn.commit()
    finally:
        conn.close()
    init_db()

    conn = get_connection()
    try:
        inserir_dados(conn)
        conn.commit()

        n_cat = conn.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]
        n_tr = conn.execute("SELECT COUNT(*) FROM transacoes").fetchone()[0]
        print(f"Banco recriado: {n_cat} categorias e {n_tr} transações criadas.")
        for linha in conn.execute(
            "SELECT substr(data, 1, 7) AS mes, COUNT(*) AS qtd,"
            " ROUND(SUM(CASE WHEN tipo = 'entrada' THEN valor ELSE 0 END), 2) AS entradas,"
            " ROUND(SUM(CASE WHEN tipo = 'saida' THEN valor ELSE 0 END), 2) AS saidas"
            " FROM transacoes GROUP BY mes ORDER BY mes"
        ):
            print(f"  {linha['mes']}: {linha['qtd']:>2} transações | "
                  f"entradas R$ {linha['entradas']:>8.2f} | saídas R$ {linha['saidas']:>8.2f}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
