"""«Cerca casa a Gaeta, con almeno due camere, e più di 600 euro al mese non può spendere, spese comprese»: quali righe del foglio non vanno bene lo sa il codice (27/12/2026).

Provando Jack con un'AI vera: dodici case in un foglio, e nella lettera cinque invece di tre. Una costava 625 euro, l'altra si liberava a marzo; accanto c'era scritto «tutte sotto i 600». Sommare affitto e spese, e
confrontare un numero con un altro, un programma lo fa subito e senza sbagliare: l'AI trova il conto gia' fatto, e consuma meno.
- nota():         sotto al foglio appena letto: le righe che restano e quelle da scartare, ognuna col suo perche';
- nel_file():     in una lettera o in un documento ce n'e' una scartata: se sta su una riga sua la toglie l'app, se no lo si dice una volta;
- nella_risposta(): lo stesso per la risposta.
Si dice solo chi NON va bene: se l'utente ha chiesto anche altro («col balcone») a scegliere fra le rimaste e' l'AI. Una condizione che non si capisce fino in fondo («circa», «se possibile», due colonne di soldi e non si sa
quale) non conta. Italiano e inglese; solo regole, niente AI; sta sul server."""
from __future__ import annotations

import datetime
import re

from . import conti_detti, di_chi_e
from .colonna_si_no import _FUORI, _pari, _parole, _senza, _tabelle
from .quale_riga import liscio

MASSIMO = 400
_NUMERO = r"(?P<n>\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?)(?![\d%]|[.,/:]\d|\s?(?:%|per cento|percent))"
_ALMENO = r"almeno|(?:come |al )?minimo|a partire da|non meno di|at least|no less than|no fewer than|a minimum of|starting (?:at|from)"
_AL_MASSIMO = r"(?:al |come )?massimo|max|fino a|entro i|non oltre i|non oltre|at most|no more than|not more than|up to|a maximum of"
_MENO = r"meno di|sotto i|sotto ai|al di sotto dei|inferior[ei] a|less than|fewer than|under|below"
_PIU = r"piu di|oltre i|oltre|sopra i|sopra ai|al di sopra dei|superior[ei] a|more than|over|above"
_LIMITE = re.compile(rf"(?<!\w)(?:(?P<almeno>{_ALMENO})|(?P<massimo>{_AL_MASSIMO})|(?P<meno>{_MENO})|(?P<piu>{_PIU}))\s(?:(?:i|gli|le|the|a|ai|di|of)\s)?(?P<prima>(?:€|euro|eur)\s?)?{_NUMERO}(?=\s?(?P<dopo>[^\s.,;:!?()]*(?:\s[^\s.,;:!?()]+){{0,3}}))")
_FRA = re.compile(rf"(?<!\w)(?:tra|fra|between|from|da|dai)\s(?:(?:i|gli|le)\s)?{_NUMERO}\s(?:e|and|to|a|ai)\s(?:(?:i|gli|le)\s)?(?P<m>\d{{1,7}}(?:[.,]\d{{1,2}})?)(?![\d%]|[.,/:]\d)(?=\s?(?P<dopo>[^\s.,;:!?()]*(?:\s[^\s.,;:!?()]+){{0,3}}))")
_NON_PRIMA = re.compile(r"\b(?:non|mai|not|never|can't|cannot|don't|doesn't|won't|without|senza)\b(?:\s[\w']+){0,5}\s?\Z")
_NON_DOPO = re.compile(r"\A[^.;:!?,]{0,40}?\s(?:non|not|can't|cannot)\s(?:(?:ne|ci|lo|la|li|le|si|mi|gli)\s)?(?:puo|posso|possono|possiamo|vuole|vuol|voglio|vogliono|vogliamo|deve|devono|dobbiamo|riesce|riesco|arriva|arrivo|intende|ha|ho|hanno|spend\w+|be|afford|want\w*|spend)\b")
_SOLDI = re.compile(r"\A(?:€|euro|eur)\b|\A€")
_COLONNA_SOLDI = re.compile(r"\b(?:prezz\w+|cost[oi]|affitt[oi]|canon[ei]|import[oi]|quot[ae]|tariff[ae]|spes[ae]|condominio|total[ei]|euro|eur|price|cost|rent|fee|fees|amount|total|rate)\b|€")
_PERIODI = (r"\bmes[ei]\b|\bmensil\w+|\bmonth\w*", r"\bann[oi]\b|\bannu\w+|\byear\w*", r"\bnott[ei]\b|\bnights?\b", r"\bgiorn[oi]\b|\bgiornalier\w+|\bdays?\b|\bdaily\b", r"\bsettiman\w+|\bweek\w*", r"\bor[ae]\b|\borari[ao]\b|\bhour\w*")
_COMPRESE = re.compile(r"\b(?P<che>(?:[\w']+\s){1,4})(?:gia\s)?(?:compres[eoia]|inclus[eoia]|included)\b|\b(?:compres[eoia]|inclus[eoia]|including|incl)\s(?P<che2>(?:[\w']+\s?){1,4})")
# «se possibile sotto i 600», «circa», «meglio se»: non e' un limite
_FORSE = re.compile(r"\b(?:se possibile|possibilmente|preferibil\w+|magari|circa|piu o meno|all'incirca|meglio|idealmente|sarebbe bello|if possible|ideally|preferabl\w+|roughly|about|around|approximately)\b")
# «chi ha speso piu' di 100 euro ha lo sconto», «se e' meno di 3 lo cambio», «da piu' di due anni»: una regola, un consiglio o una durata, non quali righe vuole
_UNA_REGOLA = re.compile(r"\b(?:se|qualora|quando|if|when|unless|scont\w+|discount\w*|gratis|gratuit\w+|free|omaggi\w*|rincar\w+|aument\w+|alz\w+|abbass\w+|applic\w+|spedizion\w+|shipping|raise|increase|lower|apply|evidenzi\w+|color\w+|segn\w+|sottoline\w+|in rosso|in verde|in giallo|highlight\w*|mark|flag|colou?r)\b")
_DURATA = re.compile(r"\b(?:da|per|for|since|ogni|entro|within|every|di)\s\Z")
_TUTTE = re.compile(r"\b(?:tutt[ei](?!\s(?:e due|e tre|quell[ei]|libere?|disponibil\w)\b)|ogni|ciascun[oa]?|(?:a?gli|degli) altri|(?:al)?le altre|scart\w+|togl\w+|tolt\w+|elimin\w+|cancell\w+|rimuov\w+|esclu\w+|remove|delete|exclud\w+|discard|(?:puo|posso|possono|possiamo) (?:arrivare|salire)|al limite|eccezion\w+|le altre|il resto|i rimanenti|le rimanenti|quell[ei] che no|accanto|a parte|due (?:fogli|elenchi|liste|tabelle|gruppi)|all (?!in\b|included)|each|every|the (?:others|rest|remaining)|next to)\b")
_CERCA = re.compile(r"\b(?:cerc\w+|trov\w+|vuole|vorrebbe|vorrei|vogli\w+|serv\w+|scegl\w+|seleziona\w*|solo|soltanto|quali|quell[ei]|chi|che (?:vanno|fanno|costano|hanno|vadano)|adatt[eio]|propon\w+|consigli\w+|puo spendere|posso spendere|"
                    r"look\w* for|find|want\w*|need\w*|only|which|those|who|suitable|choose|pick|select)\b")
