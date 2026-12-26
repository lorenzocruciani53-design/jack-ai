"""Scrivere in un campo quello che c'e' gia' non e' un gesto andato a vuoto: il campo e' a posto (26/12/2026).

«Giorno» conteneva gia' 18/01/2027, l'AI ci ha rimesso «lunedì 18», sullo schermo non e' cambiato niente, e l'app ha risposto «SENZA EFFETTO: il gesto e' andato a vuoto». La fila si e' fermata li', l'AI ha
provato a cancellare, tagliare e incollare quella data cinque volte, e delle cinque guide da registrare non ne e' partita nemmeno una. Qui si guarda che cosa c'e' nel campo, prima e dopo."""
from __future__ import annotations

import datetime
import re

from . import date_campo, elenco_visto, pc_pagina

_SCRIVE = ("pc_scrivi_testo", "pc_browser_scrivi")
_MESSO = re.compile(r"SENZA EFFETTO\. (?:Messo|Scelto|Scritto) «([^«»\n]{1,200})» in «")
_NOTA = re.compile(r"\(SENZA EFFETTO: [^\n]*?\.\)")


def _uguali(dentro: str, voluto: str, oggi: datetime.date) -> bool:
    d, v = pc_pagina.piano(dentro), pc_pagina.piano(voluto)
    if not d or not v or d.endswith(("…", "...")):
        return False
    if d == v:
        return True
    if not re.search(r"\d", d) or len(d) > 30 or len(v) > 40:
        return False
    primo = [date_campo._data(a or oggi.year, m, g) for a, m, g in date_campo._giorni(d, oggi)[:1]]
    altri = date_campo._giorni(v, oggi)[:1] or []
    if primo and primo[0] and altri and re.search(r"[/.\-]|[^\W\d_]{3}", v):   # «lunedì 18» e 18/01/2027
        anno, mese, giorno = altri[0]
        return (mese, giorno) == (primo[0].month, primo[0].day) and anno in (None, primo[0].year)
    ora = lambda t: (int(m[1]), int(m[2] or 0)) if (m := re.fullmatch(r"(?:alle |ore |h )?(\d{1,2})(?:[:.](\d{2}))?", t)) else None  # noqa: E731
    return ora(d) is not None and ora(d) == ora(v)


def sistema(nome: str, a: dict, prima: dict, dopo: dict, esito: str) -> str:
    """L'esito com'e', o «c'era gia'» se quel campo conteneva, e contiene, proprio quello che si voleva scrivere."""
    if nome not in _SCRIVE or not isinstance(a, dict) or not esito.startswith("SENZA EFFETTO. ") or a.get("invio"):
        return esito
    voluto = str(a.get("testo") or a.get("voce") or "").strip()
    c_era, c_e = elenco_visto._di_chi(prima or {}, a, True), elenco_visto._di_chi(dopo or {}, a, True)
    if not voluto or not c_era[0] or not c_e[0] or not c_era[3] or c_era[3] != c_e[3] or c_era[1] not in elenco_visto.SI_SCRIVE:
        return esito
    messo = _MESSO.match(esito)
    oggi = datetime.date.today()
    if not (_uguali(c_e[3], voluto, oggi) or messo and _uguali(c_e[3], messo[1], oggi)):
        return esito
    resto = _NOTA.sub("", esito[len("SENZA EFFETTO. "):], count=1).split("\n", 1)
    return f"C'era gia': «{c_e[2][:60]}» contiene «{c_e[3][:80]}», proprio quello che ci volevi scrivere. Va bene cosi': vai avanti.\n" + (resto[1] if len(resto) > 1 else "")
