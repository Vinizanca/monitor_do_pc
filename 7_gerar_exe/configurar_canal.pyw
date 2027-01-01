"""Patch único, executado localmente pelo responsável, sem instalar o Monitor."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tkinter as tk
from tkinter import messagebox

BASE = Path(__file__).resolve().parent
PAYLOAD = BASE / "payload"
PASTA = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "MonitorPC"
REPO = "Vinizanca/monitor_do_pc"

# A chave secreta é gerada localmente e entregue por stdin ao GitHub CLI, nunca impressa.
PROVISIONAR = r"""
$ErrorActionPreference = 'Stop'
$r = New-Object System.Security.Cryptography.RSACryptoServiceProvider(3072)
$r.PersistKeyInCsp = $false
try {
    $p = $r.ExportParameters($false)
    $n = [BitConverter]::ToString($p.Modulus).Replace('-', '').ToLowerInvariant()
    $publica = @{ modulus = $n; exponent = 65537 } | ConvertTo-Json -Compress
    [IO.File]::WriteAllText($env:MONITOR_PUBLIC_KEY, $publica, (New-Object Text.UTF8Encoding($false)))
    $r.ToXmlString($true) | & $env:MONITOR_GH secret set MONITOR_UPDATE_RSA_XML --repo Vinizanca/monitor_do_pc --env monitor-update
    if ($LASTEXITCODE -ne 0) { throw 'Não foi possível guardar a chave no GitHub.' }
} finally {
    $r.Dispose()
}
"""


def instalar_patch():
    app = PASTA / "app"
    if not (app / "monitor_gui.pyw").is_file() or not (app / "empacotado.txt").is_file():
        raise RuntimeError("Instalação do Monitor não encontrada.")
    if (PASTA / "chave_atualizacao.json").exists():
        raise RuntimeError("O canal já tem uma chave local. Não substitua uma chave existente.")
    windir = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    tarefas = subprocess.check_output([str(windir / "tasklist.exe"), "/FI", "IMAGENAME eq MonitorPC.exe", "/FO", "CSV", "/NH"],
                                     creationflags=subprocess.CREATE_NO_WINDOW)
    if b'"MonitorPC.exe"' in tarefas:
        raise RuntimeError("Feche o Monitor antes de aplicar o patch.")
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("Instale o GitHub CLI oficial e faça login com gh auth login antes de configurar o canal.")
    env = dict(os.environ, GH_PROMPT_DISABLED="1")
    identidade = subprocess.check_output([gh, "api", "user", "--jq", ".login"], env=env,
                                         creationflags=subprocess.CREATE_NO_WINDOW, text=True).strip()
    if identidade.casefold() != "vinizanca":
        raise RuntimeError("O GitHub CLI deve estar conectado à conta Vinizanca.")
    def api(sufixo):
        return json.loads(subprocess.check_output([gh, "api", f"repos/{REPO}/{sufixo}"], env=env,
                                                   creationflags=subprocess.CREATE_NO_WINDOW, text=True))
    if not api("branches/main").get("protected"):
        raise RuntimeError("Proteja a branch main e exija os testes antes de configurar a chave.")
    ambiente = api("environments/monitor-update")
    politica = ambiente.get("deployment_branch_policy") or {}
    restricoes = api("environments/monitor-update/deployment-branch-policies")
    regras = restricoes.get("branch_policies", [])
    if (not politica.get("custom_branch_policies") or politica.get("protected_branches")
            or len(regras) != 1 or regras[0].get("name") != "main" or regras[0].get("type") != "branch"):
        raise RuntimeError("Restrinja o ambiente monitor-update exclusivamente à branch main, sem tags.")
    segredos = subprocess.check_output([gh, "secret", "list", "--repo", REPO, "--env", "monitor-update", "--json", "name"],
                                       env=env, creationflags=subprocess.CREATE_NO_WINDOW, text=True)
    if any(s["name"] == "MONITOR_UPDATE_RSA_XML" for s in json.loads(segredos)):
        raise RuntimeError("Já existe uma chave de assinatura. Não será substituída automaticamente.")
    manifest = json.loads((BASE / "SHA256.json").read_text(encoding="utf-8"))
    nomes = ("atualizar.py", "canal_atualizacao.py", "termos.py", "termos_de_uso.txt", "aviso_de_privacidade.txt")
    for nome in nomes:
        if hashlib.sha256((PAYLOAD / nome).read_bytes()).hexdigest() != manifest[nome]:
            raise RuntimeError("Patch incompleto ou adulterado.")
    estagio = Path(tempfile.mkdtemp(prefix="MonitorPC-bootstrap-", dir=PASTA.parent))
    anterior = estagio / "anterior"
    anterior.mkdir()
    publica = estagio / "chave_atualizacao.json"
    # Preserva a chave pública para recuperação caso o envio ao GitHub ou a troca falhe.
    env.update(MONITOR_PUBLIC_KEY=str(publica), MONITOR_GH=gh)
    powershell = windir / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    try:
        subprocess.run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", PROVISIONAR], env=env,
                       check=True, creationflags=subprocess.CREATE_NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        raise RuntimeError(f"Falha ao configurar a chave no GitHub. Nenhum arquivo do Monitor foi modificado. Verifique o ambiente monitor-update. Chave pública de recuperação: {publica}") from e
    # O bootstrap instala somente o atualizador e os documentos que o usuário aceitou.
    novos = estagio / "novos"
    novos.mkdir()
    for nome in nomes:
        shutil.copy2(PAYLOAD / nome, novos / nome)
    shutil.copy2(publica, novos / publica.name)
    (novos / "aceite.txt").write_text(
        f"Termos de Uso, versão 1.8: aceitos.\nAviso de Privacidade, versão 1.8: ciência confirmada.\n"
        f"Data e hora local: {datetime.datetime.now():%d/%m/%Y %H:%M:%S}.\nRegistro local.\n",
        encoding="utf-8-sig")
    movidos, aplicados = [], []
    try:
        for nome in (*nomes, "aceite.txt", publica.name):
            destino = (app if nome.endswith(".py") else PASTA) / nome
            if destino.exists():
                os.replace(destino, anterior / nome)
                movidos.append((nome, destino))
            os.replace(novos / nome, destino)
            aplicados.append((nome, destino))
    except Exception:
        for nome, destino in reversed(aplicados):
            os.replace(destino, novos / nome)
        for nome, destino in reversed(movidos):
            os.replace(anterior / nome, destino)
        raise RuntimeError(f"Patch não concluído. Chave pública e backup preservados em {estagio}. Não gere outra chave sem recuperar esta.")
    return estagio


def main():
    raiz = tk.Tk()
    raiz.title("Configuração única das atualizações do Monitor")
    raiz.geometry("800x620")
    raiz.configure(bg="#0f172a")
    tk.Label(raiz, text="Ativar atualizações assinadas", fg="white", bg="#0f172a", font=("Segoe UI", 16, "bold")).pack(pady=12)
    tk.Label(raiz, text="Feche o Monitor. O patch gera uma chave privada no seu computador e a envia diretamente ao GitHub Actions Secrets.\nNão reinstala o aplicativo nem altera seu histórico.", wraplength=740, justify="left", fg="#94a3b8", bg="#0f172a").pack(padx=16)
    quadro = tk.Frame(raiz, bg="#1e293b")
    quadro.pack(fill="both", expand=True, padx=16, pady=12)
    scroll = tk.Scrollbar(quadro)
    texto = tk.Text(quadro, wrap="word", bg="#1e293b", fg="white", yscrollcommand=scroll.set)
    scroll.config(command=texto.yview)
    scroll.pack(side="right", fill="y")
    texto.pack(side="left", fill="both", expand=True)
    texto.insert("1.0", "\n\n".join((PAYLOAD / n).read_text(encoding="utf-8-sig") for n in ("termos_de_uso.txt","aviso_de_privacidade.txt")))
    texto.config(state="disabled")
    a, b = tk.BooleanVar(), tk.BooleanVar()
    def estado():
        botao.config(state="normal" if a.get() and b.get() else "disabled")
    def executar():
        if not (a.get() and b.get()):
            return
        botao.config(state="disabled")
        raiz.update_idletasks()
        try:
            estagio = instalar_patch()
        except Exception as e:
            messagebox.showerror("Configuração não concluída", str(e), parent=raiz)
            estado()
        else:
            messagebox.showinfo("Configuração concluída", "A chave pública foi instalada. Agora execute o workflow 'Publicar atualização autenticada' no GitHub uma vez. Depois abra o Monitor e clique em Atualizar.", parent=raiz)
            shutil.rmtree(estagio, ignore_errors=True)
            raiz.destroy()
    for label, var in (("Li e aceito os Termos de Uso", a), ("Li e estou ciente do Aviso de Privacidade", b)):
        tk.Checkbutton(raiz, text=label, variable=var, command=estado, fg="white", bg="#0f172a", selectcolor="#1e293b", activebackground="#0f172a", activeforeground="white").pack(anchor="w", padx=16)
    botao = tk.Button(raiz, text="Configurar atualizações", state="disabled", command=executar)
    botao.pack(pady=10)
    raiz.mainloop()


if __name__ == "__main__":
    main()
