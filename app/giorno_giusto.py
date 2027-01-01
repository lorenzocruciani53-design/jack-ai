"""«Domani, lunedì 29 dicembre 2026» era un martedì (28/12/2026).

Un'AI vera ha letto gli orari di una biblioteca, tutti giusti, e ha risposto con quelli del lunedì: il giorno della settimana l'aveva preso dal calendario dell'anno prima. Una data col suo giorno si
controlla senza chiedere a nessuno: se non vanno d'accordo la risposta torna indietro, perche' con il giorno sbagliato sono sbagliati anche l'orario, il prezzo e il treno."""
from __future__ import annotations

import datetime
import re

from . import cerca_bene, date_campo, estranei, pc_pagina, per_intero

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_NOMI = tuple(re.compile(x) for x in (r"luned|monday|montag|lundi|lunes|segunda", r"marted|tuesday|dienstag|mardi|martes|terca", r"mercoled|wednesday|mittwoch|mercredi|miercoles|quarta", r"gioved|thursday|donnerstag|jeudi|jueves|quinta",
                                      r"venerd|friday|freitag|vendredi|viernes|sexta", r"sabato|saturday|samstag|samedi|sabado", r"domenica|sunday|sonntag|dimanche|domingo"))
_G = r"(?P<g>(?:luned|marted|mercoled|gioved|venerd)i|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:mon|diens|donners|frei|sams|sonn)tag|mittwoch|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|miercoles|jueves|viernes|sabado|domingo|(?:segunda|terca|quarta|quinta|sexta)(?:-feira)?)"
_DATA = re.compile(rf"\b{_G}\b[\s,]{{0,3}}(?:(?:il|the|le|el|den|dem|der|dia|giorno)\s+)?(?:(?P<n>\d{{1,2}})(?:st|nd|rd|th|°|º|\.)?\s+(?:di\s+|de\s+|of\s+)?(?P<m>[a-z]{{3,12}})|(?P<m2>[a-z]{{3,12}})\s+(?P<n2>\d{{1,2}})(?:st|nd|rd|th)?(?!\d))(?:[\s,]{{0,2}}(?:de\s+|del\s+)?(?P<a>(?:19|20)\d\d)\b)?")
_QUANDO = {"ieri": -1, "oggi": 0, "stasera": 0, "domani": 1, "domattina": 1, "dopodomani": 2, "yesterday": -1, "today": 0, "tomorrow": 1}
_DOMANI = re.compile(rf"\b(?P<q>ieri|oggi|stasera|domani|domattina|dopodomani|yesterday|today|tomorrow)\b\s?[,(]?\s?{_G}\b(?!\s+(?:e|o|and|or)\b)")


_DOMANI_IL = re.compile(rf"\b(?P<q>ieri|oggi|stasera|domani|domattina|dopodomani|yesterday|today|tomorrow)\b(?:\s?[,(:]\s?|\s=\s|\s(?:sara|is|ossia)\s|\s)(?:(?:il|the)\s)?(?:{_G}\b\s?,?\s)?(?P<n>\d{{1,2}})\s(?:di\s)?(?P<m>[a-z]{{3,12}})\b(?:\s(?P<a>20\d\d)\b)?")
_E_ACCENTATA = re.compile(r"[èÈ]|\b[eE]['’](?=\s)")   # «domani è mercoledì 30» e «domani e mercoledì 30» senza accenti sono uguali


def _piano(testo) -> str:
    return pc_pagina.senza_accenti(str(testo or "")).lower()


def _che_giorno(nome: str) -> int:
    return next(i for i, r in enumerate(_NOMI) if r.match(nome))


def _data(n: int, mese: str, anno: str | None, oggi: datetime.date) -> datetime.date | None:
    """Senza l'anno vale quello piu' vicino a oggi; se e' lontano da tutti e due i lati non si sa, e non si dice niente."""
    if mese not in _MESI_INTERI:
        return None
    m, provate = _MESI_INTERI[mese], []
    for a in ([int(anno)] if anno else (oggi.year - 1, oggi.year, oggi.year + 1)):
        try:
            provate.append(datetime.date(a, m, n))
        except ValueError:
            continue
    if not provate:
        return None
    vicina = min(provate, key=lambda g: abs((g - oggi).days))
    return vicina if anno or abs((vicina - oggi).days) <= 120 else None


_MESI_INTERI = {p: i for i, nomi in enumerate(date_campo._INTERI, 1) for p in nomi if len(p) > 2}


def dice(g: datetime.date) -> str:
    return f"{GIORNI[g.weekday()]} {g.day} {MESI[g.month - 1]} {g.year}"


# «Questo fine settimana (sabato 3 e domenica 4 gennaio 2026)», «nel weekend del 4-5 gennaio 2027», detti il 30 dicembre 2026 da un'AI vera: il calendario era quello dell'anno prima, e il 4 e il 5 sono un lunedi' e un martedi'.
_PEZZO = rf"(?:{_G.replace('?P<g>', '?:')}|(?:{'|'.join(sorted(_MESI_INTERI, key=len, reverse=True))})|(?:19|20)\d\d|\d{{1,2}}(?:°|º|st|nd|rd|th)?)(?![\w%€°]|[.,:]\d)"
_DEI_GIORNI = rf"(?P<giorni>{_PEZZO}(?:[\s,/–—-]{{1,3}}(?:(?:e|ed|o|al?|dal?|il|di|del|and|to|the|of|und|bis|den|dem|der|et|au|le|y|el|de|ate|ao)\s|l'|all'){{0,3}}{_PEZZO}){{0,8}})"
_UN_WEEKEND = re.compile(r"\b(?:(?P<q>questo|prossimo|this coming|this|coming|next|dieses|kommendes|nachstes|ce|prochain|este|proximo)\s)?(?:week\s?-?\s?ends?|fine settimana|wochenende|fin de semaine|fin de semana|fim de semana)\b(?P<q2>\s(?:prossimo|prochain|che viene|que viene))?")
_POI_I_GIORNI = re.compile(rf"(?:\s?[(:,;=–—-]{{1,2}}\s?|\s)(?:(?:cioe|ossia|ovvero|quindi|e'?|sara|is|on|di|del|dal|da|of|du|vom|am|do|the|il|lo)\s|dell'|l'){{0,3}}{_DEI_GIORNI}")
_PRIMA_I_GIORNI = re.compile(rf"(?<![\w.:/-]){_DEI_GIORNI}\s?[(,–—-]{{1,2}}\s?(?:(?:cioe|ossia|ovvero|e'?|is|il|the)\s){{0,2}}\Z")
_FESTE = {(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15), (10, 4), (11, 1), (12, 8), (12, 25), (12, 26)}


def _quei_giorni(pezzo: str, oggi: datetime.date) -> tuple[list[datetime.date], bool, bool]:
    """(le date, se l'anno c'e', se i giorni della settimana sono i loro) di «sabato 3 e domenica 4 gennaio 2026», «31 gennaio - 1 febbraio», «january 3-4, 2026»."""
    pezzi, dette, mese, nome = re.findall(r"[a-z]+|\d+", pezzo), [], "", ""
    mese_prima = next((p in _MESI_INTERI for p in pezzi if p in _MESI_INTERI or p.isdigit() and len(p) < 3), False)
    for p in pezzi:
        if p in _MESI_INTERI:
            mese, dette = p, [(n, m or p, a, g) for n, m, a, g in dette]
        elif p.isdigit() and len(p) == 4:
            dette = [(n, m, a or p, g) for n, m, a, g in dette]
        elif p.isdigit():
            dette, nome = [*dette, (int(p), mese if mese_prima else "", "", nome)], ""
        elif re.fullmatch(_G, p):
            nome = p
    date = [(g, chi, a) for n, m, a, chi in dette if (g := _data(n, m or mese, a or None, oggi))]
    if len(date) > 1 and 300 < (date[0][0] - date[1][0]).days < 370:   # «31 dicembre - 1 gennaio 2027»
        date[0] = (date[0][0].replace(year=date[0][0].year - 1), *date[0][1:])
    return [g for g, _chi, _a in date], bool(date) and all(a for _g, _chi, a in date), any(chi for _g, chi, _a in date) and all(not chi or g.weekday() == _che_giorno(chi) for g, chi, _a in date)


def _i_weekend(t: str, oggi: datetime.date) -> list[tuple[str, list[datetime.date], bool, bool, bool, int, int, str]]:
    """[(com'e' scritto, i suoi giorni, se dice «questo» o «il prossimo», se c'e' l'anno, se i giorni della settimana sono i loro, da dove, fino a dove, le date e basta)], in un testo gia' piano."""
    fuori = []
    for w in _UN_WEEKEND.finditer(t):
        relativo = bool(w["q"] or w["q2"])
        if m := _POI_I_GIORNI.match(t, w.end()) or relativo and _PRIMA_I_GIORNI.search(t, max(0, w.start() - 90), w.start()):
            giorni, anno, suoi = _quei_giorni(m["giorni"], oggi)
            da, a = min(w.start(), m.start()), max(w.end(), m.end())
            come = " ".join(t[da:a].split())
            if giorni:
                fuori.append((come + ")" * (come.count("(") > come.count(")")), giorni, relativo, anno, suoi, da, a, " ".join(m["giorni"].split())))
    return fuori


