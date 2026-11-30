from database import conectar, inicializar_banco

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
    return f"R$ {float(valor or 0.0):.2f}".replace(".", ",")


def _padronizar_nome(texto):
    """Deixa a primeira letra em caixa alta e o restante em minúsculo."""
    limpo = " ".join((texto or "").strip().split())
    if not limpo:
        return ""
    return limpo.capitalize()


def _garantir_colunas_drinks(cursor):
    cursor.execute("PRAGMA table_info(drinks);")
    colunas = [linha["name"] for linha in cursor.fetchall()]
    if colunas:
        if "vezes_pedida" not in colunas:
            cursor.execute(
                "ALTER TABLE drinks ADD COLUMN vezes_pedida INTEGER DEFAULT 0;"
            )
        if "preco" not in colunas:
            cursor.execute(
                "ALTER TABLE drinks ADD COLUMN preco REAL NOT NULL DEFAULT 0.0;"
            )


def _garantir_coluna_preco_bebidas(cursor):
    cursor.execute("PRAGMA table_info(bebidas);")
    colunas = [linha["name"] for linha in cursor.fetchall()]
    if colunas and "preco" not in colunas:
        cursor.execute(
            "ALTER TABLE bebidas ADD COLUMN preco REAL NOT NULL DEFAULT 0.0;"
        )


def _garantir_tabela_drink_bebidas(cursor):
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS drink_bebidas (
            drink_id INTEGER NOT NULL,
            bebida_id INTEGER NOT NULL,
            PRIMARY KEY (drink_id, bebida_id),
            FOREIGN KEY (drink_id) REFERENCES drinks(id) ON DELETE CASCADE,
            FOREIGN KEY (bebida_id) REFERENCES bebidas(id) ON DELETE CASCADE
        );
        """
    )


def _garantir_tabelas_condimentos(cursor):
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS condimentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE
        );
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS drink_condimentos (
            drink_id INTEGER NOT NULL,
            condimento_id INTEGER NOT NULL,
            PRIMARY KEY (drink_id, condimento_id),
            FOREIGN KEY (drink_id) REFERENCES drinks(id) ON DELETE CASCADE,
            FOREIGN KEY (condimento_id) REFERENCES condimentos(id) ON DELETE CASCADE
        );
        """
    )


