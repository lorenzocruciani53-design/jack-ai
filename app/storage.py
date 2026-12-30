"""Conversazioni multiple con memoria persistente, su Supabase (Postgres gratuito).

Se SUPABASE_URL/SUPABASE_KEY non sono impostate, l'app funziona lo stesso con un
backend in memoria (si perde tutto quando il processo si riavvia).
"""
from __future__ import annotations

import sys
import time
import uuid
from datetime import datetime, timezone

from . import argini, config, persistenza_locale, temporanee


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _inizio_giornata() -> str:
    adesso = datetime.now(timezone.utc)
    return adesso.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()



class ColonnaMancante(Exception):
    """Il database non ha ancora una colonna nuova (va eseguito schema.sql aggiornato)."""

def _vista_conv(c: dict) -> dict:
    """Campi di una conversazione visibili al client (tollera dati salvati prima
    dell'introduzione di progetti/pin/blocco)."""
    return {
        "id": c["id"], "title": c["title"], "updated_at": c["updated_at"],
        "pinned": bool(c.get("pinned")), "project_id": c.get("project_id"), "locked": bool(c.get("locked")),
        "archived": bool(c.get("archived")), "created_at": c.get("created_at"),
    }


def _al_massimo_per_chat(trovati: list[dict], per_chat: int | None) -> list[dict]:
    """Tiene al massimo per_chat risultati di ogni chat (i primi, cioe' i piu' recenti)."""
    if not per_chat:
        return trovati
    conte: dict[str, int] = {}
    tenuti = []
    for t in trovati:
        n = conte.get(t["conversation_id"], 0)
        if n < per_chat:
            conte[t["conversation_id"]] = n + 1
            tenuti.append(t)
    return tenuti


