# ======================================================================
# RELATORIO DA PARTIDA: acompanha um jogo em tela cheia e resume o que aconteceu quando ele fecha.
# ======================================================================
"""Detecta partidas e calcula o resumo de cada uma."""
import collections, ctypes, datetime, json, os

import fps

MINIMO_SEGUNDOS = 120  # partidas mais curtas que isso nao geram relatorio
GUARDAR = 20           # quantas partidas ficam na lista
# programas que ocupam a tela cheia sem serem jogos
NAO_SAO_JOGOS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "vlc.exe",
                 "mpc-hc64.exe", "explorer.exe", "discord.exe", "applicationframehost.exe"}


# diz se a janela em uso cobre o monitor inteiro (tela cheia ou janela sem bordas)
def em_tela_cheia():
    if os.name != "nt":
        return False
    from ctypes import wintypes

    class Info(ctypes.Structure):
        _fields_ = [("tamanho", wintypes.DWORD), ("monitor", wintypes.RECT), ("util", wintypes.RECT),
                    ("opcoes", wintypes.DWORD)]

    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    u.MonitorFromWindow.restype = wintypes.HMONITOR
    u.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
    u.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
    janela, r, info = u.GetForegroundWindow(), wintypes.RECT(), Info()
    info.tamanho = ctypes.sizeof(info)
    if not (janela and u.GetWindowRect(janela, ctypes.byref(r))
            and u.GetMonitorInfoW(u.MonitorFromWindow(janela, 2), ctypes.byref(info))):
        return False
    m = info.monitor
    return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom


# diz se o processo ainda esta rodando
def processo_vivo(pid):
    if os.name != "nt":
        return False
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    alca = k.OpenProcess(0x1000, False, pid)  # consulta limitada
    if not alca:
        return k.GetLastError() == 5  # acesso negado (antitrapaca): o processo existe
    codigo = ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(alca), ctypes.byref(codigo))
    k.CloseHandle(ctypes.c_void_p(alca))
    return codigo.value == 259  # ainda ativo


# guarda a partida em andamento e a lista das anteriores
class Partidas:
    def __init__(self, arquivo):
        self.arquivo, self.atual = arquivo, None
        try:
            with open(arquivo, encoding="utf-8") as f:
                salvas = json.load(f)
            self.lista = [p for p in salvas if isinstance(p, dict) and "jogo" in p][:GUARDAR]
        except (OSError, ValueError, TypeError):
            self.lista = []

    # recebe uma leitura; devolve o relatorio quando o jogo fecha
    def observar(self, agora, d, pid, tela_cheia, tempos, vivo=processo_vivo):
        app = d.get("fps_app") or ""
        if self.atual is None:
            if app and pid and tela_cheia and app.lower() not in NAO_SAO_JOGOS:
                self.atual = {"app": app, "pid": pid, "inicio": agora, "fim": agora,
                              "base": collections.Counter(tempos(app)), "tempos": collections.Counter(),
                              "maximos": {}, "somas": collections.defaultdict(float),
                              "contagem": collections.Counter(), "vizinhos": collections.Counter()}
            return None
        a = self.atual
        if app == a["app"] and d.get("fps") is not None:
            a["fim"] = agora
            a["tempos"] = collections.Counter(tempos(app)) - a["base"]
            for chave in ("temp_cpu", "temp_gpu", "cpu", "gpu", "ram"):
                v = d.get(chave)
                if v is not None:
                    a["maximos"][chave] = max(v, a["maximos"].get(chave, v))
                    a["somas"][chave] += v
                    a["contagem"][chave] += 1
            for p in d.get("top_cpu") or []:
                if p["nome"].lower() + ".exe" != app.lower() and p["nome"].lower() != app.lower():
                    a["vizinhos"][p["nome"]] += p["valor"]
                    break
        return None if vivo(a["pid"]) else self.encerrar()

    # fecha a partida atual; partidas curtas sao descartadas
    def encerrar(self):
        a, self.atual = self.atual, None
        if not a or a["fim"] - a["inicio"] < MINIMO_SEGUNDOS:
            return None
        quadros = sum(a["tempos"].values())
        soma = sum(decimos * n for decimos, n in a["tempos"].items()) / 10
        media = lambda k: a["somas"][k] / a["contagem"][k] if a["contagem"][k] else None
        relatorio = {
            "jogo": a["app"], "quando": datetime.datetime.fromtimestamp(a["inicio"]).strftime("%d/%m/%Y %H:%M"),
            "minutos": round((a["fim"] - a["inicio"]) / 60),
            "fps_medio": 1000 * quadros / soma if soma else None, "fps_1": fps.fps_minimo(a["tempos"]),
            "temp_cpu": a["maximos"].get("temp_cpu"), "temp_gpu": a["maximos"].get("temp_gpu"),
            "cpu": media("cpu"), "gpu": media("gpu"), "ram": media("ram"),
            "vizinho": a["vizinhos"].most_common(1)[0][0] if a["vizinhos"] else ""}
        self.lista = [relatorio] + self.lista[:GUARDAR - 1]
        try:
            with open(self.arquivo, "w", encoding="utf-8") as f:
                json.dump(self.lista, f)
        except OSError:
            pass
        return relatorio


# texto do relatorio, linha por linha
def resumo(r):
    n = lambda k, sufixo="": "--" if r.get(k) is None else f"{r[k]:.0f}{sufixo}"
    linhas = [f"{r['jogo']}  |  {r['quando']}  |  {r['minutos']} min",
              f"FPS médio: {n('fps_medio')}     FPS mínimo (1% low): {n('fps_1')}",
              f"Temperatura máxima: processador {n('temp_cpu', ' °C')}, placa de vídeo {n('temp_gpu', ' °C')}",
              f"Uso médio: processador {n('cpu', '%')}, placa de vídeo {n('gpu', '%')}, memória {n('ram', '%')}"]
    if r.get("vizinho"):
        linhas.append(f"Outro programa que mais pesou: {r['vizinho']}")
    return "\n".join(linhas)
