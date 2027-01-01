"""Troca somente a data de validade do manifesto (a assinatura e feita pelo workflow)."""
import datetime
import json
from pathlib import Path
import sys


def renovar(arquivo, hoje=None):
    m = json.loads(arquivo.read_bytes())
    if m.get("repositorio") != "Vinizanca/monitor_do_pc" or m.get("formato") != 1:
        raise ValueError("Manifesto inesperado.")
    hoje = hoje or datetime.datetime.now(datetime.timezone.utc).date()
    m["expira"] = (hoje + datetime.timedelta(days=90)).isoformat()
    arquivo.write_text(json.dumps(m, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    renovar(Path(sys.argv[1]))
