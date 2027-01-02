"""«Tutti i martedì e i giovedì, dal 12 gennaio al 25 marzo; il centro certi giorni è chiuso, l'avviso è nei Download» (1/1/2027, con un'AI vera).

Jack ha scritto «saltando i giorni di chiusura, 8-10 febbraio e 16 marzo», e nel foglio le colonne del 9 febbraio e del 16 marzo c'erano. Contare i giorni è un lavoro da programma:
- conta():   i giorni della richiesta, quelli che saltano perche' in quelle ore e' chiuso, e quelli che restano anche se e' chiuso solo in parte;
- nota():    sotto all'avviso appena letto, l'elenco gia' pronto;
- togli():   in un foglio pronto da scrivere, le colonne (o le righe) vuote di un giorno di chiusura si tolgono; se sono piene, o manca una data, si dice quali sono.
Un calendario giusto non si tocca: «saltando i giorni di chiusura», detto nella richiesta, valeva come un avviso per tutto il periodo, e dal foglio sparivano tutte le date. Le chiusure si leggono solo nei documenti; un'eccezione che non si sa leggere
(«una settimana sì e una no», «a febbraio è chiuso») vuol dire non contare; un giorno in cui non si sa se è chiuso non si toglie e non si pretende. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re
import unicodedata

from . import dentro_i_documenti, estranei
from .quale_riga import liscio

_SETTIMANA = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_G = "(?:" + "|".join(_SETTIMANA) + ")"
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_M = "(?:" + "|".join(_MESI) + ")"
# «tutti i martedì e i giovedì», «ogni lunedì», «il martedì, il mercoledì e il sabato»; «martedì 12 gennaio» e' un giorno solo
_OGNI = re.compile(rf"\b(?:tutt[ie] (?:i|le)|ogni|il|la|i|le|al|di|del|nei|solo il|solo di)\s{_G}\b(?!\s\d)(?:(?:\s?,\s?|\s(?:e|ed|o)\s)(?:(?:tutti i|ogni|il|la|i|al|di|del)\s)?{_G}\b(?!\s\d)){{0,5}}")
_DAL_AL = re.compile(rf"\bda(?:l)?\s({_G})\sa(?:l)?\s({_G})\b(?!\s\d)")
_FERIALI = re.compile(r"\b(?:tutti i giorni feriali|nei giorni feriali|dal lunedi al venerdi)\b")
_DATA = re.compile(rf"(?<![\d/.:])(?:{_G}\s)?(\d{{1,2}})[°º]?(?:\s({_M})|[/.-](\d{{1,2}})(?![\d]))(?:[/.\s-]((?:19|20)\d\d))?(?![\d])")
# Una data, anche con le barre: «lunedì 8», «8 febbraio 2027», «08/02/27»
_D = lambda n: (rf"(?:{_G}\s)?(?P<g{n}>\d{{1,2}})[°º]?(?:\s(?P<n{n}>{_M})|[/.-](?P<m{n}>\d{{1,2}})(?!\d))?"  # noqa: E731
                rf"(?:[/.\s-](?P<a{n}>(?:19|20)\d\d)(?!\d)|[/.](?P<b{n}>\d\d)(?![\d/]))?")
_DAL, _AL = r"\b(?:dal giorno\s|dal?\s|dall')", r"\s(?:(?:compres|inclus)[oa]\s)?(?:e\s)?(?:fino\s)?(?:al giorno\s|a[ld]?\s|all')"
_TRATTO = re.compile(_DAL + _D(1) + _AL + _D(2))   # «dal 08/02/2027 al 10/02/2027», «dall'8 all'11 febbraio», «da lunedì 8 a mercoledì 10 febbraio»
_FRA_DUE = re.compile(r"\b(?:tra|fra)\s(?:il\s|l')?" + _D(1) + r"\se\s(?:il\s|l')?" + _D(2))
_TRATTINO = re.compile(r"(?<![\d/.:-])" + _D(1) + r"\s?[-–]\s?" + _D(2))
_FINO = re.compile(r"\bfino\s(?:al giorno\s|a[ld]?\s|all')" + _D(2))
_DAL_SOLO = re.compile(r"\b(?:dal giorno\s|dal\s|dall')" + _D(2))
_IN_FILA = re.compile(rf"(?<![\d/.:])(?P<primi>(?:(?:{_G}\s)?\d{{1,2}}[°º]?\s?(?:,|e|ed)\s?(?:il\s|l')?){{1,12}})" + _D(2))
_DA_MESE = re.compile(rf"\bda\s({_M})(?:\s((?:19|20)\d\d))?\s(?:fino\s)?ad?\s({_M})(?:\s((?:19|20)\d\d))?")
_UN_MESE = re.compile(rf"\b(?:di|a|per|del mese di|nel mese di|in)\s({_M})(?:\s((?:19|20)\d\d))?\b")
_ORE = re.compile(r"\bdalle\s(\d{1,2})(?:[:.](\d\d)|( e mezz[ao]))?\salle\s(\d{1,2})(?:[:.](\d\d)|( e mezz[ao]))?(?:\s(?:di|del|della)\s(sera|pomeriggio|mattina|mattino|notte))?")
_ALLE = re.compile(r"\balle\s(\d{1,2})(?:[:.](\d\d)|( e mezz[ao]))?(?:\s(?:di|del|della)\s(sera|pomeriggio|mattina|mattino))?")
_CHIUSO = re.compile(r"\b(?:chius[oaie]|chiud\w+|chiusur[ae]|sospes[oaie]|sospension[ei]|non (?:si (?:fa|fanno|tiene|svolge|puo'? entrare)|c'e'? (?:lezione|scuola|corso|servizio))|nessuna lezione|niente (?:lezion\w|scuola|corso)|ferie|vacanz[ae]|festivita|festiv[oi]|e'? festa|inagibile)\b")
_TITOLO = re.compile(r"\b(?:giorni|date|giornate|periodi|calendario|avviso) (?:di|delle|dei) (?:chiusur[ae]|sospension[ei]|vacanz[ae]|ferie)\b|\bchiusure\b|\b(?:siamo|resta|restera'?|rimane|rimarra'?|sara'?) chius[oai] (?:nei (?:seguenti )?giorni|nelle seguenti date|in questi giorni)\b")
# Quello che chiuso non e': «e riapre martedì 16», «invece l'11 è regolarmente aperto», «si recupera il 18», «disdette entro il 2»
_RIPRENDE = re.compile(r"\b(?:riapr\w+|riapert\w+|riprend\w+|ripres[ae]|si torna|tornan\w+|ripart\w+|ricominci\w+)\b")
_APERTO = re.compile(rf"{_RIPRENDE.pattern}|\b(?:recuper\w+|entro|prenot\w+|regolar\w+|apert\w+|apre|aprono|apriamo|(?<!non )si fa lezione|orario normale|scad\w+)\b")
_SOLO_APERTO = re.compile(r"\bapert\w (?:solo|soltanto|solamente|fino alle|(?:la|di|al|il|nel) (?:mattin\w|pomeriggio|sera))\b")
_NON_CHIUSO = re.compile(r"\bnon (?:(?:e'?|sara'?|siamo|sono|saremo|saranno|resta|restera'?|rimane|rimarra'?|si) )?(?:piu'? |mai |affatto )?(?:chius[oaie]|chiud\w+)\b|\b(?:nessuna|senza) chiusur[ae]\b")
_NON_APERTO = re.compile(r"\bnon (?:(?:e'?|sara'?|siamo|sono|saremo|saranno|resta|restera'?) )?(?:apert[oaie]|apre|apriamo|aprira'?|aprono)\b")
_ISCRIZIONI = re.compile(r"\b(?:iscrizion\w|prenotazion\w|domande|bando|candidatur\w|adesion\w|vendit\w)\s(?:[\w']+\s){0,2}?(?:chius\w|chiud\w+)|\bchiusur\w (?:delle |dei |del )?(?:iscrizion\w|prenotazion\w|domande|bando|candidatur\w|adesion\w|vendit\w)")
_TRANNE = re.compile(r"\b(?:tranne|eccetto|salvo|fuorche'?|escluso|esclusi|ad eccezione (?:di|del|dei)|a parte)\b")
_CAMBIA = re.compile(r"\b(?:spostat\w|rinviat\w|rimandat\w|posticipat\w|annullat\w|cancellat\w|revocat\w)\b")
_SEPARA = re.compile(r"[,;]\s|\s(?:e|ed|ma|mentre|invece|poi|pero'?|[-–])\s")
_ORA = r"(?:ore )?(\d{1,2})(?:[:.](\d\d))?"
_RIAPRE = re.compile(rf"\b(?:riapr\w+|si apre|apre|apert\w)\s(?:dalle |dal |alle )?{_ORA}")
_CHIUDE_ALLE = re.compile(rf"\b(?:chiude|chiudiamo|chius[oa] dopo le|chiusura (?:alle|anticipata alle)|apert\w (?:solo |soltanto )?fino alle)\s(?:alle )?{_ORA}")
_FRA = re.compile(rf"\bchius\w\s(?:[\w/'°]+\s){{0,6}}?dalle\s{_ORA}\salle\s{_ORA}|\bdalle\s{_ORA}\salle\s{_ORA}\s(?:[\w']+\s){{0,3}}?chius\w")
_DA_QUELL_ORA = re.compile(rf"\bchius\w\s(?:[\w/'°]+\s){{0,6}}?dalle\s{_ORA}(?!\salle)|\bdalle\s{_ORA}\s(?:[\w']+\s){{0,3}}?chius\w")
_GLI_ALTRI = re.compile(r"\b(?:ne)?gli altri giorni\b[^,;.]*|\bper il resto\b[^,;.]*|\btutti gli altri\b[^,;.]*")
_LI_VUOLE = re.compile(r"\b(?:segna\w*|scriv\w*|mett\w*|indic\w*|evidenzi\w*|color\w*)\b[^.!?\n]{0,60}\bchius\w*\b|\banche (?:quelli|i giorni) (?:in cui e' |di )?chius\w*")
_PARTI = {"mattin": (0.0, 13.0), "pomerigg": (13.0, 19.0), "sera": (18.0, 24.0), "serat": (18.0, 24.0)}
_UNA_PARTE = r"(?:la |di |al |il |nel |in |ogni )?(mattin|pomerigg|serat?)\w*"
# Le parole di una chiusura che c'e', e di cui i giorni non si sanno leggere
_GIORNO_SOLO = re.compile(rf"\b(?:il |l'|giorn[oi] |dal |dall'|{_G} )\d{{1,2}}\b(?![:.]\d|\s?[-–]\s?\d|\s?(?:%|euro|ann\w|post\w|iscritt\w|person\w))")
_COMINCIA_COL_GIORNO = re.compile(rf"^\W*(?:{_G}\s)?\d{{1,2}}\b(?![:.]\d|\s?[-–]\s?\d)|^\W*{_M}\b")
_VAGO = re.compile(rf"\b(?:ferie|vacanz[ae]|patron\w+|ponte|settiman[ae]|mese|mesi|nuovo avviso|data da destinarsi|tempo indeterminato|(?:prim|second|terz|quart|ultim)[oa] {_G})\b")
_A_ORE = re.compile(r"\bdalle (?:ore )?\d{1,2}(?:[:.]\d\d)? (?:di|del|dell'|dello)\b")
_SETTIMANALE = re.compile(rf"\b({_G})\b(?!\s\d|\sgrasso|\ssanto)")
_ORARIO = re.compile(r"\d{1,2}(?:[:.]\d\d)?\s?(?:[-–]|alle)\s?\d{1,2}(?:[:.]\d\d)?")
_ANCHE_OGNI = re.compile(rf"\b(?:(?:il|la|ogni|tutti i|tutte le) {_G}\b(?!\s\d|\sgrasso|\ssanto)|(?:prim|second|terz|quart|ultim)[oa] (?:{_G}|settimana)\b)")
_ALTRI_POSTI = re.compile(r"\b(?:segreteri[ae]|bar|biglietteri[ae]|parcheggi[oi]?|reception|saun[ae]|sala pesi|mensa|ristoro|spogliato\w+|infermeria)\b")
_LUOGHI = re.compile(r"\b(palestr|piscin|bibliotec|teatr|scuol|asil|nido|oratori|ludotec|campett|cinem)\w*")
# Nella richiesta: le lezioni che non sono tutte, e i giorni che toglie lui
_NON_TUTTE = re.compile(rf"\b(?:(?:un[oa]?|1) (?:settimana|{_G}) si\b|si e (?:un[oa]?|1)? ?no\b|settimane (?:altern\w+|pari|dispari)|settimana alterna|(?:giorni )?altern[iae]\b|ogni (?:\d{{1,2}}|altr[oa]) (?:settiman[ae]|giorni|{_G})|quindicinal\w+|bisettimanal\w+|volt[ae] al mese"
                        rf"|(?:prim|second|terz|quart|quint|ultim)[oaie] (?:e (?:il |l')?(?:second|terz|quart|quint|ultim)[oaie] )?(?:{_G}|settimana)|non ci (?:sono|siamo|saro'?|saremo)|(?:sono|siamo|saro'?|saremo) (?:via|fuori|in (?:ferie|vacanza|viaggio))|non (?:posso|possiamo|vengo|veniamo)|ci fermiamo|pausa)\b")
_TOGLIE = re.compile(r"\b(?:tranne|eccetto|salvo|fuorche'?|esclus[oaie]|a parte|all'infuori|ad eccezione|meno (?:il|la|i|le|l'|quell\w)|tolt[oaie]|togliendo|saltando|salta(?:te|re|ndo|ta|ti)?|senza (?:contare )?(?:il|la|i|le|l'))\b([^.;,!?\n]{0,60})")
_SUL_TEMPO = re.compile(rf"\b(?:\d{{1,2}}|{_G}|{_M}|settiman\w|vacanz\w|ferie|carneval\w|natal\w+|natale|pasqu\w+|ponte|ponti|mes[ei]|giorn\w+|estate|volt[ae]|(?:prim|second|terz|quart|ultim)\w)\b")
_LE_CHIUSURE = re.compile(r"\bchius\w+|\bchiud\w+|\bavviso\b|\bnon si (?:puo'?|entra)|\bnon c'e'?\b")
_I_FESTIVI = re.compile(r"^\s(?:(?:i|le|dei|nei|nelle) )?(?:giorni )?(?:di festa|festiv[oi]|feste|festivita)(?: nazionali)?\b(?! d)")
VICINO = 31   # «chiuso fino al 20 gennaio»: da quando non c'e' scritto, e vale solo se e' poco
MASSIMO = 400


def _in_cifre(t: str) -> str:
    from .mai_detto import _in_cifre
    return _in_cifre(t)


def _giorno(g, m, a) -> datetime.date | None:
    try:
        return datetime.date(int(a), m if isinstance(m, int) else _MESI.index(m) + 1, int(g))
    except (ValueError, TypeError):
        return None


def _ora(h, m, mezza, parte) -> float:
    n = int(h) + (int(m) / 60 if m else .5 if mezza else 0)
    return n + 12 if parte in ("sera", "pomeriggio") and n < 12 else n


def _quando(piano: str) -> tuple[float, float] | None:
    """Le ore della lezione. «Dalle sei alle otto di sera» sono le 18 e le 20."""
    if m := _ORE.search(piano):
        b = _ora(m[4], m[5], m[6], m[7])
        a = _ora(m[1], m[2], m[3], m[7] if m[7] and int(m[1]) < 12 and _ora(m[1], m[2], m[3], m[7]) < b else "")
        return (a, b) if 0 <= a < b <= 24 else None
    if m := _ALLE.search(piano):
        a = _ora(m[1], m[2], m[3], m[4])
        return (a, a + 1) if a < 24 else None
    return None


def _giorni_della_settimana(piano: str) -> set[int]:
    if _FERIALI.search(piano):
        return {0, 1, 2, 3, 4}
    if m := _DAL_AL.search(piano):
        a, b = _SETTIMANA.index(m[1]), _SETTIMANA.index(m[2])
        return {k % 7 for k in range(a, b + 1 if b >= a else b + 8)}
    trovati = [{_SETTIMANA.index(x) for x in re.findall(_G, m[0])} for m in _OGNI.finditer(piano)]
    tutti = max(trovati, key=len, default=set())
    return tutti if all(x <= tutti for x in trovati) else set()   # «Anna il lunedì e Bruno il martedì»: non sono le stesse lezioni


def _da_quando_a_quando(piano: str, oggi: datetime.date) -> tuple[datetime.date, datetime.date] | None:
    date = []
    for m in _DATA.finditer(piano):
        mese = m[2] or int(m[3])
        if isinstance(mese, int) and not 1 <= mese <= 12:
            continue
        anni = [int(m[4])] if m[4] else [oggi.year, oggi.year + 1, oggi.year - 1]
        quale = [d for a in anni if (d := _giorno(m[1], mese, a))]
        if quale:
            date.append(next((d for d in quale if (d - oggi).days > -60), quale[0]) if not m[4] else quale[0])
    date = list(dict.fromkeys(date))
    if len(date) == 1 and (m := re.search(rf"\bda(?:l)?\s(?:{_G}\s)?(\d{{1,2}})\sa(?:l)?\s(?:{_G}\s)?(\d{{1,2}})\s({_M})", piano)):
        prima = _giorno(m[1], m[3], date[0].year)
        return (prima, date[0]) if prima and prima < date[0] else None
    if len(date) == 2:
        a, b = date
        if b < a and not re.search(r"(?:19|20)\d\d", piano):   # «dal 20 settembre al 5 giugno»
            b = _giorno(b.day, b.month, b.year + 1) or b
        a, b = min(a, b), max(a, b)
        return (a, b) if 6 < (b - a).days <= 400 else None
    if date:
        return None
    primo = lambda m, anno: _giorno(1, m, anno or (oggi.year if _MESI.index(m) + 1 >= oggi.month - 1 else oggi.year + 1))  # noqa: E731
    if m := _DA_MESE.search(piano):
        a, b = primo(m[1], m[2] or m[4]), primo(m[3], m[4] or m[2])
        if a and b and b < a and not (m[2] and m[4]):
            a, b = (a, _giorno(1, m[3], a.year + 1)) if m[2] or not m[4] else (_giorno(1, m[1], b.year - 1), b)
    elif len({x[1] for x in _UN_MESE.finditer(piano)}) == 1 and (m := _UN_MESE.search(piano)):
        a = b = primo(m[1], m[2])
    else:
        return None
    return (a, (b.replace(day=28) + datetime.timedelta(4)).replace(day=1) - datetime.timedelta(1)) if a and b else None


def _mese(m: re.Match, n: int) -> int:
    """0 = non c'e': «sabato 9-13» e «9-12», senza l'anno, sono ore o giorni e non mesi."""
    if m[f"n{n}"]:
        return _MESI.index(m[f"n{n}"]) + 1
    mese = int(m[f"m{n}"] or 0)
    return mese if mese <= 12 and (m[f"a{n}"] or not mese or m.string[m.start(f"m{n}") - 1] != "-") else 0


