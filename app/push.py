"""Notifiche push al telefono/browser (standard Web Push), usate dai promemoria per
"svegliare" l'utente anche se non ha Jack aperto. Le chiavi VAPID (vedi config.py) sono
una coppia autofirmata generata una volta, non legata a nessun account esterno.

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import json
import re
import uuid

from . import config, persistenza_locale


def chiave_pubblica() -> str:
    return config.VAPID_PUBLIC_KEY


def disponibile() -> bool:
    """Notifiche del browser (Web Push): servono le chiavi VAPID."""
    return bool(config.VAPID_PRIVATE_KEY_PEM and config.VAPID_PUBLIC_KEY)


def qualche_via() -> bool:
    """Si puo' far arrivare una notifica in qualche modo: dal browser o all'app Android (notifiche_app.py)."""
    from . import notifiche_app
    return disponibile() or notifiche_app.disponibile()


APP = "fcm:"  # le sottoscrizioni dell'app Android: «fcm:<token di Firebase>»


def sottoscrivi_app(username: str, token: str) -> None:
    _ottieni_backend().salva(username, APP + token, "android", "-")


class _BackendMemoria:
    def __init__(self):
        self._sottoscrizioni: dict[str, dict] = {}  # endpoint -> {username, endpoint, p256dh, auth}

    def salva(self, username: str, endpoint: str, p256dh: str, auth: str) -> None:
        self._sottoscrizioni[endpoint] = {
            "id": str(uuid.uuid4()), "username": username,
            "endpoint": endpoint, "p256dh": p256dh, "auth": auth,
        }

    def rimuovi(self, endpoint: str) -> None:
        self._sottoscrizioni.pop(endpoint, None)

    def di(self, username: str) -> list[dict]:
        return [s for s in self._sottoscrizioni.values() if s["username"] == username]

    def iscritti(self) -> list[str]:
        return sorted({s["username"] for s in self._sottoscrizioni.values()})


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva(self, username: str, endpoint: str, p256dh: str, auth: str) -> None:
        self.client.table("push_sottoscrizioni").upsert(
            {"username": username, "endpoint": endpoint, "p256dh": p256dh, "auth": auth},
            on_conflict="endpoint",
        ).execute()

    def rimuovi(self, endpoint: str) -> None:
        self.client.table("push_sottoscrizioni").delete().eq("endpoint", endpoint).execute()

    def di(self, username: str) -> list[dict]:
        resp = self.client.table("push_sottoscrizioni").select("*").eq("username", username).execute()
        return resp.data or []

    PAGINA = 1000
    MAX_PAGINE = 200  # 200.000 dispositivi: oltre, e' ora di una tabella con una riga per persona

    def iscritti(self) -> list[str]:
        # Il database da' al massimo 1000 righe per richiesta (anche chiedendone di piu'): si legge a pezzi, in un
        # ordine fisso, se no oltre i primi 1000 dispositivi qualcuno restava sempre fuori dal giro.
        nomi: set[str] = set()
        for pagina in range(self.MAX_PAGINE):
            da = pagina * self.PAGINA
            righe = (self.client.table("push_sottoscrizioni").select("username").order("id")
                     .range(da, da + self.PAGINA - 1).execute()).data or []
            nomi.update(r["username"] for r in righe if r.get("username"))
            if len(righe) < self.PAGINA:
                break
        return sorted(nomi)


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("push_sottoscrizioni", _BackendMemoria(), ["_sottoscrizioni"])
    return _backend


_SERVIZI_PUSH = ("fcm.googleapis.com", "push.services.mozilla.com", "push.apple.com", "notify.windows.com",
                 "updates.push.services.mozilla.com", "web.push.apple.com")
# Scritto in un modo solo: nome del servizio, la porta di sempre, e nel resto solo lettere normali. Un indirizzo piu'
# fantasioso i programmi lo leggono ognuno a modo suo: chi controlla vede un sito, chi spedisce ne chiama un altro.
_INDIRIZZO_PUSH = re.compile(r"https://([a-z0-9.-]{4,200})(?::443)?/[A-Za-z0-9._~:/?&=%+,;!$'()*-]{1,1500}")
MAX_DISPOSITIVI = 20  # con le notifiche, per persona: oltre, si toglie il piu' vecchio


def indirizzo_valido(endpoint: str) -> bool:
    """Un indirizzo di notifica vero (Chrome/Android, Firefox, Safari/iPhone, Edge/Windows): se no Jack
    manderebbe richieste a qualunque indirizzo scelto da chi si iscrive, anche dentro il server."""
    trovato = _INDIRIZZO_PUSH.fullmatch(endpoint) if isinstance(endpoint, str) else None
    return bool(trovato) and any(trovato[1] == s or trovato[1].endswith("." + s) for s in _SERVIZI_PUSH)


def chiavi_valide(p256dh, auth) -> bool:
    """Le due chiavi del browser, scritte in base64: 87 e 22 lettere, qualcuna in piu' se finiscono con «=»."""
    return all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_+/=-]{1,200}", x) for x in (p256dh, auth))