class _BackendMemoria:
    def __init__(self):
        self._conversazioni: dict[str, dict] = {}
        self._messaggi: dict[str, list[dict]] = {}
        self._progetti: dict[str, dict] = {}

    def crea_conversazione(self, username: str, project_id: str | None = None) -> dict:
        conv_id = str(uuid.uuid4())
        conv = {
            "id": conv_id, "username": username, "title": "Nuova chat",
            "title_locked": False, "updated_at": _ora(), "created_at": _ora(),
            "pinned": False, "project_id": project_id, "locked": False,
        }
        self._conversazioni[conv_id] = conv
        self._messaggi[conv_id] = []
        return conv

    def elenca_conversazioni(self, username: str) -> list[dict]:
        convs = [c for c in self._conversazioni.values() if c["username"] == username]
        convs.sort(key=lambda c: c["updated_at"], reverse=True)
        return [_vista_conv(c) for c in convs]

    def aggiorna_conversazione(self, username: str, conv_id: str, campi: dict) -> bool:
        c = self.ottieni_conversazione(username, conv_id)
        if not c:
            return False
        if campi.get("project_id") and not self.ottieni_progetto(username, campi["project_id"]):
            return False
        for k in ("pinned", "project_id", "locked", "archived", "title_locked"):
            if k in campi:
                c[k] = campi[k]
        return True

    # --- progetti ---
    def crea_progetto(self, username: str, nome: str, istruzioni: str = "", tipo: str = "chat") -> dict:
        pid = str(uuid.uuid4())
        p = {
            "id": pid, "username": username, "name": nome, "instructions": istruzioni,
            "pinned": False, "locked": False, "created_at": _ora(), "tipo": tipo,
        }
        self._progetti[pid] = p
        return dict(p)

    def elenca_progetti(self, username: str) -> list[dict]:
        ps = [p for p in self._progetti.values() if p["username"] == username]
        ps.sort(key=lambda p: p["created_at"])
        return [dict(p) for p in ps]

    def ottieni_progetto(self, username: str, pid: str) -> dict | None:
        p = self._progetti.get(pid)
        return dict(p) if p and p["username"] == username else None

    def aggiorna_progetto(self, username: str, pid: str, campi: dict) -> bool:
        p = self._progetti.get(pid)
        if not p or p["username"] != username:
            return False
        for k, nome in (("name", "name"), ("instructions", "instructions"), ("pinned", "pinned"), ("locked", "locked")):
            if k in campi:
                p[nome] = campi[k]
        return True

    def elimina_progetto(self, username: str, pid: str, elimina_chat: bool) -> bool:
        if not self.ottieni_progetto(username, pid):
            return False
        for cid in [c["id"] for c in self._conversazioni.values() if c.get("project_id") == pid]:
            if elimina_chat:
                self._conversazioni.pop(cid, None)
                self._messaggi.pop(cid, None)
            else:
                self._conversazioni[cid]["project_id"] = None
        del self._progetti[pid]
        return True

    def conv_bloccate(self, username: str) -> set[str]:
        """Id delle conversazioni bloccate (da sole o perché il progetto lo è)."""
        bloccati = {p["id"] for p in self._progetti.values() if p["username"] == username and p.get("locked")}
        return {
            c["id"] for c in self._conversazioni.values()
            if c["username"] == username and (c.get("locked") or c.get("project_id") in bloccati)
        }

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
        return [
            {"role": m["role"], "content": m["content"], "created_at": m.get("created_at"), **({"extra": m["extra"]} if m.get("extra") else {})}
            for m in self._messaggi.get(conv_id, [])
        ]

    def messaggi_per_ai(self, conv_id: str) -> list[dict]:
        return [{"role": m["role"], "content": m["content"],
                 **({"riassunto": m["extra"]["riassunto"]} if (m.get("extra") or {}).get("riassunto") else {}),
                 **({"riservato": True} if (m.get("extra") or {}).get("riservato") else {}),
                 **({"azioni": m["extra"]["azioni"]} if isinstance((m.get("extra") or {}).get("azioni"), list) else {}),
                 **({"ricevute": m["extra"]["ricevute"]} if isinstance((m.get("extra") or {}).get("ricevute"), list) else {}),
                 **({"tappe": m["extra"]["tappe"]} if isinstance((m.get("extra") or {}).get("tappe"), dict) else {})}
                for m in self._messaggi.get(conv_id, [])]

    def metti_extra(self, conv_id: str, posizione: int, campi: dict) -> bool:
        msgs = self._messaggi.get(conv_id, [])
        if not 0 <= posizione < len(msgs):
            return False
        msgs[posizione]["extra"] = {**(msgs[posizione].get("extra") or {}), **campi}
        return True

    def correggi_risposta(self, conv_id: str, posizione: int, prima: str, dopo: str) -> bool:
        """Cambia il testo di una risposta di Jack (rilettura.py), solo se e' ancora quella: False se intanto e' stata riscritta o tolta."""
        msgs = self._messaggi.get(conv_id, [])
        if not 0 <= posizione < len(msgs) or msgs[posizione]["role"] != "assistant" or msgs[posizione]["content"] != prima:
            return False
        msgs[posizione]["content"] = dopo
        return True

    def leggi_extra(self, conv_id: str, posizione: int) -> dict:
        msgs = self._messaggi.get(conv_id, [])
        return dict(msgs[posizione].get("extra") or {}) if 0 <= posizione < len(msgs) else {}

    def tronca_messaggi(self, conv_id: str, da_indice: int) -> None:
        """Elimina il messaggio in posizione da_indice e tutti quelli successivi."""
        if conv_id in self._messaggi:
            del self._messaggi[conv_id][max(0, da_indice):]

    def salva_messaggio(
        self, conv_id: str, role: str, content: str, durata_secondi: float | None = None, extra: dict | None = None
    ) -> None:
        self._messaggi.setdefault(conv_id, []).append(
            {"role": role, "content": content, "created_at": _ora(), "durata_secondi": durata_secondi, "extra": extra}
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

    def messaggi_dal(self, username: str, dal_iso: str) -> list[dict]:
        """I messaggi dell'utente (non le risposte) dal momento indicato: conversation_id e created_at."""
        fuori = []
        for c in self._conversazioni.values():
            if c["username"] != username:
                continue
            for m in self._messaggi.get(c["id"], []):
                if m["role"] == "user" and m["created_at"] >= dal_iso:
                    fuori.append({"conversation_id": c["id"], "created_at": m["created_at"]})
        return fuori

    def tempo_utilizzo_oggi(self, username: str) -> float:
        inizio = _inizio_giornata()
        conv_ids = {c["id"] for c in self._conversazioni.values() if c["username"] == username}
        totale = 0.0
        for conv_id in conv_ids:
            for m in self._messaggi.get(conv_id, []):
                if m["role"] == "assistant" and m["created_at"] >= inizio and m.get("durata_secondi"):
                    totale += m["durata_secondi"]
        return totale

    def riservate(self, conv_ids: list[str]) -> set[str]:
        return {c for c in conv_ids if any((m.get("extra") or {}).get("riservato") for m in self._messaggi.get(c, []))}

    def messaggi_recenti_utente(self, username: str, limit: int = 400, includi_bloccate: bool = False) -> list[dict]:
        """Gli ultimi messaggi di tutte le chat dell'utente (per la memoria per significato)."""
        escluse = set() if includi_bloccate else self.conv_bloccate(username)
        uscita = []
        for c in self._conversazioni.values():
            if c["username"] != username or c["id"] in escluse:
                continue
            for n, m in enumerate(self._messaggi.get(c["id"], [])):
                uscita.append({"conversation_id": c["id"], "titolo": c["title"], "role": m["role"],
                               "content": m["content"], "created_at": m["created_at"], "chiave": f"{c['id']}:{n}"})
        uscita.sort(key=lambda m: m["created_at"], reverse=True)
        return uscita[:limit]

    def cerca_messaggi(self, username: str, query: str, limit: int = 5, includi_bloccate: bool = False,
                       per_chat: int | None = None) -> list[dict]:
        query = query.lower()
        # le chat bloccate col PIN si cercano solo da dentro una chat bloccata
        escluse = set() if includi_bloccate else self.conv_bloccate(username)
        convs = {c["id"]: c for c in self._conversazioni.values() if c["username"] == username and c["id"] not in escluse}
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
        return _al_massimo_per_chat(trovati, per_chat)[:limit]


def _a_gruppi(ids: list[str], quanti: int = 80) -> list[list[str]]:
    """Gli id delle chat vanno nell'indirizzo della richiesta: con centinaia di chat diventava troppo lungo e la
    ricerca falliva. A gruppi di 80 (circa 3.000 caratteri) passa sempre."""
    ids = list(ids)
    return [ids[i:i + quanti] for i in range(0, len(ids), quanti)] or [[]]


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def _a_pagine(self, fai) -> list[dict]:
        """Supabase da' al massimo 1000 righe per richiesta: si leggono a pezzi. fai(da, a) -> righe."""
        righe: list[dict] = []
        while True:
            pezzo = fai(len(righe), len(righe) + self.PAGINA - 1) or []
            righe.extend(pezzo)
            if len(pezzo) < self.PAGINA:
                return righe

    def crea_conversazione(self, username: str, project_id: str | None = None) -> dict:
        riga = {"username": username, "title": "Nuova chat"}
        if project_id:
            riga["project_id"] = project_id
        resp = self.client.table("conversations").insert(riga).execute()
        return resp.data[0]

    def elenca_conversazioni(self, username: str) -> list[dict]:
        righe = self._a_pagine(lambda da, a: (
            self.client.table("conversations")
            .select("*")
            .eq("username", username)
            .order("updated_at", desc=True)
            .range(da, a)
            .execute()
        ).data)
        return [_vista_conv(c) for c in righe]

    def aggiorna_conversazione(self, username: str, conv_id: str, campi: dict) -> bool:
        if not self.ottieni_conversazione(username, conv_id):
            return False
        if campi.get("project_id") and not self.ottieni_progetto(username, campi["project_id"]):
            return False
        valori = {k: campi[k] for k in ("pinned", "project_id", "locked", "archived", "title_locked") if k in campi}
        if valori:
            try:
                self.client.table("conversations").update(valori).eq("id", conv_id).execute()
            except Exception as exc:
                if "archived" in valori and "archived" in str(exc):
                    raise ColonnaMancante("archived") from exc
                raise
        return True

    # --- progetti ---
    def crea_progetto(self, username: str, nome: str, istruzioni: str = "", tipo: str = "chat") -> dict:
        riga = {"username": username, "name": nome, "instructions": istruzioni}
        if tipo != "chat":
            riga["tipo"] = tipo  # colonna aggiunta per Jack Code (schema.sql)
        resp = self.client.table("projects").insert(riga).execute()
        return resp.data[0]

    def elenca_progetti(self, username: str) -> list[dict]:
        resp = self.client.table("projects").select("*").eq("username", username).order("created_at").execute()
        return resp.data or []

    def _una_riga(self, tabella: str, riga_id: str, username: str) -> dict | None:
        """La riga con quell'id, se e' di quell'utente. Un id scritto male non e' di nessuno (e non si chiede nemmeno
        al database). Se il database da' errore si riprova una volta: quasi sempre e' un attimo, e rispondere «non
        c'e'» a una chat che c'e' fa credere di averla persa. Se non va nemmeno cosi' resta scritto nei log (prima
        l'errore spariva). Un errore arrivato dopo una lunga attesa non si riprova: raddoppierebbe solo l'attesa."""
        try:
            uuid.UUID(str(riga_id))
        except ValueError:
            return None
        for prova in range(2):
            inizio = time.monotonic()
            try:
                resp = self.client.table(tabella).select("*").eq("id", riga_id).eq("username", username).limit(1).execute()
            except Exception as exc:  # noqa: BLE001
                if prova or time.monotonic() - inizio > 3:
                    print(f"[storage] {tabella}: il database non risponde, la riga risulta «non trovata»: {exc!r}",
                          file=sys.stderr, flush=True)
                    return None
                continue
            righe = resp.data or []
            return righe[0] if righe else None
        return None

    def ottieni_progetto(self, username: str, pid: str) -> dict | None:
        return self._una_riga("projects", pid, username)

    def aggiorna_progetto(self, username: str, pid: str, campi: dict) -> bool:
        if not self.ottieni_progetto(username, pid):
            return False
        valori = {k: campi[k] for k in ("name", "instructions", "pinned", "locked") if k in campi}
        if valori:
            self.client.table("projects").update(valori).eq("id", pid).execute()
        return True

    def elimina_progetto(self, username: str, pid: str, elimina_chat: bool) -> bool:
        if not self.ottieni_progetto(username, pid):
            return False
        if elimina_chat:
            self.client.table("conversations").delete().eq("project_id", pid).execute()
        else:
            self.client.table("conversations").update({"project_id": None}).eq("project_id", pid).execute()
        self.client.table("projects").delete().eq("id", pid).execute()
        return True

    def conv_bloccate(self, username: str) -> set[str]:
        progetti = {p["id"] for p in self.elenca_progetti(username) if p.get("locked")}
        # A pagine: Supabase da' al massimo 1000 righe per richiesta, e chi ha piu' di 1000 chat si trovava quelle
        # protette dal PIN oltre la millesima trattate come normali (visibili nella ricerca e nell'esportazione).
        righe = self._a_pagine(lambda da, a: (
            self.client.table("conversations").select("id, locked, project_id").eq("username", username)
            .order("id").range(da, a).execute()
        ).data)
        return {c["id"] for c in righe if c.get("locked") or c.get("project_id") in progetti}

    def ottieni_conversazione(self, username: str, conv_id: str) -> dict | None:
        return self._una_riga("conversations", conv_id, username)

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
        if limit:  # solo gli ultimi: dal piu' recente, poi rigirati (prima in una chat lunga mancavano proprio quelli)
            righe = (
                self.client.table("messages")
                .select("role, content, created_at")
                .eq("conversation_id", conv_id)
                .order("created_at", desc=True)
                .order("id", desc=True)
                .limit(limit)
                .execute()
            ).data or []
            righe.reverse()
        else:
            righe = self._a_pagine(lambda da, a: self._righe_in_ordine(conv_id, "role, content, created_at", da, a))
        return [{"role": r["role"], "content": r["content"]} for r in righe]

    def tutti_messaggi(self, conv_id: str) -> list[dict]:
        righe = self._a_pagine(lambda da, a: self._righe_in_ordine(conv_id, "role, content, extra, created_at", da, a))
        return [
            {"role": r["role"], "content": r["content"], "created_at": r.get("created_at"), **({"extra": r["extra"]} if r.get("extra") else {})}
            for r in righe
        ]

    PAGINA = 1000  # Supabase non da' piu' di 1000 righe per richiesta: le chat lunghissime si leggono a pezzi

    def _righe_in_ordine(self, conv_id: str, colonne: str, da: int, a: int):
        return (
            self.client.table("messages")
            .select(colonne)
            .eq("conversation_id", conv_id)
            .order("created_at")
            .order("id")
            .range(da, a)
            .execute()
        ).data or []

    def messaggi_per_ai(self, conv_id: str) -> list[dict]:
        # Del campo extra servono il riassunto e gli strumenti usati (cosa ha fatto davvero Jack): i passi e le fonti
        # di ogni risposta qui non servono.
        righe = self._a_pagine(lambda da, a: self._righe_in_ordine(
            conv_id, "role, content, riassunto:extra->riassunto, riservato:extra->riservato, azioni:extra->azioni, "
                     "ricevute:extra->ricevute, tappe:extra->tappe", da, a))
        return [{"role": r["role"], "content": r["content"], **({"riassunto": r["riassunto"]} if r.get("riassunto") else {}),
                 **({"riservato": True} if r.get("riservato") else {}),
                 **({"azioni": r["azioni"]} if isinstance(r.get("azioni"), list) else {}),
                 **({"ricevute": r["ricevute"]} if isinstance(r.get("ricevute"), list) else {}),
                 **({"tappe": r["tappe"]} if isinstance(r.get("tappe"), dict) else {})}
                for r in righe]

    def metti_extra(self, conv_id: str, posizione: int, campi: dict) -> bool:
        if posizione < 0:
            return False
        righe = self._righe_in_ordine(conv_id, "id, extra", posizione, posizione)  # solo quel messaggio
        if not righe:
            return False
        extra = {**(righe[0].get("extra") or {}), **campi}
        self.client.table("messages").update({"extra": extra}).eq("id", righe[0]["id"]).execute()
        return True

    def correggi_risposta(self, conv_id: str, posizione: int, prima: str, dopo: str) -> bool:
        righe = self._righe_in_ordine(conv_id, "id, role, content", posizione, posizione) if posizione >= 0 else []
        if not righe or righe[0]["role"] != "assistant" or righe[0]["content"] != prima:
            return False
        return bool(self.client.table("messages").update({"content": dopo}).eq("id", righe[0]["id"]).execute().data)  # tolta in questo istante: nessuna riga

    def leggi_extra(self, conv_id: str, posizione: int) -> dict:
        righe = self._righe_in_ordine(conv_id, "extra", posizione, posizione) if posizione >= 0 else []
        return (righe[0].get("extra") or {}) if righe else {}

    def tronca_messaggi(self, conv_id: str, da_indice: int) -> None:
        righe = self._a_pagine(lambda da, a: self._righe_in_ordine(conv_id, "id", da, a))
        ids = [r["id"] for r in righe][max(0, da_indice):]
        for gruppo in _a_gruppi(ids):
            if gruppo:
                self.client.table("messages").delete().in_("id", gruppo).execute()

    def salva_messaggio(
        self, conv_id: str, role: str, content: str, durata_secondi: float | None = None, extra: dict | None = None
    ) -> None:
        riga = {"conversation_id": conv_id, "role": role, "content": content}
        if durata_secondi is not None:
            riga["durata_secondi"] = durata_secondi
        if extra:
            riga["extra"] = extra
        self.client.table("messages").insert(riga).execute()
        self.client.table("conversations").update({"updated_at": _ora()}).eq("id", conv_id).execute()

    def _conv_ids(self, username: str) -> list[str]:
        righe = self._a_pagine(lambda da, a: (
            self.client.table("conversations").select("id").eq("username", username).order("id").range(da, a).execute()
        ).data)
        return [c["id"] for c in righe]

    def messaggi_dal(self, username: str, dal_iso: str) -> list[dict]:
        righe: list[dict] = []
        for gruppo in _a_gruppi(self._conv_ids(username)):
            if gruppo:
                righe.extend((
                    self.client.table("messages")
                    .select("conversation_id,created_at")
                    .in_("conversation_id", gruppo)
                    .eq("role", "user")
                    .gte("created_at", dal_iso)
                    .limit(5000)
                    .execute()
                ).data or [])
        return righe[:5000]

    def conta_messaggi_oggi(self, username: str) -> int:
        totale = 0
        for gruppo in _a_gruppi(self._conv_ids(username)):
            if gruppo:
                totale += (
                    self.client.table("messages")
                    .select("id", count="exact")
                    .in_("conversation_id", gruppo)
                    .eq("role", "user")
                    .gte("created_at", _inizio_giornata())
                    .execute()
                ).count or 0
        return totale

    def tempo_utilizzo_oggi(self, username: str) -> float:
        totale = 0.0
        for gruppo in _a_gruppi(self._conv_ids(username)):
            if gruppo:
                righe = (
                    self.client.table("messages")
                    .select("durata_secondi")
                    .in_("conversation_id", gruppo)
                    .eq("role", "assistant")
                    .gte("created_at", _inizio_giornata())
                    .execute()
                ).data or []
                totale += sum(r["durata_secondi"] or 0 for r in righe)
        return totale

    def riservate(self, conv_ids: list[str]) -> set[str]:
        resp = (self.client.table("messages").select("conversation_id").in_("conversation_id", conv_ids)
                .eq("extra->>riservato", "true").limit(1000).execute())
        return {r["conversation_id"] for r in (resp.data or [])}

    def messaggi_recenti_utente(self, username: str, limit: int = 400, includi_bloccate: bool = False) -> list[dict]:
        """Gli ultimi messaggi delle chat piu' recenti dell'utente (per la memoria per significato)."""
        escluse = set() if includi_bloccate else self.conv_bloccate(username)
        resp = (self.client.table("conversations").select("id, title").eq("username", username)
                .order("updated_at", desc=True).limit(120).execute())
        righe_conv = [c for c in (resp.data or []) if c["id"] not in escluse]
        if not righe_conv:
            return []
        titoli = {c["id"]: c["title"] for c in righe_conv}
        resp = (
            self.client.table("messages")
            .select("conversation_id, role, content, created_at")
            .in_("conversation_id", list(titoli))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return [
            {"conversation_id": r["conversation_id"], "titolo": titoli.get(r["conversation_id"], "Conversazione"),
             "role": r["role"], "content": r["content"] or "", "created_at": r["created_at"],
             "chiave": f"{r['conversation_id']}:{r['created_at']}"}
            for r in (resp.data or [])
        ]

    def cerca_messaggi(self, username: str, query: str, limit: int = 5, includi_bloccate: bool = False,
                       per_chat: int | None = None) -> list[dict]:
        # le chat bloccate col PIN si cercano solo da dentro una chat bloccata
        escluse = set() if includi_bloccate else self.conv_bloccate(username)
        tutte = self._a_pagine(lambda da, a: (  # a pagine: oltre le 1000 chat le altre non si cercavano nemmeno
            self.client.table("conversations").select("id, title").eq("username", username).order("id").range(da, a).execute()
        ).data)
        righe_conv = [c for c in tutte if c["id"] not in escluse]
        conv_ids = [c["id"] for c in righe_conv]
        titoli = {c["id"]: c["title"] for c in righe_conv}
        if not conv_ids:
            return []
        trovati: list[dict] = []
        da_cercare = list(conv_ids)
        a_volta = max(limit, 40) if per_chat else limit
        # Con per_chat: una chat con tanti risultati non deve coprire le altre. Si cerca a giri, togliendo
        # ogni volta le chat che hanno gia' abbastanza risultati (pochi giri: resta veloce).
        for _giro in range(4 if per_chat else 1):
            righe = []
            for gruppo in _a_gruppi(da_cercare):  # a gruppi: con centinaia di chat l'indirizzo era troppo lungo
                righe.extend((  # solo dove sono: un messaggio puo' avere 200.000 caratteri, e qui ne servono 300
                    self.client.table("messages")
                    .select("id, conversation_id, created_at")
                    .in_("conversation_id", gruppo)
                    .ilike("content", f"%{query}%")
                    .order("created_at", desc=True)
                    .limit(a_volta)
                    .execute()
                ).data or [])
            righe.sort(key=lambda r: r["created_at"] or "", reverse=True)
            righe = righe[:a_volta]
            trovati.extend(righe)
            if not per_chat or len(righe) < a_volta:
                break
            trovati = _al_massimo_per_chat(trovati, per_chat)
            conte: dict[str, int] = {}
            for t in trovati:
                conte[t["conversation_id"]] = conte.get(t["conversation_id"], 0) + 1
            da_cercare = [c for c in da_cercare if conte.get(c, 0) < per_chat]
            if not da_cercare or len(trovati) >= limit:
                break
        trovati.sort(key=lambda r: r["created_at"] or "", reverse=True)
        trovati = _al_massimo_per_chat(trovati, per_chat)[:limit]
        inizi: dict = {}
        for i in range(0, len(trovati), 15):  # pochi alla volta: possono essere lunghissimi
            for r in (self.client.table("messages").select("id, content").in_("id", [t["id"] for t in trovati[i:i + 15]])
                      .execute()).data or []:
                inizi[r["id"]] = (r["content"] or "")[:300]
        return [{"conversation_id": t["conversation_id"], "titolo": titoli.get(t["conversation_id"], "Conversazione"),
                 "estratto": inizi[t["id"]], "data": t["created_at"]} for t in trovati if t["id"] in inizi]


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
            "conversazioni", _BackendMemoria(), ["_conversazioni", "_messaggi", "_progetti"]
        )
    return _backend


def is_persistente() -> bool:
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY)


