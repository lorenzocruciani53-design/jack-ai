"""Di tutte le schede lette in fila, quali sono quelle che ha chiesto lui (25/12/2026).

«Fammi un file coi rifugi della Val Serena: quanto costa la mezza pensione a inizio luglio, e quelli chiusi lasciali fuori». Provando Jack con un'AI vera: tredici schede lette bene, e nel file il prezzo di
giugno al posto di quello di luglio, un rifugio della Val Bruna, uno della Val Serenella, e uno della Val Serena mancava. Sono confronti, non ragionamenti: li fa il codice.
- con_le_colonne(): «Mezza pensione | 55 € | 63 €» diventa «55 € (Bassa stagione) | 63 € (Alta stagione)»: l'intestazione e' uguale in tutte le schede, e tolta da li' non si sapeva piu' di che cosa erano i numeri;
- aggiungi(): sotto alle schede si dice quali parlano di quel nome («Val Serena», che non e' «Val Serenella»), quali sono aperte nel periodo che ha detto, e quale colonna vale in quel periodo;
- nel_file(), nella_risposta(): nell'elenco c'e' uno che non e' del gruppo, o ne manca uno.

Quello che non si capisce non si dice. Solo regole, niente AI."""
from __future__ import annotations

import re

from . import di_chi_e, quando_detto
from .quale_riga import liscio

_NOMI_MESI = tuple(frozenset(x.split()) for x in (
    "gennaio january januar janvier enero janeiro", "febbraio february februar fevrier febrero fevereiro", "marzo march marz mars marco", "aprile april avril abril", "maggio may mai mayo maio",
    "giugno june juni juin junio junho", "luglio july juli juillet julio julho", "agosto august aout", "settembre september septembre septiembre setembro", "ottobre october oktober octobre octubre outubro",
    "novembre november noviembre novembro", "dicembre december dezember decembre diciembre dezembro"))
_MESE = {p: n for n, pp in enumerate(_NOMI_MESI, 1) for p in pp}
_DUBBI = {"may", "march", "mars", "marco", "mai"}   # sono anche altre parole: valgono solo dopo «in», «early», «en»
_PRIMA_DEL_MESE = re.compile(r"(?:\b(?:in|im|en|em|of|early|late|mid|during|anfang|mitte|ende|debut|fin|mi|a|ad|di|inizio|fine|meta|principios de|finales de|inicio de|fim de)[ -]|\d\s?)$")
_PEZZO_DEL_MESE = (("inizio primi early beginning anfang debut principios principio inicio comeco".split(), 1, 10), ("meta mid middle mitte milieu mediados meados".split(), 10, 20), ("fine late ende fin finales final fim ultimi".split(), 20, 31))
_ALTRI = re.compile(r"\b(?:tutti gli altri|gli altri mesi|altri mesi|resto dell'anno|altri periodi|(?:all )?other months|rest of the year|ubrige\w*|restliche\w*|autres mois|reste de l'annee|(?:los )?demas meses|resto del ano|(?:os )?(?:outros|demais) meses|resto do ano)\b")
_SEMPRE = re.compile(r"\b(?:tutto l'anno|sempre apert\w+|all year(?: round)?|year[- ]round|ganzjahrig|das ganze jahr|toute l'annee|todo el ano|(?:o )?ano todo|todo o ano)\b")
_CHIUSO = re.compile(r"\b(?:chius[oaie]\b(?! (?:il |la |di |lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica))|non apre|closed (?:in|for|this|until)|geschlossen (?:bis|wegen|im)|ferme (?:pour|en|cette)|cerrado (?:por|en|este)|fechado (?:para|em|este))")
_APERTURA = re.compile(r"^(?:periodo di |periodi di |date di |opening |stagione di )?(?:apertura|aperture|apert[oaie]|open|opening|season|geoffnet|offnungszeit\w*|saison|ouvert\w*|abiert[oa]s?|abert[oa]s?|abertura|temporada|stagione)\b")
_VUOLE_APERTI = re.compile(r"\b(?:apert[oaie]|chius[oaie]|aprono|open|closed|geoffnet|geschlossen|ouvert\w*|ferme\w*|abiert\w+|cerrad\w+|abert\w+|fechad\w+)\b")
_NOME_PROPRIO = re.compile(r"(?<![\w.@/-])[A-ZÀ-Þ][\w'’-]{1,24}(?:\s(?:(?:di|del|della|dei|degli|delle|dello|dell['’]|da|d['’]|of|the|von|der|du|des|de|la|le|el|do|dos)\s?){0,2}[A-ZÀ-Þ0-9][\w'’-]{0,24}){0,4}(?![\w@]|\.\w)")
_NON_UN_GRUPPO = frozenset("pdf excel word paint windows mac linux whatsapp gmail documenti documents download downloads scaricati immagini pictures desktop scrivania chrome edge firefox google jack internet wifi euro iva".split())
_UNO_SOLO = re.compile(r"\b(?:quale|qual e|il piu|la piu|quello che costa meno|which|cheapest|the best|welche[rs]?|lequel|laquelle|cual|qual)\b")


