"""Profilo utente a lungo termine: fatti che Jack ricorda su una persona anche
passando da una conversazione all'altra (non solo dentro la stessa chat), come
preferenze o informazioni di contesto che l'utente ha condiviso.

Stesso schema a doppio backend delle altre tabelle (Supabase se configurato,
altrimenti in memoria, persa a un riavvio del server).

Categorie: ogni ricordo ha una categoria (CATEGORIE), salvata come prefisso del testo
("[lavoro] Fa il grafico"), cosi' la tabella resta la stessa. I ricordi vecchi, senza
prefisso, ricevono una categoria indovinata dalle parole. Fuori da questo modulo il
testo esce sempre pulito, con la categoria a parte.
"""
from __future__ import annotations

import re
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


CATEGORIE = {
    "su_di_te": "Su di te",
    "lavoro": "Lavoro e studio",
    "gusti": "Gusti e interessi",
    "persone": "Persone e animali",
    "progetti": "Progetti e obiettivi",
    "altro": "Altro",
}
MAX_RICORDI = 300
# «Dimentica»: un indizio piu' corto di cosi' («a», «il», «di») toglierebbe quasi tutti i ricordi in un colpo.
MIN_INDIZIO = 4

_PREFISSO = re.compile(r"^\[([a-z_]+)\]\s*")
# Per i ricordi salvati prima delle categorie: parole che fanno capire di cosa si parla.
_INDIZI = [
    ("persone", r"\b(moglie|marito|figli[oa]?|madre|padre|mamma|pap[aà]|fratell[oi]|sorell[ae]|fidanzat[oa]|compagn[oa]|amic[oaie]|nonn[oa]|zi[oa]|nipot[ei]|cane|gatt[oa]|cucciol)"),
    ("lavoro", r"\b(lavor|studi|universit|scuola|liceo|ufficio|aziend|profession|laure|esam|insegn|mestiere|collega|capo\b|stage|tesi|corso)"),
    ("progetti", r"\b(progett|obiettiv|vuole|vorrebbe|sta (costruendo|preparando|imparando|scrivendo)|sogn|impara|piano di|sta organizzando)"),
    ("gusti", r"\b(piac|ama\b|adora|preferisc|odia|cibo|cucina|musica|film|serie|sport|vegetarian|vegan|colore|libr|squadra|tifa|hobby|gioca)"),
    ("su_di_te", r"\b(anni\b|vive|abita|nat[oa]\b|si chiama|citt[aà]|lingua|nome|alto|altezza|carattere)"),
]


def _indovina(testo: str) -> str:
    t = testo.lower()
    for cat, schema in _INDIZI:
        if re.search(schema, t):
            return cat
    return "altro"


def _separa(testo: str) -> tuple[str, str]:
    m = _PREFISSO.match(testo or "")
    if m and m.group(1) in CATEGORIE:
        return testo[m.end():], m.group(1)
    return testo or "", _indovina(testo or "")


def _pulito(riga: dict) -> dict:
    testo, cat = _separa(riga.get("testo", ""))
    return {**riga, "testo": testo, "categoria": cat}


def _normale(testo: str) -> str:
    return re.sub(r"[^\w]+", " ", testo.lower()).strip()


def salva_fatto(username: str, testo: str, categoria: str | None = None) -> dict:
    testo = _separa(testo.strip())[0].strip()
    cat = categoria if categoria in CATEGORIE else _indovina(testo)
    return _pulito(_ottieni_backend().salva_fatto(username, f"[{cat}] {testo}"))


def elenca_fatti(username: str) -> list[dict]:
    return [_pulito(f) for f in _ottieni_backend().elenca_fatti(username)]


def esiste_gia(username: str, testo: str) -> bool:
    """Lo stesso ricordo c'e' gia' (maiuscole e punteggiatura non contano)?"""
    n = _normale(testo)
    return any(_normale(f["testo"]) == n for f in elenca_fatti(username))


def dimentica_fatto(username: str, indizio: str) -> list[str]:
    """Toglie i ricordi che contengono l'indizio (nel testo, non nel nome della categoria).
    Un indizio piu' corto di MIN_INDIZIO non toglie niente: sta dentro a troppe frasi."""
    indizio = (indizio or "").strip().lower()
    if len(indizio) < MIN_INDIZIO:
        return []
    return [f["testo"] for f in elenca_fatti(username) if indizio in f["testo"].lower() and elimina_fatto(username, f["id"])]


def modifica_fatto(username: str, fatto_id: str, testo: str, categoria: str | None = None) -> dict | None:
    """Corregge un ricordo: si salva il testo nuovo e si toglie il vecchio. None se non c'e'.
    Senza una categoria nuova resta quella di prima."""
    vecchio = next((f for f in elenca_fatti(username) if f["id"] == fatto_id), None)
    if not vecchio:
        return None
    nuovo = salva_fatto(username, testo, categoria if categoria in CATEGORIE else vecchio["categoria"])
    elimina_fatto(username, fatto_id)
    return nuovo


def elimina_fatto(username: str, fatto_id: str) -> bool:
    return _ottieni_backend().elimina_fatto(username, fatto_id)


def elimina_tutti(username: str) -> int:
    return _ottieni_backend().elimina_tutti(username)