# L'elenco delle chat si rilegge tutto ogni volta: a chi la crea una chat vuota conta molto piu' di quanto occupa, e in un giorno non se
# ne fanno piu' di un migliaio.
PESO_CHAT = 100 * 1024


def crea_conversazione(username: str, project_id: str | None = None) -> dict:
    argini.NEL_DATABASE.somma(PESO_CHAT, username, davvero=0)
    return _ottieni_backend().crea_conversazione(username, project_id)


def aggiorna_conversazione(username: str, conv_id: str, campi: dict) -> bool:
    if temporanee.e_temporanea(conv_id):
        return False
    return _ottieni_backend().aggiorna_conversazione(username, conv_id, campi)


def crea_progetto(username: str, nome: str, istruzioni: str = "", tipo: str = "chat") -> dict:
    return _ottieni_backend().crea_progetto(username, nome, istruzioni, tipo)


def elenca_progetti(username: str) -> list[dict]:
    return _ottieni_backend().elenca_progetti(username)


def ottieni_progetto(username: str, pid: str) -> dict | None:
    return _ottieni_backend().ottieni_progetto(username, pid)


def aggiorna_progetto(username: str, pid: str, campi: dict) -> bool:
    return _ottieni_backend().aggiorna_progetto(username, pid, campi)


