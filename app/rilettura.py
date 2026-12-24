"""Chi rilegge le risposte di Jack, e quando (23/12/2026). Il giudizio sta in ricontrollo.py: qui c'e' quello che lo attacca all'app.

La risposta e' gia' sullo schermo e salvata: un'AI gratuita che pensa con calma la rilegge, e se l'errore e' confermato cambia solo quel messaggio, su tutti
i dispositivi aperti, con in cima che cosa e' cambiato. Se va tutto bene non si vede niente. Quali risposte si rileggono lo decide ai_router._da_rileggere.

- senza_errori(risposta, domanda): gli errori d'italiano (bozze.py): cambia solo la parola, senza dire niente;
- rilegge(risposta, caso): il messaggio corretto, o None (lo usa anche l'esame, scripts/qualita/grande.py);
- parti(utente, chat, posizione, risposta, caso, domanda): in sottofondo, poche alla volta: il servizio gratuito ha un tetto al minuto e serve prima a chi aspetta."""
from __future__ import annotations

import asyncio
import os
import sys
import time

import httpx

from . import ai_router, bozze, diretta, provider_ai, quote_ai, ricerca_profonda, ricontrollo, scelta_ai, smista, storage
from .web_comune import _LAVORI_IN_CORSO

# Accesa dal 24/12/2026: su 200 risposte dell'esame ne ha corrette 10, cinque da sbagliate a giuste e una al contrario (da 142 giuste a 146). RILETTURA=0 la spegne.
ACCESA = os.environ.get("RILETTURA", "1").strip() != "0"
INSIEME = 2         # riletture nello stesso momento in tutto Jack
IN_FILA = 8         # quante possono aspettare: le altre si lasciano stare, la risposta resta com'e'
A_TESTA = 2         # e quante di una persona sola
PENSA = 1500        # parole di pensiero al massimo: senza tetto una volta ogni tanto pensava due minuti e scadeva
TEMPO = 90          # secondi: di solito ne bastano 25
DI_NUOVO = 20.0     # il tetto al minuto e' pieno: si riprova una volta
LASCIA_PASSARE = 60.0   # secondi: finche' qualcuno aspetta una risposta l'AI serve prima a lui, ma non per sempre

_fila: list[str] = []                   # di chi sono quelle in attesa o al lavoro
_posti: tuple | None = None             # (ciclo, semaforo): un semaforo vale per un ciclo solo


def _posto() -> asyncio.Semaphore:
    global _posti
    ciclo = asyncio.get_running_loop()
    if _posti is None or _posti[0] is not ciclo:
        _posti = (ciclo, asyncio.Semaphore(INSIEME))
    return _posti[1]


async def _lascia_passare(secondi: float) -> None:
    """Finche' qualcuno aspetta una risposta l'AI serve prima a lui."""
    fino = time.monotonic() + secondi
    while diretta.qualcuno_aspetta() and time.monotonic() < fino:
        await asyncio.sleep(1)


async def senza_errori(risposta: str, domanda: str) -> str:
    """La risposta con le parole sbagliate corrette. Uguale se va bene, o se adesso nessuna AI e' libera."""
    if not (messaggi := bozze.richiesta(risposta)):
        return risposta
    try:
        return bozze.applica(risposta, await _chiama(messaggi, False, bozze.TEMPO, bozze.GETTONI), domanda)
    except RuntimeError:
        return risposta


