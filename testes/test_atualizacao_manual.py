"""Atualização local sem rede, sem instalar componentes e sem tocar nos dados."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[1]
for pasta in ("5_localizar_arquivos", "6_instalador"):
    sys.path.insert(0, str(ROOT / pasta))
import motor


class AtualizacaoManual(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.inst = base / "instalado"
        self.app = base / "nova_app"
        self.runtime = base / "novo_runtime"
        self.dados = base / "dados"
        for pasta in (self.inst / "app", self.inst / "runtime", self.inst / "libre",
                      self.app, self.runtime, self.dados):
            pasta.mkdir(parents=True)
        (self.inst / "app/monitor_gui.pyw").write_text("antigo")
        (self.inst / "runtime/MonitorPC.exe").write_bytes(b"antigo")
        (self.inst / "app/arquivo_obsoleto.py").write_text("obsoleto")
        (self.inst / "historico.zip").write_bytes(b"historico")
        (self.inst / "libre/config").write_text("sensor")
        (self.dados / "config.json").write_text("preferencias")
        (self.inst / "aceite.txt").write_text("aceite antigo")
        self.info = {"componentes": ["monitor", "libre", "grupo"], "grupo": True, "pawnio": True, "versao": "1.6"}
        (self.inst / "instalado.json").write_text(json.dumps(self.info))
        (self.app / "monitor_gui.pyw").write_text("novo")
        (self.runtime / "pythonw.exe").write_bytes(b"novo")
        patches = ExitStack()
        self.addCleanup(patches.close)
        for name, value in (("pasta_instalacao", str(self.inst)), ("pasta_dados", str(self.dados)),
                            ("recursos", str(self.app)), ("pasta_runtime", str(self.runtime)),
                            ("conferir_presentmon", None), ("registrar_desinstalacao", None)):
            patches.enter_context(patch.object(motor, name, return_value=value))
        patches.enter_context(patch.object(motor.localizar, "processos_com_nome", return_value=[]))
        self.baixar = patches.enter_context(patch.object(motor, "baixar", side_effect=AssertionError("Rede proibida")))

    def atualizar(self, aceite=True, ciencia=True):
        return motor.atualizar_instalacao(aceite, ciencia, lambda x: None, lambda i, n: None)

    def test_gamer_opcional_na_atualizacao(self):
        with patch.object(motor.modo_gamer, "dono_local", return_value=False), \
                patch.object(motor, "_administrar_gamer") as configurar:
            self.atualizar()
            configurar.assert_not_called()
            avisos = motor.atualizar_instalacao(True, True, lambda x: None, lambda i, n: None,
                                              adicionar_gamer=True)
            self.assertEqual(avisos, [])
            configurar.assert_called_once_with(False)
            self.assertIn("gamer", json.loads((self.inst / "instalado.json").read_text())["componentes"])

    def test_gamer_cancelado_nao_impede_atualizacao(self):
        with patch.object(motor.modo_gamer, "dono_local", return_value=False), \
                patch.object(motor, "_administrar_gamer", side_effect=RuntimeError("cancelado")):
            avisos = motor.atualizar_instalacao(True, True, lambda x: None, lambda i, n: None,
                                              adicionar_gamer=True)
            self.assertIn("cancelado", avisos[0])
            self.assertEqual((self.inst / "app/monitor_gui.pyw").read_text(), "novo")
            self.assertNotIn("gamer", json.loads((self.inst / "instalado.json").read_text())["componentes"])

    def test_falha_de_assinatura_preserva_leitor_anterior(self):
        anterior = self.inst / "app/PresentMon.exe"
        anterior.write_bytes(b"leitor anterior")
        with patch.object(motor, "conferir_presentmon", side_effect=RuntimeError("assinatura indisponível")):
            with self.assertRaisesRegex(RuntimeError, "assinatura indisponível"):
                self.atualizar()
        self.assertEqual(anterior.read_bytes(), b"leitor anterior")
        self.assertEqual((self.inst / "app/monitor_gui.pyw").read_text(), "antigo")
        self.assertEqual(json.loads((self.inst / "instalado.json").read_text()), self.info)

    def test_detecta_instalacao_real(self):
        self.assertTrue(motor.instalacao_existente())
        (self.inst / "runtime/MonitorPC.exe").unlink()
        self.assertFalse(motor.instalacao_existente())

    def test_recusa_sem_duas_confirmacoes(self):
        for aceite, ciencia in ((False, False), (True, False), (False, True)):
            with self.assertRaises(RuntimeError):
                self.atualizar(aceite, ciencia)
        self.assertEqual((self.inst / "aceite.txt").read_text(), "aceite antigo")
        self.assertEqual((self.inst / "app/monitor_gui.pyw").read_text(), "antigo")

    def test_preserva_dados_componentes_e_registra_novo_aceite(self):
        self.assertEqual(self.atualizar(), [])
        self.assertEqual((self.inst / "app/monitor_gui.pyw").read_text(), "novo")
        self.assertEqual((self.inst / "runtime/MonitorPC.exe").read_bytes(), b"novo")
        self.assertFalse((self.inst / "app/arquivo_obsoleto.py").exists())
        self.assertEqual((self.inst / "historico.zip").read_bytes(), b"historico")
        self.assertEqual((self.dados / "config.json").read_text(), "preferencias")
        self.assertEqual((self.inst / "libre/config").read_text(), "sensor")
        self.assertEqual(json.loads((self.inst / "instalado.json").read_text()),
                         {**self.info, "versao": motor.termos.VERSAO})
        self.assertIn("ciência confirmada", (self.inst / "aceite.txt").read_text(encoding="utf-8-sig"))
        self.baixar.assert_not_called()

    def test_mantem_sequencia_do_canal(self):
        versao = self.inst / "app" / "versao_atualizacao.json"
        versao.write_text('{"sequencia": 9}')
        self.atualizar()
        self.assertEqual(versao.read_text(), '{"sequencia": 9}')

    def test_rollback_em_falha_de_troca(self):
        original = motor.os.replace
        def falhar(origem, destino):
            if Path(origem).parent.name == "novo" and Path(origem).name == "app":
                raise PermissionError("arquivo em uso")
            return original(origem, destino)
        with patch.object(motor.os, "replace", side_effect=falhar):
            with self.assertRaises(RuntimeError):
                self.atualizar()
        self.assertEqual((self.inst / "runtime/MonitorPC.exe").read_bytes(), b"antigo")
        self.assertEqual((self.inst / "app/monitor_gui.pyw").read_text(), "antigo")
        self.assertEqual((self.inst / "aceite.txt").read_text(), "aceite antigo")
        self.assertEqual(json.loads((self.inst / "instalado.json").read_text()), self.info)
        self.assertEqual((self.inst / "historico.zip").read_bytes(), b"historico")

    def test_recusa_registro_incompleto(self):
        (self.inst / "instalado.json").write_text("{}")
        with self.assertRaises(RuntimeError):
            self.atualizar()
        self.assertEqual((self.inst / "app/monitor_gui.pyw").read_text(), "antigo")


if __name__ == "__main__":
    unittest.main()
