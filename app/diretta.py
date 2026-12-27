"""Jack in diretta su tutti i dispositivi, come Claude: scrivi dal telefono e sul PC, con Jack aperto, compaiono subito
il tuo messaggio, i passaggi e la risposta mentre Jack la scrive, senza ricaricare la pagina.

Ogni pagina aperta tiene una connessione GET /api/diretta (eventi SSE, rotte_chat). Le risposte (rotte_chat) mandano qui
i loro eventi e da qui vanno a tutte le pagine dello stesso utente, tranne quella che ha scritto finche' segue il suo
invio (riceve gia' tutto da li'). Tutto in memoria, come _IN_CORSO: il server ha un processo solo.

Eventi (campo "t", la chat in "c"):
- inizio {u: il messaggio, da: posizione se e' una riscrittura}: Jack comincia a rispondere
- testo  {g, n, d}: un pezzo della risposta. g = giro (cresce a ogni reset), n = numero del pezzo nel giro: chi arriva
         a meta' prende l'istantanea (/api/chat/in-corso) e scarta i pezzi che ha gia'
- reset  {g}: il testo scritto finora si cancella (Jack riparte)
- stato  {d}: «Cerco sul web…»
- schermo {d}: Jack ha cominciato a usare lo schermo di un PC, che si puo' guardare dal vivo (rotte_schermo.py)
- file-pc, comando-pc, anteprima, editor, sezione, attivita {d}: il pannello di Jack Code (jackcode.js), come li riceve chi ha scritto. Non si
         ricordano: chi arriva a meta' alla fine chiede al PC che cosa e' cambiato
- fine   {nuova}: la risposta e' salvata (o fermata): chi mostra la chat la rilegge
- lavora {c}: solo alla pagina che ha scritto, per il segno nel menu (stato-chat.js)
- vista {c}: la chat finita e' stata aperta da qualche parte, il segno «ha finito» si toglie
- attesa {k, d, id, url}: Jack ha bisogno dell'utente (attese.py: permesso, PIN, scelta), e attesa-chiusa {id, esito}
- elenco {}: l'elenco delle chat e' cambiato (titolo nuovo, chat eliminate)
- pronto {in_corso: [chat], attese: [{c, id, k, url}], finite: [chat]}: il primo evento di ogni connessione (la pagina si rimette in pari)
Le chat col PIN non mandano mai testo, ne' il messaggio: solo inizio e fine.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import time

PING = 20  # secondi tra un segno di vita e l'altro: i proxy chiudono le connessioni mute
DURATA = 15 * 60  # poi la connessione si chiude e la pagina si ricollega da sola (si chiudono quelle rimaste appese)
MAX_PAGINE = 12  # pagine aperte per utente: oltre, si stacca la piu' vecchia
CODA = 400  # eventi in attesa per pagina: una pagina che non legge piu' viene staccata (ricollegandosi si rimette in pari)
MAX_PASSI = 40
DEL_PANNELLO = ("file-pc", "comando-pc", "anteprima", "editor", "sezione", "attivita")


class Pagina:
    __slots__ = ("coda", "id", "staccata")

    def __init__(self, pagina: str):
        self.coda: asyncio.Queue = asyncio.Queue(CODA)
        self.id = pagina
        self.staccata = False


_PAGINE: dict[str, list[Pagina]] = {}
_RISPOSTE: dict[tuple[str, str], dict] = {}
_FINITE: dict[str, dict[str, float]] = {}  # utente -> chat dove Jack ha finito e nessuno ha ancora guardato, e quando
MAX_FINITE = 60
FINITA_VALE = 3 * 86400
_LOOP: dict = {"l": None}


def _riga(evento: dict) -> bytes:
    return f"data: {json.dumps(evento, ensure_ascii=False, separators=(',', ':'))}\n\n".encode("utf-8")


def apri(utente: str, pagina: str = "") -> Pagina:
    _LOOP["l"] = asyncio.get_running_loop()
    p = Pagina(pagina[:40])
    elenco = _PAGINE.setdefault(utente, [])
    elenco.append(p)
    while len(elenco) > MAX_PAGINE:
        _metti(elenco.pop(0), None)
    return p


def chiudi(utente: str, p: Pagina) -> None:
    elenco = _PAGINE.get(utente)
    if elenco and p in elenco:
        elenco.remove(p)
    if not elenco:
        _PAGINE.pop(utente, None)


def _metti(p: Pagina, riga: bytes | None) -> None:
    if p.staccata:
        return
    try:
        p.coda.put_nowait(riga)
        p.staccata = riga is None
    except asyncio.QueueFull:
        # Pagina ferma (rete lentissima, telefono addormentato): si stacca. Ricollegandosi rilegge tutto.
        while not p.coda.empty():
            p.coda.get_nowait()
        p.coda.put_nowait(None)
        p.staccata = True


def _manda_qui(utente: str, riga: bytes, salta: str, solo: str) -> None:
    for p in list(_PAGINE.get(utente, ())):
        if (not salta or p.id != salta) and (not solo or p.id == solo):
            _metti(p, riga)


def stacca(utente: str, tra: float = 0) -> None:
    """Password cambiata, «esci da tutti», account sospeso: ogni pagina aperta perde il filo e lo richiede col suo accesso.
    Chi e' stato mandato fuori non lo riottiene: prima continuava a leggere le risposte finche' teneva la pagina aperta.
    tra: secondi da aspettare, perche' la pagina di chi resta abbia gia' ricevuto il cookie nuovo."""
    def tutte() -> None:
        for p in list(_PAGINE.get(utente, ())):
            _metti(p, None)

    try:
        asyncio.get_running_loop().call_later(tra, tutte)
    except RuntimeError:  # da una rotta normale (in un thread): le code vivono nel ciclo
        if _LOOP["l"] is not None:
            with contextlib.suppress(RuntimeError):  # quel ciclo e' gia' finito
                _LOOP["l"].call_soon_threadsafe(_LOOP["l"].call_later, tra, tutte)


def _manda(utente: str, evento: dict, salta: str = "", solo: str = "") -> None:
    if not _PAGINE.get(utente):
        return
    riga = _riga(evento)
    loop = _LOOP["l"]
    try:
        qui = asyncio.get_running_loop()
    except RuntimeError:
        qui = None
    if loop is not None and qui is not loop:  # da un thread (lettura degli allegati...): le code vivono nel loop
        loop.call_soon_threadsafe(_manda_qui, utente, riga, salta, solo)
    else:
        _manda_qui(utente, riga, salta, solo)


def inizio(utente: str, chat: str, testo: str, *, pagina: str = "", privata: bool = False, da: int | None = None) -> None:
    adesso = time.time()
    for chiave in [k for k, r in _RISPOSTE.items() if adesso - r["dal"] > 3 * 3600]:  # mai chiuse (non dovrebbe)
        _RISPOSTE.pop(chiave, None)
    _RISPOSTE[(utente, chat)] = {"u": "" if privata else testo, "pezzi": [], "g": 0, "passi": [], "privata": privata,
                                 "pagina": pagina, "dal": adesso}
    evento: dict = {"t": "inizio", "c": chat}
    if not privata:
        evento["u"] = testo
    if da is not None:
        evento["da"] = da
    _FINITE.get(utente, {}).pop(chat, None)
    _manda(utente, evento, salta=pagina)
    if pagina:  # chi ha scritto ha gia' il resto: le serve solo il segno nel menu, se passa a un'altra chat
        _manda(utente, {"t": "lavora", "c": chat}, solo=pagina)


def pezzo(utente: str, chat: str, tipo: str, dato: str = "") -> None:
    """Un evento della risposta in corso (testo, reset, stato, schermo-pc): lo si ricorda per chi arriva dopo e lo si manda.
    Quelli del pannello di Jack Code si mandano e basta."""
    r = _RISPOSTE.get((utente, chat))
    if not r:
        return
    if tipo == "testo":
        if not dato:
            return
        r["pezzi"].append(dato)
        if not r["privata"]:
            _manda(utente, {"t": "testo", "c": chat, "g": r["g"], "n": len(r["pezzi"]) - 1, "d": dato}, r["pagina"])
    elif tipo == "reset":
        r["pezzi"] = []
        r["g"] += 1
        if not r["privata"]:
            _manda(utente, {"t": "reset", "c": chat, "g": r["g"]}, r["pagina"])
    elif tipo == "stato" and dato:
        if dato not in r["passi"] and len(r["passi"]) < MAX_PASSI:
            r["passi"].append(dato)
        if not r["privata"]:
            _manda(utente, {"t": "stato", "c": chat, "d": dato}, r["pagina"])
    elif tipo == "schermo-pc" and dato:
        r["schermo"] = dato
        if not r["privata"]:
            _manda(utente, {"t": "schermo", "c": chat, "d": dato}, r["pagina"])
    elif tipo in DEL_PANNELLO and not r["privata"]:
        _manda(utente, {"t": tipo, "c": chat, "d": dato}, r["pagina"])


def staccata(utente: str, chat: str) -> None:
    """La pagina che ha scritto non segue piu' il suo invio (rete caduta, app chiusa, altra chat): da adesso riceve
    gli eventi come le altre, cosi' tornando li' vede la risposta andare avanti."""
    r = _RISPOSTE.get((utente, chat))
    if r:
        r["pagina"] = ""


def fine(utente: str, chat: str) -> None:
    if _RISPOSTE.pop((utente, chat), None) is not None:
        mie = _FINITE.setdefault(utente, {})
        mie.pop(chat, None)
        mie[chat] = time.time()
        while len(mie) > MAX_FINITE:
            mie.pop(next(iter(mie)))
        _manda(utente, {"t": "fine", "c": chat, "nuova": True})


def vista(utente: str, chat: str) -> bool:
    """La chat finita e' stata aperta: il segno nel menu sparisce su tutti i dispositivi."""
    mie = _FINITE.get(utente) or {}
    if mie.pop(chat, None) is None:
        return False
    if not mie:
        _FINITE.pop(utente, None)
    _manda(utente, {"t": "vista", "c": chat})
    return True


