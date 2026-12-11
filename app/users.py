"""Tutti gli account: i 2 sviluppatori (ruolo 'sviluppatore', seminati all'avvio
dalle variabili d'ambiente ADMIN1/2_*, vedi semina_sviluppatore) e le persone che loro
creano (ruolo 'utente'). Stato (attivo/bloccato, anche a tempo), limite di messaggi al
giorno, link di invito per il primo accesso, email di recupero e reset password.

Stesso pattern a doppio backend di storage.py: Supabase se configurato, altrimenti un
dizionario in memoria.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

import bcrypt

from . import config, persistenza_locale

INVITO_VALIDO_GIORNI = 7
RESET_VALIDO_ORE = 1
LIMITE_MESSAGGI_DEFAULT = 40


def _ora() -> datetime:
    return datetime.now(timezone.utc)


def _ora_iso() -> str:
    return _ora().isoformat()


def _parse(dt) -> datetime | None:
    if not dt:
        return None
    if isinstance(dt, datetime):
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(dt)


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _controlla_hash(testo: str, hash_salvato: str | None) -> bool:
    if not hash_salvato:
        return False
    try:
        return bcrypt.checkpw(testo.encode("utf-8"), hash_salvato.encode("utf-8"))
    except ValueError:
        return False


def e_sviluppatore(u: dict) -> bool:
    return u.get("ruolo") == "sviluppatore"


def e_bloccato(u: dict) -> bool:
    return u["stato"] == "bloccato"


class _BackendMemoria:
    def __init__(self):
        self._utenti: dict[str, dict] = {}

    def _sblocca_se_scaduto(self, u: dict) -> dict:
        if u["stato"] == "bloccato" and u["bloccato_fino"] and _parse(u["bloccato_fino"]) <= _ora():
            u["stato"] = "attivo"
            u["bloccato_fino"] = None
        return u

    def _nuovo_utente(self, username, creato_da, limite_messaggi_giorno, ruolo, password_hash, deve_cambiare):
        u = {
            "username": username,
            "password_hash": password_hash,
            "deve_cambiare_password": deve_cambiare,
            "ruolo": ruolo,
            "email": None,
            "stato": "attivo",
            "bloccato_fino": None,
            "limite_messaggi_giorno": limite_messaggi_giorno,
            "creato_da": creato_da,
            "invito_token": None,
            "invito_scade": None,
            "reset_token": None,
            "reset_scade": None,
            "created_at": _ora_iso(),
        }
        self._utenti[username] = u
        return dict(u)

    def crea_utente(self, username: str, creato_da: str, limite_messaggi_giorno: int | None) -> dict:
        return self._nuovo_utente(username, creato_da, limite_messaggi_giorno, "utente", None, True)

    def semina_sviluppatore(self, username: str, password_hash: str) -> None:
        if username not in self._utenti:
            self._nuovo_utente(username, "sistema", None, "sviluppatore", password_hash, True)

    def elenca_utenti(self, include_sviluppatori: bool) -> list[dict]:
        return [
            dict(self._sblocca_se_scaduto(u))
            for u in self._utenti.values()
            if include_sviluppatori or u["ruolo"] != "sviluppatore"
        ]

    def ottieni_utente(self, username: str) -> dict | None:
        u = self._utenti.get(username)
        if not u:
            return None
        return dict(self._sblocca_se_scaduto(u))

    def ottieni_da_invito(self, token: str) -> dict | None:
        for u in self._utenti.values():
            if u["invito_token"] == token:
                return dict(u)
        return None

    def trova_da_email(self, email: str) -> dict | None:
        for u in self._utenti.values():
            if u["email"] and u["email"].lower() == email.lower():
                return dict(u)
        return None

    def blocca_utente(self, username: str, fino: datetime | None) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["stato"] = "bloccato"
        u["bloccato_fino"] = fino.isoformat() if fino else None
        return True

    def sblocca_utente(self, username: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["stato"] = "attivo"
        u["bloccato_fino"] = None
        return True

    def elimina_utente(self, username: str) -> bool:
        return self._utenti.pop(username, None) is not None

    def imposta_limite(self, username: str, limite: int | None) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["limite_messaggi_giorno"] = limite
        return True

    def imposta_email(self, username: str, email: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["email"] = email
        return True

    def genera_invito(self, username: str) -> str | None:
        u = self._utenti.get(username)
        if not u:
            return None
        token = secrets.token_urlsafe(24)
        u["invito_token"] = token
        u["invito_scade"] = (_ora() + timedelta(days=INVITO_VALIDO_GIORNI)).isoformat()
        return token

    def consuma_invito(self, token: str) -> str | None:
        for u in self._utenti.values():
            if u["invito_token"] == token:
                if _parse(u["invito_scade"]) <= _ora():
                    return None
                u["invito_token"] = None
                u["invito_scade"] = None
                return u["username"]
        return None

    def genera_reset(self, username: str) -> str | None:
        u = self._utenti.get(username)
        if not u:
            return None
        token = secrets.token_urlsafe(24)
        u["reset_token"] = token
        u["reset_scade"] = (_ora() + timedelta(hours=RESET_VALIDO_ORE)).isoformat()
        return token

    def consuma_reset(self, token: str) -> str | None:
        for u in self._utenti.values():
            if u["reset_token"] == token:
                if _parse(u["reset_scade"]) <= _ora():
                    return None
                u["reset_token"] = None
                u["reset_scade"] = None
                return u["username"]
        return None

    def imposta_password(self, username: str, password: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["password_hash"] = _hash_password(password)
        u["deve_cambiare_password"] = False
        return True

    def imposta_pin(self, username: str, pin: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["pin_hash"] = _hash_password(pin)
        return True

    def verifica_pin(self, username: str, pin: str) -> bool:
        u = self._utenti.get(username)
        return _controlla_hash(pin, u.get("pin_hash") if u else None)

    def ha_pin(self, username: str) -> bool:
        u = self._utenti.get(username)
        return bool(u and u.get("pin_hash"))

    def verifica_password(self, username: str, password: str) -> bool:
        u = self._utenti.get(username)
        if not u or not u["password_hash"]:
            return False
        try:
            return bcrypt.checkpw(password.encode("utf-8"), u["password_hash"].encode("utf-8"))
        except ValueError:
            return False


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def _sblocca_se_scaduto(self, u: dict) -> dict:
        if u["stato"] == "bloccato" and u["bloccato_fino"] and _parse(u["bloccato_fino"]) <= _ora():
            self.client.table("users").update({"stato": "attivo", "bloccato_fino": None}).eq(
                "username", u["username"]
            ).execute()
            u["stato"] = "attivo"
            u["bloccato_fino"] = None
        return u

    def crea_utente(self, username: str, creato_da: str, limite_messaggi_giorno: int | None) -> dict:
        resp = (
            self.client.table("users")
            .insert({"username": username, "creato_da": creato_da, "limite_messaggi_giorno": limite_messaggi_giorno})
            .execute()
        )
        return resp.data[0]

    def semina_sviluppatore(self, username: str, password_hash: str) -> None:
        resp = self.client.table("users").select("username").eq("username", username).limit(1).execute()
        if resp.data:
            return
        self.client.table("users").insert(
            {
                "username": username,
                "password_hash": password_hash,
                "deve_cambiare_password": True,
                "ruolo": "sviluppatore",
                "limite_messaggi_giorno": None,
                "creato_da": "sistema",
            }
        ).execute()

    def elenca_utenti(self, include_sviluppatori: bool) -> list[dict]:
        query = self.client.table("users").select("*").order("created_at", desc=True)
        if not include_sviluppatori:
            query = query.eq("ruolo", "utente")
        resp = query.execute()
        return [self._sblocca_se_scaduto(u) for u in (resp.data or [])]

    def ottieni_utente(self, username: str) -> dict | None:
        resp = self.client.table("users").select("*").eq("username", username).limit(1).execute()
        righe = resp.data or []
        return self._sblocca_se_scaduto(righe[0]) if righe else None

    def ottieni_da_invito(self, token: str) -> dict | None:
        resp = self.client.table("users").select("*").eq("invito_token", token).limit(1).execute()
        righe = resp.data or []
        return righe[0] if righe else None

    def trova_da_email(self, email: str) -> dict | None:
        resp = self.client.table("users").select("*").ilike("email", email).limit(1).execute()
        righe = resp.data or []
        return righe[0] if righe else None

    def blocca_utente(self, username: str, fino: datetime | None) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update(
            {"stato": "bloccato", "bloccato_fino": fino.isoformat() if fino else None}
        ).eq("username", username).execute()
        return True

    def sblocca_utente(self, username: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update({"stato": "attivo", "bloccato_fino": None}).eq(
            "username", username
        ).execute()
        return True

    def elimina_utente(self, username: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").delete().eq("username", username).execute()
        return True

    def imposta_limite(self, username: str, limite: int | None) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update({"limite_messaggi_giorno": limite}).eq("username", username).execute()
        return True

    def imposta_email(self, username: str, email: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update({"email": email}).eq("username", username).execute()
        return True

    def genera_invito(self, username: str) -> str | None:
        if not self.ottieni_utente(username):
            return None
        token = secrets.token_urlsafe(24)
        scade = (_ora() + timedelta(days=INVITO_VALIDO_GIORNI)).isoformat()
        self.client.table("users").update({"invito_token": token, "invito_scade": scade}).eq(
            "username", username
        ).execute()
        return token

    def consuma_invito(self, token: str) -> str | None:
        u = self.ottieni_da_invito(token)
        if not u or _parse(u["invito_scade"]) <= _ora():
            return None
        self.client.table("users").update({"invito_token": None, "invito_scade": None}).eq(
            "username", u["username"]
        ).execute()
        return u["username"]

    def genera_reset(self, username: str) -> str | None:
        if not self.ottieni_utente(username):
            return None
        token = secrets.token_urlsafe(24)
        scade = (_ora() + timedelta(hours=RESET_VALIDO_ORE)).isoformat()
        self.client.table("users").update({"reset_token": token, "reset_scade": scade}).eq(
            "username", username
        ).execute()
        return token

    def consuma_reset(self, token: str) -> str | None:
        resp = self.client.table("users").select("*").eq("reset_token", token).limit(1).execute()
        righe = resp.data or []
        if not righe or _parse(righe[0]["reset_scade"]) <= _ora():
            return None
        self.client.table("users").update({"reset_token": None, "reset_scade": None}).eq(
            "username", righe[0]["username"]
        ).execute()
        return righe[0]["username"]

    def imposta_password(self, username: str, password: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update(
            {"password_hash": _hash_password(password), "deve_cambiare_password": False}
        ).eq("username", username).execute()
        return True

    def imposta_pin(self, username: str, pin: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update({"pin_hash": _hash_password(pin)}).eq("username", username).execute()
        return True

    def verifica_pin(self, username: str, pin: str) -> bool:
        u = self.ottieni_utente(username)
        return _controlla_hash(pin, u.get("pin_hash") if u else None)

    def ha_pin(self, username: str) -> bool:
        u = self.ottieni_utente(username)
        return bool(u and u.get("pin_hash"))

    def verifica_password(self, username: str, password: str) -> bool:
        u = self.ottieni_utente(username)
        if not u or not u.get("password_hash"):
            return False
        try:
            return bcrypt.checkpw(password.encode("utf-8"), u["password_hash"].encode("utf-8"))
        except ValueError:
            return False


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("utenti", _BackendMemoria(), ["_utenti"])
    return _backend


def username_valido(username: str) -> str | None:
    """None se va bene, altrimenti il motivo (detto in modo semplice)."""
    import re

    if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", username or ""):
        return "Il nome utente deve avere da 3 a 30 caratteri: lettere, numeri, punto, trattino o trattino basso (niente spazi)."
    return None


def crea_utente(username: str, creato_da: str, limite_messaggi_giorno: int | None = LIMITE_MESSAGGI_DEFAULT) -> dict:
    return _ottieni_backend().crea_utente(username, creato_da, limite_messaggi_giorno)


def semina_sviluppatore(username: str, password_hash: str) -> None:
    """Crea l'account sviluppatore nel database SOLO se non esiste già: le variabili
    d'ambiente ADMIN1/2_* sono un punto di partenza/recupero, non la verità corrente
    (che vive nel database una volta creato l'account, vedi imposta_password)."""
    if username and password_hash:
        _ottieni_backend().semina_sviluppatore(username, password_hash)


def elenca_utenti(include_sviluppatori: bool = False) -> list[dict]:
    return _ottieni_backend().elenca_utenti(include_sviluppatori)


def ottieni_utente(username: str) -> dict | None:
    return _ottieni_backend().ottieni_utente(username)


def ottieni_da_invito(token: str) -> dict | None:
    return _ottieni_backend().ottieni_da_invito(token)


def trova_da_email(email: str) -> dict | None:
    return _ottieni_backend().trova_da_email(email)


def blocca_utente(username: str, fino: datetime | None) -> bool:
    return _ottieni_backend().blocca_utente(username, fino)


def sblocca_utente(username: str) -> bool:
    return _ottieni_backend().sblocca_utente(username)


def elimina_utente(username: str) -> bool:
    return _ottieni_backend().elimina_utente(username)


def imposta_limite(username: str, limite: int | None) -> bool:
    return _ottieni_backend().imposta_limite(username, limite)


def imposta_email(username: str, email: str) -> bool:
    return _ottieni_backend().imposta_email(username, email)


def genera_invito(username: str) -> str | None:
    return _ottieni_backend().genera_invito(username)


def consuma_invito(token: str) -> str | None:
    return _ottieni_backend().consuma_invito(token)


def genera_reset(username: str) -> str | None:
    return _ottieni_backend().genera_reset(username)


def consuma_reset(token: str) -> str | None:
    return _ottieni_backend().consuma_reset(token)


def imposta_password(username: str, password: str) -> bool:
    return _ottieni_backend().imposta_password(username, password)


def verifica_password(username: str, password: str) -> bool:
    return _ottieni_backend().verifica_password(username, password)


def imposta_pin(username: str, pin: str) -> bool:
    return _ottieni_backend().imposta_pin(username, pin)


def verifica_pin(username: str, pin: str) -> bool:
    return _ottieni_backend().verifica_pin(username, pin)


def ha_pin(username: str) -> bool:
    return _ottieni_backend().ha_pin(username)
