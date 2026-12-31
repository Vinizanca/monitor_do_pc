# ======================================================================
# BALAO FLUTUANTE: mostra FPS, temperaturas e uso por cima do jogo, com tecla de atalho.
# ======================================================================
"""Balao flutuante com FPS, temperaturas e uso, acionado por uma tecla global.
Usa apenas uma janela comum do Windows: nada e injetado no jogo."""
import ctypes, json, os, queue, threading
import tkinter as tk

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
        self.texto = tk.Label(j, justify="left", padx=12, pady=8)
        self.texto.pack()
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
        self.texto.configure(bg=tema.BALAO_FUNDO, fg=tema.BALAO_TEXTO,
                             font=("Consolas", tema.opcoes["tamanho"], "bold"))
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

    # Atualiza os numeros do balao.
    def desenhar(self):
        d = self.obter() or {}
        texto = "\n".join(f"{a}  {b}" for a, b in linhas(d))
        cor = tema.VERMELHO if d.get("alerta") else tema.BALAO_TEXTO
        if cor != self.texto.cget("fg"):
            self.texto.configure(fg=cor)
        if texto != self.texto.cget("text"):
            self.texto.configure(text=texto)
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
