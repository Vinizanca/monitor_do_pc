# ======================================================================
# ABAS INTEGRADAS: Histórico, Aparência e Configurações dentro do painel principal.
# As áreas são criadas sob demanda e reutilizadas, preservando seu estado.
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


class PaginaRolavel(tk.Frame):
    """Conteúdo Tk nativo que se adapta à área central, sem abrir uma nova janela."""
    def __init__(self, app, pai):
        super().__init__(pai, bg=tema.FUNDO)
        app.pintar(self, bg="fundo")
        self.tela = app.pintar(tk.Canvas(self, highlightthickness=0, bd=0,
                                        width=1, height=1, yscrollincrement=16), bg="fundo")
        barra = tk.Scrollbar(self, orient="vertical", command=self.tela.yview)
        app.pintar(barra, bg="trilho", activebackground="suave", troughcolor="fundo")
        barra.pack(side="right", fill="y")
        self.tela.pack(side="left", fill="both", expand=True)
        self.tela.configure(yscrollcommand=barra.set)
        self.corpo = app.pintar(tk.Frame(self.tela, padx=20, pady=12), bg="fundo")
        self.item = self.tela.create_window(0, 0, window=self.corpo, anchor="nw")
        self.tela.bind("<Configure>", self.ajustar)
        self.corpo.bind("<Configure>", self.ajustar)
        # Bindtag local: a roda rola só esta página, sem interferir nas
        # listas de programas, no Canvas principal ou em outras janelas.
        self.tag_roda = "Roda_" + str(self)
        self.bind_class(self.tag_roda, "<MouseWheel>", self.rolar)
        self.bind_class(self.tag_roda, "<Button-4>", self.rolar)
        self.bind_class(self.tag_roda, "<Button-5>", self.rolar)

    def ajustar(self, _=None):
        largura = max(1, self.tela.winfo_width())
        altura = max(self.tela.winfo_height(), self.corpo.winfo_reqheight(), 1)
        if (largura, altura) != getattr(self, "_medidas", None):
            self._medidas = largura, altura
            self.tela.itemconfigure(self.item, width=largura, height=altura)
            self.tela.configure(scrollregion=(0, 0, largura, altura))

    def vincular_roda(self, widget=None):
        widget = self if widget is None else widget
        if isinstance(widget, (tk.Listbox, tk.Text, tk.Scrollbar, tk.Scale, tk.Menu)):
            return
        tags = widget.bindtags()
        if self.tag_roda not in tags:
            widget.bindtags((self.tag_roda,) + tags)
        for filho in widget.winfo_children():
            self.vincular_roda(filho)

    def rolar(self, evento):
        num = getattr(evento, "num", None)
        delta = getattr(evento, "delta", 0)
        if num == 4 or delta > 0:
            self.tela.yview_scroll(-3, "units")
        elif num == 5 or delta < 0:
            self.tela.yview_scroll(3, "units")
        return "break"


