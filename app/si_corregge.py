"""«Dal quattro al dieci gennaio, anzi no, all'undici»: chi detta si corregge, e vale l'ultima cosa che ha detto (25/12/2026).

Provando Jack con un'AI vera, un cartello dettato a voce: «dal quattro al dieci gennaio anzi no all'undici perché lunedì mi arriva il corriere». Sul cartello c'era scritto «dal 4 al 10 gennaio», e sotto
«Motivo: arrivo corriere».
- nota(): che cosa vale adesso, scritto in fondo alla richiesta;
- nel_testo(): in un documento il valore di prima diventa quello giusto, con l'articolo giusto («al 10» → «all'11»), e il perche' che ha raccontato a Jack non ci finisce;
- fermo(): in un campo o in un programma il valore di prima non si scrive.

Una correzione sbagliata e' peggio di nessuna (26/12/2026: «ogni 8 ore, aspetta 2 ore dopo i pasti» diventava «ogni 2 ore»). Quindi:
- nella richiesta si guardano la parola che corregge (_FORTI valgono da sole, _DEBOLI solo fra due valori uguali attaccati), se i due valori sono la stessa cosa (stesso tipo, stesso capo dell'intervallo) e che
  cosa viene dopo: «anzi 3 euro nei festivi», «anzi martedì arriva la gru» non correggono niente. Nel dubbio all'AI si dice solo di guardare bene;
- nel documento si cambia solo quel dato: se il numero di prima sta accanto a parole di un'altra cosa («Piega: 20 euro»), o quello nuovo c'e' gia', non si tocca.
Giorni, orari, giorni della settimana, mesi, quantita', prezzi, percentuali e telefoni; dei nomi si dice solo qual e' quello buono. Solo regole, niente AI. Sta sul server: vale per ogni computer.
Per un caso nuovo: prima la frase in tests/test_si_corregge.py o tests/test_si_corregge_frasi.py, poi la regola."""
from __future__ import annotations

import datetime
import functools
import re
import unicodedata
from dataclasses import dataclass, field

from . import conti_detti, da_non_scrivere, date_campo, del_gruppo, quando_detto
from .da_non_scrivere import _piatto
from .quale_riga import liscio


@dataclass
class Cambio:
    """Una correzione: quello che valeva prima e quello che vale adesso."""
    tipo: str                 # giorno, ora, settimana, mese, anno, soldi, percento, misura, numero, telefono, quando, nome
    vecchio: str
    nuovo: str
    da: tuple = ()
    a: tuple = ()
    certo: bool = True        # il valore di prima non serve a nient'altro
    motivo: str = ""          # il perche', detto a Jack
    ruolo: str = ""           # «inizio» o «fine»: quale capo di «dal 4 al 10»
    intorno: frozenset = frozenset()   # di che cosa parlava: «taglio» in «taglio a 20 euro, anzi 25»
    dell_altra: frozenset = frozenset()   # se non e' certo: di che cosa parla l'altra volta che dice il valore di prima («piega 20 euro»)
    sola: bool = False        # in tutta la richiesta non c'e' un altro valore di quel tipo
    con: tuple = field(default=(), repr=False)   # quello che cambia insieme: «dal 3 al 5 marzo, volevo dire aprile»
    dove: tuple = field(default=(), repr=False, compare=False)   # nel testo di _piano: ((da, a) del valore di prima, (da, a) della correzione, quello che dice in piu')


# ---- come si dicono

_SETTIMANE = (("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"), ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
              ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"), ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
              ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"), ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"))
