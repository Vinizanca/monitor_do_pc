# ======================================================================
# LISTAS DE PROGRAMAS: abas de processador, memoria e placa de video; todos os processos, com rolagem e setinhas para abrir e esconder.
# ======================================================================
import tema

# (chave, nome da aba, titulo da lista, formato, medida total mostrada na aba, formato do total)
LISTAS = (("top_cpu", "Processador", "Programas que mais usam o processador", "{:.1f}%", "cpu", "{:.0f}%"),
          ("top_ram", "Memória RAM", "Programas que mais usam memória", "{:.0f} MB", "ram", "{:.0f}%"),
          ("top_gpu", "Placa de vídeo", "Programas que mais usam a placa de vídeo", "{:.1f}%", "gpu", "{:.0f}%"),
          ("top_vram", "Memória dedicada", "Programas que mais usam memória de vídeo", "{:.0f} MB", "vram",
           "{:.1f} GB"))


# transforma os programas em linhas; os abertos ganham uma linha para cada processo
def montar_linhas(programas, abertos):
    linhas = []
    for p in programas:
        itens = p.get("itens") or []
        aberto = len(itens) > 1 and p["nome"] in abertos
        linhas.append(("programa", p["nome"], p["valor"], len(itens), aberto))
        if aberto:
            linhas += [("processo", p["nome"], valor, pid, False) for pid, valor in itens]
    return linhas


# Parte do Monitor que guarda o estado das listas e responde a cliques e a rodinha do mouse.
class ListaProcessos:
    # Guarda o que esta aberto e a posicao da rolagem de cada lista.
    def iniciar_listas(self):
        self.abertos = {chave: set() for chave, *_ in LISTAS}
        self.rolagem = {chave: 0 for chave, *_ in LISTAS}
        self.quadros = {}  # area de cada lista na tela, para a rodinha
        self.acoes = []  # setas clicaveis: (x1, y1, x2, y2, funcao)
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.tela.bind(evento, self.rolar)

    # Descobre qual seta esta na posicao do mouse.
    def acao_em(self, x, y):
        for x1, y1, x2, y2, funcao in self.acoes:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return funcao
        return None

    # Rola a lista (resumo ou detalhada) que esta embaixo do mouse, tres linhas por vez.
    def rolar(self, evento):
        sobe = evento.num == 4 or evento.delta > 0
        for chave, (x1, y1, x2, y2) in self.quadros.items():
            if x1 <= evento.x <= x2 and y1 <= evento.y <= y2:
                self.rolagem[chave] = max(0, self.rolagem[chave] + (-3 if sobe else 3))
                self.desenhar()

    # Abre a aba clicada (a escolha fica salva).
    def escolher_aba(self, chave):
        tema.opcoes["aba"] = chave
        tema.salvar(self.arquivo_aparencia)
        self.desenhar()

    # Abre a pagina de processos ja na aba pedida.
    def abrir_aba(self, chave):
        tema.opcoes["aba"] = chave
        tema.salvar(self.arquivo_aparencia)
        self.ir_pagina("processos")

    # Mostra ou esconde os processos de um programa.
    def alternar_programa(self, chave, nome):
        self.abertos[chave] ^= {nome}
        self.desenhar()
