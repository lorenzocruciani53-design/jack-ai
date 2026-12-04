"""Conversazioni multiple con memoria persistente, su Supabase (Postgres gratuito).

Se SUPABASE_URL/SUPABASE_KEY non sono impostate, l'app funziona lo stesso con un
backend in memoria (si perde tutto quando il processo si riavvia).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from . import config, persistenza_locale


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _inizio_giornata() -> str:
    adesso = datetime.now(timezone.utc)
    return adesso.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()


class _BackendMemoria:
    def __init__(self):
        self._conversazioni: dict[str, dict] = {}
        self._messaggi: dict[str, list[dict]] = {}

    def crea_conversazione(self, username: str) -> dict:
        conv_id = str(uuid.uuid4())
        conv = {
            "id": conv_id, "username": username, "title": "Nuova chat",
            "title_locked": False, "updated_at": _ora(),
        }
        self._conversazioni[conv_id] = conv
        self._messaggi[conv_id] = []
        return conv

    def elenca_conversazioni(self, username: str) -> list[dict]:
        convs = [c for c in self._conversazioni.values() if c["username"] == username]
        convs.sort(key=lambda c: c["updated_at"], reverse=True)
        return [{"id": c["id"], "title": c["title"], "updated_at": c["updated_at"]} for c in convs]

    def ottieni_conversazione(self, username: str, conv_id: str) -> dict | None:
        c = self._conversazioni.get(conv_id)
        if not c or c["username"] != username:
            return None
        return c

    def elimina_conversazione(self, username: str, conv_id: str) -> bool:
        if not self.ottieni_conversazione(username, conv_id):
            return False
        del self._conversazioni[conv_id]
        self._messaggi.pop(conv_id, None)
        return True

    def rinomina_conversazione(self, username: str, conv_id: str, titolo: str) -> bool:
        c = self.ottieni_conversazione(username, conv_id)
        if not c:
            return False
        c["title"] = titolo
        c["title_locked"] = True
        c["updated_at"] = _ora()
        return True

    def aggiorna_titolo_automatico(self, conv_id: str, nuovo_titolo: str) -> None:
        c = self._conversazioni.get(conv_id)
        if not c or c["title_locked"] or not nuovo_titolo:
            return
        if nuovo_titolo.strip() and nuovo_titolo.strip() != c["title"]:
            c["title"] = nuovo_titolo.strip()[:60]

    def messaggi(self, conv_id: str, limit: int | None = None) -> list[dict]:
        msgs = self._messaggi.get(conv_id, [])
        if limit:
            msgs = msgs[-limit:]
        return [{"role": m["role"], "content": m["content"]} for m in msgs]

    def tutti_messaggi(self, conv_id: str) -> list[dict]:
        return [{"role": m["role"], "content": m["content"]} for m in self._messaggi.get(conv_id, [])]

    def tronca_messaggi(self, conv_id: str, da_indice: int) -> None:
        """Elimina il messaggio in posizione da_indice e tutti quelli successivi."""
        if conv_id in self._messaggi:
            del self._messaggi[conv_id][max(0, da_indice):]

    def salva_messaggio(self, conv_id: str, role: str, content: str, durata_secondi: float | None = None) -> None:
        self._messaggi.setdefault(conv_id, []).append(
            {"role": role, "content": content, "created_at": _ora(), "durata_secondi": durata_secondi}
        )
        if conv_id in self._conversazioni:
            self._conversazioni[conv_id]["updated_at"] = _ora()

    def conta_messaggi_oggi(self, username: str) -> int:
        inizio = _inizio_giornata()
        conv_ids = {c["id"] for c in self._conversazioni.values() if c["username"] == username}
        totale = 0
        for conv_id in conv_ids:
            for m in self._messaggi.get(conv_id, []):
                if m["role"] == "user" and m["created_at"] >= inizio:
                    totale += 1
        return totale

    def tempo_utilizzo_oggi(self, username: str) -> float:
        inizio = _inizio_giornata()
        conv_ids = {c["id"] for c in self._conversazioni.values() if c["username"] == username}
        totale = 0.0
        for conv_id in conv_ids:
            for m in self._messaggi.get(conv_id, []):
                if m["role"] == "assistant" and m["created_at"] >= inizio and m.get("durata_secondi"):
                    totale += m["durata_secondi"]
        return totale

    def cerca_messaggi(self, username: str, query: str, limit: int = 5) -> list[dict]:
        query = query.lower()
        convs = {c["id"]: c for c in self._conversazioni.values() if c["username"] == username}
        trovati = []
        for conv_id, conv in convs.items():
            for m in self._messaggi.get(conv_id, []):
                if query in m["content"].lower():
                    trovati.append(
                        {
                            "conversation_id": conv_id,
                            "titolo": conv["title"],
                            "estratto": m["content"][:300],
                            "data": m["created_at"],
                        }
                    )
        trovati.sort(key=lambda r: r["data"], reverse=True)
        return trovati[:limit]


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def crea_conversazione(self, username: str) -> dict:
        resp = self.client.table("conversations").insert({"username": username, "title": "Nuova chat"}).execute()
        return resp.data[0]

    def elenca_conversazioni(self, username: str) -> list[dict]:
        resp = (
            self.client.table("conversations")
            .select("id, title, updated_at")
            .eq("username", username)
            .order("updated_at", desc=True)
            .execute()
        )
        return resp.data or []

    def ottieni_conversazione(self, username: str, conv_id: str) -> dict | None:
        try:
            resp = (
                self.client.table("conversations")
                .select("*")
                .eq("id", conv_id)
                .eq("username", username)
                .limit(1)
                .execute()
            )
        except Exception:
            return None
        righe = resp.data or []
        return righe[0] if righe else None

    def elimina_conversazione(self, username: str, conv_id: str) -> bool:
        if not self.ottieni_conversazione(username, conv_id):
            return False
        self.client.table("conversations").delete().eq("id", conv_id).execute()
        return True

    def rinomina_conversazione(self, username: str, conv_id: str, titolo: str) -> bool:
        if not self.ottieni_conversazione(username, conv_id):
            return False
        self.client.table("conversations").update({"title": titolo, "title_locked": True}).eq("id", conv_id).execute()
        return True

    def aggiorna_titolo_automatico(self, conv_id: str, nuovo_titolo: str) -> None:
        if not nuovo_titolo or not nuovo_titolo.strip():
            return
        resp = self.client.table("conversations").select("title, title_locked").eq("id", conv_id).limit(1).execute()
        righe = resp.data or []
        if not righe or righe[0]["title_locked"]:
            return
        if nuovo_titolo.strip() != righe[0]["title"]:
            self.client.table("conversations").update({"title": nuovo_titolo.strip()[:60]}).eq("id", conv_id).execute()

    def messaggi(self, conv_id: str, limit: int | None = None) -> list[dict]:
        resp = (
            self.client.table("messages")
            .select("role, content, created_at")
            .eq("conversation_id", conv_id)
            .order("created_at")
            .execute()
        )
        righe = resp.data or []
        if limit:
            righe = righe[-limit:]
        return [{"role": r["role"], "content": r["content"]} for r in righe]

    def tutti_messaggi(self, conv_id: str) -> list[dict]:
        resp = (
            self.client.table("messages")
            .select("role, content")
            .eq("conversation_id", conv_id)
            .order("created_at")
            .order("id")
            .execute()
        )
        return [{"role": r["role"], "content": r["content"]} for r in (resp.data or [])]

    def tronca_messaggi(self, conv_id: str, da_indice: int) -> None:
        resp = (
            self.client.table("messages")
            .select("id")
            .eq("conversation_id", conv_id)
            .order("created_at")
            .order("id")
            .execute()
        )
        ids = [r["id"] for r in (resp.data or [])][max(0, da_indice):]
        if ids:
            self.client.table("messages").delete().in_("id", ids).execute()

    def salva_messaggio(self, conv_id: str, role: str, content: str, durata_secondi: float | None = None) -> None:
        riga = {"conversation_id": conv_id, "role": role, "content": content}
        if durata_secondi is not None:
            riga["durata_secondi"] = durata_secondi
        self.client.table("messages").insert(riga).execute()
        self.client.table("conversations").update({"updated_at": _ora()}).eq("id", conv_id).execute()

    def _conv_ids(self, username: str) -> list[str]:
        resp = self.client.table("conversations").select("id").eq("username", username).execute()
        return [c["id"] for c in (resp.data or [])]

    def conta_messaggi_oggi(self, username: str) -> int:
        conv_ids = self._conv_ids(username)
        if not conv_ids:
            return 0
        resp = (
            self.client.table("messages")
            .select("id", count="exact")
            .in_("conversation_id", conv_ids)
            .eq("role", "user")
            .gte("created_at", _inizio_giornata())
            .execute()
        )
        return resp.count or 0

    def tempo_utilizzo_oggi(self, username: str) -> float:
        conv_ids = self._conv_ids(username)
        if not conv_ids:
            return 0.0
        resp = (
            self.client.table("messages")
            .select("durata_secondi")
            .in_("conversation_id", conv_ids)
            .eq("role", "assistant")
            .gte("created_at", _inizio_giornata())
            .execute()
        )
        return sum(r["durata_secondi"] or 0 for r in (resp.data or []))

    def cerca_messaggi(self, username: str, query: str, limit: int = 5) -> list[dict]:
        resp = self.client.table("conversations").select("id, title").eq("username", username).execute()
        conv_ids = [c["id"] for c in (resp.data or [])]
        titoli = {c["id"]: c["title"] for c in (resp.data or [])}
        if not conv_ids:
            return []
        resp = (
            self.client.table("messages")
            .select("conversation_id, content, created_at")
            .in_("conversation_id", conv_ids)
            .ilike("content", f"%{query}%")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return [
            {
                "conversation_id": r["conversation_id"],
                "titolo": titoli.get(r["conversation_id"], "Conversazione"),
                "estratto": r["content"][:300],
                "data": r["created_at"],
            }
            for r in (resp.data or [])
        ]


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega(
            "conversazioni", _BackendMemoria(), ["_conversazioni", "_messaggi"]
        )
    return _backend


def is_persistente() -> bool:
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY)


def crea_conversazione(username: str) -> dict:
    return _ottieni_backend().crea_conversazione(username)


def elenca_conversazioni(username: str) -> list[dict]:
    return _ottieni_backend().elenca_conversazioni(username)


def ottieni_conversazione(username: str, conv_id: str) -> dict | None:
    return _ottieni_backend().ottieni_conversazione(username, conv_id)


def elimina_conversazione(username: str, conv_id: str) -> bool:
    return _ottieni_backend().elimina_conversazione(username, conv_id)


def rinomina_conversazione(username: str, conv_id: str, titolo: str) -> bool:
    return _ottieni_backend().rinomina_conversazione(username, conv_id, titolo)


def aggiorna_titolo_automatico(conv_id: str, nuovo_titolo: str) -> None:
    _ottieni_backend().aggiorna_titolo_automatico(conv_id, nuovo_titolo)


def messaggi(conv_id: str, limit: int | None = None) -> list[dict]:
    return _ottieni_backend().messaggi(conv_id, limit=limit or config.HISTORY_LIMIT)


def tutti_messaggi(conv_id: str) -> list[dict]:
    """Tutta la cronologia della conversazione, senza il limite usato per l'AI."""
    return _ottieni_backend().tutti_messaggi(conv_id)


def tronca_messaggi(conv_id: str, da_indice: int) -> None:
    _ottieni_backend().tronca_messaggi(conv_id, da_indice)


def salva_messaggio(conv_id: str, role: str, content: str, durata_secondi: float | None = None) -> None:
    _ottieni_backend().salva_messaggio(conv_id, role, content, durata_secondi=durata_secondi)


def conta_messaggi_oggi(username: str) -> int:
    return _ottieni_backend().conta_messaggi_oggi(username)


def tempo_utilizzo_oggi(username: str) -> float:
    return _ottieni_backend().tempo_utilizzo_oggi(username)


def cerca_messaggi(username: str, query: str, limit: int = 5) -> list[dict]:
    return _ottieni_backend().cerca_messaggi(username, query, limit=limit)
