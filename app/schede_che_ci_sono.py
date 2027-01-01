"""Tante righe che nel programma ci sono gia', da aggiornare aprendo la scheda di ognuna (31/12/2026).

Provando Jack con un'AI vera: «mio cugino ha fatto il giro delle arnie, riportami nel programma quello che ha visto». L'AI ha dato a pc_ognuno le tre arnie coi dati giusti e «apri»: «Apri scheda...», e il programma ha
risposto «Seleziona prima un'arnia.»: pc_ognuno sapeva solo aggiungere righe nuove. Da li' e' andata a mano, e una data e' finita nelle note. Qui:
- trova():        ogni record e' una riga della tabella davanti (la sua colonna «Arnia» dice quale), e il pulsante apre la scheda: si sceglie la riga, si apre, si cambia solo quello che c'e' nel record;
- coi_campi():    nella tabella e' «Ultima visita», nella scheda «Data visita»: lo dice il valore che c'e' gia' scritto. La colonna che dice di chi e' la riga nella scheda puo' non esserci;
- note():         «Aggiornato da giro arnie.txt: 5 telaini, regina vista»: in «Note» non si scrive quello che sta gia' negli altri campi e che nessuno ha detto di scrivere;
- tieni():        la nota che c'era nella scheda aperta non si perde.
Nel dubbio None: si fa come prima. Aprire la scheda di un altro e' molto peggio che non aprirne nessuna: la riga la dice solo il suo nome. Solo regole, sul server."""
from __future__ import annotations

import re
from typing import NamedTuple

from . import gia_in_elenco, pc_pagina
from .quale_riga import liscio

_RIGHE = ("riga", "voce di elenco")
_CAMPI = ("campo di testo", "area di testo", "menu a tendina", "cursore")
_CHIUDE = re.compile(r"(?i)^\W*(?:annulla|chiudi|esci|cancel|close|abbrechen|schlie(?:ß|ss)en|annuler|fermer|cancelar|cerrar|fechar)\W*$")
_NOTE = re.compile(r"\b(?:note|nota|annotazion\w*|osservazion\w*|comment\w*|notes?|remarks?|bemerkung\w*|notiz\w*|remarques?|observa\w*|notas?)\b")
_FONTE = r"(?:(?:aggiornat|inserit|registrat|importat|riportat|copiat|compilat|modificat|updated|imported|copied)[a-z]{0,2}\s{1,3}(?:(?:dati|i dati|tutto)\s{1,3})?)?(?:da|dal|dalla|dai|dagli|con|secondo|come da|vedi|from|by|as per)\s{1,3}(?:(?:il|la|file|documento|foglio|elenco|the)\s{1,3}){0,2}"
_SOSTITUISCI = re.compile(r"\b(?:sostitu|riscriv|rimpiazz|cancell|togli|elimin|svuot|al posto|replace|rewrite|overwrite|instead)\w*")
_DI_CHI = re.compile(r"\b(?:nome|cognome|nominativo|client[ei]|ospit[ei]|pazient[ei]|soci[oa]|alliev[oa]|alunn[oa]|iscritt[oa]|student[ei]|person[ae]|intestatari[oa]|prodott[oi]|articol[oi]|descrizion[ei]|titol[oi]|name|customer|guest|patient|member|student|product|item|title|"
                     r"kunde|gast|mitglied|produkt|nom|client|produit|cliente|producto|artikel|article)\b")
# Un dipendente, un autista, un responsabile: in un elenco di turni la riga e' sua; in uno di reparti, di targhe o di aule e' uno dei dati, e cambiarlo e' proprio la richiesta (1/1/2027)
_RUOLO = re.compile(r"\b(?:"
                    r"dipendent[ei]|condomin[oi]|autist[ai]|allenator[ei]|allenatrice|proprietari[oa]|responsabil[ei]|referent[ei]|operai[oa]|inquilin[oi]|titolar[ei]|fornitor[ei]|medic[oi]|dottor\w*|docent[ei]|insegnant[ei]|maestr[oa]|genitor[ei]|utent[ei]|conducent[ei]|collega|impiegat[oa]|tecnic[oi]|"
                    r"atlet[ai]|giocator[ei]|operator[ei]|addett[oi]|assistit[oa]|volontari[oa]|barist[ai]|camerier[ei]|infermier[ei]|istruttor[ei]|padron[ei]|chi|employee|driver|coach|owner|teacher|tenant|fahrer|mitarbeiter)\b")
