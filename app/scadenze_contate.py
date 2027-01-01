"""«Garanzia di legge fino al 10 gennaio 2026, piu' altri 3 anni, quindi valida fino al 10 gennaio 2027» (1/1/2027).

Provando Jack con un'AI vera: le carte le aveva lette bene tutte e sei, e poi ha sbagliato a sommare gli anni. Chi si fida butta via due anni di garanzia. Qui si rifa' il conto che la risposta stessa racconta: una data, quanto dura, e fino a quando.
Si guarda solo quello che sta nella stessa frase; se la data d'arrivo non torna con nessuna delle durate dette, lo si dice una volta. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import itertools
import re

_MESI = {m: k // 2 + 1 for k, m in enumerate("gennaio january febbraio february marzo march aprile april maggio may giugno june luglio july agosto august settembre september ottobre october novembre november dicembre december".split())}
_DATA = re.compile(r"(?<![\d/.-])(?:(?P<g>\d{1,2})\s?[°º]?\s(?P<m>" + "|".join(_MESI) + r")\s(?P<a>\d{4})|(?P<g2>\d{1,2})[/.-](?P<m2>\d{1,2})[/.-](?P<a2>\d{4})|(?P<a3>\d{4})-(?P<m3>\d\d)-(?P<g3>\d\d))(?!\d)", re.I)
_PAROLE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "dodici": 12, "quindici": 15, "diciotto": 18, "venti": 20, "ventiquattro": 24, "trenta": 30}
_DURA = re.compile(r"(?<![\w/.,-])(?P<n>\d{1,3}|" + "|".join(sorted(_PAROLE, key=len, reverse=True)) + r")\s(?P<u>ann[oi]|mes[ei]|settiman[ae]|giorn[oi])\b(?!\s(?:fa|prima|dopo la|lavorativ\w*|di tempo|entro|per\s\w+(?:are|ere|ire|rre|arl\w|erl\w|irl\w))\b)", re.I)
_ALTRI = re.compile(r"(?:\b(?:altr[ie]|ulterior[ie]|ancora|aggiuntiv[ie]|(?:in\s)?pi[uù])\s(?:di\s)?(?:altr[ie]\s)?|\+\s?)\Z", re.I)
_FINO = re.compile(r"(?:\b[fs]ino\s(?:al|a)\s?(?:l['’])?|\bscad\w{1,5}\s(?:(?:sempre|quindi|cos[iì]|poi|dunque)\s)?(?:il\s|l['’])|\bscadenza\s?(?::|(?:è|e')\s(?:il\b|l['’]))\s?|\b(?:termina|finisce)\s(?:(?:quindi|dunque|poi)\s)?(?:il\s|l['’]))\s?(?:\w{4,9}ì\s|domenica\s|sabato\s)?\Z", re.I)


# Qui la data d'arrivo viene da altro: la prova, le rate, il compleanno, la fine del mese, i quattro anni piu' quattro (ricontrollo dell'1/1/2027: 24 risposte giuste su 62 fermate)
_ALTRO_MOTIVO = re.compile(r"\b(?:prova|in \d+ ann[oi] (?:l['’]|ha|hanno|si|è)|preavviso|ogni|manca(?:no)?|restano|già|gia'|nat[oa]|età|compleanno|rat[ae]|fine mese|di lavoro|lavorativ\w+|disdetta|recesso|rinnov\w+|confezione|circa|almeno|al massimo)\b|(?:\+|\bpi[uù]'?)\s?(?:\d{1,2}|quattro|tre|due|uno)\b(?!\s(?:ann|mes))", re.I)


def _di_un_giro(giusta: datetime.date, detta: datetime.date, unita: set[str]) -> bool:
    """L'errore di chi somma male: anni interi, o mesi interi se si contano mesi. «Dura 10 anni, scade il giorno del compleanno» non lo e'."""
    quanti = abs((detta - giusta).days)
    if unita & {"set", "gio"}:   # «due settimane» di ferie finiscono il venerdi'
        return (3 if "set" in unita else 2) < quanti <= 10 or _di_un_giro(giusta, detta, {"mes"})
    prima, dopo = sorted((giusta, detta))
    mesi = range(1, 25) if "mes" in unita else range(12, 12 * 41, 12)
    return any((d := piu(prima, k, "mes")) and abs((d - dopo).days) <= 2 for k in mesi)


def _data(m: re.Match) -> datetime.date | None:
    try:
        return datetime.date(int(m["a"] or m["a2"] or m["a3"]), _MESI[m["m"].lower()] if m["m"] else int(m["m2"] or m["m3"]), int(m["g"] or m["g2"] or m["g3"]))
    except ValueError:
        return None


def piu(d: datetime.date, quanto: int, che: str) -> datetime.date | None:
    """11/01/2024 piu' 3 anni; il 31 gennaio piu' un mese e' l'ultimo di febbraio."""
    che = che.lower()[:3]
    try:
        if che in ("set", "gio"):
            return d + datetime.timedelta(days=quanto * (7 if che == "set" else 1))
        mesi = d.month - 1 + quanto * (12 if che == "ann" else 1)
        anno, mese = d.year + mesi // 12, mesi % 12 + 1
        for g in range(d.day, 27, -1):
            try:
                return datetime.date(anno, mese, g)
            except ValueError:
                continue
        return datetime.date(anno, mese, min(d.day, 28))
    except (ValueError, OverflowError):
        return None


def _bella(d: datetime.date) -> str:
    return f"{d.day} {[m for m in _MESI][(d.month - 1) * 2]} {d.year}"


def storte(risposta) -> list[tuple[str, str, str]]:
    """[(da che giorno, quanto, la data detta)] con in fondo quella giusta."""
    fuori = []
    for frase in re.split(r"(?<=[^\d])[.!?](?=\s|$)|[;\n]", " ".join(re.sub(r"[*_`]", "", str(risposta or "")[:30_000]).split(" ")))[:2000]:
        if len(frase) > 900 or not _DURA.search(frase) or re.search(rf"\b(?:altr[ie]|ulterior[ie])\s(?:\d{{1,3}}|{'|'.join(_PAROLE)})\b(?!\s(?:ann|mes|settiman|giorn))", frase, re.I):   # «due anni più altri tre»
            continue
        if _ALTRO_MOTIVO.search(frase):
            continue
        date = [(m, d) for m in _DATA.finditer(frase) if (d := _data(m))]
        dure = [(m, int(m["n"]) if m["n"].isdigit() else _PAROLE[m["n"].lower()], m["u"]) for m in _DURA.finditer(frase)][:6]
        for i, (m, fine) in enumerate(date):
            if not i or not _FINO.search(frase[max(0, m.start() - 40):m.start()]):
                continue
            # l'ultima data «fino al» prima di questa: in mezzo ce ne puo' essere un'altra («attivata il 2 febbraio 2024»)
            prima = next((x for x in reversed(date[:i]) if _FINO.search(frase[max(0, x[0].start() - 40):x[0].start()])), date[i - 1])
            in_mezzo = [x for x in dure if prima[0].end() <= x[0].start() and x[0].end() <= m.start()]
            altri = [x for x in in_mezzo if _ALTRI.search(frase[max(0, x[0].start() - 24):x[0].start()])]
            if len(altri) == 1 and len(in_mezzo) == 1 and _FINO.search(frase[max(0, prima[0].start() - 40):prima[0].start()]) and altri[0][0].start() > prima[0].end():   # «fino al 10 gennaio 2026, piu' altri 3 anni: fino al …»
                basi, somme = [prima[1]], [altri]
            elif i == 1 and not altri and (sue := [x for x in dure if x[0].end() <= m.start()]):   # una data sola prima: «consegnato l'11 gennaio 2024, due anni: fino al …»
                basi, somme = [prima[1]], [list(c) for n in range(1, len(sue) + 1) for c in itertools.combinations(sue, n)]
            else:
                continue
            arrivi = []
            for s in somme:
                d = basi[0]
                for _m, n, u in s:
                    d = d and piu(d, n, u)
                if d:
                    arrivi.append((d, s))
            if arrivi and all(abs((d - fine).days) > 2 for d, _s in arrivi) and any(_di_un_giro(d, fine, {x[2].lower()[:3] for x in s}) for d, s in arrivi):
                d, s = arrivi[-1]
                fuori.append((_bella(basi[0]), " e ".join(x[0][0] for x in s), m[0], _bella(d)))
    return fuori


def manca(stato: dict, risposta) -> str:
    """Una data che non torna con quello che la risposta stessa racconta. Una volta sola."""
    if stato.get("scadenze_contate") or not (no := storte(risposta)):
        return ""
    stato["scadenze_contate"] = True
    return "; ".join(f"dici «{detta}», ma dal {da} piu' {quanto} si arriva al {giusta}" for da, quanto, detta, giusta in no[:4]) + ". Rifai il conto delle date, guarda da che giorno parte ognuna, e rispondi di nuovo per intero con la data giusta. Se invece la data che hai scritto e' giusta per un altro motivo, che sta scritto nelle carte, lasciala e di' qual e'"
