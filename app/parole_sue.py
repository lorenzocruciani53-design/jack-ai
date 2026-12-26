"""I nomi che l'utente usa davvero (persone, aziende, posti), da suggerire a chi trascrive la sua voce: «Ferrosud» veniva scritto
«Ferro Sud» (26/12/2026). Si prendono da quello che Jack ricorda e dai suoi messaggi, mai dalle chat bloccate col PIN, e solo se
nelle Impostazioni la memoria e la ricerca nelle chat sono accese. Restano in memoria mezz'ora: non si legge il database a ogni frase."""
from __future__ import annotations

import asyncio
import re
import time
from collections import Counter

from . import attachments, memoria, preferenze, storage

VALE = 30 * 60          # secondi
MASSIMO, LETTERE = 24, 260   # quanti nomi, e quanti caratteri in tutto: il suggerimento che il servizio legge e' corto
ASPETTA = 0.35          # la prima volta: se il database e' lento la frase parte senza nomi, dalla prossima ci sono
_NOTI: dict[str, tuple[float, attachments.Aiuto]] = {}
_IN_CORSO: dict[str, asyncio.Task] = {}

_NOME = re.compile(r"(?<![\w@/.#-])[A-ZÀ-Ý][\w'’]*[a-zà-ÿ][\w'’]*(?: (?:(?:d[aei]|de[li]|della|dello) )?[A-ZÀ-Ý][\w'’]*[a-zà-ÿ][\w'’]*){0,2}(?![\w@/])")
_COMUNI = frozenset("""jack internet gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedì martedì mercoledì
giovedì venerdì sabato domenica natale pasqua capodanno signor signora signore dottor dottore dottoressa grazie ciao buongiorno buonasera utente
ok sì no lei lui voi loro io tu iva pdf""".split())


def nomi_in(testo: str) -> list[str]:
    """I nomi propri scritti in mezzo a una frase. La prima parola della frase ha la maiuscola comunque: da sola non conta."""
    trovati = []
    for m in _NOME.finditer(testo or ""):
        prima = testo[:m.start()].rstrip(" \t\"«(“")
        nome = m.group()
        if not prima or prima[-1] in ".!?:;\n•*-–":
            continue
        if nome.lower() not in _COMUNI and 3 <= len(nome) <= 40 and not any(c.isdigit() for c in nome):
            trovati.append(nome)
    return trovati


def scegli(ricordi: list[str], messaggi: list[str]) -> list[str]:
    """Prima quelli che Jack ricorda, poi quelli scritti almeno in due messaggi (uno solo puo' essere una parola trascritta male)."""
    dai_ricordi = Counter(n for t in ricordi for n in set(nomi_in(t)))
    dai_messaggi = Counter(n for t in messaggi if len(t) <= 1500 for n in set(nomi_in(t)))
    ordine = [n for n, _ in dai_messaggi.most_common() if n in dai_ricordi] + [n for n, _ in dai_ricordi.most_common()] \
        + [n for n, volte in dai_messaggi.most_common() if volte >= 2]
    uscita, lungo = [], 0
    for nome in dict.fromkeys(ordine):
        if len(uscita) >= MASSIMO or lungo + len(nome) + 2 > LETTERE:
            break
        uscita.append(nome)
        lungo += len(nome) + 2
    return uscita


def _leggi(username: str) -> attachments.Aiuto:
    prefs = preferenze.ottieni(username)
    ricordi = [str(f.get("testo") or "") for f in memoria.elenca_fatti(username)] if prefs.get("memoria") else []
    messaggi = [str(m.get("content") or "") for m in storage.messaggi_recenti_utente(username, limit=200) if m.get("role") == "user"] if prefs.get("cerca_chat") else []
    return attachments.Aiuto(tuple(scegli(ricordi, messaggi)), attesa=str(prefs.get("lingua") or prefs.get("lingua_app") or "it"))


async def _prepara(username: str) -> attachments.Aiuto:
    try:
        aiuto = await asyncio.to_thread(_leggi, username)
    except Exception as exc:  # noqa: BLE001 - i nomi sono un aiuto: senza, la voce funziona lo stesso
        print(f"[voce] nomi non letti: {type(exc).__name__}")
        aiuto = attachments.SENZA_AIUTO
    finally:
        _IN_CORSO.pop(username, None)
    if len(_NOTI) > 2000:
        _NOTI.clear()
    _NOTI[username] = (time.monotonic(), aiuto)
    return aiuto


async def di(username: str) -> attachments.Aiuto:
    """I nomi di questa persona, e la lingua in cui usa Jack. Scaduti: si usano ancora quelli di prima mentre si rileggono in sottofondo."""
    noti = _NOTI.get(username)
    if noti and time.monotonic() - noti[0] < VALE:
        return noti[1]
    lavoro = _IN_CORSO.get(username)
    if lavoro is None:
        lavoro = _IN_CORSO[username] = asyncio.create_task(_prepara(username))
    if noti:
        return noti[1]
    try:
        return await asyncio.wait_for(asyncio.shield(lavoro), ASPETTA)
    except TimeoutError:
        return attachments.SENZA_AIUTO


def dimentica(username: str) -> None:
    _NOTI.pop(username, None)