_QUANDO = re.compile(r"\b(?:or[ae]|orari[oi]|dat[ae]|giorn[oi]|turn[oi]|quando|dalle|inizio|settiman[ae]|mes[ei]|appuntament[oi]|time|date|day|hour|shift|uhrzeit|datum|tag|heure|jour|hora|fecha|d[ií]a)\b")


def _la_riga_e_sua(colonna: str, chiave: str) -> bool:
    """La colonna dice di chi e' la riga? chiave: la colonna con cui la si e' cercata."""
    return bool(_DI_CHI.search(liscio(colonna)) or _RUOLO.search(liscio(colonna)) and _QUANDO.search(liscio(chiave)))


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


def _lo_stesso_nome(a, b) -> bool:
    """«Rossi Anna» e «Anna Rossi»."""
    a, b = (sorted(re.findall(r"[^\W\d_]+", liscio(x))) for x in (a, b))
    return len(a) >= 2 and a == b


def _senza_titoli(nome) -> set[str]:
    return {p for p in re.findall(r"[^\W\d_]{2,}", liscio(str(nome or ""))) if p not in ("sig", "sigra", "ra", "signor", "signora", "dott", "dottor", "dottoressa", "ssa", "dr", "ing", "avv", "geom", "prof", "mr", "mrs", "herr", "frau", "di", "de", "del", "della")}


def _di_un_altro(r: dict, chiave: str, n: int, colonne: list[str], celle: list[list[str]]) -> bool:
    """«Sposta Ugo Bo alle 11:00», e alle 11:00 c'e' Rita Bassi: la riga delle 11:00 non e' la sua, e Rita spariva (31/12/2026, controllo del codice). Se la riga la dice il nome, il resto sono i dati nuovi."""
    if chiave.lower() == "riga" or _DI_CHI.search(liscio(chiave)) or _RUOLO.search(liscio(chiave)):
        return False
    if any(k != chiave and _uguali(k, c) and _DI_CHI.search(liscio(c)) and r[k] and j < len(celle[n]) and (_uguali(r[k], celle[n][j]) or _lo_stesso_nome(r[k], celle[n][j])) for j, c in enumerate(colonne) for k in r):
        return False   # il paziente e' proprio lui: il medico nuovo e' il dato che cambia
    for j, c in enumerate(colonne):
        k = next((k for k in r if k != chiave and _uguali(k, c)), "")
        sue = [m for m, x in enumerate(celle) if k and r[k] and j < len(x) and (_uguali(r[k], x[j]) or _lo_stesso_nome(r[k], x[j]))]
        if k and not sue and (detto := _senza_titoli(r[k])):   # «Ugo», «Sig. Ugo Bo»
            sue = [m for m, x in enumerate(celle) if j < len(x) and (li := _senza_titoli(x[j])) and (detto <= li or li <= detto)]
        if sue and n not in sue and _la_riga_e_sua(c, chiave):
            return True
    return False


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
    di = lambda i: [x[i] if i < len(x) else "" for x in celle]  # noqa: E731
    uniche = [i for i in range(len(colonne)) if len({pc_pagina.piano(x) for x in di(i)}) == len(tabella)]   # due con lo stesso valore: quella colonna non dice di chi e'
    detta = lambda i: any(_uguali(k, colonne[i]) for r in righe for k in r)  # noqa: E731
    if uniche and not detta(uniche[0]) and not any(re.search(r"[^\W\d_]", x) for x in di(uniche[0])):   # «Tessera» sono solo numeri e nessuno l'ha nominata: conta il nome, che viene dopo
        uniche = [i for i in uniche if any(re.search(r"[^\W\d_]", x) for x in di(i))]
    # Solo la prima: «Ivo Conti» non c'e', e cercato con la citta' diventava Ugo Bo, che e' di Roma anche lui (31/12/2026, controllo del codice).
    i = uniche[0] if uniche else -1
    chiavi = [next((k for k in r if k.lower() == "riga"), "") or next((k for k in r if i >= 0 and _uguali(k, colonne[i])), "") for r in righe]
    if not all(chiavi):
        return None
    if i >= 0 and all(k.lower() != "riga" for k in chiavi) and not _DI_CHI.search(liscio(colonne[i])) and not _RUOLO.search(liscio(colonne[i])):   # «Sposta Ugo Bo alle 12:00»: la prima colonna e' l'ora, ma e' il dato nuovo; di chi e' la riga lo dice il nome
        sue = [j for j, c in enumerate(colonne) if _la_riga_e_sua(c, colonne[i]) and all(any(_uguali(k, c) for k in r) for r in righe)]
        suo = min(sue, key=lambda j: (not _DI_CHI.search(liscio(colonne[j])), j), default=-1)   # «Data | Medico | Paziente»: la visita e' del paziente, e il medico nuovo ne ha altre (il quarto ricontrollo, 1/1/2027: cambiava quella di un altro)
        if suo >= 0 and not any(_uguali(r[k], x) for r, k in zip(righe, chiavi) for x in di(i)):
            i, chiavi = suo, [next(k for k in r if _uguali(k, colonne[suo])) for r in righe]
    quali = [[n for n in range(len(tabella)) if i >= 0 and (_uguali(r[k], di(i)[n]) or _lo_stesso_nome(r[k], di(i)[n])) or k.lower() == "riga" and _uguali(r[k], tabella[n])] for r, k in zip(righe, chiavi)]
    if not all(len(q) == 1 for q in quali) or any(_di_un_altro(r, k, q[0], colonne, celle) for r, k, q in zip(righe, chiavi, quali)):
        return None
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


