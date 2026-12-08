from services.bebida_service import (
    TIPOS_BEBIDA_PADRAO,
    buscar_por_tipo,
    cadastrar_bebida_simples,
    cadastrar_bebidas_em_lote,
    listar_bebidas_simples,
)
from services.drink_service import (
    TIPOS_DRINK_PADRAO,
    buscar_por_ingrediente,
    cadastrar_drink,
    editar_drink,
    listar_condimentos,
    listar_drinks,
)
from services.pedido_service import registrar_pedidos_simultaneos
from services.cliente_service import listar_clientes, registrar_cliente
from services.nota_fiscal_service import listar_notas_fiscais
from database.inicializacao import inicializar_banco
from services.bootstrap import popular_dados_iniciais
from services.catalogo_service import reiniciar_dados
from services.configuracao import SENHA_GERENTE
from models.dinheiro import converter_preco, formatar_preco
from models.texto import normalizar_texto


def _formatar_preco(valor):
    return formatar_preco(valor or 0)



def _normalizar_texto(texto):
    """Remove acentos, extras de espaço e deixa em minúsculas."""
    return normalizar_texto(texto)


def _ler_preco(prompt="Preço em R$ (ex.: 18.50 ou 18,50): ", permitir_vazio=False):
    """Lê um preço finito e não negativo com vírgula ou ponto decimal."""
    while True:
        bruto = input(prompt).strip()
        if not bruto and permitir_vazio:
            return None
        try:
            return float(converter_preco(bruto))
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



def _encontrar_item_por_nome(nome_digitado, bebidas, drinks):
    """
    Busca um item pelo nome escrito, ignorando caixa alta/baixa e acentos.
    Suporta correspondência exata ou parcial (ex.: 'caipirinha' -> 'Caipirinha de Limão').
    Retorna ('bebida', id) ou ('drink', id) ou (None, None).
    """
    alvo = _normalizar_texto(nome_digitado)
    if not alvo:
        return None, None

    candidatos = _candidatos_por_nome(alvo, bebidas, drinks)
    if len(candidatos) == 1:
        categoria, produto = candidatos[0]
        return categoria, produto["id"]
    return None, None


def _candidatos_por_nome(alvo, bebidas, drinks):
    """Retorna correspondências exatas; usa trecho só quando há um único resultado."""
    produtos = [("bebida", item) for item in bebidas] + [
        ("drink", item) for item in drinks
    ]
    exatos = [
        (categoria, produto)
        for categoria, produto in produtos
        if _normalizar_texto(produto["nome"]) == alvo
    ]
    if exatos:
        return exatos
    return [
        (categoria, produto)
        for categoria, produto in produtos
        if alvo in _normalizar_texto(produto["nome"])
    ]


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
            qtd = int(primeiro)
            if qtd < 1:
                raise ValueError("A quantidade precisa ser pelo menos 1.")
            return qtd, " ".join(partes[1:])

        ultimo = partes[-1]
        if ultimo.lower().startswith("x") and ultimo[1:].isdigit():
            qtd = int(ultimo[1:])
            if qtd < 1:
                raise ValueError("A quantidade precisa ser pelo menos 1.")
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
    ambiguos = []
    quantidades_invalidas = []

    for parte in entrada.split(","):
        if not parte.strip():
            continue
        try:
            qtd, nome_item = _extrair_qtd_e_nome(parte)
        except ValueError:
            quantidades_invalidas.append(parte.strip())
            continue
        categoria, item_id = _encontrar_item_por_nome(
            nome_item, bebidas, drinks
        )
        if categoria == "bebida":
            pedidos_bebidas[item_id] = pedidos_bebidas.get(item_id, 0) + qtd
        elif categoria == "drink":
            pedidos_drinks[item_id] = pedidos_drinks.get(item_id, 0) + qtd
        else:
            correspondencias = _candidatos_por_nome(
                _normalizar_texto(nome_item), bebidas, drinks
            )
            if len(correspondencias) > 1:
                nomes = ", ".join(item["nome"] for _, item in correspondencias)
                ambiguos.append(f"{nome_item} ({nomes})")
            else:
                nao_encontrados.append(nome_item)

    if nao_encontrados:
        print(
            "\n[!] Não encontrado(s): " + ", ".join(nao_encontrados)
        )

    if ambiguos:
        print("\n[!] Correspondência ambígua, especifique o nome completo: " + "; ".join(ambiguos))

    if quantidades_invalidas:
        print("\n[!] Quantidade inválida (use um inteiro maior que zero): " + ", ".join(quantidades_invalidas))

    if not pedidos_bebidas and not pedidos_drinks:
        print("[!] Nenhum item válido foi incluído no pedido.")
        return

    cliente_id = _selecionar_cliente_para_pedido()
    if cliente_id is None:
        print("[!] Pedido cancelado.")
        return
    resultado = registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks, cliente_id)
    if resultado:
        print(f"Nota fiscal simulada nº {resultado['nota_fiscal_id']} salva para o cliente.")