async def _chiama(messaggi: list[dict], pensa: bool, tempo: float = TEMPO, gettoni: int = 6000) -> str:
    """La prima AI che risponde: chi pensa con calma (scelta_ai.RILEGGE), o una svelta per quello che si vede subito (RIGUARDA). Se rifiuta perche' ha troppe
    richieste non la si segna a riposo: a chi aspetta una risposta puo' servire subito dopo."""
    await _lascia_passare(LASCIA_PASSARE if pensa else LASCIA_PASSARE / 3)
    servizi = {p.id: p for p in ai_router._servizi_di_riserva()}
    for passo in scelta_ai.scaletta(scelta_ai.RILEGGE if pensa else scelta_ai.RIGUARDA):
        if passo.servizio not in servizi or not quote_ai.disponibile(passo.servizio, passo.modello, quote_ai.dimensione(messaggi)):
            continue
        for giro in (0, 1):
            try:
                detto = await provider_ai.chiama(servizi[passo.servizio], messaggi, passo.modello, None, timeout=tempo, extra={
                    "max_tokens": gettoni, **scelta_ai.parametri(passo.servizio, passo.modello, passo.pensiero),
                    **(scelta_ai.pensa_al_massimo(passo.servizio, passo.modello, PENSA) if pensa else {"temperature": 0})})
                return provider_ai.testo_risposta(detto)
            except httpx.HTTPStatusError as exc:
                if giro or exc.response.status_code != 429:
                    break
                await asyncio.sleep(DI_NUOVO if pensa else DI_NUOVO / 4)
            except httpx.HTTPError:
                break
    raise RuntimeError   # nessuna AI libera


async def rilegge(risposta: str, caso: dict) -> str | None:
    """Il messaggio corretto, con in cima che cosa e' cambiato. None: va bene com'e', o non si e' potuto controllare."""
    async def cerca(parole: str) -> str:
        # Quello che puo' essere di una persona non esce: chi rilegge ha visto anche i messaggi di prima e quello che Jack sa di lui.
        pulite = smista.pulisci("CERCA: " + parole, "\n".join((caso["chiesto"], caso["prima"], caso.get("suo") or "")))
        return await ricerca_profonda.subito(pulite) if pulite else ""

    nuova = await ricontrollo.ricontrolla(caso["chiesto"], caso["prima"], risposta, caso["davanti"], _chiama, cerca if caso["si_cerca"] else None, caso["adesso"])
    return ricontrollo.con_l_avviso(nuova) if nuova else None


def parti(utente: str, chat: str, posizione: int, risposta: str, caso: dict | None, domanda: str = "") -> asyncio.Task | None:
    """Fa rileggere la risposta appena salvata in quella posizione della chat. Non fa aspettare nessuno. domanda: c'e' solo se va corretto anche l'italiano."""
    if not (ACCESA and (caso or domanda)) or len(_fila) >= IN_FILA or _fila.count(utente) >= A_TESTA:
        return None

    async def lavora() -> None:
        # Nel frattempo l'ha fatta riscrivere, o ha tolto il messaggio o la chat: non si tocca niente (correggi_risposta guarda che sia ancora quella).
        testo = risposta
        try:
            if domanda and (pulita := await senza_errori(testo, domanda)) != testo:
                if not await asyncio.to_thread(storage.correggi_risposta, chat, posizione, testo, pulita):
                    return
                testo = pulita
                diretta.attesa(utente, chat, {"t": "corretta", "c": chat, "i": posizione, "zitta": True}, a_tutte=True)
            if not caso:
                return
            async with _posto():
                nuova = await rilegge(testo, caso)
            if nuova and await asyncio.to_thread(storage.correggi_risposta, chat, posizione, testo, nuova):
                print("[rilettura] una risposta corretta", file=sys.stderr)
                diretta.attesa(utente, chat, {"t": "corretta", "c": chat, "i": posizione}, a_tutte=True)
        except Exception as exc:  # noqa: BLE001 - un controllo in piu' non deve mai rovinare niente
            print(f"[rilettura] non finita: {type(exc).__name__}", file=sys.stderr)
        finally:
            _fila.remove(utente)

    _fila.append(utente)
    lavoro = asyncio.create_task(lavora())
    _LAVORI_IN_CORSO.add(lavoro)
    lavoro.add_done_callback(_LAVORI_IN_CORSO.discard)
    return lavoro
