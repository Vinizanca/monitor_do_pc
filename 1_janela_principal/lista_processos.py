# ======================================================================
# LISTAS DE PROGRAMAS: todos os processos, com rolagem e setinhas para abrir e esconder.
# ======================================================================
import tema

LISTAS = (("top_cpu", "CPU por programa", "{:.1f}%", "abrir_cpu"),
          ("top_ram", "Memória RAM por programa", "{:.0f} MB", "abrir_ram"),
          ("top_gpu", "GPU por programa", "{:.1f}%", "abrir_gpu"),
          ("top_vram", "VRAM dedicada por programa", "{:.0f} MB", "abrir_vram"))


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


# Parte do Monitor que desenha as listas e responde a cliques e a rodinha do mouse.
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

    # Mostra ou esconde uma lista inteira (a escolha fica salva).
    def alternar_lista(self, opcao):
        tema.opcoes[opcao] = not tema.opcoes[opcao]
        tema.salvar(self.arquivo_aparencia)
        self.desenhar()

    # Mostra ou esconde os processos de um programa.
    def alternar_programa(self, chave, nome):
        self.abertos[chave] ^= {nome}
        self.desenhar()