# «Che mostre ci sono a Milano questo weekend?», mercoledì 30 dicembre: l'AI ha cercato «questo weekend 9 10 gennaio 2027» e ha risposto per quei giorni. E' un weekend vero, ma quello dopo (AI vera, 30/12/2026).
_QUESTO = re.compile(r"\b(?:quest[oa]|sto|this(?: coming)?|dieses|ce|este|il|nel|del|per il|the|le|el|das)\s+(?:week\s?-?\s?ends?|fine settimana|wochenende|fin de semaine|fin de semana|fim de semana)\b(?!\s(?:prossim|dopo|success|che viene|seguent|di |del|scors|prochain|que viene))")


def questo_weekend(oggi: datetime.date) -> list[datetime.date]:
    """Sabato e domenica che vengono, o quelli di adesso. Di domenica, solo oggi."""
    sabato = oggi + datetime.timedelta((5 - oggi.weekday()) % 7)
    return [oggi] if oggi.weekday() == 6 else [sabato, sabato + datetime.timedelta(1)]


def _di_un_altro(giorni: list[datetime.date], suoi: list[datetime.date]) -> int:
    """Di quanti giorni e' piu' avanti quel sabato e domenica: 7, 14, 21, 28. 0 = non e' quel caso. Detto di domenica, «questo weekend» puo' essere anche il prossimo."""
    if len(suoi) < 2:
        return 0
    n = (min(giorni) - min(suoi)).days - (min(giorni).weekday() == 6 and min(suoi).weekday() == 5)
    return n if len(giorni) <= 2 and all(g.weekday() >= 5 for g in giorni) and 0 < n <= 28 and n % 7 == 0 else 0


def _i_giorni_di(giorni: list[datetime.date]) -> str:
    a, b = min(giorni), max(giorni)
    return f"{a.day} {MESI[a.month - 1]} {a.year}" if a == b else f"{a.day}-{b.day} {MESI[b.month - 1]} {b.year}" if a.month == b.month else f"{a.day} {MESI[a.month - 1]} - {b.day} {MESI[b.month - 1]} {b.year}"


# «Il weekend, meglio se fra due settimane», «nel weekend dell'Epifania», «il weekend dopo le feste»: non e' quello che viene.
_NON_SUBITO = re.compile(r"\b(?:fra|tra|in|entro|within|dans|dentro de|en)\s+(?:\d{1,2}|un[ao']?|due|tre|quattro|qualche|poch[ie]|a|one|two|three|four|few|zwei|drei|deux|trois|dos|tres)\s+(?:settiman|mes[ei]|giorn|week|month|day|woche|monat|semain|mois|jour|seman|dia)|"
                         rf"\b(?:dopo|prima|successiv\w|seguent\w|epifania|befana|carnevale|pasqua|pasquetta|natale|capodanno|ferragosto|ponte|feste|after|before|following|{'|'.join(MESI)})\b")


def _vuole_questo(detto: str, giorni: list[datetime.date]) -> bool:
    """Ha detto «questo weekend», un weekend solo, quello che viene, e quei numeri non li ha detti lui."""
    return bool(_QUESTO.search(detto)) and len(_UN_WEEKEND.findall(detto)) == 1 and not _NON_SUBITO.search(detto) and not any(re.search(rf"(?<!\d){g.day}(?!\d)", detto) for g in giorni)


def _un_altro_weekend(risposta: str, detto: str, oggi: datetime.date) -> str:
    """«Questo weekend (9-10 gennaio 2027)», quando e' il 2 e il 3: com'e' scritto. "" = va bene."""
    suoi = questo_weekend(oggi)
    return next((come for come, giorni, relativo, *_x in _i_weekend(" ".join(_piano(risposta).split())[:20_000].replace("*", ""), oggi)
                 if relativo and _QUESTO.search(come) and _di_un_altro(giorni, suoi) and _vuole_questo(detto, giorni)), "")


def _non_e_un_weekend(giorni: list[datetime.date]) -> bool:
    """«4-5 gennaio 2027» sono lunedì e martedì, «3-4» domenica e lunedì: in un weekend c'e' il sabato. Un giorno solo non dice niente («il weekend del 1° maggio»), e un ponte ha la sua festa."""
    da, a = min(giorni), max(giorni)
    tutti = [da + datetime.timedelta(n) for n in range(min((a - da).days, 11) + 1)]
    if not 2 <= len(tutti) <= 11 or any((g.month, g.day) in _FESTE or g == cerca_bene._pasqua(g.year) + datetime.timedelta(1) for g in tutti):
        return False
    attaccati = [(x, y) for x, y in zip(giorni, giorni[1:]) if (y - x).days == 1]
    return not any(5 in (x.weekday(), y.weekday()) for x, y in attaccati) if attaccati else not any(g.weekday() > 4 for g in tutti)


_SUOI_GIORNI = ("luned\\w|mondays?", "marted\\w|tuesdays?", "mercoled\\w|wednesdays?", "gioved\\w|thursdays?", "venerd\\w|fridays?", "sabat[oi]|saturdays?", "domenic(?:a|he)|sundays?")
_IL_SUO_MESE = rf"(?:(?:mese di\s)?(?P<m>{'|'.join(cerca_bene._I_MESI)})(?:\s(?P<a>20\d\d))?|mese prossimo|prossimo mese|next month)"
_IL_SUO_GIORNO = rf"(?P<g>{'|'.join(_SUOI_GIORNI)})'?(?:\s(?:sera|mattina|pomeriggio|notte|night|evening|morning|afternoon))?(?:\s(?:qualsiasi|qualunque|a caso|a scelta|liber[oa]))?"
_UN_SABATO_DI = tuple(re.compile(x) for x in (rf"\b{_IL_SUO_GIORNO},?\s(?:(?:di|a|ad|in|nel|del|of|during)\s|d'\s?)?{_IL_SUO_MESE}\b", rf"\b(?:a|ad|in|di|per|nel|during)\s{_IL_SUO_MESE},?\s(?:(?:un|uno|una|di|il|i|la|le|on|a|one|(?:prim|second|terz|quart|ultim)[oa])\s|l'){{0,2}}{_IL_SUO_GIORNO}\b"))
_I_LORO_NOMI = (*(f"i {g}" for g in GIORNI[:5]), "i sabati", "le domeniche")


def _di_quel_mese(chiesto, oggi: datetime.date) -> list[datetime.date] | None:
    """«A febbraio, un sabato sera», «un venerdì di marzo»: tutti i sabati di quel febbraio, da oggi in poi. None = non l'ha detto cosi'. Per l'app era sabato prossimo, e per un'AI vera il 14 febbraio di un anno fa (30/12/2026)."""
    detto = " ".join(_piano(chiesto)[:600].split()) if isinstance(chiesto, str) else ""
    if not (m := next((m for r in _UN_SABATO_DI if (m := r.search(detto))), None)):
        return None
    mese, _senza = cerca_bene._un_mese(f"a {m['m']} {m['a'] or ''}" if m["m"] else "il mese prossimo", oggi)
    quale = next(i for i, x in enumerate(_SUOI_GIORNI) if re.fullmatch(x, m["g"]))
    primo = mese + datetime.timedelta((quale - mese.weekday()) % 7)
    return [g for n in range(5) if (g := primo + datetime.timedelta(7 * n)).month == mese.month and g >= oggi]


def _elenco(giorni: list[datetime.date]) -> str:
    """«i sabati di febbraio 2027 sono il 6, il 13, il 20, il 27»."""
    return f"{_I_LORO_NOMI[giorni[0].weekday()]} di {MESI[giorni[0].month - 1]} {giorni[0].year} sono {', '.join(f'il {g.day}' for g in giorni)}"


_DI_STASERA = re.compile(r"(?i)\b(?:stasera|stanotte|quest[ao] (?:sera|notte))\b")
_IERI_SERA = re.compile(r"(?P<prima>\A\W{0,4}(?:(?:Ecco|Allora|Bene|Certo)\b[^.:\n]{0,60}?)?)\b(?P<i>[Ii])eri\s+(?P<q>sera|notte)\b(?P<dopo>(?:(?!\b(?:ho|hai|ha|abbiamo|avete|hanno|ero|eri|era|eravamo|erano|fu|furono|stat[oaie]|avev\w+|stasera|stanotte|oggi|domani|invece|mentre)\b|\b(?:è|sono|si è|si sono)\s+(?!in\b)\w{2,20}[aeiou]t[oaie]\b)[^.:!?\n]){0,90}?\b(?:proiettan\w|proietta|dann?o|fann?o|passano|ci sono|c['’]è|sono in (?:programma|sala|cartellone)|trovi|puoi|si può|si può)\b)")


def stasera(chiesto, testo):
    """«Ieri sera, a Pescara, proiettano: …», coi film di oggi, a chi ha chiesto di stasera (28/12/2026, un'AI vera). Solo se parla al presente: «ieri sera hanno annullato lo spettacolo» resta com'e'."""
    if not isinstance(testo, str) or not isinstance(chiesto, str) or not _DI_STASERA.search(chiesto) or re.search(r"(?i)\bieri\b", chiesto):
        return testo
    return _IERI_SERA.sub(lambda m: m["prima"] + ("S" if m["i"] == "I" else "s") + ("tasera" if m["q"] == "sera" else "tanotte") + m["dopo"], testo, count=1)


_DI_PRIMA = re.compile(r"\b(?:fattur|bollett|ricevut|scontrin|estratt|bonific|scors|passat|file|document|cartell|foto|mail|messagg|verbal|invoice|receipt|last|folder|photo)\w*")


