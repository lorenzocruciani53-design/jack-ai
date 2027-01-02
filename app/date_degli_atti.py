"""Gli atti vecchi: «nata ieri l'altro», e l'atto e' del tre di marzo milleottocentosettantuno (2/1/2027).

Chi ricostruisce la storia della famiglia ricopia gli atti del Comune. Un'AI vera ha messo come giorno di nascita quello dell'atto: in cinque atti su undici la bambina era nata «ieri», o «ieri l'altro». Il giorno si conta.
- leggi(testo):  {"che": "nascita" | "morte" | "matrimonio" | "", "atto": data, "giorni": [(com'e' scritto, data), …]};
- nota(stato, testi):  le date di ogni atto, in cifre, sotto alla lettura. Una volta per documento.
Solo regole, e solo se l'anno e' scritto a parole e c'e' il giorno dell'atto. Sta sul server."""
from __future__ import annotations

import datetime
import re

from .conti_detti import _parola
from .quale_riga import liscio

MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_M = "|".join(MESI)
_CIFRA = r"(?:due|tre|quatt|cinq|sei|sett(?!em)|ott(?!ob)|nov(?!em)|diec|undic|dodic|quindic|sedic|dicia|dicio|vent|quarant|sessant|cent|un[oa]?(?![a-z]))"   # come comincia un numero a parole
_N = rf"{_CIFRA}[a-z]{{0,14}}|prim[oa]|\d{{1,2}}"
_ANNO = rf"(?:mille(?:\s?{_CIFRA}[a-z]{{0,30}}){{0,4}}|duemila(?:\s?{_CIFRA}[a-z]{{0,20}}){{0,2}}|1[5-9]\d\d|20\d\d)"   # anche «mille ottocento settantuno» (2/1/2027: diventava il 1800)
# «L'anno milleottocentosettantuno, addì tre di marzo»; «L'anno 1871, il giorno 3 del mese di marzo»; «Addì tre marzo milleottocentosettantuno»
_ATTO = (re.compile(rf"\banno (?:del signore )?(?P<a>{_ANNO}),? (?:addi'?|a di|il giorno|li|il|a'? di)?\s?(?P<g>{_N}) (?:del mese )?(?:di )?(?P<m>{_M})\b"),
         re.compile(rf"\b(?:addi'?|il giorno|oggi|li) (?P<g>{_N}) (?:del mese )?(?:di )?(?P<m>{_M}),? (?:(?:dell'?|l')?\s?anno )?(?P<a>{_ANNO})\b"))
_INTERA = re.compile(rf"\b(?P<g>{_N}) (?:del mese )?(?:di )?(?P<m>{_M}),? (?:(?:dell'?|l')?\s?anno )?(?P<a>{_ANNO})\b")
_FA = ((re.compile(r"\b(?:l'altro ?[ij]eri|[ij]eri l'altro|[ij]er ?l'altro|avant'?[ij]eri|altr[ij]eri)\b"), 2), (re.compile(r"(?<!altro )\b[ij]eri\b(?! l'altro)"), 1), (re.compile(r"\b(?:quest'oggi|oggi stesso|di oggi|d'oggi|questa (?:mattina|notte|sera)|stamattina|stamane|stanotte|questo giorno|in questo di)\b"), 0))
_DEL_MESE = re.compile(rf"\b(?:il giorno|nel giorno|il di|addi'?|il|li) (?P<g>{_N}) (?:di (?:questo|detto) mese|(?:del |di )?(?:mese )?(?P<che>corrente|andante|cadente|scorso|passato|p\.? ?p\.?)(?: mese)?)(?![a-z])")
_NASCE, _MUORE, _SPOSA = re.compile(r"\b(?:nat[oai]|partorit\w|nascita)\b"), re.compile(r"\b(?:mort[oaie]|decedut[oaie]|deceduta|defunt[oa]|cessat[oa] di vivere|morte)\b"), re.compile(r"\b(?:uniti?|unirsi|matrimonio|spos\w+)\b")


def _piano(t) -> str:
    return re.sub(r"\s+", " ", liscio(str(t or "")[:60_000]).replace("’", "'"))


def _numero(p: str) -> int | None:
    p = p.replace(" ", "")
    return int(p) if p.isdigit() else 1 if p in ("primo", "uno", "un") else 21 if p == "ventuno" else 31 if p == "trentuno" else 8 if p == "otto" else _parola(p)


