"""Criação de conexões SQLite para o projeto."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from models.texto import normalizar_texto


# O caminho pode ser trocado para executar testes sem tocar no banco real.
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(
    os.environ.get("BAR_RESENHUDO_DB_PATH", BASE_DIR / "bar_bebidas.db")
).expanduser()


def conectar():
    """Abre uma conexão configurada com o banco SQLite.

    Cada chamada cria uma conexão nova. Use ``gerenciar_conexao`` quando quiser
    que a transação seja confirmada automaticamente ou revertida em caso de erro.
    """
    conexao = sqlite3.connect(DB_PATH, timeout=5.0)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.execute("PRAGMA busy_timeout = 5000")
    # Permite que buscas SQL comparem nomes sem diferenciar acentos e caixa.
    conexao.create_function("normalizar", 1, normalizar_texto, deterministic=True)
    return conexao


@contextmanager
def gerenciar_conexao():
    """Agrupa uma operação em transação e sempre fecha a conexão.

    O bloco ``with`` do SQLite confirma a transação se tudo der certo e faz
    rollback se uma exceção escapar do bloco.
    """
    conexao = conectar()
    try:
        with conexao:
            yield conexao
    finally:
        conexao.close()
