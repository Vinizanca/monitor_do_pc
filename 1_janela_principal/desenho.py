# ======================================================================
# DESENHO DA TELA: cartoes, barras, graficos, listas e rodape.
# ======================================================================
import datetime

from configuracao import DEMO
from tema import AMARELO, AZUL, CARTAO, FONTE, SUAVE, TEXTO, TRILHO, VERDE, VERMELHO, como_lista, nivel


# Parte do Monitor responsavel por desenhar na tela.
class Desenho:
    # Desenha um cartao de cantos arredondados.
    def caixa(self, x, y, w, h):
        r = 14
        p = [x+r, y, x+w-r, y, x+w, y, x+w, y+r, x+w, y+h-r, x+w, y+h, x+w-r, y+h,
             x+r, y+h, x, y+h, x, y+h-r, x, y+r, x, y]
        self.tela.create_polygon(p, smooth=True, fill=CARTAO)

    # Escreve um texto na tela.
    def txt(self, x, y, texto, tam=10, cor=TEXTO, negrito=False, ancora="w", **kw):
        fonte = (FONTE, -int(tam * 1.35), "bold" if negrito else "normal")
        return self.tela.create_text(x, y, text=texto, fill=cor, font=fonte, anchor=ancora, **kw)

    # Desenha uma barra de porcentagem.
    def barra(self, x, y, w, v, cor):
        self.tela.create_rectangle(x, y, x+w, y+8, fill=TRILHO, width=0)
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
                self.tela.itemconfigure(preenchimento, fill=nivel(v)[0])

        return aplicar

    # Escolhe a frase de resumo mostrada no topo.
    def resumo_simples(self):
        def recente(k):
            v = [x for x in list(self.hist[k])[-10:] if x is not None]
            return sum(v) / len(v) if len(v) == 10 else 0
        if recente("ram") >= 85:
            return AMARELO, "Memória quase cheia. Veja abaixo quais programas mais usam memória."
        if recente("cpu") >= 90:
            return AMARELO, "Processador muito ocupado. Veja abaixo quais programas mais o usam."
        if recente("gpu") >= 90:
            return AZUL, "Placa de vídeo bem ocupada. Em jogos sem limite de FPS, isso costuma ser normal."
        if len(self.hist["cpu"]) < 10:
            return AZUL, "Coletando as primeiras leituras..."
        return VERDE, "Nenhum uso muito alto e contínuo de CPU, RAM ou GPU nas últimas leituras."

    # Redesenha a tela inteira.
    def desenhar(self):
        c = self.tela
        c.delete("all")
        self.areas = []
        self.vivos = {}
        W, H = max(c.winfo_width(), 860), max(c.winfo_height(), 780)
        m = 18
        self.txt(m, 30, "Monitor do PC", 18, negrito=True)
        self.txt(W-m, 30, "DEMONSTRAÇÃO: dados simulados" if DEMO else f"{datetime.datetime.now():%H:%M:%S}",
                 11, AMARELO if DEMO else SUAVE, DEMO, "e")
        if not self.dados:
            self.txt(W/2, H/2, self.erro or "Iniciando a coleta de dados...", 12,
                     VERMELHO if self.erro else SUAVE, ancora="center", width=W-80)
            return
        d = self.dados
        cor, frase = (VERMELHO, self.erro[:150]) if self.erro else self.resumo_simples()
        self.caixa(m, 58, W-2*m, 44)
        c.create_oval(m+16, 74, m+28, 86, fill=cor, width=0)
        self.txt(m+40, 80, frase, 11)

        # cartoes principais
        lw = (W - 4*m) / 3
        for i, (k, titulo, sub) in enumerate([("cpu", "Processador (CPU)", f"Fonte do uso: {d.get('fonte_cpu', 'Windows')}"),
                                              ("ram", "Memória (RAM)", d.get("ram_texto") or ""),
                                              ("gpu", "Placa de vídeo (GPU)", f"Fonte do uso: {d.get('fonte_gpu', 'Windows')}")]):
            x, y = m + i*(lw+m), 116
            self.caixa(x, y, lw, 220)
            v = self.mostrado.get(k, d.get(k))
            cor, estado = nivel(v)
            self.txt(x+16, y+22, titulo, 11, negrito=True)
            self.txt(x+16, y+43, sub, 9, SUAVE)
            numero = self.txt(x+16, y+82, "--" if v is None else f"{v:.0f}%", 30, cor, True)
            situacao = self.txt(x+lw-16, y+82, estado, 10, cor, True, "e")
            cheio = self.barra(x+16, y+112, lw-32, v, cor)
            if v is not None:
                self.vivos[k] = self.atualizador(numero, "{:.0f}%", situacao, cheio, (x+16, y+112, lw-32),
                                                 lambda n: nivel(n)[0])
            gx, gy, gw, gh = x+16, y+132, lw-32, 54
            c.create_line(gx, gy+gh, gx+gw, gy+gh, fill=TRILHO)
            pontos = []
            for j, p in enumerate(self.hist[k]):
                if p is not None:
                    pontos += [gx + gw*(j + 90 - len(self.hist[k]))/89, gy + gh - gh*min(p, 100)/100]
            if len(pontos) >= 4:
                c.create_line(pontos, fill=cor, width=2, smooth=True)
            n, soma, maximo = self.stats[k]
            self.txt(x+16, y+204, f"Na sessão: média {soma/n:.0f}%  |  máximo {maximo:.0f}%" if n else "", 9, SUAVE)

        # FPS e temperaturas
        for i, (chave, titulo) in enumerate([("fps", "FPS médio (últimos 1,5 s)"),
                                             ("temp_cpu", "Temperatura do processador"),
                                             ("temp_gpu", "Temperatura da placa de vídeo")]):
            x, y = m + i*(lw+m), 350
            self.caixa(x, y, lw, 90)
            self.txt(x+16, y+20, titulo, 11, negrito=True)
            v = self.mostrado.get(chave, d.get(chave))
            if v is None or d.get(chave) is None:
                motivo = ""
                if not DEMO:
                    motivo = self.fps.status if chave == "fps" else self.temp.status
                self.txt(x+16, y+48, "--", 20, SUAVE, True)
                self.txt(x+16, y+73, motivo, 8, SUAVE)
            elif chave == "fps":
                numero = self.txt(x+16, y+48, f"{v:.0f} FPS", 20, AZUL, True)
                self.vivos[chave] = self.atualizador(numero, "{:.0f} FPS")
                self.txt(x+16, y+73, f"{d['fps_app'][:24]}  |  na sessão: {d['fps_media']:.0f}", 8, SUAVE)
            else:
                quente = lambda t: VERMELHO if t >= 85 else AMARELO if t >= 75 else VERDE
                numero = self.txt(x+16, y+48, f"{v:.0f} °C", 20, quente(v), True)
                self.vivos[chave] = self.atualizador(numero, "{:.0f} °C", cor_de=quente)
                if chave == "temp_gpu" and d.get("temp_hotspot") is not None:
                    self.txt(x+16, y+73, f"Ponto mais quente (hot spot): {d['temp_hotspot']:.0f} °C", 8, SUAVE)

        # discos, VRAM e rede
        meio = (W - 3*m) / 2
        y = 454
        self.caixa(m, y, meio, 130)
        self.txt(m+16, y+20, "Atividade dos discos (não é o espaço usado)", 11, negrito=True)
        for j, disco in enumerate(como_lista(d.get("discos"))[:3]):
            yy = y + 48 + j*28
            self.txt(m+16, yy, disco["nome"], 10, negrito=True)
            self.barra(m+50, yy-4, meio*.35, disco["ativo"], AZUL)
            self.txt(m+meio-16, yy, f"{disco['ativo']:.0f}%   lê {disco['leitura']:.1f}  |  grava {disco['escrita']:.1f} MB/s",
                     9, SUAVE, ancora="e")
        x = 2*m + meio
        self.caixa(x, y, meio, 130)
        self.txt(x+16, y+20, "Memória de vídeo e rede", 11, negrito=True)
        fmt = lambda v, s: "indisponível" if v is None else f"{v:.2f} {s}"
        for j, (rotulo, valor) in enumerate([("VRAM em uso", fmt(d.get("vram"), "GB")),
                                             ("Recebendo", fmt(d.get("down"), "MB/s")),
                                             ("Enviando", fmt(d.get("up"), "MB/s"))]):
            self.txt(x+16, y+48+j*28, rotulo, 10, SUAVE)
            self.txt(x+meio-16, y+48+j*28, valor, 10, negrito=True, ancora="e")

        # processos
        y = 598
        alt = H - y - 46
        for i, (chave, titulo, formato) in enumerate([
                ("top_cpu", "Programas que mais usam o processador", "{:.1f}%"),
                ("top_ram", "Programas que mais usam memória", "{:.0f} MB")]):
            x = m + i*(meio+m)
            self.caixa(x, y, meio, alt)
            self.txt(x+16, y+20, titulo, 11, negrito=True)
            self.txt(x+meio-16, y+alt-14, "Clique em um programa para ver onde ele está", 8, SUAVE, ancora="e")
            for j, p in enumerate(como_lista(d.get(chave))[:5]):
                yy = y + 46 + j*21
                self.txt(x+16, yy, p["nome"][:36], 10)
                self.areas.append((x+8, yy-10, x+meio-8, yy+10, p["nome"]))
                self.txt(x+meio-16, yy, formato.format(p["valor"]), 10, SUAVE, ancora="e")

        rodape = self.aviso_log or ("Histórico: historico.zip" if self.log else "")
        meu = d.get("proprio")
        if meu and not self.aviso_log:
            consumo = f"Medidor: CPU {meu['cpu']:.1f}%".replace(".", ",") + f", RAM {meu['ram']:.0f} MB"
            rodape = f"{rodape}   |   {consumo}" if rodape else consumo
        self.txt(m, H-22, rodape, 9, AMARELO if self.aviso_log else SUAVE)
