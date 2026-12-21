"""Notifiche all'app Android di Jack anche ad app chiusa (Firebase Cloud Messaging, gratis).

L'app manda il suo «token» (POST /api/push/app) e il server lo salva tra le sottoscrizioni delle notifiche
(push.py, con l'indirizzo «fcm:<token>»). Da li' push.manda raggiunge anche il telefono: un promemoria come
notifica normale, «Jack ti chiama» come una chiamata vera (la costruisce l'app, mobile/android-extra/JackMessaggi.java).

Sul server: FIREBASE_SERVICE_ACCOUNT = il file JSON dell'account di servizio del progetto Firebase di Jack (Impostazioni
progetto › Account di servizio › Genera nuova chiave privata), incollato intero. Senza, le notifiche all'app restano
spente e tutto il resto funziona come prima.
"""
from __future__ import annotations

import json
import sys
import threading
import time

import httpx

from . import config

_AMBITO = "https://www.googleapis.com/auth/firebase.messaging"
_TOKEN_GOOGLE = "https://oauth2.googleapis.com/token"
_accesso: dict = {"token": "", "fino": 0.0}
_guardia = threading.Lock()


def _account() -> dict | None:
    testo = (config.FIREBASE_SERVICE_ACCOUNT or "").strip()
    if not testo:
        return None
    try:
        dati = json.loads(testo)
    except ValueError:
        return None
    if not all(dati.get(k) for k in ("project_id", "client_email", "private_key")):
        return None
    return dati


def disponibile() -> bool:
    return _account() is not None


def token_valido(token: str) -> bool:
    """Un token di Firebase: lettere, cifre e pochi segni, lungo un centinaio di caratteri o piu'."""
    token = str(token or "")
    return 100 <= len(token) <= 4096 and all(c.isalnum() or c in "-_:." for c in token)


def _token_accesso(account: dict) -> str:
    """Il permesso di mandare notifiche, chiesto a Google con la chiave dell'account di servizio (vale un'ora)."""
    import jwt  # PyJWT[crypto], gia' tra le librerie del server

    with _guardia:
        if _accesso["token"] and _accesso["fino"] > time.time() + 60:
            return _accesso["token"]
        adesso = int(time.time())
        firmato = jwt.encode({"iss": account["client_email"], "scope": _AMBITO, "aud": _TOKEN_GOOGLE,
                              "iat": adesso, "exp": adesso + 3600}, account["private_key"], algorithm="RS256")
        r = httpx.post(_TOKEN_GOOGLE, data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                            "assertion": firmato}, timeout=10)
        r.raise_for_status()
        dati = r.json()
        _accesso.update(token=dati["access_token"], fino=time.time() + int(dati.get("expires_in", 3600)))
        return _accesso["token"]


def manda(token: str, titolo: str, corpo: str, url: str = "/chat", extra: dict | None = None) -> str:
    """Manda la notifica a un telefono. Torna «ok», «non valido» (il token non vale piu': app disinstallata o
    notifiche tolte, va rimosso) oppure «errore»."""
    account = _account()
    if not account:
        return "errore"
    extra = extra or {}
    chiamata = bool(extra.get("chiamata"))
    dati = {"tipo": "chiamata" if chiamata else "avviso", "titolo": str(titolo or "Jack")[:120],
            "corpo": str(corpo or "")[:500], "url": url if str(url).startswith("/") else "/chat",
            "codice": str(extra.get("codice") or "")[:64]}
    # Solo dati e priorita' alta: arriva subito anche col telefono in risparmio energetico e ad app chiusa.
    # Una chiamata vecchia di piu' di un minuto non squilla piu' (ttl).
    messaggio = {"message": {"token": token, "data": dati,
                             "android": {"priority": "high", **({"ttl": "60s"} if chiamata else {})}}}
    try:
        r = httpx.post(f"https://fcm.googleapis.com/v1/projects/{account['project_id']}/messages:send",
                       json=messaggio, headers={"Authorization": f"Bearer {_token_accesso(account)}"}, timeout=10)
    except Exception as exc:  # noqa: BLE001 - rete o chiave: questo telefono no, gli altri si'
        print(f"[notifiche-app] invio non riuscito: {exc!r}", file=sys.stderr)
        return "errore"
    if r.status_code == 200:
        return "ok"
    if r.status_code == 404 or "UNREGISTERED" in r.text or (r.status_code == 400 and "registration token" in r.text):
        return "non valido"
    if r.status_code == 401:
        _accesso.update(token="", fino=0.0)  # permesso scaduto prima del previsto: la prossima volta se ne chiede un altro
    print(f"[notifiche-app] Firebase ha risposto {r.status_code}: {r.text[:200]}", file=sys.stderr)
    return "errore"
