"""Le chat temporanee (26/12/2026): di quello che ci si scrive a Jack non resta una copia.

La chat vive sul dispositivo di chi la scrive (static/temporanee.js), che a ogni messaggio la rimanda tutta. Qui passa e basta: sta nella
memoria del processo mentre Jack risponde e per qualche minuto dopo (DURATA), cosi' se la connessione cade la risposta si ritrova. Mai nel
database, ne' nei dati locali, ne' nell'archivio dei file, ne' nella ricerca, ne' nei ricordi.

Chi salva e chi legge non lo sa: storage.py e media.py guardano di chi e' la chat e passano da qui. Il numero di una chat temporanea
comincia con «tmp-» e lo sceglie il dispositivo: si apre solo a chi l'ha creata.

ADESSO dice a tutto quello che lavora a una risposta (anche nei thread e nei lavori che partono da li') che la chat e' temporanea:
{"chat", "zero": senza niente di quello che Jack sa di lui, "padre": la chat normale di cui questa e' una parentesi}.
"""
from __future__ import annotations

import contextvars
import re
import threading
import time
import uuid
from datetime import datetime, timezone

DURATA = 10 * 60                 # secondi dall'ultima volta che e' servita
MASSIMO_MESSAGGI = 600
MASSIMO_TESTO = 4_000_000        # caratteri di una chat, tutti insieme
MASSIMO_CHAT = 12                # di una persona insieme, in memoria
MASSIMO_FILE = 20 * 2**20        # byte di un file
FILE_DI_UNO = 40 * 2**20
FILE_DI_TUTTI = 120 * 2**20      # il server ha 512 MB in tutto

ADESSO: contextvars.ContextVar[dict | None] = contextvars.ContextVar("jack_temporanea", default=None)

_RE_ID = re.compile(r"tmp-[0-9a-f]{32}")
_RE_FILE = re.compile(r"[0-9a-f]{32}")
_CHIAVI_EXTRA = ("passi", "tempi", "pensato", "fonti", "ricevute", "azioni", "riservato", "tappe", "riassunto")
_GUARDIA = threading.RLock()
_CHAT: dict[str, dict] = {}      # numero -> {"utente", "titolo", "messaggi", "nata", "usata", "progetto"}
_FILE: dict[str, dict] = {}      # numero -> {"utente", "chat", "tipo", "dati", "testo", "usato"}


class Troppo(ValueError):
    """Con la frase per chi sta scrivendo."""


def e_temporanea(conv_id) -> bool:
    return isinstance(conv_id, str) and conv_id.startswith("tmp-")


def valida(conv_id) -> bool:
    return isinstance(conv_id, str) and bool(_RE_ID.fullmatch(conv_id))


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


def pulisci(adesso: float | None = None) -> None:
    """Via quelle che non servono da un po'. Mai una a cui Jack sta rispondendo."""
    from .web_comune import _IN_CORSO

    adesso = time.time() if adesso is None else adesso
    with _GUARDIA:
        for cid in [c for c, v in _CHAT.items() if adesso - v["usata"] > DURATA and c not in _IN_CORSO.get(v["utente"], {})]:
            dimentica(_CHAT[cid]["utente"], cid)
        for fid in [f for f, v in _FILE.items() if adesso - v["usato"] > DURATA and v["chat"] not in _CHAT]:
            del _FILE[fid]


async def tieni_pulito() -> None:
    """Gira per sempre: senza, l'ultima chat della sera resterebbe in memoria fino al messaggio temporaneo dopo."""
    import asyncio

    while True:
        await asyncio.sleep(60)
        pulisci()


def _messaggio(m) -> dict | None:
    if not isinstance(m, dict) or m.get("role") not in ("user", "assistant") or not isinstance(m.get("content"), str):
        return None
    extra = m.get("extra") if isinstance(m.get("extra"), dict) else {}
    extra = {k: extra[k] for k in _CHIAVI_EXTRA if k in extra}
    return {"role": m["role"], "content": m["content"], "created_at": str(m.get("created_at") or _ora())[:40], "extra": extra or None}


def apri(utente: str, conv_id: str, storia, progetto: str = "", titolo: str = "") -> bool:
    """La chat come ce l'ha il dispositivo. storia None: vale quella che c'e' gia' qui. False se non e' sua o il numero non va."""
    if not utente or not valida(conv_id):
        return False
    pulisci()
    with _GUARDIA:
        c = _CHAT.get(conv_id)
        if c and c["utente"] != utente:
            return False
        if not c:
            mie = sorted((k for k, v in _CHAT.items() if v["utente"] == utente), key=lambda k: _CHAT[k]["usata"])
            for vecchia in mie[:max(0, len(mie) - MASSIMO_CHAT + 1)]:
                dimentica(utente, vecchia)
            c = _CHAT[conv_id] = {"utente": utente, "titolo": "", "messaggi": [], "nata": _ora(), "usata": time.time(), "progetto": None}
        if isinstance(storia, list):
            messaggi = [x for m in storia if (x := _messaggio(m))]
            if len(messaggi) > MASSIMO_MESSAGGI or sum(len(m["content"]) for m in messaggi) > MASSIMO_TESTO:
                raise Troppo("Questa chat temporanea è diventata troppo lunga: tieni quello che ti serve e aprine una nuova.")
            for prima, m in zip(c["messaggi"], messaggi):   # il riassunto fatto dopo l'ultima risposta il dispositivo non l'ha ancora visto
                if prima["content"] == m["content"] and (prima["extra"] or {}).get("riassunto"):
                    m["extra"] = {**(m["extra"] or {}), "riassunto": prima["extra"]["riassunto"]}
            c["messaggi"] = messaggi
        c.update(usata=time.time(), progetto=progetto or None, titolo=str(titolo or "")[:60])
    return True


