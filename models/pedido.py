from dataclasses import dataclass, field


@dataclass
class ItemPedido:
    categoria: str
    id: int
    nome: str
    qtd: int
    preco_unit: float
    subtotal: float


@dataclass
class Pedido:
    itens: list[ItemPedido] = field(default_factory=list)
    total: float = 0.0