def _obter_ou_criar_condimento(cursor, nome_condimento):
    nome_formatado = _padronizar_nome(nome_condimento)
    if not nome_formatado:
        return None

    cursor.execute(
        "SELECT id FROM condimentos WHERE LOWER(nome) = LOWER(?)",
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
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_tabelas_condimentos(cursor)
    cursor.execute("SELECT id, nome FROM condimentos ORDER BY id")
    rows = cursor.fetchall()
    conexao.commit()
    conexao.close()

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
        return None

    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_coluna_preco_bebidas(cursor)
    cursor.execute(
        """
        INSERT INTO bebidas (nome, tipo, preco, vezes_pedida)
        VALUES (?, ?, ?, 0)
        """,
        (nome_padrao, tipo_padrao, float(preco)),
    )
    novo_id = cursor.lastrowid
    conexao.commit()
    conexao.close()
    return novo_id


def cadastrar_bebidas_em_lote(itens):
    """Recebe lista de tuplas (nome, tipo, preco) e cadastra todas de uma vez."""
    if not itens:
        return []
    inicializar_banco()
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_coluna_preco_bebidas(cursor)
    ids = []
    for item in itens:
        nome = _padronizar_nome(item[0])
        tipo = _padronizar_nome(item[1])
        preco = float(item[2]) if len(item) > 2 else 0.0
        if nome and tipo:
            cursor.execute(
                """
                INSERT INTO bebidas (nome, tipo, preco, vezes_pedida)
                VALUES (?, ?, ?, 0)
                """,
                (nome, tipo, preco),
            )
            ids.append(cursor.lastrowid)
    conexao.commit()
    conexao.close()
    return ids


def listar_bebidas_simples(exibir=True):
    inicializar_banco()
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_coluna_preco_bebidas(cursor)
    cursor.execute(
        "SELECT id, nome, tipo, preco, vezes_pedida FROM bebidas ORDER BY id"
    )
    rows = cursor.fetchall()
    conexao.close()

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


def registrar_pedidos_simultaneos(pedidos_bebidas, pedidos_drinks):
    """
    Registra múltiplos pedidos de bebidas e/ou drinks de uma só vez.
    pedidos_bebidas: dict {bebida_id: quantidade}
    pedidos_drinks: dict {drink_id: quantidade}
    """
    inicializar_banco()
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_coluna_preco_bebidas(cursor)
    _garantir_colunas_drinks(cursor)

    resumo = []
    total = 0.0

    for bebida_id, qtd in pedidos_bebidas.items():
        if qtd <= 0:
            continue
        cursor.execute(
            "SELECT id, nome, tipo, preco FROM bebidas WHERE id = ?",
            (bebida_id,),
        )
        row = cursor.fetchone()
        if not row:
            print(f"[!] Bebida ID {bebida_id} não encontrada (ignorada).")
            continue

        cursor.execute(
            "UPDATE bebidas SET vezes_pedida = vezes_pedida + ? WHERE id = ?",
            (qtd, bebida_id),
        )
        preco_unit = float(row["preco"] or 0.0)
        subtotal = preco_unit * qtd
        total += subtotal
        resumo.append(
            {
                "categoria": "Bebida",
                "id": row["id"],
                "nome": row["nome"],
                "qtd": qtd,
                "preco_unit": preco_unit,
                "subtotal": subtotal,
            }
        )

    for drink_id, qtd in pedidos_drinks.items():
        if qtd <= 0:
            continue
        cursor.execute(
            "SELECT id, nome, tipo, preco FROM drinks WHERE id = ?",
            (drink_id,),
        )
        row = cursor.fetchone()
        if not row:
            print(f"[!] Drink ID {drink_id} não encontrado (ignorada).")
            continue

        cursor.execute(
            "UPDATE drinks SET vezes_pedida = vezes_pedida + ? WHERE id = ?",
            (qtd, drink_id),
        )
        preco_unit = float(row["preco"] or 0.0)
        subtotal = preco_unit * qtd
        total += subtotal
        resumo.append(
            {
                "categoria": "Drink",
                "id": row["id"],
                "nome": row["nome"],
                "qtd": qtd,
                "preco_unit": preco_unit,
                "subtotal": subtotal,
            }
        )

    conexao.commit()
    conexao.close()

    if not resumo:
        print("\n[!] Nenhum pedido válido foi registrado.")
        return None

    print("\n[✓] PEDIDOS REGISTRADOS:")
    for item in resumo:
        print(
            f"  - {item['qtd']}x {item['nome']} ({item['categoria']}) | "
            f"{_formatar_preco(item['preco_unit'])} cada | "
            f"Subtotal: {_formatar_preco(item['subtotal'])}"
        )
    print(f"TOTAL DO PEDIDO: {_formatar_preco(total)}")
    return {"itens": resumo, "total": total}


# --- DRINKS ---


def cadastrar_drink(
    nome, tipo, ingredientes, modo_de_fazer, bebida_ids=None, preco=0.0
):
    inicializar_banco()
    nome_padrao = _padronizar_nome(nome)
    tipo_padrao = _padronizar_nome(tipo)
    modo_limpo = " ".join((modo_de_fazer or "").strip().split())

    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_colunas_drinks(cursor)
    _garantir_tabela_drink_bebidas(cursor)
    _garantir_tabelas_condimentos(cursor)

    cursor.execute(
        """
        INSERT INTO drinks (nome, tipo, preco, modo_de_fazer, vezes_pedida)
        VALUES (?, ?, ?, ?, 0)
        """,
        (nome_padrao, tipo_padrao, float(preco), modo_limpo),
    )
    drink_id = cursor.lastrowid

    for bebida_id in bebida_ids or []:
        cursor.execute(
            """
            INSERT OR IGNORE INTO drink_bebidas (drink_id, bebida_id)
            VALUES (?, ?)
            """,
            (drink_id, bebida_id),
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

    conexao.commit()
    conexao.close()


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
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_colunas_drinks(cursor)
    _garantir_tabela_drink_bebidas(cursor)
    _garantir_tabelas_condimentos(cursor)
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
    conexao.close()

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

    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_coluna_preco_bebidas(cursor)
    _garantir_colunas_drinks(cursor)
    _garantir_tabela_drink_bebidas(cursor)
    _garantir_tabelas_condimentos(cursor)

    cursor.execute(
        """
        SELECT id, nome, tipo, preco, vezes_pedida
        FROM bebidas
        WHERE LOWER(tipo) LIKE LOWER(?)
        ORDER BY id
        """,
        (termo,),
    )
    bebidas_rows = cursor.fetchall()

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
                   SELECT GROUP_CONCAT(c.nome, ', ')
                   FROM drink_condimentos dc
                   JOIN condimentos c ON dc.condimento_id = c.id
                   WHERE dc.drink_id = d.id
               ) AS combinacoes
        FROM drinks d
        WHERE LOWER(d.tipo) LIKE LOWER(?)
        ORDER BY d.id
        """,
        (termo,),
    )
    drinks_rows = cursor.fetchall()
    conexao.close()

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
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_colunas_drinks(cursor)
    _garantir_tabela_drink_bebidas(cursor)
    _garantir_tabelas_condimentos(cursor)
    cursor.execute(
        """
        SELECT DISTINCT d.id, d.nome, d.tipo, d.preco, d.modo_de_fazer, d.vezes_pedida,
               (
                   SELECT GROUP_CONCAT(b.nome, ', ')
                   FROM drink_bebidas db
                   JOIN bebidas b ON db.bebida_id = b.id
                   WHERE db.drink_id = d.id
               ) AS bebidas_usadas,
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
        WHERE LOWER(COALESCE(c.nome, '')) LIKE LOWER(?)
           OR LOWER(COALESCE(b.nome, '')) LIKE LOWER(?)
        ORDER BY d.id
        """,
        (termo, termo),
    )
    rows = cursor.fetchall()
    conexao.close()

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
):
    inicializar_banco()
    conexao = conectar()
    cursor = conexao.cursor()
    _garantir_colunas_drinks(cursor)
    _garantir_tabelas_condimentos(cursor)

    cursor.execute("SELECT id FROM drinks WHERE id = ?", (drink_id,))
    if not cursor.fetchone():
        conexao.close()
        print(f"[!] Drink com ID {drink_id} não encontrado.")
        return False

    if nome:
        cursor.execute(
            "UPDATE drinks SET nome = ? WHERE id = ?",
            (_padronizar_nome(nome), drink_id),
        )

    if tipo:
        cursor.execute(
            "UPDATE drinks SET tipo = ? WHERE id = ?",
            (_padronizar_nome(tipo), drink_id),
        )

    if preco is not None:
        cursor.execute(
            "UPDATE drinks SET preco = ? WHERE id = ?",
            (float(preco), drink_id),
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

    conexao.commit()
    conexao.close()
    print(f"\n[✓] Drink (ID {drink_id}) atualizado com sucesso!")
    return True