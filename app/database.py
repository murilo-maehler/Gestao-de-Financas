"""Acesso ao banco SQLite (biblioteca padrão, sem ORM)."""
import sqlite3
from pathlib import Path

from app import config

DB_PATH = Path(config.DATABASE_PATH)

# Cada spec adiciona aqui seus CREATE TABLE IF NOT EXISTS.
SCHEMA = """
CREATE TABLE IF NOT EXISTS categorias (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT    NOT NULL,          -- como o usuário digitou (exibição)
    chave TEXT    NOT NULL UNIQUE    -- nome normalizado (sem acento, minúsculo)
);

CREATE TABLE IF NOT EXISTS transacoes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    data         TEXT    NOT NULL,   -- ISO YYYY-MM-DD
    descricao    TEXT    NOT NULL,
    valor        REAL    NOT NULL,   -- 2 casas decimais
    tipo         TEXT    NOT NULL,   -- 'entrada' | 'saida'
    categoria_id INTEGER REFERENCES categorias(id)  -- opcional (NULL)
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrar(conn: sqlite3.Connection) -> None:
    """Ajusta bancos criados por versões anteriores."""
    colunas = {linha["name"] for linha in conn.execute("PRAGMA table_info(transacoes)")}
    if "categoria_id" not in colunas:  # migração: categoria_id
        conn.execute(
            "ALTER TABLE transacoes ADD COLUMN categoria_id INTEGER REFERENCES categorias(id)"
        )


def init_db() -> None:
    """Cria o arquivo do banco (se não existir), as tabelas e aplica migrações."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)  # ex.: disco montado em /var/data
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        _migrar(conn)
        conn.commit()
    finally:
        conn.close()
