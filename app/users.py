"""Account creati dai 2 sviluppatori per altre persone: stato (attivo/bloccato,
anche a tempo), limite di messaggi al giorno, link di invito per il primo accesso.

I 2 sviluppatori restano quelli fissi in config.py (ADMIN1/2_*): non sono in questa
tabella e non hanno mai limiti o blocchi. Stesso pattern a doppio backend di
storage.py: Supabase se configurato, altrimenti un dizionario in memoria.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

import bcrypt

from . import config

INVITO_VALIDO_GIORNI = 7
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


class _BackendMemoria:
    def __init__(self):
        self._utenti: dict[str, dict] = {}

    def _sblocca_se_scaduto(self, u: dict) -> dict:
        if u["stato"] == "bloccato" and u["bloccato_fino"] and _parse(u["bloccato_fino"]) <= _ora():
            u["stato"] = "attivo"
            u["bloccato_fino"] = None
        return u

    def crea_utente(self, username: str, creato_da: str, limite_messaggi_giorno: int | None) -> dict:
        u = {
            "username": username,
            "password_hash": None,
            "password_impostata": False,
            "stato": "attivo",
            "bloccato_fino": None,
            "limite_messaggi_giorno": limite_messaggi_giorno,
            "creato_da": creato_da,
            "invito_token": None,
            "invito_scade": None,
            "created_at": _ora_iso(),
        }
        self._utenti[username] = u
        return dict(u)

    def elenca_utenti(self) -> list[dict]:
        return [dict(self._sblocca_se_scaduto(u)) for u in self._utenti.values()]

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

    def imposta_password(self, username: str, password: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["password_hash"] = _hash_password(password)
        u["password_impostata"] = True
        return True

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

    def elenca_utenti(self) -> list[dict]:
        resp = self.client.table("users").select("*").order("created_at", desc=True).execute()
        return [self._sblocca_se_scaduto(u) for u in (resp.data or [])]

    def ottieni_utente(self, username: str) -> dict | None:
        resp = self.client.table("users").select("*").eq("username", username).limit(1).execute()
        righe = resp.data or []
        return self._sblocca_se_scaduto(righe[0]) if righe else None

    def ottieni_da_invito(self, token: str) -> dict | None:
        resp = self.client.table("users").select("*").eq("invito_token", token).limit(1).execute()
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

    def imposta_password(self, username: str, password: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update(
            {"password_hash": _hash_password(password), "password_impostata": True}
        ).eq("username", username).execute()
        return True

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
        _backend = _BackendMemoria()
    return _backend


def crea_utente(username: str, creato_da: str, limite_messaggi_giorno: int | None = LIMITE_MESSAGGI_DEFAULT) -> dict:
    return _ottieni_backend().crea_utente(username, creato_da, limite_messaggi_giorno)


def elenca_utenti() -> list[dict]:
    return _ottieni_backend().elenca_utenti()


def ottieni_utente(username: str) -> dict | None:
    return _ottieni_backend().ottieni_utente(username)


def ottieni_da_invito(token: str) -> dict | None:
    return _ottieni_backend().ottieni_da_invito(token)


def e_bloccato(u: dict) -> bool:
    return u["stato"] == "bloccato"


def blocca_utente(username: str, fino: datetime | None) -> bool:
    return _ottieni_backend().blocca_utente(username, fino)


def sblocca_utente(username: str) -> bool:
    return _ottieni_backend().sblocca_utente(username)


def elimina_utente(username: str) -> bool:
    return _ottieni_backend().elimina_utente(username)


def imposta_limite(username: str, limite: int | None) -> bool:
    return _ottieni_backend().imposta_limite(username, limite)


def genera_invito(username: str) -> str | None:
    return _ottieni_backend().genera_invito(username)


def consuma_invito(token: str) -> str | None:
    return _ottieni_backend().consuma_invito(token)


def imposta_password(username: str, password: str) -> bool:
    return _ottieni_backend().imposta_password(username, password)


def verifica_password(username: str, password: str) -> bool:
    return _ottieni_backend().verifica_password(username, password)