def _anno(m: re.Match, n: int) -> int:
    return int(m[f"a{n}"] or 0) or (2000 + int(m[f"b{n}"]) if m[f"b{n}"] else 0)


def _fila(x: datetime.date, y: datetime.date) -> set[datetime.date]:
    return {x + datetime.timedelta(k) for k in range((y - x).days + 1)}


# «Chiuso ad agosto», «chiusi per tutto il mese di luglio», «a luglio e agosto», «da luglio a settembre»: mesi interi. «Due settimane ad agosto», «per ferie ad agosto», «il lunedì ad agosto»: quali giorni non si sa (1/1/2027)
_MESI_INTERI = re.compile(rf"\b(?:(?:per |in |durante )?(?:tutt[oi] |l'intero )(?:il mese di |i mesi di |il mese d')?|(?:per |durante )?(?:nel |nei |il |i )?mes[ei] (?:di |d')|ad? |in )(?P<m>{_M}(?:(?: ?, ?| ed? )(?:ad? |in |tutto |di )?{_M}){{0,5}})\b(?! ?\d)(?: (?P<anno>(?:19|20)\d\d)\b)?")
_NON_TUTTO = re.compile(rf"\b(?:settiman\w*|giorn\w+|meta|inizio|fine|prim[aoie]|second[aoie]|ultim[aoie]|qualche|alcun\w|solo|weekend|mattin\w|pomerigg\w+|sera|{_G})\b|\d")


