"""Operações gerais de restauração do catálogo de produtos."""

from database.inicializacao import limpar_dados_extras
from services.bootstrap import popular_dados_iniciais

def reiniciar_dados():
    """Restaura os produtos iniciais sem alterar clientes ou notas."""
    limpar_dados_extras()
    popular_dados_iniciais()
