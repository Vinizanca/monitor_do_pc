"""Exercita apenas a interface de aceite do instalador; não instala nada."""
import runpy
from pathlib import Path
import sys
import tkinter as tk
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for pasta in ("5_localizar_arquivos", "6_instalador"):
    sys.path.insert(0, str(ROOT / pasta))
import motor

App = runpy.run_path(str(ROOT / "6_instalador" / "instalador.pyw"))["App"]

def verificar():
    raiz = tk.Tk()
    try:
        with patch.object(motor, "eh_admin", return_value=False), \
             patch.object(motor, "instalacao_existente", return_value=False), \
             patch.object(motor, "dados_do_responsavel", return_value=("Teste", "teste@example.invalid")), \
             patch.object(motor, "instalar", side_effect=AssertionError("Não instalar durante o teste")) as instalar:
            app = App(raiz, False)
            raiz.update_idletasks()
            caixas = [w for w in app.corpo.winfo_children() if isinstance(w, tk.Checkbutton)]
            assert len(caixas) == 2, "Duas confirmações independentes"
            assert str(app.botao_proximo["state"]) == "disabled"
            caixas[1].invoke()
            assert str(app.botao_proximo["state"]) == "disabled"
            caixas[1].invoke()
            caixas[0].invoke()
            assert str(app.botao_proximo["state"]) == "disabled"
            caixas[1].invoke()
            assert str(app.botao_proximo["state"]) == "normal"
            caixas[0].invoke()
            assert str(app.botao_proximo["state"]) == "disabled"
            caixas[0].invoke()
            app.botao_proximo.invoke()
            raiz.update_idletasks()
            assert hasattr(app, "vars"), "A seleção de componentes deve ser exibida"
            assert not app.vars["gamer"].get()
            app.caixas["gamer"].invoke()
            assert app.selecao()["gamer"]
            app.botao_voltar.invoke()
            raiz.update_idletasks()
            assert str(app.botao_proximo["state"]) == "disabled", "Voltar reinicia confirmações"
            instalar.assert_not_called()
    finally:
        raiz.destroy()
    print("Interface dos termos e ciência do aviso: aprovada.")

def verificar_atualizacao(instalado):
    raiz = tk.Tk()
    try:
        with patch.object(motor, "eh_admin", return_value=False), \
             patch.object(motor, "instalacao_existente", return_value=True), \
             patch.object(motor, "dados_do_responsavel", return_value=("Teste", "teste@example.invalid")), \
             patch.object(motor.modo_gamer, "dono_local", return_value=instalado), \
             patch.object(App, "iniciar_atualizacao", autospec=True) as atualizar:
            app = App(raiz, False)
            raiz.update_idletasks()
            caixas = [w for w in app.corpo.winfo_children() if isinstance(w, tk.Checkbutton)]
            opcionais = [c for c in caixas if str(c["variable"]) == str(app.adicionar_gamer)]
            assert len(opcionais) == (0 if instalado else 1)
            assert not app.adicionar_gamer.get()
            if opcionais:
                opcionais[0].invoke()
                assert app.adicionar_gamer.get()
            caixas = [c for c in caixas if c not in opcionais]
            assert len(caixas) == 2
            assert app.botao_proximo["text"] == "Atualizar"
            assert str(app.botao_proximo["state"]) == "disabled"
            caixas[0].invoke()
            assert str(app.botao_proximo["state"]) == "disabled"
            caixas[1].invoke()
            assert str(app.botao_proximo["state"]) == "normal"
            app.botao_proximo.invoke()
            atualizar.assert_called_once_with(app)
    finally:
        raiz.destroy()
    print("Interface da atualização e novo aceite: aprovada.")


if __name__ == "__main__":
    verificar()
    verificar_atualizacao(False)
    verificar_atualizacao(True)
