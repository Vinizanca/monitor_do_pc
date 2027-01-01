"""Atualização do Monitor com publicação assinada, após autorização do usuário."""
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
from tkinter import messagebox
import tkinter as tk

import canal_atualizacao as canal
import tema
from configuracao import DEMO, EMPACOTADO, PORTATIL, PASTA

MENSAGEM = "O canal de atualização ainda não está configurado. A chave pública de publicação precisa ser instalada pelo responsável."


class Atualizacao:
    reiniciar = False
    _atualizando = False

    def _habilitado(self):
        return not DEMO and EMPACOTADO and not PORTATIL and os.name == "nt" and (Path(PASTA) / "chave_atualizacao.json").is_file()

    def avisar_atualizacao(self):
        if tema.opcoes["avisar_atualizacao"] and self._habilitado():
            self._consultar(False)

    def procurar_atualizacao(self):
        if not self._habilitado():
            messagebox.showinfo("Atualizações", MENSAGEM, parent=self.raiz)
            return
        self._consultar(True)

    def _consultar(self, manual):
        if self._atualizando:
            return
        self._atualizando = True
        fila = queue.Queue()
        def tarefa():
            try:
                fila.put((canal.preparar(Path(PASTA)), None))
            except Exception as e:
                fila.put((None, str(e)))
        threading.Thread(target=tarefa, daemon=True).start()
        def consultar():
            try:
                resultado, erro = fila.get_nowait()
            except queue.Empty:
                self.raiz.after(300, consultar)
                return
            self._atualizando = False
            if erro:
                if manual:
                    messagebox.showerror("Atualização indisponível", erro, parent=self.raiz)
            elif resultado is None:
                if manual:
                    messagebox.showinfo("Atualizações", "Você já tem a versão mais recente.", parent=self.raiz)
            elif not manual and canal.falhou_antes(Path(PASTA), resultado[1]["sequencia"]):
                shutil.rmtree(resultado[0], ignore_errors=True)  # não insiste sozinho na versão que não abriu
            else:
                self._confirmar_atualizacao(*resultado)
        self.raiz.after(300, consultar)

    def _confirmar_atualizacao(self, estagio, m, mudou, hash_aprovado):
        aceite = ciencia = False
        if not messagebox.askyesno("Atualização disponível",
             f"Nova revisão {m['sequencia']} autenticada.\nO Monitor será fechado e reaberto. "
             "Histórico e configurações serão preservados.\nAtualizar agora?", parent=self.raiz):
            shutil.rmtree(estagio, ignore_errors=True)
            return
        if mudou:
            aceite, ciencia = self._ler_documentos(estagio / "previa")
            if not (aceite and ciencia):
                shutil.rmtree(estagio, ignore_errors=True)
                return
        try:
            # O auxiliar é o código local já confiável, não um script do download.
            auxiliar = estagio / "canal_atualizacao.py"
            shutil.copy2(canal.__file__, auxiliar)
            subprocess.Popen([str(Path(PASTA) / "runtime" / "pythonw.exe"), "-E", "-s",
                               str(auxiliar), PASTA, str(os.getpid()), str(int(aceite)), str(int(ciencia)), hash_aprovado],
                             cwd=str(estagio), close_fds=True)
        except OSError as e:
            messagebox.showerror("Atualização não iniciada", str(e), parent=self.raiz)
            shutil.rmtree(estagio, ignore_errors=True)
            return
        self.fechar()

    def _ler_documentos(self, previa):
        dlg = tk.Toplevel(self.raiz)
        dlg.title("Atualização: Termos de Uso e Privacidade")
        dlg.geometry("800x620")
        dlg.configure(bg="#0f172a")
        dlg.transient(self.raiz)
        dlg.grab_set()
        aceito, ciencia = tk.BooleanVar(dlg), tk.BooleanVar(dlg)
        resultado = [False, False]
        tk.Label(dlg, text="Leia os documentos antes de atualizar", bg="#0f172a", fg="white",
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=16, pady=12)
        quadro = tk.Frame(dlg, bg="#1e293b")
        quadro.pack(fill="both", expand=True, padx=16)
        rolagem = tk.Scrollbar(quadro)
        texto = tk.Text(quadro, wrap="word", bg="#1e293b", fg="white", padx=10, pady=10,
                        yscrollcommand=rolagem.set, font=("Segoe UI", 10))
        rolagem.config(command=texto.yview)
        rolagem.pack(side="right", fill="y")
        texto.pack(side="left", fill="both", expand=True)
        texto.insert("1.0", "\n\n".join((previa / n).read_text(encoding="utf-8-sig")
                                      for n in ("termos_de_uso.txt", "aviso_de_privacidade.txt")))
        texto.config(state="disabled")
        def confirmar():
            if aceito.get() and ciencia.get():
                resultado[:] = [True, True]
                dlg.destroy()
        def estado():
            botao.config(state="normal" if aceito.get() and ciencia.get() else "disabled")
        for legenda, var in (("Li e aceito os Termos de Uso", aceito), ("Li e estou ciente do Aviso de Privacidade", ciencia)):
            tk.Checkbutton(dlg, text=legenda, variable=var, command=estado, bg="#0f172a", fg="white",
                           selectcolor="#1e293b", activebackground="#0f172a", activeforeground="white").pack(anchor="w", padx=16)
        botoes = tk.Frame(dlg, bg="#0f172a")
        botoes.pack(fill="x", padx=16, pady=12)
        tk.Button(botoes, text="Cancelar", command=dlg.destroy).pack(side="left")
        botao = tk.Button(botoes, text="Atualizar", state="disabled", command=confirmar)
        botao.pack(side="right")
        self.raiz.wait_window(dlg)
        return tuple(resultado)
