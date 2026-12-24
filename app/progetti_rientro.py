"""«Da quando manchi»: chi riapre un progetto dopo un po' vede solo cosa e' cambiato mentre non c'era. Se non e' cambiato niente, niente.

Si confronta quello che c'era l'ultima volta che ha guardato (`_visto`) con quello che c'e' adesso. Quello che Jack trova mentre lei guarda non
e' «da quando manchi»: l'ha visto comparire.
"""
from __future__ import annotations

import time
from datetime import date, timedelta

from . import piani, progetti_vivi as vivi

VIA = 8 * 3600  # da quante ore non guardava
RIGHE = 5


def _adesso(dati: dict) -> dict:
    return {"trovati": [[x["id"], x["titolo"]] for x in dati.get("_trovati") or []],
            "scadenze": [[s["id"], s["data"], s["testo"]] for s in dati.get("_scadenze") or []]}


def _righe(visto: dict, dati: dict, oggi: str) -> list[dict]:
    c_era, c_e = {i for i, _ in visto.get("trovati") or []}, {x["id"] for x in dati.get("_trovati") or []}
    tolti = {x["id"] for x in dati.get("_ignorati") or []}
    quel_giorno, fra_poco = visto.get("giorno") or oggi, (date.fromisoformat(oggi) + timedelta(days=7)).isoformat()
    allora = (date.fromisoformat(quel_giorno) + timedelta(days=7)).isoformat()
    via = set(dati.get("_scadenze_via") or [])
    righe = [{"che": "nuovo", "id": x["id"], "testo": x["titolo"]} for x in dati.get("_trovati") or [] if x["id"] not in c_era]
    righe += [{"che": "scaduta", "id": i, "testo": t, "data": d} for i, d, t in visto.get("scadenze") or [] if quel_giorno <= d < oggi and i not in via]
    righe += [{"che": "vicina", "id": s["id"], "testo": s["testo"], "data": s["data"]} for s in dati.get("_scadenze") or [] if max(oggi, allora) < s["data"] <= fra_poco]
    righe += [{"che": "via", "id": i, "testo": t} for i, t in visto.get("trovati") or [] if i not in c_e and i not in tolti]
    return righe[:RIGHE]


def guarda(pid: str, apre: bool) -> list[dict]:
    """La persona sta guardando la pagina. apre: l'ha appena aperta."""
    dati = vivi.leggi(pid)
    visto, ora, oggi = dati.get("_visto") or {}, int(time.time()), piani._oggi()
    rientro, adesso = dati.get("_rientro") or [], _adesso(dati)
    if apre and visto and ora - visto.get("t", 0) >= VIA:
        rientro = _righe(visto, dati, oggi)
    if apre or any(visto.get(k) != v for k, v in adesso.items()):
        def dentro(d: dict) -> None:
            d["_visto"] = {**adesso, "t": ora if apre else visto.get("t", ora), "giorno": oggi if apre else visto.get("giorno", oggi)}
            if rientro:
                d["_rientro"] = rientro
            else:
                d.pop("_rientro", None)
        vivi.cambia(pid, dentro)
    # Una riga che nel frattempo non vale piu' non si mostra: l'errore sistemato, quello rispuntato, la scadenza fatta.
    c_e, scadono = {i for i, _ in adesso["trovati"]}, {i for i, *_ in adesso["scadenze"]}
    fatte = set(dati.get("_scadenze_via") or [])
    vale = {"nuovo": lambda r: r["id"] in c_e, "via": lambda r: r["id"] not in c_e, "vicina": lambda r: r["id"] in scadono and r["data"] >= oggi, "scaduta": lambda r: r["id"] not in fatte}
    return [r for r in rientro if vale[r["che"]](r)]


def chiudi(pid: str) -> None:
    vivi.cambia(pid, lambda d: d.pop("_rientro", None))
