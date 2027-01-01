# ======================================================================
# PONTO DE PARTIDA DO MONITOR: monta a janela, recebe as leituras, anima os numeros e encerra tudo.
# ======================================================================
import collections, ctypes, math, os, queue, random, subprocess, sys, threading, time
import tkinter as tk

import fps
import medidor
import overlay
import pecas
import rede_disco
import tema
from alertas import AlertaTemperatura
from aparencia import JanelaAparencia
from atualizar import Atualizacao
from canal_atualizacao import confirmar_abertura, JA_ABERTO
import temperaturas
from configuracao import DADOS, DEMO, PASTA, PORTATIL, RECURSOS
from desenho import Desenho
from historico import GravacaoHistorico, compactar_historico, juntar_historicos
from janela_graficos import JanelaGraficos
from janela_localizar import JanelaLocalizar
from lista_processos import ListaProcessos
from relatorio import RelatorioPartida
from tela import Tela

try:  # nitidez em telas com escala acima de 100%
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except (AttributeError, OSError):
    pass


# A janela principal. Herda o desenho, a janela "Onde esta" e a gravacao do historico.
class Monitor(Desenho, JanelaLocalizar, ListaProcessos, JanelaAparencia, AlertaTemperatura, RelatorioPartida, JanelaGraficos, Atualizacao, GravacaoHistorico):
    # Prepara historico, leitores de FPS/temperatura, janela, coletor e balao.
    def __init__(self, raiz):
        self.raiz = raiz
        self.fila = queue.Queue()
        self.hist = {k: collections.deque(maxlen=90) for k in ("cpu", "ram", "gpu")}
        self.hist_fps = collections.deque(maxlen=90)
        self.hist_discos = {}
        self.fps_serie_app = ""
        self.fps_extremos = {}
        self.stats = {k: [0, 0.0, 0.0] for k in self.hist}  # leituras, soma, maximo
        self.dados = None
        self.windows = {}
        self.mostrado = {}  # valores animados que aparecem na tela
        self.quadro_anterior = self.ultima_medida = time.monotonic()
        self.ultima_gravacao = 0.0
        self.coletor = None
        self.estava_minimizado = False
        self.vivos = {}  # partes da tela que a animacao atualiza sem redesenhar tudo
        self.erro = ""
        self.alertas_ativos = set()
        self.extra = None if DEMO else rede_disco.LeitorExtra(
            lambda: tema.visivel("monitor", "ping") or tema.visivel("balao", "ping"),
            lambda: tema.visivel("monitor", "espaco"))
        self.iniciar_partidas()
        self.cortes = {}  # textos ja encurtados
        self.ultima = time.time()
        # a sessao atual fica em CSV; ao fechar, ela entra no historico.zip
        self.log = None if DEMO else os.path.join(DADOS, "historico_sessao.csv")
        self.aviso_log = ""
        if self.log:
            try:
                os.makedirs(DADOS, exist_ok=True)
                if PORTATIL and os.name == "nt":
                    ctypes.windll.kernel32.SetFileAttributesW(DADOS, 0x2)  # pasta oculta
            except OSError:
                pass
            juntar_historicos(DADOS)
            if not compactar_historico(PASTA, DADOS):
                self.aviso_log = "Não foi possível compactar o histórico. Os CSVs foram mantidos."

        self.fps = None if DEMO else fps.LeitorFPS(RECURSOS)
        libre = os.path.join(RECURSOS, "libre") if PORTATIL else None
        self.temp = None if DEMO else temperaturas.LeitorTemperatura(libre)

        raiz.title("Monitor do PC")
        try:
            raiz.iconbitmap(default=os.path.join(RECURSOS, "icone.ico"))
        except tk.TclError:
            pass  # sem o arquivo de icone, usa o padrao
        raiz.geometry("1440x810")
        raiz.minsize(1120, 680)
        self.arquivo_aparencia = os.path.join(DADOS, "aparencia.json")
        tema.carregar(self.arquivo_aparencia)
        self.pecas = pecas.Pecas()
        # O painel inteiro usa um único Canvas; os controles nativos da janela
        # permanecem disponíveis (maximizar, minimizar, redimensionar e fechar).
        self.pagina = "monitor"
        self.tela = Tela(raiz, highlightthickness=0, bg=tema.FUNDO)
        self.tela.pack(fill="both", expand=True)
        self.tela.bind("<Configure>", lambda e: self.desenhar())
        self.areas = []  # linhas clicaveis das listas: (x1, y1, x2, y2, programa)
        self.tela.bind("<Button-1>", self.clicar)
        self.tela.bind("<Motion>", lambda e: self.tela.configure(
            cursor="hand2" if self.acao_em(e.x, e.y) or self.programa_em(e.x, e.y) else ""))
        self.iniciar_listas()
        self.rolagem["resumo"] = 0
        # Atalhos para as mesmas ações da navegação lateral.
        for i, acao in enumerate((lambda: self.ir_pagina("monitor"),
                                   lambda: self.ir_pagina("graficos"),
                                   lambda: self.ir_pagina("processos"),
                                   lambda: self.abrir_configuracoes("historico"),
                                   lambda: self.abrir_configuracoes("aparencia"),
                                   lambda: self.abrir_configuracoes()), 1):
            raiz.bind(f"<Alt-Key-{i}>", lambda e, a=acao: a())
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)

        if DEMO:
            self.simular()
        else:
            self.coletor = medidor.Coletor(self.fila.put, self.precisa_gpu)
            self.coletor.start()
        self.balao = overlay.Balao(raiz, DADOS, lambda: self.dados)
        self.criar_botoes_topo()
        self.verificar()
        self.animar()
        raiz.after(3000, self.avisar_atualizacao)
        raiz.after(4000, confirmar_abertura)  # depois de uma atualizacao: a versao nova abriu

    # ---------- coleta ----------
    # Diz ao coletor se precisa medir a GPU (so quando o Libre nao informa).
    def precisa_gpu(self):
        sensores = self.temp.valores if self.temp else {}
        return sensores.get("gpu") is None or sensores.get("vram") is None

    # Informa se a janela esta minimizada, para nao desenhar a toa.
    def minimizado(self):
        return getattr(self.raiz, "state", lambda: "")() == "iconic"

    # Modo de demonstracao (--demo): gera dados de mentira.
    def simular(self):
        t = time.time()
        onda = lambda base, amp, f: max(0, min(100, base + amp * math.sin(t * f) + random.uniform(-4, 4)))
        self.fila.put({
            "cpu": onda(24, 8, .4), "ram": onda(62, 3, .1), "ram_texto": "9,9 de 16,0 GB",
            "gpu": onda(35, 10, .25), "vram": 4.2, "down": .06, "up": .01,
            "discos": [{"nome": "C:", "ativo": 4, "leitura": .8, "escrita": .3},
                       {"nome": "D:", "ativo": 12, "leitura": 6.1, "escrita": .1}],
            "top_cpu": [{"nome": n, "valor": v, "itens": [(1000 + k, v / q) for k in range(q)]} for n, v, q in
                        [("cs2", 24.1, 1), ("brave", 6.2, 13), ("dwm", 2.2, 1), ("Discord", 1.4, 6),
                         ("System", .9, 1)] + [(f"servico{i}", .1, 1) for i in range(1, 31)]],
            "top_ram": [{"nome": n, "valor": v, "itens": [(1000 + k, v / q) for k in range(q)]} for n, v, q in
                        [("cs2", 3900, 1), ("brave", 1377, 13), ("Malwarebytes", 427, 2), ("explorer", 281, 1),
                         ("Discord", 260, 6)] + [(f"servico{i}", 12, 1) for i in range(1, 31)]],
            "top_gpu": [{"nome": n, "valor": v, "itens": [(2000+k, v/q) for k in range(q)]} for n,v,q in
                        [("cs2", 78.4, 1), ("brave", 12.5, 3), ("dwm", 3.2, 1), ("Discord", 1.8, 2)]],
            "top_vram": [{"nome": n, "valor": v, "itens": [(2000+k, v/q) for k in range(q)]} for n,v,q in
                         [("cs2", 3072, 1), ("brave", 512, 3), ("Discord", 220, 2), ("dwm", 140, 1)]]})
        self.raiz.after(1000, self.simular)

    # Quatro vezes por segundo: recebe as leituras novas, atualiza estatisticas e grava o historico.
    def verificar(self):
        mudou = False
        while not self.fila.empty():
            d = self.fila.get()
            if "erro" in d:
                self.erro = d["erro"]
            else:
                self.dados, self.erro, self.ultima = d, "", time.time()
                self.windows = {k: d.get(k) for k in ("cpu", "gpu", "vram")}  # reserva sem o Libre
                d.update(self.medidas())
                self.acompanhar_partida(d)
                self.registrar_series(d)
                for k, h in self.hist.items():
                    v = d.get(k)
                    h.append(v)
                    if v is not None:
                        s = self.stats[k]
                        s[0] += 1; s[1] += v; s[2] = max(s[2], v)
                # o historico continua com um registro a cada 3 s, para nao crescer mais rapido
                if time.monotonic() - self.ultima_gravacao >= 3:
                    self.gravar(d)
                    self.ultima_gravacao = time.monotonic()
            mudou = True
        if not self.erro and time.time() - self.ultima > 20:
            self.erro = "Sem dados novos há mais de 20 segundos. Feche e abra o monitor."
            mudou = True
        minimizado = self.minimizado()
        if self.coletor:  # sem janela nem balao visiveis, mede com menos frequencia
            self.coletor.economia = minimizado and not self.balao.visivel
            self.coletor.listas = not minimizado and tema.visivel("monitor", "processos")
            self.coletor.listas_gpu = (self.coletor.listas and self.pagina == "processos" and
                                      (tema.opcoes["abrir_gpu"] or tema.opcoes["abrir_vram"]))
        # minimizado nao desenha; ao voltar, redesenha na hora
        if not minimizado and (mudou or self.estava_minimizado):
            self.desenhar()
        self.estava_minimizado = minimizado
        self.raiz.after(250, self.verificar)

    # Junta FPS, temperaturas e uso, preferindo o Libre e usando o Windows como reserva.
    def medidas(self):
        if DEMO:
            return {"ping": 23, "espaco": {"C:": (120.0, 465.0), "D:": (610.0, 931.0)}, "clock_cpu": 3600.0, "watts_cpu": 32.0, "clock_gpu": 1850.0, "watts_gpu": 78.0, "vent_gpu": 1450.0, "alerta": "", "fps": 144.0 + 9 * math.sin(time.time() * 0.7), "fps_1": 120.0, "fps_media": 132.0, "fps_app": "jogo.exe", "temp_cpu": 48.0, "temp_gpu": 52.0}
        atual = self.fps.atual(fps.pid_em_primeiro_plano())
        sensores = self.temp.valores
        m = {"fps_app": atual[0] if atual else "", "fps": atual[1] if atual else None,
             "fps_media": atual[2] if atual else None, "fps_1": atual[3] if atual else None}
        for k in ("temp_cpu", "temp_gpu", "temp_hotspot", "clock_cpu", "watts_cpu", "clock_gpu", "watts_gpu", "vent_gpu"):
            m[k] = sensores.get(k)
        # uso e VRAM: sensores do Libre quando existirem; senao, contadores do Windows
        for k in ("cpu", "gpu", "vram"):
            do_libre = sensores.get(k)
            m[k] = do_libre if do_libre is not None else self.windows.get(k)
            m["fonte_" + k] = "Libre" if do_libre is not None else "Windows"
        m["alerta"] = self.alerta_de_temperatura(m)
        m["ping"], m["espaco"] = self.extra.ping, self.extra.espaco
        return m

    # Leva numeros e barras suavemente ate o valor mais recente.
    def animar(self):
        """Leva os numeros e as barras aos poucos ate a leitura mais recente."""
        agora = time.monotonic()
        passo = 1 - math.exp(-min(agora - self.quadro_anterior, 0.1) / 0.25)
        self.quadro_anterior = agora
        mudaram, redesenhar = [], False
        if self.dados:
            if agora - self.ultima_medida >= 0.5:  # FPS e temperatura nao esperam o coletor
                antes = self.dados.get("alerta")
                self.dados.update(self.medidas())
                redesenhar = bool(antes) != bool(self.dados.get("alerta"))
                if redesenhar:
                    mudaram.append("alerta")
                self.ultima_medida = agora
            for k in ("cpu", "ram", "gpu", "fps", "temp_cpu", "temp_gpu"):
                alvo, atual = self.dados.get(k), self.mostrado.get(k)
                if alvo is None or atual is None or abs(alvo - atual) < 0.3:
                    novo = alvo
                else:
                    novo = atual + (alvo - atual) * passo
                if novo != atual or k not in self.mostrado:
                    self.mostrado[k] = novo
                    mudaram.append(k)
                    redesenhar = redesenhar or (novo is None) != (atual is None)
        if mudaram and not self.minimizado():
            if redesenhar:
                self.desenhar()
            else:
                for k in mudaram:
                    if k in self.vivos and self.mostrado.get(k) is not None:
                        self.vivos[k](self.mostrado[k])
        # rapido so enquanto algum numero se move; parado ou minimizado, acorda bem menos
        self.raiz.after(100 if mudaram and not self.minimizado() else 500, self.animar)

    # Encerra coletor, PresentMon e Libre, compacta o historico e fecha a janela.
    def fechar(self):
        confirmar_abertura()  # fechado pela pessoa: tambem conta como versao que abriu
        if self.extra:
            self.extra.fechar()
        self.partidas.encerrar()  # guarda a partida em andamento
        self.balao.fechar()
        auxiliares = [self.fps.proc if self.fps else None]
        if self.coletor:
            self.coletor.parar()
            self.coletor.join(2)
        if self.fps:
            self.fps.fechar()
        if self.temp:
            self.temp.fechar()
        for processo in auxiliares:
            if processo:
                try:
                    processo.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    processo.kill()
        if self.log:
            compactar_historico(PASTA, DADOS)  # se falhar, tenta de novo na proxima abertura
        self.raiz.destroy()


