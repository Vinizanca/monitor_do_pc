"""Testes do painel sem depender de hardware, janela ou serviços do Windows."""
import collections
import math
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"1_janela_principal"))
import desenho
import tema
from lista_processos import ListaProcessos


class TelaTeste:
    def __init__(self,w=1672,h=941):
        self.w,self.h=w,h
        self.itens=[]
    def winfo_width(self): return self.w
    def winfo_height(self): return self.h
    def configure(self,**kw): pass
    def comecar(self): self.itens=[]
    def terminar(self): pass
    def bind(self,*a): pass
    def itemconfigure(self,i,**kw): self.itens[i][2].update(kw)
    def _add(self,t,*p,**kw):
        self.itens.append((t,p,kw))
        return len(self.itens)-1
    def create_line(self,*p,**kw): return self._add("line",*p,**kw)
    def create_polygon(self,*p,**kw): return self._add("polygon",*p,**kw)
    def create_rectangle(self,*p,**kw): return self._add("rectangle",*p,**kw)
    def create_oval(self,*p,**kw): return self._add("oval",*p,**kw)
    def create_text(self,*p,**kw): return self._add("text",*p,**kw)


class FonteTeste:
    def __init__(self,**kw): self.size=abs(kw["size"])
    def measure(self,t): return len(t)*self.size*.55


class PainelTeste(desenho.Desenho,ListaProcessos):
    def __init__(self):
        self.tela=TelaTeste()
        self.pagina="monitor"
        self.cortes={}
        self.erro=self.aviso_log=""
        self.mostrado={}
        self.hist={k:collections.deque((25+math.sin(i/2)*5 for i in range(90)),maxlen=90) for k in ("cpu","ram","gpu")}
        self.stats={k:[90,2250,35] for k in self.hist}
        self.hist_fps=collections.deque(maxlen=90)
        self.hist_discos={}
        self.fps_serie_app=""
        self.fps_extremos={}
        self.pecas=types.SimpleNamespace(cpu="CPU teste",gpu="GPU teste")
        self.config_aberta=None
        self.arquivo_aparencia=""
        self.iniciar_listas()
        self.rolagem["resumo"]=0
        self.dados={"cpu":24,"gpu":35,"ram":62,"ram_texto":"9,9 de 16,0 GB",
                    "temp_cpu":48,"temp_gpu":52,"clock_cpu":3600,"clock_gpu":1850,
                    "watts_cpu":32,"watts_gpu":78,"fps_app":"teste.exe","fps":144,
                    "fps_media":132,"fps_1":120,"ping":23,"vram":3.2,"down":.06,"up":.01,
                    "espaco":{"C:":(289,512)},"discos":[{"nome":"C:","ativo":12,"leitura":.1,"escrita":.2}],
                    "top_cpu":[{"nome":f"programa{i}","valor":8.5-i*.1,"itens":[(i,1),(100+i,2)]} for i in range(20)],
                    "top_ram":[{"nome":f"programa{i}","valor":512-i,"itens":[(i,512-i)]} for i in range(20)]}
        for i in range(90):
            self.registrar_series(dict(self.dados,fps=135+math.sin(i/3)*10))
    def abrir_configuracoes(self,area=None):
        self.config_aberta=area or "mostrar"
        self.ir_pagina(area if area in ("historico","aparencia","limpeza") else "config")
    def atualizar_aparencia(self): self.desenhar()


