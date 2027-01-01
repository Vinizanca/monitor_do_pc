# ======================================================================
# BALAO FLUTUANTE: mostra FPS, temperaturas e uso por cima do jogo, com tecla de atalho.
# ======================================================================
"""Balao flutuante com FPS, temperaturas e uso, acionado por uma tecla global.
Usa apenas uma janela comum do Windows: nada e injetado no jogo."""
import collections, ctypes, json, math, os, queue, threading
import tkinter as tk
from tkinter import font as tkfont

import tema

CANTOS = ["superior esquerdo", "superior direito", "inferior direito", "inferior esquerdo"]
PADRAO = {"vk": 0x77, "mods": 2, "tecla": "Ctrl+F8", "canto": 0}  # mods: Alt=1 Ctrl=2 Shift=4
WINDOWS = os.name == "nt"


# Le a tecla e o canto salvos.
def carregar(arquivo):
    config = dict(PADRAO)
    try:
        with open(arquivo, encoding="utf-8") as f:
            salvo = json.load(f)
        if all(isinstance(salvo.get(k), type(v)) for k, v in PADRAO.items()):
            config.update({k: salvo[k] for k in PADRAO})
    except (OSError, ValueError, AttributeError):
        pass
    return config


# Monta o nome do atalho, como Ctrl+F8.
def nome_tecla(mods, keysym):
    partes = [n for bit, n in ((2, "Ctrl"), (1, "Alt"), (4, "Shift")) if mods & bit]
    return "+".join(partes + [keysym.upper() if len(keysym) == 1 else keysym])


# Monta o texto do balao.
def linhas(d):
    """Texto do balao, sempre com a leitura mais recente (sem a animacao da janela)."""
    n = lambda k, s: "--" if d.get(k) is None else f"{d[k]:.0f}{s}"
    ver = lambda item: tema.visivel("balao", item)
    saida = []
    if ver("fps") or ver("fps1"):
        partes = [n("fps", "")] if ver("fps") else []
        if ver("fps1"):
            partes.append(f"(mín {n('fps_1', '')})")
        saida.append(("FPS", "  ".join(partes)))
    for nome, uso, temp in (("CPU", "cpu", "temp_cpu"), ("GPU", "gpu", "temp_gpu")):
        partes = ([f"{n(uso, '%'):>4}"] if ver(uso) else []) + ([f"{n(temp, ' °C'):>6}"] if ver(temp) else [])
        if partes:
            saida.append((nome, "  ".join(partes)))
        peca = uso
        extra = tema.texto_extra(d, peca) if ver("extra_" + peca) else ""
        if extra:
            saida.append(("   " if partes else nome, extra))
    if ver("ram"):
        saida.append(("RAM", f"{n('ram', '%'):>4}"))
    if ver("ping"):
        saida.append(("PING", "--" if d.get("ping") is None else f"{d['ping']:.0f} ms"))
    if ver("rede"):
        numero = lambda k: "--" if d.get(k) is None else f"{d[k]:.1f}"
        saida.append(("VRAM", f"{numero('vram')} GB"))
        saida.append(("REDE", f"↓{numero('down')} ↑{numero('up')} MB/s"))
    return saida or [("Balão", "vazio")]


def modelo_modular(d):
    """Dados por célula, sem substituir leituras ausentes por zero."""
    ver = lambda item: tema.visivel("balao", item)
    def numero(chave, unidade=""):
        valor = d.get(chave)
        return "--" if not isinstance(valor, (int, float)) or not math.isfinite(valor) else f"{valor:.0f}{unidade}"
    fps = (numero("fps") if ver("fps") else None,
           f"(mín {numero('fps_1')})" if ver("fps1") else None)
    linhas_grade, extras = [], []
    video = []
    for nome, uso, temp in (("CPU", "cpu", "temp_cpu"), ("GPU", "gpu", "temp_gpu")):
        valor = numero(uso, "%") if ver(uso) else ""
        temperatura = numero(temp, "°C") if ver(temp) else ""
        if valor or temperatura:
            video.append((nome, valor or temperatura, temperatura if valor else ""))
        extra = tema.texto_extra(d, uso) if ver("extra_" + uso) else ""
        if extra:
            extras.append((nome, extra))
    if video:
        linhas_grade.append(video)
    outros = []
    if ver("ram"):
        outros.append(("RAM", numero("ram", "%"), ""))
    if ver("ping"):
        outros.append(("PING", numero("ping", " ms"), ""))
    if outros:
        linhas_grade.append(outros)
    if ver("rede"):
        def decimal(chave):
            valor = d.get(chave)
            return "--" if not isinstance(valor, (int, float)) or not math.isfinite(valor) else f"{valor:.1f}"
        linhas_grade.append([("VRAM", f"{decimal('vram')} GB", "")])
        extras.append(("REDE", f"↓{decimal('down')} ↑{decimal('up')} MB/s"))
    return fps, linhas_grade, extras


