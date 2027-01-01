"""Componente opcional de rede para Windows x64. Não usa arquivos do perfil na tarefa."""
import re

CHAVE = r"Software\ModoGamerRede"


def dono_local():
    """A instalação por usuário só gerencia seu próprio componente."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE) as k:
            return winreg.QueryValueEx(k, "MonitorPC")[0] == 1
    except (ImportError, OSError):
        return False


def preparar(sid, remover=False):
    if not re.fullmatch(r"S-1-(?:[0-9]+-)+[0-9]+", sid):
        raise ValueError("SID inválido")
    base = _BASE.replace("@SID@", sid)
    if remover:
        return base + _REMOVER.replace("@SID@", sid)
    # O Windows registra a ação literal. A preferência do usuário é apenas um DWORD.
    worker = _VIGIA.replace("@SID@", sid)
    return base + _INSTALAR.replace("@SID@", sid).replace("@VIGIA@", worker)


_VIGIA = r"""$ErrorActionPreference = 'Stop'
$k = 'HKLM:\Software\ModoGamerRede'
$u = 'Registry::HKEY_USERS\@SID@\Software\ModoGamerRede'
$jogos = 'RobloxPlayerBeta','cs2','FC26','FC26_Trial','FC26_Showcase','GTA5','GTA5_Enhanced','FortniteClient-Win64-Shipping','PCFish','ROB RUN'
Import-Module (Join-Path $PSHOME 'Modules\DeliveryOptimization')
while ((Get-ItemProperty -LiteralPath $k).OwnerSID -eq '@SID@') {
    try {
        $pref = Get-ItemProperty -LiteralPath $u -ErrorAction SilentlyContinue
        $jogando = $false
        if ($pref.Auto -eq 1) {
            foreach ($proc in (Get-Process -Name $jogos -ErrorAction SilentlyContinue)) {
                $p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $proc.Id)
                if ($p -and (Invoke-CimMethod -InputObject $p -MethodName GetOwnerSid).Sid -eq '@SID@') {
                    $jogando = $true
                    break
                }
            }
        }
        $estado = Get-ItemProperty -LiteralPath $k
        $msg = 'AutoGame=False'
        if ($jogando -or $estado.Active -eq 1) {
            $cfg = Get-DOConfig
            if ($estado.Active -eq 1 -and ($cfg.DownBackLimitPct -ne 10 -or $cfg.DownBackLimitPctProvider -ne 'AdminProvider')) {
                Set-ItemProperty -LiteralPath $k Active 0
                $estado.Active = 0
            }
            if ($jogando) {
                $msg = 'AutoGame=True'
                if ($estado.Active -ne 1) {
                    if ($cfg.DownBackLimitPctProvider -eq 'DefaultProvider' -and
                        $cfg.DownBackLimitPct -eq 45 -and $cfg.DownBackLimitBps -eq 0) {
                        Set-ItemProperty -LiteralPath $k Active 1
                        Set-DOPercentageMaxBackgroundBandwidth -MaxBackgroundBandwidthPercentage 10
                        if ((Get-DOConfig).DownBackLimitPct -ne 10) { throw 'Limite indisponivel' }
                    } else {
                        $msg = 'CustomLimit'
                    }
                }
            } elseif ($estado.Active -eq 1) {
                if ($cfg.DownBackLimitPctProvider -eq 'AdminProvider') {
                    Set-DOPercentageMaxBackgroundBandwidth -Reset
                }
                Set-ItemProperty -LiteralPath $k Active 0
            }
        }
        if ($estado.Status -ne $msg) { Set-ItemProperty -LiteralPath $k Status $msg }
    } catch {
        Set-ItemProperty -LiteralPath $k Status 'Error'
    }
    Start-Sleep -Seconds 10
}"""

_BASE = r"""
$nomeGamer = 'ModoGamerRede'
$marcaGamer = 'MonitorPC / Modo Gamer de rede / @SID@'
$chaveGamer = 'HKLM:\Software\ModoGamerRede'
$prefGamer = 'HKCU:\Software\ModoGamerRede'
if ([Security.Principal.WindowsIdentity]::GetCurrent().User.Value -ne '@SID@') {
    throw 'Autorize com a mesma conta que iniciou o instalador.'
}
$existente = Get-ScheduledTask -TaskPath '\' -TaskName $nomeGamer -ErrorAction SilentlyContinue
$registro = Get-ItemProperty -LiteralPath $chaveGamer -ErrorAction SilentlyContinue
if (($existente -and ($existente.Description -ne $marcaGamer -or $registro.OwnerSID -ne '@SID@')) -or
    ($registro -and $registro.OwnerSID -ne '@SID@')) {
    throw 'ModoGamerRede ja existe fora desta instalacao. Foi preservado.'
}
"""

_INSTALAR = r"""
Import-Module (Join-Path $PSHOME 'Modules\DeliveryOptimization')
Get-Command Set-DOPercentageMaxBackgroundBandwidth -ErrorAction Stop | Out-Null
$configGamer = Get-DOConfig
if ($null -eq $configGamer.DownBackLimitPct) { throw 'Windows sem suporte ao limite de rede.' }
if (!$existente) {
    $vigiaGamer = @'
@VIGIA@
'@
    $exeGamer = Join-Path $PSHOME 'powershell.exe'
    $acaoGamer = New-ScheduledTaskAction -Execute $exeGamer -WorkingDirectory $PSHOME -Argument ('-NoProfile -NonInteractive -Command "' + $vigiaGamer + '"')
    $inicioGamer = New-ScheduledTaskTrigger -AtStartup
    $opcoesGamer = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
    if (!$registro) {
        New-Item -Path $chaveGamer -ErrorAction Stop | Out-Null
        Set-ItemProperty -LiteralPath $chaveGamer OwnerSID '@SID@'
        Set-ItemProperty -LiteralPath $chaveGamer Active 0
        Set-ItemProperty -LiteralPath $chaveGamer Status 'AutoGame=False'
    }
    Register-ScheduledTask -TaskPath '\' -TaskName $nomeGamer -Description $marcaGamer -Action $acaoGamer -Trigger $inicioGamer -Settings $opcoesGamer -User 'SYSTEM' | Out-Null
}
if (!(Test-Path -LiteralPath $prefGamer)) { New-Item -Path $prefGamer | Out-Null }
if ($null -eq (Get-ItemProperty -LiteralPath $prefGamer).Auto) {
    New-ItemProperty -LiteralPath $prefGamer -Name Auto -PropertyType DWord -Value 1 | Out-Null
}
New-ItemProperty -LiteralPath $prefGamer -Name MonitorPC -PropertyType DWord -Value 1 -Force | Out-Null
Start-ScheduledTask -TaskName $nomeGamer -TaskPath '\'
"""

_REMOVER = r"""
if ($registro.OwnerSID -eq '@SID@') {
    if ($existente) {
        Disable-ScheduledTask -TaskName $nomeGamer -TaskPath '\' | Out-Null
        Stop-ScheduledTask -TaskName $nomeGamer -TaskPath '\'
        for ($i=0; $i -lt 20; $i++) {
            if ((Get-ScheduledTask -TaskName $nomeGamer -TaskPath '\').State -ne 'Running') { break }
            Start-Sleep -Milliseconds 250
        }
        if ($i -eq 20) { throw 'A tarefa de rede ainda esta em uso.' }
    }
    if ((Get-ItemProperty -LiteralPath $chaveGamer).Active -eq 1) {
        $cfg = Get-DOConfig
        if ($cfg.DownBackLimitPct -eq 10 -and $cfg.DownBackLimitPctProvider -eq 'AdminProvider') {
            Set-DOPercentageMaxBackgroundBandwidth -Reset
        }
    }
    if ($existente) { Unregister-ScheduledTask -TaskName $nomeGamer -TaskPath '\' -Confirm:$false }
    Remove-ItemProperty -LiteralPath $chaveGamer -Name Active,Status,OwnerSID -ErrorAction SilentlyContinue
    if ((Get-Item -LiteralPath $chaveGamer).ValueCount -eq 0 -and (Get-Item -LiteralPath $chaveGamer).SubKeyCount -eq 0) {
        Remove-Item -LiteralPath $chaveGamer
    }
    Remove-ItemProperty -LiteralPath $prefGamer -Name MonitorPC -ErrorAction SilentlyContinue
}
"""
