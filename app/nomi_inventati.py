"""«Rinomina le buste paga: anno e mese della busta e poi «busta paga»», e le buste non le ha mai aperte (26/12/2026).

Provando Jack con un'AI vera: guardato l'elenco della cartella, dieci file hanno preso dieci mesi a caso («cedolino.pdf» → «2026-02 busta paga», e dentro c'era scritto ottobre 2025). In un altro lavoro l'utente
aveva detto «la chiami scienze terza media», ed e' diventata «2026-12 scienze terza media». Un anno, un mese o un numero in un nome nuovo devono venire da qualche parte: dall'utente, dal nome di prima, da
quello che c'e' scritto nel documento. Se no:
- da_aprire(): i documenti da leggere prima, che apre l'app (ai_router, «Li ho aperti io»);
- fermo(): la frase per l'AI, con quello che c'e' scritto davvero, o il nome senza il pezzo inventato. Al massimo due volte per richiesta: poi si rinominano gli altri, e quelli col mese sbagliato restano
  col loro nome.
I numeri in fila (1, 2, 3) si possono dare; la data del file va bene se l'utente vuole quella, o se parla di foto. Solo regole; gira sul server."""
from __future__ import annotations

import datetime
import re

from . import dentro_i_documenti, numeri_in_ordine, scritte_foto
from .quale_riga import liscio
from .si_corregge import _N_MESE

_I, MASSIMO = re.IGNORECASE, 2
# «per esempio 2026-03 busta paga»: quel mese e' un esempio, non il nome di tutti
_ESEMPIO = re.compile(r"\b(?:per esempio|ad esempio|(?:per )?es\.|tipo|come ad esempio|for example|for instance|e\.g\.|such as|zum beispiel|z\.\s?b\.|par exemple|p\. ?ex\.|por ejemplo|por exemplo)[^\n;!?]{0,60}?(?=[,;!?\n]|\.\s|\.?$)", _I)
_DATA_DEL_FILE = re.compile(r"\bdata (?:di )?(?:oggi|odierna|modifica|creazione|salvataggio|scatto|del file|dei file|dello scatto|in cui (?:l['’]ho|li ho|le ho|sono stat|[eè] stat))|\b(?:quando|il giorno in cui) (?:l['’]ho|li ho|le ho|sono stat\w|[eè] stat\w) (?:scattat|salvat|cread|creat|fatt|modificat)\w*|"
                            r"\b(?:ultima modifica|(?:modified|created|file|creation|modification) date|date (?:modified|created|taken)|today['’]?s? date|when (?:it|they) (?:was|were) (?:taken|created|saved|modified)|änderungsdatum|erstellungsdatum|date de (?:modification|création)|fecha de (?:modificaci[oó]n|creaci[oó]n)|"
                            r"data de (?:modifica[cç][aã]o|cria[cç][aã]o))\b", _I)
_VUOLE_UNA_DATA = re.compile(r"\b(?:ann[oi]|mes[ei]|dat[ae]|giorn[oi]|year|month|dates?|day|jahr|monat|datum|tag|ann[eé]e|mois|jour|a[nñ]o|mes|fecha|d[ií]a|ano|m[eê]s|dia)\b", _I)
_NUMERO = re.compile(r"\d+")


def _oggi() -> datetime.date:
    return datetime.date.today()


def _numeri(testo) -> set[int]:
    """Tutti i numeri che ci sono, anche come mese («ottobre» e' 10) e dentro a una data attaccata («20260427»), e l'anno corto («26» e' anche 2026)."""
    t = liscio(str(testo or "")[:200_000])
    fuori = {int(n) for n in _NUMERO.findall(t) if len(n) <= 9}
    for n in _NUMERO.findall(t):
        if len(n) == 8 and n[:2] in ("19", "20"):
            fuori |= {int(n[:4]), int(n[4:6]), int(n[6:])}
        elif len(n) == 8 and n[4:6] in ("19", "20"):
            fuori |= {int(n[:2]), int(n[2:4]), int(n[4:])}
        elif len(n) == 6:
            fuori |= {int(n[:2]), int(n[2:4]), int(n[4:]), int(n[:4]), 2000 + int(n[:2]), 2000 + int(n[4:])}
    fuori |= {_N_MESE[p] for p in set(re.findall(r"[a-z]{3,12}", t)) if p in _N_MESE}
    return fuori | {2000 + n for n in fuori if 0 < n < 100}


