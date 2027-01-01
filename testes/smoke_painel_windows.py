"""Teste integrado da janela real. Execute no Windows com Python/Tk instalado.

Copia os scripts para uma pasta temporária como o instalador, isolando dados
de aparência e histórico. O modo demo não acessa sensores nem PresentMon.
"""
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import tkinter as tk

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="monitor-demo-") as pasta:
    pasta = Path(pasta)
    for diretorio in ROOT.iterdir():
        if diretorio.is_dir() and diretorio.name[:1] in "12345" and diretorio.name[1:2] == "_":
            for f in diretorio.iterdir():
                if f.suffix in (".py", ".pyw"):
                    shutil.copy2(f,pasta/f.name)
    sys.path.insert(0,str(pasta))
    sys.argv = [str(pasta/"monitor_gui.pyw"),"--demo"]
    classe=runpy.run_path(str(pasta/"monitor_gui.pyw"))["Monitor"]
    import tema
    raiz=tk.Tk()
    erros=[]
    raiz.report_callback_exception=lambda t,e,tb: erros.append((t.__name__,str(e)))
    monitor=classe(raiz)
    try:
        raiz.geometry("1440x810")
        raiz.update()
        assert monitor.dados and monitor.tela.find_all(),"Painel sem dados ou itens"
        for janela in ("1440x810","1120x680"):
            raiz.geometry(janela)
            raiz.update()
            for nome in tema.TEMAS:
                monitor.escolher_tema(nome)
                for pagina in ("monitor","graficos","processos"):
                    monitor.ir_pagina(pagina)
                    raiz.update_idletasks()
                    assert monitor.tela.find_all(),(nome,pagina)
        monitor.ir_pagina("monitor")
        monitor.abrir_configuracoes("aparencia")
        raiz.update()
        monitor.abrir_configuracoes("mostrar")
        raiz.update()
        assert monitor.janela_config.winfo_exists()
        monitor.janela_config.destroy()
        for k in ("cpu","fps","temp_gpu","discos","processos"):
            tema.mostrar_item("monitor",k,False)
        monitor.desenhar()
        tema.restaurar()
        monitor.atualizar_aparencia()
        raiz.after(1300,raiz.quit)
        raiz.mainloop()
        assert not erros,erros
        print("Janela Tk: seis temas, duas dimensões, três páginas, configurações, atualização e animação OK.")
    finally:
        monitor.fechar()