def elimina_progetto(username: str, pid: str, elimina_chat: bool = False) -> bool:
    return _ottieni_backend().elimina_progetto(username, pid, elimina_chat)


def conv_bloccate(username: str) -> set[str]:
    return _ottieni_backend().conv_bloccate(username)


def conversazione_bloccata(username: str, conv_id: str) -> bool:
    return not temporanee.e_temporanea(conv_id) and conv_id in conv_bloccate(username)


def elenca_conversazioni(username: str) -> list[dict]:
    return _ottieni_backend().elenca_conversazioni(username)


def ottieni_conversazione(username: str, conv_id: str) -> dict | None:
    if temporanee.e_temporanea(conv_id):
        return temporanee.ottieni_conversazione(username, conv_id)
    return _ottieni_backend().ottieni_conversazione(username, conv_id)


def elimina_conversazione(username: str, conv_id: str) -> bool:
    if temporanee.e_temporanea(conv_id):
        return temporanee.dimentica(username, conv_id)
    return _ottieni_backend().elimina_conversazione(username, conv_id)


def rinomina_conversazione(username: str, conv_id: str, titolo: str) -> bool:
    if temporanee.e_temporanea(conv_id):
        return False
    return _ottieni_backend().rinomina_conversazione(username, conv_id, titolo)


