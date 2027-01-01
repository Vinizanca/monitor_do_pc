# ======================================================================
# MOTOR DO INSTALADOR: o que cada componente faz no Windows, para instalar e remover.
# ======================================================================
"""Motor do instalador do Monitor do PC: componentes, instalacao e desinstalacao.
Sem janelas: a interface (instalador.pyw) apenas chama estas funcoes."""
import datetime, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile
import localizar
import termos
import modo_gamer

NOME = "Monitor do PC"
EXE = "MonitorPC.exe"
PASTA_LIBRE = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "MonitorPC_Libre")
TAREFA = "MonitorPC_Libre"
REGRA = "MonitorPC - bloquear acesso externo 8085"
CHAVE = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\MonitorPC"
# downloads oficiais, com o SHA-256 publicado (o arquivo so e usado se o hash for identico)
LIBRE_URL = "https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip"
LIBRE_SHA256 = "086d9f1b5a99e643edc2cfaaac16051685b551e4c5ac0b32a57c58c0e529c001"
PAWNIO_URL = "https://github.com/namazso/PawnIO.Setup/releases/download/2.2.0/PawnIO_setup.exe"
PAWNIO_SHA256 = "1f519a22e47187f70a1379a48ca604981c4fcf694f4e65b734aaa74a9fba3032"
CHAVES_PAWNIO = (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\PawnIO",
                 r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\PawnIO")
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
AJUSTES_LIBRE = {"runWebServerMenuItem": "true", "listenerPort": "8085", "listenerIp": "127.0.0.1",
                 "startMinMenuItem": "true", "minTrayMenuItem": "true", "minCloseMenuItem": "true",
                 "mainboardMenuItem": "false", "ramMenuItem": "false", "powerMonitorMenuItem": "false",
                 "fanControllerMenuItem": "false", "hddMenuItem": "false", "nicMenuItem": "false",
                 "psuMenuItem": "false", "batteryMenuItem": "false", "cpuMenuItem": "true",
                 "gpuMenuItem": "true", "updateIntervalMenuItem": "3", "sensorValuesTimeWindow": "0"}

# id, nome, obrigatorio, depende de, exige administrador, resumo, detalhes
COMPONENTES = [
    dict(id="monitor", nome="Monitor do PC (programa principal)", obrigatorio=True, depende=None, admin=False,
         resumo="O programa com a janela, o balão (Ctrl+F8), o histórico e o leitor de FPS.",
         detalhe=("O QUE É: o próprio Monitor do PC (MonitorPC.exe), que inclui o PresentMon, da Intel, usado para "
                  "medir o FPS.\nONDE FICA: pasta Programas do seu usuário (AppData\\Local\\Programs\\MonitorPC), sem "
                  "precisar de administrador.\nO QUE GRAVA: o histórico de medições (historico.zip) e suas "
                  "configurações, somente no seu computador.\nSE NÃO INSTALAR: não há programa. Este item é "
                  "obrigatório.")),
    dict(id="libre", nome="LibreHardwareMonitor (temperaturas)", obrigatorio=False, depende=None, admin=False,
         resumo="Lê temperaturas e o uso exato de CPU e GPU.",
         detalhe=("O QUE É: programa livre (licença MPL 2.0) que lê os sensores do processador e da placa de vídeo.\n"
                  "COMO É INSTALADO: baixado direto da página oficial do projeto no GitHub (versão 0.9.6), conferido "
                  "por SHA-256, sem usar a Microsoft Store (funciona no Windows LTSC). É configurado para ler apenas "
                  "CPU e GPU, a cada 2 segundos, com o servidor local aberto só para este computador "
                  "(127.0.0.1:8085).\nSE NÃO INSTALAR: o monitor funciona, mas sem temperaturas.")),
    dict(id="pawnio", nome="Driver PawnIO (temperatura da CPU)", obrigatorio=False, depende="libre", admin=True,
         resumo="Driver de acesso ao hardware, necessário para a temperatura do processador.",
         detalhe=("O QUE É: driver (software com acesso de baixo nível ao hardware) usado pelo LibreHardwareMonitor "
                  "para ler a temperatura do processador. Baixado da página oficial do autor no GitHub (versão "
                  "2.2.0) e conferido por SHA-256.\nATENÇÃO: drivers têm acesso amplo ao sistema. Instale somente "
                  "se quiser a temperatura da CPU.\nSE NÃO INSTALAR: a temperatura do processador não aparece. A da "
                  "placa de vídeo e o uso continuam.")),
    dict(id="tarefa", nome="Abrir o Libre automaticamente com o monitor", obrigatorio=False, depende="libre",
         admin=True,
         resumo="Tarefa agendada que liga e desliga o Libre junto com o monitor.",
         detalhe=("O QUE FAZ: cria a tarefa agendada \"MonitorPC_Libre\", que abre o Libre como administrador "
                  "(sem perguntar a cada vez) quando você abre o monitor, e o fecha quando você fecha o monitor. "
                  "Copia o Libre para C:\\Program Files\\MonitorPC_Libre, pasta que só administradores "
                  "alteram.\nPERMISSÃO: pede administrador uma vez, na instalação.\nSE NÃO INSTALAR: abra o "
                  "LibreHardwareMonitor manualmente (como administrador) para ver as temperaturas.")),
    dict(id="grupo", nome="Permissão para medir FPS sem administrador", obrigatorio=False, depende=None, admin=True,
         resumo="Inclui sua conta no grupo \"Usuários de log de desempenho\".",
         detalhe=("O QUE FAZ: adiciona sua conta ao grupo do Windows \"Usuários de log de desempenho\" "
                  "(S-1-5-32-559), que permite ler eventos de gráficos para calcular o FPS. A mudança tem efeito "
                  "depois de sair e entrar de novo no Windows (ou reiniciar).\nPERMISSÃO: pede administrador.\n"
                  "SE NÃO INSTALAR: o FPS só funciona se você abrir o monitor como administrador.")),
    dict(id="firewall", nome="Bloquear acesso externo ao servidor de sensores", obrigatorio=False, depende="libre",
         admin=True,
         resumo="Regra de firewall que impede outros aparelhos de acessarem a porta 8085.",
         detalhe=("O QUE FAZ: cria uma regra de entrada no Firewall do Windows que bloqueia a porta TCP 8085 para "
                  "conexões externas. O próprio computador continua acessando normalmente. É uma segunda camada de "
                  "proteção, pois o servidor já escuta somente em 127.0.0.1.\nPERMISSÃO: pede administrador.\n"
                  "SE NÃO INSTALAR: nada muda no uso; apenas fica sem essa camada extra.")),
    dict(id="gamer", nome="Modo Gamer de rede", obrigatorio=False, depende=None, admin=True,
         resumo="Limita downloads da Otimização de Entrega durante jogos.",
         detalhe=("Cria a tarefa ModoGamerRede, executada como SISTEMA ao iniciar o Windows. "
                  "A cada 10 segundos verifica jogos da sua conta, mesmo com o monitor fechado. "
                  "Durante o jogo, limita downloads em segundo plano da Otimização de Entrega a 10% "
                  "no computador inteiro. Preserva limites personalizados. Não limita a Steam ou navegadores. "
                  "Controle em Otimização > Jogo e rede. Requer Windows com suporte e conta administradora.")),
    dict(id="atalho", nome="Atalho na área de trabalho", obrigatorio=False, depende=None, admin=False,
         resumo="Cria o ícone \"Monitor do PC\" na área de trabalho.",
         detalhe=("O QUE FAZ: cria o atalho \"Monitor do PC.lnk\" na sua área de trabalho.\nSE NÃO INSTALAR: abra o "
                  "programa por Aplicativos instalados ou pela pasta de instalação.")),
]
PADRAO = {c["id"]: c["id"] != "gamer" for c in COMPONENTES}


# Busca um componente pelo identificador.
def componente(id_):
    return next(c for c in COMPONENTES if c["id"] == id_)


# Aplica as dependencias entre os componentes.
def resolver(selecao):
    """Corrige a selecao: o obrigatorio sempre marcado; quem depende de um item desmarcado fica desmarcado."""
    s = {c["id"]: bool(selecao.get(c["id"], False)) or c["obrigatorio"] for c in COMPONENTES}
    for c in COMPONENTES:
        if c["depende"] and not s[c["depende"]]:
            s[c["id"]] = False
    return s


# Diz se a selecao exige administrador.
def precisa_admin(selecao):
    return any(componente(i)["admin"] and v for i, v in resolver(selecao).items())


# Onde o programa e instalado.
def pasta_instalacao():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Programs", "MonitorPC")


# Onde ficam configuracoes e sessao atual.
def pasta_dados():
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "MonitorPC")


