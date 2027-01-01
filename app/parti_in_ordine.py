"""«Mettile tutte in un Word, dalla più vecchia alla più nuova, ognuna su una pagina sua» (2/1/2027, con un'AI vera).

Sette poesie con la data scritta ognuna a modo suo: l'AI metteva «Natale 1991» e «novembre 1979» in fondo, dopo il 2001, e scriveva «ognuna su una pagina sua» con tutte di seguito. L'ordine delle date e le pagine nuove
sono conti: li fa il programma, sulle parti del documento (crea_file, «sezioni»).
- pulito(): le parti in fila per data, se l'utente ha chiesto quell'ordine e ogni data si legge senza dubbi; chi la data non ce l'ha va in fondo. Accende anche le pagine nuove (documenti.A_PAGINA).
Nel dubbio non tocca niente. Solo codice, sul server."""
from __future__ import annotations

import datetime
import re

from . import documenti, estranei, ordine_chiesto
from .quale_riga import liscio

_MESI = {m: i for i, mm in enumerate(("gennaio gen january jan", "febbraio feb february", "marzo mar march", "aprile apr april", "maggio mag may", "giugno giu june jun", "luglio lug july jul", "agosto ago august aug",
                                       "settembre set sett september sep sept", "ottobre ott october oct", "novembre nov november", "dicembre dic december dec"), 1) for m in mm.split()}
_M = "|".join(sorted(_MESI, key=len, reverse=True))
_FESTE = {"natale": (12, 25), "christmas": (12, 25), "vigilia di natale": (12, 24), "santo stefano": (12, 26), "san silvestro": (12, 31), "capodanno": (1, 1), "epifania": (1, 6), "befana": (1, 6), "ferragosto": (8, 15), "ognissanti": (11, 1),
          "primavera": (3, 0), "estate": (6, 0), "autunno": (9, 0)}
_ANNO = r"(?P<a>1[5-9]\d\d|20\d\d)"
_DATE = (re.compile(rf"(?<!\d)(?P<g>[0-3]?\d)(?:°|º)?\s?(?:di\s)?(?P<m>{_M})\b\.?,?\s?(?:del\s)?{_ANNO}(?!\d)"), re.compile(r"(?<![\d/.-])(?P<g>[0-3]?\d)[/.-](?P<m>[01]?\d)[/.-](?P<a>1[5-9]\d\d|20\d\d|\d\d)(?![\d/-])"),
         re.compile(rf"(?<!\d)(?P<a>1[5-9]\d\d|20\d\d)-(?P<m>[01]\d)-(?P<g>[0-3]\d)(?!\d)"), re.compile(rf"\b(?P<m>{_M})\b\.?\s?(?:del\s)?{_ANNO}(?!\d)"), re.compile(rf"\b(?P<f>{'|'.join(sorted(_FESTE, key=len, reverse=True))}|pasqua)\s(?:del\s)?{_ANNO}(?!\d)"),
         re.compile(rf"(?<![\d/.-]){_ANNO}(?![\d/-])"))
_NON_E_LA_SUA = re.compile(r"\b(?:nat[oa]|mort[oa]|dal|fino al?|entro|scad\w+|valid\w+|pagin\w+|euro|n\.|numero|legge|decreto|art\.?)\b|€")
_PRIMA_CHI_NON_CE_L_HA = re.compile(r"\bsenza (?:la )?data\b[^.;!?\n]{0,60}\b(?:per prim\w|all'inizio|in cima|davanti|in testa)\b|\b(?:per prim\w|all'inizio|in cima)\b[^.;!?\n]{0,40}\bsenza (?:la )?data\b")
_APRE = re.compile(r"(?:introduzione|premessa|prefazione|indice|sommario|dedica|presentazione|copertina|nota)\b")
_CHIUDE = re.compile(r"(?:conclusion\w+|fine|ringraziament\w+|postfazione|note|fonti|bibliografia|allegat\w+|firm\w+)\b")

_LA_PARTE = r"(?:poesi[ae]|ricett[ae]|letter[ae]|sched[ae]|raccont[oi]|storia|storie|tem[ai]|articol[oi]|canzon[ei]|testo|testi|capitol[oi]|document[oi]|preghier[ae]|verbal[ei]|eserciz\w{1,2}|lezion[ei]|person[ae]|client[ei]|alunn[oaie]|preventiv[oi]|sezion[ei]|part[ei]|avvis[oi]|pezz[oi]|volta|una|uno)"
_A_PAGINA = re.compile(rf"\b(?:ognun[oa]|ciascun[oa]?|ogni|tutt[ei])\s(?:{_LA_PARTE}\s)?(?:(?:va|vada|sta|stia|deve stare|comincia|cominci|inizia|inizi|parte|parta|messa|messo)\s)?(?:su|in|a|con)\s?(?:l[ao]\s|una\s|un'\s?)?(?:sua\s|propria\s|nuova\s|altra\s)?(?:pagina|facciata)\b(?!\s(?:web|internet|facebook))|"
                       rf"\b(?:una?|uno)(?:\s{_LA_PARTE})?\s(?:per|a|ogni)\s(?:pagina|facciata)\b(?!\s(?:web|internet|facebook))|\buna pagina (?:per|a) (?:ogni|ognun[oa]|ciascun[oa]?|testa|{_LA_PARTE})\b|\b(?:a|su) pagin[ae] (?:nuov[ae]|separat[ae]|divers[ae])\b|"
                       r"\beach (?:\w{1,15} )?on (?:its|a|their) (?:own |new |separate )?page\b|\bone (?:\w{1,15} )?per page\b")


