# ======================================================================
# CONFIGURACAO: descobre em quais pastas estao o programa, o historico e os dados do usuario.
# ======================================================================
import os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
# instalado pelo Monitor Installer: scripts em <pasta>\app, Python em <pasta>\runtime, historico em <pasta>
EMPACOTADO = os.path.exists(os.path.join(AQUI, "empacotado.txt"))
# no .exe, o historico fica ao lado do programa; os arquivos embutidos ficam em uma pasta temporaria
PASTA = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
         else os.path.dirname(AQUI) if EMPACOTADO else AQUI)
RECURSOS = getattr(sys, "_MEIPASS", AQUI)
# no .exe, a pasta do programa recebe so o historico.zip; o restante fica na pasta de dados do Windows
DADOS = (os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "MonitorPC")
         if getattr(sys, "frozen", False) or EMPACOTADO else AQUI)
DEMO = "--demo" in sys.argv

# versao portatil (pendrive): leva o Libre dentro do .exe e nao grava dados no PC visitado
PORTATIL = getattr(sys, "frozen", False) and os.path.exists(os.path.join(RECURSOS, "portatil.txt"))
if PORTATIL:
    DADOS = os.path.join(PASTA, "MonitorPC_dados")