def aggiorna_titolo_automatico(conv_id: str, nuovo_titolo: str) -> None:
    if temporanee.e_temporanea(conv_id):
        return
    _ottieni_backend().aggiorna_titolo_automatico(conv_id, nuovo_titolo)


def messaggi(conv_id: str, limit: int | None = None) -> list[dict]:
    if temporanee.e_temporanea(conv_id):
        return temporanee.messaggi(conv_id, limit or config.HISTORY_LIMIT)
    return _ottieni_backend().messaggi(conv_id, limit=limit or config.HISTORY_LIMIT)


def messaggi_per_ai(conv_id: str) -> list[dict]:
    """Tutti i messaggi della chat, dal primo, con il riassunto delle chat lunghe dove c'e' (riassunto_chat.py).
    Se il database non risponde a questa lettura, quella di sempre (senza riassunti): la chat non si ferma."""
    if temporanee.e_temporanea(conv_id):
        return temporanee.messaggi_per_ai(conv_id)
    try:
        return _ottieni_backend().messaggi_per_ai(conv_id)
    except Exception as exc:  # noqa: BLE001
        import sys

        print(f"[storage] messaggi con riassunto non letti, uso quelli semplici: {exc!r}", file=sys.stderr)
        return _ottieni_backend().messaggi(conv_id)


