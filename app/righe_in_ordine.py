"""«Scrivici questi che sono rimasti indietro, in ordine di data insieme agli altri» (1/1/2027, con un'AI vera).

Jack ha aggiunto il 20, il 28 e il 30 dicembre in fondo, sotto al 29, e ha detto «le ho messe in ordine di data». Se nel foglio le righe andavano in ordine di data, dopo un'aggiunta le rimette in ordine l'app (il saldo riga per riga si rifa' da solo: foglio._a_catena).
Solo se l'ordine c'era davvero, e se l'utente non le vuole in fondo. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from . import conti_a_programma
from .quale_riga import liscio

_IN_FONDO = re.compile(r"\b(?:in fondo|alla fine|per ultim\w|sotto (?:a )?tutt\w|in coda|at the (?:end|bottom)|così come (?:sono|vengono)|non (?:cambiare|toccare|spostare) l'ordine)\b(?! (?:deve|devono|torna|tornano|i totali|il totale))")
_IN_ORDINE = re.compile(r"\b(?:in|per|nell'?|seguendo l'?) ?(?:ordine|fila)\b|\bordinat\w+\b|\bal (?:loro|suo) posto\b|\bin mezzo agli altri\b|\bsorted\b|\bin (?:date )?order\b|\bby date\b|\bper data\b|\bcronologic\w+")


def _giorno(v) -> datetime.date | None:
    return v.date() if isinstance(v, datetime.datetime) else v if isinstance(v, datetime.date) else None


def fuori_posto(testo, foglio, nuove: int) -> tuple[str, str, bool] | None:
    """(il foglio, la colonna, dal piu' nuovo) da mettere in ordine. None = lo sono gia', o non c'era un ordine."""
    tt = conti_a_programma.tabelle(testo)
    for nome, righe in tt.items():
        if foglio and liscio(str(foglio)).strip() != liscio(nome).strip() or not righe:
            continue
        for k in righe[0]:
            giorni = [g for r in righe if (g := _giorno(r.get(k)))]
            altri = sum(r.get(k) is not None for r in righe) - len(giorni)
            if altri > 1 or len(giorni) < nuove + 4:
                continue
            prima = giorni[:-nuove]
            if len(set(prima)) < 3:
                continue
            for verso in (False, True):
                if prima == sorted(prima, reverse=verso):
                    return None if giorni == sorted(giorni, reverse=verso) else (nome, k, verso)
            break   # la prima colonna di date non era in ordine: le altre non contano
    return None


async def dopo(stato: dict, a: dict, esito: dict, testo, chiesto, chiedi) -> str:
    """Dopo «aggiungi»: le righe nuove al loro posto. Torna quello che Jack deve saperne."""
    m = re.match(r"Aggiunt[ae] (\d+) rig", str(esito.get("testo") or ""))
    nuove, piano = int(esito.get("righe") or 0) if str(esito.get("righe") or "").isdigit() else int(m[1]) if m else 0, liscio(str(chiesto or "")[:6000])
    vuole = bool(_IN_ORDINE.search(piano))
    if not esito.get("ok") or not 0 < nuove <= 200 or _IN_FONDO.search(piano) and not vuole or not (c := fuori_posto(testo, a.get("foglio"), nuove)):
        return ""
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    r = await chiedi({**{k: a[k] for k in ("cartella", "pc", "parole_sue") if a.get(k)}, "azione": "foglio", "file": file, "foglio": c[0], "che": "ordina", "colonna": c[1], **({"al_contrario": True} if c[2] else {})})
    if r.get("ok") and int(r.get("quanti") or 0):
        stato.setdefault("rimesse_in_ordine", []).append(c[1])
        return f"\n(Dall'app: in quel foglio le righe andavano in ordine di «{c[1]}», e le nuove erano finite in fondo: adesso sono al loro posto, in mezzo alle altre, e i conti si sono rifatti. I numeri di riga qui sopra non valgono piu'. Dillo in poche parole.)"
    if not vuole:
        return ""
    return f"\n(Dall'app: le righe nuove sono IN FONDO, e non in ordine di «{c[1]}» come le vuole l'utente. Ho provato a metterle in ordine e non si puo': {str(r.get('errore') or 'quel foglio non lo permette')[:300]} Di' all'utente che sono in fondo, e perche'.)"
