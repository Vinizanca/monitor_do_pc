# ======================================================================
# ALERTA DE TEMPERATURA: avisa quando o processador ou a placa de video passam do limite escolhido.
# ======================================================================
import ctypes, os

import tema

FOLGA = 5  # graus abaixo do limite para o alerta desligar (evita ficar ligando e desligando)
PECAS = (("temp_cpu", "processador", "limite_cpu"), ("temp_gpu", "placa de vídeo", "limite_gpu"))


# atualiza o conjunto de pecas em alerta; devolve as que acabaram de entrar
def conferir(medidas, ativos, limites):
    novos = []
    for chave, _, limite in PECAS:
        t = medidas.get(chave)
        if t is None or t < limites[limite] - FOLGA:
            ativos.discard(chave)
        elif t >= limites[limite] and chave not in ativos:
            ativos.add(chave)
            novos.append(chave)
    return novos


# Parte do Monitor que cuida dos alertas.
class AlertaTemperatura:
    # Devolve a frase do alerta ("" sem alerta) e toca o aviso quando ele comeca.
    def alerta_de_temperatura(self, medidas):
        if not tema.opcoes["alerta"]:
            self.alertas_ativos.clear()
            return ""
        if conferir(medidas, self.alertas_ativos, tema.opcoes) and tema.opcoes["alerta_som"] and os.name == "nt":
            ctypes.windll.user32.MessageBeep(0x30)  # som de aviso do Windows
        frases = [f"{nome} a {medidas[chave]:.0f} °C" for chave, nome, _ in PECAS if chave in self.alertas_ativos]
        return "Temperatura alta: " + " e ".join(frases) if frases else ""

    # Area "Alertas" das Configuracoes.
    def area_alertas(self, pagina):
        self.titulo_config(pagina, "Alerta de temperatura")
        self.marcar_opcao(pagina, "Avisar quando passar do limite", "alerta").pack(anchor="w")
        self.marcar_opcao(pagina, "Tocar um som", "alerta_som").pack(anchor="w")
        self.deslizante(pagina, "Limite do processador (°C)", "limite_cpu", 60, 100)
        self.deslizante(pagina, "Limite da placa de vídeo (°C)", "limite_gpu", 60, 110)
        self.texto_config(pagina, "No alerta, a frase do topo e as letras do balão ficam vermelhas.\n"
                          "Precisa das temperaturas do LibreHardwareMonitor.", "suave", 9).pack(fill="x", pady=8)
