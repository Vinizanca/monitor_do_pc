"""Junta as pastas de funcionalidades e gera o "Monitor Installer.exe".

Uso:  python montar.py <pasta do Python para Windows> <PresentMon-x64.exe> <Licenca_PresentMon.txt>
Precisa do Go instalado. O Python para Windows e o pacote "install_only" do projeto python-build-standalone.
"""
import glob, os, shutil, subprocess, sys, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SAIDA = os.path.join(RAIZ, "saida")
# partes do Python que o programa nao usa
DISPENSAVEIS = ("include", "libs", "Scripts", "Lib/test", "Lib/idlelib", "Lib/ensurepip", "Lib/turtledemo",
                "Lib/site-packages", "tcl/tk8.6/demos", "tcl/nmake")


# copia os scripts de todas as pastas para uma so (e assim que o programa roda)
def juntar_app(destino, presentmon, licenca):
    os.makedirs(destino)
    for arquivo in glob.glob(os.path.join(RAIZ, "[1-6]_*", "*.py*")):
        shutil.copy2(arquivo, destino)
    for arquivo in (os.path.join(RAIZ, "recursos", "icone.ico"), os.path.join(RAIZ, "LICENSE"),
                    presentmon, licenca):
        shutil.copy2(arquivo, destino)
    with open(os.path.join(destino, "empacotado.txt"), "w") as f:
        f.write("instalado pelo Monitor Installer\n")
    dados = os.path.join(RAIZ, "6_instalador", "dados_do_responsavel.txt")
    with open(dados, encoding="utf-8-sig") as f:
        preenchido = not any(l.strip().endswith("=PREENCHER") for l in f)
    if preenchido:
        shutil.copy2(dados, os.path.join(destino, "dados.txt"))
    else:
        print("AVISO: nome e e-mail nao preenchidos; os termos sairao incompletos.")


# copia o Python sem as partes dispensaveis
def copiar_python(origem, destino):
    shutil.copytree(origem, destino)
    for parte in DISPENSAVEIS:
        shutil.rmtree(os.path.join(destino, parte), ignore_errors=True)
    for padrao in ("**/*.pdb", "**/*.lib", "**/_test*.pyd"):
        for arquivo in glob.glob(os.path.join(destino, padrao), recursive=True):
            os.remove(arquivo)


# monta o pacote, o icone e compila o .exe
def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    python_win, presentmon, licenca = map(os.path.abspath, sys.argv[1:])
    pacote = os.path.join(SAIDA, "pacote")
    shutil.rmtree(SAIDA, ignore_errors=True)
    copiar_python(python_win, os.path.join(pacote, "runtime"))
    juntar_app(os.path.join(pacote, "app"), presentmon, licenca)
    go = os.path.join(SAIDA, "go")
    os.makedirs(go)
    for nome in ("main.go", "erro_windows.go", "erro_outros.go", "go.mod"):
        shutil.copy2(os.path.join(AQUI, nome), go)
    with zipfile.ZipFile(os.path.join(go, "payload.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for base, _, arquivos in os.walk(pacote):
            for nome in arquivos:
                caminho = os.path.join(base, nome)
                z.write(caminho, os.path.relpath(caminho, pacote))
    subprocess.run([sys.executable, os.path.join(AQUI, "rsrc.py"), os.path.join(RAIZ, "recursos", "icone.ico"),
                    os.path.join(go, "rsrc_windows_amd64.syso")], check=True)
    exe = os.path.join(SAIDA, "Monitor Installer.exe")
    subprocess.run(["go", "build", "-trimpath", "-ldflags", "-H windowsgui -s -w", "-o", exe, "."], cwd=go,
                   check=True, env=dict(os.environ, GOOS="windows", GOARCH="amd64", CGO_ENABLED="0"))
    print("Pronto:", exe)


if __name__ == "__main__":
    main()
