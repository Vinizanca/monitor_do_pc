# ======================================================================
# LIMPEZA: apaga arquivos temporarios antigos e desativa programas que iniciam com o Windows.
# ======================================================================
"""So mexe em pastas conhecidas, nunca segue atalhos de pasta (juncoes) e nao apaga programas."""
import ctypes, fnmatch, glob, os, stat, struct, subprocess, time

from configuracao import AQUI, DADOS

IDADE_MINIMA = 24 * 3600  # arquivos mais novos que isso podem estar em uso
ATALHO_DE_PASTA = 0x400   # FILE_ATTRIBUTE_REPARSE_POINT (juncoes e links)

# (identificador, nome, ja vem marcado, explicacao)
CATEGORIAS = (
    ("temp_usuario", "Arquivos temporários do seu usuário", True, "Sobras de programas e instaladores."),
    ("temp_windows", "Arquivos temporários do Windows", True, "Sem administrador, boa parte pode ser mantida."),
    ("internet", "Temporários da Internet", True, "Cache antigo da web. Anexos do Outlook ficam."),
    ("apps", "Temporários de apps da Store", True, "Pasta temporária de cada app e cache da Store."),
    ("edge", "Cache do Microsoft Edge", False, "Feche o Edge antes. Sites carregam do zero."),
    ("miniaturas", "Miniaturas e ícones", False, "O Windows recria; os em uso ficam."),
    ("drivers", "Sobras de drivers (NVIDIA e AMD)", False, "Arquivos extraídos pelos instaladores."),
    ("erros", "Relatórios e despejos de erro", True, "Registros de programas que travaram."),
    ("sombras", "Cache de sombreadores (DirectX)", False,
     "Jogos recriam e podem engasgar no início."),
    ("lixeira", "Lixeira", False, "Apagado da Lixeira não volta."),
)


# categorias em que so alguns nomes podem ser apagados
SOMENTE = {"miniaturas": ("thumbcache_*.db", "iconcache_*.db")}
# pastas que nunca entram, mesmo dentro de uma categoria
PRESERVAR = {"internet": ("Content.Outlook",)}  # anexos abertos e editados pelo Outlook


# pastas de cada categoria, montadas a partir das variaveis do Windows
def pastas(categoria, ambiente=os.environ):
    local, windows = ambiente.get("LOCALAPPDATA", ""), ambiente.get("SystemRoot", "")
    disco = ambiente.get("SystemDrive", "") + os.sep
    edge = (local, "Microsoft", "Edge", "User Data", "*")
    opcoes = {
        "internet": [(local, "Microsoft", "Windows", "INetCache")],
        # LocalCache de outros apps pode guardar dados deles; por isso so o da Store
        "apps": [(local, "Packages", "*", "TempState"),
                 (local, "Packages", "Microsoft.WindowsStore_8wekyb3d8bbwe", "LocalCache")],
        "edge": [edge + ("Cache", "Cache_Data"), edge + ("Code Cache",), edge + ("GPUCache",)],
        "miniaturas": [(local, "Microsoft", "Windows", "Explorer")],
        "drivers": [(disco, "NVIDIA"), (disco, "AMD")],
        "temp_usuario": [(local, "Temp")],
        "temp_windows": [(windows, "Temp")],
        "erros": [(local, "CrashDumps"), (local, "Microsoft", "Windows", "WER")],
        "sombras": [(local, "D3DSCache")],
    }
    # sem a variavel, o caminho ficaria relativo a pasta atual: nesse caso nao usa
    achadas = []
    for base, *resto in opcoes.get(categoria, ()):
        # sem a variavel do Windows, o caminho ficaria relativo ou apontaria para outra pasta
        if not os.path.isabs(base) or (categoria == "drivers" and not ambiente.get("SystemDrive")):
            continue
        if "*" in resto:
            achadas += sorted(glob.glob(os.path.join(glob.escape(base), *resto)))
        else:
            achadas.append(os.path.join(base, *resto))
    return achadas


