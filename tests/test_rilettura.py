"""Una risposta gia' data si rilegge in sottofondo e, se c'e' un errore, cambia solo quel messaggio, anche sugli altri dispositivi (app/rilettura.py,
23/12/2026): quali risposte si rileggono, chi lo fa, la correzione nell'archivio, e il giro intero con Jack acceso in un thread e AI finte. Niente rete."""
import asyncio, json, os, pathlib, socket, sys, threading, time, uuid
_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", GOOGLE_API_KEY="",
                  ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="", SENZA_AI_DI_PROVA="", RILETTURA="1", JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import ai_router, auth, campi, config, da_cercare, formato, provider_ai, quote_ai, ragionamento, ricerca_profonda, rilettura, scelta_ai, smista, storage, users  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True
def chk(cosa, vero, extra=""):
    global ok
    if not vero:
        print("NO ", cosa, repr(extra)[:500])
    ok &= bool(vero)

# --- quali risposte si rileggono
def stato(**cambia):
    s = {"normale": True, "campo": campi.DELICATO, "chiesto": "quanto dura il risotto avanzato in frigo?", "user_message": "quanto dura il risotto avanzato in frigo?", "prefs": {}, "media": [], "messages": [],
         "quaderno": ragionamento.Quaderno("x"), "accanto": "\nNota: due giorni.", "sa_di_lui": "\nCose che sai: ha un gatto.", "prima_in_chat": "Prima parlavamo di riso.", "username": "x"}
    return {**s, **cambia}
D = ai_router._da_rileggere
caso = D(stato(messages=[{"role": "tool", "content": "Pagina: 1-2 giorni"}]), "Dura una settimana.")
chk("una domanda delicata si'", caso and caso["chiesto"].startswith("quanto dura") and caso["prima"] == "Prima parlavamo di riso." and caso["si_cerca"] is True, caso)
chk("con davanti quello che sapeva Jack", all(x in caso["davanti"] for x in ("due giorni", "ha un gatto", "Pagina: 1-2 giorni")), caso)
for perche, s in (("un testo scritto per lui", {"campo": campi.TESTO, "campo_sicuro": 2}), ("una traduzione", {"campo": campi.TRADUZIONE, "campo_sicuro": 1}), ("due chiacchiere", {"campo": campi.CHIACCHIERA, "chiesto": "che bella giornata, oggi sono andato al mare con gli amici"}),
                  ("un saluto", {"campo": campi.CHIACCHIERA, "chiesto": "ciao, come stai?"}),
                  ("un'azione", {"campo": campi.AZIONE}), ("a voce, sul PC, in Jack Code", {"normale": False}), ("chi sta male", {"vicino": "triste"}), ("con un allegato", {"con_allegati": True}),
                  ("la chat col PIN", {"conv_protetta": True}), ("con posta e documenti", {"riservato": True}), ("con una foto creata", {"media": ["x"]}), ("con un sito in fondo", {"in_fondo": ["x"]}),
                  ("Jack in inglese", {"prefs": {"lingua_app": "en"}}), ("chi scrive in inglese", {"chiesto": "how long does leftover risotto last in the fridge?"}), ("un messaggio con dentro una foto", {"user_message": [{"type": "text"}]})):
    chk(f"non si rilegge: {perche}", D(stato(**s), "Dura una settimana.") is None)
