"""Link pubblici di sola lettura per una conversazione: chi ha il link vede i messaggi
senza bisogno di un account. Non contiene i messaggi stessi (restano in storage.py):
qui c'e' solo la mappa token -> conversazione, piu' il controllo che il proprietario sia
chi chiede di crearla/revocarla.

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import secrets

from . import config, persistenza_locale


class _BackendMemoria:
    def __init__(self):
        self._condivisioni: dict[str, dict] = {}  # token -> {token, conv_id, username}

    def _token_di(self, username: str, conv_id: str) -> str | None:
        for t, c in self._condivisioni.items():
            if c["username"] == username and c["conv_id"] == conv_id:
                return t
        return None

    def crea(self, username: str, conv_id: str) -> str:
        esistente = self._token_di(username, conv_id)
        if esistente:
            return esistente
        token = secrets.token_urlsafe(16)
        self._condivisioni[token] = {"token": token, "conv_id": conv_id, "username": username}
        return token

    def revoca(self, username: str, conv_id: str) -> bool:
        t = self._token_di(username, conv_id)
        if not t:
            return False
        del self._condivisioni[t]
        return True

    def conv_id_di(self, token: str) -> str | None:
        c = self._condivisioni.get(token)
        return c["conv_id"] if c else None

    def voce_di(self, token: str) -> dict | None:
        return self._condivisioni.get(token)

    def token_esistente(self, username: str, conv_id: str) -> str | None:
        return self._token_di(username, conv_id)

    def elenca(self, username: str) -> list[dict]:
        return [{"token": c["token"], "conv_id": c["conv_id"]} for c in self._condivisioni.values() if c["username"] == username]


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def crea(self, username: str, conv_id: str) -> str:
        esistente = self.token_esistente(username, conv_id)
        if esistente:
            return esistente
        token = secrets.token_urlsafe(16)
        self.client.table("condivisioni").insert(
            {"token": token, "conv_id": conv_id, "username": username}
        ).execute()
        return token

    def revoca(self, username: str, conv_id: str) -> bool:
        resp = self.client.table("condivisioni").delete().eq("username", username).eq("conv_id", conv_id).execute()
        return bool(resp.data)

    def conv_id_di(self, token: str) -> str | None:
        resp = self.client.table("condivisioni").select("conv_id").eq("token", token).execute()
        return resp.data[0]["conv_id"] if resp.data else None

    def voce_di(self, token: str) -> dict | None:
        resp = self.client.table("condivisioni").select("*").eq("token", token).execute()
        return resp.data[0] if resp.data else None

    def token_esistente(self, username: str, conv_id: str) -> str | None:
        resp = self.client.table("condivisioni").select("token").eq("username", username).eq("conv_id", conv_id).execute()
        return resp.data[0]["token"] if resp.data else None

    def elenca(self, username: str) -> list[dict]:
        resp = self.client.table("condivisioni").select("token,conv_id").eq("username", username).execute()
        return [{"token": r["token"], "conv_id": r["conv_id"]} for r in (resp.data or [])]


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("condivisioni", _BackendMemoria(), ["_condivisioni"])
    return _backend


def crea(username: str, conv_id: str) -> str:
    return _ottieni_backend().crea(username, conv_id)


def revoca(username: str, conv_id: str) -> bool:
    return _ottieni_backend().revoca(username, conv_id)


def conv_id_di(token: str) -> str | None:
    return _ottieni_backend().conv_id_di(token)


def voce_di(token: str) -> dict | None:
    """{'token', 'conv_id', 'username'}, per poter controllare se la chat è tornata
    bloccata col PIN dopo essere stata condivisa."""
    return _ottieni_backend().voce_di(token)


def token_esistente(username: str, conv_id: str) -> str | None:
    return _ottieni_backend().token_esistente(username, conv_id)


def elenca(username: str) -> list[dict]:
    """Tutti i link attivi dell'utente: [{'token', 'conv_id'}]."""
    return _ottieni_backend().elenca(username)
