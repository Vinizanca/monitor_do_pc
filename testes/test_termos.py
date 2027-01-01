"""Testes de regressão dos documentos legais e da regra de aceite."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "6_instalador"))
import termos


class TestTermos(unittest.TestCase):
    def test_documentos_separados(self):
        uso = termos.texto_uso("Responsável Teste", "teste@example.invalid")
        aviso = termos.aviso_privacidade("Responsável Teste", "teste@example.invalid")
        self.assertTrue(uso.startswith("TERMOS DE USO"))
        self.assertTrue(aviso.startswith("AVISO DE PRIVACIDADE"))
        for documento in (uso, aviso):
            self.assertIn("Versão 1.8", documento)
            self.assertIn("teste@example.invalid", documento)
        self.assertEqual(termos.texto("Responsável Teste", "teste@example.invalid"), uso + "\n" + aviso)

    def test_aceite_e_ciencia_distintos(self):
        self.assertFalse(termos.pode_avancar(False, False))
        self.assertFalse(termos.pode_avancar(True, False))
        self.assertFalse(termos.pode_avancar(False, True))
        self.assertTrue(termos.pode_avancar(True, True))

    def test_aviso_descreve_fluxos_e_linhas_de_controle(self):
        aviso = termos.aviso_privacidade("Teste", "teste@example.invalid")
        for informacao in ("GitHub", "Cloudflare", "VirusTotal", "SHA-256",
                            "20 partidas", "não possui prazo automático", "não existe envio automático",
                            "não oferece todos os controles"):
            self.assertIn(informacao.casefold(), aviso.casefold())


if __name__ == "__main__":
    unittest.main()