def edge_aberto():
    try:
        import localizar
        return bool(localizar.processos_com_nome("msedge"))
    except (AttributeError, OSError):
        return True  # na duvida, nao mexe


def _atalho(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & ATALHO_DE_PASTA)


def _dentro(caminho, pasta):
    caminho, pasta = os.path.normcase(caminho), os.path.normcase(pasta)
    return caminho == pasta or caminho.startswith(pasta.rstrip(os.sep) + os.sep)


# pastas do proprio monitor, que nunca sao apagadas (ex.: copia de teste dentro de Temp)
def protegidas():
    return [os.path.realpath(p) for p in (AQUI, DADOS)]


def _antigo(info, agora):
    # criacao ou alteracao: um arquivo recem-extraido pode trazer uma data de alteracao antiga
    return agora - max(info.st_mtime, info.st_ctime) >= IDADE_MINIMA


# lista os arquivos antigos de uma pasta: [(caminho, tamanho)]
def procurar(raiz, agora=None, proteger=None, somente=(), preservar=()):
    agora = time.time() if agora is None else agora
    proteger = protegidas() if proteger is None else proteger
    achados = []
    try:
        if _atalho(os.lstat(raiz)):
            return achados  # a propria pasta aponta para outro lugar: nao mexe
    except OSError:
        return achados
    pilha = [raiz]
    while pilha:
        try:
            with os.scandir(pilha.pop()) as itens:
                for item in itens:
                    try:
                        # no Windows, DirEntry.stat nao traz tudo; lstat traz os atributos
                        info = os.lstat(item.path)
                    except OSError:
                        continue
                    if _atalho(info) or any(_dentro(os.path.realpath(item.path), p) for p in proteger):
                        continue
                    nome = item.name.lower()
                    if stat.S_ISDIR(info.st_mode):
                        # com filtro de nomes, olha so a propria pasta
                        if not somente and nome not in (p.lower() for p in preservar):
                            pilha.append(item.path)
                    elif (stat.S_ISREG(info.st_mode) and _antigo(info, agora)
                          and (not somente or any(fnmatch.fnmatch(nome, f) for f in somente))):
                        achados.append((item.path, info.st_size))
        except OSError:
            pass  # sem permissao
    return achados


# apaga o que foi achado; confere de novo cada arquivo. Devolve (apagados, bytes, mantidos)
def apagar(raiz, achados, agora=None):
    agora = time.time() if agora is None else agora
    try:
        if _atalho(os.lstat(raiz)):  # a pasta virou um atalho depois da analise
            return 0, 0, len(achados)
    except OSError:
        return 0, 0, len(achados)
    real = os.path.realpath(raiz)
    apagados = liberado = mantidos = 0
    pais = set()
    for caminho, _ in achados:
        try:
            info = os.lstat(caminho)
            pai = os.path.dirname(caminho)
            if (_atalho(info) or not stat.S_ISREG(info.st_mode) or not _antigo(info, agora)
                    or not _dentro(os.path.realpath(pai), real)):
                mantidos += 1
                continue
            os.remove(caminho)
            apagados += 1
            liberado += info.st_size
            pais.add(pai)
        except FileNotFoundError:
            pass
        except OSError:
            mantidos += 1  # em uso ou protegido
    # remove as pastas que ficaram vazias (nunca a pasta principal)
    for pai in sorted(pais, key=len, reverse=True):
        while pai != raiz and _dentro(pai, raiz):
            try:
                os.rmdir(pai)  # so funciona se estiver vazia
            except OSError:
                break
            pai = os.path.dirname(pai)
    return apagados, liberado, mantidos


# ---------- Lixeira ----------
def lixeira_tamanho():
    """(itens, bytes) da Lixeira de todos os discos."""
    class Info(ctypes.Structure):  # SHQUERYRBINFO
        _fields_ = [("cbSize", ctypes.c_uint32), ("tamanho", ctypes.c_int64), ("itens", ctypes.c_int64)]

    info = Info()
    info.cbSize = ctypes.sizeof(info)
    try:
        if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)):
            return 0, 0
    except (AttributeError, OSError):
        return 0, 0
    return info.itens, info.tamanho


