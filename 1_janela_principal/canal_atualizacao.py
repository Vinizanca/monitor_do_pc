"""Canal de atualizações de código, sem instalador e sem elevar privilégios."""
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import time
import zipfile

BASE = "https://github.com/Vinizanca/monitor_do_pc/releases/download/monitor-update/"
LIM_MANIFESTO = 64 * 1024
LIM_PACOTE = 20 * 1024 * 1024
LIM_EXPANDIDO = 40 * 1024 * 1024
ARQUIVOS_FIXOS = {"icone.ico", "LICENSE", "dados.txt", "empacotado.txt",
                  "PresentMon-2.6.0-x64.exe", "Licenca_PresentMon.txt"}
DOCUMENTOS = {"termos_de_uso.txt", "aviso_de_privacidade.txt"}


def sha256(dados):
    return hashlib.sha256(dados).hexdigest()


def ler_json(dados):
    def sem_duplicados(pares):
        resultado = {}
        for nome, valor in pares:
            if nome in resultado:
                raise ValueError("Campo duplicado.")
            resultado[nome] = valor
        return resultado
    return json.loads(dados, object_pairs_hook=sem_duplicados)


def chave_confiavel(pasta):
    """A chave fica fora de app e não pode ser trocada pelos pacotes."""
    chave = ler_json((pasta / "chave_atualizacao.json").read_bytes())
    n = chave.get("modulus")
    if (not isinstance(n, str) or not re.fullmatch(r"[0-9a-f]{768}", n)
            or int(n[0], 16) < 8 or int(n[-1], 16) % 2 != 1
            or chave.get("exponent") != 65537):
        raise ValueError("Chave de publicação inválida.")
    return bytes.fromhex(n)


def verificar_rsa(dados, assinatura, modulo):
    """RSA-3072/PKCS#1 v1.5/SHA256 com Windows CNG, sem criptografia artesanal."""
    if os.name != "nt" or len(assinatura) != 384 or len(modulo) != 384:
        return False
    from ctypes import wintypes
    dll = ctypes.WinDLL("bcrypt.dll")
    P = ctypes.c_void_p
    U = wintypes.ULONG
    status = wintypes.LONG
    dll.BCryptOpenAlgorithmProvider.argtypes = [ctypes.POINTER(P), wintypes.LPCWSTR, wintypes.LPCWSTR, U]
    dll.BCryptOpenAlgorithmProvider.restype = status
    dll.BCryptImportKeyPair.argtypes = [P, P, wintypes.LPCWSTR, ctypes.POINTER(P), P, U, U]
    dll.BCryptImportKeyPair.restype = status
    dll.BCryptVerifySignature.argtypes = [P, P, P, U, P, U, U]
    dll.BCryptVerifySignature.restype = status
    dll.BCryptDestroyKey.argtypes = [P]
    dll.BCryptCloseAlgorithmProvider.argtypes = [P, U]
    alg, chave = P(), P()
    # BCRYPT_RSAPUBLIC_BLOB, RSA1, 3072 bits, expoente e módulo big endian.
    blob = struct.pack("<6I", 0x31415352, 3072, 3, 384, 0, 0) + b"\x01\x00\x01" + modulo
    class Padding(ctypes.Structure):
        _fields_ = [("pszAlgId", wintypes.LPCWSTR)]
    try:
        if dll.BCryptOpenAlgorithmProvider(ctypes.byref(alg), "RSA", None, 0) != 0:
            return False
        if dll.BCryptImportKeyPair(alg, None, "RSAPUBLICBLOB", ctypes.byref(chave),
                                   ctypes.create_string_buffer(blob), len(blob), 0) != 0:
            return False
        resumo = hashlib.sha256(dados).digest()
        return dll.BCryptVerifySignature(chave, ctypes.byref(Padding("SHA256")),
                                         ctypes.create_string_buffer(resumo), len(resumo),
                                         ctypes.create_string_buffer(assinatura), len(assinatura), 2) == 0
    finally:
        if chave:
            dll.BCryptDestroyKey(chave)
        if alg:
            dll.BCryptCloseAlgorithmProvider(alg, 0)


def versao_local(pasta):
    arquivo = pasta / "app" / "versao_atualizacao.json"
    if not arquivo.exists():
        return 0
    numero = ler_json(arquivo.read_bytes())["sequencia"]
    if type(numero) is not int or numero < 0:
        raise ValueError("Versão local inválida.")
    return numero


