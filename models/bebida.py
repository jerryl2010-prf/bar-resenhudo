from dataclasses import dataclass


@dataclass
class Bebida:
    id: int | None
    nome: str
    tipo: str
    preco: float = 0.0
    vezes_pedida: int = 0