# Pasta dos scripts do programa.
def recursos():
    """Pasta dos scripts (app): fica ao lado de runtime, o Python que roda tudo."""
    return os.path.dirname(os.path.abspath(__file__))


# Pasta do Python embutido.
def pasta_runtime():
    return os.path.dirname(os.path.abspath(sys.executable))


# Comando que abre o monitor.
def comando_do_monitor(pasta=None):
    pasta = pasta or pasta_instalacao()
    # -E -s: ignora variaveis e pacotes de um Python que o computador ja tenha
    return [os.path.join(pasta, "runtime", EXE), "-E", "-s", os.path.join(pasta, "app", "monitor_gui.pyw")]


# Nome e e-mail que aparecem nos termos.
def dados_do_responsavel():
    """(nome, e-mail) gravados no instalador durante a geracao."""
    nome, contato = "[NOME NÃO PREENCHIDO]", "[E-MAIL NÃO PREENCHIDO]"
    try:
        with open(os.path.join(recursos(), "dados.txt"), encoding="utf-8-sig") as f:
            for linha in f:
                chave, _, valor = linha.partition("=")
                if chave.strip().upper() == "NOME" and valor.strip():
                    nome = valor.strip()
                if chave.strip().upper() == "EMAIL" and valor.strip():
                    contato = valor.strip()
    except OSError:
        pass
    return nome, contato


# Termos ja preenchidos.
def texto_dos_termos():
    return termos.texto(*dados_do_responsavel())


# Informa se o instalador foi aberto como administrador.
def eh_admin():
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


# ---------- PowerShell ----------
# Protege um texto usado dentro do PowerShell.
def ps(texto):
    """Texto literal do PowerShell entre aspas simples."""
    return "'" + str(texto).replace("'", "''") + "'"


# Comando que le o script uma unica vez, confere o SHA-256 e executa o que esta na memoria.
def carregador_conferido(arquivo, conteudo):
    """Sem aspas duplas: vai inteiro na linha de comando. Se o arquivo mudar, nada e executado."""
    return ("$ErrorActionPreference = 'Stop'; "
            f"$b = [IO.File]::ReadAllBytes({ps(arquivo)}); "
            "$h = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($b)).Replace('-', ''); "
            f"if ($h -ne {ps(hashlib.sha256(conteudo).hexdigest())}) {{ exit 1 }}; "
            "& ([scriptblock]::Create([Text.Encoding]::UTF8.GetString($b).TrimStart([char]0xFEFF)))")


