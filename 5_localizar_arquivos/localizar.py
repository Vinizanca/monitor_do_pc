# ======================================================================
# LOCALIZAR ARQUIVOS: acha o executavel de um programa e confere assinatura e SHA-256.
# ======================================================================
"""Localiza o arquivo de um programa em execucao e reune dados para conferencia.
Somente le informacoes: nunca executa nem altera o arquivo."""
import collections, ctypes, hashlib, json, os, subprocess


# Estrutura do Windows para textos.
class _UNICODE_STRING(ctypes.Structure):
    _fields_ = [("Length", ctypes.c_ushort), ("MaximumLength", ctypes.c_ushort), ("Buffer", ctypes.c_void_p)]


# Estrutura da consulta de caminho.
class _INFO_PROCESSO(ctypes.Structure):  # SYSTEM_PROCESS_ID_INFORMATION
    _fields_ = [("ProcessId", ctypes.c_void_p), ("ImageName", _UNICODE_STRING)]


# Estrutura de um item da lista de processos.
class _ENTRADA(ctypes.Structure):  # PROCESSENTRY32W
    _fields_ = [("dwSize", ctypes.c_uint32), ("cntUsage", ctypes.c_uint32), ("th32ProcessID", ctypes.c_uint32),
                ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", ctypes.c_uint32),
                ("cntThreads", ctypes.c_uint32), ("th32ParentProcessID", ctypes.c_uint32),
                ("pcPriClassBase", ctypes.c_int32), ("dwFlags", ctypes.c_uint32),
                ("szExeFile", ctypes.c_wchar * 260)]


# Acha os processos abertos com um nome.
def processos_com_nome(nome):
    """IDs dos processos abertos com esse nome (sem o .exe)."""
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    foto = k.CreateToolhelp32Snapshot(0x2, 0)
    if foto in (None, ctypes.c_void_p(-1).value):
        raise OSError("nao foi possivel listar os processos")
    alca = ctypes.c_void_p(foto)
    e = _ENTRADA()
    e.dwSize = ctypes.sizeof(e)
    achados = []
    try:
        ok = k.Process32FirstW(alca, ctypes.byref(e))
        while ok:
            exe = e.szExeFile
            if (exe[:-4] if exe.lower().endswith(".exe") else exe).lower() == nome.lower():
                achados.append(e.th32ProcessID)
            ok = k.Process32NextW(alca, ctypes.byref(e))
    finally:
        k.CloseHandle(alca)
    return achados


# Pergunta ao Windows o caminho do executavel, sem abrir o processo.
def caminho_nt(pid):
    """Caminho do executavel sem abrir o processo (funciona tambem com processos do sistema).
    Usa NtQuerySystemInformation, classe 88 (SystemProcessIdInformation)."""
    texto = ctypes.create_unicode_buffer(32767)
    info = _INFO_PROCESSO()
    info.ProcessId = pid
    info.ImageName.MaximumLength = 65532
    info.ImageName.Buffer = ctypes.cast(texto, ctypes.c_void_p)
    status = ctypes.windll.ntdll.NtQuerySystemInformation(88, ctypes.byref(info), ctypes.sizeof(info), None)
    if status != 0 or not info.ImageName.Length:
        return None
    return ctypes.wstring_at(info.ImageName.Buffer, info.ImageName.Length // 2)


# Liga os nomes internos dos discos as letras C:, D:...
def unidades():
    """{'\\Device\\HarddiskVolume3': 'C:', ...}"""
    mapa = {}
    for letra in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        destino = ctypes.create_unicode_buffer(1024)
        if ctypes.windll.kernel32.QueryDosDeviceW(letra + ":", destino, 1024):
            mapa[destino.value] = letra + ":"
    return mapa


# Transforma o caminho interno em caminho comum.
def converter(caminho, mapa):
    for aparelho, letra in mapa.items():
        if caminho.lower().startswith(aparelho.lower() + "\\"):
            return letra + caminho[len(aparelho):]
    if caminho.startswith("\\Device\\Mup\\"):  # pasta de rede
        return "\\\\" + caminho[len("\\Device\\Mup\\"):]
    return caminho


# Lista os caminhos de todos os processos de um programa.
def caminhos_do_programa(nome):
    """Retorna (lista de (caminho, quantidade), quantidade de processos sem caminho)."""
    mapa, achados, sem_caminho = unidades(), collections.Counter(), 0
    for pid in processos_com_nome(nome):
        bruto = caminho_nt(pid)
        if bruto and "\\" in bruto:
            achados[converter(bruto, mapa)] += 1
        else:
            sem_caminho += 1
    return achados.most_common(), sem_caminho


# Calcula a impressao digital do arquivo.
def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


# Consulta a assinatura digital.
def assinatura(caminho):
    """(situacao, assinante) da assinatura digital, consultada pelo Windows."""
    # o caminho vai por variavel de ambiente, nunca montado dentro do comando
    # O pythonw pode herdar PSModulePath de outra versão do PowerShell.
    shell = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32",
                         "WindowsPowerShell", "v1.0", "powershell.exe")
    comando = ("$ErrorActionPreference = 'Stop'; "
               r"Import-Module (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1'); "
               "[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false; "
               "$a = Get-AuthenticodeSignature -LiteralPath $env:MPC_ARQUIVO; "
               "@{s = [string]$a.Status; q = [string]$a.SignerCertificate.Subject} | ConvertTo-Json -Compress")
    try:
        r = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", comando],
                           env=dict(os.environ, MPC_ARQUIVO=os.fspath(caminho)), capture_output=True,
                           stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace", timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0:
            return "", ""
        d = json.loads(r.stdout)
        return d["s"], d["q"]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return "", ""


# Gera o texto da verificacao mostrado na janela.
def conferir_arquivo(caminho):
    """Textos de conferencia de um arquivo: (assinatura, sha256 ou None)."""
    situacao, quem = assinatura(caminho)
    if situacao == "Valid":
        texto = "Assinatura digital válida: " + quem.split(", O=")[0].replace("CN=", "")
    elif situacao == "NotSigned":
        texto = "Sem assinatura digital (isso sozinho não indica vírus)"
    elif situacao == "HashMismatch":
        texto = "ATENÇÃO: o conteúdo não confere com a assinatura. Verifique com o antivírus."
    elif situacao in ("", "UnknownError"):
        texto = "Não foi possível verificar a assinatura"
    else:
        texto = f"Assinatura com problema ({situacao}). Verifique com o antivírus."
    try:
        return texto, sha256(caminho)
    except OSError:
        return texto, None
