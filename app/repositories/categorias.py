"""Acesso a dados da tabela `categorias`."""
import sqlite3

from app.database import get_connection
from app.schemas.categoria import normalizar_nome


def criar(nome: str) -> dict | None:
    """Cria a categoria. Retorna None se já existir uma com o mesmo nome normalizado."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO categorias (nome, chave) VALUES (?, ?)", (nome, normalizar_nome(nome))
        )
        conn.commit()
        return {"id": cur.lastrowid, "nome": nome}
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def listar() -> list[dict]:
    conn = get_connection()
    try:
        linhas = conn.execute("SELECT id, nome FROM categorias ORDER BY chave").fetchall()
        return [dict(l) for l in linhas]
    finally:
        conn.close()


def existe(id: int) -> bool:
    conn = get_connection()
    try:
        return conn.execute("SELECT 1 FROM categorias WHERE id = ?", (id,)).fetchone() is not None
    finally:
        conn.close()
