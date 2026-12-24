"""I neuroni gratuiti di Cloudflare (app/neuroni.py): 10.000 nelle ultime 24 ore, in comune fra tutto Jack.
- si contano le AI (anche a pezzi, anche fermate a meta'), il significato, le foto, la voce;
- le AI e le foto si fermano un po' prima: gli ultimi restano al confronto per significato e alla voce;
- se il servizio dice «finiti» quando il conto ci era vicino, il conto si corregge; se era lontano no (li ha usati qualcun altro);
- un riavvio non azzera il conto, e il salvataggio e' raro.
Nessuna chiamata vera: tutto finto."""
import asyncio, base64, functools, json, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="finta",
                  CLOUDFLARE_ACCOUNT_ID="finto", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="")
import httpx
from app import ai_router, config, generatore, interprete, memoria_semantica, neuroni, preferenze, provider_ai, quote_ai, voce
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


GEMMA, SIGNIFICATO = "@cf/google/gemma-4-26b-a4b-it", "@cf/baai/bge-m3"
ORA = [1_000_000.0 * 3600]
neuroni._adesso = lambda: int(ORA[0] // 3600)


def azzera(usati: float = 0) -> None:
    neuroni.azzera()
    quote_ai.azzera()
    neuroni._aggiungi(usati)


# --- il conto
azzera()
neuroni.segna(GEMMA, 1_000_000, 0)
ver(neuroni.usati() == 9_091, "un milione di token letti costa quanto dice il listino", neuroni.usati())
neuroni.segna(GEMMA, 5, 5, {"prompt_tokens": 0, "completion_tokens": 100_000})
ver(round(neuroni.usati() - 9_091) in (2727, 2728), "se il servizio dichiara i token si usano quelli", neuroni.usati())
ORA[0] += 24 * 3600
ver(neuroni.usati() > 11_000, "dopo 24 ore giuste contano ancora: non si sa in che minuto sono stati usati")
ORA[0] += 3600
ver(neuroni.usati() == 0, "all'ora dopo non contano piu'")

# --- chi si ferma e quando
azzera(9_400)
ver(quote_ai.disponibile("cloudflare", GEMMA) and neuroni.basta_per_gli_indici(), "finche' c'e' posto lavorano tutti")
neuroni._aggiungi(150)
ver(not quote_ai.disponibile("cloudflare", GEMMA) and not quote_ai.disponibile("cloudflare", "@cf/un-modello-nuovo"), "vicino alla fine le AI si fermano")
ver(quote_ai.disponibile("cloudflare", SIGNIFICATO) and quote_ai.disponibile("cloudflare", "@cf/openai/whisper-large-v3-turbo")
    and quote_ai.disponibile("cloudflare") and quote_ai.disponibile("groq", "openai/gpt-oss-120b"), "il significato, la voce e gli altri servizi no")
neuroni._aggiungi(300)
ver(not neuroni.basta_per_gli_indici() and quote_ai.disponibile("cloudflare", SIGNIFICATO), "gli ultimi sono per le domande di adesso, non per le chat vecchie")

# --- il servizio dice «finiti»
azzera(8_000)
quote_ai.da_errore("cloudflare", GEMMA, 429, "you have used up your daily free allocation of 10,000 neurons")
ver(round(neuroni.usati()) == 10_000 and not neuroni.basta_per(GEMMA), "il conto era basso: si corregge", neuroni.usati())
azzera(300)
quote_ai.da_errore("cloudflare", GEMMA, 429, "you have used up your daily free allocation of 10,000 neurons")
ver(round(neuroni.usati()) == 300 and quote_ai.a_riposo("cloudflare") == "quota del giorno finita", "li ha usati qualcun altro: il conto resta, il servizio riposa")

# --- le chiamate vere (finte) si contano
RIGHE: list[str] = []
CHIESTE: list[str] = []


def servizio(r: httpx.Request) -> httpx.Response:
    CHIESTE.append(r.url.path)
    if "bge-m3" in r.url.path:
        return httpx.Response(200, json={"result": {"data": [[1.0, 0.0]] * len(json.loads(r.content)["text"])}})
    if "whisper" in r.url.path:
        return httpx.Response(200, json={"result": {"text": "Ciao Jack", "transcription_info": {"language": "it", "duration": 60}}})
    if "flux" in r.url.path:
        return httpx.Response(200, json={"result": {"image": base64.b64encode(b"\xff\xd8finta").decode()}})
    if json.loads(r.content).get("stream"):
        return httpx.Response(200, text="\n".join(RIGHE), headers={"content-type": "text/event-stream"})
    return httpx.Response(200, json={"choices": [{"message": {"content": "Ciao"}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}})


httpx.AsyncClient = functools.partial(httpx.AsyncClient, transport=httpx.MockTransport(servizio))
httpx.post = lambda url, **k: servizio(httpx.Request("POST", url, json={}))
CF = next(p for p in provider_ai.provider_configurati() if p.id == "cloudflare")
URL = f"{CF.base_url}/chat/completions"


def riga(**delta) -> str:
    return "data: " + json.dumps({"choices": [{"delta": delta}]})


def a_pezzi(righe: list[str]) -> float:
    azzera()
    RIGHE[:] = righe
    try:
        asyncio.run(ai_router._chiama_openrouter_stream({"model": GEMMA, "messages": [{"role": "user", "content": "x" * 3300}]}, {}, url=URL))
    except ai_router.AIRouterError:
        pass
    return round(neuroni.usati(), 2)


stimati = a_pezzi([riga(content="y" * 3300), "data: [DONE]"])
ver(stimati == round((1000 * 9_091 + 1000 * 27_273) / 1e6, 2), "a pezzi, senza dichiarazione: la lunghezza dei testi", stimati)
dichiarati = a_pezzi([riga(content="y" * 33), "data: " + json.dumps({"choices": [], "usage": {"prompt_tokens": 2000, "completion_tokens": 10}}), "data: [DONE]"])
ver(dichiarati == round((2000 * 9_091 + 10 * 27_273) / 1e6, 2), "a pezzi, coi token dichiarati in fondo", dichiarati)
ver(a_pezzi([riga(content="y" * 3300), 'data: {"error": {"message": "caduta"}}']) == stimati, "una risposta caduta a meta' li ha usati lo stesso")

azzera()
asyncio.run(provider_ai.chiama(CF, [{"role": "user", "content": "ciao"}], GEMMA, None))
ver(round(neuroni.usati(), 2) == round((1000 * 9_091 + 100 * 27_273) / 1e6, 2), "una risposta intera", neuroni.usati())

azzera()
ver(asyncio.run(memoria_semantica.vettori(["quanto dura la garanzia"])) and 0 < neuroni.usati() < 0.1, "il significato di una domanda costa quasi niente", neuroni.usati())
azzera()
asyncio.run(voce._trascrivi_cloudflare(b"audio", "it"))
ver(neuroni.usati() == neuroni.VOCE_AL_MINUTO, "un minuto di voce", neuroni.usati())

# --- finiti: niente foto e niente interprete su quel servizio, senza nemmeno chiamarlo
azzera(9_700)
CHIESTE.clear()
ver(generatore._cloudflare("un gatto", 1024, 1024) is None and not CHIESTE, "foto: si passa subito all'altro servizio", CHIESTE)
try:
    asyncio.run(interprete.traduci("buongiorno", "it", "en"))
    tradotta = True
except interprete.ErroreInterprete:
    tradotta = False
ver(not tradotta and not CHIESTE, "interprete: chi e' finito non si chiama", CHIESTE)

# --- il riavvio
azzera(1_234)
scritture = []
vera = preferenze.aggiorna_interni
preferenze.aggiorna_interni = lambda *a: (scritture.append(a[0]), vera(*a))
ver(neuroni.salva() and not neuroni.salva() and len(scritture) == 1, "si salva, e se non cambia niente non si riscrive")
neuroni._aggiungi(10)
ver(not neuroni.salva() and neuroni.salva(subito=True) and len(scritture) == 2, "poi al massimo ogni cinque minuti; allo spegnimento subito")
neuroni.azzera()
neuroni._aggiungi(6)  # una risposta data prima di aver riletto
neuroni.carica()
ver(round(neuroni.usati()) == 1_250, "dopo un riavvio il conto riparte da dov'era", neuroni.usati())
neuroni.azzera()
ORA[0] += 30 * 3600
neuroni.carica()
ver(neuroni.usati() == 0, "quelli di piu' di un giorno fa no")
preferenze.interni = lambda *a: 1 / 0
neuroni.carica()
ver(neuroni.usati() == 0, "database irraggiungibile: si riparte da zero, senza errori")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