def _cadastrar_cliente_terminal():
    nome = input("Nome de identificação do cliente (pode ser fictício): ").strip()
    if not nome:
        print("[!] O nome não pode ficar vazio.")
        return None
    try:
        cliente_id = registrar_cliente(nome)
        print(f"[✓] Cliente cadastrado com ID {cliente_id}.")
        return cliente_id
    except ValueError as erro:
        print(f"[!] {erro}")
        return None


def _selecionar_cliente_para_pedido():
    while True:
        clientes = listar_clientes()
        if not clientes:
            print("Ainda não há clientes cadastrados.")
            if input("Cadastrar um cliente agora? (s/n): ").strip().lower() != "s":
                return None
            if _cadastrar_cliente_terminal() is None:
                continue
            continue

        print("\nCliente para a nota fiscal:")
        for cliente in clientes:
            print(f"{cliente['id']} - {cliente['nome']}")
        escolha = input("Digite o ID do cliente, N para cadastrar ou Enter para cancelar: ").strip()
        if escolha.lower() == "n":
            _cadastrar_cliente_terminal()
            continue
        if not escolha:
            return None
        if escolha.isdigit() and any(c["id"] == int(escolha) for c in clientes):
            return int(escolha)
        print("[!] ID de cliente inválido.")


def menu_clientes():
    while True:
        print("\n--- CLIENTES E NOTAS FISCAIS ---")
        print("1 - Listar clientes")
        print("2 - Cadastrar cliente")
        print("3 - Consultar notas fiscais de um cliente")
        print("4 - Voltar")
        opcao = input("Escolha uma opção: ").strip()
        if opcao == "1":
            clientes = listar_clientes()
            if not clientes:
                print("[!] Nenhum cliente cadastrado.")
            for cliente in clientes:
                print(f"[ID: {cliente['id']}] {cliente['nome']}")
        elif opcao == "2":
            _cadastrar_cliente_terminal()
        elif opcao == "3":
            clientes = listar_clientes()
            for cliente in clientes:
                print(f"{cliente['id']} - {cliente['nome']}")
            raw_id = input("ID do cliente: ").strip()
            if not raw_id.isdigit():
                print("[!] ID inválido.")
                continue
            cliente = next((c for c in clientes if c["id"] == int(raw_id)), None)
            if not cliente:
                print("[!] Cliente não encontrado.")
                continue
            notas = listar_notas_fiscais(cliente["id"])
            if not notas:
                print("[!] Este cliente ainda não tem notas fiscais.")
            for nota in notas:
                print(f"\nNota nº {nota['id']} | {nota['emitida_em']} | Total: {_formatar_preco(nota['total'])}")
                for item in nota["itens"]:
                    print(f"  {item['quantidade']}x {item['nome_produto']} | {_formatar_preco(item['subtotal'])}")
        elif opcao == "4":
            break
        else:
            print("[!] Opção inválida.")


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
    bebidas_disponiveis = listar_bebidas_simples(exibir=True)
    bebida_ids = _ler_ids_bebidas_drink(bebidas_disponiveis)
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
        bebida_ids=bebida_ids,
    )


def _ler_ids_bebidas_drink(bebidas_disponiveis):
    """Lê IDs de bebidas a associar; Enter mantém e 0 remove as associações."""
    ids_validos = {bebida["id"] for bebida in bebidas_disponiveis}
    while True:
        bruto = input(
            "IDs das bebidas associadas, separados por vírgula "
            "(Enter para manter; 0 para remover todas): "
        ).strip()
        if not bruto:
            return None
        if bruto == "0":
            return []

        try:
            ids = [int(parte.strip()) for parte in bruto.split(",")]
        except ValueError:
            print("[!] Informe IDs inteiros separados por vírgula.")
            continue
        if any(bebida_id < 1 or bebida_id not in ids_validos for bebida_id in ids):
            print("[!] Um ou mais IDs não existem no catálogo de bebidas.")
            continue
        return list(dict.fromkeys(ids))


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
        print("4 - Clientes e notas fiscais")
        print("5 - Voltar ao Menu Principal")
        print("==============================================")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            menu_catalogo(exibir_modo_de_fazer=False)
        elif opcao == "2":
            fluxo_pedir()
        elif opcao == "3":
            menu_buscar()
        elif opcao == "4":
            menu_clientes()
        elif opcao == "5":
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
                try:
                    reiniciar_dados()
                    print(
                        f"\n[✓] Banco restaurado aos dados iniciais; "
                        "Produtos iniciais restaurados."
                    )
                except Exception as erro:
                    print(f"\n[!] Não foi possível restaurar os dados: {erro}")
            else:
                print("\n[!] Operação de limpeza cancelada.")
        elif opcao == "7":
            break
        else:
            print("[!] Opção inválida!")


def main():
    inicializar_banco()
    popular_dados_iniciais()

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
    main()