def _mesi_interi(pezzo: str, da: datetime.date, a: datetime.date) -> set[datetime.date]:
    """I giorni dei mesi in cui e' chiuso sempre. Vuoto = non lo dice, o non e' chiaro."""
    senza_anno = re.sub(r"\b(?:19|20)\d\d\b", " ", pezzo)
    if _NON_TUTTO.search(senza_anno) or len(tratti := list(_DA_MESE.finditer(pezzo))) > 1:
        return set()
    if tratti:
        m = tratti[0]
        x, y = _MESI.index(m[1]) + 1, _MESI.index(m[3]) + 1
        return {d for d in _fila(da, a) if (x <= d.month <= y if x <= y else d.month >= x or d.month <= y) and not (m[2] or m[4] and x > y or m[4] and int(m[4]) != d.year)}
    trovati = list(_MESI_INTERI.finditer(pezzo))
    if len(trovati) != 1 or re.search(r"\bper (?:le |i |dei |delle |alcuni )?(?:ferie|lavori|manutenzion\w|inventario|ristruttur\w+|pulizi\w|restaur\w)\b", pezzo) and not re.search(r"\btutt|\bmes[ei]\b|\bintero\b", trovati[0][0]) or len(re.findall(_M, pezzo)) != len(re.findall(_M, trovati[0]["m"])):
        return set()
    return {d for d in _fila(da, a) if _MESI[d.month - 1] in re.findall(_M, trovati[0]["m"]) and (not trovati[0]["anno"] or int(trovati[0]["anno"]) == d.year)}


