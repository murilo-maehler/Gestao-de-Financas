"""Acesso a dados da tabela `transacoes`."""
from app.database import get_connection
from app.schemas.categoria import normalizar_nome
from app.schemas.transacao import FiltrosTransacao, TransacaoCriar

_COLUNAS = "t.id, t.data, t.descricao, t.valor, t.tipo, t.categoria_id"
_MAIOR_ID = 2**63 - 1  # maior INTEGER do SQLite


def _valores(dados: TransacaoCriar) -> tuple:
    return (
        dados.data.isoformat(),
        dados.descricao,
        round(dados.valor, 2),
        dados.tipo,
        dados.categoria_id,
    )


def buscar(id: int) -> dict | None:
    conn = get_connection()
    try:
        linha = conn.execute(
            f"SELECT {_COLUNAS} FROM transacoes t WHERE t.id = ?", (id,)
        ).fetchone()
        return dict(linha) if linha else None
    finally:
        conn.close()


def ultimo_mes() -> str | None:
    """Mês (`YYYY-MM`) da transação mais recente, ou None se não houver transações."""
    conn = get_connection()
    try:
        return conn.execute("SELECT MAX(substr(data, 1, 7)) FROM transacoes").fetchone()[0]
    finally:
        conn.close()


def criar(dados: TransacaoCriar) -> dict:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO transacoes (data, descricao, valor, tipo, categoria_id) "
            "VALUES (?, ?, ?, ?, ?)",
            _valores(dados),
        )
        conn.commit()
        novo_id = cur.lastrowid
    finally:
        conn.close()
    return buscar(novo_id)


def listar(filtros: FiltrosTransacao | None = None) -> list[dict]:
    """Lista transações aplicando os filtros opcionais, combinados por E lógico.

    - `categoria`: id (só dígitos) ou nome (sem acento/maiúsculas); inexistente → [].
    - período e faixa de valor: limites inclusivos.

    Segurança: `condicoes` só contém trechos fixos de SQL; todo valor vindo do usuário
    vai em `params` (parâmetros vinculados `?`), nunca concatenado.
    """
    filtros = filtros or FiltrosTransacao()
    condicoes: list[str] = []
    params: list = []

    if filtros.categoria is not None:
        categoria = filtros.categoria.strip()
        # Só dígitos ASCII contam como id ("²" e "١" passam em isdigit() mas não são ids).
        if categoria.isascii() and categoria.isdigit():
            id_categoria = int(categoria)
            if id_categoria > _MAIOR_ID:  # não cabe no INTEGER do SQLite → não existe
                condicoes.append("1 = 0")
            else:
                condicoes.append("t.categoria_id = ?")
                params.append(id_categoria)
        else:
            condicoes.append("c.chave = ?")
            params.append(normalizar_nome(categoria))
    if filtros.data_inicio is not None:
        condicoes.append("t.data >= ?")
        params.append(filtros.data_inicio.isoformat())
    if filtros.data_fim is not None:
        condicoes.append("t.data <= ?")
        params.append(filtros.data_fim.isoformat())
    if filtros.valor_min is not None:
        condicoes.append("t.valor >= ?")
        params.append(filtros.valor_min)
    if filtros.valor_max is not None:
        condicoes.append("t.valor <= ?")
        params.append(filtros.valor_max)

    sql = f"SELECT {_COLUNAS} FROM transacoes t LEFT JOIN categorias c ON c.id = t.categoria_id"
    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY t.data DESC, t.id DESC"

    conn = get_connection()
    try:
        return [dict(l) for l in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def atualizar(id: int, dados: TransacaoCriar) -> dict | None:
    conn = get_connection()
    try:
        cur = conn.execute(
            "UPDATE transacoes SET data = ?, descricao = ?, valor = ?, tipo = ?, categoria_id = ? "
            "WHERE id = ?",
            (*_valores(dados), id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
    finally:
        conn.close()
    return buscar(id)


def excluir(id: int) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM transacoes WHERE id = ?", (id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()
