"""Inicializa o banco e escolhe a interface gráfica ou o terminal."""

import sys

from database.inicializacao import inicializar_banco
from services.bootstrap import popular_dados_iniciais


def main(modo="grafico"):
    """Prepara o banco e abre a interface gráfica ou o terminal.

    O parâmetro ``modo`` aceita ``"grafico"`` (padrão) ou ``"terminal"``.
    A interface gráfica é importada só quando necessária para não carregar
    Flet ao iniciar a versão de terminal.
    """
    inicializar_banco()
    popular_dados_iniciais()

    if modo == "terminal":
        from interfaces.terminal import main as iniciar_terminal

        iniciar_terminal()
        return

    try:
        from interfaces.grafica import iniciar_interface
        iniciar_interface()
    except Exception as erro:
        # Se a janela gráfica não puder abrir, o bar continua disponível no terminal.
        print(f"[!] Não foi possível abrir a interface gráfica: {erro}")
        print("    Iniciando a versão de terminal.")
        from interfaces.terminal import main as iniciar_terminal

        iniciar_terminal()


if __name__ == "__main__":
    # ``python main.py --terminal`` abre a alternativa sem janela gráfica.
    main("terminal" if "--terminal" in sys.argv else "grafico")