def finite(utente: str) -> list[str]:
    """Le chat dove Jack ha finito e nessuno ha ancora guardato (degli ultimi giorni)."""
    limite = time.time() - FINITA_VALE
    return [c for c, t in (_FINITE.get(utente) or {}).items() if t > limite]


def attesa(utente: str, chat: str, evento: dict, a_tutte: bool = False) -> None:
    """Una scheda «Jack ha bisogno di te» (attese.py). La pagina che ha scritto la riceve gia' dal suo invio; la chiusura
    invece va anche a lei: la risposta puo' arrivare da un altro dispositivo."""
    r = _RISPOSTE.get((utente, chat))
    _manda(utente, evento, salta="" if a_tutte or not r else r["pagina"])


def cambiata(utente: str, chat: str) -> None:
    """La chat e' cambiata senza una risposta in corso (Stop salvato dopo la fine): chi la mostra la rilegge."""
    _manda(utente, {"t": "fine", "c": chat})


def risveglio(utente: str, chat: str) -> None:
    """Un programma in sottofondo di quella chat e' finito (veglia.py): la pagina che ce l'ha davanti fa ripartire Jack."""
    _manda(utente, {"t": "risveglio", "c": chat})


def elenco(utente: str) -> None:
    _manda(utente, {"t": "elenco"})


