"""Segnalazioni dall'app (Impostazioni > Assistenza > «Segnala un problema»).

Restano nella tabella `segnalazioni` (Supabase) o in memoria in uso locale, e finiscono
anche nel log del server: cosi' non si perdono nemmeno se la tabella non c'e' ancora.
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone

from . import config, persistenza_locale

MAX_TESTO = 2000
TIPI = ("problema", "idea", "altro")


class _BackendMemoria:
    def __init__(self):
        self._segnalazioni: list[dict] = []

    def salva(self, riga: dict) -> None:
        self._segnalazioni.append(riga)

    def conta_recenti(self, username: str, dal: str) -> int:
        return sum(1 for s in self._segnalazioni if s["username"] == username and s["creata_at"] >= dal)

    def elenco(self, limite: int, tipo: str = "", username: str = "") -> list[dict]:
        righe = [dict(s) for s in self._segnalazioni if (not tipo or s["tipo"] == tipo) and (not username or s["username"] == username)]
        return sorted(righe, key=lambda s: s["creata_at"], reverse=True)[:limite]

    def elimina_di(self, username: str) -> None:
        self._segnalazioni = [s for s in self._segnalazioni if s["username"] != username]


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva(self, riga: dict) -> None:
        self.client.table("segnalazioni").insert(riga).execute()

    def conta_recenti(self, username: str, dal: str) -> int:
        resp = self.client.table("segnalazioni").select("id").eq("username", username).gte("creata_at", dal).execute()
        return len(resp.data or [])

    def elenco(self, limite: int, tipo: str = "", username: str = "") -> list[dict]:
        q = self.client.table("segnalazioni").select("*")
        if tipo:
            q = q.eq("tipo", tipo)
        if username:
            q = q.eq("username", username)
        return q.order("creata_at", desc=True).limit(limite).execute().data or []

    def elimina_di(self, username: str) -> None:
        self.client.table("segnalazioni").delete().eq("username", username).execute()


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("segnalazioni", _BackendMemoria(), ["_segnalazioni"])
    return _backend


def elimina_di(username: str) -> None:
    """Account eliminato: via anche quello che ha scritto all'assistenza (lo promette la Privacy)."""
    _ottieni_backend().elimina_di(username)


NOMI_TIPI = {"problema": "Problema", "idea": "Idea", "altro": "Messaggio"}
MAX_CONVERSAZIONE = 4000


def email_html(riga: dict, email_utente: str, stato: list[str], conversazione: str = "") -> tuple[str, str]:
    """(oggetto, corpo) dell'email che arriva a chi gestisce Jack. Tutto il testo dell'utente e' reso sicuro."""
    from .email_sender import sicuro

    tipo = NOMI_TIPI.get(riga["tipo"], "Messaggio")
    anteprima = " ".join(riga["testo"].split())[:60]
    oggetto = f"[Jack] {tipo} da {riga['username']}: {anteprima}"
    risposta = (f'<a href="mailto:{sicuro(email_utente)}?subject={sicuro("Re: " + tipo + " su Jack")}">{sicuro(email_utente)}</a>'
                if email_utente else "nessuna email collegata")
    blocchi = [
        f'<h2 style="margin:0 0 6px">{sicuro(tipo)}</h2>',
        f'<p style="color:#555;margin:0 0 18px">da <b>{sicuro(riga["username"])}</b> · rispondi a {risposta}</p>',
        f'<div style="white-space:pre-wrap;background:#f4f4f4;border-radius:12px;padding:14px 16px">{sicuro(riga["testo"])}</div>',
        '<h3 style="margin:22px 0 6px;font-size:15px">Account</h3>',
        '<ul style="padding-left:20px;margin:0">' + "".join(f"<li>{sicuro(r.lstrip('- '))}</li>" for r in stato) + "</ul>",
    ]
    if conversazione:
        blocchi += ['<h3 style="margin:22px 0 6px;font-size:15px">Conversazione con l\'assistenza</h3>',
                    f'<div style="white-space:pre-wrap;color:#333;font-size:14px">{sicuro(conversazione[:MAX_CONVERSAZIONE])}</div>']
    blocchi.append(f'<p style="color:#777;font-size:12px;margin-top:22px">{sicuro(riga["creata_at"][:16].replace("T", " "))} UTC · '
                   f'{sicuro(riga.get("dove") or "dispositivo sconosciuto")}</p>')
    corpo = ('<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:560px;margin:0 auto;'
             'padding:24px;color:#1f1f1f;line-height:1.5">' + "".join(blocchi) + "</div>")
    return oggetto, corpo


def elenco(limite: int = 100, tipo: str = "", username: str = "") -> list[dict]:
    """Le segnalazioni piu' recenti, per il gestionale (tipo e utente facoltativi)."""
    return _ottieni_backend().elenco(limite, tipo if tipo in TIPI else "", username)


def invia(username: str, tipo: str, testo: str, dove: str = "") -> dict:
    """Salva la segnalazione e la ritorna. Solleva ValueError con un messaggio per l'utente se non va bene."""
    testo = (testo or "").strip()
    if tipo not in TIPI:
        tipo = "altro"
    if len(testo) < 5:
        raise ValueError("Scrivi qualche parola in più, così capiamo cosa succede.")
    if len(testo) > MAX_TESTO:
        raise ValueError(f"Al massimo {MAX_TESTO} caratteri.")
    adesso = datetime.now(timezone.utc)
    oggi = adesso.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    riga = {"id": str(uuid.uuid4()), "username": username, "tipo": tipo, "testo": testo,
            "dove": (dove or "")[:200], "creata_at": adesso.isoformat()}
    print(f"[segnalazione] {username} ({tipo}): {testo[:500]}", file=sys.stderr)
    backend = _ottieni_backend()
    try:
        if backend.conta_recenti(username, oggi) >= 10:
            raise ValueError("Hai già mandato molte segnalazioni oggi: riprova domani.")
        backend.salva(riga)
    except ValueError:
        raise
    except Exception as exc:  # tabella mancante o database giu': resta nel log qui sopra
        print(f"[segnalazione] non salvata nel database: {exc!r}", file=sys.stderr)
    return riga
