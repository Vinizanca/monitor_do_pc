# ======================================================================
# O QUE ESTA INSTALADO: programas do Windows e componentes usados pelo monitor. Somente leitura.
# ======================================================================
"""Lista programas instalados (Registro) e componentes do monitor."""
import glob, os, platform

DESINSTALAR = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"


# programas que aparecem em "Aplicativos instalados": [(nome, versao)]
def programas():
    try:
        import winreg
    except ImportError:
        return []
    achados = {}
    lugares = [(winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY), (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
               (winreg.HKEY_CURRENT_USER, 0)]
    for raiz, visao in lugares:
        try:
            with winreg.OpenKey(raiz, DESINSTALAR, 0, winreg.KEY_READ | visao) as chave:
                for i in range(winreg.QueryInfoKey(chave)[0]):
                    try:
                        with winreg.OpenKey(chave, winreg.EnumKey(chave, i), 0, winreg.KEY_READ | visao) as item:
                            valores = {}
                            for n in ("DisplayName", "DisplayVersion", "SystemComponent", "ParentKeyName"):
                                try:
                                    valores[n] = winreg.QueryValueEx(item, n)[0]
                                except OSError:
                                    pass
                    except OSError:
                        continue
                    nome = str(valores.get("DisplayName", "")).strip()
                    # o Windows tambem esconde componentes internos e atualizacoes
                    if nome and valores.get("SystemComponent") != 1 and not valores.get("ParentKeyName"):
                        achados[nome] = str(valores.get("DisplayVersion", ""))
        except OSError:
            pass
    return sorted(achados.items(), key=lambda p: p[0].lower())


# componentes do monitor: [(nome, situacao)]
def componentes(pasta_app):
    try:
        import motor
        libre = any(os.path.isdir(p) for p in (motor.PASTA_LIBRE, os.path.join(os.path.dirname(pasta_app), "libre"),
                                               os.path.join(pasta_app, "libre")))
        pawnio = bool(motor.pawnio_instalado())
    except (ImportError, OSError, AttributeError):
        libre = pawnio = False
    sim = lambda v: "Instalado" if v else "Não instalado"
    return [("PresentMon (mede o FPS)", sim(glob.glob(os.path.join(glob.escape(pasta_app), "PresentMon*.exe")))),
            ("LibreHardwareMonitor (temperaturas e sensores)", sim(libre)),
            ("PawnIO (driver para a temperatura do processador)", sim(pawnio)),
            ("Python (faz o monitor funcionar)", platform.python_version())]
