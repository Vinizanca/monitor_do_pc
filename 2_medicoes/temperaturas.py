# ======================================================================
# TEMPERATURAS: liga o LibreHardwareMonitor e le os sensores pelo servidor local dele.
# ======================================================================
import ctypes, json, os, re, subprocess, threading, time, urllib.request

# Separa temperaturas, uso e VRAM dos dados do Libre.
def extrair_sensores(arvore):
    """Le temperaturas, uso e VRAM do data.json do LibreHardwareMonitor (None quando nao existir)."""
    achados = []  # (tipo, grupo, nome, identificador, valor)

    def andar(no):
        ident = str(no.get("SensorId", "")).lower()
        partes = re.match(r"/(amdcpu|intelcpu|gpu-[a-z]+)/.*?(temperature|load|smalldata|clock|fan|power)/", ident)
        if partes:
            texto = str(no.get("Value", ""))
            m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)", texto)
            if m and "°F" not in texto:
                tipo = "gpu" if partes[1].startswith("gpu") else "cpu"
                achados.append((tipo, partes[2], str(no.get("Text", "")).lower(), ident,
                                float(m.group(1).replace(",", "."))))
        for filho in no.get("Children", []):
            andar(filho)

    andar(arvore)
    # se houver placa dedicada, ignora o video integrado
    dedicada = [a for a in achados if a[3].startswith(("/gpu-amd/", "/gpu-nvidia/"))]
    gpus = dedicada or [a for a in achados if a[0] == "gpu"]
    if gpus:  # todos os dados da GPU vem da mesma placa
        placa = gpus[0][3].rsplit("/", 2)[0]
        gpus = [a for a in gpus if a[3].rsplit("/", 2)[0] == placa]
    cpus = [a for a in achados if a[0] == "cpu"]

    def escolher(lista, grupo, nomes, exato=True):
        for n in nomes:
            for _, g, nome, _, valor in lista:
                if g == grupo and (nome == n if exato else n in nome):
                    maximo = {"temperature": 150, "load": 100, "smalldata": 1e7}[g]
                    if (0 < valor < maximo) if g == "temperature" else (0 <= valor <= maximo):
                        return valor
        return None

    # frequencia do processador: o nucleo mais rapido no momento
    clocks = [v for _, g, nome, _, v in cpus if g == "clock" and "core" in nome and 0 < v < 10000]

    # ventoinhas e watts podem ser zero (placa parada), entao so valores negativos ou absurdos sao ignorados
    def extra(lista, grupo, nomes, limite):
        for n in nomes:
            for _, g, nome, _, valor in lista:
                if g == grupo and n in nome and 0 <= valor < limite:
                    return valor
        return None

    vram = escolher(gpus, "smalldata", ["gpu memory used", "d3d dedicated memory used"])
    return {"clock_cpu": max(clocks) if clocks else None,
            "watts_cpu": extra(cpus, "power", ["package"], 2000),
            "clock_gpu": extra(gpus, "clock", ["gpu core"], 10000),
            "watts_gpu": extra(gpus, "power", ["gpu package", "gpu power", "gpu ppt", "package"], 2000),
            "vent_gpu": extra(gpus, "fan", ["gpu fan", "fan"], 20000),
            "temp_cpu": escolher(cpus, "temperature", ["tctl", "package", "core average"], False),
            "temp_gpu": escolher(gpus, "temperature", ["gpu core"]),
            "temp_hotspot": escolher(gpus, "temperature", ["gpu hot spot"]),
            "cpu": escolher(cpus, "load", ["cpu total"]),
            "gpu": escolher(gpus, "load", ["gpu core"]),
            "vram": None if vram is None else vram / 1024}


# Libre leve: so processador e placa de video, uma leitura a cada 2 s, historico curto
AJUSTES_LEVES = {**{f"{n}MenuItem": "false" for n in ("mainboard", "ram", "powerMonitor", "fanController",
                                                     "hdd", "nic", "psu", "battery")},
                 "cpuMenuItem": "true", "gpuMenuItem": "true",
                 "updateIntervalMenuItem": "3", "sensorValuesTimeWindow": "0"}


# Mantem as temperaturas atualizadas.
class LeitorTemperatura:
    ENDERECOS = ("http://127.0.0.1:8085/data.json", "http://localhost:8085/data.json")

    # Marca o monitor como aberto e comeca a leitura.
    def __init__(self, libre_embutido=None):
        self.libre_embutido, self.libre = libre_embutido, None
        self.valores = {}
        self.status = "Abra o LibreHardwareMonitor"
        self.ativo = True
        # marca que o monitor esta aberto; o Windows a remove quando o processo termina,
        # e o vigia (vigia.ps1) usa isso para saber quando fechar o Libre
        self.marca = None
        if os.name == "nt":
            self.marca = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\MonitorPC_Aberto")
        self.abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
        threading.Thread(target=self.ler, daemon=True).start()

    # Usado apenas pela antiga versao portatil.
    def abrir_libre_embutido(self):
        """Versao portatil: abre o Libre que vai dentro do .exe, se nenhum outro estiver respondendo."""
        for url in self.ENDERECOS:
            try:
                with self.abrir(url, timeout=1):
                    return
            except (OSError, ValueError):
                pass
        ajustes = {"runWebServerMenuItem": "true", "listenerIp": "127.0.0.1", "listenerPort": "8085",
                   "startMinMenuItem": "true", "minTrayMenuItem": "true", "minCloseMenuItem": "true",
                   **AJUSTES_LEVES}
        linhas = "".join(f'<add key="{k}" value="{v}" />' for k, v in ajustes.items())
        try:
            with open(os.path.join(self.libre_embutido, "LibreHardwareMonitor.config"), "w",
                      encoding="utf-8") as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>'
                        f"<configuration><appSettings>{linhas}</appSettings></configuration>")
            if self.ativo:
                self.libre = subprocess.Popen(
                    [os.path.join(self.libre_embutido, "LibreHardwareMonitor.exe")], cwd=self.libre_embutido)
        except OSError:
            pass

    # Para a leitura e fecha o Libre que o proprio monitor abriu.
    def fechar(self):
        self.ativo = False
        if self.libre and self.libre.poll() is None:  # fecha somente o Libre que este monitor abriu
            self.libre.terminate()
            try:
                self.libre.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.libre.kill()

    # Aciona a tarefa agendada que abre o Libre.
    def iniciar_libre(self):
        """Aciona a tarefa que abre o LibreHardwareMonitor. Sem a tarefa, nao faz nada."""
        try:
            subprocess.run(["schtasks.exe", "/run", "/tn", "MonitorPC_Libre"], capture_output=True,
                           timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            pass

    # Consulta os sensores a cada 2 segundos.
    def ler(self):
        if self.libre_embutido:
            self.abrir_libre_embutido()
        else:
            self.iniciar_libre()  # a tarefa ignora o pedido se o vigia ja estiver rodando
        while self.ativo:
            valores = {}
            status = "Abra o LibreHardwareMonitor e ligue o servidor"
            for url in self.ENDERECOS:
                try:
                    with self.abrir(url, timeout=2) as r:
                        valores = extrair_sensores(json.load(r))
                    status = "Sensor não encontrado"
                    break
                except (OSError, ValueError):
                    pass
            self.valores, self.status = valores, status
            time.sleep(2)  # mesmo intervalo em que o Libre atualiza os sensores
