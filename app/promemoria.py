"""Promemoria/attivita' programmate: Jack puo' "ricordarsi" di avvisare l'utente in un
momento futuro (es. "ricordamelo domani alle 9"), anche se nel frattempo non ha scritto
nulla - un controllo periodico (vedi main.py, _controlla_promemoria_scaduti) guarda ogni
minuto quali sono scaduti e manda una notifica push (vedi push.py).

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config, persistenza_locale

MAX_TESTO = 500
MAX_PROMEMORIA_PER_UTENTE = 100


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


class _BackendMemoria:
    def __init__(self):
        self._promemoria: dict[str, dict] = {}

    def crea(self, username: str, testo: str, quando: str) -> dict:
        pid = str(uuid.uuid4())
        p = {
            "id": pid, "username": username, "testo": testo, "quando": quando,
            "notificato": False, "creato_at": _ora(),
        }
        self._promemoria[pid] = p
        return dict(p)

    def elenca(self, username: str, solo_da_fare: bool = True) -> list[dict]:
        out = [
            dict(p) for p in self._promemoria.values()
            if p["username"] == username and (not solo_da_fare or not p["notificato"])
        ]
        out.sort(key=lambda p: p["quando"])
        return out

    def elimina(self, username: str, pid: str) -> bool:
        p = self._promemoria.get(pid)
        if not p or p["username"] != username:
            return False
        del self._promemoria[pid]
        return True

    def scaduti(self) -> list[dict]:
        adesso = _ora()
        return [dict(p) for p in self._promemoria.values() if not p["notificato"] and p["quando"] <= adesso]

    def segna_notificato(self, pid: str) -> None:
        if pid in self._promemoria:
            self._promemoria[pid]["notificato"] = True


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def crea(self, username: str, testo: str, quando: str) -> dict:
        resp = self.client.table("promemoria").insert(
            {"username": username, "testo": testo, "quando": quando}
        ).execute()
        return resp.data[0]

    def elenca(self, username: str, solo_da_fare: bool = True) -> list[dict]:
        q = self.client.table("promemoria").select("*").eq("username", username)
        if solo_da_fare:
            q = q.eq("notificato", False)
        resp = q.order("quando").execute()
        return resp.data or []

    def elimina(self, username: str, pid: str) -> bool:
        resp = self.client.table("promemoria").delete().eq("id", pid).eq("username", username).execute()
        return bool(resp.data)

    def scaduti(self) -> list[dict]:
        adesso = _ora()
        resp = self.client.table("promemoria").select("*").eq("notificato", False).lte("quando", adesso).execute()
        return resp.data or []

    def segna_notificato(self, pid: str) -> None:
        self.client.table("promemoria").update({"notificato": True}).eq("id", pid).execute()


FUSO = ZoneInfo("Europe/Rome")

_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("promemoria", _BackendMemoria(), ["_promemoria"])
    return _backend


def crea(username: str, testo: str, quando_iso: str) -> dict:
    testo = (testo or "").strip()[:MAX_TESTO]
    if not testo:
        raise ValueError("Manca il testo del promemoria.")
    try:
        quando = datetime.fromisoformat(quando_iso)
    except (TypeError, ValueError) as exc:
        raise ValueError("Data/ora non valida: usa il formato AAAA-MM-GGTHH:MM (es. 2026-12-10T09:00).") from exc
    if quando.tzinfo is None:
        quando = quando.replace(tzinfo=FUSO)  # "alle 19:05" detto in Italia vuol dire ora italiana
    # In archivio sempre in UTC: la scadenza si controlla confrontando le stringhe.
    quando = quando.astimezone(timezone.utc)
    if quando <= datetime.now(timezone.utc):
        raise ValueError("La data/ora deve essere nel futuro.")
    if len(_ottieni_backend().elenca(username)) >= MAX_PROMEMORIA_PER_UTENTE:
        raise ValueError(f"Hai già {MAX_PROMEMORIA_PER_UTENTE} promemoria in attesa: elimina qualcuno prima di aggiungerne altri.")
    return _ottieni_backend().crea(username, testo, quando.isoformat())


def elenca(username: str, solo_da_fare: bool = True) -> list[dict]:
    return _ottieni_backend().elenca(username, solo_da_fare)


def elimina(username: str, pid: str) -> bool:
    return _ottieni_backend().elimina(username, pid)


def scaduti() -> list[dict]:
    return _ottieni_backend().scaduti()


def segna_notificato(pid: str) -> None:
    _ottieni_backend().segna_notificato(pid)


def dovuti(username: str) -> list[dict]:
    """Scaduti e non ancora consegnati (nessuna notifica partita): li mostra l'app."""
    adesso = datetime.now(timezone.utc)
    return [p for p in elenca(username) if datetime.fromisoformat(p["quando"]) <= adesso]


def ora_locale(quando_iso: str) -> str:
    return datetime.fromisoformat(quando_iso).astimezone(FUSO).strftime("%d/%m/%Y alle %H:%M (ora italiana)")
