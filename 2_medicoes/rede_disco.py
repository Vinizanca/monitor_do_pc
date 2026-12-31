# ======================================================================
# PING E ESPACO LIVRE: tempo de resposta da internet e quanto cabe em cada disco.
# O ping usa a funcao do proprio Windows (IcmpSendEcho), sem abrir outros programas.
# ======================================================================
"""Mede o ping e o espaco livre em uma linha de execucao separada."""
import ctypes, os, shutil, socket, struct, threading, time

DESTINO = "1.1.1.1"  # servidor publico da Cloudflare
INTERVALO_PING = 2
INTERVALO_DISCO = 30


# manda um ping e devolve o tempo em ms; None se nao houver resposta
def ping(destino=DESTINO, espera=1000):
    if os.name != "nt":
        return None
    from ctypes import wintypes
    api = ctypes.windll.iphlpapi
    api.IcmpCreateFile.restype = wintypes.HANDLE
    api.IcmpSendEcho.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.WORD,
                                 ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD]
    api.IcmpCloseHandle.argtypes = [wintypes.HANDLE]
    alca = api.IcmpCreateFile()
    if alca in (None, wintypes.HANDLE(-1).value):
        return None
    try:
        endereco = struct.unpack("<I", socket.inet_aton(destino))[0]
        dados = b"MonitorPC"
        resposta = ctypes.create_string_buffer(256)
        if not api.IcmpSendEcho(alca, endereco, dados, len(dados), None, resposta, len(resposta), espera):
            return None
        situacao, tempo = struct.unpack_from("<II", resposta.raw, 4)
        return tempo if situacao == 0 else None
    finally:
        api.IcmpCloseHandle(alca)


# espaco livre e total, em GB, de cada disco fixo: {"C:": (livre, total)}
def espaco_livre():
    if os.name != "nt":
        return {}
    k = ctypes.windll.kernel32
    mapa = k.GetLogicalDrives()
    discos = {}
    for n in range(26):
        raiz = chr(65 + n) + ":\\"
        if mapa >> n & 1 and k.GetDriveTypeW(raiz) == 3:  # 3: disco fixo (ignora pendrive e rede)
            try:
                uso = shutil.disk_usage(raiz)
                discos[raiz[:2]] = (uso.free / 1024 ** 3, uso.total / 1024 ** 3)
            except OSError:
                pass
    return discos


# mede em segundo plano; so faz o que estiver sendo mostrado
class LeitorExtra:
    def __init__(self, quer_ping, quer_espaco):
        self.quer_ping, self.quer_espaco = quer_ping, quer_espaco
        self.ping, self.espaco = None, {}
        self.parar = threading.Event()
        threading.Thread(target=self.medir, daemon=True).start()

    def medir(self):
        proximo_disco = 0
        while not self.parar.is_set():
            try:
                self.ping = ping() if self.quer_ping() else None
                if self.quer_espaco() and time.monotonic() >= proximo_disco:
                    self.espaco = espaco_livre()
                    proximo_disco = time.monotonic() + INTERVALO_DISCO
            except (OSError, AttributeError):
                self.ping = None
            self.parar.wait(INTERVALO_PING)

    def fechar(self):
        self.parar.set()
