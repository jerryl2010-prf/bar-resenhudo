"""Conversão de timestamps UTC armazenados pelo SQLite para exibição local."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def formatar_data_brasilia(valor: str | None) -> str:
    """Formata um timestamp SQLite UTC no fuso de Brasília, sem mudar o banco."""
    if not valor:
        return "Data indisponível"

    try:
        instante = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return str(valor)

    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=timezone.utc)

    try:
        fuso_brasilia = ZoneInfo("America/Sao_Paulo")
    except ZoneInfoNotFoundError:
        fuso_brasilia = timezone(timedelta(hours=-3), name="BRT")

    return instante.astimezone(fuso_brasilia).strftime("%d/%m/%Y %H:%M:%S")
