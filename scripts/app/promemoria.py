"""Promemoria/attivita' programmate: Jack puo' "ricordarsi" di avvisare l'utente in un
momento futuro (es. "ricordamelo domani alle 9"), anche se nel frattempo non ha scritto
nulla - un controllo periodico (vedi main.py, _controlla_promemoria_scaduti) guarda ogni
minuto quali sono scaduti e manda una notifica push (vedi push.py).

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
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

    def ce_ne_in_attesa(self) -> bool:
        return any(not p["notificato"] for p in self._promemoria.values())

    def segna_notificato(self, pid: str) -> None:
        if pid in self._promemoria:
            self._promemoria[pid]["notificato"] = True

    def prenota(self, pid: str, vecchio: str, nuovo: str | None) -> bool:
        p = self._promemoria.get(pid)
        if not p or p["notificato"] or p["quando"] != vecchio:
            return False
        p.update({"quando": nuovo} if nuovo else {"notificato": True})
        return True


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

    def ce_ne_in_attesa(self) -> bool:
        resp = self.client.table("promemoria").select("id").eq("notificato", False).limit(1).execute()
        return bool(resp.data)

    def segna_notificato(self, pid: str) -> None:
        self.client.table("promemoria").update({"notificato": True}).eq("id", pid).execute()

    def prenota(self, pid: str, vecchio: str, nuovo: str | None) -> bool:
        # Una sola istruzione: se il PC e il server online controllano insieme, ne passa uno.
        resp = (self.client.table("promemoria").update({"quando": nuovo} if nuovo else {"notificato": True})
                .eq("id", pid).eq("notificato", False).eq("quando", vecchio).execute())
        return bool(resp.data)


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


# La ripetizione e il «fallo tu» stanno scritti in testa al testo, leggibili anche in elenco:
# cosi' non serve cambiare la tabella.
_PREFISSI = {"ore": "[ogni 3 ore] ", "giorno": "[ogni giorno] ", "settimana": "[ogni settimana] ", "lavorativi": "[dal lunedì al venerdì] ", "mese": "[ogni mese] "}
_DA_FARE = "[da fare] "
MAX_ATTIVITA = 10


def ripetizione(p: dict) -> str:
    return next((k for k, v in _PREFISSI.items() if p["testo"].startswith(v)), "")


def da_eseguire(p: dict) -> str:
    """La richiesta che Jack deve eseguire all'ora stabilita, o "" se e' un semplice promemoria."""
    resto = p["testo"].removeprefix(_PREFISSI.get(ripetizione(p), ""))
    return resto.removeprefix(_DA_FARE) if resto.startswith(_DA_FARE) else ""


def _prossima(quando_iso: str, ogni: str) -> str:
    """La prossima volta, alla stessa ora italiana (anche attraverso il cambio dell'ora legale)."""
    q = datetime.fromisoformat(quando_iso).astimezone(FUSO)
    adesso = datetime.now(FUSO)
    while True:
        if ogni == "mese":  # stesso giorno del mese dopo (il 31 diventa l'ultimo del mese)
            anno, mese = (q.year + 1, 1) if q.month == 12 else (q.year, q.month + 1)
            giorni = (date(anno + (mese == 12), mese % 12 + 1, 1) - timedelta(days=1)).day
            q = q.replace(year=anno, month=mese, day=min(q.day, giorni))
            if q > adesso:
                return q.astimezone(timezone.utc).isoformat()
            continue
        q += timedelta(hours=3) if ogni == "ore" else timedelta(days=7 if ogni == "settimana" else 1)
        if q > adesso and not (ogni == "lavorativi" and q.weekday() >= 5):
            return q.astimezone(timezone.utc).isoformat()


def completa(p: dict) -> bool:
    """Segna un promemoria come fatto (o lo sposta alla volta dopo). False se l'ha gia' preso qualcun altro."""
    ogni = ripetizione(p)
    return _ottieni_backend().prenota(p["id"], p["quando"], _prossima(p["quando"], ogni) if ogni else None)


def crea(username: str, testo: str, quando_iso: str, ripeti: str = "", esegui: bool = False) -> dict:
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
    if esegui and sum(1 for x in _ottieni_backend().elenca(username) if da_eseguire(x)) >= MAX_ATTIVITA:
        raise ValueError(f"Hai già {MAX_ATTIVITA} attività programmate: elimina qualcuna prima.")
    testo = _PREFISSI.get(ripeti, "") + (_DA_FARE if esegui else "") + testo
    return _ottieni_backend().crea(username, testo, quando.isoformat())


def elenca(username: str, solo_da_fare: bool = True) -> list[dict]:
    return _ottieni_backend().elenca(username, solo_da_fare)


def elimina(username: str, pid: str) -> bool:
    return _ottieni_backend().elimina(username, pid)


def scaduti() -> list[dict]:
    return _ottieni_backend().scaduti()


def ce_ne_in_attesa() -> bool:
    """C'e' almeno un promemoria (di chiunque) ancora da far suonare: il server non deve dormire."""
    return _ottieni_backend().ce_ne_in_attesa()


def segna_notificato(pid: str) -> None:
    _ottieni_backend().segna_notificato(pid)


def dovuti(username: str) -> list[dict]:
    """Scaduti e non ancora consegnati (nessuna notifica partita): li mostra l'app."""
    adesso = datetime.now(timezone.utc)
    return [p for p in elenca(username) if not da_eseguire(p) and datetime.fromisoformat(p["quando"]) <= adesso]


def ora_locale(quando_iso: str) -> str:
    return datetime.fromisoformat(quando_iso).astimezone(FUSO).strftime("%d/%m/%Y alle %H:%M (ora italiana)")
