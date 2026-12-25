"""Medie, valori piu' alti e piu' bassi, «quante volte sopra 140»: di una tabella letta li fa il programma, non un'AI (25/12/2026).

Provando Jack con un'AI vera: «la media della mia pressione di dicembre, la massima e la minima, e quante volte la massima e' andata sopra 140». Il documento giusto l'aveva letto; di sedici misure ha
detto 135 invece di 134, contando anche quella con scritto «non vale», e sette volte sopra 140 invece di tre.
- nota(): i conti gia' fatti sulle righe che ha chiesto (il mese, la settimana, «di matematica»), da mettere sotto al testo letto;
- a_mente(): sta per rispondere con un altro numero (fine_lavoro.py lo rimanda a rifarlo);
- verita(): se lo ridice, il numero giusto lo mette il codice.
Una tabella di Word, un foglio Excel, un CSV, o un elenco scritto a mano («4/12 142/86 mal di testa»). Solo regole, niente AI. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import datetime
import re
from decimal import ROUND_HALF_UP, Decimal

from . import chat_indietro, chi_parla, conti_detti, conti_giusti, date_campo, del_gruppo, somme
from .quale_riga import liscio

_I = re.IGNORECASE
_RIGHE, _COLONNE = 20_000, 6

# ---- che cosa vuole sapere

_MEDIA = re.compile(r"(?<!scuola )(?<!scuole )(?<!social )(?<!terza )(?<!seconda )(?<!prima )(?<!licenza )\bmedi[aeo]\b(?! (?:evo|oriente|termine|periodo)\b)|\bmediamente\b|\baverages?\b|\bmean\b|\bdurchschnitt\w*|\bim schnitt\b|\bmoyennes?\b|\bpromedios?\b")
_ESTREMI = re.compile(r"\b(?:massim|minim)[oaie]\b|\bpiu (?:alt|bass|grand|piccol|fredd|cald|lung|cort|pesant|legger|car|economic|vecchi|giovan|fort|lent|veloc|rapid)\w{0,3}\b|\brecord\b|\b(?:highest|lowest|max|min|maximum|minimum|largest|smallest"
                      r"|biggest|hottest|coldest|longest|shortest|oldest|youngest)\b|\b(?:hochst|niedrigst|grosst|kleinst|langst|kurzest)\w{0,4}\b|\bplus (?:haut|bas|grand|petit|chaud|froid|long|court)\w{0,2}\b|\bmas (?:alt|baj|grand|pequen|larg|cort)\w{0,2}\b"
                      r"|\bmais (?:alt|baix|long|curt)\w{0,2}\b")
_IN_TUTTO = re.compile(r"\bin tutto\b|\btotal\w*|\bsomm[aei]\w{0,4}\b|\bcomplessiv\w*|\bquanto (?:ho|abbiamo|hanno|ha|avro|dev\w+) (?:speso|incassato|pagato|guadagnato|preso|spend\w*|pag\w*)\b|\bhow much\b|\bsum\b|\bsumme\b|\binsgesamt\b|\bau total\b|\ben total\b|\bsuma\b|\bsoma\b")
_QUANTE = re.compile(r"\bquant[eio]\b|\bquali\b|\bin che giorn\w+|\bcont\w{1,5}\b|\belenc\w+|\bhow (?:many|often)\b|\bwhich\b|\bcount\b|\bwie (?:viele\w?|oft)\b|\bwelche\w?\b|\bcombien\b|\bquel(?:le)?s\b|\bcuant[ao]s\b|\bquant[ao]s\b")
_OGNUNO = re.compile(r"\b(?:ogni|ognun[oa]|ciascun[oa]?|a testa|per (?:materia|persona|mese|categoria|tipo|citta|cliente|reparto|alunno|giocatore)|each|every|per person|jede\w?|pro (?:person|monat)|chaque|par (?:mois|personne)|cada|por (?:mes|persona|pessoa))\b")
_AL_GIORNO = re.compile(r"\b(?:al|per|ogni) giorno\b|\bgiornalier[aeo]\b|\bper day\b|\b(?:a|each|every) day\b|\bdaily\b|\bpro tag\b|\btaglich\w*|\bpar jour\b|\bpor dia\b|\bal dia\b|\bao dia\b")
_AL_MESE = re.compile(r"\b(?:al|per|ogni) mese\b|\bmensil[ei]\b|\bper month\b|\b(?:a|each|every) month\b|\bmonthly\b|\bpro monat\b|\bmonatlich\w*|\bpar mois\b|\bpor mes\b|\bal mes\b|\bao mes\b")
_MESE_PER_MESE = re.compile(r"\bmese per mese\b|\b(?:di|per|in) (?:ogni|ciascun) mese\b|\bmonth by month\b|\b(?:for|in|of) each month\b|\bmonat fur monat\b|\bmois par mois\b|\bmes (?:a|por) mes\b")
_ALTRI_GIRI = re.compile(r"\b(?:alla|per|ogni) settimana\b|\bsettimanal[ei]\b|\ball'anno\b|\bannu[ao]\b|\bper (?:week|year)\b|\bweekly\b|\bpro (?:woche|jahr)\b|\bpar (?:semaine|an)\b|\bpor semana\b|\ba la semana\b|\bpor ano\b|\ball'ora\b|\bper hour\b")

_UN_N = r"(?:€ ?|\$ ?|£ ?)?(\d{1,3}(?:\.\d{3})+(?:,\d{1,3})?|\d{1,7}(?:[.,]\d{1,3})?)"
_NON_UNA_MISURA = r"(?![\d/:]|[.,]\d| ?(?:volt[ae]|times?|mal|fois|veces|vezes|°? ?(?:di |de |of )?(?:" + "|".join(sorted((m for m in del_gruppo._MESE if len(m) > 2), key=len, reverse=True)) + r"))\b)"
_ARTICOLO = r"(?: (?:a|ai|al|alla|alle|agli|i|il|la|le|lo|gli|di|dei|del|the|les|los|las|os|as|quota))?"
_SOGLIE = (
    ("<=", re.compile(rf"\b(?:al massimo|non piu di|non oltre|at most|no more than|not more than|hochstens|nicht mehr als|au plus|pas plus de|como mucho|no mas de|no maximo|nao mais de){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    ("<=", re.compile(rf"(?<![\d.,/:]){_UN_N}(?: [a-z€°%]{{1,8}})? (?:o meno|o sotto|e sotto|or (?:less|below|under)|oder weniger|ou moins|o menos|ou menos)\b")),
    (">=", re.compile(rf"\b(?:almeno|non meno di|at least|not less than|no less than|mindestens|au moins|al menos|por lo menos|pelo menos){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    (">=", re.compile(rf"(?<![\d.,/:]){_UN_N}(?: [a-z€°%]{{1,8}})? (?:o piu|e piu|o oltre|e oltre|o sopra|in su|or (?:more|above|over|higher)|and (?:over|above|more)|oder mehr|ou plus|o mas|ou mais)\b")),
    (">", re.compile(r"\b(?:sopra|oltre|superior[ei]|maggior[ei]|piu(?: (?:alt|grand|fort|lung|pesant)\w{1,2})?|superat[oaie]|supera(?:no|va|vano)?|passat[oaie]|above|over|more than|(?:greater|higher|larger|longer) than|exceed(?:s|ed|ing)?|uber|mehr als"
                     rf"|(?:hoher|grosser|langer) als|au-dessus de|plus de|superieure?s? a|depass\w{{1,5}}|encima de|mas de|superior(?:es)? a|mayor(?:es)? (?:de|que)|acima de|mais de|maior(?:es)? (?:de|que)){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    ("<", re.compile(r"\b(?:sotto|inferior[ei]|minor[ei]|meno|piu (?:bass|piccol|cort|legger)\w{1,2}|sces[oaie]|below|under|(?:less|lower|smaller|shorter) than|unter|weniger als|(?:niedriger|kleiner|kurzer) als|en dessous de|au-dessous de|moins de|inferieure?s? a"
                     rf"|debajo de|menos de|inferior(?:es)? a|menor(?:es)? (?:de|que)|abaixo de){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
)
_CONFRONTA = {">": lambda v, n: v > n, "<": lambda v, n: v < n, ">=": lambda v, n: v >= n, "<=": lambda v, n: v <= n}
_SI_DICE = {">": "sopra {}", "<": "sotto {}", ">=": "da {} in su", "<=": "da {} in giu'"}


def _soglie(chiesto: str) -> list[tuple[str, float, int]]:
    """[(segno, numero, dove sta)]: «sopra 140», «almeno 6», «più di ottomila passi». «Non più di 10» non e' anche «più di 10»."""
    t, fuori = liscio(conti_detti.cifre(chiesto[:4000])), {}
    for segno, cerca in _SOGLIE:
        for m in cerca.finditer(t):
            dove = m.start(1)
            if dove not in fuori:
                try:
                    fuori[dove] = (segno, conti_giusti.numero(m[1]), dove)
                except ValueError:
                    continue
    return [fuori[d] for d in sorted(fuori)][:3]


