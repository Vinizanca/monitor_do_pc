# ======================================================================
# JANELA "CONFIGURACOES": menu lateral com uma area para cada assunto.
# As areas sao criadas uma vez e apenas repintadas; por isso a janela nao pisca ao mudar uma opcao.
# ======================================================================
import ctypes, os, queue, threading
import tkinter as tk
from tkinter import colorchooser

import instalados
import tema
from configuracao import AQUI


# botao simples com as cores do tema
def botao(pai, texto, acao, **kw):
    opcoes = dict(bg=tema.TRILHO, fg=tema.TEXTO, activebackground=tema.TRILHO, activeforeground=tema.TEXTO,
                  relief="flat", font=(tema.FONTE, 9), padx=8, cursor="hand2")
    opcoes.update(kw)
    return tk.Button(pai, text=texto, command=acao, **opcoes)


# deixa a barra de titulo do Windows clara ou escura, conforme o fundo
def barra_de_titulo(janela):
    if os.name != "nt":
        return
    try:
        janela.update_idletasks()
        alca = ctypes.windll.user32.GetParent(janela.winfo_id())
        escuro = ctypes.c_int(tema.escura(tema.FUNDO))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(alca), 20, ctypes.byref(escuro), 4)
    except (AttributeError, OSError):
        pass  # Windows sem esse recurso


