import unicodedata

from bebidas_dao import (
    TIPOS_BEBIDA_PADRAO,
    TIPOS_DRINK_PADRAO,
    buscar_por_ingrediente,
    buscar_por_tipo,
    cadastrar_bebida_simples,
    cadastrar_bebidas_em_lote,
    cadastrar_drink,
    editar_drink,
    listar_bebidas_simples,
    listar_condimentos,
    listar_drinks,
    registrar_pedidos_simultaneos,
)
from database import inicializar_banco, limpar_dados_extras


def _normalizar_texto(texto):
    """Remove acentos, extras de espaço e deixa em minúsculas."""
    sem_acento = "".join(
        ch
        for ch in unicodedata.normalize("NFD", texto.strip().lower())
        if unicodedata.category(ch) != "Mn"
    )
    return " ".join(sem_acento.split())


def _ler_preco(prompt="Preço em R$ (ex.: 18.50 ou 18,50): ", permitir_vazio=False):
    """Lê um valor decimal positivo com vírgula ou ponto."""
    while True:
        bruto = input(prompt).strip().replace(",", ".")
        if not bruto and permitir_vazio:
            return None
        try:
            valor = float(bruto)
            if valor < 0:
                print("[!] O preço não pode ser negativo.")
                continue
            return round(valor, 2)
        except ValueError:
            print("[!] Preço inválido. Digite um número (ex.: 15.00 ou 15,00).")


def _escolher_tipo(opcoes_padrao, titulo="Tipo"):
    """Permite escolher um tipo rápido por número ou digitar outro."""
    print(f"\n{titulo}:")
    for idx, nome_tipo in enumerate(opcoes_padrao, start=1):
        print(f"{idx} - {nome_tipo}")
    print(f"{len(opcoes_padrao) + 1} - Outro (digitar)")

    escolha = input("Escolha uma opção: ").strip()
    if escolha.isdigit():
        num = int(escolha)
        if 1 <= num <= len(opcoes_padrao):
            return opcoes_padrao[num - 1]
        if num == len(opcoes_padrao) + 1:
            return input("Digite o tipo: ").strip()

    if escolha:
        return escolha
    return ""


def popular_dados_iniciais():
    """Popula o banco com bebidas, condimentos e drinks iniciais se estiver vazio."""
    bebidas_existentes = listar_bebidas_simples(exibir=False)
    if not bebidas_existentes:
        cadastrar_bebidas_em_lote(
            [
                ("Whisky", "Destilado", 22.0),
                ("Chopp", "Cerveja", 12.0),
                ("Mar Azul", "Cerveja", 14.0),
                ("Cachaça", "Destilado", 10.0),
            ]
        )
        bebidas_existentes = listar_bebidas_simples(exibir=False)

    cachaca_id = next(
        (b["id"] for b in bebidas_existentes if b["nome"].lower() == "cachaça"),
        None,
    )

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


def _encontrar_item_por_nome(nome_digitado, bebidas, drinks):
    """
    Busca um item pelo nome escrito, ignorando caixa alta/baixa e acentos.
    Suporta correspondência exata ou parcial (ex.: 'caipirinha' -> 'Caipirinha de Limão').
    Retorna ('bebida', id) ou ('drink', id) ou (None, None).
    """
    alvo = _normalizar_texto(nome_digitado)
    if not alvo:
        return None, None

    for b in bebidas:
        if _normalizar_texto(b["nome"]) == alvo:
            return "bebida", b["id"]

    for d in drinks:
        if _normalizar_texto(d["nome"]) == alvo:
            return "drink", d["id"]

    for b in bebidas:
        if alvo in _normalizar_texto(b["nome"]):
            return "bebida", b["id"]

    for d in drinks:
        if alvo in _normalizar_texto(d["nome"]):
            return "drink", d["id"]

    return None, None


def _extrair_qtd_e_nome(trecho):
    """
    Permite 'whisky', '2 whisky', '2x whisky' ou 'whisky x2'.
    Retorna (qtd, nome).
    """
    texto = " ".join(trecho.strip().split())
    if not texto:
        return 1, ""

    partes = texto.split()
    if len(partes) >= 2:
        primeiro = partes[0].rstrip("xX")
        if primeiro.isdigit():
            qtd = max(1, int(primeiro))
            return qtd, " ".join(partes[1:])

        ultimo = partes[-1]
        if ultimo.lower().startswith("x") and ultimo[1:].isdigit():
            qtd = max(1, int(ultimo[1:]))
            return qtd, " ".join(partes[:-1])

    return 1, texto


