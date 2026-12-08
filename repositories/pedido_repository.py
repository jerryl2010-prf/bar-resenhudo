"""Persistência transacional dos pedidos e das notas fiscais simuladas."""

from collections.abc import Mapping
from decimal import Decimal

from database.conexao import gerenciar_conexao
from database.inicializacao import inicializar_banco
from models.dinheiro import converter_preco, formatar_preco


def validar_itens_pedido(pedidos_bebidas, pedidos_drinks):
    """Valida IDs e quantidades na fronteira do service e do repositório."""
    pedidos_validados = []
    for pedidos, categoria in (
        (pedidos_bebidas, "bebidas"),
        (pedidos_drinks, "drinks"),
    ):
        if not isinstance(pedidos, Mapping):
            raise ValueError(f"Os itens de {categoria} precisam ser um mapa de IDs e quantidades.")
        itens = {}
        for item_id, quantidade in pedidos.items():
            if type(item_id) is not int or item_id < 1:
                raise ValueError("O ID do produto precisa ser um inteiro positivo.")
            if type(quantidade) is not int or quantidade < 1:
                raise ValueError("A quantidade dos itens deve ser um inteiro positivo.")
            itens[item_id] = quantidade
        pedidos_validados.append(itens)
    return tuple(pedidos_validados)


def registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks, cliente_id=None):
    """Registra o pedido inteiro ou não altera nenhum dado se algo for inválido."""
    pedidos_bebidas, pedidos_drinks = validar_itens_pedido(
        pedidos_bebidas, pedidos_drinks
    )
    if not pedidos_bebidas and not pedidos_drinks:
        return None
    if cliente_id is not None and (type(cliente_id) is not int or cliente_id < 1):
        raise ValueError("O cliente informado é inválido.")

    inicializar_banco()
    resumo = []
    total = Decimal("0.00")

    with gerenciar_conexao() as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        for tabela, categoria, pedidos in (
            ("bebidas", "Bebida", pedidos_bebidas),
            ("drinks", "Drink", pedidos_drinks),
        ):
            for produto_id, quantidade in pedidos.items():
                row = conexao.execute(
                    f"SELECT id, nome, tipo, preco FROM {tabela} WHERE id = ?",
                    (produto_id,),
                ).fetchone()
                if row is None:
                    raise ValueError(
                        f"{categoria} com ID {produto_id} não encontrada; o pedido não foi registrado."
                    )

                preco_unitario = converter_preco(row["preco"] or 0)
                subtotal = (preco_unitario * quantidade).quantize(Decimal("0.01"))
                conexao.execute(
                    f"UPDATE {tabela} SET vezes_pedida = vezes_pedida + ? WHERE id = ?",
                    (quantidade, produto_id),
                )
                total += subtotal
                resumo.append(
                    {
                        "categoria": categoria,
                        "id": row["id"],
                        "nome": row["nome"],
                        "qtd": quantidade,
                        "preco_unit": float(preco_unitario),
                        "subtotal": float(subtotal),
                    }
                )

        nota_fiscal_id = None
        if cliente_id is not None:
            if conexao.execute(
                "SELECT 1 FROM clientes WHERE id = ?", (cliente_id,)
            ).fetchone() is None:
                raise ValueError("Cliente não encontrado para emitir a nota fiscal.")

            cursor = conexao.execute(
                "INSERT INTO notas_fiscais (cliente_id, total) VALUES (?, ?)",
                (cliente_id, float(total)),
            )
            nota_fiscal_id = cursor.lastrowid
            conexao.executemany(
                """INSERT INTO itens_nota_fiscal
                   (nota_fiscal_id, categoria, produto_id, nome_produto,
                    quantidade, preco_unitario, subtotal)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        nota_fiscal_id,
                        item["categoria"],
                        item["id"],
                        item["nome"],
                        item["qtd"],
                        item["preco_unit"],
                        item["subtotal"],
                    )
                    for item in resumo
                ],
            )

    resultado = float(total)
    print("\n[✓] PEDIDOS REGISTRADOS:")
    for item in resumo:
        print(
            f"  - {item['qtd']}x {item['nome']} ({item['categoria']}) | "
            f"{formatar_preco(item['preco_unit'])} cada | "
            f"Subtotal: {formatar_preco(item['subtotal'])}"
        )
    print(f"TOTAL DO PEDIDO: {formatar_preco(resultado)}")
    return {"itens": resumo, "total": resultado, "nota_fiscal_id": nota_fiscal_id}


__all__ = ["registrar_pedidos_simultaneos", "validar_itens_pedido"]
