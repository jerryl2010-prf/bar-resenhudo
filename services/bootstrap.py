"""Insere os produtos de exemplo quando o catálogo está vazio."""

from services.bebida_service import cadastrar_bebidas_em_lote, listar_bebidas_simples
from services.drink_service import cadastrar_drink, listar_drinks


def popular_dados_iniciais():
    """Insere produtos de exemplo somente quando cada catálogo está vazio.

    Isso permite iniciar o aplicativo repetidas vezes sem duplicar produtos e
    sem substituir o catálogo que a pessoa já cadastrou.
    """
    bebidas = listar_bebidas_simples(exibir=False)
    if not bebidas:
        bebidas_de_exemplo = [
            ("Whisky", "Destilado", 22.0),
            ("Chopp", "Cerveja", 12.0),
            ("Mar Azul", "Cerveja", 14.0),
            ("Cachaça", "Destilado", 10.0),
        ]
        cadastrar_bebidas_em_lote(bebidas_de_exemplo)
        bebidas = listar_bebidas_simples(exibir=False)

    cachaca = next(
        (bebida for bebida in bebidas if bebida["nome"].casefold() == "cachaça"),
        None,
    )
    cachaca_id = cachaca["id"] if cachaca else None

    if not listar_drinks(exibir=False):
        cadastrar_drink(
            nome="Caipirinha de Limão",
            tipo="Drink",
            preco=18.0,
            bebida_ids=[cachaca_id] if cachaca_id else [],
            ingredientes=["Limão", "Açúcar", "Gelo"],
            modo_de_fazer="Corte o limão, amasse com açúcar, adicione gelo e cachaça, e mexa bem.",
        )
        cadastrar_drink(
            nome="Suco de Maracujá com Hortelã",
            tipo="Sem álcool",
            preco=14.0,
            ingredientes=["Polpa de maracujá", "Água gelada", "Hortelã", "Açúcar"],
            modo_de_fazer="Bata o maracujá com água e açúcar, coe e finalize com folhas de hortelã.",
        )
