"""Abre o pacote de atualização no Python reduzido que vai no instalador, em modo demonstração.

Uso: python testes/smoke_pacote_windows.py <pasta do Python para Windows>
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
for pasta in ("1_janela_principal", "7_gerar_exe"):
    sys.path.insert(0, str(ROOT / pasta))
import canal_atualizacao
import gerar_atualizacao
import montar

SONDA = r'''
import importlib, importlib.util, os, sys, traceback
from importlib.machinery import SourceFileLoader
app, log = sys.argv[1], sys.argv[2]
sys.argv = [os.path.join(app, "monitor_gui.pyw"), "--demo"]
sys.path.insert(0, app)
os.chdir(app)


def carregar(nome):
    loader = SourceFileLoader(nome, os.path.join(app, nome + ".pyw"))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(nome, loader))
    loader.exec_module(modulo)
    return modulo


try:
    for arquivo in sorted(os.listdir(app)):
        if arquivo.endswith(".py"):
            importlib.import_module(arquivo[:-3])
    carregar("instalador")
    gui = carregar("monitor_gui")
    raiz = gui.tk.Tk()
    erros = []
    raiz.report_callback_exception = lambda *e: erros.append("".join(traceback.format_exception(*e)))
    monitor = gui.Monitor(raiz)

    def percorrer():
        for pagina in ("processos", "graficos", "monitor"):
            monitor.ir_pagina(pagina)
        for area, _, _ in monitor.AREAS:
            monitor.abrir_configuracoes(area)

    raiz.after(1000, percorrer)
    raiz.after(6000, monitor.fechar)
    raiz.mainloop()
    if erros:
        raise RuntimeError("\n".join(erros))
except BaseException:
    with open(log, "w", encoding="utf-8") as f:
        f.write(traceback.format_exc())
    sys.exit(1)
'''


def main(python):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        montar.copiar_python(os.path.abspath(python), str(tmp / "runtime"))
        gerar_atualizacao.gerar(tmp / "pacote", 1, "0" * 40)
        app = tmp / "app"
        app.mkdir()
        canal_atualizacao.extrair_pacote(tmp / "pacote" / "monitor-update.zip", app)
        shutil.copy2(ROOT / "recursos" / "icone.ico", app)
        sonda, log = tmp / "sonda.py", tmp / "erro.txt"
        sonda.write_text(SONDA, encoding="utf-8")
        sinal = tmp / "MonitorPC-atualizacao-teste" / "aberto.ok"
        sinal.parent.mkdir()
        executavel = tmp / "runtime" / ("pythonw.exe" if os.name == "nt" else "bin/python3")
        r = subprocess.run([str(executavel), "-E", "-s", str(sonda), str(app), str(log)],
                           env=dict(os.environ, **{canal_atualizacao.SINAL: str(sinal)}), timeout=180)
        if r.returncode or not sinal.is_file():
            sys.exit(log.read_text(encoding="utf-8") if log.exists() else f"O Monitor não abriu ({r.returncode}).")
    print("Pacote abriu no Python reduzido e confirmou a abertura.")


if __name__ == "__main__":
    main(sys.argv[1])
