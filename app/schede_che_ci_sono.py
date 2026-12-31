"""Tante righe che nel programma ci sono gia', da aggiornare aprendo la scheda di ognuna (31/12/2026).

Provando Jack con un'AI vera: «mio cugino ha fatto il giro delle arnie, riportami nel programma quello che ha visto». L'AI ha dato a pc_ognuno le tre arnie coi dati giusti e «apri»: «Apri scheda...», e il programma ha
risposto «Seleziona prima un'arnia.»: pc_ognuno sapeva solo aggiungere righe nuove. Da li' e' andata a mano, e una data e' finita nelle note. Qui:
- trova():        ogni record e' una riga della tabella davanti (la sua colonna «Arnia» dice quale), e il pulsante apre la scheda: si sceglie la riga, si apre, si cambia solo quello che c'e' nel record;
- coi_campi():    nella tabella e' «Ultima visita», nella scheda «Data visita»: lo dice il valore che c'e' gia' scritto. La colonna che dice di chi e' la riga nella scheda puo' non esserci;
- note():         «Aggiornato da giro arnie.txt: 5 telaini, regina vista»: in «Note» non si scrive quello che sta gia' negli altri campi e che nessuno ha detto di scrivere; e quello che c'era scritto non si perde.
Nel dubbio None: si fa come prima. Solo regole, sul server."""
from __future__ import annotations

import re
from typing import NamedTuple

from . import gia_in_elenco, pc_pagina
from .quale_riga import liscio

_RIGHE = ("riga", "voce di elenco")
_CAMPI = ("campo di testo", "area di testo", "menu a tendina", "cursore")
_CHIUDE = re.compile(r"(?i)^\W*(?:annulla|chiudi|esci|cancel|close|abbrechen|schlie(?:ß|ss)en|annuler|fermer|cancelar|cerrar|fechar)\W*$")
_NOTE = re.compile(r"\b(?:note|nota|annotazion\w*|osservazion\w*|comment\w*|notes?|remarks?|bemerkung\w*|notiz\w*|remarques?|observa\w*|notas?)\b")
_FONTE = re.compile(r"\b(?:aggiornat|inserit|registrat|importat|riportat|copiat|compilat|modificat|updated|imported|copied)\w*\b[^.;:\n]{0,20}\b(?:da|dal|dalla|dai|dagli|con|secondo|from|by|jack|ai)\b")
_VUOTE = frozenset("il lo la i gli le un una di del della dei delle da dal dalla e ed o in nel nella con per su sul al alla non si no arnia riga scheda dato dati file documento the of and to in on with is was".split())


class Schede(NamedTuple):
    apri: str
    righe: dict   # id(record) -> (la riga com'e' scritta, {colonna: cella})
    chiavi: frozenset


def _colonne(stato: dict, tabella: list[str]) -> list[str]:
    for k, righe in reversed(list((stato.get("righe_delle_finestre") or {}).items())):
        if set(tabella) == set(righe) and (c := (stato.get("colonne_delle_finestre") or {}).get(k)):
            return [x.strip() for x in str(c).split("|")]
    return []


def _uguali(a, b) -> bool:
    a, b = pc_pagina.piano(a), pc_pagina.piano(b)
    return bool(a) and (a == b or a.lstrip("0") == b.lstrip("0") != "")


def trova(stato: dict, elenco: dict, righe: list[dict], apri: str, campo) -> Schede | None:
    """campo(nome) = il campo gia' davanti con quel nome, o None."""
    tabella = [str(v[1]) for v in (elenco or {}).values() if v[0] in _RIGHE and "|" in str(v[1])]
    if not 2 <= len(tabella) <= 2000 or not righe or any(campo(k) for r in righe for k in r if k.lower() != "riga"):
        return None
    if not apri:
        pulsanti = list(dict.fromkeys(v[1] for v in elenco.values() if v[0] == "pulsante" and v[1] and gia_in_elenco._APRE_LA_SCHEDA.match(liscio(v[1]).strip(" .…"))))
        if len(pulsanti) != 1:
            return None
        apri = pulsanti[0]
    colonne, celle = _colonne(stato, tabella), [[c.strip() for c in t.split("|")] for t in tabella]
    if not colonne:
        return None
    for i, c in enumerate(colonne):
        chiavi = [next((k for k in r if _uguali(k, c)), "") or next((k for k in r if k.lower() == "riga" and i == 0), "") for r in righe]
        suoi = [x[i] if i < len(x) else "" for x in celle]
        if not all(chiavi) or len({pc_pagina.piano(x) for x in suoi}) != len(suoi):   # due con lo stesso valore: quella colonna non dice di chi e'
            continue
        quali = [[n for n, x in enumerate(suoi) if _uguali(r[k], x) or k.lower() == "riga" and _uguali(r[k], tabella[n])] for r, k in zip(righe, chiavi)]
        if all(len(q) == 1 for q in quali) and len({q[0] for q in quali}) == len(righe) and all(len(r) >= 2 for r in righe):
            return Schede(apri, {id(r): (tabella[q[0]], {n: celle[q[0]][j] for j, n in enumerate(colonne) if j < len(celle[q[0]])}) for r, q in zip(righe, quali)}, frozenset(chiavi))
    return None