def manifesto_validado(dados, assinatura, chave, atual, verificar=verificar_rsa):
    if len(dados) > LIM_MANIFESTO or len(assinatura) != 384 or not verificar(dados, assinatura, chave):
        raise ValueError("Assinatura da atualização inválida.")
    m = ler_json(dados)
    if set(m) != {"formato", "repositorio", "sequencia", "commit", "sha256",
                  "tamanho", "termos", "expira"}:
        raise ValueError("Manifesto inválido.")
    if (m["formato"] != 1 or m["repositorio"] != "Vinizanca/monitor_do_pc"
            or type(m["sequencia"]) is not int or m["sequencia"] < 1
            or type(m["tamanho"]) is not int or not 0 < m["tamanho"] <= LIM_PACOTE
            or not isinstance(m["commit"], str) or not re.fullmatch(r"[0-9a-f]{40}", m["commit"])
            or not isinstance(m["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", m["sha256"])
            or not isinstance(m["termos"], str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", m["termos"])):
        raise ValueError("Manifesto inválido.")
    if datetime.date.fromisoformat(m["expira"]) < datetime.datetime.now(datetime.timezone.utc).date():
        raise ValueError("Atualização expirada; aguarde uma publicação recente.")
    if m["sequencia"] < atual:
        raise ValueError("Atualização anterior bloqueada.")
    return m


def baixar(nome, destino, limite):
    if nome not in {"manifesto.json", "manifesto.sig", "monitor-update.zip"}:
        raise ValueError("Arquivo não autorizado.")
    # Windows fornece curl; caminho absoluto evita executáveis homônimos no PATH.
    curl = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "curl.exe"
    subprocess.run([str(curl), "-q", "--fail", "--silent", "--show-error", "--location",
                    "--max-redirs", "4", "--proto", "=https", "--proto-redir", "=https",
                    "--connect-timeout", "10", "--max-time", "60", "--max-filesize", str(limite),
                    "--output", str(destino), BASE + nome], check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if destino.stat().st_size > limite:
        raise ValueError("Download maior que o limite.")


def conferir_pacote(arquivo, m):
    if arquivo.stat().st_size != m["tamanho"] or sha256(arquivo.read_bytes()) != m["sha256"]:
        raise ValueError("Pacote adulterado ou incompleto.")


def extrair_pacote(arquivo, novo):
    """Somente scripts de nome simples e documentos, sem caminhos arbitrários."""
    nomes = set()
    total = 0
    with zipfile.ZipFile(arquivo) as z:
        for f in z.infolist():
            if (not re.fullmatch(r"(?:[a-z][a-z0-9_]*\.pyw?|termos_de_uso\.txt|aviso_de_privacidade\.txt)", f.filename)
                    or f.filename.casefold() in nomes or f.is_dir()
                    or (f.external_attr >> 16) & 0o170000 not in (0, 0o100000)
                    or re.match(r"^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])\.", f.filename, re.I)):
                raise ValueError("Conteúdo inesperado no pacote.")
            nomes.add(f.filename.casefold())
            total += f.file_size
            if len(nomes) > 100 or total > LIM_EXPANDIDO:
                raise ValueError("Pacote excede os limites.")
            (novo / f.filename).write_bytes(z.read(f))
    if not {"monitor_gui.pyw", "atualizar.py", "canal_atualizacao.py", "termos.py", *DOCUMENTOS} <= nomes:
        raise ValueError("Pacote incompleto.")


def documentos_mudaram(pasta, novo):
    return any(not (pasta / n).is_file() or
               (pasta / n).read_text(encoding="utf-8-sig") != (novo / n).read_text(encoding="utf-8-sig")
               for n in DOCUMENTOS)


def preparar(pasta):
    chave = chave_confiavel(pasta)
    estagio = Path(tempfile.mkdtemp(prefix="MonitorPC-atualizacao-", dir=pasta.parent))
    try:
        for nome, limite in (("manifesto.json", LIM_MANIFESTO), ("manifesto.sig", 384)):
            baixar(nome, estagio / nome, limite)
        m = manifesto_validado((estagio / "manifesto.json").read_bytes(),
                               (estagio / "manifesto.sig").read_bytes(), chave, versao_local(pasta))
        if m["sequencia"] == versao_local(pasta):
            shutil.rmtree(estagio)
            return None
        baixar("monitor-update.zip", estagio / "monitor-update.zip", m["tamanho"])
        conferir_pacote(estagio / "monitor-update.zip", m)
        novo = estagio / "previa"
        novo.mkdir()
        extrair_pacote(estagio / "monitor-update.zip", novo)
        return estagio, m, documentos_mudaram(pasta, novo), sha256((estagio / "manifesto.json").read_bytes())
    except Exception:
        shutil.rmtree(estagio, ignore_errors=True)
        raise


def aplicar(pasta, estagio, aceite, ciencia, hash_aprovado, verificar=verificar_rsa):
    """Revalida assinatura e pacote, prepara nova app, troca com rollback."""
    dados_manifesto = (estagio / "manifesto.json").read_bytes()
    if sha256(dados_manifesto) != hash_aprovado:
        raise ValueError("O manifesto mudou depois da confirmação.")
    m = manifesto_validado(dados_manifesto,
                           (estagio / "manifesto.sig").read_bytes(), chave_confiavel(pasta),
                           versao_local(pasta), verificar)
    if m["sequencia"] <= versao_local(pasta):
        raise ValueError("Versão já aplicada.")
    arquivo = estagio / "monitor-update.zip"
    conferir_pacote(arquivo, m)
    novo = estagio / "novo"
    anterior = estagio / "anterior"
    novo.mkdir()
    anterior.mkdir()
    app = novo / "app"
    app.mkdir()
    extrair_pacote(arquivo, app)
    mudou = documentos_mudaram(pasta, app)
    if mudou and not (aceite and ciencia):
        raise ValueError("Os novos documentos não foram aceitos.")
    for nome in ARQUIVOS_FIXOS:
        origem = pasta / "app" / nome
        if origem.is_file():
            shutil.copy2(origem, app / nome)
    if not (app / "empacotado.txt").is_file():
        raise ValueError("Instalação não reconhecida.")
    for nome in DOCUMENTOS:
        os.replace(app / nome, novo / nome)
    (app / "versao_atualizacao.json").write_text(json.dumps({"sequencia": m["sequencia"], "commit": m["commit"]}), encoding="utf-8")
    nomes = ["app"]
    if mudou:
        nomes += sorted(DOCUMENTOS) + ["aceite.txt"]
        (novo / "aceite.txt").write_text(
            f"Termos de Uso, versão {m['termos']}: aceitos.\nAviso de Privacidade, versão {m['termos']}: ciência confirmada.\n"
            f"Data e hora local: {datetime.datetime.now():%d/%m/%Y %H:%M:%S}.\nRegistro guardado somente neste computador.\n",
            encoding="utf-8-sig")
    movidos, aplicados = [], []
    try:
        for nome in nomes:
            destino = pasta / nome
            if destino.exists():
                os.replace(destino, anterior / nome)
                movidos.append(nome)
            os.replace(novo / nome, destino)
            aplicados.append(nome)
    except Exception:
        try:
            for nome in reversed(aplicados):
                os.replace(pasta / nome, novo / nome)
            for nome in reversed(movidos):
                os.replace(anterior / nome, pasta / nome)
        except OSError as e:
            raise RuntimeError(f"Falha na recuperação. Backup preservado em {anterior}.") from e
        raise


def esperar_processo(pid):
    """Usa um handle de processo; nunca encerra à força."""
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32.dll", use_last_error=True)
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.WaitForSingleObject.restype = wintypes.DWORD
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    h = k.OpenProcess(0x00100000, False, pid)
    if not h:
        # ERROR_INVALID_PARAMETER: processo já saiu; outros erros bloqueiam a troca.
        if ctypes.get_last_error() == 87:
            return
        raise OSError(ctypes.get_last_error(), "Não foi possível aguardar o monitor.")
    try:
        if k.WaitForSingleObject(h, 60000) != 0:
            raise RuntimeError("O Monitor ainda está aberto.")
    finally:
        k.CloseHandle(h)


SINAL = "MONITOR_SINAL_OK"  # variavel com o arquivo que a versao nova grava ao abrir
FALHA = "atualizacao_com_falha.json"
JA_ABERTO = 3  # codigo de saida do Monitor quando outro ja esta aberto (nao e falha da versao)


def confirmar_abertura():
    """Chamado pelo Monitor depois de abrir: avisa o auxiliar que a versao nova funciona."""
    caminho = os.environ.pop(SINAL, "")
    if not caminho:
        return
    sinal = Path(caminho)
    if sinal.name == "aberto.ok" and sinal.parent.name.startswith("MonitorPC-atualizacao-"):
        try:
            sinal.write_text("ok", encoding="utf-8")
        except OSError:
            pass


def aguardar_abertura(processo, sinal, espera=180, pausa=0.5):
    """True: abriu. False: fechou sem confirmar. None: continua rodando sem confirmar."""
    limite = time.monotonic() + espera
    while True:
        encerrou = processo.poll() is not None  # antes do sinal, para nao perder uma confirmacao final
        if sinal.is_file():
            return True
        if encerrou:
            return None if processo.poll() == JA_ABERTO else False
        if time.monotonic() >= limite:
            return None
        time.sleep(pausa)


def restaurar(pasta, estagio):
    """Devolve a versao anterior e guarda a que falhou dentro do estagio."""
    falhou = estagio / "falhou"
    falhou.mkdir(exist_ok=True)
    for antigo in list((estagio / "anterior").iterdir()):
        destino = pasta / antigo.name
        if destino.exists():
            os.replace(destino, falhou / antigo.name)
        os.replace(antigo, destino)


def marcar_falha(pasta, sequencia):
    (pasta / FALHA).write_text(json.dumps({"sequencia": sequencia}), encoding="utf-8")


def falhou_antes(pasta, sequencia):
    try:
        return ler_json((pasta / FALHA).read_bytes())["sequencia"] == sequencia
    except (OSError, ValueError, KeyError, TypeError):
        return False


def abrir_monitor(pasta, ambiente=None):
    return subprocess.Popen([str(pasta / "runtime" / "MonitorPC.exe"), "-E", "-s",
                             str(pasta / "app" / "monitor_gui.pyw")],
                            cwd=str(pasta / "app"), env=ambiente, close_fds=True)


def concluir(pasta, estagio, espera=180):
    """Abre a versao nova; so apaga a anterior depois da confirmacao. Devolve a mensagem para a pessoa."""
    sinal = estagio / "aberto.ok"
    sequencia = ler_json((estagio / "manifesto.json").read_bytes())["sequencia"]
    try:
        resultado = aguardar_abertura(abrir_monitor(pasta, dict(os.environ, **{SINAL: str(sinal)})), sinal, espera)
    except OSError:
        resultado = False
    if resultado:
        shutil.rmtree(estagio, ignore_errors=True)
        return ""
    if resultado is None:  # ainda aberto (PC lento ou travado): nao mexe, e a copia anterior fica guardada
        return ""
    try:
        restaurar(pasta, estagio)
    except OSError as e:
        return f"A versão nova não abriu e a recuperação falhou ({e}). Cópia anterior em {estagio / 'anterior'}."
    mensagem = "A versão nova não abriu. A versão anterior foi restaurada."
    try:
        marcar_falha(pasta, sequencia)
        abrir_monitor(pasta)
    except OSError as e:
        mensagem += f" Abra o Monitor novamente. {e}"
    return mensagem


def executar_auxiliar():
    import sys
    from tkinter import messagebox
    pasta = Path(sys.argv[1]).resolve()
    estagio = Path(__file__).resolve().parent
    if estagio.parent != pasta.parent or not estagio.name.startswith("MonitorPC-atualizacao-"):
        raise ValueError("Estágio inválido.")
    try:
        esperar_processo(int(sys.argv[2]))
        # O outro Monitor, se aberto, pode estar usando arquivos do pacote.
        tasklist = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tasklist.exe"
        resultado = subprocess.run([str(tasklist), "/FI", "IMAGENAME eq MonitorPC.exe", "/FO", "CSV", "/NH"],
                                   capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if b'"MonitorPC.exe"' in resultado.stdout:
            raise RuntimeError("Feche as outras janelas do Monitor antes de atualizar.")
        aplicar(pasta, estagio, sys.argv[3] == "1", sys.argv[4] == "1", sys.argv[5])
    except Exception as e:
        messagebox.showerror("Atualização não concluída", f"{e}\nArquivos de recuperação: {estagio}")
        return
    mensagem = concluir(pasta, estagio)
    if mensagem:
        messagebox.showwarning("Atualização não concluída", mensagem)


if __name__ == "__main__":
    executar_auxiliar()
