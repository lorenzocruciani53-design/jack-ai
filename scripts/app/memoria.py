"""Profilo utente a lungo termine: fatti che Jack ricorda su una persona anche
passando da una conversazione all'altra (non solo dentro la stessa chat), come
preferenze o informazioni di contesto che l'utente ha condiviso.

Stesso schema a doppio backend delle altre tabelle (Supabase se configurato,
altrimenti in memoria, persa a un riavvio del server).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from . import config, persistenza_locale


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


class _BackendMemoria:
    def __init__(self):
        self._fatti: dict[str, list[dict]] = {}

    def salva_fatto(self, username: str, testo: str) -> dict:
        riga = {"id": str(uuid.uuid4()), "testo": testo, "created_at": _ora()}
        self._fatti.setdefault(username, []).append(riga)
        return riga

    def elenca_fatti(self, username: str) -> list[dict]:
        return list(self._fatti.get(username, []))

    def dimentica_fatto(self, username: str, indizio: str) -> list[str]:
        indizio = indizio.lower()
        rimasti, rimossi = [], []
        for f in self._fatti.get(username, []):
            (rimossi if indizio in f["testo"].lower() else rimasti).append(f)
        self._fatti[username] = rimasti
        return [f["testo"] for f in rimossi]


    def elimina_fatto(self, username: str, fatto_id: str) -> bool:
        prima = self._fatti.get(username, [])
        dopo = [f for f in prima if f["id"] != fatto_id]
        self._fatti[username] = dopo
        return len(dopo) < len(prima)

    def elimina_tutti(self, username: str) -> int:
        n = len(self._fatti.get(username, []))
        self._fatti[username] = []
        return n


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva_fatto(self, username: str, testo: str) -> dict:
        resp = self.client.table("memorie_utente").insert({"username": username, "testo": testo}).execute()
        return resp.data[0]

    def elenca_fatti(self, username: str) -> list[dict]:
        resp = (
            self.client.table("memorie_utente")
            .select("id, testo, created_at")
            .eq("username", username)
            .order("created_at")
            .execute()
        )
        return resp.data or []

    def dimentica_fatto(self, username: str, indizio: str) -> list[str]:
        resp = (
            self.client.table("memorie_utente")
            .select("id, testo")
            .eq("username", username)
            .ilike("testo", f"%{indizio}%")
            .execute()
        )
        righe = resp.data or []
        if righe:
            self.client.table("memorie_utente").delete().in_("id", [r["id"] for r in righe]).execute()
        return [r["testo"] for r in righe]


    def elimina_fatto(self, username: str, fatto_id: str) -> bool:
        resp = self.client.table("memorie_utente").delete().eq("username", username).eq("id", fatto_id).execute()
        return bool(resp.data)

    def elimina_tutti(self, username: str) -> int:
        resp = self.client.table("memorie_utente").delete().eq("username", username).execute()
        return len(resp.data or [])


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("memoria", _BackendMemoria(), ["_fatti"])
    return _backend


def salva_fatto(username: str, testo: str) -> dict:
    return _ottieni_backend().salva_fatto(username, testo.strip())


def elenca_fatti(username: str) -> list[dict]:
    return _ottieni_backend().elenca_fatti(username)


def dimentica_fatto(username: str, indizio: str) -> list[str]:
    return _ottieni_backend().dimentica_fatto(username, indizio.strip())


def modifica_fatto(username: str, fatto_id: str, testo: str) -> dict | None:
    """Corregge un ricordo: si salva il testo nuovo e si toglie il vecchio. None se non c'e'."""
    if not any(f["id"] == fatto_id for f in elenca_fatti(username)):
        return None
    nuovo = salva_fatto(username, testo)
    elimina_fatto(username, fatto_id)
    return nuovo


def elimina_fatto(username: str, fatto_id: str) -> bool:
    return _ottieni_backend().elimina_fatto(username, fatto_id)


def elimina_tutti(username: str) -> int:
    return _ottieni_backend().elimina_tutti(username)
