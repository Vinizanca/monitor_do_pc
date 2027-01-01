"""Produz um pacote de código (sem runtime, drivers ou instalador) e manifesto."""
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def gerar(destino, sequencia, commit):
    if sequencia < 1 or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Revisão inválida.")
    destino.mkdir(parents=True, exist_ok=True)
    pacote = destino / "monitor-update.zip"
    spec = importlib.util.spec_from_file_location("termos_publicacao", ROOT / "6_instalador" / "termos.py")
    termos = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(termos)
    dados = dict(linha.strip().split("=", 1) for linha in
                 (ROOT / "6_instalador/dados_do_responsavel.txt").read_text(encoding="utf-8-sig").splitlines()
                 if "=" in linha)
    documentos = {"termos_de_uso.txt": termos.texto_uso(dados["NOME"], dados["EMAIL"]),
                  "aviso_de_privacidade.txt": termos.aviso_privacidade(dados["NOME"], dados["EMAIL"])}
    nomes = set()
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.glob("[1-6]_*/*.py*")):
            if not re.fullmatch(r"[a-z][a-z0-9_]*\.pyw?", p.name) or p.name in nomes:
                raise ValueError(f"Script inesperado: {p.name}")
            nomes.add(p.name)
            z.write(p, p.name)
        for nome, texto in documentos.items():
            z.writestr(nome, texto.encode("utf-8"))
    dados = pacote.read_bytes()
    m = dict(formato=1, repositorio="Vinizanca/monitor_do_pc", sequencia=sequencia,
             commit=commit, sha256=hashlib.sha256(dados).hexdigest(), tamanho=len(dados),
             termos=termos.VERSAO, expira=(datetime.datetime.now(datetime.timezone.utc).date()
                                         + datetime.timedelta(days=90)).isoformat())
    (destino / "manifesto.json").write_text(json.dumps(m, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    gerar(Path(sys.argv[1]), int(os.environ["GITHUB_RUN_NUMBER"]), os.environ["GITHUB_SHA"])