def _giorni_scritti(riga: str, da: datetime.date, a: datetime.date, riapre: datetime.date | None = None) -> tuple[set[datetime.date], str, bool, bool]:
    """(i giorni detti in quella riga che cadono fra da e a, quello che resta della riga, se c'era una data, se qualcosa non si capisce)"""
    anni, giorni, lette, strano = sorted({da.year, a.year, a.year - 1}), set(), [], []

    def metti(x, y, massimo=120):
        if (y - x).days > massimo and x <= a and y >= da:
            strano.append(1)
        elif x <= a and y >= da:
            giorni.update(_fila(max(x, da), min(y, a)))

    def tratto(m, massimo=120):
        m1, m2 = _mese(m, 1), _mese(m, 2)
        m1, m2 = m1 or m2, m2 or (m1 if int(m["g2"]) > int(m["g1"]) else 0)
        if not m1 or not m2:
            return m[0]
        y1, y2 = _anno(m, 1), _anno(m, 2)
        for anno in [y2] if y2 else [y1, y1 + 1] if y1 else anni:
            x, y = _giorno(m["g1"], m1, y1 or anno), _giorno(m["g2"], m2, anno)
            x = _giorno(m["g1"], m1, anno - 1) if x and y and x > y and not y1 else x
            if x and y and x <= y:
                metti(x, y, massimo)
                if y1:
                    break
        lette.append(1)
        return " | "

    def fino(m):
        if not (mese := _mese(m, 2)):
            return m[0]
        lette.append(1)
        quali = [d for y in ([_anno(m, 2)] if _anno(m, 2) else anni) if (d := _giorno(m["g2"], mese, y)) and d >= da]
        if quali and (min(quali) - da).days > VICINO:
            strano.append(1)
        elif quali:
            metti(da, min(quali))
        return " | "

    def da_li(m):
        if not (mese := _mese(m, 2)):
            return m[0]
        lette.append(1)
        for x in [d for y in ([_anno(m, 2)] if _anno(m, 2) else anni) if (d := _giorno(m["g2"], mese, y)) and (da - d).days <= 60 and d <= a]:
            if riapre and riapre > x:
                metti(x, riapre - datetime.timedelta(1))
            else:
                strano.append(1)   # «chiuso dal 9 febbraio», e fino a quando non c'e' scritto
        return " | "

    def fila(m):
        if not (mese := _mese(m, 2)):
            return m[0]
        lette.append(1)
        for g in [*re.findall(r"\d{1,2}", m["primi"]), m["g2"]]:
            for y in [_anno(m, 2)] if _anno(m, 2) else anni:
                if d := _giorno(g, mese, y):
                    metti(d, d)
        return " | "

    def una(m):
        mese = m[2] or int(m[3])
        if not m[2] and (not 1 <= mese <= 12 or "-" in m[0] and not m[4] or re.search(r"\b(?:alle|dalle|ore)\s$", m.string[max(0, m.start() - 7):m.start()])):
            return m[0]
        lette.append(1)
        for y in [m[4]] if m[4] else anni:
            if d := _giorno(m[1], mese, y):
                metti(d, d)
        return " | "

    for quale, come in ((_TRATTO, tratto), (_FRA_DUE, tratto), (_TRATTINO, lambda m: tratto(m, 21)), (_FINO, fino), (_DAL_SOLO, da_li), (_IN_FILA, fila), (_DATA, una)):
        riga = quale.sub(come, riga)
    return giorni, riga, bool(lette), bool(strano)


def _ore(*x) -> tuple[float, float]:
    return tuple(int(h) + int(m or 0) / 60 for h, m in zip(x[::2], x[1::2]))