_COPPIA = re.compile(r"(?<!\d)(?:(20\d\d)[-/. _](1[0-2]|0?[1-9])(?!\d)|(1[0-2]|0?[1-9])[-/. _](20\d\d)(?!\d)|(20\d\d)(1[0-2]|0[1-9])(?:[0-3]\d)?(?!\d))")
_A_PAROLE = re.compile(r"(?<![a-z])([a-z]{3,12})\.?(?: (?:del|dell'anno|de|do|of))?[ -](20\d\d)(?!\d)|(?<!\d)(20\d\d)[ -]([a-z]{3,12})(?![a-z])")


def _coppie(testo) -> set[tuple[int, int]]:
    """Gli (anno, mese) che ci sono scritti: «ottobre 2025», «10/11/2025», «2025-10»."""
    t = liscio(str(testo or "")[:200_000])
    fuori = {(int(a or d or e), int(b or c or f)) for a, b, c, d, e, f in _COPPIA.findall(t)}
    fuori |= {(int(a or c), _N_MESE[m]) for m1, a, c, m2 in _A_PAROLE.findall(t) if (m := m1 or m2) in _N_MESE}
    return fuori


def _senza_tipo(nome: str) -> str:
    corto = re.split(r"[\\/]", str(nome))[-1]
    return re.sub(r"\.[A-Za-z]\w{1,4}$", "", corto)


def _numerati(coppie: list[tuple[str, str]], chiesto) -> bool:
    """«Sardegna 1», «Sardegna 2», «Sardegna 3», o un numero messo davanti a ogni nome: e' una numerazione, non un dato."""
    if numeri_in_ordine._NUMERA.search(str(chiesto or "")[:6000]):
        return True
    nuovi = []
    for f, n in coppie:
        vecchi = _NUMERO.findall(_senza_tipo(f))
        nuovi.append([int(x) for x in _NUMERO.findall(_senza_tipo(n)) if len(x) < 5 and not (x in vecchi and not vecchi.remove(x))])
    if len(coppie) < 2 or not all(nuovi):
        return False
    return any(sorted(c) == list(range(min(c), min(c) + len(c))) and (min(c) <= 1 or len(c) > 2) and max(c) < 1000 for c in ([p[0] for p in nuovi], [p[-1] for p in nuovi]))


def _elenco_dei(stato: dict, file: list[str]) -> str:
    """Le righe dell'elenco del PC che parlano di quei file: c'e' la data dell'ultima modifica."""
    corti = {re.split(r"[\\/]", f)[-1].lower() for f in file}
    return "\n".join(r for t in (stato.get("letti_pc") or ())[-6:] for r in str(t).splitlines()[:400] if r.startswith("- ") and any(c and c in r.lower() for c in corti))


def _coppie_dei_nomi(a: dict) -> list[tuple[str, str]]:
    file, nomi = ([str(x) for x in ([v] if isinstance(v, str) else v if isinstance(v, (list, tuple)) else [])] for v in (a.get("file"), a.get("nomi")))
    return list(zip(file, nomi, strict=True)) if len(file) == len(nomi) and not any("{" in n or "*" in n for n in [*nomi, *file]) else []


def _strani(vecchio: str, nuovo: str, detto: set[int], letto: str) -> list[str]:
    """I pezzi con le cifre del nome nuovo che non vengono da nessuna parte."""
    pezzi = re.findall(r"\d+(?:[-./_]\d+)*", _senza_tipo(nuovo))
    if not pezzi:
        return []
    noti = detto | _numeri(_senza_tipo(vecchio)) | _numeri(letto)
    return [p for p in pezzi if any(int(n) not in noti for n in _numeri_di(p))]


