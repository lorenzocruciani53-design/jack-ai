"""Invita un amico: chi porta qualcuno che si registra col suo link E paga riceve 7 giorni di Plus in piu'
(Lorenzo, 19/12: il regalo arriva solo quando l'amico paga, una volta per amico).

- `link(username)`: il link personale, firmato (niente da salvare, non si puo' inventare quello di un altro).
- `segna_invitato(nuovo, codice)`: alla registrazione col link, l'account nuovo ricorda chi l'ha invitato.
- `ha_pagato(username, pagamento)`: dai pagamenti (abbonamento o crediti pagati davvero): premia chi l'ha invitato.
- `rimborsato(username, pagamento)`: quel pagamento e' tornato indietro: il regalo si riprende.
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
    """L'account appena nato si ricorda chi l'ha invitato (non se stesso). Si chiama quando l'iscrizione e' andata in porto: qui l'invito si conta."""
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


def _regalo_fino(d: dict) -> datetime:
    """Fino a quando arrivano i giorni regalati, o adesso se sono finiti."""
    try:
        return max(_adesso(), datetime.fromisoformat(d.get("_plus_regalato_fino") or ""))
    except ValueError:
        return _adesso()


def ha_pagato(username: str, pagamento: str = "") -> str | None:
    """L'account ha pagato davvero (`pagamento`: quale fattura o acquisto): chi l'ha invitato riceve i suoi 7 giorni (una volta
    sola). Chi e' stato premiato."""
    esito: dict = {}

    def segna(d: dict) -> None:
        # Un pagamento gia' rimborsato non torna a contare, nemmeno se Stripe rimanda l'avviso di prima.
        if not d.get("_invitato_da") or pagamento in (d.get("_invito_resi") or []):
            return
        if not d.get("_invito_premiato"):
            d["_invito_premiato"], d["_invito_pagato"] = _adesso().isoformat(), pagamento
            esito["da"] = d["_invitato_da"]
        elif pagamento and pagamento not in (d.get("_invito_pagato"), *(d.get("_invito_altri") or [])):
            d["_invito_altri"] = [*(d.get("_invito_altri") or []), pagamento][-20:]  # se il primo torna indietro, il premio resta per questo

    preferenze.aggiorna_interni(username, segna)
    da = esito.get("da")
    if not da:
        return None

    def premia(d: dict) -> None:
        if int(d.get("_premi_invito") or 0) >= MAX_PREMI:
            return
        esito["dato"] = True
        d["_premi_invito"] = int(d.get("_premi_invito") or 0) + 1
        dovuti = float(d.pop("_giorni_in_debito", 0) or 0)  # gia' goduti per un amico poi rimborsato (rimborsato)
        giorni = max(0.0, GIORNI_REGALO - dovuti)
        if dovuti > GIORNI_REGALO:
            d["_giorni_in_debito"] = dovuti - GIORNI_REGALO
        if giorni < 0.5:
            crediti.da_dire(d, "Un amico che hai invitato si è abbonato: questa volta i giorni di Plus coprono quelli che avevi già "
                               "usato per un amico poi rimborsato. Grazie!", tipo="invito")
            return
        fine = _regalo_fino(d) + timedelta(days=giorni)
        d["_plus_regalato_fino"] = fine.isoformat()
        quanti = "un giorno" if round(giorni) == 1 else f"{round(giorni)} giorni"
        crediti.da_dire(d, f"Un amico che hai invitato si è abbonato: hai {quanti} di Plus in più, "
                           f"fino al {fine.astimezone().strftime('%d/%m/%Y')}. Grazie!", tipo="invito")

    preferenze.aggiorna_interni(da, premia)
    if not esito.get("dato"):  # nessun regalo: non ci sara' niente da riprendere
        preferenze.aggiorna_interni(username, lambda d: d.pop("_invito_pagato", None))
    return da


def rimborsato(username: str, pagamento: str) -> str | None:
    """Quel pagamento e' tornato indietro (recesso, rimborso, contestazione): il regalo fatto a chi aveva invitato si riprende, a meno
    che l'amico ne abbia un altro buono, e se un giorno paga davvero vale di nuovo. I giorni gia' goduti si scalano dal prossimo regalo: se no bastava un amico
    che paga, aspetta una settimana e recede per avere Plus gratis quante volte si vuole."""
    esito: dict = {}

    def segna(d: dict) -> None:
        if not pagamento or not d.get("_invitato_da"):
            return
        # Tutti quelli tornati indietro, non solo quello premiato: riaprendo la pagina di un altro il premio ripartiva.
        d["_invito_resi"] = [*(x for x in d.get("_invito_resi") or [] if x != pagamento), pagamento][-200:]
        altri = [x for x in d.pop("_invito_altri", None) or [] if x != pagamento]
        if d.get("_invito_premiato") and d.get("_invito_pagato") == pagamento:
            if altri:
                d["_invito_pagato"] = altri.pop(0)
            else:
                del d["_invito_premiato"], d["_invito_pagato"]
                esito["da"] = d["_invitato_da"]
        if altri:
            d["_invito_altri"] = altri

    preferenze.aggiorna_interni(username, segna)
    da = esito.get("da")
    if not da:
        return None

    def riprendi(d: dict) -> None:
        d["_premi_invito"] = max(0, int(d.get("_premi_invito") or 0) - 1)
        fino = _regalo_fino(d)
        restano = min(float(GIORNI_REGALO), (fino - _adesso()) / timedelta(days=1))
        if restano > 0:
            d["_plus_regalato_fino"] = (fino - timedelta(days=restano)).isoformat()
        if GIORNI_REGALO - restano > 0.01:
            d["_giorni_in_debito"] = float(d.get("_giorni_in_debito") or 0) + GIORNI_REGALO - restano
        crediti.da_dire(d, f"Un amico che avevi invitato ha avuto indietro i suoi soldi: i {GIORNI_REGALO} giorni di Plus che ti "
                           "avevamo regalato non valgono più. Quelli che hai già usato si scalano dal prossimo regalo.", tipo="invito")

    preferenze.aggiorna_interni(da, riprendi)
    return da


def stato(base: str, username: str) -> dict:
    d = preferenze.interni(username)
    return {"link": link(base, username), "invitati": int(d.get("_invitati") or 0),
            "premi": int(d.get("_premi_invito") or 0), "giorni": GIORNI_REGALO,
            "regalo_fino": d.get("_plus_regalato_fino") if bonus_attivo(d) else None}