# Roda um trecho com permissao de administrador.
def executar_admin(script, descricao_do_erro, aceitos=(0,)):
    """Grava o script em um arquivo .ps1 legivel e o executa em um PowerShell elevado, em janela visivel
    (o Windows mostra o pedido de permissao). O elevado so executa o conteudo que conferir com o original."""
    pasta = tempfile.mkdtemp(prefix="monitorpc_admin_")
    arquivo = os.path.join(pasta, "configurar_monitor.ps1")
    try:
        conteudo = script.encode("utf-8-sig")
        with open(arquivo, "wb") as f:
            f.write(conteudo)
        argumentos = f'-NoProfile -Command "{carregador_conferido(arquivo, conteudo)}"'
        # caminho completo: o PowerShell elevado nao pode ser escolhido pelo PATH do usuario
        externo = (f"$ErrorActionPreference = 'Stop'; $p = Start-Process (Join-Path $PSHOME 'powershell.exe') "
                   f"-ArgumentList {ps(argumentos)} -Verb RunAs -Wait -PassThru; exit $p.ExitCode")
        r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", externo], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=900, creationflags=SEM_JANELA)
    except subprocess.TimeoutExpired:
        raise RuntimeError(descricao_do_erro + " (tempo esgotado)")
    except OSError as e:
        raise RuntimeError(f"{descricao_do_erro} ({e})")
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    if r.returncode not in aceitos:
        raise RuntimeError(descricao_do_erro + " Se você cancelou o pedido de permissão do Windows, isso é esperado.")
    return r.returncode


# Monta os comandos de administrador: tarefa do Libre, grupo do FPS e firewall.
def script_admin_instalar(sel, sid, pacote_libre, aviso_arquivo, instalador_pawnio=None):
    """Script elevado da instalacao, com apenas os blocos dos itens escolhidos."""
    blocos = []
    if sel["tarefa"]:
        xml = "".join(f'<add key="{k}" value="{v}" />' for k, v in AJUSTES_LIBRE.items())
        vigia = [
            'function MonitorAberto {',
            '    try { $m = [Threading.Mutex]::OpenExisting("Local\\MonitorPC_Aberto"); $m.Dispose(); $true }',
            '    catch { $false }', '}',
            'if (-not (MonitorAberto)) { exit }',
            'if (Get-Process LibreHardwareMonitor -ErrorAction SilentlyContinue) { exit }',
            '$libre = Start-Process "$PSScriptRoot\\LibreHardwareMonitor.exe" -WorkingDirectory $PSScriptRoot -PassThru',
            'while ((MonitorAberto) -and -not $libre.HasExited) { Start-Sleep -Seconds 2 }',
            'if (-not $libre.HasExited) { Stop-Process -InputObject $libre -Force }']
        vigia_ps = "@(" + ",".join(ps(l) for l in vigia) + ")"
        blocos.append(f"""
$pasta = {ps(PASTA_LIBRE)}
# o pacote e copiado para uma pasta que so administradores alteram, conferido e so entao extraido
$seguro = Join-Path $env:ProgramFiles 'MonitorPC_instalacao'
try {{
    New-Item $seguro -ItemType Directory -Force | Out-Null
    $zip = Join-Path $seguro 'libre.zip'
    Copy-Item -LiteralPath {ps(pacote_libre)} $zip -Force
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne {ps(LIBRE_SHA256)}) {{ throw 'O pacote do LibreHardwareMonitor foi alterado.' }}
    Get-Process LibreHardwareMonitor -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -like "$pasta\\*" }} | Stop-Process -Force
    Start-Sleep -Seconds 1
    if (Test-Path -LiteralPath $pasta) {{ Remove-Item -LiteralPath $pasta -Recurse -Force }}
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, $pasta)
}}
finally {{ Remove-Item -LiteralPath $seguro -Recurse -Force -ErrorAction SilentlyContinue }}
$config = '<?xml version="1.0" encoding="utf-8"?><configuration><appSettings>' + {ps(xml)} + '</appSettings></configuration>'
[IO.File]::WriteAllText("$pasta\\LibreHardwareMonitor.config", $config, (New-Object Text.UTF8Encoding $false))
Set-Content "$pasta\\vigia.ps1" -Value {vigia_ps} -Encoding ASCII
$argumentos = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{{0}}\\vigia.ps1"' -f $pasta
$acao = New-ScheduledTaskAction -Execute "$env:SystemRoot\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Argument $argumentos
$conta = New-ScheduledTaskPrincipal -UserId $eu.Name -LogonType Interactive -RunLevel Highest
$opcoes = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName {ps(TAREFA)} -Action $acao -Principal $conta -Settings $opcoes -Force | Out-Null
""")
    if sel["grupo"]:
        blocos.append("""
try { Add-LocalGroupMember -SID 'S-1-5-32-559' -Member $eu.Name; $novo = 10 }
catch { if ($_.FullyQualifiedErrorId -notlike 'MemberExists*') { throw } }
""")
    if sel["firewall"]:
        blocos.append(f"""
if (-not (Get-NetFirewallRule -DisplayName {ps(REGRA)} -ErrorAction SilentlyContinue)) {{
    New-NetFirewallRule -DisplayName {ps(REGRA)} -Direction Inbound -Protocol TCP -LocalPort 8085 -Action Block | Out-Null
}}
""")
    if sel["pawnio"] and instalador_pawnio:
        # copiado para uma pasta que so administradores alteram, conferido e so entao executado
        blocos.append(f"""
try {{
    $seguro = Join-Path $env:ProgramFiles 'MonitorPC_instalacao'
    New-Item $seguro -ItemType Directory -Force | Out-Null
    $arq = Join-Path $seguro 'PawnIO_setup.exe'
    Copy-Item -LiteralPath {ps(instalador_pawnio)} $arq -Force
    if ((Get-FileHash -LiteralPath $arq -Algorithm SHA256).Hash -ne {ps(PAWNIO_SHA256)}) {{ throw 'O arquivo do PawnIO foi alterado.' }}
    $p = Start-Process -FilePath $arq -ArgumentList '-install','-silent' -Wait -PassThru
    if (@(0, 3010) -notcontains $p.ExitCode) {{ throw "O instalador do PawnIO terminou com o codigo $($p.ExitCode)." }}
}}
catch {{ Set-Content -LiteralPath {ps(aviso_arquivo)} -Value $_.Exception.Message -Encoding UTF8 }}
finally {{ Remove-Item -LiteralPath $seguro -Recurse -Force -ErrorAction SilentlyContinue }}
""")
    if sel.get("gamer"):
        blocos.append("\ntry {\n" + modo_gamer.preparar(sid) + "\n} catch {\n"
                      "    Write-Warning $_.Exception.Message\n    $novo += 20\n}\n")
    return f"""$ErrorActionPreference = 'Stop'
try {{
    $eu = [Security.Principal.WindowsIdentity]::GetCurrent()
    $novo = 0
    if ($eu.User.Value -ne {ps(sid)}) {{ throw 'A permissao foi dada por outra conta. Use uma conta administradora do Windows.' }}
{''.join(blocos)}
    exit $novo
}}
catch {{
    try {{ Set-Content -LiteralPath {ps(aviso_arquivo)} -Value $_.Exception.Message -Encoding UTF8 }} catch {{}}
    exit 1
}}
"""