def _numeri_di(pezzo: str) -> list[int]:
    """«20260427» -> 2026, 4, 27."""
    fuori = []
    for n in _NUMERO.findall(pezzo):
        fuori += [n[:4], n[4:6], n[6:]] if len(n) == 8 and n[:2] in ("19", "20") else [n]
    return [int(n) for n in fuori if len(n) <= 9]


def _detto_da_lui(chiesto) -> tuple[str, set[int]]:
    senza = _ESEMPIO.sub(" ", str(chiesto or "")[:8000])
    numeri = _numeri(senza)
    if re.search(r"(?i)\b(?:oggi|odierna|today|heute|aujourd['’]hui|hoy|hoje)\b", senza):
        o = _oggi()
        numeri |= {o.year, o.month, o.day, o.year % 100}
    return senza, numeri


def _si_guarda_l_elenco(chiesto, file: str) -> bool:
    return bool(_DATA_DEL_FILE.search(str(chiesto or "")[:6000]) or scritte_foto.e_foto(file) or re.search(r"(?i)\.(?:mp4|mov|avi|m4a|mp3|wav|heic|3gp|mkv)$", file) or not _VUOLE_UNA_DATA.search(str(chiesto or "")[:6000]))


def da_aprire(stato: dict, azione: str, a: dict, chiesto) -> list[str]:
    """I documenti mai letti che stanno per prendere un anno, un mese o un numero che non si sa da dove viene."""
    if azione != "rinomina" or not (coppie := _coppie_dei_nomi(a)) or _numerati(coppie, chiesto):
        return []
    detto = _detto_da_lui(chiesto)[1]
    strani = [f for f, n in coppie if _strani(f, n, detto, _elenco_dei(stato, [f]) if _si_guarda_l_elenco(chiesto, f) else "")]
    if not strani:
        return []
    return [f for f, _n in coppie if dentro_i_documenti.leggibile(f) and not dentro_i_documenti.letto(stato, f)][:24]


def _con_l_etichetta(testo: str) -> dict[str, set[tuple[int, int]]]:
    """{«periodo di paga»: {(2025, 10)}, «pagata il»: {(2025, 11)}}: che cosa sta scritto davanti a ogni data."""
    fuori: dict[str, set] = {}
    for riga in str(testo or "").splitlines()[:200]:
        r = " ".join(riga.split())[:200]
        if coppie := _coppie(r):
            m = _CHE_DATA.search(liscio(r))
            davanti = " ".join(re.findall(r"[a-z]+", liscio(r)[:m.start()] if m else ""))[-30:].strip()
            if davanti:
                fuori.setdefault(davanti, set()).update(coppie)
    return fuori


def _dalla_riga_sbagliata(coppie: list[tuple[str, str]], testi: dict[str, str]) -> dict[str, tuple[str, str]]:
    """Nove buste su dieci hanno preso il «periodo di paga», e una la data in cui e' stata pagata: {quel file: (la riga degli altri, che mese e')}."""
    usate, dette = {}, {}
    for f, n in coppie:
        sue = _con_l_etichetta(testi.get(f) or "")
        for etichetta, quali in sue.items():
            if quali & _coppie(_senza_tipo(n)):
                usate.setdefault(etichetta, set()).add(f)
        dette[f] = sue
    if not usate:
        return {}
    giusta = max(usate, key=lambda e: len(usate[e]))
    ce_l_hanno = [f for f in dette if giusta in dette[f]]
    if len(usate[giusta]) < 2 or len(usate[giusta]) * 2 <= len(ce_l_hanno):
        return {}
    return {f: (giusta, ", ".join(f"{a}-{m:02d}" for a, m in sorted(dette[f][giusta]))) for f, n in coppie if f in ce_l_hanno and f not in usate[giusta] and _coppie(_senza_tipo(n))}


def rimasti(stato: dict) -> str:
    """Da aggiungere all'esito: i file che non si sono rinominati, e perche'."""
    quali = stato.pop("non_rinominati", None)
    return (" NON rinominati, perche' il mese che avevi messo nel nome li' dentro non c'e' scritto: " + ", ".join(f"«{re.split(r'[' + chr(92) * 2 + '/]', f)[-1]}»" for f in quali) + ". Nella risposta dillo.") if quali else ""