def _metti_extra(conv_id: str, posizione: int, campi: dict) -> bool:
    if temporanee.e_temporanea(conv_id):
        return temporanee.metti_extra(conv_id, posizione, campi)
    return _ottieni_backend().metti_extra(conv_id, posizione, campi)


def metti_riassunto(conv_id: str, posizione: int, riassunto: dict) -> bool:
    """Salva il riassunto delle chat lunghe sul messaggio dove finisce (nel suo campo extra)."""
    return _metti_extra(conv_id, posizione, {"riassunto": riassunto})


def metti_scheda(conv_id: str, posizione: int, scheda: dict) -> bool:
    """Salva il racconto della scheda della chat (scheda_chat.py) sul suo ultimo messaggio."""
    return _metti_extra(conv_id, posizione, {"scheda": scheda})


def salva_attesa(conv_id: str, posizione: int, attesa: dict | None) -> bool:
    """Un messaggio gia' in chat che aspetta la risposta di Jack (riparte.py); None: non aspetta piu'."""
    return _metti_extra(conv_id, posizione, {"attesa": attesa})


def leggi_extra(conv_id: str, posizione: int) -> dict:
    if temporanee.e_temporanea(conv_id):
        return temporanee.leggi_extra(conv_id, posizione)
    return _ottieni_backend().leggi_extra(conv_id, posizione)