# Monta os comandos que desfazem o que exigiu administrador.
def script_admin_remover(sid, remover_grupo, aviso_arquivo, remover_pawnio=False):
    grupo = ("try { Remove-LocalGroupMember -SID 'S-1-5-32-559' -Member $eu.Name -ErrorAction Stop } catch {}\n"
             if remover_grupo else "")
    if remover_pawnio:
        grupo += """$k = Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\PawnIO', 'HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\PawnIO' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($k) {
        $c = if ($k.QuietUninstallString) { $k.QuietUninstallString } else { $k.UninstallString + ' -silent' }
        Start-Process cmd.exe -ArgumentList ('/c "' + $c + '"') -Wait
    }
    """
    return f"""$ErrorActionPreference = 'Stop'
try {{
    $eu = [Security.Principal.WindowsIdentity]::GetCurrent()
    if ($eu.User.Value -ne {ps(sid)}) {{ throw 'A permissao foi dada por outra conta.' }}
    $pasta = {ps(PASTA_LIBRE)}
    Get-Process LibreHardwareMonitor -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -like "$pasta\\*" }} | Stop-Process -Force
    Start-Sleep -Seconds 1
    Unregister-ScheduledTask -TaskName {ps(TAREFA)} -Confirm:$false -ErrorAction SilentlyContinue
    Get-NetFirewallRule -DisplayName {ps(REGRA)} -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    if (Test-Path -LiteralPath $pasta) {{ Remove-Item -LiteralPath $pasta -Recurse -Force }}
    {grupo}exit 0
}}
catch {{
    try {{ Set-Content -LiteralPath {ps(aviso_arquivo)} -Value $_.Exception.Message -Encoding UTF8 }} catch {{}}
    exit 1
}}
"""


# Identificador da conta do Windows.
def sid_atual():
    r = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                        "[Security.Principal.WindowsIdentity]::GetCurrent().User.Value"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30,
                       creationflags=SEM_JANELA)
    sid = r.stdout.strip()
    if not sid.startswith("S-1-"):
        raise RuntimeError("Não foi possível identificar sua conta do Windows.")
    return sid


# Le a mensagem de erro do trecho de administrador.
def aviso_do_admin(arquivo, padrao):
    try:
        with open(arquivo, encoding="utf-8-sig") as f:
            return f.read().strip() or padrao
    except OSError:
        return padrao


# ---------- downloads (sem Microsoft Store nem winget) ----------
# Baixa um arquivo oficial e so o aceita se o SHA-256 for o esperado.
def baixar(url, sha256, destino):
    curl = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
    try:
        if os.path.exists(curl):  # usa os certificados do proprio Windows
            r = subprocess.run([curl, "-L", "--fail", "--silent", "--show-error", "--max-time", "600", "-o", destino, url],
                               capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL,
                               timeout=660, creationflags=SEM_JANELA)
            if r.returncode != 0:
                raise RuntimeError(f"Falha no download (verifique a internet). {r.stderr.strip()[-200:]}")
        else:  # o Python embutido nao leva a criptografia propria; o curl vem no Windows 10 1803 ou mais novo
            raise RuntimeError("Este Windows não tem o curl.exe (necessário o Windows 10 versão 1803 ou mais novo).")
        if localizar.sha256(destino) != sha256.lower():
            os.remove(destino)
            raise RuntimeError("O arquivo baixado não confere com o original e foi descartado.")
    except subprocess.TimeoutExpired:
        raise RuntimeError("O download demorou demais.")


# Baixa o Libre e o extrai dentro da pasta do programa.
def obter_libre(pasta):
    destino = os.path.join(pasta, "libre")
    pacote = os.path.join(pasta, "libre.zip")
    baixar(LIBRE_URL, LIBRE_SHA256, pacote)
    try:
        with zipfile.ZipFile(pacote) as z:
            z.extractall(destino)
    except PermissionError:
        raise RuntimeError("Feche o LibreHardwareMonitor e tente de novo.")
    # o ZIP fica ate o fim da instalacao: a etapa de administrador confere e extrai a partir dele
    if not os.path.exists(os.path.join(destino, "LibreHardwareMonitor.exe")):
        raise RuntimeError("O pacote não contém o LibreHardwareMonitor.")
    return destino


# Informa se o driver PawnIO ja esta instalado.
def pawnio_instalado():
    try:
        import winreg
    except ImportError:
        return False
    for chave in CHAVES_PAWNIO:
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, chave, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY))
            return True
        except OSError:
            pass
    return False


