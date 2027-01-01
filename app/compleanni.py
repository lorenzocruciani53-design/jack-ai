"""«Mi dici chi compie gli anni a febbraio 2027, che giorno, e quanti ne fa?» (1/1/2027).

Provando Jack con un'AI vera: diciannove soci in un foglio, una data scritta «12.2.1961» e le altre come date di Excel. Ne ha trovati quattro su cinque, e non ha detto niente. Scorrere una colonna di date e fare le
sottrazioni e' un lavoro da programma: qui si leggono le date comunque siano scritte, si trova chi cade nel periodo chiesto, e si contano gli anni.
- nota():  sotto alla lettura del foglio o dell'elenco: chi, che giorno, quanti anni (o l'eta' di oggi, se ha chiesto quella);
- manca(): sta per rispondere, e uno di quelli non c'e': glielo si dice una volta;
- dillo(): non c'e' nemmeno dopo: lo aggiunge l'app.
Le date che non si leggono si dicono, non si saltano. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import datetime
import re

from .quale_riga import liscio

_MESI = {n: i for nomi in ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "january february march april may june july august september october november december")
         for i, n in enumerate(nomi.split(), 1)}
_CORTI = {n: i for nomi in ("gen feb mar apr mag giu lug ago set ott nov dic", "jan feb mar apr may jun jul aug sep oct nov dec") for i, n in enumerate(nomi.split(), 1)} | {"sett": 9, "sept": 9}
_BELLI = tuple(_MESI)[:12]
_SETTIMANA = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_COMPIE = re.compile(r"\bcompleann\w*|\b(?:compi\w{1,5}|fa|fanno|faranno|festeggi\w*)\s(?:gli |i |suoi |\d{1,3} )?ann[io]\b|\bnat[oaie]\s(?:a|ad|in|nel(?: mese)?(?: di)?|di|il|questo|oggi|domani|dal|fra|tra)\b|\bbirthdays?\b|\bborn (?:in|on)\b|\bauguri (?:di|per il) (?:buon )?compleanno\b")
_ETA = re.compile(r"\bquanti anni (?:ha|hanno|abbia\w*|compi\w*|fa|fanno|ne)\b|\bl'eta\b|\beta (?:di|media|dei|delle|degli)\b|\bche eta\b|\bm(?:aggiorenn|inorenn)\w*|\bpiu (?:vecchi|giovan|anzian)\w\b|\bhow old\b|\b(?:old|young)est\b|\b(?:under|over) \d{2}\b")
_NASCITA = re.compile(r"nascit|\bnat[oaie]\b|complean|\bbirth|\bborn\b|\bd\.? ?o\.? ?b\b")
_NOME, _COGNOME = re.compile(r"\b(?:nome|name|first name|nominativo|soci[oa]?|chi|bambin[oaie]|alunn[oaie]|client[ei]|persona)\b"), re.compile(r"\b(?:cognome|surname|last name)\b")
_PER_ESTESO = re.compile(r"(?<!\d)(\d{1,2})\s?[°º]?\s(?:di\s|of\s)?([a-z]{3,10})\.?\s(?:del\s)?((?:19|20)\d\d)?(?!\d)")
_CIFRE = re.compile(r"(?<![\d./-])(\d{1,2})\s?[./\-]\s?(\d{1,2})(?:\s?[./\-]\s?(\d{4}|\d{2}))?(?![\d./-])")
_ISO = re.compile(r"(?<!\d)((?:19|20)\d\d)-(\d{2})-(\d{2})(?!\d)")


def _data(testo: str, oggi: datetime.date) -> tuple[int | None, int, int] | None:
    """(anno o None, mese, giorno), comunque sia scritta. Un anno di due cifre e' quello che e' gia' passato."""
    t = liscio(testo).strip()
    if m := _ISO.search(t):
        a, mese, g = int(m[1]), int(m[2]), int(m[3])
    elif m := _PER_ESTESO.search(f"{t} "):
        g, mese, a = int(m[1]), _MESI.get(m[2]) or _CORTI.get(m[2]) or 0, int(m[3]) if m[3] else None
    elif m := _CIFRE.search(t):
        g, mese, a = int(m[1]), int(m[2]), int(m[3]) if m[3] else None
        if a is not None and a < 100:
            a += 2000 if a <= oggi.year % 100 else 1900
    else:
        return None
    try:
        datetime.date(a or 2000, mese, g)
    except ValueError:
        return None
    return a, mese, g


