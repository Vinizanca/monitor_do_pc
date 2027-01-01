# ======================================================================
# APARENCIA: temas prontos, cores personalizadas, opcoes da tela e a classificacao Tranquilo / Alto / Muito alto.
# As outras partes leem as cores como tema.FUNDO, tema.TEXTO etc., entao uma troca vale na hora.
# ======================================================================
import json, os, re

# nome de cada cor, na ordem em que aparece nas Configuracoes
ROTULOS = {
    "fundo": "Fundo da janela", "cartao": "Fundo dos quadros", "texto": "Letras principais",
    "suave": "Letras secundárias", "titulo": "Títulos dos quadros", "trilho": "Fundo das barras e botões",
    "cpu": "Medidor do processador", "ram": "Medidor da memória", "gpu": "Medidor da placa de vídeo",
    "azul": "FPS e discos", "verde": "Nível tranquilo", "amarelo": "Nível alto", "vermelho": "Nível muito alto",
    "balao_fundo": "Fundo do balão", "balao_texto": "Letras do balão",
}


# junta as cores de um tema na ordem dos rotulos
def _tema(*cores):
    return dict(zip(ROTULOS, cores))


TEMAS = {
    "Escuro": _tema("#0b1220", "#101929", "#f1f5f9", "#b9c6df", "#f8fafc", "#29364c", "#2c97f5", "#32d583",
                    "#8b3df2", "#3097f6", "#32d583", "#fbbf24", "#f87171", "#0b1220", "#f1f5f9"),
    "Claro": _tema("#eef2f7", "#ffffff", "#0f172a", "#526075", "#0f172a", "#dbe3ee", "#2563eb", "#7c3aed",
                   "#047857", "#2563eb", "#047857", "#b45309", "#c81e1e", "#ffffff", "#0f172a"),
    "Preto": _tema("#000000", "#101010", "#f5f5f5", "#9a9a9a", "#f5f5f5", "#2a2a2a", "#38bdf8", "#e879f9",
                   "#4ade80", "#38bdf8", "#4ade80", "#facc15", "#fb7185", "#000000", "#f5f5f5"),
    "Oceano": _tema("#06202b", "#0c3140", "#e6fbff", "#8fc4d1", "#67e8f9", "#164e63", "#22d3ee", "#5eead4",
                    "#7dd3fc", "#22d3ee", "#5eead4", "#fde047", "#fda4af", "#041821", "#e6fbff"),
    "Roxo": _tema("#1a1030", "#2a1b4a", "#f5f0ff", "#b7a6d9", "#d8b4fe", "#44306f", "#a78bfa", "#f472b6",
                  "#38bdf8", "#c4b5fd", "#4ade80", "#fbbf24", "#fb7185", "#150c28", "#f5f0ff"),
    "Gamer": _tema("#0a0a0f", "#15151f", "#eaffea", "#86a886", "#39ff14", "#262636", "#39ff14", "#00e5ff",
                   "#ff2bd6", "#00e5ff", "#39ff14", "#ffe600", "#ff3b3b", "#000000", "#39ff14"),
}
FONTES = ["Segoe UI", "Bahnschrift", "Calibri", "Verdana", "Consolas"]
# medidor: (nome, existe no monitor, existe no balao)
ITENS = {
    "cpu": ("Uso do processador", True, True), "ram": ("Uso da memória", True, True),
    "gpu": ("Uso da placa de vídeo", True, True), "fps": ("FPS", True, True),
    "fps1": ("FPS mínimo (1% low)", True, True), "temp_cpu": ("Temperatura do processador", True, True),
    "temp_gpu": ("Temperatura da placa de vídeo", True, True),
    "extra_cpu": ("Frequência e watts do processador", True, True),
    "extra_gpu": ("Frequência, watts e ventoinha da placa", True, True), "discos": ("Atividade dos discos", True, False),
    "rede": ("Memória de vídeo e rede", True, True), "ping": ("Ping (internet)", True, True),
    "espaco": ("Espaço livre nos discos", True, False), "processos": ("Programas que mais consomem", True, False),
}
# guarda o que esta ESCONDIDO: assim um medidor novo ja aparece para quem atualizar
OPCOES = {"nivel": True, "graficos": True, "fonte": "Segoe UI", "aba": "top_cpu",
          "opacidade": 85, "tamanho": 12, "ocultos_monitor": [], "ocultos_balao": ["rede"],
          "alerta": True, "alerta_som": True, "limite_cpu": 85, "limite_gpu": 85,
          "relatorio": True, "avisar_atualizacao": True}

