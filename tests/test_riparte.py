"""Il limite finito e i messaggi in attesa (app/riparte.py, rotte_chat.py): a limite finito ci si ferma con qualunque piano; «Rispondimi
appena riparte» tiene il messaggio nella chat e Jack risponde da solo; lo stesso quando le AI sono tutte piene; di notte nessuna
notifica; chi ha credito ordina un lavoro anche a limite finito; saluti e primo «Rigenera» non contano. Niente servizi veri."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", MISTRAL_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="",
                  RESEND_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", AMMINISTRATORI="", PIANI_ASSEGNATI="pia:plus")
import time
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app import ai_router, config, credito, crediti, diretta, main, piani, preferenze, promemoria, push, riparte, rotte_chat, storage, titolo_chat, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


for nome in ("nino", "pia", "cora", "zoe"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome in ("nino", "cora", "zoe"):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))
SPOSTA = [0.0]  # quanto e' andato avanti l'orologio dei limiti
crediti._ora = lambda: time.time() + SPOSTA[0]


def finisci(nome):
    piano = crediti._piano(nome)

    def fai(d):
        s = crediti._stato(d, piano)
        s.update(giorno_usati=50) if piano == "gratis" else s.update(batteria_usata=float(crediti.CREDITI[piano]["batteria"]), batteria_fine=crediti._ora() + 3600)
        d["_crediti"] = s
    preferenze.aggiorna_interni(nome, fai)


def usati(nome):
    return int((preferenze.interni(nome).get("_crediti") or {}).get("giorno_usati") or 0)


detto, AI = [], {"errore": None}


async def jack_finto(storia, messaggio, **k):
    detto.append((k.get("username"), messaggio, ai_router._RITARDO.get()))
    if AI["errore"]:
        raise ai_router.AIRouterError(AI["errore"])
    return {"reply": f"Rispondo a: {messaggio}"}


async def titolo_finto(messaggi, attuale="", riservata=False):
    return "Un titolo"

ai_router.chat_completion, titolo_chat.genera = jack_finto, titolo_finto
notifiche = []
push.manda = lambda u, titolo, corpo, url="/", extra=None: notifiche.append((u, corpo, url)) or 1


def entra(nome):
    c = TestClient(main.app)
    assert c.post("/login", data={"username": nome, "password": "password-123"}).status_code == 200
    return c


def righe(nome):
    return [p for p in promemoria.elenca(nome, anche_di_jack=True) if promemoria.di_jack(p)]


def quando(p):
    return datetime.fromisoformat(p["quando"]).timestamp()


def scatta(nome):
    """Il giro del minuto: prende la riga (la sposta di dieci minuti, come promemoria.completa) e la esegue col codice vero di main.py."""
    p = righe(nome)[0]
    assert promemoria.completa(p)
    asyncio.run(main._esegui_attivita(p))


# ------------------------------------------------------------------ 1. ci si ferma, e non resta una chat vuota
nino = entra("nino")
finisci("nino")
for aspetta in ("", "pieno"):
    r = nino.post("/api/chat", data={"message": "che tempo fa domani?", "aspetta": aspetta})
    d = r.json()
    ver(r.status_code == 429 and d["crediti_finiti"] and d["quale"] == "giorno" and d["riparte_ts"] == int(crediti._mezzanotte().timestamp()),
        f"limite finito (aspetta «{aspetta}»): ci si ferma, con quando riparte", d)
ver(storage.elenca_conversazioni("nino") == [] and not detto, "niente chat vuote, e nessuna AI chiamata")
pia = entra("pia")
finisci("pia")
r = pia.post("/api/chat", data={"message": "e con Plus?"})
ver(r.status_code == 429 and r.json()["quale"] == "ore" and "semplic" not in r.text, "anche con Plus: niente risposte piu' semplici", r.text)

# ------------------------------------------------------------------ 2. «Rispondimi appena riparte»
r = nino.post("/api/chat", data={"message": "che tempo fa domani?", "aspetta": "limite"})
d = r.json()
conv = d["conversation_id"]
ver(r.status_code == 200 and d["in_attesa"] == {"perche": "limite", "ts": int(crediti._mezzanotte().timestamp())} and "reply" not in d, "resta in attesa", d)
m = nino.get(f"/api/conversations/{conv}/messages").json()
m = m if isinstance(m, list) else m.get("messages") or m.get("messaggi")
ver(len(m) == 1 and m[0]["content"] == "che tempo fa domani?" and m[0]["extra"]["attesa"]["perche"] == "limite", "il messaggio e' nella chat, e la pagina sa che aspetta", m)
ver(storage.ottieni_conversazione("nino", conv)["title"] == "che tempo fa domani?", "la chat ha gia' un nome", storage.ottieni_conversazione("nino", conv))
q = righe("nino")
ver(len(q) == 1 and 0 < quando(q[0]) - d["in_attesa"]["ts"] <= riparte.SPARSE + 1, "in coda per quando riparte, non tutti nello stesso secondo", q)
ver(promemoria.elenca("nino") == [], "e non si vede tra i suoi promemoria")
ver(usati("nino") == 50, "non e' costato niente")

# --- «Annulla»: torna nella casella
ver(pia.post("/api/chat/annulla-attesa", json={"conv_id": conv}).status_code == 404, "un altro non puo' toccarlo")
d = nino.post("/api/chat/annulla-attesa", json={"conv_id": conv}).json()
ver(d == {"tolto": True, "testo": "che tempo fa domani?", "allegati": [], "chat_tolta": True} and righe("nino") == [] and storage.elenca_conversazioni("nino") == [],
    "Annulla: il testo torna, la coda e la chat nata per lui spariscono", d)

# --- arriva il momento: Jack risponde da solo
conv = nino.post("/api/chat", data={"message": "che tempo fa domani?", "aspetta": "limite"}).json()["conversation_id"]
scatta("nino")
q = righe("nino")
ver(len(q) == 1 and not detto and riparte.in_attesa(storage.tutti_messaggi(conv)), "se il limite non e' ancora ripartito si rimette in coda", q)
SPOSTA[0] = 24 * 3600  # e' passata la mezzanotte
riparte._notte = lambda adesso: False
scatta("nino")
m = storage.tutti_messaggi(conv)
ver([x["role"] for x in m] == ["user", "assistant"] and m[1]["content"] == "Rispondo a: che tempo fa domani?" and not (m[0].get("extra") or {}).get("attesa"),
    "ripartito il limite Jack risponde da solo, come se glielo avesse scritto adesso", m)
ver(righe("nino") == [] and usati("nino") == 1, "la coda e' vuota, e la risposta conta nell'uso nuovo", righe("nino"), usati("nino"))
ver(notifiche == [("nino", "Jack ha risposto", f"/chat?c={conv}")], "arriva la notifica, senza il testo", notifiche)
ver(storage.ottieni_conversazione("nino", conv)["title"] == "Un titolo", "e il titolo vero")

# --- di notte la notifica aspetta le 8
notifiche.clear()
riparte._notte = lambda adesso: True
SPOSTA[0] = 0
finisci("nino")
conv2 = nino.post("/api/chat", data={"message": "e dopodomani?", "aspetta": "limite", "conversation_id": conv}).json()["conversation_id"]
SPOSTA[0] = 24 * 3600
scatta("nino")
q = righe("nino")
ora = datetime.fromtimestamp(quando(q[0]), promemoria.fuso_di("nino")) if q else None
ver(conv2 == conv and not notifiche and len(q) == 1 and ora.hour == 8 and len(storage.tutti_messaggi(conv)) == 4, "di notte: risposto, ma la notifica aspetta le 8", q)
scatta("nino")
ver(notifiche == [("nino", "Jack ha risposto", f"/chat?c={conv}")] and righe("nino") == [], "alle 8 arriva", notifiche)
riparte._notte = lambda adesso: False

# --- la chat e' andata avanti: la riga si butta e non succede niente
SPOSTA[0] = 0
finisci("nino")
nino.post("/api/chat", data={"message": "questa la lascio", "aspetta": "limite", "conversation_id": conv})
storage.salva_messaggio(conv, "assistant", "qualcos'altro")
detto.clear()
scatta("nino")
ver(righe("nino") == [] and not detto, "la chat e' andata avanti: niente risposta doppia")

# --- quanti ne aspettano
for i in range(riparte.MASSIMO):
    assert nino.post("/api/chat", data={"message": f"numero {i}", "aspetta": "limite"}).status_code == 200
prima = len(storage.elenca_conversazioni("nino"))
r = nino.post("/api/chat", data={"message": "uno di troppo", "aspetta": "limite"})
ver(r.status_code == 429 and "crediti_finiti" not in r.json() and len(storage.elenca_conversazioni("nino")) == prima, "piu' di cinque in attesa no, e non resta una chat vuota", r.text)

# --- il limite e' ripartito con la chat davanti (o ha cambiato piano): la pagina lo chiede subito
c1 = storage.elenca_conversazioni("nino")[0]["id"]
ver(nino.post("/api/chat/riparti", json={"conv_id": c1}).json() == {"ok": False}, "limite ancora finito: niente")
SPOSTA[0] = 24 * 3600


async def subito():
    fatto = await riparte.adesso("nino", c1)
    for _ in range(1000):  # la risposta, e poi la riga tolta dalla coda: su un PC occupato ci mette
        await asyncio.sleep(0.02)
        if (storage.tutti_messaggi(c1) or [{"role": ""}])[-1]["role"] == "assistant" and len(righe("nino")) < riparte.MASSIMO:   # mentre la riscrive, per un attimo la chat e' vuota (2/1/2027, su Windows)
            return fatto
ver(asyncio.run(subito()) is True and len(righe("nino")) == riparte.MASSIMO - 1, "ripartito: risponde subito, senza aspettare il giro del minuto", righe("nino"))
SPOSTA[0] = 0

# ------------------------------------------------------------------ 3. le AI sono tutte piene
zoe = entra("zoe")
notifiche.clear(); detto.clear()
AI["errore"] = ai_router.MESSAGGIO_TUTTI_PIENI
r = zoe.post("/api/chat", data={"message": "spiegami le maree"})
ver(r.status_code == 502 and r.json()["salvato"], "una pagina di prima, che non sa aspettare: l'errore di sempre", r.text)
r = zoe.post("/api/chat", data={"message": "spiegami le eclissi", "aspetta": "pieno"})
d = r.json()
conv = d["conversation_id"]
ver(r.status_code == 200 and d["in_attesa"]["perche"] == "pieno" and 20 <= d["in_attesa"]["ts"] - time.time() <= 61 and usati("zoe") == 0,
    "tutte piene: niente errore, Jack riprova da solo tra un minuto, e non costa niente", d, usati("zoe"))
for n in (1, 2):
    scatta("zoe")
q = righe("zoe")
ver(len(q) == 1 and "|3]" in q[0]["testo"] and quando(q[0]) - time.time() > 200 and usati("zoe") == 0, "ancora piene: riprova sempre piu' di rado", q)
ver(len(storage.tutti_messaggi(conv)) == 1, "e la chat non si riempie di errori")
AI["errore"] = None
scatta("zoe")
ver(storage.tutti_messaggi(conv)[-1]["content"] == "Rispondo a: spiegami le eclissi" and usati("zoe") == 1 and notifiche, "appena c'e' posto risponde", notifiche)
notifiche.clear()
AI["errore"] = ai_router.MESSAGGIO_TUTTI_PIENI
conv = zoe.post("/api/chat", data={"message": "e le comete?", "aspetta": "pieno"}).json()["conversation_id"]
AI["errore"] = None
vera_guarda, diretta.guarda = diretta.guarda, lambda u: True
scatta("zoe")
ver(storage.tutti_messaggi(conv)[-1]["role"] == "assistant" and not notifiche, "con Jack ancora davanti la risposta la vede arrivare: nessuna notifica", notifiche)
diretta.guarda = vera_guarda
AI["errore"] = ai_router.MESSAGGIO_TUTTI_PIENI
conv = zoe.post("/api/chat", data={"message": "e le stelle?", "aspetta": "pieno"}).json()["conversation_id"]
p = righe("zoe")[0]
promemoria.crea_di_jack("zoe", f"[aspetta:{conv}|{riparte.PROVE}]", time.time())
promemoria.elimina("zoe", p["id"])
scatta("zoe")
m = storage.tutti_messaggi(conv)
ver(righe("zoe") == [] and len(m) == 2 and m[1]["content"].startswith("_Non sono riuscito a rispondere") and not m[0]["extra"]["attesa"], "dopo ore si arrende, e lo dice", m)
AI["errore"] = "Jack non è ancora pronto a rispondere: manca la configurazione."
ver(zoe.post("/api/chat", data={"message": "ehi, ci sei per davvero?", "aspetta": "pieno"}).status_code == 502, "senza nessuna AI configurata non si promette niente")
AI["errore"] = None
r = zoe.post("/api/chat", data={"message": "a voce", "aspetta": "limite", "vocale": "1"})
finisci("zoe")
ver(zoe.post("/api/chat", data={"message": "a voce", "aspetta": "limite", "vocale": "1"}).status_code == 429, "a voce non si aspetta: si dice")

# --- un allegato resta col suo messaggio
detto.clear()
r = zoe.post("/api/chat", data={"message": "riassumi", "aspetta": "limite"}, files={"file": ("nota.txt", "La cena è alle nove.".encode(), "text/plain")})
conv = r.json()["conversation_id"]
attesa = riparte.in_attesa(storage.tutti_messaggi(conv))
ver(r.status_code == 200 and attesa["testo"] == "riassumi" and [a["nome"] for a in attesa["allegati"]] == ["nota.txt"], "il file resta col messaggio", attesa)
SPOSTA[0] = 24 * 3600
scatta("zoe")
m = storage.tutti_messaggi(conv)
ver(len(m) == 2 and "nota.txt" in m[0]["content"] and "La cena è alle nove." in detto[-1][1], "e quando risponde lo legge", m, detto[-1:])
SPOSTA[0] = 0

# --- la nota per l'AI: il messaggio e' di ore fa
ver(all(not x[2] for x in detto), "risposto subito: nessuna nota", detto)
ai_router._RITARDO.set("")
ai_router.nota_del_ritardo(time.time() - 6 * 3600)
ver("6 ore fa" in ai_router._RITARDO.get() and "che l'hai fatta" not in ai_router._RITARDO.get(), "scritto sei ore fa: l'AI lo sa", ai_router._RITARDO.get())
ai_router._RITARDO.set("")

# ------------------------------------------------------------------ 4. i messaggi che non contano
nuovo = "nina"
users.registra(nuovo, "nina@esempio.it", "password-123", confermata=True)
nina = entra(nuovo)
conv = nina.post("/api/chat", data={"message": "Ciao Jack!"}).json()["conversation_id"]
ver(usati(nuovo) == 0, "un saluto non conta", usati(nuovo))
nina.post("/api/chat", data={"message": "Ciao, spiegami la fotosintesi", "conversation_id": conv})
ver(usati(nuovo) == 1, "un saluto con una domanda si'", usati(nuovo))
rigenera = {"message": "Ciao, spiegami la fotosintesi", "conversation_id": conv, "tronca_da": "2", "tronca_testo": "Ciao, spiegami la fotosintesi"}
nina.post("/api/chat", data=rigenera)
ver(usati(nuovo) == 1, "il primo «Rigenera» non conta", usati(nuovo))
nina.post("/api/chat", data=rigenera)
ver(usati(nuovo) == 2, "il secondo della stessa risposta si'", usati(nuovo))
nina.post("/api/chat", data={**rigenera, "message": "Spiegami la respirazione"})
ver(usati(nuovo) == 3, "una domanda cambiata non e' un «Rigenera»", usati(nuovo))

# ------------------------------------------------------------------ 5. chi ha credito ordina sempre un lavoro
cora = entra("cora")
finisci("cora")
detto.clear()
fatti = []


async def lavoro_finto(chiesto, history, username, conv_id, prefs):
    fatti.append(chiesto)
    return {"reply": "Ecco tre bozze, gratis.", "media": []} if "sito" in chiesto else None

ai_router._un_lavoro = lavoro_finto
r = cora.post("/api/chat", data={"message": "Fammi il sito della trattoria", "aspetta": "limite"})
ver("in_attesa" in r.json() and not fatti, "senza prezzi e senza credito vale il limite", r.text)
SALDO = {"come": "paga", "prezzo": 1490, "saldo": 400}
credito.offerta = lambda u, tipo: dict(SALDO)
r = cora.post("/api/chat", data={"message": "Fammi il sito della trattoria"})
ver(r.status_code == 429 and not fatti, "col credito che non basta vale il limite", r.text)
SALDO["saldo"] = 2000
prima = usati("cora")
r = cora.post("/api/chat", data={"message": "Fammi il sito della trattoria"})
ver(r.status_code == 200 and r.json()["reply"].startswith("Ecco tre bozze") and usati("cora") == prima and not detto, "col credito che basta si ordina anche a limite finito, senza chiacchiere", r.text)
r = cora.post("/api/chat", data={"message": "Che ore sono?", "conversation_id": r.json()["conversation_id"]})
ver(r.status_code == 429 and not detto, "il resto aspetta che il limite riparta", r.text)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