def _quanta_parte(riga: str) -> tuple[float, float] | None:
    """Da che ora a che ora e' chiuso, quel giorno. None = solo in parte, e non si sa quale."""
    riga = _GLI_ALTRI.sub(" ", riga)
    if re.search(r"\btutto il giorno\b|\btutta la giornata\b|\bintera giornata\b|\b(?:il|del) giorno (?:dopo|seguente|successivo)\b|\bl'indomani\b", riga):
        return 0.0, 24.0
    if m := _FRA.search(riga):
        return _ore(*(m.groups()[:4] if m[1] else m.groups()[4:]))
    if m := _CHIUDE_ALLE.search(riga):
        return *_ore(m[1], m[2]), 24.0
    if m := _DA_QUELL_ORA.search(riga):
        return *_ore(*(m.groups()[:2] if m[1] else m.groups()[2:])), 24.0
    if m := _RIAPRE.search(riga):
        return 0.0, *_ore(m[1], m[2])
    if m := re.search(rf"\b(?:chius\w|chiude) (?:\w+ ){{0,2}}?{_UNA_PARTE}|\b{_UNA_PARTE} (?:\w+ ){{0,2}}?(?:chius\w|e'? chius\w)", riga):
        return _PARTI[m[1] or m[2]]
    if m := re.search(rf"\bapert\w (?:solo |soltanto |solamente )?{_UNA_PARTE}", riga):
        return {"mattin": (13.0, 24.0), "sera": (0.0, 18.0), "serat": (0.0, 18.0)}.get(m[1])
    parti = set(re.findall(r"\b(mattin|pomerigg|serat?)\w*", riga))
    if parti and not (len(parti) == 1 and re.search(rf"(?:{_G}|{_M}|\d|\||solo) {_UNA_PARTE}", riga)) or re.search(r"\bdalle (?:ore )?\d|\bmezz[ao]", riga):
        return None
    return _PARTI[parti.pop()] if parti else (0.0, 24.0)


def _piana(scritta: str) -> str:
    """La riga in minuscolo e senza accenti, tenendo «è» diverso da «e»; «non è chiuso» diventa «aperto», «non è aperto» diventa «chiuso», «le iscrizioni si chiudono» diventa «scadono»."""
    t = " ".join(liscio(unicodedata.normalize("NFC", scritta).replace("è", "e'").replace("È", "e'")).split())
    t = re.sub(rf"(\d)[°º]?\sdi\s({_M})\b", r"\1 \2", re.sub(rf"\s?\(\s?{_G}\s?\)", "", t))
    t = re.sub(r"(\d)\s(gen|feb|mar|apr|mag|giu|lug|ago|sett?|ott|nov|dic)\b\.?", lambda m: f"{m[1]} {next(x for x in _MESI if x.startswith(m[2][:3]))}", t)
    return _ISCRIZIONI.sub("scadono", _NON_APERTO.sub("chiuso", _NON_CHIUSO.sub("aperto", t)))


def _pezzi(riga: str) -> list[tuple[bool, str]]:
    """[(chiuso?, le sue parole)]: «chiuso da lunedì 8 a lunedì 15 febbraio | e riapre martedì 16 febbraio»."""
    segni = sorted([(m.start(), True) for m in _CHIUSO.finditer(riga)] + [(m.start(), False) for m in _APERTO.finditer(riga)])
    fuori, prima = [], 0
    for (x, c1), (y, c2) in zip(segni, segni[1:]):
        dove = max((m.start() for m in _SEPARA.finditer(riga, x, y)), default=None)
        dopo = next((z for z, _c in segni if z > y), len(riga))
        if c1 != c2 or dove is not None and _DATA.search(riga, prima, dove) and _DATA.search(riga, dove, dopo):
            fuori.append((c1, riga[prima:(taglio := y if dove is None or dove < prima else dove)]))
            prima = taglio
    fuori.append((segni[-1][1] if segni else True, riga[prima:]))
    return [(c, x.strip(" ,;")) for c, pezzo in fuori for x in pezzo.split(";") if x.strip(" ,;")]


def _pasqua(d: datetime.date) -> datetime.date:
    from .da_stampare import pasqua
    return pasqua(d.year)


def _non_detti(resto: str, lette: bool, da: datetime.date, a: datetime.date) -> bool:
    """C'e' una chiusura che potrebbe cadere li' in mezzo, e i giorni non si capiscono."""
    mesi = {_MESI[((da.year * 12 + da.month - 1 + k) % 12)] for k in range((a.year - da.year) * 12 + a.month - da.month + 1)}
    if _GIORNO_SOLO.search(resto) or _A_ORE.search(resto):
        return True
    if lette:
        return any(m[1] in mesi for m in re.finditer(rf"\b(?:tutto|mese di|ad?|in|per) ({_M})\b", resto)) or bool(_ANCHE_OGNI.search(resto))
    if detti := set(re.findall(_M, resto)):
        return bool(detti & mesi)
    for parole, prima, dopo in ((r"carneval\w*|grasso|ceneri", -56, -40), (r"pasqu\w+", -7, 7)):
        if re.search(rf"\b(?:{parole})\b", resto):
            return any((p := _pasqua(d)) + datetime.timedelta(prima) <= a and p + datetime.timedelta(dopo) >= da for d in (da, a))
    if re.search(r"\b(?:natal\w+|capodanno|befana|epifania|invernal\w+)\b", resto):
        return any(datetime.date(y, 12, 20) <= a and datetime.date(y + 1, 1, 8) >= da for y in range(da.year - 1, a.year + 1))
    if re.search(r"\b(?:estat\w|estiv\w|ferragosto)\b", resto):
        return bool(mesi & set(_MESI[5:9]))
    return bool(_VAGO.search(resto))


def _ogni_settimana(pezzo: str, da: datetime.date, a: datetime.date) -> set[datetime.date] | None:
    """«Chiusa il lunedì», «il sabato e la domenica chiuso», «nei festivi»; in «lunedì-venerdì 9-22, sabato 9-13, domenica chiuso» solo la domenica. None = non si sa quali."""
    if re.search(r"\bfestiv[oi]\b(?! d)", pezzo) and not re.search(r"\be'? festivo\b|\bgiorno festivo\b", pezzo):
        return {d for d in _fila(da, a) if _festa(d) or d.weekday() == 6}
    detti = bool(_SETTIMANALE.search(pezzo))
    pezzo = " , ".join(x for c in pezzo.split(",") for x in ([c] if not _ORARIO.search(c) else [x for x in _ORARIO.split(c) if _CHIUSO.search(x)]))   # dove c'e' un orario e' aperto
    if detti and (not _SETTIMANALE.search(pezzo) or re.search(rf"\b(?:prim|second|terz|quart|ultim)[oa] {_G}", pezzo)):
        return None
    m = _DAL_AL.search(pezzo)
    x, y = (_SETTIMANA.index(m[1]), _SETTIMANA.index(m[2])) if m else (0, -1)
    quali = {k % 7 for k in range(x, y + 1 if y >= x else y + 8)} if m else {_SETTIMANA.index(g) for g in _SETTIMANALE.findall(pezzo)}
    if quali and re.search(rf"\b{_M}\b", pezzo):   # «chiuso il lunedì ad agosto»: toglieva tutti i lunedì dell'estate (1/1/2027)
        mesi = _mesi_interi(" ".join(re.sub(rf"\b(?:(?:il|tutti i|ogni|i|la|di|e|nei|solo) )*{_G}\b", " ", pezzo).split()), da, a)
        return {d for d in mesi if d.weekday() in quali} if mesi else set() if not set(re.findall(_M, pezzo)) & {_MESI[d.month - 1] for d in _fila(da, a)} else None
    return {d for d in _fila(da, a) if d.weekday() in quali}


