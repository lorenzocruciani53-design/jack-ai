"""Quante persone nuove possono entrare in Jack, e la lista d'attesa. ACCESA (Lorenzo, 30/12/2026: si parte a spesa zero, con le
persone che le AI gratuite reggono davvero). Si spegne con POSTI_LIMITATI=0 sul server: allora entra chiunque.

Le risposte del Gratis vengono da quote gratuite in comune per tutti (uso_gratis.py). Il tetto a testa (crediti.TETTO_GIORNO_GRATIS) da
solo non basta: le persone possono essere quante vogliono. Pero' in media se ne usano poche, quindi i posti non sono «quota diviso
tetto»: si guarda quante richieste sono rimaste davvero oggi e ieri, e si fanno entrare tante persone quante ne reggono quelle rimaste
(MESSAGGI_A_PERSONA in media). Se si usa poco i posti crescono da soli, se si usa tanto si fermano. Chi ha gia' un account non perde niente.

Finiti i posti, chi si iscrive entra nella lista: ogni ora (backup.py) chi aspetta da piu' tempo riceve un'email, e ha GIORNI_INVITO per
iscriversi. Chi e' invitato in un Team entra sempre. Sul PC di qualcuno (config.SERVER_PUBBLICO falso) la lista non c'e'."""
from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timedelta, timezone

from . import config, email_limiti, email_sender, porta, preferenze, uso_gratis, users

MESSAGGI_A_PERSONA = uso_gratis.MESSAGGI_A_PERSONA
MARGINE = 0.7           # si riempiono fino al 70% delle quote: il resto e' per i giorni in cui tutti scrivono di piu'
GIORNI_INVITO = 3
MESI_IN_LISTA = 6       # poi l'email si cancella (lo promette la Privacy)
MASSIMO = 2000          # quante email si tengono: stanno in una riga sola del database
INVITI_A_GIRO = 20
RIFIUTI_SOSPETTI = 3   # indirizzi rifiutati di fila senza un'email partita: il guasto e' altrove (per esempio chi spedisce), non negli indirizzi
_RIGA = "_posti"
_ultimo: dict = {"ts": 0.0, "liberi": None}


def accesi() -> bool:
    return config.SERVER_PUBBLICO and (os.environ.get("POSTI_LIMITATI", "").strip() or "1") != "0"


