"""Bloqueio preventivo das atualizações pelo aplicativo.

Não baixa, importa, executa nem instala código remoto. O recurso só deve
voltar após existir um canal de versões autenticado por uma chave confiável.
"""
from tkinter import messagebox

MENSAGEM = (
    "As atualizações pelo aplicativo estão temporariamente suspensas por segurança.\n\n"
    "Aguarde uma versão oficial com autenticidade verificada. "
    "O monitor continuará funcionando normalmente."
)


class Atualizacao:
    # Mantém a interface usada pelo monitor e pelo botão da barra superior.
    reiniciar = False

    def avisar_atualizacao(self):
        """Não realiza consultas automáticas enquanto o canal está suspenso."""

    def procurar_atualizacao(self):
        """Informa a suspensão sem acessar a rede nem executar código."""
        messagebox.showinfo("Atualizações", MENSAGEM, parent=self.raiz)