_MESI = (("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"),
         ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
         ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"),
         ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"),
         ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"),
         ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"))
_N_SETT = {liscio(g).replace("-", " "): i for riga in _SETTIMANE for i, g in enumerate(riga)}
_BREVI = {"gen": 1, "jan": 1, "ene": 1, "feb": 2, "fev": 2, "mar": 3, "apr": 4, "avr": 4, "abr": 4, "mag": 5, "giu": 6, "jun": 6, "lug": 7, "jul": 7, "ago": 8, "aug": 8, "sep": 9, "sept": 9, "ott": 10, "oct": 10, "okt": 10, "nov": 11, "dic": 12, "dec": 12, "dez": 12}
_N_MESE = {**{m: n for m, n in del_gruppo._MESE.items() if len(m) > 2}, "marco": 3, **_BREVI}
_ACCENTI = {liscio(p): p for tabella in (_SETTIMANE, _MESI) for riga in tabella for p in riga if liscio(p) != p.lower() and p != "março"}
_UNITA_DI = {"kg": "kg chilo chili kilo kilos chilogrammo chilogrammi kilogramm quilo quilos", "hg": "hg etto etti", "g": "g gr grammo grammi gram grams gramm gramme grammes gramo gramos grama gramas", "l": "l lt litro litri liter liters litre litres litros",
             "ml": "ml millilitri", "cl": "cl", "mm": "mm", "cm": "cm centimetro centimetri centimeters centimetres zentimeter centimetros", "m": "m mt metro metri meter meters metre metres metros", "km": "km chilometro chilometri kilometer kilometers kilometres kilometros quilometros",
             "sec": "sec secondo secondi second seconds sekunde sekunden seconde secondes segundo segundos", "min": "min minuto minuti minute minutes minuten minutos", "ore": "ora ore hour hours stunde stunden heure heures hora horas",
             "giorni": "giorno giorni day days tag tage tagen jour jours dia dias", "settimane": "settimana settimane week weeks woche wochen semaine semaines semana semanas", "mesi": "mese mesi month months monat monate monaten mois mes meses",
             "anni": "anno anni year years jahr jahre jahren an ans annee annees ano anos", "notti": "notte notti night nights nacht nachte nuit nuits noche noches noite noites", "gradi": "grado gradi degree degrees grad degre degres grados graus",
             "persone": "persona persone person persons people personen personne personnes personas pessoa pessoas leute", "copie": "copia copie copy copies kopie kopien copias"}
_UNITA = {p: u for u, pp in _UNITA_DI.items() for p in pp.split()}
_GRANDEZZA = {**dict.fromkeys(("kg", "hg", "g"), "peso"), **dict.fromkeys(("l", "ml", "cl"), "liquido"), **dict.fromkeys(("mm", "cm", "m", "km"), "lungo"), **dict.fromkeys(("sec", "min", "ore", "giorni", "settimane", "mesi", "anni"), "tempo")}
_TANTI = dict(x.split(":") for x in ("chilo:chili kilo:kilos etto:etti grammo:grammi litro:litri metro:metri minuto:minuti secondo:secondi ora:ore giorno:giorni settimana:settimane mese:mesi anno:anni notte:notti persona:persone copia:copie grado:gradi gram:grams liter:liters litre:litres "
                                     "hour:hours minute:minutes second:seconds day:days week:weeks month:months year:years night:nights person:people copy:copies degree:degrees jour:jours heure:heures semaine:semaines personne:personnes nuit:nuits dia:dias hora:horas semana:semanas "
                                     "persona:personas pessoa:pessoas noche:noches noite:noites stunde:stunden tag:tage woche:wochen monat:monate euro:euro").split())
_UNO = {v: k for k, v in _TANTI.items()}


def _una_di(parole) -> str:
    return "|".join(sorted(map(str, parole), key=len, reverse=True))


_SETT = _una_di({liscio(g).replace("-", "[- ]") for riga in _SETTIMANE for g in riga})
_M = _una_di(m for m in _N_MESE if m not in _BREVI and m != "marco")
_MM = rf"(?:{_M}|(?<=\d de )marco|(?:{_una_di(_BREVI)})\b\.?)"
_UN = _una_di(_UNITA).replace("|ore|", r"|ore(?! ?\d)|")   # «sabato 16 ore 21» non sono sedici ore
_VAL = r"(?:euros?|eur|dollar[io]|dollars?|sterlin[ae]|pounds?|quid|franchi|chf|reais|pesos)"
_MONETA = {"$": "d", "£": "s", "quid": "s", "pound": "s", "pounds": "s", "sterlina": "s", "sterline": "s", "franchi": "f", "chf": "f", "reais": "r", "pesos": "p", "euro": "e", "euros": "e", "eur": "e", "€": "e"}
_NUM = r"(?:\d{1,3}(?:\.\d{3}){1,3}(?:,\d{1,2})?|\d{1,3}(?:,\d{3}){1,3}(?:\.\d{1,2})?|\d{1,7}(?:[.,]\d{1,3})?)(?!\d)"
_ORD = rf"(?:[°ºª]|(?:st|nd|rd|th|er)\b|\.(?= ?(?:{_M}|bis|und|oder|nein)\b))"
_UN_GIORNO = rf"(?![\w%°€$£]|[.,:/-]\d| ?(?:(?:{_UN}|{_VAL})\b|[€$£%]))"
_NUCLEO = re.compile(
    r"(?<![\w.,/:+-])(?:(?P<ia>20\d\d)-(?P<im>\d\d)-(?P<ig>\d\d)(?!\d)"
    rf"|(?P<sett>{_SETT})\b(?:(?P<virg>,? )(?:(?:il|the|den|dem|le|el|dia) )?(?P<sg>\d{{1,2}})(?:/(?P<smn>\d{{1,2}})(?:/\d{{2,4}})?(?![\w/])|(?P<so>{_ORD})?{_UN_GIORNO}(?: (?:di |de |of )?(?P<sm>{_MM})(?!\w))?)(?:,? (?:del |de |do )?(?P<sa>20\d\d)\b)?)?"
    rf"|(?P<g>\d{{1,2}})(?P<go>{_ORD})? ?(?:di |de |of )?(?P<m>{_MM})(?!\w)(?:,? (?:del |de |do )?(?P<ga>20\d\d)\b)?"
    rf"|(?P<m3>january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|aug|sept|oct|nov|dec)\.? (?:the )?(?P<g3>\d{{1,2}})(?P<g3o>st|nd|rd|th)?{_UN_GIORNO}"
    r"|(?P<g2>\d{1,2})/(?P<m2>\d{1,2})(?:/(?P<a2>\d{2,4}))?(?![\w/])|(?P<g4>\d{1,2})[.-](?P<m4>\d{1,2})[.-](?P<a4>20\d\d|\d\d)(?![\w-]|[.,]\d)"
    rf"|(?P<sl>[€$£]) ?(?P<s1>{_NUM})|(?P<s2>{_NUM})(?P<mila> ?mila(?= ))? ?(?P<val>{_VAL}|[€$£])(?!\w)(?: e (?P<cent>\d\d)\b(?! ?(?:{_UN})\b))?"
    rf"|(?P<pc>{_NUM}) ?(?:%|(?:per cento|percento|percent|prozent|pour cent|por ciento|por cento)\b)"
    rf"|(?P<q>{_NUM}) ?(?P<u>{_UN})(?![\w'])"
    r"|(?P<h>[01]?\d|2[0-4])(?P<hm>(?P<sep>[:.,h])(?P<mm>[0-5]\d))(?![\w%]|[.,:/]\d)(?: ?(?P<ap1>a\.?m|p\.?m|uhr|h)\b)?|(?P<h2>[01]?\d|2[0-4]) ?(?P<ap2>a\.?m|p\.?m|uhr|o'clock|h)\b(?: (?P<mm2>[0-5]\d)\b)?"
    rf"|(?P<nudo>{_NUM})(?![\w%°]|[.,:/]\d|-\d)|(?P<solo>{_M})\b|(?P<quando>dopodomani|domani|oggi|stasera|stamattina|domattina|tomorrow|today|tonight|ubermorgen|heute|demain|apres-demain|aujourd'hui|hoy|amanha|hoje)\b)")
_TRATTO = re.compile(r"(?<![\w.,/:+–—-])(\d{1,2})((?:[:.][0-5]\d)?) ?[-–—] ?(\d{1,2})((?:[:.][0-5]\d)?)(?![\w/–—-]|[.,:]\d)")   # «9-13», «4-10 gennaio»
_TEL = re.compile(r"(?<![\w.,/:-])\+?\d{2,4}(?:[ .-]\d{2,8}){1,5}(?![\w/-]|[.,:]\d)|(?<![\w.,/:-])\d{9,13}(?![\w/-]|[.,:]\d)")
_PREP = frozenset("a ad in al all' alla alle ai da dal dall' dalla dalle di del dell' delle nel nell' il l' le la i gli per entro fino sino verso dopo ore h tra fra su sul sull' at by from to until till on the for around since um am vom von bis ab zum den dem der gegen nach vor im zur "
                  "au aux du de des les jusqu' jusqu'a vers pour el los las desde hasta para en as ao das do ate dia na em".split())
_INIZIO = frozenset("dal dall' dalle dalla da from since vom von ab du des desde das".split())
_FINE = frozenset("fino sino until till bis jusqu' jusqu'a hasta ate".split())
_ALL_ALTRO_CAPO = _FINE | frozenset("al all' alle a ad to au as ao las".split())
_DI_UN_GIORNO = frozenset("al all' dal dall' il l' del dell' nel nell' sul sull' the am den dem vom zum au du el dia ao do".split())
_DI_UN_ORA = frozenset("alle dalle ore h at um las".split())
_SCADE = frozenset("verso per entro dopo tra fra".split())
# Dopo un numero queste non sono la cosa contata: «alle 10 di Marta», «12 e poi».
_NON_COSE = frozenset("""e ed o ma a ad al alla alle ai allo agli da dal dalla dai di del della dei dello degli delle in nel nella nei con col per su sul sulla tra fra che chi non se si mi ti ci vi lo la li le gli il i un una uno poi quindi cosi pero anche solo circa perche siccome visto dato quando come
  dopo prima verso fino entro ogni anzi scusa scusami scusate aspetta facciamo volevo cioe meglio grazie ok ecco sono sara e' era siamo ha ho hanno di mattina pomeriggio sera notte mattino compreso inclusa incluso presso davanti vicino ore precise spaccate punto
  and or but at in on of for from to until till with is are was were will the then so because please thanks sorry wait actually rather mean sharp each und oder aber um am im bis von mit ist sind nein uhr bitte danke et ou mais au aux avec pour est sont non pardon enfin y pero en con para es son
  perdon mejor digo gracias ou mas em com para sao desculpa obrigado obrigada cada ao aos na nas nos pelo pela los las el les des dans sur chez sous hasta desde ate todos todas tous toutes""".split())
_CONTA = frozenset("in per a da di for to of fur pour para de".split())   # «siamo in 5»; «il 5» invece e' un giorno, o quello col numero 5
_DIETRO = re.compile(r"(?<![\w'])([a-z]{1,10}'?) ?\Z")
_COSA_DOPO = re.compile(r" ([a-z]{3,20})(?![\w'])")


@dataclass(eq=False)
class _Valore:
    """Un giorno, un'ora, un prezzo… trovato in un testo gia' piatto: (da) la preposizione, (qui) il numero, (a) la fine."""
    tipo: str
    da: int
    qui: int
    a: int
    p: tuple
    v: dict
    ruolo: str = ""
    altro: _Valore | None = None
    cosa: str = ""            # la parola dopo un numero nudo: «12 soci»
    forse: bool = False       # «from 9», «le 5»: un'ora solo se accanto ce n'e' un'altra


def _quanto(n, soldi: bool = False) -> float:
    """«1.200» e «1200», «38,50» e «38.5»."""
    n = str(n)
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", n):
        return float(n.replace(".", "").replace(",", "."))
    if soldi and re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", n):
        return float(n.replace(",", ""))
    return float(n.replace(",", ".")) if n.count(",") + n.count(".") < 2 else -1.0


def _radice(p: str) -> str:
    """«soci» e «socio», «chiusi» e «chiuso», «cups» e «cup»."""
    return p if len(p) < 4 else re.sub(r"[aeiou]{1,2}s?\Z|s\Z", "", p) or p


def _davanti(t: str, i: int) -> tuple[tuple[str, ...], int]:
    """Le preposizioni attaccate davanti a un valore («fino», «alle», «ore») e dove cominciano."""
    p: list[str] = []
    while len(p) < 4 and (m := _DIETRO.search(t, max(0, i - 14), i)) and m[1] in _PREP:
        p.insert(0, m[1])
        i = m.start()
    return tuple(p), i


def _uno(t: str, m: re.Match) -> _Valore | None:
    """Che valore e'. None = un numero che non dice niente («9/13»)."""
    qui, (p, da) = m.start(), _davanti(t, m.start())
    ultima = p[-1] if p else ""

    def e(tipo: str, a: int = m.end(), **v) -> _Valore:
        return _Valore(tipo, da, qui, a, p, v)
    if m["ia"]:
        return e("giorno", n=int(m["ig"]), mese=int(m["im"]), qn=m.span("ig"), qm=m.span("im"), anno=int(m["ia"]))
    if m["sett"]:
        s = _N_SETT[m["sett"].replace("-", " ")]
        n, mese = int(m["sg"] or 0), _N_MESE[m["sm"].rstrip(".")] if m["sm"] else int(m["smn"] or 0) or None
        if not 1 <= n <= 31 or "," in m["virg"] and not mese or mese and mese > 12:
            return e("settimana", m.end("sett"), sett=s, qs=m.span("sett"), scritto=m["sett"])
        return e("giorno", n=n, mese=mese, sett=s, qs=m.span("sett"), qn=m.span("sg"), qm=m.span("sm" if m["sm"] else "smn"), qo=m.span("so"), scritto=m["sm"] or "", detto=m["sett"], anno=int(m["sa"] or 0))
    if m["g"] or m["g3"]:
        g, me = ("g", "m") if m["g"] else ("g3", "m3")
        return e("giorno", n=int(m[g]), mese=_N_MESE[m[me].rstrip(".")], qn=m.span(g), qm=m.span(me), qo=m.span(g + "o"), scritto=m[me], anno=int(m["ga"] or 0)) if 1 <= int(m[g]) <= 31 else None
    if m["g2"] or m["g4"]:
        g, me, an = ("g2", "m2", "a2") if m["g2"] else ("g4", "m4", "a4")
        if not (1 <= int(m[g]) <= 31 and 1 <= int(m[me]) <= 12) or re.match(rf" ?(?:(?:{_UN})\b|di (?!{_M})|d')", t[m.end():m.end() + 14]):   # «3/4 di tazza»
            return None
        return e("giorno", n=int(m[g]), mese=int(m[me]), qn=m.span(g), qm=m.span(me), scritto="", anno=int(m[an] or 0) if len(m[an] or "") == 4 else 0)
    if m["s1"] or m["s2"]:
        q = "s1" if m["s1"] else "s2"
        n = m[q] + ("," + m["cent"] if m["cent"] else "")
        return e("soldi", n=f"{_quanto(n) * 1000:.0f}" if m["mila"] else n, u=m["val"] or m["sl"], qn=m.span(q), qk=m.span("mila"), prima=bool(m["sl"]), intero=bool(m["cent"]))
    if m["pc"]:
        return e("percento", n=m["pc"], u="%", qn=m.span("pc"))
    if m["q"]:
        if m["u"] in ("heures", "heure", "horas", "hora") and ultima in ("a", "as", "las", "des", "vers", "das"):   # «à 17 heures»
            return e("ora", h=int(m["q"]), min=0, qn=m.span("q")) if m["q"].isdigit() and int(m["q"]) <= 24 else None
        return e("misura", n=m["q"], u=m["u"], qn=m.span("q"), qu=m.span("u"))
    if m["h"] or m["h2"]:
        h, ap = int(m["h"] or m["h2"]), (m["ap1"] or m["ap2"] or "").replace(".", "")
        if m["h"] and m["sep"] in ".," and not ap and ultima not in _DI_UN_ORA and ultima not in ("delle", "le", "as", "das", "bis", "von", "ab", "from", "to", "until"):
            return e("numero", n=m["h"] + m["sep"] + m["mm"], qn=(m.start("h"), m.end("mm")), forse_ora=(h, int(m["mm"]), m["sep"]))   # «10.30»: un'ora solo se vicino ce n'e' un'altra
        if ap == "h" and not m["h"] and h <= 12 and ultima not in _DI_UN_ORA | {"a", "as", "das", "des", "de", "vers", "jusqu'a", "le", "ate", "hasta"}:
            return e("misura", n=m["h2"], u="ore", qn=m.span("h2"), qu=m.span("ap2"))
        return e("ora", h=h, min=int(m["mm"] or m["mm2"] or 0), qn=m.span("h" if m["h"] else "h2"), qi=m.span("hm"), qh=m.span("ap2") if ap == "h" and not m["h"] else (-1, -1), qp=m.span("ap1" if m["ap1"] else "ap2") if ap in ("am", "pm") else (-1, -1), ap=ap if ap in ("am", "pm") else "")
    if m["solo"]:
        if m["solo"] in ("mai", "may", "mars", "march") and ultima not in ("in", "im", "en", "em", "di", "de", "da", "a", "of", "bis", "ab", "von"):
            return None
        return e("mese", mese=_N_MESE[m["solo"]], qm=m.span("solo"), scritto=m["solo"])
    if m["quando"]:
        return e("quando", che=m["quando"])
    n, x = m["nudo"], e("numero", n=m["nudo"], qn=m.span("nudo"))
    x.cosa = c[1] if (c := _COSA_DOPO.match(t, m.end())) and c[1] not in _NON_COSE and c[1] not in _N_SETT else ""
    if not n.isdigit():
        return x
    k = int(n)
    if k <= 24 and (ultima in _DI_UN_ORA or ultima == "le" and p[:-1] and p[-2] in _SCADE or ultima in ("delle", "as", "das") and not x.cosa):
        x.tipo, x.v = "ora", {"h": k, "min": 0, "qn": m.span("nudo")}
    elif 1 <= k <= 31 and ultima in _DI_UN_GIORNO and not (ultima in ("the", "do") and x.cosa):
        x.tipo, x.v = "giorno", {"n": k, "mese": None, "scritto": "", "qn": m.span("nudo")}
    elif 1900 <= k <= 2100 and ultima in ("dal", "nel", "del", "dall'", "from", "since", "in", "im", "en", "em", "de", "du"):
        x.tipo = "anno"
    elif k <= 24 and not x.cosa and ultima in ("from", "to", "by", "until", "till", "bis", "von", "ab", "le", "gegen", "since", "de"):
        x.forse = True
    return x


def _un_ora(x: _Valore) -> _Valore:
    if x.tipo == "numero" and "forse_ora" in x.v:
        h, mi, _s = x.v["forse_ora"]
        x.tipo, x.v = "ora", {"h": h, "min": mi, "qn": (x.v["qn"][0], x.v["qn"][1] - 3), "qi": (x.v["qn"][1] - 3, x.v["qn"][1])}
    elif x.tipo == "numero" and str(x.v["n"]).isdigit() and int(x.v["n"]) <= 24:
        x.tipo, x.v = "ora", {"h": int(x.v["n"]), "min": 0, "qn": x.v["qn"]}
    return x


def _un_giorno(x: _Valore) -> _Valore:
    if x.tipo in ("numero", "ora") and str(x.v.get("n", x.v.get("h"))).isdigit() and 1 <= int(x.v.get("n", x.v.get("h"))) <= 31:
        x.tipo, x.v = "giorno", {"n": int(x.v.get("n", x.v.get("h"))), "mese": None, "scritto": "", "qn": x.v["qn"]}
    return x


_DI_ORARI = re.compile(r"\b(?:ore|orari\w*|apert\w*|chius\w*|dalle|alle|uhr|open\w*|hours?|clos\w*|geoffnet|offnungs\w*|horaires?|horarios?|ouvert\w*|abiert\w*|abert\w*|h)\b")


def _valori(t: str, massimo: int = 300) -> list[_Valore]:
    """Tutti i valori di un testo piatto (minuscolo, senza accenti), nell'ordine, coi due capi degli intervalli."""
    fuori: list[_Valore] = []
    telefoni = {m.start(): m for m in _TEL.finditer(t) if 8 <= len(cifre := re.sub(r"\D", "", m[0])) <= 15 and (m[0][0] in "+0" or len(re.match(r"\+?\d+", m[0])[0]) >= 3) and not re.fullmatch(r"20\d\d[ .-]\d\d[ .-]\d\d", m[0]) and cifre}
    tratti = {m.start(): m for m in _TRATTO.finditer(t) if m.start() not in telefoni}
    i, prossimi = 0, sorted([*((k, "tel") for k in telefoni), *((k, "tratto") for k in tratti)])
    while len(fuori) < massimo:
        m = _NUCLEO.search(t, i)
        while prossimi and prossimi[0][0] < i:
            prossimi.pop(0)
        if prossimi and (not m or prossimi[0][0] <= m.start()):
            dove, che = prossimi.pop(0)
            if che == "tel":
                m = telefoni[dove]
                p, da = _davanti(t, dove)
                fuori.append(_Valore("telefono", da, dove, m.end(), p, {"n": re.sub(r"\D", "", m[0]), "detto": m[0], "qn": m.span()}))
            else:
                m = tratti[dove]
                (p, da), mese = _davanti(t, dove), re.match(rf" ?(?:di |de |of )?({_MM})(?!\w)", t[m.end():m.end() + 16])
                x, y = _Valore("numero", da, dove, m.end(2), p, {"n": m[1], "qn": m.span(1)}), _Valore("numero", m.start(3), m.start(3), m.end() + (mese.end() if mese else 0), (), {"n": m[3], "qn": m.span(3)})
                if mese and not m[2] and not m[4]:
                    x, y = _un_giorno(x), _un_giorno(y)
                    for z in (x, y):
                        if z.tipo == "giorno":
                            z.v["mese"] = _N_MESE[mese[1].rstrip(".")]
                    y.v.update(scritto=mese[1], qm=(m.end() + mese.start(1), m.end() + mese.end(1)))
                elif m[2] and m[4] or _DI_ORARI.search(t[max(0, dove - 60):dove + 60]) and int(m[1]) < int(m[3]) <= 24 or p and p[-1] in _DI_UN_ORA:
                    x, y = _un_ora(x), _un_ora(y)
                    for z, q in ((x, 2), (y, 4)):
                        if z.tipo == "ora" and m[q]:
                            z.v.update(min=int(m[q][1:]), qi=m.span(q))
                x.ruolo, y.ruolo, x.altro, y.altro = "inizio", "fine", y, x
                fuori += [x, y]
            i = max(i + 1, fuori[-1].a)
            continue
        if not m:
            break
        x = _uno(t, m)
        i = max(x.a if x else m.end(), i + 1)
        if x:
            fuori.append(x)
    for x, y in zip(fuori, fuori[1:]):   # «dal 4 al 10», «from 9 to 1», «da lunedì a venerdì»
        if x.altro or not x.p or not y.p or not (x.p[-1] in _INIZIO or x.p[-1] in ("del", "de") or x.p[0] in _INIZIO) or y.p[0] not in _ALL_ALTRO_CAPO or not re.fullmatch(r" ?(?:compreso |inclusa |incluso |mattina |sera )?", t[x.a:y.da]):
            continue
        if x.tipo != y.tipo:
            if y.tipo == "giorno" and x.tipo in ("numero", "ora"):
                _un_giorno(x)
            elif "ora" in (x.tipo, y.tipo) and "numero" in (x.tipo, y.tipo) and not y.cosa:
                _un_ora(x if y.tipo == "ora" else y)
            elif not (x.tipo == "numero" and y.tipo in ("soldi", "misura", "percento")):
                continue
        if x.tipo == y.tipo == "numero" and x.forse and y.forse:
            x, y = _un_ora(x), _un_ora(y)
        x.ruolo, y.ruolo, x.altro, y.altro = "inizio", "fine", y, x
        if x.tipo == y.tipo == "giorno" and y.v.get("mese") and not x.v.get("mese"):
            x.v["mese"] = y.v["mese"] if x.v["n"] < y.v["n"] else None
    for x in fuori:
        if not x.ruolo and x.p:
            x.ruolo = "fine" if set(x.p) & _FINE else "inizio" if x.p[0] in _INIZIO - {"da", "du", "das", "des"} or x.p == ("da",) and x.tipo in ("settimana", "ora", "giorno", "mese") else ""
    return fuori


def _stesso(tipo: str, detto: tuple, x: _Valore) -> bool:
    """x e' proprio quel valore: stesso tipo, stessa unita'."""
    v = x.v
    if tipo == "giorno":
        return x.tipo == "giorno" and v["n"] == detto[0] and (not v.get("mese") or not detto[1] or v["mese"] == detto[1])
    if tipo == "ora":
        h, mi, ap = detto
        if x.tipo != "ora" or v["min"] != mi:
            return False
        if v.get("ap"):
            return v["h"] % 12 == h % 12 and (not ap or ap == v["ap"]) and (h <= 12 or v["ap"] == "pm")
        return v["h"] in ({h} if ap == "am" or h >= 12 else {h, h + 12})
    if tipo == "settimana":
        return x.tipo in ("settimana", "giorno") and v.get("sett") == detto[0]
    if tipo == "mese":
        return x.tipo == "mese" and v["mese"] == detto[0]
    if tipo == "anno":
        return x.tipo in ("anno", "numero") and str(v["n"]) == str(detto[0])
    if tipo == "telefono":
        return x.tipo == "telefono" and (v["n"] == detto[0] or re.sub(r"\A(?:00)?39", "", v["n"]) == re.sub(r"\A(?:00)?39", "", detto[0]))
    if tipo in ("soldi", "percento"):
        return x.tipo == tipo and _quanto(v["n"], tipo == "soldi") == detto[0]
    if tipo == "misura":
        return x.tipo == "misura" and _quanto(v["n"]) == detto[0] and _UNITA.get(v["u"]) == detto[1]
    if tipo == "numero":
        return x.tipo == "numero" and _quanto(v["n"]) == detto[0] and bool(detto[1]) and _radice(x.cosa) == detto[1]
    return tipo == "quando" and x.tipo == "quando" and v["che"] == detto[0]


# ---- la richiesta

# «ordina 40, anzi 50 fogli»: il 40 sono fogli. «posti liberi 30, anzi 12 prenotati»: il 30 no.
_SI_CONTANO = frozenset(_radice(p) for p in """ordina ordinare ordino ordiniamo compra comprare compriamo prendi prendere prendiamo porta portare portiamo portate chiedi chiedere chiediamo richiedi arrivano order buy get need bring take want kauf kaufe kaufen bestell bestelle bestellen brauche brauchen nimm
  achete acheter commande commander prends prendre faut comprar pide pedir necesito necesitamos trae traer compre encomende encomendar preciso precisamos traga""".split())
_FORTI = (r"anzi(?:,? (?:no|meglio|scusa(?:mi|te)?|aspetta)){0,3}|no,? (?:scusa(?:mi|te)?|aspetta|aspe|anzi|meglio|facciamo|volevo dire|cioe|mi correggo|mi sono sbagliat[oa])|scusa(?:mi|te)?,? (?:no|anzi|volevo dire|ho sbagliato|mi correggo|mi sono sbagliat[oa])"
          r"|aspetta,? (?:no|anzi|scusa|volevo dire)|no no|(?:ah|eh|oh|uh|ehm|oddio|ops|oops|ay|ai),? (?:no|nao)|(?:ops|oops|ups|whoops)(?=,)|(?:ah|oh|euh),? non(?=,)|volevo dire|cioe,? (?:no|anzi|volevo dire)|mi correggo|mi sono sbagliat[oa]|ho sbagliato(?= ?[,:.])|errata corrige|o meglio"
          r"|or rather|(?:no,? |sorry,? )?i mean(?:t)?|no,? (?:wait|sorry|actually|make (?:it|that))|wait,? (?:no|sorry)|sorry,? (?:no|wait)|scratch that|strike that|(?:let's )?make that"
          r"|nein(?:,? (?:warte|entschuldigung|sorry|doch|quatsch))?|(?:ach|oh|warte|entschuldigung),? nein|besser gesagt|quatsch|ich mein(?:t)?e|ich wollte sagen"
          r"|non,? (?:pardon|attends|desolee?|plutot|je (?:veux|voulais) dire)|pardon,? non|enfin,? (?:non|plutot)|ou plutot|je v(?:eux|oulais) dire|je me suis trompee?"
          r"|mejor dicho|(?:quiero|queria|quise) decir|no,? (?:perdona?|espera|mejor|digo|quiero decir)|perdona?,? (?:no|quiero decir|queria decir)|espera,? no|me equivoque"
          r"|quer(?:ia)? dizer|ou melhor|nao,? (?:desculpa|espera|perdao|melhor)|desculpa,? (?:nao|queria dizer)|me enganei")
_DEBOLI = (r"scusa(?:mi|te)?|aspetta|aspe|facciamo|diciamo|correggo|sorry|wait|actually|oops|entschuldigung|warte|moment|pardon|attends|desolee?|perdona?|espera|disculpa|digo|desculpa|perdao|alias|(?<=[,.] )(?:no|non|nao|nah|nee)(?=,)|(?<=[-–] )no(?= [-–])")
_MARCHE = re.compile(rf"(?<![\w'])(?:(?P<forte>{_FORTI})|(?P<debole>{_DEBOLI}))(?![\w'])")
_C_E_UNA_MARCA = re.compile(rf"(?<![\w'])(?:{_FORTI}|{_DEBOLI})(?![\w'])")
_CHIEDE_SCUSA = re.compile(r"(?:scus\w{1,4}|sorry|pardon|perdona?|perdao|desculpa|disculpa|entschuldigung|desolee?)\Z")
_PER = frozenset(("per", "for", "pour", "por", "para", "fur"))
_FRA_DEBOLE, _FRA_FORTE = re.compile(r"[ ,:–—-]{0,4}"), re.compile(r"(?:[ ,:–—-]|\.{3}|…){0,4}")
_NON_QUELLO = re.compile(r"(?:non|not|nicht|pas|no(?! (?:dia|sabado|domingo|fim|mes|\d))|nao) ")
_MA_QUELLO = re.compile(r" ?,? ?(?:ma|bensi|but|sondern|mais|sino|mas),? (?:e' )?")
_E_MEZZO = re.compile(r" (?:e mezz[ao]|e un quarto|y medi[ao]|et demie?|e mei[ao]|und (?:ein )?halb\w*|and a half)\b")
_CHIEDE_DI_ASPETTARE = re.compile(r"(?:aspett|aspe\b|wait|warte|attend|esper)")   # «cuoci 20 minuti, aspetta 5 minuti, sforna»
_RIEMPI = re.compile(r"(?:(?:facciamo|mettiamo|metti(?:l[oaie]|ci)?|scrivi(?:l[oa])?|fai|sono|era(?:no)?|e'|diciamo|direi|meglio|piuttosto|make (?:it|that)|let's say|say|it's|it is|it was|c'est|mettons|disons|es|son|seria|lieber|eher|doch|besser|volevo dire|cioe|no),? ){0,3}")
_FORSE = re.compile(r"(?:forse|magari|quasi|almeno|minimo|massimo|al (?:minimo|massimo)|solo|soltanto|anche|pure|circa|ogni|maybe|perhaps|only|also|at least|almost|every|vielleicht|nur|auch|peut-etre|seulement|aussi|quiza|solo|tambien|talvez|so|tambem) ")
_FINE_FRASE = re.compile(rf"[?!;\n§]|\.(?= (?!(?:{_M}|bis|und|oder|nein)\b))")
_MATTINA = r"(?:mattin[ao]|morning|matin|manana|manha|vormittags?|morgens?|fruh|am)"
_SERA = r"(?:pomeriggio|sera|notte|afternoon|evening|night|apres-midi|soir|nuit|tarde|noche|noite|nachmittags?|abends?|nachts?|pm)"
_PARTE = re.compile(rf" (?:(?:di|del|della|in|nel|alla|al|la|de|du|da|por|this|the|dieser?) ){{0,2}}(?P<parte>{_MATTINA}|{_SERA}|pranzo|cena)\b")
_IN_PUNTO = re.compile(r" (?:in punto|precise|spaccate|circa|sharp|o'clock|compres[oa]|inclus[oa]|prossim[oa]|next|prochaine?|proxim[oa]|que viene|que vem|puntuali|presto|tardi|early|late)\b")
_A_TESTA = (r"(?:a (?:persona|testa|coppia|famiglia|notte|settimana|pezzo|bambino|ora|trimestre|semestre|lezione|partita|copia)|al (?:mese|giorno|kg|chilo|litro|metro|pezzo|trimestre)|all'(?:ora|anno|etto)|l'(?:ora|uno|una|anno)|la (?:settimana|notte|lezione)|il (?:mese|chilo|pezzo)"
            r"|cad(?:auno|a uno|\.)?|ciascun[oa]|each|apiece|cada un[ao]|chacune?|(?:per|an?) (?:person|head|hour|day|week|month|year|night|piece|kg)|pro (?:person|stunde|tag|woche|monat|nacht|stuck|kopf)|par (?:personne|heure|jour|semaine|mois|nuit)|por (?:persona|pessoa|hora|dia|semana|mes|noche|noite)|al (?:mes|dia)|a la hora|ao (?:mes|dia))\b")
_COMPLEMENTO = re.compile(rf" (?:(?P<testa>{_A_TESTA})|(?:di|d'|of|de|von|do|da) ?(?P<di>[a-z]{{3,}}(?: (?!(?:and|und|con|per|with|plus|mit|avec|pour|para)\b)[a-z]{{3,}})?)|di ogni [a-z]+)")
# La cosa detta solo dopo il valore nuovo: «2 litri, anzi 3, di latte», «200 g, nein, 250 g Mehl».
_DI_CHE = re.compile(r" ?,? ?(?:di |d'|of |de |von )(?!(?:cui|sicuro|certo|piu|meno|fila|media|solito|norma|listino|base|(?:lungh|largh|alt)ezza|profondita|peso|diametro|spessore|anticipo|ritardo|length|width|height|lange|breite|hohe|long|large|haut|largo|ancho|alto|comprimento|largura|altura)\b)([^\d,.;:!?()|\n§]{3,40})")
_E_POI = r"(?:ed?|con|per|piu|and|with|for|plus|und|mit|fur|et|avec|pour|y|para|ou?|or|oder|com)"
_COMPOSTO = re.compile(rf" (?:a|da|per) [a-z]{{3,20}}(?= ?(?:\Z|[,.;:!?\n)§])| {_E_POI} )")
_LA_COSA = re.compile(rf"((?: (?!{_E_POI} )[a-z]{{3,20}}){{1,3}})(?= ?(?:\Z|[,.;:!?\n)§])| {_E_POI} )")
_PERIODI = (rf"(?:{_SETT}|{_M}|festiv[oi]|ferial[ei]|prefestiv[oi]|week ?-?end|fine settimana|feste|festa|vacanz[ae]|estate|inverno|primavera|autunno|(?:alta |bassa )?stagione|saldi|pranzo|cena|summer|winter|spring|autumn|holidays?|weekends?|sommer|winter|ete|hiver|vacances|verano|invierno|verao|inverno|feiertage\w*|wochenende\w*)")
_RESTRINGE = re.compile(rf"(?:(?:ma |pero |e |but |aber |mais |mas )?(?:solo|soltanto|only|nur|seulement|so)\b|(?:ma |pero |but |aber |mais |mas )?(?:se(?! (?:possibile|puoi|potete|va bene|riesci|non ti|non e' un))|quando|qualora|a meno|if(?! possible)|when|unless|wenn|falls|quand|si(?! possible)|cuando"
                         rf"|(?:(?:in|nei|negli|nelle|nel|nella|di|d'|a|ad|al|ai|alla|la|il|i|le|gli|l'|durante|on|over|during|the|am|an|im|en|em|no|na|aux|los|las|el|aos|ogni|every|tutti i|tutte le|per (?:il|la|le|i)) ?){{1,2}}{_PERIODI}|sonntags|samstags|{_SETT})\b)")
_POI = re.compile(r"si' |(?:ed?|ma|pero|poi|quindi|cosi|allora|perche|siccome|visto che|dato che|che|tanto|grazie|per favore|perfavore|per piacere|ok(?:ay)?|ecco|va bene|scusa(?:mi|te)?|dai|and|but|so|then|because|since|please|thanks|thank you|und|aber|dann|weil|bitte|danke|et|mais|puis|car|parce que"
                  r"|merci|svp|y|pero|luego|porque|gracias|por favor|mas|depois|entao|obrigad[oa]|scrivi\w{0,4}|metti\w{0,3}|fai|fammi|falla|fallo|prepara(?:mi|lo|la)|stampa(?:mi|lo|la|ne)|manda(?:mi|lo|la|gli)|aggiungi\w{0,3}|salva\w{0,3}|crea(?:mi)?|write|make|put|print|send|schreib|mach|ecris|fais|escribe|haz|escreve|faz)\b")
_DOVE = re.compile(r"(?:in|nel|nello|nella|nell'|nei|negli|nelle|al|allo|alla|all'|ai|agli|a|ad|da|dal|dalla|dallo|dall'|dai|presso|davanti|vicino|fuori|sotto|dietro|su|sul|sulla|c/o|at|near|outside|on|im|bei|beim|vor|chez|au|aux|dans|devant|en|na|no|em)(?: |(?<='))")
_ALL_INFINITO = re.compile(r"(?:a|ad|per|di|da|to|zu|um zu|pour|para|de) [a-z]{2,}(?:are|ere|ire|rre|rsi|rl[oaie]|rci|rmi|rti|er|ir|ar|en)\b")
_CONGIUNZIONE = re.compile(r" ?,? ?(?:(?:ed?|o|oppure|and|or|und|oder|et|ou|y) ?)?")
_NEGATO = re.compile(r"\b(?:non|not|nicht|pas|no(?= (?:al?|el|las?|de|en|por|alle|il|le)\b)|nao|anziche|invece (?:di|che|del|delle|dal|dalle)|instead of|rather than|statt|au lieu d[eu]|en vez de|em vez de)\b[^,.;:|]{0,14}\Z")

_PERCHE = re.compile(r"[ ,]{0,3}(?:perche|poiche|siccome|visto che|dato che|che tanto|tanto|because|since|weil|parce que|car|porque|ya que|ja que) ([^.?!;\n§]{4,160})")
_FINE_DEL_PERCHE = re.compile(r"\b(?:ecco|e che|e poi|e niente|quindi|e (?:ri)?apr\w+|e sotto|e in fondo|e scriv\w+|e mett\w+|so|and then|und dann|et puis|y luego|e depois)\b")
# Il perche' e' solo per Jack se racconta lo sbaglio («il 10 ho guardato male il calendario»), o se in un avviso per il pubblico e' una faccenda sua di quel giorno («lunedì mi arriva il corriere»).
_LO_SBAGLIO = re.compile(r"\b(?:(?:ho|avevo) (?:sbagliat|confus|capit|lett|guardat|scritt|dett|vist|scambiat|dimenticat|controllat)\w*|mi (?:ero|sono|son|stavo) (?:sbagliat|confus|dimenticat|ricordat|accort|res[oa])\w*|ricordavo male|confondevo|i (?:was wrong|got it wrong|misread|mixed|forgot|just (?:checked|remembered|noticed))"
                         r"|my mistake|ich hab\w* (?:mich |es )?(?:geirrt|vertan|verlesen|verwechselt|vergessen)|je me (?:suis )?tromp\w*|j'ai (?:mal|confondu|oublie)|me (?:equivoque|confundi)|me enganei|confundi|errei)\b")
_IN_PRIMA = re.compile(r"\b(?:mi|io|ho|devo|sono|vado|mio|mia|miei|mie|me|i|i'm|my|ich|mein\w*|mir|mich|je|j'ai|mon|ma|mes|moi|yo|tengo|eu|meu|minha|tenho)\b")
_PER_IL_PUBBLICO = re.compile(r"\b(?:cartell[oi]|avvis[oi]|volantin|locandin|manifest|insegna|affigg|append|attacca|vetrina|porta del|bachec|sign\b|poster|flyer|notice|aushang|schild|affiche|panneau|cartel\b|aviso|cartaz)")
_A_QUALCUNO = re.compile(r"\b(?:richiest|permess|giustific|letter[ae]\b|e?-?mail\b|messagg|rispond|scriv\w* (?:a|al|alla|ai|agli) |domanda di|request|letter\b|message|brief\b|lettre|carta\b|correo|mensa)")
_VERBATIM = re.compile(r"\b(?:traduc\w*|trascriv\w*|parola per parola|testual\w+|translate|transcribe|word for word|ubersetz\w*|tradu(?:is|ire|zca|cir|zir)\w*)\b")

_MINUTI = {"mezza": 30, "mezzo": 30, "un quarto": 15, "3 quarti": 45, "tre quarti": 45, "media": 30, "cuarto": 15, "meia": 30, "demie": 30, "demi": 30, "quart": 15, "le quart": 15}
_ORE_E = re.compile(r"\b(?P<p>alle ore|dalle ore|delle ore|alle|dalle|delle|ore|le|las|as|das|(?P<marca>anzi|no|scusa|facciamo|meglio),?) (?P<h>[01]?\d|2[0-4])(?: ?h| heures?| horas?)? (?:(?:e|y|et) (?P<e>mezz[ao]|un quarto|(?:3|tre) quarti|media|cuarto|meia|demie?|quart|[0-5]?[05](?= ?(?:\Z|[^\w ]"
                    rf"| (?:e|ed|ma|a|al|alla|alle|in|nel|nella|di|del|da|dal|per|con|che|anzi|scusa|no|precise|circa|davanti|fino|{_SETT})\b)))|(?:meno|menos|moins) (?P<meno>un quarto|cuarto|le quart|[0-5]?[05]))(?![\w'])")
_MEZZORE = re.compile(r"\b(?P<p>at |by |from |to |until |um |ab |bis |von |gegen )?(?P<che>half past|(?:a )?quarter past|(?:a )?quarter to|halb|viertel nach|viertel vor) (?P<h>1?\d)\b")


def _ora_detta(h: int, minuti: int) -> str:
    h, minuti = (h, minuti) if minuti >= 0 else (h - 1 if h > 1 else 12, 60 + minuti)
    return f"{h}:{minuti:02d}"


# «Alle 8 e 45, anzi facciamo 8 e 30»: poco prima parlava gia' di un'ora coi minuti.
_GIA_UN_ORA = re.compile(r"\b(?:alle|dalle|delle|ore|le) (?:[01]?\d|2[0-4]) ?(?:[:.] ?[0-5]\d|e (?:[0-5]?\d|mezz[ao]|un quarto|(?:3|tre) quarti)|meno )[^.!?\n\d]{0,40}(?:\b(?:alle|dalle|le|ore) \d{1,2}(?! ?(?:euro|€|person|post|pezz|copi))[^.!?\n\d]{0,20})?$")


def _come_ore(m: re.Match) -> str:
    """«alle 5 e mezza» → «alle 5:30», «alle 5 meno un quarto» → «alle 4:45»."""
    if m["marca"] and (m["e"] or m["meno"] or "").isdigit() and not _GIA_UN_ORA.search(m.string[max(0, m.start() - 60):m.start()]):   # «no 5 e 30»: non si sa
        return m[0]
    e = m["e"] or m["meno"]
    minuti = int(e) if e.isdigit() else _MINUTI[e]
    return f"{m['p']} {_ora_detta(int(m['h']), -minuti if m['meno'] else minuti)}"


def _come_mezzore(m: re.Match) -> str:
    minuti = 30 if m["che"] == "half past" else -30 if m["che"] == "halb" else 15 if m["che"].endswith(("past", "nach")) else -15
    return (m["p"] or "at ") + _ora_detta(int(m["h"]), minuti)


_SI_DICE = (
    (re.compile(rf"\b(?:primo|first|erste[rn]?|premier|primero|primeiro) (?=(?:di |de |of )?(?:{_M})\b)"), "1 "),
    (re.compile(r"\b(il|al|dal|del|nel) primo(?= ?(?:\Z|[,.;:!?\n)]))"), r"\1 1"),
    (re.compile(rf"\b(?:alle|dalle|delle|ore|verso le|per le|dopo le|entro le|tra le|fra le|al|dal|del|nel|il) sei\b|\b(?:in|per|a|da|anzi|no|scusa|aspetta|dire|correggo|meglio|facciamo),? sei(?= ?(?:\Z|[,.;:!?\n)]|e mezz|e un quarto|(?:anzi|no|scusa|a|o|{_UN})\b))"), lambda m: m[0][:-3] + "6"),
    (re.compile(rf"\bsei (?=(?:{_UN})\b)"), "6 "),
    (re.compile(r"\b(a|da|de)ll'una\b"), r"\1lle 1"),
    (re.compile(r"\b(verso|per|dopo|entro) l'una\b"), r"\1 le 1"),
    (re.compile(r"\b(da|fino a|a|per|entro|verso|dopo) mezzogiorno( e mezz[oa])?\b"), lambda m: ({"da": "dalle", "fino a": "fino alle", "a": "alle"}.get(m[1]) or m[1] + " le") + (" 12:30" if m[2] else " 12")),
    (re.compile(rf"\bun'ora\b|\b(?:un|una) (?=(?:{_UN})\b)"), lambda m: "1 ora" if m[0] == "un'ora" else "1 "),
    (_ORE_E, _come_ore), (_MEZZORE, _come_mezzore))


def _piano(testo: str) -> str:
    """La richiesta in piccolo: numeri in cifre, orari come «5:30», senza accenti e senza quello che sta fra virgolette (e' testo da scrivere, non si corregge niente)."""
    t = re.sub(r"[«\"“„][^«»\"“”„\n]{0,2000}[»\"”“]", " § ", testo[:6000])
    t = re.sub(r"(?<!\w)([èÈ]|[sS][ìÌ])(?![\w'’])", lambda m: "e'" if m[0] in "èÈ" else "si'", t)   # «martedì è festa»: senza accento sarebbe «martedì e festa»
    t = re.sub(r"[^\S\n]+", " ", liscio(conti_detti.cifre(t)))
    for cerca, metti in _SI_DICE:
        t = cerca.sub(metti, t)
    return t


# Parole che non dicono di che cosa si parla.
_COMUNI = frozenset(_radice(p) for p in """che chi cui non con per una uno alla alle allo agli del della dello dei degli delle dal dalla dallo dai dagli dalle nel nella nello nei negli nelle sul sulla sullo sui sugli sulle col gli loro suo sua suoi sue mio mia miei mie tuo tua nostro nostra nostri nostre vostro vostra come anche solo piu meno poi dopo prima
  ancora gia sempre mai molto poco tutto tutti tutte tutta ogni altro altri altra altre stesso questo questa questi queste quello quella quelli quelle qui qua allora quindi cioe ecco insomma magari forse circa verso fino entro durante mentre senza sopra sotto dentro fuori tra fra pero perche
  siccome visto dato cosi sono siamo siete sei era erano essere stato stata sara saranno sia hai abbiamo hanno avere aveva fai fare fatto faccio facciamo fanno vai vado andiamo vanno andare viene vieni vengo veniamo vengono venire dice dico dire detto dimmi devo devi deve dobbiamo devono puo puoi
  posso possiamo possono vuole voglio vogliamo vorrei serve servono bisogna resta restano rimane vediamo vederci vedere aspettiamo aspetta aspettare scrivi scrivimi scrivere scrivigli prepara preparami preparare metti mettici mettimi mettere fammi crea creami stampa stampami manda mandami mandare
  invia aggiungi salva segna segnami ricorda ricordami prenota prenotami fissa sposta cambia correggi terra terranno tiene foglio foglietto cartello cartellino avviso documento file word excel pdf tabella lettera mail email messaggio biglietto volantino locandina manifesto invito circolare verbale
  preventivo listino elenco lista scheda menu ricetta programma comunicazione annuncio titolo nota promemoria bacheca costo costa costano prezzo prezzi quota importo tariffa euro spesa pagare pago paga giorno giorni data ora ore orario orari mattina pomeriggio sera notte oggi domani dopodomani
  settimana mese anno inizio fine inizia iniziano finisce parte partono appuntamento incontro ritrovo evento numero grazie prego ciao buongiorno buonasera salve gentile gentili egregio caro cara cari care cordiali saluti distinti favore piacere volevo scusa scusami scusate anzi meglio sbagliato correggo
  punto allora senti jack niente
  the and for with from that this these those are was were will have has had but you your our their his her its can could would should please write make create print send put add save note sign flyer poster letter message card invitation notice document table list price cost costs fee day date time hour
  start starts end ends see let then also only each more very just about into over under sorry wait mean actually rather type draft tell say
  der die das den dem des ein eine einen einem und oder aber mit von vom zum zur ist sind war wird werden wir ihr sie ich mein meine unser unsere nicht auch nur noch bitte schreib schreibe mach mache einladung aushang brief zettel notiz kostet kosten preis tag uhr nein besser gesagt
  les des une est sont etait nous vous elle ils elles mon mes notre nos votre vos pas aussi plus ecris fais prepare affiche lettre mot invitation prix coute cout jour heure pardon enfin veux dire
  los las una unos unas pero con por para son sera nos mis nuestro nuestra sus tambien solo mas escribe haz prepara cartel carta correo mensaje invitacion aviso precio cuesta dia hora mejor dicho perdon
  dos das uma mas com sao foi nosso nossa meu minha seu nao tambem escreve faz cartaz mensagem convite preco custa quer dizer melhor desculpa""".split())
# Senza la fine sembrano una di quelle: «salvia» e «salva», «pere» e «per», «foglie» e «foglio».
_COSE_VERE = frozenset("aglio alloro biglietti cane cani dose dosi filo fili fogli foglie pere salvia terra timo tables mesas peras".split())


# Lui dice «apre alle 9», nel foglio c'e' «Apertura: 9:00».
_FAMIGLIA = {_radice(p): _radice(riga.split()[0]) for riga in ("apertura apre aprono aprire apriamo abre abren abrem abertura", "chiusura chiude chiudono chiudere chiudiamo", "durata dura durano durare", "altezza alto alta alti alte", "uscita esce escono uscire usciamo",
                                                               "ouverture ouvre ouvrent", "offnung offnet offnen", "schliessung schliesst schliessen", "cierre cierra cierran", "fechamento fecha fecham", "height high tall", "length long", "width wide", "hohe hoch") for p in riga.split()}


def _parole(t: str) -> frozenset[str]:
    return frozenset(_FAMIGLIA.get(r, r) for p in re.findall(r"[a-z]{3,30}", t) if ((r := _radice(p)) not in _COMUNI or p in _COSE_VERE) and p not in _N_SETT and p not in _N_MESE and p not in _UNITA)


def _parenti(a, b) -> bool:
    """Hanno una parola in comune: «chiusi» e «chiusura»."""
    return any(x == y or min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x)) for x in a for y in b)


