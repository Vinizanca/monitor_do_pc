# ======================================================================
# FPS: executa o PresentMon (Intel) e calcula os quadros por segundo do programa em uso.
# ======================================================================
import collections, csv, ctypes, glob, math, os, re, subprocess, threading, time

IGNORAR = {"dwm.exe", "python.exe", "pythonw.exe", "monitorpc.exe", "<unknown>"}
JANELA_FPS = 1.5  # segundos usados no FPS atual
JANELA_MINIMO = 60  # segundos usados no FPS minimo (1% low)


# FPS dos 1% de quadros mais lentos. "tempos": {duracao do quadro em decimos de ms: quantos quadros}
def fps_minimo(tempos):
    total = sum(tempos.values())
    if total < 100:  # poucos quadros: o numero nao teria sentido
        return None
    faltam = piores = math.ceil(total / 100)
    soma = 0.0
    for duracao in sorted(tempos, reverse=True):
        usados = min(faltam, tempos[duracao])
        soma += usados * duracao / 10
        faltam -= usados
        if not faltam:
            break
    return 1000 * piores / soma if soma else None


# Numero do processo da janela que esta em uso.
def pid_em_primeiro_plano():
    if os.name != "nt":
        return None
    u = ctypes.windll.user32
    pid = ctypes.c_ulong()
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
    return pid.value


# Controla o PresentMon e guarda os quadros recentes.
class LeitorFPS:
    # Inicia o PresentMon.
    def __init__(self, pasta):
        self.proc, self.status = None, ""
        self.trava = threading.Lock()
        self.quadros = collections.deque()  # (instante, programa, janela, ms, pid)
        self.sessao = {}                    # programa -> [quadros, soma_ms]
        self.tempos = {}                    # programa -> {tempo de quadro: quantos} desde que abriu
        self.pids = {}                      # programa -> numero do processo
        self.recentes = collections.deque()  # (segundo, {programa: {tempo: quantos}}) do ultimo minuto
        self.minimo_guardado = (0, None, None)  # (segundo, programa, valor): calcula uma vez por segundo
        exes = sorted(glob.glob(os.path.join(pasta, "PresentMon*.exe")))
        if not exes:
            self.status = "Falta o PresentMon na pasta"
            return
        cmd = [exes[-1], "--output_stdout", "--no_console_stats",
               "--session_name", "MonitorPC", "--stop_existing_session"]
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL, text=True, encoding="utf-8",
                                         errors="replace",
                                         # prioridade normal: com a baixa ele poderia perder quadros
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                                         | getattr(subprocess, "NORMAL_PRIORITY_CLASS", 0))
        except OSError as e:
            self.status = f"Erro ao abrir o PresentMon: {e}"
            return
        self.status = "Aguardando quadros de um jogo"
        threading.Thread(target=self.ler, args=(self.proc.stdout,), daemon=True).start()

    # Le linha por linha o que o PresentMon informa.
    def ler(self, saida):
        colunas, mensagens = None, collections.deque(maxlen=2)
        for linha in saida:
            try:
                # separar direto e bem mais barato; o leitor de CSV fica para linhas com aspas
                campos = next(csv.reader([linha])) if '"' in linha else linha.rstrip("\r\n").split(",")
                if colunas is None:
                    nomes = [c.strip().lower() for c in campos]
                    if "application" in nomes and "msbetweenpresents" in nomes:
                        colunas = {n: i for i, n in enumerate(nomes)}
                    elif linha.strip():
                        mensagens.append(linha.strip())
                    continue
                app = campos[colunas["application"]]
                ms = float(campos[colunas["msbetweenpresents"]])
                janela = campos[colunas["swapchainaddress"]] if "swapchainaddress" in colunas else ""
                pid = int(campos[colunas["processid"]]) if "processid" in colunas else 0
            except (ValueError, IndexError, StopIteration, csv.Error):
                if linha.strip():
                    mensagens.append(linha.strip())
                continue
            if app.lower() in IGNORAR or not 0 < ms < 1000:
                continue
            with self.trava:
                agora = time.time()
                self.quadros.append((agora, app, janela, ms, pid))
                while self.quadros and agora - self.quadros[0][0] > JANELA_FPS + 0.5:
                    self.quadros.popleft()
                s = self.sessao.setdefault((app, janela), [0, 0.0])
                s[0] += 1
                s[1] += ms
                # contagem por duracao: ocupa pouco mesmo com horas de jogo
                chave, decimos, segundo = (app, janela), round(ms * 10), int(agora)
                self.tempos.setdefault(chave, collections.Counter())[decimos] += 1
                self.pids[app] = pid
                if not self.recentes or self.recentes[-1][0] != segundo:
                    self.recentes.append((segundo, {}))
                    while segundo - self.recentes[0][0] >= JANELA_MINIMO:
                        self.recentes.popleft()
                self.recentes[-1][1].setdefault(chave, collections.Counter())[decimos] += 1
        detalhe = " ".join(mensagens)
        if re.search("denied|privilege|administrator", detalhe, re.I):
            self.status = "Sem permissão para medir FPS"
        else:
            self.status = ("PresentMon parou. " + detalhe)[:90]
        self.proc = None

    # Calcula o FPS atual e a media da sessao.
    def atual(self, pid_frente=None):
        """FPS do programa em primeiro plano; sem quadros dele, usa o que mais gerou quadros.
        Retorna (nome, fps, media_da_sessao, minimo_1pct)."""
        with self.trava:
            limite = time.time() - JANELA_FPS
            grupos, da_frente = {}, set()
            for t, app, janela, ms, pid in self.quadros:
                if t >= limite:
                    if pid == pid_frente:
                        da_frente.add((app, janela))
                    g = grupos.setdefault((app, janela), [0, 0.0])
                    g[0] += 1
                    g[1] += ms
            if not grupos:
                return None
            chave = max(da_frente or grupos, key=lambda k: grupos[k][0])
            n, soma = grupos[chave]
            tn, tsoma = self.sessao[chave]
        return chave[0], 1000 * n / soma, 1000 * tn / tsoma, self.minimo(chave)

    # FPS minimo (1% low) do programa no ultimo minuto.
    def minimo(self, chave):
        agora = int(time.time())
        if self.minimo_guardado[:2] != (agora, chave):
            soma = collections.Counter()
            with self.trava:
                for segundo, grupos in self.recentes:
                    if agora - segundo < JANELA_MINIMO:
                        soma.update(grupos.get(chave, {}))
            self.minimo_guardado = (agora, chave, fps_minimo(soma))
        return self.minimo_guardado[2]

    # Contagem de quadros por duracao de um programa, desde que o monitor abriu.
    def tempos_de(self, app):
        soma = collections.Counter()
        with self.trava:
            for (nome, _), tempos in self.tempos.items():
                if nome == app:
                    soma.update(tempos)
        return soma

    # Encerra o PresentMon.
    def fechar(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