def persone(testo: str, oggi: datetime.date) -> tuple[list[tuple[str, tuple]], list[tuple[str, str]]]:
    """([(chi, la data)], [(chi, com'e' scritta la data che non si legge)]) dalle tabelle con una colonna delle nascite. Le righe di una tabella sono «a | b | c» (ufficio.py)."""
    chi_quando, oscure, colonne = [], [], None
    for riga in str(testo or "").splitlines()[:5000]:
        if " | " not in riga:
            if not riga.strip() or riga.lstrip().startswith("["):   # un altro foglio
                colonne = None
            continue
        campi = [c.strip() for c in riga.split(" | ")]
        piani = [liscio(c) for c in campi]
        nascita = [i for i, c in enumerate(piani) if len(c) < 40 and _NASCITA.search(c) and not re.search(r"\b(?:luogo|comune|citta|provincia|place)\b|\d{4}", c)]
        if nascita and not _data(campi[nascita[0]], oggi):
            nome, cognome = next((i for i, c in enumerate(piani) if _NOME.search(c) and not _COGNOME.search(c)), None), next((i for i, c in enumerate(piani) if _COGNOME.search(c)), None)
            insieme = nome is None and cognome is None
            colonne = (nascita[0], [i for i in (nome, cognome) if i is not None] if not insieme else [0 if nascita[0] else 1], len(campi))
            continue
        if not colonne or len(campi) <= max(colonne[0], *colonne[1]):
            continue
        chi = " ".join(x for i in colonne[1] if (x := campi[i]) and x != "(vuota)")
        quando = campi[colonne[0]]
        if not re.search(r"[^\W\d_]{2}", chi) or re.match(r"(?i)\s*(?:tot|media|somma)", chi):
            continue
        if d := _data(quando, oggi):
            chi_quando.append((chi, d))
        elif re.search(r"\w", quando) or quando in ("", "(vuota)"):
            oscure.append((chi, "" if quando == "(vuota)" else quando))
    return chi_quando, oscure


