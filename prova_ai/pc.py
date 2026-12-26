"""Il programma di Jack sul PC (app/agente_pc.py), collegato al Jack di questa prova come farebbe quello installato."""
import os
import pathlib
import sys
import threading
import time

RADICE = pathlib.Path(os.environ["RADICE"]).resolve()
sys.path.insert(0, str(RADICE))
SCAMBIO = pathlib.Path(os.environ["SCAMBIO"])
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=str(SCAMBIO / "dati"))
(SCAMBIO / "dati").mkdir(parents=True, exist_ok=True)

from app import agente_pc  # noqa: E402

if os.environ.get("FINTO") == "1":   # la prova generale su un PC vero di qualcuno: non si tocca niente, risponde e basta
    import socket
    from app import pc_strumenti
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        agente_pc.PORTA_TURNO = s.getsockname()[1]
    pc_strumenti.esegui = lambda azione, a: {"ok": False, "errore": "PC di prova: qui non si tocca niente"}

(SCAMBIO / "pc_id").write_text(agente_pc.pc_id())
while not (SCAMBIO / "codice").exists():
    time.sleep(0.2)
time.sleep(0.2)
BASE = os.environ["BASE"]
agente_pc.salva_config(BASE, (SCAMBIO / "codice").read_text().strip())
if hasattr(agente_pc, "segna_confermato"):
    agente_pc.segna_confermato("prova")
print("il PC si collega a", BASE, flush=True)
agente_pc.servizio(BASE, threading.Event())
