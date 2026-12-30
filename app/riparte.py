"""Rispondere da solo, piu' tardi: quando il limite riparte o quando si libera un'AI (23/12/2026).

Finito il limite Jack si ferma (crediti.py). Chi scrive lo stesso tocca «Rispondimi appena riparte» e puo' chiudere tutto: il messaggio
resta nella chat, con scritto sotto quando arriva la risposta, e Jack risponde da se' come se glielo avessero mandato in quel momento.
Lo stesso, senza toccare niente, quando le AI sono tutte piene: si riprova dopo un minuto, poi sempre piu' di rado (PAUSE).

La coda e' nella tabella dei promemoria (promemoria._DI_JACK), che il server guarda ogni minuto e che sopravvive ai riavvii: una riga per
chat, «[aspetta:chat|prove]». Il messaggio e' l'ultimo della chat, col campo extra «attesa»; se la chat e' andata avanti, o il messaggio
non c'e' piu', la riga si butta e non succede niente. La risposta la fa rotte_chat.rispondi_da_solo, la stessa strada di tutte le altre.

La notifica non arriva di notte: tra le 22 e le 8, nell'ora di chi la riceve, aspetta le 8 («[avviso:chat]»)."""
from __future__ import annotations

import asyncio
import random
import re
import sys
import time
from datetime import datetime, timedelta

from . import crediti, diretta, lingue, promemoria, push, storage
from .web_comune import _LAVORI_IN_CORSO

MASSIMO = 5         # messaggi in attesa per persona, uno per chat
INSIEME = 2         # quante risposte si fanno da sole nello stesso momento: le AI gratuite sono di tutti
SPARSE = 90         # a mezzanotte ripartono tutti: non tutti nello stesso secondo
PAUSE = (1, 2, 4, 8, 15, 30, 60)  # minuti fra una prova e l'altra, con le AI piene
PROVE = 14          # poi si dice che non e' andata (dopo circa otto ore)
NOTTE = (22, 8)

_ASPETTA = re.compile(r"\[aspetta:([\w-]{1,64})\|(\d{1,3})\]")
_AVVISO = re.compile(r"\[avviso:([\w-]{1,64})(\|code)?\]")
_POSTI = asyncio.Semaphore(INSIEME)


# ------------------------------------------------------------------ la coda

def _righe(username: str, conv_id: str = "") -> list[dict]:
    trovate = [(p, _ASPETTA.match(promemoria.da_eseguire(p))) for p in promemoria.elenca(username, anche_di_jack=True)]
    return [p for p, m in trovate if m and conv_id in ("", m.group(1))]


def piena(username: str, conv_id: str) -> bool:
    """Ha gia' il massimo dei messaggi in attesa, in altre chat?"""
    return len(_righe(username)) - len(_righe(username, conv_id)) >= MASSIMO


def metti(username: str, conv_id: str, quando: float, prove: int = 0) -> None:
    """In coda (o di nuovo in coda) per il momento `quando`. Prima la riga nuova e poi via le vecchie: se il server si ferma in
    mezzo ne restano due, e la seconda trova la chat gia' risposta."""
    vecchie = _righe(username, conv_id)
    promemoria.crea_di_jack(username, f"[aspetta:{conv_id}|{prove}]", max(quando, time.time()) + random.uniform(1, SPARSE if not prove else 5))
    for p in vecchie:
        promemoria.elimina(username, p["id"])


def tra_quanto(prove: int) -> float:
    return PAUSE[min(prove, len(PAUSE) - 1)] * 60


def in_attesa(messaggi: list[dict]) -> dict | None:
    """Quello che aspetta in fondo a questa chat, o None."""
    ultimo = messaggi[-1] if messaggi else {}
    attesa = (ultimo.get("extra") or {}).get("attesa") if ultimo.get("role") == "user" else None
    return attesa if isinstance(attesa, dict) else None


def annulla(username: str, conv_id: str) -> dict:
    """«Annulla»: il messaggio esce dalla chat e torna nella casella di chi l'ha scritto. Una chat nata per lui sparisce."""
    messaggi = storage.tutti_messaggi(conv_id)
    attesa = in_attesa(messaggi)
    if attesa:
        storage.tronca_messaggi(conv_id, len(messaggi) - 1)
    if not in_attesa(messaggi[:-1]):  # se no ne aspetta un altro, scritto prima
        for p in _righe(username, conv_id):
            promemoria.elimina(username, p["id"])
    if not attesa:
        return {"tolto": False}
    vuota = len(messaggi) == 1 and storage.elimina_conversazione(username, conv_id)
    return {"tolto": True, "testo": str(attesa.get("testo") or ""), "allegati": attesa.get("allegati") or [], "chat_tolta": bool(vuota)}


async def adesso(username: str, conv_id: str) -> bool:
    """Il limite e' ripartito con la chat davanti, o ha cambiato piano: si risponde subito, senza aspettare il giro del minuto."""
    if await asyncio.to_thread(crediti.fermo, username):
        return False
    if not in_attesa(await asyncio.to_thread(storage.tutti_messaggi, conv_id)):
        return False
    righe = await asyncio.to_thread(_righe, username, conv_id)
    if not righe:
        await asyncio.to_thread(metti, username, conv_id, time.time())
        righe = await asyncio.to_thread(_righe, username, conv_id)
    if not await asyncio.to_thread(promemoria.completa, righe[0]):  # l'ha appena preso il giro del minuto
        return True
    compito = asyncio.create_task(esegui(righe[0]))
    _LAVORI_IN_CORSO.add(compito)
    compito.add_done_callback(_LAVORI_IN_CORSO.discard)
    return True


# ------------------------------------------------------------------ quando tocca a lui

