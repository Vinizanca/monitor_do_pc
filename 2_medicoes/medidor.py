# ======================================================================
# MEDICOES DO WINDOWS: processador, memoria, discos, rede, GPU e lista de programas, sem PowerShell.
# ======================================================================
"""Coleta leve: consulta o Windows direto pelo Python (sem PowerShell e sem WMI)."""
import collections, ctypes, os, re, threading, time

u32, i32, i64, u64, ptr = ctypes.c_uint32, ctypes.c_int32, ctypes.c_int64, ctypes.c_uint64, ctypes.c_void_p
MB, GB = 1024 ** 2, 1024 ** 3


# Estrutura do Windows para textos.
class _TEXTO(ctypes.Structure):  # UNICODE_STRING
    _fields_ = [("Length", ctypes.c_ushort), ("MaximumLength", ctypes.c_ushort), ("Buffer", ptr)]


# Estrutura do Windows com os dados de um processo.
class _PROCESSO(ctypes.Structure):  # inicio de SYSTEM_PROCESS_INFORMATION
    _fields_ = [("proximo", u32), ("threads", u32), ("ws_privado", i64), ("falhas", u32), ("max_threads", u32),
                ("ciclos", u64), ("criado", i64), ("usuario", i64), ("nucleo", i64), ("nome", _TEXTO),
                ("prioridade", i32), ("pid", ptr), ("pai", ptr)]


# Estrutura do Windows com o uso de memoria.
class _MEMORIA(ctypes.Structure):  # MEMORYSTATUSEX
    _fields_ = [("tamanho", u32), ("carga", u32), ("total", u64), ("livre", u64), ("pag_total", u64),
                ("pag_livre", u64), ("virt_total", u64), ("virt_livre", u64), ("virt_ext", u64)]


# Estrutura do Windows com o valor de um contador.
class _VALOR(ctypes.Structure):  # item de PdhGetFormattedCounterArrayW (formato double)
    _fields_ = [("nome", ptr), ("situacao", u32), ("valor", ctypes.c_double)]


# Pede ao Windows todos os processos de uma vez.
def lista_de_processos(buffer):
    """Uma unica chamada traz todos os processos. Retorna (itens, buffer para reutilizar)."""
    nt = ctypes.windll.ntdll
    for _ in range(6):
        preciso = u32(0)
        status = nt.NtQuerySystemInformation(5, buffer, len(buffer), ctypes.byref(preciso)) & 0xFFFFFFFF
        if status == 0:
            break
        if status != 0xC0000004:  # diferente de "espaco insuficiente"
            raise OSError(f"consulta de processos falhou ({status:#x})")
        buffer = ctypes.create_string_buffer(max(preciso.value, len(buffer)) + 65536)
    else:
        raise OSError("consulta de processos falhou")
    itens, posicao = [], 0
    while True:
        p = _PROCESSO.from_buffer(buffer, posicao)
        pid = p.pid or 0
        if pid:  # 0 e o tempo ocioso
            nome = (ctypes.string_at(p.nome.Buffer, p.nome.Length).decode("utf-16-le", "replace")
                    if p.nome.Buffer else "System")
            if nome.lower().endswith(".exe"):
                nome = nome[:-4]
            itens.append((pid, p.criado, p.pai or 0, nome, p.usuario + p.nucleo, p.ws_privado))
        if not p.proximo:
            return itens, buffer
        posicao += p.proximo