# ---- le colonne

def _celle(r: str) -> list[str]:
    return [c.strip() for c in r.strip().strip("|").split("|")]


def _testata(r: str) -> list[str] | None:
    c = _celle(r) if "|" in r else []
    return c if len(c) >= 2 and all(c) and not any(re.search(r"\d+[.,]\d|[€$£]|\d{3}", x) for x in c) and all(len(x) <= 60 for x in c) else None


def con_le_colonne(righe: list[str], usate: set | None = None) -> list[str]:
    """Ogni valore col nome della sua colonna accanto, nelle tabelle con almeno due colonne di numeri. «usate»: ci si mettono i nomi delle colonne."""
    fuori, testa = [], None
    for r in righe:
        if "|" not in r:
            fuori.append(r)
            continue
        c = _celle(r)
        nomi = testa if testa and len(testa) == len(c) - 1 else testa[1:] if testa and len(testa) == len(c) else None
        if nomi and len(nomi) >= 2 and sum(bool(re.search(r"\d", x)) for x in c[1:]) >= 2:
            if usate is not None:
                usate.update(nomi)
            fuori.append(" | ".join([c[0], *(f"{x} ({n})" if x and n and liscio(n) not in liscio(x) else x for x, n in zip(c[1:], nomi))]))
            continue
        testa = _testata(r)
        fuori.append(r)
    return fuori


# ---- quando

def _mesi_in(t: str) -> list[tuple[int, int]]:
    """I mesi detti in quel testo (gia' liscio), col punto dove stanno."""
    return [(n, m.start()) for m in re.finditer(r"[^\W\d_]{3,}", t) if (n := _MESE.get(m[0])) and (m[0] not in _DUBBI or _PRIMA_DEL_MESE.search(t[max(0, m.start() - 16):m.start()]) or re.match(r"\s?\d", t[m.end():m.end() + 2]))]


def periodo(chiesto) -> tuple[tuple[int, int], tuple[int, int], str] | None:
    """(dal, al, com'e' detto): «a inizio luglio» e' dal primo al dieci luglio. None = non l'ha detto, o ne ha detti piu' d'uno e non si sa quale vale."""
    t = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    date = list(quando_detto.giorni(str(chiesto or "")[:6000]).items())
    if 1 <= len(date) <= 2:
        g = sorted(d for d, _ in date)
        return (g[0], g[-1], " - ".join(v for _d, v in date)) if g[-1][0] - g[0][0] <= 6 else None
    mesi = _mesi_in(t)
    if date or not mesi or len({n for n, _ in mesi}) != 1:
        return None
    n, dove = mesi[0]
    prima = re.findall(r"[a-z]+", t[max(0, dove - 24):dove])[-3:]
    parola = next((p for p, *_ in [(pp, a, b) for pp, a, b in _PEZZO_DEL_MESE] if set(p) & set(prima)), None)
    a, b = next(((a, b) for pp, a, b in _PEZZO_DEL_MESE if pp is parola), (1, 31))
    fine = re.match(r"[a-z]+", t[dove:])
    return (n, a), (n, b), " ".join(x for x in (next((x for x in prima if parola and x in parola), ""), fine[0] if fine else "") if x)


