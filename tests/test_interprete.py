import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", OPENROUTER_API_KEY="", SECRET_KEY="prova-interprete")  # Niente servizi veri nelle prove
"""Interprete a tavola: lingue, traduzione (servizi finti, in ordine dal più capiente), tetto del giorno,
voce madrelingua e pagine /api/interprete/*. Nessuna AI vera viene chiamata."""
import asyncio, pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from fastapi.testclient import TestClient
from app import auth, config, interprete, main, provider_ai, users
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))
config.SECRET_KEY = "prova-interprete"

# --- Servizi finti
chiamate = []
guasti = set()
risposte = {}


class Fornitore:
    def __init__(self, pid): self.id = pid


async def chiama_finta(provider, messaggi, modello, strumenti, timeout=0, extra=None):
    chiamate.append((provider.id, modello, messaggi, extra))
    if provider.id in guasti:
        raise httpx.ConnectError("giù")
    return {"testo": risposte.get(provider.id, "Hello, how are you?")}


provider_ai.provider_configurati = lambda: [Fornitore("groq"), Fornitore("cloudflare"), Fornitore("gemini")]
provider_ai.chiama = chiama_finta
provider_ai.testo_risposta = lambda r: r["testo"]

voci = []


class Comunica:
    def __init__(self, testo, voce): voci.append((testo, voce))

    async def stream(self):
        yield {"type": "WordBoundary"}
        yield {"type": "audio", "data": b"ID3mp3"}


sys.modules["edge_tts"] = types.SimpleNamespace(Communicate=Comunica)
corri = asyncio.run

# --- Lingue
el = interprete.elenco()
ok(len(el) >= 18 and {"it", "en", "ar", "zh", "sq", "uk"} <= {l["id"] for l in el}, "18 lingue, anche albanese, ucraino, arabo, cinese")
ok(all(l["riconosci"].startswith(l["id"]) for l in el), "ogni lingua ha il suo codice per il riconoscimento")
js = pathlib.Path("static/ascolto.js").read_text(encoding="utf-8")
ok(all(f'{l["id"]}: "{l["riconosci"]}"' in js for l in el), "il microfono del telefono capisce tutte le lingue dell'interprete")

# --- Traduzione
t = corri(interprete.traduci("Ciao, come stai?", "it", "en"))
ok(t == "Hello, how are you?" and chiamate[0][0] == "cloudflare", "traduce col servizio più capiente (Cloudflare) per primo")
ok("Inglese" in chiamate[0][2][0]["content"] and chiamate[0][2][1]["content"] == "Ciao, come stai?"
   and chiamate[0][3]["temperature"] <= 0.3, "istruzioni da interprete, la frase così com'è")
guasti.add("cloudflare"); chiamate.clear()
t = corri(interprete.traduci("Ciao", "it", "en"))
ok([c[0] for c in chiamate] == ["cloudflare", "groq"] and t, "se Cloudflare è giù passa a Groq")
guasti.clear(); risposte["cloudflare"] = '<think>ragiono</think> Traduzione: «Bonjour»'
ok(corri(interprete.traduci("Buongiorno", "it", "fr")) == "Bonjour", "toglie ragionamenti, «Traduzione:» e virgolette")
risposte.clear(); chiamate.clear()
ok(corri(interprete.traduci("Ciao", "it", "it")) == "Ciao" and not chiamate, "stessa lingua: nessuna chiamata")
for testo, da, a in (("Ciao", "it", "xx"), ("   ", "it", "en")):
    try:
        corri(interprete.traduci(testo, da, a)); ok(False, "doveva rifiutare")
    except interprete.ErroreInterprete:
        ok(True, f"rifiutato: {testo!r} {da}->{a}")
guasti.update({"cloudflare", "groq", "gemini"})
try:
    corri(interprete.traduci("Ciao", "it", "en")); ok(False, "doveva fallire")
except interprete.ErroreInterprete as e:
    ok("riprova" in str(e), "tutti giù: messaggio chiaro")
guasti.clear()
corri(interprete.traduci("x" * 5000, "it", "en"))
ok(len(chiamate[-1][2][1]["content"]) == interprete.MASSIMO_TESTO, "frasi troppo lunghe tagliate")

# --- Voce
audio = corri(interprete.parla("Hola", "es"))
ok(audio == b"ID3mp3" and voci[-1] == ("Hola", "es-ES-ElviraNeural"), "voce madrelingua di Edge")

# --- Tetto del giorno
interprete._usati.clear()
ok(all(interprete.conta("tetto") for _ in range(interprete.TETTO_GIORNO)) and not interprete.conta("tetto"), "tetto del giorno")
interprete._usati["tetto"] = ("2000-01-01", interprete.TETTO_GIORNO)
ok(interprete.conta("tetto"), "il giorno dopo riparte")

# --- Pagine
users.registra("ines", "ines@esempio.it", "UnaPasswordLunga9", confermata=True)
web = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
ok(web.get("/api/interprete/lingue").status_code == 401, "senza accesso niente interprete")
web.cookies.set(auth.COOKIE_NAME, auth.create_session_token("ines"))
H = {"Origin": "https://testserver"}
r = web.get("/api/interprete/lingue")
ok(r.status_code == 200 and len(r.json()["lingue"]) == len(interprete.LINGUE), "elenco delle lingue")
r = web.post("/api/interprete/traduci", json={"testo": "Ciao", "da": "it", "a": "en"}, headers=H)
ok(r.status_code == 200 and r.json()["traduzione"] == "Hello, how are you?", "traduce dalla pagina")
r = web.post("/api/interprete/traduci", json={"testo": "Ciao", "da": "it", "a": "klingon"}, headers=H)
ok(r.status_code == 400, "lingua sbagliata: 400")
interprete._usati["ines"] = (__import__("time").strftime("%Y-%m-%d"), interprete.TETTO_GIORNO)
r = web.post("/api/interprete/traduci", json={"testo": "Ciao", "da": "it", "a": "en"}, headers=H)
ok(r.status_code == 429 and "domani" in r.json()["error"], "oltre il tetto: riprende domani")
r = web.post("/api/interprete/parla", json={"testo": "Hello", "lingua": "en"}, headers=H)
ok(r.status_code == 200 and r.headers["content-type"] == "audio/mpeg" and r.content == b"ID3mp3", "voce dalla pagina")
r = web.post("/api/interprete/parla", json={"testo": "Hello", "lingua": "xx"}, headers=H)
ok(r.status_code == 503, "voce: lingua sbagliata rifiutata")
html = pathlib.Path("static/chat.html").read_text(encoding="utf-8")
ok("data-interprete" not in html and "/static/interprete.js" not in html, "«Interprete» tolto dal menu + (19/12)")
print("tutto ok")
