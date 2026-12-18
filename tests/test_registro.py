"""Il registro personale (spese, allenamenti, peso...): si scrive e si rilegge con lo strumento, come farebbe il
modello, su dati finti. Totali, mesi a confronto, filtri, eliminazione, un utente non vede quello degli altri,
e non sta con le preferenze (lette a ogni messaggio)."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="",
                  JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router, preferenze, registro

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

def chiama(nome, argomenti, utente="anna.prova"):
    stato = {"messages": [], "username": utente, "prefs": {}, "user_message": "", "media": [], "passi": [], "fonti": [],
             "nomi_attivi": {nome}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c", "function": {"name": nome, "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"]

r = chiama("registra_nel_registro", {"voci": [
    {"categoria": "Spese", "descrizione": "benzina", "valore": 30, "unita": "€", "data": "2026-11-10"},
    {"categoria": "spese", "descrizione": "supermercato", "valore": "45,50", "unita": "€", "data": "2026-11-20"},
    {"categoria": "spese", "descrizione": "benzina", "valore": 60, "unita": "€", "data": "2026-12-05"},
    {"categoria": "spese", "descrizione": "cena", "valore": 40, "unita": "€", "data": "12/12/2026"},
    {"categoria": "allenamenti", "descrizione": "corsa", "valore": 5, "unita": "km"}]})
chk("registra piu' voci insieme (anche «45,50» e date italiane)", r.startswith("Registrato") and "supermercato" in r, r)
voci = registro.tutte("anna.prova")
chk("5 voci, in ordine di data", len(voci) == 5 and [v["data"] for v in voci] == sorted(v["data"] for v in voci), voci)
chk("categoria uniformata", {v["categoria"] for v in voci} == {"spese", "allenamenti"})

r = chiama("leggi_registro", {"categoria": "spese"})
chk("totale spese", "totale 175,50 €" in r, r)
chk("per mese e confronto", "2026-11 75,50 €" in r and "2026-12 100 €" in r and "+32,45%" in r, r)
r = chiama("leggi_registro", {"categoria": "spese", "da": "2026-12-01", "a": "2026-12-31"})
chk("filtro per date", "totale 100 €" in r and "supermercato" not in r, r)
chk("filtro per parola", "totale 90 €" in chiama("leggi_registro", {"cerca": "benzina"}))
chk("un altro utente non vede niente", "vuoto" in chiama("leggi_registro", {}, utente="bruno.prova"))

cena = [v["id"] for v in voci if v["descrizione"] == "cena"][0]
chk("elimina per id", chiama("elimina_dal_registro", {"ids": [cena]}) == "Voci eliminate: 1." and len(registro.tutte("anna.prova")) == 4)
chk("id sbagliato: niente", chiama("elimina_dal_registro", {"ids": ["xxxx"]}).startswith("Nessuna"))
chk("categoria intera", chiama("elimina_dal_registro", {"categoria_intera": "allenamenti"}) == "Voci eliminate: 1.")
chk("errori chiari", chiama("registra_nel_registro", {"voci": [{"descrizione": "x", "valore": 3}]}).startswith("Non registrato")
    and chiama("registra_nel_registro", {"voci": [{"categoria": "spese", "data": "31/02/2026"}]}).startswith("Non registrato"))
chk("non sta nelle preferenze lette a ogni messaggio", not any("reg" in k for k in preferenze.interni("anna.prova")))
chk("strumenti offerti a Jack", {"registra_nel_registro", "leggi_registro", "elimina_dal_registro"}
    <= {t["function"]["name"] for t in ai_router.TOOLS})

from fastapi.testclient import TestClient
from app import main, users
users.registra("anna.prova", "anna@example.com", "password123", confermata=True)
c = TestClient(main.app)
c.post("/login", data={"username": "anna.prova", "password": "password123"})
dati = c.get("/api/esporta").json()
chk("nei dati esportati", len(dati.get("registro", [])) == 3, dati.get("registro"))
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