def _che_misura(u: str) -> str:
    """Grammi e chili sono la stessa, gradi e minuti no."""
    return _GRANDEZZA.get(_UNITA[u], _UNITA[u])


_CONTATI = ("soldi", "percento", "misura", "numero")
_UN_PREZZO = re.compile(r"\b(?:cost\w*|prezz\w*|quot[ae]|import\w*|tariff\w*|contribut\w*|spes[ae]|tot\w*|ingresso|biglietto|price|fee|cost|charge|entry|ticket|preis|kosten|gebuhr|prix|cout|tarif|precio|cuota|preco|valor)\b")


def _di_che_cosa(t: str, valori: list[_Valore], x: _Valore, fine: int | None = None, saltati=()) -> frozenset[str]:
    """Le parole della cosa di cui si dice quel valore: «piega» in «taglio 25 euro, piega 20 euro», «lievito» in «10 g di lievito». «fine» = dove la frase smette di parlarne."""
    fine = len(t) if fine is None else fine
    inizio = max((m.end() for m in _FINE_FRASE.finditer(t, max(0, x.da - 400), x.da)), default=max(0, x.da - 400))
    inizio = max(inizio, t.rfind("|", 0, x.da) + 1) if x.tipo in _CONTATI and _parole(t[t.rfind("|", 0, x.da) + 1:x.da]) else inizio
    basta = min(fine, m.start() if (m := _FINE_FRASE.search(t, x.a)) else len(t))
    vicini = [v for v in valori if v is not x and v is not x.altro and v not in saltati and v.tipo == x.tipo and inizio <= v.da < basta and (x.tipo != "misura" or _che_misura(v.v["u"]) == _che_misura(x.v["u"]))]   # «180 gradi per 35 minuti»: parlano della stessa cosa
    if x.tipo not in _CONTATI and not vicini:
        return _parole(t[inizio:basta])
    dopo = min([basta, *(v.da for v in valori if v.da >= x.a and v is not x.altro), *(k for s in ",(:|" if (k := t.find(s, x.a)) >= 0)])
    if x.tipo in _CONTATI and (c := re.match(r" ?(?:di |d'|of |de |von |do |da )(?!cui\b)([^\d]{3,60})", t[x.a:dopo])) and (sue := _parole(c[1])):
        return sue
    pezzi, prima = re.split(r"[,:(|]", t[max([inizio, *(v.a for v in vicini if v.a <= x.da)]):x.da]), frozenset()
    while pezzi and not (prima := _parole(pezzi[-1])):
        if len(pezzi) > 1 and _UN_PREZZO.search(pezzi.pop()) and re.search(r"\d", pezzi[-1]):   # «ore 17 ritiro, quota 20 euro»: «ritiro» parla delle 17
            break
        pezzi = pezzi if len(pezzi) > 1 or _parole(pezzi[0]) else []
    return prima | _parole(t[x.a:dopo]) | ({_radice(x.cosa)} - _COMUNI if x.cosa and not prima else frozenset())