def coi_campi(schede: Schede, elenco: dict, righe: list[dict], campo) -> None:
    """La scheda della prima riga e' aperta: nei record i nomi diventano quelli dei campi, e ognuno ha la sua «Riga». Le caselle lasciate vuote non si toccano."""
    _riga, sue = schede.righe[id(righe[0])]
    usati = {c["n"] for r in righe for k in r if (c := campo(k))}
    altri = {}
    for k in dict.fromkeys(k for r in righe for k in r if k.lower() != "riga" and not campo(k)):
        cella = next((v for c, v in sue.items() if _uguali(c, k)), "")
        uguali = [v[1] for v in elenco.values() if v[0] in _CAMPI and v[1] and v[1] not in usati and cella and _uguali(v[2], cella)]
        if len(uguali) == 1:
            altri[k] = uguali[0]
            usati.add(uguali[0])
    for r in righe:
        com_e = dict(r)
        r.clear()
        for k, v in com_e.items():
            if k.lower() == "riga" or v == "" or k in schede.chiavi and not campo(k):
                continue
            if k in schede.chiavi:   # «Arnia: 2» c'e' anche nella scheda: e' gia' quella
                continue
            r[altri.get(k, k)] = v
        r["Riga"] = schede.righe[id(r)][0]


def chiudi(elenco: dict) -> str:
    """Il pulsante che chiude la scheda senza salvare. "" = non ce n'e' uno solo."""
    nomi = list(dict.fromkeys(v[1] for v in elenco.values() if v[0] == "pulsante" and v[1] and _CHIUDE.match(v[1])))
    return nomi[0] if len(nomi) == 1 else ""


def _dette(t) -> set[str]:
    return {p.lstrip("0") or "0" for p in re.findall(r"[^\W_]+", liscio(str(t or ""))) if (len(p) >= 3 or p.isdigit()) and p not in _VUOTE}


def note(righe: list[dict], documenti: dict, chiesto: str, schede: Schede | None = None) -> list[str]:
    """Toglie dalle note quello che non ha detto nessuno, e tiene quello che c'era. Torna che cosa ha cambiato, in parole."""
    fuori, chiesto = [], liscio(chiesto or "")[:6000]
    if _NOTE.search(chiesto):   # le note le ha nominate lui
        return fuori
    nomi = [liscio(re.split(r"[\\/]", str(d))[-1]) for d in documenti or {}]
    for r in righe:
        for k in [k for k in r if k.lower() != "riga" and _NOTE.search(liscio(k)) and isinstance(r[k], str) and r[k].strip()]:
            detto, altre = liscio(r[k]), set().union(*(_dette(v) | _dette(n) for n, v in r.items() if n != k))
            fonte = any(n and (n in detto or n.rpartition(".")[0] and len(n.rpartition(".")[0]) >= 5 and n.rpartition(".")[0] in detto) for n in nomi) or bool(_FONTE.search(detto))
            senza = detto
            for n in sorted({x for n in nomi for x in (n, n.rpartition(".")[0]) if len(x) >= 5}, key=len, reverse=True):
                senza = senza.replace(n, " ")
            resto = _dette(_FONTE.sub(" ", senza)) - altre
            if fonte and len(resto) <= max(1, len(_dette(senza)) // 4) or not resto and len(_dette(detto)) >= 2:
                fuori.append(f"in «{k}» non ho scritto «{r[k][:80]}»: sono dati che stanno gia' negli altri campi, e nessuno ha chiesto quella nota")
                del r[k]
                continue
            c_era = next((v for c, v in schede.righe[id(r)][1].items() if _uguali(c, k)), "").strip() if schede and id(r) in schede.righe else ""
            if c_era and liscio(c_era) not in detto:
                r[k] = f"{c_era}; {r[k].strip()}"
                fuori.append(f"in «{k}» c'era gia' «{c_era[:60]}», e l'ho lasciato davanti")
    return fuori
