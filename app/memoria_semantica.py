"""Memoria per significato: ritrovare nelle chat passate le cose che c'entrano con quello che
l'utente sta chiedendo anche se usa parole diverse («abbonamento in palestra» ritrova «mi sono
iscritto al fitness a 40 euro al mese»), come quando ci si ricorda di cosa si parlava e non delle
parole esatte.

Come funziona: ogni messaggio diventa un «vettore di significato» (embedding) con un servizio
gratuito (Cloudflare Workers AI, modello multilingue bge-m3). Le frasi
che vogliono dire cose simili hanno vettori vicini. Si confronta la domanda con i messaggi gia'
trasformati.

Fluidita': l'indice si costruisce in sottofondo (mai mentre l'utente aspetta); al momento della
domanda si trasforma solo la domanda, con un tempo massimo breve: se il servizio e' lento si
risponde senza, come prima. Niente tabelle nuove nel database: l'indice vive in memoria e dopo un
riavvio si ricostruisce da solo (pochi secondi, gratis).

Memoria del server (512 MB su Render): ogni vettore sta in un array di float a 4 byte (non una lista
Python, 8 volte piu' grande), la cache dei vettori ha un tetto e gli indici di chi non usa Jack da un'ora si
buttano (si rifanno da soli). Il confronto gira in un thread: le altre chat non aspettano.
"""
from __future__ import annotations

import asyncio
import hashlib
from array import array
import math
import sys
import time

import httpx

from . import config, neuroni, quote_ai, storage

MODELLO_CLOUDFLARE = "@cf/baai/bge-m3"
SOGLIA = 0.55            # sotto, la somiglianza e' casuale (provato: argomenti diversi ~0,3, stesso tema >0,6)
MESSAGGI_INDICIZZATI = 400
LUNGHEZZA_MINIMA = 25    # «ok», «grazie» non dicono niente
TESTO_MASSIMO = 800
BLOCCO = 50
RINFRESCO = 120          # secondi tra un aggiornamento dell'indice e l'altro, per utente
ATTESA_DOMANDA = 1.5     # secondi massimi per trasformare la domanda

# username -> {chiave: (vettore normalizzato, info)}
_INDICI: dict[str, dict[str, tuple[list[float], dict]]] = {}
_ULTIMO: dict[str, float] = {}
_IN_CORSO: dict[str, asyncio.Task] = {}
_CACHE: dict[str, list[float]] = {}  # impronta del testo -> vettore (stesso testo, nessuna nuova chiamata)
_MAX_CACHE = 4000      # ~16 MB con bge-m3 (1024 numeri a 4 byte)
_MAX_INDICI = 60       # utenti con l'indice in memoria; poi si butta quello usato meno di recente


def disponibile() -> bool:
    return bool(config.CLOUDFLARE_API_TOKEN and config.CLOUDFLARE_ACCOUNT_ID)


def _normalizza(v: list[float]) -> array:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return array("f", (x / n for x in v))


async def _vettori_cloudflare(testi: list[str], attesa: float) -> list[list[float]]:
    url = f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}/ai/run/{MODELLO_CLOUDFLARE}"
    async with httpx.AsyncClient(timeout=attesa) as c:
        r = await c.post(url, json={"text": testi}, headers={"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"})
    r.raise_for_status()
    neuroni.segna(MODELLO_CLOUDFLARE, neuroni.token(sum(map(len, testi))))
    return r.json()["result"]["data"]


async def vettori(testi: list[str], attesa: float = 20) -> list[list[float]] | None:
    """Vettori normalizzati, uno per testo; None se nessun servizio risponde. Un indice costruito
    con un servizio non si confronta con l'altro: per questo si usa sempre il primo disponibile."""
    mancanti = [t for t in testi if _impronta(t) not in _CACHE]
    if mancanti:
        if not quote_ai.disponibile("cloudflare", MODELLO_CLOUDFLARE):
            return None  # quota finita: a ogni messaggio si aspettava il suo rifiuto (22/12/2026)
        grezzi = None
        try:
            if config.CLOUDFLARE_API_TOKEN and config.CLOUDFLARE_ACCOUNT_ID:
                grezzi = await _vettori_cloudflare(mancanti, attesa)
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
            stato = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else 0
            if stato == 429:  # riposa come le AI: un minuto, o mezz'ora se e' finita la quota del giorno
                quote_ai.da_errore("cloudflare", MODELLO_CLOUDFLARE, stato, exc.response.text, exc.response.headers)
            print(f"[memoria] vettori non disponibili: {stato or repr(exc)}", file=sys.stderr)
            return None
        if not grezzi or len(grezzi) != len(mancanti):
            return None
        if len(_CACHE) > _MAX_CACHE:
            _CACHE.clear()
        for t, v in zip(mancanti, grezzi):
            _CACHE[_impronta(t)] = _normalizza(v)
    return [_CACHE[_impronta(t)] for t in testi]


