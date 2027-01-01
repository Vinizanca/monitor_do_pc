"""Regressão: a suspensão deve impedir qualquer consulta ou execução remota."""
import ast
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "1_janela_principal"))
from atualizar import Atualizacao

class TestAtualizacaoSegura(unittest.TestCase):
    def setUp(self):
        self.app = Atualizacao()
        self.app.raiz = Mock()

    @patch("subprocess.run", side_effect=AssertionError("execução proibida"))
    @patch("socket.create_connection", side_effect=AssertionError("rede proibida"))
    @patch("atualizar.messagebox.showinfo")
    def test_automatico_nao_consulta_nem_exibe(self, info, rede, processo):
        self.app.avisar_atualizacao()
        info.assert_not_called()
        rede.assert_not_called()
        processo.assert_not_called()

    @patch("subprocess.run", side_effect=AssertionError("execução proibida"))
    @patch("socket.create_connection", side_effect=AssertionError("rede proibida"))
    @patch("atualizar.messagebox.showinfo")
    def test_manual_apenas_informa(self, info, rede, processo):
        self.app.procurar_atualizacao()
        info.assert_called_once()
        self.assertIn("suspensas", info.call_args.args[1])
        rede.assert_not_called()
        processo.assert_not_called()
        self.assertFalse(self.app.reiniciar)

    def test_modulo_so_importa_interface(self):
        arvore = ast.parse((ROOT / "1_janela_principal" / "atualizar.py").read_text(encoding="utf-8"))
        imports = [n for n in ast.walk(arvore) if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertEqual(len(imports), 1)
        self.assertIsInstance(imports[0], ast.ImportFrom)
        self.assertEqual(imports[0].module, "tkinter")

if __name__ == "__main__":
    unittest.main()
