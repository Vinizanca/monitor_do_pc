# ======================================================================
# JANELA DO INSTALADOR: termos, escolha dos componentes, andamento e desinstalacao.
# ======================================================================
"""Monitor Installer: assistente de instalacao (termos, componentes, instalacao) e desinstalador."""
import os, queue, subprocess, sys, threading
import tkinter as tk
from tkinter import messagebox, ttk
import ctypes
import motor

try:  # nitidez em telas com escala acima de 100%
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except (AttributeError, OSError):
    pass

FUNDO, CARTAO, TEXTO, SUAVE, TRILHO = "#0f172a", "#1e293b", "#f1f5f9", "#94a3b8", "#334155"
VERDE, AMARELO, VERMELHO, AZUL = "#34d399", "#fbbf24", "#f87171", "#60a5fa"
FONTE = "Segoe UI"


# O assistente de instalacao.
class App:
    # Cria a janela e escolhe instalar ou desinstalar.
    def __init__(self, raiz, modo_desinstalar):
        self.raiz, self.desinstalando = raiz, modo_desinstalar
        self.atualizando = not modo_desinstalar and motor.instalacao_existente()
        self.ocupado = False
        self.fila = queue.Queue()
        raiz.title("Desinstalar o Monitor do PC" if modo_desinstalar else
                   "Atualizar o Monitor do PC" if self.atualizando else "Monitor Installer")
        raiz.geometry("800x620")
        raiz.minsize(760, 580)
        raiz.configure(bg=FUNDO)
        try:
            raiz.iconbitmap(os.path.join(motor.recursos(), "icone.ico"))
        except tk.TclError:
            pass
        raiz.protocol("WM_DELETE_WINDOW", self.sair)
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure("Horizontal.TProgressbar", troughcolor=TRILHO, background=VERDE, bordercolor=FUNDO,
                         lightcolor=VERDE, darkcolor=VERDE)

        self.base = tk.Frame(raiz, bg=FUNDO, padx=24, pady=18)
        self.base.pack(fill="both", expand=True)
        self.rodape = tk.Frame(self.base, bg=FUNDO)
        self.rodape.pack(side="bottom", fill="x", pady=(12, 0))
        self.corpo = tk.Frame(self.base, bg=FUNDO)
        self.corpo.pack(fill="both", expand=True)
        self.botao_cancelar = self.botao(self.rodape, "Cancelar", self.sair, "left")
        self.botao_proximo = self.botao(self.rodape, "Avançar", None, "right")
        self.botao_voltar = self.botao(self.rodape, "Voltar", None, "right")

        if motor.eh_admin():
            messagebox.showerror("Abra sem administrador",
                                 "Abra este programa com dois cliques normais, sem \"Executar como administrador\". "
                                 "O Windows pedirá permissão somente nas etapas que precisam.")
            raiz.after(10, raiz.destroy)
        elif modo_desinstalar:
            self.pagina_desinstalar()
        else:
            self.pagina_termos()

    # ---------- utilidades ----------
    # Cria um botao do rodape.
    def botao(self, pai, texto, acao, lado):
        b = tk.Button(pai, text=texto, command=acao, bg=TRILHO, fg=TEXTO, relief="flat", padx=16, pady=5,
                      activebackground="#475569", activeforeground=TEXTO, disabledforeground="#64748b",
                      font=(FONTE, 10))
        b.pack(side=lado, padx=(8, 0) if lado == "right" else 0)
        return b

    # Muda texto, acao e visibilidade de um botao.
    def configurar(self, botao, texto, acao, ativo=True, visivel=True):
        botao.configure(text=texto, command=acao, state="normal" if ativo else "disabled")
        if visivel:
            if not botao.winfo_manager():
                botao.pack(side="right", padx=(8, 0))
        else:
            botao.pack_forget()

    # Apaga a pagina atual.
    def limpar(self):
        for w in self.corpo.winfo_children():
            w.destroy()

    # Cria um texto na pagina.
    def rotulo(self, pai, texto, tam=10, cor=TEXTO, negrito=False, **kw):
        return tk.Label(pai, text=texto, bg=kw.pop("bg", FUNDO), fg=cor, font=(FONTE, tam, "bold" if negrito else "normal"),
                        justify="left", anchor="w", **kw)

    # Cria uma caixa de texto com rolagem.
    def caixa_texto(self, pai, altura=10):
        quadro = tk.Frame(pai, bg=CARTAO)
        rolagem = tk.Scrollbar(quadro)
        texto = tk.Text(quadro, bg=CARTAO, fg=TEXTO, relief="flat", wrap="word", font=(FONTE, 10), padx=12, pady=10,
                        height=altura, yscrollcommand=rolagem.set, insertbackground=TEXTO)
        rolagem.configure(command=texto.yview)
        rolagem.pack(side="right", fill="y")
        texto.pack(side="left", fill="both", expand=True)
        return quadro, texto

    # Fecha, impedindo fechar no meio da instalacao.
    def sair(self):
        if self.ocupado:
            messagebox.showinfo("Aguarde", "Espere terminar. Fechar agora poderia deixar a instalação incompleta.")
            return
        if self.desinstalando and getattr(self, "concluido", False):
            motor.agendar_limpeza_final()
        self.raiz.destroy()

    # ---------- 1. termos ----------
    # Pagina 1: termos e aceite.
    def pagina_termos(self):
        self.limpar()
        titulo = "Atualização: Termos de Uso e Privacidade" if self.atualizando else "Monitor do PC: Termos de Uso e Privacidade"
        self.rotulo(self.corpo, titulo, 15, negrito=True).pack(fill="x")
        introducao = ("Feche o Monitor do PC antes de atualizar. Seu histórico, configurações e componentes já instalados serão preservados. "
                      "Leia e confirme os dois documentos para atualizar." if self.atualizando else
                      "Leia os dois documentos. Para continuar, aceite os termos e confirme a ciência do aviso.")
        self.rotulo(self.corpo, introducao, 10, SUAVE, wraplength=700).pack(fill="x", pady=(2, 8))
        quadro, texto = self.caixa_texto(self.corpo)
        quadro.pack(fill="both", expand=True)
        texto.insert("1.0", motor.texto_dos_termos())
        texto.configure(state="disabled")
        self.aceito = tk.BooleanVar(value=False)
        self.ciencia = tk.BooleanVar(value=False)

        self.adicionar_gamer = tk.BooleanVar(value=False)
        if self.atualizando and not motor.modo_gamer.dono_local():
            tk.Checkbutton(self.corpo, variable=self.adicionar_gamer, bg=FUNDO, fg=TEXTO,
                           selectcolor=CARTAO, activebackground=FUNDO, activeforeground=TEXTO,
                           font=(FONTE, 10), wraplength=690, justify="left", anchor="w",
                           text="Adicionar Modo Gamer (administrador). Cria tarefa do sistema para limitar "
                                "downloads de fundo da Otimização de Entrega a 10% durante jogos, mesmo com o monitor fechado.").pack(fill="x")

        rotulo_proximo = "Atualizar" if self.atualizando else "Avançar"
        acao_proxima = self.iniciar_atualizacao if self.atualizando else self.pagina_componentes

        def atualizar_aceite():
            permitido = motor.termos.pode_avancar(self.aceito.get(), self.ciencia.get())
            self.configurar(self.botao_proximo, rotulo_proximo, acao_proxima, permitido)

        for rotulo, variavel in (("Li e aceito os Termos de Uso", self.aceito),
                                  ("Li e estou ciente do Aviso de Privacidade", self.ciencia)):
            tk.Checkbutton(self.corpo, text=rotulo, variable=variavel, command=atualizar_aceite,
                           bg=FUNDO, fg=TEXTO, selectcolor=FUNDO, activebackground=FUNDO, activeforeground=TEXTO,
                           font=(FONTE, 10, "bold")).pack(anchor="w", pady=(5, 0))
        self.configurar(self.botao_voltar, "Voltar", None, visivel=False)
        self.configurar(self.botao_proximo, rotulo_proximo, acao_proxima, False)

    # ---------- 2. componentes ----------
    # Pagina 2: escolha dos componentes.
    def pagina_componentes(self):
        self.limpar()
        self.rotulo(self.corpo, "O que será instalado", 15, negrito=True).pack(fill="x")
        self.rotulo(self.corpo, "Marque os componentes desejados. Clique no nome para ver o que cada um faz e altera.",
                    10, SUAVE).pack(fill="x", pady=(2, 8))
        meio = tk.Frame(self.corpo, bg=FUNDO)
        meio.pack(fill="both", expand=True)
        esquerda = tk.Frame(meio, bg=CARTAO, padx=10, pady=8)
        esquerda.pack(side="left", fill="y")
        direita = tk.Frame(meio, bg=FUNDO)
        direita.pack(side="left", fill="both", expand=True, padx=(12, 0))
        self.titulo_detalhe = self.rotulo(direita, "", 11, negrito=True, wraplength=380)
        self.titulo_detalhe.pack(fill="x")
        quadro, self.detalhe = self.caixa_texto(direita)
        quadro.pack(fill="both", expand=True, pady=(6, 0))
        self.vars, self.caixas, self.nomes = {}, {}, {}
        for c in motor.COMPONENTES:
            linha = tk.Frame(esquerda, bg=CARTAO)
            linha.pack(fill="x", pady=3)
            v = tk.BooleanVar(value=motor.PADRAO[c["id"]])
            self.vars[c["id"]] = v
            caixa = tk.Checkbutton(linha, variable=v, bg=CARTAO, activebackground=CARTAO, selectcolor=FUNDO,
                                   command=self.atualizar_selecao)
            caixa.pack(side="left")
            nome = tk.Label(linha, text=c["nome"] + ("  (obrigatório)" if c["obrigatorio"] else ""), bg=CARTAO,
                            fg=TEXTO, font=(FONTE, 10), anchor="w", cursor="hand2", wraplength=300, justify="left")
            nome.pack(side="left", fill="x")
            nome.bind("<Button-1>", lambda e, i=c["id"]: self.mostrar_detalhe(i))
            self.caixas[c["id"]], self.nomes[c["id"]] = caixa, nome
        self.aviso_admin = self.rotulo(self.corpo, "", 10, AMARELO, wraplength=720)
        self.aviso_admin.pack(fill="x", pady=(8, 0))
        self.mostrar_detalhe("monitor")
        self.atualizar_selecao()
        self.configurar(self.botao_voltar, "Voltar", self.pagina_termos)
        self.configurar(self.botao_proximo, "Instalar", self.instalar)

    # Devolve o que esta marcado.
    def selecao(self):
        return motor.resolver({i: v.get() for i, v in self.vars.items()})

    # Desativa o que depende de um item desmarcado.
    def atualizar_selecao(self):
        sel = self.selecao()
        for c in motor.COMPONENTES:
            i = c["id"]
            self.vars[i].set(sel[i])
            livre = not c["obrigatorio"] and (not c["depende"] or sel[c["depende"]])
            self.caixas[i].configure(state="normal" if livre else "disabled")
            self.nomes[i].configure(fg=TEXTO if livre or c["obrigatorio"] else "#64748b")
        self.aviso_admin.configure(
            text=("O Windows vai pedir permissão de administrador durante a instalação (uma vez), por causa dos itens "
                  "marcados que a exigem." if motor.precisa_admin(sel) else
                  "Com esta seleção, não será pedida permissão de administrador."))

    # Explica o componente clicado.
    def mostrar_detalhe(self, id_):
        c = motor.componente(id_)
        self.titulo_detalhe.configure(text=c["nome"])
        self.detalhe.configure(state="normal")
        self.detalhe.delete("1.0", "end")
        self.detalhe.insert("1.0", c["detalhe"] + ("\n\nPede permissão de administrador: sim." if c["admin"] else
                                                     "\n\nPede permissão de administrador: não."))
        self.detalhe.configure(state="disabled")

    # ---------- 3. instalacao / desinstalacao ----------
    # Pagina com barra de progresso e registro.
    def pagina_andamento(self, titulo):
        self.limpar()
        self.rotulo(self.corpo, titulo, 15, negrito=True).pack(fill="x")
        self.barra = ttk.Progressbar(self.corpo, maximum=100, mode="determinate")
        self.barra.pack(fill="x", pady=(10, 8))
        quadro, self.registro = self.caixa_texto(self.corpo)
        quadro.pack(fill="both", expand=True)
        self.registro.configure(state="disabled")
        self.configurar(self.botao_voltar, "Voltar", None, visivel=False)
        self.configurar(self.botao_proximo, "Aguarde...", None, False)
        self.botao_cancelar.configure(state="disabled")

    # Acrescenta uma linha ao registro.
    def escrever(self, texto):
        self.registro.configure(state="normal")
        self.registro.insert("end", texto + "\n")
        self.registro.see("end")
        self.registro.configure(state="disabled")

    # Roda a tarefa em segundo plano sem travar a janela.
    def executar(self, funcao, concluir):
        self.ocupado = True
        resultado = {}

        def trabalho():
            try:
                resultado["avisos"] = funcao(lambda t: self.fila.put(("texto", t)),
                                             lambda i, n: self.fila.put(("passo", (i, n))))
            except Exception as e:  # mostra o motivo na tela, sem fechar em silencio
                resultado["erro"] = str(e) or e.__class__.__name__
            self.fila.put(("fim", resultado))

        def verificar():
            while not self.fila.empty():
                tipo, dado = self.fila.get()
                if tipo == "texto":
                    self.escrever(dado)
                elif tipo == "passo":
                    self.barra["value"] = 100 * dado[0] / max(dado[1], 1)
                else:
                    self.ocupado = False
                    return concluir(dado)
            self.raiz.after(100, verificar)

        threading.Thread(target=trabalho, daemon=True).start()
        verificar()

    # Inicia a instalacao.
    def instalar(self):
        sel = self.selecao()
        self.pagina_andamento("Instalando...")
        self.executar(lambda av, pa: motor.instalar(sel, av, pa), lambda r: self.pagina_final(r, sel))

    def iniciar_atualizacao(self):
        aceite, ciencia = self.aceito.get(), self.ciencia.get()
        if not motor.termos.pode_avancar(aceite, ciencia):
            return
        self.pagina_andamento("Atualizando...")
        gamer = self.adicionar_gamer.get()
        self.executar(lambda av, pa: motor.atualizar_instalacao(aceite, ciencia, av, pa, adicionar_gamer=gamer),
                      lambda r: self.pagina_final(r, {}))

    # Mostra o resultado.
    def pagina_final(self, r, sel):
        self.limpar()
        self.botao_cancelar.pack_forget()
        erro, avisos = r.get("erro"), r.get("avisos", [])
        operacao = "Atualização" if self.atualizando else "Instalação"
        titulo = f"{operacao} falhou" if erro else (f"{operacao} concluída com avisos" if avisos else f"{operacao} concluída!")
        self.rotulo(self.corpo, titulo, 15, VERMELHO if erro else (AMARELO if avisos else VERDE), True).pack(fill="x")
        mensagens = [erro] if erro else list(avisos)
        if not erro:
            if sel.get("grupo"):
                mensagens.append("Para o FPS funcionar, saia e entre de novo no Windows (ou reinicie) uma vez.")
            if sel.get("libre") and not sel.get("tarefa"):
                mensagens.append("Para ver as temperaturas, abra o LibreHardwareMonitor (pasta libre, dentro da instalação) como administrador antes do monitor.")
        quadro, caixa = self.caixa_texto(self.corpo)
        quadro.pack(fill="both", expand=True, pady=(10, 0))
        caixa.insert("1.0", "\n\n".join(mensagens) or
                     "Tudo certo. Para remover o programa, use \"Aplicativos instalados\" do Windows.")
        caixa.configure(state="disabled")
        self.abrir = tk.BooleanVar(value=not erro)
        if not erro:
            tk.Checkbutton(self.corpo, text="Abrir o Monitor do PC agora", variable=self.abrir, bg=FUNDO, fg=TEXTO,
                           selectcolor=CARTAO, activebackground=FUNDO, activeforeground=TEXTO,
                           font=(FONTE, 10)).pack(anchor="w", pady=(10, 0))
        self.configurar(self.botao_proximo, "Concluir", self.concluir)
        if self.atualizando and not erro and motor.componentes_disponiveis():
            self.configurar(self.botao_voltar, "Adicionar componentes", self.pagina_adicionar)

    def pagina_adicionar(self):
        self.limpar()
        self.rotulo(self.corpo, "Adicionar componentes", 15, negrito=True).pack(fill="x")
        self.rotulo(self.corpo, "Marque o que quiser instalar. Itens que dependem do LibreHardwareMonitor exigem que ele "
                                "esteja instalado ou marcado.", 10, SUAVE, wraplength=720).pack(fill="x", pady=(2, 8))
        escolhas = {}
        for id_ in motor.componentes_disponiveis():
            c = motor.componente(id_)
            escolhas[id_] = tk.BooleanVar(value=False)
            tk.Checkbutton(self.corpo, variable=escolhas[id_], bg=FUNDO, fg=TEXTO, selectcolor=CARTAO,
                           activebackground=FUNDO, activeforeground=TEXTO, font=(FONTE, 10), wraplength=700,
                           justify="left", anchor="w",
                           text=f"{c['nome']}: {c['resumo']}" + (" (administrador)" if c["admin"] else "")).pack(fill="x", pady=2)

        def adicionar():
            marcados = [i for i, v in escolhas.items() if v.get()]
            if not marcados:
                return
            self.atualizando = False  # a tela final passa a falar em instalação
            self.pagina_andamento("Adicionando componentes...")
            sel = {i: True for i in marcados}
            self.executar(lambda av, pa: motor.adicionar_componentes(marcados, av, pa),
                          lambda r: self.pagina_final(r, sel))

        self.configurar(self.botao_voltar, "Voltar", None, visivel=False)
        self.configurar(self.botao_proximo, "Adicionar", adicionar)
        self.botao_cancelar.pack(side="left")

    # Abre o monitor, se marcado, e fecha.
    def concluir(self):
        if self.abrir.get():
            comando = motor.comando_do_monitor()
            try:
                subprocess.Popen(comando, cwd=os.path.dirname(comando[-1]), close_fds=True)
            except OSError:
                pass
        self.sair()

    # ---------- desinstalar ----------
    # Pagina de confirmacao da desinstalacao.
    def pagina_desinstalar(self):
        self.limpar()
        info = motor.ler_registro_instalado()
        self.rotulo(self.corpo, "Desinstalar o Monitor do PC", 15, negrito=True).pack(fill="x")
        self.rotulo(self.corpo, "Serão removidos o programa, o atalho, as tarefas criadas pelo instalador, a regra de firewall e a "
                                "cópia do Libre em Program Files (o Windows pedirá permissão se necessário).", 10, SUAVE,
                    wraplength=720).pack(fill="x", pady=(2, 12))
        self.apagar = tk.BooleanVar(value=False)
        self.tirar = tk.BooleanVar(value=bool(info.get("pawnio")))
        opcoes = [("Apagar também o histórico (historico*.zip) e as configurações. Isso não pode ser desfeito.", self.apagar)]
        if info.get("pawnio"):
            opcoes.append(("Remover também o driver PawnIO, instalado por este instalador.", self.tirar))
        for texto, var in opcoes:
            tk.Checkbutton(self.corpo, text=texto, variable=var, bg=FUNDO, fg=TEXTO, selectcolor=CARTAO,
                           activebackground=FUNDO, activeforeground=TEXTO, font=(FONTE, 10), wraplength=700,
                           justify="left", anchor="w").pack(fill="x", pady=4)
        self.configurar(self.botao_voltar, "Voltar", None, visivel=False)
        self.configurar(self.botao_proximo, "Desinstalar", self.desinstalar)

    # Inicia a desinstalacao.
    def desinstalar(self):
        apagar, tirar = self.apagar.get(), self.tirar.get()
        self.pagina_andamento("Desinstalando...")
        self.executar(lambda av, pa: motor.desinstalar(apagar, tirar, av, pa), self.fim_desinstalacao)

    # Mostra o resultado da desinstalacao.
    def fim_desinstalacao(self, r):
        self.concluido = not r.get("erro")
        self.limpar()
        self.botao_cancelar.pack_forget()
        avisos = [r["erro"]] if r.get("erro") else r.get("avisos", [])
        self.rotulo(self.corpo, "Desinstalação interrompida" if r.get("erro") else "Desinstalação concluída" if not avisos else "Concluída com avisos", 15,
                    VERDE if not avisos else AMARELO, True).pack(fill="x")
        quadro, caixa = self.caixa_texto(self.corpo)
        quadro.pack(fill="both", expand=True, pady=(10, 0))
        caixa.insert("1.0", "\n\n".join(avisos) or "O Monitor do PC foi removido deste computador.")
        caixa.configure(state="disabled")
        self.abrir = tk.BooleanVar(value=False)
        self.configurar(self.botao_proximo, "Fechar", self.sair)


if __name__ == "__main__":
    janela = tk.Tk()
    App(janela, "--desinstalar" in sys.argv)
    janela.mainloop()
