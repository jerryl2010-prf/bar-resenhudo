from database.conexao import gerenciar_conexao
from database.inicializacao import inicializar_banco
from models.dinheiro import converter_preco, formatar_preco

TIPOS_BEBIDA_PADRAO = [
    "Destilado",
    "Cerveja",
    "Licor",
    "Vinho",
    "Refrigerante",
    "Sem álcool",
]

TIPOS_DRINK_PADRAO = [
    "Drink",
    "Clássico",
    "Sem álcool",
    "Quente",
]

def _formatar_preco(valor):
    return formatar_preco(valor or 0)


def _padronizar_nome(texto):
    """Deixa a primeira letra em caixa alta e o restante em minúsculo."""
    limpo = " ".join((texto or "").strip().split())
    if not limpo:
        return ""
    return limpo.capitalize()


def _validar_nome_disponivel(conexao, tabela, nome, tipo, *, excluir_id=None):
    """Evita duplicatas do mesmo nome e tipo nas operações do aplicativo."""
    if tabela not in {"bebidas", "drinks"}:
        raise ValueError("Tipo de catálogo inválido.")
    consulta = (
        f"SELECT 1 FROM {tabela} "
        "WHERE normalizar(nome) = normalizar(?) "
        "AND normalizar(tipo) = normalizar(?)"
    )
    parametros = [nome, tipo]
    if excluir_id is not None:
        consulta += " AND id <> ?"
        parametros.append(excluir_id)
    consulta += " LIMIT 1"
    if conexao.execute(consulta, parametros).fetchone():
        categoria = "bebida" if tabela == "bebidas" else "drink"
        raise ValueError(f"Já existe um(a) {categoria} com esse nome e tipo.")


def _obter_ou_criar_condimento(cursor, nome_condimento):
    nome_formatado = _padronizar_nome(nome_condimento)
    if not nome_formatado:
        return None

    cursor.execute(
        "SELECT id FROM condimentos WHERE normalizar(nome) = normalizar(?)",
        (nome_formatado,),
    )
    resultado = cursor.fetchone()
    if resultado:
        return resultado["id"]

    cursor.execute(
        "INSERT INTO condimentos (nome) VALUES (?)",
        (nome_formatado,),
    )
    return cursor.lastrowid


def listar_condimentos(exibir=True):
    inicializar_banco()
    with gerenciar_conexao() as conexao:
        rows = conexao.execute(
            "SELECT id, nome FROM condimentos ORDER BY id"
        ).fetchall()

    condimentos = [
        {"id": row["id"], "nome": row["nome"]} for row in rows
    ]

    if exibir:
        print(f"\nCONDIMENTOS ({len(condimentos)})")
        if not condimentos:
            print("[!] Nenhum condimento cadastrado no momento.")
        else:
            for c in condimentos:
                print(f"[ID: {c['id']}] {c['nome']}")

    return condimentos


# --- BEBIDAS SIMPLES ---


def cadastrar_bebida_simples(nome, tipo, preco=0.0):
    inicializar_banco()
    nome_padrao = _padronizar_nome(nome)
    tipo_padrao = _padronizar_nome(tipo)
    if not nome_padrao or not tipo_padrao:
        raise ValueError("Informe o nome e o tipo da bebida.")

    preco = float(converter_preco(preco))
    with gerenciar_conexao() as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        _validar_nome_disponivel(conexao, "bebidas", nome_padrao, tipo_padrao)
        cursor = conexao.execute(
            """INSERT INTO bebidas (nome, tipo, preco, vezes_pedida)
               VALUES (?, ?, ?, 0)""",
            (nome_padrao, tipo_padrao, preco),
        )
        novo_id = cursor.lastrowid
    return novo_id


