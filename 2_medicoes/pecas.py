# ======================================================================
# PECAS DO COMPUTADOR: modelo do processador, memoria, placa de video e placa-mae.
# Le o Registro e a tabela SMBIOS da placa-mae, uma unica vez, sem PowerShell e sem WMI.
# ======================================================================
"""Identifica as pecas do computador."""
import ctypes, os, platform, re, struct

TIPOS_RAM = {0x18: "DDR3", 0x1A: "DDR4", 0x1E: "LPDDR4", 0x22: "DDR5", 0x23: "LPDDR5"}
CLASSE_VIDEO = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
# textos que os fabricantes deixam quando nao preenchem o campo
VAZIOS = ("", "unknown", "to be filled by o.e.m.", "default string", "not specified", "undefined")


# le um valor do Registro da maquina; None se nao existir
def _registro(caminho, nome):
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, caminho) as chave:
            return winreg.QueryValueEx(chave, nome)[0]
    except (ImportError, OSError):
        return None


# separa as estruturas da tabela SMBIOS em (tipo, bytes fixos, textos)
def estruturas(tabela):
    i = 0
    while i + 4 <= len(tabela):
        tipo, tamanho = tabela[i], tabela[i + 1]
        if tamanho < 4:
            return
        fim = tabela.find(b"\0\0", i + tamanho)
        if fim < 0:
            return
        textos = [t.decode("latin-1").strip() for t in tabela[i + tamanho:fim].split(b"\0")]
        yield tipo, tabela[i:i + tamanho], textos
        if tipo == 127:
            return
        i = fim + 2


# texto de numero "n" de uma estrutura, ignorando os campos nao preenchidos
def _texto(dados, textos, posicao):
    n = dados[posicao] if len(dados) > posicao else 0
    t = textos[n - 1] if 0 < n <= len(textos) else ""
    return "" if t.lower() in VAZIOS else t


# numero de 2 ou 4 bytes dentro da estrutura
def _numero(dados, posicao, formato="<H"):
    fim = posicao + struct.calcsize(formato)
    return struct.unpack_from(formato, dados, posicao)[0] if len(dados) >= fim else 0


# descobre o canal (A, B...) pelos nomes que a placa-mae da ao banco e ao encaixe; "" se ela nao informar
def canal(banco, encaixe):
    for texto in (banco, encaixe):
        achado = (re.search(r"channel[\s_-]*([a-h]|[0-7])(?![a-z0-9])", texto, re.I)
                  or re.search(r"channel([a-h])", texto, re.I) or re.search(r"DIMM[_ ]?([a-h])\d", texto, re.I))
        if achado:
            letra = achado.group(1).upper()
            return "ABCDEFGH"[int(letra)] if letra.isdigit() else letra
    return ""


# le os pentes de memoria e a placa-mae da tabela SMBIOS
def ler_smbios(tabela):
    pentes, placa = [], ""
    for tipo, d, textos in estruturas(tabela):
        if tipo == 2 and not placa:
            placa = " ".join(t for t in (_texto(d, textos, 4), _texto(d, textos, 5)) if t)
        elif tipo == 17:
            tamanho = _numero(d, 0x0C)
            if tamanho in (0, 0xFFFF):
                continue  # encaixe vazio
            if tamanho == 0x7FFF:
                mb = _numero(d, 0x1C, "<I") & 0x7FFFFFFF
            else:
                mb = (tamanho & 0x7FFF) / 1024 if tamanho & 0x8000 else tamanho
            pentes.append({"gb": mb / 1024, "tipo": TIPOS_RAM.get(d[0x12] if len(d) > 0x12 else 0, ""),
                           "mts": _numero(d, 0x20) or _numero(d, 0x15),
                           "marca": _texto(d, textos, 0x17), "modelo": _texto(d, textos, 0x1A),
                           "encaixe": _texto(d, textos, 0x10),
                           "canal": canal(_texto(d, textos, 0x11), _texto(d, textos, 0x10))})
    return pentes, placa


