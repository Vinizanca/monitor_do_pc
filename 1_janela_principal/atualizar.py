# ======================================================================
# ATUALIZACAO: avisa quando ha versao nova no GitHub; so instala se a pessoa confirmar.
# Troca apenas os arquivos do programa. Nao usa administrador e nao roda sozinho.
# ======================================================================
"""Atualizacao do monitor a partir do repositorio no GitHub."""
import io, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, zipfile
from tkinter import messagebox

import tema
from configuracao import AQUI, DEMO, EMPACOTADO

REPOSITORIO = "Vinizanca/monitor_do_pc"
SEM_JANELA = 0x08000000 if os.name == "nt" else 0
ESSENCIAIS = ("monitor_gui.pyw", "desenho.py", "medidor.py", "tema.py", "atualizar.py", "motor.py")
# carrega todos os arquivos novos em um Python separado, antes de trocar os atuais
ENSAIO = """import glob, os, runpy, sys
sys.path.insert(0, sys.argv[1])
for arquivo in sorted(glob.glob(os.path.join(glob.escape(sys.argv[1]), '*.py*'))):
    runpy.run_path(arquivo, run_name='ensaio')
"""


# baixa um endereco usando o curl do Windows (somente HTTPS)
def baixar(url):
    curl = (os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
            if os.name == "nt" else "curl")
    r = subprocess.run([curl, "-L", "--fail", "--silent", "--show-error", "--proto", "=https", "--max-time", "90",
                        "-H", "User-Agent: MonitorPC", url], capture_output=True, stdin=subprocess.DEVNULL,
                       creationflags=SEM_JANELA)
    if r.returncode != 0:
        raise RuntimeError("Não foi possível acessar o GitHub. Verifique a internet.")
    return r.stdout


# separa do zip do repositorio somente os scripts das pastas do programa
def arquivos_do_zip(conteudo):
    novos = {}
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        for nome in z.namelist():
            achado = re.fullmatch(r"[^/]+/[1-6]_\w+/(\w+\.pyw?)", nome)
            if achado:
                novos[achado.group(1)] = z.read(nome)
    if any(n not in novos for n in ESSENCIAIS):
        raise RuntimeError("A versão no GitHub está incompleta. Nada foi alterado.")
    return novos


# nomes dos arquivos que mudaram (fim de linha do Windows nao conta como mudanca)
def diferentes(novos, pasta):
    mudou = []
    for nome, dados in novos.items():
        try:
            with open(os.path.join(pasta, nome), "rb") as f:
                atual = f.read()
        except OSError:
            atual = None
        if atual is None or atual.replace(b"\r\n", b"\n") != dados.replace(b"\r\n", b"\n"):
            mudou.append(nome)
    return sorted(mudou)


# pergunta ao GitHub qual e a ultima versao e baixa os arquivos exatamente dela
def procurar():
    info = json.loads(baixar(f"https://api.github.com/repos/{REPOSITORIO}/commits/main"))
    codigo = info["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", codigo):
        raise RuntimeError("Resposta inesperada do GitHub.")
    novidade = info["commit"]["message"].split("\n")[0][:200]
    return novidade, arquivos_do_zip(baixar(f"https://codeload.github.com/{REPOSITORIO}/zip/{codigo}"))


# testa os arquivos novos e so entao troca; guarda os antigos em "app_anterior"
def instalar(novos, pasta):
    with tempfile.TemporaryDirectory() as ensaio:
        for nome, dados in novos.items():
            with open(os.path.join(ensaio, nome), "wb") as f:
                f.write(dados)
        r = subprocess.run([sys.executable, "-E", "-s", "-B", "-c", ENSAIO, ensaio], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=60, creationflags=SEM_JANELA)
        if r.returncode != 0:
            raise RuntimeError("A versão nova falhou no teste e não foi instalada. O monitor continua como estava.")
        anterior = os.path.join(os.path.dirname(pasta), "app_anterior")
        shutil.rmtree(anterior, ignore_errors=True)
        shutil.copytree(pasta, anterior, ignore=shutil.ignore_patterns("__pycache__"))
        try:
            for nome in novos:
                shutil.copy2(os.path.join(ensaio, nome), os.path.join(pasta, nome))
        except OSError:
            shutil.copytree(anterior, pasta, dirs_exist_ok=True)  # devolve a versao que funcionava
            raise RuntimeError("Não foi possível gravar os arquivos. O monitor continua como estava.")


# Parte do Monitor com o botao de atualizar.
class Atualizacao:
    consultou_atualizacao = False
    reiniciar = False

    # Executa uma tarefa demorada sem travar a janela e entrega o resultado depois.
    def em_segundo_plano(self, tarefa, depois):
        saida = queue.Queue()

        def rodar():
            try:
                saida.put((tarefa(), None))
            except Exception as e:  # qualquer falha vira uma mensagem para a pessoa
                saida.put((None, str(e)))

        def esperar():
            if saida.empty():
                self.raiz.after(200, esperar)
                return
            resultado, erro = saida.get()
            if erro:
                self.botao_atualizar.configure(text="Atualizar", state="normal")
                messagebox.showwarning("Atualizar", erro, parent=self.raiz)
            else:
                depois(resultado)

        threading.Thread(target=rodar, daemon=True).start()
        esperar()

    # Ao abrir: confere em silencio e mostra um aviso se houver versao nova.
    def avisar_atualizacao(self):
        if DEMO or not EMPACOTADO or not tema.opcoes["avisar_atualizacao"]:
            return
        saida = queue.Queue()

        def rodar():
            try:
                novidade, novos = procurar()
                saida.put((novidade, novos) if diferentes(novos, AQUI) else None)
            except Exception:  # sem internet ou GitHub fora do ar: nao incomoda ninguem
                saida.put(None)

        def esperar():
            if saida.empty():
                self.raiz.after(500, esperar)
                return
            achado = saida.get()
            # se a pessoa ja clicou em "Atualizar", o proprio botao cuida do resto
            if achado and not self.consultou_atualizacao:
                self.botao_atualizar.configure(text="Atualização disponível")
                self.oferecer_atualizacao(*achado)

        threading.Thread(target=rodar, daemon=True).start()
        esperar()

    # Pergunta e so instala se a pessoa confirmar.
    def oferecer_atualizacao(self, novidade, novos):
        if not messagebox.askyesno("Atualização disponível", f"Há uma versão nova do Monitor do PC:\n\n{novidade}\n\n"
                                   "Deseja atualizar agora? O monitor reinicia sozinho.", parent=self.raiz):
            return

        def terminou(_):
            self.botao_atualizar.configure(text="Reiniciando...")
            self.reiniciar = True
            self.fechar()  # encerra tudo direito; o monitor novo abre logo em seguida

        self.botao_atualizar.configure(text="Instalando...", state="disabled")
        self.em_segundo_plano(lambda: instalar(novos, AQUI), terminou)

    # Clique no botao: procura e, se houver novidade, oferece a instalacao.
    def procurar_atualizacao(self):
        self.consultou_atualizacao = True
        self.botao_atualizar.configure(text="Procurando...", state="disabled")

        def achou(resultado):
            novidade, novos = resultado
            self.botao_atualizar.configure(text="Atualizar", state="normal")
            if diferentes(novos, AQUI):
                self.oferecer_atualizacao(novidade, novos)
            else:
                messagebox.showinfo("Atualizar", "Você já está na versão mais recente.", parent=self.raiz)

        self.em_segundo_plano(procurar, achou)
