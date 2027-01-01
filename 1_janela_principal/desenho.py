# ======================================================================
# PAINEL FUTURISTA: Canvas responsivo, usando as medições e temas existentes.
# A referência visual aprovada está em testes/Painel Futurista de Monitoramento do PC.png.
# ======================================================================
import collections
import datetime
import math
import platform
import re
import tkinter.font as tkfont

import tema
from configuracao import DEMO
from lista_processos import LISTAS, montar_linhas
from tema import como_lista, cor_medidor, nivel


def misturar(a, b, fator):
    """Mistura duas cores RGB do tema sem depender de bibliotecas externas."""
    fator = max(0, min(1, fator))
    return "#" + "".join(f"{round(int(a[i:i+2], 16)*(1-fator)+int(b[i:i+2], 16)*fator):02x}"
                         for i in (1, 3, 5))


def formato(v, unidade="", casas=0):
    return "—" if v is None else f"{v:.{casas}f}{unidade}"


def memoria_gb(texto):
    """O coletor retorna '9,9 de 16,0 GB'; não infere capacidade de sensores ausentes."""
    m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s+de\s+(\d+(?:[.,]\d+)?)\s+GB\s*", texto or "")
    return tuple(float(v.replace(",", ".")) for v in m.groups()) if m else (None, None)


def segmentos(valores):
    """Trechos contínuos: lacunas de medição nunca viram pontos inventados."""
    trecho = []
    for i, valor in enumerate(valores):
        if valor is None or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            if trecho:
                yield trecho
                trecho = []
        else:
            trecho.append((i, valor))
    if trecho:
        yield trecho


def disco_principal(d):
    espacos = d.get("espaco") or {}
    discos = como_lista(d.get("discos"))
    nomes = sorted(set(espacos) | {str(v.get("nome", ""))[:2] for v in discos if v.get("nome")})
    return "C:" if "C:" in nomes else (nomes[0] if nomes else "")