def nota(testo) -> str:
    """Le date della richiesta con l'anno e il giorno della settimana: per «il 12 gennaio» un'AI vera guardava il calendario dell'anno prima, e diceva che il museo era chiuso (28/12/2026). "" = non ce ne sono,
    o e' una cosa di prima («la fattura del 3 marzo»)."""
    if not isinstance(testo, str) or not testo.strip() or len(testo) > 600 or _DI_PRIMA.search(_piano(testo)):
        return ""
    if (suoi := _di_quel_mese(testo, cerca_bene.oggi_da_lui())) is not None:
        return f"Oggi e' {dice(cerca_bene.oggi_da_lui())}. Per la richiesta: {_elenco(suoi)}." if suoi else ""
    if not (giorni := (v := cerca_bene.capisci(testo)).giorni[:3]):   # «a giugno», detto a dicembre, e' quello dell'anno dopo; «quanto ho speso a novembre» e' quello appena passato
        oggi, passato = cerca_bene.oggi_da_lui(), "quello appena passato: " if v.mese and v.mese < cerca_bene.oggi_da_lui().replace(day=1) and str(v.mese.year) not in testo else ""
        return f"Oggi e' {dice(oggi)}. {MESI[v.mese.month - 1].capitalize()}, nella richiesta, e' {passato}{MESI[v.mese.month - 1]} {v.mese.year}." if v.mese and (passato or v.mese.year != oggi.year) else ""
    return f"Oggi e' {dice(cerca_bene.oggi_da_lui())}. {'Il giorno della richiesta' if len(giorni) == 1 else 'I giorni della richiesta'}: {', '.join(dice(g) for g in giorni)}."


_GIA_STATO = re.compile(r"\b(?:e'?|era|erano|sono|c'era|c'erano|ha|hanno|avev\w+|fu)\s+(?:gia\s+)?(?:stat[oaie]|success\w+|vint\w+|fatt\w+|uscit\w+|mort\w+|nat[oaie])\b|\b(?:era|erano|c'era|c'erano|fu|furono|quell'anno|anno scorso|storia|storic\w+|di prima)\b")
_CERCA_I_GIORNI = re.compile(rf"(?<![\w.:/-]){_DEI_GIORNI}")
_MESE_E_ANNO = re.compile(rf"\b(?P<m>{'|'.join(MESI)}|january|february|march|april|may|june|july|august|september|october|november|december)\s+(?P<a>20\d\d)\b", re.I)


# «Miglior tablet anziani 2024 2025», «prezzi skipass 2024-2025», cercati il 30 dicembre 2026 per chi non ha detto nessun anno: 52 ricerche su 184 con l'AI vera. Si trovavano pagine e prezzi di due anni prima (30/12/2026).
_ANNI = r"\"?20[12]\d\"?"
_ANNI_MESSI_LI = re.compile(rf"(?<![\w.,:/€$-])(?:(?P<stagione>20[12]\d\s?[-/–]\s?(?:20)?[12]\d)|{_ANNI}(?:\s{{1,3}}(?:(?:e|o|or|OR|y|et|und|and)\s)?{_ANNI}){{0,3}})(?![\w:/€$%-]|[.,]\d|\s?(?:euro|km|metri|mq|posti|persone|lire)\b)")
_COSA_DI_ADESSO = re.compile(r"\b(?:miglior\w{0,2}|prezz\w{1,3}|cost[aoi]\w{0,3}|tariff\w{1,2}|recension\w{1,2}|economic\w{1,2}|offert\w{1,2}|scont\w{1,2}|listin\w|preventiv\w|canone|affitt\w{1,2}|abbonament\w|orari\w?|apert\w{1,2}|consigliat\w|consigli|classifica|skipass|noleggi\w{0,3}|"
                             r"ristorant\w|pizzeri\w|trattori\w|hotel|alberg\w{1,2}|b&b|agriturism\w|locali|location|dove (?:mangiare|dormire|comprare|andare)|sotto (?:i )?\d+ ?(?:euro|€)|"
                             r"best|cheap\w{0,3}|prices?|cost|reviews?|open|barat\w{1,2}|preci\w{1,2}|mejor\w{0,2}|resena\w?|recomendad\w{1,2}|meilleur\w{0,2}|prix|avis|pas cher|beste\w?|gunstig\w{0,2}|preise?|melhor\w{0,2}|preco\w?)\b")
_QUEL_ANNO_LI = re.compile(r"\b(?:legg[ei]|decret\w|dl|dlgs|bilancio|manovra|finanziaria|normativ\w|regolament\w|circolare|sentenz\w|bando|concors\w|elezion\w|referendum|europe[io]|mondial\w|olimpiad\w|sanremo|eurovision|oscar|nobel|premi\w?|vincitor\w|vint\w|finale|campionato|serie|film|album|libr\w|"
                           r"romanz\w|canzon\w|episodi\w?|stagione|puntat\w|censiment\w|istat|terremot\w|alluvion\w|strage|guerra|storic\w|storia|archivio|isee|730|cu|redditi|dichiarazion\w|imposta|modello|immatricolat\w|usat\w|vintage|annata|vendemmia|nat[oaie]|mort[oaie]|law|movie|book|song|election\w?)\b")


# «Eventi Capodanno 2025 Lecce», cercato il 31 dicembre 2026 per chi aveva scritto «eventi Lecce capodanno»: sono i concerti di due anni prima, o di uno (AI vera, 31/12/2026).
_LA_FESTA_E_L_ANNO = re.compile(r"\b(?P<f>capodanno|san silvestro|natale|vigilia|santo stefano|befana|epifania|carnevale|pasqua|pasquetta|ferragosto|halloween|ognissanti|immacolata|san valentino)(?P<tra>\s)(?P<a>20\d\d)(?P<b>\s?[-/–]\s?(?:20)?\d\d)?(?![\d/-])")


def _la_festa_che_viene(cerca: str, chiesto: str, oggi: datetime.date) -> str:
    piana = _piano(cerca)
    if len(piana) != len(cerca) or _QUEL_ANNO_LI.search(chiesto):
        return cerca
    for m in reversed(list(_LA_FESTA_E_L_ANNO.finditer(piana))):
        giusto = cerca_bene.di_festa(m["f"], oggi)[1]
        ultimo = 2000 + int(m["b"][-2:]) if m["b"] else int(m["a"])
        if giusto and giusto - 3 < ultimo < giusto:
            due = (giusto - 1, giusto) if m["f"] == "capodanno" else (giusto, giusto + 1)
            cerca = cerca[:m.start("a")] + (f"{due[0]}-{due[1]}" if m["b"] else str(giusto)) + cerca[m.end():]
    return cerca


def _senza_anni_vecchi(cerca: str, chiesto: str, oggi: datetime.date) -> str:
    """Solo dove si parla di com'e' adesso, e l'anno non e' il nome di qualcosa («legge di bilancio 2025», «Sanremo 2024»). Nel dubbio resta com'e'."""
    piana = _piano(cerca)
    if _QUEL_ANNO_LI.search(piana) or _QUEL_ANNO_LI.search(chiesto) or not (_COSA_DI_ADESSO.search(piana) or _COSA_DI_ADESSO.search(chiesto)) or re.search(r"\b(?:quando|in che anno|di che anno|when)\b", chiesto):
        return cerca

    def adesso(m: re.Match) -> str:
        anni = [int(a) for a in re.findall(r"20[12]\d", m[0])]
        if max(anni) >= oggi.year or re.search(rf"\b(?:{'|'.join(MESI)})\s\Z", m.string[:m.start()].lower()):   # «2025 2026» trova anche quelle di adesso
            return m[0]
        return (f"{oggi.year}-{oggi.year + 1}" if oggi.month >= 8 else f"{oggi.year - 1}-{oggi.year}") if m["stagione"] else str(oggi.year)
    return _ANNI_MESSI_LI.sub(adesso, cerca)


def anno_giusto(cerca, chiesto, oggi: datetime.date | None = None) -> str:
    """«Weekend al mare giugno 2026», cercato il 28 dicembre 2026 per chi ha detto «a giugno»: quelle offerte sono di sei mesi fa. L'anno che non ha detto lui e che e' gia' passato diventa quello che viene.
    «Mostre Milano 3-4 gennaio 2026», per chi ha chiesto di questo weekend, sono i giorni del calendario dell'anno prima: diventa «2-3 gennaio 2027» (30/12/2026)."""
    oggi, detto = oggi or cerca_bene.oggi_da_lui(), _piano(chiesto)
    if not isinstance(cerca, str) or not detto or len(cerca) > 400 or re.search(r"\b20\d\d\b", detto) or _GIA_STATO.search(detto) or _DI_PRIMA.search(detto):
        return cerca
    if len(piana := _piano(cerca)) == len(cerca):
        for _come, giorni, _rel, _anno, _suoi, da, a, date in reversed(_i_weekend(piana, oggi)):   # «mostre a Milano questo weekend 9 10 gennaio 2027»: e' il 2 e il 3 (30/12/2026)
            if _di_un_altro(giorni, questo_weekend(oggi)) and _vuole_questo(detto, giorni) and (qui := piana.find(date, da, a)) >= 0:
                cerca = cerca[:qui] + _i_giorni_di(questo_weekend(oggi)) + cerca[qui + len(date):]
        piana = _piano(cerca)
    if len(piana) == len(cerca) and re.search(r"\b20\d\d\b", cerca) and (vuole := _quando_lo_vuole({"richiesta_intera": chiesto}, oggi)[0]):
        for m in reversed(list(_CERCA_I_GIORNI.finditer(piana))):
            giorni, anno, _suoi = _quei_giorni(m["giorni"], oggi)
            giusti = next((nuovi for n in (364, 365, 366) if all((g := x + datetime.timedelta(n)) in vuole and g.month == x.month for x in giorni) and (nuovi := [x + datetime.timedelta(n) for x in giorni])), None)
            if anno and giusti and len(giorni) == len(re.findall(r"(?<!\d)\d{1,2}(?!\d)", m[0])):
                di = iter(giusti)
                cerca = cerca[:m.start()] + re.sub(r"\d+", lambda x: str(giusti[0].year if len(x[0]) == 4 else next(di).day), cerca[m.start():m.end()]) + cerca[m.end():]

    def giusto(m: re.Match) -> str:
        mese, anno = cerca_bene._I_MESI[m["m"].lower()], int(m["a"])
        if (anno, mese) >= (oggi.year, oggi.month) or anno < oggi.year - 1 or not any(p == mese for nome, p in cerca_bene._I_MESI.items() if re.search(rf"\b{nome}\b", detto)):
            return m[0]
        return f"{m['m']} {oggi.year + (mese < oggi.month)}"
    return _senza_anni_vecchi(_la_festa_che_viene(_MESE_E_ANNO.sub(giusto, cerca), detto, oggi), detto, oggi)


