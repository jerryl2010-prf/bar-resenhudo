"""Normalização reutilizável de texto para buscas e comparação de nomes."""

import unicodedata


def normalizar_texto(valor) -> str:
    """Remove diferenças de caixa, acentos e espaços repetidos."""
    texto = " ".join(str(valor or "").split()).casefold()
    decomposicao = unicodedata.normalize("NFD", texto)
    return "".join(
        caractere
        for caractere in decomposicao
        if unicodedata.category(caractere) != "Mn"
    )