def lixeira_esvaziar():
    # 7: sem pergunta, sem barra e sem som (a confirmacao e feita pelo monitor)
    return ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7) == 0


# analisa as categorias escolhidas: {id: (achados por pasta, quantidade, bytes)}
def analisar(escolhidas):
    resultado = {}
    for cat in escolhidas:
        if cat == "lixeira":
            itens, tamanho = lixeira_tamanho()
            resultado[cat] = ([], itens, tamanho)
            continue
        if cat == "edge" and edge_aberto():
            resultado[cat] = ([], 0, 0)
            continue
        grupos = [(raiz, procurar(raiz, somente=SOMENTE.get(cat, ()), preservar=PRESERVAR.get(cat, ())))
                  for raiz in pastas(cat)]
        resultado[cat] = (grupos, sum(len(a) for _, a in grupos), sum(t for _, a in grupos for _, t in a))
    return resultado


# apaga o resultado da analise. Devolve (apagados, bytes liberados, mantidos)
def limpar(resultado):
    total = [0, 0, 0]
    for cat, (grupos, quantidade, tamanho) in resultado.items():
        if cat == "lixeira":
            if quantidade and lixeira_esvaziar():
                total[0] += quantidade
                total[1] += tamanho
            elif quantidade:
                total[2] += quantidade
            continue
        if cat == "edge" and edge_aberto():  # foi aberto depois da analise
            total[2] += quantidade
            continue
        for raiz, achados in grupos:
            total = [a + b for a, b in zip(total, apagar(raiz, achados))]
    return tuple(total)


def tamanho_legivel(n):
    for unidade in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unidade}"
        n /= 1024
    return f"{n:.1f} GB".replace(".", ",")


# ---------- ferramentas do proprio Windows ----------
def _sistema(nome):
    return os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", nome)


# Limpeza de Disco: atualizacoes, Windows.old e despejos, pelo caminho que a Microsoft oferece
def abrir_limpeza_de_disco():
    subprocess.Popen([_sistema("cleanmgr.exe")])


# reduz a pasta WinSxS com o DISM; o Windows pede a permissao de administrador
def limpar_componentes():
    comando = f'/k ""{_sistema("Dism.exe")}" /online /cleanup-image /startcomponentcleanup"'
    _como_administrador(_sistema("cmd.exe"), comando)


# abre um programa do Windows pedindo a permissao de administrador
def _como_administrador(programa, argumentos):
    abrir = ctypes.windll.shell32.ShellExecuteW
    abrir.restype = ctypes.c_void_p
    if (abrir(None, "runas", programa, argumentos, None, 1) or 0) <= 32:
        raise OSError("A permissão de administrador não foi concedida.")


# Roda no PowerShell como administrador. Mostra o tamanho e so apaga se a pessoa responder S.
# Sem aspas duplas, porque vai inteiro na linha de comando (nenhum arquivo que outro programa possa trocar).
LIMPEZA_PROFUNDA = r'''
$ErrorActionPreference = 'Stop'
function Tamanho($p) {
  $s = (Get-ChildItem -LiteralPath $p -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  '{0:N0} MB' -f ($s / 1MB)
}
try {
  $baixados = Join-Path $env:SystemRoot 'SoftwareDistribution\Download'
  $entrega = Join-Path $env:SystemRoot 'ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache'
  $pendente = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired', 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending'
  if ($pendente | Where-Object { Test-Path $_ }) { throw 'Há uma atualização esperando o PC reiniciar. Reinicie e tente de novo.' }
  Write-Host ('Downloads do Windows Update: ' + (Tamanho $baixados))
  Write-Host ('Cache de Otimização de Entrega: ' + (Tamanho $entrega))
  if ((Read-Host 'Apagar? Digite S para confirmar') -ne 'S') { throw 'Cancelado. Nada foi apagado.' }
  $ligados = @(Get-Service wuauserv, bits | Where-Object { $_.Status -eq 'Running' })
  try {
    Stop-Service wuauserv, bits -Force
    if (Get-Service wuauserv, bits | Where-Object { $_.Status -ne 'Stopped' }) { throw 'O Windows Update está em uso. Tente mais tarde.' }
    Get-ChildItem -LiteralPath $baixados -Force | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host ('Downloads do Windows Update, depois: ' + (Tamanho $baixados))
  } finally {
    $ligados | Start-Service -ErrorAction SilentlyContinue
  }
  try {
    Delete-DeliveryOptimizationCache -Force
    Write-Host 'Cache de Otimização de Entrega apagado.'
  } catch {
    Write-Host ('Otimização de Entrega não foi apagada: ' + $_.Exception.Message)
  }
} catch {
  Write-Host $_.Exception.Message
}
Read-Host 'Pressione Enter para fechar'
'''


