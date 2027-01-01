"""Validação do canal; chaves usadas nos testes são descartáveis."""
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "1_janela_principal"))
import canal_atualizacao as c
from atualizar import Atualizacao


class TestAtualizacaoSegura(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.pasta = self.raiz / "MonitorPC"
        (self.pasta / "app").mkdir(parents=True)
        (self.pasta / "app" / "empacotado.txt").write_text("ok")
        (self.pasta / "app" / "monitor_gui.pyw").write_text("anterior")
        (self.pasta / "historico.zip").write_bytes(b"historico")
        (self.pasta / "chave_atualizacao.json").write_text(json.dumps({"modulus": "f"*768, "exponent": 65537}))
        self.estagio = self.raiz / "estagio"
        self.estagio.mkdir()
        self.z = self.estagio / "monitor-update.zip"
        self.assinatura = b"s" * 384
        (self.estagio / "manifesto.sig").write_bytes(self.assinatura)
        with zipfile.ZipFile(self.z, "w") as z:
            for n in ("monitor_gui.pyw", "atualizar.py", "canal_atualizacao.py", "termos.py", *c.DOCUMENTOS):
                z.writestr(n, "novo")
        self.dados = dict(formato=1, repositorio="Vinizanca/monitor_do_pc", sequencia=2,
                          commit="a"*40, sha256=c.sha256(self.z.read_bytes()), tamanho=self.z.stat().st_size,
                          termos="1.8", expira=(datetime.date.today()+datetime.timedelta(days=5)).isoformat())
        self.manifesto = self.estagio / "manifesto.json"
        self.gravar()
        self.verificar = lambda d,s,k: d == self.manifesto.read_bytes() and s == self.assinatura

    def gravar(self):
        self.manifesto.write_text(json.dumps(self.dados), encoding="utf-8")
        self.hash = c.sha256(self.manifesto.read_bytes())

    def validar(self, atual=0):
        return c.manifesto_validado(self.manifesto.read_bytes(), self.assinatura, b"x"*384, atual, self.verificar)

    def aplicar(self, aceita=True):
        c.aplicar(self.pasta, self.estagio, aceita, aceita, self.hash, self.verificar)

    def test_sem_chave_nao_consulta(self):
        app = Atualizacao(); app.raiz = Mock()
        with patch.object(app, "_habilitado", return_value=False), patch("atualizar.messagebox.showinfo") as info, patch("canal_atualizacao.baixar") as rede:
            app.avisar_atualizacao()
            app.procurar_atualizacao()
            info.assert_called_once()
            rede.assert_not_called()

    def test_manifesto_assinatura_invalida(self):
        with self.assertRaisesRegex(ValueError, "Assinatura"):
            c.manifesto_validado(b"{}", self.assinatura, b"x"*384, 0, lambda *a: False)

    def test_regressao(self):
        with self.assertRaisesRegex(ValueError, "anterior"):
            self.validar(3)

    def test_expirado(self):
        self.dados["expira"] = "2000-01-01"; self.gravar()
        with self.assertRaisesRegex(ValueError, "expirada"):
            self.validar()

    def test_adulteracao(self):
        self.z.write_bytes(b"erro")
        with self.assertRaisesRegex(ValueError, "adulterado"):
            self.aplicar()
        self.assertEqual((self.pasta / "app" / "monitor_gui.pyw").read_text(), "anterior")

    def test_manifesto_trocado_depois_da_confirmacao(self):
        anterior = self.hash
        self.dados["sequencia"] = 3; self.gravar(); self.hash = anterior
        with self.assertRaisesRegex(ValueError, "mudou"):
            self.aplicar()

    def test_travessia_de_pasta(self):
        with zipfile.ZipFile(self.z, "a") as z:
            z.writestr("../historico.zip", "erro")
        self.dados["sha256"] = c.sha256(self.z.read_bytes()); self.dados["tamanho"] = self.z.stat().st_size; self.gravar()
        with self.assertRaisesRegex(ValueError, "inesperado"):
            self.aplicar()

    def test_recusa_termos(self):
        with self.assertRaisesRegex(ValueError, "não foram aceitos"):
            self.aplicar(False)
        self.assertEqual((self.pasta / "app" / "monitor_gui.pyw").read_text(), "anterior")

    def test_atualiza_sem_tocar_historico(self):
        self.aplicar()
        self.assertEqual((self.pasta / "app" / "monitor_gui.pyw").read_text(), "novo")
        self.assertEqual((self.pasta / "historico.zip").read_bytes(), b"historico")
        self.assertEqual(c.versao_local(self.pasta), 2)
        self.assertTrue((self.pasta / "aceite.txt").exists())

    def test_rollback(self):
        replace = os.replace
        def falha(a,b):
            if Path(a) == self.estagio / "novo" / "app":
                raise OSError("simulação")
            return replace(a,b)
        with patch.object(c.os, "replace", side_effect=falha):
            with self.assertRaises(OSError):
                self.aplicar()
        self.assertEqual((self.pasta / "app" / "monitor_gui.pyw").read_text(), "anterior")

    @unittest.skipUnless(os.name == "nt", "CNG disponível somente no Windows")
    def test_assinatura_real_windows(self):
        script = """$r = New-Object System.Security.Cryptography.RSACryptoServiceProvider(3072)
$p = $r.ExportParameters($false)
$d = [Text.Encoding]::UTF8.GetBytes('teste')
$sig = $r.SignData($d, 'SHA256')
[Convert]::ToBase64String($p.Modulus)
[Convert]::ToBase64String($sig)
$r.PersistKeyInCsp = $false
$r.Dispose()"""
        import base64
        linhas = subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], text=True).strip().splitlines()
        modulo, assinatura = (base64.b64decode(linha) for linha in linhas)
        self.assertTrue(c.verificar_rsa(b"teste", assinatura, modulo))
        self.assertFalse(c.verificar_rsa(b"alterado", assinatura, modulo))


if __name__ == "__main__":
    unittest.main()
