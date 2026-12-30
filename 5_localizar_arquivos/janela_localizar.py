# ======================================================================
# JANELA "ONDE ESTA": aberta ao clicar em um programa das listas.
# ======================================================================
import os, queue, subprocess, threading, webbrowser
import tkinter as tk

import localizar
import tema


# Abre o Explorador com o arquivo selecionado, sem executa-lo.
def abrir_pasta(caminho):
    """Abre o Explorador com o arquivo selecionado. Nao executa o arquivo."""
    if os.path.isfile(caminho) and '"' not in caminho:
        subprocess.Popen(f'explorer.exe /select,"{os.path.normpath(caminho)}"')
        return True
    return False


# Parte do Monitor que trata o clique nos programas.
class JanelaLocalizar:
    # Descobre qual programa esta na posicao do mouse.
    def programa_em(self, x, y):
        for x1, y1, x2, y2, nome in self.areas:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return nome
        return None

    # Trata o clique na tela.
    def clicar(self, evento):
        seta = self.acao_em(evento.x, evento.y)
        if seta:
            return seta()
        nome = self.programa_em(evento.x, evento.y)
        if nome:
            self.mostrar_local(nome)

    # Abre a janela com o caminho e os botoes de pasta, copia e verificacao.
    def mostrar_local(self, nome):
        j = tk.Toplevel(self.raiz)
        j.title(f"Onde está: {nome}")
        j.configure(bg=tema.FUNDO, padx=16, pady=14)
        j.minsize(620, 150)
        rotulo = lambda t, cor=None, tam=10: tk.Label(j, text=t, bg=tema.FUNDO, fg=cor or tema.TEXTO, font=(tema.FONTE, tam),
                                                       justify="left", anchor="w", wraplength=580)
        rotulo(nome, tam=14).pack(fill="x")
        espera = rotulo("Procurando o arquivo...", tema.SUAVE)
        espera.pack(fill="x", pady=8)
        resposta = queue.Queue()

        def procurar():
            try:
                resposta.put(localizar.caminhos_do_programa(nome))
            except (OSError, AttributeError, ValueError):
                resposta.put(None)

        def botao(pai, texto, acao):
            tk.Button(pai, text=texto, command=acao, bg=tema.TRILHO, fg=tema.TEXTO, relief="flat",
                      activebackground=tema.TRILHO, activeforeground=tema.TEXTO, padx=10).pack(side="left", padx=(0, 8))

        def copiar(caminho):
            self.raiz.clipboard_clear()
            self.raiz.clipboard_append(caminho)

        def verificar_arquivo(caminho, info, linha):
            if getattr(info, "ocupado", False):
                return
            info.ocupado = True
            info.configure(text="Verificando...")
            saida = queue.Queue()
            threading.Thread(target=lambda: saida.put(localizar.conferir_arquivo(caminho)), daemon=True).start()

            def pronto():
                if not j.winfo_exists():
                    return
                if saida.empty():
                    j.after(150, pronto)
                    return
                texto, codigo = saida.get()
                info.configure(text=texto + (f"\nSHA-256: {codigo}" if codigo else
                                             "\nNão foi possível ler o arquivo para calcular o SHA-256."))
                if codigo:  # abre somente a pagina do codigo; o arquivo nao e enviado
                    botao(linha, "Consultar no VirusTotal",
                          lambda: webbrowser.open(f"https://www.virustotal.com/gui/file/{codigo}"))

            pronto()

        def conferir():
            if not j.winfo_exists():
                return
            if resposta.empty():
                j.after(150, conferir)
                return
            resultado = resposta.get()
            achados, sem_caminho = resultado if resultado else ([], 0)
            if not achados:
                if resultado is None:
                    motivo = "A consulta ao Windows falhou."
                elif sem_caminho:
                    motivo = ("O Windows não informou um arquivo para este processo. Alguns componentes internos, "
                              "como System, não têm um arquivo comum. Isso não confirma que ele é seguro.")
                else:
                    motivo = "Nenhum processo com este nome está aberto agora. Ele pode ter sido fechado."
                espera.configure(text=motivo)
                return
            espera.destroy()
            if sem_caminho:
                rotulo(f"{sem_caminho} processo(s) com este nome ficaram sem caminho.", tema.AMARELO, 9).pack(fill="x")
            for caminho, quantidade in achados[:6]:
                plural = "processo" if quantidade == 1 else "processos"
                rotulo(f"{quantidade} {plural} abertos deste arquivo:", tema.SUAVE, 9).pack(fill="x", pady=(10, 2))
                campo = tk.Entry(j, bg=tema.CARTAO, fg=tema.TEXTO, readonlybackground=tema.CARTAO, relief="flat",
                                 font=("Consolas", 10))
                campo.insert(0, caminho)
                campo.configure(state="readonly")
                campo.pack(fill="x", ipady=5)
                linha = tk.Frame(j, bg=tema.FUNDO)
                linha.pack(fill="x", pady=(5, 0))
                botao(linha, "Abrir pasta", lambda c=caminho: abrir_pasta(c))
                botao(linha, "Copiar caminho", lambda c=caminho: copiar(c))
                info = rotulo("", tema.SUAVE, 9)
                botao(linha, "Verificar arquivo", lambda c=caminho, i=info, p=linha: verificar_arquivo(c, i, p))
                info.pack(fill="x", pady=(4, 0))
            if len(achados) > 6:
                rotulo(f"Há mais {len(achados) - 6} caminhos não exibidos.", tema.SUAVE, 9).pack(fill="x", pady=6)

        threading.Thread(target=procurar, daemon=True).start()
        conferir()