async def esegui(p: dict) -> bool:
    """Una riga di promemoria arrivata al suo momento. False se non e' di queste. La riga si toglie solo a cose fatte
    (promemoria.completa l'ha spostata di dieci minuti)."""
    user, richiesta = p["username"], promemoria.da_eseguire(p)
    if avviso := _AVVISO.match(richiesta):
        await asyncio.to_thread(_avviso_del_mattino, user, avviso.group(1), bool(avviso.group(2)))
        await asyncio.to_thread(promemoria.elimina, user, p["id"])
        return True
    riga = _ASPETTA.match(richiesta)
    if not riga:
        return False
    conv_id, prove = riga.group(1), int(riga.group(2))
    from . import altre_chat, rotte_chat  # qui: usano questo modulo
    async with _POSTI:
        conv = await asyncio.to_thread(storage.ottieni_conversazione, user, conv_id)
        messaggi = await asyncio.to_thread(storage.tutti_messaggi, conv_id) if conv else []
        attesa = in_attesa(messaggi)
        if attesa and rotte_chat.sta_rispondendo(user, conv_id):  # ha riscritto proprio adesso: si guarda dopo
            return True
        esito = await rotte_chat.rispondi_da_solo(user, conv_id, len(messaggi) - 1, attesa, prove) if attesa else {}
    if isinstance(esito, dict) and esito.get("in_attesa"):
        return True  # ancora in coda: la riga nuova c'e' gia', la vecchia l'ha tolta metti()
    if attesa and not isinstance(esito, dict) and prove < PROVE and in_attesa(await asyncio.to_thread(storage.tutti_messaggi, conv_id)):
        await asyncio.to_thread(metti, user, conv_id, time.time() + tra_quanto(prove), prove + 1)  # non e' nemmeno partita
        return True
    await asyncio.to_thread(promemoria.elimina, user, p["id"])
    if isinstance(esito, dict) and "reply" in esito:
        altre_chat.programma_riporto(user, attesa, conv_id, str(esito["reply"] or ""))
        # Le AI erano piene da poco e la persona ha ancora Jack davanti: la risposta la vede arrivare.
        if attesa.get("perche") == "limite" or prove > 1 or not diretta.guarda(user):
            await asyncio.to_thread(_avvisa, user, conv_id, attesa.get("app") == "code")
    elif attesa:
        altre_chat.programma_riporto(user, attesa, conv_id, "")
        print(f"[riparte] la chat {conv_id} non ha avuto risposta", file=sys.stderr)
    return True


def _notte(adesso: datetime) -> bool:
    return adesso.hour >= NOTTE[0] or adesso.hour < NOTTE[1]


def _manda(username: str, conv_id: str, code: bool) -> None:
    testo = lingue.tr(lingue.di(username), "Jack ha risposto")  # senza il testo: la chat puo' avere il PIN
    push.manda(username, "Jack", testo, f"{'/code' if code else '/chat'}?c={conv_id}", {"tag": f"riparte-{conv_id}"})


def _avvisa(username: str, conv_id: str, code: bool = False) -> None:
    adesso = datetime.fromtimestamp(time.time(), promemoria.fuso_di(username))
    if not _notte(adesso):
        _manda(username, conv_id, code)
        return
    mattina = adesso.replace(hour=NOTTE[1], minute=0, second=0, microsecond=0) + timedelta(days=adesso.hour >= NOTTE[0])
    promemoria.crea_di_jack(username, f"[avviso:{conv_id}{'|code' if code else ''}]", mattina.timestamp() + random.uniform(1, 600))


def _avviso_del_mattino(username: str, conv_id: str, code: bool) -> None:
    """Alle 8: solo se intanto non ha gia' riscritto in quella chat (vuol dire che la risposta l'ha vista)."""
    messaggi = storage.tutti_messaggi(conv_id) if storage.ottieni_conversazione(username, conv_id) else []
    if messaggi and messaggi[-1].get("role") == "assistant" and _di_stanotte(messaggi[-1]):
        _manda(username, conv_id, code)


def _di_stanotte(messaggio: dict) -> bool:
    try:
        quando = datetime.fromisoformat(str(messaggio.get("created_at")).replace("Z", "+00:00"))
        return time.time() - quando.timestamp() < 12 * 3600
    except ValueError:
        return True


# ------------------------------------------------------------------ le attivita' programmate, a limite finito

async def rimanda(username: str, p: dict, compito: str, da_sorvegliare: bool = False) -> bool:
    """«Ogni mattina alle 8 le notizie», «domani alle 15 cercami…»: a limite finito anche queste aspettano che riparta, con qualunque
    piano. True se si fa dopo. Un «avvisami se…» salta il giro senza dire niente: ricontrolla da solo tra poco."""
    try:
        fermo = await asyncio.to_thread(crediti.fermo, username)
    except Exception as exc:  # noqa: BLE001 - il database non risponde: si fa adesso
        print(f"[riparte] limite non letto: {exc!r}", file=sys.stderr)
        return False
    if not fermo:
        return False
    if da_sorvegliare:
        return True
    ogni = promemoria.ripetizione(p)
    if ogni:  # la volta dopo e' gia' segnata: se viene prima che il limite riparta, si salta questa e basta
        prossima = datetime.fromisoformat(await asyncio.to_thread(promemoria.prossima_volta, p)).timestamp()
        if prossima <= fermo[1]:
            return True
    await asyncio.to_thread(promemoria.crea_di_jack, username, promemoria.da_eseguire(p), fermo[1] + random.uniform(5, SPARSE))
    lingua = await asyncio.to_thread(lingue.di, username)
    await asyncio.to_thread(push.manda, username, f"⏰ {compito[:60]}", lingue.tr(lingua, "Hai finito il limite: lo faccio appena riparte."), "/chat")
    return True
