"""Retorno à versão anterior e conferência do que é executado como administrador."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
for pasta in ("1_janela_principal", "5_localizar_arquivos", "6_instalador"):
    sys.path.insert(0, str(ROOT / pasta))
import canal_atualizacao as c
import motor

SID = "S-1-5-21-123-456-789-1001"


class Retorno(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name) / "MonitorPC"
        self.estagio = Path(tmp.name) / "MonitorPC-atualizacao-teste"
        for base, texto in ((self.pasta, "novo"), (self.estagio / "anterior", "anterior")):
            (base / "app").mkdir(parents=True)
            (base / "app" / "monitor_gui.pyw").write_text(texto)
        (self.estagio / "manifesto.json").write_text(json.dumps({"sequencia": 7}))
        (self.pasta / "historico.zip").write_bytes(b"historico")

    def atual(self):
        return (self.pasta / "app" / "monitor_gui.pyw").read_text()

    def processo(self, codigo):
        return Mock(poll=Mock(return_value=codigo))

    def test_versao_que_nao_abre_e_desfeita(self):
        with patch.object(c, "abrir_monitor", return_value=self.processo(1)) as abrir:
            mensagem = c.concluir(self.pasta, self.estagio)
        self.assertIn("restaurada", mensagem)
        self.assertEqual(self.atual(), "anterior")
        self.assertEqual(abrir.call_count, 2)  # a nova e, depois, a anterior
        self.assertTrue(c.falhou_antes(self.pasta, 7))
        self.assertFalse(c.falhou_antes(self.pasta, 8))
        self.assertEqual((self.pasta / "historico.zip").read_bytes(), b"historico")

    def test_confirmacao_apaga_a_copia(self):
        def abrir(pasta, ambiente=None):
            with patch.dict(os.environ, ambiente):
                c.confirmar_abertura()
            return self.processo(0)
        with patch.object(c, "abrir_monitor", side_effect=abrir):
            self.assertEqual(c.concluir(self.pasta, self.estagio), "")
        self.assertEqual(self.atual(), "novo")
        self.assertFalse(self.estagio.exists())

    def test_ainda_aberto_sem_confirmar_nao_mexe(self):
        with patch.object(c, "abrir_monitor", return_value=self.processo(None)):
            self.assertEqual(c.concluir(self.pasta, self.estagio, espera=0), "")
        self.assertEqual(self.atual(), "novo")
        self.assertTrue((self.estagio / "anterior" / "app").is_dir())

    def test_sinal_so_no_estagio(self):
        fora = self.pasta / "aberto.ok"
        with patch.dict(os.environ, {c.SINAL: str(fora)}):
            c.confirmar_abertura()
        self.assertFalse(fora.exists())


class Administrador(unittest.TestCase):
    def test_libre_conferido_antes_de_extrair(self):
        script = motor.script_admin_instalar(motor.resolver({"libre": True, "tarefa": True}), SID, "libre.zip", "aviso")
        self.assertLess(script.index(motor.LIBRE_SHA256), script.index("ExtractToDirectory"))
        self.assertNotIn("Copy-Item ('", script)

    def test_carregador_sem_aspas_duplas(self):
        self.assertNotIn('"', motor.carregador_conferido(r"C:\Temp\d'Ávila\a.ps1", b"x"))

    @unittest.skipUnless(shutil.which("powershell.exe") or shutil.which("pwsh"), "PowerShell ausente")
    def test_carregador_executa_somente_o_original(self):
        shell = shutil.which("powershell.exe") or shutil.which("pwsh")
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "acentuação d'teste.ps1"
            conteudo = "$x = 'ção'\nif ($x.Length -eq 3) { exit 10 }\nexit 2\n".encode("utf-8-sig")
            arquivo.write_bytes(conteudo)
            comando = motor.carregador_conferido(str(arquivo), conteudo)
            rodar = lambda: subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", comando],
                                           capture_output=True, timeout=60).returncode
            self.assertEqual(rodar(), 10)
            arquivo.write_bytes(conteudo + b"exit 10\n")
            self.assertEqual(rodar(), 1)

    @unittest.skipUnless(os.name == "nt", "extração real somente no Windows PowerShell")
    def test_extracao_real_do_libre(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pacote, destino = tmp / "libre.zip", tmp / "destino"
            with zipfile.ZipFile(pacote, "w") as z:
                z.writestr("LibreHardwareMonitor.exe", "original")
            with patch.object(motor, "PASTA_LIBRE", str(destino)), \
                    patch.object(motor, "LIBRE_SHA256", hashlib.sha256(pacote.read_bytes()).hexdigest()):
                script = motor.script_admin_instalar(motor.resolver({"libre": True, "tarefa": True}), SID,
                                                     str(pacote), "aviso")
            inicio = script.index("$pasta = ")
            fim = script.index("$config = ")
            # ProgramFiles de mentira: o teste não toca na pasta real
            bloco = (f"$ErrorActionPreference = 'Stop'\n$env:ProgramFiles = {motor.ps(tmp / 'programas')}\n"
                     + script[inicio:fim])
            arquivo = tmp / "bloco.ps1"
            arquivo.write_text(bloco, encoding="utf-8-sig")
            ambiente = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
            rodar = lambda: subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                            str(arquivo)], env=ambiente, capture_output=True, timeout=90)
            r = rodar()
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((destino / "LibreHardwareMonitor.exe").read_text(), "original")
            with zipfile.ZipFile(pacote, "w") as z:
                z.writestr("LibreHardwareMonitor.exe", "trocado")
            self.assertNotEqual(rodar().returncode, 0)
            self.assertEqual((destino / "LibreHardwareMonitor.exe").read_text(), "original")


if __name__ == "__main__":
    unittest.main()
