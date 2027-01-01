# ======================================================================
# HISTORICO: grava as leituras em CSV e junta tudo no historico.zip.
# ======================================================================
import csv, datetime, glob, os, zipfile, zlib

from tema import como_lista

COLUNAS = ["Hora", "CPU_pct", "RAM_pct", "GPU_pct", "VRAM_GB", "Maior_processo_CPU",
           "FPS", "Programa_FPS", "Temp_CPU_C", "Temp_GPU_C", "FPS_1pct"]


# Une os CSVs de versoes antigas em um so.
def juntar_historicos(pasta):
    """Copia os CSVs antigos para o historico.csv e guarda os originais em historico_antigo."""
    antigos = sorted(glob.glob(os.path.join(glob.escape(pasta), "historico_????-??-??_??-??-??.csv")))
    destino = os.path.join(pasta, "historico.csv")
    guardados = os.path.join(pasta, "historico_antigo")
    for arquivo in antigos:
        try:
            with open(arquivo, newline="", encoding="utf-8-sig") as f:
                linhas = list(csv.DictReader(f, delimiter=";"))
            os.makedirs(guardados, exist_ok=True)
            movido = os.path.join(guardados, os.path.basename(arquivo))
            os.rename(arquivo, movido)  # se estiver aberto no Excel, falha antes de copiar
            try:
                novo = not os.path.exists(destino) or os.path.getsize(destino) == 0
                with open(destino, "a", newline="", encoding="utf-8-sig" if novo else "utf-8") as f:
                    w = csv.DictWriter(f, COLUNAS, delimiter=";", extrasaction="ignore", restval="")
                    if novo:
                        w.writeheader()
                    w.writerows(linhas)
            except OSError:
                os.rename(movido, arquivo)  # tenta de novo na proxima abertura
        except (OSError, ValueError, csv.Error):
            pass


LIMITE_ATUAL = 10 * 1024 * 1024  # CSV dentro do historico.zip; acima disso vira arquivo


def _guardar(destino, tipo):
    """Renomeia o ZIP atual, sem sobrescrever nenhum anterior."""
    base = os.path.join(os.path.dirname(destino), f"historico_{tipo}_{datetime.datetime.now():%Y%m%d_%H%M%S}")
    nome, n = base + ".zip", 1
    while os.path.exists(nome):
        nome, n = f"{base}_{n}.zip", n + 1
    os.replace(destino, nome)


def _preparar_destino(destino):
    """Separa um ZIP defeituoso ou grande demais, para a compactacao continuar rapida."""
    if not os.path.exists(destino):
        return
    try:
        with zipfile.ZipFile(destino) as z:
            tamanho = z.getinfo("historico.csv").file_size
            defeito = z.testzip() is not None
    except (KeyError, EOFError, NotImplementedError, zipfile.BadZipFile, zlib.error):
        defeito = True
    # OSError (arquivo em uso, sem permissao) nao e defeito: sobe e tenta na proxima vez
    if defeito:
        _guardar(destino, "danificado")
    elif tamanho > LIMITE_ATUAL:
        _guardar(destino, "arquivo")


# Coloca os CSVs dentro do historico.zip, apagando-os so depois de conferir.
def compactar_historico(pasta, dados=None):
    """Junta os CSVs soltos ao historico.csv guardado dentro de historico.zip.
    So apaga um CSV depois que o ZIP novo foi gravado e conferido."""
    destino = os.path.join(pasta, "historico.zip")
    temporario = destino + ".tmp"
    for nome in ("historico.csv", "historico_sessao.csv"):  # do mais antigo para o mais novo
        origem = os.path.join(dados or pasta, nome)
        pendente = origem + ".pendente"
        try:
            if not os.path.exists(pendente):  # primeiro conclui sobras de uma tentativa anterior
                if not os.path.exists(origem):
                    continue
                os.rename(origem, pendente)
            _preparar_destino(destino)
            with zipfile.ZipFile(temporario, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as novo:
                with novo.open("historico.csv", "w", force_zip64=True) as saida:
                    saida.write((";".join(COLUNAS) + "\r\n").encode("utf-8-sig"))

                    def copiar(entrada):
                        for i, linha in enumerate(entrada):
                            if i == 0 and linha.lstrip(b"\xef\xbb\xbf").startswith(b"Hora;"):
                                continue
                            saida.write(linha.rstrip(b"\r\n") + b"\r\n")

                    if os.path.exists(destino):
                        with zipfile.ZipFile(destino) as velho, velho.open("historico.csv") as f:
                            copiar(f)
                    with open(pendente, "rb") as f:
                        copiar(f)
            with zipfile.ZipFile(temporario) as conferir:
                if conferir.testzip() is not None:
                    return False
            os.replace(temporario, destino)
            os.remove(pendente)
        except (OSError, KeyError, zipfile.BadZipFile, zlib.error):
            return False
    return True


# Parte do Monitor que grava as leituras.
class GravacaoHistorico:
    # Acrescenta uma linha com a leitura atual ao CSV da sessao.
    def gravar(self, d):
        if not self.log:
            return
        try:
            novo = not os.path.exists(self.log) or os.path.getsize(self.log) == 0
            # utf-8-sig apenas na criacao, para nao repetir a marca no meio do arquivo
            with open(self.log, "a", newline="", encoding="utf-8-sig" if novo else "utf-8") as f:
                w = csv.writer(f, delimiter=";")
                if novo:
                    w.writerow(COLUNAS)
                num = lambda v: "" if v is None else f"{v:.2f}".replace(".", ",")
                top = como_lista(d.get("top_cpu"))
                w.writerow([f"{datetime.datetime.now():%d/%m/%Y %H:%M:%S}"] +
                           [num(d.get(k)) for k in ("cpu", "ram", "gpu", "vram")] +
                           [top[0]["nome"] if top else "", num(d.get("fps")), d.get("fps_app", ""),
                            num(d.get("temp_cpu")), num(d.get("temp_gpu")), num(d.get("fps_1"))])
            self.aviso_log = ""
        except OSError:
            self.aviso_log = "Não foi possível gravar o histórico (o CSV está aberto?)"