_CHE_DATA = re.compile(r"\d|" + "|".join(sorted({m for m in _N_MESE if len(m) > 4}, key=len, reverse=True)))


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """La frase per l'AI, "" = i nomi vanno bene."""
    if azione != "rinomina" or not (coppie := _coppie_dei_nomi(a)) or _numerati(coppie, chiesto):
        return ""
    senza, detto = _detto_da_lui(chiesto)
    storti, altra_riga = [], _dalla_riga_sbagliata(coppie, {f: dentro_i_documenti._di(stato, f) or "" for f, _n in coppie})
    for f, n in coppie:
        testo = dentro_i_documenti._di(stato, f)
        letto = (testo or "") + "\n" + (_elenco_dei(stato, [f]) if _si_guarda_l_elenco(chiesto, f) else "")
        no = _strani(f, n, detto, letto)
        if not no and testo and (nel_nome := _coppie(_senza_tipo(n))) and (scritte := _coppie(testo)) and not nel_nome & (scritte | _coppie(_senza_tipo(f)) | _coppie(senza)):   # i numeri ci sono, ma non insieme: «2025-04», e nel documento marzo 2025 e 04/2026
            no = [f"{x[0]}-{x[1]:02d}" for x in sorted(nel_nome)]
        if not no and f in altra_riga:
            no = [f"{x[0]}-{x[1]:02d}" for x in sorted(_coppie(_senza_tipo(n)))]
        if no:
            storti.append((f, n, no, testo))
    if not storti:
        return ""
    stato["nomi_inventati"] = stato.get("nomi_inventati", 0) + 1
    if stato["nomi_inventati"] > MASSIMO:   # ci ha gia' ripensato due volte: quelli col mese che nel documento non c'e' restano com'erano, il resto si fa
        restano = {f for f, n, _no, testo in storti if testo and _coppie(_senza_tipo(n)) and _coppie(testo)}
        buoni = [(f, n) for f, n in coppie if f not in restano]
        if restano and buoni:
            a["file"], a["nomi"] = [f for f, _n in buoni], [n for _f, n in buoni]
            stato["non_rinominati"] = sorted({*(stato.get("non_rinominati") or ()), *restano})
        return "" if buoni else "NON RINOMINATO: il mese che hai messo nel nome in quel documento non c'e'. Lascialo col suo nome, e nella risposta dillo."
    righe = []
    for f, n, no, testo in storti[:24]:
        corto = re.split(r"[\\/]", f)[-1]
        if f in altra_riga:
            righe.append(f"- «{corto}» → «{n}»? Per gli altri hai preso «{altra_riga[f][0]}», e qui «{altra_riga[f][0]}» dice {altra_riga[f][1]}, non {', '.join(no)}.")
        elif testo:
            dentro = [" ".join(r.split())[:90] for r in testo.splitlines() if r.strip() and _CHE_DATA.search(liscio(r))][:5]
            righe.append(f"- «{corto}» → «{n}»? «{', '.join(no)}» li' dentro non c'e'. C'e' scritto: " + ("«" + "», «".join(dentro) + "»" if dentro else "nessuna data"))
        else:
            pulito = _senza_tipo(n)
            for x in no:
                pulito = pulito.replace(x, " ")
            pulito = " ".join(pulito.split()).strip(" -_.,")
            righe.append(f"- «{corto}» → «{n}»? «{', '.join(no)}» non l'ha detto l'utente e non c'e' scritto da nessuna parte." + (f" Il nome che ha detto e' «{pulito}»." if pulito and all(liscio(p) in liscio(senza) for p in pulito.split()) else ""))
    return ("NON RINOMINATO: in un nome nuovo ci va solo quello che ha detto l'utente, o che c'e' scritto nel documento.\n" + "\n".join(righe)
            + "\nRifai «rinomina» coi nomi giusti, per tutti e nello stesso ordine. Un file che non e' di quelli che vuole l'utente resta col suo nome.")
