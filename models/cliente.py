from dataclasses import dataclass


@dataclass
class Cliente:
    id: int | None
    nome: str
    contato: str | None = None