# Parte do Monitor com a janela de configuracoes.
class JanelaAparencia:
    # areas do menu lateral: (identificador, nome, metodo que monta)
    AREAS = (("aparencia", "◐  Aparência", "area_aparencia"), ("mostrar", "▦  O que mostrar", "area_mostrar"),
             ("balao", "◳  Balão", "area_balao"),
             ("alertas", "⚠  Alertas", "area_alertas"),
             ("partidas", "★  Partidas", "area_partidas"),
             ("historico", "∿  Histórico", "area_historico"), ("limpeza", "♻  Limpeza", "area_limpeza"),
             ("instalado", "☰  Instalado no PC", "area_instalado"))

    # Cria os botoes do topo da janela principal.
    def criar_botoes_topo(self):
        self.topo = tk.Frame(self.raiz)
        self.botao_pecas = botao(self.topo, "Peças do PC", lambda: self.abrir_configuracoes("instalado"))
        self.botao_config = botao(self.topo, "⚙ Configurações", self.abrir_configuracoes)
        self.botao_atualizar = botao(self.topo, "Atualizar", self.procurar_atualizacao)
        # Peças e configurações são acessíveis diretamente pelo painel.
        # Mantém os objetos existentes e o botão de atualização, inclusive seus estados.
        self.botao_atualizar.pack(side="left", padx=3)
        self.topo.place(relx=1.0, x=-14, y=5, anchor="ne")
        self.janela_config = None
        self.colorir_fixos()

    # Pinta o que nao e redesenhado no quadro principal.
    def colorir_fixos(self):
        self.raiz.configure(bg=tema.FUNDO)
        self.tela.configure(bg=tema.FUNDO)
        self.topo.configure(bg=tema.FUNDO)
        for b in (self.botao_atualizar, self.botao_pecas, self.botao_config):
            b.configure(bg=tema.TRILHO, fg=tema.TEXTO, activebackground=tema.TRILHO,
                        activeforeground=tema.TEXTO, font=(tema.FONTE, 9))
        barra_de_titulo(self.raiz)

    # Aplica as escolhas em tudo que esta aberto e salva.
    def atualizar_aparencia(self):
        tema.salvar(self.arquivo_aparencia)
        self.colorir_fixos()
        self.balao.aplicar_tema()
        self.desenhar()
        if self.janela_config and self.janela_config.winfo_exists():
            self.pintar_config()

    # ---------- janela e menu lateral ----------
    # Abre a janela (uma so) na area pedida.
    def abrir_configuracoes(self, area=None):
        if not (self.janela_config and self.janela_config.winfo_exists()):
            j = self.janela_config = tk.Toplevel(self.raiz)
            j.title("Configurações")
            j.geometry("780x640")
            j.resizable(False, False)
            self.pintados = []  # (widget, {propriedade: nome da cor})
            self.ao_pintar = []  # acertos que nao sao so trocar uma cor
            self.paginas, self.botoes_area = {}, {}
            self.area_atual = "aparencia"
            self.menu = self.pintar(tk.Frame(j, width=180), bg="cartao")
            self.menu.pack(side="left", fill="y")
            self.menu.pack_propagate(False)
            self.conteudo = self.pintar(tk.Frame(j), bg="fundo")
            self.conteudo.pack(side="left", fill="both", expand=True)
            self.conteudo.grid_rowconfigure(0, weight=1)
            self.conteudo.grid_columnconfigure(0, weight=1)
            for ident, nome, _ in self.AREAS:
                b = tk.Button(self.menu, text=nome, anchor="w", relief="flat", bd=0, padx=14, pady=8,
                              cursor="hand2", command=lambda i=ident: self.mostrar_area(i))
                b.pack(fill="x", pady=1)
                self.botoes_area[ident] = b
            self.botao_leve(self.menu, "Restaurar padrão",
                            lambda: (tema.restaurar(), self.atualizar_aparencia())).pack(side="bottom", pady=12)
        self.janela_config.lift()
        self.mostrar_area(area or self.area_atual)

    # Traz uma area para a frente, criando-a na primeira vez.
    def mostrar_area(self, ident):
        self.area_atual = ident
        if ident not in self.paginas:
            pagina = self.pintar(tk.Frame(self.conteudo, padx=20, pady=14), bg="fundo")
            getattr(self, dict((i, m) for i, _, m in self.AREAS)[ident])(pagina)
            pagina.grid(row=0, column=0, sticky="nsew")
            self.paginas[ident] = pagina
        self.paginas[ident].tkraise()
        self.pintar_config()

    # ---------- cores ----------
    # Registra um widget para ser pintado com as cores do tema.
    def pintar(self, widget, **cores):
        self.pintados.append((widget, cores))
        widget.configure(**{p: tema.cor(c) for p, c in cores.items()})
        return widget

    # Repinta a janela de configuracoes, sem recriar nada.
    def pintar_config(self):
        self.janela_config.configure(bg=tema.FUNDO)
        barra_de_titulo(self.janela_config)
        for widget, cores in self.pintados:
            widget.configure(**{p: tema.cor(c) for p, c in cores.items()})
        for ident, b in self.botoes_area.items():
            fundo = tema.TRILHO if ident == self.area_atual else tema.CARTAO
            b.configure(bg=fundo, activebackground=tema.TRILHO, fg=tema.TEXTO, activeforeground=tema.TEXTO,
                        font=(tema.FONTE, 10, "bold" if ident == self.area_atual else "normal"))
        for acerto in self.ao_pintar:
            acerto()

    # ---------- pecas reutilizadas ----------
    def texto_config(self, pai, texto, cor="texto", tam=10, negrito=False, **kw):
        rotulo = tk.Label(pai, text=texto, anchor="w", justify="left",
                          font=(tema.FONTE, tam, "bold" if negrito else "normal"), **kw)
        return self.pintar(rotulo, bg="fundo", fg=cor)

    def titulo_config(self, pai, texto):
        self.texto_config(pai, texto, "titulo", 12, True).pack(fill="x", pady=(6, 6))

    def botao_leve(self, pai, texto, acao):
        b = tk.Button(pai, text=texto, command=acao, relief="flat", padx=10, cursor="hand2", font=(tema.FONTE, 9))
        return self.pintar(b, bg="trilho", fg="texto", activebackground="trilho", activeforeground="texto")

    # Caixa de marcar ligada a uma opcao; "ler" diz o estado e "mudar" grava.
    def marcar(self, pai, texto, ler, mudar):
        var = tk.BooleanVar(pai, ler())
        caixa = tk.Checkbutton(pai, text=texto, variable=var, anchor="w", font=(tema.FONTE, 10),
                               highlightthickness=0, bd=0,
                               command=lambda: (mudar(var.get()), self.atualizar_aparencia()))
        self.pintar(caixa, bg="fundo", fg="texto", activebackground="fundo", activeforeground="texto",
                    selectcolor="cartao")
        self.ao_pintar.append(lambda: var.set(ler()))
        return caixa

    def marcar_opcao(self, pai, texto, chave):
        return self.marcar(pai, texto, lambda: tema.opcoes[chave], lambda v: tema.opcoes.update({chave: v}))

    # Barra deslizante; aplica ao soltar o mouse.
    def deslizante(self, pai, texto, chave, de, ate):
        escala = tk.Scale(pai, label=texto, from_=de, to=ate, orient="horizontal", length=300,
                          highlightthickness=0, font=(tema.FONTE, 10), bd=0)
        self.pintar(escala, bg="fundo", fg="texto", troughcolor="trilho", activebackground="suave")
        escala.set(tema.opcoes[chave])
        escala.bind("<ButtonRelease-1>", lambda e: self.mudar_opcao(chave, int(escala.get())))
        self.ao_pintar.append(lambda: escala.set(tema.opcoes[chave]))
        escala.pack(anchor="w", pady=4)

    # Guarda uma opcao e aplica.
    def mudar_opcao(self, chave, valor):
        if tema.opcoes[chave] != valor:
            tema.opcoes[chave] = valor
            self.atualizar_aparencia()

    # ---------- areas ----------
    def area_aparencia(self, pagina):
        self.titulo_config(pagina, "Tema")
        temas = self.pintar(tk.Frame(pagina), bg="fundo")
        temas.pack(fill="x")
        nomes = {"Escuro": "Modo escuro", "Claro": "Modo claro"}
        for n, (nome, cores) in enumerate(tema.TEMAS.items()):
            b = tk.Button(temas, relief="flat", cursor="hand2", width=14, bg=cores["cartao"], fg=cores["titulo"],
                          activebackground=cores["fundo"], activeforeground=cores["texto"],
                          command=lambda x=nome: (tema.escolher(x), self.atualizar_aparencia()))
            b.grid(row=n // 3, column=n % 3, padx=(0, 6), pady=(0, 6))
            self.ao_pintar.append(lambda b=b, x=nome: b.configure(
                text=("● " if x == tema.tema_atual else "") + nomes.get(x, x), font=(tema.FONTE, 9)))

        self.titulo_config(pagina, "Cores (clique no quadrado para trocar)")
        grade = self.pintar(tk.Frame(pagina), bg="fundo")
        grade.pack(fill="x")
        metade = (len(tema.ROTULOS) + 1) // 2
        for n, (chave, rotulo) in enumerate(tema.ROTULOS.items()):
            linha = self.pintar(tk.Frame(grade), bg="fundo")
            linha.grid(row=n % metade, column=n // metade, sticky="w", padx=(0, 24), pady=1)
            amostra = tk.Button(linha, text="    ", relief="solid", bd=1, cursor="hand2",
                                command=lambda c=chave: self.escolher_cor(c))
            self.pintar(amostra, bg=chave, activebackground=chave).pack(side="left")
            self.texto_config(linha, rotulo).pack(side="left", padx=8)

        self.titulo_config(pagina, "Tipo de letra")
        fonte = tk.StringVar(pagina, tema.opcoes["fonte"])
        menu = tk.OptionMenu(pagina, fonte, *tema.FONTES, command=lambda v: self.mudar_opcao("fonte", str(v)))
        menu.configure(relief="flat", highlightthickness=0)
        self.pintar(menu, bg="trilho", fg="texto", activebackground="trilho", activeforeground="texto")
        self.ao_pintar.append(lambda: fonte.set(tema.opcoes["fonte"]))
        menu.pack(anchor="w")
        self.marcar_opcao(pagina, "Medidores mudam de cor com o nível de uso", "nivel").pack(anchor="w", pady=(8, 0))
        self.marcar_opcao(pagina, "Mostrar gráficos nos quadros", "graficos").pack(anchor="w")

    def area_mostrar(self, pagina):
        self.titulo_config(pagina, "O que aparece no monitor e no balão")
        grade = self.pintar(tk.Frame(pagina), bg="fundo")
        grade.pack(fill="x")
        for coluna, nome in enumerate(("Medidor", "No monitor", "No balão")):
            self.texto_config(grade, nome, "suave", 9, True).grid(row=0, column=coluna, sticky="w", padx=(0, 36))
        for linha, (ident, (nome, no_monitor, no_balao)) in enumerate(tema.ITENS.items(), 1):
            self.texto_config(grade, nome).grid(row=linha, column=0, sticky="w", padx=(0, 36), pady=3)
            for coluna, (onde, existe) in enumerate((("monitor", no_monitor), ("balao", no_balao)), 1):
                if existe:
                    self.marcar(grade, "", lambda o=onde, i=ident: tema.visivel(o, i),
                                lambda v, o=onde, i=ident: tema.mostrar_item(o, i, v)
                                ).grid(row=linha, column=coluna, sticky="w")
                else:
                    self.texto_config(grade, "—", "suave").grid(row=linha, column=coluna, sticky="w")

        self.titulo_config(pagina, "Atualizações")
        self.marcar_opcao(pagina, "Avisar ao abrir quando houver versão nova (consulta o GitHub)",
                          "avisar_atualizacao").pack(anchor="w")

    def area_balao(self, pagina):
        self.titulo_config(pagina, "Balão sobre o jogo")
        self.deslizante(pagina, "Opacidade (%)", "opacidade", 30, 100)
        self.deslizante(pagina, "Tamanho da letra", "tamanho", 9, 24)
        self.texto_config(pagina, "Use os botões no rodapé do monitor para mostrar o balão,\n"
                          "escolher a tecla de atalho e o canto da tela.", "suave", 9).pack(fill="x", pady=8)
        self.botao_leve(pagina, "Mostrar ou ocultar o balão", lambda: self.balao.alternar()).pack(anchor="w")

    # importado so aqui: enquanto a area nao e aberta, a limpeza nao ocupa memoria
    def area_limpeza(self, pagina):
        import janela_limpeza
        janela_limpeza.montar(self, pagina)

    def area_instalado(self, pagina):
        abas = self.pintar(tk.Frame(pagina), bg="fundo")
        abas.pack(fill="x")
        corpo = self.pintar(tk.Frame(pagina), bg="fundo")
        corpo.pack(fill="both", expand=True, pady=(10, 0))
        corpo.grid_rowconfigure(0, weight=1)
        corpo.grid_columnconfigure(0, weight=1)
        quadros = []
        for nome, montar in (("Peças", self.parte_pecas), ("Componentes do monitor", self.parte_componentes),
                             ("Programas do PC", self.parte_programas)):
            quadro = self.pintar(tk.Frame(corpo), bg="fundo")
            quadro.grid(row=0, column=0, sticky="nsew")
            montar(quadro)
            quadros.append(quadro)
            self.botao_leve(abas, nome, quadro.tkraise).pack(side="left", padx=(0, 6))
        quadros[0].tkraise()

    def parte_pecas(self, quadro):
        linhas = self.pecas.lista() if self.pecas else []
        for nome, valor, detalhe in linhas or [("Peças", "Não foi possível identificar.", "")]:
            self.texto_config(quadro, nome, "suave", 9).pack(fill="x")
            texto = self.texto_config(quadro, valor, tam=11, wraplength=540)
            texto.pack(fill="x", pady=(0, 7))
            if detalhe:
                self.abrir_no_clique(texto, valor, detalhe)

        def copiar():
            self.raiz.clipboard_clear()
            self.raiz.clipboard_append("\n".join(
                f"{n}: {v}" + (f" - modelo {m}" if m else "") for n, v, m in linhas))

        self.botao_leve(quadro, "Copiar tudo", copiar).pack(anchor="w")

    def parte_componentes(self, quadro):
        for nome, situacao in instalados.componentes(AQUI):
            self.texto_config(quadro, nome, "suave", 9).pack(fill="x")
            self.texto_config(quadro, situacao, tam=11).pack(fill="x", pady=(0, 7))

    # A lista de programas e lida em segundo plano.
    def parte_programas(self, quadro):
        aviso = self.texto_config(quadro, "Lendo os programas instalados...", "suave", 9)
        aviso.pack(fill="x")
        caixa = self.pintar(tk.Frame(quadro), bg="fundo")
        caixa.pack(fill="both", expand=True, pady=(6, 0))
        lista = tk.Listbox(caixa, font=(tema.FONTE, 10), bd=0, highlightthickness=0, activestyle="none")
        self.pintar(lista, bg="cartao", fg="texto", selectbackground="trilho", selectforeground="texto")
        rolagem = tk.Scrollbar(caixa, command=lista.yview)
        lista.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        lista.pack(side="left", fill="both", expand=True)
        saida = queue.Queue()
        threading.Thread(target=lambda: saida.put(instalados.programas()), daemon=True).start()

        def pronto():
            if not lista.winfo_exists():
                return
            if saida.empty():
                lista.after(150, pronto)
                return
            achados = saida.get()
            aviso.configure(text=f"{len(achados)} programas instalados")
            for nome, versao in achados:
                lista.insert("end", f"  {nome}" + (f"   ({versao})" if versao else ""))

        pronto()

    # Abre a paleta de cores do Windows.
    def escolher_cor(self, chave):
        cor = colorchooser.askcolor(tema.cor(chave), parent=self.janela_config, title=tema.ROTULOS[chave])[1]
        if cor:
            tema.mudar_cor(chave, str(cor))
            self.atualizar_aparencia()

    # Faz a linha mostrar ou esconder o codigo do modelo quando clicada.
    def abrir_no_clique(self, rotulo, valor, detalhe):
        aberto = [False]

        def mostrar():
            rotulo.configure(text=f"▼ {valor}\n     Modelo: {detalhe}" if aberto[0] else f"▶ {valor}")

        def clicar(_):
            aberto[0] = not aberto[0]
            mostrar()

        rotulo.configure(cursor="hand2")
        rotulo.bind("<Button-1>", clicar)
        mostrar()