_NON_LI = re.compile(r"\b(?:abit\w+|viv\w+|sta|stanno|risied\w+|nat[oa]|lavor\w+|arriv\w+|vien\w+|vicin\w+|dintorni|zona|pressi|fuori|lontan\w+|tranne|non|anche|o|oppure|meglio|lives?|living|works?|from|near|around|outside|not|except|or)\b(?:\s[\w']+){0,2}\s\Z")
_LIBERO = re.compile(r"\b(?:liber[oaie]|disponibil\w+|available|free)\b")
_SUBITO = frozenset("subito libero libera liberi libere ora adesso gia' disponibile immediata immediato pronta pronto si now immediately available yes".split())
_PRESA = frozenset("affittato affittata venduto venduta occupato occupata prenotato prenotata riservato riservata no rented sold taken booked reserved occupied unavailable".split())
_MESI = {m[:3]: i for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)} | {"jan": 1, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "dec": 12}
_NOMI_MESI = (r"gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december")
_DAL = re.compile(rf"\b(?:dal|dall'|a partire dal|entro il|per il|da|from|by|starting)\s?(?:the\s)?(?:(?P<g>\d{{1,2}}|primo|first|1st)[°º]?\s(?:of\s)?)?(?:(?P<m>{_NOMI_MESI})\b(?:\s(?P<a>20\d\d))?|/(?P<m2>\d{{1,2}})(?:/(?P<a2>20\d\d))?)")