# Soma o uso por programa e calcula o consumo do proprio medidor.
def resumir_processos(itens, anteriores, segundos, nucleos, meu_pid, detalhado=True):
    """Soma os processos por programa e calcula o consumo do proprio medidor."""
    cpu, ram, atuais = collections.Counter(), collections.Counter(), {}
    uso = {}
    partes_cpu, partes_ram = collections.defaultdict(list), collections.defaultdict(list)
    for pid, criado, pai, nome, tempo, memoria in itens:
        chave = (pid, criado)
        atuais[chave] = tempo
        gasto = max(0, tempo - anteriores[chave]) if chave in anteriores else 0
        pct = 100 * gasto / (segundos * 1e7 * nucleos) if segundos > 0 else 0
        uso[pid] = (pai, nome, pct, memoria)
        cpu[nome] += pct
        if detalhado:
            ram[nome] += memoria / MB
            partes_cpu[nome].append((pid, pct))
            partes_ram[nome].append((pid, memoria / MB))
    # medidor = este processo, o iniciador do .exe (mesmo nome), os filhos e o Libre
    meus = {meu_pid}
    if meu_pid in uso:
        pai, nome = uso[meu_pid][:2]
        if pai in uso and uso[pai][1].lower() == nome.lower():
            meus.add(pai)
    meus |= {pid for pid, v in uso.items() if v[0] in meus}
    meus |= {pid for pid, v in uso.items() if v[1].lower() == "librehardwaremonitor"}
    proprio = {"cpu": sum(uso[p][2] for p in meus if p in uso),
               "ram": sum(uso[p][3] for p in meus if p in uso) / MB}
    # todos os programas, do maior para o menor; empates em ordem de nome, para a lista nao ficar pulando
    def todos(soma, partes):
        ordem = sorted(soma.items(), key=lambda x: (-round(x[1], 1), x[0].lower()))
        return [{"nome": n, "valor": v, "itens": sorted(partes[n], key=lambda x: -x[1])} for n, v in ordem]

    if not detalhado:  # ninguem vendo as listas: bastam os maiores, para o historico e o relatorio
        maiores = sorted(cpu.items(), key=lambda x: (-round(x[1], 1), x[0].lower()))[:3]
        return [{"nome": n, "valor": v, "itens": []} for n, v in maiores], [], proprio, atuais
    return todos(cpu, partes_cpu), todos(ram, partes_ram), proprio, atuais


# Uso da placa de video e memoria dedicada de cada programa.
def resumir_gpu(itens, motores, dedicada):
    """motores e dedicada vem dos contadores do Windows, com o numero do processo no nome ("pid_123_...").
    Cada processo vale o motor mais ocupado dele, como no Gerenciador de Tarefas."""
    def por_pid(valores, juntar):
        achados = {}
        for instancia, valor in valores.items():
            pid = re.match(r"pid_(\d+)_", instancia)
            if pid:
                n = int(pid.group(1))
                achados[n] = juntar(achados.get(n, 0), valor)
        return achados

    nomes = {item[0]: item[3] for item in itens}

    def programas(valores, minimo, teto):
        partes = collections.defaultdict(list)
        for pid, valor in valores.items():
            if pid in nomes and valor >= minimo:
                partes[nomes[pid]].append((pid, valor))
        lista = [{"nome": n, "valor": min(teto, sum(v for _, v in p)), "itens": sorted(p, key=lambda x: -x[1])}
                 for n, p in partes.items()]
        return sorted(lista, key=lambda x: (-round(x["valor"], 1), x["nome"].lower()))

    uso = por_pid(motores, max)
    memoria_video = {pid: v / MB for pid, v in por_pid(dedicada, lambda a, b: a + b).items()}
    return programas(uso, 0.05, 100.0), programas(memoria_video, 1, float("inf"))


# Calcula o uso total do processador.
def uso_total(anterior, atual):
    """CPU total a partir de (ocioso, nucleo incluindo ocioso, usuario)."""
    ocioso, nucleo, usuario = (b - a for a, b in zip(anterior, atual))
    total = nucleo + usuario
    return max(0.0, min(100.0, 100 * (total - ocioso) / total)) if total > 0 else None


# Le os tempos ocioso, de sistema e de usuario.
def tempos_do_sistema():
    t = (u64(), u64(), u64())
    if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in t)):
        return None
    return tuple(x.value for x in t)


# Le a memoria RAM usada.
def memoria():
    m = _MEMORIA()
    m.tamanho = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        return None, ""
    usada, total = (m.total - m.livre) / GB, m.total / GB
    return 100 * usada / total, f"{usada:.1f} de {total:.1f} GB".replace(".", ",")