# pede ao Windows a tabela SMBIOS
def tabela_smbios():
    try:
        k = ctypes.windll.kernel32
        tamanho = k.GetSystemFirmwareTable(0x52534D42, 0, None, 0)  # 'RSMB'
        if not tamanho:
            return b""
        buffer = ctypes.create_string_buffer(tamanho)
        k.GetSystemFirmwareTable(0x52534D42, 0, buffer, tamanho)
        return buffer.raw[8:]  # os 8 primeiros bytes sao o cabecalho do Windows
    except (AttributeError, OSError):
        return b""


# resume os pentes: "2x 16 GB DDR4 3200 MT/s"
def resumo_ram(pentes):
    if not pentes:
        return ""
    iguais = len({p["gb"] for p in pentes}) == 1
    texto = (f"{len(pentes)}x {pentes[0]['gb']:g} GB" if iguais else
             " + ".join(f"{p['gb']:g}" for p in pentes) + " GB")
    tipo, mts = pentes[0]["tipo"], min(p["mts"] for p in pentes)
    return " ".join(x for x in (texto, tipo, f"{mts} MT/s" if mts else "") if x)


# nome e memoria de cada placa de video instalada (a com mais memoria primeiro)
def placas_de_video():
    achadas = {}
    for i in range(16):
        caminho = f"{CLASSE_VIDEO}\\{i:04d}"
        nome = _registro(caminho, "DriverDesc")
        # so placas fisicas: ignora adaptadores virtuais e o video basico do Windows
        hardware = str(_registro(caminho, "MatchingDeviceId") or "").lower()
        if not nome or not hardware.startswith("pci\\") or "basic" in nome.lower():
            continue
        memoria = (_registro(caminho, "HardwareInformation.qwMemorySize")
                   or _registro(caminho, "HardwareInformation.MemorySize") or 0)
        if isinstance(memoria, bytes):
            memoria = int.from_bytes(memoria, "little")
        achadas[nome] = max(memoria, achadas.get(nome, 0))
    return sorted(achadas.items(), key=lambda p: -p[1])


# limpa o nome comercial do processador
def nome_cpu(bruto):
    return re.sub(r"\s+", " ", re.sub(r"\((R|TM)\)", "", bruto or "", flags=re.I)).strip()


# Todas as pecas do computador.
class Pecas:
    # Le tudo uma vez.
    def __init__(self):
        self.cpu = nome_cpu(_registro(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"))
        self.threads = os.cpu_count() or 0
        self.pentes, self.placa = ler_smbios(tabela_smbios())
        self.ram = resumo_ram(self.pentes)
        self.videos = placas_de_video()
        nome, memoria = self.videos[0] if self.videos else ("", 0)
        self.gpu = nome
        self.vram = f"{memoria / 1024 ** 3:.0f} GB de memória de vídeo" if memoria >= 1024 ** 3 else ""

    # Linhas da janela "Pecas do computador": (nome, valor, detalhe que so aparece ao clicar).
    def lista(self):
        linhas = []
        if self.cpu:
            linhas.append(("Processador", f"{self.cpu} ({self.threads} threads)", ""))
        for nome, memoria in self.videos:
            gb = f" ({memoria / 1024 ** 3:.0f} GB)" if memoria >= 1024 ** 3 else ""
            linhas.append(("Placa de vídeo", nome + gb, ""))
        canais = [p["canal"] for p in self.pentes]
        for n, p in enumerate(self.pentes, 1):
            # o encaixe so aparece quando o canal nao basta para diferenciar os pentes
            lugar = [f"Canal {p['canal']}" if p["canal"] else "",
                     p["encaixe"] if not p["canal"] or canais.count(p["canal"]) > 1 else ""]
            lugar = ", ".join(x for x in lugar if x)
            partes = [f"{p['gb']:g} GB", p["tipo"], f"{p['mts']} MT/s" if p["mts"] else "", p["marca"],
                      f"({lugar})" if lugar else ""]
            linhas.append((f"Memória, pente {n}", " ".join(x for x in partes if x), p["modelo"]))
        if self.placa:
            linhas.append(("Placa-mãe", self.placa, ""))
        if os.name == "nt":
            linhas.append(("Sistema", f"Windows {platform.release()} (versão {platform.version()})", ""))
        return linhas
