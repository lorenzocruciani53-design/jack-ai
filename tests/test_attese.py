"""«Jack ha bisogno di te» (app/attese.py): una scelta o un permesso a meta' lavoro arriva su tutti i dispositivi, si ritrova
riaprendo la chat, e se nessuno la guarda parte una notifica che apre proprio quella chat (23/12/2026: «mi manda una
notifica, clicco, mi entra nella chat e ci sta quel quiz: che qualita' vuoi»).

Un Jack vero in un thread, database in memoria, un modello finto che fa la domanda: niente AI, niente Supabase, niente notifiche."""
import os
import pathlib
import sys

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

from app import ai_router, attese, auth, collegamento_pc, config, disegni_chat, rotte_chat, storage, users  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


SCELTE, PERMESSI, DURA = [], [], {"secondi": 3.0}


async def modello_finto(messages, model, tools=None, **k):
    """«disegna»: chiede la qualita' e va avanti a lavorare; «comando»: chiede il permesso e aspetta."""
    ultimo = str(messages[-1].get("content") or "")
    if "Titolo" in str(messages[0].get("content") or "")[:400] or "titolo" in ultimo[:200].lower():
        return {"choices": [{"message": {"content": "Chat di prova"}}]}
    fine = "Fatto."
    if "disegna" in ultimo:
        async def cambia(livello):
            SCELTE.append(livello)
        lavoro = {"user_message": ultimo}
        prima = disegni_chat.qualita(lavoro, "13", 1, lambda d: ai_router._evento("scelta", d), cambia)
        basta = time.time() + DURA["secondi"]
        while time.time() < basta:
            await asyncio.sleep(0.05)
        fine = f"Ho disegnato: {prima}, poi {lavoro.get('qualita_disegni') or prima}."
    elif "comando" in ultimo:
        si = await collegamento_pc.chiedi_consenso(U, "x", lambda d: ai_router._evento("consenso", d), {
            "tipo": "comando", "pc": "PC1", "cartella": "", "comando": "dir segreti", "perche": "prova"})
        PERMESSI.append(si)
    ai_router._evento("testo", fine)
    return {"choices": [{"message": {"content": fine}}]}


mandate = []
attese.push.manda = lambda *a, **k: mandate.append(a)
attese.PRIMA, attese.SECONDA = 0.5, 1.2
ai_router._chiama_con_riserve = modello_finto
U, ALTRO = "prova_attese", "prova_altro"
for nome in (U, ALTRO):
    users.registra(nome, f"{nome}@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)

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
c = httpx.Client(base_url=B, cookies=cookie, timeout=30)
estraneo = httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(ALTRO)}, timeout=30)


class Pagina:
    """Un dispositivo con Jack aperto: tiene /api/diretta."""

    def __init__(self, nome):
        self.eventi, self.basta, pronto = [], False, threading.Event()

        def gira():
            with httpx.Client(base_url=B, cookies=cookie, timeout=httpx.Timeout(30, read=None)) as k:
                with k.stream("GET", f"/api/diretta?pagina={nome}") as r:
                    for riga in r.iter_lines():
                        if self.basta:
                            return
                        if riga.startswith("data:"):
                            self.eventi.append(json.loads(riga[5:]))
                            pronto.set()
        threading.Thread(target=gira, daemon=True).start()
        pronto.wait(10)

    def trova(self, tipo, secondi=6, dopo=0):
        fine = time.time() + secondi
        while time.time() < fine:
            for e in self.eventi[dopo:]:
                if e["t"] == tipo:
                    return e
            time.sleep(0.02)
        return None


class Invio(threading.Thread):
    """Un messaggio scritto dalla pagina A, coi suoi eventi man mano che arrivano."""

    def __init__(self, testo, conv=""):
        super().__init__(daemon=True)
        self.dati, self.eventi = {"message": testo, "conversation_id": conv, "stream": "1", "pagina": "A"}, []
        self.start()

    def run(self):
        with httpx.Client(base_url=B, cookies=cookie, timeout=60) as k, k.stream("POST", "/api/chat", data=self.dati) as r:
            for riga in r.iter_lines():
                if riga.startswith("data:"):
                    self.eventi.append(json.loads(riga[5:]))

    def trova(self, tipo, secondi=8):
        fine = time.time() + secondi
        while time.time() < fine:
            for e in list(self.eventi):
                if e["t"] == tipo:
                    return e["d"]
            time.sleep(0.02)
        return None