# valores em uso (preenchidos por aplicar)
tema_atual = "Escuro"
proprias = {}  # cores trocadas pela pessoa sobre o tema escolhido
opcoes = dict(OPCOES)
FUNDO = CARTAO = TEXTO = SUAVE = TITULO = TRILHO = CPU = RAM = GPU = AZUL = VERDE = AMARELO = VERMELHO = ""
BALAO_FUNDO = BALAO_TEXTO = FONTE = ""


# aceita somente cores no formato #rrggbb
def _cor_valida(c):
    return isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) is not None


# coloca em uso o tema, as cores proprias e as opcoes
def aplicar():
    cores = dict(TEMAS[tema_atual], **proprias)
    for chave, cor in cores.items():
        globals()[chave.upper()] = cor
    globals()["FONTE"] = opcoes["fonte"]


# le o arquivo salvo; qualquer valor estranho e ignorado
def carregar(arquivo):
    global tema_atual, proprias, opcoes
    try:
        with open(arquivo, encoding="utf-8") as f:
            salvo = json.load(f)
        salvo = salvo if isinstance(salvo, dict) else {}
    except (OSError, ValueError):
        salvo = {}
    tema_atual = salvo.get("tema") if salvo.get("tema") in TEMAS else "Escuro"
    cores = salvo.get("cores") if isinstance(salvo.get("cores"), dict) else {}
    proprias = {k: v for k, v in cores.items() if k in ROTULOS and _cor_valida(v)}
    outras = salvo.get("opcoes") if isinstance(salvo.get("opcoes"), dict) else {}
    opcoes = {k: outras[k] if type(outras.get(k)) is type(v) else v for k, v in OPCOES.items()}
    if opcoes["fonte"] not in FONTES:
        opcoes["fonte"] = OPCOES["fonte"]
    if opcoes["aba"] not in ("top_cpu", "top_ram", "top_gpu", "top_vram"):
        opcoes["aba"] = OPCOES["aba"]
    opcoes["opacidade"] = max(30, min(100, opcoes["opacidade"]))
    opcoes["tamanho"] = max(9, min(24, opcoes["tamanho"]))
    opcoes["limite_cpu"] = max(60, min(100, opcoes["limite_cpu"]))
    opcoes["limite_gpu"] = max(60, min(110, opcoes["limite_gpu"]))
    for chave in ("ocultos_monitor", "ocultos_balao"):
        opcoes[chave] = [i for i in ITENS if i in opcoes[chave]]
    aplicar()


# grava as escolhas
def salvar(arquivo):
    try:
        with open(arquivo, "w", encoding="utf-8") as f:
            json.dump({"tema": tema_atual, "cores": proprias, "opcoes": opcoes}, f)
    except OSError:
        pass


# troca o tema inteiro (apaga as cores proprias)
def escolher(nome):
    global tema_atual, proprias
    tema_atual, proprias = nome, {}
    aplicar()


# troca uma cor
def mudar_cor(chave, cor):
    if chave in ROTULOS and _cor_valida(cor):
        proprias[chave] = cor
        aplicar()


# volta tudo ao padrao de fabrica
def restaurar():
    global opcoes
    opcoes = {k: list(v) if isinstance(v, list) else v for k, v in OPCOES.items()}
    escolher("Escuro")


# diz se um medidor aparece em "monitor" ou "balao"
def visivel(onde, item):
    return item not in opcoes["ocultos_" + onde]


# mostra ou esconde um medidor
def mostrar_item(onde, item, mostrar):
    outros = [i for i in opcoes["ocultos_" + onde] if i != item]
    opcoes["ocultos_" + onde] = outros if mostrar else outros + [item]


# "4200 MHz  65 W  1500 RPM" da peca pedida; "" se nao houver sensor
def texto_extra(d, peca):
    partes = [f"{d[k]:.0f} {unidade}" for k, unidade in
              ((f"clock_{peca}", "MHz"), (f"watts_{peca}", "W"), (f"vent_{peca}", "RPM")) if d.get(k) is not None]
    return "  ".join(partes)


# cor atual de um item
def cor(chave):
    return globals()[chave.upper()]


# diz se uma cor e escura (para a barra de titulo e o contraste dos botoes)
def escura(c):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b < 128


# Converte uma porcentagem em cor e palavra de situacao.
def nivel(v):
    if v is None:
        return SUAVE, "Indisponível"
    if v >= 90:
        return VERMELHO, "Muito alto"
    if v >= 70:
        return AMARELO, "Alto"
    return VERDE, "Tranquilo"


# cor do numero, da barra e do grafico: pelo nivel de uso ou a cor fixa do medidor
def cor_medidor(chave, v):
    if opcoes["nivel"] or v is None:
        return nivel(v)[0]
    return cor(chave)


# Garante que o valor seja uma lista, mesmo quando vem um item so ou nada.
def como_lista(v):
    return v if isinstance(v, list) else ([v] if v else [])


carregar("")