# Parte do Monitor que monta e mantém as abas de configuração.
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
        self.painel_config = None
        self.ultima_area_config = "mostrar"
        self.area_atual = None
        self._pos_painel = None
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
        if self.painel_config is not None:
            self.pintar_config()

    # ---------- páginas embutidas ----------
    # O histórico e a aparência têm sua própria aba. As demais áreas
    # pertencem à aba Configurações, com um menu de subpáginas no conteúdo.
    def abrir_configuracoes(self, area=None):
        ident = area or self.ultima_area_config
        self.mostrar_area(ident)

    def criar_painel_config(self):
        self.pintados = []
        self.ao_pintar = []
        self.paginas, self.botoes_area = {}, {}
        self.painel_config = self.pintar(tk.Frame(self.tela, bd=0, highlightthickness=0), bg="fundo")
        self.painel_config.grid_columnconfigure(0, weight=1)
        self.painel_config.grid_rowconfigure(1, weight=1)
        self.menu = self.pintar(tk.Frame(self.painel_config, padx=12, pady=8), bg="cartao")
        self.menu.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.conteudo = self.pintar(tk.Frame(self.painel_config), bg="fundo")
        self.conteudo.grid(row=1, column=0, sticky="nsew")
        self.conteudo.grid_rowconfigure(0, weight=1)
        self.conteudo.grid_columnconfigure(0, weight=1)
        for ident, nome, _ in self.AREAS:
            if ident in ("historico", "aparencia", "limpeza"):
                continue
            b = tk.Button(self.menu, text=nome.split("  ", 1)[-1], anchor="center", relief="flat",
                          bd=0, padx=9, pady=8, cursor="hand2",
                          command=lambda i=ident: self.mostrar_area(i))
            coluna = len(self.botoes_area)
            self.menu.grid_columnconfigure(coluna, weight=1, uniform="subaba")
            b.grid(row=0, column=coluna, sticky="ew", padx=2)
            self.botoes_area[ident] = b

    def mostrar_area(self, ident):
        metodos = {i: m for i, _, m in self.AREAS}
        if ident not in metodos:
            return
        if self.painel_config is None:
            self.criar_painel_config()
        self.pagina = ident if ident in ("historico", "aparencia", "limpeza") else "config"
        if self.pagina == "config":
            self.ultima_area_config = ident
            self.menu.grid()
        else:
            self.menu.grid_remove()
        if ident not in self.paginas:
            pagina = PaginaRolavel(self, self.conteudo)
            getattr(self, metodos[ident])(pagina.corpo)
            pagina.vincular_roda()
            self.paginas[ident] = pagina
        if self.area_atual in self.paginas and self.area_atual != ident:
            self.paginas[self.area_atual].grid_remove()
        self.area_atual = ident
        pagina = self.paginas[ident]
        pagina.grid(row=0, column=0, sticky="nsew")
        pagina.ajustar()
        self.pintar_config()
        self.desenhar()

    def sincronizar_painel_config(self):
        """Mostra somente o painel ativo; o Canvas e os temas nunca saem da janela."""
        painel = getattr(self, "painel_config", None)
        if painel is None:
            return
        if self.pagina not in ("historico", "aparencia", "limpeza", "config") or self.sf < .3:
            if self._pos_painel is not None:
                painel.place_forget()
                self._pos_painel = None
            return
        x, y = self.ponto(256, 193)
        w, h = self.ponto(1382, 618)
        pos = tuple(round(v) for v in (x, y, w, h))
        # A coleta redesenha periodicamente; não reconstrua nem reposicione
        # os widgets nativos a cada leitura quando a geometria não mudou.
        if pos != self._pos_painel:
            painel.place(x=pos[0], y=pos[1], width=pos[2], height=pos[3])
            self._pos_painel = pos

    # ---------- cores ----------
    # Registra um widget para ser pintado com as cores do tema.
    def pintar(self, widget, **cores):
        self.pintados.append((widget, cores))
        widget.configure(**{p: tema.cor(c) for p, c in cores.items()})
        return widget

    # Repinta a janela de configuracoes, sem recriar nada.
    def pintar_config(self):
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
                          command=lambda x=nome: self.escolher_tema(x))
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
        self.botao_leve(pagina, "Restaurar padrão",
                        lambda: (tema.restaurar(), self.atualizar_aparencia())).pack(anchor="w", pady=(12, 4))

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
        self.marcar_opcao(pagina, "Avisar ao abrir quando houver atualização", "avisar_atualizacao").pack(anchor="w")
        self.texto_config(pagina, "Toda atualização é conferida pela assinatura e só é aplicada se você confirmar. "
                          "O botão Atualizar consulta quando você quiser.", "suave", 9, wraplength=500).pack(anchor="w")

    def area_balao(self, pagina):
        self.titulo_config(pagina, "Balão sobre o jogo")
        self.deslizante(pagina, "Opacidade (%)", "opacidade", 30, 100)
        self.deslizante(pagina, "Tamanho da letra", "tamanho", 9, 24)
        self.texto_config(pagina, "Use o botão abaixo para mostrar ou ocultar o balão sobre o jogo.", "suave", 9).pack(fill="x", pady=8)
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
        cor = colorchooser.askcolor(tema.cor(chave), parent=self.raiz, title=tema.ROTULOS[chave])[1]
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