def vuole(chiesto) -> bool:
    """Una media, il valore piu' alto o piu' basso, o quante volte sopra o sotto un numero."""
    if not isinstance(chiesto, str):
        return False
    t = liscio(chiesto[:4000])
    return bool(_MEDIA.search(t) or _ESTREMI.search(t) or _QUANTE.search(t) and _soglie(chiesto))


def anche_il_totale(chiesto) -> bool:
    return bool(_IN_TUTTO.search(liscio(str(chiesto or "")[:4000])))


# ---- le date

_CON_LE_BARRE = re.compile(r"(?:[^\W\d]{2,10}\.?,? )?(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}|\d{2}))?(?:[ T,]{1,2}\D{0,8}\d{1,2}(?:[:.]\d{2}){0,2}[^\d]{0,12})?")
_COI_PUNTI = re.compile(r"(?:[^\W\d]{2,10}\.?,? )?(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})?(?: \d{1,2}[:.]\d{2})?")
_ISO = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].{0,20})?")
_COL_NOME = re.compile(r"(?:[^\W\d]{2,10}\.?,? )?\d{1,2}(?:°|º|\.|st|nd|rd|th)?[ -](?:di |de |of )?[^\W\d]{3,10}\.?,?(?:[ -](?:del |de )?\d{4})?|[^\W\d]{3,10}\.? \d{1,2}(?:st|nd|rd|th)?(?:,? \d{4})?", _I)


def _date(celle: list[str]) -> list[tuple[int | None, int, int] | None]:
    """(anno o None, mese, giorno) di ogni casella. «03/10» e' il 3 ottobre, a meno che nella stessa colonna ci sia un «10/25»."""
    con_barre = [_CON_LE_BARRE.fullmatch(c) or _COI_PUNTI.fullmatch(c) if 0 < len(c) <= 40 else None for c in celle]
    mese_prima = any(m and int(m[2]) > 12 >= int(m[1]) for m in con_barre) and not any(m and int(m[1]) > 12 for m in con_barre)
    fuori, gia = [], {}
    for c, m in zip(celle, con_barre):
        g = None
        if m:
            a, b = (int(m[2]), int(m[1])) if mese_prima else (int(m[1]), int(m[2]))
            g = (date_campo._anno(m[3] or ""), b, a)
        elif len(c) <= 40 and (m := _ISO.fullmatch(c)):
            g = (int(m[1]), int(m[2]), int(m[3]))
        elif 4 <= len(c) <= 40 and _COL_NOME.fullmatch(c):
            if c not in gia:
                gia[c] = next(iter(date_campo._giorni(c, None)), None)
            g = gia[c]
        fuori.append(g if g and 1 <= g[1] <= 12 and 1 <= g[2] <= 31 else None)
    return fuori


def _oggi() -> datetime.date:
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("Europe/Rome")).date()


_QUESTO = r"(?:questo|questa|this|diese[nrsm]?|cet?|cette|est[ea])"
_MESE = r"(?:mese|month|monats?|mois|mes)"
_SETTIMANA = r"(?:settimana|week|woche|semaine|semana)"
_ANNO = r"(?:anno|year|jahr|annee|ano)"
_SCORSO = r"(?:scors[oa]|passat[oa]|last|letzte[nrs]?|vergangene[nrs]?|dernier|derniere|pasad[oa]|passad[oa])"
_ULTIMI = re.compile(r"\b(?:ultim[aieo]|last|past|letzte[nrs]?|derniere?s?|ultim[oa]s?) (?:(\d{1,3}) )?(giorn[oi]|days?|tage?n?|jours?|dias?|settiman[ae]|weeks?|wochen?|semaines?|semanas?|mes[ei]|months?|monate?n?|mois|mes(?:es)?)\b|\b(\d{1,3}) derniere?s? (jours?|semaines?|mois)\b")
_UN_PEZZO = re.compile(r"\b(?:prim[aeio]|second[aeio]|terz[aeio]|quart[aeio]|ultim[aeio]|first|second|third|last|erste[nr]?|letzte[nr]?|premiere?s?|derniere?s?|primer[ao]?s?|ultim[ao]s?|primeir[ao]s?) (?:\w{1,12} )?(?:settiman\w*|giorn\w*|quindicin\w*|meta|weeks?|days?|half"
                       r"|wochen?|tage?n?|halfte|semaines?|jours?|semanas?|dias?|mitad|metade)\b")