def _della_riga(riga: str, da: datetime.date, a: datetime.date, piano: str) -> list[tuple[set[datetime.date], tuple[float, float] | None]] | None:
    """Le chiusure di una riga: [(i giorni, le ore)]. None = ce n'e' una che non si capisce."""
    if m := _TRANNE.search(riga):   # «aperto tutti i giorni tranne il 9 febbraio»: quel giorno e' chiuso. «Chiuso tranne il 9»: non si sa quando
        prima, dopo = riga[:m.start()], riga[m.end():]
        if _DATA.search(dopo) or _SETTIMANALE.search(dopo):
            if _CHIUSO.search(prima) or not _APERTO.search(prima):
                return None
            riga = f"{prima}, chiuso{dopo}"
    pezzi, largo = _pezzi(riga), datetime.timedelta(200)
    date_riapre = {d for c, x in pezzi if not c and _RIPRENDE.search(x) for d in _giorni_scritti(x, da - largo, a + largo)[0]}
    riapre = min((d for d in date_riapre if d > da), default=None)
    voci, aperti = [], set()
    for chiuso, pezzo in pezzi:
        giorni, resto, lette, strano = _giorni_scritti(pezzo, da, a, riapre)
        if not chiuso:
            if giorni and _SOLO_APERTO.search(pezzo):
                voci.append([giorni, pezzo, pezzo])
            elif not lette and voci:
                voci[-1][1] += " " + pezzo   # «, si riapre alle 14»
            aperti = giorni
            continue
        if strano:
            return None
        if not lette and not giorni and (mesi := _mesi_interi(pezzo, da, a)):
            voci.append([mesi, "chiuso", pezzo])
            continue
        if not lette and not giorni:
            if (giorni := _ogni_settimana(pezzo, da, a)) is None:
                return None
            if giorni:
                voci.append([giorni, pezzo, pezzo])
            elif date_riapre:   # «chiuso per ferie, riapriamo il 20 gennaio»
                if riapre and (riapre - da).days > VICINO:
                    return None
                voci += [[_fila(da, min(a, riapre - datetime.timedelta(1))), "chiuso", pezzo]] if riapre else []
            elif aperti and _quanta_parte(pezzo) != (0.0, 24.0):   # «sabato 16 aperto dalle 9 alle 12, chiuso il pomeriggio»
                voci.append([aperti, pezzo, pezzo])
            elif _non_detti(resto, lette, da, a):
                return None
            elif voci:
                voci[-1][1] += " " + pezzo
            continue
        if _non_detti(resto, lette, da, a):
            return None
        voci.append([giorni, resto, pezzo])
    fuori = [(g, None if _di_un_altro_posto(suo, piano) else _quanta_parte(x)) for g, x, suo in voci if g]
    if riapre and fuori and (ultimo := max((d for g, _o in fuori for d in g if d < riapre), default=None)) and (riapre - ultimo).days > 1:
        fuori.append((_fila(ultimo + datetime.timedelta(1), min(a, riapre - datetime.timedelta(1))), None))   # «chiuso fino a venerdì, riapre martedì»: e lunedì?
    return fuori


def _di_un_altro_posto(riga: str, piano: str) -> bool:
    """«La segreteria è chiusa», «la palestra è chiusa» e il corso e' in piscina."""
    luoghi, suoi = set(_LUOGHI.findall(riga)), set(_LUOGHI.findall(piano))
    return any(x not in piano for x in _ALTRI_POSTI.findall(riga)) or bool(luoghi and suoi and not luoghi & suoi)


def chiusure(testo, da: datetime.date, a: datetime.date, piano: str = "") -> list[tuple[set[datetime.date], tuple[float, float] | None, str]] | None:
    """[(i giorni, le ore in cui e' chiuso, la frase com'e' scritta)]. Ore None = non si sa se tocca la lezione. None = c'e' una chiusura che non si capisce, e allora non si conta."""
    testo = re.sub(r"\b((?:19|20)\d\d)-(\d\d)-(\d\d)\b", r"\3/\2/\1", str(testo or "")[:200_000])
    anni = set(map(int, re.findall(r"\b20\d\d\b", testo)))
    vecchio = bool(anni) and not anni & set(range(da.year, a.year + 1))   # «Chiusure 2026: 9 febbraio», e si parla del 2027
    fuori, sotto = [], 0   # sotto al titolo «Giorni di chiusura»: 1 = di sicuro, 2 = in mezzo c'e' stata una riga che non era un giorno
    for scritta in re.split(r"\n|(?<=[a-zà-ù)\d][.;])\s+(?=[A-ZÀ-Ý])", testo)[:4000]:
        riga, dubbio = _piana(scritta[:2000]), vecchio
        if not riga:
            continue
        frase, ha_data = " ".join(scritta.split())[:160], bool(_DATA.search(riga) or _TRATTO.search(riga))
        if _TITOLO.search(riga) and not ha_data and not _giorni_scritti(riga, da, a)[2]:
            sotto = 1
            continue
        if _CAMBIA.search(riga) and ha_data:
            fuori.append((_giorni_scritti(riga, da, a)[0], None, frase))
            continue
        if not _CHIUSO.search(riga) and not (_TRANNE.search(riga) and _APERTO.search(riga)) and not _SOLO_APERTO.search(riga):
            if not sotto or _APERTO.search(riga) and ha_data:
                continue
            if not ha_data:
                if _COMINCIA_COL_GIORNO.search(riga) and _non_detti("il " + riga.lstrip("-*•–—· "), False, da, a):
                    return None
                sotto = 0 if riga.endswith(".") else 2
                continue
            dubbio = dubbio or sotto == 2
        if (trovate := _della_riga(riga, da, a, piano)) is None:
            return None
        fuori += [(giorni, None if dubbio else ore, frase) for giorni, ore in trovate if giorni]
    return fuori


def _festa(d: datetime.date) -> str:
    from .da_stampare import feste
    return feste(d.year).get(d, "")


def _che_cosa_toglie(piano: str) -> tuple[bool, bool]:
    """(si capisce quali lezioni vuole?, toglie anche i festivi?). «Saltando le chiusure» si sa fare, «una settimana sì e una no» no."""
    if _NON_TUTTE.search(piano):
        return False, False
    festivi = False
    for m in _TOGLIE.finditer(piano):
        if _I_FESTIVI.search(m[1]):
            festivi = True
        elif not _LE_CHIUSURE.search(m[1]) and _SUL_TEMPO.search(m[1]):
            return False, False
    return True, festivi