def _con_l_articolo(n: int) -> str:
    return f"l'{n}" if n in (1, 8, 11) else f"il {n}"


def _nome_mese(n: int) -> str:
    return _MESI[0][n - 1]


def _scritto(tipo: str, v: dict, detto: tuple) -> str:
    """Il valore com'e' giusto dirlo a Jack: «11 gennaio», «alle 5:30», «4 chili»."""
    if tipo == "giorno":
        n, mese, sett = detto
        davanti = f"{v.get('detto') or _SETTIMANE[0][sett]} " if sett is not None else ""
        return f"{davanti}{n} {v.get('scritto') or _nome_mese(mese)}" if mese else f"{davanti}{n}" if davanti else _con_l_articolo(n)
    if tipo == "ora":
        return f"alle {detto[0]}" + (f":{detto[1]:02d}" if detto[1] else "")
    if tipo in ("settimana", "mese"):
        return v["scritto"]
    if tipo == "soldi":
        return f"{v['u']}{v['n']}" if v.get("prima") else f"{v['n']} {v['u']}"
    if tipo == "percento":
        return f"{v['n']}%"
    if tipo in ("misura", "numero"):
        return f"{v['n']} {v['u']}" if v.get("u") else str(v["n"])
    return str(v.get("detto") or v.get("che") or "")


def _detto(x: _Valore) -> tuple:
    """Il valore in una forma che si confronta."""
    v = x.v
    return {"giorno": lambda: (v["n"], v.get("mese"), v.get("sett")), "ora": lambda: (v["h"], v["min"], v.get("ap") or ""), "settimana": lambda: (v["sett"],), "mese": lambda: (v["mese"],), "telefono": lambda: (v["n"],), "anno": lambda: (int(v["n"]),), "quando": lambda: (v["che"],),
            "soldi": lambda: (_quanto(v["n"], True),), "percento": lambda: (_quanto(v["n"]),), "misura": lambda: (_quanto(v["n"]), _UNITA.get(v["u"])), "numero": lambda: (_quanto(v["n"]), _radice(x.cosa) if x.cosa else "")}[x.tipo]()


def _unita_giusta(u: str, prima: str, dopo: str) -> str:
    """«un litro, anzi due» → litri."""
    return u if (_quanto(prima) == 1) == (_quanto(dopo) == 1) else _UNO.get(u, u) if _quanto(dopo) == 1 else _TANTI.get(u, u)


def _unisci(a: _Valore, b: _Valore, oggi: datetime.date) -> Cambio | None:
    """Il valore nuovo prende da quello di prima il pezzo che non ha ripetuto: «il 10 gennaio, anzi l'11». None = non sono la stessa cosa, o e' uguale."""
    prima, dopo, v, w = a.tipo, b.tipo, a.v, dict(b.v)
    if "anno" in (prima, dopo):   # «una bici del 2016, anzi del 2018»
        n, k = str(v.get("n")), str(w.get("n"))
        return Cambio("anno", n, k, (int(n),), (int(k),), ruolo=a.ruolo) if {prima, dopo} <= {"anno", "numero"} and n != k and all(z.isdigit() and 1900 <= int(z) <= 2100 for z in (n, k)) else None
    if dopo == "numero" or dopo == "giorno" and not w.get("mese") and w.get("sett") is None and prima in _CONTATI:   # «20 euro, no scusa, 25», «del 15 per cento, anzi del 25»
        n = str(w["n"])
        if prima in ("giorno", "ora"):
            if not n.isdigit() or prima == "giorno" and not 1 <= int(n) <= 31 or prima == "ora" and int(n) > 24:
                return None
            w = {"n": int(n), "mese": None, "scritto": "", "qn": w["qn"]} if prima == "giorno" else {"h": int(n), "min": 0}
        elif prima in ("soldi", "percento", "misura"):
            w = {**w, "n": n, "u": _unita_giusta(v["u"], v["n"], n) if prima == "misura" else v["u"], "prima": v.get("prima")}
        elif prima != "numero":
            return None
        b, dopo = _Valore(prima, b.da, b.qui, b.a, b.p, w, cosa=a.cosa), prima
    if prima == "numero" and dopo != "numero":   # «3, anzi 4 copie», «il 25, anzi il 26 dicembre»
        n = str(v["n"])
        if dopo in ("soldi", "percento", "misura"):
            v = {**v, "u": _unita_giusta(w["u"], w["n"], n) if dopo == "misura" else w["u"], "prima": w.get("prima")}
        elif dopo in ("ora", "giorno") and n.isdigit() and 1 <= int(n) <= (24 if dopo == "ora" else 31):
            v = {"h": int(n), "min": 0} if dopo == "ora" else {"n": int(n), "mese": None, "scritto": ""}
        else:
            return None
        a, prima = _Valore(dopo, a.da, a.qui, a.a, a.p, v), dopo
    if prima == "numero":   # la cosa contata si dice una volta sola: «12 soci, anzi 13»
        if a.cosa and b.cosa and _radice(a.cosa) != _radice(b.cosa) or b.cosa and not a.cosa:
            return None
        v, w, b = {**v, "u": a.cosa}, {**w, "u": b.cosa or a.cosa}, _Valore("numero", b.da, b.qui, b.a, b.p, b.v, cosa=a.cosa)
        a = _Valore("numero", a.da, a.qui, a.a, a.p, a.v, cosa=a.cosa)
    if dopo == "mese" and prima == "giorno":
        if not v.get("mese"):
            return None
        w, dopo = {"n": v["n"], "mese": w["mese"], "scritto": w["scritto"]}, "giorno"
    if dopo == "settimana" and prima == "giorno":   # «lunedì 4 gennaio, anzi martedì»: il giorno lo dice il calendario
        if v.get("sett") is None or not v.get("mese") or not (g := _prossimo(v["n"], v["mese"], oggi)):
            return None
        if g.weekday() == w["sett"]:   # il 4 era gia' un martedì: aveva sbagliato solo il nome
            w = {**v, "sett": w["sett"], "detto": w["scritto"]}
        elif g.weekday() == v["sett"]:
            nuovo = g + datetime.timedelta(days=w["sett"] - v["sett"])
            w = {"n": nuovo.day, "mese": nuovo.month, "sett": w["sett"], "detto": w["scritto"], "scritto": v["scritto"] if nuovo.month == v["mese"] else ""}
        else:
            return None
        dopo = "giorno"
    if prima != dopo:
        return None
    if prima == "giorno":
        mese = w.get("mese") or v.get("mese")
        v = {**v, "mese": v.get("mese") or mese, "scritto": v.get("scritto") or (w.get("scritto") if not v.get("mese") or v.get("mese") == mese else "")}
        w = {**w, "mese": mese, "scritto": w.get("scritto") or (v.get("scritto") if v["mese"] == mese else "")}
        da, al = (v["n"], v["mese"], v.get("sett")), (w["n"], mese, w.get("sett"))
        if da[:2] == al[:2] and (al[2] is None or da[2] == al[2]):
            return None
        return Cambio("giorno", _scritto("giorno", v, da), _scritto("giorno", w, al), da, al, ruolo=a.ruolo)
    if prima == "misura" and _che_misura(v["u"]) != _che_misura(w["u"]):
        return None
    da, al = _detto(_Valore(prima, 0, 0, 0, (), v, cosa=a.cosa)), _detto(_Valore(prima, 0, 0, 0, (), w, cosa=b.cosa or a.cosa))
    if prima == "ora":
        al = _stessa_meta(da, al)
    if da == al or prima == "ora" and da[:2] == al[:2]:
        return None
    return Cambio(prima, _scritto(prima, v, da), _scritto(prima, w, al), da, al, ruolo=a.ruolo)