_DAL = re.compile(r"\b(?:dal|dall'|da|dopo il|from|since|after|seit|ab|vom|depuis|desde|du|a partir (?:dal|del?))\s?(?:il |the |dem |le |el |o )?$")
_FINO_AL = re.compile(r"\b(?:(?:fino|sino) al?l?'?|entro il|prima del|until|till|before|by|bis(?: zum)?|vor dem|jusqu'au|avant le|hasta(?: el)?|antes del|ate(?: o)?|antes de)\s?$")
_SOLO_ANNO = re.compile(r"\b(?:nel|del|dell'anno|anno|in|for|of|im jahr|jahr|en|em|de) (20\d\d)\b")


def _periodo(chiesto: str, oggi: datetime.date, date: list):
    """(com'e' detto, le righe di quel periodo); None = non ne dice uno; False = lo dice in un modo che qui non si capisce, e allora i conti valgono per tutte le righe e si dice."""
    t = liscio(chiesto[:4000])
    piene = [(i, d) for i, d in enumerate(date) if d]

    def intero(d) -> datetime.date | None:
        """Il giorno vero: senza anno e' l'ultimo che c'e' stato."""
        anni = (d[0],) if d[0] else (oggi.year, oggi.year - 1)
        return next((x for a in anni if (x := date_campo._data(a, d[1], d[2])) and (d[0] or x <= oggi)), None)

    def fra(dal, al):
        return [i for i, d in piene if (x := intero(d)) and dal <= x <= al]
    if _UN_PEZZO.search(t) and not _ULTIMI.search(t):
        return False
    if m := _ULTIMI.search(t):
        quanti, cosa = int(m[1] or m[3] or 1), m[2] or m[4]
        giorni = quanti * (1 if re.match(r"giorn|day|tag|jour|dia", cosa) else 7 if re.match(r"sett|week|woch|sem", cosa) else 30)
        return m[0], fra(oggi - datetime.timedelta(giorni), oggi)
    lunedi, primo = oggi - datetime.timedelta(oggi.weekday()), oggi.replace(day=1)
    if re.search(rf"\b{_QUESTO} {_MESE}\b", t):
        return "questo mese", fra(primo, oggi)
    if re.search(rf"\b{_SCORSO} {_MESE}\b|\b{_MESE} {_SCORSO}\b", t):
        fine = primo - datetime.timedelta(1)
        return "il mese scorso", fra(fine.replace(day=1), fine)
    if re.search(rf"\b{_QUESTO} {_SETTIMANA}\b", t):
        return "questa settimana", fra(lunedi, oggi)
    if re.search(rf"\b{_SCORSO} {_SETTIMANA}\b|\b{_SETTIMANA} {_SCORSO}\b", t):
        return "la settimana scorsa", fra(lunedi - datetime.timedelta(7), lunedi - datetime.timedelta(1))
    if re.search(rf"\bquest'? ?anno\b|\b{_QUESTO} {_ANNO}\b", t):
        return "quest'anno", fra(oggi.replace(month=1, day=1), oggi)
    if re.search(rf"\b{_SCORSO} {_ANNO}\b|\b{_ANNO} {_SCORSO}\b", t):
        return "l'anno scorso", fra(datetime.date(oggi.year - 1, 1, 1), datetime.date(oggi.year - 1, 12, 31))
    dette = [(m, g) for m in chat_indietro._DATA.finditer(t) if (g := chat_indietro._date(m[0], oggi))]
    if m := chat_indietro._DUE_GIORNI.search(t):   # «dal 10 al 20 dicembre»
        if len(due := chat_indietro._date(t[m.start():m.end() + 20], oggi)) == 2:
            return f"dal {due[0].day}/{due[0].month} al {due[1].day}/{due[1].month}", fra(min(due), max(due))
        return False
    if len(dette) == 2 and re.fullmatch(r"\s?(?:al|a|all'|to|and|e|bis|zum|bis zum|au|et|y|hasta(?: el)?|ao|ate(?: o)?|-|–)\s?(?:il |the |el |le )?", t[dette[0][0].end():dette[1][0].start()]):
        a, b = dette[0][1][0], dette[1][1][0]
        return f"dal {a.day}/{a.month} al {b.day}/{b.month}", fra(min(a, b), max(a, b))
    if len(dette) == 1:
        m, (g, *_r) = dette[0]
        if _DAL.search(t[max(0, m.start() - 24):m.start()]):
            return f"dal {g.day}/{g.month}", fra(g, oggi)
        if _FINO_AL.search(t[max(0, m.start() - 24):m.start()]):
            return f"fino al {g.day}/{g.month}", fra(datetime.date.min, g)
    if dette and not _solo_un_impegno(t, dette):
        return False
    mesi = [(n, dove) for n, dove in del_gruppo._mesi_in(chiesto[:4000]) if not any(m.start() <= dove < m.end() for m, _g in dette)]
    if not mesi:
        if m := _SOLO_ANNO.search(t):
            return m[1], [i for i, d in piene if d[0] == int(m[1])]
        return None
    if len({n for n, _d in mesi}) == 1:
        n, dove = mesi[0]
        dal, al, come = (n, 1), (n, 31), ""
        if (pezzo := del_gruppo.periodo(chiesto[:4000])) and pezzo[0][0] == n:
            dal, al, come = pezzo
        anno = re.match(r"\w+\.? (?:del |de |of )?(20\d\d)\b", t[dove:])
        quali = [(i, d) for i, d in piene if dal <= (d[1], d[2]) <= al]
        anni = sorted({d[0] for _i, d in quali if d[0]})
        quale = int(anno[1]) if anno else max((a for a in anni if datetime.date(a, n, 1) <= oggi), default=anni[-1] if anni else None)   # «a dicembre», e nel foglio ce ne sono tre: l'ultimo che c'e' stato
        return " ".join(str(x) for x in (come or somme._MESI[n - 1], quale if anni else "") if x), [i for i, d in quali if not d[0] or d[0] == quale]
    primo_, ultimo = mesi[0], mesi[-1]
    di_fila = re.fullmatch(r"\w+\.?\s?(?:a|ad|al|to|bis|e|and|und|et|y|au|-|–|fino a|until|till|through|hasta|ate)\s?", t[primo_[1]:ultimo[1]]) and re.search(r"\b(?:da|dal|tra|fra|from|between|von|zwischen|de|entre|desde)\s?$", t[max(0, primo_[1] - 10):primo_[1]])
    a, b = primo_[0], ultimo[0]
    dentro = ({*range(a, b + 1)} if a <= b else {*range(a, 13), *range(1, b + 1)}) if di_fila and len(mesi) == 2 else {n for n, _d in mesi}
    return ", ".join(somme._MESI[n - 1] for n in sorted(dentro)), [i for i, d in piene if d[1] in dentro]