def dimentica(utente: str, conv_id: str) -> bool:
    """Chiusa dal dispositivo (o scaduta): via la chat e i suoi file."""
    with _GUARDIA:
        c = _CHAT.get(conv_id)
        if c and c["utente"] != utente:
            return False
        for fid in [f for f, v in _FILE.items() if v["chat"] == conv_id and v["utente"] == utente]:
            del _FILE[fid]
        _CHAT.pop(conv_id, None)
    from . import ai_router

    ai_router.scorda_chat(utente, conv_id)   # la foto da disegnare, chi ha risposto l'ultima volta
    return bool(c)


def dimentica_tutte(utente: str) -> None:
    with _GUARDIA:
        for cid in [c for c, v in _CHAT.items() if v["utente"] == utente]:
            dimentica(utente, cid)


# ------------------------------------------------------------------ per storage.py: le stesse funzioni, con la stessa forma

def _di(conv_id: str) -> dict:
    c = _CHAT.get(conv_id)
    if c:
        c["usata"] = time.time()
    return c or {"messaggi": []}


def ottieni_conversazione(utente: str, conv_id: str) -> dict | None:
    c = _CHAT.get(conv_id)
    if not c or c["utente"] != utente:
        return None
    return {"id": conv_id, "username": utente, "title": c["titolo"] or "Chat temporanea", "title_locked": True, "updated_at": _ora(),
            "created_at": c["nata"], "pinned": False, "project_id": c["progetto"], "locked": False, "archived": False, "temporanea": True}


def messaggi(conv_id: str, limit: int | None = None) -> list[dict]:
    tutti = _di(conv_id)["messaggi"]
    return [{"role": m["role"], "content": m["content"]} for m in (tutti[-limit:] if limit else tutti)]


def tutti_messaggi(conv_id: str) -> list[dict]:
    """Anche quello che di solito e' solo per Jack: il dispositivo e' l'unico posto dove resta, e glielo ridara'."""
    return [{"role": m["role"], "content": m["content"], "created_at": m["created_at"], **({"extra": m["extra"]} if m["extra"] else {})}
            for m in _di(conv_id)["messaggi"]]


def messaggi_per_ai(conv_id: str) -> list[dict]:
    return [{"role": m["role"], "content": m["content"], **{k: v for k, v in (m["extra"] or {}).items() if k in ("riassunto", "riservato", "azioni", "ricevute", "tappe")}}
            for m in _di(conv_id)["messaggi"]]


def per_il_dispositivo(conv_id: str, da: int) -> dict:
    """I messaggi nuovi, dalla posizione `da`, e i riassunti di quelli di prima: il dispositivo li mette da parte."""
    tutti = tutti_messaggi(conv_id)
    return {"da": da, "messaggi": tutti[da:],
            "riassunti": {str(i): m["extra"]["riassunto"] for i, m in enumerate(tutti[:da]) if (m.get("extra") or {}).get("riassunto")}}


def metti_extra(conv_id: str, posizione: int, campi: dict) -> bool:
    tutti = _di(conv_id)["messaggi"]
    if not 0 <= posizione < len(tutti):
        return False
    tutti[posizione]["extra"] = {**(tutti[posizione]["extra"] or {}), **campi}
    return True


def leggi_extra(conv_id: str, posizione: int) -> dict:
    tutti = _di(conv_id)["messaggi"]
    return dict(tutti[posizione]["extra"] or {}) if 0 <= posizione < len(tutti) else {}


def tronca_messaggi(conv_id: str, da_indice: int) -> None:
    del _di(conv_id)["messaggi"][max(0, da_indice):]


def salva_messaggio(conv_id: str, role: str, content: str, extra: dict | None = None) -> None:
    """Se intanto l'ha chiusa non si riapre: la risposta arrivata tardi si perde, com'e' giusto."""
    if conv_id in _CHAT:
        _di(conv_id)["messaggi"].append({"role": role, "content": content, "created_at": _ora(), "extra": extra})


# ------------------------------------------------------------------ per media.py: i file di una chat temporanea