def istantanea(utente: str, chat: str) -> dict | None:
    """Quello che Jack ha gia' scritto, per chi apre la chat a meta' risposta."""
    r = _RISPOSTE.get((utente, chat))
    if not r:
        return None
    if r["privata"]:
        return {"privata": True}
    return {"parziale": "".join(r["pezzi"]), "g": r["g"], "n": len(r["pezzi"]), "passi": list(r["passi"]),
            **({"schermo": r["schermo"]} if r.get("schermo") else {})}


def guarda(utente: str) -> bool:
    """Ha una pagina di Jack aperta da qualche parte?"""
    return bool(_PAGINE.get(utente))


def in_corso(utente: str) -> list[str]:
    return [c for (u, c) in list(_RISPOSTE) if u == utente]


def qualcuno_aspetta(da_meno_di: float = 180) -> bool:
    """C'e' una risposta in corso adesso, di chiunque: un lavoro che puo' aspettare la lascia passare (rilettura.py)."""
    adesso = time.time()
    return any(adesso - r["dal"] < da_meno_di for r in list(_RISPOSTE.values()))


async def flusso(utente: str, pagina: str):
    """Gli eventi per una pagina: prima «pronto» (le chat dove Jack sta rispondendo), poi tutto quello che succede."""
    p = apri(utente, pagina)
    scade = time.monotonic() + DURATA
    try:
        yield b"retry: 1500\n\n"
        from . import attese  # qui: attese usa questo modulo
        yield _riga({"t": "pronto", "in_corso": in_corso(utente), "attese": attese.in_attesa(utente), "finite": finite(utente)})
        while time.monotonic() < scade:
            try:
                riga = await asyncio.wait_for(p.coda.get(), timeout=PING)
            except asyncio.TimeoutError:
                yield b": ping\n\n"
                continue
            if riga is None:
                return
            yield riga
    finally:
        chiudi(utente, p)