def _giorni_di(chiesto: str, oggi: datetime.date) -> tuple[datetime.date, datetime.date, str] | None:
    """Da quando a quando, e come si dice. None = non ha detto un periodo."""
    t = liscio(chiesto)
    fine_mese = lambda a, m: (datetime.date(a + m // 12, m % 12 + 1, 1) - datetime.timedelta(1))  # noqa: E731
    lunedi = oggi - datetime.timedelta(oggi.weekday())
    if m := re.search(r"\b(?:prossim[io]|in|nei|entro|fra|tra|next)\s(?:i\s)?(?:prossimi\s)?(\d{1,3}|dieci|quindici|venti|trenta)\s(?:giorni|days)\b", t):
        n = {"dieci": 10, "quindici": 15, "venti": 20, "trenta": 30}.get(m[1]) or int(m[1])
        return oggi, oggi + datetime.timedelta(min(n, 366)), f"da oggi al {_bello(oggi + datetime.timedelta(min(n, 366)))}"
    nomi = "|".join(_MESI)
    if detti := [m for m in re.finditer(rf"\b(?P<m>{nomi})\b(?:\s(?:del\s)?(?P<a>20\d\d))?", t) if not re.search(r"\d[°º]?\s(?:di\s)?$|\bfino a\s$", t[max(0, m.start() - 12):m.start()])]:
        mese = _MESI[detti[0]["m"]]
        anno = next((int(m["a"]) for m in detti if m["a"]), 0) or (int(x[0]) if (x := re.search(r"\b20[2-4]\d\b", t)) else oggi.year + (mese < oggi.month))
        ultimo = detti[-1] if len(detti) == 2 and re.search(rf"\b(?:e|a|and|to)\s{detti[-1]['m']}\b", t) else detti[0]
        a_mese = _MESI[ultimo["m"]]
        if a_mese != mese and a_mese - mese not in range(1, 12) or len(detti) > 2:
            return None
        return datetime.date(anno, mese, 1), fine_mese(anno, a_mese), f"{'ad' if _BELLI[mese - 1][0] == 'a' else 'a'} {_BELLI[mese - 1]}" + (f" e {_BELLI[a_mese - 1]}" if a_mese == mese + 1 else f", fino a {_BELLI[a_mese - 1]}" if a_mese != mese else "") + f" {anno}"
    if re.search(r"\b(?:questo mese|nel mese|this month)\b", t):
        return oggi.replace(day=1), fine_mese(oggi.year, oggi.month), f"a {_BELLI[oggi.month - 1]} {oggi.year}"
    if re.search(r"\b(?:mese prossimo|prossimo mese|next month)\b", t):
        primo = fine_mese(oggi.year, oggi.month) + datetime.timedelta(1)
        return primo, fine_mese(primo.year, primo.month), f"a {_BELLI[primo.month - 1]} {primo.year}"
    if re.search(r"\b(?:settimana prossima|prossima settimana|next week)\b", t):
        return lunedi + datetime.timedelta(7), lunedi + datetime.timedelta(13), "la settimana prossima"
    if re.search(r"\b(?:questa settimana|in settimana|this week)\b", t):
        return lunedi, lunedi + datetime.timedelta(6), "questa settimana"
    if re.search(r"\b(?:oggi|today)\b", t):
        return oggi, oggi, "oggi"
    if re.search(r"\b(?:domani|tomorrow)\b", t):
        return oggi + datetime.timedelta(1), oggi + datetime.timedelta(1), "domani"
    return None


def _bello(d: datetime.date) -> str:
    return f"{d.day} {_BELLI[d.month - 1]}"


def nel_periodo(gente: list, da: datetime.date, a: datetime.date) -> list[dict]:
    """Chi compie gli anni fra quei due giorni, in fila: [{chi, giorno, mese, quando, anni}]. Chi e' nato il 29 febbraio c'e' anche quando l'anno non ce l'ha."""
    fuori = []
    for chi, (anno, mese, giorno) in gente:
        for y in range(da.year, a.year + 1):
            try:
                quando = datetime.date(y, mese, giorno)
            except ValueError:
                quando = datetime.date(y, 2, 28)
            if da <= quando <= a and (anno is None or y > anno):
                fuori.append({"chi": chi, "giorno": giorno, "mese": mese, "quando": quando, "anni": y - anno if anno else None})
    return sorted(fuori, key=lambda x: (x["quando"], x["giorno"], x["chi"]))


def _eta(d: tuple, oggi: datetime.date) -> int | None:
    return oggi.year - d[0] - ((oggi.month, oggi.day) < (d[1], d[2])) if d[0] else None


def nota(stato: dict, chiesto, testi: dict[str, str], oggi: datetime.date | None = None) -> str:
    """Chi compie gli anni nel periodo chiesto, o quanti anni hanno oggi. "" = non l'ha chiesto, o non c'e' una colonna delle nascite."""
    t, oggi = liscio(str(chiesto or "")[:4000]), oggi or datetime.date.today()
    if not testi or not (_COMPIE.search(t) or _ETA.search(t)):
        return ""
    gente, oscure = [], []
    for testo in testi.values():
        sua, no = persone(testo, oggi)
        gente, oscure = gente + sua, oscure + no
    gente = list(dict.fromkeys(gente))
    if len(gente) < 2:
        return ""
    periodo = _giorni_di(t, oggi) if _COMPIE.search(t) else None
    resta = (" Di questi la data non si legge, e vanno detti a parte: " + "; ".join(f"{c} («{q[:30]}»)" if q else f"{c} (manca)" for c, q in oscure[:12]) + ".") if oscure else ""
    if periodo:
        da, a, come = periodo
        loro = nel_periodo(gente, da, a)
        stato["compleanni"] = {"chi": loro, "anni": bool(re.search(r"\bquant[io]\b|\beta\b|\bhow old\b", t))}
        righe = [f"- {x['giorno']} {_BELLI[x['mese'] - 1]} ({_SETTIMANA[x['quando'].weekday()]}{'' if x['giorno'] == x['quando'].day else f', il 29 nel {x["quando"].year} non c’e’'}): {x['chi']}" + (f", ne compie {x['anni']}" if x["anni"] else ", l'anno di nascita non c'e'") for x in loro[:80]]
        return (f"\n\n(Dall'app, non dall'utente: chi compie gli anni {come}, contato su tutte le {len(gente)} date del documento, comunque siano scritte: {len(loro) or 'nessuno'}.\n" + "\n".join(righe)
                + ("\nSono tutti, gia' in ordine di giorno: di' questi, e non ricontarli a mente." if loro else " Dillo cosi'.") + resta + ")")
    if not _ETA.search(t):
        return ""
    anni = [(c, _eta(d, oggi), d) for c, d in gente if d[0]]
    detti = [x for x in anni if set(re.findall(r"[^\W\d_]{3,}", liscio(x[0]))) & set(re.findall(r"[^\W\d_]{3,}", t))]
    if not anni or len(detti or anni) > 60:
        return ""
    return (f"\n\n(Dall'app, non dall'utente: gli anni che hanno oggi, {_bello(oggi)} {oggi.year}, contati dalla data di nascita:\n"
            + "\n".join(f"- {c}: {n}" + (f" (ne compie {n + 1} il {d[2]} {_BELLI[d[1] - 1]})" if (d[1], d[2]) > (oggi.month, oggi.day) else "") for c, n, d in sorted(detti or anni, key=lambda x: x[2])) + "\nSono dal piu' vecchio al piu' giovane. Non rifare questi conti a mente." + resta + ")")


def _c_e(chi: str, risposta: str) -> bool:
    parole = re.findall(r"[^\W\d_]{2,}", liscio(chi))
    return any(all(re.search(rf"\b{p}\b", riga) for p in parole) for riga in risposta.split("\n"))


def _fuori(stato: dict, risposta) -> list[dict]:
    """Chi doveva esserci e non c'e'. [] = ci sono tutti, o la risposta parla d'altro (un documento gia' fatto, una domanda)."""
    loro, detta = (stato.get("compleanni") or {}).get("chi") or [], liscio(str(risposta or "")[:20_000])
    dentro = [x for x in loro if _c_e(x["chi"], detta)]
    if dentro and len(dentro) < len(loro) and (scritto := liscio("\n".join("\n".join([str(f.get("testo") or ""), *(" ".join(map(str, r)) for r in f.get("righe") or ())]) for f in stato.get("scritti_davvero") or ())[:200_000])):   # l'elenco intero sta nel file che ha fatto: nella risposta basta un esempio
        dentro += [x for x in loro if x not in dentro and _c_e(x["chi"], scritto)]
    return [x for x in loro if x not in dentro] if dentro and len(dentro) < len(loro) else []


def _in_parole(fuori: list[dict]) -> str:
    return ", ".join(f"{x['chi']} il {x['giorno']} {_BELLI[x['mese'] - 1]}" + (f" ({x['anni']})" if x["anni"] else "") for x in fuori[:12])


def manca(stato: dict, risposta) -> str:
    """Detto a Jack, una volta sola."""
    if stato.get("compleanni_detti") or not (fuori := _fuori(stato, risposta)):
        return ""
    stato["compleanni_detti"] = True
    return f"Nella risposta manca chi compie gli anni in quei giorni: {_in_parole(fuori)}. Riscrivila con tutti, in ordine di giorno: l'elenco contato dall'app sta sotto alla lettura del documento."


def dillo(stato: dict, risposta: str) -> str:
    fuori = _fuori(stato, risposta) if stato.get("compleanni_detti") else []
    return f"{risposta.rstrip()}\n\nAttenzione: compie gli anni in quei giorni anche {_in_parole(fuori)}." if fuori else risposta