def _posto(utente: str, peso: int) -> None:
    if peso > MASSIMO_FILE:
        raise Troppo(f"In una chat temporanea un file arriva a {MASSIMO_FILE // 2**20} MB.")
    pesi = [(v["utente"], len(v["dati"])) for v in _FILE.values()]
    if sum(p for u, p in pesi if u == utente) + peso > FILE_DI_UNO:
        raise Troppo("Hai messo tanti file nelle chat temporanee: chiudine una, o aspetta qualche minuto.")
    if sum(p for _, p in pesi) + peso > FILE_DI_TUTTI:
        raise Troppo("Adesso non c'è posto per altri file nelle chat temporanee: riprova tra qualche minuto.")


def metti_file(utente: str, tipo: str, dati: bytes, chat: str = "", fid: str = "") -> str:
    """Il numero del file. fid: lo rimanda il dispositivo, dopo che qui era gia' stato dimenticato."""
    if fid and not _RE_FILE.fullmatch(fid):
        raise Troppo("Questo file non si riconosce.")
    chat = chat or (ADESSO.get() or {}).get("chat") or ""
    with _GUARDIA:
        gia = _FILE.get(fid) if fid else None
        if gia and gia["utente"] != utente:
            raise Troppo("Questo file non si riconosce.")
        if not gia:
            _posto(utente, len(dati))
        fid = fid or uuid.uuid4().hex
        _FILE[fid] = {"utente": utente, "chat": chat, "tipo": tipo, "dati": bytes(dati), "testo": None, "usato": time.time()}
    return fid


def file(fid: str, utente: str) -> dict | None:
    v = _FILE.get(fid)
    if not v or v["utente"] != utente:
        return None
    v["usato"] = time.time()
    return v


def e_un_file(fid: str) -> bool:
    return fid in _FILE


def testo_del_file(fid: str, testo: str | None = None) -> str | None:
    v = _FILE.get(fid)
    if not v:
        return None
    if testo is not None:
        v["testo"] = testo
    return v["testo"]


def togli_file(utente: str, fid: str) -> bool:
    with _GUARDIA:
        if (_FILE.get(fid) or {}).get("utente") != utente:
            return False
        del _FILE[fid]
    return True


def quali_mancano(utente: str, conv_id: str, nomi) -> list[str]:
    """Dei file che il dispositivo ha in questa chat, quelli che qui non ci sono piu' e vanno rimandati."""
    return [n for n in nomi[:100] if isinstance(n, str) and _RE_FILE.fullmatch(n) and not file(n, utente)] if conv_id else []


# ------------------------------------------------------------------ cosa cambia per Jack

# Lascerebbero la richiesta da qualche parte (un lavoro in sottofondo, un sito in bozza) o un ricordo nuovo.
_MAI = {"ricorda_informazione", "avvia_lavoro_in_sottofondo", "squadra_avvia", "fai_un_sito", "scrivi_alle_chat"}
_DA_ZERO = {"elenca_informazioni_salvate", "dimentica_informazione", "cerca_nelle_conversazioni_passate", "guarda_chat"}


def strumenti(tools: list[dict]) -> list[dict]:
    t = ADESSO.get()
    if not t:
        return tools
    via = _MAI | (_DA_ZERO if t.get("zero") else set())
    return [x for x in tools if x["function"]["name"] not in via]


def preferenze(prefs: dict) -> dict:
    """«Parti da zero»: resta la lingua, non quello che Jack sa di chi scrive."""
    t = ADESSO.get()
    if not t or not t.get("zero"):
        return prefs
    return {**prefs, "memoria": False, "cerca_chat": False, "istruzioni_personali": "", "nome_preferito": "", "usi": [], "tono": "", "stile_risposte": ""}


def nel_prompt() -> str:
    t = ADESSO.get()
    if not t:
        return ""
    dove = "Questa e' una parentesi privata dentro una chat normale" if t.get("padre") else "Questa e' una chat temporanea"
    testo = (f"\n\nCHAT TEMPORANEA. {dove}: resta solo sul dispositivo dell'utente e poi sparisce. Qui non salvi ricordi: se ti chiede di ricordare qualcosa, "
             "di' che per farlo deve premere «Tieni» sotto la risposta o in alto. Non dire mai che nessuno la vede: il testo passa dal servizio che risponde. "
             "Quello che fai fuori dalla chat (un messaggio mandato, un promemoria, un file sul PC) resta: se lo fai, dillo in una riga.")
    if t.get("copia"):
        testo += (" Lavori su una COPIA del progetto (senza .git e senza le librerie installate: se servono, reinstallale li'): quello vero non cambia finche' "
                  "l'utente non preme «Applica», nel menu in alto della sessione. Non dire che hai cambiato il suo progetto: hai cambiato la copia.")
    if t.get("senza_team"):
        testo += " Da questa chat non arrivi ai dati del Team dell'utente: l'ha scelto chi lo gestisce. Se te li chiede, diglielo e proponi una chat normale."
    if t.get("zero"):
        testo += " L'utente ha scelto di partire da zero: non sai niente di lui, e non fai finta di sapere."
    return testo
