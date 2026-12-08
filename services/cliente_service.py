"""Regras de cadastro e consulta de clientes."""

from repositories.cliente_repository import cadastrar_cliente, listar_clientes


def registrar_cliente(nome, contato=None):
    if not isinstance(nome, str) or not nome.strip():
        raise ValueError("Informe o nome do cliente.")
    return cadastrar_cliente(nome, contato)


__all__ = ["registrar_cliente", "listar_clientes"]
