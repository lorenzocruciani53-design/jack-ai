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
_I_MESI = "|".join(_MESI)
# Ne vuole solo alcuni, o chiede un'altra cosa: l'elenco dell'app serve lo stesso, ma «mancano questi» non si dice (ricontrollo dell'1/1/2027: sei risposte giuste sporcate con «Attenzione: compie gli anni anche…»)
_PIU_O_MENO = re.compile(r"\b(?:o|e) (?:di )?(?:piu|meno|oltre|passa)\b|\bin (?:su|giu)\b|\b(?:almeno|minimo|massimo|piu di|meno di|oltre|sopra|sotto|over|under|fino a|superat\w|passat\w|at least|or (?:more|older|younger))\b|\b(?:fra|tra) (?:i |gli )?\d{1,3} e\b|\b(?:dai|da) \d{1,3} (?:ai|a|anni)\b")
_NE_VUOLE_ALCUNI = re.compile(r"\b(?:under|over|sol(?:o|tanto|amente)|tranne|eccetto|esclus\w|salvo|fra i|tra i|fra le|tra le|di quell[ie]|fra quell[ie]|maggiorenn\w+|minorenn\w+|donn[ae]|uomin[io]|ragazz[eio]|bambin[eio]|adult\w|piu (?:vecchi|giovan|anzian|grand|piccol)\w+|quant[ie] (?!ann|ne (?:fa|comp))\w+|quanti\b(?! ann| ne)|c'e qualcun\w|qualcun\w|nessun\w"
                                r"|(?:prim|second|ultim|terz)[ao] (?:settiman|meta|decad|quindicin|part)\w*|(?:inizio|fine|meta|primi|ultimi|inizi) (?:giorni )?(?:di|del|d')?|(?:weekend|fine settimana|week-end)|quest[ae] classe|squadra|corso|gruppo|che (?:ha|hanno|abit\w+|viv\w+|fa|fanno|gioc\w+|frequent\w+|viene|vengono|paga|pagano|stanno|sta|e|sono) (?!gli ann|ann)|con (?:la|il|lo|l')|senza|youngest|oldest|only|except)\b"
                                r"|\b(?:del|dello|della|dell'|dei|degli|delle) ?(?!anno|mese|prossim|20[2-4]\d|(?:soc|foglio|file|documento|elenco|lista|client|iscritt|person|tutt|nostr|mie|miei|coro|excel|tabella|" + _I_MESI + r"))[a-z]\w+ (?:compi|fa |fanno )")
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
            nomi, cognomi = [i for i, c in enumerate(piani) if _NOME.search(c) and not _COGNOME.search(c) and i not in nascita], [i for i, c in enumerate(piani) if _COGNOME.search(c)]
            # «Nome genitore | Telefono | Nome bambino | Data di nascita»: la data e' di chi le sta subito prima
            vicino = lambda quali, a: min(quali, key=lambda i: (i > a, abs(i - a)), default=None)  # noqa: E731
            nome = vicino(nomi, nascita[0])
            cognome = vicino(cognomi, nascita[0] if nome is None else nome)
            if nome is not None and cognome is not None and (len(nomi) > 1 or len(cognomi) > 1) and abs(nome - cognome) != 1:
                cognome = None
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


def _dove_lo_chiede(t: str) -> str:
    """Il pezzo della richiesta coi compleanni: «a marzo facciamo una gita: chi compie gli anni oggi?» chiede di oggi, «a febbraio, così a marzo faccio una festa» di febbraio."""
    pezzi = re.split(rf"[.;:?!\n]+|,(?!\s*(?:e\s|o\s)?(?:a\s|ad\s|di\s)?(?:{_I_MESI})\b)|\b(?:cosi|perche|che devo|che poi|e poi|prima di|per (?:poter|prepar|organizz|far|scriver|mandar|comprar)\w*|so that)\b", t)
    return next((p for p in pezzi if _COMPIE.search(p)), "")


_I_FILE = re.compile(rf"(?:(?<!\ba )(?<!\bad )(?<!\bin )(?<!\bdi )(?<!\bdel )(?<!\bper )\b(?:{_I_MESI}|20\d\d)[ _-])*[\w'’_-]{{1,60}}\.(?:xlsx?|xlsm|csv|ods|docx?|odt|pdf|txt)\b")
_E_BASTA = re.compile(rf"\b(?:e|ed|o|ma|poi|invece|allora|anche|quell[ie]|i|il|lo|la|gli|le|l|chi|a|ad|in|nel|nella|di|del|per|da|dal|al|fino|mese|mesi|settimana|prossim\w|quest\w|oggi|domani|dopodomani|anno|fra|tra|giorni|and|what|about|next|this|week|month|in|on|{_I_MESI}|\d{{1,4}})\b")


def _solo_un_altro_periodo(t: str) -> bool:
    """«E a marzo?» cambia il periodo. «Si', mi servono per domani» no: domani gli servono (ricontrollo dell'1/1/2027)."""
    return not re.search(r"\w", _E_BASTA.sub(" ", t))


def _giorni_di(chiesto: str, oggi: datetime.date) -> tuple[list[tuple[datetime.date, datetime.date]], str] | None:
    """I giorni da guardare, e come si dicono. None = non ha detto un periodo che si capisce."""
    t = liscio(chiesto)
    return next((g for p in (_dove_lo_chiede(t), t) if p and (g := _giorni(p, oggi))), None)


def _giorni(t: str, oggi: datetime.date) -> tuple[list[tuple[datetime.date, datetime.date]], str] | None:
    fine_mese = lambda a, m: (datetime.date(a + m // 12, m % 12 + 1, 1) - datetime.timedelta(1))  # noqa: E731
    lunedi, passato = oggi - datetime.timedelta(oggi.weekday()), bool(re.search(r"\b(?:ha|hanno|aveva|avevano) (?:gia )?(?:compiuto|fatto)\b|\bcompiv\w+|\b(?:scors|passat)[oaie]\b|\blast\b", t))
    if m := re.search(r"\b(?:prossim[io]|in|nei|entro|fra|tra|next)\s(?:i\s)?(?:prossimi\s)?(\d{1,3}|dieci|quindici|venti|trenta)\s(?:giorni|days)\b", t):
        fino = oggi + datetime.timedelta(min({"dieci": 10, "quindici": 15, "venti": 20, "trenta": 30}.get(m[1]) or int(m[1]), 366))
        return [(oggi, fino)], f"da oggi al {_bello(fino)}"
    anno_detto = re.search(r"\b20[2-4]\d\b", t)
    detto = (int(anno_detto[0]) if anno_detto else oggi.year + 1 if re.search(r"\b(?:anno prossimo|prossimo anno|anno che viene|next year)\b", t) else oggi.year - 1 if re.search(r"\b(?:anno scorso|scorso anno|last year)\b", t)
             else oggi.year if re.search(r"\b(?:quest'anno|questo anno|this year)\b", t) else 0)
    if m := re.search(rf"\b(?:dal|from)\s(\d{{1,2}})(?:\s({_I_MESI}))?\s(?:al|to)\s(\d{{1,2}})\s({_I_MESI})\b", t):   # «dal 1 al 15 febbraio»
        m1, m2 = _MESI[m[2] or m[4]], _MESI[m[4]]
        anno = detto or oggi.year + (not passato and m2 < oggi.month) - (passato and m1 > oggi.month)
        try:
            da, a = datetime.date(anno, m1, int(m[1])), datetime.date(anno + (m2 < m1), m2, int(m[3]))
        except ValueError:
            return None
        return ([(da, a)], f"dal {_bello(da)} al {_bello(a)} {a.year}") if da <= a else None
    mesi = [m for m in re.finditer(rf"\b(?:{_I_MESI})\b", t) if not re.search(r"\d[°º]?\s(?:di\s)?$", t[max(0, m.start() - 12):m.start()])]
    if mesi and len(mesi) <= 4:
        quali = list(dict.fromkeys(_MESI[m[0]] for m in mesi))
        anno = lambda m: detto or (oggi.year - (m >= oggi.month) if passato else oggi.year + (m < oggi.month))  # noqa: E731
        anni = {m: anno(m) for m in quali}
        if len(quali) == 2 and re.search(rf"\b(?:da|from|between|tra|fra)\s{mesi[0][0]}\s(?:a|ad|e|to|and|fino a)\s{mesi[1][0]}\b", t):
            da, a = quali
            quali = [(da - 1 + k) % 12 + 1 for k in range((a - da) % 12 + 1)]   # «da novembre a febbraio» passa dal capodanno
            primo = detto or (anni[da] if da < a else oggi.year - (oggi.month <= a))
            anni = {m: primo + (m < da) for m in quali} if da > a or detto else {m: anni[da] for m in quali}
        elif re.search(rf"\b(?:prima di|dopo|entro|fino a|before|after|until)\s{mesi[0][0]}\b", t):
            return None
        giorni = sorted((datetime.date(anni[m], m, 1), fine_mese(anni[m], m)) for m in quali)
        parole = [f"{_BELLI[x.month - 1]}{'' if k + 1 < len(giorni) and giorni[k + 1][0].year == x.year else f' {x.year}'}" for k, (x, _y) in enumerate(giorni)]
        return giorni, ("ad " if parole[0][0] == "a" else "a ") + (f"{', '.join(parole[:-1])} e {parole[-1]}" if len(parole) > 1 else parole[0])
    piu = []   # «oggi o domani», «questa settimana o la prossima»
    dopo = lunedi + datetime.timedelta(7)
    if re.search(r"\b(?:questo mese|nel mese|this month)\b", t):
        piu.append((oggi.replace(day=1), fine_mese(oggi.year, oggi.month), f"a {_BELLI[oggi.month - 1]} {oggi.year}"))
    if re.search(r"\b(?:mese prossimo|prossimo mese|next month)\b|\bquesto mese (?:o|e) (?:il|quello) (?:prossimo|dopo)\b", t):
        primo = fine_mese(oggi.year, oggi.month) + datetime.timedelta(1)
        piu.append((primo, fine_mese(primo.year, primo.month), f"a {_BELLI[primo.month - 1]} {primo.year}"))
    if re.search(r"\b(?:questa settimana|in settimana|this week)\b", t):
        piu.append((lunedi, lunedi + datetime.timedelta(6), "questa settimana"))
    if re.search(r"\b(?:settimana prossima|prossima settimana|next week)\b|\bquesta settimana (?:o|e) (?:la|quella) (?:prossima|dopo)\b", t):
        piu.append((dopo, dopo + datetime.timedelta(6), "la settimana prossima"))
    if re.search(r"\b(?:oggi|today)\b", t):
        piu.append((oggi, oggi, "oggi"))
    if re.search(r"\b(?:dopodomani|dopo domani)\b", t):
        piu.append((oggi + datetime.timedelta(2), oggi + datetime.timedelta(2), "dopodomani"))
    if re.search(r"(?<!dopo )\b(?:domani|tomorrow)\b", t):
        piu.append((oggi + datetime.timedelta(1), oggi + datetime.timedelta(1), "domani"))
    piu.sort()
    if any(b >= d for (_a, b, _x), (d, _e, _y) in zip(piu, piu[1:])):   # «oggi, o comunque questa settimana»: uno sta dentro all'altro
        piu = [(min(x[0] for x in piu), max(x[1] for x in piu), max(piu, key=lambda x: x[1] - x[0])[2])]
    return ([(a, b) for a, b, _x in piu], " e ".join(x for _a, _b, x in piu)) if piu else None


def _nati_fra(t: str) -> tuple[int, int, str] | None:
    """«nati nel 2012», «prima del 1960», «negli anni 50», «dal 1950 al 1960»: (dal, al, come si dice)."""
    if not re.search(r"\bnat[oaie]\b|\bborn\b", t):
        return None
    if re.search(rf"\b(?:{_I_MESI})\b", t):   # «nati a marzo 2023» lo fa _nati_a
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


def _nati_a(t: str) -> tuple[int, int, str] | None:
    """«nati a marzo 2023», «nato nel febbraio del 1950»: (anno, mese, come si dice)."""
    m = re.search(rf"\b(?:nat[oaie]|born)\s(?:a|ad|in|nel|nel mese di)\s({_I_MESI})\s(?:del\s|of\s)?((?:19|20)\d\d)\b", t)
    return (int(m[2]), _MESI[m[1]], f"a {_BELLI[_MESI[m[1]] - 1]} {m[2]}") if m else None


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
    t, oggi = re.sub(r"\b(?:per (?:il|la festa di)|festa di|torta di|regalo di|invit\w+ (?:al|di)) compleanno\b", " ", _I_FILE.sub(" ", liscio(str(chiesto or "")[:4000]))), oggi or datetime.date.today()   # «in soci gennaio.xlsx»: gennaio e' del file
    if not testi or not (_COMPIE.search(t) or _ETA.search(t)):
        return ""
    gente, oscure = [], []
    for testo in testi.values():
        sua, no = persone(testo, oggi)
        gente, oscure = gente + sua, oscure + no
    gente = list({(frozenset(re.findall(r"[^\W\d_]{2,}", liscio(c))), d): (c, d) for c, d in reversed(gente)}.values())[::-1]   # «Rossi Ada» in un foglio e «Ada Rossi» nell'altro
    if len(gente) < 2:
        return ""
    nati, nati_a = _nati_fra(t), _nati_a(t)
    adesso = _I_FILE.sub(" ", liscio(str(stato.get("chiesto") or ""))[:4000])   # «e a marzo?», dopo «chi compie gli anni a febbraio?»: vale marzo
    periodo = (adesso and len(adesso) < 200 and (_COMPIE.search(adesso) or _solo_un_altro_periodo(adesso)) and _giorni_di(adesso, oggi) or _giorni_di(t, oggi)) if _COMPIE.search(t) and not nati and not nati_a else None
    resta = (" Di questi la data non si legge, e vanno detti a parte: " + "; ".join(f"{c} («{q[:30]}»)" if q else f"{c} (manca)" for c, q in oscure[:12]) + ".") if oscure else ""
    if nati or nati_a:
        loro = sorted(((d, c) for c, d in gente if d[0] and (d[:2] == nati_a[:2] if nati_a else nati[0] <= d[0] <= nati[1])), key=lambda x: (x[0], x[1]))
        nati = nati or nati_a
        return (f"\n\n(Dall'app, non dall'utente: nati {nati[2]}, contati su tutte le {len(gente)} date del documento, comunque siano scritte: {len(loro) or 'nessuno'}."
                + "".join(f"\n- {c}: {d[2]} {_BELLI[d[1] - 1]} {d[0]}" for d, c in loro[:80]) + resta + ")")
    if periodo:
        giorni, come = periodo
        loro = [x for da, a in giorni for x in nel_periodo(gente, da, a)]
        suo = _dove_lo_chiede(t) or t
        if quanti := re.search(r"\b(?:compi\w{1,5}|fa|fanno|faranno|turn\w*)\s(?:i\s|gli\s)?(\d{1,3})\b(?:\sann)?", suo):   # «chi compie 18 anni a febbraio?»
            if _PIU_O_MENO.search(suo):   # «60 anni o più», «almeno 18», «fra 30 e 40»: gli anni di ognuno sono scritti accanto, e sceglie Jack (ricontrollo dell'1/1/2027: di 77 anni non c'era piu' nessuno)
                quanti = None
            else:
                loro, come = [x for x in loro if x["anni"] in (None, int(quanti[1]))], f"{come}, e ne compie {quanti[1]}"
        frase = next((p for p in re.split(r"[.;?!\n]+", t) if _COMPIE.search(p)), t)
        alcuni = bool(_NE_VUOLE_ALCUNI.search(frase) or _PIU_O_MENO.search(suo) or not _COMPIE.search(adesso) and _NE_VUOLE_ALCUNI.search(adesso))
        stato["compleanni"] = {"chi": [] if alcuni else loro}
        righe = [f"- {x['giorno']} {_BELLI[x['mese'] - 1]} ({_SETTIMANA[x['quando'].weekday()]}{'' if x['giorno'] == x['quando'].day else f', il 29 nel {x["quando"].year} non c’e’'}): {x['chi']}" + (f", ne compie {x['anni']}" if x["anni"] else ", l'anno di nascita non c'e'") for x in loro[:80]]
        return (f"\n\n(Dall'app, non dall'utente: chi compie gli anni {come}, contato su tutte le {len(gente)} date del documento, comunque siano scritte: {len(loro) or 'nessuno'}.\n" + "\n".join(righe)
                + ("\nSono quelli di tutto quel periodo, gia' in ordine di giorno: l'utente sembra volerne solo una parte, o un'altra cosa, e quella la scegli tu da qui." if alcuni and loro else "\nSono tutti, gia' in ordine di giorno: di' questi, e non ricontarli a mente." if loro else "" if alcuni else " Dillo cosi'.") + resta + ")")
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
    parole = re.findall(r"[^\W\d_]{2,}", liscio(re.sub(r"\([^)]*\)", " ", chi))) or re.findall(r"[^\W\d_]{2,}", liscio(chi))   # «Ugo Berti (papà di Leo)»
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
