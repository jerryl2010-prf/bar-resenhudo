"""Criação e migração incremental das tabelas SQLite."""

from contextlib import closing

from database.conexao import conectar

_SCHEMA_VERSION = 1


_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS bebidas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        tipo TEXT NOT NULL,
        preco REAL NOT NULL DEFAULT 0.0 CHECK (preco >= 0),
        vezes_pedida INTEGER NOT NULL DEFAULT 0 CHECK (vezes_pedida >= 0)
    )""",
    """CREATE TABLE IF NOT EXISTS drinks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        tipo TEXT NOT NULL,
        preco REAL NOT NULL DEFAULT 0.0 CHECK (preco >= 0),
        modo_de_fazer TEXT NOT NULL DEFAULT '',
        vezes_pedida INTEGER NOT NULL DEFAULT 0 CHECK (vezes_pedida >= 0)
    )""",
    """CREATE TABLE IF NOT EXISTS condimentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL UNIQUE
    )""",
    """CREATE TABLE IF NOT EXISTS drink_bebidas (
        drink_id INTEGER NOT NULL,
        bebida_id INTEGER NOT NULL,
        PRIMARY KEY (drink_id, bebida_id),
        FOREIGN KEY (drink_id) REFERENCES drinks(id) ON DELETE CASCADE,
        FOREIGN KEY (bebida_id) REFERENCES bebidas(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS drink_condimentos (
        drink_id INTEGER NOT NULL,
        condimento_id INTEGER NOT NULL,
        PRIMARY KEY (drink_id, condimento_id),
        FOREIGN KEY (drink_id) REFERENCES drinks(id) ON DELETE CASCADE,
        FOREIGN KEY (condimento_id) REFERENCES condimentos(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        contato TEXT,
        criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS notas_fiscais (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cliente_id INTEGER NOT NULL,
        emitida_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        total REAL NOT NULL CHECK (total >= 0),
        FOREIGN KEY (cliente_id) REFERENCES clientes(id)
    )""",
    """CREATE TABLE IF NOT EXISTS itens_nota_fiscal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nota_fiscal_id INTEGER NOT NULL,
        categoria TEXT NOT NULL,
        produto_id INTEGER,
        nome_produto TEXT NOT NULL,
        quantidade INTEGER NOT NULL CHECK (quantidade > 0),
        preco_unitario REAL NOT NULL CHECK (preco_unitario >= 0),
        subtotal REAL NOT NULL CHECK (subtotal >= 0),
        FOREIGN KEY (nota_fiscal_id) REFERENCES notas_fiscais(id) ON DELETE CASCADE
    )""",
)

_COLUNAS_ADICIONAIS = {
    "bebidas": {
        "preco": "REAL NOT NULL DEFAULT 0.0",
        "vezes_pedida": "INTEGER NOT NULL DEFAULT 0",
    },
    "drinks": {
        "preco": "REAL NOT NULL DEFAULT 0.0",
        "modo_de_fazer": "TEXT NOT NULL DEFAULT ''",
        "vezes_pedida": "INTEGER NOT NULL DEFAULT 0",
    },
}


def _adicionar_colunas_ausentes(conexao) -> None:
    for tabela, definicoes in _COLUNAS_ADICIONAIS.items():
        colunas = {
            linha["name"]
            for linha in conexao.execute(f"PRAGMA table_info({tabela})").fetchall()
        }
        for nome, definicao in definicoes.items():
            if nome not in colunas:
                conexao.execute(
                    f"ALTER TABLE {tabela} ADD COLUMN {nome} {definicao}"
                )


def inicializar_banco() -> None:
    """Aplica o schema e migra colunas antigas numa única transação."""
    with closing(conectar()) as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        try:
            versao_atual = conexao.execute("PRAGMA user_version").fetchone()[0]
            if versao_atual > _SCHEMA_VERSION:
                raise RuntimeError(
                    f"O banco está na versão {versao_atual}, acima da suportada "
                    f"pela aplicação ({_SCHEMA_VERSION})."
                )
            for declaracao in _SCHEMA:
                conexao.execute(declaracao)
            _adicionar_colunas_ausentes(conexao)
            conexao.execute(
                "UPDATE bebidas SET preco = 0.0 WHERE preco IS NULL"
            )
            conexao.execute(
                "UPDATE bebidas SET vezes_pedida = 0 WHERE vezes_pedida IS NULL"
            )
            conexao.execute(
                "UPDATE drinks SET preco = 0.0 WHERE preco IS NULL"
            )
            conexao.execute(
                "UPDATE drinks SET vezes_pedida = 0 WHERE vezes_pedida IS NULL"
            )
            conexao.execute(
                "UPDATE drinks SET modo_de_fazer = '' WHERE modo_de_fazer IS NULL"
            )
            if versao_atual < _SCHEMA_VERSION:
                conexao.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise


def limpar_dados_extras() -> None:
    """Limpa o catálogo sem tocar em clientes ou notas fiscais históricas.

    Os produtos padrão são inseridos novamente por ``popular_dados_iniciais``.
    As sequências AUTOINCREMENT são preservadas para não reutilizar IDs que
    possam aparecer nas linhas históricas de uma nota fiscal.
    """
    inicializar_banco()
    with closing(conectar()) as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        try:
            # Exclusão explícita também protege bancos legados sem cascatas.
            conexao.execute("DELETE FROM drink_bebidas")
            conexao.execute("DELETE FROM drink_condimentos")
            conexao.execute("DELETE FROM drinks")
            conexao.execute("DELETE FROM bebidas")
            conexao.execute("DELETE FROM condimentos")
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise
