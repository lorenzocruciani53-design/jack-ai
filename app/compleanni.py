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
_COMPIE = re.compile(r"\bcompleann\w*|\b(?:compi\w{1,5}|fa|fanno|faranno|festeggi\w*)\s(?:gli |i |suoi |\d{1,3} )?ann[io]\b|\bnat[oaie]\s(?:a|ad|in|nel(?: mese)?(?: di)?|negli anni|di|questo|oggi|domani|dal|dopo|prima|fra|tra)\b|\bbirthdays?\b|\bborn (?:in|on)\b|\bauguri (?:di|per il) (?:buon )?compleanno\b")
_ETA = re.compile(r"\bquanti anni (?:ha|hanno|abbia\w*|compi\w*|fa|fanno|ne)\b|\bl'eta\b|\beta (?:di|media|dei|delle|degli)\b|\bche eta\b|\bm(?:aggiorenn|inorenn)\w*|\bpiu (?:vecchi|giovan|anzian)\w\b|\bhow old\b|\b(?:old|young)est\b|\b(?:under|over) \d{2}\b")
_CHI = re.compile(r"\b(?:chi|quali|quando|quant[io]|elenc\w+|lista|list|calendario|scadenzario|prossim[oi]|primo|ordine|who|when|next)\b")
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


def _giorni_di(chiesto: str, oggi: datetime.date) -> tuple[list[tuple[datetime.date, datetime.date]], str] | None:
    """I giorni da guardare, e come si dicono. None = non ha detto un periodo che si capisce."""
    t = liscio(chiesto)
    fine_mese = lambda a, m: (datetime.date(a + m // 12, m % 12 + 1, 1) - datetime.timedelta(1))  # noqa: E731
    lunedi, passato = oggi - datetime.timedelta(oggi.weekday()), bool(re.search(r"\b(?:ha|hanno|aveva|avevano) (?:gia )?(?:compiuto|fatto)\b|\bcompiv\w+|\b(?:scors|passat)[oaie]\b|\blast\b", t))
    if m := re.search(r"\b(?:prossim[io]|in|nei|entro|fra|tra|next)\s(?:i\s)?(?:prossimi\s)?(\d{1,3}|dieci|quindici|venti|trenta)\s(?:giorni|days)\b", t):
        fino = oggi + datetime.timedelta(min({"dieci": 10, "quindici": 15, "venti": 20, "trenta": 30}.get(m[1]) or int(m[1]), 366))
        return [(oggi, fino)], f"da oggi al {_bello(fino)}"
    nomi, detto = "|".join(_MESI), re.search(r"\b20[2-4]\d\b", t)
    if m := re.search(rf"\b(?:dal|from)\s(\d{{1,2}})(?:\s({nomi}))?\s(?:al|to)\s(\d{{1,2}})\s({nomi})\b", t):   # «dal 1 al 15 febbraio»
        m1, m2 = _MESI[m[2] or m[4]], _MESI[m[4]]
        anno = int(detto[0]) if detto else oggi.year + (not passato and m2 < oggi.month) - (passato and m1 > oggi.month)
        try:
            da, a = datetime.date(anno, m1, int(m[1])), datetime.date(anno + (m2 < m1), m2, int(m[3]))
        except ValueError:
            return None
        return ([(da, a)], f"dal {_bello(da)} al {_bello(a)} {a.year}") if da <= a else None
    mesi = [m for m in re.finditer(rf"\b(?:{nomi})\b", t) if not re.search(r"\d[°º]?\s(?:di\s)?$", t[max(0, m.start() - 12):m.start()])]
    if mesi and len(mesi) <= 4:
        quali = list(dict.fromkeys(_MESI[m[0]] for m in mesi))
        if len(quali) == 2 and re.search(rf"\b(?:da|from|between|tra|fra)\s{mesi[0][0]}\s(?:a|ad|e|to|and|fino a)\s{mesi[1][0]}\b", t) and quali[0] < quali[1]:
            quali = list(range(quali[0], quali[1] + 1))
        elif re.search(rf"\b(?:prima di|dopo|entro|fino a|before|after|until)\s{mesi[0][0]}\b", t):
            return None
        anno = lambda m: int(detto[0]) if detto else oggi.year - (m >= oggi.month) if passato else oggi.year + (m < oggi.month)  # noqa: E731
        giorni = sorted((datetime.date(anno(m), m, 1), fine_mese(anno(m), m)) for m in quali)
        parole = [f"{_BELLI[x.month - 1]}{'' if k + 1 < len(giorni) and giorni[k + 1][0].year == x.year else f' {x.year}'}" for k, (x, _y) in enumerate(giorni)]
        return giorni, ("ad " if parole[0][0] == "a" else "a ") + (f"{', '.join(parole[:-1])} e {parole[-1]}" if len(parole) > 1 else parole[0])
    if re.search(r"\b(?:questo mese|nel mese|this month)\b", t):
        return [(oggi.replace(day=1), fine_mese(oggi.year, oggi.month))], f"a {_BELLI[oggi.month - 1]} {oggi.year}"
    if re.search(r"\b(?:mese prossimo|prossimo mese|next month)\b", t):
        primo = fine_mese(oggi.year, oggi.month) + datetime.timedelta(1)
        return [(primo, fine_mese(primo.year, primo.month))], f"a {_BELLI[primo.month - 1]} {primo.year}"
    if re.search(r"\b(?:settimana prossima|prossima settimana|next week)\b", t):
        return [(lunedi + datetime.timedelta(7), lunedi + datetime.timedelta(13))], "la settimana prossima"
    if re.search(r"\b(?:questa settimana|in settimana|this week)\b", t):
        return [(lunedi, lunedi + datetime.timedelta(6))], "questa settimana"
    if re.search(r"\b(?:oggi|today)\b", t):
        return [(oggi, oggi)], "oggi"
    if re.search(r"\b(?:domani|tomorrow)\b", t):
        return [(oggi + datetime.timedelta(1), oggi + datetime.timedelta(1))], "domani"
    return None


def _nati_fra(t: str) -> tuple[int, int, str] | None:
    """«nati nel 2012», «prima del 1960», «negli anni 50», «dal 1950 al 1960»: (dal, al, come si dice)."""
    if not re.search(r"\bnat[oaie]\b|\bborn\b", t):
        return None
    if m := re.search(r"\b(?:dal|tra il|fra il|from|between)\s((?:19|20)\d\d)\s(?:al|e il|to|and)\s((?:19|20)\d\d)\b", t):
        return (int(m[1]), int(m[2]), f"dal {m[1]} al {m[2]}") if int(m[1]) <= int(m[2]) else None
    if m := re.search(r"\bnegli anni '?(?:(\d0)|(19\d0))\b", t):
        primo = int(m[2] or 1900 + int(m[1]))
        return primo, primo + 9, f"dal {primo} al {primo + 9}"
    if m := re.search(r"\b(?:prima|before)\s(?:del\s)?((?:19|20)\d\d)\b", t):
        return 0, int(m[1]) - 1, f"prima del {m[1]}"
    if m := re.search(r"\b(?:dopo|after)\s(?:il\s)?((?:19|20)\d\d)\b", t):
        return int(m[1]) + 1, 9999, f"dopo il {m[1]}"
    if m := re.search(r"\bdal\s((?:19|20)\d\d)\s(?:in poi|in avanti)\b", t):
        return int(m[1]), 9999, f"dal {m[1]} in poi"
    if m := re.search(r"\b(?:nat[oaie]|born)\s(?:nel|in|nell'anno)\s((?:19|20)\d\d)\b", t):
        return int(m[1]), int(m[1]), f"nel {m[1]}"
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
    nati = _nati_fra(t)
    periodo = _giorni_di(t, oggi) if _COMPIE.search(t) and not nati else None
    resta = (" Di questi la data non si legge, e vanno detti a parte: " + "; ".join(f"{c} («{q[:30]}»)" if q else f"{c} (manca)" for c, q in oscure[:12]) + ".") if oscure else ""
    if nati:
        loro = sorted(((d, c) for c, d in gente if d[0] and nati[0] <= d[0] <= nati[1]), key=lambda x: (x[0], x[1]))
        return (f"\n\n(Dall'app, non dall'utente: nati {nati[2]}, contati su tutte le {len(gente)} date del documento, comunque siano scritte: {len(loro) or 'nessuno'}."
                + "".join(f"\n- {c}: {d[2]} {_BELLI[d[1] - 1]} {d[0]}" for d, c in loro[:80]) + resta + ")")
    if periodo:
        giorni, come = periodo
        loro = [x for da, a in giorni for x in nel_periodo(gente, da, a)]
        stato["compleanni"] = {"chi": loro, "anni": bool(re.search(r"\bquant[io]\b|\beta\b|\bhow old\b", t))}
        righe = [f"- {x['giorno']} {_BELLI[x['mese'] - 1]} ({_SETTIMANA[x['quando'].weekday()]}{'' if x['giorno'] == x['quando'].day else f', il 29 nel {x["quando"].year} non c’e’'}): {x['chi']}" + (f", ne compie {x['anni']}" if x["anni"] else ", l'anno di nascita non c'e'") for x in loro[:80]]
        return (f"\n\n(Dall'app, non dall'utente: chi compie gli anni {come}, contato su tutte le {len(gente)} date del documento, comunque siano scritte: {len(loro) or 'nessuno'}.\n" + "\n".join(righe)
                + ("\nSono tutti, gia' in ordine di giorno: di' questi, e non ricontarli a mente." if loro else " Dillo cosi'.") + resta + ")")
    nominati = [(c, d) for c, d in gente if set(re.findall(r"[^\W\d_]{3,}", liscio(c))) & set(re.findall(r"[^\W\d_]{3,}", t))]
    if _COMPIE.search(t) and _CHI.search(t) and re.search(r"\bcompleann|\bann[io]\b|\bbirthday", t) and len(nominati or gente) <= 60:   # «il prossimo compleanno di chi e'?», «chi compie 60 anni nel 2027?»: tutti in fila, e sceglie Jack
        anno = re.search(r"\b20[2-4]\d\b", t)
        da, a = (datetime.date(int(anno[0]), 1, 1), datetime.date(int(anno[0]), 12, 31)) if anno else (oggi, oggi + datetime.timedelta(364))
        righe = [f"- {x['quando'].day} {_BELLI[x['quando'].month - 1]} {x['quando'].year} ({_SETTIMANA[x['quando'].weekday()]}): {x['chi']}" + (f", ne compie {x['anni']}" if x["anni"] else "") for x in nel_periodo(nominati or gente, da, a)]
        return (f"\n\n(Dall'app, non dall'utente: tutti i compleanni {f'del {anno[0]}' if anno else 'da oggi in avanti'}, in fila, contati dalle date del documento comunque siano scritte. "
                f"Prendi da qui quelli che servono, e non rifare i conti a mente:\n" + "\n".join(righe) + resta + ")") if righe else ""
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