def _num(x) -> float | None:
    t = re.sub(r"\s*(?:€|euro|eur)\s*|\s", "", liscio(str(x)))
    if not re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|-?\d{1,9}(?:[.,]\d{1,2})?", t):
        return None
    if "," in t or re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", t):
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def _bello(v: float) -> str:
    return f"{v:.2f}".replace(".", ",") if v % 1 else str(int(v))


def _giorno(x, oggi: datetime.date) -> datetime.date | None:
    t = liscio(str(x))
    try:
        if m := re.match(r"(\d{4})-(\d\d)-(\d\d)\b", t):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d\d)", t):
            return datetime.date(int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]), int(m[1]))
        if m := re.fullmatch(rf"(?:dal\s|da\s)?(?:(\d{{1,2}}|primo)[°º]?\s)?({_NOMI_MESI})\s(20\d\d)", t):
            return datetime.date(int(m[3]), _MESI[m[2][:3]], int(m[1]) if (m[1] or "").isdigit() else 1)
    except (ValueError, KeyError):
        pass
    return None


def _dal_giorno(frase: str, oggi: datetime.date) -> datetime.date | None:
    """«Dal primo febbraio deve starci dentro»: il prossimo primo febbraio."""
    trovate = list(_DAL.finditer(frase))
    if len(trovate) != 1:
        return None
    m = trovate[0]
    try:
        g = int(m["g"]) if (m["g"] or "").isdigit() else 1
        mese, anno = _MESI[m["m"][:3]] if m["m"] else int(m["m2"]), int(m["a"] or m["a2"] or 0)
        if anno:
            return datetime.date(anno, mese, g)
        d = datetime.date(oggi.year, mese, g)
        return d if d >= oggi else datetime.date(oggi.year + 1, mese, g)
    except (ValueError, KeyError):
        return None


def _periodo(t: str) -> int | None:
    return next((i for i, p in enumerate(_PERIODI) if re.search(p, t)), None)


def _colonne_dei_soldi(testa: list[str], righe: list[list[str]], frase: str) -> list[int]:
    """La colonna del prezzo, piu' quelle «comprese». [] = non si sa quale."""
    soldi = [k for k, x in enumerate(testa) if _COLONNA_SOLDI.search(liscio(x)) and sum(_num(r[k]) is not None for r in righe) >= max(1, len(righe) * 0.8)]
    detto = {p for m in _COMPRESE.finditer(frase) for p in _parole((m["che"] or m["che2"] or ""), 4)}
    dentro = [k for k in soldi if any(_pari(p, q) for p in _parole(testa[k]) for q in detto)]
    totale = [k for k in soldi if re.search(r"\b(?:total[ei]|total|in tutto)\b", liscio(testa[k]))]
    if len(totale) == 1:
        return totale if dentro or len(soldi) == 1 or re.search(r"\b(?:in tutto|total\w*|altogether)\b", frase) else []
    base = [k for k in soldi if k not in dentro]
    if detto and not dentro and len(soldi) > 1 or len(base) != 1:
        return []
    return base + dentro


def _del_nome(testa: list[str], righe: list[list[str]], dopo: str) -> list[int]:
    """«2 camere» → la colonna «Camere»."""
    parole = [p for p in _parole(dopo, 3)][:2]
    if not parole:
        return []
    anni = re.match(r"(?:anni|years?)\b", dopo)
    buone = [k for k, x in enumerate(testa) if ((t := _parole(x, 3)) and _pari(t[0], parole[0]) or anni and liscio(x) in ("eta'", "eta", "anni", "age")) and sum(_num(r[k]) is not None for r in righe) >= max(1, len(righe) * 0.8)]
    return buone if len(buone) == 1 else []


