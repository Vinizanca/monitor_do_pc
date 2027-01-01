# ======================================================================
# GRAFICOS DO HISTORICO: le o historico.zip e a sessao atual e resume cada dia, minuto a minuto.
# ======================================================================
"""Leitura do historico para os graficos."""
import csv, glob, io, os, zipfile, zlib

# coluna do CSV: nome mostrado, unidade
MEDIDAS = {"CPU_pct": ("Uso do processador", "%"), "GPU_pct": ("Uso da placa de vídeo", "%"),
           "RAM_pct": ("Uso da memória", "%"), "Temp_CPU_C": ("Temperatura do processador", "°C"),
           "Temp_GPU_C": ("Temperatura da placa de vídeo", "°C"), "FPS": ("FPS", "FPS"),
           "FPS_1pct": ("FPS mínimo (1% low)", "FPS")}
# ordem das colunas; arquivos antigos tem menos colunas no fim
ORDEM = ["Hora", "CPU_pct", "RAM_pct", "GPU_pct", "VRAM_GB", "Maior_processo_CPU", "FPS", "Programa_FPS",
         "Temp_CPU_C", "Temp_GPU_C", "FPS_1pct"]


# soma cada linha no minuto correspondente: dias[dia][medida][minuto] = [soma, quantidade]
def _acumular(linhas, dias):
    colunas = [(ORDEM.index(m), m) for m in MEDIDAS]
    for campos in csv.reader(linhas, delimiter=";"):
        try:
            data, hora = campos[0].split(" ")
            d, mes, ano = data.split("/")
            minuto = int(hora[:2]) * 60 + int(hora[3:5])
        except (IndexError, ValueError):
            continue  # cabecalho ou linha incompleta
        dia = dias.setdefault(f"{ano}-{mes}-{d}", {})
        for posicao, medida in colunas:
            if posicao < len(campos) and campos[posicao]:
                try:
                    valor = float(campos[posicao].replace(",", "."))
                except ValueError:
                    continue
                celula = dia.setdefault(medida, {}).setdefault(minuto, [0.0, 0])
                celula[0] += valor
                celula[1] += 1


# le os historicos compactados (arquivados e atual) e o CSV da sessao atual
def carregar(pasta, sessao=None):
    dias = {}
    arquivados = sorted(glob.glob(os.path.join(glob.escape(pasta), "historico_arquivo_*.zip")))
    for caminho in arquivados + [os.path.join(pasta, "historico.zip")]:
        try:
            with zipfile.ZipFile(caminho) as z, z.open("historico.csv") as f:
                _acumular(io.TextIOWrapper(f, encoding="utf-8-sig", errors="replace", newline=""), dias)
        except (OSError, KeyError, EOFError, zipfile.BadZipFile, zlib.error, csv.Error):
            pass
    if sessao:
        try:
            with open(sessao, encoding="utf-8-sig", errors="replace", newline="") as f:
                _acumular(f, dias)
        except (OSError, csv.Error):
            pass
    return dias


# pontos (minuto, media) de uma medida em um dia
def serie(dias, dia, medida):
    return [(m, soma / n) for m, (soma, n) in sorted(dias.get(dia, {}).get(medida, {}).items())]


# 2026-12-30 vira 30/12/2026
def dia_bonito(dia):
    ano, mes, d = dia.split("-")
    return f"{d}/{mes}/{ano}"