def fluxo_pedir():
    """Permite fazer pedidos escrevendo os nomes (ex.: whisky, caipirinha)."""
    bebidas = listar_bebidas_simples(exibir=True)
    drinks = listar_drinks(exibir=True, exibir_modo_de_fazer=False)

    if not bebidas and not drinks:
        print("\n[!] Não há bebidas ou drinks cadastrados no momento.")
        return

    print("\n--- PEDIR ---")
    entrada = input(
        "Escreva o(s) pedido(s) separados por vírgula (ex.: whisky, caipirinha): "
    ).strip()

    if not entrada:
        print("[!] Nenhum item digitado.")
        return

    pedidos_bebidas = {}
    pedidos_drinks = {}
    nao_encontrados = []

    for parte in entrada.split(","):
        if not parte.strip():
            continue
        qtd, nome_item = _extrair_qtd_e_nome(parte)
        categoria, item_id = _encontrar_item_por_nome(
            nome_item, bebidas, drinks
        )
        if categoria == "bebida":
            pedidos_bebidas[item_id] = pedidos_bebidas.get(item_id, 0) + qtd
        elif categoria == "drink":
            pedidos_drinks[item_id] = pedidos_drinks.get(item_id, 0) + qtd
        else:
            nao_encontrados.append(nome_item)

    if nao_encontrados:
        print(
            "\n[!] Não encontrado(s): " + ", ".join(nao_encontrados)
        )

    registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks)


def fluxo_adicionar_bebida_simples():
    """Fluxo do gerente para cadastrar uma ou várias bebidas com tipo e preço."""
    print("\n--- NOVA BEBIDA ---")
    nomes_raw = input(
        "Nome(s) da(s) bebida(s) (separadas por vírgula, ex.: Campari, Gim, Vermute): "
    ).strip()
    nomes = [n.strip() for n in nomes_raw.split(",") if n.strip()]
    if not nomes:
        print("[!] O nome da bebida não pode ser vazio.")
        return []

    if len(nomes) == 1:
        tipo = _escolher_tipo(TIPOS_BEBIDA_PADRAO, f"Tipo de '{nomes[0]}'")
        if not tipo:
            print("[!] O tipo não pode ser vazio.")
            return []
        preco = _ler_preco(f"Preço de '{nomes[0]}' em R$: ")
        novo_id = cadastrar_bebida_simples(nomes[0], tipo, preco=preco)
        print(f'\n[✓] Bebida "{nomes[0]}" ({tipo}) salva com sucesso!')
        return [novo_id]

    itens_para_salvar = []
    for nome_bebida in nomes:
        tipo = _escolher_tipo(
            TIPOS_BEBIDA_PADRAO, f"Tipo de '{nome_bebida}'"
        )
        if not tipo:
            print(f"[!] Tipo vazio para '{nome_bebida}'; ela foi ignorada.")
            continue
        preco = _ler_preco(f"Preço de '{nome_bebida}' em R$: ")
        itens_para_salvar.append((nome_bebida, tipo, preco))

    if not itens_para_salvar:
        print("[!] Nenhuma bebida foi salva.")
        return []

    ids = cadastrar_bebidas_em_lote(itens_para_salvar)
    print(f"\n[✓] {len(ids)} bebida(s) salva(s) com sucesso!")
    return ids


def _selecionar_ou_criar_bebidas_do_drink():
    """Permite vincular várias bebidas, criar na hora ou pular com Enter."""
    print("\nBebidas que vão no drink (opcional — Enter para pular):")
    print("1 - Nenhuma / pular")
    print("2 - Escolher uma ou mais bebidas já cadastradas (ex.: 1, 3, 4)")
    print("3 - Adicionar nova(s) bebida(s) na hora")
    escolha = input("Opção (Enter = pular): ").strip()

    if escolha in ("", "1"):
        return []

    if escolha == "2":
        bebidas = listar_bebidas_simples(exibir=True)
        if not bebidas:
            return []
        ids_validos = {b["id"] for b in bebidas}
        raw_ids = input(
            "Digite o(s) ID(s) separado(s) por vírgula (ex.: 1, 2): "
        ).strip()
        selecionados = []
        for parte in raw_ids.split(","):
            parte = parte.strip()
            if parte.isdigit():
                num = int(parte)
                if num in ids_validos and num not in selecionados:
                    selecionados.append(num)
        return selecionados

    if escolha == "3":
        return fluxo_adicionar_bebida_simples()

    print("[!] Opção inválida; seguindo sem bebidas vinculadas.")
    return []


