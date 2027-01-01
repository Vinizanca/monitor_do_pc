"""Abas de uso: resumo por programa da placa de vídeo e troca de aba."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "2_medicoes"))
sys.path.insert(0, str(ROOT / "testes"))
import medidor
import test_painel_futurista as base
import desenho
import tema


class TestAbas(unittest.TestCase):
    def test_resumo_da_placa(self):
        itens = [(1, 0, 0, "jogo"), (2, 0, 0, "jogo"), (3, 0, 0, "dwm")]
        motores = {"pid_1_a": 40.0, "pid_1_b": 10.0, "pid_2_a": 5.0, "pid_3_a": 0.0, "pid_9_a": 50.0}
        dedicada = {"pid_1_a": 100 * medidor.MB, "pid_2_a": 50 * medidor.MB}
        uso, memoria = medidor.resumir_gpu(itens, motores, dedicada)
        self.assertEqual([(p["nome"], p["valor"]) for p in uso], [("jogo", 45.0)])
        self.assertEqual([(p["nome"], p["valor"]) for p in memoria], [("jogo", 150.0)])

    def test_troca_de_abas(self):
        tema.restaurar()
        with patch.object(desenho.tkfont, "Font", base.FonteTeste):
            p = base.PainelTeste()
            p.dados["top_gpu"] = [{"nome": "jogo3d", "valor": 70.0, "itens": [(1, 70.0)]}]
            textos = lambda: [kw["text"] for t, _, kw in p.tela.itens if t == "text"]
            p.ir_pagina("processos")
            for aba in ("Processador", "Memória RAM", "Placa de vídeo", "Memória dedicada"):
                self.assertIn(aba, textos())
            p.acao_em(*p.ponto(400, 580))()
            self.assertEqual(tema.opcoes["aba"], "top_gpu")
            self.assertIn("jogo3d", textos())
            p.acao_em(*p.ponto(400, 750))()
            self.assertIn("Medindo…", textos())
            p.ir_pagina("monitor")
            p.acao_em(*p.ponto(1200, 300))()
            self.assertEqual((p.pagina, tema.opcoes["aba"]), ("processos", "top_ram"))
        tema.restaurar()


if __name__ == "__main__":
    unittest.main()