def _limiti(chiesto: str, testa: list[str], righe: list[list[str]]) -> list[tuple[list[int], str, float, str]]:
    """[(colonne da sommare, «<=» «<» «>=» «>», numero, la frase)]"""
    fuori = []
    for frase in re.split(r"[;!?\n]|[.:](?=\s|$)", chiesto):
        for r in (_LIMITE, _FRA):
            for m in r.finditer(frase):
                virgola = max(frase.rfind(",", 0, m.start()), frase.rfind("(", 0, m.start())) + 1
                prima, coda = frase[virgola:m.start()], frase[m.end("n"):]
                pezzo = frase[max(0, m.start() - 60):m.end() + 40]
                if _FORSE.search(pezzo) or _UNA_REGOLA.search(re.split(r",", frase[max(0, m.start() - 80):])[0]) or _UNA_REGOLA.search(prima) or _UNA_REGOLA.search(coda.split(",")[0]) or _DURATA.search(frase[:m.start()]):
                    continue
                if not (_CERCA.search(frase) and _num(m["n"]) is not None):
                    continue
                gruppi, dopo = m.groupdict(), m["dopo"].strip()
                soldi = bool(gruppi.get("prima") or _SOLDI.match(dopo))
                colonne = _colonne_dei_soldi(testa, righe, frase) if soldi else _del_nome(testa, righe, dopo)
                if not colonne:
                    continue
                if soldi:
                    a, b = _periodo(coda.split(",")[0]), {p for k in colonne if (p := _periodo(liscio(testa[k]))) is not None}
                    if a is not None and b and b != {a} or len(b) > 1:   # «600 al mese», e la colonna e' all'anno
                        continue
                n = _num(m["n"])
                if r is _FRA:
                    if (alto := _num(m["m"])) is None or alto < n:
                        continue
                    fuori += [(colonne, ">=", n, m[0].strip()), (colonne, "<=", alto, m[0].strip())]
                    continue
                no = bool(_NON_PRIMA.search(prima) or _NON_DOPO.match(coda))
                if no and (gruppi["almeno"] or gruppi["massimo"]):
                    continue
                fuori.append((colonne, ">=" if gruppi["almeno"] else "<=" if gruppi["massimo"] else (">=" if no else "<") if gruppi["meno"] else ("<=" if no else ">"), n, m[0].strip()))
    # «sotto i 100 in un foglio, sopra i 100 nell'altro»: due limiti opposti sulla stessa colonna, o due volte lo stesso con numeri diversi
    for q in range(len(fuori)):
        for w in range(q + 1, len(fuori)):
            x, y = fuori[q], fuori[w]
            if x[0] == y[0] and x[3] != y[3] and (x[1], x[2]) != (y[1], y[2]):
                return []
    return fuori


def _il_posto(chiesto: str, testa: list[str], righe: list[list[str]], frasi: list[str]) -> tuple[int, str] | None:
    """«A Gaeta», nella stessa frase del limite, e c'e' una colonna con Gaeta, Formia, Minturno."""
    trovati = []
    for k in range(len(testa)):
        valori = {liscio(r[k]) for r in righe if r[k].strip()}
        if not 2 <= len(valori) < len(righe) or any(_num(v) is not None or len(v) > 40 for v in valori):
            continue
        detti = {v for v in valori if len(v) >= 3 and v not in _SUBITO | _PRESA and re.search(rf"(?<!\w){re.escape(v)}(?!\w)", chiesto)}
        if len(detti) == 1:
            v = next(iter(detti))
            volte = [m for f in frasi for m in re.finditer(rf"\b(?:a|ad|in|di|nel|nella|at)\s(?:{re.escape(v)})(?!\w)", f)]
            if volte and all(not _NON_LI.search(m.string[:m.start()]) for m in volte) and not re.search(rf"(?<!\w){re.escape(v)}\s(?:o|oppure|or|e dintorni|and nearby)\b", chiesto):
                trovati.append((k, v))
    return trovati[0] if len(trovati) == 1 else None