def _coletar_condimentos_na_hora():
    """Permite adicionar apenas condimentos na hora (em lote ou um por um)."""
    condimentos = []

    inicial = input(
        "Condimentos na hora (separados por vírgula — ex.: gelo, rodela de laranja; Enter para pular): "
    ).strip()
    if inicial:
        for item in inicial.split(","):
            nome_cond = item.strip()
            if nome_cond and nome_cond.lower() not in {
                c.lower() for c in condimentos
            }:
                condimentos.append(nome_cond)

    while True:
        extra = input(
            "Adicionar mais algum condimento na hora? (digite o nome ou Enter para continuar): "
        ).strip()
        if not extra:
            break
        for item in extra.split(","):
            nome_cond = item.strip()
            if nome_cond and nome_cond.lower() not in {
                c.lower() for c in condimentos
            }:
                condimentos.append(nome_cond)
                print(f'  [+] Condimento "{nome_cond}" adicionado.')

    return condimentos


def _compor_modo_de_fazer(medidas_texto, modo_texto):
    """Junta medidas/preparação no modo de fazer sem enviar medidas para condimentos."""
    medidas_limpas = " ".join((medidas_texto or "").strip().split())
    modo_limpo = " ".join((modo_texto or "").strip().split())

    if medidas_limpas and modo_limpo:
        return f"Medidas: {medidas_limpas}. {modo_limpo}"
    if medidas_limpas:
        return f"Medidas: {medidas_limpas}."
    if modo_limpo:
        return modo_limpo
    return "Misture os ingredientes com gelo conforme a receita."


def fluxo_adicionar_drink():
    """Fluxo do gerente para cadastrar drink com preço, bebidas, condimentos e medidas no modo de fazer."""
    print("\n--- NOVO DRINK ---")
    nome = input("Nome do drink: ").strip()
    if not nome:
        print("[!] O nome do drink não pode ser vazio.")
        return

    tipo = _escolher_tipo(TIPOS_DRINK_PADRAO, "Tipo do drink")
    if not tipo:
        tipo = "Drink"

    preco = _ler_preco(f"Preço de '{nome}' em R$: ")

    bebida_ids = _selecionar_ou_criar_bebidas_do_drink()

    medidas_raw = input(
        "Medidas / quantidades para o modo de fazer (ex.: 30 ml de gim, 30 ml de campari — Enter para pular): "
    ).strip()

    condimentos = _coletar_condimentos_na_hora()

    modo_input = input("Modo de fazer (ou Enter para padrão): ").strip()
    modo_de_fazer = _compor_modo_de_fazer(medidas_raw, modo_input)

    if not bebida_ids and not condimentos and not medidas_raw.strip():
        print("[!] Informe ao menos uma bebida, condimento ou medida.")
        return

    cadastrar_drink(
        nome=nome,
        tipo=tipo,
        ingredientes=condimentos,
        modo_de_fazer=modo_de_fazer,
        bebida_ids=bebida_ids,
        preco=preco,
    )
    print(f'\n[✓] Drink "{nome}" salvo com sucesso!')


def fluxo_editar_drink():
    """Fluxo exclusivo do gerente para editar um drink existente."""
    drinks = listar_drinks(exibir=True, exibir_modo_de_fazer=True)
    if not drinks:
        return

    try:
        drink_id = int(input("\nDigite o ID do drink que deseja editar: "))
    except ValueError:
        print("[!] ID inválido. Digite um número inteiro.")
        return

    novo_nome = input("Novo nome do drink (ou Enter para manter): ").strip()
    novo_tipo = input("Novo tipo (ou Enter para manter): ").strip()
    novo_preco = _ler_preco(
        "Novo preço em R$ (ou Enter para manter): ", permitir_vazio=True
    )
    novos_cond_raw = input(
        "Novos condimentos separados por vírgula (ou Enter para manter): "
    ).strip()
    novas_medidas_raw = input(
        "Novas medidas para o modo de fazer (ou Enter para pular): "
    ).strip()
    novo_modo_raw = input("Novo modo de fazer (ou Enter para manter): ").strip()

    novos_condimentos = (
        [c.strip() for c in novos_cond_raw.split(",") if c.strip()]
        if novos_cond_raw
        else None
    )

    novo_modo_final = None
    if novas_medidas_raw or novo_modo_raw:
        novo_modo_final = _compor_modo_de_fazer(novas_medidas_raw, novo_modo_raw)

    editar_drink(
        drink_id=drink_id,
        nome=novo_nome if novo_nome else None,
        tipo=novo_tipo if novo_tipo else None,
        ingredientes=novos_condimentos,
        modo_de_fazer=novo_modo_final,
        preco=novo_preco,
    )


