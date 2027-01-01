"""Verifica a geração das tarefas sem registrar nada no Windows."""
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "6_instalador"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "5_localizar_arquivos"))
import modo_gamer
import motor

SID = "S-1-5-21-123-456-789-1001"


class ModoGamer(unittest.TestCase):
    def test_opcional(self):
        self.assertFalse(motor.PADRAO["gamer"])
        self.assertFalse(motor.precisa_admin({}))
        self.assertTrue(motor.precisa_admin({"gamer": True}))
        self.assertNotIn("ModoGamerRede", motor.script_admin_instalar(motor.resolver({}), SID, "", "aviso"))

    def test_escopo(self):
        script = modo_gamer.preparar(SID)
        self.assertIn(SID, script)
        self.assertNotIn("@SID@", script)
        self.assertIn("GetOwnerSid", script)
        self.assertNotIn("Unregister-ScheduledTask", script)
        self.assertNotIn('"', modo_gamer._VIGIA)
        with self.assertRaises(ValueError):
            modo_gamer.preparar(SID + "'")

    def test_remocao_isolada(self):
        with patch.object(motor, "sid_atual", return_value=SID), patch.object(motor, "executar_admin") as executar:
            motor._administrar_gamer(True)
        script = executar.call_args.args[0]
        self.assertIn("Unregister-ScheduledTask", script)
        self.assertIn("OwnerSID", script)
        self.assertNotIn("@SID@", script)
        self.assertNotIn("LibreHardwareMonitor", script)
        self.assertNotIn("Firewall", script)

    @unittest.skipUnless(shutil.which("powershell.exe") or shutil.which("pwsh"), "PowerShell ausente")
    def test_powershell(self):
        shell = shutil.which("powershell.exe") or shutil.which("pwsh")
        def rodar(codigo, entrada):
            r = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", codigo],
                               input=entrada, text=True, capture_output=True, timeout=45)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for script in (motor.script_admin_instalar(motor.resolver({"gamer": True}), SID, "", "log"),
                       modo_gamer.preparar(SID, True), modo_gamer._VIGIA):
            rodar("[void][scriptblock]::Create([Console]::In.ReadToEnd())", script)
        # Simula um jogo, a saída e o limite personalizado. Não usa registro nem cmdlets reais.
        worker = modo_gamer._VIGIA.replace("@SID@", SID)
        worker = worker[worker.index("    try {"):worker.index("    Start-Sleep")]
        rodar("$ErrorActionPreference='Stop'; & ([scriptblock]::Create([Console]::In.ReadToEnd()))",
              r"""
$k='estado'; $u='preferencia'
$estadoFake=[pscustomobject]@{Active=0;Status=''}
$cfgFake=[pscustomobject]@{DownBackLimitPct=45;DownBackLimitBps=0;DownBackLimitPctProvider='DefaultProvider'}
function Get-ItemProperty($LiteralPath) { if($LiteralPath -eq $k){$estadoFake}else{@{Auto=1}} }
function Set-ItemProperty($LiteralPath,$nome,$valor) { $estadoFake.$nome=$valor }
function Get-Process { if ($jogo) { @{Id=123} } }
function Get-CimInstance { @{Id=123} }
function Invoke-CimMethod { @{Sid='SID_TESTE'} }
function Get-DOConfig { $cfgFake }
function Set-DOPercentageMaxBackgroundBandwidth($MaxBackgroundBandwidthPercentage,[switch]$Reset) {
    if ($Reset) {$cfgFake.DownBackLimitPct=45}
    else {$cfgFake.DownBackLimitPct=$MaxBackgroundBandwidthPercentage; $cfgFake.DownBackLimitPctProvider='AdminProvider'}
}
function ciclo {
CICLO
}
$jogo=$true
ciclo
if ($cfgFake.DownBackLimitPct -ne 10 -or $estadoFake.Active -ne 1){throw 'ativar'}
$jogo=$false
ciclo
if ($cfgFake.DownBackLimitPct -ne 45 -or $estadoFake.Active -ne 0){throw 'restaurar'}
$jogo=$true
$cfgFake.DownBackLimitPct=25
ciclo
if ($cfgFake.DownBackLimitPct -ne 25 -or $estadoFake.Status -ne 'CustomLimit'){throw 'personalizado'}
""".replace("SID_TESTE", SID).replace("CICLO", worker))