def scelte(chiesto, testo: str, oggi: datetime.date | None = None) -> dict:
    """{"restano": [(nome, note)], "via": {nome: perche'}}; {} = nessun limite che si capisca."""
    if not isinstance(chiesto, str) or not isinstance(testo, str):
        return {}
    detto, oggi = re.sub(r"[ \t]+", " ", liscio(conti_detti.cifre(chiesto[:4000])).replace("’", "'")), oggi or datetime.date.today()
    if _TUTTE.search(re.sub(r"\b(?:in tutto|tutt[ei] a \w+)\b", " ", detto)) or not (_LIMITE.search(detto) or _FRA.search(detto)):
        return {}
    for t in _tabelle(testo):
        testa, righe = t[0], t[1:]
        if not 3 <= len(righe) <= MASSIMO or not (limiti := _limiti(detto, testa, righe)):
            continue
        nomi = max((k for k in range(len(testa)) if len({liscio(r[k]) for r in righe}) == len(righe) and all(_parole(r[k], 3) for r in righe)), key=lambda k: sum(len(r[k]) for r in righe), default=None)
        if nomi is None:
            continue
        frasi = [f for f in re.split(r"[;!?\n]|[.:](?=\s|$)", detto) if any(x[3] in f for x in limiti)]
        posto = _il_posto(detto, testa, righe, frasi)
        liberi = [k for k, x in enumerate(testa) if _LIBERO.search(liscio(x))]
        entro = _dal_giorno(detto, oggi) if len(liberi) == 1 else None
        stati = [k for k, x in enumerate(testa) if re.search(r"\b(?:stato|status|situazione|disponibilita'?)(?!\w)", liscio(x))] if re.search(r"\b(?:cerc\w+|vuole|vorrebbe|propon\w+|look\w* for|wants)\b", detto) and not set(re.findall(r"[\w']+", detto)) & _PRESA - {"no"} else []
        restano, via = [], {}
        for r in righe:
            perche, note = [], []
            for colonne, come, n, _frase in limiti:
                valori = [_num(r[k]) if r[k].strip() or k == colonne[0] else 0.0 for k in colonne]
                if None in valori:
                    continue
                v = sum(valori)
                nome = " + ".join(testa[k] for k in colonne)
                scritto = f"{nome} = {_bello(v)}"
                note += [scritto] if scritto not in note else []
                if not {"<=": v <= n + 0.001, "<": v < n - 0.001, ">=": v >= n - 0.001, ">": v > n + 0.001}[come]:
                    perche.append(scritto)
            if posto and r[posto[0]].strip() and liscio(r[posto[0]]) != posto[1]:
                perche.append(f"{testa[posto[0]]}: {r[posto[0]]}")
            if len(stati) == 1 and (set(re.findall(r"[\w']+", liscio(r[stati[0]]))) & _PRESA - {"no"}):   # «cerca un'auto sotto i 12.000», e quella e' venduta
                perche.append(f"{testa[stati[0]]}: {r[stati[0]]}")
            if entro and (c := r[liberi[0]].strip()):
                g = _giorno(c, oggi)
                if g and g > entro or not g and set(re.findall(r"[\w']+", liscio(c))) & _PRESA:
                    perche.append(f"{testa[liberi[0]]}: {g.strftime('%d/%m/%Y') if g else c}")
            if perche:
                via[r[nomi]] = "; ".join(perche)
            else:
                restano.append((r[nomi], "; ".join(note)))
        if not restano or not via:
            return {}
        regole = [f"{' + '.join(testa[k] for k in c)} {come} {_bello(n)}" for c, come, n, _f in limiti]
        regole += [f"{testa[posto[0]]}: {righe[0][posto[0]] if liscio(righe[0][posto[0]]) == posto[1] else posto[1].title()}"] if posto else []
        regole += [f"{testa[liberi[0]]}: entro il {entro.strftime('%d/%m/%Y')}"] if entro else []
        return {"restano": restano, "via": via, "regole": list(dict.fromkeys(regole))}
    return {}


def nota(stato: dict, chiesto, documenti: dict[str, str], oggi: datetime.date | None = None) -> str:
    """Da aggiungere sotto a quello che ha letto."""
    for dove, testo in documenti.items():
        if s := scelte(chiesto, testo, oggi):
            stato["righe_adatte"] = {**s, "restano": [list(x) for x in s["restano"]], "da": re.split(r"[\\/]", str(dove))[-1].lower()}
            quante = len(s["restano"])
            buone = "; ".join(f"«{n[:80]}»" + (f" ({x})" if x else "") for n, x in s["restano"][:30])
            scartate = "; ".join(f"«{n[:80]}» ({x})" for n, x in list(s["via"].items())[:12])
            return (f"\n(Conti gia' fatti dal programma, coi limiti dell'utente ({'; '.join(s['regole'])}). Vanno bene {quante} righe su {quante + len(s['via'])}: {buone}{'…' if quante > 30 else ''}. "
                    f"Da scartare: {scartate}{f' e altre {len(s["via"]) - 12}' if len(s['via']) > 12 else ''}. Se l'utente ha chiesto anche altro, scegli fra quelle che vanno bene.)")
    return ""


_DOVE = ("fogli", "tabella", "sezioni", "righe", "contenuto", "testo")


def _di_troppo(s: dict, righe: list[str]) -> list[str]:
    """Le righe scartate che compaiono intere, e non per dire che non vanno."""
    giuste = [set(_parole(n, 3)) for n, _x in s["restano"]]
    parole = [set(_parole(r, 3)) for r in righe if r.strip() and not _FUORI.search(liscio(r))]
    if not any(g and g <= p for g in giuste for p in parole):   # non parla di quelle righe, o ne parla in un altro modo
        return []
    return [n for n in s["via"] if (pp := set(_parole(n, 3))) and not any(pp <= g for g in giuste) and any(pp <= p for p in parole)]


