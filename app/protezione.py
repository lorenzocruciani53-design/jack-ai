"""La guida «Proteggi il tuo account» (24/12/2026): chi ha un account da prima, aprendo Jack, mette una password nuova e accende il codice dal
telefono, un passo dopo l'altro. La disegna static/impostazioni.js (guidaProtezione); qui si decide a chi compare e quando torna.

Compare a chi entra con una password e non ha la verifica in due passaggi. Non a chi si e' iscritto dopo (la password l'ha appena scelta), a chi
entra solo con Google o Apple, ne' nel Jack che gira sul proprio PC. Si puo' rimandare: chi non ricorda la password, o non ha il telefono
con se', se no resterebbe fuori da Jack. Torna dopo un giorno, poi dopo tre, poi una volta a settimana; a chi gestisce Jack ogni giorno, e intanto la
Gestione resta chiusa (prima_della_gestione).

Tra i dati dell'account: _password_dal (da quando vale la password di adesso: chi non ce l'ha usa ancora quella di prima) e _protezione (fino
a quando e' rimandata, e quante volte).
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from . import collegamento_pc, conferme, due_passaggi, piani, preferenze, sono_io, users

DAL = datetime(2026, 12, 24, 22, 0, tzinfo=timezone(timedelta(hours=1)))  # chi si iscrive da qui in poi non la vede
TORNA_DOPO = (1, 3, 7)  # giorni


def _di_prima(profilo: dict) -> bool:
    """L'account c'era gia'? Senza una data leggibile e' vecchio di sicuro."""
    try:
        nato = datetime.fromisoformat(str(profilo.get("created_at") or "").replace("Z", "+00:00"))
    except ValueError:
        return True
    return (nato if nato.tzinfo else nato.replace(tzinfo=timezone.utc)) < DAL


def manca(profilo: dict, interni: dict, sessione: dict | None = None) -> dict | None:
    """Che cosa resta da fare a questo account: {"password": True se va cambiata anche quella}. None: niente da mostrare adesso.
    Coi dati che chi chiama ha gia' letto: gira a ogni apertura di Jack. Un dispositivo che aspetta il «Sì, sono io» e un account senza
    email: da li' non la potrebbe finire, e non si mostra (compare sui dispositivi di sempre)."""
    if (not users.ha_password(profilo) or due_passaggi.acceso(interni) or not _di_prima(profilo) or collegamento_pc.locale()
            or profilo.get("deve_cambiare_password") or interni.get("_da_configurare")
            or float((interni.get("_protezione") or {}).get("fino") or 0) > time.time()):
        return None
    if sono_io.aspetta(sessione) and not conferme.serve(profilo["username"]):
        return None
    return {"password": not interni.get("_password_dal")}


def prima_della_gestione(username: str) -> dict | None:
    """Dalla Gestione si arriva agli account di tutti: si apre solo a chi ha la verifica in due passaggi accesa. None: e' accesa (o e' il Jack
    del proprio PC). Se no, che cosa deve fare la guida, come in manca(), anche se era rimandata; {} se l'account non ha una password, e
    allora si accende dalle impostazioni. Legge il database: se non risponde solleva, e la Gestione resta chiusa."""
    if collegamento_pc.locale():
        return None
    interni = preferenze.interni(username)
    if due_passaggi.acceso(interni):
        return None
    profilo = users.ottieni_utente(username) or {}
    return {"password": _di_prima(profilo) and not interni.get("_password_dal")} if users.ha_password(profilo) else {}


def rimanda(username: str) -> None:
    """«Più tardi»."""
    ogni_giorno = piani.amministratore(username)

    def metti(d: dict) -> None:
        volte = int((d.get("_protezione") or {}).get("volte") or 0)
        giorni = 1 if ogni_giorno else TORNA_DOPO[min(volte, len(TORNA_DOPO) - 1)]
        # Due ore in meno: chi apre Jack sempre alla stessa ora la ritrova quel giorno, non quello dopo.
        d["_protezione"] = {"fino": int(time.time() + giorni * 86400 - 7200), "volte": volte + 1}

    preferenze.aggiorna_interni(username, metti)


def password_nuova(username: str) -> None:
    """Ha appena scelto la password: non gli si chiede piu' di cambiarla."""
    preferenze.aggiorna_interni(username, lambda d: d.update(_password_dal=int(time.time())))