# «31 dic (mer)», «2-3 gen (ven-sab)», «mer 31 dic»: gli orari di un museo coi giorni di un altro anno (AI vera, 31/12/2026).
_CORTI = {"lun": 0, "mar": 1, "mer": 2, "gio": 3, "ven": 4, "sab": 5, "dom": 6, "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6, "mie": 2, "jue": 3, "vie": 4, "jeu": 3, "sam": 5, "dim": 6}
_MESI_CORTI = {p: i for i, nomi in enumerate(("gen jan ene janv", "feb fev fevr", "mar", "apr abr avr", "mag may mai", "giu jun juin", "lug jul juil", "ago aug", "set sett sep sept", "ott oct okt", "nov", "dic dec dez"), 1) for p in nomi.split()}
_UN_CORTO = rf"(?:{'|'.join(_CORTI)})\.?|{_G.replace('?P<g>', '?:')}"
_UN_MESE = rf"(?:{'|'.join(sorted({**_MESI_INTERI, **_MESI_CORTI}, key=len, reverse=True))})"
_FRA_PARENTESI = re.compile(rf"(?<![\w.:/-])(?P<n>\d{{1,2}})(?:°|º)?(?:\s?[–-]\s?\d{{1,2}})?\s(?P<m>{_UN_MESE})\b\.?(?:\s(?P<a>20\d\d))?\s?\(\s?(?P<g>{_UN_CORTO})(?:\s?[–-]\s?\w{{3,12}}\.?)?\s?\)")
_CORTO_E_DATA = re.compile(rf"\b(?P<g>(?:{'|'.join(_CORTI)}))\.?\s(?P<n>\d{{1,2}})(?:°|º)?\s(?P<m>{_UN_MESE})\b(?:\.?\s(?P<a>20\d\d))?")
# «Da lunedi' 5 torna il sole», il 31 dicembre: il 5 e' martedi'. Non «lunedi' 8-18» e «sabato 10 euro».
_SENZA_MESE = re.compile(rf"\b{_G}\s(?P<n>\d{{1,2}})(?![\w:/%€°-]|\s?[–-]\s?\d|[.,]\d|\s(?:{_UN_MESE}|di|de|of|ore|euro|gradi|minuti|h|persone|posti|e|o|and|or)\b)")


def _corti_sbagliati(t: str, oggi: datetime.date) -> list[tuple[str, datetime.date]]:
    fuori = []
    for come in (_FRA_PARENTESI, _CORTO_E_DATA):
        for m in come.finditer(t):
            try:
                g = min((datetime.date(a, _MESI_INTERI.get(m["m"]) or _MESI_CORTI[m["m"]], int(m["n"])) for a in ([int(m["a"])] if m["a"] else (oggi.year - 1, oggi.year, oggi.year + 1))), key=lambda x: abs((x - oggi).days))
            except ValueError:
                continue
            nome = m["g"].strip(".")
            if g.weekday() != (_CORTI[nome] if nome in _CORTI else _che_giorno(nome)) and (m["a"] or abs((g - oggi).days) <= 120):
                fuori.append((m[0], g))
    return fuori


def _senza_mese_sbagliati(t: str, oggi: datetime.date) -> list[tuple[str, datetime.date]]:
    """Solo accanto ad altre date di questi giorni: da solo, «sabato 5» puo' essere di qualunque mese."""
    vicini = {g.day: g for g in (oggi + datetime.timedelta(n) for n in range(14))}
    if not any((g := _data(int(m["n"] or m["n2"]), m["m"] or m["m2"], m["a"], oggi)) and vicini.get(g.day) == g for m in _DATA.finditer(t)):
        return []
    return [(m[0], vicini[int(m["n"])]) for m in _SENZA_MESE.finditer(t) if int(m["n"]) in vicini and vicini[int(m["n"])].weekday() != _che_giorno(m["g"])]


def sbagliati(testo, oggi: datetime.date | None = None, sicuri: bool = False) -> list[tuple[str, datetime.date]]:
    """[(com'e' scritto, la data)]: i giorni della settimana che non vanno d'accordo con la loro data. «sicuri»: solo dove l'anno c'e' («domenica 4 dicembre», in un racconto, puo' essere di un altro anno)."""
    oggi, t, fuori = oggi or cerca_bene.oggi_da_lui(), " ".join(_piano(testo).split())[:20_000], []
    for m in _DATA.finditer(t):
        if sicuri and not m["a"]:
            continue
        g = _data(int(m["n"] or m["n2"]), m["m"] or m["m2"], m["a"], oggi)
        if g and g.weekday() != _che_giorno(m["g"]):
            fuori.append((m[0].strip(" ,"), g))
    liscio = t.replace("*", "")
    fuori += [x for x in _corti_sbagliati(liscio, oggi) if not sicuri or re.search(r"20\d\d", x[0])]
    if not sicuri:
        fuori += _senza_mese_sbagliati(liscio, oggi)
    for m in _DOMANI.finditer(t):
        g = oggi + datetime.timedelta(_QUANDO[m["q"]])
        if g.weekday() != _che_giorno(m["g"]) and not any(g == x for _c, x in fuori):
            fuori.append((m[0].strip(" ,("), g))
    for m in _DOMANI_IL.finditer(" ".join(_piano(_E_ACCENTATA.sub(" = ", str(testo or "")[:20_000])).split())):
        g, detto = oggi + datetime.timedelta(_QUANDO[m["q"]]), _data(int(m["n"]), m["m"], m["a"], oggi)
        if detto and detto != g and not any(g == x or c in m[0] for c, x in fuori):
            fuori.append((m[0].replace(" = ", " è ").strip(" ,("), g))
    for come, giorni, relativo, anno, suoi, *_x in _i_weekend(t.replace("*", ""), oggi):
        if (anno or relativo or not sicuri) and not suoi and _non_e_un_weekend(giorni) and not any(g in giorni for _c, g in fuori):
            fuori.append((come, giorni[0]))
    return fuori


# «La prossima partita del Bologna è domenica 20 dicembre», detto il 28: la pagina era vecchia (28/12/2026, con un'AI vera). Quello che deve ancora venire non puo' avere una data gia' passata. Solo se e' lui che chiede il
# prossimo, o quando: nel riassunto di una mail di dicembre «la prossima riunione è il 20 dicembre» resta com'e'.
_CHIEDE_IL_PROSSIMO = re.compile(r"\b(?:prossim[aoei]|next|upcoming|quando|a che ora|(?:su|in) (?:che|quale) canale|when|what time|(?:what|which) channel|proxim[ao]s?|cuando|quand|prochaine?s?|wann|nachste\w?|quando)\b")
_LA_PROSSIMA = re.compile(r"\b(?:prossim[aoei]|next|upcoming|proxim[ao]s?|prochaine?s?|nachste[rnms]?)\b(?P<poi>[^.!?\n]{0,180})")
_UNA_DATA = re.compile(r"(?<![\d/.,:€])(?P<n>\d{1,2})(?:°|º)?\s{1,3}(?:di\s|de\s|of\s)?(?P<m>[a-z]{3,12})\b(?:\s{1,3}(?:de\s|del\s)?(?P<a>(?:19|20)\d\d)\b)?")
# In un racconto e in un tema i giorni li decide la storia; in una mail da mandare sabato «oggi, sabato» l'ha detto lui (29/12/2026).
_INVENTATO = re.compile(r"\b(?:stori[ae]|storiell\w+|raccont\w*|favol\w+|fiab\w|poesi\w+|canzon\w+|filastrocc\w+|dialog\w+|scen[ae]|sceneggiat\w+|copion\w+|romanz\w+|capitol\w+|barzellett\w+|tema|story|tale|poem|novel|chapter|scene|script)\b")
_E_STORIA_VERA = re.compile(r"\b(?:la|sulla|della|nella|alla) storia d(?:i|el\w*|ei|egli|elle)\b")   # «la storia del museo» non e' un racconto
_IN_INGLESE = re.compile(r"\b(?P<m>[a-z]{3,9})\s(?P<n>\d{1,2})(?:st|nd|rd|th)?(?![\d:%€]|\.\d)(?:,?\s(?P<a>(?:19|20)\d\d)\b)?")
_IN_CIFRE = re.compile(r"(?<![\d/.,:€-])(?P<n>\d{1,2})[/.-](?P<m>\d{1,2})[/.-](?P<a>(?:19|20)\d\d)(?![\d/.-]*\d)")
_COL_GIORNO = re.compile(rf"\b{_G}\b[\s,]{{0,3}}(?:(?:il|the|le|el|den|dem|der|dia|giorno)\s+)?\Z")
_IL_GIORNO_DOPO = re.compile(rf"\s?\(?{_G}\b")
# Il 25 dicembre torna tutti gli anni: detto il 28, «il prossimo Natale è il 25 dicembre» e' giusto. Una partita no.
_OGNI_ANNO = re.compile(r"\b(?:compi\w|nat[oa]\b|edizion|fiera\b|festival|sagra|palio|maraton|salone|natal|capodann|pasqu|ferragost|epifani|befan|halloween|ognissant|immacolat|santo stefano|san\s[a-z]{3}|santa\s[a-z]{3}|sant'|carneval|patron|complean|anniversar|onomastic|ricorren|festa\b|feste\b|festiv|solstizi|equinozi|ora (?:legale|solare)|primaver|estate\b|autunn|"
                        r"inverno|black friday|sanremo|christmas|easter|new year|birthday|anniversary|holiday|thanksgiving|noel\b|navidad|weihnacht|ostern)")
_LO_SA = re.compile(r"\bgia'?\s(?:passat|scadut|conclus|terminat|finit|giocat|stat[oaie]|avvenut|chius|uscit)|\be'?\spassat|\b(?:rinviat|annullat|rimandat|spostat)\w|\balready (?:past|over|gone|happened)|\bhas passed\b")
_ALTRO_PROSSIMO = re.compile(r"\s(?:(?:\d{1,3}|due|tre|quattro|cinque|sei|sette|otto|dieci|poch[ie]|few|two|three)\s)?(?:(?:day|morning|night|week|month|year|step)s?|to|door|time|giorn[oi]|mattin\w|settiman\w|mes[ei]|ann[oi]|volt[ae]|pass[oi]|passagg(?:io|i)|ore)\b")
_CHIEDE_QUANDO = re.compile(r"\b(?:quando|a che ora|che giorno|in che data|(?:su|in) (?:che|quale) canale|when|what (?:day|time|date))\s(?:(?:si|ci|la|lo|li|le)\s)?(?:e'?|c'e|sara|gioca\w{0,3}|suona\w{0,3}|part(?:e|ono|ira)|esc(?:e|ono)|uscira|arriva\w{0,3}|comincia\w{0,3}|inizia\w{0,3}|(?:ri)?apr(?:e|ono|ira)|(?:ri)?chiud(?:e|ono|era)|fa|fanno|scad(?:e|ono|ra)|"
                            r"cad(?:e|ono)|passa|torna\w{0,3}|trasmett\w+|proiett\w+|danno|tiene|svolge|is|are|does|do|will|can)\b")
# «Quanto costano i biglietti per Ultimo a Roma?», «dove canta Ultimo?»: chi compra un biglietto parla di una data che deve venire. Conta solo se la risposta dice quando suona, o gioca (30/12/2026).
_DI_UN_EVENTO = re.compile(r"\bbigliett\w+ (?:per|di|del|dell|della|dei|degli|delle|d)\b|\b(?:dove|con chi|contro chi) (?:suona|canta|gioca|si esibi)\w{0,4}\b|\btickets? (?:for|to)\b")
_SI_ESIBISCE = re.compile(r"\b(?:suona|canta|gioca|balla|recita|debutta)\w{0,3}\b|\bsi (?:esibi\w{2,5}|tiene|terra|svolge|svolgera|gioca)\b|\b(?:concerto|partita|spettacolo|gara|match|show|concert|game) (?:e'?|c'e|sara|is)\b|\bplays?\b")
_LO_DICE_AL_PRESENTE = re.compile(r"\b(?:e'?|c'e|sara|cad(?:e|ono|ra)|gioca\w{0,3}|suona\w{0,3}|parte|partono|partira|esc(?:e|ono)|uscira|arriva\w{0,3}|comincia\w{0,3}|inizia\w{0,3}|(?:ri)?apr(?:e|ono|ira)|(?:ri)?chiud(?:e|ono|era)|scad(?:e|ono|ra)|torna\w{0,3}|si (?:tiene|terra|svolge|svolgera|gioca)|plays?|is|are|opens?|closes?|"
                                  r"starts?|begins?|expires?|will)\b")
# «Quando suona Ultimo a Roma?» — «Ultimo suona a Roma sabato 4 luglio 2026», detto il 30 dicembre: quell'«ultimo» e' come si chiama, e la data passata restava li' come se dovesse venire (AI vera, 30/12/2026).
_E_UN_CANTANTE = re.compile(r"\b(?:suona|suonera|canta|cantera|(?:concert[oi]|tour|live|date|bigliett[oi]|data) (?:di|per|a vedere)|si esibisce|si esibira|quando (?:e|viene|arriva|torna)) ultimo\b(?! (?:giorno|concerto|treno|bus|volo|spettacolo|turno))")
_UN_TITOLO = re.compile(r"\"[^\"\n\d]{1,80}\"|«[^»\n\d]{1,80}»|“[^”\n\d]{1,80}”")   # «il Raduno degli Ultimi», «L'ultimo ballo»: fra virgolette e' un nome, e non dice quando (AI vera, 31/12/2026)
_AL_PASSATO = re.compile(r"\b(?:e'?|sono|si e|si sono|ha|hanno|aveva|avevano|era|erano|fu|furono|venne|was|were|had|has|have)\s(?:gia'?\s|stat[oaie]\s|been\s)?(?!(?:previst|fissat|aperti|aperta|aperto|aperte|chius|programmat|attes|luned|marted|mercoled|gioved|sabat)\w*\b)\w{2,20}(?:at|it|ut|st|rs|nt|tt|rt|lt|s|ed)[oaie]?\b|\b(?:scors|ultim|precedent|last|previous)\w*")
# «Ha aperto sabato 12 dicembre», «la mostra ha chiuso domenica 20», «hanno riaperto»: e' successo. «E' aperta domenica 20» invece e' com'e' adesso (il revisore, 30/12/2026).
_E_SUCCESSO = re.compile(r"\b(?:ha|hanno|aveva|avevano|has|have|had|hat|haben|a|ont|avait|abrio|cerro|abrieron|cerraron)\s(?:gia'?\s|already\s|deja\s|bereits\s|schon\s|ormai\s|appena\s|just\s)?(?:ri)?(?:apert|chius|inizi|cominc|debutt|opened|closed|reopened|started|ended|ouvert|ferme|rouvert|commence|debute)\w*|"
                          r"\bhat\b[^.!?\n]{0,80}\b(?:geoffnet|eroffnet|geschlossen|begonnen)\b|(?<!is )(?<!are )(?<!be )\b(?:abrio|cerro|abrieron|cerraron|empezo|comenzo|termino|abriu|fechou|comecou|terminou|opened|closed|reopened|started|began|ended|debuted|premiered)\b|"
                          r"(?<!sara )(?<!saranno )(?<!verra )(?<!verranno )(?<!viene )(?<!vengono )(?<!essere )\b(?:inaugurat|avviat|terminat|finit|conclus|cominciat|iniziat|debuttat|riapert|uscit|arrivat)[oaie]\b")
# «E' aperta da sabato 5 dicembre 2026», «in vendita da martedi' 3 novembre»: quel giorno e' cominciato, e dura ancora. «Da domenica 20 a martedi' 22 dicembre» no: e' finito.
_DA_QUEL_GIORNO = re.compile(r"\b(?:da|dal|dallo|dall|a partire da|a partire dal|fin da|fin dal|gia da|gia dal|since|as of|starting|seit|ab|depuis|des|a partir de|desde|a partir del|a partir do)\s(?:(?:il|le|el|dem|den|the|l|o|dia|giorno|lo scorso|scorso)\s)?(?:" + _G + r"\s{0,2},?\s(?:(?:den|dem|der|the|el|le)\s)?)?\Z")
_FINO_A = re.compile(r"[^.!?\n;]{0,24}?\s(?:a|al|alla|all|fino a|fino al|to|until|till|through|bis|au|jusqu|hasta|ate|ao)\b[^.!?\n;]{0,16}\d")
_DOPO_QUELLA = re.compile(r"\b(?:dopo|ultim[aoie]|scors[aoie]|passat[aoie]|precedent\w+|era|erano|stat[aoie]|giocat\w+|after|last|previous|was|were|since|dal|dall|from)\b")


def _mese_detto(m: re.Match) -> int:
    return (int(m["m"]) if 1 <= int(m["m"]) <= 12 else 0) if m["m"].isdigit() else _MESI_INTERI.get(m["m"], 0)


def _date(testo: str) -> list[re.Match]:
    """Le date scritte in un testo gia' piano: «20 dicembre 2026», «december 20, 2026», «20/12/2026», nell'ordine in cui stanno."""
    fuori: list[re.Match] = []
    for come in (_IN_CIFRE, _UNA_DATA, _IN_INGLESE):
        fuori += [m for m in come.finditer(testo) if _mese_detto(m) and 1 <= int(m["n"]) <= 31 and not any(m.start() < x.end() and x.start() < m.end() for x in fuori)]
    return sorted(fuori, key=lambda m: m.start())


def _anni_letti(stato: dict) -> dict[tuple[int, int], set[int]]:
    """{(mese, giorno): gli anni} delle date intere che ha letto in questa richiesta."""
    letti: dict[tuple[int, int], set[int]] = {}
    for t in [*(stato.get("letti_pc") or [])[-8:], *[per_intero.di(m.get("content")) for m in (stato.get("messages") or [])[-60:] if isinstance(m, dict) and m.get("role") == "tool"][-24:]]:   # con una ricerca per riga i risultati sono tanti
        for d in _date(_piano(str(t)[:40_000])):
            if d["a"]:
                letti.setdefault((_mese_detto(d), int(d["n"])), set()).add(int(d["a"]))
    return letti


def _che_data(m: re.Match, testo: str, oggi: datetime.date, letti: dict, ogni_anno: bool) -> datetime.date | None:
    """Il giorno vero di una data scritta senza l'anno: lo dicono il giorno della settimana («domenica 20 dicembre») e quello che ha letto. None = non si sa, e non si dice niente."""
    mese, giorno, possibili = _mese_detto(m), int(m["n"]), []
    for anno in ([int(m["a"])] if m["a"] else range(oggi.year - 3, oggi.year + 4)):
        try:
            possibili.append(datetime.date(anno, mese, giorno))
        except ValueError:
            continue
    if m["a"]:
        return possibili[0] if possibili else None
    if della_settimana := _COL_GIORNO.search(testo, max(0, m.start() - 30), m.start()) or _IL_GIORNO_DOPO.match(testo, m.end()):
        possibili = [g for g in possibili if g.weekday() == _che_giorno(della_settimana["g"])]
        return min(possibili, key=lambda g: abs((g - oggi).days), default=None)
    if anni := letti.get((mese, giorno)):
        return max((g for g in possibili if g.year in anni), default=None)
    vicina = min(possibili, key=lambda g: abs((g - oggi).days), default=None)
    return vicina if vicina and not ogni_anno and abs((vicina - oggi).days) <= 120 else None


# Quello che ha chiesto e' gia' stato, e la data di un anno fa e' giusta: «com'e' andata la partita di sabato», «il 2 gennaio ho pagato».
_E_DI_PRIMA = re.compile(r"\b(?:ho|hai|abbiamo|avete|siamo|siete|sono|sei|avev\w+|ero|eri|eravamo)\s(?:gia'?\s|appena\s|stat[oaie]\s|andat[oaie]\s)?\w{2,20}(?:at|it|ut|st|rt|tt|nt|rs|lt|ss|es)[oaie]\b|\b(?:accad|avvenn|avvenut|success|nacque|risultat|classific|com'e\sandat|com'era|chi\sha\s|scors|anno\sfa|l'anno\sprima)\w*|"
                         r"\b(?:spes[aeo]|entrat[ae]|incass\w+|vendit\w+|guadagn\w+|fatturat\w+|moviment[oi]|pagament[oi]|versament[oi]|bilanci?o?|report|riepilog\w+|resocont\w+|consum[io]|presenz[ae]|assenz[ae]|statistic\w+|registr\w+|ore (?:di|lavorate)|client[ei]|magazzino|expenses|sales|income)\b")
# Contando da oggi («sabato», «questo weekend») si sa quando; «il 3 gennaio» e «a febbraio» sono quelli che vengono solo se e' una cosa da organizzare.
_DA_OGGI = re.compile(rf"\b(?:oggi|stasera|stanotte|domani|dopodomani|week\s?-?\s?end|fine settimana|(?:tra|fra) \w{{1,8}} (?:giorn|settiman)\w+|settimana (?:prossima|che viene)|prossima settimana|today|tonight|tomorrow|next week|(?:{'|'.join(_SUOI_GIORNI)})(?!'?\s\d))\b")
_DA_ORGANIZZARE = re.compile(r"\b(?:prenot|bigliett|hotel|albergh?|b&b|appartament|casa vacanz|vol[oi]\b|aere|tren[oi]\b|bus\b|pullman|traghett|viagg|vacanz|gita|part(?:o|ire|iamo|enza)\b|andar|andiam|mostr[ae]\b|fier[ae]\b|concert|event|spettacol|festival|sagr[ae]|mercatin|maraton|gar[ae]\b|partit[ae]\b|gioca|film\b|cinema|teatr|muse[oi]|"
                             r"ristorant|cen[ae]\b|pranz|fest[ae]\b|sal[ae]\b|location|matrimoni|battesim|riunion|appuntament|cors[oi]\b|lezion|apert|chius|orari|apre\b|chiude\b|disponibil|liber[oaie]\b|offert|saldi|scioper|meteo|che tempo|piove|cosa (?:si )?f|che si fa|trovami|cercami|organizz|book|ticket|flight|trip|holiday|exhibition|event|match|open\b|weather)")
_UN_SABATO = re.compile(r"\b(?:un[oa]?|qualche)\s(?:(?:luned|marted|mercoled|gioved|venerd)i|sabato|domenica)\b|\b(?:a|one|some|any)\s(?:mon|tues|wednes|thurs|fri|satur|sun)day\b")   # uno qualunque: deve venire
_PARLA_D_ALTRO = re.compile(r"\b(?:aggiornat\w+|pubblicat\w+|articol\w+|notizi\w+|comunicat\w+|decret\w+|legg[ei]|deliber\w+|circolar[ei]|sentenz[ae]|ordinanz[ae]|regolament\w+|font[ei]|source|updated|published|secondo (?:il|lo|la|i|gli|le|un|una|quanto)|dati|rilevat\w+|recension\w+|di solito|in genere|di norma|normalmente|usually|typically|valid\w+|vigor\w*|vigent\w+|(?:nel|in) 20\d\d|anno (?:prima|fa)|last year)\b")
# La data di una firma, di un acquisto, di una legge: «firmato il 2 gennaio 2026», «D.L. 30 dicembre 2025, n. 199».
_E_DATATO = re.compile(r"\b(?:(?:nat|mort|firmat|stipulat|sottoscritt|acquistat|comprat|ordinat|pagat|emess|rilasciat|spedit|inviat|mandat|ricevut|registrat|iscritt|scritt|approvat|entrat|introdott|modificat|depositat|notificat|consegnat|versat|immatricolat|assunt|datat|attivat|rinnovat|creat|fatt|fondat|installat|compilat)[oaie]|"
                       r"signed|bought|born|issued|sent|paid|d\.?\s?l(?:gs)?|d\.?\s?m|d\.?\s?p\.?\s?(?:c\.?\s?m|r)|l)\.?[\s,]{0,3}(?:n\.?\s?\d{1,4}\s)?(?:(?:il|del|dell|l|in data|on|giorno|(?:luned|marted|mercoled|gioved|venerd)i|sabato|domenica)[\s']){0,3}\Z")
_COL_NUMERO = re.compile(r",?\s?n(?:r|um)?\.?\s?\d")


def _quando_lo_vuole(stato: dict, oggi: datetime.date) -> tuple[list[datetime.date], datetime.date | None]:
    """(i giorni che ha chiesto, o il mese e basta), se devono ancora venire: «questo weekend», «domani», «una mostra il 14 febbraio», «un sabato di febbraio», «un hotel a giugno». Nel dubbio niente."""
    sue = estranei.chiesto_da_lui(stato)
    detto = _piano(sue)[:2000]
    anni = [int(a) for a in re.findall(r"\b((?:19|20)\d\d)\b", detto)]
    if _GIA_STATO.search(detto) or _DI_PRIMA.search(detto) or _E_DI_PRIMA.search(detto) or anni and min(anni) < oggi.year:
        return [], None
    if anni and ((scritte := [_che_data(d, detto, oggi, {}, False) for d in _date(detto) if d["a"]]) or oggi.year in anni):   # «il 12 gennaio 2027»: l'anno l'ha detto lui
        return [g for g in scritte if g and g >= oggi], None
    prima = next((_piano(t)[:2000] for chi, t in reversed(stato.get("detti_prima") or ()) if chi == "user" and isinstance(t, str) and _piano(t)[:2000] != detto), "")
    da_fare = bool(_DA_ORGANIZZARE.search(detto) or _DA_ORGANIZZARE.search(prima))   # «a febbraio, un sabato sera», dopo «organizzo una festa, trovami una sala»
    if (suoi := _di_quel_mese(sue, oggi)) is not None:
        return suoi if da_fare or _UN_SABATO.search(detto) else [], None
    if not da_fare and not _DA_OGGI.search(detto):
        return [], None
    if festa := cerca_bene.di_festa(sue, oggi)[0]:   # «eventi a Lecce a capodanno»: la notte che viene, non quella di un anno fa
        return [g for g in festa if g >= oggi], None
    v = cerca_bene.capisci(sue, oggi)
    return [g for g in v.giorni if g >= oggi], v.mese


def _dell_anno_prima(stato: dict, testo: str, tutte: list[re.Match], giorni: dict, oggi: datetime.date) -> tuple[str, str]:
    """(la data com'e' scritta, che cosa ha chiesto lui): «questo fine settimana (sabato 3 e domenica 4 gennaio 2026)», «il prossimo sabato di febbraio è il 14 febbraio 2026», detti il 30 dicembre 2026 (con un'AI vera).
    Una data detta come passata, l'inizio di una cosa che dura ancora, quella di un articolo: sono giuste."""
    passate = [(d.start(), d.end(), g, " ".join(d[0].split())) for d in tutte if d["a"] and (g := giorni[d.start()]) and (oggi - g).days > 6]
    questo = [x for x in _i_weekend(testo, oggi) if x[2] and x[3]]
    passate += [(da, a, gg[-1], come) for _c, gg, _q, _s, _n, da, a, come in questo if (oggi - max(gg)).days > 6 and not any(da <= x[0] < a for x in passate)]   # «this weekend (January 3-4, 2026)»
    if not passate or _LO_SA.search(testo):
        return "", ""
    vuole, mese = _quando_lo_vuole(stato, oggi)
    if mese and any(d["a"] and giorni[d.start()] and giorni[d.start()] >= oggi for d in tutte):
        mese = None   # ne ha trovate anche di giuste
    for inizio, fine, g, come in passate:
        qui = any(da <= inizio < a for *_x, da, a, _come in questo)
        suo = [x for x in vuole if any(abs((x - g).days - n) < 4 for n in (365, 730)) and (x - oggi).days < (oggi - g).days]
        if not qui and not suo and not (mese and g.month == mese.month and g.year < mese.year and (mese - oggi).days < (oggi - g).days):
            continue
        frase = testo[max(testo.rfind(c, 0, inizio) for c in ".!?\n") + 1:min([x for x in (testo.find(c, fine) for c in ".!?\n") if x >= 0] or [len(testo)])]
        poi = next((giorni[x.start()] for x in tutte if fine <= x.start() < fine + 25), None)
        if (_AL_PASSATO.search(frase) or _E_SUCCESSO.search(frase) or _PARLA_D_ALTRO.search(frase) or _DOPO_QUELLA.search(re.sub(r"\b(?:dal|dall|from|dopo|after)\b", " ", frase)) or poi and poi >= oggi
                or _DA_QUEL_GIORNO.search(testo, max(0, inizio - 50), inizio) and not _FINO_A.match(testo, fine) or _E_DATATO.search(testo, max(0, inizio - 60), inizio) or _COL_NUMERO.match(testo, fine)):
            continue
        if qui:
            detto = "il prossimo weekend" if any(da <= inizio < a and re.search(r"prossim|next|nachst|kommend|prochain|proxim|che viene|que viene", x) for x, *_x, da, a, _come in questo) else "questo weekend"
            return come, f"{detto} è {' e '.join(dice(x) for x in cerca_bene.capisci(detto, oggi).giorni)}"
        return come, _elenco(vuole) if len(vuole) > 2 else f"quello che ha chiesto è per {' e '.join(dice(x) for x in vuole) if suo else f'{MESI[mese.month - 1]} {mese.year}'}"
    return "", ""


_TITOLO_PROSSIMA = re.compile(r"[^a-z0-9]{0,8}(?:(?:la|il|lo|le|i|gli|the|die|der|das|el|los|las|les?)\s|l')?(?:prossim|next|upcoming|proxim|prochain|nachst)")
_NON_C_E = re.compile(r"\b(?:non|nessun\w*|not|no|never|nicht|kein\w*|pas|aucun\w*|ningun\w*|nenhum\w*|da (?:definire|stabilire|confermare)|tbd|risultat\w+|results?)\b")


def _piu_giu(testo: str, m: re.Match, tutte: list[re.Match]) -> list[re.Match]:
    """«La prossima partita di cui ho notizia è:», e la data una riga piu' giu' (30/12/2026). Solo se la frase resta li' in sospeso: coi due punti, o perche' e' un titolo."""
    riga = testo[testo.rfind("\n", 0, m.start()) + 1:m.end()]
    if testo[m.end():m.end() + 1] != "\n" or not riga.rstrip().endswith(":") and not (len(riga) <= 90 and _TITOLO_PROSSIMA.match(riga)):
        return []
    da = m.end() + 1
    for sotto in testo[da:da + 400].split("\n"):
        if sue := [d for d in tutte if da <= d.start() < da + len(sotto)]:
            return [] if _NON_C_E.search(testo, m.start(), sue[0].start()) or _E_SUCCESSO.search(sotto) or _AL_PASSATO.search(sotto) else sue
        da += len(sotto) + 1
    return []


def _vecchia(stato: dict, risposta, oggi: datetime.date | None = None) -> tuple[str, bool, str]:
    """(la data gia' passata com'e' scritta, se la da' per «la prossima», che cosa ha chiesto lui se la data e' di un anno fa): «La prossima è il 20 dicembre» e «Gioca domenica 20 dicembre», detti il 28. ("", False, "") = non ce n'e'."""
    chiesto = _piano(estranei.chiesto_da_lui(stato))[:2000]
    if not isinstance(risposta, str) or _DI_PRIMA.search(chiesto) or not re.search(r"\d", risposta) or _racconta(stato):
        return "", False, ""
    oggi, testo = oggi or cerca_bene.oggi_da_lui(), _piano(risposta[:6000]).replace("*", "").replace("_", " ")
    if not (tutte := _date(testo)):
        return "", False, ""
    letti = _anni_letti(stato) if any(not d["a"] for d in tutte) else {}
    giorni = {d.start(): _che_data(d, testo, oggi, letti, bool(_OGNI_ANNO.search(chiesto) or _OGNI_ANNO.search(testo[max(0, d.start() - 160):d.end() + 60]))) for d in tutte}
    if (dell_anno := _dell_anno_prima(stato, testo, tutte, giorni, oggi))[0]:
        return dell_anno[0], False, dell_anno[1]
    evento = not _CHIEDE_QUANDO.search(chiesto) and bool(_DI_UN_EVENTO.search(chiesto))
    if not (evento or _CHIEDE_IL_PROSSIMO.search(chiesto)) or _date(chiesto):
        return "", False, ""
    solo_passate = all(g and g < oggi for g in giorni.values())
    for m in _LA_PROSSIMA.finditer(testo):
        sue = [d for d in tutte if m.start("poi") <= d.start() < m.end("poi")] or solo_passate and _piu_giu(testo, m, tutte)
        frase = testo[max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1:max(m.end(), sue[-1].end() if sue else 0)]
        if sue and not sue[0]["a"] and not testo[m.start("poi"):sue[0].start()].strip():   # «il prossimo 3 novembre»
            continue
        if sue and all((g := giorni[d.start()]) and g < oggi for d in sue) and not _DOPO_QUELLA.search(testo[m.start("poi"):sue[0].start()]) and not _LO_SA.search(frase) and not _ALTRO_PROSSIMO.match(m["poi"]):
            return " ".join(sue[0][0].split()), True, ""
    # «Il Bologna gioca domenica 20 dicembre alle 15.»: solo se il giorno e' sicuro, dell'ultimo anno, e in tutta la risposta non c'e' una data che deve ancora venire.
    if not (evento or _CHIEDE_QUANDO.search(chiesto)) or _GIA_STATO.search(chiesto) or _LO_SA.search(testo) or not solo_passate:
        return "", False, ""
    for d in tutte:
        frase = testo[max(testo.rfind(c, 0, d.start()) for c in ".!?\n") + 1:min([x for x in (testo.find(c, d.end()) for c in ".!?\n") if x >= 0] or [len(testo)])]
        frase = _UN_TITOLO.sub(" ", frase)
        if _E_UN_CANTANTE.search(chiesto):
            frase = re.sub(r"(?<!l')\bultimo\b|(?<=raduno degli )ultimi\b", "lui", frase)
        if evento and not _SI_ESIBISCE.search(frase):
            continue
        sicura = d["a"] or _COL_GIORNO.search(testo, max(0, d.start() - 30), d.start()) or letti.get((_mese_detto(d), int(d["n"])))
        dura_ancora = _DA_QUEL_GIORNO.search(testo, max(0, d.start() - 50), d.start()) and not _FINO_A.match(testo, d.end())
        if sicura and (oggi - giorni[d.start()]).days <= 370 and _LO_DICE_AL_PRESENTE.search(frase) and not _AL_PASSATO.search(frase) and not _DOPO_QUELLA.search(frase) and not dura_ancora and not _E_SUCCESSO.search(frase):
            return " ".join(d[0].split()), False, ""
    return "", False, ""


def passata(stato: dict, risposta, oggi: datetime.date | None = None) -> str:
    """La data, com'e' scritta, che la risposta da' come se dovesse ancora venire; "" se non ce n'e'."""
    return _vecchia(stato, risposta, oggi)[0]


def _racconta(stato: dict) -> bool:
    from . import testo_in_chat   # solo qui
    chiesto = estranei.intera(stato)
    return bool(_INVENTATO.search(_E_STORIA_VERA.sub(" ", _piano(chiesto)[:1500])) and testo_in_chat.vuole_un_testo(chiesto, stato.get("messages") or ()) or testo_in_chat._CONTINUA.match(chiesto or ""))


def _mese_utile(oggi: datetime.date) -> str:
    dopo = oggi + datetime.timedelta(10)
    return f"{MESI[dopo.month - 1]} {dopo.year}"


def cerca_la_prossima(stato: dict, risposta) -> str:
    """Una volta: la nota per cercare quella dopo oggi."""
    quale, prossima, suo = ("", False, "") if stato.get("gia_passata") else _vecchia(stato, risposta)
    if not quale:
        return ""
    stato["gia_passata"], oggi = True, cerca_bene.oggi_da_lui()
    if suo:
        return (f"(Controllo automatico di Jack, non dell'utente) Oggi è {dice(oggi)}: il {quale} è già passato, hai preso i giorni dal calendario dell'anno prima. Quelli giusti: {suo}. Se anche quello che hai letto è dell'anno prima "
                f"cerca di nuovo con l'anno giusto. Poi ridai la risposta intera, coi giorni giusti, senza parlare di questo controllo.")
    if not prossima:
        return (f"(Controllo automatico di Jack, non dell'utente) Oggi è {dice(oggi)}: il {quale} è già passato, e tu ne parli come se dovesse ancora venire. Se quello che ha chiesto si ripete (una partita, un concerto, una scadenza) "
                f"cerca la prima data dopo oggi, con il mese e l'anno giusti ({_mese_utile(oggi)}), e di' quella. Se era una volta sola dillo al passato («è scaduto», «si è giocata»). Poi ridai la risposta intera, corretta, senza parlare di "
                "questo controllo.")
    return (f"(Controllo automatico di Jack, non dell'utente) Oggi è {dice(oggi)}: il {quale} è già passato, quindi quella non è la prossima. Quello che hai letto è vecchio. Cerca adesso la prima dopo oggi: ricerca_web con il mese e "
            f"l'anno giusti ({_mese_utile(oggi)}), oppure apri il calendario e leggi la riga giusta. Poi ridai la risposta intera, corretta, senza parlare di questo controllo. Se dopo oggi non trovi niente dillo così: l'ultima data che "
            f"hai trovato è il {quale}, già passata, e la prossima non l'hai trovata.")


def _un_testo_da_mandare(stato: dict) -> bool:
    from . import basta_cosi   # solo qui: si appoggia a mezzo programma
    return basta_cosi.c_e_un_testo(stato)


_IN_CODA = re.compile(r"\s*(?:\n[ \t]*```(?:scelta|suggerimenti)\b[^`]{0,2000}```\s*)?\Z")


_DATA_E_QUANDO = re.compile(rf"(?i)(?<![\w./:-])(?P<n>\d{{1,2}})°?\s(?P<m>{'|'.join(MESI)})(?:\s(?P<a>20\d\d))?(?P<via>\s?\((?P<q>ieri|oggi|domani|dopodomani)\))")


def senza_ieri(testo):
    """«Il saldo il 4 dicembre (ieri)», scritto il 31 (un'AI vera, 31/12/2026): se non e' ieri, la parentesi si toglie."""
    if not isinstance(testo, str) or "(" not in testo:
        return testo
    oggi = cerca_bene.oggi_da_lui()

    def via(m: re.Match) -> str:
        quando = _data(int(m["n"]), m["m"].lower(), m["a"], oggi)
        return m[0] if quando == oggi + datetime.timedelta(_QUANDO[m["q"].lower()]) else m[0][:m.start("via") - m.start()]
    return _DATA_E_QUANDO.sub(via, testo)


def lo_dice(stato: dict, testo):
    """Se la data passata e' rimasta anche dopo il controllo, l'utente almeno lo sa. Una data passata data per «la prossima», o per «questo weekend», si dice comunque: la prima volta la risposta era tornata indietro per un'altra cosa
    («Quale partita?»), e quella dopo non la riguardava nessuno (30/12/2026)."""
    testo = testo if _un_testo_da_mandare(stato) else senza_ieri(testo)
    quale, prossima, suo = _vecchia(stato, testo) if isinstance(testo, str) else ("", False, "")
    if not quale or not (prossima or suo or stato.get("gia_passata")) or re.search(r"(?i)già passat|gia' passat|already past", testo):
        return testo
    riga = f"\n\nAttenzione: il {quale} è già passato." + (" Una data più avanti non l'ho trovata." if prossima else "")
    m = _IN_CODA.search(testo, max(0, len(testo) - 2200))
    return testo[:m.start()].rstrip() + riga + ("\n\n" + m[0].strip() if m[0].strip() else "")


def _di_questi_giorni(stato: dict, risposta: str) -> list[tuple[str, datetime.date]]:
    """Ha chiesto di sabato, o di questo weekend: «sabato 3 gennaio», anche senza l'anno e in chat, e' quello di adesso, e sabato e' il 2 (30/12/2026)."""
    oggi = cerca_bene.oggi_da_lui()
    t = " ".join(_piano(risposta).split())
    if not _DA_OGGI.search(_piano(estranei.chiesto_da_lui(stato))[:2000]) or not (suoi := _quando_lo_vuole(stato, oggi)[0]) or (max(suoi) - oggi).days > 14:
        # Non ha detto un giorno, ma la risposta parla di questi: «oggi giovedi' 31… da lunedi' 5», o tre date di seguito.
        if len({g for m in [*_FRA_PARENTESI.finditer(t.replace("*", "")), *_DATA.finditer(t)] if (g := (m.groupdict().get("n") or m.groupdict().get("n2"))) and any(int(g) == (oggi + datetime.timedelta(n)).day for n in range(14))}) < 2:
            return []
    t = t.replace("*", "")

    def di_adesso(come: str, g: datetime.date) -> bool:
        da = max(0, t.find(come))
        if not 0 <= (g - oggi).days < 15 or re.search(r"\d{4}", come) or _AL_PASSATO.search(t, max(0, da - 60), da + len(come) + 40):
            return False
        return not any(x[0] not in ("dal", "dall", "from", "since") for x in _DOPO_QUELLA.finditer(t, max(0, da - 60), da))   # «a partire dal lunedi' 5» deve venire
    return [x for x in sbagliati(risposta, oggi) if di_adesso(*x)]


def manca(stato: dict, risposta) -> str:
    """Prima di dare la risposta: la nota per rifarla col giorno giusto. "" = va bene. Quello che ha scritto cosi' l'utente, o la pagina letta, resta com'e'."""
    if vecchia := cerca_la_prossima(stato, risposta):
        return vecchia
    if isinstance(risposta, str) and not stato.get("giorno_giusto") and (altro := _un_altro_weekend(risposta, _piano(estranei.chiesto_da_lui(stato))[:2000], cerca_bene.oggi_da_lui())):
        stato["giorno_giusto"] = True
        giusto = " e ".join(dice(g) for g in questo_weekend(cerca_bene.oggi_da_lui()))
        return (f"(Controllo automatico di Jack, non dell'utente) Il weekend non torna: hai scritto «{altro}», ma questo weekend è {giusto} (oggi è {dice(cerca_bene.oggi_da_lui())}). Riguarda in quello che hai letto che cosa c'e' in quei giorni; se non "
                "basta, cerca ancora con la data giusta. Poi ridai la risposta intera, corretta, senza parlare di questa correzione.")
    if not isinstance(risposta, str) or stato.get("giorno_giusto") or not (trovati := sbagliati(risposta, sicuri=not stato.get("sul_pc")) or not stato.get("sul_pc") and _di_questi_giorni(stato, risposta)):
        return ""
    if _racconta(stato):   # in un racconto i giorni li decide la storia
        trovati = sbagliati(risposta, sicuri=True)
    detto_da_altri = " ".join(_piano(" ".join([estranei.intera(stato) or "", *(str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool")])).split())
    trovati = [(come, g) for come, g in trovati if _piano(come) not in detto_da_altri]
    if di_oggi := [x for x in trovati if x[0].split()[0].strip(",(") in _QUANDO]:   # «Domani, domenica, andrà al mare»: in un racconto; «oggi, sabato», in una mail che manda sabato
        suoi = {_che_giorno(x[0]) for x in re.finditer(_G.replace("?P<g>", "?:"), _piano(estranei.intera(stato)))}
        if _racconta(stato):
            trovati = [x for x in trovati if x not in di_oggi]
        elif suoi and _un_testo_da_mandare(stato):
            trovati = [x for x in trovati if x not in di_oggi or not (d := re.search(rf"\b{_G}\b", x[0])) or _che_giorno(d["g"]) not in suoi]
    if not trovati:
        return ""
    stato["giorno_giusto"] = True
    sabati = lambda g: " e ".join(f"{dice(x)}-{dice(x + datetime.timedelta(1))}" for x in (g - datetime.timedelta((g.weekday() - 5) % 7), g + datetime.timedelta((5 - g.weekday()) % 7)))  # noqa: E731
    suoi = sorted({g for g in _quando_lo_vuole(stato, cerca_bene.oggi_da_lui())[0] if g.weekday() >= 5})
    suo = f" (il fine settimana che vuole l'utente è {'-'.join(dice(g) for g in suoi)}: parla solo di quello)" if 0 < len(suoi) < 3 and (suoi[-1] - suoi[0]).days < 2 else ""   # dirgli i due vicini gliele faceva dare tutti e due (AI vera, 30/12/2026)
    detti = "; ".join(f"hai scritto «{come}», ma " + (f"«{come.split()[0].strip(',(')}» è {dice(g)}" if come.split()[0].strip(",(") in _QUANDO else f"il {g.day} {MESI[g.month - 1]} {g.year} è {GIORNI[g.weekday()]}")
                      + (suo or f" (i fine settimana lì vicino: {sabati(g)})" if _UN_WEEKEND.search(come) else "") for come, g in dict(trovati).items())
    return (f"(Controllo automatico di Jack, non dell'utente) Il giorno non torna: {detti}{'' if '«oggi»' in detti else f' (oggi è {dice(cerca_bene.oggi_da_lui())})'}. Riguarda in quello che hai letto la riga del giorno giusto: orari, prezzi e posti cambiano "
            "da un giorno all'altro. Poi ridai la risposta intera, corretta, senza parlare di questa correzione.")