def _am_o_pm(h: int, ap: str, nuova: int) -> str:
    """«11 am, I mean at 4» e' pm, «5 pm, make that 6» anche; «5 pm, make that 9:30» non si sa: ""."""
    if ap == "am":
        return "pm" if nuova in (12, 1, 2, 3, 4, 5, 6) and 7 <= h <= 11 else "am" if nuova < 12 else ""
    return "pm" if nuova <= 12 and abs(nuova % 12 - h % 12) <= 3 else ""


def _stessa_meta(da: tuple, a: tuple) -> tuple:
    """«alle 11, anzi all'una» sono le 13, «alle 15, anzi alle 4» le 16. «alle 17, anzi alle 9» sono le 9, come l'ha detto."""
    h, mi, ap = a
    if da[2]:
        return h, mi, ap or (_am_o_pm(da[0], da[2], h) if h <= 12 else "")
    return h + 12 if not ap and (da[0] in (10, 11, 12) and h <= 3 or da[0] >= 13 and h <= 6) and h else h, mi, ap


def _prossimo(giorno: int, mese: int, oggi: datetime.date, anno: int = 0) -> datetime.date | None:
    return next((d for a in ((anno,) if anno else (oggi.year, oggi.year + 1)) if (d := date_campo._data(a, mese, giorno)) and (anno or d >= oggi)), None)


_UN_ANNO = re.compile(r"(?:19|20)\d\d")


def _adatto(a: _Valore, b: _Valore) -> bool:
    """b puo' prendere il posto di a."""
    if a.tipo == b.tipo:
        return a.tipo != "misura" or _che_misura(a.v["u"]) == _che_misura(b.v["u"])
    if b.tipo == "numero":
        return a.tipo in ("giorno", "ora", *_CONTATI) and not (b.cosa and a.tipo in ("giorno", "ora")) or a.tipo == "anno" and _UN_ANNO.fullmatch(str(b.v["n"])) is not None
    if b.tipo == "giorno" and not b.v.get("mese") and a.tipo in ("soldi", "percento", "misura"):
        return bool(a.p and b.p and a.p[-1] == b.p[-1])
    return (a.tipo, b.tipo) in (("giorno", "mese"), ("giorno", "settimana")) or a.tipo == "numero" and b.tipo in ("misura", "soldi", "percento", "giorno", "ora") and not a.cosa


def _dopo_le_stesse(t: str, a: _Valore, b: _Valore, fine: int) -> int:
    """«100 grammi di zucchero, anzi 120 di zucchero», «12 euros le plat, je veux dire 14 euros le plat»: dove finiscono, dopo il nuovo, le parole che c'erano dopo il vecchio. 0 = non sono le stesse."""
    fra = t[a.a:fine].strip()
    return b.a + 1 + len(fra) if fra and re.match(rf" {re.escape(fra[:80])}(?![\w'])", t[b.a:b.a + 90]) else 0


def _quale_era(b: _Valore, prima: list[_Valore], fine: int, t: str) -> tuple[_Valore | None, bool]:
    """(il valore che b corregge, se non ce n'e' un altro che potrebbe essere). Negli intervalli conta quale capo ha detto: «dal 4 al 10, anzi dal 5»."""
    adatti = [a for a in prima if _adatto(a, b)]
    if not adatti:
        return None, False
    if b.ruolo:
        stessi = [a for a in adatti if a.ruolo == b.ruolo]
        if stessi:
            return stessi[-1], True
        if b.altro or any(a.ruolo for a in adatti[-1:]) and adatti[-1].altro:   # ne ha rifatto tutti e due i capi, e prima ce n'era uno solo
            return None, False
        return adatti[-1], not adatti[-1].ruolo or b.p[-1:] == adatti[-1].p[-1:] or len(adatti) == 1
    a = adatti[-1]
    if a.tipo in _CONTATI and _dopo_le_stesse(t, a, b, fine):
        return a, True
    if a.altro and a.altro in adatti and b.tipo not in ("mese", "settimana") and not (b.p and a.p and b.p[-1] == a.p[-1]):   # «dal 4 al 10, anzi il 5»: quale dei due?
        x, y, z = (_quanto(str(w.v.get("h" if a.tipo == "ora" else "n", w.v.get("n", w.v.get("h", 0))))) for w in (a, a.altro, b))
        return a, abs(z - x) < abs(z - y)
    if b.tipo == "numero":
        altri = {x.tipo for x in adatti} - {a.tipo}
        if altri & set(_CONTATI) or altri and a.tipo in _CONTATI and fine - a.a > 1:   # «4 persone alle 8, anzi 5»
            return a, False
    if a.tipo == "numero" and b.tipo != "numero":   # «3, anzi 4 copie»: il 3 e' quello solo se e' attaccato
        return (a, True) if fine - a.a <= 1 else (None, False)
    return a, True


def _a_peso(b: _Valore) -> bool:
    return b.tipo == "misura" and _GRANDEZZA.get(_UNITA[b.v["u"]]) in ("peso", "liquido")


def _detta_dopo(t: str, i: int, b: _Valore) -> frozenset[str]:
    """Di che cosa parla la correzione, se lo dice solo dopo: «100 g, anzi 120 g di zucchero»."""
    if (m := _DI_CHE.match(t, i)) and not _ALL_INFINITO.match(t[i:i + 60].lstrip(" ,")):
        return _parole(re.split(rf" {_E_POI} ", m[1] + " ")[0])
    return _parole(m[1]) if _a_peso(b) and (m := _LA_COSA.match(t, i)) else frozenset()


def _regge(t: str, i: int, b: _Valore, debole: bool, valori: list[_Valore], fra: str) -> bool:
    """Dopo il valore nuovo la frase finisce, o va avanti con dell'altro: allora prende davvero il posto di quello di prima. «anzi 3 euro nei festivi», «anzi martedì lavoro»: no."""
    parte_a, parte_b = _PARTE.match(fra), _PARTE.match(t, i)
    if parte_b and not debole:
        if parte_a and parte_a["parte"] != parte_b["parte"]:
            return False
        i = parte_b.end()
    if not debole and (m := _IN_PUNTO.match(t, i)):
        i = m.end()
    if b.tipo in _CONTATI and (c := _COMPLEMENTO.match(t, i)) and (c["testa"] or not debole):   # «15 euro, anzi 18 euro a testa»: va bene se prima non aveva detto «al mese»
        p = _COMPLEMENTO.match(fra) or _COMPLEMENTO.search(fra)
        if p and " ".join(p[0].split()) != " ".join(c[0].split()) or c["di"] and not p and b.tipo == "numero" and not b.cosa:   # «40 ore, anzi 2 di straordinario»
            return False
        if c["di"] and b.tipo in ("misura", "numero") or c["testa"]:
            i = c.end("testa" if c["testa"] else "di")
            if c["di"] and (m := re.compile(r"(?: [a-z']+){0,3}(?= ?(?:\Z|[,.;:!?\n)§]))").match(t, i)):
                i = m.end()
    elif not debole and not fra.strip() and _a_peso(b) and (m := _LA_COSA.match(t, i)) and m[1].split()[0] not in _NON_COSE and not _RESTRINGE.match(m[1][1:] + " "):   # «nein, 250 g Mehl und 2 Eier»
        i = m.end()
    resto = t[i:i + 100].lstrip(" ")
    # un altro valore dello stesso tipo subito dopo: e' un elenco, non una correzione
    dopo = next((x for x in valori if x.da >= i), None)
    if dopo and dopo.tipo == b.tipo and _CONGIUNZIONE.fullmatch(t[i:dopo.da]) and not (b.tipo in ("misura", "numero") and (b.tipo == "numero" and dopo.cosa and dopo.cosa != b.cosa or b.tipo == "misura" and dopo.v["u"] != b.v["u"])) and not (
            b.tipo in _CONTATI and re.match(r" ?(?:di|d'|of|de|von) ?[a-z]", t[dopo.a:dopo.a + 6])):
        return False
    if not resto or resto[0] in ".;!?\n)]§…:":
        return True
    if resto[0] in ",–—-":
        poi = resto[1:].lstrip(" ,–—-")
        return not _RESTRINGE.match(poi) and not (debole and dopo and dopo.tipo == b.tipo and t[i:dopo.da].strip(" ,") == "")
    if debole or _RESTRINGE.match(resto):
        return False
    if _POI.match(resto):
        return not _RESTRINGE.match(re.sub(r"\A(?:ed?|ma|pero|and|but|und|aber|et|mais|y|mas) ", "", resto)) or bool(re.match(r"(?:ed?|and|und|et|y) ", resto))
    if _ALL_INFINITO.match(resto):
        return True
    if b.tipo in ("ora", "giorno", "settimana", "mese"):
        return bool(_DOVE.match(resto)) and not (dove := _DOVE.match(fra.strip() + " ")) or bool(_DOVE.match(resto)) and dove[0] == _DOVE.match(resto)[0] and fra.split()[1:2] == resto.split()[1:2]
    return bool(b.tipo in ("misura", "numero") and dopo and dopo.tipo in ("ora", "giorno", "settimana", "quando") and dopo.da - i <= 1 and set(dopo.p) & {"per", "entro", "for", "by", "fur", "pour", "para"})


_LO_RIDICE = re.compile(r" ?[,.]{0,3} ?(?:si'?|ecco|esatto|giusto|proprio|ok|yes|yeah|right|ja|genau|oui|sim|eso)(?:,? (?:si'?|ecco|esatto|giusto|ok|yes|ja|oui|sim))?,? ")


def _ribadito(t: str, i: int, nuovi: list[_Valore], valori: list[_Valore]) -> int:
    """«anzi no, venerdì 15, sì, venerdì, e si fermano due notti»: ha solo ridetto quello nuovo, non e' un'altra cosa. Ritorna dove finisce (26/12/2026)."""
    while m := _LO_RIDICE.match(t, i):
        v = next((v for v in valori if v.da == m.end()), None)
        if not v or not any(v.v.get("sett") == b.v.get("sett") if v.tipo == "settimana" and b.tipo in ("settimana", "giorno") else
                            v.tipo == b.tipo and (_quanto(v.v["n"]) == _quanto(b.v["n"]) if v.tipo == "numero" else _detto(v)[:2] == _detto(b)[:2] or v.tipo == "giorno" and _stesso("giorno", _detto(b), v)) for b in nuovi):
            break
        i = v.a
    return i


def _un_totale(a: _Valore, b: _Valore, valori: list[_Valore]) -> bool:
    """«Il pacco pesa 3 kg, anzi 2 kg di libri e 1 kg di vestiti»: forse dice com'e' fatto, e non si corregge."""
    k = next((k for k, v in enumerate(valori) if v is b), len(valori))
    poi = valori[k + 1] if k + 1 < len(valori) else None
    return bool(poi and a.tipo in _CONTATI and b.tipo == poi.tipo and a.v.get("u") in (None, b.v.get("u")) and b.v.get("u") == poi.v.get("u") and _quanto(a.v["n"]) == _quanto(b.v["n"]) + _quanto(poi.v["n"]))


def _ridetta(t: str, i: int, valori: list[_Valore], prima: list[_Valore]) -> _Valore | None:
    """«La cena è alle 8, anzi la cena è alle 9»: dopo la correzione ha ripetuto le stesse parole, col valore nuovo."""
    b = next((v for v in valori if v.da >= i), None)
    sue = re.sub(r"\A(?:(?:il|lo|la|i|gli|le|the|der|die|das|les|el|los|las|os?|as?) |l' ?)", "", t[i:b.da].strip()) if b and prima and b.da - i <= 60 else ""
    return b if len(sue) > 2 and re.search(rf"(?<![\w']){re.escape(sue)} ?\Z", t[max(0, prima[-1].da - 80):prima[-1].da]) else None


def _in_un_elenco(t: str, valori: list[_Valore], a: _Valore) -> bool:
    """«martedì e giovedì, anzi venerdì»: quale dei due?"""
    k = valori.index(a)
    return k > 0 and valori[k - 1].tipo == a.tipo and valori[k - 1] is not a.altro and bool(re.fullmatch(r" ?(?:,|/|ed?|o|oppure|and|or|und|oder|et|ou|y) ?", t[valori[k - 1].a:a.da])) and not (
        a.tipo == "misura" and valori[k - 1].v["u"] != a.v["u"] or a.tipo == "numero" and valori[k - 1].cosa != a.cosa)


def _perche(t: str, i: int, chiesto_piano: str) -> str:
    """Il motivo della correzione, solo se e' chiaro che lo racconta a Jack e non a chi leggera'."""
    if not (m := _PERCHE.match(t, i)):
        return ""
    sue = _FINE_DEL_PERCHE.split(m[1], maxsplit=1)[0].strip(" ,")
    if _LO_SBAGLIO.search(sue):
        return sue
    di_quel_giorno = any(x.tipo in ("giorno", "ora", "settimana", "quando") for x in _valori(sue))
    return sue if di_quel_giorno and _IN_PRIMA.search(sue) and _PER_IL_PUBBLICO.search(chiesto_piano) and not _A_QUALCUNO.search(chiesto_piano) else ""


@functools.lru_cache(maxsize=64)
def _senza_euro(a: _Valore, v: _Valore) -> bool:
    """«20 euro a Paolo e 20 a Lucia, anzi 30 a Lucia»: sono gli stessi 20 euro, e quelli di Paolo restano (26/12/2026)."""
    nudo = a if a.tipo == "numero" else v
    return {a.tipo, v.tipo} == {"numero", "soldi"} and not nudo.cosa and _quanto(a.v["n"], True) == _quanto(v.v["n"], True)