def amostra_fps(valor):
    return valor if isinstance(valor, (int, float)) and math.isfinite(valor) and valor >= 0 else None


# Tecla global registrada no Windows.
class Atalho:
    """Tecla global registrada no Windows (RegisterHotKey), sem monitorar o teclado."""
    # Inicia a espera pela tecla.
    def __init__(self, vk, mods, eventos):
        self.ok, self.tid = False, None
        pronto = threading.Event()
        self.thread = threading.Thread(target=self.rodar, args=(vk, mods, eventos, pronto), daemon=True)
        self.thread.start()
        pronto.wait(2)

    # Registra a tecla e aguarda ser apertada.
    def rodar(self, vk, mods, eventos, pronto):
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # cria a fila de mensagens
        self.tid = ctypes.windll.kernel32.GetCurrentThreadId()
        self.ok = bool(user32.RegisterHotKey(None, 1, mods | 0x4000, vk))  # 0x4000: sem repeticao
        pronto.set()
        if not self.ok:
            return
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312:  # WM_HOTKEY
                eventos.put(True)
        user32.UnregisterHotKey(None, 1)

    # Libera a tecla.
    def parar(self):
        if self.tid:
            ctypes.windll.user32.PostThreadMessageW(self.tid, 0x0012, 0, 0)  # WM_QUIT
            self.thread.join(1)


