# ======================================================================
# AREA "HISTORICO" DAS CONFIGURACOES: grafico de uma medida ao longo de um dia.
# ======================================================================
import queue, threading
import tkinter as tk

import graficos
import tema
from configuracao import DADOS, PASTA


# Parte do Monitor que desenha o historico.
class JanelaGraficos:
    # Area "Historico": escolha do dia e da medida, e o grafico.
    def area_historico(self, pagina):
        self.titulo_config(pagina, "Gráficos do histórico")
        estado = {"dias": {}, "dia": None, "medida": "CPU_pct", "carregando": True}
        barra = self.pintar(tk.Frame(pagina), bg="fundo")
        barra.pack(fill="x")
        dia_var, medida_var = tk.StringVar(pagina), tk.StringVar(pagina, graficos.MEDIDAS["CPU_pct"][0])
        menus = []
        for var in (dia_var, medida_var):
            menu = tk.OptionMenu(barra, var, var.get())
            menu.configure(relief="flat", highlightthickness=0, width=12 if var is dia_var else 28)
            self.pintar(menu, bg="trilho", fg="texto", activebackground="trilho", activeforeground="texto")
            menu.pack(side="left", padx=(0, 8))
            menus.append(menu)
        tela = tk.Canvas(pagina, width=540, height=340, highlightthickness=0)
        self.pintar(tela, bg="cartao")
        resumo = self.texto_config(pagina, "Lendo o histórico...", "suave", 9)

        def desenhar():
            tela.delete("all")
            largura, altura = tela.winfo_width(), tela.winfo_height()
            if largura < 120 or altura < 100:  # aguarda o painel receber seu tamanho
                return
            esquerda, direita, topo, base = 52, largura-20, 20, altura-35
            if estado["carregando"]:
                tela.create_text(largura/2, altura/2, text="Lendo o histórico...", fill=tema.SUAVE,
                                 font=(tema.FONTE, 10))
                return
            nome, unidade = graficos.MEDIDAS[estado["medida"]]
            pontos = graficos.serie(estado["dias"], estado["dia"], estado["medida"])
            if not pontos:
                tela.create_text(largura/2, altura/2, text="Sem dados para este dia.", fill=tema.SUAVE, font=(tema.FONTE, 10))
                resumo.configure(text="")
                return
            valores = [v for _, v in pontos]
            teto = 100 if unidade == "%" else max(valores) * 1.1 or 1
            inicio, fim = pontos[0][0], max(pontos[-1][0], pontos[0][0] + 10)
            x = lambda m: esquerda + (direita - esquerda) * (m - inicio) / (fim - inicio)
            y = lambda v: base - (base - topo) * v / teto
            for k in range(5):  # linhas de referencia
                v = teto * k / 4
                tela.create_line(esquerda, y(v), direita, y(v), fill=tema.TRILHO)
                tela.create_text(esquerda-6, y(v), text=f"{v:.0f}", anchor="e", fill=tema.SUAVE, font=(tema.FONTE, 8))
            for k in range(5):
                m = inicio + (fim - inicio) * k / 4
                tela.create_text(x(m), base+14, text=f"{int(m) // 60:02d}:{int(m) % 60:02d}", fill=tema.SUAVE,
                                 font=(tema.FONTE, 8))
            trecho = []
            for i, (m, v) in enumerate(pontos):  # pausas maiores que 3 minutos nao sao ligadas
                trecho += [x(m), y(v)]
                if i + 1 == len(pontos) or pontos[i + 1][0] - m > 3:
                    if len(trecho) == 2:
                        trecho += [trecho[0] + 2, trecho[1]]
                    tela.create_line(trecho, fill=tema.AZUL, width=2)
                    trecho = []
            resumo.configure(text=f"{nome}: média {sum(valores) / len(valores):.0f} {unidade}  |  "
                             f"mínimo {min(valores):.0f}  |  máximo {max(valores):.0f}  |  {len(pontos)} minutos")

        def escolher(chave, valor):
            estado[chave] = valor
            dia_var.set(graficos.dia_bonito(estado["dia"]) if estado["dia"] else "sem dados")
            medida_var.set(graficos.MEDIDAS[estado["medida"]][0])
            desenhar()

        def opcoes(menu, itens, chave):
            menu["menu"].delete(0, "end")
            for valor, nome in itens:
                menu["menu"].add_command(label=nome, command=lambda v=valor: escolher(chave, v))

        def carregar():
            estado["carregando"] = True
            resumo.configure(text="Lendo o histórico...")
            desenhar()
            saida = queue.Queue()
            threading.Thread(target=lambda: saida.put(graficos.carregar(PASTA, self.log)), daemon=True).start()

            def pronto():
                if not tela.winfo_exists():
                    return
                if saida.empty():
                    tela.after(150, pronto)
                    return
                estado["dias"] = saida.get()
                estado["carregando"] = False
                ordem = sorted(estado["dias"], reverse=True)[:60]
                opcoes(menus[0], [(d, graficos.dia_bonito(d)) for d in ordem], "dia")
                escolher("dia", estado["dia"] if estado["dia"] in ordem else (ordem[0] if ordem else None))

            pronto()

        opcoes(menus[1], [(k, v[0]) for k, v in graficos.MEDIDAS.items()], "medida")
        self.botao_leve(barra, "Recarregar", carregar).pack(side="left")
        resumo.pack(side="bottom", fill="x", pady=(0, 8))
        tela.pack(fill="both", expand=True, pady=10)
        tela.bind("<Configure>", lambda _: desenhar())
        self.ao_pintar.append(desenhar)
        carregar()
