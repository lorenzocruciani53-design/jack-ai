"""Segnalazioni dall'app (Impostazioni > Assistenza > «Segnala un problema»).

Restano nella tabella `segnalazioni` (Supabase) o in memoria in uso locale, e finiscono
anche nel log del server: cosi' non si perdono nemmeno se la tabella non c'e' ancora.
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone

from . import config, persistenza_locale

MAX_TESTO = 2000
TIPI = ("problema", "idea", "altro")
MAX_ALLEGATO = 4000  # la domanda e la risposta, quando si segnala una risposta sbagliata
# Chi scrive dal sito senza un account: al posto del nome utente c'e' «sito:» e la sua email (un nome utente non ha i due punti).
DAL_SITO = "sito:"
DAL_SITO_AL_GIORNO = 60   # in tutto: una valanga di messaggi finti non riempie il database
DAL_SITO_MESI = 12        # poi si cancellano da soli (lo promette la Privacy)
# «Avvisami quando apre» (sito_chiuso.py): «attesa:» e l'email. Stessa tabella, ma non sono messaggi a cui rispondere: fuori dagli elenchi.
IN_ATTESA = "attesa:"
IN_ATTESA_AL_GIORNO = 3000


class Troppi(Exception):
    """Oggi dal sito sono gia' arrivati troppi messaggi."""


