"""Configuração via variáveis de ambiente (nada sensível fica no código).

| Variável        | Padrão        | Uso                                            |
|-----------------|---------------|------------------------------------------------|
| `DATABASE_PATH` | `gastos.db`   | caminho do arquivo SQLite                      |
| `HOST`          | `127.0.0.1`   | interface do servidor (`0.0.0.0` em deploy)    |
| `PORT`          | `8000`        | porta do servidor (o Render define sozinho)    |
| `MODO_DEMO`     | desligado     | `1` = somente leitura com dados fictícios      |
"""
import os


def _ler_porta(valor: str) -> int:
    try:
        porta = int(valor)
    except ValueError:
        raise ValueError(f"PORT inválida: {valor!r} (use um número entre 1 e 65535)") from None
    if not 1 <= porta <= 65535:
        raise ValueError(f"PORT inválida: {porta} (use um número entre 1 e 65535)")
    return porta


DATABASE_PATH: str = os.getenv("DATABASE_PATH", "gastos.db")
HOST: str = os.getenv("HOST", "127.0.0.1")
PORT: int = _ler_porta(os.getenv("PORT", "8000"))
MODO_DEMO: bool = os.getenv("MODO_DEMO") == "1"
