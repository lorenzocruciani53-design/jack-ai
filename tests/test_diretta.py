"""Jack in diretta su tutti i dispositivi (app/diretta.py, static/diretta.js): scrivi dal telefono e sul PC, con Jack
aperto, compaiono subito il messaggio e la risposta mentre arriva (22/12: «vado sul PC e non vedo il messaggio, e non
mi risponde finche' non aggiorno la pagina»).

Un Jack vero in un thread (uvicorn), database in memoria, modello finto che scrive a pezzi: niente AI, niente Supabase.
Due «pagine» ascoltano /api/diretta: quella che scrive (A) e un altro dispositivo (B)."""
import os
import pathlib
import sys

# Tutti i nomi del .env vuoti (sul PC di Lorenzo ci sono le chiavi vere), poi anche quelli che potrebbero arrivare dopo.
_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="",
                  JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import asyncio  # noqa: E402
import json  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import ai_router, auth, config, diretta, storage, users, web_comune  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


PEZZI = ["Ciao ", "dal ", "PC ", "e dal ", "telefono!"]
PANNELLO: list[tuple[str, str]] = []  # quello che succede nel pannello di Jack Code mentre Jack risponde
LENTO = {"pausa": 0.05}


async def modello_finto(messages, model, tools=None, **k):
    """Scrive la risposta a pezzi, come un modello vero in streaming."""
    ultimo = str(messages[-1].get("content") or "")
    if "Titolo" in str(messages[0].get("content") or "")[:400] or "titolo" in ultimo[:200].lower():
        return {"choices": [{"message": {"content": "Chat di prova"}}]}
    for i, p in enumerate(PEZZI):
        ai_router._evento("testo", p)
        await asyncio.sleep(LENTO["pausa"])
        if i == len(PEZZI) - 2:
            for tipo, dato in PANNELLO:
                ai_router._evento(tipo, dato)
    return {"choices": [{"message": {"content": "".join(PEZZI)}}]}