def _solo_un_impegno(t: str, dette: list) -> bool:
    """«Il 28 dicembre vado dal medico: la media della pressione?»: quel giorno non e' il periodo dei conti."""
    return all(re.search(r"\b(?:entro|per|devo|vado|andiamo|appuntamento|visita|riunione|appointment|meeting|termin|rendez-vous|cita|consulta)\b", t[max(0, m.start() - 60):m.end() + 60]) for m, _g in dette)


# ---- le tabelle

_VUOTA = re.compile(r"\(vuota\)|[-–—/.*x]{1,3}|n\.? ?d\.?|n/?a\.?|ass(?:ente|\.)?|absent|fehlt|nessun[oa]?|none|null|s\.?v\.?", _I)
_NON_VALE = re.compile(r"\bnon val(?:e|ido|ida|gono|idi|ide)\b(?! la pena)|\b(?:da )?non cont(?:a|are|ano|ata|ato)\b|\bannullat[oaie]\b|\bda (?:scartare|non considerare|ignorare)\b|\bscartat[oaie]\b|\bsbagliat[oaie]\b|\berrat[oaie]\b|\berrore di (?:misura|lettura|battitura)\b"
                       r"|\b(?:doesn't|does not|don't|do not) count\b|\binvalid\b|\bvoid(?:ed)?\b|\bcancell?ed\b|\bignore this\b|\bungultig\b|\bzahlt nicht\b|\bstorniert\b|\bne compte pas\b|\binvalide\b|\bannulee?\b|\bno vale\b|\bno cuenta\b|\banulad[oa]\b|\bnao (?:vale|conta)\b|\banulad[oa]\b")
_SI_MEDIA = re.compile(r"et[aà]\b.*|age\b.*|sconto\b.*|discount\b.*|saldo\b.*|balance\b.*|kontostand|solde", _I)
_RIGA_DEI_CONTI = re.compile(r"(?:la |il |valore )?medi[ao]\b|average\b|mean\b|durchschnitt|moyenne\b|promedio\b|massimo\b|minimo\b|max\b|min\b", _I)
_CON_UNITA = re.compile(r"([−–+-]?\d[\d.,]{0,14}) ?([^\d\s.,/:-][^\d]{0,12})")
_COPPIA = re.compile(r"(\d{2,3}) ?(?:/|su|-|–|over|uber|sur|sobre) ?(\d{2,3})(?: ?mmhg)?", _I)
_PRESSIONE = re.compile(r"\bpression\w*|\bblood pressure\b|\bblutdruck\w*|\btension\b|\bpresion\b|\bpressao\b")
_INIZIA_COL_GIORNO = re.compile(r"[-•*–· \t]{0,4}((?:[^\W\d]{3,10}\.?,? )?(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\.\d{1,2}\.(?:\d{2,4})?|\d{1,2} [^\W\d]{3,10}\.?(?: \d{4})?))(?![\d/])[ :;,–-]{0,4}"
                                r"(?:(?:ore|h|alle|at|um) ?\d{1,2}(?:[:.]\d{2})?[ :;,–-]{0,4}|\d{1,2}:\d{2}[ :;,–-]{1,4})?(.*)")
_I_NUMERI = re.compile(r"\d{1,6}(?:[.,]\d{1,3})?(?:(?: ?(?:/|;|\||–) ?| su | over | )\d{1,6}(?:[.,]\d{1,3})?){0,5}(?![\d/:])")


def _tavole(testo: str, dati: bytes, nome: str) -> list[tuple[str, list[list[str]], bool, bool]]:
    """[(il titolo che ha sopra, le righe, numeri all'inglese, foglio Excel)]."""
    fine, fuori = nome.rsplit(".", 1)[-1].lower(), []
    if fine in ("xlsx", "xlsm", "xltx"):
        from . import ufficio
        tagli: list = []
        for foglio, righe in ufficio.fogli_excel(dati, tagliato=lambda: tagli.append(1)):
            lette = [["" if v is None else " ".join(str(v).split()) for v in r] for r in righe]
            if tagli or len(lette) > _RIGHE:
                return []
            fuori.append((foglio, lette, False, True))
        return fuori[:6]
    if fine in ("csv", "tsv", "txt"):
        righe, inglese = somme._da_csv(testo)
        if righe and (fine != "txt" or len({len(r) for r in righe}) == 1 and _testata(righe) == 0):
            return [("", righe, inglese, False)] if len(righe) <= _RIGHE else []
    blocco, sopra = [], ""
    for riga in [*testo.splitlines()[:_RIGHE], ""]:
        if " | " in riga:
            blocco.append([" ".join(c.split()) for c in riga.split(" | ")])
            continue
        if len(blocco) >= 3:
            fuori.append((sopra, blocco, False, False))
        blocco = []
        sopra = riga.strip()[:120] or sopra
    return fuori[:8] or _scritte_a_mano(testo)