class _BackendMemoria:
    def __init__(self):
        self._segnalazioni: list[dict] = []

    def salva(self, riga: dict) -> None:
        self._segnalazioni.append(riga)

    def conta_recenti(self, username: str, dal: str) -> int:
        return sum(1 for s in self._segnalazioni if s["username"] == username and s["creata_at"] >= dal)

    def elenco(self, limite: int, tipo: str = "", username: str = "") -> list[dict]:
        righe = [dict(s) for s in self._segnalazioni if (not tipo or s["tipo"] == tipo) and (s["username"] == username if username else not s["username"].startswith(IN_ATTESA))]
        return sorted(righe, key=lambda s: s["creata_at"], reverse=True)[:limite]

    def elimina_di(self, username: str) -> None:
        self._segnalazioni = [s for s in self._segnalazioni if s["username"] != username]

    def conta_dal_sito(self, dal: str) -> int:
        return sum(1 for s in self._segnalazioni if s["username"].startswith(DAL_SITO) and s["creata_at"] >= dal)

    def scadute_dal_sito(self, prima: str) -> None:
        self._segnalazioni = [s for s in self._segnalazioni if not (s["username"].startswith((DAL_SITO, IN_ATTESA)) and s["creata_at"] < prima)]

    def conta_attesa(self, dal: str = "") -> int:
        return sum(1 for s in self._segnalazioni if s["username"].startswith(IN_ATTESA) and s["creata_at"] >= dal)

    def in_attesa(self, da: int, quante: int) -> list[dict]:
        return sorted((dict(s) for s in self._segnalazioni if s["username"].startswith(IN_ATTESA)), key=lambda s: s["creata_at"])[da:da + quante]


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
        else:
            q = q.not_.like("username", IN_ATTESA + "%")
        return q.order("creata_at", desc=True).limit(limite).execute().data or []

    def elimina_di(self, username: str) -> None:
        self.client.table("segnalazioni").delete().eq("username", username).execute()

    def conta_dal_sito(self, dal: str) -> int:
        resp = self.client.table("segnalazioni").select("id").like("username", DAL_SITO + "%").gte("creata_at", dal).execute()
        return len(resp.data or [])

    def scadute_dal_sito(self, prima: str) -> None:
        for inizio in (DAL_SITO, IN_ATTESA):
            self.client.table("segnalazioni").delete().like("username", inizio + "%").lt("creata_at", prima).execute()

    def conta_attesa(self, dal: str = "") -> int:
        q = self.client.table("segnalazioni").select("id", count="exact").like("username", IN_ATTESA + "%")
        return (q.gte("creata_at", dal) if dal else q).limit(1).execute().count or 0

    def in_attesa(self, da: int, quante: int) -> list[dict]:
        return (self.client.table("segnalazioni").select("username,testo,creata_at").like("username", IN_ATTESA + "%").order("creata_at")
                .range(da, da + quante - 1).execute().data or [])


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
    chi = riga["username"].removeprefix(DAL_SITO)
    oggetto = f"[Jack] {tipo} da {chi}: {anteprima}"
    risposta = (f'<a href="mailto:{sicuro(email_utente)}?subject={sicuro("Re: " + tipo + " su Jack")}">{sicuro(email_utente)}</a>'
                if email_utente else "nessuna email collegata")
    blocchi = [
        f'<h2 style="margin:0 0 6px">{sicuro(tipo)}</h2>',
        f'<p style="color:#555;margin:0 0 18px">da <b>{sicuro(chi)}</b> · rispondi a {risposta}</p>',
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


def pulisci_dal_sito() -> None:
    """Dal giro di ogni ora: i messaggi del sito piu' vecchi di DAL_SITO_MESI si cancellano, anche se non ne arrivano altri."""
    _ottieni_backend().scadute_dal_sito((datetime.now(timezone.utc) - timedelta(days=30.5 * DAL_SITO_MESI)).isoformat())


def aspetta(email: str, testo: str = "", dove: str = "") -> None:
    """«Avvisami quando apre»: un'email una volta sola. Troppi: oggi basta. Se il database non risponde l'errore esce."""
    adesso, backend = datetime.now(timezone.utc), _ottieni_backend()
    if backend.conta_recenti(IN_ATTESA + email, "2000-01-01T00:00:00+00:00"):   # c'e' gia'; il database vuole una data intera
        return
    if backend.conta_attesa((adesso - timedelta(days=1)).isoformat()) >= IN_ATTESA_AL_GIORNO:
        raise Troppi
    backend.salva({"id": str(uuid.uuid4()), "username": IN_ATTESA + email, "tipo": "altro", "testo": " ".join((testo or "").split())[:300],
                   "dove": ("sito · " + (dove or ""))[:200], "creata_at": adesso.isoformat()})


def quanti_aspettano() -> int:
    return _ottieni_backend().conta_attesa()


def chi_aspetta() -> list[dict]:
    """Tutti, dal primo arrivato: email, per cosa lo userebbe, quando. Mille alla volta: di piu' il database non ne da'."""
    tutti: list[dict] = []
    while pezzo := _ottieni_backend().in_attesa(len(tutti), 1000):
        tutti += pezzo
    return [{"email": r["username"].removeprefix(IN_ATTESA), "per_cosa": r.get("testo") or "", "quando": r["creata_at"]} for r in tutti]


def invia_dal_sito(email: str, testo: str, dove: str = "") -> dict:
    """Il messaggio di chi non ha un account o non riesce a entrare. ValueError: frase per chi scrive; Troppi: oggi basta.
    Se il database non risponde l'errore esce: chi scrive deve sapere che il messaggio non e' arrivato."""
    testo = (testo or "").strip()
    if len(testo) < 5:
        raise ValueError("Scrivi qualche parola in più, così capiamo cosa succede.")
    if len(testo) > MAX_TESTO:
        raise ValueError(f"Al massimo {MAX_TESTO} caratteri.")
    adesso = datetime.now(timezone.utc)
    backend = _ottieni_backend()
    if backend.conta_dal_sito((adesso - timedelta(days=1)).isoformat()) >= DAL_SITO_AL_GIORNO:
        raise Troppi
    pulisci_dal_sito()
    riga = {"id": str(uuid.uuid4()), "username": DAL_SITO + email, "tipo": "problema", "testo": testo,
            "dove": ("sito · " + (dove or ""))[:200], "creata_at": adesso.isoformat()}
    backend.salva(riga)
    return riga


def invia(username: str, tipo: str, testo: str, dove: str = "", allegato: str = "") -> dict:
    """Salva la segnalazione e la ritorna. Solleva ValueError con un messaggio per l'utente se non va bene."""
    testo = (testo or "").strip()
    if tipo not in TIPI:
        tipo = "altro"
    if len(testo) < 5:
        raise ValueError("Scrivi qualche parola in più, così capiamo cosa succede.")
    if len(testo) > MAX_TESTO:
        raise ValueError(f"Al massimo {MAX_TESTO} caratteri.")
    print(f"[segnalazione] {username} ({tipo}): {testo[:500]}", file=sys.stderr)
    if allegato.strip():   # un pezzo di chat: si salva, ma nel registro del server non si scrive
        testo += "\n\n" + allegato.strip()[:MAX_ALLEGATO]
    adesso = datetime.now(timezone.utc)
    oggi = adesso.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    riga = {"id": str(uuid.uuid4()), "username": username, "tipo": tipo, "testo": testo,
            "dove": (dove or "")[:200], "creata_at": adesso.isoformat()}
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