chk("conti e decisioni si'", all(D(stato(campo=x), "Dura una settimana.") for x in (campi.CONTI, campi.DECISIONE)))
chk("le domande semplici no: a rileggerle tutte se ne andava una risposta gratuita a ogni messaggio (26/12/2026)", not any(D(stato(campo=x), "Dura una settimana.") for x in (campi.DOMANDA, campi.ATTUALITA, campi.PROCEDURA, campi.IDEE, campi.CODICE)))
chk("le difficili si', di qualunque campo", D(stato(campo=campi.IDEE, profonda=True), "Vai al lago.") and D(stato(profonda=True, campo=campi.CHIACCHIERA, chiesto="ciao, volevo sapere se il risotto avanzato si puo' congelare?"), "No."))
chk("e una domanda che sembrava un testo solo per ipotesi", all(D(stato(profonda=True, campo=x, campo_sicuro=0, chiesto="che documenti devo avere in macchina"), "La patente.") for x in (campi.TESTO, campi.RIASSUNTO, campi.TRADUZIONE)))
chk("ne' un quiz, ne' una risposta tagliata", D(stato(), "Ecco:\n```quiz\n1\n```") is None and D(stato(), "Dura\n\n" + provider_ai.AVVISO_TAGLIATA) is None)
q = ragionamento.Quaderno("x")
q.annota("crea_promemoria", {}, "Fatto") if hasattr(q, "annota") else None
vere = ai_router.azioni_per_registro
ai_router.azioni_per_registro = lambda s: ["crea_promemoria"]
chk("dopo un'azione no", D(stato(), "Fatto, te lo ricordo domani.") is None)
ai_router.azioni_per_registro = lambda s: ["ricerca_web", "!leggi_pagina_web", "ricorda_informazione"]
chk("dopo una ricerca si'", D(stato(), "Dura una settimana.") is not None)
ai_router.azioni_per_registro = vere
ai_router._MODELLO_FISSO.set({"_ultimo": ("anthropic", "claude-opus-5-6")})
chk("la risposta di un'AI piu' brava no", D(stato(), "Dura una settimana.") is None)
ai_router._MODELLO_FISSO.set({"_ultimo": ("nvidia_nim", scelta_ai.CERVELLI["super"].dove[0][1])})
ai_router._MODELLO_FISSO.set({"_ultimo": ("nvidia_nim", scelta_ai.CERVELLI["super"].dove[0][1]), "_a_pagamento": True})
chk("ne' quella del modello a pagamento, anche se un passo prima l'aveva fatto una gratuita", D(stato(), "Dura una settimana.") is None and ai_router._con_le_bozze(stato(), "Dura una settimana.") == "")
ai_router._MODELLO_FISSO.set({"_ultimo": ("nvidia_nim", scelta_ai.CERVELLI["super"].dove[0][1])})
chk("quella di una gratuita si'", D(stato(), "Dura una settimana.") is not None)
for piccola in (("openrouter", ai_router.MODELLO_GENERICO), ("nvidia_nim", ai_router._GEMELLI_NVIDIA[ai_router.MODELLO_GENERICO])):
    ai_router._MODELLO_FISSO.set({"_ultimo": piccola})
    chk(f"e quella della piccola di scorta: {piccola}", D(stato(), "Dura una settimana.") is not None)
ai_router._MODELLO_FISSO.set(None)
chk("ricerca spenta, o cose private: si rilegge senza cercare", D(stato(prefs={"ricerca_web": False}), "Dura una settimana.")["si_cerca"] is False and D(stato(privata=True), "Dura una settimana.")["si_cerca"] is False)

# --- l'archivio: cambia solo quella risposta, e solo se e' ancora quella
conv = storage.crea_conversazione("archivio")["id"]
for ruolo, testo in (("user", "domanda"), ("assistant", "sbagliata"), ("user", "grazie"), ("assistant", "prego")):
    storage.salva_messaggio(conv, ruolo, testo, extra={"fonti": [1]} if testo == "sbagliata" else None)
chk("cambia il testo e resta il suo contorno", storage.correggi_risposta(conv, 1, "sbagliata", "giusta") and [m["content"] for m in storage.tutti_messaggi(conv)] == ["domanda", "giusta", "grazie", "prego"]
    and storage.tutti_messaggi(conv)[1]["extra"] == {"fonti": [1]}, storage.tutti_messaggi(conv))
