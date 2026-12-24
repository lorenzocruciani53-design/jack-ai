"""«Jack ha bisogno di te»: quando Jack, a meta' di un lavoro, ha bisogno dell'utente (un permesso, il PIN del PC, una
scelta come la qualita' di un disegno).

Prima la scheda compariva solo nella pagina che aveva scritto il messaggio: col telefono bloccato, o con Jack aperto altrove,
nessuno la vedeva e dopo cinque minuti scadeva in silenzio (23/12/2026: «sospende il telefono, mi manda una notifica,
Jack serve il tuo intervento, clicco, mi entra nella chat e ci sta il quiz»). Adesso ogni scheda:
- arriva su tutte le pagine aperte (diretta.py) e si ritrova riaprendo la chat (/api/chat/in-corso, «attese»);
- se entro pochi secondi nessuno l'ha davanti parte una notifica, che apre proprio quella chat; se il lavoro e' fermo ad
  aspettare, una seconda dopo un minuto e mezzo;
- con la risposta data da un dispositivo si chiude da sola sugli altri.

Due modi: le schede che fermano il lavoro (permessi e PIN, collegamento_pc.py) e le scelte che non lo fermano (chiedi): Jack
intanto va avanti con la risposta consigliata e, se l'utente sceglie altro, cambia in corsa.
Tutto in memoria, come le risposte in corso: il server ha un processo solo.
"""
from __future__ import annotations

import asyncio
import json
import secrets
import sys
import time

from . import diretta, push

PRIMA = 5          # secondi prima della notifica: chi ha la chat davanti la scheda l'ha gia' vista
SECONDA = 90       # il lavoro e' fermo ad aspettare: una seconda notifica, poi basta
MAX_APERTE = 200   # tra tutti gli utenti: oltre, le piu' vecchie si lasciano andare

TITOLO = "Jack ha bisogno di te"
# Sulla schermata bloccata si legge di cosa si tratta, mai il contenuto (messaggi, comandi, nomi): la chat puo' avere il PIN.
_CORPI = {
    "schermo": "Posso usare mouse e tastiera del PC?",
    "comando": "Mi serve il tuo sì per eseguire un comando.",
    "file": "Mi serve il tuo sì per cambiare un file.",
    "sistema": "Mi serve il tuo sì per cambiare un'impostazione del PC.",
    "messaggio": "Mi serve il tuo sì per mandare un messaggio.",
    "accendi": "Posso accendere il PC?",
    "connettore": "Mi serve il tuo sì per usare un'app collegata.",
    "estraneo": "Mi serve il tuo sì per una cosa che non mi hai chiesto tu.",
    "elimina": "Mi serve il tuo sì per eliminare delle chat.",
    "accesso-pc": "Serve il PIN per entrare nel PC.",
    "scelta": "Ho una domanda sul lavoro che sto facendo.",
}

_APERTE: dict[str, dict] = {}
_LAVORI: set = set()


def _corpo(tipo: str, dati: dict) -> str:
    if tipo == "scelta":
        return str(dati.get("avviso") or _CORPI["scelta"])[:160]
    return _CORPI.get(tipo if tipo != "consenso" else str(dati.get("tipo") or ""), _CORPI["comando"])


def _in_sottofondo(coro) -> asyncio.Task | None:
    try:
        lavoro = asyncio.get_running_loop().create_task(coro)
    except RuntimeError:  # fuori dal server (prove, lavori senza loop): niente notifica
        coro.close()
        return None
    _LAVORI.add(lavoro)
    lavoro.add_done_callback(_LAVORI.discard)
    return lavoro


def apri(utente: str, chat: str, tipo: str, dato, *, url: str = "/chat", privata: bool = False) -> None:
    """Una scheda appena mandata alla pagina che ha scritto (evento «consenso», «accesso-pc» o «scelta»): da qui va anche
    alle altre, si ricorda per chi riapre la chat e, se nessuno la guarda, diventa una notifica."""
    try:
        dati = json.loads(dato) if isinstance(dato, str) else dict(dato)
    except (TypeError, ValueError):
        return
    chiave = str(dati.get("id") or "")
    if not chiave or not utente or chiave in _APERTE:
        return
    while len(_APERTE) >= MAX_APERTE:
        chiudi(next(iter(_APERTE)))
    voce = {"id": chiave, "utente": utente, "chat": chat, "tipo": tipo, "dati": dati, "url": url, "privata": privata,
            "vista": False, "dal": time.time(), "ferma": tipo != "scelta"}
    _APERTE[chiave] = voce
    diretta.attesa(utente, chat, {"t": "attesa", "c": chat, "k": tipo, "url": url, "id": chiave,
                                  **({} if privata else {"d": dati})})
    voce["timer"] = _in_sottofondo(_avvisa(voce))


