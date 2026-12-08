"""Interface gráfica do Bar Resenhudo construída com Flet.

Flet transforma os controles Python (texto, botões, listas e diálogos) em uma
janela interativa. Os callbacks abaixo respondem aos cliques e alterações.
"""

import traceback
from decimal import Decimal

import flet as ft

from interfaces.componentes import (
    botao_primario,
    campo_suspenso,
    campo_texto,
    cartao,
    dialogo_padrao,
)
from interfaces.tema import (
    BORDA,
    BRANCO,
    CINZA,
    FUNDO,
    GRAFITE,
    VERMELHO,
    VERMELHO_ESCURO,
    VERDE,
    configurar_pagina,
)
from services.bebida_service import (
    TIPOS_BEBIDA_PADRAO,
    cadastrar_bebida_simples,
    editar_bebida,
    listar_bebidas_simples,
)
from services.catalogo_service import reiniciar_dados
from services.drink_service import (
    TIPOS_DRINK_PADRAO,
    cadastrar_drink,
    editar_drink,
    listar_condimentos,
    listar_drinks,
)
from services.pedido_service import registrar_pedidos_simultaneos
from services.cliente_service import listar_clientes, registrar_cliente
from services.nota_fiscal_service import listar_notas_fiscais
from services.configuracao import SENHA_GERENTE
from models.dinheiro import converter_preco, formatar_preco
from models.texto import normalizar_texto


OLIVA = VERMELHO
PRETO = GRAFITE


def _formatar_preco(valor):
    return formatar_preco(valor or 0)


def _ler_preco(texto):
    return float(converter_preco(texto))