def _scritte_a_mano(testo: str) -> list[tuple[str, list[list[str]], bool, bool]]:
    """«4/12 142/86 mal di testa», una riga per giorno; anche una tabella di un PDF, dove le colonne sono separate da uno spazio. Con una riga che non torna, niente."""
    righe, nomi, quanti = [], [], None
    for riga in testo.splitlines()[:5000]:
        r = " ".join(riga.split())
        if not (m := _INIZIA_COL_GIORNO.match(r[:300])):
            if not righe:
                nomi = r.split()
            continue
        n = _I_NUMERI.match(m[2])
        if not n:
            return []
        numeri = re.findall(r"\d{1,6}(?:[.,]\d{1,3})?", n[0])
        unita = re.match(r" ?(°c?|%|kg|km|cm|mm|mmhg|mg/dl|kcal|bpm|passi|euro|€|h|ore|litri|l|gradi)(?!\w)", m[2][n.end():], _I)
        if quanti is None:
            quanti = len(numeri)
        if len(numeri) != quanti:
            return []
        righe.append([m[1], *numeri, m[2][n.end() + (unita.end() if unita else 0):].strip(" .,;:-–")])
    if len(righe) < 3:
        return []
    testa = ["Giorno", *nomi[1:1 + quanti]] if quanti < len(nomi) <= quanti + 3 and _DEL_GIORNO.fullmatch(liscio(nomi[0])) and not any(c.isdigit() for c in "".join(nomi)) else (
        ["Giorno", "Massima", "Minima"] if quanti == 2 and all(int(float(r[1].replace(",", "."))) >= 70 > 20 and float(r[1].replace(",", ".")) > float(r[2].replace(",", ".")) for r in righe) and _PRESSIONE.search(liscio(testo[:4000]))
        else ["Giorno", *(["valore"] if quanti == 1 else [f"{i}° numero" for i in range(1, quanti + 1)])])
    return [("", [[*testa, "Note"], *righe], False, False)]


_DEL_GIORNO = re.compile(r"(?:giorn[oi]|gg|dat[ae]|day|date|tag|datum|jour|dia|fecha|quando|when)\.?")


def _da_contare(c: str) -> bool:
    return bool(somme._cifra(c) or somme._DATA.fullmatch(c) or _CON_LE_BARRE.fullmatch(c) or somme._DURATA.fullmatch(c) or _COPPIA.fullmatch(c) or _CON_UNITA.fullmatch(c) or _ISO.fullmatch(c))


def _testata(righe: list[list[str]]) -> int:
    """Dov'e' la riga coi nomi delle colonne. -1 = non c'e'. Come quella di somme.py, ma riconosce anche «1/12», «132/80», «12,5 °C» e «7:30»."""
    for i, r in enumerate(righe[:30]):
        piene = [c for c in r if c and c != "(vuota)"]
        if len(piene) >= 2 and not any(_da_contare(c) for c in piene) and any(_da_contare(c) for x in righe[i + 1:i + 6] if sum(map(bool, x)) >= 2 for c in x if c):
            return i
    return -1