class TestPainel(unittest.TestCase):
    def setUp(self):
        tema.restaurar()
        self.font=patch.object(desenho.tkfont,"Font",FonteTeste)
        self.font.start()
        self.p=PainelTeste()
    def tearDown(self):
        self.font.stop()
        tema.restaurar()
    def textos(self): return [kw["text"] for t,_,kw in self.p.tela.itens if t=="text"]
    def test_temas_paginas_e_dimensoes(self):
        for nome in tema.TEMAS:
            tema.escolher(nome)
            for w,h in ((1672,941),(1440,810),(1120,680),(1920,1080)):
                self.p.tela.w,self.p.tela.h=w,h
                for pagina in ("monitor","graficos","processos","historico","aparencia","limpeza","config"):
                    self.p.ir_pagina(pagina)
                    self.assertGreater(len(self.p.tela.itens),40)
                    self.assertNotIn("Temas:",self.textos())
                    # Todas as geometrias principais permanecem dentro do Canvas.
                    for t,p,_ in self.p.tela.itens:
                        pts=p[0] if len(p)==1 and isinstance(p[0],list) else p
                        for i,v in enumerate(pts):
                            self.assertTrue(-.1<=v<=(w if i%2==0 else h)+.1,(nome,pagina,t,pts))
    def test_medicoes_e_fps(self):
        self.p.desenhar()
        self.assertIn("24%",self.textos())
        self.assertIn("35%",self.textos())
        self.assertIn("62%",self.textos())
        self.assertIn("144",self.textos())
        self.assertIn("1% low",self.textos())
        self.assertIn("9.9 GB",self.textos())
        self.p.vivos["cpu"](72)
        self.assertIn("72%",self.textos())
        self.p.registrar_series(dict(self.p.dados,fps_app="outro.exe",fps=60))
        self.assertEqual(list(self.p.hist_fps),[60])
        self.assertEqual(self.p.fps_extremos,{"outro.exe":(60,60)})
    def test_sensor_ausente_e_opcoes(self):
        self.p.dados={"cpu":None,"ram":None,"gpu":None}
        self.p.desenhar()
        self.assertIn("—",self.textos())
        for chave in tema.ITENS:
            tema.mostrar_item("monitor",chave,False)
        for pagina in ("monitor","processos","graficos"):
            self.p.ir_pagina(pagina)
        self.assertIn("Medidor oculto",self.textos())
        tema.opcoes["graficos"]=False
        tema.restaurar()
        self.p.dados=None
        self.p.ir_pagina("monitor")
        self.assertIn("Iniciando a coleta de dados…",self.textos())
    def test_cliques_temas_e_listas(self):
        self.p.desenhar()
        self.p.acao_em(*self.p.ponto(100,180))()
        self.assertEqual(self.p.pagina,"graficos")
        self.p.acao_em(*self.p.ponto(100,240))()
        self.assertEqual(self.p.pagina,"processos")
        self.p.acao_em(*self.p.ponto(100,300))()
        self.assertEqual(self.p.config_aberta,"historico")
        self.assertEqual(self.p.pagina,"historico")
        self.p.acao_em(*self.p.ponto(100,360))()
        self.assertEqual(self.p.pagina,"aparencia")
        self.p.acao_em(*self.p.ponto(100,420))()
        self.assertEqual(self.p.pagina,"limpeza")
        self.assertEqual(self.p.config_aberta,"limpeza")
        self.assertIn("Otimização",self.textos())
        self.p.acao_em(*self.p.ponto(100,480))()
        self.assertEqual(self.p.pagina,"config")
        self.assertEqual(self.p.config_aberta,"mostrar")
        # A faixa inferior foi removida; nenhum seletor duplicado nem clique residual.
        self.assertNotIn("Temas:",self.textos())
        self.assertIsNone(self.p.acao_em(*self.p.ponto(550,850)))
        self.p.escolher_tema("Claro")
        self.assertEqual(tema.tema_atual,"Claro")
        self.p.acao_em(*self.p.ponto(100,115))()
        self.assertEqual(self.p.pagina,"monitor")
        self.p.rolar(types.SimpleNamespace(num=5,delta=0,x=1200,y=540))
        self.assertEqual(self.p.rolagem["resumo"],3)
        self.p.ir_pagina("processos")
        self.p.alternar_programa("top_cpu","programa0")
        self.assertIn("Processo 0",self.textos())
    def test_processos_gpu_vram(self):
        self.p.dados["top_gpu"]=[{"nome":"jogo","valor":76.5,"itens":[(50,50),(51,26.5)]}]
        self.p.dados["top_vram"]=[{"nome":"jogo","valor":2048,"itens":[(50,1536),(51,512)]}]
        self.p.ir_pagina("processos")
        for texto in ("CPU por programa","Memória RAM por programa","GPU por programa",
                      "VRAM dedicada por programa","76.5%","2048 MB"):
            self.assertIn(texto,self.textos())
        self.p.alternar_programa("top_gpu","jogo")
        self.assertIn("Processo 50", self.textos())
        self.p.alternar_programa("top_vram","jogo")
        self.assertIn("1536 MB",self.textos())
        self.p.dados["top_gpu"]=None
        self.p.desenhar()
        self.assertIn("Aguardando leitura ou contador indisponível",self.textos())
        self.assertIn("2048 MB", self.textos())

    def test_abas_independentes_de_medicoes(self):
        self.p.dados=None
        for pagina,titulo in (("historico","Histórico"),("aparencia","Aparência"),("limpeza","Otimização"),("config","Configurações")):
            self.p.ir_pagina(pagina)
            self.assertIn(titulo,self.textos())
            self.assertNotIn("Iniciando a coleta de dados…",self.textos())
            self.assertFalse(self.p.vivos)
            titulos=[kw for t,_,kw in self.p.tela.itens if t=="text" and kw["text"]==titulo]
            self.assertEqual(len(titulos),2)  # navegação + cabeçalho
            self.assertTrue(any(kw["font"][-1]=="bold" for kw in titulos))
    def test_funcoes_puras(self):
        self.assertEqual(desenho.memoria_gb("9,9 de 16,0 GB"),(9.9,16))
        self.assertEqual(desenho.memoria_gb(""),(None,None))
        self.assertEqual(list(desenho.segmentos([1,None,2,3])),[[(0,1)],[(2,2),(3,3)]])
        self.assertEqual(desenho.disco_principal({"espaco":{"D:":(1,2)}}),"D:")


if __name__=="__main__":
    unittest.main()