class Desenho:
    # A tela tem uma malha de referência de 1672 × 941. A fonte usa a
    # menor escala para não colidir com outros elementos em janelas estreitas.
    def ponto(self, x, y):
        return x * self.sx, y * self.sy

    def coords_p(self, pontos):
        return [v * (self.sx if i % 2 == 0 else self.sy) for i, v in enumerate(pontos)]

    def linha(self, *p, cor, largura=1, **kw):
        return self.tela.create_line(self.coords_p(p), fill=cor, width=max(1, largura*self.sf), **kw)

    def poligono(self, p, cor, contorno="", largura=1, **kw):
        return self.tela.create_polygon(self.coords_p(p), fill=cor, outline=contorno,
                                        width=max(1, largura*self.sf), **kw)

    def ret(self, x, y, w, h, cor, contorno="", largura=1):
        return self.tela.create_rectangle(*self.ponto(x, y), *self.ponto(x+w, y+h), fill=cor,
                                          outline=contorno, width=max(1, largura*self.sf))

    def oval(self, x, y, w, h, cor, contorno="", largura=1):
        return self.tela.create_oval(*self.ponto(x, y), *self.ponto(x+w, y+h), fill=cor,
                                     outline=contorno, width=max(1, largura*self.sf))

    def caixa(self, x, y, w, h, cor=None, contorno=None, r=14, largura=1.5):
        p = [x+r,y, x+w-r,y, x+w,y, x+w,y+r, x+w,y+h-r, x+w,y+h,
             x+w-r,y+h, x+r,y+h, x,y+h, x,y+h-r, x,y+r, x,y]
        return self.poligono(p, cor or tema.CARTAO, contorno or tema.TRILHO, largura, smooth=True)

    def txt(self, x, y, texto, tam=17, cor=None, negrito=False, ancora="w", limite=None, **kw):
        px = max(9, round(tam*self.sf))
        estilo = "bold" if negrito else "normal"
        texto = str(texto)
        if limite is not None:
            chave = (texto, round(limite*self.sx), px, estilo, tema.FONTE)
            if chave not in self.cortes:
                fonte = tkfont.Font(family=tema.FONTE, size=-px, weight=estilo)
                curto = texto
                while curto and fonte.measure(curto if curto == texto else curto + "…") > limite*self.sx:
                    curto = curto[:-1]
                if len(self.cortes) > 500:
                    self.cortes.clear()
                self.cortes[chave] = curto if curto == texto else curto.rstrip() + "…"
            texto = self.cortes[chave]
        return self.tela.create_text(*self.ponto(x, y), text=texto, fill=cor or tema.TEXTO,
                                     font=(tema.FONTE, -px, estilo), anchor=ancora, **kw)

    def icone(self, nome, x, y, tamanho, cor):
        # Ícones vetoriais próprios; independem de emoji, fontes extras ou downloads.
        s = tamanho / 32
        def l(p, w=2.6):
            self.linha(*[v*s+(x if i % 2 == 0 else y) for i,v in enumerate(p)], cor=cor,
                       largura=w*s, capstyle="round", joinstyle="round")
        def box(a,b,c,d,fill="",w=2.5):
            self.ret(x+a*s,y+b*s,c*s,d*s,fill,cor,w*s)
        def circ(a,b,c,d,fill="",w=2.5):
            self.oval(x+a*s,y+b*s,c*s,d*s,fill,cor,w*s)
        def poly(p):
            self.poligono([v*s+(x if i % 2 == 0 else y) for i,v in enumerate(p)], cor)
        if nome == "monitor":
            box(2,3,28,20); l([16,23,16,29,9,29,23,29])
            l([6,14,12,14,15,8,20,18,24,14,27,14],1.6)
        elif nome == "cpu":
            box(7,7,18,18,w=3); box(12,12,8,8,w=1.7)
            for i in (9,16,23):
                l([i,1,i,7]); l([i,25,i,31]); l([1,i,7,i]); l([25,i,31,i])
        elif nome == "gpu":
            box(3,7,27,19,w=3); circ(6,10,11,11); circ(18,10,10,10)
            l([1,4,4,4,4,29]); l([9,26,9,29,23,29]); l([11,15,13,15]); l([22,15,24,15])
        elif nome == "ram":
            box(2,8,28,15,cor,w=1); 
            for i in (5,14,23):
                self.ret(x+i*s,y+12*s,5*s,6*s,tema.CARTAO)
            for i in range(4,30,5):
                l([i,23,i,27],1.8)
        elif nome == "term":
            l([12,19,12,5,14,2,18,2,20,5,20,19]); circ(9,18,14,12)
            l([16,7,16,23],2); circ(13,22,6,6,cor,1)
        elif nome == "onda":
            l([2,17,8,17,12,8,16,24,21,12,25,17,30,17])
        elif nome == "raio":
            poly([18,1,5,18,15,18,12,31,28,12,18,12])
        elif nome == "db":
            circ(5,2,22,9,cor,1); 
            for a in (9,16,23):
                l([5,a,8,a+3,16,a+5,24,a+3,27,a],2.6)
        elif nome == "home":
            poly([1,14,16,2,31,14,27,14,27,29,19,29,19,20,13,20,13,29,5,29,5,14])
        elif nome == "graficos":
            for a,b in ((3,18),(13,7),(23,12)):
                self.ret(x+a*s,y+b*s,6*s,(29-b)*s,cor)
            l([2,30,30,30],1.6)
        elif nome == "lista":
            box(2,4,28,24,w=2)
            for b in (10,16,22):
                circ(6,b-1,3,3,cor,1); l([13,b,25,b],1.6)
        elif nome == "historico":
            circ(4,4,24,24); l([16,8,16,17,22,20]); l([2,8,2,17,11,17])
        elif nome == "paleta":
            circ(2,2,28,27,cor,1)
            for a,b in ((8,8),(17,6),(23,13),(10,19)):
                self.oval(x+a*s,y+b*s,4*s,4*s,tema.FUNDO)
            self.oval(x+21*s,y+22*s,12*s,10*s,tema.FUNDO)
        elif nome == "config":
            circ(5,5,22,22,cor,1)
            self.oval(x+11*s,y+11*s,10*s,10*s,tema.CARTAO)
            for i in range(8):
                a=i*math.pi/4
                l([16+10*math.cos(a),16+10*math.sin(a),16+15*math.cos(a),16+15*math.sin(a)],4)
        elif nome == "info":
            circ(2,2,28,28,cor,1)
            self.txt(x+16*s,y+16*s,"i",23*s,tema.CARTAO,True,"center")
        elif nome == "disco":
            l([7,4,25,4,29,19,29,27,3,27,3,19,7,4]); l([4,18,28,18])
            circ(21,21,3,3,cor,1)
        elif nome == "seta":
            l([16,27,16,5,6,15,16,5,26,15])
        else:
            l([3,16,29,16]); l([16,3,16,29])

    def acao(self,x,y,w,h,funcao):
        self.acoes.append((*self.ponto(x,y), *self.ponto(x+w,y+h), funcao))

    def abrir_programa(self,x,y,w,h,nome):
        self.areas.append((*self.ponto(x,y), *self.ponto(x+w,y+h), nome))

    def area_rolagem(self,chave,x,y,w,h):
        self.quadros[chave] = (*self.ponto(x,y), *self.ponto(x+w,y+h))

    def barra(self,x,y,w,v,cor,h=9):
        self.caixa(x,y,w,h,tema.TRILHO,tema.TRILHO,r=h/2,largura=0)
        if v is not None and v > 0:
            largura = w*max(0,min(100,v))/100
            self.caixa(x,y,largura,h,cor,cor,r=min(h/2,largura/2),largura=0)

    def grafico(self, x,y,w,h, valores, cor, teto=100, preencher=True):
        valores = list(valores)
        if not tema.opcoes["graficos"]:
            return
        self.linha(x,y+h,x+w,y+h,cor=misturar(tema.CARTAO,tema.TRILHO,.6))
        for parte in segmentos(valores):
            p = []
            for i,v in parte:
                p += [x+w*(i+90-len(valores))/89, y+h-h*max(0,min(teto,v))/max(teto,1)]
            if len(p) >= 4:
                if preencher:
                    self.poligono([p[0],y+h,*p,p[-2],y+h],misturar(tema.CARTAO,cor,.13))
                self.linha(*p,cor=cor,largura=2.6,joinstyle="round",capstyle="round")
            elif p:
                self.oval(p[0]-2,p[1]-2,4,4,cor)

    def registrar_series(self,d):
        app = d.get("fps_app") or ""
        if app and app != self.fps_serie_app:
            self.hist_fps.clear()
            self.fps_serie_app = app
            # Extremos da sessão visível, não misturados com outro aplicativo.
            self.fps_extremos = {}
        v = d.get("fps")
        self.hist_fps.append(v if app else None)
        if app and v is not None:
            minimo,maximo = self.fps_extremos.get(app,(v,v))
            self.fps_extremos[app] = min(minimo,v),max(maximo,v)
        atuais = {str(item.get("nome",""))[:2]:item.get("ativo") for item in como_lista(d.get("discos")) if item.get("nome")}
        for disco in set(self.hist_discos) | set(atuais):
            self.hist_discos.setdefault(disco,collections.deque(maxlen=90)).append(atuais.get(disco))

    def atualizador(self,item,fmt,cor_de=None):
        ultimo=[None]
        def aplicar(v):
            texto=fmt.format(v)
            cor=cor_de(v) if cor_de else tema.TEXTO
            if (texto,cor)!=ultimo[0]:
                self.tela.itemconfigure(item,text=texto,fill=cor)
                ultimo[0]=(texto,cor)
        return aplicar

    def valor_vivo(self,chave,x,y,fmt,tam=38,cor=None,ancora="w",cor_de=None):
        v=self.mostrado.get(chave,self.dados.get(chave))
        if self.dados.get(chave) is None:
            v=None
        # Percentuais grandes mantêm o branco da referência; alerta de nível continua visível pelo gráfico.
        item=self.txt(x,y,fmt.format(v) if v is not None else "—",tam,cor_de(v) if cor_de and v is not None else cor or tema.TEXTO,True,ancora)
        if v is not None:
            self.vivos[chave]=self.atualizador(item,fmt,cor_de)
        return v

    def resumo_simples(self):
        def recente(k):
            v=[x for x in list(self.hist[k])[-10:] if x is not None]
            return sum(v)/len(v) if len(v)==10 else 0
        if recente("ram")>=85:
            return tema.AMARELO,"Memória quase cheia"
        if recente("cpu")>=90:
            return tema.AMARELO,"Processador muito ocupado"
        if recente("gpu")>=90:
            return tema.AZUL,"GPU bem ocupada"
        return tema.VERDE,"Monitoramento ativo"

    def ir_pagina(self,pagina):
        self.pagina=pagina
        self.desenhar()

    def escolher_tema(self,nome):
        tema.escolher(nome)
        self.atualizar_aparencia()

    def desenhar(self):
        self.tela.configure(bg=tema.FUNDO)
        self.tela.comecar()
        try:
            self.desenhar_tudo()
        finally:
            self.tela.terminar()
        # O painel de widgets é independente dos itens redesenhados no Canvas.
        sincronizar = getattr(self, "sincronizar_painel_config", None)
        if sincronizar:
            sincronizar()

    def desenhar_tudo(self):
        self.areas,self.acoes,self.quadros,self.vivos=[],[],{},{}
        self.sx=max(1,self.tela.winfo_width())/1672
        self.sy=max(1,self.tela.winfo_height())/941
        self.sf=min(self.sx,self.sy)
        # Evita desenhar em uma janela que ainda não recebeu seu tamanho.
        if self.sf<.3:
            return
        d=self.dados or {}
        self.cabecalho(d)
        self.navegacao()
        self.temas()
        if self.pagina in ("historico", "aparencia", "config"):
            titulo, subtitulo = {
                "historico": ("Histórico", "Consulte as medições registradas ao longo do tempo."),
                "aparencia": ("Aparência", "Personalize as cores, os temas e a apresentação do monitor."),
                "config": ("Configurações", "Gerencie os medidores, alertas e ferramentas do aplicativo."),
            }[self.pagina]
            self.boas_vindas(titulo, subtitulo)
            self.caixa(246, 183, 1402, 638)
            return
        if not self.dados:
            self.txt(940,445,self.erro or "Iniciando a coleta de dados…",24,
                     tema.VERMELHO if self.erro else tema.SUAVE,True,"center",limite=1300)
            return
        if self.pagina=="processos":
            self.pagina_processos(d)
        elif self.pagina=="graficos":
            self.pagina_graficos(d)
        else:
            self.pagina_monitor(d)

    def cabecalho(self,d):
        self.ret(0,0,1672,54,tema.FUNDO)
        self.icone("monitor",22,18,34,tema.AZUL)
        self.txt(74,36,"Monitor do PC",16,tema.TITULO,True)
        self.linha(0,54,1672,54,cor=tema.TRILHO)
        cor,estado=self.resumo_simples()
        if not self.dados:
            cor,estado=tema.AZUL,"Iniciando coleta"
        if DEMO:
            cor,estado=tema.AMARELO,"DEMONSTRAÇÃO · dados simulados"
        if self.erro:
            cor,estado=tema.VERMELHO,self.erro
        elif d.get("alerta"):
            cor,estado=tema.VERMELHO,str(d["alerta"])
        self.oval(971,23,11,11,cor)
        self.txt(991,29,estado,13,cor if self.erro or d.get("alerta") else tema.SUAVE,limite=270)
        self.txt(1295,29,f"{datetime.datetime.now():%H:%M:%S}",13,tema.SUAVE,ancora="e")
        # O botão Atualizar permanece um botão Tk nativo à direita.

    def navegacao(self):
        self.caixa(0,73,223,786,tema.CARTAO,tema.CARTAO,r=14)
        itens=(("monitor","Monitor","home",lambda:self.ir_pagina("monitor")),
               ("graficos","Gráficos","graficos",lambda:self.ir_pagina("graficos")),
               ("processos","Processos","lista",lambda:self.ir_pagina("processos")),
               ("historico","Histórico","historico",lambda:self.abrir_configuracoes("historico")),
               ("aparencia","Aparência","paleta",lambda:self.abrir_configuracoes("aparencia")),
               ("config","Configurações","config",lambda:self.abrir_configuracoes()))
        for i,(chave,rotulo,icone,fn) in enumerate(itens):
            y=90+i*60
            ativo=self.pagina==chave
            if ativo:
                acento="#5147e8" if tema.tema_atual=="Escuro" and not tema.proprias else tema.GPU
                base=misturar(tema.CARTAO,acento,.35)
                self.caixa(10,y,203,58,base,misturar(base,acento,.38),r=9)
                self.ret(10,y+9,3,40,acento)
            cor=tema.TITULO if ativo else tema.SUAVE
            self.icone(icone,28,y+16,27,cor)
            self.txt(74,y+30,rotulo,17,cor,ativo)
            self.acao(10,y,203,58,fn)
        self.icone("monitor",84,718,55,tema.SUAVE)
        self.txt(111,788,"Monitor do PC",17,tema.TITULO,True,"center")
        self.txt(111,812,"Seu sistema sempre",12,tema.SUAVE,ancora="center")
        self.txt(111,828,"sob controle",12,tema.SUAVE,ancora="center")

    def temas(self):
        self.linha(241,845,1651,845,cor=tema.TRILHO)
        self.icone("paleta",245,864,28,tema.SUAVE)
        self.txt(283,879,"Temas:",15,tema.TEXTO)
        for i,(nome,cores) in enumerate(tema.TEMAS.items()):
            x=364+i*171
            ativo=tema.tema_atual==nome
            fundo=cores["fundo"]
            self.caixa(x,860,144,40,fundo,tema.AZUL if ativo else tema.SUAVE,r=8,largura=2.5 if ativo else 1.3)
            if nome in ("Oceano","Roxo"):
                inicio,fim=("#07a7bd","#043c7d") if nome=="Oceano" else ("#4825ab","#300673")
                for j in range(16):
                    self.ret(x+7+j*8.1,864,8.3,32,misturar(inicio,fim,j/15))
            elif nome=="Gamer":
                for j,cor in enumerate((cores["cpu"],cores["azul"],cores["gpu"])):
                    a=x+8+j*39
                    self.poligono([a,896,a+13,896,a+47,864,a+34,864],cor)
            self.txt(x+72,919,nome,14,tema.TEXTO,ativo,"center")
            self.acao(x,854,144,77,lambda n=nome:self.escolher_tema(n))

    def boas_vindas(self,titulo,sub):
        # A faixa angular usa tons derivados do tema, como no mockup.
        acento="#3044e5" if tema.tema_atual=="Escuro" and not tema.proprias else tema.GPU
        for j in range(60):
            x=904+j*9
            cor=misturar(tema.FUNDO,acento,.015+j*.012)
            self.poligono([x,87,x+10,87,x+68,152,x+58,152],cor)
        for x in (1468,1501,1535):
            self.poligono([x,87,x+18,87,x+76,152,x+58,152],misturar(tema.FUNDO,acento,.34))
        self.icone("monitor",252,80,82,tema.AZUL)
        self.txt(369,102,titulo,31,tema.TITULO,True,limite=1000)
        self.txt(369,136,sub,18,tema.SUAVE,limite=1050)

    def painel_medidor(self,k,x,y,w,h,d):
        cor=tema.cor(k)
        self.caixa(x,y,w,h,tema.CARTAO,misturar(tema.TRILHO,cor,.25))
        # Iluminação sutil no bordo e o traço vertical colorido do projeto.
        for j in range(12):
            self.ret(x+7+j*6,y+9,6,h-19,misturar(tema.CARTAO,cor,.13*(1-j/12)))
        self.linha(x+3,y+14,x+3,y+147,cor=cor,largura=4,capstyle="round")
        self.icone(k,x+35,y+24,49,cor)
        dx=121 if k=="ram" else 105
        self.txt(x+dx,y+46,k.upper(),24,tema.TITULO,True)
        cor_nivel=lambda v: cor_medidor(k,v) if tema.opcoes["nivel"] and v>=70 else tema.TEXTO
        valor=self.valor_vivo(k,x+dx,y+98,"{:.0f}%",46,cor_de=cor_nivel)
        self.txt(x+dx,y+134,"Uso atual",16,tema.SUAVE)
        # As divisões conservam proporção mesmo quando um medidor é ocultado.
        div=x+w*.58
        self.linha(div,y+34,div,y+148,cor=tema.TRILHO,largura=2)
        if k=="ram":
            usada,total=memoria_gb(d.get("ram_texto"))
            for j,(v,c) in enumerate(((usada,cor),(total,tema.AZUL))):
                yy=y+49+j*42
                self.icone("db",div+26,yy-13,24,c)
                self.txt(div+65,yy,formato(v," GB",1),19,tema.TEXTO,True,limite=x+w-div-72)
        else:
            itens=[]
            if tema.visivel("monitor","temp_"+k):
                itens.append(("term",formato(d.get("temp_"+k)," °C")))
            if tema.visivel("monitor","extra_"+k):
                clock=d.get("clock_"+k)
                itens.extend((("onda",formato(clock/1000 if clock is not None else None," GHz",2)),
                              ("raio",formato(d.get("watts_"+k)," W"))))
            for j,(icone,texto) in enumerate(itens):
                yy=y+47+j*40
                self.icone(icone,div+25,yy-13,25,cor)
                self.txt(div+67,yy,texto,19,tema.TEXTO,True,limite=x+w-div-72)
        # Traços fixos por componente; opção de nível colore o traço somente em carga alta.
        linha_cor=cor_medidor(k,valor) if tema.opcoes["nivel"] and valor is not None and valor>=70 else cor
        self.grafico(x+6,y+h-67,w-12,57,self.hist[k],linha_cor)

    def painel_fps(self,x,y,w,h,d):
        self.caixa(x,y,w,h)
        self.icone("monitor",x+27,y+22,36,tema.AZUL)
        self.txt(x+80,y+40,"FPS",19,tema.TITULO,True)
        self.valor_vivo("fps",x+31,y+115,"{:.0f}",56 if (d.get("fps") or 0)>=1000 else 75)
        self.txt(x+29,y+169,"Quadros por segundo",16,tema.SUAVE)
        if not d.get("fps_app"):
            self.txt(x+28,y+189,"Sem jogo detectado",12,tema.SUAVE)
        else:
            self.txt(x+28,y+189,d.get("fps_app"),12,tema.SUAVE,limite=w*.24)
        div=x+w*.24
        self.linha(div,y+47,div,y+h-14,cor=tema.TRILHO,largura=1.5)
        minimo,maximo=self.fps_extremos.get(d.get("fps_app"),(None,None))
        vals=[("↑",maximo,"Máx.",tema.VERDE),("↓",minimo,"Mín.",tema.AZUL),
              ("∿",d.get("fps_media"),"Médio",tema.GPU)]
        if tema.visivel("monitor","fps1"):
            vals.append(("·",d.get("fps_1"),"1% low",tema.AMARELO))
        for j,(s,v,label,cor) in enumerate(vals):
            yy=y+75+j*32
            self.txt(div+24,yy,s,22,cor,True)
            self.txt(div+50,yy,formato(v),20,cor if j<2 else tema.TEXTO,True)
            self.txt(div+113,yy,label,14,tema.SUAVE)
        gx=x+w*.445
        self.linha(gx,y+47,gx,y+h-14,cor=tema.TRILHO,largura=1.5)
        valores=list(self.hist_fps)
        teto=max([60]+[v*1.12 for v in valores if v is not None])
        self.grafico(gx+5,y+49,x+w-20-gx,y+h-14-(y+49),valores,tema.VERDE,teto)
        if not any(v is not None for v in valores):
            msg="Sem leituras de FPS" if DEMO or not getattr(self,"fps",None) else self.fps.status
            self.txt((gx+x+w)/2,y+h/2,msg,15,tema.SUAVE,ancora="center",limite=x+w-gx-35)

    def mini_processos(self,x,y,w,h,d):
        self.caixa(x,y,w,h)
        self.icone("lista",x+19,y+15,27,tema.AZUL)
        self.txt(x+60,y+27,"Processos que mais consomem",18,tema.TITULO,True,limite=w-87)
        self.acao(x,y,w,50,lambda:self.ir_pagina("processos"))
        cpu=como_lista(d.get("top_cpu"))
        ram={p.get("nome","").casefold():p.get("valor") for p in como_lista(d.get("top_ram"))}
        dados=cpu if tema.opcoes["abrir_cpu"] else []
        if not dados and tema.opcoes["abrir_ram"]:
            dados=como_lista(d.get("top_ram"))
        cpu_map={p.get("nome","").casefold():p.get("valor") for p in cpu}
        inicio=self.rolagem["resumo"]=max(0,min(self.rolagem["resumo"],len(dados)-4))
        self.area_rolagem("resumo",x,y+43,w,h-43)
        for j,p in enumerate(dados[inicio:inicio+4]):
            yy=y+72+j*36
            nome=str(p.get("nome",""))
            cor=(tema.AZUL,tema.GPU,tema.RAM,tema.SUAVE)[j]
            self.caixa(x+20,yy-13,27,27,misturar(tema.CARTAO,cor,.58),cor,r=7)
            self.txt(x+33.5,yy,nome[:1].upper(),17,tema.TITULO,True,"center")
            self.txt(x+60,yy,nome,16,tema.TEXTO,limite=w*.42)
            self.txt(x+w*.69,yy,formato(cpu_map.get(nome.casefold()),"%",1) if tema.opcoes["abrir_cpu"] else "—",16,tema.TEXTO,True,"e")
            self.txt(x+w-55,yy,formato(ram.get(nome.casefold())," MB") if tema.opcoes["abrir_ram"] else "—",15,tema.SUAVE,ancora="e")
            self.abrir_programa(x+17,yy-16,w-35,32,nome)
            if j<3:
                self.linha(x+17,yy+18,x+w-17,yy+18,cor=misturar(tema.CARTAO,tema.TRILHO,.45))
        if not dados:
            self.txt(x+25,y+76,"Nenhum processo disponível",16,tema.SUAVE)
        self.scrollbar(x+w-17,y+52,h-66,inicio,len(dados),4)

    def scrollbar(self,x,y,h,inicio,total,cabem):
        if total>cabem:
            self.caixa(x,y,6,h,tema.TRILHO,tema.TRILHO,r=3)
            tamanho=max(16,h*cabem/total)
            pos=(h-tamanho)*inicio/(total-cabem)
            self.caixa(x,y+pos,6,tamanho,tema.SUAVE,tema.SUAVE,r=3)

    def sistema(self,x,y,w,h,d):
        self.caixa(x,y,w,h)
        self.icone("info",x+17,y+15,25,tema.AZUL)
        self.txt(x+58,y+27,"Informações do Sistema",18,tema.TITULO,True,limite=w-70)
        usada,total=memoria_gb(d.get("ram_texto"))
        sistema=f"{platform.system()} {platform.release()}"
        if platform.system()=="Windows":
            # platform.win32_edition informa a edição sem presumir Pro.
            edicao=platform.win32_edition()
            if edicao:
                sistema+=" "+edicao
        info=(("Sistema Operacional:",sistema),("Processador:",self.pecas.cpu or "—"),
              ("Placa de Vídeo:",self.pecas.gpu or "—"),("Memória Total:",formato(total," GB",1)))
        if DEMO:
            info=(("Sistema Operacional:","Windows 11 (demo)"),("Processador:","Intel Core i5-10400F"),
                  ("Placa de Vídeo:","AMD Radeon RX 7600"),("Memória Total:","16 GB"))
        for j,(label,v) in enumerate(info):
            yy=y+64+j*24
            self.txt(x+18,yy,label,15,tema.SUAVE,limite=w*.45)
            self.txt(x+w*.50,yy,v,15,tema.TEXTO,limite=w*.48-12)
        self.acao(x,y,w,h,lambda:self.abrir_configuracoes("instalado"))

    def temperaturas(self,x,y,w,h,d):
        self.caixa(x,y,w,h)
        self.icone("term",x+18,y+15,25,tema.AZUL)
        self.txt(x+53,y+27,"Temperaturas",18,tema.TITULO,True)
        itens=[]
        if tema.visivel("monitor","temp_cpu"):
            itens.append(("CPU",d.get("temp_cpu"),tema.CPU))
        if tema.visivel("monitor","temp_gpu"):
            itens.append(("GPU",d.get("temp_gpu"),tema.GPU))
            # O coletor atual não mede a placa-mãe; se houver hotspot, não o confunde com ela.
            itens.append(("Hot spot" if d.get("temp_hotspot") is not None else "Placa Mãe",
                          d.get("temp_hotspot") if d.get("temp_hotspot") is not None else None,tema.RAM))
        if not itens:
            self.txt(x+19,y+79,"Temperaturas ocultas",16,tema.SUAVE)
        for j,(label,v,cor) in enumerate(itens):
            yy=y+63+j*33
            self.txt(x+19,yy,label,16,tema.TEXTO)
            self.txt(x+w*.46,yy,formato(v," °C"),16,tema.TEXTO,True,"e")
            self.barra(x+w*.50,yy-4,w*.46,v,cor,10)

    def disco(self,x,y,w,h,d):
        self.caixa(x,y,w,h)
        self.icone("disco",x+18,y+15,25,tema.AZUL)
        self.txt(x+59,y+27,"Uso de Disco",18,tema.TITULO,True)
        nome=disco_principal(d)
        esp=(d.get("espaco") or {}).get(nome)
        ver_esp=tema.visivel("monitor","espaco")
        ver_atv=tema.visivel("monitor","discos")
        uso=100*(1-esp[0]/esp[1]) if ver_esp and esp and esp[1]>0 else None
        atv=next((v.get("ativo") for v in como_lista(d.get("discos")) if str(v.get("nome",""))[:2]==nome),None)
        numero=uso if ver_esp else atv if ver_atv else None
        self.txt(x+40,y+86,formato(numero,"%"),43,tema.TEXTO,True)
        self.txt(x+40,y+124,"Espaço usado" if ver_esp else "Atividade" if ver_atv else "Oculto",14,tema.SUAVE)
        div=x+w*.40
        self.linha(div,y+56,div,y+h-14,cor=tema.TRILHO,largura=1.5)
        if ver_esp and esp and esp[1]>0:
            self.txt(div+28,y+67,f"{nome} {esp[1]-esp[0]:.0f} GB / {esp[1]:.0f} GB",16,tema.TEXTO,limite=x+w-div-40)
            self.barra(div+28,y+88,x+w-div-49,uso,tema.AZUL,10)
        elif ver_atv:
            self.txt(div+28,y+67,f"{nome or 'Disco'} · atividade",16,tema.TEXTO,limite=x+w-div-40)
        elif ver_esp:
            self.txt(div+28,y+67,"Sem leitura de espaço",15,tema.SUAVE,limite=x+w-div-40)
        if ver_atv:
            self.txt(div+28,y+112,"Atividade do disco",12,tema.SUAVE)
            self.grafico(div+28,y+122,x+w-div-49,25,self.hist_discos.get(nome,()),tema.AZUL)
        self.acao(x,y,w,h,lambda:self.ir_pagina("graficos"))

    def pagina_monitor(self,d):
        self.boas_vindas("Bem-vindo de volta!","Acompanhe o desempenho do seu computador em tempo real.")
        cartoes=[k for k in ("cpu","gpu","ram") if tema.visivel("monitor",k)]
        if cartoes:
            w=(1402-27*(len(cartoes)-1))/len(cartoes)
            posicoes=((246,430),(704,439),(1182,466)) if len(cartoes)==3 else tuple((246+i*(w+27),w) for i in range(len(cartoes)))
            for k,(x,w) in zip(cartoes,posicoes):
                self.painel_medidor(k,x,183,w,229,d)
        else:
            self.caixa(246,183,1402,229)
            self.txt(947,296,"Medidores ocultos nas configurações",20,tema.SUAVE,ancora="center")
        fps=tema.visivel("monitor","fps")
        processos=tema.visivel("monitor","processos")
        if fps:
            self.painel_fps(246,439,870 if processos else 1402,201,d)
        if processos:
            self.mini_processos(1139 if fps else 246,439,509 if fps else 1402,201,d)
        if not (fps or processos):
            self.caixa(246,439,1402,201)
            self.txt(947,539,"FPS e processos ocultos",20,tema.SUAVE,ancora="center")
        self.sistema(246,662,450,158,d)
        self.temperaturas(718,662,455,158,d)
        self.disco(1196,662,452,158,d)
        if self.aviso_log:
            self.txt(246,833,self.aviso_log,12,tema.AMARELO,limite=1390)

    def pagina_processos(self,d):
        self.boas_vindas("Processos","Veja os programas, expanda os processos e localize seus arquivos.")
        if not tema.visivel("monitor","processos"):
            self.caixa(246,183,1402,638)
            self.txt(947,480,"A lista de processos está oculta.",22,tema.SUAVE,ancora="center")
            self.acao(246,183,1402,638,lambda:self.abrir_configuracoes("mostrar"))
            return
        for i,(chave,titulo,fmt,opcao) in enumerate(LISTAS):
            x=246+i*711
            y,w,h=183,691,638
            aberta=tema.opcoes[opcao]
            self.caixa(x,y,w,h)
            self.icone("lista",x+20,y+17,26,tema.AZUL)
            self.txt(x+57,y+30,titulo,19,tema.TITULO,True,limite=w-100)
            self.txt(x+w-24,y+30,"▼" if aberta else "▶",18,tema.SUAVE,ancora="e")
            self.acao(x,y,w,54,lambda o=opcao:self.alternar_lista(o))
            if not aberta:
                self.txt(x+24,y+80,"Lista recolhida · clique no título para exibir",15,tema.SUAVE)
                continue
            linhas=montar_linhas(como_lista(d.get(chave)),self.abertos[chave])
            cabem=13
            inicio=self.rolagem[chave]=max(0,min(self.rolagem[chave],len(linhas)-cabem))
            self.area_rolagem(chave,x,y+55,w,h-55)
            for j,(tipo,nome,v,extra,expandido) in enumerate(linhas[inicio:inicio+cabem]):
                yy=y+81+j*40
                if tipo=="processo":
                    self.txt(x+62,yy,f"Processo {extra}",16,tema.SUAVE)
                else:
                    if extra>1:
                        self.txt(x+25,yy,"▼" if expandido else "▶",16,tema.SUAVE)
                        self.acao(x+10,yy-17,42,34,lambda c=chave,n=nome:self.alternar_programa(c,n))
                    self.txt(x+58,yy,nome+(f" ({extra})" if extra>1 else ""),17,tema.TEXTO,limite=w-220)
                    self.abrir_programa(x+54,yy-17,w-90,34,nome)
                self.txt(x+w-32,yy,fmt.format(v),17,tema.TEXTO,True,"e")
                self.linha(x+18,yy+19,x+w-18,yy+19,cor=misturar(tema.CARTAO,tema.TRILHO,.6))
            if not linhas:
                self.txt(x+25,y+80,"Sem processos disponíveis",17,tema.SUAVE)
            self.scrollbar(x+w-15,y+60,520,inicio,len(linhas),cabem)
            self.txt(x+22,y+h-18,"Role para ver todos · clique no nome para localizar",15,tema.SUAVE)

    def pagina_graficos(self,d):
        self.boas_vindas("Gráficos","Acompanhe as medições detalhadas da sessão atual.")
        for i,k in enumerate(("cpu","gpu","ram")):
            x=246+i*478
            self.caixa(x,183,446,240)
            self.icone(k,x+22,202,39,tema.cor(k))
            self.txt(x+78,222,k.upper(),23,tema.TITULO,True)
            if not tema.visivel("monitor",k):
                self.txt(x+22,280,"Medidor oculto",17,tema.SUAVE)
                continue
            n,soma,maximo=self.stats[k]
            self.txt(x+22,267,formato(d.get(k),"%"),36,tema.TEXTO,True)
            self.txt(x+422,267,f"Média {soma/n:.0f}% · Máx. {maximo:.0f}%" if n else "Sem leituras",15,tema.SUAVE,ancora="e")
            self.grafico(x+22,302,402,99,self.hist[k],tema.cor(k))
        self.caixa(246,446,691,375)
        self.icone("disco",267,462,29,tema.AZUL)
        self.txt(307,479,"Discos · atividade e espaço",20,tema.TITULO,True)
        espacos=d.get("espaco") or {}
        discos=como_lista(d.get("discos"))
        nomes=sorted(set(espacos)|{str(v.get("nome",""))[:2] for v in discos if v.get("nome")})
        va,ve=tema.visivel("monitor","discos"),tema.visivel("monitor","espaco")
        if not (va or ve):
            self.txt(269,525,"Medidores de disco ocultos",17,tema.SUAVE)
        for j,nome in enumerate(nomes[:6] if va or ve else []):
            yy=524+j*43
            self.txt(269,yy,nome,16,tema.TEXTO,True)
            ds=next((i for i in discos if str(i.get("nome",""))[:2]==nome),{})
            livre=espacos.get(nome)
            partes=[]
            if va:
                partes.append(f"{formato(ds.get('ativo'),'%')} ativo · lê {formato(ds.get('leitura'),' MB/s',1)} · grava {formato(ds.get('escrita'),' MB/s',1)}")
            if ve and livre:
                partes.append(f"{livre[0]:.0f} GB livres de {livre[1]:.0f} GB")
            self.txt(320,yy," | ".join(partes) or "—",15,tema.SUAVE,limite=590)
        self.caixa(957,446,691,375)
        self.icone("onda",978,462,30,tema.AZUL)
        self.txt(1018,479,"Sensores, rede e memória de vídeo",20,tema.TITULO,True)
        linhas=[]
        if tema.visivel("monitor","extra_cpu"):
            linhas+=[("CPU · Frequência",formato(d.get("clock_cpu")," MHz")),("CPU · Potência",formato(d.get("watts_cpu")," W"))]
        if tema.visivel("monitor","extra_gpu"):
            linhas+=[("GPU · Frequência",formato(d.get("clock_gpu")," MHz")),("GPU · Potência",formato(d.get("watts_gpu")," W")),
                     ("GPU · Ventoinha",formato(d.get("vent_gpu")," RPM"))]
        if tema.visivel("monitor","rede"):
            linhas += [("VRAM em uso",formato(d.get("vram")," GB",2)),("Recebendo / enviando",formato(d.get("down")," MB/s",2)+" / "+formato(d.get("up")," MB/s",2))]
        if tema.visivel("monitor","ping"):
            linhas.append(("Ping até 1.1.1.1",formato(d.get("ping")," ms")))
        meu=d.get("proprio")
        if meu:
            linhas.append(("Consumo do monitor",f"CPU {meu['cpu']:.1f}% · RAM {meu['ram']:.0f} MB"))
        if self.aviso_log:
            self.txt(979,800,self.aviso_log,12,tema.AMARELO,limite=640)
        for j,(label,v) in enumerate(linhas):
            yy=521+j*28
            self.txt(979,yy,label,15,tema.SUAVE,limite=320)
            self.txt(1621,yy,v,15,tema.TEXTO,True,"e",limite=340)
