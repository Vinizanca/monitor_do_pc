# ======================================================================
# AREA "LIMPEZA" das Configuracoes. So e carregada quando a pessoa abre esta area.
# ======================================================================
import queue, threading
import tkinter as tk
from tkinter import messagebox

import limpeza
import tema


_apagando = threading.Lock()  # uma limpeza por vez, mesmo se a janela for fechada e reaberta


def _limpar(analise):
    if not _apagando.acquire(blocking=False):
        raise RuntimeError("Já há uma limpeza em andamento. Aguarde ela terminar.")
    try:
        return limpeza.limpar(analise)
    finally:
        _apagando.release()


# roda uma tarefa demorada fora da janela e entrega o resultado depois
def _em_segundo_plano(widget, tarefa, depois):
    saida = queue.Queue()

    def rodar():
        try:
            saida.put((tarefa(), None))
        except Exception as e:  # qualquer falha vira uma mensagem para a pessoa
            saida.put((None, str(e)))

    def esperar():
        if not widget.winfo_exists():
            return
        if saida.empty():
            widget.after(150, esperar)
            return
        depois(*saida.get())

    threading.Thread(target=rodar, daemon=True).start()
    esperar()


# monta a area; "app" e o Monitor, que fornece as pecas com as cores do tema
def montar(app, pagina):
    abas = app.pintar(tk.Frame(pagina), bg="fundo")
    abas.pack(fill="x")
    corpo = app.pintar(tk.Frame(pagina), bg="fundo")
    corpo.pack(fill="both", expand=True, pady=(10, 0))
    corpo.grid_rowconfigure(0, weight=1)
    corpo.grid_columnconfigure(0, weight=1)
    quadros = []
    for nome, parte in (("Arquivos temporários", _temporarios), ("Iniciar com o Windows", _inicializacao),
                        ("Sistema", _sistema), ("Jogo e rede", _jogo_rede)):
        quadro = app.pintar(tk.Frame(corpo), bg="fundo")
        quadro.grid(row=0, column=0, sticky="nsew")
        parte(app, quadro)
        quadros.append(quadro)
        app.botao_leve(abas, nome, quadro.tkraise).pack(side="left", padx=(0, 6))
    quadros[0].tkraise()