def _tratti(testo: str) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """I periodi scritti in quel testo: «dal 5 giugno al 25 settembre», «luglio e agosto», «giugno-settembre»."""
    t = liscio(testo).replace("’", "'")
    if _SEMPRE.search(t):
        return [((1, 1), (12, 31))]
    date = list(quando_detto.giorni(testo))
    if len(date) >= 2:
        return [(date[i], date[i + 1]) for i in range(0, len(date) - 1, 2)][:4]
    mesi = _mesi_in(t)
    if not mesi or date:
        return []
    if len(mesi) == 2 and re.search(r"\b(?:da|dal|from|von|de|bis|to|al|a|au|hasta|ate|fino a)\b|[-–]", t[mesi[0][1]:mesi[1][1]] + " " + t[max(0, mesi[0][1] - 6):mesi[0][1]]) and not re.search(r"\b(?:e|ed|and|und|et|y)\b|,", t[mesi[0][1]:mesi[1][1]]):
        return [((mesi[0][0], 1), (mesi[1][0], 31))]
    return [((n, 1), (n, 31)) for n, _ in mesi]


def _dentro(p, tratti: list) -> str:
    """"si", "in parte" o "no": il periodo p sta in quei tratti? I tratti possono passare per capodanno."""
    pezzi = [x for a, b in tratti for x in ([(a, b)] if a <= b else [(a, (12, 31)), ((1, 1), b)])]
    pezzi.sort()
    uniti = []
    for a, b in pezzi:
        if uniti and (a <= uniti[-1][1] or uniti[-1][1][1] >= 28 and a == (uniti[-1][1][0] + 1, 1)):   # luglio e agosto sono attaccati
            uniti[-1] = (uniti[-1][0], max(b, uniti[-1][1]))
        else:
            uniti.append((a, b))
    if any(a <= p[0] and p[1] <= b for a, b in uniti):
        return "si"
    return "in parte" if any(a <= p[1] and p[0] <= b for a, b in uniti) else "no"


def quale_colonna(quando, pagine: dict[str, list[str]]) -> str:
    """«Alta stagione: luglio e agosto»: a inizio luglio vale quella colonna."""
    nomi: set[str] = set()
    for righe in list(pagine.values())[:3]:
        con_le_colonne(righe, nomi)
    testo = " \n ".join(dict.fromkeys(r for righe in list(pagine.values())[:3] for r in righe))[:20_000]
    piano, dette = liscio(testo), {}
    for n in nomi:
        if len(tr := _tratti(n)) and _dentro(quando, tr):
            dette[n] = (tr, "")
        elif m := re.search(rf"(?<!\w){re.escape(liscio(n))}\s?[:(=–-]\s?([^.;|)\n]{{3,140}})", piano):
            dette[n] = (_tratti(m[1]) if not _ALTRI.search(m[1]) else None, " ".join(m[0].split()))
    if not dette:
        return ""
    buone = [n for n, (tr, _) in dette.items() if tr and _dentro(quando, tr) == "si"]
    altre = [n for n, (tr, _) in dette.items() if tr is None]
    if not buone and len(altre) == 1 and all(tr is None or tr and _dentro(quando, tr) == "no" for tr, _ in dette.values()):
        buone = altre
    if len(buone) != 1:
        return ""
    perche = dette[buone[0]][1]
    return f"Per {quando[2]} vale la colonna «{buone[0]}»" + (f" (nella pagina: «{perche}»)" if perche else "") + "."


def _apertura(righe: list[str]) -> str:
    for r in righe:
        c = _celle(r)
        if _APERTURA.match(liscio(c[0])) and (_tratti(r) or _SEMPRE.search(liscio(r).replace("’", "'")) or _CHIUSO.search(liscio(r))) and not re.search(r"[€$£]", r):
            return " ".join(c[1:]) or r
    return next((r for r in righe if _CHIUSO.search(liscio(r)) and len(r) < 200), "")


