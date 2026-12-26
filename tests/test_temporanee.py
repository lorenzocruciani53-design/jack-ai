"""Le chat temporanee (app/temporanee.py): la prova della parola segreta.

Si scrive una parola che non esiste in una chat temporanea, in tanti modi (testo, file allegato, modifica, Stop, errore, parentesi dentro
una chat normale), e poi la si cerca dappertutto: database, file sul disco, ricordi, ricerca, registri, altri dispositivi. Se si trova, la
prova cade. Poi il contrario: quello che si e' scelto di tenere c'e', e solo quello.

Un Jack vero (uvicorn) con i dati su file in una cartella di prova e un modello finto: niente AI, niente Supabase."""
import io
import os
import pathlib
import sys
import tempfile

_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_temporanee_"))
os.environ.update(DATI_LOCALI="1", DATI_LOCALI_DIR=str(DATI), SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="",
                  JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import asyncio  # noqa: E402
import gc  # noqa: E402
import json  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import ai_router, auth, config, diretta, media, memoria, preferenze, storage, temporanee, users, web_comune  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True
VERO_OUT = sys.stdout


class Registro(io.TextIOBase):
    """Tutto quello che il server scrive nei suoi registri."""

    def __init__(self, sotto):
        self.sotto, self.testo = sotto, []

    def write(self, t):
        self.testo.append(t)
        return self.sotto.write(t)

    def flush(self):
        self.sotto.flush()


ERR = Registro(sys.stderr)
OUT = Registro(sys.stdout)
sys.stderr, sys.stdout = ERR, OUT


def chk(nome, condizione, extra=""):
    global ok
    VERO_OUT.write(f"{'OK  ' if condizione else 'FAIL'} {nome} {'' if condizione else extra}\n")
    ok &= bool(condizione)


SEGRETA = "zirfolanda"
VISTI: list[dict] = []
FA = {"cosa": "risponde"}


async def modello_finto(messages, model, tools=None, **k):
    VISTI.append({"testo": json.dumps(messages, ensure_ascii=False, default=str), "strumenti": {t["function"]["name"] for t in tools or []},
                  "riservato": ai_router._RISERVATO.get()})
    if FA["cosa"] == "cade":
        raise RuntimeError(f"caduto su {SEGRETA}")
    if FA["cosa"] == "lento":
        ai_router._evento("testo", f"Comincio con {SEGRETA} ")
        await asyncio.sleep(20)
    for p in ("Ho letto ", SEGRETA, " e rispondo."):
        ai_router._evento("testo", p)
    return {"choices": [{"message": {"content": f"Ho letto {SEGRETA} e rispondo."}}]}


ai_router._chiama_con_riserve = modello_finto
U, ALTRO = "prova_temporanee", "prova_altro"
for u in (U, ALTRO):
    users.registra(u, f"{u}@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)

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
c = httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(U)}, timeout=60)
c2 = httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(ALTRO)}, timeout=60)

# Un altro dispositivo con Jack aperto: non deve vedere passare la parola.
SENTITO: list[str] = []


def ascolta():
    with httpx.Client(base_url=B, cookies=c.cookies, timeout=httpx.Timeout(30, read=None)) as x:
        with x.stream("GET", "/api/diretta?pagina=ALTRA") as r:
            for riga in r.iter_lines():
                SENTITO.append(riga)


threading.Thread(target=ascolta, daemon=True).start()


def nuovo():
    return "tmp-" + uuid.uuid4().hex


def invia(testo, conv, storia=(), come=None, file=None, chi=c, **extra):
    parti = [("storia", ("storia.json", json.dumps(list(storia)).encode(), "application/json"))]
    parti += [("file", f) for f in file or []]
    fine = {"status": 0, "corpo": {}}
    with chi.stream("POST", "/api/chat", data={"message": testo, "conversation_id": conv, "stream": "1", "pagina": "A",
                                               "temporanea": json.dumps(come or {}), **extra}, files=parti) as r:
        if "event-stream" not in r.headers.get("content-type", ""):
            r.read()
            return {"status": r.status_code, "corpo": r.json()}
        for riga in r.iter_lines():
            if riga.startswith("data:"):
                e = json.loads(riga[5:])
                if e.get("t") == "fine":
                    fine = e["d"] if isinstance(e.get("d"), dict) else e
    return fine


