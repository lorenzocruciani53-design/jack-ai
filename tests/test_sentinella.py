"""La sentinella (app/sentinella.py): avvisa chi gestisce Jack quando qualcosa si rompe.
- conta in memoria e avvisa solo sopra la soglia, una volta (niente raffiche), con un riassunto senza dati delle persone;
- «tornato a posto» quando smette; si ripete al massimo ogni ora se continua;
- errori 5xx ed eccezioni dal middleware, avvisi di Stripe falliti, database, tetto di spesa, quote gratuite;
- la pagina di gestione: solo per chi gestisce, verde/rosso e ultimi problemi;
- gli avvisi partono davvero (email + notifica) solo quando l'invio e' attivo. Niente email o notifiche vere."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="",
                             SUPPORTO_EMAIL="", SEGNALAZIONI_EMAIL="", AMMINISTRATORI="capo@prova.it", RENDER="",
                             SENTINELLA="", ANTHROPIC_API_KEY="", JACK_TRASLOCO="")  # Niente servizi e dati veri
import asyncio, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import config, due_passaggi, email_sender, main, push, quote_ai, sentinella

conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


S = sentinella
T0 = time.time()

# --- Sotto la soglia: niente avviso
S.azzera()
for _ in range(4):
    S.segnala("server", "risposta 500 su /api/chat")
ver(S.valuta(T0) == [], "4 errori del server: sotto la soglia, nessun avviso")
ver({c["tipo"]: c["livello"] for c in S.riepilogo()["controlli"]}["server"] == "verde", "sotto la soglia resta verde")

# --- Sopra la soglia: UN avviso col riassunto
S.segnala("server", "KeyError su /api/conversazioni/{conv_id} (rotte_chat.py:12)")
a = S.valuta(time.time())
ver(len(a) == 1 and a[0]["tipo"] == "server" and a[0]["push"] and not a[0]["a_posto"], "5 errori: un avviso", a)
ver("5 errori del server negli ultimi 10 minuti" in a[0]["testo"] and "rotte_chat.py:12" in a[0]["testo"], "riassunto con l'ultimo", a[0]["testo"])
ver({c["tipo"]: c["livello"] for c in S.riepilogo()["controlli"]}["server"] == "rosso", "sopra la soglia diventa rosso")

# --- Niente raffiche: altri errori subito dopo non mandano altri avvisi
for _ in range(10):
    S.segnala("server", "risposta 503 su /api/chat")
ver(S.valuta(time.time() + 60) == [], "altri errori nel minuto dopo: nessun altro avviso")
# ...dopo un'ora, se continua sopra la soglia, un promemoria (uno solo)
with S._lock:
    for i in range(5):
        S._eventi["server"].append((time.time() + 3590 + i, "risposta 500 su /api/chat"))
r = S.valuta(time.time() + 3602)
ver(len(r) == 1 and r[0]["tipo"] == "server", "continua dopo un'ora: un altro avviso", r)

# --- Tornato a posto dopo la calma
r = S.valuta(time.time() + 3602 + 16 * 60)
ver(len(r) == 1 and r[0]["a_posto"] and "tornato tutto a posto" in r[0]["testo"] and "errori del server" in r[0]["testo"], "tornato a posto", r)
ver({c["tipo"]: c["livello"] for c in S.riepilogo()["controlli"]}["server"] == "verde", "torna verde")
ver(S.valuta(time.time() + 3602 + 17 * 60) == [], "a posto: nessun altro messaggio")

# --- Le risposte di Jack (servizi AI tutti pieni)
S.azzera()
for _ in range(3):
    S.segnala("ai", "nessun servizio AI libero per rispondere")
ver(S.valuta() == [], "3 risposte non date: sotto la soglia")
S.segnala("ai", "nessun servizio AI libero per rispondere")
a = S.valuta()
ver(len(a) == 1 and a[0]["tipo"] == "ai" and "4 risposte non date" in a[0]["testo"], "4 risposte non date: avviso", a)
src = (pathlib.Path(main.__file__).parent / "ai_router.py").read_text(encoding="utf-8")
ver('sentinella.segnala("ai"' in src and "if not _DI_SERVIZIO.get() and _attesa_posto() is None:" in src,
    "ai_router segnala quando nessun servizio risponde a una persona")

# --- Tipi sconosciuti e testi lunghi: niente errori, testo accorciato
S.azzera()
S.segnala("inventato", "x")
S.segnala("database", "x" * 1000)
ver(len(S.riepilogo()["ultimi"]) == 1 and len(S.riepilogo()["ultimi"][0]["testo"]) <= 200, "tipo sconosciuto ignorato, testo accorciato")

# --- Il middleware: 5xx, eccezioni (senza dati delle persone), Stripe
S.azzera()
from fastapi.responses import JSONResponse


@main.app.get("/__prova_sentinella/{username}")
def _prova(username: str, modo: str = ""):
    if modo == "eccezione":
        raise RuntimeError(f"segreto di {username}")
    return JSONResponse({"x": 1}, status_code=503 if modo == "503" else 200)


c = TestClient(main.app, raise_server_exceptions=False, base_url="https://testserver")
ver(c.get("/__prova_sentinella/mario.rossi").status_code == 200, "rotta di prova")
ver(not S.riepilogo()["ultimi"], "una risposta normale non conta")
ver(c.get("/__prova_sentinella/mario.rossi", params={"modo": "503"}).status_code == 503, "risposta 503")
ver(c.get("/__prova_sentinella/mario.rossi", params={"modo": "eccezione"}).status_code == 500, "eccezione: 500 come prima")
ultimi = S.riepilogo()["ultimi"]
testi = " | ".join(u["testo"] for u in ultimi)
ver(len(ultimi) == 2 and all(u["tipo"] == "server" for u in ultimi), "503 ed eccezione contati come errori del server", testi)
ver("RuntimeError" in testi and "/__prova_sentinella/{username}" in testi and "risposta 503" in testi, "tipo d'errore e schema della pagina", testi)
ver("mario" not in testi and "segreto" not in testi, "niente nomi ne' testo dell'errore nell'avviso", testi)
ver(".py:" not in testi or "test_sentinella" not in testi, "la riga indicata e' solo dentro app/")

S.azzera()
r = c.post("/api/pagamenti/stripe", content=b"{}", headers={"stripe-signature": "t=1,v1=falsa"})
ver(r.status_code == 400 and [u["tipo"] for u in S.riepilogo()["ultimi"]] == ["stripe"], "avviso di Stripe respinto: contato", r.status_code)
ver("STRIPE_WEBHOOK_SECRET" in S.riepilogo()["ultimi"][0]["testo"], "suggerisce di controllare il segreto")
S.azzera()
c.post("/api/pagamenti/stripe", content=b"{}")
ver(not S.riepilogo()["ultimi"], "senza firma di Stripe (chi bussa a caso): non conta")
S.segnala("stripe", "Jack ha risposto 503 a un avviso di Stripe")
S.segnala("stripe", "Jack ha risposto 503 a un avviso di Stripe")
a = S.valuta()
ver(len(a) == 1 and a[0]["tipo"] == "stripe" and "2 avvisi di Stripe non riusciti negli ultimi 60 minuti" in a[0]["testo"], "Stripe: avviso", a)

# --- Database: errori della libreria del database contano anche come «database»
S.azzera()


class APIError(Exception):
    pass


APIError.__module__ = "postgrest.exceptions"
S.errore_imprevisto({"path": "/api/x", "type": "http"}, APIError("dettagli"))
ver(sorted(u["tipo"] for u in S.riepilogo()["ultimi"]) == ["database", "server"], "errore del database: server e database")


class ClientDisconnect(Exception):
    pass


S.azzera()
S.errore_imprevisto({"path": "/api/chat", "type": "http"}, ClientDisconnect())
ver(not S.riepilogo()["ultimi"], "chi chiude la pagina a meta' non e' un guasto")

# Il controllo del database ogni 2 minuti (solo con Supabase): un database che non risponde viene segnalato
S.azzera()
config.SUPABASE_URL, config.SUPABASE_KEY = "https://finto.supabase.co", "chiave-finta"


class _Rotto:
    def table(self, *_):
        raise ConnectionError("non risponde")


S._client_db[0] = _Rotto()
S._ping_database()
S._ultimo_ping["quando"] = 0
S._client_db[0] = _Rotto()
S._ping_database()
ver(S.riepilogo()["ping_database"] is False and len([u for u in S.riepilogo()["ultimi"] if u["tipo"] == "database"]) == 2,
    "database che non risponde: segnalato")
a = S.valuta()
ver(len(a) == 1 and a[0]["tipo"] == "database", "2 controlli falliti: avviso del database", a)
S.azzera()
S._ultimo_ping["quando"] = time.time()
S._ping_database()  # troppo presto: non rilegge
ver(S.riepilogo()["ping_database"] is None, "non rilegge prima di 2 minuti")
config.SUPABASE_URL, config.SUPABASE_KEY = "", ""
S._client_db[0] = None

# --- Tetto di spesa del mese (a stato)
S.azzera()
from app import provider_claude
spesa_vera = provider_claude.spesa
config.ANTHROPIC_API_KEY = "finta"
provider_claude.spesa = lambda: {"dollari": 15.2, "tetto": 15.0, "richieste": 3, "mese": "x"}
S._controlla_tetto()
a = S.valuta()
ver(len(a) == 1 and a[0]["tipo"] == "tetto" and "15.20 $ su 15 $" in a[0]["testo"] and a[0]["push"], "tetto raggiunto: avviso", a)
ver(S.valuta() == [], "tetto: un avviso solo")
provider_claude.spesa = lambda: {"dollari": 0.1, "tetto": 15.0, "richieste": 3, "mese": "y"}
S._controlla_tetto()
a = S.valuta()
ver(len(a) == 1 and a[0]["a_posto"] and a[0]["tipo"] == "tetto", "mese nuovo: tornato a posto", a)
provider_claude.spesa = spesa_vera
config.ANTHROPIC_API_KEY = ""

# --- Quote gratuite finite (informativo: email, niente notifica, niente «a posto»)
S.azzera()
quote_ai.azzera()
quote_ai.riposa("openrouter", None, 3600, "quota del giorno finita")
S._controlla_quote()
a = S.valuta()
ver(len(a) == 1 and a[0]["tipo"] == "quote" and not a[0]["push"] and "openrouter" in a[0]["testo"], "quota finita: avviso informativo", a)
ver({c["tipo"]: c["livello"] for c in S.riepilogo()["controlli"]}["quote"] == "informativo", "quota finita: giallo nella pagina")
quote_ai.azzera()
S._controlla_quote()
ver(S.valuta() == [], "quota tornata: nessun «a posto»")

# --- Quando partono gli avvisi
S.azzera()
os.environ["RENDER"] = ""
ver(not S.invio_attivo(), "sul PC: avvisi spenti")
os.environ["RENDER"] = "true"
ver(S.invio_attivo(), "su Render: avvisi accesi")
os.environ["SENTINELLA"] = "0"
ver(not S.invio_attivo(), "SENTINELLA=0 li spegne")
os.environ["SENTINELLA"] = ""
os.environ["JACK_AMBIENTE"] = "prova"
ver(not S.invio_attivo(), "il Jack di prova non avvisa")
os.environ["JACK_AMBIENTE"] = ""

# --- Email e notifiche (finte): a chi gestisce Jack, con il testo sicuro
email_mandate, push_mandate = [], []


async def invia_email_finta(dest, oggetto, corpo, allegati=None):
    email_mandate.append((dest, oggetto, corpo))

email_sender.invia_email = invia_email_finta
email_sender.servizio_configurato = lambda: "brevo"
config.SEGNALAZIONI_EMAIL = "jack@prova.it"
push.qualche_via = lambda: True
push.manda = lambda u, t, c, url="/", extra=None: push_mandate.append((u, t, c)) or 1


async def giro_e_attesa():
    a = await S.giro()
    await asyncio.gather(*list(S._COMPITI), return_exceptions=True)
    return a

S.azzera()
for _ in range(5):
    S.segnala("server", "risposta 500 su /api/<b>chat</b>")
avvisi = asyncio.run(giro_e_attesa())
ver(len(avvisi) == 1, "il giro trova l'avviso")
ver(email_mandate and email_mandate[-1][0] == "jack@prova.it" and "Server" in email_mandate[-1][1], "email a chi gestisce Jack", email_mandate)
ver(email_mandate and "<b>chat</b>" not in email_mandate[-1][2] and "&lt;b&gt;" in email_mandate[-1][2], "testo dell'email senza HTML")
nomi = sorted({u for u, _, _ in push_mandate})
ver(nomi == ["gianluca.neroni", "lorenzo.cruciani"], "notifica ai dispositivi di chi gestisce (solo nomi utente)", nomi)
ver(push_mandate and push_mandate[0][1].startswith("⚠️"), "titolo della notifica", push_mandate)
ver(S.riepilogo()["avvisi_mandati"] and S.riepilogo()["email"] and S.riepilogo()["notifiche"], "la pagina sa dove arrivano")
os.environ["RENDER"] = ""
email_mandate.clear()
S.azzera()
for _ in range(5):
    S.segnala("server", "x")
asyncio.run(giro_e_attesa())
ver(not email_mandate, "invio spento: nessuna email")

# --- Il giro parte quando il server si accende (dal middleware), senza un «startup» in piu'
ver("_avvia" not in [f.__name__ for f in main.app.router.on_startup], "nessun avvio in piu' per la sentinella")


async def _accensione():
    async def finta(scope, receive, send):
        return None
    S._avviata[0] = False
    await S._Guardiano(finta)({"type": "lifespan"}, None, None)
    partito = S._avviata[0] and any(not t.done() for t in S._COMPITI)
    for t in list(S._COMPITI):
        t.cancel()
    await asyncio.sleep(0)
    return partito

ver(asyncio.run(_accensione()), "all'accensione del server parte il giro della sentinella")

# --- La pagina di gestione: solo per chi gestisce
email_sender.servizio_configurato = lambda: ""


def cliente(email):
    cl = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    ver(cl.post("/registrati", data={"accetto": "1", "email": email, "password": "segreta123"}).status_code == 303, f"registrazione {email}")
    return cl


capo, mario = cliente("capo@prova.it"), cliente("mario.rossi@prova.it")
nome_capo = capo.get("/api/whoami").json()["username"]
due_passaggi.conferma(nome_capo, due_passaggi._codice(due_passaggi.inizia(nome_capo)[0], int(time.time() // 30)))  # senza, la Gestione non si apre
ver(mario.get("/api/gestione/controlli").status_code == 403, "utente normale respinto")
S.azzera()
S.segnala("ai", "nessun servizio AI libero per rispondere")
d = capo.get("/api/gestione/controlli").json()
ver({c["tipo"] for c in d["controlli"]} == set(S.CONTROLLI) and all(c["livello"] in ("verde", "rosso", "informativo") for c in d["controlli"]),
    "tutti i controlli con il loro colore", d)
ver(d["ultimi"] and d["ultimi"][0]["nome"] == "Risposte di Jack", "ultimi problemi con il nome del controllo")
ver(d["invio_attivo"] is False, "sul PC la pagina dice che gli avvisi sono spenti")

js = (pathlib.Path(main.__file__).resolve().parent.parent / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver("/api/gestione/controlli" in js and 'ui.gruppo("Controlli"' in js, "la sezione Controlli nella pagina di gestione")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
print("TUTTO OK" if not conti["fail"] else "QUALCOSA NON VA")
sys.exit(1 if conti["fail"] else 0)
