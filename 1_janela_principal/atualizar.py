# ======================================================================
# BOTAO "ATUALIZAR": baixa a versao nova do GitHub, confere e instala, somente quando a pessoa pede.
# Troca apenas os arquivos do programa. Nao usa administrador e nao roda sozinho.
# ======================================================================
"""Atualizacao do monitor a partir do repositorio no GitHub."""
import io, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, zipfile
from tkinter import messagebox

from configuracao import AQUI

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

    # Clique no botao: procura, pergunta e so instala se a pessoa confirmar.
    def procurar_atualizacao(self):
        self.botao_atualizar.configure(text="Procurando...", state="disabled")

        def achou(resultado):
            novidade, novos = resultado
            self.botao_atualizar.configure(text="Atualizar", state="normal")
            mudou = diferentes(novos, AQUI)
            if not mudou:
                messagebox.showinfo("Atualizar", "Você já está na versão mais recente.", parent=self.raiz)
                return
            if not messagebox.askyesno("Atualizar", f"Há uma versão nova:\n\n{novidade}\n\n"
                                       f"Arquivos que mudam: {len(mudou)}. Instalar agora?", parent=self.raiz):
                return
            self.botao_atualizar.configure(text="Instalando...", state="disabled")
            self.em_segundo_plano(lambda: instalar(novos, AQUI), terminou)

        def terminou(_):
            self.botao_atualizar.configure(text="Reabra o monitor")
            messagebox.showinfo("Atualizar", "Atualizado. Feche e abra o monitor para usar a versão nova.",
                                parent=self.raiz)

        self.em_segundo_plano(procurar, achou)