chk("se intanto e' cambiata, o e' un messaggio suo, o non c'e' piu': niente", not any(storage.correggi_risposta(conv, *x) for x in ((1, "sbagliata", "y"), (0, "domanda", "y"), (9, "prego", "y"), (-1, "prego", "y")))
    and [m["content"] for m in storage.tutti_messaggi(conv)] == ["domanda", "giusta", "grazie", "prego"])
class Tabella:   # Supabase finto: una tabella sola
    def __init__(self, righe): self.righe, self.f, self.nuovo = righe, {}, None
    def table(self, _): return Tabella(self.righe)
    def update(self, nuovo): self.nuovo = nuovo; return self
    def eq(self, k, v): self.f[k] = v; return self
    def execute(self):
        trovate = [r for r in self.righe if all(r[k] == v for k, v in self.f.items())]
        for r in trovate: r.update(self.nuovo)
        return type("R", (), {"data": trovate})
S = storage._BackendSupabase.__new__(storage._BackendSupabase)
righe = [{"id": 11, "role": "user", "content": "domanda"}, {"id": 12, "role": "assistant", "content": "sbagliata"}]
S.client, S._righe_in_ordine = Tabella(righe), lambda c, cosa, da, a: [dict(r) for r in righe[da:a + 1]]
chk("anche nell'archivio vero", S.correggi_risposta("c", 1, "sbagliata", "giusta") and righe[1]["content"] == "giusta" and not S.correggi_risposta("c", 1, "sbagliata", "y") and not S.correggi_risposta("c", 0, "domanda", "y")
    and not S.correggi_risposta("c", 7, "x", "y"), righe)

# --- il giro intero, con Jack acceso: AI finte
smista.ACCESO = False
SBAGLIATA = "Il risotto avanzato in frigo dura **una settimana**, in un contenitore chiuso."
viste, dice = [], {}
async def finta(provider, messages, model, tools=None, timeout=120, extra=None):
    inizio = str(messages[0].get("content"))
    if inizio.startswith("Controlli le risposte di Jack"):
        viste.append(("rilegge", provider.id, model, str(messages[1]["content"]), extra))
        await asyncio.sleep(dice.get("attesa", 0))
        detto = dice.get("rilegge", "OK")
    elif "Decidi chi ha ragione SUL PUNTO CONTESTATO" in inizio:
        viste.append(("giudica", provider.id, model, str(messages[1]["content"]), extra))
        detto = dice["giudica"]
    else:
        detto = "Chat di prova" if "itolo" in inizio[:400] else dice.get("risposta", SBAGLIATA)
    if isinstance(detto, list):
        detto = detto.pop(0) if len(detto) > 1 else detto[0]
    if isinstance(detto, Exception):
        raise detto
    return {"choices": [{"message": {"role": "assistant", "content": detto}, "finish_reason": "stop"}]}
provider_ai.chiama = finta
async def a_pezzi(provider, messages, model, tools):
    r = await finta(provider, messages, model, tools)
    ai_router._evento("testo", r["choices"][0]["message"]["content"])
    return r
ai_router._chiama_riserva_a_pezzi = ai_router._chiama_gemello_nvidia = a_pezzi
cercate = []
async def cerca_finta(domanda, consentiti=None, recente=False):
    cercate.append(domanda)
    return "- Pagina ufficiale: il riso cotto si conserva 1-2 giorni (https://www.iss.it/riso)"
ricerca_profonda.subito = cerca_finta
da_cercare.cosa_cercare = lambda *a, **k: None