a, b = Pagina("A"), Pagina("B")
chk("all'inizio nessuno aspetta", b.eventi[0] == {"t": "pronto", "in_corso": [], "attese": [], "finite": []}, b.eventi[:1])

# ---------------------------------------------------------------- la domanda sulla qualita': in chat, sugli altri e in notifica
invio = Invio("disegna la Vespa in Paint")
conv = invio.trova("conv")
scelta = json.loads(invio.trova("scelta") or "{}")
chk("chi ha scritto riceve la scheda", scelta.get("titolo") == "Che qualità vuoi?" and scelta.get("id"), scelta)
chk("con tre qualita', il tempo di ognuna e quella consigliata", [o["v"] for o in scelta["opzioni"]] == ["alto", "medio", "basso"]
    and all("minuti" in o["n"] for o in scelta["opzioni"]) and scelta["consigliata"] == "alto", scelta)
altrove = b.trova("attesa")
chk("arriva anche sugli altri dispositivi, uguale", altrove and altrove["id"] == scelta["id"] and altrove["c"] == conv and altrove["k"] == "scelta"
    and altrove["d"] == scelta and altrove["url"] == f"/chat?c={conv}", altrove)
chk("ma non due volte a chi ha scritto", not any(e["t"] == "attesa" for e in a.eventi), a.eventi)
stato = c.get(f"/api/chat/in-corso?conv={conv}").json()
chk("riaprendo la chat la scheda c'e' ancora", stato["attese"] == [{"k": "scelta", "d": scelta}], stato)
chk("chi si collega adesso sa che c'e' una domanda", Pagina("C").eventi[0]["attese"] == [
    {"c": conv, "id": scelta["id"], "k": "scelta", "url": f"/chat?c={conv}"}])
time.sleep(0.9)
chk("nessuno la guarda: notifica, che apre quella chat", mandate == [
    (U, "Jack ha bisogno di te", "Sto copiando la foto in Paint: che qualità vuoi?", f"/chat?c={conv}", {"tag": "jack-attesa"})], mandate)
chk("un estraneo non puo' rispondere", estraneo.post("/api/attesa/scegli", json={"id": scelta["id"], "valore": "basso"}).json() == {"ok": False}
    and estraneo.post("/api/attesa/vista", json={"id": scelta["id"]}).json() == {"ok": False} and not SCELTE, SCELTE)
chk("ne' una qualita' che non c'e'", c.post("/api/attesa/scegli", json={"id": scelta["id"], "valore": "stupenda"}).json() == {"ok": False})
chk("risposta dal telefono: presa", c.post("/api/attesa/scegli", json={"id": scelta["id"], "valore": "medio"}).json() == {"ok": True}
    and SCELTE == ["medio"], SCELTE)
chiusa = a.trova("attesa-chiusa")
chk("si chiude anche sulla pagina che ha scritto, con la scelta fatta", chiusa and chiusa["id"] == scelta["id"] and chiusa["esito"] == "medio", chiusa)
chk("due volte no", c.post("/api/attesa/scegli", json={"id": scelta["id"], "valore": "basso"}).json() == {"ok": False} and SCELTE == ["medio"])
fine = invio.trova("fine", 10)
chk("intanto il lavoro e' andato avanti, e dopo vale la scelta", fine and fine["corpo"]["reply"] == "Ho disegnato: alto, poi medio.", fine)
time.sleep(1.4)
chk("una scelta che non ferma il lavoro non insiste", len(mandate) == 1, mandate)

# ---------------------------------------------------------------- se la vedi non arriva la notifica; se finisce si chiude da sola
mandate.clear()
DURA["secondi"] = 1.2
qui, la = len(a.eventi), len(b.eventi)
invio = Invio("disegna anche la Fiat", conv)
scelta = json.loads(invio.trova("scelta"))
chk("«l'ho davanti»", c.post("/api/attesa/vista", json={"id": scelta["id"]}).json() == {"ok": True})
invio.join(20)
chk("vista: niente notifica", not mandate, mandate)
chiusa = b.trova("attesa-chiusa", dopo=la)
chk("il lavoro finisce senza risposta: la domanda sparisce dappertutto", chiusa and chiusa["esito"] == "finita"
    and a.trova("attesa-chiusa", dopo=qui) and not attese._APERTE, chiusa)

