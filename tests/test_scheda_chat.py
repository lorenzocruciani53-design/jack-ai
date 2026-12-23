"""La scheda di una chat (app/scheda_chat.py): i fatti senza AI, il racconto di un modello gratuito (qui finto) salvato e
riusato da ogni dispositivo, niente scritto nella chat, PIN e chat degli altri rispettati, tetto del giorno."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import json
from fastapi.testclient import TestClient
from app import ai_router, diretta, lavori, main, scheda_chat as sc, storage, users
from app.web_comune import _IN_CORSO

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

BUONA = {"in_breve": "Il preventivo è pronto: 1.200 €.", "fatto": [{"cosa": "**Ho scritto** il preventivo", "dettaglio": "1.200 €"}, "Ho cercato i prezzi", 7, {"cosa": ""}], "serve": ["Scegli la data.", 3], "dopo": "Lo mando."}
chiamate, risposta = [], [json.dumps(BUONA)]
async def finto(messaggi, riservata=False):
    chiamate.append((messaggi, riservata))
    return risposta[0]
ai_router.chiamata_di_servizio = finto

for n in ("lia", "ugo"):
    users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)

def chat(*coppie, extra=None, riempi=60):
    c = storage.crea_conversazione("lia")["id"]
    for u, j in coppie:
        storage.salva_messaggio(c, "user", u)
        if j is not None:
            storage.salva_messaggio(c, "assistant", j + "\n\n" + "Dettagli del lavoro. " * riempi if riempi else j, extra=extra)
    return c

# --- testo e domande
chk("nomi di file e codice puliti", sc._liscio("## Ho **scritto** `mio_file.py`\n```py\nx=1\n```\n- [sito](https://a.it) _bene_") == "Ho scritto mio_file.py sito bene", sc._liscio("## Ho **scritto** `mio_file.py`\n```py\nx=1\n```\n- [sito](https://a.it) _bene_"))
chk("la domanda finale", sc._domanda("Fatto.\n\nEcco qui. Vuoi che lo mandi a Mario?") == "Vuoi che lo mandi a Mario?")
chk("una domanda a meta' non conta", sc._domanda("Vuoi il blu? Ho scelto il blu.") == "")
chk("la scelta coi pulsanti", sc._domanda("Eccoli.\n```scelta: Quale colore?\n- Blu\n- Rosso\n```") == "Quale colore?")
chk("i suggerimenti non sono una domanda per la persona", sc._domanda("Ecco il testo.\n```suggerimenti\nLo traduci?\n```") == "")
for rotta in ("", "non lo so", "{rotto", "[1]", '{"in_breve": ""}', '{"in_breve": ["x"], "dopo": "y"}'):
    chk(f"racconto non usabile: {rotta!r}", sc._racconto(rotta) is None)
buono = sc._racconto("<think>{no}</think>Ecco: ```json\n" + json.dumps(BUONA) + "\n```")
chk("racconto pulito campo per campo", buono and buono["fatto"] == [{"cosa": "Ho scritto il preventivo", "dettaglio": "1.200 €"}, {"cosa": "Ho cercato i prezzi", "dettaglio": ""}] and buono["serve"] == ["Scegli la data."], buono)

with TestClient(main.app) as c:
    c.post("/login", data={"username": "lia", "password": "segreta123"})
    ric = {"ricevute": [{"testo": "Mail mandata a Verdolini", "visto": True}, {"testo": "Messaggio scritto", "visto": False}]}
    conv = chat(("Fammi il preventivo", "Eccolo."), extra=ric)
    prima = (c.get(f"/api/conversations/{conv}/messages").json(), [x for x in c.get("/api/conversations").json()["conversations"] if x["id"] == conv])
    d = c.get(f"/api/conversations/{conv}/scheda").json()
    chk("i fatti arrivano senza AI", d["chiesto"] == "Fammi il preventivo" and d["manca"] and d["racconto"] is None and not chiamate, d)
    chk("le azioni vere, con ✓ e !", {a["testo"]: a["visto"] for a in d["azioni"]} == {"Mail mandata a Verdolini": True, "Messaggio scritto": False}, d)
    r = c.post(f"/api/conversations/{conv}/scheda", json={"lingua": "it"}).json()["racconto"]
    chk("il racconto arriva", r["in_breve"] == BUONA["in_breve"] and len(chiamate) == 1, r)
    d = c.get(f"/api/conversations/{conv}/scheda").json()
    chk("riaperta (altro dispositivo): gia' pronta", d["racconto"] == r and not d["manca"])
    c.post(f"/api/conversations/{conv}/scheda", json={"lingua": "it"})
    chk("e non si richiede all'AI", len(chiamate) == 1)
    dopo = (c.get(f"/api/conversations/{conv}/messages").json(), [x for x in c.get("/api/conversations").json()["conversations"] if x["id"] == conv])
    chk("la chat e l'elenco non cambiano di una virgola", prima == dopo and "scheda" not in json.dumps(dopo))
    chk("le ricevute restano", storage.leggi_extra(conv, 1).get("ricevute") == ric["ricevute"])
    chk("altra lingua: si rifa'", c.get(f"/api/conversations/{conv}/scheda?lingua=en").json()["manca"])
    c.post(f"/api/conversations/{conv}/scheda", json={"lingua": "en"})
    chk("e si chiede in quella lingua", "in inglese" in chiamate[-1][0][-1]["content"])
    chk("lingua inventata: italiano, nessun errore", c.post(f"/api/conversations/{conv}/scheda", json={"lingua": ["x"]}).status_code == 200)
    storage.salva_messaggio(conv, "user", "Cambia il prezzo")
    d = c.get(f"/api/conversations/{conv}/scheda").json()
    chk("messaggio nuovo: il racconto vecchio non si mostra", d["racconto"] is None and d["stato"] == "ferma" and len(d["fatto_prima"]) == 2, d)

    _IN_CORSO.setdefault("lia", {})[conv] = 1.0
    d = c.get(f"/api/conversations/{conv}/scheda").json()
    n = len(chiamate)
    p = c.post(f"/api/conversations/{conv}/scheda", json={}).json()
    chk("mentre Jack lavora: lo dice e non chiede il racconto", d["stato"] == "lavora" and not d["manca"] and p["racconto"] is None and len(chiamate) == n, d)
    diretta.inizio("lia", conv, "Cambia il prezzo")
    for tipo, dato in (("stato", "Cerco sul web…"), ("testo", "Ecco il **nuovo** "), ("testo", "prezzo")):
        diretta.pezzo("lia", conv, tipo, dato)
    v = c.get(f"/api/conversations/{conv}/scheda?vivo=1").json()["vivo"]
    chk("dal vivo: passaggi e testo che sta scrivendo", v["passi"] == ["Cerco sul web…"] and v["scrive"] == "Ecco il nuovo prezzo" and v["secondi"] > 0, v)
    storage.aggiorna_conversazione("lia", conv, {"locked": True})
    chk("dal vivo col PIN chiuso: non si legge", c.get(f"/api/conversations/{conv}/scheda?vivo=1").status_code == 423)
    storage.aggiorna_conversazione("lia", conv, {"locked": False})
    diretta.fine("lia", conv)
    _IN_CORSO["lia"].clear()
    chk("finito: il vivo si spegne", c.get(f"/api/conversations/{conv}/scheda?vivo=1").json() == {"vivo": None})
    lavori._LAVORI["z"] = {"id": "z", "username": "lia", "titolo": "Ricerca", "stato": "in_corso", "conv_id": conv, "inizio": 1.0, "passi": ["Leggo"],
                           "parti": [{"titolo": "Prezzi", "stato": "fatto"}, {"titolo": "Negozi", "stato": "in_corso"}]}
    d = c.get(f"/api/conversations/{conv}/scheda").json()
    chk("lavoro lungo in sottofondo: Jack sta lavorando, con le parti", d["stato"] == "lavora" and d["vivo"]["lavori"][0]["parti"][1]["titolo"] == "Negozi" and not d["manca"], d)
    del lavori._LAVORI["z"]

    corta = chat(("Ciao", "Ciao! Come va?"), riempi=0)
    d = c.get(f"/api/conversations/{corta}/scheda").json()
    chk("chat corta: bastano i fatti", not d["manca"] and d["stato"] == "aspetta" and d["domanda"] == "Come va?", d)
    vuota = c.get(f"/api/conversations/{chat()}/scheda").json()
    chk("chat vuota", vuota["stato"] == "vuota" and not vuota["manca"], vuota)

    riserv = chat(("Leggi la posta", "Fatto."), extra={"riservato": True})
    c.post(f"/api/conversations/{riserv}/scheda", json={})
    chk("dati riservati: solo servizi che non addestrano", chiamate[-1][1] is True)

    risposta[0] = ""
    guasta = chat(("Domanda", "Risposta."))
    chk("AI ferma: niente errore, restano i fatti", c.post(f"/api/conversations/{guasta}/scheda", json={}).json() == {"racconto": None})
    risposta[0] = json.dumps(BUONA)
    sc._USATI["lia"][1] = sc.AL_GIORNO
    n = len(chiamate)
    chk("tetto del giorno: niente richieste in piu'", c.post(f"/api/conversations/{guasta}/scheda", json={}).json() == {"racconto": None} and len(chiamate) == n)
    sc._USATI.clear()

    lunga = chat(*[(f"Domanda {i} " + "x" * 300, "Risposta. " + "y" * 3000) for i in range(30)])
    m = sc._materiale(storage.messaggi_per_ai(lunga))
    chk("chat lunga: dentro il limite, con l'inizio e la fine", len(m) < sc.INGRESSO + 6000 and "Domanda 0" in m and "Domanda 29" in m, len(m))

    storage.aggiorna_conversazione("lia", conv, {"locked": True})
    chk("chat col PIN chiuso: non si legge", c.get(f"/api/conversations/{conv}/scheda").status_code == 423 and c.post(f"/api/conversations/{conv}/scheda", json={}).status_code == 423)
with TestClient(main.app) as c:
    chk("senza accesso: 401", c.get(f"/api/conversations/{corta}/scheda").status_code == 401)
    c.post("/login", data={"username": "ugo", "password": "segreta123"})
    _IN_CORSO.setdefault("lia", {})[corta] = 1.0
    chk("la chat di un altro mentre Jack ci lavora: niente dal vivo", c.get(f"/api/conversations/{corta}/scheda?vivo=1").json() == {"vivo": None})
    _IN_CORSO["lia"].clear()
    chk("la chat di un altro: 404", c.get(f"/api/conversations/{corta}/scheda").status_code == 404 and c.post(f"/api/conversations/{corta}/scheda", json={}).status_code == 404)

js = (RADICE / "static" / "riassunto.js").read_text(encoding="utf-8")
chk("la scheda non scrive mai HTML preso dalla chat", "innerHTML" not in js)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
