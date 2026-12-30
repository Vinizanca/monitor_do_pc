# ======================================================================
# LISTAS DE PROGRAMAS: todos os processos, com rolagem e setinhas para abrir e esconder.
# ======================================================================
import tema
from tema import como_lista

ALTURA_LINHA = 21
LISTAS = (("top_cpu", "Programas que mais usam o processador", "{:.1f}%", "abrir_cpu"),
          ("top_ram", "Programas que mais usam memória", "{:.0f} MB", "abrir_ram"))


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


# Parte do Monitor que desenha as duas listas e responde a cliques e a rodinha do mouse.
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

    # Rola a lista que esta embaixo do mouse, tres linhas por vez.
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

    # Desenha as duas listas a partir da altura "y".
    def desenhar_listas(self, d, y, largura, altura_tela, margem):
        for i, (chave, titulo, formato, opcao) in enumerate(LISTAS):
            x = margem + i * (largura + margem)
            aberta = tema.opcoes[opcao]
            alt = max(altura_tela - y - 46, 70) if aberta else 40
            self.caixa(x, y, largura, alt)
            programas = como_lista(d.get(chave))
            self.txt(x+16, y+20, "▼" if aberta else "▶", 9, tema.TITULO)
            self.txt(x+34, y+20, titulo, 11, tema.TITULO, True)
            total = sum(len(p.get("itens") or [1]) for p in programas)
            self.txt(x+largura-16, y+20, f"{total} processos" if total else "", 8, tema.SUAVE, ancora="e")
            self.acoes.append((x, y, x+largura, y+38, lambda o=opcao: self.alternar_lista(o)))
            if not aberta:
                continue
            self.quadros[chave] = (x, y, x+largura, y+alt)
            linhas = montar_linhas(programas, self.abertos[chave])
            cabem = max(1, int((alt - 52) // ALTURA_LINHA))
            inicio = self.rolagem[chave] = max(0, min(self.rolagem[chave], len(linhas) - cabem))
            for j, (tipo, nome, valor, extra, expandido) in enumerate(linhas[inicio:inicio + cabem]):
                yy = y + 46 + j * ALTURA_LINHA
                if tipo == "processo":
                    self.txt(x+50, yy, f"processo {extra}", 9, tema.SUAVE)
                else:
                    if extra > 1:
                        self.txt(x+16, yy, "▼" if expandido else "▶", 8, tema.SUAVE)
                        self.acoes.append((x+8, yy-10, x+32, yy+10,
                                           lambda c=chave, n=nome: self.alternar_programa(c, n)))
                    contagem = f" ({extra})" if extra > 1 else ""
                    self.txt(x+34, yy, self.caber(nome, largura-150, 10) + contagem, 10)
                    self.areas.append((x+32, yy-10, x+largura-14, yy+10, nome))
                self.txt(x+largura-18, yy, formato.format(valor), 10, tema.SUAVE, ancora="e")
            # barra de rolagem: mostra em que ponto da lista voce esta
            if len(linhas) > cabem:
                topo, trilho = y + 38, cabem * ALTURA_LINHA
                self.tela.create_rectangle(x+largura-9, topo, x+largura-5, topo+trilho, fill=tema.TRILHO, width=0)
                pegador = max(18, trilho * cabem / len(linhas))
                pos = topo + (trilho - pegador) * inicio / (len(linhas) - cabem)
                self.tela.create_rectangle(x+largura-9, pos, x+largura-5, pos+pegador, fill=tema.SUAVE, width=0)
                self.txt(x+16, y+alt-10, "Role com o mouse para ver todos  |  clique no nome para ver onde está",
                         8, tema.SUAVE)