def _lette(testo: str, giorno: datetime.date) -> tuple[tuple[Cambio, ...], tuple[Cambio, ...]]:
    """(le correzioni, i dubbi): nei dubbi c'e' una parola che di solito corregge, ma la frase si puo' leggere anche in un altro modo."""
    if not _C_E_UNA_MARCA.search(liscio(testo[:6000])):
        return (), ()
    t = _piano(testo)
    if _VERBATIM.search(t):
        return (), ()
    valori, fatte, dubbi, usati = _valori(t), [], [], []
    comincia = {v.da: v for v in valori}
    for m in _MARCHE.finditer(t):
        if len(fatte) >= 8:
            break
        debole = not m["forte"]
        fine = len(t[max(0, m.start() - 12):m.start()].rstrip(" ,:–—-" if debole and t[max(0, m.start() - 2):m.start()] != ". " else " ,;:.…–—-\n")) + max(0, m.start() - 12)   # «alle 4. No, alle 5.»
        sep = (_FRA_DEBOLE if debole else _FRA_FORTE).match(t, m.end()).end()
        if _FORSE.match(t, sep):
            continue
        inizio = max((x.end() for x in _FINE_FRASE.finditer(t, max(0, fine - 300), fine)), default=max(0, fine - 300))
        negato = _NON_QUELLO.match(t, sep)   # «scusa, non alle 4 ma alle 5»
        dopo = _RIEMPI.match(t, negato.end() if negato else sep).end()
        b = comincia.get(dopo) or comincia.get(sep)
        prima = [v for v in valori if inizio <= v.da and v.a <= fine]
        prima = [v for v in prima if v is prima[-1] or not any(v is y for _x, y in usati)]   # «taglio 20 anzi 22, piega 15 anzi 16»: il 22 e' gia' a posto
        b = b or not debole and _ridetta(t, sep, valori, prima) or None
        if negato and b and (ma := _MA_QUELLO.match(t, b.a)) and (c := comincia.get(ma.end())):
            prima, b, fine = [b], c, b.a
        elif negato:
            continue
        if not b or not prima or _CHIEDE_SCUSA.search(m[0]) and b.p[:1] and b.p[0] in _PER and prima[-1].p[:1] != b.p[:1]:   # «je passe lundi, pardon pour vendredi»: si scusa e basta
            continue
        if debole and (fine - prima[-1].a > 1 and not re.fullmatch(rf"{_PARTE.pattern}| {_A_TESTA}", t[prima[-1].a:fine])
                       and not (b.tipo in ("soldi", "misura") and prima[-1].v.get("u") == b.v["u"] and re.fullmatch(r"(?: [a-z']{1,12}){1,3}", t[prima[-1].a:fine])) or _CHIEDE_DI_ASPETTARE.match(m["debole"]) and b.tipo == "misura" and _GRANDEZZA.get(_UNITA[b.v["u"]]) == "tempo"):
            continue
        if not debole and "wait" in m["forte"] and sep == m.end() + 1 and b.tipo == "misura" and _GRANDEZZA.get(_UNITA[b.v["u"]]) == "tempo":   # «no, wait 5 minutes»
            continue
        nuovi = [b]
        while (c := next((v for v in valori if v.da >= nuovi[-1].a), None)) and t[nuovi[-1].a:c.da] in ("", " ") and len(nuovi) < 4 and c.tipo not in ("numero", "misura", "soldi", "percento"):
            nuovi.append(c)
        coppie, sicura, nudo, in_piu = [], True, False, 0
        for b in nuovi:
            a, unico = _quale_era(b, [v for v in prima if fine - v.a <= 60 and v not in (x for x, _y in coppie)], fine, t)
            if a is None:
                if coppie and (b.altro is coppie[-1][1] and b.ruolo == "fine" or b.tipo == "ora" and coppie[-1][1].tipo in ("settimana", "giorno", "quando")):   # «sabato, anzi domenica alle 9»: l'ora prima non c'era
                    in_piu += 1
                else:
                    sicura = False   # dice anche una cosa in piu': «anzi alle 8 dal 3 marzo»
                continue
            if a.tipo == b.tipo == "numero" and b.cosa and not a.cosa and fine - a.a <= 1 and (not a.p or a.p[-1] in _CONTA) and _parole(re.split(r"[,:(|]| (?:che|that|dass|que) ", t[inizio:a.da])[-1]) <= _SI_CONTANO:   # «ordina 5, anzi 6 casse»: il 5 conta le stesse cose
                a.cosa, nudo = b.cosa, True
            coppie.append((a, b))
            sicura = sicura and unico and not _in_un_elenco(t, valori, a)
        if not coppie or debole and (len(coppie) + in_piu != len(nuovi) or not sicura or coppie[0][0].tipo != coppie[0][1].tipo and coppie[0][1].tipo != "numero"):
            continue
        fra, fino = t[max(a.a for a, _b in coppie):fine], nuovi[-1].a
        if len(coppie) == 1 and (stesse := _dopo_le_stesse(t, *coppie[0], fine)):
            fra, fino = "", stesse
        elif (cosa := nuovi[-1].cosa) and nuovi[-1].tipo == "numero":
            if _radice(cosa) != _radice(coppie[-1][0].cosa or "§"):
                sicura = False   # «30 posti, anzi 12 prenotati»
            fino += len(cosa) + 1
            fino = m1.end() if nudo and (m1 := _COMPOSTO.match(t, fino)) else fino   # «12, anzi 14 sacchi a pelo»
        elif coppie[-1][0].tipo == "numero" and coppie[-1][0].cosa:
            fra = fra.replace(" " + coppie[-1][0].cosa, "", 1)
        fino = _ribadito(t, fino, nuovi, valori)
        regge = _regge(t, fino, nuovi[-1], debole, valori, fra)
        la_cosa = _detta_dopo(t, fino, nuovi[-1]) if len(coppie) == 1 and coppie[0][0].tipo in _CONTATI and t[coppie[0][0].a:fine].strip() in ("", coppie[0][0].cosa) else frozenset()
        if nudo and not la_cosa:   # «ordina 5, anzi 6 casse»
            la_cosa = frozenset({_radice(nuovi[-1].cosa)}) - _COMUNI
        if _E_MEZZO.match(t, fino) or _E_MEZZO.match(t, coppie[-1][0].a):   # «7 ore e mezza, anzi 8»: due pezzi, li legge l'AI
            continue
        cc = [(c, a, b) for a, b in coppie if (c := _unisci(a, b, giorno))]
        if not cc:
            continue
        if not (regge and sicura) or debole and in_piu or la_cosa and _un_totale(*coppie[0], valori):
            if not debole or _CHIEDE_SCUSA.search(m[0]) and sicura and fine - prima[-1].a <= 1:   # «mardi, pardon, mercredi à 17 h»: si dice almeno di guardare bene
                dubbi += [c for c, _a, _b in cc]
            continue
        fine_parte = p.end() if (p := _PARTE.match(t, fino)) else fino
        motivo = _perche(t, fine_parte, t)
        del_motivo = range(fine_parte, fine_parte + (_PERCHE.match(t, fine_parte).end() - fine_parte if motivo and _LO_SBAGLIO.search(motivo) else 0))
        for c, a, b in cc:
            altri = [v for v in valori if v is not a and v not in nuovi and v.da not in del_motivo]
            uguali = [v for v in altri if (_stesso(c.tipo, c.da, v) or c.tipo == v.tipo == "numero" and not v.cosa and _quanto(v.v["n"]) == c.da[0] or _senza_euro(a, v)) and not _NEGATO.search(t[max(0, v.da - 24):v.da])]
            c.certo = not uguali
            c.sola = not [v for v in altri if v.tipo == c.tipo and v is not a.altro and not _stesso(c.tipo, c.a, v) and v not in (x for x, _y in usati)]
            c.intorno, c.motivo = la_cosa or _di_che_cosa(t, valori, a, fine, nuovi), motivo
            c.dove = ((a.da if c.tipo == "ora" else a.qui, a.a), (fine, fino), " ".join(t[x.da:x.a].strip() for x in nuovi if not any(x is y for _x, y in coppie)))
            altre = [_di_che_cosa(t, valori, v) for v in uguali]
            c.dell_altra = frozenset().union(*altre) if all(altre) else frozenset()
            if a.altro and c.tipo == "giorno" and c.da[0] == c.a[0] and a.altro.v.get("mese") == c.da[1]:   # «dal 3 al 5 marzo, volevo dire aprile»: anche il 3 e' di aprile
                n = a.altro.v["n"]
                c.con = (Cambio("giorno", f"{n} {_nome_mese(c.da[1])}", f"{n} {_nome_mese(c.a[1])}", (n, c.da[1], None), (n, c.a[1], None), ruolo=a.altro.ruolo, intorno=c.intorno, sola=c.sola),)
            fatte.append(c)
            usati.append((a, b))
    return _in_fila(fatte, usati), tuple(dubbi[:4])


def _in_fila(fatte: list[Cambio], usati: list[tuple[_Valore, _Valore]]) -> tuple[Cambio, ...]:
    """«alle 4, anzi alle 5, anzi alle 6»: vale 6 per tutti e due; se torna al primo, il primo va bene."""
    for i in range(len(fatte) - 1, -1, -1):
        for k in range(i + 1, len(fatte)):
            if usati[k][0] is usati[i][1] and fatte[i].tipo == fatte[k].tipo:
                fatte[i].a, fatte[i].nuovo, fatte[i].certo = fatte[k].a, fatte[k].nuovo, fatte[i].certo and fatte[k].certo
    return tuple(c for c in fatte if c.da != c.a)


def correzioni(testo) -> list[Cambio]:
    """Le correzioni di quella richiesta, nell'ordine: solo quelle che si leggono in un modo solo."""
    return list(_lette(testo, datetime.date.today())[0]) if isinstance(testo, str) else []


def con_l_ultima(testo) -> str:
    """La richiesta come se non si fosse mai corretto: «arrivano venerdì 15 gennaio e si fermano 2 notti». Serve alle regole che cercano un giorno, un'ora o una quantita'; se non si e' corretto, o non e' certo, e' quella di prima.

    26/12/2026, un'AI vera: aveva messo il 15, giusto, e l'app la fermava: «l'utente ha detto giovedì quattordici»."""
    if not isinstance(testo, str) or not (cc := [c for c in correzioni(testo) if c.dove]):
        return testo if isinstance(testo, str) else ""
    t, via = _piano(testo), {c.dove[1]: c.dove[2] for c in cc}
    pezzi = [(da, a, f" {x} " if x else " ") for (da, a), x in via.items()]
    pezzi += [(*c.dove[0], re.sub(r"\A(?:il |l')(?=\d)", "", c.nuovo)) for c in cc if not any(da <= c.dove[0][0] < a for da, a in via)]   # «al il 21»
    for da, a, metti in sorted(set(pezzi), reverse=True):
        t = t[:da] + metti + t[a:]
    return _bello(re.sub(r" {2,}", " ", t)) + testo[6000:]


_NOME = r"[A-ZÀ-Þ][\w'’]{1,30}(?: [A-ZÀ-Þ][\w'’]{1,30})?"
_A_CHI = r"(?:a|ad|al|alla|con|per|da|di|to|for|with|an|für|mit|à|pour|avec|para|com)"
_DUE_NOMI = re.compile(rf"\b(?P<p>{_A_CHI}) (?P<a>{_NOME})[ ,.…–-]{{0,6}}\b(?:[Aa]nzi(?:,? no)?|[Nn]o,? scusa|[Ss]cusa(?:mi)?,? no|[Vv]olevo dire|[Nn]o,? aspetta|(?:no,? )?wait,?(?: no)?|(?:no,? )?I mean|(?:no,? )?sorry|mejor dicho|quiero decir|(?:non,? )?pardon|besser gesagt|quer dizer|ou melhor)[ ,.…–-]{{1,6}}"
                        rf"(?:(?P<q>{_A_CHI}) )?(?P<b>{_NOME})(?=(?P<poi>.?.{{0,24}}))", re.S)
_NOME_E_POI = re.compile(r"\s*(?:\Z|[,.;:!?\n)]|(?:e|ed|ma|che|per|perché|di|se|and|but|that|to|about|und|dass|et|que|pour|y|para|grazie|please|per favore)\b)")


def _nomi(testo: str) -> list[Cambio]:
    """«Manda un messaggio a Marco, anzi no, a Paolo». «Scrivi a Marta, anzi Paolo non c'è domani» no: dopo il nome la frase deve finire, o andare avanti per lo stesso messaggio."""
    if not isinstance(testo, str):
        return []
    return [Cambio("nome", m["a"], m["b"]) for m in _DUE_NOMI.finditer(testo[:6000]) if m["a"] != m["b"] and _NOME_E_POI.match(m["poi"]) and liscio(m["b"]).split()[0] not in _N_SETT and liscio(m["b"]).split()[0] not in _N_MESE
            and liscio(m["b"]) not in ("domani", "oggi", "stasera", "lei", "loro", "noi", "voi", "io", "tu", "lui", "i", "tomorrow", "morgen", "demain")][:3]


def _bello(detto: str) -> str:
    """Con gli accenti, se l'AI lo ricopia: «martedi» → «martedì»."""
    return re.sub(r"[a-z]{4,}", lambda m: _ACCENTI.get(m[0], m[0]), detto)


def nota(chiesto) -> str:
    """Da mettere in fondo alla richiesta, nella copia che legge l'AI. "" = non si e' corretto."""
    if not isinstance(chiesto, str):
        return ""
    lette, dubbi = _lette(chiesto, datetime.date.today())
    cc, anche = [*(c for c in lette if c.certo), *_nomi(chiesto)], [c for c in lette if not c.certo]
    pezzi = []
    if cc:
        pezzi.append("mentre scriveva l'utente si e' corretto, vale l'ultima cosa che ha detto: " + "; ".join(f"«{_bello(c.nuovo)}», e non piu' «{_bello(c.vecchio)}»" for c in cc) + ".")
    if anche:
        pezzi.append("l'utente si e' corretto su una cosa sola: " + "; ".join(f"li' vale «{_bello(c.nuovo)}», ma «{_bello(c.vecchio)}» l'ha detto anche per un'altra, e per quella resta" for c in anche) + ".")
    if dubbi and not cc:
        pezzi.append("guarda bene se l'utente si corregge o se valgono tutte e due: " + "; ".join(f"prima dice «{_bello(c.vecchio)}», poi «{_bello(c.nuovo)}»" for c in dubbi[:2]) + ".")
    motivi = list(dict.fromkeys(c.motivo for c in cc if c.motivo))
    if motivi:
        pezzi.append(f"Il perche' («{'», «'.join(motivi)}») lo racconta a te: in un documento o in un messaggio per altri non va scritto.")
    return " ".join(pezzi)


# ---- quello che si scrive

_VOCALE = (8, 11)
_CON_L_APOSTROFO = {"al": "all'", "dal": "dall'", "del": "dell'", "nel": "nell'", "sul": "sull'", "il": "l'"}


def _articolo(art: str, n: int) -> str:
    """«al 10» → «all'11», «dell'8» → «del 9»."""
    pulito = art.strip()
    ultima = re.split(r"\s", pulito)[-1] if pulito else ""
    if not ultima:
        return art
    piano, davanti = liscio(ultima).replace("’", "'"), pulito[:len(pulito) - len(ultima)]
    nuova = _CON_L_APOSTROFO.get(piano, piano) if n in _VOCALE else {v: k for k, v in _CON_L_APOSTROFO.items()}.get(piano, piano)
    if nuova == piano:
        return art
    nuova = nuova.upper() if ultima.isupper() and len(ultima) > 1 else nuova.capitalize() if ultima[0].isupper() else nuova
    return davanti + nuova + ("" if nuova.endswith("'") else " ")



def _in_quella_lingua(li: str, tabella: tuple, n: int, detto: str = "") -> str:
    """Il giorno o il mese numero n nella lingua, e con le maiuscole, di quello che c'e' scritto li'."""
    piano = liscio(li).rstrip(".")
    lingue = [r for r in tabella if piano in map(liscio, r)]
    if not lingue and len(piano) <= 4:   # «10 gen»
        riga = next((r for r in tabella if any(liscio(x).startswith(piano[:3]) for x in r)), tabella[0])
        nuovo = riga[n][:3]
    else:
        riga = next((r for r in lingue if detto and liscio(r[n]) == liscio(detto)), (lingue or [tabella[0]])[0])
        nuovo = riga[n]
    return nuovo.upper() if li.isupper() and len(li) > 1 else nuovo[0].upper() + nuovo[1:] if li[0].isupper() else nuovo.lower()


def _moneta(detto: str) -> str:
    """Che soldi sono: «€», «euro» e «eur» sono gli stessi."""
    u = liscio(re.sub(r"[\d.,\s]", "", detto))
    return _MONETA.get(u, "d" if u.startswith("dollar") else u)


def _numero_come(nuovo: str, vecchio: str) -> str:
    """Il numero nuovo scritto come quello che c'era: «38,50» → «42,90» anche se ha detto 42.90."""
    if re.fullmatch(r"\d+", nuovo):
        return f"{int(nuovo):,}".replace(",", vecchio[-4]) if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", vecchio) and len(nuovo) > 3 else nuovo
    if re.fullmatch(r"\d+[.,]\d{1,2}", nuovo) and (s := re.search(r"[.,](?=\d{1,2}\Z)", vecchio)):
        return re.sub(r"[.,]", s[0], nuovo)
    return nuovo


