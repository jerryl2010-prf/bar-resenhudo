"""Consulta de notas fiscais e itens registrados."""

from database.conexao import gerenciar_conexao
from database.inicializacao import inicializar_banco
from models.data_hora import formatar_data_brasilia


def listar_notas_fiscais(cliente_id):
    inicializar_banco()
    with gerenciar_conexao() as conexao:
        rows = conexao.execute(
            """SELECT n.id, n.cliente_id, n.emitida_em, n.total,
                      i.id AS item_id, i.categoria, i.nome_produto,
                      i.quantidade, i.preco_unitario, i.subtotal
               FROM notas_fiscais n
               LEFT JOIN itens_nota_fiscal i ON i.nota_fiscal_id = n.id
               WHERE n.cliente_id = ?
               ORDER BY n.id DESC, i.id""",
            (cliente_id,),
        ).fetchall()
    notas_por_id = {}
    for row in rows:
        nota = notas_por_id.setdefault(
            row["id"],
            {
                "id": row["id"],
                "cliente_id": row["cliente_id"],
                "emitida_em": formatar_data_brasilia(row["emitida_em"]),
                "total": row["total"],
                "itens": [],
            },
        )
        if row["item_id"] is not None:
            nota["itens"].append(
                {
                    campo: row[campo]
                    for campo in (
                        "categoria", "nome_produto", "quantidade",
                        "preco_unitario", "subtotal",
                    )
                }
            )
    notas = list(notas_por_id.values())
    return notas
