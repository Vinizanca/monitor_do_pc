"""Teste integrado da janela real. Execute no Windows com Python/Tk instalado.

Copia os scripts para uma pasta temporária como o instalador, isolando dados
de aparência e histórico. O modo demo não acessa sensores nem PresentMon.
"""
import json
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
        # O overlay já pode existir; as abas não podem criar um novo Toplevel.
        def toplevels(widget):
            return {str(f) for f in widget.winfo_children() if isinstance(f, tk.Toplevel)}
        janelas_originais = toplevels(raiz)

        def navegar(y):
            x_real, y_real = monitor.ponto(100, y)
            acao = monitor.acao_em(x_real, y_real)
            assert acao, y
            acao()
            raiz.update()

        for janela in ("1440x810","1120x680"):
            raiz.geometry(janela)
            raiz.update()
            for nome in tema.TEMAS:
                monitor.escolher_tema(nome)
                for y, pagina in ((120,"monitor"),(180,"graficos"),(240,"processos"),
                                  (300,"historico"),(360,"aparencia"),(420,"limpeza"),(480,"config")):
                    navegar(y)
                    assert monitor.pagina==pagina
                    assert monitor.tela.find_all(),(nome,pagina)
                    assert all(monitor.tela.itemcget(i,"text")!="Temas:"
                               for i in monitor.tela.find_all() if monitor.tela.type(i)=="text")
                    assert toplevels(raiz)==janelas_originais,(nome,pagina,"popup inesperado")
                    if pagina=="processos":
                        textos=[monitor.tela.itemcget(i,"text") for i in monitor.tela.find_all() if monitor.tela.type(i)=="text"]
                        assert "GPU por programa" in textos and "VRAM dedicada por programa" in textos
                        assert "78.4%" in textos and "3072 MB" in textos
                    if pagina in ("historico","aparencia","limpeza","config"):
                        if pagina=="limpeza":
                            assert monitor.area_atual=="limpeza" and "limpeza" not in monitor.botoes_area
                        painel=monitor.painel_config
                        assert painel.winfo_toplevel() is raiz and painel.winfo_ismapped()
                        xx,yy,ww,hh=monitor._pos_painel
                        assert xx+ww<=monitor.tela.winfo_width() and yy+hh<=monitor.tela.winfo_height()
                        assert monitor.paginas[monitor.area_atual].winfo_ismapped()
                        assert bool(monitor.menu.winfo_ismapped())==(pagina=="config")
                    elif monitor.painel_config:
                        assert not monitor.painel_config.winfo_ismapped()
        for area in ("mostrar","balao","alertas","partidas","instalado"):
            monitor.mostrar_area(area)
            raiz.update()
            assert monitor.pagina=="config" and monitor.area_atual==area
            assert toplevels(raiz)==janelas_originais
            assert monitor.paginas[area].winfo_ismapped()
        # Retorno à última subárea, sem reconstruir os widgets.
        anterior=monitor.paginas["instalado"]
        navegar(120)
        navegar(480)
        assert monitor.area_atual=="instalado" and monitor.paginas["instalado"] is anterior
        # Rolagem do conteúdo e estado ao ocultar/reexibir a aba.
        monitor.mostrar_area("aparencia")
        pagina=monitor.paginas["aparencia"]
        espaco=tk.Frame(pagina.corpo,height=1100)
        espaco.pack(fill="x")
        raiz.update()
        pagina.ajustar()
        assert pagina.tela.yview()[1]<1
        pagina.tela.yview_moveto(.4)
        navegar(120)
        navegar(360)
        assert monitor.paginas["aparencia"] is pagina and pagina.tela.yview()[0]>0
        espaco.destroy()
        raiz.update()
        # Troca efetivamente pelo botão existente em Aparência.
        def botoes(widget):
            for filho in widget.winfo_children():
                if isinstance(filho,tk.Button):
                    yield filho
                yield from botoes(filho)
        oceano=next(b for b in botoes(pagina.corpo) if b.cget("text").endswith("Oceano"))
        oceano.invoke()
        raiz.update()
        assert tema.tema_atual=="Oceano"
        with open(monitor.arquivo_aparencia,encoding="utf-8") as f:
            assert json.load(f)["tema"]=="Oceano"
        navegar(120)
        for k in ("cpu","fps","temp_gpu","discos","processos"):
            tema.mostrar_item("monitor",k,False)
        monitor.desenhar()
        tema.restaurar()
        monitor.atualizar_aparencia()
        # Overlay modular real: geometria, textos, métricas ocultas e troca de tema.
        b = monitor.balao
        b.obter = lambda: {"fps": 60, "fps_1": 38, "cpu": 12, "temp_cpu": 58,
                           "gpu": 13, "temp_gpu": 52, "ram": 35, "ping": 19}
        b.alternar()
        raiz.update()
        assert b.visivel
        for nome in tema.TEMAS:
            tema.escolher(nome)
            for tamanho in (9, 12, 24):
                tema.opcoes["tamanho"] = tamanho
                b.aplicar_tema()
                raiz.update_idletasks()
                textos = [b.tela.itemcget(i, "text") for i in b.tela.find_all() if b.tela.type(i) == "text"]
                assert {"FPS","60","(mín 38)","CPU","GPU","58°C","52°C","RAM","PING"} <= set(textos), textos
                w,h = b.dimensoes
                for i in b.tela.find_all():
                    if b.tela.type(i) == "text":
                        x,y,xx,yy = b.tela.bbox(i)
                        assert 0 <= x <= xx <= w and 0 <= y <= yy <= h, (nome,tamanho,b.tela.itemcget(i,"text"),b.tela.bbox(i),w,h)
        for k in ("fps","fps1","cpu","temp_cpu","gpu","temp_gpu","ram","ping","extra_cpu","extra_gpu","rede"):
            tema.mostrar_item("balao", k, False)
        b.desenhar()
        assert any(b.tela.itemcget(i,"text")=="Balão vazio" for i in b.tela.find_all() if b.tela.type(i)=="text")
        b.alternar()
        assert not b.visivel
        tema.restaurar()
        b.aplicar_tema()
        raiz.after(1300,raiz.quit)
        raiz.mainloop()
        assert not erros,erros
        print("Janela Tk: seis temas, duas dimensões, seis abas sem popups, subáreas, rolagem, persistência e animação OK.")
    finally:
        monitor.fechar()
