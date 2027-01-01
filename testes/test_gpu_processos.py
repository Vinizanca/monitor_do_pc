"""Testes das amostras PDH por PID sem depender de uma placa de vídeo."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "2_medicoes"))
import medidor

A = "luid_0x00000000_0x0000abcd_phys_0"
B = "luid_0x00000000_0x0000dcba_phys_0"

def eng(pid, num, adapt=A):
    return f"pid_{pid}_{adapt}_eng_{num}_engtype_3D"

def mem(pid, adapt=A):
    return f"pid_{pid}_{adapt}"

class TestGPUProcessos(unittest.TestCase):
    def setUp(self):
        self.itens = [(10, 100, 0, "Jogo", 0, 0), (11, 100, 0, "Jogo", 0, 0),
                      (12, 200, 0, "Browser", 0, 0), (13, 100, 0, "Novo", 0, 0)]
        self.anteriores = {(10, 100): 0, (11, 100): 0, (12, 200): 0, (13, 99): 0}

    def resumir(self, motores, memoria):
        return medidor.resumir_video_processos(self.itens, self.anteriores, motores, memoria)

    def test_gpu_maior_motor_por_pid_e_soma_por_motor_do_programa(self):
        gpu, _ = self.resumir({eng(10, 0): 20, eng(10, 1): 50, eng(11, 0): 42,
                               eng(11, 0)+"#1": 42, eng(11, 1, B): 30, eng(12, 0): 10}, {})
        self.assertEqual(gpu[0], {"nome":"Jogo", "valor":62, "itens":[(10,50),(11,42)]})
        self.assertEqual(gpu[1]["valor"],10)

    def test_vram_dedicada_soma_adaptadores_e_processos(self):
        mb = medidor.MB
        _, vram = self.resumir({}, {mem(10): 256*mb, mem(10,B):128*mb, mem(11):64*mb,
                                    mem(11)+"#1":64*mb, mem(12):32*mb})
        self.assertEqual(vram[0], {"nome":"Jogo","valor":448,"itens":[(10,384),(11,64)]})
        self.assertEqual(vram[1]["valor"],32)

    def test_dados_ausentes_nao_se_tornam_zero(self):
        self.assertEqual(self.resumir({}, {}),(None,None))
        gpu,vram=self.resumir({eng(10,0):0}, {})
        self.assertEqual(gpu[0]["valor"],0)
        self.assertEqual(gpu[0]["itens"],[(10,0)])
        self.assertIsNone(vram)

    def test_ignora_pid_reciclado_e_amostras_invalidas(self):
        gpu,vram=self.resumir({eng(13,0):99,eng(999,0):88,eng(10,0):float("nan"),
                               eng(11,0):-1,"invalido":33}, {mem(13):1024,mem(10):float("inf")})
        self.assertIsNone(gpu)
        self.assertIsNone(vram)

    def test_gpu_limitada_a_cem_e_vram_independente(self):
        gpu,vram=self.resumir({eng(10,0):80,eng(11,0):50},{mem(12):medidor.MB})
        self.assertEqual(gpu[0]["valor"],100)
        self.assertEqual(vram[0]["nome"],"Browser")
        self.assertEqual(vram[0]["valor"],1)

if __name__=="__main__":
    unittest.main()
