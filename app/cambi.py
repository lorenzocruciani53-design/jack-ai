"""Cambi reali dell'euro, dalla Banca Centrale Europea (gratis, aggiornati ogni giorno lavorativo verso le 16).

Servono solo per MOSTRARE i prezzi nella valuta dell'utente («circa 23 $»). Si paga sempre in euro: se Lorenzo
accende Adaptive Pricing in Stripe, e' Stripe a far vedere e pagare la valuta locale al suo cambio del momento.

Mai lento: chi chiede un cambio riceve subito quello in memoria; se e' vecchio, quello nuovo si scarica in
sottofondo (una volta sola anche con tante richieste insieme).
"""
from __future__ import annotations

import re
import threading
import time

import httpx

FONTE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
VALIDITA = 6 * 3600  # secondi: poi si riscarica (la BCE aggiorna una volta al giorno)
RIPROVA = 15 * 60    # se la BCE non risponde, si riprova dopo un po' (e intanto vale il cambio vecchio)

_CAMBI: dict[str, float] = {}
_STATO = {"preso": 0.0, "tentato": 0.0, "data": ""}
_BLOCCO = threading.Lock()
_RE_CAMBIO = re.compile(r"currency=['\"]([A-Z]{3})['\"]\s+rate=['\"]([0-9.]+)['\"]")
_RE_DATA = re.compile(r"time=['\"](\d{4}-\d{2}-\d{2})['\"]")

# Come si scrive la valuta accanto al numero (per le altre: il codice, es. «23 PLN»).
SIMBOLI = {"USD": "$", "GBP": "£", "JPY": "¥", "CNY": "¥", "INR": "₹", "KRW": "₩", "BRL": "R$", "CHF": "CHF",
           "CAD": "C$", "AUD": "A$", "NZD": "NZ$", "MXN": "MX$", "TRY": "₺", "ILS": "₪", "PHP": "₱", "THB": "฿"}


def leggi_xml(testo: str) -> tuple[dict[str, float], str]:
    cambi = {v: float(t) for v, t in _RE_CAMBIO.findall(testo or "") if float(t) > 0}
    data = (_RE_DATA.search(testo or "") or [None, ""])[1]
    return cambi, data


def _scarica() -> None:
    try:
        r = httpx.get(FONTE, timeout=10)
        r.raise_for_status()
        cambi, data = leggi_xml(r.text)
        if len(cambi) >= 10:  # una risposta strana non cancella i cambi buoni
            _CAMBI.clear()
            _CAMBI.update(cambi)
            _STATO.update(preso=time.time(), data=data)
    except Exception as e:  # noqa: BLE001 - senza cambi si mostrano solo gli euro
        print(f"[cambi] BCE non raggiungibile: {e}")


def _aggiorna_se_serve() -> None:
    adesso = time.time()
    with _BLOCCO:
        if adesso - _STATO["preso"] < VALIDITA or adesso - _STATO["tentato"] < RIPROVA:
            return
        _STATO["tentato"] = adesso
    threading.Thread(target=_scarica, daemon=True).start()


def tasso(valuta: str) -> float | None:
    """Quante unita' di `valuta` vale 1 euro (None se non si sa ancora). Non aspetta mai la rete."""
    valuta = (valuta or "").upper()
    if valuta == "EUR":
        return 1.0
    _aggiorna_se_serve()
    return _CAMBI.get(valuta)


def per_paese(valuta: str) -> dict | None:
    """Quello che serve alla pagina dei piani per scrivere «circa 23 $»; None per l'euro o se il cambio manca."""
    valuta = (valuta or "").upper()
    t = tasso(valuta) if valuta and valuta != "EUR" else None
    if not t:
        return None
    return {"valuta": valuta, "tasso": t, "simbolo": SIMBOLI.get(valuta, valuta), "data": _STATO["data"]}