# A janela flutuante e seus botoes.
class Balao:
    # Cria o balao e os botoes do rodape.
    def __init__(self, raiz, pasta, obter_dados):
        self.raiz, self.obter = raiz, obter_dados
        self.arquivo = os.path.join(pasta, "config.json")
        self.config = carregar(self.arquivo)
        self.visivel = False
        self.eventos = queue.Queue()
        self.atalho = None
        self.aviso = ""

        # A janela fica sempre criada; esconder = transparencia total (assim nunca rouba o foco do jogo)
        j = self.janela = tk.Toplevel(raiz)
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.attributes("-alpha", 0.0)
        self.tela = tk.Canvas(j, highlightthickness=0, borderwidth=0)
        self.tela.pack()
        self.amostras = collections.deque(maxlen=20)
        self.fps_app = None
        self.ultimo_desenho = None
        self.dimensoes = None
        self.hwnd = None
        if WINDOWS:
            j.update_idletasks()
            u = ctypes.windll.user32
            self.hwnd = u.GetParent(j.winfo_id()) or j.winfo_id()
            # em camadas, cliques atravessam, nao ativa e nao aparece na barra de tarefas
            estilo = u.GetWindowLongW(self.hwnd, -20)
            u.SetWindowLongW(self.hwnd, -20, estilo | 0x80000 | 0x20 | 0x08000000 | 0x80)

        self.painel = tk.Frame(raiz)
        estilo_botao = dict(relief="flat", padx=8)
        self.botao_tecla = tk.Button(self.painel, command=self.configurar_tecla, **estilo_botao)
        self.botao_canto = tk.Button(self.painel, command=self.mudar_canto, **estilo_botao)
        self.botao_ver = tk.Button(self.painel, text="Mostrar/ocultar", command=self.alternar, **estilo_botao)
        for b in (self.botao_ver, self.botao_tecla, self.botao_canto):
            b.pack(side="left", padx=3)
        self.painel.place(relx=1.0, rely=1.0, x=-14, y=-8, anchor="se")

        self.aplicar_tema()
        self.registrar()
        self.atualizar()

    # Aplica cores, tamanho e opacidade escolhidos.
    def aplicar_tema(self):
        self.janela.configure(bg=tema.BALAO_FUNDO)
        self.tela.configure(bg=tema.BALAO_FUNDO)
        tamanho = tema.opcoes["tamanho"]
        self.fonte = tkfont.Font(root=self.raiz, family="Consolas", size=tamanho, weight="bold")
        self.fonte_menor = tkfont.Font(root=self.raiz, family="Consolas", size=max(8, tamanho - 2), weight="bold")
        self.fonte_fps = tkfont.Font(root=self.raiz, family="Consolas", size=round(tamanho * 1.8), weight="bold")
        self.ultimo_desenho = None
        self.painel.configure(bg=tema.FUNDO)
        for b in (self.botao_ver, self.botao_tecla, self.botao_canto):
            b.configure(bg=tema.TRILHO, fg=tema.TEXTO, activebackground=tema.TRILHO,
                        activeforeground=tema.TEXTO, font=(tema.FONTE, 9))
        if self.visivel:
            self.desenhar()
            self.posicionar()
            self.janela.attributes("-alpha", tema.opcoes["opacidade"] / 100)

    # Grava a tecla e o canto escolhidos.
    def salvar(self):
        try:
            with open(self.arquivo, "w", encoding="utf-8") as f:
                json.dump(self.config, f)
        except OSError:
            pass

    # Atualiza o texto dos botoes.
    def rotulos(self):
        self.botao_tecla.configure(text=f"Tecla: {self.config['tecla']}{self.aviso}")
        self.botao_canto.configure(text=f"Canto: {CANTOS[self.config['canto'] % 4]}")

    # Registra a tecla atual.
    def registrar(self):
        if self.atalho:
            self.atalho.parar()
        self.atalho, self.aviso = None, ""
        ok = True
        if WINDOWS:
            self.atalho = Atalho(self.config["vk"], self.config["mods"], self.eventos)
            ok = self.atalho.ok
            if not ok:
                self.aviso = " (em uso, escolha outra)"
        self.rotulos()
        return ok

    # Janela para escolher outra tecla.
    def configurar_tecla(self):
        if self.atalho:
            self.atalho.parar()  # libera a tecla atual para poder ser escolhida de novo
            self.atalho = None
        d = tk.Toplevel(self.raiz)
        d.title("Escolher tecla")
        d.configure(bg=tema.FUNDO)
        d.resizable(False, False)
        tk.Label(d, text="Aperte a tecla ou combinação desejada.\nEsc cancela.", bg=tema.FUNDO,
                 fg=tema.TEXTO, font=(tema.FONTE, 11), padx=28, pady=24).pack()

        def fechar(_=None):
            d.destroy()
            self.registrar()

        def apertou(e):
            if e.keysym == "Escape":
                return fechar()
            if e.keysym.startswith(("Control", "Shift", "Alt", "Win", "Super")) or e.keysym == "ISO_Level3_Shift":
                return
            if e.keycode == 0x7B:  # F12 e reservada pelo Windows
                return
            u = ctypes.windll.user32 if WINDOWS else None
            apertada = lambda vk: bool(u and u.GetKeyState(vk) & 0x8000)
            mods = (1 if apertada(0x12) else 0) | (2 if apertada(0x11) else 0) | (4 if apertada(0x10) else 0)
            # no Windows, keycode e o codigo virtual da tecla
            self.config.update(vk=e.keycode, mods=mods, tecla=nome_tecla(mods, e.keysym))
            self.salvar()
            fechar()

        d.bind("<KeyPress>", apertou)
        d.protocol("WM_DELETE_WINDOW", fechar)
        d.grab_set()
        d.focus_force()

    # Passa o balao para o proximo canto.
    def mudar_canto(self):
        self.config["canto"] = (self.config["canto"] + 1) % 4
        self.salvar()
        self.rotulos()
        self.posicionar()

    # Mostra ou esconde o balao.
    def alternar(self):
        self.visivel = not self.visivel
        if self.visivel:
            self.amostras.clear()
            self.ultimo_desenho = None
            self.desenhar()
        self.posicionar()
        self.janela.attributes("-alpha", tema.opcoes["opacidade"] / 100 if self.visivel else 0.0)

    # Coloca o balao no canto escolhido.
    def posicionar(self):
        j = self.janela
        j.update_idletasks()
        w, h, m = j.winfo_reqwidth(), j.winfo_reqheight(), 12
        canto = self.config["canto"] % 4
        x = m if canto in (0, 3) else j.winfo_screenwidth() - w - m
        y = m if canto in (0, 1) else j.winfo_screenheight() - h - m
        j.geometry(f"+{x}+{y}")

    # Atualiza o painel modular; a geometria só muda quando necessário.
    def desenhar(self):
        d = self.obter() or {}
        fps, grade, extras = modelo_modular(d)
        atual, minimo = fps
        if d.get("fps_app") != self.fps_app:
            self.fps_app = d.get("fps_app")
            self.amostras.clear()
        if atual is not None and self.visivel:
            amostra = amostra_fps(d.get("fps"))
            self.amostras.append(amostra)
        else:
            self.amostras.clear()
        estado = (fps, grade, extras, tuple(self.amostras), bool(d.get("alerta")))
        if estado == self.ultimo_desenho:
            return
        self.ultimo_desenho = estado
        tela, f, fm, ff = self.tela, self.fonte, self.fonte_menor, self.fonte_fps
        fundo = tema.BALAO_FUNDO
        rotulo = tema.VERMELHO if d.get("alerta") else tema.BALAO_TEXTO
        valor = "#f4f4f5" if tema.escura(fundo) else "#111827"
        magenta = tema.VERMELHO if d.get("alerta") else tema.GPU
        ciano = tema.AZUL
        linha = max(f.metrics("linespace"), fm.metrics("linespace"))
        pad = max(6, linha // 3)
        borda = max(2, linha // 7)
        margem = borda + pad
        tem_fps = atual is not None or minimo is not None
        largura_fps = max(f.measure("FPS"), ff.measure("9999"), fm.measure(minimo or ""), ff.measure(atual or "")) + 2*pad
        largura_celula = max(f.measure("CPU 100%"), f.measure("PING 999 ms"),
                            *(f.measure(n+" "+v) for row in grade for n,v,_ in row)) + 2*pad
        # Células de temperatura usam duas linhas; ausência não deixa uma coluna vazia.
        alturas = [max(2*pad + linha, 3*pad + 2*linha if any(t for _,_,t in row) else 0) for row in grade]
        total_grade = sum(alturas)
        altura_fps = 2*pad + linha + (ff.metrics("linespace") if atual is not None else 0) + (fm.metrics("linespace") if minimo else 0) + (linha if atual is not None else 0)
        altura_corpo = max(total_grade, altura_fps if tem_fps else 0, linha + 2*pad)
        colunas = max((len(row) for row in grade), default=0)
        largura_corpo = (largura_fps if tem_fps else 0) + colunas*largura_celula
        largura_corpo = max(largura_corpo, f.measure("Balão vazio")+2*pad,
                            *(fm.measure(n+"  "+v)+2*pad for n,v in extras))
        w = largura_corpo + 2*margem
        h = altura_corpo + len(extras)*(linha+pad) + 2*margem
        tela.delete("all")
        mudou_tamanho = (w,h) != self.dimensoes
        if mudou_tamanho:
            self.dimensoes = (w,h)
            tela.configure(width=w, height=h)
        # A moldura tem cantos arredondados, dois acentos do tema e divisórias internas.
        x0,y0,x1,y1 = borda/2,borda/2,w-borda/2,h-borda/2
        r = min(2*pad, w/4, h/4)
        tela.create_line(x0,y0+r,x0,y0,x0+r,y0,x1-r,y0,x1,y0,x1,y0+r,x1,h/2,
                         smooth=True, splinesteps=12, fill=magenta, width=borda)
        tela.create_line(x1,h/2,x1,y1-r,x1,y1,x1-r,y1,x0+r,y1,x0,y1,x0,y1-r,x0,h/2,
                         smooth=True, splinesteps=12, fill=ciano, width=borda)
        tela.create_line(x0,y0+r,x0,h/2,fill=magenta,width=borda)
        def texto(x,y,conteudo,fonte,cor,ancora="center"):
            if conteudo:
                tela.create_text(x,y,text=conteudo,font=fonte,fill=cor,anchor=ancora)
        def divisor(x,y,xx,yy,cor=magenta):
            tela.create_line(x,y,xx,yy,fill=cor,width=max(1,borda//2))
        esquerda, topo, direita = margem, margem, w-margem
        fim = topo+altura_corpo
        if tem_fps:
            fw = largura_fps if grade else largura_corpo
            cx = esquerda+fw/2
            fy = topo+pad
            texto(cx,fy+linha/2,"FPS",f,rotulo)
            fy += linha
            if atual is not None:
                altura_num = ff.metrics("linespace")
                texto(cx,fy+altura_num/2,atual,ff,valor)
                fy += altura_num
            if minimo:
                texto(cx,fy+fm.metrics("linespace")/2,minimo,fm,valor)
                fy += fm.metrics("linespace")
            if atual is not None:
                # Gráfico das últimas leituras, escala automática, sem dados simulados.
                validas = [v for v in self.amostras if v is not None]
                escala = max(1, max(validas,default=1))
                gx, base = esquerda+pad, min(fim-pad,fy+linha)
                passo = (fw-2*pad)/self.amostras.maxlen
                for i,v in enumerate(self.amostras):
                    if v is not None:
                        x = gx+i*passo
                        tela.create_rectangle(x,base-(linha-3)*v/escala,x+max(1,passo-1),base,fill=rotulo,outline="")
                divisor(gx,base+1,esquerda+fw-pad,base+1,ciano)
            esquerda += fw
            if grade:
                divisor(esquerda,topo-pad//2,esquerda,fim,magenta)
        if grade:
            y = topo
            # Preenche a altura do corpo mesmo quando o FPS é a seção mais alta.
            for idx,row in enumerate(grade):
                hh = alturas[idx] + (altura_corpo-total_grade)/len(grade)
                cw = (direita-esquerda)/len(row)
                for j,(nome,v,temp) in enumerate(row):
                    x = esquerda+j*cw
                    cx = x+cw/2
                    cy = y+hh/2 - (linha+pad)/2 if temp else y+hh/2
                    tw = f.measure(nome+" "+v)
                    texto(cx-tw/2,cy,nome,f,rotulo,"w")
                    texto(cx+tw/2,cy,v,f,valor,"e")
                    if temp:
                        divisor(x+pad,cy+linha/2+1,x+cw-pad,cy+linha/2+1,ciano)
                        texto(cx,cy+linha+pad,temp,f,valor)
                    if j:
                        divisor(x,y,x,y+hh)
                y += hh
                if idx < len(grade)-1:
                    divisor(esquerda,y,direita,y)
        elif not tem_fps and not extras:
            texto(w/2,topo+altura_corpo/2,"Balão vazio",f,valor)
        y = fim
        for nome,v in extras:
            divisor(margem,y,direita,y)
            texto(margem+pad,y+(linha+pad)/2,nome+"  "+v,fm,valor,"w")
            y += linha+pad
        if mudou_tamanho:
            self.posicionar()

    # Laco que observa a tecla e atualiza o balao.
    def atualizar(self, contador=0):
        while not self.eventos.empty():
            self.eventos.get()
            self.alternar()
        if self.visivel and contador % 5 == 0:  # a cada 0,5 s
            self.desenhar()
            if self.hwnd:  # mantem por cima sem ativar a janela
                ctypes.windll.user32.SetWindowPos(self.hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x0013)
        # escondido, basta olhar a tecla 4 vezes por segundo
        self.raiz.after(100 if self.visivel else 250, self.atualizar, contador + 1)

    # Libera a tecla ao sair.
    def fechar(self):
        if self.atalho:
            self.atalho.parar()