# Le contadores de desempenho do Windows (discos, rede, GPU).
class Contadores:
    """Contadores de desempenho do Windows (PDH), com nomes em ingles para qualquer idioma."""
    # Registra os contadores desejados.
    def __init__(self, caminhos):
        self.pdh = ctypes.windll.pdh
        self.consulta, self.itens, self.buffers = ptr(), {}, {}
        if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.consulta)):
            raise OSError("contadores indisponiveis")
        for chave, caminho in caminhos.items():
            c = ptr()
            if not self.pdh.PdhAddEnglishCounterW(self.consulta, caminho, None, ctypes.byref(c)):
                self.itens[chave] = c
        self.pdh.PdhCollectQueryData(self.consulta)

    # Pede uma nova amostra.
    def coletar(self):
        return not self.pdh.PdhCollectQueryData(self.consulta)

    # Devolve os valores de um contador.
    def valores(self, chave):
        """{instancia: valor}"""
        c = self.itens.get(chave)
        if c is None:
            return {}
        for _ in range(3):
            tamanho, quantos = u32(0), u32(0)
            buffer = self.buffers.get(chave)
            if buffer is not None:
                tamanho.value = len(buffer)
            status = self.pdh.PdhGetFormattedCounterArrayW(
                c, 0x200, ctypes.byref(tamanho), ctypes.byref(quantos), buffer) & 0xFFFFFFFF
            if status == 0 and buffer is not None:
                itens = (_VALOR * quantos.value).from_buffer(buffer)
                return {ctypes.wstring_at(i.nome): i.valor for i in itens if i.situacao in (0, 1)}
            if status not in (0, 0x800007D2):  # 0x800007D2: precisa de mais espaco
                break
            self.buffers[chave] = ctypes.create_string_buffer(tamanho.value + 4096)
        return {}

    # Libera os contadores.
    def fechar(self):
        self.pdh.PdhCloseQuery(self.consulta)


# Calcula o uso da placa de video a partir dos motores dela.
def somar_gpu(motores):
    """Soma os processos de cada motor e devolve o motor mais ocupado."""
    soma = collections.Counter()
    for nome, valor in motores.items():
        soma[re.sub(r"^pid_\d+_", "", nome)] += valor
    return min(100.0, max(soma.values())) if soma else None


# Monta a atividade, leitura e gravacao de cada disco.
def montar_discos(ocioso, leitura, escrita):
    return [{"nome": n, "ativo": max(0.0, min(100.0, 100 - ocioso[n])),
             "leitura": leitura.get(n, 0) / MB, "escrita": escrita.get(n, 0) / MB}
            for n in sorted(ocioso) if re.fullmatch(r"[A-Za-z]:", n)]


