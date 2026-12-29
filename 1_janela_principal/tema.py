# ======================================================================
# APARENCIA: cores, fonte e a classificacao Tranquilo / Alto / Muito alto.
# ======================================================================
FUNDO, CARTAO, TEXTO, SUAVE, TRILHO = "#0f172a", "#1e293b", "#f1f5f9", "#94a3b8", "#334155"
VERDE, AMARELO, VERMELHO, AZUL = "#34d399", "#fbbf24", "#f87171", "#60a5fa"
FONTE = "Segoe UI"


# Converte uma porcentagem em cor e palavra de situacao.
def nivel(v):
    if v is None:
        return SUAVE, "Indisponível"
    if v >= 90:
        return VERMELHO, "Muito alto"
    if v >= 70:
        return AMARELO, "Alto"
    return VERDE, "Tranquilo"


# Garante que o valor seja uma lista, mesmo quando vem um item so ou nada.
def como_lista(v):
    return v if isinstance(v, list) else ([v] if v else [])
