"""Validação de quantidades e registro de pedidos."""

from repositories.pedido_repository import (
    registrar_pedidos_simultaneos as _registrar_pedidos_simultaneos,
    validar_itens_pedido,
)


def registrar_pedido(pedidos_bebidas, pedidos_drinks, cliente_id=None):
    pedidos_bebidas, pedidos_drinks = validar_itens_pedido(
        pedidos_bebidas, pedidos_drinks
    )
    if cliente_id is None:
        return _registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks)
    return _registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks, cliente_id)


registrar_pedidos_simultaneos = registrar_pedido