def correggi_risposta(conv_id: str, posizione: int, prima: str, dopo: str) -> bool:
    """Una risposta di Jack riletta e corretta (rilettura.py): cambia solo il testo, e solo se e' ancora quella."""
    if temporanee.e_temporanea(conv_id):
        return False
    return _ottieni_backend().correggi_risposta(conv_id, posizione, prima, dopo)


_SOLO_PER_JACK = {"riassunto", "azioni", "scheda", "tappe"}


def _senza_riassunto(m: dict) -> dict:
    """Il riassunto, la scheda e gli strumenti usati sono per Jack: all'app, all'esportazione e ai link condivisi non servono."""
    extra = m.get("extra")
    if not isinstance(extra, dict) or not extra.keys() & _SOLO_PER_JACK:
        return m
    resto = {k: v for k, v in extra.items() if k not in _SOLO_PER_JACK}
    m = {k: v for k, v in m.items() if k != "extra"}
    return {**m, "extra": resto} if resto else m


def tutti_messaggi(conv_id: str) -> list[dict]:
    """Tutta la cronologia della conversazione, senza il limite usato per l'AI."""
    if temporanee.e_temporanea(conv_id):
        return temporanee.tutti_messaggi(conv_id)
    return [_senza_riassunto(m) for m in _ottieni_backend().tutti_messaggi(conv_id)]


