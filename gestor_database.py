# pyright: reportCallIssue=false, reportArgumentType=false, reportAttributeAccessIssue=false
"""
Gestor de Base de Dados - Gestão de Empresas, Produtos e Faturação.

Nota: a linha "# pyright: ..." acima desativa avisos do Pylance sobre
nomes de parâmetros em bibliotecas sem type stubs completos (qrcode,
reportlab) e sobre o tkinter.Treeview.configure. O código funciona
normalmente independentemente destes avisos.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import os
import subprocess
import sys
import difflib
import io
from pathlib import Path

from reportlab.platypus import HRFlowable

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (
        HRFlowable,
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
        Image as RLImage
    )
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT

    REPORTLAB_OK = True

except ImportError:
    REPORTLAB_OK = False
    RLImage = None

try:
    import qrcode
    QRCODE_OK = True
except ImportError:
    QRCODE_OK = False


class GestorBaseDoados:
    def __init__(self, root):
        self.root = root
        self.root.title("Gestor de Base de Dados - Gestão de Empresas")
        self.root.geometry("1300x780")
        self.root.resizable(True, True)
        
        # ── Paleta Modern Dark ──
        self.cor_bg         = "#0f1117"   # fundo principal quase preto
        self.cor_panel      = "#1a1d27"   # painéis
        self.cor_card       = "#22263a"   # cards / formulários
        self.cor_borda      = "#2e3250"   # bordas subtis
        self.cor_accent     = "#6c63ff"   # violeta/índigo vibrante
        self.cor_accent2    = "#00d4aa"   # verde-água destaque
        self.cor_danger     = "#ff4d6d"   # vermelho suave
        self.cor_texto      = "#e8eaf6"   # texto principal
        self.cor_texto_dim  = "#7b82a8"   # texto secundário
        self.cor_entrada    = "#2a2f4a"   # fundo dos entries

        # aliases para não quebrar código existente
        self.cor_principal  = self.cor_panel
        self.cor_secundaria = self.cor_accent
        self.cor_acento     = self.cor_danger
        self.cor_sucesso    = self.cor_accent2
        self.cor_fundo      = self.cor_bg

        self.root.configure(bg=self.cor_bg)
        
        # Inicializar base de dados
        self.db_file = "gestor_empresas.db"
        self.inicializar_database()
        
        # Criar interface
        self.criar_interface()
        
    def inicializar_database(self):
        """Criar tabelas na base de dados se não existirem"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Tabela de Pessoas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS pessoas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT,
                telefone TEXT,
                morada TEXT,
                data_criacao TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de Contribuintes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contribuintes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nif TEXT UNIQUE NOT NULL,
                nome_empresa TEXT NOT NULL,
                pessoa_id INTEGER,
                telefone TEXT,
                email TEXT,
                morada TEXT,
                data_criacao TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(pessoa_id) REFERENCES pessoas(id)
            )
        ''')
        
        # Tabela de Produtos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                descricao TEXT,
                preco_base REAL,
                iva_id INTEGER,
                contribuinte_id INTEGER,
                data_criacao TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(iva_id) REFERENCES ivas(id),
                FOREIGN KEY(contribuinte_id) REFERENCES contribuintes(id)
            )
        ''')
        
        # Tabela de IVAs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ivas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT NOT NULL,
                percentagem REAL NOT NULL,
                data_criacao TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de Faturas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS faturas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                numero_fatura TEXT UNIQUE NOT NULL,
                pessoa_id INTEGER,
                contribuinte_id INTEGER,
                data_fatura TEXT DEFAULT CURRENT_TIMESTAMP,
                total_sem_iva REAL,
                total_iva REAL,
                total_com_iva REAL,
                notas TEXT,
                FOREIGN KEY(pessoa_id) REFERENCES pessoas(id),
                FOREIGN KEY(contribuinte_id) REFERENCES contribuintes(id)
            )
        ''')

        # Tabela de Linhas de Fatura
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fatura_linhas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fatura_id INTEGER NOT NULL,
                produto_id INTEGER,
                nome_produto TEXT,
                descricao TEXT,
                quantidade INTEGER DEFAULT 1,
                preco_unitario REAL,
                percentagem_iva REAL,
                total_linha REAL,
                FOREIGN KEY(fatura_id) REFERENCES faturas(id),
                FOREIGN KEY(produto_id) REFERENCES produtos(id)
            )
        ''')

        # Tabela de treino do Chatbot
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chatbot_treino (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pergunta TEXT NOT NULL,
                resposta TEXT NOT NULL,
                data_criacao TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()
        
    def criar_interface(self):
        """Criar a interface principal com abas"""
        # ── Header moderno com gradiente simulado ──
        header_frame = tk.Frame(self.root, bg=self.cor_panel, height=72)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        # Barra colorida no topo
        accent_bar = tk.Frame(self.root, bg=self.cor_accent, height=3)
        accent_bar.pack(fill=tk.X)

        left_h = tk.Frame(header_frame, bg=self.cor_panel)
        left_h.pack(side=tk.LEFT, padx=24, pady=10)

        tk.Label(left_h, text="⬡", font=("Segoe UI", 22, "bold"),
                 bg=self.cor_panel, fg=self.cor_accent).pack(side=tk.LEFT, padx=(0,10))

        title_block = tk.Frame(left_h, bg=self.cor_panel)
        title_block.pack(side=tk.LEFT)
        tk.Label(title_block, text="Gestor de Base de Dados",
                 font=("Segoe UI", 16, "bold"),
                 bg=self.cor_panel, fg=self.cor_texto).pack(anchor="w")
        tk.Label(title_block, text="Gestão de Empresas & Faturação",
                 font=("Segoe UI", 9),
                 bg=self.cor_panel, fg=self.cor_texto_dim).pack(anchor="w")

        # Data/hora no canto direito
        self.label_hora = tk.Label(header_frame,
            text=datetime.now().strftime("%d/%m/%Y  %H:%M"),
            font=("Segoe UI", 10), bg=self.cor_panel, fg=self.cor_texto_dim)
        self.label_hora.pack(side=tk.RIGHT, padx=24)
        self._tick()

        # ── Notebook styling ──
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook",
            background=self.cor_bg, borderwidth=0, tabmargins=[0,0,0,0])
        style.configure("TNotebook.Tab",
            background=self.cor_panel,
            foreground=self.cor_texto_dim,
            padding=[22, 11],
            font=("Segoe UI", 10),
            borderwidth=0)
        style.map("TNotebook.Tab",
            background=[("selected", self.cor_card), ("active", self.cor_borda)],
            foreground=[("selected", self.cor_accent), ("active", self.cor_texto)])

        # Treeview styling
        style.configure("Treeview",
            background=self.cor_card,
            foreground=self.cor_texto,
            fieldbackground=self.cor_card,
            rowheight=30,
            font=("Segoe UI", 9),
            borderwidth=0)
        style.configure("Treeview.Heading",
            background=self.cor_borda,
            foreground=self.cor_accent,
            font=("Segoe UI", 9, "bold"),
            relief="flat")
        style.map("Treeview",
            background=[("selected", self.cor_accent)],
            foreground=[("selected", "white")])

        # Scrollbar
        style.configure("Vertical.TScrollbar",
            background=self.cor_card, troughcolor=self.cor_panel,
            bordercolor=self.cor_borda, arrowcolor=self.cor_texto_dim)

        # Combobox
        style.configure("TCombobox",
            fieldbackground=self.cor_entrada,
            background=self.cor_entrada,
            foreground=self.cor_texto,
            selectbackground=self.cor_accent,
            insertcolor=self.cor_texto,
            bordercolor=self.cor_borda,
            arrowcolor=self.cor_accent)
        style.map("TCombobox",
            fieldbackground=[("readonly", self.cor_entrada)],
            foreground=[("readonly", self.cor_texto)])

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # Criar abas
        self.aba_pessoas = tk.Frame(self.notebook, bg=self.cor_bg)
        self.aba_contribuintes = tk.Frame(self.notebook, bg=self.cor_bg)
        self.aba_produtos = tk.Frame(self.notebook, bg=self.cor_bg)
        self.aba_ivas = tk.Frame(self.notebook, bg=self.cor_bg)
        self.aba_faturas = tk.Frame(self.notebook, bg=self.cor_bg)
        self.aba_chatbot = tk.Frame(self.notebook, bg=self.cor_bg)
        
        self.notebook.add(self.aba_pessoas, text="👥 Pessoas")
        self.notebook.add(self.aba_contribuintes, text="🏢 Contribuintes")
        self.notebook.add(self.aba_produtos, text="📦 Produtos")
        self.notebook.add(self.aba_ivas, text="💰 IVAs")
        self.notebook.add(self.aba_faturas, text="🧾 Faturas")
        self.notebook.add(self.aba_chatbot, text="🤖 Chatbot")
        
        # Preencher abas
        self.preencher_aba_pessoas()
        self.preencher_aba_contribuintes()
        self.preencher_aba_produtos()
        self.preencher_aba_ivas()
        self.preencher_aba_faturas()
        self.preencher_aba_chatbot()
        
    def _tick(self):
        """Actualiza o relógio no header"""
        self.label_hora.config(text=datetime.now().strftime("%d/%m/%Y  %H:%M"))
        self.root.after(30000, self._tick)

    def _make_btn(self, parent, text, command, cor=None, width=None):
        """Botão moderno com hover"""
        cor = cor or self.cor_accent
        hover = self._lighten(cor)
        b = tk.Button(parent, text=text, command=command,
                      bg=cor, fg="white",
                      font=("Segoe UI", 10, "bold"),
                      relief="flat", cursor="hand2",
                      padx=18, pady=9, bd=0,
                      activebackground=hover, activeforeground="white")
        if width:
            b.config(width=width)
        b.bind("<Enter>", lambda e: b.config(bg=hover))
        b.bind("<Leave>", lambda e: b.config(bg=cor))
        return b

    def _lighten(self, hex_color):
        """Clareia ligeiramente uma cor hex"""
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
        r = min(255, r+35); g = min(255, g+35); b = min(255, b+35)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _make_entry(self, parent, width=38, placeholder=""):
        """Entry com estilo dark"""
        e = tk.Entry(parent, width=width,
                     bg=self.cor_entrada, fg=self.cor_texto,
                     insertbackground=self.cor_accent,
                     relief="flat", font=("Segoe UI", 10),
                     highlightthickness=1,
                     highlightbackground=self.cor_borda,
                     highlightcolor=self.cor_accent)
        return e

    def criar_frame_formulario(self, parent, titulo):
        """Card moderno com título"""
        outer = tk.Frame(parent, bg=self.cor_bg)
        outer.pack(fill=tk.X, padx=18, pady=8)

        frame = tk.Frame(outer, bg=self.cor_card,
                         highlightthickness=1,
                         highlightbackground=self.cor_borda)
        frame.pack(fill=tk.X)

        # Título com linha accent à esquerda
        tbar = tk.Frame(frame, bg=self.cor_card)
        tbar.pack(fill=tk.X, padx=0, pady=0)
        tk.Frame(tbar, bg=self.cor_accent, width=4).pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(tbar, text=titulo,
                 font=("Segoe UI", 11, "bold"),
                 bg=self.cor_card, fg=self.cor_texto,
                 pady=12, padx=14).pack(side=tk.LEFT)

        sep = tk.Frame(frame, bg=self.cor_borda, height=1)
        sep.pack(fill=tk.X)

        conteudo_frame = tk.Frame(frame, bg=self.cor_card)
        conteudo_frame.pack(fill=tk.BOTH, padx=16, pady=14)

        return conteudo_frame
    
    # ==================== ABA PESSOAS ====================
    def preencher_aba_pessoas(self):
        """Preencher aba de pessoas"""
        # Formulário
        form_frame = self.criar_frame_formulario(self.aba_pessoas, "➕ Adicionar Nova Pessoa")
        
        campos_pessoas = [
            ("Nome:", "nome"),
            ("Email:", "email"),
            ("Telefone:", "telefone"),
            ("Morada:", "morada")
        ]
        
        self.campos_pessoas_entry = {}
        
        for label_text, chave in campos_pessoas:
            row = tk.Frame(form_frame, bg=self.cor_card)
            row.pack(fill=tk.X, pady=4)
            
            label = tk.Label(row, text=label_text, width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10))
            label.pack(side=tk.LEFT, padx=5)
            
            entry = self._make_entry(row, width=40)
            entry.pack(side=tk.LEFT, padx=5)
            self.campos_pessoas_entry[chave] = entry
        
        btn_frame = tk.Frame(form_frame, bg=self.cor_card)
        btn_frame.pack(fill=tk.X, pady=10)
        
        self._make_btn(btn_frame, "✅  Adicionar Pessoa", self.adicionar_pessoa, self.cor_accent2).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_frame, "🔄  Limpar",
            lambda: [entry.delete(0, tk.END) for entry in self.campos_pessoas_entry.values()],
            "#3d4263").pack(side=tk.LEFT, padx=5)
        
        # Listagem
        list_frame = self.criar_frame_formulario(self.aba_pessoas, "📋 Pessoas Registadas")
        
        # Tabela
        self.tree_pessoas = ttk.Treeview(
            list_frame,
            columns=("ID", "Nome", "Email", "Telefone", "Morada", "Data"),
            height=12,
            show="headings"
        )
        
        colunas_config = {
            "ID": 40,
            "Nome": 150,
            "Email": 150,
            "Telefone": 100,
            "Morada": 200,
            "Data": 120
        }
        
        for col, width in colunas_config.items():
            self.tree_pessoas.column(col, width=width)
            self.tree_pessoas.heading(col, text=col)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree_pessoas.yview)
        self.tree_pessoas.configure(yscrollcommand=scrollbar.set)
        
        self.tree_pessoas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree_pessoas.tag_configure("odd", background="#22263a")
        self.tree_pessoas.tag_configure("even", background="#1e2235")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botões de ação
        btn_acao_frame = tk.Frame(self.aba_pessoas, bg=self.cor_bg)
        btn_acao_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self._make_btn(btn_acao_frame, "🗑️  Eliminar", self.eliminar_pessoa, self.cor_danger).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_acao_frame, "🔄  Atualizar", self.atualizar_lista_pessoas, "#3d4263").pack(side=tk.LEFT, padx=5)
        
        self.atualizar_lista_pessoas()
    
    def adicionar_pessoa(self):
        """Adicionar nova pessoa à base de dados"""
        nome = self.campos_pessoas_entry["nome"].get().strip()
        
        if not nome:
            messagebox.showerror("Erro", "O nome é obrigatório!")
            return
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO pessoas (nome, email, telefone, morada)
                VALUES (?, ?, ?, ?)
            ''', (
                nome,
                self.campos_pessoas_entry["email"].get(),
                self.campos_pessoas_entry["telefone"].get(),
                self.campos_pessoas_entry["morada"].get()
            ))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Sucesso", f"Pessoa '{nome}' adicionada com sucesso!")
            
            # Limpar campos
            for entry in self.campos_pessoas_entry.values():
                entry.delete(0, tk.END)
            
            self.atualizar_lista_pessoas()
            
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", "Erro ao adicionar pessoa!")
    
    def atualizar_lista_pessoas(self):
        """Atualizar lista de pessoas"""
        # Limpar tabela
        for item in self.tree_pessoas.get_children():
            self.tree_pessoas.delete(item)
            self.tree_pessoas.update_idletasks()
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('SELECT id, nome, email, telefone, morada, data_criacao FROM pessoas')
            
            for row in cursor.fetchall():
                self.tree_pessoas.insert('', tk.END, values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao atualizar lista: {str(e)}")
    
    def eliminar_pessoa(self):
        """Eliminar pessoa selecionada"""
        selected = self.tree_pessoas.selection()
        
        if not selected:
            messagebox.showwarning("Aviso", "Selecione uma pessoa para eliminar!")
            return
        
        item = selected[0]
        valores = self.tree_pessoas.item(item, 'values')
        pessoa_id = valores[0]
        pessoa_nome = valores[1]
        
        if messagebox.askyesno("Confirmar", f"Deseja eliminar '{pessoa_nome}'?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM pessoas WHERE id = ?', (pessoa_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Sucesso", "Pessoa eliminada com sucesso!")
                self.atualizar_lista_pessoas()
                
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao eliminar: {str(e)}")
    
    # ==================== ABA CONTRIBUINTES ====================
    def preencher_aba_contribuintes(self):
        """Preencher aba de contribuintes"""
        # Formulário
        form_frame = self.criar_frame_formulario(self.aba_contribuintes, "➕ Adicionar Novo Contribuinte")
        
        campos_contrib = [
            ("NIF:", "nif"),
            ("Nome Empresa:", "nome_empresa"),
            ("Telefone:", "telefone"),
            ("Email:", "email"),
            ("Morada:", "morada")
        ]
        
        self.campos_contrib_entry = {}
        
        for label_text, chave in campos_contrib:
            row = tk.Frame(form_frame, bg=self.cor_card)
            row.pack(fill=tk.X, pady=4)
            
            label = tk.Label(row, text=label_text, width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10))
            label.pack(side=tk.LEFT, padx=5)
            
            entry = self._make_entry(row, width=40)
            entry.pack(side=tk.LEFT, padx=5)
            self.campos_contrib_entry[chave] = entry
        
        btn_frame = tk.Frame(form_frame, bg=self.cor_card)
        btn_frame.pack(fill=tk.X, pady=10)
        
        self._make_btn(btn_frame, "✅  Adicionar Contribuinte", self.adicionar_contribuinte, self.cor_accent2).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_frame, "🔄  Limpar",
            lambda: [entry.delete(0, tk.END) for entry in self.campos_contrib_entry.values()],
            "#3d4263").pack(side=tk.LEFT, padx=5)
        
        # Listagem
        list_frame = self.criar_frame_formulario(self.aba_contribuintes, "📋 Contribuintes Registados")
        
        self.tree_contrib = ttk.Treeview(
            list_frame,
            columns=("ID", "NIF", "Empresa", "Telefone", "Email", "Morada", "Data"),
            height=12,
            show="headings"
        )
        
        colunas_config = {
            "ID": 40,
            "NIF": 90,
            "Empresa": 150,
            "Telefone": 100,
            "Email": 130,
            "Morada": 150,
            "Data": 100
        }
        
        for col, width in colunas_config.items():
            self.tree_contrib.column(col, width=width)
            self.tree_contrib.heading(col, text=col)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree_contrib.yview)
        self.tree_contrib.configure(yscrollcommand=scrollbar.set)
        
        self.tree_contrib.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botões
        btn_acao_frame = tk.Frame(self.aba_contribuintes, bg=self.cor_bg)
        btn_acao_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self._make_btn(btn_acao_frame, "🗑️  Eliminar", self.eliminar_contribuinte, self.cor_danger).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_acao_frame, "🔄  Atualizar", self.atualizar_lista_contribuintes, "#3d4263").pack(side=tk.LEFT, padx=5)
        
        self.atualizar_lista_contribuintes()
    
    def adicionar_contribuinte(self):
        """Adicionar novo contribuinte"""
        nif = self.campos_contrib_entry["nif"].get().strip()
        nome_empresa = self.campos_contrib_entry["nome_empresa"].get().strip()
        
        if not nif or not nome_empresa:
            messagebox.showerror("Erro", "NIF e Nome da Empresa são obrigatórios!")
            return
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO contribuintes (nif, nome_empresa, telefone, email, morada)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                nif,
                nome_empresa,
                self.campos_contrib_entry["telefone"].get(),
                self.campos_contrib_entry["email"].get(),
                self.campos_contrib_entry["morada"].get()
            ))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Sucesso", f"Contribuinte '{nome_empresa}' adicionado com sucesso!")
            
            for entry in self.campos_contrib_entry.values():
                entry.delete(0, tk.END)
            
            self.atualizar_lista_contribuintes()
            self.atualizar_combo_contribuintes()  # Atualizar combo na aba Produtos e Faturas
            
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", "Este NIF já está registado!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro: {str(e)}")
    
    def atualizar_lista_contribuintes(self):
        """Atualizar lista de contribuintes"""
        for item in self.tree_contrib.get_children():
            self.tree_contrib.delete(item)
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, nif, nome_empresa, telefone, email, morada, data_criacao 
                FROM contribuintes
            ''')
            
            for row in cursor.fetchall():
                self.tree_contrib.insert('', tk.END, values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao atualizar: {str(e)}")
    
    def eliminar_contribuinte(self):
        """Eliminar contribuinte selecionado"""
        selected = self.tree_contrib.selection()
        
        if not selected:
            messagebox.showwarning("Aviso", "Selecione um contribuinte para eliminar!")
            return
        
        item = selected[0]
        valores = self.tree_contrib.item(item, 'values')
        contrib_id = valores[0]
        contrib_nome = valores[2]
        
        if messagebox.askyesno("Confirmar", f"Deseja eliminar '{contrib_nome}'?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM contribuintes WHERE id = ?', (contrib_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Sucesso", "Contribuinte eliminado com sucesso!")
                self.atualizar_lista_contribuintes()
                
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao eliminar: {str(e)}")
    
    # ==================== ABA IVAs ====================
    def preencher_aba_ivas(self):
        """Preencher aba de IVAs"""
        # Formulário
        form_frame = self.criar_frame_formulario(self.aba_ivas, "➕ Adicionar Nova Alíquota de IVA")
        
        row1 = tk.Frame(form_frame, bg=self.cor_card)
        row1.pack(fill=tk.X, pady=5)
        
        tk.Label(row1, text="Descrição:", width=15, anchor="w", bg=self.cor_card).pack(side=tk.LEFT, padx=5)
        self.entry_iva_descricao = tk.Entry(row1, width=40)
        self.entry_iva_descricao.pack(side=tk.LEFT, padx=5)
        
        row2 = tk.Frame(form_frame, bg=self.cor_card)
        row2.pack(fill=tk.X, pady=5)
        
        tk.Label(row2, text="Percentagem (%):", width=15, anchor="w", bg=self.cor_card).pack(side=tk.LEFT, padx=5)
        self.entry_iva_percentagem = tk.Entry(row2, width=40)
        self.entry_iva_percentagem.pack(side=tk.LEFT, padx=5)
        
        btn_frame = tk.Frame(form_frame, bg=self.cor_card)
        btn_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(
            btn_frame,
            text="✅ Adicionar IVA",
            command=self.adicionar_iva,
            bg=self.cor_sucesso,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🔄 Limpar",
            command=lambda: [
                self.entry_iva_descricao.delete(0, tk.END),
                self.entry_iva_percentagem.delete(0, tk.END)
            ],
            bg="#95a5a6",
            fg="white",
            font=("Segoe UI", 10),
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
        
        # Listagem
        list_frame = self.criar_frame_formulario(self.aba_ivas, "📋 Alíquotas Registadas")
        
        self.tree_ivas = ttk.Treeview(
            list_frame,
            columns=("ID", "Descrição", "Percentagem (%)", "Data"),
            height=12,
            show="headings"
        )
        
        self.tree_ivas.column("ID", width=50)
        self.tree_ivas.column("Descrição", width=300)
        self.tree_ivas.column("Percentagem (%)", width=150)
        self.tree_ivas.column("Data", width=150)
        
        self.tree_ivas.heading("ID", text="ID")
        self.tree_ivas.heading("Descrição", text="Descrição")
        self.tree_ivas.heading("Percentagem (%)", text="Percentagem (%)")
        self.tree_ivas.heading("Data", text="Data Criação")
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree_ivas.yview)
        self.tree_ivas.configure(yscrollcommand=scrollbar.set)
        
        self.tree_ivas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree_ivas.tag_configure("odd", background="#22263a")
        self.tree_ivas.tag_configure("even", background="#1e2235")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botões
        btn_acao_frame = tk.Frame(self.aba_ivas, bg=self.cor_bg)
        btn_acao_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self._make_btn(btn_acao_frame, "🗑️  Eliminar", self.eliminar_iva, self.cor_danger).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_acao_frame, "🔄  Atualizar", self.atualizar_lista_ivas, "#3d4263").pack(side=tk.LEFT, padx=5)
        
        self.atualizar_lista_ivas()
    
    def adicionar_iva(self):
        """Adicionar novo IVA"""
        descricao = self.entry_iva_descricao.get().strip()
        percentagem_str = self.entry_iva_percentagem.get().strip()
        
        if not descricao or not percentagem_str:
            messagebox.showerror("Erro", "Todos os campos são obrigatórios!")
            return
        
        try:
            percentagem = float(percentagem_str)
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO ivas (descricao, percentagem)
                VALUES (?, ?)
            ''', (descricao, percentagem))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Sucesso", f"IVA '{descricao}' adicionado com sucesso!")
            
            self.entry_iva_descricao.delete(0, tk.END)
            self.entry_iva_percentagem.delete(0, tk.END)
            
            self.atualizar_lista_ivas()
            self.atualizar_combo_ivas()
            
        except ValueError:
            messagebox.showerror("Erro", "A percentagem deve ser um número válido!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro: {str(e)}")
    
    def atualizar_lista_ivas(self):
        """Atualizar lista de IVAs"""
        for item in self.tree_ivas.get_children():
            self.tree_ivas.delete(item)
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('SELECT id, descricao, percentagem, data_criacao FROM ivas')
            
            for row in cursor.fetchall():
                self.tree_ivas.insert('', tk.END, values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao atualizar: {str(e)}")
    
    def atualizar_combo_ivas(self):
        """Atualizar combo de IVAs (para usar em produtos)"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('SELECT id, descricao FROM ivas')
            ivas = cursor.fetchall()
            conn.close()
            
            if hasattr(self, 'combo_iva_produto'):
                valores = [f"{iva[1]} (ID: {iva[0]})" for iva in ivas]
                self.combo_iva_produto['values'] = valores
                
        except Exception as e:
            print(f"Erro ao atualizar combo IVAs: {str(e)}")
    
    def eliminar_iva(self):
        """Eliminar IVA selecionado"""
        selected = self.tree_ivas.selection()
        
        if not selected:
            messagebox.showwarning("Aviso", "Selecione um IVA para eliminar!")
            return
        
        item = selected[0]
        valores = self.tree_ivas.item(item, 'values')
        iva_id = valores[0]
        iva_descricao = valores[1]
        
        if messagebox.askyesno("Confirmar", f"Deseja eliminar '{iva_descricao}'?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM ivas WHERE id = ?', (iva_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Sucesso", "IVA eliminado com sucesso!")
                self.atualizar_lista_ivas()
                self.atualizar_combo_ivas()
                
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao eliminar: {str(e)}")
    
    # ==================== ABA PRODUTOS ====================
    def preencher_aba_produtos(self):
        """Preencher aba de produtos"""
        # Formulário
        form_frame = self.criar_frame_formulario(self.aba_produtos, "➕ Adicionar Novo Produto")
        
        campos_prod = [
            ("Nome:", "nome"),
            ("Descrição:", "descricao"),
            ("Preço Base:", "preco")
        ]
        
        self.campos_prod_entry = {}
        
        for label_text, chave in campos_prod:
            row = tk.Frame(form_frame, bg=self.cor_card)
            row.pack(fill=tk.X, pady=4)
            
            label = tk.Label(row, text=label_text, width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10))
            label.pack(side=tk.LEFT, padx=5)
            
            entry = self._make_entry(row, width=40)
            entry.pack(side=tk.LEFT, padx=5)
            self.campos_prod_entry[chave] = entry
        
        # Combo IVA
        row_iva = tk.Frame(form_frame, bg=self.cor_card)
        row_iva.pack(fill=tk.X, pady=5)
        
        tk.Label(row_iva, text="IVA:", width=15, anchor="w", bg=self.cor_card).pack(side=tk.LEFT, padx=5)
        self.combo_iva_produto = ttk.Combobox(row_iva, width=37, state="readonly")
        self.combo_iva_produto.pack(side=tk.LEFT, padx=5)
        
        # Combo Contribuinte
        row_contrib = tk.Frame(form_frame, bg=self.cor_card)
        row_contrib.pack(fill=tk.X, pady=5)
        
        tk.Label(row_contrib, text="Contribuinte:", width=15, anchor="w", bg=self.cor_card).pack(side=tk.LEFT, padx=5)
        self.combo_contrib_produto = ttk.Combobox(row_contrib, width=37, state="readonly")
        self.combo_contrib_produto.pack(side=tk.LEFT, padx=5)
        
        # Botões
        btn_frame = tk.Frame(form_frame, bg=self.cor_card)
        btn_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(
            btn_frame,
            text="✅ Adicionar Produto",
            command=self.adicionar_produto,
            bg=self.cor_sucesso,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🔄 Limpar",
            command=lambda: [entry.delete(0, tk.END) for entry in self.campos_prod_entry.values()],
            bg="#95a5a6",
            fg="white",
            font=("Segoe UI", 10),
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
        
        # Listagem
        list_frame = self.criar_frame_formulario(self.aba_produtos, "📋 Produtos Registados")
        
        self.tree_produtos = ttk.Treeview(
            list_frame,
            columns=("ID", "Nome", "Descrição", "Preço", "IVA", "Contribuinte", "Data"),
            height=12,
            show="headings"
        )
        
        colunas_config = {
            "ID": 40,
            "Nome": 120,
            "Descrição": 150,
            "Preço": 80,
            "IVA": 100,
            "Contribuinte": 150,
            "Data": 100
        }
        
        for col, width in colunas_config.items():
            self.tree_produtos.column(col, width=width)
            self.tree_produtos.heading(col, text=col)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree_produtos.yview)
        self.tree_produtos.configure(yscrollcommand=scrollbar.set)
        
        self.tree_produtos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree_produtos.tag_configure("odd", background="#22263a")
        self.tree_produtos.tag_configure("even", background="#1e2235")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botões
        btn_acao_frame = tk.Frame(self.aba_produtos, bg=self.cor_bg)
        btn_acao_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self._make_btn(btn_acao_frame, "🗑️  Eliminar", self.eliminar_produto, self.cor_danger).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_acao_frame, "🔄  Atualizar", self.atualizar_lista_produtos, "#3d4263").pack(side=tk.LEFT, padx=5)
        
        self.atualizar_combo_ivas()
        self.atualizar_combo_contribuintes()
        self.atualizar_lista_produtos()
    
    def atualizar_combo_contribuintes(self):
        """Atualizar combo de contribuintes"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('SELECT id, nome_empresa FROM contribuintes')
            contribuintes = cursor.fetchall()
            conn.close()
            
            if hasattr(self, 'combo_contrib_produto'):
                valores = [f"{c[1]} (ID: {c[0]})" for c in contribuintes]
                self.combo_contrib_produto['values'] = valores
                
        except Exception as e:
            print(f"Erro ao atualizar combo contribuintes: {str(e)}")
    
    def adicionar_produto(self):
        """Adicionar novo produto"""
        nome = self.campos_prod_entry["nome"].get().strip()
        preco_str = self.campos_prod_entry["preco"].get().strip()
        
        if not nome or not preco_str:
            messagebox.showerror("Erro", "Nome e Preço são obrigatórios!")
            return
        
        if not self.combo_iva_produto.get():
            messagebox.showerror("Erro", "Selecione um IVA!")
            return
        
        if not self.combo_contrib_produto.get():
            messagebox.showerror("Erro", "Selecione um Contribuinte!")
            return
        
        try:
            preco = float(preco_str)
            
            # Extrair IDs dos combos
            iva_str = self.combo_iva_produto.get()
            iva_id = int(iva_str.split("ID: ")[1].rstrip(")"))
            
            contrib_str = self.combo_contrib_produto.get()
            contrib_id = int(contrib_str.split("ID: ")[1].rstrip(")"))
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO produtos (nome, descricao, preco_base, iva_id, contribuinte_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                nome,
                self.campos_prod_entry["descricao"].get(),
                preco,
                iva_id,
                contrib_id
            ))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Sucesso", f"Produto '{nome}' adicionado com sucesso!")
            
            for entry in self.campos_prod_entry.values():
                entry.delete(0, tk.END)
            
            self.atualizar_lista_produtos()
            
        except ValueError:
            messagebox.showerror("Erro", "O preço deve ser um número válido!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro: {str(e)}")
    
    def atualizar_lista_produtos(self):
        """Atualizar lista de produtos"""
        for item in self.tree_produtos.get_children():
            self.tree_produtos.delete(item)
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT p.id, p.nome, p.descricao, p.preco_base, 
                       i.descricao, c.nome_empresa, p.data_criacao
                FROM produtos p
                LEFT JOIN ivas i ON p.iva_id = i.id
                LEFT JOIN contribuintes c ON p.contribuinte_id = c.id
            ''')
            
            for row in cursor.fetchall():
                self.tree_produtos.insert('', tk.END, values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao atualizar: {str(e)}")
    
    def eliminar_produto(self):
        """Eliminar produto selecionado"""
        selected = self.tree_produtos.selection()
        
        if not selected:
            messagebox.showwarning("Aviso", "Selecione um produto para eliminar!")
            return
        
        item = selected[0]
        valores = self.tree_produtos.item(item, 'values')
        produto_id = valores[0]
        produto_nome = valores[1]
        
        if messagebox.askyesno("Confirmar", f"Deseja eliminar '{produto_nome}'?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM produtos WHERE id = ?', (produto_id,))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Sucesso", "Produto eliminado com sucesso!")
                self.atualizar_lista_produtos()
                
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao eliminar: {str(e)}")


    # ==================== ABA CHATBOT ====================
    def preencher_aba_chatbot(self):
        """Aba para treinar e fazer perguntas ao chatbot local"""
        form_frame = self.criar_frame_formulario(self.aba_chatbot, "🧠 Treinar Chatbot")

        row_pergunta = tk.Frame(form_frame, bg=self.cor_card)
        row_pergunta.pack(fill=tk.X, pady=5)
        tk.Label(row_pergunta, text="Pergunta:", width=15, anchor="w",
                 bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.entry_chat_pergunta_treino = self._make_entry(row_pergunta, width=80)
        self.entry_chat_pergunta_treino.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        row_resposta = tk.Frame(form_frame, bg=self.cor_card)
        row_resposta.pack(fill=tk.BOTH, pady=5)
        tk.Label(row_resposta, text="Resposta:", width=15, anchor="nw",
                 bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.text_chat_resposta_treino = tk.Text(row_resposta, height=4, width=80,
            bg=self.cor_entrada, fg=self.cor_texto, insertbackground=self.cor_accent,
            relief="flat", font=("Segoe UI", 10), wrap=tk.WORD,
            highlightthickness=1, highlightbackground=self.cor_borda, highlightcolor=self.cor_accent)
        self.text_chat_resposta_treino.pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)

        btn_treino = tk.Frame(form_frame, bg=self.cor_card)
        btn_treino.pack(fill=tk.X, pady=10)
        self._make_btn(btn_treino, "💾  Guardar Treino", self.adicionar_treino_chatbot, self.cor_accent2).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_treino, "🔄  Limpar", self.limpar_treino_chatbot, "#3d4263").pack(side=tk.LEFT, padx=5)

        chat_frame = self.criar_frame_formulario(self.aba_chatbot, "💬 Fazer Perguntas")
        self.text_chat_historico = tk.Text(chat_frame, height=14, width=100,
            bg=self.cor_entrada, fg=self.cor_texto, insertbackground=self.cor_accent,
            relief="flat", font=("Segoe UI", 10), wrap=tk.WORD,
            highlightthickness=1, highlightbackground=self.cor_borda, highlightcolor=self.cor_accent)
        self.text_chat_historico.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.text_chat_historico.insert(tk.END, "Bot: Olá! Treina-me com perguntas e respostas e depois faz-me perguntas aqui.\n\n")
        self.text_chat_historico.config(state=tk.DISABLED)

        row_chat = tk.Frame(chat_frame, bg=self.cor_card)
        row_chat.pack(fill=tk.X, pady=5)
        self.entry_chat_pergunta = self._make_entry(row_chat, width=90)
        self.entry_chat_pergunta.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.entry_chat_pergunta.bind("<Return>", lambda event: self.perguntar_chatbot())
        self._make_btn(row_chat, "Enviar", self.perguntar_chatbot, self.cor_accent).pack(side=tk.LEFT, padx=5)

        lista_frame = self.criar_frame_formulario(self.aba_chatbot, "📚 Treinos Guardados")
        self.tree_chatbot = ttk.Treeview(lista_frame,
            columns=("ID", "Pergunta", "Resposta", "Data"), height=7, show="headings")
        for col, w in [("ID", 40), ("Pergunta", 260), ("Resposta", 420), ("Data", 120)]:
            self.tree_chatbot.column(col, width=w)
            self.tree_chatbot.heading(col, text=col)
        self.tree_chatbot.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(lista_frame, orient=tk.VERTICAL, command=self.tree_chatbot.yview)
        self.tree_chatbot.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        btn_lista = tk.Frame(self.aba_chatbot, bg=self.cor_bg)
        btn_lista.pack(fill=tk.X, padx=15, pady=10)
        self._make_btn(btn_lista, "🗑️  Eliminar Treino", self.eliminar_treino_chatbot, self.cor_danger).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_lista, "🔄  Atualizar", self.atualizar_lista_chatbot, "#3d4263").pack(side=tk.LEFT, padx=5)

        self.atualizar_lista_chatbot()

    def adicionar_treino_chatbot(self):
        pergunta = self.entry_chat_pergunta_treino.get().strip()
        resposta = self.text_chat_resposta_treino.get("1.0", tk.END).strip()
        if not pergunta or not resposta:
            messagebox.showerror("Erro", "Escreva uma pergunta e uma resposta para treinar o chatbot!")
            return
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO chatbot_treino (pergunta, resposta) VALUES (?, ?)", (pergunta, resposta))
            conn.commit()
            conn.close()
            self.limpar_treino_chatbot()
            self.atualizar_lista_chatbot()
            messagebox.showinfo("Sucesso", "Treino guardado com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao guardar treino: {e}")

    def limpar_treino_chatbot(self):
        self.entry_chat_pergunta_treino.delete(0, tk.END)
        self.text_chat_resposta_treino.delete("1.0", tk.END)

    def atualizar_lista_chatbot(self):
        if not hasattr(self, "tree_chatbot"):
            return
        for item in self.tree_chatbot.get_children():
            self.tree_chatbot.delete(item)
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("SELECT id, pergunta, resposta, data_criacao FROM chatbot_treino ORDER BY id DESC")
            for row in cursor.fetchall():
                self.tree_chatbot.insert("", tk.END, values=row)
            conn.close()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao atualizar treinos: {e}")

    def eliminar_treino_chatbot(self):
        selected = self.tree_chatbot.selection()
        if not selected:
            messagebox.showwarning("Aviso", "Selecione um treino para eliminar!")
            return
        valores = self.tree_chatbot.item(selected[0], "values")
        treino_id = valores[0]
        if messagebox.askyesno("Confirmar", "Deseja eliminar este treino?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM chatbot_treino WHERE id = ?", (treino_id,))
                conn.commit()
                conn.close()
                self.atualizar_lista_chatbot()
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao eliminar treino: {e}")

    def perguntar_chatbot(self):
        pergunta = self.entry_chat_pergunta.get().strip()
        if not pergunta:
            return
        resposta = self._responder_chatbot(pergunta)
        self.text_chat_historico.config(state=tk.NORMAL)
        self.text_chat_historico.insert(tk.END, f"Tu: {pergunta}\n")
        self.text_chat_historico.insert(tk.END, f"Bot: {resposta}\n\n")
        self.text_chat_historico.see(tk.END)
        self.text_chat_historico.config(state=tk.DISABLED)
        self.entry_chat_pergunta.delete(0, tk.END)

    def _responder_chatbot(self, pergunta):
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("SELECT pergunta, resposta FROM chatbot_treino")
            treinos = cursor.fetchall()
            conn.close()
        except Exception as e:
            return f"Erro ao consultar o treino: {e}"

        if not treinos:
            return "Ainda não tenho treino. Guarda algumas perguntas e respostas na zona 'Treinar Chatbot'."

        pergunta_norm = pergunta.lower().strip()
        melhor_resposta = None
        melhor_score = 0

        for pergunta_treino, resposta_treino in treinos:
            treino_norm = pergunta_treino.lower().strip()
            score = difflib.SequenceMatcher(None, pergunta_norm, treino_norm).ratio()
            palavras_user = set(pergunta_norm.split())
            palavras_treino = set(treino_norm.split())
            if palavras_user and palavras_treino:
                score_palavras = len(palavras_user & palavras_treino) / len(palavras_user | palavras_treino)
                score = max(score, score_palavras)
            if score > melhor_score:
                melhor_score = score
                melhor_resposta = resposta_treino

        if melhor_score >= 0.35:
            return melhor_resposta
        return "Não sei responder a isso ainda. Podes ensinar-me essa pergunta na zona 'Treinar Chatbot'."


    # ==================== ABA FATURAS ====================
    def preencher_aba_faturas(self):
        """Preencher aba de faturas"""
        # Frame principal com scroll
        canvas_frame = tk.Frame(self.aba_faturas, bg=self.cor_bg)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        # ---- Formulário Nova Fatura ----
        form_frame = self.criar_frame_formulario(self.aba_faturas, "🧾 Nova Fatura")

        # Número da fatura
        row_num = tk.Frame(form_frame, bg=self.cor_card)
        row_num.pack(fill=tk.X, pady=5)
        tk.Label(row_num, text="Nº Fatura:", width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.entry_num_fatura = self._make_entry(row_num, width=20)
        self.entry_num_fatura.pack(side=tk.LEFT, padx=5)
        self.entry_num_fatura.insert(0, self._proximo_numero_fatura())
        tk.Label(row_num, text="  Data:", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT)
        self.entry_data_fatura = self._make_entry(row_num, width=12)
        self.entry_data_fatura.pack(side=tk.LEFT, padx=5)
        self.entry_data_fatura.insert(0, datetime.now().strftime("%d/%m/%Y"))

        # Pessoa (cliente)
        row_pessoa = tk.Frame(form_frame, bg=self.cor_card)
        row_pessoa.pack(fill=tk.X, pady=5)
        tk.Label(row_pessoa, text="Cliente (Pessoa):", width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.combo_fatura_pessoa = ttk.Combobox(row_pessoa, width=37, state="readonly")
        self.combo_fatura_pessoa.pack(side=tk.LEFT, padx=5)

        # Contribuinte emitente
        row_emit = tk.Frame(form_frame, bg=self.cor_card)
        row_emit.pack(fill=tk.X, pady=5)
        tk.Label(row_emit, text="Emitente (NIF):", width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.combo_fatura_contrib = ttk.Combobox(row_emit, width=37, state="readonly")
        self.combo_fatura_contrib.pack(side=tk.LEFT, padx=5)

        # Notas
        row_notas = tk.Frame(form_frame, bg=self.cor_card)
        row_notas.pack(fill=tk.X, pady=5)
        tk.Label(row_notas, text="Notas:", width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.entry_notas_fatura = self._make_entry(row_notas, width=50)
        self.entry_notas_fatura.pack(side=tk.LEFT, padx=5)

        # ---- Linha de Produto ----
        sep = tk.Frame(form_frame, bg=self.cor_borda, height=1)
        sep.pack(fill=tk.X, pady=8)

        tk.Label(form_frame, text="➕  Adicionar Linha de Produto", font=("Segoe UI", 10, "bold"),
                 bg=self.cor_card, fg=self.cor_accent).pack(anchor="w", padx=5)

        row_prod = tk.Frame(form_frame, bg=self.cor_card)
        row_prod.pack(fill=tk.X, pady=5)
        tk.Label(row_prod, text="Produto:", width=15, anchor="w", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)
        self.combo_fatura_produto = ttk.Combobox(row_prod, width=35, state="readonly")
        self.combo_fatura_produto.pack(side=tk.LEFT, padx=5)
        tk.Label(row_prod, text="Qtd:", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10)).pack(side=tk.LEFT)
        self.spin_quantidade = tk.Spinbox(row_prod, from_=1, to=9999, width=5,
            bg=self.cor_entrada, fg=self.cor_texto, buttonbackground=self.cor_borda,
            relief="flat", font=("Segoe UI", 10), insertbackground=self.cor_accent)
        self.spin_quantidade.pack(side=tk.LEFT, padx=5)

        btn_add_linha = self._make_btn(form_frame, "➕  Adicionar Produto à Fatura",
            self._adicionar_linha_fatura, self.cor_accent)
        btn_add_linha.pack(anchor="w", padx=5, pady=5)

        # Tabela de linhas da fatura atual
        self.tree_linhas_fatura = ttk.Treeview(
            form_frame,
            columns=("Produto", "Descrição", "Qtd", "Preço Unit.", "IVA%", "Total c/IVA"),
            height=5, show="headings"
        )
        for col, w in [("Produto", 130), ("Descrição", 160), ("Qtd", 40),
                       ("Preço Unit.", 80), ("IVA%", 50), ("Total c/IVA", 90)]:
            self.tree_linhas_fatura.column(col, width=w)
            self.tree_linhas_fatura.heading(col, text=col)
        self.tree_linhas_fatura.pack(fill=tk.X, padx=5, pady=5)
        self.tree_linhas_fatura.tag_configure("odd", background="#22263a")
        self.tree_linhas_fatura.tag_configure("even", background="#1e2235")

        # Totais
        row_totais = tk.Frame(form_frame, bg=self.cor_card)
        row_totais.pack(fill=tk.X, pady=5)
        self.label_total_sem = tk.Label(row_totais, text="Subtotal: 0.00 €", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10))
        self.label_total_sem.pack(side=tk.LEFT, padx=15)
        self.label_total_iva = tk.Label(row_totais, text="IVA: 0.00 €", bg=self.cor_card, fg=self.cor_texto_dim, font=("Segoe UI", 10))
        self.label_total_iva.pack(side=tk.LEFT, padx=15)
        self.label_total_com = tk.Label(row_totais, text="TOTAL: 0.00 €", bg=self.cor_card,
                                        font=("Segoe UI", 13, "bold"), fg=self.cor_accent2)
        self.label_total_com.pack(side=tk.LEFT, padx=15)

        # Botão remover linha
        self._make_btn(form_frame, "🗑️  Remover Linha",
            self._remover_linha_fatura, self.cor_danger).pack(anchor="w", padx=5, pady=2)

        # Botões principais
        btn_frame = tk.Frame(form_frame, bg=self.cor_card)
        btn_frame.pack(fill=tk.X, pady=10)

        self._make_btn(btn_frame, "💾  Guardar & Gerar PDF",
            self._guardar_e_gerar_fatura, self.cor_accent2).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_frame, "🔄  Limpar Formulário",
            self._limpar_formulario_fatura, "#3d4263").pack(side=tk.LEFT, padx=5)

        # ---- Histórico de Faturas ----
        hist_frame = self.criar_frame_formulario(self.aba_faturas, "📋 Histórico de Faturas")

        self.tree_faturas = ttk.Treeview(
            hist_frame,
            columns=("ID", "Nº Fatura", "Cliente", "Emitente", "Data", "Total"),
            height=8, show="headings"
        )
        for col, w in [("ID", 35), ("Nº Fatura", 90), ("Cliente", 150),
                       ("Emitente", 150), ("Data", 100), ("Total", 90)]:
            self.tree_faturas.column(col, width=w)
            self.tree_faturas.heading(col, text=col)
        self.tree_faturas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree_faturas.tag_configure("odd", background="#22263a")
        self.tree_faturas.tag_configure("even", background="#1e2235")

        scrollbar2 = ttk.Scrollbar(hist_frame, orient=tk.VERTICAL, command=self.tree_faturas.yview)
        self.tree_faturas.configure(yscrollcommand=scrollbar2.set)
        scrollbar2.pack(side=tk.RIGHT, fill=tk.Y)

        btn_hist = tk.Frame(self.aba_faturas, bg=self.cor_bg)
        btn_hist.pack(fill=tk.X, padx=15, pady=5)

        self._make_btn(btn_hist, "📄  Re-gerar PDF", self._regenerar_pdf_selecionado, self.cor_accent).pack(side=tk.LEFT, padx=5)
        self._make_btn(btn_hist, "🗑️  Eliminar Fatura", self._eliminar_fatura, self.cor_danger).pack(side=tk.LEFT, padx=5)

        # Variável interna para linhas da fatura em edição
        self._linhas_fatura_atual = []

        # Carregar combos e histórico
        self._atualizar_combos_faturas()
        self._atualizar_historico_faturas()

    def _proximo_numero_fatura(self):
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM faturas")
            count = cursor.fetchone()[0]
            conn.close()
            ano = datetime.now().year
            return f"FAT-{ano}-{count+1:04d}"
        except:
            return f"FAT-{datetime.now().year}-0001"

    def _atualizar_combos_faturas(self):
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()

            cursor.execute("SELECT id, nome FROM pessoas ORDER BY nome")
            pessoas = cursor.fetchall()
            if hasattr(self, "combo_fatura_pessoa"):
                self.combo_fatura_pessoa["values"] = [f"{p[1]} (ID: {p[0]})" for p in pessoas]

            cursor.execute("SELECT id, nome_empresa, nif FROM contribuintes ORDER BY nome_empresa")
            contribs = cursor.fetchall()
            if hasattr(self, "combo_fatura_contrib"):
                self.combo_fatura_contrib["values"] = [f"{c[1]} | NIF: {c[2]} (ID: {c[0]})" for c in contribs]

            cursor.execute("""
                SELECT p.id, p.nome, p.preco_base, i.percentagem, i.descricao
                FROM produtos p
                LEFT JOIN ivas i ON p.iva_id = i.id
                ORDER BY p.nome
            """)
            produtos = cursor.fetchall()
            self._produtos_cache = {f"{p[1]} (ID: {p[0]})": p for p in produtos}
            if hasattr(self, "combo_fatura_produto"):
                self.combo_fatura_produto["values"] = list(self._produtos_cache.keys())

            conn.close()
        except Exception as e:
            print(f"Erro combo faturas: {e}")

    def _adicionar_linha_fatura(self):
        sel = self.combo_fatura_produto.get()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto!")
            return
        prod = self._produtos_cache.get(sel)
        if not prod:
            return
        prod_id, nome, preco, iva_perc, iva_desc = prod
        try:
            qtd = int(self.spin_quantidade.get())
        except:
            qtd = 1
        iva_perc = iva_perc or 0
        total_sem = preco * qtd
        total_iva_val = total_sem * (iva_perc / 100)
        total_com = total_sem + total_iva_val

        self._linhas_fatura_atual.append({
            "produto_id": prod_id,
            "nome": nome,
            "descricao": "",
            "qtd": qtd,
            "preco": preco,
            "iva_perc": iva_perc,
            "total_com": total_com
        })
        self.tree_linhas_fatura.insert("", tk.END, values=(
            nome, "", qtd, f"{preco:.2f} €", f"{iva_perc:.0f}%", f"{total_com:.2f} €"
        ))
        self._atualizar_totais()

    def _remover_linha_fatura(self):
        sel = self.tree_linhas_fatura.selection()
        if not sel:
            return
        idx = self.tree_linhas_fatura.index(sel[0])
        self.tree_linhas_fatura.delete(sel[0])
        if 0 <= idx < len(self._linhas_fatura_atual):
            self._linhas_fatura_atual.pop(idx)
        self._atualizar_totais()

    def _atualizar_totais(self):
        total_sem = sum(l["preco"] * l["qtd"] for l in self._linhas_fatura_atual)
        total_iva_val = sum(l["preco"] * l["qtd"] * (l["iva_perc"] / 100) for l in self._linhas_fatura_atual)
        total_com = total_sem + total_iva_val
        self.label_total_sem.config(text=f"Subtotal: {total_sem:.2f} €")
        self.label_total_iva.config(text=f"IVA: {total_iva_val:.2f} €")
        self.label_total_com.config(text=f"TOTAL: {total_com:.2f} €")

    def _limpar_formulario_fatura(self):
        self._linhas_fatura_atual = []
        for item in self.tree_linhas_fatura.get_children():
            self.tree_linhas_fatura.delete(item)
        self.combo_fatura_pessoa.set("")
        self.combo_fatura_contrib.set("")
        self.combo_fatura_produto.set("")
        self.entry_notas_fatura.delete(0, tk.END)
        self.entry_num_fatura.delete(0, tk.END)
        self.entry_num_fatura.insert(0, self._proximo_numero_fatura())
        self.entry_data_fatura.delete(0, tk.END)
        self.entry_data_fatura.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self._atualizar_totais()

    def _guardar_e_gerar_fatura(self):
        num = self.entry_num_fatura.get().strip()
        if not num:
            messagebox.showerror("Erro", "Insira o número da fatura!")
            return
        if not self.combo_fatura_pessoa.get():
            messagebox.showerror("Erro", "Selecione o cliente!")
            return
        if not self.combo_fatura_contrib.get():
            messagebox.showerror("Erro", "Selecione o emitente!")
            return
        if not self._linhas_fatura_atual:
            messagebox.showerror("Erro", "Adicione pelo menos um produto!")
            return

        try:
            pessoa_id = int(self.combo_fatura_pessoa.get().split("ID: ")[1].rstrip(")"))
            contrib_id = int(self.combo_fatura_contrib.get().split("(ID: ")[1].rstrip(")"))
        except:
            messagebox.showerror("Erro", "Erro ao obter IDs. Selecione novamente.")
            return

        total_sem = sum(l["preco"] * l["qtd"] for l in self._linhas_fatura_atual)
        total_iva_val = sum(l["preco"] * l["qtd"] * (l["iva_perc"] / 100) for l in self._linhas_fatura_atual)
        total_com = total_sem + total_iva_val
        notas = self.entry_notas_fatura.get()
        data_fat = self.entry_data_fatura.get()

        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO faturas (numero_fatura, pessoa_id, contribuinte_id, data_fatura,
                                     total_sem_iva, total_iva, total_com_iva, notas)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (num, pessoa_id, contrib_id, data_fat, total_sem, total_iva_val, total_com, notas))
            fatura_id = cursor.lastrowid

            for linha in self._linhas_fatura_atual:
                cursor.execute("""
                    INSERT INTO fatura_linhas (fatura_id, produto_id, nome_produto, descricao,
                                              quantidade, preco_unitario, percentagem_iva, total_linha)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (fatura_id, linha["produto_id"], linha["nome"], linha["descricao"],
                      linha["qtd"], linha["preco"], linha["iva_perc"], linha["total_com"]))
            conn.commit()
            conn.close()
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", f"Já existe uma fatura com o número {num}!")
            return
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao guardar: {e}")
            return

        # Gerar PDF
        caminho = self._gerar_pdf_fatura(fatura_id)
        if caminho:
            self._atualizar_historico_faturas()
            self._limpar_formulario_fatura()
            if messagebox.askyesno("PDF Gerado!",
                f"Fatura guardada com sucesso!\nPDF em:\n{caminho}\n\nDeseja abrir o PDF agora?"):
                self._abrir_pdf(caminho)

    def _gerar_pdf_fatura(self, fatura_id):
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT f.numero_fatura, f.data_fatura, f.total_sem_iva, f.total_iva, f.total_com_iva, f.notas,
                       p.nome, p.email, p.telefone, p.morada,
                       c.nome_empresa, c.nif, c.email, c.telefone, c.morada
                FROM faturas f
                LEFT JOIN pessoas p ON f.pessoa_id = p.id
                LEFT JOIN contribuintes c ON f.contribuinte_id = c.id
                WHERE f.id = ?
            """, (fatura_id,))
            fat = cursor.fetchone()

            cursor.execute("""
                SELECT nome_produto, descricao, quantidade, preco_unitario, percentagem_iva, total_linha
                FROM fatura_linhas WHERE fatura_id = ?
            """, (fatura_id,))
            linhas = cursor.fetchall()
            conn.close()

            if not fat:
                return None

            (num_fat, data_fat, total_sem, total_iva_v, total_com,
             notas, cli_nome, cli_email, cli_tel, cli_morada,
             emit_nome, emit_nif, emit_email, emit_tel, emit_morada) = fat

            # Caminho do PDF
            pasta = os.path.join(os.path.expanduser("~"), "Faturas")
            os.makedirs(pasta, exist_ok=True)
            caminho = os.path.join(pasta, f"{num_fat.replace('/', '-')}.pdf")

            doc = SimpleDocTemplate(caminho, pagesize=A4,
                                    leftMargin=2*cm, rightMargin=2*cm,
                                    topMargin=2*cm, bottomMargin=2*cm)
            styles = getSampleStyleSheet()

            # Estilos personalizados
            estilo_titulo = ParagraphStyle("titulo", parent=styles["Normal"],
                fontSize=22, textColor=colors.HexColor("#2c3e50"),
                fontName="Helvetica-Bold", spaceAfter=4)
            estilo_sub = ParagraphStyle("sub", parent=styles["Normal"],
                fontSize=9, textColor=colors.grey, spaceAfter=2)
            estilo_normal = ParagraphStyle("normal_fat", parent=styles["Normal"],
                fontSize=9, spaceAfter=2)
            estilo_bold = ParagraphStyle("bold_fat", parent=styles["Normal"],
                fontSize=9, fontName="Helvetica-Bold", spaceAfter=2)
            estilo_grande = ParagraphStyle("grande", parent=styles["Normal"],
                fontSize=13, fontName="Helvetica-Bold",
                textColor=colors.HexColor("#27ae60"), alignment=TA_RIGHT)

            story = []

            # ---- Cabeçalho ----
            header_data = [[
                Paragraph(emit_nome or "Empresa", estilo_titulo),
                Paragraph("FATURA", ParagraphStyle("fat_titulo", parent=styles["Normal"],
                    fontSize=28, fontName="Helvetica-Bold",
                    textColor=colors.HexColor("#3498db"), alignment=TA_RIGHT))
            ], [
                Paragraph(f"NIF: {emit_nif or '-'}<br/>{emit_morada or ''}<br/>"
                          f"Tel: {emit_tel or '-'} | {emit_email or ''}", estilo_sub),
                Paragraph(f"<b>Nº:</b> {num_fat}<br/>"
                          f"<b>Data:</b> {data_fat}", ParagraphStyle("info_fat",
                    parent=styles["Normal"], fontSize=10, alignment=TA_RIGHT))
            ]]
            t_header = Table(header_data, colWidths=[9.5*cm, 7.5*cm])
            t_header.setStyle(TableStyle([
                ("VALIGN", (0,0), (-1,-1), "TOP"),
                ("LINEBELOW", (0,1), (-1,1), 1, colors.HexColor("#3498db")),
                ("BOTTOMPADDING", (0,1), (-1,1), 8),
            ]))
            story.append(t_header)
            story.append(Spacer(1, 0.5*cm))

            # ---- Dados do Cliente ----
            cli_data = [[
                Paragraph("<b>FATURAR A:</b>", estilo_bold),
            ], [
                Paragraph(f"{cli_nome or '-'}", estilo_normal),
            ], [
                Paragraph(f"{cli_morada or ''}", estilo_normal),
            ], [
                Paragraph(f"Tel: {cli_tel or '-'} | Email: {cli_email or '-'}", estilo_normal),
            ]]
            t_cli = Table(cli_data, colWidths=[17*cm])
            t_cli.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#ecf0f1")),
                ("LEFTPADDING", (0,0), (-1,-1), 8),
                ("TOPPADDING", (0,0), (-1,-1), 4),
                ("BOTTOMPADDING", (0,0), (-1,-1), 4),
                ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#bdc3c7")),
            ]))
            story.append(t_cli)
            story.append(Spacer(1, 0.5*cm))

            # ---- Tabela de Produtos ----
            cols_header = ["Produto", "Qtd.", "Preço Unit.", "IVA %", "Total"]
            tabela_dados = [cols_header]
            for linha in linhas:
                nome_p, desc_p, qtd, preco_u, iva_p, total_l = linha
                tabela_dados.append([
                    Paragraph(nome_p or "-", estilo_normal),
                    str(qtd),
                    f"{preco_u:.2f} €",
                    f"{iva_p:.0f}%",
                    f"{total_l:.2f} €"
                ])

            t_prod = Table(tabela_dados, colWidths=[7.5*cm, 2*cm, 3*cm, 2*cm, 2.5*cm])
            t_prod.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c3e50")),
                ("TEXTCOLOR", (0,0), (-1,0), colors.white),
                ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
                ("FONTSIZE", (0,0), (-1,0), 9),
                ("ALIGN", (1,0), (-1,-1), "CENTER"),
                ("ALIGN", (0,0), (0,-1), "LEFT"),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f8f9fa")]),
                ("FONTSIZE", (0,1), (-1,-1), 9),
                ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#bdc3c7")),
                ("TOPPADDING", (0,0), (-1,-1), 5),
                ("BOTTOMPADDING", (0,0), (-1,-1), 5),
                ("LEFTPADDING", (0,0), (-1,-1), 6),
            ]))
            story.append(t_prod)
            story.append(Spacer(1, 0.4*cm))

            # ---- Totais ----
            totais_data = [
                ["", "Subtotal (sem IVA):", f"{total_sem:.2f} €"],
                ["", "IVA:", f"{total_iva_v:.2f} €"],
                ["", Paragraph("<b>TOTAL A PAGAR:</b>", estilo_bold), Paragraph(f"<b>{total_com:.2f} €</b>",
                    ParagraphStyle("total_val", parent=styles["Normal"],
                        fontSize=11, fontName="Helvetica-Bold",
                        textColor=colors.HexColor("#27ae60"), alignment=TA_RIGHT))],
            ]
            t_totais = Table(totais_data, colWidths=[9*cm, 5*cm, 3*cm])
            t_totais.setStyle(TableStyle([
                ("ALIGN", (1,0), (-1,-1), "RIGHT"),
                ("FONTSIZE", (0,0), (-1,-1), 9),
                ("LINEABOVE", (1,2), (-1,2), 1, colors.HexColor("#2c3e50")),
                ("TOPPADDING", (0,0), (-1,-1), 3),
                ("BOTTOMPADDING", (0,0), (-1,-1), 3),
            ]))
            story.append(t_totais)

            # ---- Notas ----
            if notas:
                story.append(Spacer(1, 0.5*cm))
                story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#bdc3c7")))
                story.append(Spacer(1, 0.2*cm))
                story.append(Paragraph(f"<b>Notas:</b> {notas}", estilo_normal))

            # ---- QR Code + Rodapé ----
            story.append(Spacer(1, 0.8*cm))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#3498db")))
            story.append(Spacer(1, 0.3*cm))

            # Gerar QR Code com os dados da fatura
            qr_texto = (
                f"FATURA: {num_fat}\n"
                f"DATA: {data_fat}\n"
                f"EMITENTE: {emit_nome or '-'} | NIF: {emit_nif or '-'}\n"
                f"CLIENTE: {cli_nome or '-'}\n"
                f"TOTAL: {total_com:.2f} EUR"
            )
            qr_img = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=4,
                border=2,
            )
            qr_img.add_data(qr_texto)
            qr_img.make(fit=True)
            pil_img = qr_img.make_image(fill_color="#2c3e50", back_color="white")
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            buf.seek(0)
            qr_rl = RLImage(buf, width=2.8*cm, height=2.8*cm) # type: ignore

            estilo_qr_label = ParagraphStyle("qr_label", parent=styles["Normal"],
                fontSize=7, textColor=colors.grey, alignment=TA_CENTER)
            estilo_rodape_txt = ParagraphStyle("rodape", parent=styles["Normal"],
                fontSize=7, textColor=colors.grey, alignment=TA_LEFT)

            rodape_data = [[
                qr_rl,
                Paragraph(
                    f"<b>Verifique esta fatura</b><br/>"
                    f"O QR Code contém os dados<br/>"
                    f"essenciais desta fatura.",
                    estilo_qr_label
                ),
                Paragraph(
                    f"Documento gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}<br/>"
                    f"Gestor de Base de Dados<br/>"
                    f"Nº: <b>{num_fat}</b> | Total: <b>{total_com:.2f} €</b>",
                    estilo_rodape_txt
                )
            ]]
            t_rodape = Table(rodape_data, colWidths=[3*cm, 5*cm, 9*cm])
            t_rodape.setStyle(TableStyle([
                ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                ("LEFTPADDING", (0,0), (-1,-1), 6),
                ("RIGHTPADDING", (0,0), (-1,-1), 6),
                ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f8f9fa")),
                ("BOX", (0,0), (-1,-1), 0.3, colors.HexColor("#bdc3c7")),
                ("TOPPADDING", (0,0), (-1,-1), 6),
                ("BOTTOMPADDING", (0,0), (-1,-1), 6),
            ]))
            story.append(t_rodape)

            doc.build(story)
            return caminho

        except Exception as e:
            messagebox.showerror("Erro PDF", f"Erro ao gerar PDF: {e}")
            return None

    def _abrir_pdf(self, caminho):
        try:
            if sys.platform == "win32":
                os.startfile(caminho)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", caminho])
            else:
                subprocess.Popen(["xdg-open", caminho])
        except Exception as e:
            messagebox.showerror("Erro", f"Nao foi possivel abrir o PDF: {e}")

    def _atualizar_historico_faturas(self):
        if not hasattr(self, "tree_faturas"):
            return
        for item in self.tree_faturas.get_children():
            self.tree_faturas.delete(item)
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT f.id, f.numero_fatura, p.nome, c.nome_empresa, f.data_fatura, f.total_com_iva
                FROM faturas f
                LEFT JOIN pessoas p ON f.pessoa_id = p.id
                LEFT JOIN contribuintes c ON f.contribuinte_id = c.id
                ORDER BY f.id DESC
            """)
            for row in cursor.fetchall():
                vals = list(row)
                vals[5] = f"{vals[5]:.2f} €" if vals[5] else "0.00 €"
                self.tree_faturas.insert("", tk.END, values=vals)
            conn.close()
        except Exception as e:
            print(f"Erro historico faturas: {e}")

    def _regenerar_pdf_selecionado(self):
        sel = self.tree_faturas.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione uma fatura da lista!")
            return
        fatura_id = self.tree_faturas.item(sel[0], "values")[0]
        caminho = self._gerar_pdf_fatura(int(fatura_id))
        if caminho:
            if messagebox.askyesno("PDF Gerado!", f"PDF gerado em:\n{caminho}\n\nAbrir agora?"):
                self._abrir_pdf(caminho)

    def _eliminar_fatura(self):
        sel = self.tree_faturas.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione uma fatura para eliminar!")
            return
        vals = self.tree_faturas.item(sel[0], "values")
        if messagebox.askyesno("Confirmar", f"Eliminar fatura {vals[1]}?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM fatura_linhas WHERE fatura_id = ?", (vals[0],))
                cursor.execute("DELETE FROM faturas WHERE id = ?", (vals[0],))
                conn.commit()
                conn.close()
                self._atualizar_historico_faturas()
                messagebox.showinfo("Sucesso", "Fatura eliminada!")
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao eliminar: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = GestorBaseDoados(root)
    root.mainloop()