ai_router._chiama_con_riserve = modello_finto
U = "prova_diretta"
users.registra(U, "prova_diretta@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(sito, host="127.0.0.1", port=PORTA, log_level="warning", access_log=False))
threading.Thread(target=server.run, daemon=True).start()
B = f"http://127.0.0.1:{PORTA}"
for _ in range(200):
    try:
        if httpx.get(B + "/salute", timeout=1).status_code < 500:
            break
    except httpx.HTTPError:
        time.sleep(0.05)
cookie = {auth.COOKIE_NAME: auth.create_session_token(U)}


class Ascolto:
    """Una pagina con Jack aperto: tiene /api/diretta e raccoglie gli eventi."""

    def __init__(self, pagina: str):
        self.eventi: list[dict] = []
        self.pronto = threading.Event()
        self.basta = False
        threading.Thread(target=self._gira, args=(pagina,), daemon=True).start()
        self.pronto.wait(10)

    def _gira(self, pagina):
        with httpx.Client(base_url=B, cookies=cookie, timeout=httpx.Timeout(30, read=None)) as c:
            with c.stream("GET", f"/api/diretta?pagina={pagina}") as r:
                self.tipo = r.headers.get("content-type", "")
                for riga in r.iter_lines():
                    if self.basta:
                        return
                    if riga.startswith("data:"):
                        e = json.loads(riga[5:])
                        self.eventi.append(e)
                        if e["t"] == "pronto":
                            self.pronto.set()

    def tipi(self, chat=None):
        return [e["t"] for e in self.eventi if chat is None or e.get("c") == chat]

    def aspetta(self, tipo, chat=None, secondi=10, dopo=0):
        """True appena arriva un evento di quel tipo (tra quelli dal numero «dopo» in poi)."""
        fine = time.time() + secondi
        while time.time() < fine:
            if any(e["t"] == tipo and (chat is None or e.get("c") == chat) for e in self.eventi[dopo:]):
                return True
            time.sleep(0.02)
        return False


c = httpx.Client(base_url=B, cookies=cookie, timeout=30)


def invia(testo, conv="", pagina="A", **extra):
    eventi = []
    with c.stream("POST", "/api/chat", data={"message": testo, "conversation_id": conv, "stream": "1",
                                              "pagina": pagina, **extra}) as r:
        for riga in r.iter_lines():
            if riga.startswith("data:"):
                eventi.append(json.loads(riga[5:]))
    return eventi


# ---------------------------------------------------------------- un messaggio dal telefono, il PC lo vede scrivere
a, b = Ascolto("A"), Ascolto("B")
chk("la connessione e' un flusso di eventi e comincia con «pronto»",
    b.tipo.startswith("text/event-stream") and b.eventi[0] == {"t": "pronto", "in_corso": [], "attese": [], "finite": []}, (b.tipo, b.eventi[:1]))
ev = invia("Ciao Jack, chat di prova")
fine = ev[-1]["d"]
chk("l'invio risponde come sempre", fine["status"] == 200 and fine["corpo"]["reply"] == "".join(PEZZI), fine)
conv = fine["corpo"]["conversation_id"]
chk("B riceve la fine", b.aspetta("fine", conv))
tb = b.tipi(conv)
chk("B (l'altro dispositivo): inizio, i pezzi, fine, in quest'ordine",
    tb[0] == "inizio" and tb[-1] == "fine" and tb.count("testo") == len(PEZZI), tb)
inizio = next(e for e in b.eventi if e["t"] == "inizio")
chk("l'inizio porta il messaggio scritto", inizio.get("u") == "Ciao Jack, chat di prova" and "da" not in inizio, inizio)
pezzi = [e for e in b.eventi if e["t"] == "testo" and e["c"] == conv]
chk("i pezzi sono numerati in ordine e ricompongono la risposta",
    [e["n"] for e in pezzi] == list(range(len(PEZZI))) and "".join(e["d"] for e in pezzi) == "".join(PEZZI), pezzi)
a.aspetta("fine", conv)
chk("A (la pagina che ha scritto) non riceve due volte il testo: solo che ci lavora e la fine", a.tipi(conv) == ["lavora", "fine"], a.tipi(conv))
chk("la chat nuova fa aggiornare l'elenco (titolo arrivato)", b.aspetta("elenco") or "fine" in tb)

# ---------------------------------------------------------------- il segno nel menu: finita, finche' non la si guarda
chk("finita e non ancora guardata", diretta.finite(U) == [conv] and next(e for e in b.eventi if e["t"] == "fine").get("nuova") is True, diretta.finite(U))
chk("un altro non la puo' segnare", diretta.vista("un-altro", conv) is False and diretta.finite(U) == [conv])
chk("guardata da un dispositivo: via dappertutto", c.post("/api/chat/vista", json={"c": conv}).json() == {"ok": True} and b.aspetta("vista", conv) and diretta.finite(U) == [])
chk("due volte non fa niente", c.post("/api/chat/vista", json={"c": conv}).json() == {"ok": False})
for i in range(diretta.MAX_FINITE + 5):
    diretta.inizio("tante", f"x{i}", "", privata=True); diretta.fine("tante", f"x{i}")
chk("non crescono senza fine", len(diretta.finite("tante")) == diretta.MAX_FINITE)

# ---------------------------------------------------------------- aperta a meta' risposta: si vede gia' il testo
LENTO["pausa"] = 0.4
risultato, n_seconda = {}, len(a.eventi)
t = threading.Thread(target=lambda: risultato.setdefault("ev", invia("seconda domanda", conv)))
t.start()
istantanea = {}
for _ in range(100):
    s = c.get(f"/api/chat/in-corso?conv={conv}").json()
    if s.get("in_corso") and s.get("n", 0) >= 2:
        istantanea = s
        break
    time.sleep(0.05)
chk("a meta' risposta: messaggio, testo gia' scritto e numero dei pezzi",
    istantanea.get("testo") == "seconda domanda" and istantanea.get("parziale", "").startswith("Ciao dal")
    and istantanea.get("n") >= 2 and istantanea.get("g") == 0 and "privata" not in istantanea, istantanea)
t.join(30)
a.aspetta("fine", conv, 10, n_seconda)   # ad A arriva un attimo dopo: senza aspettarla qui, sotto passava per la fine della terza (GitHub, 28/12/2026)
LENTO["pausa"] = 0.05
chk("finita: non e' piu' in corso", c.get(f"/api/chat/in-corso?conv={conv}").json() == {"in_corso": False, "testo": ""})
chk("dopo la fine niente risposte appese in memoria", (U, conv) not in diretta._RISPOSTE)

# ---------------------------------------------------------------- la pagina che scrive perde la connessione
LENTO["pausa"] = 0.3
n_prima = len(a.eventi)
with c.stream("POST", "/api/chat", data={"message": "terza", "conversation_id": conv, "stream": "1", "pagina": "A"}) as r:
    for riga in r.iter_lines():
        if riga.startswith("data:") and json.loads(riga[5:])["t"] == "testo":
            break  # app chiusa a meta' risposta
chk("A, staccata a meta', riceve il resto della risposta in diretta", a.aspetta("fine", conv, 15, n_prima)
    and "testo" in [e["t"] for e in a.eventi[n_prima:]], [e["t"] for e in a.eventi[n_prima:]])
LENTO["pausa"] = 0.05
time.sleep(0.3)
m = c.get(f"/api/conversations/{conv}/messages").json()["messages"]
chk("la risposta e' salvata lo stesso", len(m) == 6 and m[-1]["content"] == "".join(PEZZI), [x["content"] for x in m])

# ---------------------------------------------------------------- il pannello di Jack Code: file cambiati, pagine e sezioni da aprire
PANNELLO[:] = [("file-pc", '{"percorso": "index.html"}'), ("comando-pc", '{"cambiati": [["a.py", "nato"]]}'), ("anteprima", '{"percorso": "index.html"}'), ("editor", '{"percorso": "app.py"}'),
               ("sezione", '{"sezione": "modifiche"}'), ("attivita", '{"numero": 3}')]
suoi = [t for t, _ in PANNELLO]
del_pannello = lambda eventi: [(e["t"], e["d"]) for e in eventi if e["t"] in suoi and e.get("c") == conv]  # noqa: E731
da_a, da_b = len(a.eventi), len(b.eventi)
ev = invia("fammi il sito", conv)
b.aspetta("fine", conv, dopo=da_b)
chk("la pagina che ha scritto li riceve dalla sua risposta", [(e["t"], e["d"]) for e in ev if e["t"] in suoi] == PANNELLO, ev)
chk("gli altri dispositivi in diretta", del_pannello(b.eventi[da_b:]) == PANNELLO, b.tipi(conv))
a.aspetta("fine", conv, dopo=da_a)
chk("e a lei non arrivano due volte", not del_pannello(a.eventi[da_a:]), a.eventi[da_a:])
da_a = len(a.eventi)
LENTO["pausa"] = 0.3
with c.stream("POST", "/api/chat", data={"message": "e la galleria", "conversation_id": conv, "stream": "1", "pagina": "A"}) as r:
    for riga in r.iter_lines():
        if riga.startswith("data:") and json.loads(riga[5:])["t"] == "testo":
            break  # passata a un'altra sessione
a.aspetta("fine", conv, 15, da_a)
chk("se se ne va e torna, anche lei in diretta", del_pannello(a.eventi[da_a:]) == PANNELLO, a.tipi(conv)[-12:])
LENTO["pausa"] = 0.05
time.sleep(0.3)

# ---------------------------------------------------------------- riscrittura: gli altri ripartono da quel messaggio
n_prima = len(b.eventi)
invia("seconda domanda, riscritta", conv, tronca_da="2", tronca_testo="seconda domanda")
b.aspetta("fine", conv, dopo=n_prima)
inizio = next(e for e in b.eventi[n_prima:] if e["t"] == "inizio")
chk("riscrittura: l'inizio dice da quale messaggio si riparte", inizio.get("da") == 2, inizio)

# ---------------------------------------------------------------- chat col PIN: niente testo a nessuno
privata = storage.crea_conversazione(U)
storage.aggiorna_conversazione(U, privata["id"], {"locked": True})
users.imposta_pin(U, "1234")
n_prima = len(b.eventi)
chk("PIN sbloccato su questo dispositivo", c.post("/api/pin/sblocca", json={"pin": "1234"}).status_code == 200)
ev = invia("segreto", privata["id"])
b.aspetta("fine", privata["id"], dopo=n_prima)
nuovi = [e for e in b.eventi[n_prima:] if e.get("c") == privata["id"]]
if ev[-1]["d"]["status"] == 200:
    chk("chat col PIN: solo inizio e fine, senza il messaggio ne' il testo",
        [e["t"] for e in nuovi] == ["inizio", "fine"] and "u" not in nuovi[0], nuovi)
else:
    chk("chat col PIN chiusa: non parte niente in diretta", not nuovi, nuovi)
PANNELLO.clear()

# ---------------------------------------------------------------- elenco: eliminata o rinominata altrove
n_prima = len(b.eventi)
altra = storage.crea_conversazione(U)
storage.salva_messaggio(altra["id"], "user", "ciao")
# Il segno «sto rispondendo» si toglie solo dopo aver salvato: chi chiede proprio in quel momento rilegge la chat, e la risposta c'e' gia'
# (il 24/12, riaperta una chat a meta' lavoro, una volta ogni tanto la risposta non compariva).
salva_vero, segnati = storage.salva_messaggio, []


def salva_e_guarda(conv_id, ruolo, *a, **k):
    segnati.append((ruolo, conv_id in web_comune._IN_CORSO.get(U, {})))
    return salva_vero(conv_id, ruolo, *a, **k)


storage.salva_messaggio = salva_e_guarda
invia("E adesso?", altra["id"], "A")
storage.salva_messaggio = salva_vero
chk("finche' la risposta non e' salvata Jack risulta ancora al lavoro", [r for r, _ in segnati] == ["user", "assistant"] and all(s for _, s in segnati), segnati)
chk("e dopo no", altra["id"] not in web_comune._IN_CORSO.get(U, {}), web_comune._IN_CORSO)
c.patch(f"/api/conversations/{altra['id']}", json={"title": "Rinominata dal telefono"})
chk("rinominata: gli altri dispositivi ricaricano l'elenco", b.aspetta("elenco", secondi=3, dopo=n_prima))
n_prima = len(b.eventi)
c.delete(f"/api/conversations/{altra['id']}")
time.sleep(0.3)
chk("eliminata: anche", "elenco" in [e["t"] for e in b.eventi[n_prima:]], [e["t"] for e in b.eventi[n_prima:]])
n_prima = len(b.eventi)
vuota = storage.crea_conversazione(U)
c.delete(f"/api/conversations/{vuota['id']}?solo_vuota=1")
time.sleep(0.3)
chk("la pulizia di una chat vuota non disturba nessuno", "elenco" not in [e["t"] for e in b.eventi[n_prima:]])

# ---------------------------------------------------------------- una riconnessione sa cosa e' in corso
LENTO["pausa"] = 0.4
t = threading.Thread(target=lambda: invia("quarta", conv))
t.start()
time.sleep(0.6)
nuova = Ascolto("C")
chk("chi si collega a meta' sa subito che Jack sta rispondendo li'", conv in nuova.eventi[0].get("in_corso", []), nuova.eventi[:1])
t.join(30)
LENTO["pausa"] = 0.05

# ---------------------------------------------------------------- senza accesso niente diretta
r = httpx.get(B + "/api/diretta", timeout=5)
chk("senza accesso: 401", r.status_code == 401, r.status_code)

# ---------------------------------------------------------------- limiti in memoria
async def troppe():
    pagine = [diretta.apri("limite", str(i)) for i in range(diretta.MAX_PAGINE + 3)]
    staccate = sum(1 for p in pagine[:3] if p.coda.get_nowait() is None)
    restano = len(diretta._PAGINE.get("limite", []))
    for p in pagine:
        diretta.chiudi("limite", p)
    piena = diretta.apri("limite", "x")
    for i in range(diretta.CODA + 5):
        diretta.elenco("limite")
    ultimo = None
    while not piena.coda.empty():
        ultimo = piena.coda.get_nowait()
    diretta.chiudi("limite", piena)
    return staccate, restano, ultimo, "limite" in diretta._PAGINE

staccate, restano, ultimo, rimasto = asyncio.run(troppe())
chk("al massimo MAX_PAGINE pagine per persona: le piu' vecchie si staccano", staccate == 3 and restano == diretta.MAX_PAGINE)
chk("una pagina che non legge piu' viene staccata invece di riempire la memoria", ultimo is None)
chk("chiuse tutte, non resta niente", not rimasto)

for x in (a, b, nuova):
    x.basta = True
server.should_exit = True
print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
os._exit(0 if ok else 1)   # il server di prova gira ancora: smontare Python intanto lo farebbe cadere, una volta su tante
