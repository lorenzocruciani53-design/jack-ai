"""Dispositivi collegati a un account e ore di utilizzo.

Ogni accesso ha un suo identificativo dentro il cookie di sessione: togliendo un
dispositivo dall'elenco, quel cookie smette di valere. Tutto sta nella riga delle
preferenze dell'utente (chiavi che iniziano per "_"), senza nuove tabelle.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta

from . import config, preferenze, promemoria

_DURATA_CACHE = 60  # secondi: il controllo "e' stato tolto?" non legge il database a ogni richiesta
_revocati: dict[str, tuple[float, set]] = {}


def nuovo_id() -> str:
    return secrets.token_hex(8)


# --- nomi degli account eliminati: mai piu' riusati ------------------------------------------------------------------
# Un account eliminato lascia cookie validi sui suoi altri dispositivi (fino a un anno) e gettoni di Alexa: se il nome
# tornasse libero, chi si iscrive dopo e lo riceve si troverebbe quelle sessioni nel suo account. Si tiene solo
# un'impronta del nome (non il nome), in una riga interna comune.
_ELIMINATI = "_nomi_eliminati"
_eliminati: list = [0.0, set()]  # [scadenza della cache, impronte]


def _impronta_nome(username: str) -> str:
    chiave = (config.SECRET_KEY or "jack").encode()
    return hmac.new(chiave, str(username or "").strip().lower().encode(), hashlib.sha256).hexdigest()[:32]


def _impronte_eliminati() -> set:
    if time.monotonic() > _eliminati[0]:
        try:
            salvati = preferenze.interni(_ELIMINATI)  # solo le chiavi con "_" davanti si rileggono
            _eliminati[1] = set(salvati.get("_impronte") or []) | _eliminati[1]
        except Exception:  # noqa: BLE001 - database irraggiungibile: vale l'ultima risposta nota
            return _eliminati[1]
        _eliminati[0] = time.monotonic() + 300
    return _eliminati[1]


def nome_eliminato(username: str) -> bool:
    """Il nome era di un account eliminato? Allora nessuna sessione vale e nessuno lo riceve piu'."""
    return bool(username) and _impronta_nome(username) in _impronte_eliminati()


def segna_eliminato(username: str) -> None:
    impronta = _impronta_nome(username)

    def metti(d: dict) -> None:
        elenco = d.setdefault("_impronte", [])
        if impronta not in elenco:
            elenco.append(impronta)

    preferenze.aggiorna_interni(_ELIMINATI, metti)
    _eliminati[1].add(impronta)


def nome_da_user_agent(ua: str) -> str:
    """Un nome comprensibile: "Chrome su Windows", "App Jack su telefono Android"."""
    ua = ua or ""
    if "Android" in ua:
        sistema = "telefono Android"
    elif "iPhone" in ua or "iPad" in ua:
        sistema = "iPhone o iPad"
    elif "Windows" in ua:
        sistema = "Windows"
    elif "Mac OS" in ua:
        sistema = "Mac"
    else:
        sistema = "Linux" if "Linux" in ua else "un dispositivo sconosciuto"
    if "; wv)" in ua:
        programma = "App Jack"
    elif "Edg" in ua:
        programma = "Edge"
    elif "Firefox" in ua:
        programma = "Firefox"
    elif "Chrome" in ua or "CriOS" in ua:
        programma = "Chrome"
    elif "Safari" in ua:
        programma = "Safari"
    else:
        programma = "Browser"
    return f"{programma} su {sistema}"


def _adesso() -> datetime:
    return datetime.now(promemoria.FUSO)


def revocato(username: str, sid: str) -> bool:
    scadenza, elenco = _revocati.get(username, (0, set()))
    if time.monotonic() > scadenza:
        try:
            elenco = set(preferenze.interni(username).get("_revocati") or [])
        except Exception:
            return sid in elenco  # database irraggiungibile: vale l'ultima risposta nota
        _revocati[username] = (time.monotonic() + _DURATA_CACHE, elenco)
    return sid in elenco


_chiuse: dict[str, tuple[float, float, str]] = {}  # utente -> (scadenza della cache, chiuse fino a, sessione salva)