# ---- chi e' del gruppo

def _frasi(chiesto: str, pagine: dict) -> list[str]:
    """I nomi propri della richiesta che possono dire quali schede servono: non i nomi delle schede stesse."""
    fuori, nomi = [], {liscio(n) for n in pagine}
    for m in _NOME_PROPRIO.finditer(chiesto[:6000]):
        f = m[0].strip(" '’-")
        if m.start() == 0 or chiesto[:m.start()].rstrip(" «\"'(").endswith((".", "!", "?", ":", "\n")):   # la prima parola della frase ha la maiuscola comunque
            f = f.partition(" ")[2]
            f = f if re.match(r"[A-ZÀ-Þ]", f) else ""
        if len(f) >= 3 and liscio(f) not in nomi and liscio(f) not in _MESE and f.lower() not in _NON_UN_GRUPPO and f not in fuori:
            fuori.append(f)
    return fuori[:12]


def _chi_lo_dice(frase: str, pagine: dict[str, list[str]]) -> tuple[list[str], bool]:
    """(le schede con scritto proprio quel nome, e' una loro casella). Se in qualcuna sta in cima a una riga o in una casella, contano solo quelle: «dalla Val Serena ci si arriva in un'ora» ne parla,
    ma non e' li'."""
    f = re.escape(liscio(frase))
    in_testa, in_mezzo = [], []
    for nome, righe in pagine.items():
        piane = [liscio(r) for r in righe]
        if any(re.search(rf"(?:^|\| ?|— ?|: ?){f}(?!\w)", r) for r in piane):
            in_testa.append(nome)
        elif any(re.search(rf"(?<!\w){f}(?!\w)", r) for r in piane):
            in_mezzo.append(nome)
    return in_testa or in_mezzo, len(in_testa) >= 2


def aggiungi(stato: dict, chiesto, pagine: dict[str, list[str]]) -> str:
    """La nota sotto alle schede appena lette. "" = non c'e' niente di sicuro da dire."""
    chiesto = str(chiesto or "")
    if len(pagine) < 3:
        return ""
    righe, si, no, sicuro = [], None, {}, True
    comuni = set.intersection(*(set(r) for r in pagine.values()))
    for f in _frasi(chiesto, pagine):
        if any(re.search(rf"(?<!\w){re.escape(liscio(f))}(?!\w)", liscio(r)) for r in comuni):
            continue
        dicono, casella = _chi_lo_dice(f, pagine)
        if not 0 < len(dicono) < len(pagine) or si is not None and not set(dicono) & set(si):
            continue
        righe.append(f"Con scritto proprio «{f}» ce ne sono {len(dicono)} su {len(pagine)}: {', '.join(dicono)}. Gli altri no.")
        si = [n for n in pagine if n in dicono and (si is None or n in si)]
        no |= {n: f"non e' di «{f}»" for n in pagine if n not in dicono}
        sicuro = sicuro and casella
    if quando := periodo(chiesto):
        if colonna := quale_colonna(quando, pagine):
            righe.append(colonna)
        aperture = {n: a for n, r in pagine.items() if (a := _apertura(r))}
        if len(aperture) * 2 >= len(pagine):
            come = {n: "no" if _CHIUSO.search(liscio(a)) and not _tratti(a) else _dentro(quando, _tratti(a)) for n, a in aperture.items()}
            fuori = {n: aperture[n] for n, c in come.items() if c != "si"}
            guardo = [n for n in fuori if si is None or n in si]
            if guardo:
                righe.append(f"Per {quando[2]} NON sono aperti, o solo in parte: " + "; ".join(f"{n} («{fuori[n][:80]}»)" for n in guardo[:12]) + ".")
            elif len(aperture) == len(pagine):
                righe.append(f"Per {quando[2]} sono tutti aperti" + ("" if si is None else ", quelli che servono") + ".")
            if _VUOLE_APERTI.search(liscio(chiesto)):
                no |= {n: f"per {quando[2]} non e' aperto («{a[:60]}»)" for n, a in fuori.items() if come[n] == "no" and n not in no}
                si = [n for n in (si if si is not None else pagine) if come.get(n, "si") != "no"]
    if si is not None and 0 < len(si) < len(pagine):
        if len(righe) > 1 and any(n in no and "aperto" in no[n] for n in pagine):
            righe.append(f"Mettendo insieme: {', '.join(si)}.")
        if sicuro:   # un nome detto per caso («abito a Sabaudia») si racconta, ma non decide che cosa va nel file
            stato["gruppo_letto"] = {"si": si, "no": no}
    return "\n\nGIA' GUARDATO DALL'APP, scheda per scheda:\n" + "\n".join(f"- {r}" for r in righe) if righe else ""