# Linha de execucao que faz as leituras em segundo plano.
class Coletor(threading.Thread):
    """Entrega uma leitura por vez na funcao 'entregar'.
    economia: True quando nada esta visivel (le a cada 3 s).
    precisa_gpu: os contadores de GPU (os mais caros) so sao usados quando o Libre nao informa."""

    # Prepara o coletor.
    def __init__(self, entregar, precisa_gpu):
        super().__init__(daemon=True)
        self.entregar, self.precisa_gpu = entregar, precisa_gpu
        self.economia = False
        self.listas = True  # False quando as listas de programas nao estao na tela
        self.aba = "top_cpu"  # aba aberta; a placa de video so e medida por programa nas abas dela
        self.parada = threading.Event()
        self.nucleos = os.cpu_count() or 1
        self.buffer = None

    # Pede para o coletor terminar.
    def parar(self):
        self.parada.set()

    def quer_gpu(self):
        return self.listas and self.aba in ("top_gpu", "top_vram")

    # Roda o ciclo e mostra na janela qualquer erro.
    def run(self):
        try:
            self.ciclo()
        except Exception as e:  # mostra o motivo na janela em vez de parar em silencio
            self.entregar({"erro": f"A coleta de dados parou: {e}"})

    # Laco principal: mede, envia para a janela e espera.
    def ciclo(self):
        todos = ctypes.windll.kernel32.GetActiveProcessorCount(0xFFFF)
        self.nucleos = todos or self.nucleos
        try:
            gerais = Contadores({"ocioso": r"\LogicalDisk(*)\% Idle Time",
                                 "leitura": r"\LogicalDisk(*)\Disk Read Bytes/sec",
                                 "escrita": r"\LogicalDisk(*)\Disk Write Bytes/sec",
                                 "down": r"\Network Interface(*)\Bytes Received/sec",
                                 "up": r"\Network Interface(*)\Bytes Sent/sec"})
        except OSError:
            gerais = None
        video, ultima_gpu, gpu, vram = None, 0.0, None, None
        self.buffer = ctypes.create_string_buffer(512 * 1024)
        anteriores, momento_proc, proximo_proc = {}, 0.0, 0.0
        top_cpu, top_ram, proprio = [], [], None
        detalhado = True  # como as listas foram montadas na ultima vez
        por_programa, sem_gpu, top_gpu, top_vram = None, False, None, None

        # a tela precisa de algo que ainda nao foi medido? (espera 1 s para nao fazer amostra curta demais)
        def falta_medir():
            pedido = (self.listas and not detalhado) or (self.quer_gpu() and por_programa is None and not sem_gpu)
            return pedido and time.monotonic() - momento_proc >= 1

        antes = tempos_do_sistema()
        self.parada.wait(0.5)
        while not self.parada.is_set():
            inicio = time.monotonic()
            agora_t = tempos_do_sistema()
            cpu = uso_total(antes, agora_t) if antes and agora_t else None
            antes = agora_t
            ram, ram_texto = memoria()

            discos, down, up = [], None, None
            if gerais and gerais.coletar():
                discos = montar_discos(gerais.valores("ocioso"), gerais.valores("leitura"),
                                       gerais.valores("escrita"))
                recebido, enviado = gerais.valores("down"), gerais.valores("up")
                down = sum(recebido.values()) / MB if recebido else None
                up = sum(enviado.values()) / MB if enviado else None

            if not self.precisa_gpu():
                if video:
                    video.fechar()
                video, gpu, vram = None, None, None
            elif inicio - ultima_gpu >= 2:
                ultima_gpu = inicio
                if video is None:
                    try:
                        video = Contadores({"uso": r"\GPU Engine(*)\Utilization Percentage",
                                            "vram": r"\GPU Adapter Memory(*)\Dedicated Usage"})
                    except OSError:
                        video = None
                elif video.coletar():
                    gpu = somar_gpu(video.valores("uso"))
                    usados = video.valores("vram")
                    vram = max(usados.values()) / GB if usados else None

            # lista de programas a cada 3 s, ou na hora em que as listas voltam para a tela
            if not self.quer_gpu() and por_programa:  # saiu da aba: para de medir
                por_programa.fechar()
                por_programa, top_gpu, top_vram = None, None, None
            if inicio >= proximo_proc or falta_medir():
                try:
                    itens, self.buffer = lista_de_processos(self.buffer)
                    segundos = inicio - momento_proc
                    detalhado = self.listas
                    tc, tr, meu, anteriores_novos = resumir_processos(
                        itens, anteriores, segundos, self.nucleos, os.getpid(), detalhado)
                    if anteriores:  # a primeira medicao ainda nao tem comparacao
                        top_cpu, proprio = tc, meu
                    top_ram, anteriores, momento_proc = tr, anteriores_novos, inicio
                    proximo_proc = inicio + (2.9 if top_cpu else 0.9)
                    if self.quer_gpu() and not sem_gpu:
                        if por_programa is None:
                            try:
                                por_programa = Contadores({"uso": r"\GPU Engine(*)\Utilization Percentage",
                                                           "vram": r"\GPU Process Memory(*)\Dedicated Usage"})
                                proximo_proc = inicio + 0.9  # o uso so sai na segunda amostra
                            except OSError:
                                sem_gpu = True
                        elif por_programa.coletar():
                            top_gpu, top_vram = resumir_gpu(itens, por_programa.valores("uso"),
                                                            por_programa.valores("vram"))
                except OSError:
                    detalhado = self.listas  # evita repetir a tentativa a cada segundo
                    proximo_proc = inicio + 5

            self.entregar({"cpu": cpu, "ram": ram, "ram_texto": ram_texto, "gpu": gpu, "vram": vram,
                           "down": down, "up": up, "discos": discos, "top_cpu": top_cpu,
                           "top_ram": top_ram, "top_gpu": top_gpu, "top_vram": top_vram, "sem_gpu": sem_gpu,
                           "proprio": proprio})
            # espera em passos curtos, para voltar rapido ao abrir a janela ou o balao
            while not self.parada.is_set():
                falta = (3.0 if self.economia else 1.0) - (time.monotonic() - inicio)
                if falta <= 0 or falta_medir():
                    break
                self.parada.wait(min(falta, 0.25))
        for c in (gerais, video, por_programa):
            if c:
                c.fechar()