def liberi() -> int | None:
    """Quante persone nuove reggono le quote gratuite, tolte quelle entrate nelle ultime 24 ore (non hanno ancora usato la loro parte).
    None: non si limita (freno spento, sul PC di qualcuno, nessuna quota da dividere, o il conto non riesce: per un guasto non si chiude la porta)."""
    if not accesi():
        return None
    if time.time() - _ultimo["ts"] < 60:
        return _ultimo["liberi"]
    try:
        totale, usate = uso_gratis.quanto_si_usa()
        appena = users.conta((datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
        n = max(0, int((totale * MARGINE - usate) // (MESSAGGI_A_PERSONA * uso_gratis.RICHIESTE_PER_MESSAGGIO)) - appena) if totale else None
    except Exception as exc:  # noqa: BLE001
        print(f"[posti] conto non riuscito: {exc!r}", file=sys.stderr, flush=True)
        n = None
    _ultimo.update(ts=time.time(), liberi=n)
    return n


def _lista(dati: dict) -> list[dict]:
    """Chi aspetta e chi e' stato chiamato, senza chi e' scaduto."""
    ora = time.time()
    return [v for v in dati.get("_lista") or []
            if (ora - v["chiamato"] < GIORNI_INVITO * 86400 if v.get("chiamato") else ora - v["da"] < MESI_IN_LISTA * 30.5 * 86400)]


def quanti_aspettano() -> int:
    return sum(1 for v in _lista(preferenze.interni(_RIGA)) if not v.get("chiamato"))


def puo_entrare(email: str) -> bool:
    """Questa email, nuova, puo' avere un account adesso? Chi e' stato chiamato si'; gli altri solo se avanzano posti dopo chi e' in lista."""
    n = liberi()
    if n is None:
        return True
    voci = _lista(preferenze.interni(_RIGA))
    email = email.strip().lower()
    if any(v["email"] == email and v.get("chiamato") for v in voci) or n > len(voci):
        return True
    from . import team
    return bool(email) and team.ha_invito(email)


def metti_in_lista(email: str) -> bool:
    """False: la lista e' piena. Chi c'e' gia' tiene il suo posto."""
    email, dentro = email.strip().lower(), [False]

    def cambia(d: dict) -> None:
        voci = _lista(d)
        dentro[0] = any(v["email"] == email for v in voci)
        if not dentro[0] and len(voci) < MASSIMO:
            voci.append({"email": email, "da": int(time.time())})
            dentro[0] = True
        d["_lista"] = voci

    preferenze.aggiorna_interni(_RIGA, cambia)
    return dentro[0]


def togli(email: str) -> None:
    """E' entrato, o non vuole piu' aspettare."""
    email = (email or "").strip().lower()
    if not config.SERVER_PUBBLICO or not any(v["email"] == email for v in preferenze.interni(_RIGA).get("_lista") or []):
        return
    preferenze.aggiorna_interni(_RIGA, lambda d: d.__setitem__("_lista", [v for v in _lista(d) if v["email"] != email]))


def pulisci() -> None:
    """Dal giro di ogni ora: via le email di chi e' scaduto (GIORNI_INVITO, MESI_IN_LISTA), anche se posti liberi non ce ne sono e nessuno
    tocca la lista. Se non c'e' niente da togliere non si scrive."""
    preferenze.aggiorna_interni(_RIGA, lambda d: d.__setitem__("_lista", _lista(d)) if d.get("_lista") else None)


async def chiama() -> int:
    """Dal giro di ogni ora: i posti liberi a chi aspetta da piu' tempo. Quante email sono partite."""
    import asyncio

    if porta.chiusa():  # «C'è un posto per te» porterebbe a una porta chiusa: chi aspetta resta in lista
        return 0
    n = await asyncio.to_thread(liberi)
    if not n or not email_sender.servizio_configurato():
        return 0
    voci = _lista(await asyncio.to_thread(preferenze.interni, _RIGA))
    n = min(INVITI_A_GIRO, n - sum(1 for v in voci if v.get("chiamato")))
    partite, rifiutati = 0, []
    for v in [v for v in voci if not v.get("chiamato")]:
        if partite >= n:
            break
        try:
            with email_limiti.posto("posto", v["email"]):
                await email_sender.invia_avviso(
                    v["email"], "C'è un posto per te", "C'è un posto per te",
                    f"Avevi chiesto di provare Jack: adesso puoi entrare. Il posto è tuo per {GIORNI_INVITO} giorni.",
                    link=f"{config.SITE_URL.rstrip('/')}/?modo=registrati", testo_link="Crea il tuo account",
                    nota="Iscriviti con questa stessa email. Se non sei stato tu a chiederlo, ignora questo messaggio: non te ne mandiamo altri.")
        except email_limiti.EmailError as exc:
            print(f"[posti] email non partita: {exc!r}", file=sys.stderr, flush=True)
            if exc.stato == 400:   # l'indirizzo non va bene: esce dalla lista e si passa al prossimo
                rifiutati.append(v["email"])
                if len(rifiutati) >= RIFIUTI_SOSPETTI and not partite:
                    return 0   # li rifiuta tutti: non sono gli indirizzi, e nessuno perde il posto
                continue
            if isinstance(exc, email_limiti.TroppeEmail) and not exc.di_tutti:
                continue   # solo per questa persona: si riprova piu' tardi
            break   # finite per oggi, o il servizio non risponde: si riprova al prossimo giro

        def segna(d: dict, email: str = v["email"]) -> None:
            d["_lista"] = [{**x, "chiamato": int(time.time())} if x["email"] == email else x for x in _lista(d)]

        await asyncio.to_thread(preferenze.aggiorna_interni, _RIGA, segna)
        partite += 1
    for email in rifiutati:
        await asyncio.to_thread(togli, email)
    return partite
