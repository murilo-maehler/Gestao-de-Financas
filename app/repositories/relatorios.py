"""Agregações (feitas no SQL, arredondadas para 2 casas)."""
from app.database import get_connection

_SQL_TOTAIS = """
SELECT ROUND(COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor END), 0), 2)       AS entradas,
       ROUND(COALESCE(SUM(CASE WHEN tipo = 'saida'   THEN valor END), 0), 2)       AS saidas,
       ROUND(COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor ELSE -valor END), 0), 2) AS saldo
FROM transacoes
"""

_SQL_GASTOS_POR_CATEGORIA = """
SELECT c.nome AS categoria, ROUND(SUM(t.valor), 2) AS total
FROM transacoes t
LEFT JOIN categorias c ON c.id = t.categoria_id
WHERE t.tipo = 'saida' AND substr(t.data, 1, 7) = ?
GROUP BY t.categoria_id
ORDER BY total DESC, c.chave
"""


def totais(mes: str | None = None) -> dict:
    """Entradas, saídas e saldo; de todas as transações ou só do mês `YYYY-MM`."""
    sql, params = _SQL_TOTAIS, ()
    if mes is not None:
        sql += " WHERE substr(data, 1, 7) = ?"
        params = (mes,)
    conn = get_connection()
    try:
        return dict(conn.execute(sql, params).fetchone())
    finally:
        conn.close()


def gastos_por_categoria(mes: str) -> list[dict]:
    """Soma das saídas do mês por categoria (categoria None = sem categoria)."""
    conn = get_connection()
    try:
        return [dict(l) for l in conn.execute(_SQL_GASTOS_POR_CATEGORIA, (mes,)).fetchall()]
    finally:
        conn.close()
