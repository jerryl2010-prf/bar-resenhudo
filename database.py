import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bar_bebidas.db"


def conectar():
    """Retorna a conexão com o banco de dados SQLite na pasta do projeto."""
    conexao = sqlite3.connect(DB_PATH)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON;")
    return conexao


def _garantir_colunas_atualizadas(cursor):
    """Garante que colunas novas existam mesmo em arquivos .db antigos."""
    cursor.execute("PRAGMA table_info(bebidas);")
    colunas_bebidas = [linha["name"] for linha in cursor.fetchall()]
    if colunas_bebidas:
        if "vezes_pedida" not in colunas_bebidas:
            cursor.execute(
                "ALTER TABLE bebidas ADD COLUMN vezes_pedida INTEGER DEFAULT 0;"
            )
        if "preco" not in colunas_bebidas:
            cursor.execute(
                "ALTER TABLE bebidas ADD COLUMN preco REAL NOT NULL DEFAULT 0.0;"
            )

    cursor.execute("PRAGMA table_info(drinks);")
    colunas_drinks = [linha["name"] for linha in cursor.fetchall()]
    if colunas_drinks:
        if "vezes_pedida" not in colunas_drinks:
            cursor.execute(
                "ALTER TABLE drinks ADD COLUMN vezes_pedida INTEGER DEFAULT 0;"
            )
        if "preco" not in colunas_drinks:
            cursor.execute(
                "ALTER TABLE drinks ADD COLUMN preco REAL NOT NULL DEFAULT 0.0;"
            )


def inicializar_banco():
    """Cria as tabelas principais primeiro (bebidas, drinks, condimentos) e depois as auxiliares."""
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS bebidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            tipo TEXT NOT NULL,
            preco REAL NOT NULL DEFAULT 0.0,
            vezes_pedida INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS drinks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            tipo TEXT NOT NULL,
            preco REAL NOT NULL DEFAULT 0.0,
            modo_de_fazer TEXT NOT NULL,
            vezes_pedida INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS condimentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS drink_bebidas (
            drink_id INTEGER NOT NULL,
            bebida_id INTEGER NOT NULL,
            PRIMARY KEY (drink_id, bebida_id),
            FOREIGN KEY (drink_id) REFERENCES drinks(id) ON DELETE CASCADE,
            FOREIGN KEY (bebida_id) REFERENCES bebidas(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS drink_condimentos (
            drink_id INTEGER NOT NULL,
            condimento_id INTEGER NOT NULL,
            PRIMARY KEY (drink_id, condimento_id),
            FOREIGN KEY (drink_id) REFERENCES drinks(id) ON DELETE CASCADE,
            FOREIGN KEY (condimento_id) REFERENCES condimentos(id) ON DELETE CASCADE
        );
    """
    )

    _garantir_colunas_atualizadas(cursor)

    conexao.commit()
    conexao.close()


def limpar_dados_extras():
    """Remove registros extras após os iniciais e zera contadores de consumo."""
    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("PRAGMA foreign_keys = OFF;")

        cursor.execute("DELETE FROM bebidas WHERE id > 4;")
        cursor.execute("UPDATE bebidas SET vezes_pedida = 0;")

        cursor.execute("DELETE FROM drink_bebidas WHERE drink_id > 2;")
        cursor.execute("DELETE FROM drink_condimentos WHERE drink_id > 2;")
        cursor.execute("DELETE FROM drinks WHERE id > 2;")

        cursor.execute(
            """
            DELETE FROM condimentos
            WHERE id NOT IN (
                SELECT DISTINCT condimento_id FROM drink_condimentos
            );
            """
        )

        cursor.execute(
            """
            DELETE FROM sqlite_sequence
            WHERE name IN ('bebidas', 'drinks', 'condimentos');
            """
        )

        conexao.commit()
        print(
            "\n[✓] Banco de dados limpo com sucesso! Apenas os registros iniciais foram mantidos."
        )
    except Exception as e:
        conexao.rollback()
        print(f"\n[!] Erro ao limpar o banco de dados: {e}")
    finally:
        cursor.execute("PRAGMA foreign_keys = ON;")
        conexao.close()