def ovunque(parola=SEGRETA) -> list[str]:
    """Dove si trova la parola, tra tutto quello che resta."""
    dove = []
    for f in DATI.rglob("*"):
        if f.is_file():
            b = f.read_bytes()
            if parola.encode() in b or __import__("base64").b64encode(parola.encode())[:-4] in b:
                dove.append(f"file {f.name}")
    b = storage._ottieni_backend()
    if parola in json.dumps([getattr(b, "_messaggi", {}), getattr(b, "_conversazioni", {})], default=str, ensure_ascii=False):
        dove.append("database delle chat")
    if parola in str([(v.get("dati") or v) for v in getattr(media._ottieni_backend(), "_media", {}).values()]):
        dove.append("file salvati")
    if parola in str(memoria.elenca_fatti(ai_router._chiave_memoria(U))):
        dove.append("ricordi")
    if parola in json.dumps(preferenze.interni(U), default=str, ensure_ascii=False):
        dove.append("preferenze")
    if storage.cerca_messaggi(U, parola, 5, includi_bloccate=True):
        dove.append("ricerca")
    if any(parola in t for t in (*ERR.testo, *OUT.testo)):
        dove.append("registri")
    if any(parola in r for r in SENTITO):
        dove.append("altri dispositivi")
    return dove


def pulita(nome):
    trovata = ovunque()
    chk(f"{nome}: la parola segreta non resta da nessuna parte", not trovata, trovata)


# ---------------------------------------------------------------- un messaggio, poi un altro con la storia
memoria.salva_fatto(ai_router._chiave_memoria(U), "Si chiama Verdolino e vive a Quartuccio", None)
t = nuovo()
e = invia(f"Che ne pensi di {SEGRETA}?", t)
corpo = e.get("corpo") or {}
chk("risponde", e.get("status") == 200 and SEGRETA in str(corpo.get("reply")), e)
chk("quello che si e' scritto torna al dispositivo", [m["role"] for m in (corpo.get("temporanea") or {}).get("messaggi", [])] == ["user", "assistant"], corpo)
chk("solo AI che non addestrano", VISTI and all(v["riservato"] for v in VISTI), VISTI and VISTI[-1]["riservato"])
chk("niente ricordi nuovi, ne' lavori che restano", not {"ricorda_informazione", "avvia_lavoro_in_sottofondo", "fai_un_sito"} & VISTI[-1]["strumenti"], VISTI[-1]["strumenti"])
chk("«Mi conosci»: usa quello che sa", "Verdolino" in VISTI[-1]["testo"])
chk("Jack sa che e' temporanea", "CHAT TEMPORANEA" in VISTI[-1]["testo"])
pulita("un messaggio")
storia = corpo["temporanea"]["messaggi"]
chk("non compare tra le chat", t not in c.get("/api/conversations").text and SEGRETA not in c.get("/api/conversations").text)
chk("un altro account non la apre", c2.get(f"/api/conversations/{t}/messages").status_code == 404)
chk("un altro account non ci scrive", invia("ciao", t, chi=c2)["status"] in (404, 0) or invia("ciao", t, chi=c2)["corpo"].get("error"))

temporanee.dimentica(U, t)  # il server e' ripartito
e = invia("E adesso ripeti", t, storia)
chk("dopo un riavvio va avanti: la storia la porta il dispositivo", e["status"] == 200 and VISTI[-1]["testo"].count(SEGRETA) >= 2, e)
chk("e tornano solo i messaggi nuovi", e["corpo"]["temporanea"]["da"] == 2 and len(e["corpo"]["temporanea"]["messaggi"]) == 2, e["corpo"].get("temporanea"))

# ---------------------------------------------------------------- parti da zero
z = nuovo()
invia("Come mi chiamo?", z, come={"zero": True})
chk("«Parti da zero»: non sa niente di chi scrive", "Verdolino" not in VISTI[-1]["testo"], "")
chk("«Parti da zero»: non cerca nelle chat passate", "cerca_nelle_conversazioni_passate" not in VISTI[-1]["strumenti"])

# ---------------------------------------------------------------- un file
f = nuovo()
e = invia("Riassumi il file", f, file=[("appunti.txt", f"Il progetto si chiama {SEGRETA}.".encode(), "text/plain")])
su = media.indirizzi_in(e["corpo"]["temporanea"]["messaggi"][0]["content"])
chk("legge il file allegato", SEGRETA in VISTI[-1]["testo"] and len(su) == 1, e)
r = c.get(su[0])
chk("il dispositivo se lo riprende", r.status_code == 200 and SEGRETA in r.text, r.status_code)
chk("un altro account no", c2.get(su[0]).status_code == 404)
pulita("un file allegato")
storia_f = e["corpo"]["temporanea"]["messaggi"]
c.post("/api/temporanee/chiudi", json={"chat": [f]})
chk("chiusa: il file non c'e' piu'", c.get(su[0]).status_code == 404)
nome = su[0].rsplit("/", 1)[-1]
chk("il server dice quali file gli mancano", c.post("/api/temporanee/mancano", json={"chat": f, "file": [nome.split(".")[0]]}).json()["mancano"] == [nome.split(".")[0]])
chk("e il dispositivo glieli rimanda", c.put(f"/api/temporanee/file/{f}/{nome}", content=r.content).status_code == 200 and SEGRETA in c.get(su[0]).text)
chk("nessuno riprende il file di un altro", c2.put(f"/api/temporanee/file/{nuovo()}/{nome}", content=b"x").status_code == 413)
pulita("un file rimandato")

