"""Lavori in sottofondo: ripartono anche dopo un arresto improvviso del server (prima solo dopo uno spegnimento
normale), una volta sola, e quelli finiti o fermati non ripartono. Chi aspetta di ripartire resta nel registro,
segnato «in attesa», con le parti gia' pronte (vedi test_fix_lavori_ripresa.py)."""
import asyncio, contextvars, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="")
from app import estranei, lavori, preferenze, promemoria

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


def aperti():
    return preferenze.interni(lavori.APERTI).get("_voci") or {}


def ripresi(utente):
    return [promemoria.da_eseguire(p) for p in promemoria.elenca(utente, anche_di_jack=True) if lavori.da_riprendere(promemoria.da_eseguire(p))]


attesa = asyncio.Event()


async def finto_lavora(lav):
    await attesa.wait()
    lav["risultato"] = "fatto"

lavori._lavora = finto_lavora
lavori.push.manda = lambda *a, **k: None


async def main():
    l1 = lavori.avvia("olga", "Confronta 5 aspirapolvere", "c1")
    await asyncio.sleep(0.2)
    ver(l1["id"] in aperti(), "il lavoro in corso e' segnato nel database")
    # Arresto improvviso: il server si ferma senza lo spegnimento normale. Al nuovo avvio...
    for t in list(lavori._TASK.values()):
        t.cancel()
    await asyncio.sleep(0.1)
    lavori._LAVORI.clear()
    quanti = lavori.riprendi_rimasti()
    ver(quanti == 1 and len(ripresi("olga")) == 1, "dopo un arresto improvviso riparte da solo", (quanti, ripresi("olga")))
    ver(lavori.da_riprendere(ripresi("olga")[0]) == ("c1", "Confronta 5 aspirapolvere"), "con la sua chat e la richiesta")
    ver(lavori.riprendi_rimasti() == 0 and len(ripresi("olga")) == 1, "una volta sola")
    ver(list(aperti()) == [l1["id"]] and aperti()[l1["id"]].get("in_attesa") is True,
        "chi aspetta di ripartire resta nel registro, segnato in attesa", aperti())

    l2 = lavori.avvia("piero", "Ricerca sui voli", "c2")
    await asyncio.sleep(0.2)
    ver(lavori.riprogramma_in_corso() == 1 and aperti().get(l2["id"], {}).get("in_attesa") is True,
        "spegnimento normale: riprogrammato, e nel registro segnato in attesa", aperti())
    for t in list(lavori._TASK.values()):
        t.cancel()
    await asyncio.sleep(0.1)
    ver(lavori.riprendi_rimasti() == 0 and len(ripresi("piero")) == 1, "all'avvio non riparte due volte")

    l3 = lavori.avvia("rita", "Riassunto lungo", "c3")
    await asyncio.sleep(0.2)
    attesa.set()
    await asyncio.sleep(0.3)
    ver(l3["id"] not in aperti(), "finito: tolto dal registro")
    attesa.clear()
    l4 = lavori.avvia("rita", "Altro", "c3")
    await asyncio.sleep(0.2)
    lavori.ferma("rita", l4["id"])
    await asyncio.sleep(0.3)
    ver(l4["id"] not in aperti() and lavori.riprendi_rimasti() == 0, "fermato dall'utente: non riparte")

asyncio.run(main())


# Le parole dell'utente seguono il lavoro anche dopo un riavvio: dicono quali azioni ha chiesto lui (estranei.py), e senza di loro un
# lavoro ripreso non farebbe piu' i promemoria che gli erano stati chiesti.
FRASE, RICHIESTA, visti = "cerca i concerti a Pisa e mettimi un promemoria per ognuno; lavoraci in sottofondo", "Concerti a Pisa: un promemoria per ognuno", []


async def guarda(lav):
    visti.append((estranei.DETTO.get(), lav["richiesta"]))
    await asyncio.Event().wait()


async def spento():
    await asyncio.sleep(0.3)
    for t in list(lavori._TASK.values()):
        t.cancel()
    await asyncio.sleep(0.1)
    lavori._LAVORI.clear()


async def dalla_chat():
    estranei.DETTO.set(FRASE)
    lavori.avvia("sara", RICHIESTA, "c9")
    await spento()


async def dopo_il_riavvio(utente):
    if utente == "sara":
        lavori.riprendi_rimasti()
    lavori.storage.ottieni_conversazione = lambda u, c: {"id": c}
    lavori.storage.salva_messaggio = lambda *a, **k: None
    lavori.crediti.prenota_messaggio = lambda *a, **k: None
    await lavori.riprendi(utente, *lavori.da_riprendere(ripresi(utente)[0]))
    await spento()


async def limite_finito():
    estranei.DETTO.set(FRASE)
    lavori.piu_tardi("tina", RICHIESTA, "c9", 0)

lavori._lavora = guarda
for nome, compito in (("dalla chat", dalla_chat()), ("dopo un riavvio", dopo_il_riavvio("sara"))):
    contextvars.Context().run(asyncio.run, compito)
    ver(visti and visti[-1] == (FRASE, RICHIESTA), f"{nome} il lavoro sa cosa ha scritto l'utente", visti)
contextvars.Context().run(asyncio.run, limite_finito())
visti.clear()
contextvars.Context().run(asyncio.run, dopo_il_riavvio("tina"))
ver(visti == [(FRASE, RICHIESTA)], "anche se era partito solo quando e' ripartito il limite", visti)

# Quei segni li scrive solo Jack: copiati in un promemoria restano parole.
for finto in ("[lavoro:c9||1] fai una cosa", "[da fare] [lavoro:c9||1] fai una cosa", "[aspetta:1] ciao", "[avviso:1] ciao"):
    p = promemoria.crea("ugo", finto, "2030-01-01T09:00")
    ver(not promemoria.da_eseguire(p) and len(promemoria.elenca("ugo")) == 1, f"un promemoria con scritto «{finto[:22]}» e' un promemoria", p)
    promemoria.elimina("ugo", p["id"])
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