def cadastrar_bebidas_em_lote(itens):
    """Recebe lista de tuplas (nome, tipo, preço) e cadastra todas de uma vez."""
    if not itens:
        return []
    normalizados = []
    for item in itens:
        try:
            nome = _padronizar_nome(item[0])
            tipo = _padronizar_nome(item[1])
            preco = converter_preco(item[2] if len(item) > 2 else 0)
        except (IndexError, TypeError) as erro:
            raise ValueError("Cada bebida precisa ter nome, tipo e preço opcional.") from erro
        if not nome or not tipo:
            raise ValueError("Informe o nome e o tipo de todas as bebidas do lote.")
        normalizados.append((nome, tipo, float(preco)))

    inicializar_banco()
    ids = []
    with gerenciar_conexao() as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        for nome, tipo, preco in normalizados:
            _validar_nome_disponivel(conexao, "bebidas", nome, tipo)
            cursor = conexao.execute(
                """INSERT INTO bebidas (nome, tipo, preco, vezes_pedida)
                   VALUES (?, ?, ?, 0)""",
                (nome, tipo, preco),
            )
            ids.append(cursor.lastrowid)
    return ids


def listar_bebidas_simples(exibir=True):
    inicializar_banco()
    with gerenciar_conexao() as conexao:
        rows = conexao.execute(
            "SELECT id, nome, tipo, preco, vezes_pedida FROM bebidas ORDER BY id"
        ).fetchall()

    bebidas = [
        {
            "id": row["id"],
            "nome": row["nome"],
            "tipo": row["tipo"],
            "preco": float(row["preco"] or 0.0),
            "vezes_pedida": row["vezes_pedida"],
        }
        for row in rows
    ]

    if exibir:
        print(f"\nBEBIDAS ({len(bebidas)})")
        if not bebidas:
            print("[!] Nenhuma bebida cadastrada no momento.")
        else:
            for b in bebidas:
                print(
                    f"[ID: {b['id']}] {b['nome']} | "
                    f"Tipo: {b['tipo']} | "
                    f"Preço: {_formatar_preco(b['preco'])} | "
                    f"Pedidos: {b['vezes_pedida']}"
                )

    return bebidas


def editar_bebida(bebida_id, nome=None, tipo=None, preco=None):
    inicializar_banco()
    if type(bebida_id) is not int or bebida_id < 1:
        raise ValueError("O ID da bebida é inválido.")
    preco = float(converter_preco(preco)) if preco is not None else None
    with gerenciar_conexao() as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        atual = conexao.execute(
            "SELECT nome, tipo FROM bebidas WHERE id = ?", (bebida_id,)
        ).fetchone()
        if atual is None:
            return False
        nome_novo = atual["nome"]
        tipo_novo = atual["tipo"]
        if nome is not None:
            nome_novo = _padronizar_nome(nome)
            if not nome_novo:
                raise ValueError("O nome da bebida não pode ficar vazio.")
        if tipo is not None:
            tipo_novo = _padronizar_nome(tipo)
            if not tipo_novo:
                raise ValueError("O tipo da bebida não pode ficar vazio.")
        if (nome_novo, tipo_novo) != (atual["nome"], atual["tipo"]):
            _validar_nome_disponivel(
                conexao, "bebidas", nome_novo, tipo_novo, excluir_id=bebida_id
            )
        conexao.execute(
            "UPDATE bebidas SET nome = ?, tipo = ? WHERE id = ?",
            (nome_novo, tipo_novo, bebida_id),
        )
        if preco is not None:
            conexao.execute("UPDATE bebidas SET preco = ? WHERE id = ?", (preco, bebida_id))
    return True



def registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks, cliente_id=None):
    """Compatibilidade: o registro de pedidos pertence ao repositório de pedidos."""
    from repositories.pedido_repository import (
        registrar_pedidos_simultaneos as registrar,
    )

    return registrar(pedidos_bebidas, pedidos_drinks, cliente_id)


# --- DRINKS ---


