"""Validação do leitor de FPS sem executar binários do pacote."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for pasta in ("5_localizar_arquivos", "6_instalador"):
    sys.path.insert(0, str(ROOT / pasta))
import motor
import localizar


class PresentMon(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Monitor [FPS] ")
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.exe = self.dir / "PresentMon-2.6.0-x64.exe"
        self.exe.write_bytes(b"teste")

    def test_ausente_duplicado_ou_adulterado(self):
        with self.assertRaisesRegex(RuntimeError, "SHA-256"):
            motor.conferir_presentmon(self.dir)
        segundo = self.dir / "PresentMon.exe"
        segundo.touch()
        with self.assertRaisesRegex(RuntimeError, "único"):
            motor.conferir_presentmon(self.dir)
        segundo.unlink()
        self.exe.unlink()
        with self.assertRaisesRegex(RuntimeError, "único"):
            motor.conferir_presentmon(self.dir)

    def test_assinatura_e_identidade(self):
        with patch.object(motor, "PRESENTMON_SHA256", localizar.sha256(self.exe)):
            for situacao, quem, texto in (("", "", "não conseguiu verificar"),
                                           ("HashMismatch", "O=Intel Corporation", "válida"),
                                           ("Valid", "O=Outro Intel Corporation", "válida")):
                with self.subTest(situacao=situacao), patch.object(localizar, "assinatura", return_value=(situacao, quem)):
                    with self.assertRaisesRegex(RuntimeError, texto):
                        motor.conferir_presentmon(self.dir)
                    self.assertTrue(self.exe.exists())
            with patch.object(localizar, "assinatura", return_value=("Valid", "CN=Intel Corporation, O=Intel Corporation, C=US")):
                motor.conferir_presentmon(self.dir)

    def test_powershell_com_erro_nao_valida(self):
        resultado = subprocess.CompletedProcess([], 1, stdout='{"s":"Valid","q":"O=Intel Corporation"}')
        with patch.object(subprocess, "run", return_value=resultado) as executar:
            self.assertEqual(localizar.assinatura(self.exe), ("", ""))
        comando = executar.call_args.args[0][-1]
        self.assertIn("Microsoft.PowerShell.Security.psd1", comando)
        self.assertNotIn(str(self.exe), comando)

    @unittest.skipUnless(os.name == "nt", "Requer Windows")
    def test_modulo_do_windows_com_psmodulepath_externo(self):
        script = self.dir / "sem-assinatura.ps1"
        script.write_text("Write-Output 123", encoding="ascii")
        with patch.dict(os.environ, {"PSModulePath": str(self.dir)}):
            self.assertEqual(localizar.assinatura(script)[0], "NotSigned")
