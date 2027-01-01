"""Histórico, componentes posteriores, instância única e validade do canal."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
for pasta in ("1_janela_principal", "4_historico", "5_localizar_arquivos", "6_instalador", "7_gerar_exe"):
    sys.path.insert(0, str(ROOT / pasta))
import atualizar
import canal_atualizacao as c
import graficos
import historico
import motor
import renovar_manifesto
import tema


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)


class Historico(Base):
    def sessao(self, dia):
        (self.pasta / "historico_sessao.csv").write_text(f"{dia}/01/2027 10:00:00;50,00\r\n", encoding="utf-8")
        self.assertTrue(historico.compactar_historico(str(self.pasta)))

    def dias(self):
        return sorted(graficos.carregar(str(self.pasta)))

    def test_grande_vira_arquivo_e_continua_nos_graficos(self):
        with patch.object(historico, "LIMITE_ATUAL", 10):
            for dia in ("01", "02", "03"):
                self.sessao(dia)
        self.assertEqual(len(list(self.pasta.glob("historico_arquivo_*.zip"))), 2)
        self.assertEqual(self.dias(), ["2027-01-01", "2027-01-02", "2027-01-03"])

    def test_zip_danificado_e_separado(self):
        (self.pasta / "historico.zip").write_bytes(b"lixo")
        self.sessao("04")
        separados = list(self.pasta.glob("historico_danificado_*.zip"))
        self.assertEqual([p.read_bytes() for p in separados], [b"lixo"])
        self.assertEqual(self.dias(), ["2027-01-04"])

    def test_desinstalador_reconhece(self):
        for nome in ("historico.zip", "historico_arquivo_20270101_101010.zip", "historico_danificado_20270101_101010_1.zip"):
            self.assertTrue(motor.e_historico(nome), nome)
        self.assertFalse(motor.e_historico("libre.zip"))


class Componentes(Base):
    def setUp(self):
        super().setUp()
        (self.pasta / "instalado.json").write_text(json.dumps(
            {"componentes": ["monitor", "atalho"], "grupo": False, "pawnio": False}))
        for alvo, valor in (("pasta_instalacao", str(self.pasta)), ("instalacao_existente", True),
                            ("pawnio_instalado", False), ("sid_atual", "S-1-5-21-1-2-3-1001")):
            p = patch.object(motor, alvo, return_value=valor)
            p.start()
            self.addCleanup(p.stop)

    def info(self):
        return json.loads((self.pasta / "instalado.json").read_text())

    def test_adiciona_grupo_sem_repetir_o_resto(self):
        with patch.object(motor, "executar_admin", return_value=10) as admin, patch.object(motor, "criar_atalho") as atalho:
            self.assertEqual(motor.adicionar_componentes(["grupo"], Mock(), Mock()), [])
        self.assertNotIn("Register-ScheduledTask", admin.call_args.args[0])
        atalho.assert_not_called()
        self.assertTrue(self.info()["grupo"])
        self.assertNotIn("grupo", motor.componentes_disponiveis())

    def test_permissao_negada_permite_repetir(self):
        with patch.object(motor, "executar_admin", side_effect=RuntimeError("cancelado")):
            self.assertTrue(motor.adicionar_componentes(["grupo"], Mock(), Mock()))
        self.assertIn("grupo", motor.componentes_disponiveis())

    def test_dependente_sem_libre_e_ignorado(self):
        with patch.object(motor, "executar_admin") as admin:
            motor.adicionar_componentes(["firewall"], Mock(), Mock())
        admin.assert_not_called()


@unittest.skipUnless(os.name == "nt", "mutex do Windows")
class InstanciaUnica(unittest.TestCase):
    def test_segunda_copia_e_recusada(self):
        codigo = ("import runpy, sys; sys.path[:0] = sys.argv[1:]; "
                  "m = runpy.run_path(sys.argv[1] + '/monitor_gui.pyw', run_name='teste'); "
                  "f = m['ja_aberto']; f.__globals__['DEMO'] = False; print(f(), f())")
        pastas = [str(p) for p in ROOT.glob("[1-5]_*")]
        pastas.sort()
        saida = subprocess.run([sys.executable, "-B", "-c", codigo, *pastas], capture_output=True, text=True, timeout=60)
        self.assertEqual(saida.stdout.strip(), "False True", saida.stderr)


class Atualizacao(Base):
    def test_aviso_pode_ser_desligado(self):
        app = atualizar.Atualizacao()
        with patch.dict(tema.opcoes, {"avisar_atualizacao": False}), \
                patch.object(app, "_habilitado", return_value=True), patch.object(app, "_consultar") as consultar:
            app.avisar_atualizacao()
        consultar.assert_not_called()

    def test_outro_monitor_aberto_nao_desfaz(self):
        processo = Mock(poll=Mock(return_value=c.JA_ABERTO))
        self.assertIsNone(c.aguardar_abertura(processo, self.pasta / "aberto.ok", espera=0))

    def test_renovar_muda_so_a_validade(self):
        arquivo = self.pasta / "manifesto.json"
        antes = {"formato": 1, "repositorio": "Vinizanca/monitor_do_pc", "sequencia": 7, "expira": "2027-02-01"}
        arquivo.write_text(json.dumps(antes))
        renovar_manifesto.renovar(arquivo, datetime.date(2027, 1, 1))
        self.assertEqual(json.loads(arquivo.read_text()), {**antes, "expira": "2027-04-01"})


if __name__ == "__main__":
    unittest.main()