def cadastrar_drink(
    nome, tipo, ingredientes, modo_de_fazer, bebida_ids=None, preco=0.0
):
    inicializar_banco()
    nome_padrao = _padronizar_nome(nome)
    tipo_padrao = _padronizar_nome(tipo)
    modo_limpo = " ".join((modo_de_fazer or "").strip().split())
    if not nome_padrao or not tipo_padrao:
        raise ValueError("Informe o nome e o tipo do drink.")
    if not modo_limpo:
        modo_limpo = "Misture os ingredientes com gelo conforme a receita."
    preco = float(converter_preco(preco))
    ids_bebidas = list(bebida_ids or [])
    if any(type(bebida_id) is not int or bebida_id < 1 for bebida_id in ids_bebidas):
        raise ValueError("Os IDs de bebidas do drink precisam ser inteiros positivos.")

    with gerenciar_conexao() as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        _validar_nome_disponivel(conexao, "drinks", nome_padrao, tipo_padrao)
        cursor = conexao.cursor()
        cursor.execute(
            """
            INSERT INTO drinks (nome, tipo, preco, modo_de_fazer, vezes_pedida)
            VALUES (?, ?, ?, ?, 0)
            """,
            (nome_padrao, tipo_padrao, preco, modo_limpo),
        )
        drink_id = cursor.lastrowid

        for bebida_id in dict.fromkeys(ids_bebidas):
            cursor.execute(
                """
                INSERT OR IGNORE INTO drink_bebidas (drink_id, bebida_id)
                VALUES (?, ?)
                """,
                (drink_id, bebida_id),
            )

        for item in ingredientes or []:
            cond_id = _obter_ou_criar_condimento(cursor, item)
            if cond_id:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO drink_condimentos (drink_id, condimento_id)
                    VALUES (?, ?)
                    """,
                    (drink_id, cond_id),
                )
    return drink_id


def _montar_lista_drinks(rows):
    drinks = []
    for row in rows:
        drinks.append(
            {
                "id": row["id"],
                "nome": row["nome"],
                "tipo": row["tipo"],
                "preco": float(row["preco"] or 0.0),
                "bebidas_usadas": row["bebidas_usadas"] or "",
                "bebida_ids": [
                    int(item_id)
                    for item_id in (row["bebida_ids"] or "").split(",")
                    if item_id
                ] if "bebida_ids" in row.keys() else [],
                "combinacoes": row["combinacoes"] or "",
                "modo_de_fazer": row["modo_de_fazer"],
                "vezes_pedida": row["vezes_pedida"],
            }
        )
    return drinks


def _formatar_o_que_vai(drink):
    partes = []
    if drink["bebidas_usadas"]:
        partes.append(drink["bebidas_usadas"])
    if drink["combinacoes"]:
        partes.append(drink["combinacoes"])
    return ", ".join(partes) if partes else "Não informado"


def listar_drinks(exibir=True, exibir_modo_de_fazer=True):
    inicializar_banco()
    with gerenciar_conexao() as conexao:
        cursor = conexao.cursor()
        cursor.execute(
            """
            SELECT d.id, d.nome, d.tipo, d.preco, d.modo_de_fazer, d.vezes_pedida,
                   (
                       SELECT GROUP_CONCAT(b.nome, ', ')
                       FROM drink_bebidas db
                       JOIN bebidas b ON db.bebida_id = b.id
                       WHERE db.drink_id = d.id
                   ) AS bebidas_usadas,
                   (
                       SELECT GROUP_CONCAT(db.bebida_id, ',')
                       FROM drink_bebidas db
                       WHERE db.drink_id = d.id
                   ) AS bebida_ids,
                   (
                       SELECT GROUP_CONCAT(c.nome, ', ')
                       FROM drink_condimentos dc
                       JOIN condimentos c ON dc.condimento_id = c.id
                       WHERE dc.drink_id = d.id
                   ) AS combinacoes
            FROM drinks d
            ORDER BY d.id
            """
        )
        rows = cursor.fetchall()

        drinks = _montar_lista_drinks(rows)

        if exibir:
            print(f"\nDRINKS ({len(drinks)})")
            if not drinks:
                print("[!] Nenhum drink cadastrado no momento.")
            else:
                for d in drinks:
                    linha = (
                        f"[ID: {d['id']}] {d['nome']} | "
                        f"Tipo: {d['tipo']} | "
                        f"Preço: {_formatar_preco(d['preco'])} | "
                        f"O que vai nele: {_formatar_o_que_vai(d)} | "
                        f"Pedidos: {d['vezes_pedida']}"
                    )
                    if exibir_modo_de_fazer:
                        linha += f" | Modo de fazer: {d['modo_de_fazer']}"
                    print(linha)

        return drinks


def buscar_por_tipo(tipo, exibir=True):
    inicializar_banco()
    termo = f"%{tipo.strip()}%"

    with gerenciar_conexao() as conexao:
        bebidas_rows = conexao.execute(
            """
            SELECT id, nome, tipo, preco, vezes_pedida
            FROM bebidas
            WHERE normalizar(tipo) LIKE normalizar(?)
            ORDER BY id
            """,
            (termo,),
        ).fetchall()
        drinks_rows = conexao.execute(
            """
            SELECT d.id, d.nome, d.tipo, d.preco, d.modo_de_fazer, d.vezes_pedida,
                   (
                       SELECT GROUP_CONCAT(b.nome, ', ')
                       FROM drink_bebidas db
                       JOIN bebidas b ON db.bebida_id = b.id
                       WHERE db.drink_id = d.id
                   ) AS bebidas_usadas,
                   (
                       SELECT GROUP_CONCAT(db.bebida_id, ',')
                       FROM drink_bebidas db
                       WHERE db.drink_id = d.id
                   ) AS bebida_ids,
                   (
                       SELECT GROUP_CONCAT(c.nome, ', ')
                       FROM drink_condimentos dc
                       JOIN condimentos c ON dc.condimento_id = c.id
                       WHERE dc.drink_id = d.id
                   ) AS combinacoes
            FROM drinks d
            WHERE normalizar(d.tipo) LIKE normalizar(?)
            ORDER BY d.id
            """,
            (termo,),
        ).fetchall()

        drinks = _montar_lista_drinks(drinks_rows)

        if exibir:
            print(
                f"\n--- BEBIDAS DO TIPO '{tipo.strip()}' ({len(bebidas_rows)}) ---"
            )
            if not bebidas_rows:
                print("[!] Nenhuma bebida encontrada.")
            else:
                for b in bebidas_rows:
                    print(
                        f"[ID: {b['id']}] {b['nome']} | "
                        f"Tipo: {b['tipo']} | "
                        f"Preço: {_formatar_preco(b['preco'])}"
                    )

            print(f"\n--- DRINKS DO TIPO '{tipo.strip()}' ({len(drinks)}) ---")
            if not drinks:
                print("[!] Nenhum drink encontrado.")
            else:
                for d in drinks:
                    print(
                        f"[ID: {d['id']}] {d['nome']} | "
                        f"Tipo: {d['tipo']} | "
                        f"Preço: {_formatar_preco(d['preco'])} | "
                        f"O que vai nele: {_formatar_o_que_vai(d)}"
                    )

        return drinks


def buscar_por_ingrediente(ingrediente, exibir=True):
    inicializar_banco()
    termo = f"%{ingrediente.strip()}%"
    with gerenciar_conexao() as conexao:
        rows = conexao.execute(
            """
            SELECT DISTINCT d.id, d.nome, d.tipo, d.preco, d.modo_de_fazer, d.vezes_pedida,
                   (
                       SELECT GROUP_CONCAT(b.nome, ', ')
                       FROM drink_bebidas db
                       JOIN bebidas b ON db.bebida_id = b.id
                       WHERE db.drink_id = d.id
                   ) AS bebidas_usadas,
                   (
                       SELECT GROUP_CONCAT(db2.bebida_id, ',')
                       FROM drink_bebidas db2
                       WHERE db2.drink_id = d.id
                   ) AS bebida_ids,
                   (
                       SELECT GROUP_CONCAT(c2.nome, ', ')
                       FROM drink_condimentos dc2
                       JOIN condimentos c2 ON dc2.condimento_id = c2.id
                       WHERE dc2.drink_id = d.id
                   ) AS combinacoes
            FROM drinks d
            LEFT JOIN drink_bebidas db ON d.id = db.drink_id
            LEFT JOIN bebidas b ON db.bebida_id = b.id
            LEFT JOIN drink_condimentos dc ON d.id = dc.drink_id
            LEFT JOIN condimentos c ON dc.condimento_id = c.id
            WHERE normalizar(COALESCE(c.nome, '')) LIKE normalizar(?)
               OR normalizar(COALESCE(b.nome, '')) LIKE normalizar(?)
            ORDER BY d.id
            """,
            (termo, termo),
        )
        drinks = _montar_lista_drinks(rows)

        if exibir:
            print(
                f"\nDRINKS COM CONDIMENTO / INGREDIENTE '{ingrediente.strip()}' ({len(drinks)})"
            )
            if not drinks:
                print("[!] Nenhum drink encontrado com esse item.")
            else:
                for d in drinks:
                    print(
                        f"[ID: {d['id']}] {d['nome']} | "
                        f"Tipo: {d['tipo']} | "
                        f"Preço: {_formatar_preco(d['preco'])} | "
                        f"O que vai nele: {_formatar_o_que_vai(d)}"
                    )

        return drinks


def editar_drink(
    drink_id,
    nome=None,
    tipo=None,
    ingredientes=None,
    modo_de_fazer=None,
    preco=None,
    bebida_ids=None,
):
    inicializar_banco()
    if type(drink_id) is not int or drink_id < 1:
        raise ValueError("O ID do drink é inválido.")
    preco = float(converter_preco(preco)) if preco is not None else None
    ids_bebidas = None if bebida_ids is None else list(bebida_ids)
    if ids_bebidas is not None and any(
        type(bebida_id) is not int or bebida_id < 1 for bebida_id in ids_bebidas
    ):
        raise ValueError("Os IDs de bebidas do drink precisam ser inteiros positivos.")
    with gerenciar_conexao() as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        cursor = conexao.cursor()
        atual = cursor.execute(
            "SELECT nome, tipo FROM drinks WHERE id = ?", (drink_id,)
        ).fetchone()
        if atual is None:
            print(f"[!] Drink com ID {drink_id} não encontrado.")
            return False

        nome_novo = atual["nome"]
        tipo_novo = atual["tipo"]
        if nome is not None:
            nome_novo = _padronizar_nome(nome)
            if not nome_novo:
                raise ValueError("O nome do drink não pode ficar vazio.")
        if tipo is not None:
            tipo_novo = _padronizar_nome(tipo)
            if not tipo_novo:
                raise ValueError("O tipo do drink não pode ficar vazio.")
        if (nome_novo, tipo_novo) != (atual["nome"], atual["tipo"]):
            _validar_nome_disponivel(
                conexao, "drinks", nome_novo, tipo_novo, excluir_id=drink_id
            )
        cursor.execute(
            "UPDATE drinks SET nome = ?, tipo = ? WHERE id = ?",
            (nome_novo, tipo_novo, drink_id),
        )

        if preco is not None:
            cursor.execute(
                "UPDATE drinks SET preco = ? WHERE id = ?",
                (preco, drink_id),
            )


        if modo_de_fazer:
            modo_limpo = " ".join(modo_de_fazer.strip().split())
            cursor.execute(
                "UPDATE drinks SET modo_de_fazer = ? WHERE id = ?",
                (modo_limpo, drink_id),
            )

        if ingredientes is not None:
            cursor.execute(
                "DELETE FROM drink_condimentos WHERE drink_id = ?",
                (drink_id,),
            )

        if ids_bebidas is not None:
            cursor.execute(
                "DELETE FROM drink_bebidas WHERE drink_id = ?", (drink_id,)
            )
            cursor.executemany(
                "INSERT INTO drink_bebidas (drink_id, bebida_id) VALUES (?, ?)",
                [(drink_id, bebida_id) for bebida_id in dict.fromkeys(ids_bebidas)],
            )
            for item in ingredientes:
                cond_id = _obter_ou_criar_condimento(cursor, item)
                if cond_id:
                    cursor.execute(
                        """
                        INSERT OR IGNORE INTO drink_condimentos (drink_id, condimento_id)
                        VALUES (?, ?)
                        """,
                        (drink_id, cond_id),
                    )

            cursor.execute(
                """
                DELETE FROM condimentos
                WHERE id NOT IN (SELECT DISTINCT condimento_id FROM drink_condimentos)
                """
            )

        print(f"\n[✓] Drink (ID {drink_id}) atualizado com sucesso!")
        return True
