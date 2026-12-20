"""Un modello appeso non blocca la risposta: dopo un po' senza parole si passa a un altro; oltre la durata massima si
tiene quello che ha scritto; un modello sparito (404) fa passare al prossimo; ogni errore resta nel registro."""
import asyncio, json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t")
import httpx
from app import ai_router, registro_ai

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


def flusso(righe_fn):
    async def corpo():
        async for riga in righe_fn():
            yield (riga + "\n").encode()
    return lambda req: httpx.Response(200, content=corpo())


Vero = httpx.AsyncClient


def con_server(gestore):
    ai_router.httpx.AsyncClient = lambda **kw: Vero(transport=httpx.MockTransport(gestore), **kw)


ai_router.ATTESA_PRIMA_PAROLA, ai_router.DURATA_MASSIMA = 0.3, 0.6


async def appeso():
    for _ in range(40):
        yield ": OPENROUTER PROCESSING"
        await asyncio.sleep(0.05)


con_server(flusso(appeso))
try:
    asyncio.run(ai_router._chiama_openrouter_stream({"model": "x"}, {}))
    ver(False, "modello appeso: errore che fa cambiare modello")
except ai_router.AIRouterError as exc:
    ver(exc.puo_cambiare_modello, "modello appeso: dopo l'attesa massima si cambia modello")


async def lunghissimo():
    while True:
        yield "data: " + json.dumps({"choices": [{"delta": {"content": "bla "}}]})
        await asyncio.sleep(0.05)


con_server(flusso(lunghissimo))
r = asyncio.run(asyncio.wait_for(ai_router._chiama_openrouter_stream({"model": "x"}, {}), 5))
ver(r["choices"][0]["message"]["content"].startswith("bla bla"), "oltre la durata massima: tiene quello che ha scritto")

e = ai_router._errore_http(404, '{"error":{"message":"No endpoints found for meta/llama-sparito:free"}}')
ver(e.puo_cambiare_modello and not e.puo_ripiegare_senza_tool, "404 modello sparito: si passa al prossimo")
e = ai_router._errore_http(404, '{"error":{"message":"No endpoints found that support tool use"}}')
ver(e.puo_cambiare_modello and e.puo_ripiegare_senza_tool, "404 senza strumenti: prossimo modello, poi anche senza strumenti")
e = ai_router._errore_http(400, '{"error":{"message":"bad request"}}')
ver(e.puo_ripiegare_senza_tool and not e.puo_cambiare_modello, "400 generico: come prima, si riprova senza strumenti")

registro_ai.azzera()
import time
registro_ai.segna("prova", "m1", time.monotonic(), uso={"prompt_tokens": 10, "completion_tokens": 5})
registro_ai.segna("prova", "m1", time.monotonic(), RuntimeError("caduto"))
rig = registro_ai.riepilogo()["servizi"][0]
ver(rig["risposte"] == 1 and rig["errori"] == 1 and rig["token_entrati"] == 10 and "caduto" in rig["ultimo_errore"],
    "il registro conta risposte, errori e token", rig)
ai_router.httpx.AsyncClient = Vero
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