def conta(chiesto, documenti: dict, oggi: datetime.date | None = None) -> dict | None:
    """{"giorni": [...], "saltano": [(giorno, perche')], "restano": [(giorno, perche')], "incerti": […]}. None = non e' un calendario con delle chiusure."""
    piano = " ".join(liscio(_in_cifre(str(chiesto or "")[:6000])).split())
    if not (giorni := _giorni_della_settimana(piano)) or not (tratto := _da_quando_a_quando(piano, oggi or datetime.date.today())):
        return None
    da, a = tratto
    tutti = [d for n in range((a - da).days + 1) if (d := da + datetime.timedelta(n)).weekday() in giorni]
    if not 3 <= len(tutti) <= MASSIMO:
        return None
    chiaro, festivi = _che_cosa_toglie(piano)
    if not chiaro:
        return None
    ore, perche, peso = _quando(piano), {}, {False: 0, None: 1, True: 2}
    for testo in documenti.values():   # non la richiesta: «saltando i giorni di chiusura» non e' un avviso
        if (trovate := chiusure(testo, da, a, piano)) is None:
            return None
        for chiusi, quali, frase in trovate:
            for d in chiusi & set(tutti):
                tocca = None if quali is None or quali != (0.0, 24.0) and ore is None else ore is None or ore[0] < quali[1] and ore[1] > quali[0]
                if d not in perche or peso[tocca] > peso[perche[d][0]]:
                    perche[d] = (tocca, frase)
    if not perche:
        return None
    feste = [(d, _festa(d)) for d in tutti if _festa(d) and perche.get(d, (False,))[0] is not True]
    if festivi:
        perche |= {d: (True, nome) for d, nome in feste}
    di = lambda come: [(d, perche[d][1]) for d in tutti if d in perche and perche[d][0] is come]  # noqa: E731
    if len(di(True)) * 2 > len(tutti):
        return None   # piu' di meta' delle lezioni saltate: e' piu' facile che l'avviso si sia letto male
    return {"giorni": [d for d in tutti if perche.get(d, (False,))[0] is not True], "saltano": di(True), "restano": di(False), "incerti": di(None), "feste": [] if festivi else feste, "da": da, "a": a}


_CORTI = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")


def _detto(d: datetime.date) -> str:
    return f"{_CORTI[d.weekday()]} {d:%d/%m/%Y}"


def nota(stato: dict, chiesto, testi: dict) -> str:
    """Sotto al documento con le chiusure."""
    avvisi = [d for d, t in testi.items() if _CHIUSO.search(_piana(str(t)[:60_000]))]
    if not avvisi and not stato.get("giorni_aperti"):
        return ""
    prima, c = stato.pop("giorni_aperti", None), None if set(avvisi) & set(stato.get("letti_a_meta") or ()) else conta(chiesto, {**testi, **dentro_i_documenti.interi(stato)})
    if not c:
        return ""   # e se l'avviso letto adesso non si capisce, non vale piu' neanche il conto di prima
    stato["giorni_aperti"] = c
    if c == prima:
        return ""
    righe = [f"\n\nGIORNI GIA' CONTATI da Jack con un programma, dal {c['da']:%d/%m/%Y} al {c['a']:%d/%m/%Y}, tolti quelli di chiusura. Sono {len(c['giorni'])}: {', '.join(map(_detto, c['giorni']))}."]
    if c["saltano"]:
        righe.append("SALTANO: " + "; ".join(f"{_detto(d)} («{p}»)" for d, p in c["saltano"]) + ".")
    if c["restano"]:
        righe.append("RESTANO, perche' in quelle ore e' aperto: " + "; ".join(f"{_detto(d)} («{p}»)" for d, p in c["restano"]) + ".")
    if c["incerti"]:
        righe.append("DA DIRE all'utente, perche' non si sa se in quelle ore la lezione si fa: " + "; ".join(f"{_detto(d)} («{p}»)" for d, p in c["incerti"]) + ".")
    if c.get("feste"):
        righe.append("SONO FESTE, e l'avviso non dice se e' chiuso (dillo all'utente): " + "; ".join(f"{_detto(d)} ({p})" for d, p in c["feste"]) + ".")
    testo = "\n".join(righe) + "\nUsa questi, cosi' come sono."
    stato.setdefault("letti_pc", []).append(testo)
    return testo


_IN_CASELLA = re.compile(rf"^\W*(?:(?:{_G}|lun|mar|mer|gio|ven|sab|dom)\.?,?\s)?(?:(\d{{1,2}})[/.-](\d{{1,2}})(?:[/.-](\d{{4}}|\d\d))?|((?:19|20)\d\d)-(\d\d)-(\d\d)(?:[t ]00:00(?::00)?)?|(\d{{1,2}})\s({_M}|{'|'.join(m[:3] for m in _MESI)})\.?(?:\s((?:19|20)\d\d))?)(?:\s(?:{_G}))?\W*$")


def _data_di(v, c: dict) -> datetime.date | None:
    """La data scritta in una casella, e nient'altro."""
    m = _IN_CASELLA.match(" ".join(liscio(str(v or ""))[:60].split()))
    if not m:
        return None
    g, mese, anno = (m[1], int(m[2]), m[3]) if m[1] else (m[6], int(m[5]), m[4]) if m[4] else (m[7], next(i for i, x in enumerate(_MESI, 1) if x.startswith(m[8])), m[9])
    anno = anno and (anno if len(anno) == 4 else "20" + anno)
    return next((d for y in ([anno] if anno else (c["da"].year, c["a"].year)) if (d := _giorno(g, mese, y)) and c["da"] <= d <= c["a"]), None)


_NON_SI_FA = re.compile(r"\b(?:chius\w|salt\w|festa|no|niente|nessuna|sospes\w|vacanza)\b")


def _testi(a) -> list[str]:
    fuori, da_vedere = [], [a]
    while da_vedere and len(fuori) < 200:
        x = da_vedere.pop()
        for k, v in (list(x.items()) if isinstance(x, dict) else list(enumerate(x)) if isinstance(x, list) else [])[:400]:
            if isinstance(v, str) and k in ("testo", "contenuto", "text", "content") and v.count("\n") >= 2:
                fuori.append(v[:200_000])
            elif isinstance(v, (dict, list)):
                da_vedere.append(v)
    return fuori


def _in_cima(riga: str, c: dict) -> datetime.date | None:
    """«- Martedì 9 febbraio: dalle 18 alle 20»: la data con cui comincia la riga."""
    t = " ".join(liscio(riga[:120]).split()).lstrip("-*•–—| \t")
    m = _DATA.match(t) or re.match(rf"(?:{_G}|lun|mar|mer|gio|ven|sab|dom)\.?,? (?=\d)", t) and _DATA.match(t, re.match(rf"(?:{_G}|lun|mar|mer|gio|ven|sab|dom)\.?,? ", t).end())
    return _data_di(t[:m.end()], c) if m else None