def tronca_messaggi(conv_id: str, da_indice: int) -> None:
    if temporanee.e_temporanea(conv_id):
        return temporanee.tronca_messaggi(conv_id, da_indice)
    _ottieni_backend().tronca_messaggi(conv_id, da_indice)


def salva_messaggio(
    conv_id: str, role: str, content: str, durata_secondi: float | None = None, extra: dict | None = None
) -> None:
    if temporanee.e_temporanea(conv_id):
        return temporanee.salva_messaggio(conv_id, role, content, extra)
    _ottieni_backend().salva_messaggio(conv_id, role, content, durata_secondi=durata_secondi, extra=extra)


def conta_messaggi_oggi(username: str) -> int:
    return _ottieni_backend().conta_messaggi_oggi(username)


def messaggi_dal(username: str, dal_iso: str) -> list[dict]:
    return _ottieni_backend().messaggi_dal(username, dal_iso)


def tempo_utilizzo_oggi(username: str) -> float:
    return _ottieni_backend().tempo_utilizzo_oggi(username)


def cerca_messaggi(username: str, query: str, limit: int = 5, includi_bloccate: bool = False,
                   per_chat: int | None = None) -> list[dict]:
    """per_chat: al massimo tanti risultati per ogni chat, cosi' una chat piena di risultati non copre le altre."""
    return _ottieni_backend().cerca_messaggi(username, query, limit=limit, includi_bloccate=includi_bloccate,
                                             per_chat=per_chat)


def riservate(conv_ids: list[str]) -> set[str]:
    """Di queste chat, quelle dove Jack ha letto posta, file o dati del Team (messages.extra.riservato)."""
    return _ottieni_backend().riservate(conv_ids) if conv_ids else set()


def messaggi_recenti_utente(username: str, limit: int = 400, includi_bloccate: bool = False) -> list[dict]:
    return _ottieni_backend().messaggi_recenti_utente(username, limit=limit, includi_bloccate=includi_bloccate)