def _in_fila(testo: str) -> str:
    """Tolta la seconda di quattro voci numerate, le altre si contano da capo."""
    fuori, atteso = [], 0
    for r in testo.split("\n"):
        m = re.match(r"(\s*(?:\*\*)?)(\d{1,2})([.)]\s)", r)
        if m:
            atteso = 1 if int(m[2]) == 1 else atteso + 1 if atteso and int(m[2]) > atteso else 0
            r = f"{m[1]}{atteso}{m[3]}{r[m.end():]}" if atteso else r
        fuori.append(r)
    return "\n".join(fuori)


def _conta_da_capo(dato):
    if isinstance(dato, str):
        return _in_fila(dato)
    if isinstance(dato, dict):
        return {k: _conta_da_capo(v) for k, v in dato.items()}
    return [_conta_da_capo(v) for v in dato] if isinstance(dato, list) else dato


def _le_toglie_l_app(s: dict, argomenti: dict) -> list[str]:
    giuste, via, tolte = [set(_parole(n, 3)) for n, _x in s["restano"]], {n: set(_parole(n, 3)) for n in s["via"]}, []

    def sua(riga: str) -> bool:
        p = set(_parole(riga, 3))
        quali = [n for n, pp in via.items() if pp and pp <= p and not any(pp <= g for g in giuste)]
        if not quali or any(g and g <= p for g in giuste) or len(p) > 25 or _FUORI.search(liscio(riga)):
            return False
        tolte.extend(quali)
        return True
    nuovi = {k: _senza(argomenti[k], sua) for k in _DOVE if argomenti.get(k)}
    if not tolte or _di_troppo(s, di_chi_e._a_righe(list(nuovi.values()))):
        return []
    argomenti.update({k: _conta_da_capo(v) for k, v in nuovi.items()})
    return list(dict.fromkeys(tolte))


def _perche(s: dict, quali: list[str]) -> str:
    return "; ".join(f"«{n[:80]}» ({s['via'][n]})" for n in quali[:8])


def nel_file(stato: dict, argomenti: dict, chiesto) -> str:
    """Prima di scrivere un documento."""
    s = stato.get("righe_adatte")
    if not s or not isinstance(argomenti, dict):
        return ""
    if s.get("da") and any(re.split(r"[\\/]", str(f))[-1].lower() == s["da"] for f in (argomenti.get("file") if isinstance(argomenti.get("file"), list) else [argomenti.get("file") or ""])):
        return ""   # riscrive proprio quel foglio: le altre righe sono dell'utente
    quali = _di_troppo(s, di_chi_e._a_righe([argomenti.get(k) for k in _DOVE if argomenti.get(k)]))
    if not quali:
        return ""
    if tolte := _le_toglie_l_app(s, argomenti):
        stato["righe_adatte_tolte"] = tolte
        return ""
    if stato.get("righe_adatte_dette"):
        return ""
    stato["righe_adatte_dette"] = True
    return (f"NON SCRITTO: coi limiti che ha dato l'utente ({'; '.join(s['regole'])}) non {'vanno' if len(quali) > 1 else 'va'} bene {_perche(s, quali)}. "
            f"Vanno bene solo: {', '.join(f'«{n[:80]}»' for n, _x in s['restano'][:30])}. Rifai la chiamata cosi'.")


def tolte(stato: dict) -> str:
    """Da dire all'AI dopo aver scritto il documento."""
    quali = stato.pop("righe_adatte_tolte", None)
    return f" Ho tolto io {_perche(stato['righe_adatte'], quali)}: non rispetta i limiti dell'utente. Il documento e' gia' giusto: non rifarlo, e nella risposta non contarle." if quali else ""


def nella_risposta(stato: dict, risposta: str) -> str:
    s = stato.get("righe_adatte")
    quali = _di_troppo(s, [r for r in str(risposta or "").splitlines() if re.match(r"\s*(?:[-•*|]|\d{1,2}[.)])", r)]) if s else []
    return f"Coi limiti dell'utente ({'; '.join(s['regole'])}) non {'vanno' if len(quali) > 1 else 'va'} bene {_perche(s, quali)}. Correggi la risposta e, se l'hai gia' scritto, anche il file." if quali else ""