# ---------------------------------------------------------------- modifica, errore, Stop
e = invia(f"Anzi, {SEGRETA} due", t, storia, tronca_da="0", tronca_testo=f"Che ne pensi di {SEGRETA}?")
chk("si puo' riscrivere un messaggio", e["status"] == 200 and e["corpo"]["temporanea"]["da"] == 0, e)
FA["cosa"] = "cade"
e = invia(f"Cadi su {SEGRETA}", nuovo())
chk("un errore si dice", e["status"] >= 500, e)
pulita("un errore")
FA["cosa"] = "lento"
lenta = nuovo()
threading.Thread(target=lambda: invia(f"Vai piano con {SEGRETA}", lenta, id_invio="lento1"), daemon=True).start()
for _ in range(100):
    if lenta in web_comune._IN_CORSO.get(U, {}) and VISTI and "Vai piano" in VISTI[-1]["testo"]:
        break
    time.sleep(0.05)
time.sleep(0.2)
c.post("/api/chat/ferma", json={"id": "lento1", "conv_id": lenta})
time.sleep(0.3)
chk("Stop: la parte scritta si ritrova", "interrotta" in c.get(f"/api/conversations/{lenta}/messages").text)
pulita("Stop")
chiusa = nuovo()
threading.Thread(target=lambda: invia(f"Ancora {SEGRETA}", chiusa, id_invio="lento2"), daemon=True).start()
for _ in range(100):
    if VISTI and "Ancora" in VISTI[-1]["testo"]:
        break
    time.sleep(0.05)
c.post("/api/temporanee/chiudi", json={"chat": [chiusa]})
time.sleep(0.5)
chk("chiusa mentre Jack risponde: non torna", chiusa not in temporanee._CHAT)
FA["cosa"] = "risponde"

# ---------------------------------------------------------------- una parentesi dentro una chat normale
normale = c.post("/api/conversations", json={}).json()["id"]
storage.salva_messaggio(normale, "user", "Parliamo della gita a Bosa")
storage.salva_messaggio(normale, "assistant", "Volentieri: quando parti?")
p = nuovo()
e = invia(f"Questo non ricordarlo: {SEGRETA}", p, come={"padre": normale})
chk("parentesi: Jack sa di cosa si parlava", e["status"] == 200 and "gita a Bosa" in VISTI[-1]["testo"], e)
chk("parentesi: la chat normale resta com'era", len(storage.tutti_messaggi(normale)) == 2)
chk("parentesi: non si apre su una chat di un altro", invia("x", nuovo(), come={"padre": normale}, chi=c2)["status"] == 404)
pulita("una parentesi")

# ---------------------------------------------------------------- dopo dieci minuti
for v in (*temporanee._CHAT.values(),):
    v["usata"] -= 3600
for v in temporanee._FILE.values():
    v["usato"] -= 3600
temporanee.pulisci()
gc.collect()
chk("dopo dieci minuti dalla memoria se ne sono andate tutte", not temporanee._CHAT and not temporanee._FILE, (len(temporanee._CHAT), len(temporanee._FILE)))
chk("e dal resto del server", not any(SEGRETA in str(x) for x in (web_comune._TESTI_IN_CORSO, diretta._RISPOSTE, ai_router._FOTO_CHAT)))
pulita("alla fine")

# ---------------------------------------------------------------- «Tieni»: quello che si sceglie, e solo quello
TENUTA = "quercibella"
c.put(f"/api/temporanee/file/{f}/{nome}", content=f"allegato {TENUTA}".encode())
r = c.post("/api/temporanee/tieni", json={"messaggi": [{"role": "user", "content": f"![appunti.txt]({su[0]}) tieni {TENUTA}"},
                                                      {"role": "assistant", "content": f"Ecco {TENUTA}"}], "titolo": "Appunti"}).json()
tenuti = storage.tutti_messaggi(r["id"])
chk("tenuta: c'e' una chat normale", len(tenuti) == 2 and TENUTA in tenuti[1]["content"], r)
file_tenuto = media.indirizzi_in(tenuti[0]["content"])[0]
chk("col suo file, che adesso resta", file_tenuto != su[0] and TENUTA in c.get(file_tenuto).text and r["file_persi"] == 0, r)
r = c.post("/api/temporanee/tieni", json={"messaggi": [{"role": "assistant", "content": f"Solo questo {TENUTA}"}], "dove": normale}).json()
chk("un pezzo si aggiunge alla chat scelta", r["id"] == normale and len(storage.tutti_messaggi(normale)) == 3, r)
chk("non nella chat di un altro", c2.post("/api/temporanee/tieni", json={"messaggi": [{"role": "assistant", "content": "x"}], "dove": normale}).status_code == 404)
chk("un numero inventato non passa", invia("ciao", "tmp-1")["status"] == 404)
pulita("dopo aver tenuto altro")
VERO_OUT.write("TUTTO OK\n" if ok else "CI SONO ERRORI\n")
VERO_OUT.flush()
os._exit(0 if ok else 1)
