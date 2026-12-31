# ======================================================================
# TELA QUE REAPROVEITA O DESENHO: em vez de apagar e criar tudo, muda so o que mudou.
# ======================================================================
"""Canvas que guarda o que ja foi desenhado; o redesenho altera apenas as diferencas."""
import tkinter as tk


# normaliza as coordenadas (lista ou numeros soltos) para poder comparar
def _pontos(args):
    return tuple(args[0]) if len(args) == 1 and isinstance(args[0], (list, tuple)) else tuple(args)


class Tela(tk.Canvas):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.desenhados = []  # na ordem de desenho: [tipo, numero, pontos, opcoes]
        self.posicao = {}     # numero do item -> lugar na lista
        self.proximo = 0

    # inicio de um redesenho: os itens antigos serao reaproveitados na mesma ordem
    def comecar(self):
        self.proximo = 0

    # fim do redesenho: apaga o que sobrou do desenho anterior
    def terminar(self):
        self._cortar(self.proximo)

    def _cortar(self, de):
        for _, numero, _, _ in self.desenhados[de:]:
            super().delete(numero)
            del self.posicao[numero]
        del self.desenhados[de:]

    # todas as funcoes create_* do Tk passam por aqui
    def _create(self, tipo, args, kw):
        pontos, i = _pontos(args), self.proximo
        self.proximo += 1
        if i < len(self.desenhados):
            velho = self.desenhados[i]
            if velho[0] == tipo and velho[3].keys() == kw.keys():
                self.coords(velho[1], *pontos)
                self.itemconfigure(velho[1], **kw)
                return velho[1]
            self._cortar(i)  # o desenho mudou daqui em diante: refaz na ordem certa
        numero = super()._create(tipo, args, kw)
        self.posicao[numero] = len(self.desenhados)
        self.desenhados.append([tipo, numero, pontos, dict(kw)])
        return numero

    # so conversa com o Tk quando o valor realmente mudou
    def coords(self, numero, *args):
        pontos = _pontos(args)
        if not pontos:
            return super().coords(numero)
        item = self.desenhados[self.posicao[numero]]
        if item[2] != pontos:
            item[2] = pontos
            super().coords(numero, *pontos)

    def itemconfigure(self, numero, **kw):
        opcoes = self.desenhados[self.posicao[numero]][3]
        mudou = {k: v for k, v in kw.items() if k not in opcoes or opcoes[k] != v}
        if mudou:
            opcoes.update(mudou)
            super().itemconfigure(numero, **mudou)

    itemconfig = itemconfigure