def _pezzetti(x: _Valore, riga: str, c: Cambio, oggi: datetime.date) -> list[tuple[int, int, str]]:
    """Che cosa cambiare in quella riga perche' li' ci sia il valore giusto: [(da, a, che cosa)]. [] = non si sa come scriverlo: resta, e l'AI lo guarda."""
    v = x.v
    if c.tipo == "giorno":
        n, mese, sett = c.a
        mese_li, da, a = v.get("mese") or c.da[1], *v["qn"]
        vecchio, qm, fuori = riga[da:a], v.get("qm") or (-1, -1), []
        zero = vecchio.startswith("0") or qm[0] >= 0 and re.fullmatch(r"0\d", riga[slice(*qm)])
        if v.get("sett") is None and da >= x.qui:
            if (art := riga[x.da:da]) != (nuovo := _articolo(art, n)):
                fuori.append((x.da, da, nuovo))
        elif v.get("sett") is not None:
            if sett is None:
                g = _prossimo(n, mese or mese_li, oggi, v.get("anno") or 0) if mese or mese_li else None
                sett = g.weekday() if g else (v["sett"] + n - v["n"]) % 7
            if sett != v["sett"]:
                fuori.append((*v["qs"], _in_quella_lingua(riga[slice(*v["qs"])], _SETTIMANE, sett)))
        if n != v["n"]:
            fuori.append((da, a, f"{n:02d}" if zero and n < 10 else str(n)))
            if (qo := v.get("qo") or (-1, -1))[0] >= 0 and riga[slice(*qo)] != ".":
                fuori.append((*qo, ({1: "st", 2: "nd", 3: "rd"}.get(n % 10 if n not in (11, 12, 13) else 0, "th")) if liscio(riga[slice(*qo)]) in ("st", "nd", "rd", "th") else ""))
        if mese and qm[0] >= 0 and mese != v.get("mese"):
            li = riga[slice(*qm)]
            fuori.append((*qm, (f"{mese:02d}" if len(li) == 2 else str(mese)) if li.isdigit() else _in_quella_lingua(li, _MESI, mese - 1, c.nuovo.split()[-1])))
        return fuori
    if c.tipo == "ora":
        (h, _m, _ap), (hn, mn, apn), (da, a), ap, dietro = c.da, c.a, v["qn"], "", ""
        if v.get("ap"):
            nuova, ap = (hn - 12 if hn > 12 else hn), "pm" if hn > 12 else apn or _am_o_pm(v["h"], v["ap"], hn)
            if not ap:
                return []
        elif v["h"] >= 13 and (apn or v["h"] == h + 12 and hn <= 12):   # lui ha detto «alle 4, anzi alle 5», e sul foglio c'e' 16
            if not apn and (hn == 12 or abs(hn - h) > 3):   # «alle 5, anzi alle 9»: le 9 o le 21?
                return []
            nuova = hn % 12 + 12 if apn != "am" else hn % 12
        else:
            nuova, dietro = hn, apn
        qi, qh, dav = v.get("qi") or (-1, -1), v.get("qh") or (-1, -1), riga[x.da:da]
        segno = riga[qi[0]] if qi[0] >= 0 else ":"
        if nuova == 1 and not mn and not dietro and qi[0] < 0 and (una := re.search(r"(?i)\b(a|da|de)lle\s\Z", dav)):
            return [(x.da + una.start(), a, una[1] + "ll'una")]
        fuori = [(da, a, (f"0{nuova}" if riga[da] == "0" and nuova < 10 else str(nuova)) + (f":{mn:02d}" if mn and qi[0] < 0 and qh[0] < 0 else "") + (dietro if qi[0] < 0 else ""))]
        if qi[0] >= 0:   # «17h30» → «9h», «8:30» → «9:00»
            fuori.append((*qi, (segno + (f"{mn:02d}" if mn or segno.lower() != "h" else "")) + dietro))
        elif mn and qh[0] >= 0:   # «18h» → «17h30»
            fuori.append((qh[1], qh[1], f"{mn:02d}"))
        if ap and ap != v["ap"]:
            fuori.append((*v["qp"], ap.upper() if riga[slice(*v["qp"])].isupper() else ap))
        return fuori
    if c.tipo == "settimana":
        if x.tipo == "giorno":   # «lunedì 28 dicembre», e l'utente aveva detto solo «lunedì»: la data l'aveva messa l'AI
            g = _prossimo(v["n"], v["mese"], oggi, v.get("anno") or 0) if v.get("mese") else None
            if g and g.weekday() == c.a[0]:
                return [(*v["qs"], _in_quella_lingua(riga[slice(*v["qs"])], _SETTIMANE, c.a[0], c.nuovo))]
            if not g or g.weekday() != c.da[0] or not 0 <= (g - oggi).days <= 7:
                return []
            nuovo = next(d for k in range(8) if (d := oggi + datetime.timedelta(days=k + (oggi.weekday() == c.da[0] and (g - oggi).days == 7))).weekday() == c.a[0])
            return _pezzetti(x, riga, Cambio("giorno", "", _nome_mese(nuovo.month), (v["n"], v["mese"], v["sett"]), (nuovo.day, nuovo.month, c.a[0])), oggi)
        return [(*v["qs"], _in_quella_lingua(riga[slice(*v["qs"])], _SETTIMANE, c.a[0], c.nuovo))]
    if c.tipo == "mese":
        nuovo = _in_quella_lingua(riga[slice(*v["qm"])], _MESI, c.a[0] - 1, c.nuovo)
        fuori = [(*v["qm"], nuovo)]
        if (m := re.search(r"(?i)\b(ad?)\s\Z", riga[x.da:v["qm"][0]])):
            fuori.append((x.da + m.start(1), x.da + m.end(1), m[1][0] + ("d" if nuovo[0].lower() in "aeiou" else "")))
        return fuori
    if c.tipo == "telefono":
        vecchio, nudo = riga[slice(*v["qn"])], [re.sub(r"\A(?:\+|00)39[ .-]?", "", n) for n in (c.vecchio, c.nuovo)]
        if [len(z) for z in re.findall(r"\d+", nudo[0])] != [len(z) for z in re.findall(r"\d+", nudo[1])]:   # da un fisso a un cellulare: gli spazi sono altri
            return [(*v["qn"], ((m[0] if (m := re.match(r"(?:\+|00)39[ .-]?", vecchio)) else "") + nudo[1]) if nudo[1] != c.nuovo or nudo[1][0] in "03" else c.nuovo)]
        cifre, fuori_ = list(re.sub(r"\D", "", nudo[1])), []
        salta = sum(z.isdigit() for z in vecchio) - len(cifre)
        if salta < 0:
            return []
        for z in vecchio:
            fuori_.append(z if not z.isdigit() or salta > 0 else cifre.pop(0))
            salta -= z.isdigit()
        return [(*v["qn"], "".join(fuori_))]
    detto = re.search(_NUM, c.nuovo)
    if not detto or v.get("intero"):
        return []
    if c.tipo == "soldi" and _moneta(c.nuovo) != _moneta(v["u"]):   # «20 dollars, make that £7.50»: cambia anche la moneta
        return [(x.qui, x.a, c.nuovo)]
    if (qk := v.get("qk") or (-1, -1))[0] >= 0:   # «90 mila euro» → «95 mila euro»
        k = _quanto(detto[0], True)
        return [(*v["qn"], f"{k / 1000:.0f}")] if k % 1000 == 0 else [(v["qn"][0], qk[1], _numero_come(f"{k:.0f}", "1.000"))] if k == int(k) else []
    fuori = [(*v["qn"], _numero_come(detto[0], riga[slice(*v["qn"])]))]
    if c.tipo == "misura" and (qu := v.get("qu")):
        u, uno = liscio(riga[slice(*qu)]), _quanto(detto[0]) == 1
        nuova = c.nuovo[detto.end():].strip() if _UNITA.get(u) != c.a[1] else _UNO.get(u, u) if uno else _TANTI.get(u, u)
        if nuova != u:
            fuori.append((*qu, nuova))
    return fuori


@dataclass(eq=False)
class _Posto:
    """Dove, nel documento, c'e' quel valore."""
    dove: tuple               # (il contenitore, la chiave, la riga)
    x: _Valore | None         # None = una cella con dentro solo il numero
    vicino: float             # 2 = accanto ci sono le stesse parole della richiesta; 1 = non ce ne sono; 0.5 = solo «costo», e il resto della riga o il titolo dicono altro; 0 = sono di un'altra cosa
    frase: tuple = ()
    parole: frozenset = frozenset()


_DENTRO = ("testo", "righe", "tabella", "punti", "diapositive", "sezioni", "contenuto", "fogli")
_FONDO = 8   # sezioni dentro sezioni: piu' giu' non si guarda


def _copia(x, quanto: int = 0):
    """Una copia da cambiare, fin dove si guarda."""
    if quanto > _FONDO or not isinstance(x, (dict, list)):
        return x
    return {k: _copia(v, quanto + 1) for k, v in x.items()} if isinstance(x, dict) else [_copia(v, quanto + 1) for v in x]


def _foglie(x, sopra: str, fuori: list, quanto: int = 1) -> list:
    """Ogni posto dove c'e' scritto qualcosa: (chi lo contiene, la chiave, il titolo che ci sta sopra, la riga intera se e' una tabella, l'intestazione della colonna)."""
    if quanto > _FONDO:
        return fuori
    if isinstance(x, dict):
        titolo = " ".join(str(x[k]) for k in ("titolo", "nome") if isinstance(x.get(k), str) and x[k].strip()) or sopra
        for k, v in x.items():
            if isinstance(v, str):
                if k in ("titolo", "sottotitolo"):
                    fuori.append((x, k, "", None, ""))
                elif k in _DENTRO:
                    fuori.append((x, k, titolo, None, ""))
            elif isinstance(v, (dict, list)):
                _foglie(v, titolo, fuori, quanto + 1)
    elif isinstance(x, list):
        righe = [r for r in x if isinstance(r, list)]
        for i, v in enumerate(x):
            if isinstance(v, list) and all(not isinstance(z, (dict, list)) for z in v):
                fila = " | ".join(str(z) for z in v if z is not None)
                fuori += [(v, j, sopra, fila, str(righe[0][j]) if righe and righe[0] is not v and j < len(righe[0]) else "") for j, z in enumerate(v) if isinstance(z, (str, int, float)) and not isinstance(z, bool)]
            elif isinstance(v, (dict, list)):
                _foglie(v, sopra, fuori, quanto + 1)
            elif isinstance(v, str):
                fuori.append((x, i, sopra, None, ""))
    return fuori


_NON_E_UN_GIORNO = re.compile(rf" ?(?:(?:{_M}|{_UN}|{_VAL}|piano|posto|posti|classificat\w+|di via|punti|per mille)\b|[€$£%])")
_RICORRE = re.compile(r"\b(?:il|la|lo|ogni|di|del|della|tutti i|tutte le|every|each) \Z|\bi \Z|\ble \Z")
_UN_CALENDARIO = 3   # da qui in su i giorni di una riga (o di una colonna) sono un orario settimanale: non sono quello di cui parlava


def _cifre_di(c: Cambio, quale: tuple) -> re.Pattern:
    """Una riga puo' avere quel valore solo se c'e' questo: per non leggere tutte quelle di un documento lungo."""
    if c.tipo in ("settimana", "mese"):
        tabella = _SETTIMANE if c.tipo == "settimana" else _MESI
        n = quale[0] if c.tipo == "settimana" else quale[0] - 1
        return re.compile("|".join(sorted({re.escape(p) for r in tabella for p in (r[n], liscio(r[n]))})), re.I)
    if c.tipo == "telefono":
        return re.compile(r"\d")
    n = int(quale[0])
    altri = {n, n + 12, abs(n - 12)} if c.tipo == "ora" else {n}
    return re.compile(rf"(?<!\d)0?(?:{'|'.join(map(str, sorted(altri, reverse=True)))})(?!\d)" if n < 1000 else rf"{str(n)[:-3]}[.,]?{str(n)[-3:]}" + (rf"|(?<!\d){n // 1000} ?mila\b" if n % 1000 == 0 else ""))


class _Foglio:
    """Il documento che sta per scrivere: le sue righe, e i valori che ci sono."""

    def __init__(self, argomenti: dict):
        self.lette: dict[tuple, tuple] = {}
        self.foglie: list[tuple] = []
        titolo = str(argomenti.get("titolo") or "")
        for k in ("titolo", "sottotitolo", *_DENTRO):   # «file» e «cerca» dicono dov'e' il documento: quelli non si toccano
            if isinstance(v := argomenti.get(k), str):
                self.foglie.append((argomenti, k, "" if k == "titolo" else titolo, None, ""))
            elif isinstance(v, (dict, list)):
                _foglie(v, titolo, self.foglie)

        self.righe = [unicodedata.normalize("NFC", str(dove[chiave])).split("\n") for dove, chiave, *_x in self.foglie]

    def riga(self, k: int, n: int) -> tuple:
        """(la riga vera, la stessa piatta, i suoi valori)."""
        if (k, n) not in self.lette:
            vera = self.righe[k][n]
            self.lette[k, n] = vera, (piatta := _piatto(vera[:4000])), _valori(piatta)
        return self.lette[k, n]

    def _sopra(self, k: int, n: int, tipo: str) -> frozenset[str]:
        """Le parole dell'etichetta: la riga sopra che non e' una voce dello stesso elenco, o il titolo."""
        _d, _c, titolo, fila, _col = self.foglie[k]
        if fila is None:
            for i in range(n - 1, max(-1, n - 9), -1):
                _v, piatta, valori = self.riga(k, i)
                if (p := _parole(piatta)) and not any(v.tipo == tipo for v in valori):
                    return p
        return _parole(_piatto(titolo))

    def _vicino(self, k: int, n: int, x: _Valore | None, c: Cambio) -> tuple[float, frozenset[str]]:
        _d, _c, _t, fila, _col = self.foglie[k]
        _v, piatta, valori = self.riga(k, n)
        if x is None:
            qui = _parole(_piatto(fila or ""))
        else:
            qui = _di_che_cosa(piatta, valori, x)
            if not qui and fila is not None:
                qui = _parole(_piatto(fila))
            if not qui and c.tipo in _CONTATI and (altre := _parole(piatta)):   # solo «quota», e nella riga c'e' dell'altro
                return 2 if _parenti(altre, c.intorno) else 0.5, altre
        if not qui:
            return 1 if not (sopra := self._sopra(k, n, c.tipo)) else 2 if _parenti(sopra, c.intorno) else 0.5, sopra
        return 2 if _parenti(qui, c.intorno) else 0, qui

    def posti(self, c: Cambio, quale: tuple, nuovo: bool = False) -> list[_Posto]:
        """Dove c'e' quel valore. «nuovo» = si cerca quello giusto, e allora va bene anche un numero nudo in una casella."""
        fuori, cifre = [], _cifre_di(c, quale)
        for k, (dove, chiave, _t, fila, _col) in enumerate(self.foglie):
            testo = str(dove[chiave])
            if not cifre.search(testo):
                continue
            solo = testo.strip() if fila is not None else ""
            for n, vera in enumerate(self.righe[k]):
                if len(fuori) >= 60:
                    return fuori
                if not cifre.search(vera):
                    continue
                if re.fullmatch(_NUM, solo) and c.tipo in ("soldi", "misura", "numero", "percento", "ora"):   # una casella con dentro solo «180»
                    if _quanto(solo, c.tipo == "soldi") in ((quale[0], quale[0] + 12) if c.tipo == "ora" else (quale[0],)) and (nuovo or c.tipo != "ora"):
                        vicino, parole = self._vicino(k, n, None, c)
                        fuori.append(_Posto((k, n), None, vicino, (k, n, 0), parole))
                    continue
                _v, piatta, valori = self.riga(k, n)
                for x in valori:
                    bene = _stesso(c.tipo, quale, x)
                    if not bene and c.tipo == "numero" and x.tipo == "numero" and _quanto(x.v["n"]) == quale[0]:   # «Bambini: 24»
                        bene = nuovo or not x.cosa and (not quale[1] or _radice_di(quale[1], _di_che_cosa(piatta, valori, x) or _parole(piatta[:x.da]))) or not quale[1] and _radice(x.cosa) in c.intorno
                    if not bene and nuovo and c.tipo in ("soldi", "misura", "percento") and x.tipo == "numero":
                        bene = _quanto(x.v["n"]) == quale[0]
                    if bene:
                        frase = sum(1 for _m in _FINE_FRASE.finditer(piatta, 0, x.da))
                        vicino, parole = self._vicino(k, n, x, c)
                        fuori.append(_Posto((k, n), x, vicino, (k, n, frase), parole))
        return fuori


