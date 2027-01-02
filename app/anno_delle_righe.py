"""Le righe nuove di un foglio, scritte con l'anno sbagliato (2/1/2027).

I foglietti della benzina dicono «5/12» e basta; il foglio arriva al 28/11/2026, e l'AI aggiungeva sotto righe del 5/12/2025. Il conto dell'anno, dopo, veniva sbagliato. Si ferma una volta, colle righe giuste pronte,
solo quando non c'e' dubbio: nel foglio le date vanno avanti, quelle nuove tornano indietro di quasi un anno, con un anno in piu' vengono subito dopo l'ultima, e l'anno che ha scritto non sta ne' nella richiesta ne' nei
documenti letti. Solo regole. Sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import numeri_di_registro


def _dopo_un_anno(g: datetime.date) -> datetime.date:
    try:
        return g.replace(year=g.year + 1)
    except ValueError:   # 29 febbraio
        return datetime.date(g.year + 1, 3, 1)


def _come_prima(vecchia, g: datetime.date) -> str:
    """La data nuova, scritta come l'aveva scritta: «5/12/2025» → «5/12/2026»."""
    s = str(vecchia)
    return re.sub(r"(?<!\d)20\d\d(?!\d)", str(g.year), s, count=1) if re.search(r"(?<!\d)20\d\d(?!\d)", s) else re.sub(r"\d\d\Z", f"{g.year % 100:02d}", s)


def fermo(stato: dict, a: dict, chiesto) -> str:
    if a.get("che") != "aggiungi" or stato.get("anno_detto") or not isinstance(a.get("righe"), list) or not 0 < len(a["righe"]) <= 200 or not all(isinstance(r, dict) for r in a["righe"]):
        return ""
    giorno, righe = numeri_di_registro._giorno, numeri_di_registro._tabella(stato, a)
    if not righe or len(righe) < 3:
        return ""
    for colonna in righe[0]:
        prima = [giorno(r.get(colonna)) for r in righe if str(r.get(colonna) or "").strip()]
        if len(prima) < 3 or None in prima or prima != sorted(prima) or len(set(prima)) < 3:
            continue
        sua = {id(r): k for r in a["righe"] for k in r if numeri_di_registro._n(k) == numeri_di_registro._n(colonna)}
        nuove = [(r, giorno(r[sua[id(r)]])) for r in a["righe"] if id(r) in sua]
        ultima = prima[-1]
        if not nuove or any(g is None for _r, g in nuove) or not all((ultima - g).days > 200 and -20 <= (_dopo_un_anno(g) - ultima).days <= 160 for _r, g in nuove):
            continue
        anni = {str(g.year) for _r, g in nuove}
        altri = " ".join([str(chiesto or "")[:8000], *(str(t)[:60_000] for d, t in (stato.get("documenti_letti") or {}).items() if re.split(r"[\\/]", str(d))[-1].lower() != numeri_di_registro._file(a))])
        if any(re.search(rf"(?<!\d){x}(?!\d)", altri) for x in anni):
            continue
        stato["anno_detto"] = True
        giuste = [{**r, **({sua[id(r)]: _come_prima(r[sua[id(r)]], _dopo_un_anno(giorno(r[sua[id(r)]])))} if id(r) in sua else {})} for r in a["righe"]]
        return (f"NON SCRITTO ANCORA: nel foglio «{colonna}» arriva al {ultima.day}/{ultima.month}/{ultima.year}, e queste righe hanno il {' e il '.join(sorted(anni))}, che nei documenti e nella richiesta non c'e': tornerebbero indietro di un anno. "
                f"Le righe giuste, da scrivere cosi': {json.dumps({'che': 'aggiungi', 'righe': giuste}, ensure_ascii=False, default=str)}, con lo stesso «file» e lo stesso foglio. Se l'anno e' davvero quello, rifai la stessa chiamata.")
    return ""
