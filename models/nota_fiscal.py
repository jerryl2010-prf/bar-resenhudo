from dataclasses import dataclass, field

from models.pedido import ItemPedido


@dataclass
class NotaFiscal:
    id: int | None
    cliente_id: int
    emitida_em: str
    itens: list[ItemPedido] = field(default_factory=list)
    total: float = 0.0
