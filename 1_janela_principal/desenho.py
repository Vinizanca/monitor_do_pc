# ======================================================================
# DESENHO DA TELA: cartoes, barras, graficos, listas e rodape.
# ======================================================================
import datetime

from configuracao import DEMO
import tkinter.font as tkfont

import tema
from tema import como_lista, cor_medidor, nivel


# Parte do Monitor responsavel por desenhar na tela.
class Desenho:
    # Desenha um cartao de cantos arredondados.
    def caixa(self, x, y, w, h):
        r = 14
        p = [x+r, y, x+w-r, y, x+w, y, x+w, y+r, x+w, y+h-r, x+w, y+h, x+w-r, y+h,
             x+r, y+h, x, y+h, x, y+h-r, x, y+r, x, y]
        self.tela.create_polygon(p, smooth=True, fill=tema.CARTAO,
                                 outline=tema.TRILHO, width=1)

    # Escreve um texto na tela.
    def txt(self, x, y, texto, tam=10, cor=None, negrito=False, ancora="w", **kw):
        cor = cor or tema.TEXTO
        fonte = (tema.FONTE, -int(tam * 1.35), "bold" if negrito else "normal")
        return self.tela.create_text(x, y, text=texto, fill=cor, font=fonte, anchor=ancora, **kw)

    # Corta o texto que nao cabe na largura dada.
    def caber(self, texto, largura, tam=10, negrito=False):
        chave = (texto, largura, tam, negrito, tema.FONTE)
        if chave not in self.cortes:
            fonte = tkfont.Font(family=tema.FONTE, size=-int(tam * 1.35), weight="bold" if negrito else "normal")
            curto = texto
            while curto and fonte.measure(curto if curto == texto else curto + "…") > largura:
                curto = curto[:-1]
            if len(self.cortes) > 200:
                self.cortes.clear()
            self.cortes[chave] = curto if curto == texto else curto.rstrip() + "…"
        return self.cortes[chave]

    # Desenha uma barra de porcentagem.
    def barra(self, x, y, w, v, cor):
        self.tela.create_rectangle(x, y, x+w, y+8, fill=tema.TRILHO, width=0)
        if v is None:
            return None
        return self.tela.create_rectangle(x, y, x + w * max(0, min(v, 100)) / 100, y+8, fill=cor, width=0)

    # Cria uma funcao que altera so um numero e sua barra, sem redesenhar tudo.
    def atualizador(self, numero, formato, estado=None, preenchimento=None, barra=None, cor_de=None):
        """Funcao que altera somente o numero (e a barra) quando o texto visivel muda."""
        ultimo = [None]

        def aplicar(v):
            texto = formato.format(v)
            marca = (texto, round(v * 2))
            if marca == ultimo[0]:
                return
            ultimo[0] = marca
            extra = {}
            if cor_de:
                extra["fill"] = cor_de(v)
            self.tela.itemconfigure(numero, text=texto, **extra)
            if estado is not None:
                cor, nome = nivel(v)
                self.tela.itemconfigure(estado, text=nome, fill=cor)
            if preenchimento is not None:
                x, y, w = barra
                self.tela.coords(preenchimento, x, y, x + w * max(0, min(v, 100)) / 100, y+8)
                self.tela.itemconfigure(preenchimento, fill=cor_de(v) if cor_de else nivel(v)[0])

        return aplicar

    # Escolhe a frase de resumo mostrada no topo.
    def resumo_simples(self):
        def recente(k):
            v = [x for x in list(self.hist[k])[-10:] if x is not None]
            return sum(v) / len(v) if len(v) == 10 else 0
        if recente("ram") >= 85:
            return tema.AMARELO, "Memória quase cheia. Veja abaixo quais programas mais usam memória."
        if recente("cpu") >= 90:
            return tema.AMARELO, "Processador muito ocupado. Veja abaixo quais programas mais o usam."
        if recente("gpu") >= 90:
            return tema.AZUL, "Placa de vídeo bem ocupada. Em jogos sem limite de FPS, isso costuma ser normal."
        if len(self.hist["cpu"]) < 10:
            return tema.AZUL, "Coletando as primeiras leituras..."
        return tema.VERDE, "Nenhum uso muito alto e contínuo de CPU, RAM ou GPU nas últimas leituras."

    # Redesenha a tela, mudando no Tk apenas o que ficou diferente.
    def atualizar_sidebar(self):
        if not hasattr(self, "sidebar"):
            return
        self.sidebar.configure(bg=tema.FUNDO)
        for widget in self.sidebar.winfo_children():
            try:
                widget.configure(bg=tema.FUNDO)
            except tk.TclError:
                pass
        for widget, ativo in getattr(self, "sidebar_widgets", []):
            widget.configure(bg=tema.CARTAO if ativo else tema.FUNDO,
                             fg=tema.TITULO if ativo else tema.SUAVE)

    def desenhar(self):
        self.atualizar_sidebar()
        self.tela.configure(bg=tema.FUNDO)
        self.tela.comecar()
        try:
            self.desenhar_tudo()
        finally:
            self.tela.terminar()

    # Descreve a tela inteira.
    def desenhar_tudo(self):
        c = self.tela
        self.areas, self.acoes, self.quadros = [], [], {}
        self.vivos = {}
        W, H = max(c.winfo_width(), 860), max(c.winfo_height(), 780)
        m = 18
        self.txt(m, 27, "Visão geral", 19, tema.TITULO, True)
        self.txt(m, 52, "Acompanhe o desempenho do seu computador em tempo real", 9, tema.SUAVE)
        self.txt(W-420, 30, "DEMONSTRAÇÃO: dados simulados" if DEMO else f"{datetime.datetime.now():%H:%M:%S}",
                 11, tema.AMARELO if DEMO else tema.SUAVE, DEMO, "e")
        if not self.dados:
            self.txt(W/2, H/2, self.erro or "Iniciando a coleta de dados...", 12,
                     tema.VERMELHO if self.erro else tema.SUAVE, ancora="center", width=W-80)
            return
        d = self.dados
        cor, frase = (tema.VERMELHO, self.erro[:150]) if self.erro else self.resumo_simples()
        if d.get("alerta") and not self.erro:
            cor, frase = tema.VERMELHO, d["alerta"]
        self.caixa(m, 58, W-2*m, 44)
        c.create_oval(m+16, 74, m+28, 86, fill=cor, width=0)
        self.txt(m+40, 80, frase, 11)

        # cartoes principais: os escolhidos dividem a largura
        cartoes = [c_ for c_ in (("cpu", "Processador (CPU)"), ("ram", "Memória (RAM)"),
                                 ("gpu", "Placa de vídeo (GPU)")) if tema.visivel("monitor", c_[0])]
        lw = (W - (len(cartoes)+1)*m) / max(1, len(cartoes))
        p = self.pecas
        modelos = {"cpu": (p.cpu, f"Fonte do uso: {d.get('fonte_cpu', 'Windows')}"),
                   "ram": (p.ram, d.get("ram_texto") or ""),
                   "gpu": (p.gpu, "  |  ".join(t for t in (p.vram, f"Fonte: {d.get('fonte_gpu', 'Windows')}") if t))}
        for i, (k, titulo) in enumerate(cartoes):
            x, y = m + i*(lw+m), 116
            self.caixa(x, y, lw, 220)
            v = self.mostrado.get(k, d.get(k))
            estado = nivel(v)[1]
            cor = cor_medidor(k, v)
            modelo, sub = modelos[k]
            c.create_line(x+16, y+4, x+lw-16, y+4, fill=cor, width=3)
            self.txt(x+16, y+20, titulo, 11, tema.TITULO, True)
            self.txt(x+16, y+40, self.caber(modelo or "Modelo não identificado", lw-32, 9, True), 9,
                     tema.TEXTO if modelo else tema.SUAVE, True)
            self.txt(x+16, y+57, self.caber(sub, lw-32, 9), 9, tema.SUAVE)
            numero = self.txt(x+16, y+88, "--" if v is None else f"{v:.0f}%", 30, cor, True)
            situacao = self.txt(x+lw-16, y+88, estado, 10, nivel(v)[0], True, "e")
            cheio = self.barra(x+16, y+114, lw-32, v, cor)
            if v is not None:
                self.vivos[k] = self.atualizador(numero, "{:.0f}%", situacao, cheio, (x+16, y+114, lw-32),
                                                 lambda n, k=k: cor_medidor(k, n))
            if tema.opcoes["graficos"]:
                gx, gy, gw, gh = x+16, y+134, lw-32, 52
                c.create_line(gx, gy+gh, gx+gw, gy+gh, fill=tema.TRILHO)
                pontos = []
                for j, ponto in enumerate(self.hist[k]):
                    if ponto is not None:
                        pontos += [gx + gw*(j + 90 - len(self.hist[k]))/89, gy + gh - gh*min(ponto, 100)/100]
                if len(pontos) >= 4:
                    c.create_line(pontos, fill=cor, width=2, smooth=True)
            n, soma, maximo = self.stats[k]
            self.txt(x+16, y+204, f"Na sessão: média {soma/n:.0f}%  |  máximo {maximo:.0f}%" if n else "", 9,
                     tema.SUAVE)

        proximo = 350 if cartoes else 116  # o que for escondido nao ocupa espaco
        # FPS e temperaturas
        sensores = [c_ for c_ in (("fps", "FPS médio e mínimo"), ("temp_cpu", "Temperatura do processador"),
                                  ("temp_gpu", "Temperatura da placa"), ("ping", "Ping da internet"))
                    if tema.visivel("monitor", c_[0]) or tema.visivel("monitor", c_[0].replace("temp_", "extra_"))]
        if sensores:
            lw = (W - (len(sensores)+1)*m) / len(sensores)
            for i, (chave, titulo) in enumerate(sensores):
                x, y = m + i*(lw+m), proximo
                self.caixa(x, y, lw, 90)
                self.txt(x+16, y+20, self.caber(titulo, lw-28, 11, True), 11, tema.TITULO, True)
                v = self.mostrado.get(chave, d.get(chave))
                peca = chave[5:] if chave.startswith("temp_") else ""
                extra = tema.texto_extra(d, peca) if peca and tema.visivel("monitor", "extra_" + peca) else ""
                if extra:
                    self.txt(x+16, y+73, self.caber(extra, lw-32, 9), 9, tema.TEXTO)
                if v is None or d.get(chave) is None:
                    motivo = ""
                    if chave == "ping":
                        motivo = "sem resposta da internet"
                    elif not DEMO:
                        motivo = self.fps.status if chave == "fps" else self.temp.status
                    self.txt(x+16, y+48, "--", 20, tema.SUAVE, True)
                    if not extra:
                        self.txt(x+16, y+73, motivo, 8, tema.SUAVE)
                elif chave == "ping":
                    ruim = tema.VERMELHO if v >= 120 else tema.AMARELO if v >= 60 else tema.VERDE
                    self.txt(x+16, y+48, f"{v:.0f} ms", 20, ruim, True)
                    self.txt(x+16, y+73, "até o servidor 1.1.1.1 (não é o do jogo)", 8, tema.SUAVE)
                elif chave == "fps":
                    numero = self.txt(x+16, y+48, f"{v:.0f} FPS", 20, tema.AZUL, True)
                    self.vivos[chave] = self.atualizador(numero, "{:.0f} FPS")
                    minimo = "--" if d.get("fps_1") is None else f"{d['fps_1']:.0f}"
                    if tema.visivel("monitor", "fps1"):
                        self.txt(x+lw-16, y+48, f"1% low: {minimo}", 13 if lw > 300 else 10, tema.AMARELO, True, "e")
                    self.txt(x+16, y+73, f"{d['fps_app'][:24]}  |  na sessão: {d['fps_media']:.0f}", 8, tema.SUAVE)
                else:
                    quente = lambda t: tema.VERMELHO if t >= 85 else tema.AMARELO if t >= 75 else tema.VERDE
                    numero = self.txt(x+16, y+48, f"{v:.0f} °C", 20, quente(v), True)
                    self.vivos[chave] = self.atualizador(numero, "{:.0f} °C", cor_de=quente)
                    if chave == "temp_gpu" and d.get("temp_hotspot") is not None:
                        # ao lado do numero, deixando a linha de baixo para frequencia e watts
                        self.txt(x+lw-16, y+48, f"hot spot {d['temp_hotspot']:.0f} °C", 9, tema.SUAVE, ancora="e")
            proximo += 104

        # discos, VRAM e rede
        meio = (W - 3*m) / 2  # largura de meia tela
        ver_uso, ver_espaco = tema.visivel("monitor", "discos"), tema.visivel("monitor", "espaco")
        ver_discos, ver_rede = ver_uso or ver_espaco, tema.visivel("monitor", "rede")
        livres = d.get("espaco") or {}
        larg = meio if ver_discos and ver_rede else W - 2*m
        y = proximo
        if ver_discos:
            self.caixa(m, y, larg, 130)
            titulo = "Atividade dos discos (não é o espaço usado)" if ver_uso else "Espaço livre nos discos"
            if ver_uso and ver_espaco:
                titulo = "Discos: atividade e espaço livre"
            self.txt(m+16, y+20, titulo, 11, tema.TITULO, True)
            linhas = como_lista(d.get("discos")) if ver_uso else [{"nome": n} for n in livres]
            for j, disco in enumerate(linhas[:3]):
                yy = y + 48 + j*28
                nome = disco["nome"]
                self.txt(m+16, yy, nome, 10, negrito=True)
                livre = livres.get(nome[:2]) if ver_espaco else None
                texto = f"{livre[0]:.0f} GB livres" if livre else ""
                if ver_uso:
                    atividade = f"{disco['ativo']:.0f}%  lê {disco['leitura']:.1f} grava {disco['escrita']:.1f} MB/s"
                    self.barra(m+50, yy-4, larg * (.16 if ver_espaco else .35), disco["ativo"], tema.AZUL)
                    texto = f"{atividade}  |  {texto}" if texto else atividade
                elif livre and livre[1]:
                    usado = 100 * (1 - livre[0] / livre[1])
                    self.barra(m+50, yy-4, larg*.35, usado, tema.VERMELHO if usado >= 90 else tema.AZUL)
                    texto += f" de {livre[1]:.0f} GB"
                self.txt(m+larg-14, yy, texto, 9 if larg > 600 or not ver_espaco else 8, tema.SUAVE, ancora="e")
        if ver_rede:
            x = W - m - larg
            self.caixa(x, y, larg, 130)
            self.txt(x+16, y+20, "Memória de vídeo e rede", 11, tema.TITULO, True)
            fmt = lambda v, s: "indisponível" if v is None else f"{v:.2f} {s}"
            for j, (rotulo, valor) in enumerate([("VRAM em uso", fmt(d.get("vram"), "GB")),
                                                 ("Recebendo", fmt(d.get("down"), "MB/s")),
                                                 ("Enviando", fmt(d.get("up"), "MB/s"))]):
                self.txt(x+16, y+48+j*28, rotulo, 10, tema.SUAVE)
                self.txt(x+larg-16, y+48+j*28, valor, 10, negrito=True, ancora="e")
        if ver_discos or ver_rede:
            proximo += 144

        # processos (lista_processos.py)
        if tema.visivel("monitor", "processos"):
            self.desenhar_listas(d, proximo, meio, H, m)

        rodape = self.aviso_log or ("Histórico: historico.zip" if self.log else "")
        meu = d.get("proprio")
        if meu and not self.aviso_log:
            consumo = f"Medidor: CPU {meu['cpu']:.1f}%".replace(".", ",") + f", RAM {meu['ram']:.0f} MB"
            rodape = f"{rodape}   |   {consumo}" if rodape else consumo
        self.txt(m, H-22, rodape, 9, tema.AMARELO if self.aviso_log else tema.SUAVE)
