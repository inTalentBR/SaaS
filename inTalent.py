import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import json
import csv
import logging
import shutil
import re
import hashlib
from datetime import datetime, date, timedelta
import webbrowser
from tkcalendar import Calendar
import traceback

# Configuração de logging
logging.basicConfig(
    filename='inTalent.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# ================== SISTEMA DE LOGIN E USUÁRIOS ==================
def criar_usuario_padrao():
    if not os.path.exists("users.json"):
        admin_hash = hashlib.sha256("admin".encode()).hexdigest()
        users = {"admin": {"senha": admin_hash, "nivel": "admin"}}
        with open("users.json", "w") as f:
            json.dump(users, f, indent=4)
        logging.info("Usuário admin criado com senha 'admin'")

def verificar_login(usuario, senha):
    if not os.path.exists("users.json"):
        criar_usuario_padrao()
    with open("users.json", "r") as f:
        users = json.load(f)
    if usuario not in users:
        return False, None
    user_data = users[usuario]
    # Verifica se o formato é antigo (string direta) ou novo (dicionário)
    if isinstance(user_data, str):
        # Formato antigo: o valor é diretamente o hash da senha
        senha_hash = hashlib.sha256(senha.encode()).hexdigest()
        return user_data == senha_hash, "user"
    else:
        # Formato novo: dicionário com "senha" e "nivel"
        senha_hash = hashlib.sha256(senha.encode()).hexdigest()
        return user_data.get("senha") == senha_hash, user_data.get("nivel", "user")

def adicionar_usuario(usuario, senha, nivel="user"):
    if not os.path.exists("users.json"):
        criar_usuario_padrao()
    with open("users.json", "r") as f:
        users = json.load(f)
    if usuario in users:
        return False
    users[usuario] = {"senha": hashlib.sha256(senha.encode()).hexdigest(), "nivel": nivel}
    with open("users.json", "w") as f:
        json.dump(users, f, indent=4)
    return True

def listar_usuarios():
    if not os.path.exists("users.json"):
        criar_usuario_padrao()
    with open("users.json", "r") as f:
        users = json.load(f)
    # Converter formato antigo para novo internamente (opcional, mas mantém compatível)
    converted = False
    for user, data in users.items():
        if isinstance(data, str):
            users[user] = {"senha": data, "nivel": "user"}
            converted = True
    if converted:
        with open("users.json", "w") as f:
            json.dump(users, f, indent=4)
    return users

def remover_usuario(usuario):
    if usuario == "admin":
        return False
    with open("users.json", "r") as f:
        users = json.load(f)
    if usuario in users:
        del users[usuario]
        with open("users.json", "w") as f:
            json.dump(users, f, indent=4)
        return True
    return False

# ================== CLASSE PRINCIPAL ==================
class SistemaSelecao:
    def __init__(self, root, usuario_logado, nivel_acesso):
        self.root = root
        self.usuario_logado = usuario_logado
        self.nivel_acesso = nivel_acesso
        self.root.title(f"inTalent - Usuário: {usuario_logado}")
        self.root.geometry("1200x800")
        try:
            self.root.state("zoomed")
        except:
            try:
                self.root.attributes('-zoomed', True)
            except:
                pass

        self.config = self.carregar_config()

        self.pessoas_etapa1 = []
        self.pessoas_etapa2 = []
        self.pessoas_etapa3 = []
        self.pessoas_recusadas = []
        self.vagas_ativas = []
        self.vagas_finalizadas = []
        self.vagas_arquivadas = []
        self.entrevistas = {}

        self.carregar_dados()
        self.fazer_backup_auto()
        self.criar_menu_principal()
        self.configurar_atalhos()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def carregar_config(self):
        default = {"backup_keep": 5, "tema": "claro"}
        if os.path.exists("config.json"):
            try:
                with open("config.json", "r") as f:
                    return {**default, **json.load(f)}
            except:
                return default
        return default

    def salvar_config(self):
        with open("config.json", "w") as f:
            json.dump(self.config, f, indent=4)

    def fazer_backup_auto(self):
        if not os.path.exists("dados.json"):
            return
        os.makedirs("backups", exist_ok=True)
        data_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        destino = f"backups/dados_{data_str}.json"
        shutil.copy2("dados.json", destino)
        logging.info(f"Backup automático: {destino}")
        backups = sorted([f for f in os.listdir("backups") if f.startswith("dados_")])
        keep = self.config.get("backup_keep", 5)
        for old in backups[:-keep]:
            os.remove(os.path.join("backups", old))

    def backup_manual(self):
        try:
            if not os.path.exists("dados.json"):
                messagebox.showwarning("Aviso", "Nenhum dado para backup.")
                return
            self.fazer_backup_auto()
            messagebox.showinfo("Sucesso", "Backup manual realizado!")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def salvar_dados(self):
        dados = {
            "pessoas_etapa1": self.pessoas_etapa1,
            "pessoas_etapa2": self.pessoas_etapa2,
            "pessoas_etapa3": self.pessoas_etapa3,
            "pessoas_recusadas": self.pessoas_recusadas,
            "vagas_ativas": self.vagas_ativas,
            "vagas_finalizadas": self.vagas_finalizadas,
            "vagas_arquivadas": self.vagas_arquivadas,
            "entrevistas": self.entrevistas
        }
        try:
            with open("dados.json", "w", encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
            logging.info("Dados salvos com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao salvar: {str(e)}")

    def carregar_dados(self):
        try:
            if os.path.exists("dados.json"):
                with open("dados.json", "r", encoding='utf-8') as f:
                    dados = json.load(f)
                    self.pessoas_etapa1 = dados.get("pessoas_etapa1", [])
                    self.pessoas_etapa2 = dados.get("pessoas_etapa2", [])
                    self.pessoas_etapa3 = dados.get("pessoas_etapa3", [])
                    self.pessoas_recusadas = dados.get("pessoas_recusadas", [])
                    self.vagas_ativas = dados.get("vagas_ativas", [])
                    self.vagas_finalizadas = dados.get("vagas_finalizadas", [])
                    self.vagas_arquivadas = dados.get("vagas_arquivadas", [])
                    self.entrevistas = dados.get("entrevistas", {})
                logging.info("Dados carregados.")
            else:
                self.carregar_dados_exemplo()
        except Exception as e:
            self.carregar_dados_exemplo()

    def carregar_dados_exemplo(self):
        self.pessoas_etapa1 = [
            {"id": 1, "nome": "João Silva", "idade": 28, "telefone": "(11) 9999-8888", "email": "joao@email.com",
             "area": "TI", "experiencia": "Python, Django, Flask\n3 anos", "formacao": "Ciência da Computação",
             "nota_exp": 8, "nota_form": 9, "curriculo": None, "data_cadastro": datetime.now().strftime("%d/%m/%Y %H:%M"),
             "favorito": False, "nivel": "Pleno"},
            {"id": 2, "nome": "Maria Souza", "idade": 32, "telefone": "(11) 7777-6666", "email": "maria@email.com",
             "area": "Marketing", "experiencia": "Redes sociais, SEO\n5 anos", "formacao": "Publicidade",
             "nota_exp": 7, "nota_form": 8, "curriculo": None, "data_cadastro": datetime.now().strftime("%d/%m/%Y %H:%M"),
             "favorito": True, "nivel": "Senior"},
        ]
        self.vagas_ativas = [
            {"id": 1, "titulo": "Desenvolvedor Python Pleno", "area": "TI", "cliente": "Empresa X",
             "pre_requisitos": "Python, Django, Inglês", "pessoa_selecionada": "", "nivel": "Pleno"}
        ]
        self.entrevistas = {
            datetime.now().strftime("%Y-%m-%d"): [
                {"pessoa": "João Silva", "vaga": "Desenvolvedor Python Pleno", "hora": "14:00", "observacao": "Técnica"}
            ]
        }

    def on_closing(self):
        if messagebox.askyesno("Sair", "Salvar dados antes de sair?"):
            self.salvar_dados()
        self.root.destroy()

    def configurar_atalhos(self):
        self.root.bind_all("<Control-n>", lambda e: self.novo_cadastro_global())
        self.root.bind_all("<Control-e>", lambda e: self.exportar_global())
        self.root.bind_all("<Control-f>", lambda e: self.focar_busca_global())

    def novo_cadastro_global(self):
        if hasattr(self, 'pessoas_frame') and self.pessoas_frame.winfo_exists():
            self.criar_novo_cadastro()
        elif hasattr(self, 'vagas_frame') and self.vagas_frame.winfo_exists():
            self.criar_nova_vaga()
        else:
            messagebox.showinfo("Atalho", "Use Ctrl+N dentro de Pessoas ou Vagas.")

    def exportar_global(self):
        if hasattr(self, 'pessoas_frame') and self.pessoas_frame.winfo_exists():
            self.exportar_pessoas_csv()
        elif hasattr(self, 'vagas_frame') and self.vagas_frame.winfo_exists():
            self.exportar_vagas_csv()
        else:
            messagebox.showinfo("Atalho", "Use Ctrl+E dentro de Pessoas ou Vagas.")

    def focar_busca_global(self):
        for widget in self.root.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Entry):
                        child.focus_set()
                        return

    def criar_menu_principal(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        top_bar = ttk.Frame(self.main_frame)
        top_bar.pack(fill=tk.X)
        ttk.Button(top_bar, text="Backup Manual", command=self.backup_manual).pack(side=tk.RIGHT, padx=5)
        ttk.Button(top_bar, text="Sobre", command=self.mostrar_sobre).pack(side=tk.RIGHT, padx=5)
        if self.nivel_acesso == "admin":
            ttk.Button(top_bar, text="Admin: Gerenciar Usuários", command=self.gerenciar_usuarios).pack(side=tk.RIGHT, padx=5)

        ttk.Label(self.main_frame, text="inTalent", font=("Arial", 50, "bold")).pack(pady=0)
        ttk.Label(self.main_frame, text="onde vagas encontram talentos", font=("Arial", 11)).pack(pady=0)

        btn_container = ttk.Frame(self.main_frame)
        btn_container.pack(expand=True)

        style = ttk.Style()
        style.configure('Big.TButton', font=('Arial', 12), padding=10)

        ttk.Button(btn_container, text="Pessoas", style='Big.TButton', command=self.abrir_aba_pessoas).pack(fill=tk.X, padx=100, pady=10)
        ttk.Button(btn_container, text="Vagas", style='Big.TButton', command=self.abrir_aba_vagas).pack(fill=tk.X, padx=100, pady=10)
        ttk.Button(btn_container, text="Agenda", style='Big.TButton', command=self.abrir_calendario).pack(fill=tk.X, padx=100, pady=10)
        ttk.Button(btn_container, text="Match Inteligente ★", style='Big.TButton', command=self.abrir_match_inteligente).pack(fill=tk.X, padx=100, pady=10)
        ttk.Button(btn_container, text="Analytics", style='Big.TButton', command=self.abrir_analytics).pack(fill=tk.X, padx=100, pady=10)
        ttk.Button(btn_container, text="Sair", style='Big.TButton', command=self.on_closing).pack(fill=tk.X, padx=100, pady=10)

    def mostrar_sobre(self):
        about = tk.Toplevel(self.root)
        about.title("Sobre inTalent")
        about.geometry("450x400")
        msg = ("inTalent - Sistema de Gestão de Recrutamento\n\n"
               "Versão 3.0 (MVP Completo)\n\n"
               f"Usuário: {self.usuario_logado} ({self.nivel_acesso})\n\n"
               "Funcionalidades:\n"
               "- Gestão de candidatos em etapas\n"
               "- Vagas com cliente\n"
               "- Agenda com calendário colorido\n"
               "- Match Inteligente (★ Premium)\n"
               "- Dashboard Analytics\n"
               "- Backup automático e manual\n"
               "- Log de operações\n"
               "- Exportação CSV\n"
               "- Atalhos de teclado (Ctrl+N, Ctrl+E, Ctrl+F)\n"
               "- Validação de e-mail e telefone\n"
               "- Prevenção de duplicatas\n"
               "- Controle de acesso (admin/user)\n\n"
               "© 2025 - inTalent")
        ttk.Label(about, text=msg, justify=tk.LEFT).pack(padx=10, pady=10)
        ttk.Button(about, text="Fechar", command=about.destroy).pack(pady=10)

    # ================== GERENCIAMENTO DE USUÁRIOS (APENAS ADMIN) ==================
    def gerenciar_usuarios(self):
        if self.nivel_acesso != "admin":
            messagebox.showerror("Acesso negado", "Apenas administradores podem gerenciar usuários.")
            return
        win = tk.Toplevel(self.root)
        win.title("Gerenciar Usuários - inTalent")
        win.geometry("500x400")
        main = ttk.Frame(win, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        # Lista de usuários
        ttk.Label(main, text="Usuários cadastrados:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        listbox = tk.Listbox(main, height=8)
        listbox.pack(fill=tk.BOTH, expand=True, pady=5)

        def atualizar_lista():
            listbox.delete(0, tk.END)
            users = listar_usuarios()
            for user, info in users.items():
                listbox.insert(tk.END, f"{user} ({info.get('nivel', 'user')})")
        atualizar_lista()

        # Frame de cadastro
        frame_cad = ttk.LabelFrame(main, text="Criar novo usuário", padding=5)
        frame_cad.pack(fill=tk.X, pady=5)
        ttk.Label(frame_cad, text="Usuário:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        novo_user = ttk.Entry(frame_cad, width=20)
        novo_user.grid(row=0, column=1, padx=5, pady=2)
        ttk.Label(frame_cad, text="Senha:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        nova_senha = ttk.Entry(frame_cad, show="*", width=20)
        nova_senha.grid(row=1, column=1, padx=5, pady=2)
        ttk.Label(frame_cad, text="Nível:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        nivel_var = tk.StringVar(value="user")
        ttk.Radiobutton(frame_cad, text="Admin", variable=nivel_var, value="admin").grid(row=2, column=1, sticky=tk.W, padx=5)
        ttk.Radiobutton(frame_cad, text="User", variable=nivel_var, value="user").grid(row=2, column=2, sticky=tk.W, padx=5)

        def criar_usuario():
            user = novo_user.get().strip()
            senha = nova_senha.get().strip()
            nivel = nivel_var.get()
            if not user or not senha:
                messagebox.showerror("Erro", "Preencha usuário e senha")
                return
            if adicionar_usuario(user, senha, nivel):
                messagebox.showinfo("Sucesso", f"Usuário '{user}' criado com nível {nivel}")
                novo_user.delete(0, tk.END)
                nova_senha.delete(0, tk.END)
                atualizar_lista()
            else:
                messagebox.showerror("Erro", "Usuário já existe")
        ttk.Button(frame_cad, text="Criar Usuário", command=criar_usuario).grid(row=3, column=0, columnspan=3, pady=5)

        # Botão remover usuário
        def remover_selecionado():
            selecao = listbox.curselection()
            if not selecao:
                messagebox.showwarning("Aviso", "Selecione um usuário para remover")
                return
            linha = listbox.get(selecao[0])
            usuario = linha.split(" ")[0]
            if usuario == "admin":
                messagebox.showerror("Erro", "Não é possível remover o usuário admin")
                return
            if messagebox.askyesno("Confirmar", f"Remover usuário '{usuario}'?"):
                if remover_usuario(usuario):
                    messagebox.showinfo("Sucesso", f"Usuário '{usuario}' removido")
                    atualizar_lista()
                else:
                    messagebox.showerror("Erro", "Falha ao remover")
        ttk.Button(main, text="Remover Usuário Selecionado", command=remover_selecionado).pack(pady=5)
        ttk.Button(main, text="Fechar", command=win.destroy).pack(pady=5)

    def validar_email(self, email):
        return re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email) is not None

    def validar_telefone(self, telefone):
        nums = re.sub(r'\D', '', telefone)
        return len(nums) in (10, 11)

    def email_duplicado(self, email, id_atual=None):
        todas = self.pessoas_etapa1 + self.pessoas_etapa2 + self.pessoas_etapa3 + self.pessoas_recusadas
        return any(p.get("email") == email and p.get("id") != id_atual for p in todas)

    def exportar_pessoas_csv(self):
        try:
            todas = self.pessoas_etapa1 + self.pessoas_etapa2 + self.pessoas_etapa3 + self.pessoas_recusadas
            if not todas:
                messagebox.showwarning("Aviso", "Nenhum dado para exportar.")
                return
            progress = tk.Toplevel(self.root)
            progress.title("Exportando")
            ttk.Label(progress, text="Exportando pessoas...").pack(padx=20, pady=10)
            pb = ttk.Progressbar(progress, mode='indeterminate')
            pb.pack(padx=20, pady=10)
            pb.start()
            self.root.update()
            fieldnames = ['id','nome','idade','telefone','email','area','nivel','formacao','experiencia','nota_exp','nota_form','data_cadastro','favorito','curriculo']
            if any('nota_comp' in p for p in todas):
                fieldnames.append('nota_comp')
            with open("pessoas.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(todas)
            pb.stop()
            progress.destroy()
            messagebox.showinfo("Sucesso", f"Exportadas {len(todas)} pessoas para pessoas.csv")
            logging.info(f"Exportação pessoas: {len(todas)} registros")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha na exportação: {str(e)}")
            logging.error(f"Erro exportação pessoas: {traceback.format_exc()}")

    def exportar_vagas_csv(self):
        try:
            todas = self.vagas_ativas + self.vagas_finalizadas + self.vagas_arquivadas
            if not todas:
                messagebox.showwarning("Aviso", "Nenhuma vaga para exportar.")
                return
            progress = tk.Toplevel(self.root)
            progress.title("Exportando")
            ttk.Label(progress, text="Exportando vagas...").pack(padx=20, pady=10)
            pb = ttk.Progressbar(progress, mode='indeterminate')
            pb.pack(padx=20, pady=10)
            pb.start()
            self.root.update()
            fieldnames = ['id','titulo','area','cliente','nivel','pre_requisitos','pessoa_selecionada','data_finalizacao','data_arquivamento']
            with open("vagas.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(todas)
            pb.stop()
            progress.destroy()
            messagebox.showinfo("Sucesso", f"Exportadas {len(todas)} vagas para vagas.csv")
            logging.info(f"Exportação vagas: {len(todas)} registros")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha na exportação: {str(e)}")
            logging.error(f"Erro exportação vagas: {traceback.format_exc()}")

                # ================== PAINEL PESSOAS ==================
       
    def abrir_aba_pessoas(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.pessoas_frame = ttk.Frame(self.root)
        self.pessoas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        toolbar = ttk.Frame(self.pessoas_frame)
        toolbar.pack(fill=tk.X, pady=5)
        ttk.Button(toolbar, text="Voltar", command=self.criar_menu_principal).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Novo Cadastro", command=self.criar_novo_cadastro).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="Exportar CSV", command=self.exportar_pessoas_csv).pack(side=tk.RIGHT, padx=5)

        self.notebook_pessoas = ttk.Notebook(self.pessoas_frame)
        self.notebook_pessoas.pack(fill=tk.BOTH, expand=True)

        self.criar_aba_etapa1()
        self.criar_aba_etapa2()
        self.criar_aba_etapa3()
        self.criar_aba_recusados()
        self.criar_aba_favoritos()
        self.atualizar_contadores_pessoas()
        self.notebook_pessoas.select(0)

    def atualizar_contadores_pessoas(self):
        self.notebook_pessoas.tab(0, text=f"1ª Etapa ({len(self.pessoas_etapa1)})")
        self.notebook_pessoas.tab(1, text=f"2ª Etapa ({len(self.pessoas_etapa2)})")
        self.notebook_pessoas.tab(2, text=f"3ª Etapa ({len(self.pessoas_etapa3)})")
        self.notebook_pessoas.tab(3, text=f"Recusados ({len(self.pessoas_recusadas)})")
        favs = sum(1 for lista in [self.pessoas_etapa1, self.pessoas_etapa2, self.pessoas_etapa3, self.pessoas_recusadas] for p in lista if p.get("favorito"))
        self.notebook_pessoas.tab(4, text=f"Favoritos ({favs})")

    def criar_aba_etapa1(self):
        frame = ttk.Frame(self.notebook_pessoas)
        self.notebook_pessoas.add(frame, text="1ª Etapa")
        filtros_frame = ttk.Frame(frame)
        filtros_frame.pack(fill=tk.X, pady=5)
        ttk.Label(filtros_frame, text="Filtrar por área:").pack(side=tk.LEFT, padx=5)
        self.etapa1_area_var = tk.StringVar()
        self.etapa1_area_combo = ttk.Combobox(filtros_frame, textvariable=self.etapa1_area_var, width=20)
        self.etapa1_area_combo.pack(side=tk.LEFT, padx=5)
        ttk.Label(filtros_frame, text="Nota mínima:").pack(side=tk.LEFT, padx=5)
        self.etapa1_nota_var = tk.StringVar()
        self.etapa1_nota_combo = ttk.Combobox(filtros_frame, textvariable=self.etapa1_nota_var, values=["", "5", "6", "7", "8", "9"], width=5)
        self.etapa1_nota_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Aplicar", command=lambda: self.filtrar_pessoas_rapido("etapa1")).pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Limpar", command=lambda: [self.etapa1_area_var.set(""), self.etapa1_nota_var.set(""), self.filtrar_pessoas_rapido("etapa1")]).pack(side=tk.LEFT)

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT, padx=5)
        self.etapa1_search_entry = ttk.Entry(search_frame, width=30)
        self.etapa1_search_entry.pack(side=tk.LEFT, padx=5)
        self.etapa1_search_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("etapa1"))
        ttk.Label(search_frame, text="Palavras-chave:").pack(side=tk.LEFT, padx=5)
        self.etapa1_keywords_entry = ttk.Entry(search_frame, width=30)
        self.etapa1_keywords_entry.pack(side=tk.LEFT, padx=5)
        self.etapa1_keywords_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("etapa1"))

        columns = ("nome", "idade", "area", "nivel", "experiencia", "formacao", "nota_geral")
        self.etapa1_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.etapa1_tree.heading(col, text=col.capitalize(), command=lambda c=col: self.ordenar_coluna("etapa1", c))
        self.etapa1_tree.column("nome", width=150)
        self.etapa1_tree.column("idade", width=50, anchor=tk.CENTER)
        self.etapa1_tree.column("area", width=100)
        self.etapa1_tree.column("nivel", width=70, anchor=tk.CENTER)
        self.etapa1_tree.column("experiencia", width=250)
        self.etapa1_tree.column("formacao", width=200)
        self.etapa1_tree.column("nota_geral", width=80, anchor=tk.CENTER)
        self.etapa1_tree.tag_configure("favorito", background="#FFD700")

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.etapa1_tree.yview)
        self.etapa1_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.etapa1_tree.pack(fill=tk.BOTH, expand=True)

        action_frame = ttk.Frame(frame)
        action_frame.pack(fill=tk.X, pady=5)
        ttk.Button(action_frame, text="Aprovar (2ª Etapa)", command=self.mover_para_etapa2).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Recusar", command=self.recusar_pessoa_etapa1).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Excluir", command=self.excluir_pessoa_etapa1).pack(side=tk.LEFT, padx=5)

        self.etapa1_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_pessoa("etapa1"))
        self.atualizar_lista_etapa1()
        self.atualizar_combo_areas("etapa1")

    def criar_aba_etapa2(self):
        frame = ttk.Frame(self.notebook_pessoas)
        self.notebook_pessoas.add(frame, text="2ª Etapa")
        filtros_frame = ttk.Frame(frame)
        filtros_frame.pack(fill=tk.X, pady=5)
        ttk.Label(filtros_frame, text="Filtrar por área:").pack(side=tk.LEFT, padx=5)
        self.etapa2_area_var = tk.StringVar()
        self.etapa2_area_combo = ttk.Combobox(filtros_frame, textvariable=self.etapa2_area_var, width=20)
        self.etapa2_area_combo.pack(side=tk.LEFT, padx=5)
        ttk.Label(filtros_frame, text="Nota mínima:").pack(side=tk.LEFT, padx=5)
        self.etapa2_nota_var = tk.StringVar()
        self.etapa2_nota_combo = ttk.Combobox(filtros_frame, textvariable=self.etapa2_nota_var, values=["", "5", "6", "7", "8", "9"], width=5)
        self.etapa2_nota_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Aplicar", command=lambda: self.filtrar_pessoas_rapido("etapa2")).pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Limpar", command=lambda: [self.etapa2_area_var.set(""), self.etapa2_nota_var.set(""), self.filtrar_pessoas_rapido("etapa2")]).pack(side=tk.LEFT)

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT, padx=5)
        self.etapa2_search_entry = ttk.Entry(search_frame, width=30)
        self.etapa2_search_entry.pack(side=tk.LEFT, padx=5)
        self.etapa2_search_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("etapa2"))
        ttk.Label(search_frame, text="Palavras-chave:").pack(side=tk.LEFT, padx=5)
        self.etapa2_keywords_entry = ttk.Entry(search_frame, width=30)
        self.etapa2_keywords_entry.pack(side=tk.LEFT, padx=5)
        self.etapa2_keywords_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("etapa2"))

        columns = ("nome", "idade", "area", "nivel", "experiencia", "formacao", "nota_geral")
        self.etapa2_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.etapa2_tree.heading(col, text=col.capitalize(), command=lambda c=col: self.ordenar_coluna("etapa2", c))
        self.etapa2_tree.column("nome", width=150)
        self.etapa2_tree.column("idade", width=50, anchor=tk.CENTER)
        self.etapa2_tree.column("area", width=100)
        self.etapa2_tree.column("nivel", width=70, anchor=tk.CENTER)
        self.etapa2_tree.column("experiencia", width=250)
        self.etapa2_tree.column("formacao", width=200)
        self.etapa2_tree.column("nota_geral", width=80, anchor=tk.CENTER)
        self.etapa2_tree.tag_configure("favorito", background="#FFD700")

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.etapa2_tree.yview)
        self.etapa2_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.etapa2_tree.pack(fill=tk.BOTH, expand=True)

        action_frame = ttk.Frame(frame)
        action_frame.pack(fill=tk.X, pady=5)
        ttk.Button(action_frame, text="Aprovar (3ª Etapa)", command=self.mover_para_etapa3).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Voltar (1ª Etapa)", command=self.voltar_para_etapa1).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Recusar", command=self.recusar_pessoa_etapa2).pack(side=tk.LEFT, padx=5)

        self.etapa2_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_pessoa("etapa2"))
        self.atualizar_lista_etapa2()
        self.atualizar_combo_areas("etapa2")

    def criar_aba_etapa3(self):
        frame = ttk.Frame(self.notebook_pessoas)
        self.notebook_pessoas.add(frame, text="3ª Etapa")
        filtros_frame = ttk.Frame(frame)
        filtros_frame.pack(fill=tk.X, pady=5)
        ttk.Label(filtros_frame, text="Filtrar por área:").pack(side=tk.LEFT, padx=5)
        self.etapa3_area_var = tk.StringVar()
        self.etapa3_area_combo = ttk.Combobox(filtros_frame, textvariable=self.etapa3_area_var, width=20)
        self.etapa3_area_combo.pack(side=tk.LEFT, padx=5)
        ttk.Label(filtros_frame, text="Nota mínima:").pack(side=tk.LEFT, padx=5)
        self.etapa3_nota_var = tk.StringVar()
        self.etapa3_nota_combo = ttk.Combobox(filtros_frame, textvariable=self.etapa3_nota_var, values=["", "5", "6", "7", "8", "9"], width=5)
        self.etapa3_nota_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Aplicar", command=lambda: self.filtrar_pessoas_rapido("etapa3")).pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Limpar", command=lambda: [self.etapa3_area_var.set(""), self.etapa3_nota_var.set(""), self.filtrar_pessoas_rapido("etapa3")]).pack(side=tk.LEFT)

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT, padx=5)
        self.etapa3_search_entry = ttk.Entry(search_frame, width=30)
        self.etapa3_search_entry.pack(side=tk.LEFT, padx=5)
        self.etapa3_search_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("etapa3"))
        ttk.Label(search_frame, text="Palavras-chave:").pack(side=tk.LEFT, padx=5)
        self.etapa3_keywords_entry = ttk.Entry(search_frame, width=30)
        self.etapa3_keywords_entry.pack(side=tk.LEFT, padx=5)
        self.etapa3_keywords_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("etapa3"))

        columns = ("nome", "idade", "area", "nivel", "experiencia", "formacao", "nota_geral")
        self.etapa3_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.etapa3_tree.heading(col, text=col.capitalize(), command=lambda c=col: self.ordenar_coluna("etapa3", c))
        self.etapa3_tree.column("nome", width=150)
        self.etapa3_tree.column("idade", width=50, anchor=tk.CENTER)
        self.etapa3_tree.column("area", width=100)
        self.etapa3_tree.column("nivel", width=70, anchor=tk.CENTER)
        self.etapa3_tree.column("experiencia", width=250)
        self.etapa3_tree.column("formacao", width=200)
        self.etapa3_tree.column("nota_geral", width=80, anchor=tk.CENTER)
        self.etapa3_tree.tag_configure("favorito", background="#FFD700")

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.etapa3_tree.yview)
        self.etapa3_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.etapa3_tree.pack(fill=tk.BOTH, expand=True)

        action_frame = ttk.Frame(frame)
        action_frame.pack(fill=tk.X, pady=5)
        ttk.Button(action_frame, text="Voltar (2ª Etapa)", command=self.voltar_para_etapa2).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Recusar", command=self.recusar_pessoa_etapa3).pack(side=tk.LEFT, padx=5)

        self.etapa3_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_pessoa("etapa3"))
        self.atualizar_lista_etapa3()
        self.atualizar_combo_areas("etapa3")

    def criar_aba_recusados(self):
        frame = ttk.Frame(self.notebook_pessoas)
        self.notebook_pessoas.add(frame, text="Recusados")
        filtros_frame = ttk.Frame(frame)
        filtros_frame.pack(fill=tk.X, pady=5)
        ttk.Label(filtros_frame, text="Filtrar por área:").pack(side=tk.LEFT, padx=5)
        self.recusados_area_var = tk.StringVar()
        self.recusados_area_combo = ttk.Combobox(filtros_frame, textvariable=self.recusados_area_var, width=20)
        self.recusados_area_combo.pack(side=tk.LEFT, padx=5)
        ttk.Label(filtros_frame, text="Nota mínima:").pack(side=tk.LEFT, padx=5)
        self.recusados_nota_var = tk.StringVar()
        self.recusados_nota_combo = ttk.Combobox(filtros_frame, textvariable=self.recusados_nota_var, values=["", "5", "6", "7", "8", "9"], width=5)
        self.recusados_nota_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Aplicar", command=lambda: self.filtrar_pessoas_rapido("recusados")).pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Limpar", command=lambda: [self.recusados_area_var.set(""), self.recusados_nota_var.set(""), self.filtrar_pessoas_rapido("recusados")]).pack(side=tk.LEFT)

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT, padx=5)
        self.recusados_search_entry = ttk.Entry(search_frame, width=30)
        self.recusados_search_entry.pack(side=tk.LEFT, padx=5)
        self.recusados_search_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("recusados"))
        ttk.Label(search_frame, text="Palavras-chave:").pack(side=tk.LEFT, padx=5)
        self.recusados_keywords_entry = ttk.Entry(search_frame, width=30)
        self.recusados_keywords_entry.pack(side=tk.LEFT, padx=5)
        self.recusados_keywords_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("recusados"))

        columns = ("nome", "idade", "area", "nivel", "experiencia", "formacao", "nota_geral")
        self.recusados_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.recusados_tree.heading(col, text=col.capitalize(), command=lambda c=col: self.ordenar_coluna("recusados", c))
        self.recusados_tree.column("nome", width=150)
        self.recusados_tree.column("idade", width=50, anchor=tk.CENTER)
        self.recusados_tree.column("area", width=100)
        self.recusados_tree.column("nivel", width=70, anchor=tk.CENTER)
        self.recusados_tree.column("experiencia", width=250)
        self.recusados_tree.column("formacao", width=200)
        self.recusados_tree.column("nota_geral", width=80, anchor=tk.CENTER)
        self.recusados_tree.tag_configure("favorito", background="#FFD700")

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.recusados_tree.yview)
        self.recusados_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.recusados_tree.pack(fill=tk.BOTH, expand=True)

        action_frame = ttk.Frame(frame)
        action_frame.pack(fill=tk.X, pady=5)
        ttk.Button(action_frame, text="Reativar (1ª Etapa)", command=self.reativar_pessoa_recusada).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Excluir", command=self.excluir_pessoa_recusada).pack(side=tk.LEFT, padx=5)

        self.recusados_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_pessoa("recusados"))
        self.atualizar_lista_recusados()
        self.atualizar_combo_areas("recusados")

    def criar_aba_favoritos(self):
        frame = ttk.Frame(self.notebook_pessoas)
        self.notebook_pessoas.add(frame, text="Favoritos")
        filtros_frame = ttk.Frame(frame)
        filtros_frame.pack(fill=tk.X, pady=5)
        ttk.Label(filtros_frame, text="Filtrar por área:").pack(side=tk.LEFT, padx=5)
        self.favoritos_area_var = tk.StringVar()
        self.favoritos_area_combo = ttk.Combobox(filtros_frame, textvariable=self.favoritos_area_var, width=20)
        self.favoritos_area_combo.pack(side=tk.LEFT, padx=5)
        ttk.Label(filtros_frame, text="Nota mínima:").pack(side=tk.LEFT, padx=5)
        self.favoritos_nota_var = tk.StringVar()
        self.favoritos_nota_combo = ttk.Combobox(filtros_frame, textvariable=self.favoritos_nota_var, values=["", "5", "6", "7", "8", "9"], width=5)
        self.favoritos_nota_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Aplicar", command=lambda: self.filtrar_pessoas_rapido("favoritos")).pack(side=tk.LEFT, padx=5)
        ttk.Button(filtros_frame, text="Limpar", command=lambda: [self.favoritos_area_var.set(""), self.favoritos_nota_var.set(""), self.filtrar_pessoas_rapido("favoritos")]).pack(side=tk.LEFT)

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT, padx=5)
        self.favoritos_search_entry = ttk.Entry(search_frame, width=30)
        self.favoritos_search_entry.pack(side=tk.LEFT, padx=5)
        self.favoritos_search_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("favoritos"))
        ttk.Label(search_frame, text="Palavras-chave:").pack(side=tk.LEFT, padx=5)
        self.favoritos_keywords_entry = ttk.Entry(search_frame, width=30)
        self.favoritos_keywords_entry.pack(side=tk.LEFT, padx=5)
        self.favoritos_keywords_entry.bind("<KeyRelease>", lambda e: self.filtrar_pessoas("favoritos"))

        columns = ("nome", "idade", "area", "nivel", "experiencia", "formacao", "nota_geral")
        self.favoritos_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.favoritos_tree.heading(col, text=col.capitalize(), command=lambda c=col: self.ordenar_coluna("favoritos", c))
        self.favoritos_tree.column("nome", width=150)
        self.favoritos_tree.column("idade", width=50, anchor=tk.CENTER)
        self.favoritos_tree.column("area", width=100)
        self.favoritos_tree.column("nivel", width=70, anchor=tk.CENTER)
        self.favoritos_tree.column("experiencia", width=250)
        self.favoritos_tree.column("formacao", width=200)
        self.favoritos_tree.column("nota_geral", width=80, anchor=tk.CENTER)
        self.favoritos_tree.tag_configure("favorito", background="#FFD700")

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.favoritos_tree.yview)
        self.favoritos_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.favoritos_tree.pack(fill=tk.BOTH, expand=True)

        self.favoritos_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_pessoa("favoritos"))
        self.atualizar_lista_favoritos()
        self.atualizar_combo_areas("favoritos")

    def atualizar_combo_areas(self, etapa):
        areas = sorted(set(p["area"] for p in self.pessoas_etapa1 + self.pessoas_etapa2 + self.pessoas_etapa3 + self.pessoas_recusadas if p.get("area")))
        if etapa == "etapa1":
            self.etapa1_area_combo['values'] = areas
        elif etapa == "etapa2":
            self.etapa2_area_combo['values'] = areas
        elif etapa == "etapa3":
            self.etapa3_area_combo['values'] = areas
        elif etapa == "recusados":
            self.recusados_area_combo['values'] = areas
        elif etapa == "favoritos":
            self.favoritos_area_combo['values'] = areas

    def filtrar_pessoas_rapido(self, etapa):
        if etapa == "etapa1":
            area = self.etapa1_area_var.get()
            nota_min = self.etapa1_nota_var.get()
            self.filtrar_pessoas("etapa1", area_filtro=area, nota_min_filtro=nota_min)
        elif etapa == "etapa2":
            area = self.etapa2_area_var.get()
            nota_min = self.etapa2_nota_var.get()
            self.filtrar_pessoas("etapa2", area_filtro=area, nota_min_filtro=nota_min)
        elif etapa == "etapa3":
            area = self.etapa3_area_var.get()
            nota_min = self.etapa3_nota_var.get()
            self.filtrar_pessoas("etapa3", area_filtro=area, nota_min_filtro=nota_min)
        elif etapa == "recusados":
            area = self.recusados_area_var.get()
            nota_min = self.recusados_nota_var.get()
            self.filtrar_pessoas("recusados", area_filtro=area, nota_min_filtro=nota_min)
        elif etapa == "favoritos":
            area = self.favoritos_area_var.get()
            nota_min = self.favoritos_nota_var.get()
            self.filtrar_pessoas("favoritos", area_filtro=area, nota_min_filtro=nota_min)

    def filtrar_pessoas(self, etapa, area_filtro="", nota_min_filtro=""):
        if etapa == "etapa1":
            tree = self.etapa1_tree
            search_entry = self.etapa1_search_entry
            keywords_entry = self.etapa1_keywords_entry
            pessoas = self.pessoas_etapa1
        elif etapa == "etapa2":
            tree = self.etapa2_tree
            search_entry = self.etapa2_search_entry
            keywords_entry = self.etapa2_keywords_entry
            pessoas = self.pessoas_etapa2
        elif etapa == "etapa3":
            tree = self.etapa3_tree
            search_entry = self.etapa3_search_entry
            keywords_entry = self.etapa3_keywords_entry
            pessoas = self.pessoas_etapa3
        elif etapa == "recusados":
            tree = self.recusados_tree
            search_entry = self.recusados_search_entry
            keywords_entry = self.recusados_keywords_entry
            pessoas = self.pessoas_recusadas
        elif etapa == "favoritos":
            tree = self.favoritos_tree
            search_entry = self.favoritos_search_entry
            keywords_entry = self.favoritos_keywords_entry
            pessoas = [p for p in self.pessoas_etapa1 + self.pessoas_etapa2 + self.pessoas_etapa3 + self.pessoas_recusadas if p.get("favorito", False)]
        else:
            return

        termo = search_entry.get().lower()
        palavras_chave = keywords_entry.get().lower().split()

        for item in tree.get_children():
            tree.delete(item)

        for pessoa in pessoas:
            if area_filtro and pessoa.get("area") != area_filtro:
                continue
            nota_geral = (pessoa.get("nota_exp", 0) + pessoa.get("nota_form", 0) + pessoa.get("nota_comp", 0)) / (3 if "nota_comp" in pessoa else 2)
            if nota_min_filtro and nota_geral < float(nota_min_filtro):
                continue

            valores = (
                pessoa.get("nome", ""),
                pessoa.get("idade", 0),
                pessoa.get("area", ""),
                pessoa.get("nivel", ""),
                pessoa.get("experiencia", ""),
                pessoa.get("formacao", ""),
                f"{nota_geral:.1f}"
            )
            termo_match = not termo or any(termo in str(v).lower() for v in valores)
            keywords_match = True
            if palavras_chave:
                texto = (pessoa["experiencia"] + " " + pessoa["formacao"]).lower()
                keywords_match = all(k in texto for k in palavras_chave)
            if termo_match and keywords_match:
                tags = ("favorito", pessoa["id"]) if pessoa.get("favorito", False) else (pessoa["id"],)
                tree.insert("", tk.END, values=valores, tags=tags)

    def mover_para_etapa2(self):
        selecionado = self.etapa1_tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione uma pessoa.")
            return
        if not messagebox.askyesno("Confirmar", "Mover para a 2ª etapa?"):
            return
        item_id = self.etapa1_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa1 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa1.remove(pessoa)
            self.pessoas_etapa2.append(pessoa)
            self.atualizar_lista_etapa1()
            self.atualizar_lista_etapa2()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa1")
            self.atualizar_combo_areas("etapa2")
            logging.info(f"{pessoa['nome']} movido para etapa 2")

    def mover_para_etapa3(self):
        selecionado = self.etapa2_tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione uma pessoa.")
            return
        if not messagebox.askyesno("Confirmar", "Mover para a 3ª etapa?"):
            return
        item_id = self.etapa2_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa2 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa2.remove(pessoa)
            self.pessoas_etapa3.append(pessoa)
            self.atualizar_lista_etapa2()
            self.atualizar_lista_etapa3()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa2")
            self.atualizar_combo_areas("etapa3")
            logging.info(f"{pessoa['nome']} movido para etapa 3")

    def voltar_para_etapa1(self):
        selecionado = self.etapa2_tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione uma pessoa.")
            return
        if not messagebox.askyesno("Confirmar", "Voltar para a 1ª etapa?"):
            return
        item_id = self.etapa2_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa2 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa2.remove(pessoa)
            self.pessoas_etapa1.append(pessoa)
            self.atualizar_lista_etapa1()
            self.atualizar_lista_etapa2()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa1")
            self.atualizar_combo_areas("etapa2")

    def voltar_para_etapa2(self):
        selecionado = self.etapa3_tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione uma pessoa.")
            return
        if not messagebox.askyesno("Confirmar", "Voltar para a 2ª etapa?"):
            return
        item_id = self.etapa3_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa3 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa3.remove(pessoa)
            self.pessoas_etapa2.append(pessoa)
            self.atualizar_lista_etapa2()
            self.atualizar_lista_etapa3()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa2")
            self.atualizar_combo_areas("etapa3")

    def recusar_pessoa_etapa1(self):
        selecionado = self.etapa1_tree.selection()
        if not selecionado:
            return
        if not messagebox.askyesno("Confirmar", "Recusar este candidato?"):
            return
        item_id = self.etapa1_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa1 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa1.remove(pessoa)
            self.pessoas_recusadas.append(pessoa)
            self.atualizar_lista_etapa1()
            self.atualizar_lista_recusados()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa1")
            self.atualizar_combo_areas("recusados")
            logging.info(f"{pessoa['nome']} recusado")

    def recusar_pessoa_etapa2(self):
        selecionado = self.etapa2_tree.selection()
        if not selecionado:
            return
        if not messagebox.askyesno("Confirmar", "Recusar este candidato?"):
            return
        item_id = self.etapa2_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa2 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa2.remove(pessoa)
            self.pessoas_recusadas.append(pessoa)
            self.atualizar_lista_etapa2()
            self.atualizar_lista_recusados()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa2")
            self.atualizar_combo_areas("recusados")

    def recusar_pessoa_etapa3(self):
        selecionado = self.etapa3_tree.selection()
        if not selecionado:
            return
        if not messagebox.askyesno("Confirmar", "Recusar este candidato?"):
            return
        item_id = self.etapa3_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa3 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa3.remove(pessoa)
            self.pessoas_recusadas.append(pessoa)
            self.atualizar_lista_etapa3()
            self.atualizar_lista_recusados()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa3")
            self.atualizar_combo_areas("recusados")

    def reativar_pessoa_recusada(self):
        selecionado = self.recusados_tree.selection()
        if not selecionado:
            return
        if not messagebox.askyesno("Confirmar", "Reativar este candidato para a 1ª etapa?"):
            return
        item_id = self.recusados_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_recusadas if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_recusadas.remove(pessoa)
            self.pessoas_etapa1.append(pessoa)
            self.atualizar_lista_recusados()
            self.atualizar_lista_etapa1()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("recusados")
            self.atualizar_combo_areas("etapa1")
            logging.info(f"{pessoa['nome']} reativado")

    def excluir_pessoa_etapa1(self):
        selecionado = self.etapa1_tree.selection()
        if not selecionado:
            return
        if not messagebox.askyesno("Confirmar", "Excluir permanentemente?"):
            return
        item_id = self.etapa1_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_etapa1 if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_etapa1.remove(pessoa)
            self.atualizar_lista_etapa1()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("etapa1")
            logging.info(f"{pessoa['nome']} excluído")

    def excluir_pessoa_recusada(self):
        selecionado = self.recusados_tree.selection()
        if not selecionado:
            return
        if not messagebox.askyesno("Confirmar", "Excluir permanentemente?"):
            return
        item_id = self.recusados_tree.item(selecionado[0])["tags"][-1]
        pessoa = next((p for p in self.pessoas_recusadas if p["id"] == item_id), None)
        if pessoa:
            self.pessoas_recusadas.remove(pessoa)
            self.atualizar_lista_recusados()
            self.atualizar_contadores_pessoas()
            self.atualizar_combo_areas("recusados")
            logging.info(f"{pessoa['nome']} excluído de recusados")

    def atualizar_lista_etapa1(self):
        for item in self.etapa1_tree.get_children():
            self.etapa1_tree.delete(item)
        for p in self.pessoas_etapa1:
            nota = (p["nota_exp"] + p["nota_form"]) / 2
            tags = ("favorito", p["id"]) if p.get("favorito") else (p["id"],)
            self.etapa1_tree.insert("", tk.END, values=(p["nome"], p["idade"], p["area"], p.get("nivel",""), p["experiencia"], p["formacao"], f"{nota:.1f}"), tags=tags)

    def atualizar_lista_etapa2(self):
        for item in self.etapa2_tree.get_children():
            self.etapa2_tree.delete(item)
        for p in self.pessoas_etapa2:
            nota = (p["nota_exp"] + p["nota_form"] + p.get("nota_comp",0)) / 3
            tags = ("favorito", p["id"]) if p.get("favorito") else (p["id"],)
            self.etapa2_tree.insert("", tk.END, values=(p["nome"], p["idade"], p["area"], p.get("nivel",""), p["experiencia"], p["formacao"], f"{nota:.1f}"), tags=tags)

    def atualizar_lista_etapa3(self):
        for item in self.etapa3_tree.get_children():
            self.etapa3_tree.delete(item)
        for p in self.pessoas_etapa3:
            nota = (p["nota_exp"] + p["nota_form"] + p.get("nota_comp",0)) / 3
            tags = ("favorito", p["id"]) if p.get("favorito") else (p["id"],)
            self.etapa3_tree.insert("", tk.END, values=(p["nome"], p["idade"], p["area"], p.get("nivel",""), p["experiencia"], p["formacao"], f"{nota:.1f}"), tags=tags)

    def atualizar_lista_recusados(self):
        for item in self.recusados_tree.get_children():
            self.recusados_tree.delete(item)
        for p in self.pessoas_recusadas:
            nota = (p["nota_exp"] + p["nota_form"] + p.get("nota_comp",0)) / (3 if "nota_comp" in p else 2)
            tags = ("favorito", p["id"]) if p.get("favorito") else (p["id"],)
            self.recusados_tree.insert("", tk.END, values=(p["nome"], p["idade"], p["area"], p.get("nivel",""), p["experiencia"], p["formacao"], f"{nota:.1f}"), tags=tags)

    def atualizar_lista_favoritos(self):
        for item in self.favoritos_tree.get_children():
            self.favoritos_tree.delete(item)
        favoritos = [p for lista in [self.pessoas_etapa1, self.pessoas_etapa2, self.pessoas_etapa3, self.pessoas_recusadas] for p in lista if p.get("favorito")]
        for p in favoritos:
            nota = (p["nota_exp"] + p["nota_form"] + p.get("nota_comp",0)) / (3 if "nota_comp" in p else 2)
            self.favoritos_tree.insert("", tk.END, values=(p["nome"], p["idade"], p["area"], p.get("nivel",""), p["experiencia"], p["formacao"], f"{nota:.1f}"), tags=("favorito", p["id"]))

    def ordenar_coluna(self, etapa, coluna):
        if etapa == "etapa1": tree, pessoas = self.etapa1_tree, self.pessoas_etapa1
        elif etapa == "etapa2": tree, pessoas = self.etapa2_tree, self.pessoas_etapa2
        elif etapa == "etapa3": tree, pessoas = self.etapa3_tree, self.pessoas_etapa3
        elif etapa == "recusados": tree, pessoas = self.recusados_tree, self.pessoas_recusadas
        elif etapa == "favoritos": tree, pessoas = self.favoritos_tree, [p for lista in [self.pessoas_etapa1, self.pessoas_etapa2, self.pessoas_etapa3, self.pessoas_recusadas] for p in lista if p.get("favorito")]
        else: return
        if not hasattr(self, f"{etapa}_sort_dir"): setattr(self, f"{etapa}_sort_dir", {})
        direcao = getattr(self, f"{etapa}_sort_dir").get(coluna, "asc")
        nova = "desc" if direcao == "asc" else "asc"
        getattr(self, f"{etapa}_sort_dir")[coluna] = nova
        for col in tree["columns"]: tree.heading(col, text=col.capitalize())
        tree.heading(coluna, text=f"{coluna.capitalize()} {'↑' if nova=='asc' else '↓'}")
        if coluna == "idade": pessoas.sort(key=lambda p: p.get("idade",0), reverse=(nova=="desc"))
        elif coluna == "nota_geral": pessoas.sort(key=lambda p: (p.get("nota_exp",0)+p.get("nota_form",0)+p.get("nota_comp",0)) / (3 if "nota_comp" in p else 2), reverse=(nova=="desc"))
        else: pessoas.sort(key=lambda p: str(p.get(coluna,"")).lower(), reverse=(nova=="desc"))
        for item in tree.get_children(): tree.delete(item)
        for p in pessoas:
            nota = (p.get("nota_exp",0)+p.get("nota_form",0)+p.get("nota_comp",0)) / (3 if "nota_comp" in p else 2)
            valores = (p.get("nome",""), p.get("idade",0), p.get("area",""), p.get("nivel",""), p.get("experiencia",""), p.get("formacao",""), f"{nota:.1f}")
            tags = ("favorito", p["id"]) if p.get("favorito") else (p["id"],)
            tree.insert("", tk.END, values=valores, tags=tags)

    def mostrar_detalhes_pessoa(self, etapa):
        tree_map = {"etapa1": self.etapa1_tree, "etapa2": self.etapa2_tree, "etapa3": self.etapa3_tree, "recusados": self.recusados_tree, "favoritos": self.favoritos_tree}
        tree = tree_map.get(etapa)
        if not tree: return
        selecionado = tree.selection()
        if not selecionado: return
        item_id = tree.item(selecionado[0])["tags"][-1]
        todas = self.pessoas_etapa1 + self.pessoas_etapa2 + self.pessoas_etapa3 + self.pessoas_recusadas
        pessoa = next((p for p in todas if p["id"] == item_id), None)
        if not pessoa: return

        win = tk.Toplevel(self.root)
        win.title(f"Detalhes - {pessoa['nome']}")
        win.geometry("500x700")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        top = ttk.Frame(main); top.pack(fill=tk.X)
        ttk.Label(top, text=pessoa['nome'], font=('Arial',12,'bold')).pack(side=tk.LEFT)
        fav_var = tk.BooleanVar(value=pessoa.get("favorito",False))
        ttk.Checkbutton(top, text="Favorito", variable=fav_var).pack(side=tk.RIGHT)

        fields = {}
        def add_field(label, var):
            f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
            ttk.Label(f, text=label, width=15, anchor=tk.W).pack(side=tk.LEFT)
            if isinstance(var, tk.StringVar):
                e = ttk.Entry(f, textvariable=var, width=40); e.pack(side=tk.LEFT, padx=5)
            else:
                e = var
            fields[label] = e

        add_field("Nome:", tk.StringVar(value=pessoa["nome"]))
        add_field("Idade:", tk.IntVar(value=pessoa["idade"]))
        add_field("Telefone:", tk.StringVar(value=pessoa["telefone"]))
        add_field("E-mail:", tk.StringVar(value=pessoa["email"]))
        add_field("Área:", tk.StringVar(value=pessoa["area"]))
        nivel_var = tk.StringVar(value=pessoa.get("nivel",""))
        f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
        ttk.Label(f, text="Nível:", width=15).pack(side=tk.LEFT)
        for niv in ["Júnior","Pleno","Senior"]:
            ttk.Radiobutton(f, text=niv, variable=nivel_var, value=niv).pack(side=tk.LEFT)
        fields["Nível"] = nivel_var
        add_field("Formação:", tk.StringVar(value=pessoa["formacao"]))
        add_field("Experiência:", tk.StringVar(value=pessoa["experiencia"]))
        add_field("Nota Exp:", tk.IntVar(value=pessoa["nota_exp"]))
        add_field("Nota Form:", tk.IntVar(value=pessoa["nota_form"]))
        if etapa in ["etapa2","etapa3"]:
            add_field("Nota Comp:", tk.IntVar(value=pessoa.get("nota_comp",0)))
            obs_text = tk.Text(main, height=4, width=40)
            obs_text.insert(tk.END, pessoa.get("observacao",""))
            f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
            ttk.Label(f, text="Observação:", width=15).pack(side=tk.LEFT)
            obs_text.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            fields["Obs"] = obs_text

        add_field("Data Cadastro:", tk.StringVar(value=pessoa["data_cadastro"]))
        cur_var = tk.StringVar(value=pessoa["curriculo"] if pessoa["curriculo"] else "Nenhum")
        f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
        ttk.Label(f, text="Currículo:", width=15).pack(side=tk.LEFT)
        ttk.Entry(f, textvariable=cur_var, state="readonly", width=30).pack(side=tk.LEFT, padx=5)
        ttk.Button(f, text="Adicionar", command=lambda: self.adicionar_curriculo(cur_var)).pack(side=tk.LEFT, padx=2)
        ttk.Button(f, text="Abrir", command=lambda: webbrowser.open(cur_var.get()) if cur_var.get()!="Nenhum" else None).pack(side=tk.LEFT)
        fields["Currículo"] = cur_var

        def salvar():
            try:
                pessoa["nome"] = fields["Nome:"].get().strip()
                pessoa["idade"] = fields["Idade:"].get()
                pessoa["telefone"] = fields["Telefone:"].get().strip()
                email = fields["E-mail:"].get().strip()
                if not self.validar_email(email) and email:
                    raise ValueError("E-mail inválido")
                if self.email_duplicado(email, pessoa["id"]):
                    raise ValueError("E-mail já cadastrado")
                pessoa["email"] = email
                pessoa["area"] = fields["Área:"].get().strip()
                pessoa["nivel"] = fields["Nível"].get()
                pessoa["formacao"] = fields["Formação:"].get().strip()
                pessoa["experiencia"] = fields["Experiência:"].get().strip()
                pessoa["nota_exp"] = fields["Nota Exp:"].get()
                pessoa["nota_form"] = fields["Nota Form:"].get()
                pessoa["favorito"] = fav_var.get()
                pessoa["curriculo"] = fields["Currículo:"].get() if fields["Currículo:"].get() != "Nenhum" else None
                if etapa in ["etapa2","etapa3"]:
                    pessoa["nota_comp"] = fields["Nota Comp:"].get()
                    pessoa["observacao"] = fields["Obs"].get("1.0", tk.END).strip()
                self.atualizar_lista_etapa1(); self.atualizar_lista_etapa2(); self.atualizar_lista_etapa3(); self.atualizar_lista_recusados(); self.atualizar_lista_favoritos()
                self.atualizar_contadores_pessoas()
                messagebox.showinfo("Sucesso", "Dados salvos")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        btnf = ttk.Frame(main); btnf.pack(fill=tk.X, pady=10)
        ttk.Button(btnf, text="Salvar", command=salvar).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="Fechar", command=win.destroy).pack(side=tk.RIGHT)

    def adicionar_curriculo(self, var):
        arquivo = filedialog.askopenfilename(filetypes=[("PDF","*.pdf"), ("Imagem","*.png;*.jpg")])
        if arquivo: var.set(arquivo)

    def criar_novo_cadastro(self):
        win = tk.Toplevel(self.root)
        win.title("Novo Cadastro")
        win.geometry("500x700")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        campos = {}
        def add_campo(label, tipo=tk.StringVar, **kwargs):
            f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
            ttk.Label(f, text=label, width=15).pack(side=tk.LEFT)
            var = tipo()
            if label == "Nível:":
                for niv in ["Júnior","Pleno","Senior"]:
                    ttk.Radiobutton(f, text=niv, variable=var, value=niv).pack(side=tk.LEFT)
            else:
                e = ttk.Entry(f, textvariable=var, width=40); e.pack(side=tk.LEFT, padx=5)
            campos[label] = var

        add_campo("Nome:")
        add_campo("Idade:", tk.IntVar)
        add_campo("Telefone:")
        add_campo("E-mail:")
        add_campo("Área:")
        add_campo("Nível:", tk.StringVar)
        add_campo("Formação:")
        add_campo("Experiência:")
        add_campo("Nota Experiência:", tk.IntVar)
        add_campo("Nota Formação:", tk.IntVar)
        cur_var = tk.StringVar(value="Nenhum")
        f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
        ttk.Label(f, text="Currículo:", width=15).pack(side=tk.LEFT)
        ttk.Entry(f, textvariable=cur_var, state="readonly", width=30).pack(side=tk.LEFT, padx=5)
        ttk.Button(f, text="Adicionar", command=lambda: self.adicionar_curriculo(cur_var)).pack(side=tk.LEFT)
        campos["Currículo"] = cur_var

        def salvar_novo():
            try:
                nome = campos["Nome:"].get().strip()
                if not nome: raise ValueError("Nome obrigatório")
                email = campos["E-mail:"].get().strip()
                if email and not self.validar_email(email): raise ValueError("E-mail inválido")
                if email and self.email_duplicado(email): raise ValueError("E-mail já cadastrado")
                telefone = campos["Telefone:"].get().strip()
                if telefone and not self.validar_telefone(telefone): raise ValueError("Telefone inválido (10 ou 11 dígitos)")
                todos_ids = []
                for lista in [self.pessoas_etapa1, self.pessoas_etapa2, self.pessoas_etapa3, self.pessoas_recusadas]:
                    todos_ids.extend([p["id"] for p in lista])
                novo_id = max(todos_ids)+1 if todos_ids else 1
                nova = {
                    "id": novo_id,
                    "nome": nome,
                    "idade": campos["Idade:"].get(),
                    "telefone": telefone,
                    "email": email,
                    "area": campos["Área:"].get().strip(),
                    "nivel": campos["Nível:"].get(),
                    "formacao": campos["Formação:"].get().strip(),
                    "experiencia": campos["Experiência:"].get().strip(),
                    "nota_exp": campos["Nota Experiência:"].get(),
                    "nota_form": campos["Nota Formação:"].get(),
                    "curriculo": campos["Currículo"].get() if campos["Currículo"].get() != "Nenhum" else None,
                    "data_cadastro": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "favorito": False
                }
                self.pessoas_etapa1.append(nova)
                self.atualizar_lista_etapa1()
                self.atualizar_contadores_pessoas()
                self.atualizar_combo_areas("etapa1")
                messagebox.showinfo("Sucesso", "Cadastro realizado")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        btnf = ttk.Frame(main); btnf.pack(fill=tk.X, pady=10)
        ttk.Button(btnf, text="Salvar", command=salvar_novo).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="Cancelar", command=win.destroy).pack(side=tk.LEFT)

            # ================== PAINEL VAGAS ==================
    def abrir_aba_vagas(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.vagas_frame = ttk.Frame(self.root)
        self.vagas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        toolbar = ttk.Frame(self.vagas_frame)
        toolbar.pack(fill=tk.X, pady=5)
        ttk.Button(toolbar, text="Voltar", command=self.criar_menu_principal).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Nova Vaga", command=self.criar_nova_vaga).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="Exportar CSV", command=self.exportar_vagas_csv).pack(side=tk.RIGHT, padx=5)

        self.notebook_vagas = ttk.Notebook(self.vagas_frame)
        self.notebook_vagas.pack(fill=tk.BOTH, expand=True)

        self.criar_aba_vagas_ativas()
        self.criar_aba_vagas_finalizadas()
        self.criar_aba_vagas_arquivadas()
        self.atualizar_contadores_vagas()
        self.notebook_vagas.select(0)

    def atualizar_contadores_vagas(self):
        self.notebook_vagas.tab(0, text=f"Ativas ({len(self.vagas_ativas)})")
        self.notebook_vagas.tab(1, text=f"Finalizadas ({len(self.vagas_finalizadas)})")
        self.notebook_vagas.tab(2, text=f"Arquivadas ({len(self.vagas_arquivadas)})")

    def criar_aba_vagas_ativas(self):
        frame = ttk.Frame(self.notebook_vagas)
        self.notebook_vagas.add(frame, text="Ativas")
        self.vagas_tree = ttk.Treeview(frame, columns=("titulo","area","cliente","nivel","pre_requisitos","pessoa_selecionada"), show="headings", selectmode="browse")
        for col in self.vagas_tree["columns"]:
            self.vagas_tree.heading(col, text=col.capitalize())
            self.vagas_tree.column(col, width=150 if col!="pre_requisitos" else 300)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.vagas_tree.yview)
        self.vagas_tree.configure(yscroll=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.vagas_tree.pack(fill=tk.BOTH, expand=True)

        btnf = ttk.Frame(frame); btnf.pack(fill=tk.X, pady=5)
        ttk.Button(btnf, text="Detalhes/Editar", command=self.mostrar_detalhes_vaga).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="Excluir Vaga", command=self.excluir_vaga_ativa).pack(side=tk.LEFT, padx=5)

        self.vagas_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_vaga())
        self.atualizar_lista_vagas()

    def criar_aba_vagas_finalizadas(self):
        frame = ttk.Frame(self.notebook_vagas)
        self.notebook_vagas.add(frame, text="Finalizadas")
        self.vagas_finalizadas_tree = ttk.Treeview(frame, columns=("titulo","area","cliente","nivel","pessoa_selecionada","data_finalizacao"), show="headings")
        for col in self.vagas_finalizadas_tree["columns"]:
            self.vagas_finalizadas_tree.heading(col, text=col.capitalize())
            self.vagas_finalizadas_tree.column(col, width=150)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.vagas_finalizadas_tree.yview)
        self.vagas_finalizadas_tree.configure(yscroll=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.vagas_finalizadas_tree.pack(fill=tk.BOTH, expand=True)

        btnf = ttk.Frame(frame); btnf.pack(fill=tk.X, pady=5)
        ttk.Button(btnf, text="Detalhes", command=self.mostrar_detalhes_vaga_finalizada).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="Arquivar", command=self.arquivar_vaga_finalizada).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="Reativar", command=self.reativar_vaga_finalizada).pack(side=tk.LEFT, padx=5)

        self.vagas_finalizadas_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_vaga_finalizada())
        self.atualizar_lista_vagas_finalizadas()

    def criar_aba_vagas_arquivadas(self):
        frame = ttk.Frame(self.notebook_vagas)
        self.notebook_vagas.add(frame, text="Arquivadas")
        self.vagas_arquivadas_tree = ttk.Treeview(frame, columns=("titulo","area","cliente","nivel","pessoa_selecionada","data_arquivamento"), show="headings")
        for col in self.vagas_arquivadas_tree["columns"]:
            self.vagas_arquivadas_tree.heading(col, text=col.capitalize())
            self.vagas_arquivadas_tree.column(col, width=150)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.vagas_arquivadas_tree.yview)
        self.vagas_arquivadas_tree.configure(yscroll=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.vagas_arquivadas_tree.pack(fill=tk.BOTH, expand=True)

        btnf = ttk.Frame(frame); btnf.pack(fill=tk.X, pady=5)
        ttk.Button(btnf, text="Detalhes", command=self.mostrar_detalhes_vaga_arquivada).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="Desarquivar", command=self.desarquivar_vaga).pack(side=tk.LEFT, padx=5)

        self.vagas_arquivadas_tree.bind("<Double-1>", lambda e: self.mostrar_detalhes_vaga_arquivada())
        self.atualizar_lista_vagas_arquivadas()

    def atualizar_lista_vagas(self):
        for item in self.vagas_tree.get_children(): self.vagas_tree.delete(item)
        for v in self.vagas_ativas:
            self.vagas_tree.insert("", tk.END, values=(v["titulo"], v["area"], v.get("cliente",""), v.get("nivel",""), v["pre_requisitos"], v.get("pessoa_selecionada","")), tags=(v["id"],))

    def atualizar_lista_vagas_finalizadas(self):
        for item in self.vagas_finalizadas_tree.get_children(): self.vagas_finalizadas_tree.delete(item)
        for v in self.vagas_finalizadas:
            self.vagas_finalizadas_tree.insert("", tk.END, values=(v["titulo"], v["area"], v.get("cliente",""), v.get("nivel",""), v.get("pessoa_selecionada",""), v.get("data_finalizacao","")), tags=(v["id"],))

    def atualizar_lista_vagas_arquivadas(self):
        for item in self.vagas_arquivadas_tree.get_children(): self.vagas_arquivadas_tree.delete(item)
        for v in self.vagas_arquivadas:
            self.vagas_arquivadas_tree.insert("", tk.END, values=(v["titulo"], v["area"], v.get("cliente",""), v.get("nivel",""), v.get("pessoa_selecionada",""), v.get("data_arquivamento","")), tags=(v["id"],))

    def mostrar_detalhes_vaga(self):
        selecionado = self.vagas_tree.selection()
        if not selecionado:
            return
        vaga = next((v for v in self.vagas_ativas if v["id"] == self.vagas_tree.item(selecionado[0])["tags"][0]), None)
        if not vaga:
            return

        win = tk.Toplevel(self.root)
        win.title(f"Editar / Selecionar - {vaga['titulo']}")
        win.geometry("800x700")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        notebook = ttk.Notebook(main)
        notebook.pack(fill=tk.BOTH, expand=True)

        # Aba de informações da vaga (edição)
        info_frame = ttk.Frame(notebook)
        notebook.add(info_frame, text="Informações da Vaga")

        titulo_var = tk.StringVar(value=vaga["titulo"])
        area_var = tk.StringVar(value=vaga["area"])
        cliente_var = tk.StringVar(value=vaga.get("cliente", ""))
        nivel_var = tk.StringVar(value=vaga.get("nivel", ""))
        req_text = tk.Text(info_frame, height=10)
        req_text.insert(tk.END, vaga["pre_requisitos"])

        for label, var in [("Título:", titulo_var), ("Área:", area_var), ("Cliente:", cliente_var)]:
            f = ttk.Frame(info_frame); f.pack(fill=tk.X, pady=2)
            ttk.Label(f, text=label, width=12).pack(side=tk.LEFT)
            ttk.Entry(f, textvariable=var, width=50).pack(side=tk.LEFT, padx=5)
        f = ttk.Frame(info_frame); f.pack(fill=tk.X, pady=2)
        ttk.Label(f, text="Nível:", width=12).pack(side=tk.LEFT)
        for niv in ["Júnior","Pleno","Senior"]:
            ttk.Radiobutton(f, text=niv, variable=nivel_var, value=niv).pack(side=tk.LEFT)
        ttk.Label(info_frame, text="Pré-requisitos:").pack(anchor=tk.W)
        req_text.pack(fill=tk.BOTH, expand=True)

        def salvar_edicao():
            vaga["titulo"] = titulo_var.get().strip()
            vaga["area"] = area_var.get().strip()
            vaga["cliente"] = cliente_var.get().strip()
            vaga["nivel"] = nivel_var.get()
            vaga["pre_requisitos"] = req_text.get("1.0", tk.END).strip()
            self.atualizar_lista_vagas()
            self.atualizar_contadores_vagas()
            messagebox.showinfo("Sucesso", "Vaga atualizada")
            win.destroy()
        ttk.Button(info_frame, text="Salvar Alterações", command=salvar_edicao).pack(pady=5)

        # Aba de candidatos disponíveis (com match)
        candidatos_frame = ttk.Frame(notebook)
        notebook.add(candidatos_frame, text="Candidatos Disponíveis")

        columns = ("nome", "idade", "nivel", "etapa", "match", "nota_geral")
        self.candidatos_tree = ttk.Treeview(candidatos_frame, columns=columns, show="headings", selectmode="browse")
        self.candidatos_tree.heading("nome", text="Nome")
        self.candidatos_tree.heading("idade", text="Idade")
        self.candidatos_tree.heading("nivel", text="Nível")
        self.candidatos_tree.heading("etapa", text="Etapa")
        self.candidatos_tree.heading("match", text="Match %")
        self.candidatos_tree.heading("nota_geral", text="Nota Geral")

        self.candidatos_tree.column("nome", width=150)
        self.candidatos_tree.column("idade", width=50, anchor=tk.CENTER)
        self.candidatos_tree.column("nivel", width=70, anchor=tk.CENTER)
        self.candidatos_tree.column("etapa", width=80, anchor=tk.CENTER)
        self.candidatos_tree.column("match", width=80, anchor=tk.CENTER)
        self.candidatos_tree.column("nota_geral", width=80, anchor=tk.CENTER)

        scroll = ttk.Scrollbar(candidatos_frame, orient=tk.VERTICAL, command=self.candidatos_tree.yview)
        self.candidatos_tree.configure(yscroll=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.candidatos_tree.pack(fill=tk.BOTH, expand=True)

        # Listar candidatos das etapas 2 e 3 com cálculo de match
        candidatos = self.pessoas_etapa2 + self.pessoas_etapa3
        dados_candidatos = []
        for cand in candidatos:
            score, _ = self.calcular_score_candidato_vaga(cand, vaga)
            nota_geral = (cand["nota_exp"] + cand["nota_form"] + cand.get("nota_comp", 0)) / (3 if "nota_comp" in cand else 2)
            etapa = "2ª Etapa" if cand in self.pessoas_etapa2 else "3ª Etapa"
            dados_candidatos.append((cand, score, nota_geral, etapa))

        # Ordenar: primeiro os da 3ª etapa, depois por maior match
        dados_candidatos.sort(key=lambda x: (x[3] != "3ª Etapa", -x[1]))

        for cand, score, nota_geral, etapa in dados_candidatos:
            self.candidatos_tree.insert("", tk.END, values=(
                cand["nome"], cand["idade"], cand.get("nivel", ""),
                etapa, f"{score:.0f}%", f"{nota_geral:.1f}"
            ), tags=(cand["id"],))

        # Botões
        action_frame = ttk.Frame(candidatos_frame)
        action_frame.pack(fill=tk.X, pady=5)

        ttk.Button(action_frame, text="Selecionar Candidato", command=lambda: self.selecionar_candidato_vaga(vaga, win)).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Finalizar Vaga sem Selecionar", command=lambda: self.finalizar_vaga_sem_candidato(vaga, win)).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Fechar", command=win.destroy).pack(side=tk.RIGHT, padx=5)

        # Duplo clique seleciona candidato
        self.candidatos_tree.bind("<Double-1>", lambda e: self.selecionar_candidato_vaga(vaga, win))

    def finalizar_vaga_sem_candidato(self, vaga, window):
        if messagebox.askyesno("Finalizar vaga", "Nenhum candidato selecionado. Deseja finalizar a vaga mesmo assim?"):
            vaga["data_finalizacao"] = datetime.now().strftime("%d/%m/%Y")
            self.vagas_ativas.remove(vaga)
            self.vagas_finalizadas.append(vaga)
            self.atualizar_lista_vagas()
            self.atualizar_lista_vagas_finalizadas()
            self.atualizar_contadores_vagas()
            messagebox.showinfo("Sucesso", f"Vaga '{vaga['titulo']}' finalizada.")
            window.destroy()

    def selecionar_candidato_vaga(self, vaga, window):
        selecionado = self.candidatos_tree.selection()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione um candidato na lista.")
            return
        item_id = self.candidatos_tree.item(selecionado[0])["tags"][0]
        pessoa = next((p for p in self.pessoas_etapa2 + self.pessoas_etapa3 if p["id"] == item_id), None)
        if pessoa:
            vaga["pessoa_selecionada"] = f"{pessoa['nome']} - {pessoa['email']} - {pessoa['telefone']}"
            vaga["data_finalizacao"] = datetime.now().strftime("%d/%m/%Y")
            self.vagas_ativas.remove(vaga)
            self.vagas_finalizadas.append(vaga)
            self.atualizar_lista_vagas()
            self.atualizar_lista_vagas_finalizadas()
            self.atualizar_contadores_vagas()
            messagebox.showinfo("Sucesso", f"{pessoa['nome']} selecionado(a) para a vaga {vaga['titulo']}")
            window.destroy()

    def mostrar_detalhes_vaga_finalizada(self):
        sel = self.vagas_finalizadas_tree.selection()
        if not sel: return
        vaga = next((v for v in self.vagas_finalizadas if v["id"] == self.vagas_finalizadas_tree.item(sel[0])["tags"][0]), None)
        if vaga:
            messagebox.showinfo("Detalhes", f"Título: {vaga['titulo']}\nÁrea: {vaga['area']}\nCliente: {vaga.get('cliente','')}\nSelecionado: {vaga.get('pessoa_selecionada','')}\nFinalizada em: {vaga.get('data_finalizacao','')}")

    def mostrar_detalhes_vaga_arquivada(self):
        sel = self.vagas_arquivadas_tree.selection()
        if not sel: return
        vaga = next((v for v in self.vagas_arquivadas if v["id"] == self.vagas_arquivadas_tree.item(sel[0])["tags"][0]), None)
        if vaga:
            messagebox.showinfo("Detalhes", f"Título: {vaga['titulo']}\nÁrea: {vaga['area']}\nCliente: {vaga.get('cliente','')}\nSelecionado: {vaga.get('pessoa_selecionada','')}\nArquivada em: {vaga.get('data_arquivamento','')}")

    def excluir_vaga_ativa(self):
        sel = self.vagas_tree.selection()
        if not sel: return
        if not messagebox.askyesno("Confirmar", "Excluir vaga permanentemente?"): return
        vaga = next((v for v in self.vagas_ativas if v["id"] == self.vagas_tree.item(sel[0])["tags"][0]), None)
        if vaga:
            self.vagas_ativas.remove(vaga)
            self.atualizar_lista_vagas()
            self.atualizar_contadores_vagas()
            logging.info(f"Vaga '{vaga['titulo']}' excluída")

    def arquivar_vaga_finalizada(self):
        sel = self.vagas_finalizadas_tree.selection()
        if not sel: return
        if not messagebox.askyesno("Confirmar", "Arquivar esta vaga?"): return
        vaga = next((v for v in self.vagas_finalizadas if v["id"] == self.vagas_finalizadas_tree.item(sel[0])["tags"][0]), None)
        if vaga:
            vaga["data_arquivamento"] = datetime.now().strftime("%d/%m/%Y")
            self.vagas_finalizadas.remove(vaga)
            self.vagas_arquivadas.append(vaga)
            self.atualizar_lista_vagas_finalizadas()
            self.atualizar_lista_vagas_arquivadas()
            self.atualizar_contadores_vagas()

    def reativar_vaga_finalizada(self):
        sel = self.vagas_finalizadas_tree.selection()
        if not sel: return
        if not messagebox.askyesno("Confirmar", "Reativar esta vaga (para ativas)?"): return
        vaga = next((v for v in self.vagas_finalizadas if v["id"] == self.vagas_finalizadas_tree.item(sel[0])["tags"][0]), None)
        if vaga:
            vaga.pop("data_finalizacao", None)
            self.vagas_finalizadas.remove(vaga)
            self.vagas_ativas.append(vaga)
            self.atualizar_lista_vagas()
            self.atualizar_lista_vagas_finalizadas()
            self.atualizar_contadores_vagas()

    def desarquivar_vaga(self):
        sel = self.vagas_arquivadas_tree.selection()
        if not sel: return
        if not messagebox.askyesno("Confirmar", "Desarquivar e mover para ativas?"): return
        vaga = next((v for v in self.vagas_arquivadas if v["id"] == self.vagas_arquivadas_tree.item(sel[0])["tags"][0]), None)
        if vaga:
            vaga.pop("data_arquivamento", None)
            self.vagas_arquivadas.remove(vaga)
            self.vagas_ativas.append(vaga)
            self.atualizar_lista_vagas_arquivadas()
            self.atualizar_lista_vagas()
            self.atualizar_contadores_vagas()

    def criar_nova_vaga(self):
        win = tk.Toplevel(self.root)
        win.title("Nova Vaga")
        win.geometry("500x400")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        titulo_var = tk.StringVar()
        area_var = tk.StringVar()
        cliente_var = tk.StringVar()
        nivel_var = tk.StringVar(value="Júnior")
        req_text = tk.Text(main, height=10)

        for label, var in [("Título:", titulo_var), ("Área:", area_var), ("Cliente:", cliente_var)]:
            f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
            ttk.Label(f, text=label, width=12).pack(side=tk.LEFT)
            ttk.Entry(f, textvariable=var, width=50).pack(side=tk.LEFT, padx=5)
        f = ttk.Frame(main); f.pack(fill=tk.X, pady=2)
        ttk.Label(f, text="Nível:", width=12).pack(side=tk.LEFT)
        for niv in ["Júnior","Pleno","Senior"]:
            ttk.Radiobutton(f, text=niv, variable=nivel_var, value=niv).pack(side=tk.LEFT)
        ttk.Label(main, text="Pré-requisitos:").pack(anchor=tk.W)
        req_text.pack(fill=tk.BOTH, expand=True)

        def salvar():
            titulo = titulo_var.get().strip()
            area = area_var.get().strip()
            if not titulo or not area:
                messagebox.showerror("Erro", "Título e Área obrigatórios")
                return
            todos_ids = [v["id"] for lista in [self.vagas_ativas, self.vagas_finalizadas, self.vagas_arquivadas] for v in lista]
            novo_id = max(todos_ids)+1 if todos_ids else 1
            nova = {
                "id": novo_id,
                "titulo": titulo,
                "area": area,
                "cliente": cliente_var.get().strip(),
                "nivel": nivel_var.get(),
                "pre_requisitos": req_text.get("1.0", tk.END).strip(),
                "pessoa_selecionada": ""
            }
            self.vagas_ativas.append(nova)
            self.atualizar_lista_vagas()
            self.atualizar_contadores_vagas()
            messagebox.showinfo("Sucesso", "Vaga criada")
            win.destroy()
        ttk.Button(main, text="Salvar", command=salvar).pack(pady=10)

    # ================== AGENDA ==================
    def abrir_calendario(self):
        cal_win = tk.Toplevel(self.root)
        cal_win.title("Agenda")
        cal_win.geometry("800x600")
        try: cal_win.state("zoomed")
        except: pass

        main = ttk.Frame(cal_win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        top = ttk.Frame(main); top.pack(fill=tk.X)
        ttk.Button(top, text="Voltar", command=cal_win.destroy).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Agendar Entrevista", command=self.agendar_entrevista).pack(side=tk.RIGHT, padx=5)

        self.cal = Calendar(main, selectmode='day', year=datetime.now().year, month=datetime.now().month, day=datetime.now().day, date_pattern='yyyy-mm-dd')
        self.cal.pack(fill=tk.BOTH, expand=True, pady=10)
        self.atualizar_estilo_calendario()

        self.eventos_frame = ttk.Frame(main); self.eventos_frame.pack(fill=tk.BOTH, expand=True)
        self.cal.bind("<<CalendarSelected>>", self.mostrar_eventos_dia)
        self.mostrar_eventos_dia()

    def atualizar_estilo_calendario(self):
        self.cal.calevent_remove('all')
        for data_str, eventos in self.entrevistas.items():
            tem_entrevista = any('pessoa' in e and e['pessoa'] for e in eventos)
            tem_obs = any('observacao_dia' in e for e in eventos)
            try:
                data_obj = date.fromisoformat(data_str)
                if tem_entrevista:
                    self.cal.calevent_create(data_obj, 'Entrevista', 'entrevista')
                if tem_obs:
                    self.cal.calevent_create(data_obj, 'Observação', 'observacao')
            except: pass
        self.cal.tag_config('entrevista', background='lightblue')
        self.cal.tag_config('observacao', background='lightgreen')

    def mostrar_eventos_dia(self, event=None):
        for w in self.eventos_frame.winfo_children(): w.destroy()
        data = self.cal.get_date()
        eventos = self.entrevistas.get(data, [])
        entrevistas = [e for e in eventos if 'pessoa' in e]
        obs = next((e for e in eventos if 'observacao_dia' in e), None)

        if entrevistas:
            ttk.Label(self.eventos_frame, text=f"Entrevistas em {data}:", font=('Arial',10,'bold')).pack(anchor=tk.W)
            for e in entrevistas:
                f = ttk.Frame(self.eventos_frame, borderwidth=1, relief=tk.SOLID); f.pack(fill=tk.X, pady=2)
                ttk.Label(f, text=f"{e['hora']} - {e['pessoa']} ({e['vaga']})").pack(anchor=tk.W)
                if e.get('observacao'): ttk.Label(f, text=e['observacao'], font=('Arial',8)).pack(anchor=tk.W)
                ttk.Button(f, text="Remover", command=lambda ev=e, d=data: self.remover_entrevista(ev, d)).pack(side=tk.RIGHT)
        if obs:
            f = ttk.Frame(self.eventos_frame, borderwidth=1, relief=tk.SOLID); f.pack(fill=tk.X, pady=5)
            ttk.Label(f, text="Observação do dia:", font=('Arial',9,'bold')).pack(anchor=tk.W)
            ttk.Label(f, text=obs['observacao_dia']).pack(anchor=tk.W)
            ttk.Button(f, text="Editar", command=lambda: self.adicionar_observacao_dia(data)).pack(side=tk.RIGHT)
        if not entrevistas and not obs:
            ttk.Label(self.eventos_frame, text="Nenhum evento neste dia.").pack(anchor=tk.W)
        ttk.Button(self.eventos_frame, text="Adicionar/Editar Observação", command=lambda: self.adicionar_observacao_dia(data)).pack(pady=5)

    def agendar_entrevista(self):
        data = self.cal.get_date()
        win = tk.Toplevel(self.root)
        win.title("Agendar Entrevista")
        win.geometry("400x300")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(main, text=f"Data: {data}").pack()
        ttk.Label(main, text="Candidato:").pack(anchor=tk.W)
        pessoa_var = tk.StringVar()
        pessoas = [p['nome'] for p in self.pessoas_etapa2+self.pessoas_etapa3]
        ttk.Combobox(main, textvariable=pessoa_var, values=pessoas).pack(fill=tk.X)
        ttk.Label(main, text="Vaga:").pack(anchor=tk.W)
        vaga_var = tk.StringVar()
        vagas = [v['titulo'] for v in self.vagas_ativas]
        ttk.Combobox(main, textvariable=vaga_var, values=vagas).pack(fill=tk.X)
        ttk.Label(main, text="Hora (HH:MM):").pack(anchor=tk.W)
        hora_var = tk.StringVar()
        ttk.Entry(main, textvariable=hora_var).pack(fill=tk.X)
        ttk.Label(main, text="Observação:").pack(anchor=tk.W)
        obs_text = tk.Text(main, height=3); obs_text.pack(fill=tk.BOTH, expand=True)

        def salvar():
            try:
                if not pessoa_var.get() or not vaga_var.get() or not hora_var.get():
                    raise ValueError("Preencha todos os campos")
                if not re.match(r'^\d{2}:\d{2}$', hora_var.get()):
                    raise ValueError("Hora inválida")
                evento = {"pessoa": pessoa_var.get(), "vaga": vaga_var.get(), "hora": hora_var.get(), "observacao": obs_text.get("1.0", tk.END).strip()}
                self.entrevistas.setdefault(data, []).append(evento)
                self.entrevistas[data].sort(key=lambda x: x['hora'])
                self.atualizar_estilo_calendario()
                self.mostrar_eventos_dia()
                messagebox.showinfo("Sucesso", "Entrevista agendada")
                win.destroy()
            except Exception as e: messagebox.showerror("Erro", str(e))
        ttk.Button(main, text="Salvar", command=salvar).pack(pady=10)

    def remover_entrevista(self, evento, data):
        if messagebox.askyesno("Confirmar", f"Remover entrevista de {evento['pessoa']}?"):
            self.entrevistas[data].remove(evento)
            if not self.entrevistas[data]:
                del self.entrevistas[data]
            self.atualizar_estilo_calendario()
            self.mostrar_eventos_dia()

    def adicionar_observacao_dia(self, data):
        win = tk.Toplevel(self.root)
        win.title(f"Observação - {data}")
        win.geometry("400x300")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        ttk.Label(main, text=f"Observação para {data}:").pack(anchor=tk.W)
        obs_text = tk.Text(main, height=10)
        obs_text.pack(fill=tk.BOTH, expand=True)
        if data in self.entrevistas:
            for e in self.entrevistas[data]:
                if 'observacao_dia' in e:
                    obs_text.insert(tk.END, e['observacao_dia'])
                    break
        def salvar():
            obs = obs_text.get("1.0", tk.END).strip()
            if data in self.entrevistas:
                self.entrevistas[data] = [e for e in self.entrevistas[data] if 'observacao_dia' not in e]
            else:
                self.entrevistas[data] = []
            if obs:
                self.entrevistas[data].append({'observacao_dia': obs})
            if not self.entrevistas[data]:
                del self.entrevistas[data]
            self.atualizar_estilo_calendario()
            self.mostrar_eventos_dia()
            win.destroy()
        ttk.Button(main, text="Salvar", command=salvar).pack(pady=10)

    # ================== MATCH INTELIGENTE ==================
    def abrir_match_inteligente(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=5)
        ttk.Button(toolbar, text="Voltar", command=self.criar_menu_principal).pack(side=tk.LEFT, padx=5)

        ttk.Label(main_frame, text="Match Inteligente ★", font=('Arial', 16, 'bold')).pack(pady=10)

        select_frame = ttk.LabelFrame(main_frame, text="Selecione uma vaga", padding=10)
        select_frame.pack(fill=tk.X, padx=20, pady=10)

        ttk.Label(select_frame, text="Vaga ativa:").pack(side=tk.LEFT, padx=5)
        self.match_vaga_var = tk.StringVar()
        vagas_lista = [f"{v['titulo']} ({v['area']})" for v in self.vagas_ativas]
        self.match_vaga_combo = ttk.Combobox(select_frame, textvariable=self.match_vaga_var, values=vagas_lista, width=50)
        self.match_vaga_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(select_frame, text="Calcular Match", command=self.calcular_match_vaga).pack(side=tk.LEFT, padx=5)

        self.match_resultados_frame = ttk.Frame(main_frame)
        self.match_resultados_frame.pack(fill=tk.BOTH, expand=True, pady=10)

    def calcular_match_vaga(self):
        for widget in self.match_resultados_frame.winfo_children():
            widget.destroy()
        selecionado = self.match_vaga_var.get()
        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione uma vaga.")
            return
        titulo_vaga = selecionado.split(" (")[0]
        vaga = next((v for v in self.vagas_ativas if v["titulo"] == titulo_vaga), None)
        if not vaga:
            messagebox.showerror("Erro", "Vaga não encontrada.")
            return
        candidatos = self.pessoas_etapa2 + self.pessoas_etapa3
        if not candidatos:
            ttk.Label(self.match_resultados_frame, text="Nenhum candidato nas etapas 2 ou 3 para comparar.").pack()
            return
        scores = []
        for cand in candidatos:
            score, detalhes = self.calcular_score_candidato_vaga(cand, vaga)
            scores.append((cand, score, detalhes))
        scores.sort(key=lambda x: x[1], reverse=True)

        columns = ("nome", "area", "nivel", "match", "skills", "exp", "form")
        tree = ttk.Treeview(self.match_resultados_frame, columns=columns, show="headings", selectmode="browse")
        tree.heading("nome", text="Candidato")
        tree.heading("area", text="Área")
        tree.heading("nivel", text="Nível")
        tree.heading("match", text="Match %")
        tree.heading("skills", text="Skills")
        tree.heading("exp", text="Experiência")
        tree.heading("form", text="Formação")
        tree.column("nome", width=150)
        tree.column("area", width=100)
        tree.column("nivel", width=70)
        tree.column("match", width=70, anchor=tk.CENTER)
        tree.column("skills", width=80, anchor=tk.CENTER)
        tree.column("exp", width=80, anchor=tk.CENTER)
        tree.column("form", width=80, anchor=tk.CENTER)

        scroll = ttk.Scrollbar(self.match_resultados_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        tree.pack(fill=tk.BOTH, expand=True)

        for cand, score, detalhes in scores:
            tree.insert("", tk.END, values=(
                cand["nome"], cand["area"], cand.get("nivel", ""),
                f"{score:.0f}%",
                f"{detalhes['skills_pct']:.0f}%",
                f"{detalhes['exp_pct']:.0f}%",
                f"{detalhes['form_pct']:.0f}%"
            ), tags=(cand["id"],))
        tree.bind("<Double-1>", lambda e: self.mostrar_sugestoes_match(tree, vaga))
        ttk.Label(self.match_resultados_frame, text="Duplo clique em um candidato para ver sugestões de perguntas.").pack(pady=5)

    def calcular_score_candidato_vaga(self, candidato, vaga):
        import re
        requisitos = vaga["pre_requisitos"].lower()
        palavras_req = set(re.findall(r'\b[a-záéíóúãõç]{3,}\b', requisitos))
        experiencia = candidato["experiencia"].lower()
        palavras_cand = set(re.findall(r'\b[a-záéíóúãõç]{3,}\b', experiencia))
        match_skills = len(palavras_cand.intersection(palavras_req))
        total_palavras = len(palavras_req) if len(palavras_req) > 0 else 1
        skills_pct = min((match_skills / total_palavras) * 100, 100)
        exp_pct = (candidato["nota_exp"] / 10) * 100
        form_pct = (candidato["nota_form"] / 10) * 100
        score = (skills_pct * 0.5) + (exp_pct * 0.3) + (form_pct * 0.2)
        detalhes = {"skills_pct": skills_pct, "exp_pct": exp_pct, "form_pct": form_pct}
        return score, detalhes

    def mostrar_sugestoes_match(self, tree, vaga):
        selecionado = tree.selection()
        if not selecionado: return
        item_id = tree.item(selecionado[0])["tags"][0]
        candidato = next((c for c in self.pessoas_etapa2 + self.pessoas_etapa3 if c["id"] == item_id), None)
        if not candidato: return
        score, detalhes = self.calcular_score_candidato_vaga(candidato, vaga)
        win = tk.Toplevel(self.root)
        win.title(f"Sugestões - {candidato['nome']} x {vaga['titulo']}")
        win.geometry("500x400")
        main = ttk.Frame(win); main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(main, text=f"Match: {score:.0f}%", font=('Arial', 14, 'bold')).pack(pady=5)
        frame_fatores = ttk.LabelFrame(main, text="Fatores de compatibilidade", padding=10)
        frame_fatores.pack(fill=tk.X, pady=5)
        ttk.Label(frame_fatores, text=f"Compatibilidade de skills: {detalhes['skills_pct']:.0f}%").pack(anchor=tk.W)
        ttk.Label(frame_fatores, text=f"Compatibilidade de experiência: {detalhes['exp_pct']:.0f}%").pack(anchor=tk.W)
        ttk.Label(frame_fatores, text=f"Compatibilidade de formação: {detalhes['form_pct']:.0f}%").pack(anchor=tk.W)

        frame_perguntas = ttk.LabelFrame(main, text="Sugestões de perguntas para a entrevista", padding=10)
        frame_perguntas.pack(fill=tk.BOTH, expand=True, pady=5)
        perguntas = []
        if detalhes['skills_pct'] < 60:
            perguntas.append("• Quais ferramentas/tecnologias você domina que não estão listadas no seu currículo?")
            perguntas.append("• Como você se atualiza na sua área?")
        if detalhes['exp_pct'] < 60:
            perguntas.append("• Descreva um projeto desafiador que você liderou.")
            perguntas.append("• Como você lida com prazos apertados?")
        if detalhes['form_pct'] < 60:
            perguntas.append("• Você pretende fazer alguma especialização ou certificação em breve?")
        if not perguntas:
            perguntas.append("• O perfil parece excelente! Explore aspectos comportamentais: como trabalha em equipe?")
        for p in perguntas:
            ttk.Label(frame_perguntas, text=p, wraplength=450, justify=tk.LEFT).pack(anchor=tk.W, pady=2)
        ttk.Button(main, text="Fechar", command=win.destroy).pack(pady=10)

    # ================== ANALYTICS DASHBOARD ==================
    def abrir_analytics(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=5)
        ttk.Button(toolbar, text="Voltar", command=self.criar_menu_principal).pack(side=tk.LEFT, padx=5)

        ttk.Label(main_frame, text="Analytics e Relatórios", font=('Arial', 16, 'bold')).pack(pady=10)

        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        geral_frame = ttk.Frame(notebook)
        notebook.add(geral_frame, text="Métricas Gerais")
        funil_frame = ttk.Frame(notebook)
        notebook.add(funil_frame, text="Funil de Conversão")
        tempo_frame = ttk.Frame(notebook)
        notebook.add(tempo_frame, text="Tempo por Etapa")

        self.metricas_gerais(geral_frame)
        self.metricas_funil(funil_frame)
        self.metricas_tempo(tempo_frame)

    def metricas_gerais(self, parent):
        total_candidatos = len(self.pessoas_etapa1) + len(self.pessoas_etapa2) + len(self.pessoas_etapa3) + len(self.pessoas_recusadas)
        frame1 = ttk.LabelFrame(parent, text="Candidatos", padding=10)
        frame1.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(frame1, text=f"Total de candidatos cadastrados: {total_candidatos}", font=('Arial', 10)).pack(anchor=tk.W)
        ttk.Label(frame1, text=f"   • 1ª Etapa: {len(self.pessoas_etapa1)}").pack(anchor=tk.W)
        ttk.Label(frame1, text=f"   • 2ª Etapa: {len(self.pessoas_etapa2)}").pack(anchor=tk.W)
        ttk.Label(frame1, text=f"   • 3ª Etapa: {len(self.pessoas_etapa3)}").pack(anchor=tk.W)
        ttk.Label(frame1, text=f"   • Recusados: {len(self.pessoas_recusadas)}").pack(anchor=tk.W)

        total_vagas = len(self.vagas_ativas) + len(self.vagas_finalizadas) + len(self.vagas_arquivadas)
        frame2 = ttk.LabelFrame(parent, text="Vagas", padding=10)
        frame2.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(frame2, text=f"Total de vagas: {total_vagas}", font=('Arial', 10)).pack(anchor=tk.W)
        ttk.Label(frame2, text=f"   • Ativas: {len(self.vagas_ativas)}").pack(anchor=tk.W)
        ttk.Label(frame2, text=f"   • Finalizadas: {len(self.vagas_finalizadas)}").pack(anchor=tk.W)
        ttk.Label(frame2, text=f"   • Arquivadas: {len(self.vagas_arquivadas)}").pack(anchor=tk.W)

        total_que_sairam_da_etapa1 = len(self.pessoas_etapa2) + len(self.pessoas_etapa3) + len(self.pessoas_recusadas)
        if total_que_sairam_da_etapa1 > 0:
            taxa_aprov_3 = (len(self.pessoas_etapa3) / total_que_sairam_da_etapa1) * 100
            frame3 = ttk.LabelFrame(parent, text="Taxa de Aprovação", padding=10)
            frame3.pack(fill=tk.X, padx=10, pady=5)
            ttk.Label(frame3, text=f"Aprovados até a 3ª etapa: {len(self.pessoas_etapa3)} de {total_que_sairam_da_etapa1} candidatos que saíram da 1ª etapa").pack(anchor=tk.W)
            ttk.Label(frame3, text=f"Taxa: {taxa_aprov_3:.1f}%", font=('Arial', 10, 'bold')).pack(anchor=tk.W)

    def metricas_funil(self, parent):
        frame = ttk.LabelFrame(parent, text="Funil de Conversão (candidatos que passaram de etapa)", padding=10)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        q1 = len(self.pessoas_etapa1) + len(self.pessoas_etapa2) + len(self.pessoas_etapa3) + len(self.pessoas_recusadas)
        q2 = len(self.pessoas_etapa2) + len(self.pessoas_etapa3)
        q3 = len(self.pessoas_etapa3)
        if q1 == 0:
            ttk.Label(frame, text="Nenhum dado para exibir.").pack()
            return
        ttk.Label(frame, text=f"Inscrições (1ª etapa): {q1}").pack(anchor=tk.W)
        self.barra_progresso(frame, q2/q1 if q1 else 0, 200)
        ttk.Label(frame, text=f"Pré-selecionados (2ª etapa): {q2}").pack(anchor=tk.W, pady=(5,0))
        self.barra_progresso(frame, q3/q2 if q2 else 0, 200)
        ttk.Label(frame, text=f"Aprovados (3ª etapa): {q3}").pack(anchor=tk.W, pady=(5,0))
        ttk.Label(frame, text=f"\nTaxa de aprovação total: {q3/q1*100:.1f}% dos inscritos chegaram à 3ª etapa.", font=('Arial', 9, 'italic')).pack(anchor=tk.W, pady=10)

    def metricas_tempo(self, parent):
        frame = ttk.LabelFrame(parent, text="Tempo médio de permanência nas etapas (dias)", padding=10)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        from datetime import datetime
        tempos_etapa2 = []
        for p in self.pessoas_etapa2:
            if "data_cadastro" in p:
                try:
                    data_cad = datetime.strptime(p["data_cadastro"].split()[0], "%d/%m/%Y")
                    dias = (datetime.now() - data_cad).days
                    tempos_etapa2.append(dias)
                except: pass
        media_etapa2 = sum(tempos_etapa2)/len(tempos_etapa2) if tempos_etapa2 else 0
        tempos_etapa3 = []
        for p in self.pessoas_etapa3:
            if "data_cadastro" in p:
                try:
                    data_cad = datetime.strptime(p["data_cadastro"].split()[0], "%d/%m/%Y")
                    dias = (datetime.now() - data_cad).days
                    tempos_etapa3.append(dias)
                except: pass
        media_etapa3 = sum(tempos_etapa3)/len(tempos_etapa3) if tempos_etapa3 else 0
        ttk.Label(frame, text=f"Candidatos na 2ª etapa (média desde cadastro): {media_etapa2:.1f} dias").pack(anchor=tk.W)
        self.barra_progresso(frame, media_etapa2/30 if media_etapa2 else 0, 200, invert=True)
        ttk.Label(frame, text=f"Candidatos na 3ª etapa (média desde cadastro): {media_etapa3:.1f} dias").pack(anchor=tk.W, pady=(5,0))
        self.barra_progresso(frame, media_etapa3/30 if media_etapa3 else 0, 200, invert=True)
        ttk.Label(frame, text="\n*Quanto menor o tempo, mais ágil o processo.", font=('Arial', 8, 'italic')).pack(anchor=tk.W)

    def barra_progresso(self, parent, percentual, width=200, invert=False):
        if invert:
            percentual = 1 - percentual
        percentual = max(0, min(percentual, 1))
        pb = ttk.Progressbar(parent, length=width, mode='determinate', maximum=100, value=percentual*100)
        pb.pack(anchor=tk.W, pady=2)
        return pb

# ================== INICIALIZAÇÃO COM LOGIN ==================
def mostrar_login():
    criar_usuario_padrao()
    login_win = tk.Tk()
    login_win.title("Login - inTalent")
    login_win.geometry("300x200")
    login_win.resizable(False, False)

    frame = ttk.Frame(login_win, padding=20)
    frame.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frame, text="Usuário:").pack(anchor=tk.W)
    usuario_entry = ttk.Entry(frame, width=25)
    usuario_entry.pack(fill=tk.X, pady=(0,10))

    ttk.Label(frame, text="Senha:").pack(anchor=tk.W)
    senha_entry = ttk.Entry(frame, show="*", width=25)
    senha_entry.pack(fill=tk.X, pady=(0,20))

    def autenticar():
        usuario = usuario_entry.get()
        senha = senha_entry.get()
        valido, nivel = verificar_login(usuario, senha)
        if valido:
            login_win.destroy()
            root = tk.Tk()
            app = SistemaSelecao(root, usuario, nivel)
            root.mainloop()
        else:
            messagebox.showerror("Erro", "Usuário ou senha inválidos")

    ttk.Button(frame, text="Entrar", command=autenticar).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame, text="Sair", command=login_win.destroy).pack(side=tk.RIGHT, padx=5)

    login_win.mainloop()

if __name__ == "__main__":
    mostrar_login()