"""Memoria persistente delle conversazioni, su Supabase (Postgres gratuito).

Se SUPABASE_URL/SUPABASE_KEY non sono impostate, l'app funziona lo stesso ma
senza ricordare le conversazioni tra una sessione e l'altra.
"""
from __future__ import annotations

from functools import lru_cache

from . import config


@lru_cache
def _client():
    if not (config.SUPABASE_URL and config.SUPABASE_KEY):
        return None
    from supabase import create_client

    return create_client(config.SUPABASE_URL, config.SUPABASE_KEY)


def is_enabled() -> bool:
    return _client() is not None


def save_message(username: str, role: str, content: str) -> None:
    client = _client()
    if client is None:
        return
    client.table("messages").insert(
        {"username": username, "role": role, "content": content}
    ).execute()


def get_history(username: str, limit: int | None = None) -> list[dict]:
    client = _client()
    if client is None:
        return []
    limit = limit or config.HISTORY_LIMIT
    resp = (
        client.table("messages")
        .select("role, content, created_at")
        .eq("username", username)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    rows = list(resp.data or [])
    rows.reverse()
    return [{"role": r["role"], "content": r["content"]} for r in rows]
