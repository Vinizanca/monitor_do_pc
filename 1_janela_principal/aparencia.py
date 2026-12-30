# ======================================================================
# JANELAS "CONFIGURACOES" (cores, letras e balao) e "PECAS DO COMPUTADOR".
# ======================================================================
import ctypes, os
import tkinter as tk
from tkinter import colorchooser

import tema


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


# Parte do Monitor com as janelas de configuracao e de pecas.
class JanelaAparencia:
    # Cria os botoes do topo da janela principal.
    def criar_botoes_topo(self):
        self.topo = tk.Frame(self.raiz)
        self.botao_pecas = botao(self.topo, "Peças do PC", self.abrir_pecas)
        self.botao_config = botao(self.topo, "⚙ Configurações", self.abrir_configuracoes)
        self.botao_atualizar = botao(self.topo, "Atualizar", self.procurar_atualizacao)
        for b in (self.botao_atualizar, self.botao_pecas, self.botao_config):
            b.pack(side="left", padx=3)
        self.topo.place(relx=1.0, x=-14, y=16, anchor="ne")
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
            self.montar_configuracoes()

    # Abre a janela de configuracoes (uma so).
    def abrir_configuracoes(self):
        if self.janela_config and self.janela_config.winfo_exists():
            self.janela_config.lift()
            return
        j = self.janela_config = tk.Toplevel(self.raiz)
        j.title("Configurações")
        j.resizable(False, False)
        self.montar_configuracoes()

    # (Re)cria o conteudo da janela de configuracoes com as cores atuais.
    def montar_configuracoes(self):
        j = self.janela_config
        for filho in j.winfo_children():
            filho.destroy()
        j.configure(bg=tema.FUNDO, padx=16, pady=12)
        barra_de_titulo(j)
        letra = dict(bg=tema.FUNDO, fg=tema.TEXTO, font=(tema.FONTE, 10))
        titulo = lambda pai, t: tk.Label(pai, text=t, bg=tema.FUNDO, fg=tema.TITULO,
                                         font=(tema.FONTE, 11, "bold"), anchor="w").pack(fill="x", pady=(8, 4))

        titulo(j, "Tema")
        temas = tk.Frame(j, bg=tema.FUNDO)
        temas.pack(fill="x")
        for nome, cores in tema.TEMAS.items():
            marca = "● " if nome == tema.tema_atual else ""
            botao(temas, marca + {"Escuro": "Modo escuro", "Claro": "Modo claro"}.get(nome, nome),
                  lambda n=nome: (tema.escolher(n), self.atualizar_aparencia()), bg=cores["cartao"],
                  fg=cores["titulo"], activebackground=cores["fundo"], activeforeground=cores["texto"]
                  ).pack(side="left", padx=(0, 6))

        colunas = tk.Frame(j, bg=tema.FUNDO)
        colunas.pack(fill="both")
        esquerda, direita = tk.Frame(colunas, bg=tema.FUNDO), tk.Frame(colunas, bg=tema.FUNDO)
        esquerda.pack(side="left", anchor="n", padx=(0, 28))
        direita.pack(side="left", anchor="n")

        titulo(esquerda, "Cores (clique para trocar)")
        for chave, rotulo in tema.ROTULOS.items():
            linha = tk.Frame(esquerda, bg=tema.FUNDO)
            linha.pack(fill="x", pady=1)
            amostra = tema.cor(chave)
            botao(linha, "    ", lambda c=chave: self.escolher_cor(c), bg=amostra, activebackground=amostra,
                  relief="solid", bd=1).pack(side="left")
            tk.Label(linha, text=rotulo, **letra).pack(side="left", padx=8)

        # caixa de marcar ligada a uma opcao
        def marcar(texto, valor, mudar):
            var = tk.BooleanVar(j, valor)
            tk.Checkbutton(direita, text=texto, variable=var, selectcolor=tema.CARTAO, anchor="w",
                           activebackground=tema.FUNDO, activeforeground=tema.TEXTO,
                           command=lambda: (mudar(var.get()), self.atualizar_aparencia()), **letra).pack(fill="x")

        opcao = lambda texto, chave: marcar(texto, tema.opcoes[chave], lambda v: tema.opcoes.update({chave: v}))
        titulo(direita, "Tela")
        opcao("Medidores mudam de cor com o nível de uso", "nivel")
        opcao("Mostrar gráficos", "graficos")
        opcao("Mostrar FPS e temperaturas", "sensores")
        opcao("Mostrar discos, memória de vídeo e rede", "discos")
        opcao("Mostrar programas que mais consomem", "processos")

        titulo(direita, "Tipo de letra")
        fonte = tk.StringVar(j, tema.opcoes["fonte"])
        menu = tk.OptionMenu(direita, fonte, *tema.FONTES,
                             command=lambda v: self.mudar_opcao("fonte", str(v)))
        menu.configure(bg=tema.TRILHO, fg=tema.TEXTO, activebackground=tema.TRILHO,
                       activeforeground=tema.TEXTO, relief="flat", highlightthickness=0)
        menu.pack(anchor="w")

        titulo(direita, "Balão sobre o jogo")
        for chave, nome in tema.ITENS_BALAO.items():
            def mudar(v, chave=chave):
                marcados = set(tema.opcoes["itens"]) ^ {chave}
                tema.opcoes["itens"] = [i for i in tema.ITENS_BALAO if i in marcados] or [chave]
            marcar(f"Mostrar {nome}", chave in tema.opcoes["itens"], mudar)
        for texto, chave, de, ate in (("Opacidade (%)", "opacidade", 30, 100), ("Tamanho da letra", "tamanho", 9, 24)):
            escala = tk.Scale(direita, label=texto, from_=de, to=ate, orient="horizontal", length=240,
                              highlightthickness=0, troughcolor=tema.TRILHO, **letra)
            escala.set(tema.opcoes[chave])
            escala.pack(anchor="w")
            # aplica ao soltar o mouse, para a janela nao ser recriada durante o arraste
            escala.bind("<ButtonRelease-1>", lambda e, c=chave: self.mudar_opcao(c, int(e.widget.get())))

        rodape = tk.Frame(j, bg=tema.FUNDO)
        rodape.pack(fill="x", pady=(12, 0))
        botao(rodape, "Restaurar padrão", lambda: (tema.restaurar(), self.atualizar_aparencia())).pack(side="left")
        botao(rodape, "Fechar", j.destroy).pack(side="right")

    # Guarda uma opcao e aplica.
    def mudar_opcao(self, chave, valor):
        if tema.opcoes[chave] != valor:
            tema.opcoes[chave] = valor
            # depois que o evento terminar, pois a janela sera recriada
            self.raiz.after_idle(self.atualizar_aparencia)

    # Abre a paleta de cores do Windows.
    def escolher_cor(self, chave):
        cor = colorchooser.askcolor(tema.cor(chave), parent=self.janela_config, title=tema.ROTULOS[chave])[1]
        if cor:
            tema.mudar_cor(chave, str(cor))
            self.atualizar_aparencia()

    # Janela com o modelo de cada peca e botao para copiar.
    def abrir_pecas(self):
        j = tk.Toplevel(self.raiz)
        j.title("Peças do computador")
        j.configure(bg=tema.FUNDO, padx=18, pady=14)
        j.minsize(520, 120)
        barra_de_titulo(j)
        linhas = self.pecas.lista() if self.pecas else []
        for nome, valor, detalhe in linhas or [("Peças", "Ainda lendo as informações. Feche e abra de novo.", "")]:
            tk.Label(j, text=nome, bg=tema.FUNDO, fg=tema.SUAVE, font=(tema.FONTE, 9), anchor="w").pack(fill="x")
            texto = tk.Label(j, text=valor, bg=tema.FUNDO, fg=tema.TEXTO, font=(tema.FONTE, 11), anchor="w",
                             justify="left", wraplength=560)
            texto.pack(fill="x", pady=(0, 8))
            if detalhe:
                self.abrir_no_clique(texto, valor, detalhe)

        def copiar():
            self.raiz.clipboard_clear()
            self.raiz.clipboard_append("\n".join(
                f"{n}: {v}" + (f" - modelo {m}" if m else "") for n, v, m in linhas))

        botao(j, "Copiar tudo", copiar).pack(anchor="w")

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