def _radice_di(cosa: str, parole) -> bool:
    return bool(cosa) and any(p == cosa for p in parole)


def _buono(f: _Foglio, p: _Posto, c: Cambio, nuovi: list[_Posto]) -> bool:
    """Quel posto puo' essere proprio il dato che si e' corretto."""
    if p.frase in {q.frase for q in nuovi}:   # «non piu' alle 4 ma alle 5», «dalle 18 alle 19»
        return False
    if (x := p.x) is None:
        fila, colonna = f.foglie[p.dove[0]][3], f.foglie[p.dove[0]][4]
        return p.vicino == 2 and sum(1 for z in (fila or "").split(" | ") if re.fullmatch(_NUM, z.strip()) and _quanto(z.strip()) == c.da[0]) == 1 and not re.search(r"(?i)\btot|\bsaldo|\bsomm", colonna + " " + (fila or ""))
    _v, piatta, valori = f.riga(*p.dove)
    if _NEGATO.search(piatta[max(0, x.da - 40):x.da]):
        return False
    if c.ruolo and x.ruolo and c.ruolo != x.ruolo or not c.ruolo and x.altro and p.vicino != 2:   # l'altro capo, o un intervallo che lui non ha detto
        return False
    if c.tipo == "giorno" and not x.v.get("mese") and x.v.get("sett") is None:
        if _NON_E_UN_GIORNO.match(piatta, x.a) or c.ruolo and x.ruolo != c.ruolo:
            return False
    if c.tipo == "ora" and x.cosa and "ore" not in x.p and not (_radice(x.cosa) in c.intorno or p.vicino == 2):   # «alle 4 finestre»
        return False
    if c.tipo == "settimana":
        diversi = {v.v["sett"] for v in valori if v.v.get("sett") is not None}
        fila = f.foglie[p.dove[0]][3]
        if len(diversi) >= _UN_CALENDARIO or c.a[0] in diversi or not c.ruolo and x.ruolo or _RICORRE.search(piatta[max(0, x.da - 12):x.da] + piatta[x.da:x.qui]) and p.vicino != 2:
            return False
        return fila is None or p.vicino == 2 and len({v["sett"] for g in f.foglie if g[3] is not None and g[1] == f.foglie[p.dove[0]][1] and isinstance(g[0][g[1]], str) for y in _valori(_piatto(g[0][g[1]][:200])) if (v := y.v).get("sett") is not None}) < _UN_CALENDARIO + 2
    return not (c.tipo in _CONTATI and re.search(r"\b(?:tot\w*|saldo|somma|gesamt\w*|summe|sum)\b", piatta[max(0, x.da - 24):x.da]))


_DEL_TEMPO = ("giorno", "ora", "settimana", "mese")


def _da_cambiare(f: _Foglio, c: Cambio, letti: list[str]) -> list[_Posto]:
    """I posti dove va messo il valore nuovo: solo quelli che sono di sicuro lo stesso dato."""
    nuovi = f.posti(c, c.a, True)
    vecchi = [p for p in f.posti(c, c.da) if _buono(f, p, c, nuovi)]
    if not vecchi:
        return []
    forti = [p for p in vecchi if p.vicino == 2]
    if c.tipo == "anno" or c.tipo == "numero" and not c.da[1]:   # «le fatture sono 14, anzi 15», «del 2016, anzi del 2018»: solo se nel foglio ce n'e' uno, e parla di quello
        return forti if len(vecchi) == 1 and not nuovi and c.certo else []
    if not c.certo:   # «taglio 20 euro, anzi 25, piega 20»: solo la riga del taglio
        return [p for p in forti if not _parenti(p.parole, c.dell_altra)] if c.dell_altra and not any(p.vicino == 2 for p in nuovi) else []
    if nuovi or any(_a_parole(c, str(dove[chiave])) for dove, chiave, *_x in f.foglie):   # quello giusto c'e' gia': l'altro resta, se non parla proprio della stessa cosa
        return forti if not any(p.vicino == 2 for p in nuovi) else []
    if any(_c_era(c, t) for t in letti):   # c'era nei suoi file: puo' essere un'altra cosa
        return forti
    if forti:
        return forti + ([p for p in vecchi if p.vicino == 1] if c.tipo in _DEL_TEMPO else [])
    if len(vecchi) == 1 and (c.tipo in (*_DEL_TEMPO, "telefono") and (c.sola or vecchi[0].vicino == 1) or c.sola and vecchi[0].vicino == 0.5):
        return vecchi
    return vecchi if all(p.vicino == 1 for p in vecchi) or c.tipo == "telefono" else []


def _a_parole(c: Cambio, testo: str) -> bool:
    """Il valore giusto scritto in lettere: «alle diciannove»."""
    if c.tipo not in ("ora", "giorno", *_CONTATI) or not re.search(r"(?i)\b(?:un[oa']?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\w{0,9}(?:dici|venti?|trent|quarant|cinquant|sessant|settant|ottant|novant|cento)\w{0,9})\b", testo[:60_000]):
        return False
    n = [int(x) for x in re.findall(r"(?<![\d.,])\d{1,5}(?![\d]|[.,]\d)", conti_detti.cifre(re.sub(r"\d", "#", testo[:60_000])))]
    return int(c.a[0]) in n or c.tipo == "ora" and c.a[0] + 12 in n


_DETTO_DA_ME = re.compile(r"\A(?:NON |FERMO )[\s\S]*|\(Nel testo c'(?:era|e') ancora «[^»\n]{1,80}»[^\n)]{0,200}\)")   # il valore di prima lo ripete la nota di nel_testo(), non un file dell'utente


def _c_era(c: Cambio, letto: str) -> bool:
    """Il valore di prima sta anche in quello che Jack ha letto."""
    cifre = _cifre_di(c, c.da)
    return any(_stesso(c.tipo, c.da, x) or x.tipo == "numero" and c.tipo in _CONTATI and _quanto(x.v["n"]) == c.da[0] for riga in [r for r in letto[:200_000].split("\n") if cifre.search(r)][:300] for x in _valori(_piatto(riga[:2000])))


_IL_MOTIVO = re.compile(r"\A\s{0,8}+[-•*]?\s{0,4}+(?:motivo|motivazione|causa|perche|reason|grund|raison|motif|razon)\s?:")
_PER_VIA = re.compile(r"\b(?:perche|poiche|siccome|dato che|visto che|per via|a causa|causa|motivo|in quanto|because|due to|since|weil|wegen|grund|parce|car|cause|raison|porque|debido|razon|ya que|ja que)\b")
_DI_TUTTI = frozenset(_radice(p) for p in "perche siccome visto dato tanto because since weil parce porque sono siamo devo deve devono viene vengo vado arriva arrivano essere avere fare quella quello questa questo anche solo prima dopo ogni qualche tutti tutto giorno giorni domani ieri oggi settimana mese anno ferie chiuso chiusi aperto aperti".split())


def _del_motivo(c: Cambio, chiesto: str) -> set[str]:
    """Le parole che ha detto solo per spiegarsi: «corriere»."""
    resto = liscio(chiesto).replace(c.motivo, " ")
    return {p for p in re.findall(r"[a-z]{4,}", c.motivo) if _radice(p) not in _DI_TUTTI and _radice(p) not in _COMUNI and p not in _N_SETT and p not in _N_MESE and not re.search(rf"\b{re.escape(p)}\b", resto)}


def _senza_il_motivo(f: _Foglio, private: set[str]) -> tuple[dict[tuple, list[int]], list[str], list[str]]:
    """(le righe «Motivo: …» da togliere, che cosa dicevano, le frasi col perche' in mezzo: quelle le rifa' l'AI). I titoli e le altre righe restano: «Pullman: ore 8» serve a chi legge."""
    via, dette, dentro = {}, [], []
    for k, (dove, chiave, _t, _fila, _c) in enumerate(f.foglie):
        if chiave in ("titolo", "sottotitolo") or not private or not any(p in liscio(str(dove[chiave])) for p in private):
            continue
        for n, riga in enumerate(f.righe[k]):
            if not any(re.search(rf"\b{re.escape(p)}\b", piana := liscio(riga)) for p in private):
                continue
            if _IL_MOTIVO.match(piana):
                via.setdefault((k,), []).append(n)
                dette.append(" ".join(riga.split())[:100])
            elif _PER_VIA.search(piana):
                dentro.append(" ".join(riga.split())[:160])
    return via, dette, dentro


_TROPPO = 300_000   # caratteri: un documento cosi' non lo scrive un'AI in una volta


def nel_testo(stato: dict, argomenti: dict, chiesto: str, oggi: datetime.date | None = None) -> tuple[dict, str, str]:
    """(gli argomenti coi valori giusti, la nota per Jack, il rifiuto). Il rifiuto, una volta sola, e' per il perche' finito in mezzo a una frase."""
    if not isinstance(argomenti, dict) or not isinstance(chiesto, str):
        return argomenti, "", ""
    oggi = oggi or datetime.date.today()
    cc = _lette(chiesto, oggi)[0]
    if not cc:
        return argomenti, "", ""
    nuovi = {k: _copia(v if k in ("testo", "contenuto") else da_non_scrivere._vero(v)) if k in _DENTRO else v for k, v in argomenti.items()}
    f, fatte, cambi, resta = _Foglio(nuovi), [], {}, []
    if sum(len(r) for righe in f.righe for r in righe) > _TROPPO:
        return argomenti, "", ""
    letti = [_DETTO_DA_ME.sub("", t) for t in (stato.get("letti_pc") if isinstance(stato.get("letti_pc"), (list, tuple)) else ())[-20:] if isinstance(t, str)]
    for c in cc:
        for d in (c, *c.con):
            if d.tipo in ("quando", "nome"):
                continue
            for p in _da_cambiare(f, d, letti):
                pezzi = _pezzetti(p.x, vera := f.riga(*p.dove)[0], d, oggi) if p.x else [(0, -1, d.nuovo)]
                if not pezzi:
                    resta.append((vera[p.x.da:p.x.a].strip(), d))
                if pezzi and not any(da < y and x < a for x, y, _t in cambi.get(p.dove, []) for da, a, _u in pezzi):
                    cambi.setdefault(p.dove, []).extend(pezzi)
                    if c not in fatte:
                        fatte.append(c)
    via, dette, dentro = _senza_il_motivo(f, {p for c in cc if c.motivo and c.certo for p in _del_motivo(c, chiesto)})
    if dentro and not stato.get("motivo_detto"):
        stato["motivo_detto"] = True
        return argomenti, "", (f"NON SCRITTO: «{dentro[0]}» racconta una cosa che l'utente ha detto solo a te, per spiegarti perche' si correggeva. Chi legge il documento non la deve trovare: togli quella parte e rimanda la chiamata con tutto il resto uguale.")
    for k in {d[0] for d in cambi} | {x[0] for x in via}:
        dove, chiave, *_x = f.foglie[k]
        prima, righe = dove[chiave], list(f.righe[k])
        for (kk, n), pezzi in cambi.items():
            if kk != k:
                continue
            for da, a, che in sorted(pezzi, key=lambda z: (z[0], z[1]), reverse=True):
                righe[n] = righe[n][:da] + che + righe[n][a:] if a >= 0 else _numero_come(re.search(_NUM, che)[0], righe[n].strip())
        testo = "\n".join(r for n, r in enumerate(righe) if n not in via.get((k,), []))
        dove[chiave] = testo if isinstance(prima, str) else (int if re.fullmatch(r"\d+", testo) else float)(testo.replace(",", "."))
    nota_ = "".join(f" (Nel testo c'era ancora «{_bello(c.vecchio)}»: l'utente si era corretto, ci ho messo «{_bello(c.nuovo)}».)" for c in fatte)
    nota_ += "".join(f" (Nel testo c'e' ancora «{detto}», ma l'utente si era corretto: «{_bello(d.nuovo)}». Guarda qual e' quello giusto, e se serve cambialo.)" for detto, d in resta[:2])
    nota_ += f" (Ho tolto «{'», «'.join(dette[:3])}»: quello l'utente l'ha detto solo a te.)" if dette else ""
    return (nuovi if fatte or via else argomenti), nota_, ""


def nel_documento(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    from . import estranei
    return nel_testo(stato, argomenti, estranei.chiesto_da_lui(stato))


# Questi se lo sistemano da soli con nel_testo(), o leggono e basta.
_NON_QUI = frozenset(("crea_file", "crea_presentazione", "pc_file_leggi", "pc_schermo_elementi", "pc_browser_leggi", "pc_browser_elementi", "pc_guarda_schermo", "calcola", "data_ora", "chiedi_altri_strumenti"))
_UN_PO_PRIMA = re.compile(r"\b(?:prima|anticipo|before|earlier|avant|avance|antes|vorher|fruher)\b")   # «alle 18, anzi alle 19, e ricordamelo un'ora prima»: le 18 sono giuste


def _testi(x, quanti: list | None = None, quanto: int = 0) -> list[str]:
    """Tutto quello che una chiamata porta scritto, anche dentro a una fila di gesti."""
    quanti = [] if quanti is None else quanti
    if isinstance(x, str) and x.strip():
        quanti.append(x[:4000])
    elif isinstance(x, (dict, list)) and quanto < 6 and len(quanti) < 200 and sum(map(len, quanti)) < 60_000:
        for v in x.values() if isinstance(x, dict) else x:
            _testi(v, quanti, quanto + 1)
    return quanti


def _c_e(c: Cambio, quale: tuple, testi: list[str]) -> bool:
    if c.tipo == "giorno":
        return any((quale[1], quale[0]) in quando_detto.giorni(t) or len(t) <= 40 and (quale[1], quale[0]) in quando_detto.giorni_di(t) for t in testi)
    if c.tipo == "ora":
        return any((quale[0] % 12, quale[1]) in quando_detto.ore(t) for t in testi)
    return any(_stesso(c.tipo, quale, x) for t in testi for x in _valori(_piatto(t)))


def fermo(stato: dict, nome: str, argomenti: dict, chiesto: str) -> str:
    """Un messaggio, un promemoria, un campo da scrivere, una ricerca: dentro c'e' il giorno o l'ora che l'utente si e' rimangiato, e quello giusto no. Una volta sola per cosa. "" = si puo'."""
    if nome in _NON_QUI or not isinstance(argomenti, dict) or nome == "pc_file_cambia" and argomenti.get("azione") in ("scrivi", "cambia_testo"):
        return ""
    cc = [c for c in correzioni(chiesto) if c.certo and c.tipo in ("giorno", "ora", "settimana", "misura", "soldi", "telefono")]
    if not cc:
        return ""
    testi, detti, prima = _testi(argomenti), stato.setdefault("corretti_detti", set()), bool(_UN_PO_PRIMA.search(liscio(chiesto)))
    for c in cc:
        if c.tipo == "giorno" and not (c.da[1] and c.a[1]) or c.tipo in ("giorno", "ora", "settimana") and prima or (nome, c.vecchio) in detti:
            continue
        if _c_e(c, c.da, testi) and not _c_e(c, c.a, testi):
            detti.add((nome, c.vecchio))
            return f"NON FATTO: mentre lo diceva l'utente si e' corretto. Vale «{_bello(c.nuovo)}», non «{_bello(c.vecchio)}»: rifai la stessa chiamata con «{_bello(c.nuovo)}»."
    return ""


def in_fondo(messages: list[dict], che: str) -> list[dict]:
    """Una copia con la nota in fondo all'ultimo messaggio dell'utente: li' la legge anche un'AI piccola."""
    from . import dieta, testo_interno
    if not che:
        return messages
    for i in range(len(messages) - 1, -1, -1):
        m = messages[i]
        if m.get("role") == "user" and isinstance(m.get("content"), str) and m["content"] and not m["content"].startswith(dieta._CONTROLLO) and not testo_interno.e_una_nota(m["content"]):
            return [*messages[:i], {**m, "content": m["content"] + f"\n\n[Nota dell'app: {che}]"}, *messages[i + 1:]]
    return messages


def dei_messaggi(messages: list[dict]) -> str:
    """La nota per questa richiesta, dall'ultimo messaggio dell'utente."""
    from . import dieta
    sue = dieta._di_utente(messages)
    return nota(sue[-1]) if sue else ""