def _data(g: str, m: str, a) -> datetime.date | None:
    try:
        return datetime.date(a if isinstance(a, int) else _numero(a) or 0, MESI.index(m) + 1, _numero(g) or 0)
    except ValueError:
        return None


def bella(d: datetime.date) -> str:
    return f"{d.day} {MESI[d.month - 1]} {d.year}"


def leggi(testo) -> dict | None:
    t = _piano(testo)
    m = next((m for r in _ATTO if (m := r.search(t[:3000]))), None)
    atto = _data(m["g"], m["m"], m["a"]) if m else None
    if not atto or not re.search(r"[a-z]", m["a"]) and not re.search(r"\b(?:e'? comparso|sono comparsi|ufficiale (?:dello|di) stato|casa comunale|parrocchia|battezz\w+)\b", t[:3000]):
        return None
    resto, giorni = t[m.end():], []
    for r, fa in _FA:
        for x in list(r.finditer(resto))[:6]:
            giorni.append((x.start(), x[0], atto - datetime.timedelta(days=fa), resto[max(0, x.start() - 60):x.end() + 60]))
    for x in list(_DEL_MESE.finditer(resto))[:6]:
        mese, anno = (atto.month, atto.year) if x["che"] in (None, "corrente", "andante", "cadente") else (atto.month - 1 or 12, atto.year - (atto.month == 1))
        if d := _data(x["g"], MESI[mese - 1], anno):
            giorni.append((x.start(), x[0], d, resto[max(0, x.start() - 60):x.end() + 60]))
    for x in list(_INTERA.finditer(resto))[:12]:
        if d := _data(x["g"], x["m"], x["a"]):
            giorni.append((x.start(), x[0], d, resto[max(0, x.start() - 60):x.end() + 60]))
    che = [n for n, r in (("matrimonio", _SPOSA), ("nascita", _NASCE), ("morte", _MUORE)) if r.search(t[:60])]
    return {"che": che[0] if len(che) == 1 else "", "atto": atto, "giorni": [(x, d, v) for _i, x, d, v in sorted(giorni)]}


def e_un_ieri(scritto: str) -> bool:
    """«ieri», «questa mattina»: il giorno del fatto, e non una data detta dentro."""
    return any(r.search(scritto) for r, _fa in _FA)


def nota(stato: dict, testi: dict[str, str]) -> str:
    from . import chi_negli_atti   # solo qui: si appoggia a questo
    detti, righe = stato.setdefault("atti_contati", []), []
    for dove, testo in list(testi.items())[:60]:
        if dove in detti or not str(dove).lower().endswith((".txt", ".docx", ".doc", ".pdf", ".odt", ".rtf", ".md", ".jpg", ".jpeg", ".png")) or not (x := leggi(testo)):
            continue
        detti.append(dove)
        cosa = {"nascita": "chi nasce", "morte": "chi muore", "matrimonio": "le nozze"}.get(x["che"], "")
        pezzi = []
        for scritto, d, vicino in x["giorni"][:6]:
            suo = " (la nascita di questa persona, non l'atto)" if x["che"] != "nascita" and re.search(r"\bnat[oa]\b", vicino) and not re.search(r"\b(?:[ij]er[i ]?|mattina|notte)\b", scritto) else ""
            pezzi.append(f"«{scritto}» = {bella(d)}{suo}")
        if not pezzi and x["che"] == "matrimonio":
            pezzi.append(f"le nozze sono quel giorno, {bella(x['atto'])}")
        if chi := chi_negli_atti.leggi(testo, x):
            stato.setdefault("atti_di_chi", {})[re.split(r"[/]", str(dove).replace(chr(92), "/"))[-1]] = chi
        righe.append(f"- «{re.split(r'[/]', str(dove).replace(chr(92), '/'))[-1]}»: atto {'di ' + x['che'] + ' ' if x['che'] else ''}scritto il {bella(x['atto'])}" + (f"; dentro: {', '.join(pezzi)}" if pezzi else "; non dice un altro giorno" + (f" per {cosa}" if cosa else "")) + (f".{chi_negli_atti.riga(chi)}" if chi else ""))
    if not righe:
        return ""
    return ("\n\nDATE DEGLI ATTI, gia' girate in cifre da un programma: la data in cui l'atto e' stato scritto non e' quella della nascita o della morte, che e' «ieri», «ieri l'altro» o il giorno detto dentro. Usa queste.\n" + "\n".join(righe)
            + (f"\nMESSI INSIEME, sempre dal programma:\n{chr(10).join(altre)}" if (altre := chi_negli_atti.insieme(stato.get("atti_di_chi") or {})) else ""))