def _tondo(v: float, d: int) -> float:
    """118,975 -> 118,98, come a scuola: scritto cosi' com'e' il computer direbbe 118,97."""
    return float(Decimal(repr(round(v, 8))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


class _Misura:
    def __init__(self, nome: str, valori: list, decimali: int, ore: bool, unita: str, strane: list[str]):
        self.nome, self.valori, self.decimali, self.ore, self.unita, self.strane = nome, valori, decimali, ore, unita, strane

    def scrive(self, v: float, fine: int = 0) -> str:
        if self.ore:
            m = round(v)
            return f"{m // 60}:{m % 60:02d}"
        d = max(self.decimali, fine)
        t = somme._scrivi(_tondo(v, d), d)
        return (t.rstrip("0").rstrip(",") if "," in t and self.decimali != 2 else t) + self.unita


def _misura(nome: str, celle: list[str], inglese: bool, excel: bool, si_chiama: str = "") -> _Misura | None:
    """La colonna, se e' di numeri. Fino a una casella su dieci puo' dire altro («circa 12»): quella non si conta, e si dice."""
    n = nome.strip()
    if somme._NON_SI_SOMMA.fullmatch(n) and not _SI_MEDIA.fullmatch(n):
        return None
    pulite, unita = ["" if not c or _VUOTA.fullmatch(c) else c for c in celle], ""
    piene = [c for c in pulite if c]
    if len(piene) < 2:
        return None
    if sum(bool(somme._DURATA.fullmatch(c)) for c in piene) >= 0.9 * len(piene):
        valori = [int(m[1]) * 60 + int(m[2]) if (m := somme._DURATA.fullmatch(c)) else None for c in pulite]
        return _Misura(si_chiama or n, valori, 0, True, "", [c for c in piene if not somme._DURATA.fullmatch(c)])
    con = [_CON_UNITA.fullmatch(c) for c in piene]
    if sum(m is not None for m in con) >= 0.9 * len(piene) and len(quali := {liscio(m[2]).strip() for m in con if m}) == 1 and not next(iter(quali)).startswith(("circa", "?")):
        unita = next(m[2] for m in con if m)
        unita = unita if unita.startswith(("°", "%", "€")) else " " + unita.strip()
        pulite = [m[1] if (m := _CON_UNITA.fullmatch(c)) else c for c in pulite]
        piene = [c for c in pulite if c]
    strane = [c for c in piene if not somme._cifra(c)]
    if len(strane) > 0.1 * len(piene) and len(strane) != 1 or len(piene) - len(strane) < 2 or len(strane) * 3 > len(piene):
        return None
    colonna = somme._numeri("valore", [c if c and somme._cifra(c) else "" for c in pulite], inglese, excel)
    return _Misura(si_chiama or n, colonna.valori, colonna.decimali, False, unita, strane) if colonna else None


class _Tavola:
    """Una tabella letta: le righe buone, quando sono, le colonne di numeri e quelle di parole."""

    def __init__(self, titolo: str, righe: list[list[str]], inglese: bool, excel: bool, chiesto: str):
        inizio = _testata(righe)
        larga = max((len(r) for r in righe), default=0)
        testa = [c if c != "(vuota)" else "" for c in righe[inizio]] if inizio >= 0 else []
        self.nomi = [(testa[j] if j < len(testa) else "") or f"colonna {j + 1}" for j in range(larga)]
        self.righe, self.escluse, sezioni, sezione = [], [], [], ""
        chiede_quelle = bool(_NON_VALE.search(liscio(chiesto)))
        for r in righe[inizio + 1:]:
            r = ["" if c == "(vuota)" else c for c in r] + [""] * (larga - len(r))
            piene = [c for c in r if c]
            if not piene or r == self.nomi:
                continue
            if len(piene) == 1 and not somme._cifra(piene[0]) and larga > 1:   # «DICEMBRE», in mezzo alla tabella: vale per le righe sotto
                sezione = piene[0]
                continue
            if any(somme._DI_TOTALE.match(c) for c in piene) or _RIGA_DEI_CONTI.match(piene[0]):
                continue
            if not chiede_quelle and any(_NON_VALE.search(liscio(c)) for c in piene if not somme._cifra(c)):
                self.escluse.append(" | ".join(piene))
                continue
            self.righe.append(r)
            sezioni.append(sezione)
        self.quando, self.misure, self.parole = [None] * len(self.righe), [], []
        colonna_del_giorno = -1
        for j, nome in enumerate(self.nomi):
            celle = [r[j] for r in self.righe]
            piene, date = [c for c in celle if c], _date(celle) if colonna_del_giorno < 0 else []
            if piene and date and celle[0] and sum(d is not None for d in date) >= 0.9 * len(piene):
                colonna_del_giorno, ultima = j, None
                for i, d in enumerate(date):   # la data scritta una volta sola vale anche per le righe sotto
                    ultima = d or (ultima if not celle[i] else None)
                    self.quando[i] = ultima
                continue
            if not piene:
                continue
            coppie = [_COPPIA.fullmatch(c) for c in piene]
            if sum(m is not None and int(m[1]) >= 50 and int(m[2]) >= 30 for m in coppie) >= 0.9 * len(piene):
                due = ("massima", "minima") if _PRESSIONE.search(liscio(f"{nome} {titolo} {chiesto}")) else ("primo numero", "secondo numero")
                for k, come in enumerate(due, 1):
                    if m := _misura("valore", [x[k] if (x := _COPPIA.fullmatch(c)) else c for c in celle], False, False, come):
                        self.misure.append(m)
                continue
            if m := _misura(nome, celle, inglese, excel):
                self.misure.append(m)
            elif not all(somme._cifra(c) for c in piene):
                self.parole.append((nome, celle))
        if colonna_del_giorno < 0:
            self._coi_mesi_sopra(titolo, sezioni)

    def _coi_mesi_sopra(self, titolo: str, sezioni: list[str]) -> None:
        """Le righe dicono solo «1», «2», «3», e il mese sta nel titolo o in una riga di mezzo."""
        dai = {}
        for dove in {*sezioni, titolo}:
            mesi = {n for n, _p in del_gruppo._mesi_in(dove[:80])}
            if len(mesi) == 1:
                anno = re.search(r"\b(20\d\d)\b", dove)
                dai[dove] = (int(anno[1]) if anno else None, next(iter(mesi)))
        giorno = next((j for j, n in enumerate(self.nomi) if re.fullmatch(r"(?:giorno|gg|g|day|tag|jour|dia|data|date|datum|fecha)\.?", liscio(n))), -1)
        for i, sezione in enumerate(sezioni):
            if chi := dai.get(sezione) or dai.get(titolo):
                g = self.righe[i][giorno] if giorno >= 0 else ""
                self.quando[i] = (chi[0], chi[1], int(g) if g.isdigit() and 1 <= int(g) <= 31 else 1)

    def etichetta(self, i: int) -> str:
        d = self.quando[i]
        if d:
            return f"{d[2]}/{d[1]}" + (f"/{d[0]}" if d[0] and len({x[0] for x in self.quando if x}) > 1 else "")
        return next((celle[i][:40] for _n, celle in self.parole if celle[i]), f"riga {i + 1}")


# ---- i conti

def _vicina(t: str, dove: int, nome: str) -> int | None:
    """Quanto e' lontano, nella richiesta, il nome di quella colonna dal numero «sopra 140». None = non l'ha detto."""
    radici = [r for r in somme._parole(liscio(nome)) if len(r) >= 3]
    trovate = [abs(m.start() - dove) for r in radici for m in re.finditer(rf"\b{re.escape(r)}", t)]
    return min(trovate) if trovate else None


def _di_quelle(tavola: _Tavola, misure: list[_Misura], quali: list[int], chiesto: str, soglie: list, vuole_media: bool, vuole_estremi: bool) -> tuple[list[str], list]:
    """(le righe della nota, quello che la risposta deve dire: [(come si chiama, valore, com'e' scritto)])."""
    fuori, servono = [], []
    t = liscio(conti_detti.cifre(chiesto[:4000]))
    al_giorno, al_mese = _AL_GIORNO.search(t), _AL_MESE.search(t)
    for c in misure:
        voci = [(c.valori[i], i) for i in quali if c.valori[i] is not None]
        if not voci:
            continue
        pezzi, somma = [], sum(v for v, _i in voci)
        if vuole_media:
            for gruppo, nome in ((al_giorno and (lambda i: tavola.quando[i]), "al giorno"), (al_mese and (lambda i: tavola.quando[i] and tavola.quando[i][:2]), "al mese")):
                if gruppo and len(chiavi := {gruppo(i) for _v, i in voci} - {None}) >= 1 and all(gruppo(i) for _v, i in voci):
                    m = somma / len(chiavi)
                    pezzi.append(f"in media {nome} {c.scrive(m, 2)} ({c.scrive(somma)} in tutto, diviso {len(chiavi)} {'giorni' if nome == 'al giorno' else 'mesi'} segnati)")
                    servono.append((f"la media {nome} di «{c.nome}»", m, c.scrive(m, 2)))
            if not pezzi and not _ALTRI_GIRI.search(t):
                m = somma / len(voci)
                pezzi.append(f"media {c.scrive(m, 2)}")
                servono.append((f"la media di «{c.nome}»", m, c.scrive(m, 2)))
        if vuole_media or vuole_estremi:
            alto, basso = max(voci, key=lambda x: x[0]), min(voci, key=lambda x: x[0])
            for nome, (v, i) in (("il valore piu' alto", alto), ("il piu' basso", basso)):
                uguali = [j for w, j in voci if w == v]
                pezzi.append(f"{nome} {c.scrive(v)} ({', '.join(tavola.etichetta(j) for j in uguali[:4])}{'…' if len(uguali) > 4 else ''})")
        if pezzi:
            fuori.append(f"«{c.nome}»: " + "; ".join(pezzi) + (f" (su {len(voci)} valori)" if len(voci) != len(quali) else ""))
    for segno, n, dove in soglie:
        tutte = tavola.misure[:_COLONNE]
        lontane = {c.nome: d for c in tutte if (d := _vicina(t, dove, c.nome)) is not None and d <= 90}
        sue = [c for c in tutte if c.nome in lontane and lontane[c.nome] == min(lontane.values())] if lontane else tutte
        for c in sue if not c_ore(sue) else []:
            trovate = [(c.valori[i], i) for i in quali if c.valori[i] is not None and _CONFRONTA[segno](c.valori[i], n)]
            come = _SI_DICE[segno].format(somme._tondo(somme.conti_giusti.numero(f"{n:g}")) if n < 1e6 else f"{n:g}")
            fuori.append(f"«{c.nome}» {come}: {len(trovate)} {'volta' if len(trovate) == 1 else 'volte'}" + (": " + ", ".join(f"{c.scrive(v)} ({tavola.etichetta(i)})" for v, i in trovate[:40]) if trovate else "")
                         + (f". Le altre {len(quali) - len(trovate)} no." if 0 < len(trovate) < len(quali) else ""))
            if len(sue) == 1:
                servono.append((f"quante volte «{c.nome}» e' {come}", float(len(trovate)), str(len(trovate))))
    return fuori, servono


def c_ore(misure: list[_Misura]) -> bool:
    return bool(misure) and all(c.ore for c in misure)


def _gruppi_detti(tavola: _Tavola, chiesto: str) -> tuple[list[tuple[str, list[int]]], list[tuple[str, dict]]]:
    """(le voci nominate: «matematica», «Viola»; tutte le colonne che dividono la tabella in gruppi)."""
    cercate, dette, tutte = somme._parole(chiesto), [], []
    for nome, celle in tavola.parole:
        gruppi = somme._gruppi(celle)
        if len(gruppi) > 60 or len(gruppi) < 2:
            continue
        ripetuti = len(gruppi) < 0.8 * len(celle)
        if ripetuti:
            tutte.append((nome, gruppi))
        for voce, quali in gruppi.items():
            if (p := somme._parole(voce)) and p <= cercate and len(voce) <= 60 and not (p & somme._parole(" ".join(c.nome for c in tavola.misure))):
                dette.append((voce, quali))
    return dette, tutte


def nota(testo: str, dati: bytes, nome: str, chiesto: str, oggi: datetime.date | None = None) -> tuple[str, list]:
    """(la nota per Jack, quello che la risposta deve dire). ("", []) = non c'e' niente da contare."""
    if not vuole(chiesto):
        return "", []
    t, oggi = liscio(chiesto[:4000]), oggi or _oggi()
    soglie, vuole_media, vuole_estremi = _soglie(chiesto) if _QUANTE.search(t) else [], bool(_MEDIA.search(t)), bool(_ESTREMI.search(t))
    pezzi, servono, quante = [], [], 0
    try:
        for titolo, righe, inglese, excel in _tavole(testo, dati, nome):
            if len(righe) < 3 or len(pezzi) >= 3:
                continue
            fatto = _di_una(_Tavola(titolo, righe, inglese, excel, chiesto), titolo if excel else "", chiesto, oggi, soglie, vuole_media, vuole_estremi)
            if fatto[0]:
                pezzi.append(fatto[0])
                servono, quante = fatto[1], quante + 1
    except Exception:  # noqa: BLE001 - i conti in piu' sono un aiuto: il testo del file si legge lo stesso
        return "", []
    if not pezzi:
        return "", []
    return ("\n\nCONTI GIA' FATTI da Jack, riga per riga, esatti: nella risposta usa questi numeri, senza rifarli a mente.\n" + "\n".join(pezzi))[:3800], servono if quante == 1 else []


def _senza_le_soglie(chiesto: str, soglie: list) -> str:
    """La richiesta senza i pezzi «quante volte la massima e' andata sopra 140»."""
    t = liscio(conti_detti.cifre(chiesto[:4000]))
    for _segno, _n, dove in reversed(soglie):
        inizio = max((m.start() for m in _QUANTE.finditer(t[:dove])), default=max(t.rfind(c, 0, dove) for c in ".?!;,\n"))
        fine = re.search(r"[.?!;\n]|$", t[dove:])
        t = t[:max(inizio, 0)] + " " + t[dove + fine.start():]
    return t


def tutti(testo: str, dati: bytes, nome: str, chiesto: str) -> tuple[str, list]:
    """(i conti gia' fatti da mettere sotto a un documento letto, quello che la risposta deve dire): le battute di un copione, le medie, i totali."""
    n, servono = chi_parla.nota(testo, chiesto)
    if n:
        return n, servono
    n, servono = nota(testo, dati, nome, chiesto)
    if n and not anche_il_totale(chiesto):   # «la massima in tutto 2.958» non l'ha chiesto nessuno
        return n, servono
    return (somme.nota(testo, dati, nome, chiesto) if somme.vuole(chiesto) else "") + n, servono


def servono_i_conti(chiesto) -> bool:
    return somme.vuole(chiesto) or vuole(chiesto) or chi_parla.vuole(chiesto)


def _di_una(tavola: _Tavola, foglio: str, chiesto: str, oggi: datetime.date, soglie: list, vuole_media: bool, vuole_estremi: bool) -> tuple[str, list]:
    if not tavola.misure or len(tavola.righe) < 2:
        return "", []
    cercate, tutte = somme._parole(_senza_le_soglie(chiesto, soglie)), list(range(len(tavola.righe)))
    # «la massima e la minima»: le colonne che ha nominato; se non ne nomina nessuna, tutte. Quella di «quante volte la massima e' sopra 140» conta solo per quello
    nominate = [c for c in tavola.misure if (p := somme._parole(c.nome)) and p & cercate]
    misure = (nominate or tavola.misure)[:_COLONNE]
    periodo = _periodo(chiesto, oggi, tavola.quando) if any(tavola.quando) else None
    if periodo and not periodo[1]:
        return (f"- {'[' + foglio + '] ' if foglio else ''}{periodo[0]}: in questa tabella non c'e' nessuna riga di quel periodo. Dillo all'utente.", [])
    quali, di_quando = (periodo[1], periodo[0]) if periodo else (tutte, "")
    dette, gruppi = _gruppi_detti(tavola, chiesto)
    fuori, servono = [], []

    def giro(titolo: str, righe: list[int]) -> None:
        if not righe:
            return
        r, s = _di_quelle(tavola, misure, righe, chiesto, soglie, vuole_media, vuole_estremi)
        if r:
            fuori.append(f"{'[' + foglio + '] ' if foglio else ''}{titolo} ({len(righe)} {'riga' if len(righe) == 1 else 'righe'}):")
            fuori.extend(f"- {x}" for x in r)
            servono.append(s)
    insieme = [i for i in quali if all(i in set(g) for _v, g in dette)] if len(dette) > 1 else []
    if dette:
        for voce, righe in ([(", ".join(v for v, _g in dette), insieme)] if insieme else dette[:12]):
            giro(" ".join(x for x in (f"Solo «{voce}»", di_quando and f"- {di_quando}") if x), [i for i in righe if i in set(quali)])
            una_sola = [i for i in righe if i in set(quali)]
            if len(una_sola) == 1 and vuole_media and len(misure) > 1:   # «che media ha Rossi?», coi compiti uno accanto all'altro
                voti = [(c, c.valori[una_sola[0]]) for c in misure if c.valori[una_sola[0]] is not None and not c.ore]
                if len(voti) > 1:
                    m = sum(v for _c, v in voti) / len(voti)
                    fuori[-len(misure) - 1:] = [f"Riga «{voce}»: {', '.join(f'{c.nome} {c.scrive(v)}' for c, v in voti)}; la media di questi {len(voti)} e' {voti[0][0].scrive(m, 2)}"]
                    servono[-1] = [(f"la media di «{voce}»", m, voti[0][0].scrive(m, 2))]
    else:
        giro(di_quando[:1].upper() + di_quando[1:] if di_quando else "Tutte le righe", quali)
        if _OGNUNO.search(liscio(chiesto)):
            for _nome, g in gruppi[:2]:
                for voce, righe in list(g.items())[:20]:
                    giro(f"Solo «{voce[:40]}»" + (f" - {di_quando}" if di_quando else ""), [i for i in righe if i in set(quali)])
            servono = servono[:1] if not gruppi else [[]]
        mesi = sorted({d[:2] for d in tavola.quando if d}, key=lambda x: (x[0] or 0, x[1]))
        if (periodo is False or not periodo and _MESE_PER_MESE.search(liscio(chiesto))) and 1 < len(mesi) <= 24:
            for a, m in mesi:
                giro(f"{somme._MESI[m - 1].capitalize()}{f' {a}' if a else ''}", [i for i, d in enumerate(tavola.quando) if d and d[:2] == (a, m)])
    if not fuori:
        return "", []
    if periodo is False:
        fuori.append("- Il periodo che ha chiesto l'utente va scelto tra quelli qui sopra: se non basta, dillo.")
    if tavola.escluse:
        fuori.append(f"- {'Riga non contata' if len(tavola.escluse) == 1 else 'Righe non contate'}, perche' c'e' scritto che non va contata: {'; '.join(f'«{r[:120]}»' for r in tavola.escluse[:6])}. Dillo all'utente in poche parole.")
    if strane := [(c.nome, s) for c in misure for s in c.strane][:6]:
        fuori.append("- Caselle senza un numero preciso, non contate: " + "; ".join(f"«{s[:40]}» in «{n}»" for n, s in strane) + ". Dillo all'utente.")
    return "\n".join(fuori), servono[0] if len(servono) == 1 and periodo is not False and len(misure) <= 3 else []


# ---- quando sta per rispondere

def segna(stato: dict, chiesto, servono: list) -> None:
    """I conti fatti su quello che ha appena letto."""
    if servono:
        stato.setdefault("conti_letti", []).append({"chiesto": chiesto, "servono": servono})
        del stato["conti_letti"][:-12]


def _detto(valore: float, risposta: str) -> bool:
    """Quel numero nella risposta c'e', anche arrotondato o a parole («tre volte», «mai»)."""
    t = conti_detti.cifre(risposta[:20_000])
    for x in re.findall(r"\d[\d.,]{0,14}", t):
        try:
            n = conti_giusti.numero(x.rstrip(".,"))
        except ValueError:
            continue
        if any(abs(n - round(valore, d)) < 1e-9 for d in (0, 1, 2)) or abs(n - valore) < 0.0051:
            return True
    if m := re.search(rf"(?<!\d){int(valore) // 60}:{round(valore) % 60:02d}(?!\d)", t):   # le ore
        return bool(m)
    parole = {0: r"\bmai\b|\bnessun\w*|\bnever\b|\bnone\b|\bnie\b|\bkein\w*|\bjamais\b|\baucun\w*|\bnunca\b|\bningun\w*|\bnenhum\w*|\bzero\b|\bnon (?:e|ha|è|sono)\b", 1: r"\buna? (?:sola )?(?:volta|giorno|riga)\b|\bonce\b|\bone\b|\beinmal\b|\bune fois\b|\buna vez\b|\buma vez\b"}
    return valore in parole and bool(re.search(parole[int(valore)], risposta, _I))


def _sbagliati(stato: dict, chiesto, risposta: str) -> list:
    miei = [c for c in stato.get("conti_letti") or [] if c["chiesto"] == chiesto]
    if not miei or len({str(c["servono"]) for c in miei}) != 1:
        return []
    return [] if all(_detto(v, risposta) for _n, v, _s in miei[0]["servono"]) else miei[0]["servono"]


def a_mente(stato: dict, chiesto, risposta: str) -> str:
    """Il numero che sta per dire non e' quello che viene dalle righe. "" = va bene, o non c'era niente da contare."""
    if not (servono := _sbagliati(stato, chiesto, risposta)):
        return ""
    return "I conti fatti dal programma, riga per riga, sono questi: " + "; ".join(f"{n} = {s}" for n, _v, s in servono) + ". Nella tua risposta non ci sono tutti, o sono diversi. Riscrivila con questi numeri."


def verita(stato: dict, chiesto, risposta: str) -> str:
    """Gliel'ha detto il controllo e ne dice un altro: quello giusto lo scrive il codice."""
    if not (servono := _sbagliati(stato, chiesto, risposta)):
        return ""
    return "Ho ricontrollato i conti riga per riga: " + "; ".join(f"{n} = {s}" for n, _v, s in servono).replace("e' ", "è ") + "."