# Configura o Libre para consumir pouco e ficar so neste computador.
def gravar_config_libre(pasta):
    xml = "".join(f'<add key="{k}" value="{v}" />' for k, v in AJUSTES_LIBRE.items())
    with open(os.path.join(pasta, "LibreHardwareMonitor.config"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="utf-8"?><configuration><appSettings>{xml}</appSettings></configuration>')


# Cria o atalho na area de trabalho.
def criar_atalho(destino_exe, argumentos, pasta, icone):
    comando = ("$a = (New-Object -ComObject WScript.Shell).CreateShortcut("
               "(Join-Path ([Environment]::GetFolderPath('Desktop')) 'Monitor do PC.lnk')); "
               f"$a.TargetPath = {ps(destino_exe)}; $a.Arguments = {ps(argumentos)}; "
               f"$a.WorkingDirectory = {ps(pasta)}; $a.IconLocation = {ps(icone)}; $a.Save()")
    r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", comando], capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=60, creationflags=SEM_JANELA)
    if r.returncode != 0:
        raise RuntimeError("Não foi possível criar o atalho.")


# Apaga o atalho.
def remover_atalho():
    comando = ("$c = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Monitor do PC.lnk'; "
               "if (Test-Path -LiteralPath $c) { Remove-Item -LiteralPath $c }")
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", comando], capture_output=True,
                   stdin=subprocess.DEVNULL, timeout=60, creationflags=SEM_JANELA)


# Faz o programa aparecer em "Aplicativos instalados".
def registrar_desinstalacao(pasta, versao_exe):
    import winreg
    desinstalador = (f'"{os.path.join(pasta, "runtime", "pythonw.exe")}" '
                     f'-E -s "{os.path.join(pasta, "app", "instalador.pyw")}" --desinstalar')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CHAVE) as k:
        for nome, valor in (("DisplayName", NOME), ("DisplayVersion", termos.VERSAO),
                            ("Publisher", dados_do_responsavel()[0]), ("InstallLocation", pasta),
                            ("DisplayIcon", os.path.join(pasta, "app", "icone.ico")),
                            ("UninstallString", desinstalador)):
            winreg.SetValueEx(k, nome, 0, winreg.REG_SZ, valor)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)


# Tira o programa dessa lista.
def remover_registro():
    import winreg
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CHAVE)
    except OSError:
        pass


# ---------- atualização manual ----------
def instalacao_existente():
    """Reconhece a instalação local, sem acessar a rede nem alterar arquivos."""
    pasta = pasta_instalacao()
    return (os.path.isfile(os.path.join(pasta, "runtime", EXE)) and
            os.path.isfile(os.path.join(pasta, "app", "monitor_gui.pyw")))


