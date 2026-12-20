"""Lavori in sottofondo: su Gratis uno alla volta, un aiutante solo, 5 crediti; i crediti in volo non si superano."""
import asyncio, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", JACK_PERSONALE="", ANTHROPIC_API_KEY="")
from datetime import datetime, timedelta, timezone
from app import crediti, lavori, preferenze, users

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


for nome in ("gaia", "paola"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
preferenze.aggiorna_interni("gaia", lambda d: d.__setitem__("_prova", dict(finita)))


async def finto_esegui(lav):
    await asyncio.sleep(30)

lavori._esegui = finto_esegui


async def main():
    await crediti.inizia("gaia")
    ver(lavori.e_gratis("gaia"), "gaia e' su Gratis")
    prima = crediti.stato("gaia")
    crediti.prenota_messaggio("gaia", "lavoro", lavori.COSTO_GRATIS)
    dopo = crediti.stato("gaia")
    ver(prima != dopo, "un lavoro su Gratis scala i crediti")
    l1 = lavori.avvia("gaia", "Ricerca lunga", "c1", gratis=True)
    ver(lavori._LAVORI[l1["id"]]["max_parti"] == 1, "su Gratis un aiutante solo")
    try:
        lavori.avvia("gaia", "Un'altra", "c1", gratis=True)
        ver(False, "su Gratis un lavoro alla volta")
    except ValueError as exc:
        ver("uno alla volta" in str(exc), "su Gratis un lavoro alla volta")
    l2 = lavori.avvia("paola", "Ricerca", "c2")
    ver(lavori._LAVORI[l2["id"]]["max_parti"] == lavori.MAX_PARTI, "con un piano fino a 4 aiutanti")
    for t in list(lavori._TASK.values()):
        t.cancel()

    # crediti in volo: con 100 crediti un secondo passo profondo insieme al primo non parte
    crediti._UTENTE.set({"username": "paola", "piano": "plus", "claude": True, "disponibili": 100})
    a = crediti.riserva_claude(False)
    b = crediti.riserva_claude(False)
    ver(a == crediti.STIMA_CLAUDE["profondo"] and b is None, "secondo passo profondo insieme: aspetta (modelli gratuiti)")
    crediti.libera_claude(a)
    ver(crediti.riserva_claude(False) is not None, "finito il primo, il prossimo parte")

asyncio.run(main())
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