def _di_note(r: dict) -> list[str]:
    return [k for k in r if k.lower() != "riga" and _NOTE.search(liscio(k)) and isinstance(r[k], str) and r[k].strip()]


def ha_note(r: dict) -> bool:
    return bool(_di_note(r))


def note(righe: list[dict], documenti: dict, chiesto: str) -> list[str]:
    """Toglie dalle note quello che non ha detto nessuno: il nome del documento letto, e i dati che stanno gia' negli altri campi. Una parola in piu', e la nota resta. Torna che cosa ha cambiato, in parole."""
    fuori, chiesto = [], liscio(chiesto or "")[:6000]
    if _NOTE.search(chiesto):   # le note le ha nominate lui
        return fuori
    nomi = sorted({x for d in documenti or {} for n in [liscio(re.split(r"[\\/]", str(d))[-1])] for x in (n, n.rpartition(".")[0]) if x}, key=len, reverse=True)
    di_dove = re.compile("|".join([_FONTE + r"(?:" + "|".join([*map(re.escape, nomi[:200]), "jack", "ai"]) + r")\b", *(re.escape(n) for n in nomi[:200] if "." in n)]))   # «allergie: noci» letto in allergie.txt e' una nota vera
    for r in righe:
        sue = [_dette(n) | _dette(v) for n, v in r.items() if n.lower() != "riga" and not _NOTE.search(liscio(n))]
        for k in _di_note(r):
            detto = liscio(r[k])[:3000]
            pezzi = [_dette(p) for p in re.split(r"[;,:()\n]|\.(?!\w)|\s-\s", di_dove.sub(" ; ", detto))]   # ogni pezzo sta tutto in un campo solo: «2 telaini» non e' «Arnia: 2» e «Telaini: 5»
            if all(any(p <= x for x in sue) for p in pezzi if p) and (len(_dette(detto)) >= 2 and any(pezzi) or di_dove.search(detto)):
                fuori.append(f"in «{k}» non ho scritto «{r[k][:80]}»: sono dati che stanno gia' negli altri campi, e nessuno ha chiesto quella nota")
                del r[k]
    return fuori


def tieni(r: dict, campo, chiesto: str) -> list[str]:
    """La scheda di quella riga e' aperta: la nota che c'era resta, e quella nuova va dopo. campo(nome) = com'e' adesso. Si guarda li' e non nella tabella: «allergica alla penicillina» nell'elenco non si vedeva (31/12/2026)."""
    fuori = []
    for k in [] if _SOSTITUISCI.search(liscio(chiesto or "")[:6000]) else _di_note(r):
        c = campo(k)
        c_era = str((c or {}).get("v") or "").strip()
        if not c_era or liscio(c_era.rstrip("…")) in liscio(r[k]):
            continue
        if len(c_era) >= 58:   # dal PC ne arriva solo il principio: riscriverla la taglierebbe
            fuori.append(f"in «{k}» c'e' gia' una nota lunga («{c_era[:50]}…») e non l'ho toccata: «{r[k].strip()[:120]}» e' da aggiungere in fondo")
            del r[k]
            continue
        r[k] = f"{c_era}; {r[k].strip()}"
        fuori.append(f"in «{k}» c'era gia' «{c_era}», e l'ho lasciato davanti")
    return fuori