def atualizar_instalacao(aceite, ciencia, avisar, passo, adicionar_gamer=False):
    """Preserva componentes. Só inclui o Modo Gamer se a pessoa optar por ele."""
    if not termos.pode_avancar(aceite, ciencia):
        raise RuntimeError("Aceite os Termos de Uso e confirme a ciência do Aviso de Privacidade.")
    if not instalacao_existente():
        raise RuntimeError("Instalação não encontrada. Abra novamente o instalador.")
    pasta = pasta_instalacao()
    info = ler_registro_instalado()
    if not isinstance(info, dict) or not isinstance(info.get("componentes"), list):
        raise RuntimeError("O registro da instalação está incompleto. A atualização não foi iniciada.")
    if os.name == "nt" and localizar.processos_com_nome(EXE):
        raise RuntimeError("Feche o Monitor do PC normalmente antes de atualizar e tente novamente.")
    avisos = []
    # O estágio e o backup ficam ao lado da instalação, no mesmo volume.
    temporaria = tempfile.mkdtemp(prefix="MonitorPC-atualizacao-", dir=os.path.dirname(pasta))
    novo = os.path.join(temporaria, "novo")
    anterior = os.path.join(temporaria, "anterior")
    os.makedirs(novo)
    os.makedirs(anterior)
    movidos, aplicados = [], []
    guardar_backup = False
    try:
        avisar("Preparando os arquivos da atualização...")
        passo(0, 3)
        if not os.path.isfile(os.path.join(recursos(), "monitor_gui.pyw")) or not os.path.isfile(os.path.join(pasta_runtime(), "pythonw.exe")):
            raise RuntimeError("O instalador está incompleto.")
        shutil.copytree(pasta_runtime(), os.path.join(novo, "runtime"))
        shutil.copytree(recursos(), os.path.join(novo, "app"), ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(os.path.join(novo, "runtime", "pythonw.exe"), os.path.join(novo, "runtime", EXE))
        versao = os.path.join(pasta, "app", "versao_atualizacao.json")
        if os.path.isfile(versao):  # mantem a protecao contra voltar a um pacote antigo
            shutil.copy2(versao, os.path.join(novo, "app"))
        conferir_presentmon(os.path.join(novo, "app"))
        nome, contato = dados_do_responsavel()
        documentos = {
            "termos_de_uso.txt": termos.texto_uso(nome, contato),
            "aviso_de_privacidade.txt": termos.aviso_privacidade(nome, contato),
            "aceite.txt": (f"Termos de Uso, versão {termos.VERSAO}: aceitos.\n"
                           f"Aviso de Privacidade, versão {termos.VERSAO}: ciência confirmada.\n"
                           f"Data e hora local: {datetime.datetime.now():%d/%m/%Y %H:%M:%S}.\n"
                           "Registro guardado somente neste computador. Não é consentimento genérico.\n"),
        }
        for arquivo, texto in documentos.items():
            with open(os.path.join(novo, arquivo), "w", encoding="utf-8-sig") as f:
                f.write(texto)
        with open(os.path.join(novo, "instalado.json"), "w", encoding="utf-8") as f:
            json.dump({**info, "versao": termos.VERSAO}, f)
        avisar("Substituindo somente o programa e os documentos...")
        passo(1, 3)
        guardar_backup = True  # preserva a cópia mesmo se houver interrupção abrupta
        for nome in ("runtime", "app", *documentos, "instalado.json"):
            destino = os.path.join(pasta, nome)
            if os.path.lexists(destino):
                os.replace(destino, os.path.join(anterior, nome))
                movidos.append(nome)
            os.replace(os.path.join(novo, nome), destino)
            aplicados.append(nome)
        guardar_backup = False
    except Exception as e:
        # Restaura os arquivos anteriores em caso de falha durante a troca.
        try:
            for nome in reversed(aplicados):
                os.replace(os.path.join(pasta, nome), os.path.join(novo, nome))
            for nome in reversed(movidos):
                os.replace(os.path.join(anterior, nome), os.path.join(pasta, nome))
            guardar_backup = False
        except OSError as rollback:
            guardar_backup = True
            raise RuntimeError(f"A atualização falhou e o backup foi preservado em {temporaria}: {rollback}") from e
        raise RuntimeError(f"A atualização foi cancelada; os arquivos anteriores foram preservados. {e}") from e
    finally:
        if not guardar_backup:
            shutil.rmtree(temporaria, ignore_errors=True)
    passo(2, 3)
    if os.name == "nt":
        try:
            registrar_desinstalacao(pasta, termos.VERSAO)
        except OSError as e:
            avisos.append(f"Registro da instalação: {e}")
    avisar("Histórico, configurações e componentes opcionais preservados.")
    if adicionar_gamer and not modo_gamer.dono_local():
        avisar("Configurando o Modo Gamer de rede...")
        try:
            _administrar_gamer(False)
            if "gamer" not in info["componentes"]:
                info["componentes"].append("gamer")
                info["versao"] = termos.VERSAO
                with tempfile.NamedTemporaryFile("w", dir=pasta, encoding="utf-8", delete=False) as registro:
                    json.dump(info, registro)
                os.replace(registro.name, os.path.join(pasta, "instalado.json"))
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            avisos.append(f"Modo Gamer: {e}")
    passo(3, 3)
    return avisos


def _administrar_gamer(remover):
    # Atualização e remoção isoladas não devem tocar no Libre ou no firewall.
    script = "$ErrorActionPreference = 'Stop'\n" + modo_gamer.preparar(sid_atual(), remover)
    executar_admin(script + "\nexit 0\n", "Operação do Modo Gamer não concluída. Confira a tarefa, a conta e o suporte do Windows.")


# ---------- instalacao ----------
# Executa todas as etapas da instalacao.
def instalar(selecao, avisar, passo):
    """avisar(texto): mensagem de andamento. passo(i, total): progresso.
    Retorna a lista de avisos (itens opcionais que falharam). Levanta RuntimeError se o essencial falhar."""
    sel = resolver(selecao)
    pasta = pasta_instalacao()
    avisos, feito = [], {"pawnio": False, "grupo": False, "versao": termos.VERSAO}
    etapas = ["monitor"] + [i for i in ("libre", "pawnio") if sel[i]] + \
             (["admin"] if precisa_admin(sel) else []) + (["atalho"] if sel["atalho"] else []) + ["final"]
    n = [0]

    def avancar(texto):
        avisar(texto)
        passo(n[0], len(etapas))
        n[0] += 1

    def opcional(nome, funcao):
        try:
            funcao()
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            avisos.append(f"{nome}: {e}")
            avisar(f"AVISO - {nome}: {e}")

    avancar("Copiando o Monitor do PC...")
    try:
        os.makedirs(pasta, exist_ok=True)
        if not os.path.exists(os.path.join(recursos(), "monitor_gui.pyw")) or \
                not os.path.exists(os.path.join(pasta_runtime(), "pythonw.exe")):
            raise RuntimeError("O instalador está incompleto (arquivos do programa não encontrados).")
        conferir_presentmon(recursos())  # antes de copiar qualquer executável
        shutil.copytree(pasta_runtime(), os.path.join(pasta, "runtime"), dirs_exist_ok=True)
        shutil.copytree(recursos(), os.path.join(pasta, "app"), dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        # o Python do programa recebe o nome MonitorPC.exe: assim aparece com esse nome no Gerenciador de Tarefas
        shutil.copy2(os.path.join(pasta, "runtime", "pythonw.exe"), os.path.join(pasta, "runtime", EXE))
        nome, contato = dados_do_responsavel()
        with open(os.path.join(pasta, "termos_de_uso.txt"), "w", encoding="utf-8-sig") as f:
            f.write(termos.texto_uso(nome, contato))
        with open(os.path.join(pasta, "aviso_de_privacidade.txt"), "w", encoding="utf-8-sig") as f:
            f.write(termos.aviso_privacidade(nome, contato))
        with open(os.path.join(pasta, "aceite.txt"), "w", encoding="utf-8-sig") as f:
            f.write(f"Termos de Uso, versão {termos.VERSAO}: aceitos.\n"
                    f"Aviso de Privacidade, versão {termos.VERSAO}: ciência confirmada.\n"
                    f"Data e hora local: {datetime.datetime.now():%d/%m/%Y %H:%M:%S}.\n"
                    "Registro guardado somente neste computador. Não é consentimento genérico.\n")
    except PermissionError:
        raise RuntimeError("Não foi possível gravar o Monitor do PC. Feche o programa, se estiver aberto, e tente de novo.")
    except OSError as e:
        raise RuntimeError(f"Não foi possível gravar o Monitor do PC: {e}")

    origem_libre, instalador_pawnio = None, None
    if sel["libre"]:
        def libre():
            nonlocal origem_libre
            origem_libre = obter_libre(pasta)
            gravar_config_libre(origem_libre)
        avancar("Baixando o LibreHardwareMonitor da página oficial...")
        opcional("LibreHardwareMonitor", libre)
        if not origem_libre:
            sel = resolver({**sel, "libre": False})
    pawnio_antes = pawnio_instalado()
    if sel["pawnio"]:
        def driver():
            nonlocal instalador_pawnio
            destino = os.path.join(pasta, "PawnIO_setup.exe")
            baixar(PAWNIO_URL, PAWNIO_SHA256, destino)
            instalador_pawnio = destino
        if pawnio_antes:
            sel["pawnio"] = False
            avisar("O driver PawnIO já está instalado.")
        else:
            avancar("Baixando o driver PawnIO da página oficial...")
            opcional("PawnIO", driver)
            sel["pawnio"] = bool(instalador_pawnio)

    if precisa_admin(sel):
        avancar("Aguardando a permissão de administrador do Windows...")

        def administrador():
            sid = sid_atual()
            aviso = os.path.join(tempfile.gettempdir(), f"monitorpc_aviso_{os.getpid()}.txt")
            try:
                codigo = executar_admin(script_admin_instalar(sel, sid, os.path.join(pasta, "libre.zip"), aviso, instalador_pawnio),
                                        "A configuração de administrador não foi concluída.", (0, 10, 20, 30))
                if codigo >= 20:
                    avisos.append("Modo Gamer não instalado. Verifique se já existe uma tarefa externa ou se o Windows oferece suporte.")
                feito["grupo"] = sel["grupo"] and codigo % 20 == 10  # so desfaz o que este instalador fez
                if sel["pawnio"]:
                    feito["pawnio"] = pawnio_instalado()
                    if not feito["pawnio"]:
                        avisos.append("PawnIO: " + aviso_do_admin(aviso, "o driver não foi instalado."))
            except RuntimeError as e:
                feito["falhou"] = [i for i, v in sel.items() if v and i != "gamer" and componente(i)["admin"]]
                raise RuntimeError(aviso_do_admin(aviso, str(e)))
            finally:
                try:
                    os.remove(aviso)
                except OSError:
                    pass
        opcional("Configurações de administrador", administrador)
    for sobra in (instalador_pawnio, os.path.join(pasta, "libre.zip")):
        if sobra and os.path.exists(sobra):
            os.remove(sobra)

    if sel["atalho"]:
        avancar("Criando o atalho...")
        comando = comando_do_monitor(pasta)
        opcional("Atalho", lambda: criar_atalho(comando[0], f'-E -s "{comando[-1]}"', os.path.dirname(comando[-1]),
                                                os.path.join(pasta, "app", "icone.ico")))

    avancar("Finalizando...")
    try:
        if os.name == "nt":  # entrada em "Aplicativos instalados"
            registrar_desinstalacao(pasta, termos.VERSAO)
        sel["gamer"] = modo_gamer.dono_local()
        feito["componentes"] = [i for i, v in sel.items() if v]
        with open(os.path.join(pasta, "instalado.json"), "w", encoding="utf-8") as f:
            json.dump(feito, f)
    except OSError as e:
        avisos.append(f"Registro da instalação: {e}")
    passo(len(etapas), len(etapas))
    return avisos


# ---------- adicionar componentes depois ----------
def componentes_disponiveis():
    """O que ainda pode ser adicionado (o Modo Gamer tem opcao propria)."""
    info = ler_registro_instalado()
    feitos, falhos = info.get("componentes"), info.get("falhou", [])
    if not isinstance(feitos, list):
        return []
    def falta(i):
        if i == "pawnio":  # o driver e conferido no proprio Windows
            return not pawnio_instalado()
        return i not in feitos or i in falhos

    return [c["id"] for c in COMPONENTES if c["id"] not in ("monitor", "gamer") and falta(c["id"])]


def adicionar_componentes(escolhidos, avisar, passo):
    """Instala somente o que foi escolhido, sem copiar o programa de novo."""
    pasta = pasta_instalacao()
    info = ler_registro_instalado()
    if not instalacao_existente() or not isinstance(info.get("componentes"), list):
        raise RuntimeError("Instalação não encontrada ou registro incompleto.")
    feitos = set(info["componentes"])
    falhos = set(info.get("falhou", []))
    novos = [i for i in componentes_disponiveis() if i in escolhidos]
    # quem depende do Libre so entra se ele ja existe ou foi escolhido junto
    if "libre" not in novos and ("libre" not in feitos or "libre" in falhos):
        novos = [i for i in novos if componente(i)["depende"] != "libre"]
    sel = {c["id"]: c["id"] in novos for c in COMPONENTES}
    avisos, falhas = [], set()
    pacote, driver = os.path.join(pasta, "libre.zip"), os.path.join(pasta, "PawnIO_setup.exe")
    try:
        passo(0, 3)
        if sel["libre"] or sel["tarefa"]:  # a tarefa extrai o pacote conferido
            avisar("Baixando o LibreHardwareMonitor da página oficial...")
            try:
                gravar_config_libre(obter_libre(pasta))
            except (RuntimeError, OSError) as e:
                avisos.append(f"LibreHardwareMonitor: {e}")
                falhas.update(i for i in ("libre", "tarefa") if sel[i])
                for i in ("libre", "tarefa", "pawnio", "firewall"):
                    if i == "tarefa" or "libre" not in feitos:
                        sel[i] = False
        if sel["pawnio"]:
            avisar("Baixando o driver PawnIO da página oficial...")
            try:
                baixar(PAWNIO_URL, PAWNIO_SHA256, driver)
            except (RuntimeError, OSError) as e:
                avisos.append(f"PawnIO: {e}")
                falhas.add("pawnio")
                sel["pawnio"] = False
        passo(1, 3)
        administrativos = [i for i, v in sel.items() if v and componente(i)["admin"]]
        if administrativos:
            avisar("Aguardando a permissão de administrador do Windows...")
            aviso = os.path.join(tempfile.gettempdir(), f"monitorpc_aviso_{os.getpid()}.txt")
            try:
                codigo = executar_admin(
                    script_admin_instalar(sel, sid_atual(), pacote, aviso, driver if sel["pawnio"] else None),
                    "A configuração de administrador não foi concluída.", (0, 10))
                info["grupo"] = bool(info.get("grupo")) or (sel["grupo"] and codigo == 10)
                if sel["pawnio"]:
                    if pawnio_instalado():
                        info["pawnio"] = True
                    else:
                        falhas.add("pawnio")
                        avisos.append("PawnIO: " + aviso_do_admin(aviso, "o driver não foi instalado."))
            except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                avisos.append(aviso_do_admin(aviso, str(e)))
                falhas.update(administrativos)  # pode ter ficado pela metade: registrar e permitir repetir
            finally:
                if os.path.exists(aviso):
                    os.remove(aviso)
        if sel["atalho"]:
            comando = comando_do_monitor(pasta)
            try:
                criar_atalho(comando[0], f'-E -s "{comando[-1]}"', os.path.dirname(comando[-1]),
                             os.path.join(pasta, "app", "icone.ico"))
            except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                avisos.append(f"Atalho: {e}")
                falhas.add("atalho")
        passo(2, 3)
    finally:
        for sobra in (pacote, driver):
            if os.path.exists(sobra):
                os.remove(sobra)
    # o que falhou no administrador fica registrado, para o desinstalador limpar restos
    tentados = {i for i, v in sel.items() if v}
    info["componentes"] = [c["id"] for c in COMPONENTES if c["id"] in feitos | tentados]
    info["falhou"] = sorted((falhos - tentados) | falhas)
    with open(os.path.join(pasta, "instalado.json"), "w", encoding="utf-8") as f:
        json.dump(info, f)
    passo(3, 3)
    return avisos


# ---------- desinstalacao ----------
# Le o que foi instalado.
def ler_registro_instalado():
    try:
        with open(os.path.join(pasta_instalacao(), "instalado.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def e_historico(nome):
    return re.fullmatch(r"historico(_(arquivo|danificado)_[0-9_]+)?\.zip", nome.lower()) is not None


# Remove o programa.
def desinstalar(apagar_historico, remover_programas, avisar, passo):
    pasta = pasta_instalacao()
    info = ler_registro_instalado()
    comps = info.get("componentes", [])
    avisos = []
    total = 5
    avisar("Fechando o monitor, se estiver aberto...")
    subprocess.run(["taskkill", "/im", EXE, "/f"], capture_output=True, creationflags=SEM_JANELA)
    passo(1, total)
    if "gamer" in comps or modo_gamer.dono_local():
        avisar("Restaurando a configuração de rede e removendo a tarefa do Modo Gamer...")
        _administrar_gamer(True)  # se o UAC for cancelado, manter o desinstalador para nova tentativa
    tirar_pawnio = remover_programas and bool(info.get("pawnio"))
    if tirar_pawnio or any(c in comps for c in ("tarefa", "firewall", "grupo")) or os.path.isdir(PASTA_LIBRE):
        avisar("Aguardando a permissão de administrador do Windows...")
        aviso = os.path.join(tempfile.gettempdir(), f"monitorpc_aviso_{os.getpid()}.txt")
        try:
            executar_admin(script_admin_remover(sid_atual(), bool(info.get("grupo")), aviso, tirar_pawnio),
                           "A remoção das configurações de administrador não foi concluída.")
        except RuntimeError as e:
            avisos.append(aviso_do_admin(aviso, str(e)))
        finally:
            try:
                os.remove(aviso)
            except OSError:
                pass
    passo(2, total)
    avisar("Removendo atalho e arquivos...")
    remover_atalho()
    passo(3, total)
    if os.path.isdir(pasta) and os.path.exists(os.path.join(pasta, "instalado.json")):
        for nome in os.listdir(pasta):
            caminho = os.path.join(pasta, nome)
            if e_historico(nome) and not apagar_historico:
                continue
            if nome.lower() in ("runtime", "app"):  # estao em uso agora: saem quando a janela fechar
                continue
            try:
                shutil.rmtree(caminho) if os.path.isdir(caminho) else os.remove(caminho)
            except OSError as e:
                avisos.append(f"{nome}: {e}")
    if apagar_historico:
        shutil.rmtree(pasta_dados(), ignore_errors=True)
    passo(4, total)
    remover_registro()
    passo(total, total)
    return avisos


# Apaga os arquivos que ainda estavam em uso.
def agendar_limpeza_final():
    """Ao fechar a janela da desinstalacao: apaga o Python e os scripts em uso e a pasta, se ficou vazia."""
    pasta = os.path.abspath(pasta_instalacao())
    if os.path.normcase(os.path.abspath(sys.executable)).startswith(os.path.normcase(pasta) + os.sep):
        subprocess.Popen(f'cmd.exe /c "timeout /t 4 /nobreak >nul & rmdir /s /q "{pasta}\\runtime" & '
                         f'rmdir /s /q "{pasta}\\app" & rmdir "{pasta}""', creationflags=SEM_JANELA, close_fds=True)


# Manter em sincronia com o SHA-256 conferido no fluxo Gerar instalador.
PRESENTMON_SHA256 = "b2a706bc6ad475749e3b7e3409263aa1e6906d45bdcf993f6dbc0f660188f1af"


def conferir_presentmon(pasta_app):
    """Falha antes da troca da instalação. Nunca apaga o leitor da versão anterior."""
    arquivos = glob.glob(os.path.join(glob.escape(os.fspath(pasta_app)), "PresentMon*.exe"))
    if len(arquivos) != 1:
        raise RuntimeError("Pacote incompleto ou ambíguo. Era esperado um único executável do PresentMon.")
    arquivo = arquivos[0]
    if localizar.sha256(arquivo) != PRESENTMON_SHA256:
        raise RuntimeError("O SHA-256 do PresentMon não corresponde ao pacote aprovado.")
    situacao, quem = localizar.assinatura(arquivo)
    if not situacao:
        raise RuntimeError("O Windows não conseguiu verificar a assinatura do PresentMon. "
                           "Verifique o módulo Microsoft.PowerShell.Security e tente novamente.")
    if situacao != "Valid" or "o=intel corporation" not in {p.strip().casefold() for p in quem.split(",")}:
        raise RuntimeError("O PresentMon não tem uma assinatura válida da Intel Corporation.")