_VUOTA = re.compile(r"^[\s_.…·☐□◻-]*$")


def _tabelle(a) -> list[tuple[object, str | int]]:
    """Dove stanno le tabelle dentro agli argomenti: [(chi la tiene, la chiave)]."""
    fuori, da_vedere = [], [a]
    while da_vedere and len(fuori) < 30:
        x = da_vedere.pop()
        voci = list(x.items()) if isinstance(x, dict) else list(enumerate(x)) if isinstance(x, list) else []
        for k, v in voci[:400]:
            if isinstance(v, list) and len(v) > 1 and (all(isinstance(r, list) for r in v) or all(isinstance(r, dict) for r in v)) and k in ("righe", "rows", "tabella", "table", "dati", "data", "valori"):
                fuori.append((x, k))
            elif isinstance(v, (dict, list)):
                da_vedere.append(v)
    return fuori


def _pulita(t: list, c: dict, via: set) -> tuple[list, list[datetime.date], list[datetime.date]]:
    """(la tabella senza i giorni chiusi, quelli tolti, quelli che restano da togliere a mano perche' li' c'e' scritto qualcosa)."""
    tolti, pieni = [], []
    if isinstance(t[0], dict):
        chiavi = {k: d for r in t for k in r if (d := _data_di(k, c)) in via}
        for k, d in chiavi.items():
            (tolti if all(_VUOTA.match(str(r.get(k) if r.get(k) is not None else "")) for r in t) else pieni).append(d)
        buone = [{k: v for k, v in r.items() if chiavi.get(k) not in tolti} for r in t] if tolti else t
        celle = lambda r: list(r.values())  # noqa: E731
    else:
        testa = next((i for i, r in enumerate(t[:4]) if sum(_data_di(v, c) is not None for v in r) >= 3), None)
        buone = t
        if testa is not None:
            posti = {j: d for j, v in enumerate(t[testa]) if (d := _data_di(v, c)) in via}
            for j, d in posti.items():
                sotto = [str(r[j]) for i, r in enumerate(t) if i > testa and j < len(r) and r[j] is not None]
                (tolti if all(_VUOTA.match(v) for v in sotto) else pieni).append(d)
            togliere = {j for j, d in posti.items() if d in tolti}
            lungo = len(t[testa])
            buone = [[v for j, v in enumerate(r) if j not in togliere] if len(r) == lungo or i == testa else r for i, r in enumerate(t)] if togliere else t
        celle = lambda r: r  # noqa: E731
    fuori = []
    for r in buone:
        date = [d for v in celle(r) if (d := _data_di(v, c))]
        if len(date) == 1 and date[0] in via and len(celle(r)) < 12:
            altro = [str(v) for v in celle(r) if v is not None and _data_di(v, c) is None and not _VUOTA.match(str(v)) and not re.fullmatch(rf"(?:{_G}|\W)*", liscio(str(v)))]
            if not altro:
                tolti.append(date[0])
                continue
            if not any(_NON_SI_FA.search(liscio(x)) for x in altro):
                pieni.append(date[0])
        fuori.append(r)
    return fuori, tolti, pieni


def togli(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza i giorni chiusi, che cosa dire sotto al file fatto, il rifiuto). Il rifiuto una volta sola."""
    c = stato.get("giorni_aperti")
    if not c or not isinstance(a, dict) or _LI_VUOLE.search(liscio(estranei.intera(stato))):
        return a, "", ""
    via, tolti, pieni, mancano, nel_file = {d for d, _p in c["saltano"]}, [], [], [], set()
    forse = {d for d, _p in [*c["incerti"], *c.get("feste", ())]}   # se l'AI li ha lasciati fuori puo' avere ragione lei
    try:
        nuovo = json.loads(json.dumps(a, ensure_ascii=False))
    except (TypeError, ValueError):
        return a, "", ""
    for chi, k in _tabelle(nuovo):
        t = chi[k]
        ci_sono = {d for r in t for v in ([*r, *r.values()] if isinstance(r, dict) else r) if (d := _data_di(v, c))}
        if len(ci_sono & {*c["giorni"], *via}) < 3 or len(ci_sono - {*c["giorni"], *via}) > len(ci_sono) / 4:
            continue   # non e' il calendario di quei giorni
        chi[k], suoi, resta = _pulita(t, c, via)
        tolti, pieni, nel_file = tolti + suoi, pieni + resta, nel_file | ci_sono - set(suoi)
        ordine = [d for d in c["giorni"] if min(ci_sono) <= d <= max(ci_sono)]
        mancano += [d for d in ordine if d not in ci_sono and d not in forse]
    for testo in _testi(nuovo):   # un elenco scritto in un Word: una riga per giorno
        righe = [(r, d) for r in testo.split("\n")[:2000] if (d := _in_cima(r, c))]
        if len({d for _r, d in righe} & {*c["giorni"], *via}) >= 3:
            pieni += [d for r, d in righe if d in via and not _NON_SI_FA.search(liscio(r))]
            ci_sono = {d for _r, d in righe}
            mancano += [d for d in c["giorni"] if min(ci_sono) <= d <= max(ci_sono) and d not in ci_sono and d not in forse]
    firma = tuple(map(str, sorted({*pieni, *mancano})))
    if firma and firma not in stato.setdefault("giorni_chiusi_detti", []):   # non «giorni_detti»: e' il segno di giorno_per_giorno.py, ed e' un True
        stato["giorni_chiusi_detti"].append(firma)
        che = ([f"ci sono dei giorni in cui e' chiuso: {', '.join(_detto(d) for d in sorted(set(pieni)))}"] if pieni else []) + ([f"mancano questi: {', '.join(_detto(d) for d in sorted(set(mancano)))}"] if mancano else [])
        return a, "", f"NON CREATO: in quel calendario {' e '.join(che)}. I giorni giusti sono {len(c['giorni'])}: {', '.join(map(_detto, c['giorni']))}. Rifai la stessa chiamata con questi, e il resto uguale." + (f" Questi invece mettili o lasciali fuori tu, perche' non si sa se e' chiuso: {', '.join(_detto(d) for d in sorted(forse))}." if forse else "")
    if not tolti:
        return a, "", ""
    tolti = sorted(set(tolti))
    return nuovo, f"\n(Dall'app: ho tolto {', '.join(map(_detto, tolti))}, perche' in quelle ore e' chiuso. I giorni nel file sono {len(nel_file)}: nella risposta di' questo numero.)", ""