def a_pagina(chiesto) -> bool:
    return isinstance(chiesto, str) and bool(_A_PAGINA.search(liscio(chiesto[:6000])))


def _pasqua(a: int) -> tuple[int, int]:
    s, q = a // 100, a % 19
    h = (s - s // 4 - (8 * s + 13) // 25 + 19 * q + 15) % 30
    i = h - h // 28 * (1 - h // 28 * (29 // (h + 1)) * ((21 - q) // 11))
    n = i - (a + a // 4 + i + 2 - s + s // 4) % 7
    m = 3 + (n + 40) // 44
    return m, n + 28 - 31 * (m // 4)


def _una(riga: str) -> set[tuple[int, int, int]]:
    """Le date di una riga che dice solo quando: «scritta il 18 agosto 1983», «Milano, Natale 1991». Mese o giorno 0 = non c'e'."""
    t, fuori = liscio(riga), set()
    if len(t) > 90 or _NON_E_LA_SUA.search(t):
        return fuori
    for come in _DATE:
        for m in come.finditer(t):
            d = m.groupdict()
            a = int(d["a"])
            a = a if a > 99 else a + (2000 if a <= datetime.date.today().year % 100 else 1900)
            if d.get("f"):
                mese, giorno = _pasqua(a) if d["f"] == "pasqua" else _FESTE[d["f"]]
            else:
                mese, giorno = (_MESI.get(d["m"]) or int(d["m"])) if d.get("m") else 0, int(d.get("g") or 0)
            if mese > 12 or giorno > 31:
                continue
            fuori.add((a, mese, giorno))
        t = come.sub(" ", t)
    return fuori if len(re.findall(r"[a-z]{2,}", t)) <= 5 else set()


def quando(parte: dict):
    """La data di una parte: nel titolo, in cima o in fondo. None = non ce l'ha; False = ne ha piu' di una, e non si sa qual e'."""
    righe = [r for r in str(parte.get("testo") or "").split("\n") if r.strip()]
    vicine = [str(parte.get("titolo") or ""), *(righe if len(righe) < 5 else righe[:2] + righe[-2:])]
    date = set().union(*(_una(r) for r in vicine))
    return (date.pop() if len(date) == 1 else False) if date else None


def _dubbio(a: tuple, b: tuple) -> bool:
    """«Novembre 1979» e «12 novembre 1979»: quale viene prima non si sa."""
    for x, y in zip(a, b):
        if x != y:
            return not x or not y
    return False


def in_fila(parti, chiesto) -> list | None:
    """Le parti in ordine di data. None = non c'e' da spostare niente, o non e' sicuro."""
    if not isinstance(parti, list) or not 3 <= len(parti) <= 300 or not all(isinstance(p, dict) and isinstance(p.get("testo"), str) for p in parti):
        return None
    ordine = next((o for o in ordine_chiesto.voluti(chiesto) if o["tipo"] == "data" and not o["che"]), None)
    if not ordine:
        return None
    date = [quando(p) for p in parti]
    con = [(d, i) for i, d in enumerate(date) if d]
    if False in date or len(con) < 3 or len(parti) - len(con) > max(1, len(parti) // 3) or any(_dubbio(a, b) for n, (a, _i) in enumerate(con) for b, _j in con[n + 1:n + 300]):
        return None
    testa = [0] if not date[0] and _APRE.match(liscio(parti[0].get("titolo") or "")) else []
    coda = [len(parti) - 1] if date[-1] is None and _CHIUDE.match(liscio(parti[-1].get("titolo") or "")) else []
    senza = [i for i, d in enumerate(date) if d is None and i not in (*testa, *coda)]
    fila = [i for _d, i in sorted(con, key=lambda x: x[0], reverse=ordine["indietro"])]
    nuova = [*testa, *(senza + fila if _PRIMA_CHI_NON_CE_L_HA.search(liscio(str(chiesto)[:6000])) else fila + senza), *coda]
    return [parti[i] for i in nuova] if nuova != list(range(len(parti))) else None


def pulito(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per Jack, "")."""
    chiesto = estranei.intera(stato)
    pagine = a_pagina(chiesto)
    documenti.A_PAGINA.set(pagine)
    parti, nota = a.get("sezioni") if isinstance(a, dict) else None, ""
    if nuove := in_fila(parti, chiesto):
        a = {**a, "sezioni": nuove}
        nota = " Le parti le ho messe io in ordine di data, come ha chiesto l'utente: " + ", ".join(f"«{str(p.get('titolo') or p['testo'].strip()[:30])[:40]}»" for p in nuove[:40]) + ". E' giusto cosi': non rifare il file, e se dici l'ordine di' questo."
    if pagine and isinstance(parti, list) and len(parti) > 1 and not re.match(r"(?i)te(?:sto|xt)|txt|md", str(a.get("formato") or "")):
        nota += " Ogni parte comincia su una pagina nuova."
    return a, nota, ""
