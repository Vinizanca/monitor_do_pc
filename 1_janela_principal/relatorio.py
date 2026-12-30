# ======================================================================
# JANELA DO RELATORIO DA PARTIDA e a area "Partidas" das Configuracoes.
# ======================================================================
import os, time
import tkinter as tk

import fps
import partida
import tema
from configuracao import DADOS, DEMO


# Parte do Monitor que acompanha as partidas.
class RelatorioPartida:
    # Carrega as partidas anteriores.
    def iniciar_partidas(self):
        self.partidas = partida.Partidas(os.path.join(DADOS, "partidas.json"))

    # Chamado a cada leitura nova.
    def acompanhar_partida(self, d):
        if DEMO or not self.fps:
            return
        r = self.partidas.observar(time.time(), d, self.fps.pids.get(d.get("fps_app")),
                                   partida.em_tela_cheia(), self.fps.tempos_de)
        if r:
            if tema.opcoes["relatorio"]:
                self.mostrar_relatorio(r)
            if self.janela_config and self.janela_config.winfo_exists():
                self.pintar_config()

    # Janela pequena com o resumo.
    def mostrar_relatorio(self, r):
        j = tk.Toplevel(self.raiz)
        j.title("Resumo da partida")
        j.configure(bg=tema.FUNDO, padx=20, pady=16)
        j.resizable(False, False)
        tk.Label(j, text=partida.resumo(r), bg=tema.FUNDO, fg=tema.TEXTO, font=(tema.FONTE, 11),
                 justify="left", anchor="w").pack(fill="x")
        tk.Button(j, text="Fechar", command=j.destroy, bg=tema.TRILHO, fg=tema.TEXTO, relief="flat",
                  padx=12).pack(anchor="e", pady=(12, 0))

    # Area "Partidas" das Configuracoes.
    def area_partidas(self, pagina):
        self.titulo_config(pagina, "Relatório das partidas")
        self.marcar_opcao(pagina, "Mostrar o resumo quando o jogo fechar", "relatorio").pack(anchor="w")
        self.texto_config(pagina, "Vale para jogos em tela cheia (ou janela sem bordas) abertos por 2 minutos ou mais.",
                          "suave", 9).pack(fill="x", pady=(2, 8))
        lista = tk.Listbox(pagina, height=9, font=(tema.FONTE, 10), bd=0, highlightthickness=0,
                           activestyle="none", exportselection=False)
        self.pintar(lista, bg="cartao", fg="texto", selectbackground="trilho", selectforeground="texto")
        lista.pack(fill="x")
        detalhe = self.texto_config(pagina, "", wraplength=540)
        detalhe.pack(fill="x", pady=10)

        def mostrar(_=None):
            marcado = lista.curselection()
            vazio = "Nenhuma partida registrada ainda."
            texto = partida.resumo(self.partidas.lista[marcado[0]]) if marcado else (
                "Clique em uma partida para ver o resumo." if self.partidas.lista else vazio)
            detalhe.configure(text=texto)

        def preencher():
            linhas = [f"  {r['quando']}   {r['jogo']}   ({r['minutos']} min)" for r in self.partidas.lista]
            if linhas != list(lista.get(0, "end")):
                lista.delete(0, "end")
                if linhas:
                    lista.insert("end", *linhas)
                mostrar()

        lista.bind("<<ListboxSelect>>", mostrar)
        self.ao_pintar.append(preencher)
        mostrar()