def sottoscrivi(username: str, endpoint: str, p256dh: str, auth: str) -> None:
    dispositivi = [s["endpoint"] for s in sottoscrizioni_di(username)]
    if endpoint not in dispositivi:
        for vecchio in dispositivi[:max(0, len(dispositivi) + 1 - MAX_DISPOSITIVI)]:
            annulla_sottoscrizione(vecchio)
    _ottieni_backend().salva(username, endpoint, p256dh, auth)


def annulla_sottoscrizione(endpoint: str) -> None:
    _ottieni_backend().rimuovi(endpoint)


def sottoscrizioni_di(username: str) -> list[dict]:
    return _ottieni_backend().di(username)


def iscritti() -> list[str]:
    """Chi ha almeno un dispositivo con le notifiche (per Jack che si fa vivo da solo, app/proattivo.py)."""
    return _ottieni_backend().iscritti()


def manda(username: str, titolo: str, corpo: str, url: str = "/", extra: dict | None = None) -> int:
    """Manda la notifica a tutti i dispositivi con cui l'utente si e' sottoscritto.
    Ritorna quante sono state mandate con successo. Una sottoscrizione scaduta/non
    piu' valida (l'utente ha disinstallato l'app, revocato il permesso...) viene
    rimossa da sola, senza far fallire le altre."""
    from . import ambiente_prova, notifiche_app
    web, app = disponibile(), notifiche_app.disponibile()
    if not (web or app):
        return 0
    if not ambiente_prova.notifica_permessa(username):  # Jack di prova: solo all'account con l'email EMAIL_PROVA
        print(f"[prova] notifica non mandata: «{titolo}»", flush=True)
        return 0
    inviate = 0
    for s in sottoscrizioni_di(username):
        if str(s.get("endpoint", "")).startswith(APP):  # l'app Android: Firebase, anche ad app chiusa
            if not app:
                continue
            esito = notifiche_app.manda(s["endpoint"][len(APP):], titolo, corpo, url, extra)
            if esito == "ok":
                inviate += 1
            elif esito == "non valido":
                annulla_sottoscrizione(s["endpoint"])
            continue
        if not web:
            continue
        if not indirizzo_valido(s.get("endpoint")):  # salvato prima che il controllo fosse cosi' stretto
            annulla_sottoscrizione(s["endpoint"])
            continue
        from pywebpush import WebPushException, webpush
        try:
            webpush(
                subscription_info={
                    "endpoint": s["endpoint"],
                    "keys": {"p256dh": s["p256dh"], "auth": s["auth"]},
                },
                data=json.dumps({"titolo": titolo, "corpo": corpo, "url": url, **(extra or {})}),
                vapid_private_key=config.VAPID_PRIVATE_KEY_PEM,
                vapid_claims={"sub": f"mailto:{config.VAPID_CONTACT_EMAIL}" if config.VAPID_CONTACT_EMAIL else "mailto:jack@localhost"},
                timeout=10,  # un servizio che non risponde non deve fermare i promemoria di tutti
            )
            inviate += 1
        except WebPushException as exc:
            codice = getattr(exc.response, "status_code", None)
            if codice in (404, 410):  # sottoscrizione non piu' valida: non ha senso riprovare
                annulla_sottoscrizione(s["endpoint"])
        except Exception:
            pass  # un dispositivo irraggiungibile non deve bloccare la notifica agli altri
    return inviate