def _impronta(testo: str) -> str:
    return hashlib.sha1(testo.encode("utf-8", "replace")).hexdigest()


def _testo_da_indicizzare(m: dict) -> str:
    chi = "Utente" if m.get("role") == "user" else "Jack"
    return f"[{m.get('titolo') or 'Conversazione'}] {chi}: {' '.join((m.get('content') or '').split())[:TESTO_MASSIMO]}"


async def _aggiorna(username: str, includi_bloccate: bool) -> None:
    try:
        recenti = await asyncio.to_thread(storage.messaggi_recenti_utente, username, MESSAGGI_INDICIZZATI, includi_bloccate)
    except Exception as exc:  # noqa: BLE001 - la memoria non deve mai far fallire Jack
        print(f"[memoria] non riesco a leggere i messaggi: {exc!r}", file=sys.stderr)
        return
    indice = _INDICI.setdefault(_chiave(username, includi_bloccate), {})
    utili = [m for m in recenti if len((m.get("content") or "").strip()) >= LUNGHEZZA_MINIMA]
    nuovi = [m for m in utili if m["chiave"] not in indice]
    for i in range(0, len(nuovi), BLOCCO):
        pezzo = nuovi[i:i + BLOCCO]
        if not neuroni.basta_per_gli_indici():
            return
        vs = await vettori([_testo_da_indicizzare(m) for m in pezzo])
        if vs is None:
            return
        for m, v in zip(pezzo, vs):
            indice[m["chiave"]] = (v, {"conversation_id": m["conversation_id"], "titolo": m.get("titolo") or "Conversazione",
                                       "estratto": (m.get("content") or "")[:300], "data": m.get("created_at", ""),
                                       "role": m.get("role")})
    # Restano solo i messaggi ancora tra i recenti (chat cancellate o bloccate escono dall'indice).
    validi = {m["chiave"] for m in utili}
    for k in [k for k in indice if k not in validi]:
        del indice[k]


def _chiave(username: str, includi_bloccate: bool) -> str:
    return f"{username}\x00{'tutte' if includi_bloccate else 'libere'}"


def _libera_memoria() -> None:
    """Via gli indici di chi non usa Jack da un'ora, e i piu' vecchi oltre _MAX_INDICI: si ricostruiscono da soli."""
    adesso = time.monotonic()
    vecchi = sorted(_INDICI, key=lambda k: _ULTIMO.get(k, 0))
    for k in vecchi:
        if adesso - _ULTIMO.get(k, 0) > 3600 or len(_INDICI) > _MAX_INDICI:
            _INDICI.pop(k, None)
            if k in _IN_CORSO and _IN_CORSO[k].done():
                _IN_CORSO.pop(k, None)


def prepara(username: str, includi_bloccate: bool = False) -> None:
    """Aggiorna l'indice in sottofondo, se e' passato abbastanza tempo. Non aspetta mai."""
    if not username or not disponibile():
        return
    k = _chiave(username, includi_bloccate)
    if time.monotonic() - _ULTIMO.get(k, float("-inf")) < RINFRESCO or (k in _IN_CORSO and not _IN_CORSO[k].done()):
        return
    _ULTIMO[k] = time.monotonic()
    _libera_memoria()
    try:
        _IN_CORSO[k] = asyncio.get_running_loop().create_task(_aggiorna(username, includi_bloccate))
    except RuntimeError:
        pass


async def cerca(username: str, testo: str, escludi_conv: str = "", includi_bloccate: bool = False,
                limite: int = 5, attesa: float = ATTESA_DOMANDA) -> list[dict]:
    """I messaggi passati piu' vicini per significato, gia' filtrati per soglia. Lista vuota se
    l'indice non e' ancora pronto o il servizio non risponde in tempo."""
    prepara(username, includi_bloccate)
    indice = _INDICI.get(_chiave(username, includi_bloccate))
    testo = " ".join((testo or "").split())[:TESTO_MASSIMO]
    if not indice or len(testo) < 4:
        return []
    try:
        vs = await asyncio.wait_for(vettori([testo], attesa), attesa + 0.2)
    except asyncio.TimeoutError:
        return []
    if not vs:
        return []
    q = vs[0]

    def confronta() -> list:
        trovati = []
        for v, info in list(indice.values()):
            if info["conversation_id"] == escludi_conv:
                continue
            s = sum(a * b for a, b in zip(q, v))
            if s >= SOGLIA:
                trovati.append((s, info))
        return trovati

    punteggi = await asyncio.to_thread(confronta)  # qualche decina di millisecondi: fuori dal ciclo principale
    punteggi.sort(key=lambda x: x[0], reverse=True)
    uscita, viste = [], set()
    for s, info in punteggi:
        if (info["conversation_id"], info["estratto"][:80]) in viste:
            continue
        viste.add((info["conversation_id"], info["estratto"][:80]))
        uscita.append({**info, "somiglianza": round(s, 3)})
        if len(uscita) >= limite:
            break
    return uscita
