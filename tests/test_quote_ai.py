"""Quote e salute dei servizi AI gratuiti (app/quote_ai.py): Jack sa PRIMA di chiamare se un modello puo' rispondere.
- quota del giorno finita: tutto il servizio (OpenRouter, Cloudflare) o il modello riposa fino a mezzanotte UTC; Cloudflare,
  che non riparte a mezzanotte, si riprova ogni mezz'ora;
- quota del minuto: riposa per il Retry-After;
- modello guasto (NVIDIA «DEGRADED», 404): mezz'ora;
- richiesta troppo grande (Groq 413): le richieste grandi non ci vanno piu', quelle piccole si';
- intestazioni con la quota a zero: riposa subito, senza aspettare il rifiuto;
- nelle riserve: chi riposa non viene chiamato (niente tentativi persi) e chi risponde lo fa al primo colpo.
Nessuna chiamata vera: tutto finto."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="")
import httpx
from app import ai_router, config, provider_ai, quote_ai, titolo_chat
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


ORA = [1_000_000.0]
quote_ai._ora = lambda: ORA[0]

# --- tempi scritti dai servizi
ver(quote_ai._secondi("12") == 12 and quote_ai._secondi("2m59.5s") == 179.5 and quote_ai._secondi("7.66s") == 7.66
    and abs(quote_ai._secondi("350ms") - 0.35) < 1e-9 and quote_ai._secondi("1h2m") == 3720 and quote_ai._secondi("boh") is None
    and quote_ai._secondi(None) is None, "tempi di attesa letti in tutti i formati")

# --- quota del giorno: OpenRouter e Cloudflare riposano interi, il primo fino a mezzanotte UTC
ver(quote_ai.da_errore("openrouter", "a:free", 429, "Rate limit exceeded: free-models-per-day") == "giorno", "429 del giorno riconosciuto")
ver(not quote_ai.disponibile("openrouter") and not quote_ai.disponibile("openrouter", "altro:free"), "OpenRouter intero a riposo")
ORA[0] += quote_ai._a_mezzanotte_utc() + 10
ver(quote_ai.disponibile("openrouter", "altro:free"), "dopo mezzanotte UTC si riprova")
ver(quote_ai.da_errore("cloudflare", "@cf/x", 429, "you have used up your daily free allocation of 10,000 neurons") == "giorno"
    and not quote_ai.disponibile("cloudflare", "@cf/y"), "Cloudflare: neuroni del giorno finiti, tutto il servizio riposa")
ORA[0] += 29 * 60 + 50
ver(not quote_ai.disponibile("cloudflare", "@cf/y") and quote_ai.a_riposo("cloudflare") == "quota del giorno finita",
    "...per mezz'ora, e in Gestione si legge perche'")
ver(quote_ai.prossimo_risveglio(20) is None, "ma nessuno aspetta la sua mezz'ora: non si sa se e' tornato")
ORA[0] += 15
ver(quote_ai.disponibile("cloudflare", "@cf/y"), "poi si riprova, senza aspettare mezzanotte: torna quando vuole, ore dopo averla finita")
ver(quote_ai.da_errore("cloudflare", "@cf/x", 429, "you have used up your daily free allocation of 10,000 neurons") == "giorno"
    and not quote_ai.disponibile("cloudflare", "@cf/y"), "ancora finita: un'altra mezz'ora")

# --- quota del minuto: Retry-After
ver(quote_ai.da_errore("groq", "qwen", 429, "rate limit reached", {"retry-after": "20"}) == "minuto", "429 del minuto")
ver(not quote_ai.disponibile("groq", "qwen") and quote_ai.disponibile("groq", "gpt-oss"), "riposa solo quel modello")
ORA[0] += 21
ver(quote_ai.disponibile("groq", "qwen"), "dopo il Retry-After torna")

# --- modello guasto
ver(quote_ai.da_errore("nvidia_nim", "nvidia/ultra", 400,
                       '{"detail":"Function id \'x\': DEGRADED function cannot be invoked"}') == "guasto", "NVIDIA DEGRADED = guasto")
ver(not quote_ai.disponibile("nvidia_nim", "nvidia/ultra"), "il modello guasto riposa")
ORA[0] += 29 * 60
ver(not quote_ai.disponibile("nvidia_nim", "nvidia/ultra"), "...per mezz'ora")
ORA[0] += 2 * 60
ver(quote_ai.disponibile("nvidia_nim", "nvidia/ultra"), "dopo mezz'ora si riprova")
ver(quote_ai.da_errore("x", "m", 400, "invalid tool schema") == "richiesta" and quote_ai.disponibile("x", "m"),
    "un 400 qualsiasi (strumenti non accettati) non mette a riposo")

# --- troppo grande
ver(quote_ai.da_errore("groq", "qwen", 413, "Request too large", None, 40_000) == "troppo_grande", "413 = troppo grande")
ver(quote_ai.da_errore("mistral", "mistral-medium", 402, "payment required") == "chiave" and not quote_ai.disponibile("mistral", "mistral-large"),
    "402 (serve un piano a pagamento): tutto il servizio riposa, non si riprova a ogni messaggio")
ver(quote_ai.a_riposo("mistral") == quote_ai.SERVE_PAGARE, "e in Gestione si legge il motivo", quote_ai.a_riposo("mistral"))
ver(not quote_ai.disponibile("groq", "qwen", 40_000) and not quote_ai.disponibile("groq", "qwen", 50_000)
    and quote_ai.disponibile("groq", "qwen", 5_000), "le richieste grandi no, quelle piccole si'")
ORA[0] += quote_ai.RICORDA_TROPPO_GRANDE + 1
ver(quote_ai.disponibile("groq", "qwen", 40_000), "dopo un'ora si riprova anche grande")

# --- intestazioni con la quota a zero, dopo una risposta riuscita
quote_ai.da_risposta("groq", "llama", {"x-ratelimit-remaining-requests": "0", "x-ratelimit-reset-requests": "2m"})
ver(not quote_ai.disponibile("groq", "llama") and quote_ai.usati_oggi("groq") >= 1, "quota a zero nelle intestazioni: riposa subito")
ORA[0] += 121
ver(quote_ai.disponibile("groq", "llama"), "...per il tempo scritto dal servizio")
quote_ai.da_risposta("groq", "llama", {"x-ratelimit-remaining-requests": "500"})
ver(quote_ai.disponibile("groq", "llama"), "con quota libera non riposa")
ver(quote_ai.dimensione([{"role": "user", "content": "ciao"}], [{"a": 1}]) > 4, "dimensione della richiesta")

# --- nelle riserve: chi riposa non si chiama
quote_ai.azzera()
quote_ai._ora = lambda: ORA[0]


class Servizio:
    def __init__(self, id_):
        self.id = id_


chiamati = []


def risposta(status, testo="", intestazioni=None):
    r = httpx.Response(status, text=testo, headers=intestazioni or {}, request=httpx.Request("POST", "https://finto"))
    return httpx.HTTPStatusError("errore", request=r.request, response=r)


async def chiama_finta(provider, messages, scelto, con_strumenti, timeout=40):
    chiamati.append((provider.id, scelto))
    if provider.id == "nvidia_nim":
        raise risposta(400, '{"detail":"DEGRADED function cannot be invoked"}')
    if provider.id == "cloudflare":
        raise risposta(429, "daily free allocation of neurons used")
    return {"choices": [{"message": {"role": "assistant", "content": "Ciao!"}}]}


async def modelli_finti(provider):
    return ["m1"]

ai_router._servizi_di_riserva = lambda: [Servizio("nvidia_nim"), Servizio("cloudflare"), Servizio("groq")]
ai_router._modelli_per = lambda pid, modelli, categoria, quanti=2: ["m1"]
provider_ai.modelli_disponibili = modelli_finti
provider_ai.chiama = chiama_finta
ai_router._GEMELLI_NVIDIA.clear()
domanda = [{"role": "user", "content": "ciao"}]
r = asyncio.run(ai_router._chiama_con_riserve(domanda, ai_router.MODELLO_GENERICO, None))
ver(r["choices"][0]["message"]["content"] == "Ciao!", "la prima volta: guasti scoperti, risponde Groq", r)
prima = list(chiamati)
chiamati.clear()
r = asyncio.run(ai_router._chiama_con_riserve(domanda, ai_router.MODELLO_GENERICO, None))
ver(chiamati == [("groq", "m1")], "la seconda volta: niente tentativi persi su NVIDIA guasto e Cloudflare finito", (prima, chiamati))
ver({x["servizio"] for x in quote_ai.riepilogo()["riposano"]} == {"nvidia_nim", "cloudflare"}, "riepilogo: chi riposa e perche'",
    quote_ai.riepilogo())

# --- Groq manda la risposta a pezzi (solo quando c'e' qualcuno che guarda): le prime parole si vedono subito
quote_ai.azzera()
chiamati.clear()
a_pezzi = []


async def flusso_finto(payload, headers, url=""):
    a_pezzi.append((url, payload["model"], bool(payload.get("tools"))))
    ai_router._evento("testo", "Ciao")
    ai_router._evento("testo", " a pezzi!")
    return {"choices": [{"message": {"role": "assistant", "content": "Ciao a pezzi!"}}]}

ai_router._chiama_openrouter_stream = flusso_finto


class Groq:
    id = "groq"
    base_url = "https://api.groq.com/openai/v1"
    chiave = staticmethod(lambda: "k")
    intestazioni_extra = staticmethod(lambda: {})

ai_router._servizi_di_riserva = lambda: [Groq()]
visti = []


async def con_chi_guarda():
    ai_router._EVENTI.set(lambda tipo, dato: visti.append((tipo, dato)))
    return await ai_router._chiama_con_riserve(domanda, ai_router.MODELLO_GENERICO, [{"type": "function", "function": {"name": "x"}}])

r = asyncio.run(con_chi_guarda())
ver(a_pezzi == [("https://api.groq.com/openai/v1/chat/completions", "m1", True)] and not chiamati,
    "Groq con qualcuno che guarda: risposta a pezzi, con gli strumenti", (a_pezzi, chiamati))
ver([d for t_, d in visti if t_ == "testo"] == ["Ciao", " a pezzi!"] and r["choices"][0]["message"]["content"] == "Ciao a pezzi!",
    "i pezzi arrivano una volta sola (non anche la risposta intera alla fine)", visti)
a_pezzi.clear()
r = asyncio.run(ai_router._chiama_con_riserve(domanda, ai_router.MODELLO_GENERICO, None))
ver(not a_pezzi and chiamati == [("groq", "m1")], "senza nessuno che guarda (servizio): risposta intera, come prima", (a_pezzi, chiamati))

# --- titoli e riassunti: prima le riserve, il gratuito di OpenRouter resta alle risposte vere
chiamati.clear()
openrouter = []


async def openrouter_finto(messages, model, tools):
    openrouter.append(model)
    return {"choices": [{"message": {"role": "assistant", "content": "da OpenRouter"}}]}

ai_router._chiama_openrouter = openrouter_finto
config.OPENROUTER_API_KEY = "finta"
ai_router._servizi_di_riserva = lambda: [Servizio("groq")]
testo = asyncio.run(ai_router.chiamata_di_servizio([{"role": "user", "content": "riassumi"}]))
ver(testo == "Ciao!" and not openrouter and chiamati == [("groq", "m1")], "servizio: risponde la riserva, OpenRouter non si tocca",
    (testo, openrouter, chiamati))
titolo = asyncio.run(titolo_chat.genera([{"role": "user", "content": "ricetta della carbonara"}]))
ver(not openrouter and titolo == "Ciao!", "titolo: idem", (titolo, openrouter))
r = asyncio.run(ai_router._chiama_con_riserve(domanda, ai_router.MODELLO_GENERICO, None))
ver(openrouter == [ai_router.MODELLO_GENERICO], "una risposta vera parte ancora da OpenRouter", openrouter)
openrouter.clear()
quote_ai.riposa("groq", None, 600, "prova")
testo = asyncio.run(ai_router.chiamata_di_servizio([{"role": "user", "content": "riassumi"}]))
ver(testo == "da OpenRouter", "servizio con le riserve ferme: OpenRouter per ultimo, ma risponde", testo)
config.OPENROUTER_API_KEY = ""

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
