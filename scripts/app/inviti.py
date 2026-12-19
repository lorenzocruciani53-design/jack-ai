"""Invita un amico: chi porta qualcuno che si registra col suo link E paga riceve 7 giorni di Plus in piu'
(Lorenzo, 19/12: il regalo arriva solo quando l'amico paga, una volta per amico).

- `link(username)`: il link personale, firmato (niente da salvare, non si puo' inventare quello di un altro).
- `segna_invitato(nuovo, codice)`: alla registrazione col link, l'account nuovo ricorda chi l'ha invitato.
- `ha_pagato(username)`: dai pagamenti (abbonamento o crediti pagati davvero): premia chi l'ha invitato.
- `bonus_attivo(dati)`: i giorni di Plus regalati, letti da `piani.piano_di`.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from itsdangerous import BadSignature, URLSafeSerializer

from . import config, crediti, preferenze, users

COOKIE = "jack_invito"
GIORNI_REGALO = 7
MAX_PREMI = 52  # un anno di settimane: oltre, niente (contro i giri strani)


def _firma() -> URLSafeSerializer:
    return URLSafeSerializer(config.SECRET_KEY or "jack", salt="jack-invito")


def codice(username: str) -> str:
    return _firma().dumps(username)


def link(base: str, username: str) -> str:
    return f"{base.rstrip('/')}/?modo=registrati&invito={codice(username)}"


def chi_invita(cod: str) -> str | None:
    try:
        nome = _firma().loads(cod or "")
    except BadSignature:
        return None
    return nome if isinstance(nome, str) and users.ottieni_utente(nome) else None


def segna_invitato(nuovo: str, cod: str) -> bool:
    """L'account appena nato si ricorda chi l'ha invitato (non se stesso)."""
    da = chi_invita(cod)
    if not da or da == nuovo:
        return False
    preferenze.aggiorna_interni(nuovo, lambda d: d.setdefault("_invitato_da", da))
    preferenze.aggiorna_interni(da, lambda d: d.__setitem__("_invitati", int(d.get("_invitati") or 0) + 1))
    return True


def _adesso() -> datetime:
    return datetime.now(timezone.utc)


def bonus_attivo(dati: dict | None) -> bool:
    fino = (dati or {}).get("_plus_regalato_fino")
    try:
        return bool(fino) and datetime.fromisoformat(fino) > _adesso()
    except (TypeError, ValueError):
        return False


def ha_pagato(username: str) -> str | None:
    """L'account ha pagato davvero: chi l'ha invitato riceve i suoi 7 giorni (una volta sola). Chi e' stato premiato."""
    esito: dict = {}

    def segna(d: dict) -> None:
        if d.get("_invitato_da") and not d.get("_invito_premiato"):
            d["_invito_premiato"] = _adesso().isoformat()
            esito["da"] = d["_invitato_da"]

    preferenze.aggiorna_interni(username, segna)
    da = esito.get("da")
    if not da:
        return None

    def premia(d: dict) -> None:
        if int(d.get("_premi_invito") or 0) >= MAX_PREMI:
            return
        d["_premi_invito"] = int(d.get("_premi_invito") or 0) + 1
        try:
            base = max(_adesso(), datetime.fromisoformat(d.get("_plus_regalato_fino") or ""))
        except ValueError:
            base = _adesso()
        fine = base + timedelta(days=GIORNI_REGALO)
        d["_plus_regalato_fino"] = fine.isoformat()
        crediti.da_dire(d, f"Un amico che hai invitato si è abbonato: hai {GIORNI_REGALO} giorni di Plus in più, "
                           f"fino al {fine.astimezone().strftime('%d/%m/%Y')}. Grazie!", tipo="invito")

    preferenze.aggiorna_interni(da, premia)
    return da


def stato(base: str, username: str) -> dict:
    d = preferenze.interni(username)
    return {"link": link(base, username), "invitati": int(d.get("_invitati") or 0),
            "premi": int(d.get("_premi_invito") or 0), "giorni": GIORNI_REGALO,
            "regalo_fino": d.get("_plus_regalato_fino") if bonus_attivo(d) else None}
