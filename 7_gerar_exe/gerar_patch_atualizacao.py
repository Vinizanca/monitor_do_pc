"""Gera o patch único de configuração, sem chave privada ou instalador."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

from gerar_atualizacao import ROOT, gerar


def montar(destino, sequencia, commit):
    destino.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        gerar(pasta, sequencia, commit)
        with zipfile.ZipFile(pasta / "monitor-update.zip") as z:
            documentos = {n: z.read(n) for n in ("termos_de_uso.txt", "aviso_de_privacidade.txt")}
    files = dict(documentos)
    for nome in ("atualizar.py", "canal_atualizacao.py"):
        files[nome] = (ROOT / "1_janela_principal" / nome).read_bytes()
    files["termos.py"] = (ROOT / "6_instalador" / "termos.py").read_bytes()
    comando = '\r\n'.join((
        '@echo off',
        'if not exist "%LOCALAPPDATA%\\Programs\\MonitorPC\\runtime\\pythonw.exe" (',
        ' echo Monitor do PC nao encontrado.',
        ' pause',
        ' exit /b 1',
        ')',
        'start "" "%LOCALAPPDATA%\\Programs\\MonitorPC\\runtime\\pythonw.exe" -E -s "%~dp0configurar_canal.pyw"',
        '',
    ))
    pacote = destino / "Monitor_PC_Patch_Atualizacoes_TESTE.zip"
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Configurar atualizacoes.cmd", comando)
        z.write(ROOT / "7_gerar_exe" / "configurar_canal.pyw", "configurar_canal.pyw")
        z.write(ROOT / "7_gerar_exe" / "CONFIGURAR_CANAL.md", "LEIA-ME.md")
        z.writestr("SHA256.json", json.dumps({n: hashlib.sha256(b).hexdigest() for n, b in files.items()}, indent=2))
        for n, b in files.items():
            z.writestr("payload/" + n, b)
    with zipfile.ZipFile(pacote) as z:
        if z.testzip() is not None:
            raise RuntimeError("Patch corrompido.")
        for n, h in json.loads(z.read("SHA256.json")).items():
            if hashlib.sha256(z.read("payload/" + n)).hexdigest() != h:
                raise RuntimeError("Hash do patch inválido.")
    (destino / "SHA256-PATCH.txt").write_text(
        f"{hashlib.sha256(pacote.read_bytes()).hexdigest()}  {pacote.name}\n", encoding="utf-8")


if __name__ == "__main__":
    montar(Path(sys.argv[1]), int(os.environ["GITHUB_RUN_NUMBER"]), os.environ["GITHUB_SHA"])
