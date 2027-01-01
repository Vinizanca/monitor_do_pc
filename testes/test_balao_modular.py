"""Testes de dados do overlay sem exigir janela, GPU ou Windows."""
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"3_balao_flutuante"), str(ROOT/"1_janela_principal")]
import overlay
import tema

class TestBalaoModular(unittest.TestCase):
    def setUp(self):
        tema.restaurar()
        self.d = dict(fps=60, fps_1=38, cpu=12, temp_cpu=58, gpu=13, temp_gpu=52, ram=35, ping=19)
    def tearDown(self):
        tema.restaurar()
    def test_layout_padrao(self):
        fps, grade, extras = overlay.modelo_modular(self.d)
        self.assertEqual(fps, ("60", "(mín 38)"))
        self.assertEqual(grade, [[("CPU","12%","58°C"),("GPU","13%","52°C")],
                                 [("RAM","35%",""),("PING","19 ms","")]])
        self.assertEqual(extras, [])
    def test_ocultos_e_temperatura_independente(self):
        for k in ("fps","cpu","gpu","temp_gpu","ram"):
            tema.mostrar_item("balao",k,False)
        fps, grade, _ = overlay.modelo_modular(self.d)
        self.assertEqual(fps,(None,"(mín 38)"))
        self.assertEqual(grade,[[("CPU","58°C","")],[("PING","19 ms","")]])
    def test_dados_ausentes_e_grafico(self):
        fps, grade, _ = overlay.modelo_modular({})
        self.assertEqual(fps,("--","(mín --)"))
        self.assertEqual(grade[0][0],("CPU","--","--"))
        for invalido in (None,float("nan"),float("inf"),-1,"60"):
            self.assertIsNone(overlay.amostra_fps(invalido))
        self.assertEqual(overlay.amostra_fps(0),0)
    def test_extras_preservados(self):
        tema.mostrar_item("balao","rede",True)
        _, grade, extras = overlay.modelo_modular(dict(self.d,clock_cpu=4200,vram=2.5,down=1.2,up=.4))
        self.assertEqual(grade[-1],[("VRAM","2.5 GB","")])
        self.assertIn(("CPU","4200 MHz"),extras)
        self.assertIn(("REDE","↓1.2 ↑0.4 MB/s"),extras)