U = "prova_rilettura"
users.registra(U, "prova_rilettura@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
ai_router._CONTA_DAVVERO |= {campi.DOMANDA}   # da qui conta la strada, non quali domande: il risotto va bene lo stesso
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
eventi, pronta = {"A": [], "B": []}, threading.Semaphore(0)
def ascolta(pagina):
    with httpx.Client(base_url=B, cookies=cookie, timeout=httpx.Timeout(30, read=None)) as c:
        with c.stream("GET", f"/api/diretta?pagina={pagina}") as r:
            for riga in r.iter_lines():
                if riga.startswith("data:"):
                    e = json.loads(riga[5:])
                    eventi[pagina].append(e)
                    if e["t"] == "pronto":
                        pronta.release()
for p in eventi:
    threading.Thread(target=ascolta, args=(p,), daemon=True).start()
    pronta.acquire(timeout=10)
c = httpx.Client(base_url=B, cookies=cookie, timeout=30)
def invia(testo, chat="", **extra):
    with c.stream("POST", "/api/chat", data={"message": testo, "conversation_id": chat, "stream": "1", "pagina": "A", **extra}) as r:
        return [json.loads(x[5:]) for x in r.iter_lines() if x.startswith("data:")][-1]["d"]["corpo"]
def messaggi(chat):
    return c.get(f"/api/conversations/{chat}/messages").json()["messages"]
def finite(secondi=8):
    fine = time.time() + secondi
    while rilettura._fila and time.time() < fine:
        time.sleep(0.02)
    time.sleep(0.05)
    return not rilettura._fila
ERR = "ERRORE (sicuro 9 su 10): il riso cotto dura uno o due giorni, non una settimana.\nCERCA: riso cotto conservazione frigorifero giorni"
GIU = "Le pagine dicono 1-2 giorni.\nDECISIONE: B\nCOSA: il riso cotto in frigo dura uno o due giorni, non una settimana.\nTOGLI: **una settimana**\nMETTI: **uno o due giorni**"
GIUSTA = "> **Ho ricontrollato e mi correggo:** il riso cotto in frigo dura uno o due giorni, non una settimana.\n\nIl risotto avanzato in frigo dura **uno o due giorni**, in un contenitore chiuso."

dice.update(rilegge=ERR, giudica=GIU, attesa=0.4)
r = invia("quanto dura il risotto avanzato in frigo?")
chat = r["conversation_id"]
chk("la risposta arriva subito, senza aspettare chi rilegge", "una settimana" in r["reply"] and "ricontrollato" not in r["reply"] and rilettura._fila == [U], (r["reply"], rilettura._fila))
finite()
m = messaggi(chat)
chk("poi il messaggio e' corretto", len(m) == 2 and m[1]["content"] == GIUSTA, m)
chk("tutte le pagine lo sanno, anche quella che ha scritto", all({"t": "corretta", "c": chat, "i": 1} in eventi[p] for p in eventi), eventi)
chk("la fine arriva prima della correzione", [e["t"] for e in eventi["B"] if e.get("c") == chat][-2:] == ["fine", "corretta"], eventi["B"])
chk("rilegge e giudica un'AI che pensa, con la domanda davanti", [v[0] for v in viste] == ["rilegge", "giudica"] and all(v[1] == "nvidia_nim" and "quanto dura il risotto" in v[3] and "enable_thinking" not in str(v[4]) for v in viste), viste)
chk("si cerca la regola, non la sua frase", cercate == ["riso cotto conservazione frigorifero giorni"], cercate)

viste.clear(); dice.update(rilegge="OK", attesa=0)
invia("e il ragù quanto dura?", chat); finite()
m = messaggi(chat)
chk("se va bene non cambia niente e non si dice niente", len(m) == 4 and m[3]["content"] == SBAGLIATA and len(viste) == 1 and sum(e["t"] == "corretta" for e in eventi["B"]) == 1, (m, viste))
chk("chi rilegge sa di che cosa si parlava prima", "risotto" in viste[0][3], viste[0][3][:300])
chk("e pensa, ma con un tetto", viste[0][4].get("reasoning_budget") == rilettura.PENSA and "chat_template_kwargs" not in viste[0][4], viste[0][4])

dice.update(rilegge=ERR, attesa=0.6)
invia("quanto dura il risotto avanzato in frigo, di preciso?", chat)
dice["risposta"] = "Un'altra risposta."
invia("quanto dura il risotto avanzato in frigo, secondo te?", chat, tronca_da="4", tronca_testo="quanto dura il risotto avanzato in frigo, di preciso?"); finite()
m = messaggi(chat)
chk("se intanto l'ha fatta riscrivere, quella vecchia non torna", len(m) == 6 and m[5]["content"] == "Un'altra risposta.", [x["content"][:80] for x in m])
dice["risposta"] = SBAGLIATA

viste.clear(); dice.update(attesa=0)
rifiuto = httpx.HTTPStatusError("troppe", request=httpx.Request("POST", "https://x"), response=httpx.Response(429, request=httpx.Request("POST", "https://x")))
rilettura.DI_NUOVO = 0.05
dice["rilegge"] = [rifiuto, ERR]
r = invia("quanto dura il risotto avanzato in frigo?"); finite()
chk("troppe richieste: aspetta e riprova una volta", messaggi(r["conversation_id"])[1]["content"] == GIUSTA and [v[2] for v in viste][0] == viste[1][2], viste)
chk("e quell'AI resta libera per chi aspetta una risposta", quote_ai.disponibile("nvidia_nim", scelta_ai.CERVELLI["super"].dove[0][1]))
viste.clear(); dice["rilegge"] = [rifiuto, rifiuto, ERR]
r = invia("quanto dura il risotto avanzato in frigo?"); finite()
chk("poi passa a un'altra", messaggi(r["conversation_id"])[1]["content"] == GIUSTA and viste[2][2] != viste[0][2], viste)
viste.clear(); dice["rilegge"] = RuntimeError("giu'")
r = invia("quanto dura il risotto avanzato in frigo?"); finite()
chk("se nessuno puo' rileggere la risposta resta com'e'", messaggi(r["conversation_id"])[1]["content"] == SBAGLIATA, viste)

viste.clear(); dice.update(rilegge="OK", attesa=2.5)   # su un computer lento quattro messaggi ci mettono piu' di mezzo secondo
chat2 = r["conversation_id"]
for n in range(4):
    invia(f"quanto dura il risotto avanzato in frigo? {n}", chat2)
chk("di una persona sola poche alla volta", len(rilettura._fila) <= rilettura.A_TESTA and len(viste) <= rilettura.INSIEME, (rilettura._fila, len(viste)))
finite()
# Quello che Jack sa di lui aiuta chi rilegge; con la memoria spenta nelle Impostazioni non lo legge nessuno (24/12/2026).
from app import memoria, preferenze  # noqa: E402
memoria.salva_fatto(U, "Il suo gatto si chiama Birba")
dice.update(rilegge="OK", attesa=0)
for accesa in (True, False):
    preferenze.imposta(U, {"memoria": accesa}); viste.clear()
    invia("quanto dura il risotto avanzato in frigo?"); finite()
    chk(f"memoria {'accesa' if accesa else 'spenta'}: chi rilegge {'la' if accesa else 'non la'} vede", len(viste) == 1 and ("Birba" in viste[0][3]) is accesa, viste)
# Finche' qualcuno aspetta una risposta le AI gratuite servono prima a lui (24/12/2026).
from app import diretta  # noqa: E402
viste.clear()
diretta.inizio("un'altra persona", "chat-x", "ciao")
invia("quanto dura il risotto avanzato in frigo?"); time.sleep(0.6)
chk("finche' un altro aspetta una risposta non si rilegge", not viste and rilettura._fila == [U], (viste, rilettura._fila))
diretta.fine("un'altra persona", "chat-x"); finite()
chk("quando l'ha avuta si rilegge", len(viste) == 1, viste)
rilettura.ACCESA = False
viste.clear()
invia("quanto dura il risotto avanzato in frigo?"); time.sleep(0.2)
chk("spenta: non si rilegge niente", not viste and not rilettura._fila)
print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
server.should_exit = True
os._exit(0 if ok else 1)
