"""Persistência e consulta dos clientes."""

from database.conexao import gerenciar_conexao
from database.inicializacao import inicializar_banco


def cadastrar_cliente(nome, contato=None):
    inicializar_banco()
    if not isinstance(nome, str) or not nome.strip():
        raise ValueError("Informe o nome do cliente.")
    with gerenciar_conexao() as conexao:
        cursor = conexao.execute(
            "INSERT INTO clientes (nome, contato) VALUES (?, ?)",
            (" ".join(nome.strip().split()), (contato or "").strip() or None),
        )
        cliente_id = cursor.lastrowid
    return cliente_id


def listar_clientes():
    inicializar_banco()
    with gerenciar_conexao() as conexao:
        rows = conexao.execute(
            "SELECT id, nome, contato, criado_em FROM clientes ORDER BY nome COLLATE NOCASE"
        ).fetchall()
    return [dict(row) for row in rows]