def limpeza_profunda():
    _como_administrador(_sistema(r"WindowsPowerShell\v1.0\powershell.exe"),
                        f'-NoProfile -Command "{LIMPEZA_PROFUNDA.strip()}"')


# ---------- programas que iniciam com o Windows ----------
# Usa a mesma marca do Gerenciador de Tarefas: nada e apagado e da para reativar.
_VERSAO = r"Software\Microsoft\Windows\CurrentVersion"
_APROVADOS = _VERSAO + r"\Explorer\StartupApproved" + "\\"


# primeiro byte impar = desativado; sem valor = ativado
def ativado(dados):
    return not dados or not dados[0] & 1


# conteudo gravado pelo Windows: estado (4 bytes) e data em que foi desativado (8 bytes)
def marca(ligar, agora=None):
    if ligar:
        return struct.pack("<IQ", 2, 0)
    filetime = int(((time.time() if agora is None else agora) + 11644473600) * 10_000_000)
    return struct.pack("<IQ", 3, filetime)


def _valores(raiz, chave, visao):
    import winreg
    try:
        with winreg.OpenKey(raiz, chave, 0, winreg.KEY_READ | visao) as k:
            return {n: v for n, v, _ in (winreg.EnumValue(k, i) for i in range(winreg.QueryInfoKey(k)[1]))}
    except OSError:
        return {}


# [{"nome", "comando", "ativo", "editavel", "aprovados"}]
def inicializacao():
    try:
        import winreg
    except ImportError:
        return []
    usuario, maquina, x64 = winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY
    itens = []

    def juntar(raiz, nomes, sub, editavel):
        # o Registro nao diferencia maiusculas de minusculas nos nomes
        estados = {n.lower(): v for n, v in _valores(raiz, _APROVADOS + sub, x64).items()}
        for nome, comando in nomes:
            if nome:
                itens.append({"nome": nome, "comando": str(comando), "ativo": ativado(estados.get(nome.lower())),
                              "editavel": editavel, "aprovados": _APROVADOS + sub})

    juntar(usuario, _valores(usuario, _VERSAO + r"\Run", x64).items(), "Run", True)
    juntar(maquina, _valores(maquina, _VERSAO + r"\Run", x64).items(), "Run", False)
    juntar(maquina, _valores(maquina, _VERSAO + r"\Run", winreg.KEY_WOW64_32KEY).items(), "Run32", False)
    for raiz, variavel, editavel in ((usuario, "APPDATA", True), (maquina, "ProgramData", False)):
        pasta = os.path.join(os.environ.get(variavel, ""), r"Microsoft\Windows\Start Menu\Programs\Startup")
        try:
            arquivos = [(a, os.path.join(pasta, a)) for a in os.listdir(pasta) if a.lower() != "desktop.ini"]
        except OSError:
            arquivos = []
        juntar(raiz, arquivos, "StartupFolder", editavel)
    return sorted(itens, key=lambda i: i["nome"].lower())


# ativa ou desativa um item do usuario atual
def definir(item, ligar):
    if not item["editavel"]:
        raise PermissionError("Este item vale para todos os usuários e exige administrador.")
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, item["aprovados"], 0,
                            winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
        winreg.SetValueEx(k, item["nome"], 0, winreg.REG_BINARY, marca(ligar))
    item["ativo"] = ligar
