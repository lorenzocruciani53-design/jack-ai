"""Stop premuto prima che Jack scriva qualcosa: la domanda resta nella chat (prima spariva riaprendola)."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t")
from app import rotte_chat, storage

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


conv = storage.crea_conversazione("ugo")["id"]
ctx = {"conv_id": conv, "trunc": None, "testo_utente": "Quanto fa 2+2?", "parziale": []}
rotte_chat._salva_interrotta(ctx)
rotte_chat._salva_interrotta(ctx)  # Stop premuto due volte
m = storage.messaggi(conv)
ver([x["role"] for x in m] == ["user", "assistant"], "domanda e risposta interrotta salvate una volta", m)
ver(m[0]["content"] == "Quanto fa 2+2?" and m[1]["content"].endswith("_(risposta interrotta)_"), "testi giusti", m)

conv2 = storage.crea_conversazione("ugo")["id"]
ctx2 = {"conv_id": conv2, "trunc": None, "testo_utente": "Ciao", "parziale": ["Ciao! Come ", "stai?"]}
rotte_chat._salva_interrotta(ctx2)
m2 = storage.messaggi(conv2)
ver(m2[1]["content"].startswith("Ciao! Come stai?"), "con un pezzo di risposta: resta il pezzo", m2)

rotte_chat._salva_interrotta({"conv_id": "x", "parziale": []})  # fermato prima ancora di cominciare
ver(True, "prima di cominciare: niente da salvare, nessun errore")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