async def _avvisa(voce: dict) -> None:
    await asyncio.sleep(PRIMA)
    if voce["vista"] or voce["id"] not in _APERTE:
        return
    await _notifica(voce)
    if voce["ferma"]:
        await asyncio.sleep(max(0, SECONDA - PRIMA))
        if not voce["vista"] and voce["id"] in _APERTE:
            await _notifica(voce)


async def _notifica(voce: dict) -> None:
    corpo = _CORPI["scelta"] if voce["privata"] and voce["tipo"] == "scelta" else _corpo(voce["tipo"], voce["dati"])
    try:
        await asyncio.to_thread(push.manda, voce["utente"], TITOLO, corpo, voce["url"], {"tag": "jack-attesa"})
        voce["notificata"] = True
    except Exception as exc:  # noqa: BLE001 - una notifica non riuscita non ferma il lavoro
        print(f"[attese] notifica non mandata: {exc!r}", file=sys.stderr)


def vista(utente: str, chiave: str) -> bool:
    """Una pagina ce l'ha davanti a qualcuno: la notifica non serve."""
    voce = _APERTE.get(str(chiave or ""))
    if not voce or voce["utente"] != utente:
        return False
    voce["vista"] = True
    return True


def chiudi(chiave: str, esito: str = "scaduta") -> None:
    """Risposta data, scaduta o non serve piu': la scheda si chiude dappertutto."""
    voce = _APERTE.pop(str(chiave or ""), None)
    if not voce:
        return
    timer = voce.get("timer")
    if timer and not timer.done():
        timer.cancel()
    diretta.attesa(voce["utente"], voce["chat"], {"t": "attesa-chiusa", "c": voce["chat"], "id": voce["id"], "esito": esito},
                   a_tutte=True)


def fine(utente: str, chat: str) -> None:
    """La risposta di quella chat e' finita (o fermata): le schede rimaste aperte non servono piu'."""
    for chiave in [k for k, v in _APERTE.items() if v["utente"] == utente and v["chat"] == chat]:
        chiudi(chiave, "finita")


def di(utente: str, chat: str) -> list[dict]:
    """Le schede aperte di una chat, per chi la apre adesso (chi chiama ha gia' controllato il PIN)."""
    return [{"k": v["tipo"], "d": v["dati"]} for v in _APERTE.values() if v["utente"] == utente and v["chat"] == chat]


def in_attesa(utente: str) -> list[dict]:
    """Le chat che aspettano l'utente, per il segno nell'elenco: niente contenuti."""
    return [{"c": v["chat"], "id": v["id"], "k": v["tipo"], "url": v["url"]} for v in _APERTE.values() if v["utente"] == utente]


# ------------------------------------------------------------------ scelte che non fermano il lavoro

def chiedi(avvisa, dati: dict, quando_sceglie) -> str:
    """Una domanda con i pulsanti mentre il lavoro va avanti. avvisa(json) la manda alla pagina (evento «scelta»);
    quando_sceglie(valore) si chiama con la risposta. dati: titolo, nota, opzioni [{v, t, n}], consigliata, avviso (la frase della
    notifica). Torna l'id, per chiuderla."""
    chiave = secrets.token_urlsafe(9)
    avvisa(json.dumps({"id": chiave, **dati}, ensure_ascii=False))
    voce = _APERTE.get(chiave)
    if voce:
        voce["risposta"] = quando_sceglie
    return chiave


async def rispondi(utente: str, chiave: str, valore: str) -> bool:
    """La scelta fatta coi pulsanti. False: scaduta, di un altro, o un valore che non c'e' tra le opzioni."""
    voce = _APERTE.get(str(chiave or ""))
    if not voce or voce["utente"] != utente or voce["tipo"] != "scelta" or not voce.get("risposta"):
        return False
    if valore not in {str(o.get("v")) for o in voce["dati"].get("opzioni") or []}:
        return False
    fai = voce.pop("risposta")
    chiudi(voce["id"], valore)
    try:
        await fai(valore)
    except Exception as exc:  # noqa: BLE001 - il PC non risponde: il lavoro resta com'era
        print(f"[attese] scelta non applicata: {exc!r}", file=sys.stderr)
        return False
    return True


async def rispondi_a_parole(utente: str, chat: str, argomento: str, valore: str) -> bool:
    """La stessa scelta scritta nella casella («fai veloce») invece che toccata."""
    for voce in list(_APERTE.values()):
        if voce["utente"] == utente and voce["dati"].get("argomento") == argomento and (not chat or voce["chat"] == chat):
            return await rispondi(utente, voce["id"], valore)
    return False