def _temporarios(app, quadro):
    app.texto_config(quadro, "Só arquivos com mais de 24 horas são apagados. Os que estiverem em uso ficam.",
                     "suave", 9).pack(fill="x", pady=(0, 6))
    marcados, linhas = {}, {}
    grade = app.pintar(tk.Frame(quadro), bg="fundo")  # duas colunas, para caber na janela
    grade.pack(fill="x")
    grade.grid_columnconfigure((0, 1), weight=1, uniform="coluna")
    metade = (len(limpeza.CATEGORIAS) + 1) // 2
    for n, (ident, nome, padrao, explicacao) in enumerate(limpeza.CATEGORIAS):
        celula = app.pintar(tk.Frame(grade), bg="fundo")
        celula.grid(row=n % metade, column=n // metade, sticky="nw", pady=(4, 0))
        marcados[ident] = padrao
        caixa = app.marcar(celula, nome, lambda i=ident: marcados[i],
                           lambda v, i=ident: (marcados.update({i: v}), descartar()))
        caixa.configure(wraplength=240, justify="left")
        caixa.pack(anchor="w")
        linhas[ident] = (app.texto_config(celula, explicacao, "suave", 8, wraplength=250), explicacao)
        linhas[ident][0].pack(fill="x", padx=(24, 0))

    estado = {"analise": None, "ocupado": False}
    botoes = app.pintar(tk.Frame(quadro), bg="fundo")
    botoes.pack(anchor="w", pady=(14, 6))
    aviso = app.texto_config(quadro, "Clique em Analisar para ver quanto dá para liberar.", tam=10, wraplength=540)

    # mudou a escolha: a analise anterior nao vale mais
    def descartar():
        estado["analise"] = None
        apagar.configure(state="disabled")
        for rotulo, explicacao in linhas.values():
            rotulo.configure(text=explicacao)

    def ocupar(sim, texto=""):
        estado["ocupado"] = sim
        analisar.configure(state="disabled" if sim else "normal")
        apagar.configure(state="disabled" if sim or not estado["analise"] else "normal")
        if texto:
            aviso.configure(text=texto)

    def ao_analisar():
        escolhidas = [i for i, v in marcados.items() if v]
        if estado["ocupado"] or not escolhidas:
            return
        descartar()
        ocupar(True, "Analisando...")

        def pronto(resultado, erro):
            # se a pessoa mudou as marcas durante a analise, o resultado e descartado
            if erro or escolhidas != [i for i, v in marcados.items() if v]:
                ocupar(False, erro or "A escolha mudou. Clique em Analisar de novo.")
                return
            estado["analise"] = resultado
            for ident, (_, quantos, tamanho) in resultado.items():
                texto = f"{quantos} itens, {limpeza.tamanho_legivel(tamanho)}"
                if ident == "edge" and limpeza.edge_aberto():
                    texto = "O Edge está aberto. Feche e analise de novo."
                linhas[ident][0].configure(text=texto)
            total = sum(r[2] for r in resultado.values())
            if not sum(r[1] for r in resultado.values()):
                estado["analise"] = None
                ocupar(False, "Nada para apagar.")
            else:
                ocupar(False, f"Dá para liberar até {limpeza.tamanho_legivel(total)}.")

        _em_segundo_plano(quadro, lambda: limpeza.analisar(escolhidas), pronto)

    def ao_apagar():
        analise = estado["analise"]
        if estado["ocupado"] or not analise:
            return
        texto = "Apagar os arquivos analisados? Eles não vão para a Lixeira."
        if analise.get("lixeira", ([], 0, 0))[1]:
            texto += "\n\nA Lixeira também será esvaziada."
        if not messagebox.askyesno("Limpeza", texto, parent=app.raiz, default="no"):
            return
        estado["analise"] = None
        ocupar(True, "Apagando...")

        def pronto(resultado, erro):
            descartar()
            if erro:
                ocupar(False, erro)
                return
            apagados, liberado, mantidos = resultado
            texto = f"{apagados} itens apagados, {limpeza.tamanho_legivel(liberado)} liberados."
            if mantidos:
                texto += f" {mantidos} foram mantidos (em uso ou sem permissão)."
            ocupar(False, texto)

        _em_segundo_plano(quadro, lambda: _limpar(analise), pronto)

    analisar = app.botao_leve(botoes, "Analisar", ao_analisar)
    analisar.pack(side="left", padx=(0, 8))
    apagar = app.botao_leve(botoes, "Apagar", ao_apagar)
    apagar.configure(state="disabled")
    apagar.pack(side="left")
    aviso.pack(fill="x")


def _sistema(app, quadro):
    def executar(acao, pergunta=None):
        if pergunta and not messagebox.askyesno("Limpeza do sistema", pergunta, parent=app.raiz,
                                                default="no"):
            return
        try:
            acao()
        except (OSError, AttributeError) as e:
            messagebox.showwarning("Limpeza do sistema", str(e), parent=app.raiz)

    def bloco(titulo, texto, rotulo, acao):
        app.titulo_config(quadro, titulo)
        app.texto_config(quadro, texto, "suave", 9, wraplength=520).pack(fill="x")
        app.botao_leve(quadro, rotulo, acao).pack(anchor="w", pady=(6, 10))

    bloco("Limpeza de Disco do Windows",
          "Para Windows Update, Otimização de Entrega, instalação anterior (Windows.old) e despejos de tela azul. "
          "Na janela que abrir, clique em \"Limpar arquivos do sistema\" e marque o que quiser. "
          "Sem o Windows.old, não dá para voltar à versão anterior.",
          "Abrir Limpeza de Disco", lambda: executar(limpeza.abrir_limpeza_de_disco))
    bloco("Sobras de atualizações (WinSxS)",
          "Usa o comando DISM da Microsoft. Pede administrador, demora alguns minutos e mostra o andamento.",
          "Limpar com o DISM", lambda: executar(limpeza.limpar_componentes,
                                                "Executar a limpeza de componentes do Windows agora?"))
    bloco("Limpeza profunda",
          "Apaga os downloads do Windows Update e o cache de Otimização de Entrega. Pede administrador, mostra o "
          "tamanho e só apaga se você confirmar. O Windows baixa de novo o que ainda precisar.",
          "Abrir limpeza profunda", lambda: executar(limpeza.limpeza_profunda))
    app.texto_config(quadro, "O monitor não apaga à mão Prefetch, cache de fontes, DriverStore nem os logs de "
                     "instalação: o Windows usa ou gerencia essas pastas.", "suave", 9, wraplength=520).pack(fill="x")


def _inicializacao(app, quadro):
    app.texto_config(quadro, "Desativar não apaga o programa; ele só deixa de abrir junto com o Windows.\n"
                     "Não desative antivírus nem o que você não reconhece.", "suave", 9).pack(fill="x")
    caixa = app.pintar(tk.Frame(quadro), bg="fundo")
    caixa.pack(fill="both", expand=True, pady=(6, 6))
    lista = tk.Listbox(caixa, font=(tema.FONTE, 10), bd=0, highlightthickness=0, activestyle="none",
                       exportselection=False, height=10)
    app.pintar(lista, bg="cartao", fg="texto", selectbackground="trilho", selectforeground="texto")
    rolagem = tk.Scrollbar(caixa, command=lista.yview)
    lista.configure(yscrollcommand=rolagem.set)
    rolagem.pack(side="right", fill="y")
    lista.pack(side="left", fill="both", expand=True)
    detalhe = app.texto_config(quadro, "Lendo...", "suave", 9, wraplength=540)
    detalhe.pack(fill="x")
    itens = []

    def linha(item):
        situacao = "Ativado" if item["ativo"] else "Desativado"
        extra = "" if item["editavel"] else "  (precisa de administrador)"
        return f"  {situacao}  -  {item['nome']}{extra}"

    def escolhido():
        sel = lista.curselection()
        return (sel[0], itens[sel[0]]) if sel and sel[0] < len(itens) else (None, None)

    def selecionar(_=None):
        _, item = escolhido()
        if not item:
            return
        detalhe.configure(text=item["comando"][:300])
        botao.configure(text="Desativar" if item["ativo"] else "Ativar",
                        state="normal" if item["editavel"] else "disabled")

    def alternar():
        i, item = escolhido()
        if not item:
            return
        try:
            limpeza.definir(item, not item["ativo"])
        except OSError as e:
            messagebox.showwarning("Iniciar com o Windows", str(e), parent=app.raiz)
            return
        lista.delete(i)
        lista.insert(i, linha(item))
        lista.selection_set(i)
        selecionar()

    botoes = app.pintar(tk.Frame(quadro), bg="fundo")
    botoes.pack(anchor="w", pady=(6, 0))
    botao = app.botao_leve(botoes, "Desativar", alternar)
    botao.configure(state="disabled")
    botao.pack(side="left")
    app.texto_config(botoes, "  Apps da Microsoft Store e tarefas agendadas não aparecem aqui.",
                     "suave", 8).pack(side="left")
    lista.bind("<<ListboxSelect>>", selecionar)

    def pronto(achados, erro):
        itens[:] = achados or []
        for item in itens:
            lista.insert("end", linha(item))
        detalhe.configure(text=erro or ("Selecione um programa." if itens else "Nenhum programa encontrado."))

    _em_segundo_plano(quadro, limpeza.inicializacao, pronto)


def _jogo_rede(app, quadro):
    """Compartilha o controle de Partidas e a mesma tarefa do Windows."""
    app.rede_gamer(quadro)
    app.titulo_config(quadro, "Jogos compatíveis")
    app.texto_config(quadro, "Roblox, Counter-Strike 2, Fortnite, GTA V, EA Sports FC 26, PC Fish e Rob Run.",
                     wraplength=500).pack(fill="x", pady=(0, 12))
    app.titulo_config(quadro, "Modo de Jogo do Windows")
    app.texto_config(quadro, "O Windows controla esse recurso separadamente do limite de rede.",
                     "suave", 9, wraplength=500).pack(fill="x", pady=(0, 6))

    def abrir():
        import os
        try:
            os.startfile("ms-settings:gaming-gamemode")
        except OSError:
            messagebox.showinfo("Modo de Jogo", "Abra Configurações > Jogos > Modo de Jogo no Windows.", parent=quadro)

    app.botao_leve(quadro, "Abrir Modo de Jogo do Windows", abrir).pack(anchor="w")