def _montar_interface(page: ft.Page):
    """Cria os controles da tela e conecta os eventos às operações do app.

    ``estado`` guarda os dados temporários desta janela. Os callbacks alteram
    esse estado e chamam ``page.update()`` para atualizar o que aparece na tela.
    O catálogo e as regras de negócio ficam nos módulos ``services``.
    """
    estado = {
        "todas_bebidas": [],
        "todos_drinks": [],
        "carrinho": {},
        "categoria": "todos",
        "busca": "",
    }

    # Controles persistentes: os callbacks alteram os valores e atualizam
    # estes mesmos objetos para que a tela reflita o estado atual.
    lista_catalogo = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)
    texto_status = ft.Text("Carregando a carta do bar...", color=CINZA)
    texto_carrinho = ft.Text("Pedido vazio", weight=ft.FontWeight.W_600)
    total_carrinho = ft.Text(_formatar_preco(0), size=22, weight=ft.FontWeight.BOLD, color=VERMELHO)
    # Cresce somente conforme os itens são adicionados; evita um painel vazio fixo.
    itens_carrinho = ft.Column(spacing=4, tight=True)
    campo_busca = campo_texto(
        label="Buscar na carta do bar",
        hint_text="Ex.: suco, refrigerante, limão...",
        prefix=ft.Icon(ft.Icons.SEARCH, color=OLIVA),
        expand=True,
        dense=True,
        on_change=lambda e: atualizar_busca(e.control.value),
    )

    # --- Avisos e formulários reutilizados pelas ações da tela ---
    def aviso(titulo, mensagem, erro=False, sucesso=False):
        if erro:
            icone, cor_icone = ft.Icons.ERROR_OUTLINE, VERMELHO
        elif sucesso:
            icone, cor_icone = ft.Icons.CHECK_CIRCLE_OUTLINE, VERDE
        else:
            icone, cor_icone = ft.Icons.INFO_OUTLINE, VERMELHO
        page.show_dialog(
            dialogo_padrao(
                titulo,
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            icone,
                            color=cor_icone,
                            size=24,
                        ),
                        ft.Text(mensagem, color=GRAFITE, expand=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=12,
                ),
                actions=[ft.TextButton("Fechar", on_click=lambda e: page.pop_dialog())],
            )
        )

    def abrir_formulario(
        titulo, campos, salvar, mensagem_sucesso, largura=520, ao_salvar=None
    ):
        def enviar(e):
            try:
                salvar()
                page.pop_dialog()
                if ao_salvar:
                    ao_salvar()
                aviso(titulo, mensagem_sucesso, sucesso=True)
            except (ValueError, TypeError) as erro:
                aviso("Confira os dados", str(erro), erro=True)
            except Exception as erro:
                aviso("Não foi possível concluir", str(erro), erro=True)

        dialogo = dialogo_padrao(
            titulo,
            content=ft.Column(controls=campos, tight=True, scroll=ft.ScrollMode.AUTO, spacing=12),
            width=largura,
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                botao_primario("Salvar", on_click=enviar),
            ],
        )
        page.show_dialog(dialogo)

    # --- Carrinho e linhas da carta ---
    def produto_por_chave(chave):
        categoria, item_id = chave.split("-", 1)
        fonte = estado["todas_bebidas"] if categoria == "b" else estado["todos_drinks"]
        return next((produto for produto in fonte if str(produto["id"]) == item_id), None)

    def atualizar_carrinho():
        """Reconstrói o resumo do pedido e recalcula quantidade e total."""
        total = Decimal("0.00")
        unidades = 0
        itens_carrinho.controls.clear()
        for chave, quantidade in estado["carrinho"].items():
            produto = produto_por_chave(chave)
            if not produto:
                continue
            subtotal = converter_preco(produto["preco"]) * quantidade
            total += subtotal
            unidades += quantidade

            def mudar_quantidade(delta, chave=chave):
                atual = estado["carrinho"].get(chave, 0) + delta
                if atual <= 0:
                    estado["carrinho"].pop(chave, None)
                else:
                    estado["carrinho"][chave] = atual
                atualizar_carrinho()

            itens_carrinho.controls.append(
                ft.Container(
                    padding=10,
                    border_radius=12,
                    bgcolor=BRANCO,
                    animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                    content=ft.Row(
                        controls=[
                            ft.Column(
                                controls=[
                                    ft.Text(
                                        produto["nome"],
                                        weight=ft.FontWeight.W_600,
                                        color=PRETO,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.Text(
                                        _formatar_preco(subtotal),
                                        color=OLIVA,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                ],
                                spacing=3,
                                expand=True,
                            ),
                            ft.Row(
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.REMOVE_CIRCLE_OUTLINE,
                                        icon_color=OLIVA,
                                        icon_size=20,
                                        tooltip="Diminuir",
                                        on_click=lambda e, k=chave: mudar_quantidade(-1, k),
                                    ),
                                    ft.Text(str(quantidade), color=PRETO, weight=ft.FontWeight.BOLD),
                                    ft.IconButton(
                                        icon=ft.Icons.ADD_CIRCLE_OUTLINE,
                                        icon_color=OLIVA,
                                        icon_size=20,
                                        tooltip="Aumentar",
                                        on_click=lambda e, k=chave: mudar_quantidade(1, k),
                                    ),
                                ],
                                spacing=0,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            )

        texto_carrinho.value = f"{unidades} item(ns)" if unidades else "Seu pedido está vazio"
        total_carrinho.value = _formatar_preco(total)
        botao_confirmar.disabled = not bool(estado["carrinho"])
        if not estado["carrinho"]:
            itens_carrinho.controls.append(
                ft.Text("Adicione produtos ao pedido pelo catálogo.", color=CINZA, size=12)
            )
        if page.controls:
            page.update()

    # --- Catálogo: busca, categorias e seleção de quantidade ---
    def montar_linha(item, categoria):
        """Monta uma linha da lista e seus controles de quantidade/detalhes."""
        chave = f"{categoria}-{item['id']}"
        quantidade = estado["carrinho"].get(chave, 0)
        detalhes = item["tipo"]
        if categoria == "d":
            ingredientes = ", ".join(
                parte
                for parte in (item.get("bebidas_usadas", ""), item.get("combinacoes", ""))
                if parte
            )
            detalhes = ingredientes or item["tipo"]

        def adicionar(e=None, quantidade_adicionada=1):
            estado["carrinho"][chave] = estado["carrinho"].get(chave, 0) + quantidade_adicionada
            atualizar_carrinho()
            renderizar_catalogo()

        def abrir_seletor_quantidade(e=None):
            # O número escolhido fica local ao diálogo até a confirmação.
            selecao = {"valor": 1}
            contador = ft.AnimatedSwitcher(
                content=ft.Text("1", size=24, weight=ft.FontWeight.BOLD, color=GRAFITE),
                duration=180,
                switch_in_curve=ft.AnimationCurve.EASE_OUT_BACK,
                switch_out_curve=ft.AnimationCurve.EASE_IN,
                transition=ft.AnimatedSwitcherTransition.SCALE,
                width=54,
                height=42,
            )
            subtotal = ft.Text(
                _formatar_preco(item["preco"]),
                size=18,
                color=VERMELHO,
                weight=ft.FontWeight.BOLD,
            )
            botao_diminuir = ft.IconButton(
                icon=ft.Icons.REMOVE_CIRCLE_OUTLINE,
                tooltip="Diminuir",
                disabled=True,
                on_click=lambda evento: atualizar_selecao(-1),
            )

            def atualizar_selecao(delta):
                selecao["valor"] = max(1, selecao["valor"] + delta)
                contador.content = ft.Text(
                    str(selecao["valor"]),
                    size=24,
                    weight=ft.FontWeight.BOLD,
                    color=GRAFITE,
                    key=f"qtd-{selecao['valor']}",
                )
                subtotal.value = _formatar_preco(converter_preco(item["preco"]) * selecao["valor"])
                botao_diminuir.disabled = selecao["valor"] == 1
                page.update()

            def confirmar_adicao(evento):
                quantidade = selecao["valor"]
                page.pop_dialog()
                adicionar(quantidade_adicionada=quantidade)

            seletor = ft.AnimatedSwitcher(
                content=ft.Column(
                    controls=[
                        ft.Text(
                            item["nome"],
                            size=18,
                            color=GRAFITE,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text("Quantidade", size=12, color=CINZA),
                        ft.Row(
                            controls=[
                                botao_diminuir,
                                contador,
                                ft.IconButton(
                                    icon=ft.Icons.ADD_CIRCLE_OUTLINE,
                                    tooltip="Aumentar",
                                    icon_color=VERMELHO,
                                    on_click=lambda evento: atualizar_selecao(1),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Row(
                            controls=[ft.Text("Subtotal", color=CINZA), subtotal],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ],
                    tight=True,
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                duration=220,
                switch_in_curve=ft.AnimationCurve.EASE_OUT_CUBIC,
                transition=ft.AnimatedSwitcherTransition.FADE,
            )
            page.show_dialog(
                dialogo_padrao(
                    "Adicionar ao pedido",
                    content=ft.Container(width=340, padding=8, content=seletor),
                    actions=[
                        ft.TextButton("Cancelar", on_click=lambda evento: page.pop_dialog()),
                        botao_primario(
                            "Adicionar",
                            icon=ft.Icons.ADD_SHOPPING_CART,
                            on_click=confirmar_adicao,
                        ),
                    ],
                )
            )

        def mostrar_detalhes(e):
            receita = item.get("modo_de_fazer", "")
            ingredientes_txt = detalhes if detalhes else "Ingredientes não informados"
            page.show_dialog(
                dialogo_padrao(
                    item["nome"],
                    width=440,
                    content=ft.Column(
                        controls=[
                            ft.Text(f"{item['tipo']} · {_formatar_preco(item['preco'])}", color=OLIVA, weight=ft.FontWeight.BOLD),
                            ft.Text(f"Composição: {ingredientes_txt}", color=PRETO),
                            ft.Text(receita or "Este produto não tem modo de preparo cadastrado.", color=CINZA),
                        ],
                        tight=True,
                        spacing=10,
                    ),
                    actions=[
                        ft.TextButton("Fechar", on_click=lambda ev: page.pop_dialog()),
                        botao_primario("Escolher quantidade", icon=ft.Icons.ADD_SHOPPING_CART, on_click=lambda ev: (page.pop_dialog(), abrir_seletor_quantidade())),
                    ],
                )
            )

        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text("BEBIDA" if categoria == "b" else "DRINK", size=9, color=VERMELHO_ESCURO, weight=ft.FontWeight.BOLD),
                                ft.Text(item["nome"], size=15, color=PRETO, weight=ft.FontWeight.W_600, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Text(detalhes, size=11, color=CINZA, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.Text(_formatar_preco(item["preco"]), color=VERMELHO, weight=ft.FontWeight.BOLD, size=15),
                        ft.IconButton(icon=ft.Icons.INFO_OUTLINE, tooltip="Detalhes", on_click=mostrar_detalhes),
                        ft.OutlinedButton(
                            f"Adicionar · {quantidade}" if quantidade else "Adicionar",
                            icon=ft.Icons.ADD_SHOPPING_CART,
                            on_click=abrir_seletor_quantidade,
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Divider(height=1, color=BORDA),
            ],
            spacing=0,
        )

    # --- Carregamento e atualização do catálogo ---
    def produtos_filtrados():
        """Aplica categoria e busca ao catálogo carregado do banco."""
        termo = normalizar_texto(estado["busca"])
        categoria = estado["categoria"]
        resultado = []
        for chave, produtos in (("b", estado["todas_bebidas"]), ("d", estado["todos_drinks"])):
            for produto in produtos:
                if categoria == "bebidas" and chave != "b":
                    continue
                if categoria == "drinks" and chave != "d":
                    continue
                if categoria == "sem_alcool" and "álcool" not in produto["tipo"].casefold() and "alcool" not in produto["tipo"].casefold():
                    continue
                texto = normalizar_texto(" ".join(
                    str(produto.get(campo, ""))
                    for campo in ("nome", "tipo", "combinacoes", "bebidas_usadas")
                ))
                if termo and termo not in texto:
                    continue
                resultado.append((chave, produto))
        return resultado

    def renderizar_catalogo():
        lista_catalogo.controls.clear()
        produtos = produtos_filtrados()
        if produtos:
            lista_catalogo.controls.extend(
                montar_linha(produto, categoria) for categoria, produto in produtos
            )
        else:
            lista_catalogo.controls.append(
                ft.Text("Nenhum produto encontrado. Ajuste a busca ou a categoria.", color=CINZA)
            )
        texto_status.value = f"{len(produtos)} produto(s) na carta do bar"
        if page.controls:
            page.update()

    def atualizar_busca(valor):
        estado["busca"] = valor or ""
        renderizar_catalogo()

    def limpar_busca():
        campo_busca.value = ""
        estado["busca"] = ""
        renderizar_catalogo()

    def mudar_categoria(e):
        if e.control.selected:
            estado["categoria"] = e.control.selected[0]
            renderizar_catalogo()

    def carregar_catalogo(e=None):
        """Lê os produtos atuais e remove do carrinho itens já excluídos."""
        estado["todas_bebidas"] = listar_bebidas_simples(exibir=False)
        estado["todos_drinks"] = listar_drinks(exibir=False)
        chaves_validas = {
            *(f"b-{item['id']}" for item in estado["todas_bebidas"]),
            *(f"d-{item['id']}" for item in estado["todos_drinks"]),
        }
        for chave in tuple(estado["carrinho"]):
            if chave not in chaves_validas:
                estado["carrinho"].pop(chave, None)
        atualizar_carrinho()
        renderizar_catalogo()

    def emitir_pedido(cliente_id):
        """Entrega o carrinho ao serviço, que grava o pedido em transação."""
        if not estado["carrinho"]:
            aviso("Pedido", "Marque um ou mais itens do catálogo antes de confirmar.")
            return
        bebidas = {}
        drinks = {}
        for chave, quantidade in estado["carrinho"].items():
            categoria, item_id = chave.split("-", 1)
            alvo = bebidas if categoria == "b" else drinks
            alvo[int(item_id)] = quantidade
        try:
            resultado = registrar_pedidos_simultaneos(bebidas, drinks, cliente_id)
            if not resultado:
                aviso("Pedido", "Nenhum item válido foi registrado.")
                return
            resumo = "\n".join(
                f"{item['qtd']}x {item['nome']} · {_formatar_preco(item['subtotal'])}"
                for item in resultado["itens"]
            )
            estado["carrinho"].clear()
            atualizar_carrinho()
            carregar_catalogo()
            numero_nota = resultado.get("nota_fiscal_id")
            aviso(
                    "Nota fiscal simulada emitida",
                f"{resumo}\n\nTotal: {_formatar_preco(resultado['total'])}"
                + (f"\nNota fiscal nº {numero_nota}" if numero_nota else ""),
                sucesso=True,
            )
        except Exception as erro:
            aviso("Erro ao registrar pedido", str(erro), erro=True)

    def confirmar_pedido(e):
        if not estado["carrinho"]:
            aviso("Pedido", "Marque um ou mais itens do catálogo antes de confirmar.")
            return
        clientes = listar_clientes()
        if not clientes:
            aviso("Cadastre um cliente", "Cadastre um cliente antes de emitir a nota fiscal do pedido.")
            return
        cliente = campo_suspenso(
            label="Cliente da nota fiscal",
            options=[ft.DropdownOption(key=str(c["id"]), text=c["nome"]) for c in clientes],
        )

        def finalizar(evento):
            if not cliente.value:
                aviso("Selecione um cliente", "Escolha o cliente que receberá a nota fiscal.")
                return
            page.pop_dialog()
            emitir_pedido(int(cliente.value))

        page.show_dialog(
            dialogo_padrao(
                "Confirmar pedido virtual",
                content=cliente,
                width=400,
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda evento: page.pop_dialog()),
                    botao_primario("Emitir nota e confirmar", on_click=finalizar),
                ],
            )
        )

    def abrir_pedido(e=None):
        page.show_dialog(
            dialogo_padrao(
                "Seu pedido",
                content=ft.Container(
                    width=520,
                    content=ft.Column(
                        controls=[
                            texto_carrinho,
                            ft.Container(
                                height=min(360, max(40, len(estado["carrinho"]) * 68)),
                                content=itens_carrinho,
                            ),
                            ft.Row(
                                controls=[ft.Text("Total", weight=ft.FontWeight.BOLD), total_carrinho],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Text("Simulação · sem pagamento real", size=11, color=CINZA),
                        ],
                        tight=True,
                        spacing=12,
                    ),
                ),
                actions=[
                    ft.TextButton("Fechar", on_click=lambda event: page.pop_dialog()),
                    botao_confirmar,
                ],
            )
        )

    def abrir_gerente(e):
        senha = campo_texto(label="Senha", password=True, can_reveal_password=True, autofocus=True)

        def validar(evento):
            if senha.value != SENHA_GERENTE:
                aviso("Acesso negado", "Senha incorreta.")
                return
            page.pop_dialog()
            mostrar_painel_gerente()

        page.show_dialog(
            dialogo_padrao(
                "Acesso do gerente",
                content=senha,
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda evento: page.pop_dialog()),
                    botao_primario("Entrar", on_click=validar),
                ],
            )
        )

    def mostrar_painel_gerente():
        opcoes = ft.Column(
            controls=[
                botao_primario("Cadastrar bebida", icon=ft.Icons.LOCAL_BAR, on_click=lambda e: formulario_bebida()),
                botao_primario("Cadastrar drink", icon=ft.Icons.LOCAL_DRINK, on_click=lambda e: formulario_drink()),
                ft.OutlinedButton("Editar bebida", icon=ft.Icons.EDIT, on_click=lambda e: formulario_editar_bebida()),
                ft.OutlinedButton("Editar drink", icon=ft.Icons.EDIT, on_click=lambda e: formulario_editar_drink()),
                ft.OutlinedButton("Ver condimentos", icon=ft.Icons.LIST, on_click=lambda e: mostrar_condimentos()),
                ft.OutlinedButton("Restaurar dados iniciais", icon=ft.Icons.RESTART_ALT, on_click=lambda e: confirmar_restauracao()),
            ],
            spacing=10,
            tight=True,
        )
        page.show_dialog(
            dialogo_padrao(
                "Painel do gerente",
                content=opcoes,
                width=430,
                actions=[ft.TextButton("Fechar", on_click=lambda e: page.pop_dialog())],
            )
        )

    def formulario_bebida():
        nome = campo_texto(label="Nome da bebida", autofocus=True)
        tipo = campo_texto(label="Tipo", hint_text=", ".join(TIPOS_BEBIDA_PADRAO))
        preco = campo_texto(label="Preço em R$", hint_text="18,50", keyboard_type=ft.KeyboardType.NUMBER)
        def salvar():
            if not nome.value or not tipo.value:
                raise ValueError("Preencha o nome e o tipo da bebida.")
            cadastrar_bebida_simples(
                nome.value, tipo.value, _ler_preco(preco.value or "0")
            )
            carregar_catalogo()

        abrir_formulario("Nova bebida", [nome, tipo, preco], salvar, "Bebida adicionada ao catálogo.")

    def formulario_editar_bebida():
        bebidas = listar_bebidas_simples(exibir=False)
        if not bebidas:
            aviso("Editar bebida", "Não há bebidas cadastradas.")
            return
        seletor = campo_suspenso(
            label="Bebida",
            options=[ft.DropdownOption(key=str(b["id"]), text=f"{b['nome']} (ID {b['id']})") for b in bebidas],
        )
        nome = campo_texto(label="Nome")
        tipo = campo_texto(label="Tipo")
        preco = campo_texto(label="Preço em R$", keyboard_type=ft.KeyboardType.NUMBER)
        def selecionar(e):
            atual = next((b for b in bebidas if str(b["id"]) == seletor.value), None)
            if atual:
                nome.value = atual["nome"]
                tipo.value = atual["tipo"]
                preco.value = str(atual["preco"]).replace(".", ",")
                page.update()

        seletor.on_change = selecionar

        def salvar():
            if not seletor.value:
                raise ValueError("Selecione uma bebida para editar.")
            if not nome.value.strip() or not tipo.value.strip():
                raise ValueError("Preencha o nome e o tipo da bebida.")
            atualizado = editar_bebida(
                int(seletor.value), nome=nome.value, tipo=tipo.value,
                preco=_ler_preco(preco.value),
            )
            if not atualizado:
                raise ValueError("A bebida selecionada não existe mais no catálogo.")
            carregar_catalogo()

        abrir_formulario(
            "Editar bebida",
            [seletor, nome, tipo, preco],
            salvar,
            "Bebida atualizada.",
        )

    def formulario_drink():
        nome = campo_texto(label="Nome do drink", autofocus=True)
        tipo = campo_texto(label="Tipo", value="Drink", hint_text=", ".join(TIPOS_DRINK_PADRAO))
        preco = campo_texto(label="Preço em R$", hint_text="18,50", keyboard_type=ft.KeyboardType.NUMBER)
        ids_bebidas = campo_texto(label="IDs das bebidas vinculadas", hint_text="Opcional, separados por vírgula")
        ingredientes = campo_texto(label="Condimentos", hint_text="Limão, açúcar, gelo", multiline=True, min_lines=1, max_lines=3)
        medidas = campo_texto(label="Medidas da receita", hint_text="Opcional: 30 ml de gim")
        modo = campo_texto(label="Modo de fazer", multiline=True, min_lines=2, max_lines=4)
        def salvar():
            if not nome.value:
                raise ValueError("Informe o nome do drink.")
            ids_validos = {b["id"] for b in listar_bebidas_simples(exibir=False)}
            ids = []
            for valor in (ids_bebidas.value or "").split(","):
                valor = valor.strip()
                if valor:
                    if not valor.isdigit() or int(valor) not in ids_validos:
                        raise ValueError(f"ID de bebida inválido: {valor}")
                    ids.append(int(valor))
            condimentos = [p.strip() for p in (ingredientes.value or "").split(",") if p.strip()]
            receita = (modo.value or "").strip() or "Misture os ingredientes com gelo conforme a receita."
            if (medidas.value or "").strip():
                receita = f"Medidas: {medidas.value.strip()}. {receita}"
            if not ids and not condimentos and not (medidas.value or "").strip():
                raise ValueError("Informe uma bebida, condimento ou medida para a receita.")
            cadastrar_drink(
                nome.value,
                (tipo.value or "Drink").strip(),
                condimentos,
                receita,
                ids,
                _ler_preco(preco.value or "0"),
            )
            carregar_catalogo()

        abrir_formulario(
            "Novo drink",
            [nome, tipo, preco, ids_bebidas, ingredientes, medidas, modo],
            salvar,
            "Drink adicionado ao catálogo.",
            largura=580,
        )

    def formulario_editar_drink():
        drinks = listar_drinks(exibir=False)
        if not drinks:
            aviso("Editar drink", "Não há drinks cadastrados.")
            return
        seletor = campo_suspenso(
            label="Drink",
            options=[ft.DropdownOption(key=str(d["id"]), text=f"{d['nome']} (ID {d['id']})") for d in drinks],
        )
        nome = campo_texto(label="Novo nome")
        tipo = campo_texto(label="Novo tipo")
        preco = campo_texto(label="Novo preço em R$", keyboard_type=ft.KeyboardType.NUMBER)
        ids_bebidas = campo_texto(label="IDs das bebidas vinculadas", hint_text="Separados por vírgula; deixe vazio para remover")
        ingredientes = campo_texto(label="Condimentos separados por vírgula")
        modo = campo_texto(label="Modo de fazer", multiline=True, min_lines=2, max_lines=4)
        def selecionar(e):
            atual = next((d for d in drinks if str(d["id"]) == seletor.value), None)
            if atual:
                nome.value = atual["nome"]
                tipo.value = atual["tipo"]
                preco.value = str(atual["preco"]).replace(".", ",")
                ids_bebidas.value = ", ".join(
                    str(bebida_id) for bebida_id in atual.get("bebida_ids", [])
                )
                ingredientes.value = atual["combinacoes"]
                modo.value = atual["modo_de_fazer"]
                page.update()

        seletor.on_change = selecionar

        def salvar():
            if not seletor.value:
                raise ValueError("Selecione um drink para editar.")
            ids_validos = {b["id"] for b in listar_bebidas_simples(exibir=False)}
            ids = []
            for valor in (ids_bebidas.value or "").split(","):
                valor = valor.strip()
                if valor:
                    if not valor.isdigit() or int(valor) not in ids_validos:
                        raise ValueError(f"ID de bebida inválido: {valor}")
                    ids.append(int(valor))
            atualizado = editar_drink(
                    int(seletor.value),
                    nome=nome.value or None,
                    tipo=tipo.value or None,
                    ingredientes=[p.strip() for p in (ingredientes.value or "").split(",") if p.strip()],
                    modo_de_fazer=modo.value or None,
                    preco=_ler_preco(preco.value) if preco.value else None,
                    bebida_ids=ids,
            )
            if not atualizado:
                raise ValueError("O drink selecionado não existe mais no catálogo.")
            carregar_catalogo()

        abrir_formulario(
            "Editar drink",
            [seletor, nome, tipo, preco, ids_bebidas, ingredientes, modo],
            salvar,
            "As alterações foram salvas.",
            largura=580,
        )

    def mostrar_condimentos():
        nomes = [item["nome"] for item in listar_condimentos(exibir=False)]
        aviso("Condimentos", "\n".join(nomes) if nomes else "Nenhum condimento cadastrado.")

    def formulario_cliente():
        nome = campo_texto(label="Nome de identificação (pode ser fictício)", autofocus=True)

        def salvar():
            registrar_cliente(nome.value)

        abrir_formulario(
            "Cadastrar cliente",
            [nome],
            salvar,
            "Cliente cadastrado. Já poderá ser selecionado ao confirmar uma compra.",
            ao_salvar=mostrar_clientes,
        )

    def ver_notas_cliente(cliente):
        notas = listar_notas_fiscais(cliente["id"])
        if not notas:
            aviso("Notas fiscais", f"{cliente['nome']} ainda não tem notas fiscais.")
            return
        itens = []
        for nota in notas:
            itens.append(
                cartao(
                    ft.Column(
                        controls=[
                            ft.Text(f"Nota nº {nota['id']} · {nota['emitida_em']}", weight=ft.FontWeight.BOLD, color=GRAFITE),
                            *[
                                ft.Text(
                                    f"{item['quantidade']}x {item['nome_produto']} — "
                                    f"{_formatar_preco(item['subtotal'])}"
                                )
                                for item in nota["itens"]
                            ],
                            ft.Text(f"Total: {_formatar_preco(nota['total'])}", color=VERMELHO, weight=ft.FontWeight.BOLD),
                        ],
                        spacing=4,
                    ),
                    padding=14,
                    bgcolor=FUNDO,
                    radius=14,
                )
            )
        page.show_dialog(
            dialogo_padrao(
                f"Notas fiscais · {cliente['nome']}",
                content=ft.Container(height=420, content=ft.Column(controls=itens, scroll=ft.ScrollMode.AUTO)),
                width=540,
                actions=[ft.TextButton("Fechar", on_click=lambda e: page.pop_dialog())],
            )
        )

    def mostrar_clientes(e=None):
        clientes = listar_clientes()
        linhas = [
            cartao(
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text(cliente["nome"], weight=ft.FontWeight.W_600, color=GRAFITE),
                                ft.Text("Cliente cadastrado", size=12, color=CINZA),
                            ],
                            expand=True,
                            spacing=2,
                        ),
                        ft.TextButton("Notas fiscais", on_click=lambda ev, c=cliente: ver_notas_cliente(c)),
                    ]
                ),
                padding=12,
                radius=14,
            )
            for cliente in clientes
        ]
        conteudo = ft.Column(
            controls=linhas or [ft.Text("Ainda não há clientes cadastrados.")],
            spacing=6,
            scroll=ft.ScrollMode.AUTO,
        )
        page.show_dialog(
            dialogo_padrao(
                "Clientes",
                content=ft.Container(height=420, content=conteudo),
                width=560,
                actions=[
                    ft.TextButton("Fechar", on_click=lambda e: page.pop_dialog()),
                    botao_primario(
                        "Cadastrar cliente",
                        icon=ft.Icons.PERSON_ADD,
                        on_click=abrir_cadastro_cliente,
                    ),
                ],
            )
        )

    def abrir_cadastro_cliente(e):
        page.pop_dialog()
        formulario_cliente()

    def confirmar_restauracao():
        def restaurar(e):
            try:
                reiniciar_dados()
                estado["carrinho"].clear()
                atualizar_carrinho()
                carregar_catalogo()
                page.pop_dialog()
                aviso(
                    "Catálogo restaurado",
                    "Os produtos iniciais foram restaurados.",
                    sucesso=True,
                )
            except Exception as erro:
                aviso("Erro ao restaurar", str(erro), erro=True)

        page.show_dialog(
            dialogo_padrao(
                "Restaurar catálogo?",
                content=ft.Text("Cadastros extras serão removidos e os contadores de pedidos serão zerados."),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    botao_primario("Restaurar", on_click=restaurar),
                ],
            )
        )

    def alternar_tela_cheia(e):
        page.window.full_screen = not page.window.full_screen
        botao_tela_cheia.icon = (
            ft.Icons.FULLSCREEN_EXIT if page.window.full_screen else ft.Icons.FULLSCREEN
        )
        botao_tela_cheia.tooltip = (
            "Sair da tela cheia" if page.window.full_screen else "Usar tela cheia"
        )
        page.update()

    botao_tela_cheia = ft.IconButton(
        icon=ft.Icons.FULLSCREEN,
        tooltip="Usar tela cheia" if not page.web else "Tela cheia disponível no app desktop",
        visible=not page.web,
        on_click=alternar_tela_cheia,
    )
    marca = ft.Row(
        controls=[
            ft.Container(
                width=48,
                height=48,
                border_radius=14,
                bgcolor=VERMELHO,
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(ft.Icons.LOCAL_BAR, color=BRANCO, size=27),
            ),
            ft.Column(
                controls=[
                    ft.Text("BAR RESENHUDO", size=19, weight=ft.FontWeight.BOLD, color=GRAFITE),
                    ft.Text("Loja virtual · pedidos simulados", size=11, color=CINZA),
                ],
                spacing=1,
            ),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
    )
    topo = ft.Container(
        content=ft.Row(
            controls=[
                marca,
                ft.Container(expand=True),
                ft.IconButton(icon=ft.Icons.SHOPPING_BAG_OUTLINED, tooltip="Abrir pedido", on_click=abrir_pedido),
                ft.IconButton(icon=ft.Icons.PEOPLE, tooltip="Clientes e notas", on_click=mostrar_clientes),
                ft.IconButton(icon=ft.Icons.SETTINGS, tooltip="Gerência", on_click=abrir_gerente),
                botao_tela_cheia,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
        ),
        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
    )
    busca_barra = cartao(
        ft.Row(
            controls=[
                campo_busca,
                ft.IconButton(icon=ft.Icons.CLOSE, icon_color=CINZA, tooltip="Limpar busca", on_click=lambda e: limpar_busca()),
                ft.IconButton(icon=ft.Icons.REFRESH, icon_color=CINZA, tooltip="Atualizar carta do bar", on_click=carregar_catalogo),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=8,
        radius=14,
    )
    categorias = ft.SegmentedButton(
        selected=["todos"],
        show_selected_icon=False,
        segments=[
            ft.Segment(value="todos", label=ft.Text("Tudo"), icon=ft.Icon(ft.Icons.DASHBOARD_OUTLINED)),
            ft.Segment(value="bebidas", label=ft.Text("Bebidas"), icon=ft.Icon(ft.Icons.LOCAL_BAR)),
            ft.Segment(value="drinks", label=ft.Text("Drinks"), icon=ft.Icon(ft.Icons.LOCAL_DRINK)),
            ft.Segment(value="sem_alcool", label=ft.Text("Sem álcool"), icon=ft.Icon(ft.Icons.WATER_DROP_OUTLINED)),
        ],
        on_change=mudar_categoria,
    )

    def abrir_cardapio(e):
        estado["categoria"] = "todos"
        estado["busca"] = ""
        campo_busca.value = ""
        categorias.selected = ["todos"]
        renderizar_catalogo()

    botao_confirmar = botao_primario(
        "Continuar com o pedido",
        icon=ft.Icons.ARROW_FORWARD,
        on_click=confirmar_pedido,
        expand=True,
        disabled=True,
    )
    tela = ft.Column(
        controls=[
            topo,
            ft.Text("Carta do bar", size=24, color=GRAFITE, weight=ft.FontWeight.BOLD),
            busca_barra,
            ft.Row(controls=[categorias], scroll=ft.ScrollMode.AUTO),
            texto_status,
            lista_catalogo,
        ],
        spacing=10,
        expand=True,
    )
    atualizar_carrinho()
    carregar_catalogo()
    return tela


def main(page: ft.Page):
    """Monta a tela completa antes de anexá-la à página do Flet."""
    try:
        configurar_pagina(page)
        tela = _montar_interface(page)
        page.add(ft.Container(content=tela, expand=True))
        page.update()
    except Exception as erro:
        traceback.print_exc()
        page.controls.clear()
        pagina_erro = cartao(
            ft.Column(
                controls=[
                    ft.Icon(ft.Icons.ERROR_OUTLINE, color=VERMELHO, size=36),
                    ft.Text(
                        "Não foi possível abrir a carta do bar",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=GRAFITE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        str(erro),
                        color=CINZA,
                        selectable=True,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Feche o aplicativo e tente executá-lo novamente pelo terminal.",
                        color=CINZA,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                tight=True,
            ),
            padding=28,
            width=520,
        )
        page.add(
            ft.Container(
                content=pagina_erro,
                expand=True,
                alignment=ft.Alignment(0, 0),
            )
        )
        page.update()


def iniciar_interface():
    ft.run(main)
