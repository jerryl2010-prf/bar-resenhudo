from dataclasses import dataclass, field


@dataclass
class Drink:
    id: int | None
    nome: str
    tipo: str
    preco: float = 0.0
    modo_de_fazer: str = ""
    bebidas_usadas: str = ""
    combinacoes: str = ""
    vezes_pedida: int = 0
    ingredientes: list[str] = field(default_factory=list)