# Deixa o monitor com prioridade abaixo do normal, para nao atrapalhar jogos.
def prioridade_baixa():
    """O medidor cede a vez aos jogos e demais programas quando o processador esta ocupado."""
    if os.name == "nt":
        k = ctypes.windll.kernel32
        k.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)  # -1: este processo; abaixo do normal


# Garante um so Monitor aberto: dois disputariam o historico e a medicao de FPS.
def ja_aberto():
    """Se ja houver um, traz a janela dele para a frente e devolve True."""
    if os.name != "nt" or DEMO:
        return False
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = ctypes.c_void_p
    k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    alca = k.CreateMutexW(None, False, "Local\\MonitorPC_Instancia")  # fica aberto ate o processo sair
    erro = ctypes.get_last_error()
    if erro not in (5, 183):  # 183: ja existe; 5: existe e foi criado como administrador
        return False
    u = ctypes.WinDLL("user32")
    u.FindWindowW.restype = ctypes.c_void_p
    u.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    janela = u.FindWindowW("TkTopLevel", "Monitor do PC")
    if janela:
        u.ShowWindow(janela, 9)  # restaura se estiver minimizada
        u.SetForegroundWindow(janela)
    return True


# Abre o monitor de novo, com o mesmo Python e as mesmas opcoes.
def abrir_de_novo():
    subprocess.Popen([sys.executable, "-E", "-s", os.path.abspath(__file__), *sys.argv[1:]],
                     cwd=os.path.dirname(os.path.abspath(__file__)), close_fds=True)


if __name__ == "__main__":
    if ja_aberto():
        sys.exit(JA_ABERTO)
    prioridade_baixa()
    janela = tk.Tk()
    monitor = Monitor(janela)
    janela.mainloop()
    if monitor.reiniciar:  # depois de atualizar, ja com tudo encerrado
        abrir_de_novo()