# ---- quello che scrive e che risponde

def _corti(nomi) -> dict[str, str]:
    """I nomi senza la parola che hanno tutti: «Rifugio Corno Storto» -> «corno storto»."""
    pezzi = {n: liscio(n).split() for n in nomi}
    comuni = set.intersection(*map(set, pezzi.values())) if len(pezzi) > 1 else set()
    return {n: " ".join(p for p in pp if p not in comuni) or " ".join(pp) for n, pp in pezzi.items()}


_SCARTATO = re.compile(r"\b(?:esclus\w+|escludo|lasciat\w+ fuori|non|tranne|chius\w+|fuori|scartat\w+|except|excluded?|not|closed|ohne|nicht|geschlossen|sauf|pas|ferme\w*|salvo|cerrad\w+|fechad\w+|nao)\b")


def _sbagliati(stato: dict, righe: list[str], chiesto: str) -> str:
    g = stato.get("gruppo_letto") or {}
    if not g or len(g["si"]) + len(g["no"]) < 3 or _UNO_SOLO.search(liscio(chiesto)):
        return ""
    corti = _corti([*g["si"], *g["no"]])
    voci = [liscio(r) for r in righe if r.strip() and not _SCARTATO.search(liscio(r))]
    c_e = {n for n, c in corti.items() if any(re.search(rf"(?<!\w){re.escape(c)}(?!\w)", v) for v in voci)}
    if len(c_e) < 2 or not c_e & set(g["si"]):
        return ""
    di_troppo, mancano = [n for n in c_e if n in g["no"]], [n for n in g["si"] if n not in c_e]
    pezzi = ([f"non c'entrano {'; '.join(f'«{n}» ({g['no'][n]})' for n in di_troppo[:6])}"] if di_troppo else []) + ([f"manca{'no' if len(mancano) > 1 else ''} {', '.join(f'«{n}»' for n in mancano[:8])}"] if mancano else [])
    return "; ".join(pezzi) and f"nell'elenco {'; '.join(pezzi)}. Quelli giusti, letti scheda per scheda, sono: {', '.join(g['si'])}"


def nel_file(stato: dict, argomenti: dict, chiesto: str) -> str:
    """Prima di scrivere l'elenco in un file. Una volta sola."""
    if stato.get("gruppo_detto") or not stato.get("gruppo_letto"):
        return ""
    corpo = [argomenti.get(k) for k in ("fogli", "tabella", "sezioni", "righe", "contenuto", "testo") if argomenti.get(k)]
    if not (cosa := _sbagliati(stato, di_chi_e._a_righe(corpo), chiesto)):
        return ""
    stato["gruppo_detto"] = True
    return f"NON SCRITTO: {cosa}. Rifai la chiamata con quelli. Se invece l'utente li vuole anche gli altri, ripetila uguale."


def nella_risposta(stato: dict, risposta: str, chiesto: str) -> str:
    voci = [r for r in str(risposta or "").splitlines() if re.match(r"\s*(?:[-•*|]|\d{1,2}[.)])", r)]
    cosa = _sbagliati(stato, voci, chiesto)
    return f"{cosa[0].upper()}{cosa[1:]}. Correggi la risposta e, se l'hai gia' scritto, anche il file." if cosa else ""