def chiusa(username: str, firmata: float, sid: str | None = None) -> bool:
    """La sessione firmata a quell'ora e' stata chiusa da `chiudi_tutte` (password cambiata, sospensione)?"""
    scadenza, fino, salva = _chiuse.get(username, (0, 0.0, ""))
    if time.monotonic() > scadenza:
        try:
            d = preferenze.interni(username)
            fino, salva = float(d.get("_sessioni_chiuse_fino") or 0), str(d.get("_sessione_salva") or "")
        except Exception:  # noqa: BLE001 - database irraggiungibile: vale l'ultima risposta nota
            return firmata <= fino and not (sid and sid == salva)
        _chiuse[username] = (time.monotonic() + _DURATA_CACHE, fino, salva)
    return firmata <= fino and not (sid and sid == salva)


def chiudi_tutte(username: str, tranne: str | None = None) -> None:
    """Chiude ogni sessione aperta fino a adesso, anche di dispositivi mai segnati nell'elenco
    (tranne `tranne`: il dispositivo da cui si e' appena cambiata la password)."""
    adesso = time.time()

    def metti(d: dict) -> None:
        d.update({"_sessioni_chiuse_fino": adesso, "_sessione_salva": tranne or ""})
        d["_dispositivi"] = {k: v for k, v in (d.get("_dispositivi") or {}).items() if tranne and k == tranne}

    preferenze.aggiorna_interni(username, metti)
    _chiuse.pop(username, None)


def segna(username: str, sid: str, user_agent: str, secondi: int = 0) -> None:
    """Il dispositivo si e' fatto vivo; `secondi` = tempo in cui Jack e' stato usato."""
    adesso = _adesso()

    def aggiorna(dati: dict) -> None:
        dispositivi = dati.get("_dispositivi") or {}
        voce = dispositivi.get(sid) or {"primo": adesso.isoformat()}
        voce.update(nome=nome_da_user_agent(user_agent), ultimo=adesso.isoformat())
        dispositivi[sid] = voce
        dati["_dispositivi"] = dict(sorted(dispositivi.items(), key=lambda x: x[1]["ultimo"], reverse=True)[:20])
        if secondi > 0:
            uso = dati.get("_uso") or {}
            giorno = adesso.date().isoformat()
            uso[giorno] = uso.get(giorno, 0) + secondi
            dati["_uso"] = dict(sorted(uso.items())[-90:])

    preferenze.aggiorna_interni(username, aggiorna)


def rimuovi(username: str, sid: str) -> None:
    def aggiorna(dati: dict) -> None:
        (dati.get("_dispositivi") or {}).pop(sid, None)
        dati["_revocati"] = ([x for x in dati.get("_revocati") or [] if x != sid] + [sid])[-100:]

    preferenze.aggiorna_interni(username, aggiorna)
    _revocati.pop(username, None)


def elenco(username: str, corrente: str | None) -> list[dict]:
    dispositivi = preferenze.interni(username).get("_dispositivi") or {}
    voci = [{"id": sid, "nome": v.get("nome", ""), "ultimo": v.get("ultimo", ""), "questo": sid == corrente}
            for sid, v in dispositivi.items()]
    return sorted(voci, key=lambda v: (v["questo"], v["ultimo"]), reverse=True)


def utilizzo(username: str, attivita: dict | None = None) -> dict:
    """Secondi di utilizzo: oggi, ultimi 7 e 30 giorni, e ogni giorno degli ultimi 30.
    attivita (facoltativa): {data: {"messaggi": n, "chat": [titoli]}} da unire ai giorni."""
    uso = preferenze.interni(username).get("_uso") or {}
    attivita = attivita or {}
    oggi = _adesso().date()
    giorni = [(oggi - timedelta(days=i)).isoformat() for i in range(30)]
    return {
        "oggi": uso.get(giorni[0], 0),
        "settimana": sum(uso.get(g, 0) for g in giorni[:7]),
        "mese": sum(uso.get(g, 0) for g in giorni),
        "giorni": [{"data": g, "secondi": uso.get(g, 0), "messaggi": (attivita.get(g) or {}).get("messaggi", 0),
                    "chat": (attivita.get(g) or {}).get("chat", [])} for g in reversed(giorni)],
    }
