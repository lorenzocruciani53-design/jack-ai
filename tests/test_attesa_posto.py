"""Gratis con tante persone insieme (21/12/2026): quando tutti i servizi gratuiti sono pieni solo per questo minuto,
Jack aspetta il primo posto libero e riprova una volta, invece di rispondere «nessun servizio risponde».
Niente chiamate vere: _chiama_con_riserve_subito e' sostituita."""
import asyncio
import os
import pathlib
import sys
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")

from app import ai_router, quote_ai, uso_gratis  # noqa: E402

FALLITI = []


def ver(cond, nome, dettaglio=""):
    print(("OK   " if cond else "FAIL ") + nome + (f" ({dettaglio})" if not cond and dettaglio else ""))
    if not cond:
        FALLITI.append(nome)


# ---- quote_ai.prossimo_risveglio
quote_ai.azzera()
ver(quote_ai.prossimo_risveglio(20) is None, "nessuno a riposo: niente da aspettare")
quote_ai.riposa("groq", "m1", 3, "quota del minuto finita")
quote_ai.riposa("mistral", "*", 8, "quota del minuto finita")
quote_ai.riposa("openrouter", None, 3600, "quota del giorno finita")
a = quote_ai.prossimo_risveglio(20)
ver(a is not None and 2 < a <= 3, "il primo che si libera: tra circa 3 secondi", a)
quote_ai.azzera()
quote_ai.riposa("openrouter", None, 3600, "quota del giorno finita")
ver(quote_ai.prossimo_risveglio(20) is None, "solo quote del giorno finite: aspettare non serve")
quote_ai.azzera()

# ---- l'attesa nella risposta
chiamate = []
stati = []
orig = ai_router._chiama_con_riserve_subito
orig_sleep = asyncio.sleep


async def finta(esiti):
    async def chiama(messages, model, tools):
        chiamate.append(time.monotonic())
        esito = esiti.pop(0)
        if isinstance(esito, Exception):
            raise esito
        return esito
    return chiama


async def dormi(secondi):
    stati.append(("dorme", secondi))
    await orig_sleep(0)


async def prova(esiti, riposo=None, di_servizio=False):
    chiamate.clear()
    stati.clear()
    quote_ai.azzera()
    if riposo:
        quote_ai.riposa("groq", "m", riposo, "quota del minuto finita")
    ai_router._chiama_con_riserve_subito = await finta(list(esiti))
    ai_router.asyncio.sleep = dormi
    eventi = []
    segno_ev = ai_router._EVENTI.set(lambda tipo, dato=None: eventi.append((tipo, dato)))
    segno_srv = ai_router._DI_SERVIZIO.set(di_servizio)
    try:
        return await ai_router._chiama_con_riserve([{"role": "user", "content": "ciao"}], "m", None), eventi
    except ai_router.AIRouterError as exc:
        return exc, eventi
    finally:
        ai_router._EVENTI.reset(segno_ev)
        ai_router._DI_SERVIZIO.reset(segno_srv)
        ai_router.asyncio.sleep = orig_sleep


PIENI = ai_router.AIRouterError("Nessun servizio AI risponde in questo momento: riprova tra poco.")
OK = {"choices": [{"message": {"content": "eccomi"}}]}


async def tutto():
    r, ev = await asyncio.create_task(prova([OK]))
    ver(r == OK and len(chiamate) == 1 and not stati, "risponde subito: nessuna attesa")

    r, ev = await asyncio.create_task(prova([PIENI, OK], riposo=4))
    ver(r == OK and len(chiamate) == 2, "tutti pieni per questo minuto: aspetta e riprova, e risponde")
    ver(stati and 4 <= stati[0][1] <= 5, "aspetta quanto manca al primo posto libero", stati)
    ver(any(t == "stato" and "aspetto un posto libero" in (d or "") for t, d in ev), "l'utente vede che Jack aspetta", ev)

    r, ev = await asyncio.create_task(prova([PIENI, PIENI], riposo=4))
    ver(isinstance(r, ai_router.AIRouterError) and len(chiamate) == 2, "pieni anche dopo: una sola attesa, poi l'errore")

    r, ev = await asyncio.create_task(prova([PIENI], riposo=None))
    ver(isinstance(r, ai_router.AIRouterError) and len(chiamate) == 1 and not stati,
        "nessuno si libera a breve (quote del giorno): errore subito, senza aspettare")

    r, ev = await asyncio.create_task(prova([PIENI], riposo=ai_router.ATTESA_POSTO + 30))
    ver(isinstance(r, ai_router.AIRouterError) and not stati, "posto libero troppo lontano: non aspetta")

    r, ev = await asyncio.create_task(prova([PIENI], riposo=4, di_servizio=True))
    ver(isinstance(r, ai_router.AIRouterError) and not stati, "chiamate di servizio (titoli, riassunti): non aspettano")

    await asyncio.create_task(stessa_risposta())


async def stessa_risposta():
    # Una seconda chiamata nella stessa risposta (dopo uno strumento) non aspetta di nuovo.
    chiamate.clear()
    stati.clear()
    quote_ai.azzera()
    quote_ai.riposa("groq", "m", 4, "quota del minuto finita")
    ai_router._chiama_con_riserve_subito = await finta([PIENI, OK, PIENI])
    ai_router.asyncio.sleep = dormi
    try:
        primo = await ai_router._chiama_con_riserve([], "m", None)
        try:
            await ai_router._chiama_con_riserve([], "m", None)
            secondo = None
        except ai_router.AIRouterError as exc:
            secondo = exc
    finally:
        ai_router.asyncio.sleep = orig_sleep
    ver(primo == OK and isinstance(secondo, ai_router.AIRouterError) and len(stati) == 1,
        "nella stessa risposta si aspetta una volta sola", stati)


asyncio.run(tutto())
ai_router._chiama_con_riserve_subito = orig
quote_ai.azzera()

# ---- la sentinella (avvisi a chi gestisce Jack) conta «senza risposta» solo se Jack non aspetta un posto libero
if (RADICE / "app" / "sentinella.py").is_file():
    sorgente = (RADICE / "app" / "ai_router.py").read_text(encoding="utf-8")
    ver("not _DI_SERVIZIO.get() and _attesa_posto() is None:\n        sentinella.segnala(\"ai\"" in sorgente,
        "nessun avviso di guasto quando Jack sta per aspettare un posto libero")
    quote_ai.azzera()
    quote_ai.riposa("groq", "m", 4, "quota del minuto finita")
    ver(ai_router._attesa_posto() is not None, "con un posto libero a breve si aspetta (e non si avvisa)")
    quote_ai.azzera()
    ver(ai_router._attesa_posto() is None, "senza posti liberi a breve si avvisa")

# ---- il contatore del Gratis conta anche la riserva gemella (NVIDIA)
orig_chiave = uso_gratis.config.NVIDIA_NIM_API_KEY
try:
    uso_gratis.config.NVIDIA_NIM_API_KEY = "x"
    ver("nvidia_nim" in uso_gratis.capacita(), "con la chiave NVIDIA la riserva gemella entra nel conto del Gratis")
    uso_gratis.config.NVIDIA_NIM_API_KEY = ""
    ver("nvidia_nim" not in uso_gratis.capacita(), "senza chiave non si conta")
finally:
    uso_gratis.config.NVIDIA_NIM_API_KEY = orig_chiave
ver("nvidia" not in uso_gratis.NOMI["nvidia_nim"].lower(), "in Gestione niente nomi di altre AI")

print()
if FALLITI:
    print(f"FALLITI: {len(FALLITI)}")
    sys.exit(1)
print("TUTTO OK")