# «fai veloce» scritto nella casella e' la risposta
SCELTE.clear()
invio = Invio("disegna la bici", conv)
invio.trova("scelta")
chk("«fai veloce» risponde alla domanda", c.post("/api/chat/veloce", json={"conv_id": conv}).json() == {"accelera": True} and SCELTE == ["basso"], SCELTE)
invio.join(20)
chk("«disegnala veloce»: la qualita' c'e' gia', niente domanda", (lambda i: (i.join(20), i.trova("scelta", 0.1))[1])(Invio("disegna una casa veloce", conv)) is None)

# ---------------------------------------------------------------- un permesso ferma il lavoro: si insiste una volta
mandate.clear()
invio = Invio("esegui il comando", conv)
permesso = json.loads(invio.trova("consenso"))
time.sleep(2.2)
chk("il lavoro e' fermo: due notifiche e basta", [m[2] for m in mandate] == ["Mi serve il tuo sì per eseguire un comando."] * 2, mandate)
chk("sulla schermata bloccata mai il contenuto", not any("segreti" in str(m) for m in mandate), mandate)
la = len(b.eventi)
c.post("/api/code/consenso", json={"id": permesso["id"], "scelta": "si"})
invio.join(20)
chiusa = b.trova("attesa-chiusa", dopo=la)
chk("permesso dato: la scheda si chiude anche altrove", PERMESSI == [True] and chiusa and chiusa["id"] == permesso["id"] and chiusa["esito"] == "si",
    (PERMESSI, chiusa))

# ---------------------------------------------------------------- chat col PIN: gli altri sanno solo che serve qualcosa
privata = storage.crea_conversazione(U)
storage.aggiorna_conversazione(U, privata["id"], {"locked": True})
users.imposta_pin(U, "1234")
c.post("/api/pin/sblocca", json={"pin": "1234"})
cookie.update(dict(c.cookies))
mandate.clear()
la = len(b.eventi)
invio = Invio("disegna una cosa privata", privata["id"])
evento = b.trova("attesa", dopo=la)
if evento:
    chk("chat col PIN: niente contenuti in diretta", evento["c"] == privata["id"] and "d" not in evento, evento)
    time.sleep(0.8)
    chk("ne' nella notifica", [m[2] for m in mandate] == ["Ho una domanda sul lavoro che sto facendo."], mandate)
else:
    chk("chat col PIN: provata", False, invio.eventi)
invio.join(20)

# ---------------------------------------------------------------- pezzi piccoli
chk("fine lavoro con una domanda: la notifica lo dice", rotte_chat._pronta({"reply": "Fatto.\n```scelta\nLi salvo?\n- Sì\n```"}).startswith("Ho finito")
    and rotte_chat._pronta({"reply": "Fatto."}) == "La risposta è pronta." and rotte_chat._pronta(None) == "La risposta è pronta.")
chk("e apre la chat giusta, anche in Code", rotte_chat._indirizzo({"conv_id": "k1", "app": "code"}) == "/code?c=k1"
    and rotte_chat._indirizzo({"conv_id": "k1"}) == "/chat?c=k1" and rotte_chat._indirizzo({}) == "/chat")
for i in range(attese.MAX_APERTE + 20):
    attese.apri("molti", f"c{i}", "consenso", {"id": f"m{i}", "tipo": "file"})
chk("in memoria non crescono all'infinito", len(attese._APERTE) == attese.MAX_APERTE and "m0" not in attese._APERTE)
attese._APERTE.clear()
attese.apri("u", "c", "scelta", "non e' json")
attese.apri("", "c", "scelta", {"id": "x"})
chk("dati rotti: niente, senza errori", not attese._APERTE)

for x in (a, b):
    x.basta = True
server.should_exit = True
print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
os._exit(0 if ok else 1)   # il server di prova gira ancora: smontare Python intanto lo farebbe cadere, una volta su tante
