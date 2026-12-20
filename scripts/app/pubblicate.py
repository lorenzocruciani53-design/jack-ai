"""Idea → app online: Jack scrive una piccola app (una pagina HTML con il suo CSS e JS) e la pubblica a un
link che si può mandare a chiunque, anche senza account: /app/<id>.

- Il contenuto sta tra i file di Jack (media.salva_media), che restano salvati anche dopo i riavvii.
- L'indice dei link (id -> proprietario, file, titolo) sta accanto alle preferenze, su una riga di sistema
  che non può essere un account: niente tabelle nuove da creare.
- La pagina pubblica è una cornice di Jack con una barra sottile («Fatta con Jack») e l'app dentro un
  iframe isolato (sandbox senza allow-same-origin): l'app non vede i cookie né l'accesso di chi la apre, e
  la barra non si può togliere dall'app stessa.
"""
from __future__ import annotations

import logging
import re
import secrets
from datetime import datetime, timezone

from . import media, preferenze

log = logging.getLogger(__name__)

SISTEMA = "~app-pubblicate"  # «~» non è ammesso nei nomi utente: la riga non è di nessuno
MASSIMO_BYTE = 400_000
MASSIMO_PER_UTENTE = 20
MASSIMO_TITOLO = 80


class ErroreApp(Exception):
    pass


def _indice() -> dict:
    return preferenze.interni(SISTEMA).get("_app") or {}


def _scrivi(funzione) -> None:
    def cambia(dati: dict) -> None:
        indice = dict(dati.get("_app") or {})
        funzione(indice)
        dati["_app"] = indice
    preferenze.aggiorna_interni(SISTEMA, cambia)


_CHIEDE_PASSWORD = re.compile(r"""<input[^>]*\btype\s*=\s*["']?password|autocomplete\s*=\s*["']?(current|new)-password""", re.I)


def _pulisci_html(html: str) -> str:
    html = (html or "").strip()
    if html.startswith("```"):  # a volte l'AI lo incarta in un blocco di codice
        html = html.split("\n", 1)[1] if "\n" in html else ""
        html = html.rsplit("```", 1)[0].strip()
    if not html:
        raise ErroreApp("Manca il codice della pagina.")
    if len(html.encode("utf-8")) > MASSIMO_BYTE:
        raise ErroreApp(f"La pagina è troppo grande (massimo {MASSIMO_BYTE // 1000} KB): semplificala.")
    if _CHIEDE_PASSWORD.search(html):
        # Una pagina che chiede password sul dominio di Jack e' il modo piu' facile per truffare qualcuno.
        raise ErroreApp("Le app pubblicate non possono chiedere password: togli il campo password (per un accesso "
                        "finto di prova usa un campo di testo normale).")
    if "<html" not in html.lower() and "<body" not in html.lower():
        html = f"<!DOCTYPE html>\n<html lang=\"it\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"></head><body>\n{html}\n</body></html>"
    return html


def pubblica(username: str, titolo: str, html: str, app_id: str = "") -> dict:
    """Pubblica una pagina nuova, o una nuova versione di una già pubblicata (stesso link)."""
    html = _pulisci_html(html)
    titolo = " ".join((titolo or "").split())[:MASSIMO_TITOLO] or "App fatta con Jack"
    indice = _indice()
    if app_id:
        voce = indice.get(app_id)
        if not voce or voce["u"] != username:
            raise ErroreApp("Non trovo quella app tra le tue.")
    elif sum(1 for v in indice.values() if v["u"] == username) >= MASSIMO_PER_UTENTE:
        raise ErroreApp(f"Hai già {MASSIMO_PER_UTENTE} app online: ritirane una prima di pubblicarne un'altra.")
    file = media.salva_media(username, "text/plain", html.encode("utf-8")).rsplit("/", 1)[-1]
    app_id = app_id or secrets.token_urlsafe(8).replace("-", "x").replace("_", "y")
    adesso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    vecchi: list[str] = []

    def metti(ind: dict) -> None:
        prima = ind.get(app_id) or {}
        if prima.get("f") and prima["f"] != file:
            vecchi.append(prima["f"])
        ind[app_id] = {"u": username, "f": file, "t": titolo, "c": prima.get("c", adesso), "m": adesso}
    try:
        _scrivi(metti)
    except Exception:
        _butta(username, [file])  # l'indice non si e' scritto: la pagina appena salvata non resta li' per niente
        raise
    _butta(username, vecchi)  # la versione di prima non serve piu': non resta a occupare lo spazio dell'utente
    return {"id": app_id, "titolo": titolo, "url": f"/app/{app_id}"}


def _butta(username: str, file: list[str]) -> None:
    """Cancella le pagine che non servono piu' (la versione di prima, un'app ritirata). Se non ci riesce pazienza:
    l'app funziona lo stesso, resta solo un file in piu'."""
    if not file:
        return
    try:
        media.elimina_media(username, file)
    except Exception as exc:  # noqa: BLE001
        log.warning("App online: pagina vecchia non cancellata: %r", exc)


def leggi(app_id: str) -> tuple[str, bytes] | None:
    """(titolo, html) di un'app pubblicata, o None."""
    voce = _indice().get(app_id or "")
    if not voce:
        return None
    trovato = media.ottieni_media(voce["f"])
    if not trovato:  # ripubblicata proprio in questo istante: la versione di prima non c'e' piu', si prende la nuova
        nuova = _indice().get(app_id) or {}
        if nuova.get("f") and nuova["f"] != voce["f"]:
            voce, trovato = nuova, media.ottieni_media(nuova["f"])
    return (voce["t"], trovato[1]) if trovato else None


def elenca(username: str) -> list[dict]:
    return sorted(({"id": k, "titolo": v["t"], "url": f"/app/{k}", "aggiornata": v["m"]}
                   for k, v in _indice().items() if v["u"] == username), key=lambda x: x["aggiornata"], reverse=True)


def ritira(username: str, app_id: str) -> bool:
    voce = _indice().get(app_id or "")
    if not voce or voce["u"] != username:
        return False
    tolte: list[dict] = []
    _scrivi(lambda ind: tolte.append(ind.pop(app_id, None) or {}))
    _butta(username, [t["f"] for t in tolte if t.get("f")])  # ritirata: via anche la pagina, non solo il link
    return True


def ritira_tutte(username: str) -> None:
    """Quando l'account viene eliminato."""
    _scrivi(lambda ind: [ind.pop(k) for k in [k for k, v in ind.items() if v["u"] == username]])


def descrivi_per_jack(username: str, base: str) -> str:
    app = elenca(username)
    if not app:
        return "Non hai app online."
    return "\n".join(f"- [{a['id']}] {a['titolo']}: {base}{a['url']}" for a in app)