def menu_catalogo(exibir_modo_de_fazer=True):
    """Submenu do catálogo com apenas Bebidas ou Drinks."""
    print("\n--- CATÁLOGO ---")
    print("1 - Bebidas")
    print("2 - Drinks")
    opcao = input("Escolha uma opção: ").strip()

    if opcao == "1":
        listar_bebidas_simples(exibir=True)
    elif opcao == "2":
        listar_drinks(exibir=True, exibir_modo_de_fazer=exibir_modo_de_fazer)
    else:
        print("[!] Opção inválida! Tente novamente.")


def menu_buscar():
    """Permite buscar por tipo ou por ingrediente."""
    while True:
        print("\n--- BUSCAR NO MENU ---")
        print("1 - Buscar por Tipo (ex.: Destilado, Cerveja, Licor, Vinho, Drink)")
        print("2 - Buscar por Ingrediente / Condimento (nos drinks)")
        print("3 - Voltar")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            tipo = input("Digite o tipo: ").strip()
            if tipo:
                buscar_por_tipo(tipo)
            else:
                print("[!] Digite um tipo válido.")

        elif opcao == "2":
            ingrediente = input(
                "Digite o condimento ou ingrediente (ex.: Hortelã, Limão, Gim, Gelo): "
            ).strip()
            if ingrediente:
                buscar_por_ingrediente(ingrediente)
            else:
                print("[!] Digite um valor válido.")

        elif opcao == "3":
            break
        else:
            print("[!] Opção inválida! Tente novamente.")


def menu_bebidas():
    """Menu de consulta, pedido e busca."""
    while True:
        print("\n==================== MENU ====================")
        print("1 - Catálogo")
        print("2 - Pedir")
        print("3 - Buscar por tipo ou ingrediente")
        print("4 - Voltar ao Menu Principal")
        print("==============================================")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            menu_catalogo(exibir_modo_de_fazer=False)
        elif opcao == "2":
            fluxo_pedir()
        elif opcao == "3":
            menu_buscar()
        elif opcao == "4":
            break
        else:
            print("[!] Opção inválida! Tente novamente.")


def menu_gerente():
    """Área administrativa exclusiva para gerenciar bebidas simples, drinks e condimentos."""
    while True:
        print("\n--- MENU GERENTE DO BAR ---")
        print("1 - Catálogo")
        print("2 - Condimentos")
        print("3 - Adicionar nova bebida")
        print("4 - Adicionar novo drink (com receita)")
        print("5 - Editar drink existente")
        print("6 - Limpar Banco de Dados (Manter apenas os registros iniciais)")
        print("7 - Voltar ao Menu Principal")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            menu_catalogo(exibir_modo_de_fazer=True)
        elif opcao == "2":
            listar_condimentos(exibir=True)
        elif opcao == "3":
            fluxo_adicionar_bebida_simples()
        elif opcao == "4":
            fluxo_adicionar_drink()
        elif opcao == "5":
            fluxo_editar_drink()
        elif opcao == "6":
            confirmacao = (
                input(
                    "Tem certeza que deseja apagar os cadastros extras e restaurar os padrão? (s/n): "
                )
                .strip()
                .lower()
            )
            if confirmacao == "s":
                limpar_dados_extras()
                popular_dados_iniciais()
                print("\n[✓] Banco resetado para os dados iniciais!")
            else:
                print("\n[!] Operação de limpeza cancelada.")
        elif opcao == "7":
            break
        else:
            print("[!] Opção inválida!")


def main(modo="grafico"):
    inicializar_banco()
    popular_dados_iniciais()

    if modo == "grafico":
        try:
            from interface_grafica import iniciar_interface

            iniciar_interface()
            return
        except ImportError as erro:
            print(f"[!] Não foi possível abrir a interface gráfica: {erro}")
            print("    Iniciando a versão de terminal.")

    SENHA_GERENTE = "111111"

    while True:
        print("\n================ MENU PRINCIPAL ================")
        print("1 - Menu")
        print("2 - Gerente")
        print("3 - Sair")
        print("================================================")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            menu_bebidas()
        elif opcao == "2":
            senha_digitada = input("Digite a senha de acesso do Gerente: ")
            if senha_digitada == SENHA_GERENTE:
                print("\n[✓] Acesso concedido!")
                menu_gerente()
            else:
                print("\n[!] Senha incorreta! Acesso negado.")
        elif opcao == "3":
            print("\nEncerrando o sistema do Bar... Até mais!")
            break
        else:
            print("[!] Opção inválida. Digite 1, 2 ou 3.")


if __name__ == "__main__":
    import sys

    modo = "terminal" if "--terminal" in sys.argv else "grafico"
    main(modo)
