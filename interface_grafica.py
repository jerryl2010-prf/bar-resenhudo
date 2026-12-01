"""Interface gráfica do Bar Resenhudo, construída com Tkinter."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from bebidas_dao import (
    TIPOS_BEBIDA_PADRAO,
    TIPOS_DRINK_PADRAO,
    buscar_por_ingrediente,
    buscar_por_tipo,
    cadastrar_bebida_simples,
    cadastrar_drink,
    editar_drink,
    listar_bebidas_simples,
    listar_condimentos,
    listar_drinks,
    registrar_pedidos_simultaneos,
)
from database import limpar_dados_extras
from main import popular_dados_iniciais


SENHA_GERENTE = "111111"


def _preco(valor):
    return f"R$ {float(valor or 0):.2f}".replace(".", ",")


def _ler_preco(texto):
    valor = float(texto.strip().replace(",", "."))
    if valor < 0:
        raise ValueError("O preço não pode ser negativo.")
    return round(valor, 2)


class BarResenhudoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Bar Resenhudo")
        self.root.geometry("1040x680")
        self.root.minsize(820, 560)
        self.root.configure(bg="#f4f1eb")
        self.pedidos_bebidas = {}
        self.pedidos_drinks = {}
        self.carrinho = {}
        self._estilizar()
        self._montar_tela()
        self.atualizar_catalogo()

    def _estilizar(self):
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure("TFrame", background="#f4f1eb")
        estilo.configure("TLabel", background="#f4f1eb", foreground="#29251f", font=("Segoe UI", 10))
        estilo.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground="#53351f")
        estilo.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground="#766858")
        estilo.configure("TButton", font=("Segoe UI", 10), padding=(10, 7))
        estilo.configure("Accent.TButton", background="#7b4928", foreground="white")
        estilo.map("Accent.TButton", background=[("active", "#60371f")])
        estilo.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        estilo.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def _montar_tela(self):
        topo = ttk.Frame(self.root, padding=(22, 18, 22, 10))
        topo.pack(fill="x")
        ttk.Label(topo, text="Bar Resenhudo", style="Title.TLabel").pack(anchor="w")
        ttk.Label(topo, text="Catálogo, pedidos e gestão do bar", style="Subtitle.TLabel").pack(anchor="w", pady=(2, 0))

        barra = ttk.Frame(self.root, padding=(22, 4, 22, 12))
        barra.pack(fill="x")
        ttk.Button(barra, text="Atualizar", command=self.atualizar_catalogo).pack(side="left")
        ttk.Button(barra, text="Buscar", command=self.buscar).pack(side="left", padx=7)
        ttk.Button(barra, text="Adicionar ao pedido", command=self.adicionar_ao_pedido).pack(side="left", padx=7)
        ttk.Button(barra, text="Confirmar pedido", style="Accent.TButton", command=self.fazer_pedido).pack(side="left")
        ttk.Button(barra, text="Gerente", command=self.abrir_gerente).pack(side="right")

        corpo = ttk.Frame(self.root, padding=(22, 0, 22, 16))
        corpo.pack(fill="both", expand=True)
        colunas = ("categoria", "nome", "tipo", "preco", "pedidos", "detalhes")
        self.tabela = ttk.Treeview(corpo, columns=colunas, show="headings", selectmode="extended")
        titulos = {"categoria": "Categoria", "nome": "Produto", "tipo": "Tipo", "preco": "Preço", "pedidos": "Pedidos", "detalhes": "Ingredientes / receita"}
        larguras = {"categoria": 95, "nome": 190, "tipo": 110, "preco": 95, "pedidos": 75, "detalhes": 390}
        for coluna in colunas:
            self.tabela.heading(coluna, text=titulos[coluna])
            self.tabela.column(coluna, width=larguras[coluna], anchor="w")
        barra_y = ttk.Scrollbar(corpo, orient="vertical", command=self.tabela.yview)
        barra_x = ttk.Scrollbar(corpo, orient="horizontal", command=self.tabela.xview)
        self.tabela.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        self.tabela.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        corpo.rowconfigure(0, weight=1)
        corpo.columnconfigure(0, weight=1)

        rodape = ttk.Frame(self.root, padding=(22, 0, 22, 12))
        rodape.pack(fill="x")
        self.status = ttk.Label(rodape, text="Selecione itens e adicione ao pedido.", style="Subtitle.TLabel")
        self.status.pack(side="left")
        ttk.Button(rodape, text="Ver condimentos", command=self.ver_condimentos).pack(side="right")

    def atualizar_catalogo(self, bebidas=None, drinks=None):
        bebidas = listar_bebidas_simples(exibir=False) if bebidas is None else bebidas
        drinks = listar_drinks(exibir=False) if drinks is None else drinks
        self.tabela.delete(*self.tabela.get_children())
        for b in bebidas:
            self.tabela.insert("", "end", iid=f"b-{b['id']}", values=("Bebida", b["nome"], b["tipo"], _preco(b["preco"]), b["vezes_pedida"], ""))
        for d in drinks:
            detalhes = ", ".join(part for part in (d["bebidas_usadas"], d["combinacoes"]) if part) or "Não informado"
            self.tabela.insert("", "end", iid=f"d-{d['id']}", values=("Drink", d["nome"], d["tipo"], _preco(d["preco"]), d["vezes_pedida"], detalhes))
        self.status.configure(text=f"{len(bebidas)} bebidas e {len(drinks)} drinks no catálogo.")

    def buscar(self):
        janela = tk.Toplevel(self.root)
        janela.title("Buscar no menu")
        janela.transient(self.root)
        janela.grab_set()
        caixa = ttk.Frame(janela, padding=18)
        caixa.pack(fill="both", expand=True)
        ttk.Label(caixa, text="Buscar por tipo ou ingrediente:").grid(row=0, column=0, sticky="w")
        termo = ttk.Entry(caixa, width=36)
        termo.grid(row=1, column=0, pady=8, sticky="ew")
        criterio = tk.StringVar(value="Tipo")
        ttk.Combobox(caixa, textvariable=criterio, values=("Tipo", "Ingrediente"), state="readonly", width=16).grid(row=1, column=1, padx=8)

        def executar():
            valor = termo.get().strip()
            if not valor:
                messagebox.showinfo("Busca", "Digite um tipo ou ingrediente.", parent=janela)
                return
            if criterio.get() == "Tipo":
                bebidas = [b for b in listar_bebidas_simples(exibir=False) if valor.casefold() in b["tipo"].casefold()]
                drinks = [d for d in buscar_por_tipo(valor, exibir=False)]
            else:
                bebidas = []
                drinks = buscar_por_ingrediente(valor, exibir=False)
            self.atualizar_catalogo(bebidas, drinks)
            janela.destroy()

        ttk.Button(caixa, text="Buscar", command=executar).grid(row=2, column=0, sticky="w")
        ttk.Button(caixa, text="Mostrar tudo", command=lambda: (self.atualizar_catalogo(), janela.destroy())).grid(row=2, column=1)

    def adicionar_ao_pedido(self):
        selecionados = self.tabela.selection()
        if not selecionados:
            messagebox.showinfo("Pedido", "Selecione um ou mais itens no catálogo.", parent=self.root)
            return
        qtds = {}
        try:
            for iid in selecionados:
                quantidade = simpledialog.askinteger("Quantidade", f"Quantidade para {self.tabela.set(iid, 'nome')}:", minvalue=1, initialvalue=1, parent=self.root)
                if quantidade is None:
                    return
                qtds[iid] = qtds.get(iid, 0) + quantidade
            for iid, quantidade in qtds.items():
                self.carrinho[iid] = self.carrinho.get(iid, 0) + quantidade
            self.status.configure(text=f"{len(self.carrinho)} produto(s) diferente(s) no pedido.")
            messagebox.showinfo("Pedido", "Itens adicionados. Você pode selecionar mais produtos ou confirmar o pedido.", parent=self.root)
        except Exception as erro:
            messagebox.showerror("Pedido", str(erro), parent=self.root)

    def fazer_pedido(self):
        if not self.carrinho:
            messagebox.showinfo("Pedido", "Adicione itens ao pedido antes de confirmar.", parent=self.root)
            return
        try:
            for iid, quantidade in self.carrinho.items():
                categoria, item_id = iid.split("-", 1)
                pedidos = self.pedidos_bebidas if categoria == "b" else self.pedidos_drinks
                pedidos[int(item_id)] = pedidos.get(int(item_id), 0) + quantidade
            resultado = registrar_pedidos_simultaneos(self.pedidos_bebidas, self.pedidos_drinks)
            self.pedidos_bebidas.clear()
            self.pedidos_drinks.clear()
            self.carrinho.clear()
            if resultado:
                linhas = [f"{i['qtd']}x {i['nome']} — {_preco(i['subtotal'])}" for i in resultado["itens"]]
                messagebox.showinfo("Pedido registrado", "\n".join(linhas) + f"\n\nTotal: {_preco(resultado['total'])}", parent=self.root)
                self.atualizar_catalogo()
        except Exception as erro:
            self.pedidos_bebidas.clear()
            self.pedidos_drinks.clear()
            self.carrinho.clear()
            messagebox.showerror("Erro ao registrar pedido", str(erro), parent=self.root)

    def _validar_gerente(self):
        senha = simpledialog.askstring("Acesso do gerente", "Digite a senha do gerente:", show="*", parent=self.root)
        if senha is None:
            return False
        if senha != SENHA_GERENTE:
            messagebox.showerror("Acesso negado", "Senha incorreta.", parent=self.root)
            return False
        return True

    def abrir_gerente(self):
        if not self._validar_gerente():
            return
        janela = tk.Toplevel(self.root)
        janela.title("Gerência do bar")
        janela.geometry("440x330")
        janela.transient(self.root)
        janela.grab_set()
        frame = ttk.Frame(janela, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Painel do gerente", style="Title.TLabel").pack(anchor="w", pady=(0, 18))
        ttk.Button(frame, text="Adicionar bebida", command=lambda: self.adicionar_bebida(janela)).pack(fill="x", pady=4)
        ttk.Button(frame, text="Adicionar drink", command=lambda: self.adicionar_drink(janela)).pack(fill="x", pady=4)
        ttk.Button(frame, text="Editar drink selecionado", command=lambda: self.editar_drink(janela)).pack(fill="x", pady=4)
        ttk.Button(frame, text="Ver condimentos", command=self.ver_condimentos).pack(fill="x", pady=4)
        ttk.Button(frame, text="Restaurar dados iniciais", command=lambda: self.restaurar(janela)).pack(fill="x", pady=4)

    def adicionar_bebida(self, parent):
        nome = simpledialog.askstring("Nova bebida", "Nome da bebida:", parent=parent)
        if not nome or not nome.strip():
            return
        tipo = simpledialog.askstring("Nova bebida", "Tipo (" + ", ".join(TIPOS_BEBIDA_PADRAO) + " ou outro):", parent=parent)
        if not tipo or not tipo.strip():
            return
        preco = self._pedir_preco(parent)
        if preco is None:
            return
        try:
            cadastrar_bebida_simples(nome, tipo, preco)
            self.atualizar_catalogo()
            messagebox.showinfo("Cadastro", "Bebida adicionada.", parent=parent)
        except Exception as erro:
            messagebox.showerror("Cadastro", str(erro), parent=parent)

    def _pedir_preco(self, parent):
        texto = simpledialog.askstring("Preço", "Preço em R$ (ex.: 18,50):", parent=parent)
        if texto is None:
            return None
        try:
            return _ler_preco(texto)
        except ValueError as erro:
            messagebox.showerror("Preço inválido", str(erro), parent=parent)
            return None

    def adicionar_drink(self, parent):
        nome = simpledialog.askstring("Novo drink", "Nome do drink:", parent=parent)
        if not nome or not nome.strip():
            return
        tipo = simpledialog.askstring("Novo drink", "Tipo (" + ", ".join(TIPOS_DRINK_PADRAO) + " ou outro):", initialvalue="Drink", parent=parent)
        if not tipo or not tipo.strip():
            tipo = "Drink"
        preco = self._pedir_preco(parent)
        if preco is None:
            return
        bebidas = listar_bebidas_simples(exibir=False)
        escolhidas = []
        if bebidas and messagebox.askyesno("Receita", "Deseja vincular bebidas já cadastradas?", parent=parent):
            nomes = "\n".join(f"{b['id']} — {b['nome']}" for b in bebidas)
            ids = simpledialog.askstring("Receita", f"IDs separados por vírgula:\n{nomes}", parent=parent)
            if ids:
                disponiveis = {b["id"] for b in bebidas}
                escolhidas = [int(p.strip()) for p in ids.split(",") if p.strip().isdigit() and int(p.strip()) in disponiveis]
        condimentos = simpledialog.askstring("Receita", "Condimentos separados por vírgula:", parent=parent) or ""
        medidas = simpledialog.askstring("Receita", "Medidas / quantidades (opcional):", parent=parent) or ""
        modo = simpledialog.askstring("Receita", "Modo de fazer:", parent=parent) or "Misture os ingredientes com gelo conforme a receita."
        receita = f"Medidas: {medidas.strip()}. {modo.strip()}" if medidas.strip() else modo.strip()
        try:
            cadastrar_drink(nome, tipo, [c.strip() for c in condimentos.split(",") if c.strip()], receita, escolhidas, preco)
            self.atualizar_catalogo()
            messagebox.showinfo("Cadastro", "Drink adicionado.", parent=parent)
        except Exception as erro:
            messagebox.showerror("Cadastro", str(erro), parent=parent)

    def editar_drink(self, parent):
        selecao = self.tabela.selection()
        if len(selecao) != 1 or not selecao[0].startswith("d-"):
            messagebox.showinfo("Editar drink", "Selecione um único drink no catálogo e tente novamente.", parent=parent)
            return
        drink_id = int(selecao[0].split("-", 1)[1])
        atual = next((d for d in listar_drinks(exibir=False) if d["id"] == drink_id), None)
        if not atual:
            self.atualizar_catalogo()
            return
        nome = simpledialog.askstring("Editar drink", "Nome:", initialvalue=atual["nome"], parent=parent)
        if nome is None: return
        tipo = simpledialog.askstring("Editar drink", "Tipo:", initialvalue=atual["tipo"], parent=parent)
        if tipo is None: return
        preco_txt = simpledialog.askstring("Editar drink", "Preço:", initialvalue=str(atual["preco"]).replace(".", ","), parent=parent)
        if preco_txt is None: return
        cond = simpledialog.askstring("Editar drink", "Novos condimentos separados por vírgula:", initialvalue=atual["combinacoes"], parent=parent)
        modo = simpledialog.askstring("Editar drink", "Modo de fazer:", initialvalue=atual["modo_de_fazer"], parent=parent)
        if cond is None or modo is None: return
        try:
            editar_drink(drink_id, nome=nome, tipo=tipo, ingredientes=[p.strip() for p in cond.split(",") if p.strip()], modo_de_fazer=modo, preco=_ler_preco(preco_txt))
            self.atualizar_catalogo()
            messagebox.showinfo("Editar drink", "Drink atualizado.", parent=parent)
        except Exception as erro:
            messagebox.showerror("Editar drink", str(erro), parent=parent)

    def ver_condimentos(self):
        nomes = [c["nome"] for c in listar_condimentos(exibir=False)]
        messagebox.showinfo("Condimentos", "\n".join(nomes) if nomes else "Nenhum condimento cadastrado.", parent=self.root)

    def restaurar(self, parent):
        if not messagebox.askyesno("Restaurar dados", "Apagar cadastros extras e restaurar os registros iniciais?", parent=parent):
            return
        try:
            limpar_dados_extras()
            popular_dados_iniciais()
            self.atualizar_catalogo()
            messagebox.showinfo("Restaurar dados", "Catálogo restaurado.", parent=parent)
        except Exception as erro:
            messagebox.showerror("Restaurar dados", str(erro), parent=parent)


def iniciar_interface():
    raiz = tk.Tk()
    BarResenhudoApp(raiz)
    raiz.mainloop()

