"""Il Jack vero (server intero) su un computer usa e getta: account finto, niente database, e le domande all'AI alla staffetta (cervello.py)."""
import json
import os
import pathlib
import sys
import tempfile
import threading
import time
import types

RADICE = pathlib.Path(os.environ["RADICE"]).resolve()
sys.path.insert(0, str(RADICE))
os.chdir(tempfile.mkdtemp())   # nessun .env in giro
for nome in ("OPENROUTER_API_KEY", "GROQ_API_KEY", "MISTRAL_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY",
             "SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI", "BREVO_API_KEY", "BRAVE_API_KEY", "GITHUB_TOKEN"):
    os.environ[nome] = ""
PORTA, PORTA_AI = int(os.environ["PORTA"]), int(os.environ.get("PORTA_AI", "8899"))
os.environ.update(SECRET_KEY="prova-ai-prova-ai", NVIDIA_NIM_API_KEY="staffetta", JACK_PC_DATI=tempfile.mkdtemp(), SITE_URL=f"http://127.0.0.1:{PORTA}")
USCITA = pathlib.Path(os.environ["USCITA"]).resolve()

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import ai_router, collegamento_pc, config, main, piani, provider_ai, rotte_chat, scelta_ai, users  # noqa: E402

assert not config.SUPABASE_URL and not config.GROQ_API_KEY and not config.OPENROUTER_API_KEY

# La staffetta aggiunge qualche secondo a ogni domanda: qui i limiti di attesa sono larghi, e quel tempo si toglie dai conti.
paziente = types.SimpleNamespace(**{k: getattr(httpx, k) for k in dir(httpx) if not k.startswith("__")})
paziente.Timeout = lambda *a, **k: httpx.Timeout(900, connect=20)
ai_router.httpx = paziente
for nome in ("ATTESA_PRIMA_PAROLA", "FRETTA_A_META", "DURATA_MASSIMA", "TEMPO_PERSO_CHAT", "TEMPO_PERSO_CODE", "TEMPO_PERSO_LAVORO"):
    if hasattr(ai_router, nome):
        setattr(ai_router, nome, 3600)
if hasattr(ai_router, "RICHIAMA_A_META"):   # se no a ogni domanda ne partirebbero due
    ai_router.RICHIAMA_A_META, ai_router.POI_UN_ALTRA = dict.fromkeys(ai_router.RICHIAMA_A_META, 3600), 3600
for nome in ("PAZIENZA", "ATTESA"):
    if hasattr(scelta_ai, nome):
        setattr(scelta_ai, nome, dict.fromkeys(getattr(scelta_ai, nome), 3600))
# L'AI piena per un attimo la richiama la staffetta: qui nessuno riposa (nel Jack vero ci pensa quote_ai, a passi di pochi secondi).
from app import quote_ai  # noqa: E402
for modulo, nomi in ((quote_ai, ("RIPOSO_MINUTO", "RIPOSO_SERVER")), (ai_router, ("RIPOSO_MODELLO",))):
    for nome in nomi:
        if hasattr(modulo, nome):
            setattr(modulo, nome, 0)
for p in provider_ai.PROVIDERS:
    if p.id == "nvidia_nim":
        p.base_url = f"http://127.0.0.1:{PORTA_AI}/nvidia/v1"

piani.ammette = lambda _u, _c: True
piani._senza_limiti = lambda _u: True
try:
    from app import sono_io
    sono_io.nuovo = lambda: ("", "")
    sono_io.aspetta = lambda _s: False
except ImportError:
    pass


try:   # il secondo sguardo prima di dire «fatto»: la staffetta e' piu' lenta di un'AI vera, e si aspetta
    from app import controllo_finale
    controllo_finale.TEMPO = 3600
except ImportError:
    pass


# Le domande corte dell'app («dove va ognuno di questi file?») hanno 20-28 secondi: qui la staffetta da sola ne prende 25, e restavano tutte senza risposta, con la versione nuova e con quella pubblicata (26/12/2026).
if hasattr(ai_router, "_una_riga"):
    vera_riga = ai_router._una_riga

    async def riga_con_calma(messages, *a, **k):
        a = list(a)
        if len(a) > 1:
            a[1] = 900
        else:
            k["tempo"] = 900
        return await vera_riga(messages, *a, **k)
    ai_router._una_riga = riga_con_calma


async def senza_titolo(*_a, **_k):   # il titolo della chat e' una domanda in piu' all'AI: qui non serve
    return "Prova"
rotte_chat._genera_e_salva_titolo = senza_titolo

vera_chiama = provider_ai.chiama


async def con_calma(provider, messages, model, tools, timeout=120, extra=None):   # qualche secondo della staffetta non e' un'AI lenta: sul primo giro due domande sono rimaste senza strumenti per questo
    return await vera_chiama(provider, messages, model, tools, timeout=900, extra=extra)
provider_ai.chiama = con_calma

ferro = threading.Lock()


def segna(**cosa):
    with ferro, open(USCITA / "passi.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(cosa, ensure_ascii=False, default=str) + "\n")


vera, vero_chiedi = ai_router._esegui_chiamata, collegamento_pc.chiedi


async def con_diario(stato, call):
    n, t = len(stato["messages"]), time.time()
    try:
        return await vera(stato, call)
    finally:
        esiti = [m.get("content") for m in stato["messages"][n:] if m.get("role") == "tool"]
        segna(tipo="strumento", quando=t, secondi=round(time.time() - t, 2), nome=call["function"]["name"], argomenti=call["function"]["arguments"], esito=esiti)


async def chiedi(utente, pc_id, azione, argomenti=None, *a, **k):
    t, esito = time.time(), None
    try:
        esito = await vero_chiedi(utente, pc_id, azione, argomenti, *a, **k)
        return esito
    finally:
        corto = {x: (v if len(str(v)) < 1500 else str(v)[:1500] + "…") for x, v in (esito or {}).items()} if isinstance(esito, dict) else str(esito)[:500]
        segna(tipo="pc", quando=t, secondi=round(time.time() - t, 2), azione=azione,
              argomenti={x: v for x, v in (argomenti or {}).items() if x not in ("chat", "titolo")}, esito=corto)


if False:   # i siti finti: il motore di ricerca li deve trovare (siti_finti.py)
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import siti_finti
    from app import search
    Vero = search.DDGS

    class Finto:
        def __init__(self, *a, **k):
            self.vero = Vero(*a, **k)

        def text(self, query, *a, **k):
            segna(tipo="ricerca", quando=time.time(), parole=str(query)[:200])
            return siti_finti.risultati(query) or self.vero.text(query, *a, **k)

        def __getattr__(self, nome):
            return getattr(self.vero, nome)
    search.DDGS = Finto

ai_router._esegui_chiamata = con_diario
collegamento_pc.chiedi = chiedi
users.registra("prova", "prova@example.com", "password123", confermata=True)
print("Jack pronto,", RADICE, flush=True)
uvicorn.run(main.app, host="127.0.0.1", port=PORTA, log_level="warning", lifespan="off")
