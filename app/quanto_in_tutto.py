"""«In due, nove giorni, navetta compresa: con quale spendiamo meno?»: ogni prezzo ha la sua unita' (al giorno, a persona, a viaggio, una volta sola).

Provando Jack con un'AI vera (25/12/2026): quattro parcheggi letti bene, e la navetta «5,00 € a persona per ogni viaggio» moltiplicata anche per i nove giorni: 243 euro al posto di 83. Le quantita' le ha
dette l'utente, l'unita' sta accanto al prezzo: il prodotto lo fa il codice, voce per voce (`nota`), e all'AI resta da scegliere quali voci servono e sommarle. Alla fine si guarda che il totale detto
venga da li' (`non_torna`). Quello che non si capisce si dice, non si indovina: con uno sconto, tre camere, «2 o 3 notti» o tre trattamenti fra cui scegliere, il totale lo fa l'AI."""
from __future__ import annotations

import re
from typing import NamedTuple

from . import conti_giusti, pc_pagina

_I = re.IGNORECASE
_NUMERI = {p: n for n, pp in enumerate(("un una uno one a an ein eine einen une uma", "due two zwei deux dos dois duas", "tre three drei trois tres", "quattro four vier quatre cuatro quatro", "cinque five funf cinq cinco", "sei six sechs seis",
                                        "sette seven sieben sept siete sete", "otto eight acht huit ocho oito", "nove nine neun neuf nueve", "dieci ten zehn dix diez dez", "undici eleven elf onze once", "dodici twelve zwolf douze doce doze",
                                        "tredici thirteen dreizehn treize trece treze", "quattordici fourteen vierzehn quatorze catorce catorze", "quindici fifteen funfzehn quinze quince"), 1) for p in pp.split()}
_NUMERI |= {"venti": 20, "twenty": 20, "zwanzig": 20, "vingt": 20, "veinte": 20, "vinte": 20, "trenta": 30, "thirty": 30, "dreissig": 30, "trente": 30, "treinta": 30, "trinta": 30}
_ORDINALI = {p: n for n, p in enumerate("primo secondo terzo quarto quinto sesto settimo ottavo nono decimo undicesimo dodicesimo tredicesimo quattordicesimo quindicesimo sedicesimo diciassettesimo diciottesimo diciannovesimo ventesimo "
                                       "ventunesimo ventiduesimo ventitreesimo ventiquattresimo venticinquesimo ventiseiesimo ventisettesimo ventottesimo ventinovesimo trentesimo".split(), 1)}
_ORDINALI |= {p[:-1] + "a": n for p, n in _ORDINALI.items()} | {p: n for n, p in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth".split(), 1)}
_N = r"(?:\d{1,4}|" + "|".join(sorted(_NUMERI, key=len, reverse=True)) + r")"
_TEMPO = {"giorno": r"giorn[oi]|days?|tag(?:e[nrs]?)?|jours?|dias?", "notte": r"nott[ei]|nights?|nachte?n?|nuits?|noches?|noites?", "settimana": r"settiman[ae]|weeks?|wochen?|semaines?|semanas?",
          "mese": r"mes[ei]|months?|monat(?:e[ns]?|s)?|mois|mes(?:es)?", "anno": r"ann[oi]|years?|jahr(?:e[ns]?|s)?|ans?|anos?", "ora": r"or[ae]|hours?|stunden?|heures?|horas?"}
_COSE = {**_TEMPO, "persona": r"person[ae]|adult[oi]|ospit[ei]|people|persons?|adults?|guests?|personen|erwachsene[nr]?|personnes?|adultes?|personas?|adultos?|pessoas?",
         "viaggio": r"viagg[io]|tratt[ae]|cors[ae]|trips?|rides?|fahrt(?:en)?|trajets?|viajes?|trayectos?|viage(?:m|ns)|trajetos?", "km": r"km|chilometr[oi]|kilomet(?:er|re)s?|kilometern?|kilometros?|quilometros?"}
_AL_ = {"giorno": "al giorno", "notte": "a notte", "settimana": "a settimana", "mese": "al mese", "anno": "all'anno", "ora": "all'ora", "persona": "a persona", "viaggio": "a viaggio", "km": "al km"}
_PIU = {"giorno": "giorni", "notte": "notti", "settimana": "settimane", "mese": "mesi", "anno": "anni", "ora": "ore", "persona": "persone", "viaggio": "viaggi", "km": "km"}
# «tra due giorni», «entro tre giorni», «due giorni fa»: quando, non per quanto
_QUANDO_PRIMA = re.compile(r"\b(?:tra|fra|entro|ogni|within|every|in|vor|binnen|dans|d'ici|dentro de|cada|hace|ha|alle|tous les|toutes les|da|dopo|prima di|after|depuis|seit)\s(?:circa\s|almeno\s)?$")
_QUANDO_DOPO = re.compile(r"^\s(?:fa|ago|prima|dopo|scorsi|scorse|passati|before|after|earlier|later|vorher|spater|plus tard|avant|antes|despues|depois|atras)\b")
_IN_TANTI = re.compile(rf"\b(?:(?:siamo|saremo|eravamo|partiamo|andiamo|veniamo|viaggiamo|noi)\s(?:in\s)?|in\s|per\s|we are\s|there are\s|for\s|zu\s|wir sind\s|on est\s|nous sommes\s|a\s|pour\s|somos\s|para\s|em\s)(?P<n>{_N})(?:\sof us|\s?personen)?"
                       r"(?=\s*(?:[,.;:!?)]|$)|\s(?:e|ed|con|dal|dalla|dall|al|a|ma|per|che|and|with|from|to|und|mit|von|fur|et|avec|pour|du|y|del|por|para|com|do|o|or|oppure)\b)")
_IO_E = re.compile(r"\b(?:io (?:e|ed) (?:mi[ao]|il mio|la mia|un|una|[a-z]{3,})\b|(?:my|mein[e]?|ma|mon|mi|minha|meu) \w{2,12} (?:and|und|et|y|e) (?:i|me|ich|moi|yo|eu)\b|in coppia\b|coppia\b|as a couple\b|zu zweit\b|en couple\b|en pareja\b|em casal\b)")
_BAMBINI = re.compile(r"\b(?:bambin\w+|bimb\w+|figli\w*|neonat\w+|ragazz[oi] di \d|children|child|kids?|bab(?:y|ies)|kind(?:er)?|enfants?|bebes?|nin[oa]s?|criancas?|filhos?|hijos?)\b")
_ANDATA = re.compile(r"\b(?:andata (?:e|ed|\+|/) ?ritorno|a/r|round[- ]trip|there and back|both ways|return (?:trip|ticket)|hin[- ](?:und|&)[- ](?:zuruck|ruck\w*)|aller[- /]retour|ida y vuelta|ida e volta)\b|(?<=\s)a/r\b")
_COSTO = re.compile(r"\bquant[oaie]\b|\btotal\w*|\bin tutto\b|\bcomplessiv\w*|\bspen[ds]\w*|\bspes[ae]\b|\bcost[aoi]\w*|\bprezz\w*|\bconvien\w*|\bconvenient\w*|\beconom\w*|\bmeno car\w*|\bpag\w+|\bhow much\b|\bcheap\w*|\bprices?\b|\bcosts?\b|\bspend\w*|\bpay\b|"
                    r"\bwie ?viel\w*|\bgunstig\w*|\bbillig\w*|\bpreis\w*|\bkost\w*|\binsgesamt\b|\bcombien\b|\bmoins cher\w*|\bprix\b|\bcout\w*|\bcuanto\w*|\bbarat\w*|\bprecio\w*|\bcuest\w*|\bpreco\w*|\bcust\w*")
_SOLDI = re.compile(r"(?:(?P<p>€|\$|£|\b(?:eur|usd|chf|gbp)\b) ?(?P<a>\d{1,3}(?:[.\u202f ]\d{3})*(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?![\d.,]*\d)|(?<![\d.,])(?P<b>\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?) ?(?P<s>€|\$|£|\b(?:euro|eur|usd|chf|gbp)\b))", _I)
_AL = {"giorno": r"al (?:giorno|di)\b|a giornata\b|(?:/|per|ogni|ciascun) ?(?:ogni )?(?:giorno|gg?\b)|giornalier\w+|(?:per|a|each|/) ?day\b|daily\b|(?:pro|je|/) ?tag\b|(?:par|/) ?jour\b|al dia\b|(?:por|ao|/) ?dia\b",
       "notte": r"(?:a|per|la|/|ogni|per ogni) ?notte\b|(?:per|a|each|/) ?night\b|(?:pro|je|/) ?nacht\b|(?:par|la|/) ?nuit\b|(?:por|la|/) ?noche\b|(?:por|a|/) ?noite\b",
       "settimana": r"(?:a|alla|per|la|/|ogni|per ogni) ?settimana\b|settimanal\w+|(?:per|a|each|/) ?week\b|weekly\b|(?:pro|je|/) ?woche\b|(?:par|la|/) ?semaine\b|(?:por|a la|la|a|/) ?semana\b",
       "mese": r"(?:al|per|/|ogni|per ogni) ?mese\b|mensil\w+|(?:per|a|each|/) ?month\b|monthly\b|(?:pro|je|im|/) ?monat\b|monatlich\w*|(?:par|/) ?mois\b|mensuel\w*|(?:al|por|ao|/) ?mes\b|mensua\w+|mensal\w*",
       "anno": r"(?:all[' ]|per|/|ogni|per ogni) ?anno\b|annu[oaei]l?\w*|(?:per|a|each|/) ?year\b|yearly\b|(?:pro|je|im|/) ?jahr\b|jahrlich\w*|(?:par|l'|/) ?an\b|(?:al|por|ao|/) ?ano\b|anua\w+",
       "ora": r"(?:all[' ]|l'|per|/|ogni|per ogni) ?ora\b|orari[oa]\b|(?:per|an|each|/) ?hour\b|hourly\b|(?:pro|je|/) ?stunde\b|(?:par|l'|/) ?heure\b|(?:por|la|a|/) ?hora\b",
       "persona": r"(?:a|per|/|ogni|per ogni|ciascuna) ?(?:persona|testa|ospite|adulto)\b|(?:per|a|each|/) ?(?:person|guest|head|adult)\b|(?:pro|je|/) ?(?:person|kopf|gast)\b|(?:par|/) ?(?:personne|tete|adulte)\b|(?:por|/) ?(?:persona|pessoa|cabeza|cabeca|adulto)\b",
       "viaggio": r"(?:a|per|/|ogni|per ogni) ?(?:viaggio|tratta|corsa)\b|(?:per|a|each|/) ?(?:trip|ride|way|journey)\b|(?:pro|je|/) ?(?:fahrt|strecke)\b|(?:par|/) ?trajet\b|(?:por|/) ?(?:viaje|trayecto|viagem|trajeto)\b",
       "km": r"(?:al|a|per|/|ogni|per ogni) ?(?:km|chilometro)\b|(?:per|a|/) ?(?:km|kilomet(?:er|re))\b|(?:pro|je|/) ?(?:km|kilometer)\b|(?:par|/) ?(?:km|kilometre)\b|(?:por|al|/) ?(?:km|kilometro|quilometro)\b"}
_AL = {k: re.compile(v) for k, v in _AL.items()}
_UNA_VOLTA = re.compile(r"\buna tantum\b|\buna (?:sola )?volta\b|\bforfait\w*|\bfiss[oaie]\b|\bone[- ]?(?:off|time)\b|\bonce\b|\bflat\b|\beinmal\w*|\bpauschal\w*|\bune (?:seule )?fois\b|\buna sola vez\b|\bunica vez\b|\bpor (?:soggiorno|estancia|estadia)\b|\b(?:a|per|pro|par) (?:soggiorno|stay|aufenthalt|sejour)\b")
_A_SCELTA = re.compile(r"\bse (?:l[oaie] |vi |ti |si )?(?:vuoi|volete|vuole|serv\w+|desider\w+|quiser|desejar|preferi\w+)\b|\bfacoltativ\w+|\bopzional\w*|\ba scelta\b|\b(?:a|su) richiesta\b|\boptional\w*|\bif (?:you )?(?:want|like|need|required)\w*|\bon request\b|\bauf wunsch\b|\bwahlweise\b|"
                       r"\ben option\b|\bfacultati\w+|\bopciona\w+|\bsi (?:lo |la )?(?:quier\w+|dese\w+)\b")
_GRATIS = re.compile(r"\bgratis\b|\bgratuit\w*|\bcompres[oaie]\b|\binclus[oaie]\b|\bfree\b|\bincluded\b|\bkostenlos\w*|\binklusive\b|\binbegriffen\b|\bcompris\w*|\boffert\w*\b|\bincluid\w+|\binclui\w*")
_T = "|".join(f"(?P<{k}>{v})" for k, v in _TEMPO.items())
_IN_PIU = re.compile(rf"\b(?:(?:{_T})\s(?:in piu|aggiuntiv\w+|supplementar\w+|ulterior\w+|success?iv\w+|extra|supplementaires?|adicional\w*|suivant\w*)\b|(?:additional|extra|further|weitere[rn]?|zusatzliche[rn]?|autre)\s(?P<dopo>[a-z]{{3,10}}))")
_DAL = re.compile(rf"\b(?:dal|dalla|dall'|oltre il|oltre la|from the|ab dem|ab der|a partir d[eu]l?|desde (?:el|la)|dopo il|dopo la|after the)\s(?P<n>\d{{1,3}}(?:[°ºª^.]|st|nd|rd|th|esim[oa]|e|er)?|{'|'.join(_ORDINALI)})\s(?:{_T})\b")
_FASCIA = re.compile(rf"\b(?:da|from|von|de)?\s?(?P<da>\d{{1,3}})\s?(?:a|-|–|to|bis|à)\s?(?P<a>\d{{1,3}})\s(?:{_T})\b")
_BLOCCO = re.compile(rf"\b(?:(?:primi|prime|first|ersten?|premier(?:e?s)?|primer[oa]s|primeir[oa]s|fino a|up to|bis zu|jusqu'a|hasta|ate|pacchetto|package|paket|forfait)\s)?(?:da\s|di\s|de\s|of\s)?(?P<n>{_N})\s(?:{_T})\b")
_SETTIMANA_INTERA = re.compile(r"\b(?:settimana (?:intera|completa)|(?:whole|full) week|ganze woche|semaine (?:entiere|complete)|semana (?:entera|completa|inteira))\b")
# voci che non si sommano e basta: una cauzione torna indietro, uno sconto si toglie, un supplemento vale solo qualche volta
_NON_SI_SOMMA = re.compile(r"\b(?:cauzion\w*|deposit\w*|caparra|acconto|anticipo|penal[ei]|mult[ae]|scont\w*|risparmi\w*|rimbors\w*|supplement\w*|festiv\w*|weekend|sabat[oi]|domenic\w*|ridott[oaie]|under|over|anzian\w*|student\w*|soci[oe]?|convenzion\w*|da|minim[oa]|massim[oa]|oppure|"
                           r"discount\w*|refund\w*|fine|penalty|members?|seniors?|surcharge|holidays?|from|kaution|rabatt\w*|ermassigt\w*|zuschlag|ab|caution|remise|reduit\w*|partir|fianza|descuento\w*|reducid\w*|desconto\w*|desde)\b")
MASSIMO_VOCI, MASSIMO_POSTI = 12, 24

# ---- quantita' in due pezzi, o non precise. «Due settimane e tre giorni» sono 17 giorni; «3 ore e mezza», «2 o 3 notti», «piu' di 5 giorni» non sono un numero intero: quell'unita' resta fuori.
_PRIMA_DI = r"(?<![\w.,/⁄])"
_ED = r"(?:e|ed|and|und|et|y|\+)"
_C = "|".join(f"(?P<{k}>{v})" for k, v in _COSE.items())
_PIU_CORTA = "|".join(f"(?P<b_{k}>{v})" for k, v in _TEMPO.items() if k != "anno")
_DUE_PEZZI = re.compile(rf"{_PRIMA_DI}(?P<n>{_N})\s(?:{_T})\s?(?:,\s)?{_ED}\s(?P<n2>{_N})\s(?:{_PIU_CORTA})\b")
_MEZZA = r"(?:mezz[oa]|un quarto|tre quarti|(?:a |one )?half|demie?|medi[oa]|mei[oa])"
_NON_PRECISE = [re.compile(x) for x in (
    rf"{_PRIMA_DI}{_N}\s?(?:-|–|/|\b(?:o|od|oppure|or|oder|ou|u|a|ai|to|bis|hasta|ate|fino a)\s)\s?(?:forse\s|magari\s|anche\s|i\s)?{_N}\s(?:{_C})\b", rf"\b(?:tra|fra|between|entre|zwischen)\s(?:i\s"
            rf"|le\s)?{_N}\s{_ED}\s(?:i\s|le\s)?{_N}\s(?:{_C})\b",
    rf"{_PRIMA_DI}{_N}\s(?:{_C}),?\s(?:o|od|oppure|or|oder|ou|u|forse|magari|massimo|maybe)\s(?:forse\s|magari\s|anche\s|al massimo\s)?{_N}\b(?!\s(?:{'|'.join(_COSE.values())})\b)",
    rf"{_PRIMA_DI}{_N}\s(?:{_C})\s{_ED}\s(?:{_MEZZA}\b|\d{{1,2}}\s?(?:min\w*|')|(?:{_N})\s(?:minut\w*))", rf"{_PRIMA_DI}{_N}\s(?:{_ED}\s{_MEZZA}|einhalb)\s(?:{_C})\b",
    rf"\b(?:piu di|meno di|oltre|almeno|minimo|more than|less than|over|at least|mehr als|weniger als|mindestens|plus de|moins de|au moins|mas de|menos de|al menos|mais de|pelo menos)\s{_N}\s(?:{_C})\b")]
# Quante cose uguali vuole: il prezzo a camera va moltiplicato anche per quelle. «Quattro parcheggi», «tre case» sono i posti fra cui scegliere.
_PEZZI = re.compile(rf"{_PRIMA_DI}(?P<n>{_N})\s(?:(?:bell[ei]|grand[ei]|piccol[ei]|nuov[ei]|altr[ei]|double|single|twin|small|large)\s)?(?P<cosa>camer[ae]|stanz[ae]|suite|auto(?:mobili)?|macchin[ae]"
                    rf"|veicol[oi]|furgon[ei]|camper|moto\w{{0,8}}|scooter|bici\w{{0,8}}|e-bikes?|"
                    r"bigliett[oi]|ingress[oi]|skipass|abbonament[oi]|posti auto|posti letto|piazzol[ae]|tend[ae]|lettin[oi]|ombrellon[ei]|sdraio|lezion[ei]|rooms?|bedrooms?|cars?|vans?|bikes?"
                    r"|bicycles?|tickets?|lessons?|zimmer|doppelzimmer|einzelzimmer|autos?|fahrrader|karten|eintrittskarten|"
                    r"chambres?|voitures?|velos?|billets?|habitacion(?:es)?|coches?|entradas?|billetes?|quartos?|carros?|bilhetes?)\b")
_SCONTI = re.compile(r"\d ?%|\bscont\w+|\bbuon[oi] (?:sconto|regalo|da|del|di)\b|\bcoupon\w*|\bvoucher\w*|\bpromo\w*|\bcashback\b|\bal prezzo di\b|\bdiscount\w*|\brabatt\w*|\bgutschein\w*|\bremise\b"
                     r"|\breduction\b|\bdescuento\w*|\bdesconto\w*|"
                     r"\b(?:nott[ei]|giorn[oi]|settiman[ae]|mes[ei]|person[ae]|night|day|week|month|nacht|tag|nuit|noche|noite)\b[^|;.,]{0,12}\b(?:gratis|gratuit\w|omaggio|free|kostenlos|frei|offert\w?)\b")
_TASSA = re.compile(r"\b(?:tass[ae]|imposta|contributo di soggiorno|city tax|tourist tax|tax|kurtaxe|bettensteuer|taxe|tasa|impuesto|taxa)\b")
_TETTO = re.compile(rf"\b(?:massimo|max|maximum|fino a|(?:le |i |per )?prim[ei]|up to|first|hochstens|maximal|bis zu|ersten|jusqu'a|premier(?:e?s)?|hasta|maximo|primer[ao]s|ate"
                    rf"|primeir[ao]s)\.?\s(?:di\s|de\s|per\s|for\s|fur\s|pour\s|por\s|un massimo di\s)?(?P<n>{_N})\s(?:{_T})\b")
_LETTI = re.compile(rf"\b(?:(?P<uno>singol[ae]|single|einzel\w*|individual\w*)|(?P<due>doppi[ae]|matrimonial[ei]|double|twin|doppel\w*|dobles?|dupl[oa]s?)|(?P<tre>tripl[ae]|triple|dreibett\w*)"
                    rf"|(?P<quattro>quadrupl[ae]|quadruple)|(?:per|for|fur|pour|para)\s(?P<n>{_N})\s(?:{_COSE['persona']}))\b")
_PAROLE_VUOTE = frozenset("alla allo alle dalla della delle dello degli nella sulla questo quella quale quanto sono siamo notte notti giorno giorni persona persone prezzo prezzi costo euro tutto ogni solo with from each that this per night person".split())


_DA = re.compile(r"(?i)\b(?:a partire )?(?:da|from|ab|desde|dès|à partir de) (?:€ ?)?\d")   # «da 7,00 € al giorno»


class Voce(NamedTuple):
    nome: str           # «Navetta»
    prezzo: float
    unita: tuple        # ("persona", "viaggio"); () = non lo dice
    genere: str         # "", "scelta", "una volta", "blocco", "oltre", "dal", "fascia", "dubbio" (uno sconto, un tetto: il prezzo pieno non basta)
    n: int = 0          # i giorni del blocco, o da quale giorno vale
    m: int = 0          # la fine della fascia
    base: str = ""      # l'unita' di blocco, oltre, dal, fascia
    tetto: tuple = ()   # (5, "notte"): «al massimo per 5 notti»


def _piano(x) -> str:
    return pc_pagina.piano(str(x or "")).replace("’", "'").replace("ß", "ss")


def _quanto(parola: str) -> int:
    return int(parola) if parola.isdigit() else _NUMERI.get(parola, 0)


def _quale(m: re.Match) -> str:
    return next((k for k in _TEMPO if m.groupdict().get(k)), "")


def _sciogli(t: str) -> tuple[str, set[str]]:
    """«Due settimane e tre giorni» → «17 giorni». Quello che non e' un numero preciso se ne va dal testo: («… per qualche …», {"notte"})."""
    ignote: set[str] = set()

    def due(m: re.Match) -> str:
        a, b, n, n2 = _quale(m), next(k[2:] for k, v in m.groupdict().items() if v and k.startswith("b_")), _quanto(m["n"]), _quanto(m["n2"])
        if a == "settimana" and b in ("giorno", "notte"):
            return f"{n * 7 + n2} {_PIU[b]}"
        if a == "anno" and b == "mese":
            return f"{n * 12 + n2} mesi"
        if (a, b) in (("giorno", "notte"), ("notte", "giorno")):   # «3 giorni e 2 notti» si dice cosi'
            return m[0]
        ignote.update({a, b})
        return " qualche "

    def via(m: re.Match) -> str:
        ignote.update(k for k in _COSE if m.groupdict().get(k))
        return " qualche "

    t = _DUE_PEZZI.sub(due, t)
    for r in _NON_PRECISE:
        t = r.sub(via, t)
    return " ".join(t.split()), ignote


# «Sabato e domenica facciamo il trasloco»: sono due giorni, anche se non ha detto «due» (25/12/2026).
_SETTIMANA = {p: n for n, pp in enumerate(("lunedi monday montag lundi lunes segunda", "martedi tuesday dienstag mardi martes terca", "mercoledi wednesday mittwoch mercredi miercoles quarta", "giovedi thursday donnerstag jeudi jueves quinta",
                                           "venerdi friday freitag vendredi viernes sexta", "sabato saturday samstag sonnabend samedi sabado", "domenica sunday sonntag dimanche domingo")) for p in pp.split()}
_G = r"(?:" + "|".join(sorted(_SETTIMANA, key=len, reverse=True)) + r")(?:-feira)?"
_QUALE_G = r"(?:\s(?:mattina|pomeriggio|sera|prossim[oa]|scors[oa]|\d{1,2}))?"
_DA_A = re.compile(rf"\b(?:da|dal|dalla|from|von|vom|du|de|desde|do)\s(?P<a>{_G}){_QUALE_G}\s(?:a|al|alla|to|till|until|through|bis|zum|au|hasta|ate|ao)\s(?:il\s|the\s)?(?P<b>{_G})\b")
_E_POI = re.compile(rf"(?<![a-z'])(?P<tutti>{_G}{_QUALE_G}(?:(?:,\s|\s(?:e|ed|and|und|et|y)\s){_G}{_QUALE_G}){{1,5}})\b")
_NON_QUEI_DUE = re.compile(r"\b(?:il|la|i|le|gli|ogni|tutt[ei]|the|every|jeden|am|le|les|chaque|los|el|cada|os|o|oppure|or|oder|ou|solo|chius[oaie]|apert[oaie])\s$")
_WEEKEND = re.compile(r"\b(?:nel|per il|questo|il prossimo|for the|this|next|am|dieses|ce|este|no|neste)\s(?:prossimo\s)?(?:week[- ]?end|fine settimana|wochenende|fin de semana|fim de semana)\b")


def _giorni_nominati(t: str) -> int:
    """Quanti giorni sono, detti coi loro nomi. 0 = non lo dice, o lo dice in due modi."""
    fuori = set()
    for m in _DA_A.finditer(t):
        a, b = _SETTIMANA[m["a"].split("-")[0]], _SETTIMANA[m["b"].split("-")[0]]
        fuori.add((b - a) % 7 + 1 if a != b else 0)
    if not fuori:
        for m in _E_POI.finditer(t):
            giorni = [_SETTIMANA[g] for g in re.findall(_G.replace("(?:-feira)?", ""), m["tutti"])]
            if not _NON_QUEI_DUE.search(t[:m.start()][-12:]) and all((b - a) % 7 == 1 for a, b in zip(giorni, giorni[1:])):
                fuori.add(len(giorni))
    if not fuori and _WEEKEND.search(t):
        fuori.add(2)
    return fuori.pop() if len(fuori) == 1 else 0


# «Una bambina di 6 anni», «ho 24 anni», «8 Jahre alt»: e' un'eta', non per quanto tempo. Un corso da 48 € al mese diventava 3.456 € (30/12/2026). Nel dubbio resta fuori.
_CHI_HA_ANNI = (r"(?:bambin\w+|bimb\w+|figli\w*|ragazz\w+|neonat\w+|nipot\w+|uom\w+|donn[ae]|signor\w+|nonn\w+|mamma|madre|padre|papa|marito|mogli\w*|fratell\w+|sorell\w+|cugin\w+|student\w+|alunn\w+|adult\w+|anzian\w+|person[ae]|minor\w+|maschi\w*|femmin\w+|"
                r"can[ei]|gatt\w+|cagnolin\w+|cucciol\w+|cavall[oi]|coniglio|child|children|kids?|bab(?:y|ies)|boys?|girls?|sons?|daughters?|m[ae]n|wom[ae]n|toddlers?|dogs?|cats?|kind(?:er|ern)?|sohn\w*|tochter|junge[nr]?|madchen|mann|frau|hund|katze|"
                r"enfants?|fils|filles?|garcons?|homme|femme|chien|chat|nin[oa]s?|hij[oa]s?|chic[oa]s?|hombre|mujer|perro|gato|crianc\w+|filh[oa]s?|menin[oa]s?|homem|mulher|cachorro)")
_LUI_DURA = r"(?:cors\w+|abbonament\w+|contratt\w+|garanzi\w+|affitt\w+|nolegg\w+|mutu\w+|prestit\w+|stag[ei]\w*|master|pian[oi]|pacchett\w+|leasing|percors\w+|cicl[oi]|soggiorn\w+|vacanz\w+|course|lease|contract|subscription|kurs|vertrag|cours|curso|contrat\w+)"
_ALTRE_ETA = rf"(?:(?:{_N})(?:\s(?:anni|mesi|years?|months?|jahre?n?|monate?n?|ans|mois|anos|meses))?(?:,\s|\s(?:e|ed|o|a|ai|and|or|to|und|oder|bis|et|ou|y)\s)){{0,4}}"   # «bambini da 3 mesi a 12 anni» diventava dodici anni di corso (30/12/2026)
_ETA_PRIMA = re.compile(rf"\b(?:{_CHI_HA_ANNI}(?:\s(?!{_LUI_DURA}\b)[a-z']{{1,14}}){{0,2}}(?:\s(?:di|da|d'|of|von|mit|de|com|con|aged?|age\w*)\s|[,:(]\s?(?:di\s|de\s|of\s)?|\s)"
                        rf"|(?:ho|hai|ha|hanno|abbiamo|avete|compi\w*|avra|avranno|tengo|tiene|tienen|tenho|tem|i am|i'm|he's|she's|(?:he|she|son|daughter|kid) is|bin|wird|j'ai|(?:il|elle) a|qui a)\s(?:gia\s|quasi\s|circa\s|appena\s|solo\s|only\s|erst\s|deja\s|ya\s)?"
                        rf"|(?:un'|una\s|l')?(?:auto|macchina|moto|utilitaria)(?:\s[a-z]{{2,12}})?\sdi\s|\beta\s(?:di\s)?|\baged\s){_ALTRE_ETA}$")
_ETA_DOPO = re.compile(r"^\s(?:compiuti|appena compiuti|di eta|d'eta|old|alt|d'age|de edad|de idade)\b")
_DI_COSA = re.compile(r"^\s(?:di|d'|de|of)\s?(?!eta\b|edad|idade|age)[a-z]")   # «ho 2 anni di contratto»


# «Corso di nuoto per bambini 3 mesi a 48 € al mese», «affitto a mio figlio per 9 mesi»: dura cosi', e non ha tre mesi nessuno (30/12/2026).
_DURA_COSI = re.compile(r"\b(?:per|x|for|durante|fur|pendant|durant)\s(?:circa\s|almeno\s|altr[ie]\s)?$")
_A_TANTO = re.compile(r"^\s(?:a|x|at|zu)\s(?:sol[oi]\s|circa\s)?(?:[€$£]\s?\d|\d[\d.,]*\s?(?:[€$£]|(?:euro|eur|al|alla|per|a)\b))")


def _un_eta(t: str, da: int, a: int) -> bool:
    if _DURA_COSI.search(t[max(0, da - 24):da]) or _A_TANTO.search(t[a:a + 30]):
        return False
    prima = _ETA_PRIMA.search(t[max(0, da - 90):da])
    return bool(_ETA_DOPO.search(t[a:a + 20]) or prima and not (_DI_COSA.search(t[a:a + 24]) and not re.match(_CHI_HA_ANNI, prima[0])) and not re.search(rf"\b{_LUI_DURA}\s(?:di\s|del\s|della\s|dell'|per\s)?(?:l'|la\s|un'|una\s)?(?:auto|macchina|moto)", t[max(0, da - 60):da]))


def quantita(chiesto) -> dict[str, int]:
    """«In due, nove giorni, andata e ritorno» -> {"persona": 2, "giorno": 9, "viaggio": 2}. Una quantita' detta in due modi diversi, o non precisa, non si sa: resta fuori."""
    t, ignote = _sciogli(" ".join(_piano(str(chiesto or "")[:4000]).split()))
    viste: dict[str, set[int]] = {}
    for che, forme in _COSE.items():
        for m in re.finditer(rf"{_PRIMA_DI}{_N}\s(?:{forme})\b", t):
            quando = _QUANDO_PRIMA.search(t[max(0, m.start() - 24):m.start()])
            if quando and not (quando[0].strip() == "in" and (che == "persona" or re.match(r"una? (?:anno|mese|settimana)$", m[0]))) or _QUANDO_DOPO.search(t[m.end():m.end() + 16]):
                continue   # «quanto spendo in un anno» e «siamo in tre persone» si', «tra una settimana parto» no
            if che in ("anno", "mese") and _un_eta(t, m.start(), m.end()):
                continue
            if che == "km" and re.match(r"\s(?:da|dal|dalla|dall|dai|from|away|von|vom|entfernt|de|du|del|do|di distanza)\b", t[m.end():m.end() + 16]):   # «a 5 km dall'aeroporto»: dov'e', non quanti ne fa
                continue
            prima = m[0].split()[0]
            if prima in ("a", "an", "un", "una", "uno", "ein", "eine", "einen", "une", "uma", "one") and che not in ("settimana", "mese", "anno"):   # «per una persona», «un giorno»: di solito non e' una quantita'
                continue
            viste.setdefault(che, set()).add(_quanto(prima))
    for k in ignote:
        viste.pop(k, None)
    s, g = (next(iter(v)) if len(v) == 1 else 0 for v in (viste.get("settimana", ()), viste.get("giorno") or viste.get("notte") or ()))
    if s and g and abs(s * 7 - g) > 1:   # «una settimana al mare, 5 giorni di ombrellone»: quale dei due vale per quel prezzo non si sa
        for k in ("settimana", "giorno", "notte"):
            viste.pop(k, None)
        ignote |= {"giorno", "notte"}
    if _BAMBINI.search(t) or "adult" in t and re.search(r"\b(?:ragazz[oiae]|minorenn\w+|teenagers?|adolescent\w+)\b", t) or "persona" in ignote:
        viste.pop("persona", None)
    elif "persona" not in viste:
        if m := next((m for m in _IN_TANTI.finditer(t) if 1 < _quanto(m["n"]) <= 60), None):
            viste["persona"] = {_quanto(m["n"])}
        elif _IO_E.search(t):
            viste["persona"] = {2}
    if _ANDATA.search(t):
        viste["viaggio"] = {2}
    fuori = {k: next(iter(v)) for k, v in viste.items() if len(v) == 1 and next(iter(v)) > 0}
    if s := fuori.get("settimana"):
        fuori.setdefault("giorno", s * 7) if "notte" not in fuori else None
        fuori.setdefault("notte", s * 7) if "giorno" not in viste else None
    if a := fuori.get("anno"):
        fuori.setdefault("mese", a * 12)
    if not (set(viste) | ignote) & set(_TEMPO) and (n := _giorni_nominati(t)):
        fuori["giorno"] = n
    if "giorno" not in viste and "giorno" not in ignote and "notte" in fuori:   # la colazione, il parcheggio dell'albergo: uno per ogni notte
        fuori.setdefault("giorno", fuori["notte"])
    return fuori


def voci(righe) -> list[Voce]:
    """I prezzi di una pagina o di un documento, ognuno con la sua unita': «Navetta | 5,00 € a persona per ogni viaggio»."""
    fuori: list[Voce] = []
    for riga in list(righe)[:400]:
        for pezzo in re.split(r"\n", str(riga)[:600]):
            soldi = list(_SOLDI.finditer(pezzo))[:6]
            for i, m in enumerate(soldi):
                prima = pezzo[soldi[i - 1].end() if i else 0:m.start()]
                dopo = pezzo[m.end():soldi[i + 1].start() if i + 1 < len(soldi) else len(pezzo)][:80]
                nome = " ".join(re.sub(r"^[\s|·•;,.)\-–:]+|[\s|·•(:\-–]+$", "", prima if i == 0 else re.split(r"[|;,.]\s|\be\s|\bpiù\s", prima)[-1]).split())[-90:]
                if i:   # «80 € a notte, pulizie 45 €»: l'unita' di prima sta fra i due prezzi, e il nome del secondo subito prima di lui
                    nome = re.sub(r"^(?:a|al|alla|per|ogni)\s\w+\s*", "", nome).strip() or nome
                taglio = re.search(r"[|;]|,\s|\.\s", dopo)
                voce = _voce(nome, conti_giusti.numero(m["a"] or m["b"]), _piano(dopo[:taglio.start()] if taglio else dopo))
                if tetto := _TETTO.search(_piano(dopo)) or _TASSA.search(_piano(nome)) and _TETTO.search(_piano(nome)):   # «2,00 € a persona a notte, massimo 5 notti»
                    voce = voce._replace(tetto=(_quanto(tetto["n"]), _quale(tetto)))
                fuori.append(voce)
                if len(fuori) >= 60:
                    return fuori
    return fuori


def _voce(nome: str, prezzo: float, dopo: str) -> Voce:
    n, insieme = _piano(nome), ""
    insieme = f"{n} | {dopo}"
    unita = tuple(k for k, r in _AL.items() if r.search(insieme))
    if not unita and (m := re.search(rf"^(?:(?:prezzo|costo|tariffa|quota|price|preis|prix|precio|preco)\s(?:per\s|di\s|for\s)?)?(?:1|un|una|one|ein|eine|une|uma|singol[oa]|ogni)\s(?:{_T})\s*$|^(?:prezzo\s)?(?:{_T.replace('?P<', '?P<z')})$", n)):   # «Un giorno | 7,00 €»
        unita = (next(k.removeprefix("z") for k, v in m.groupdict().items() if v),)
    nudo = nome[:90]
    if _A_SCELTA.search(insieme):
        return Voce(nudo, prezzo, unita, "scelta")
    if m := _DAL.search(insieme):
        da = _ORDINALI.get(m["n"]) or int(re.match(r"\d+", m["n"])[0])
        return Voce(nudo, prezzo, unita, "dal", da + (1 if re.match(r"(?:dopo|oltre|after)", m[0]) else 0), 0, _quale(m))
    if (m := _IN_PIU.search(insieme)) and not re.search(r"\bin piu (?:al|a|per|ogni)\b", dopo):
        quale = _quale(m) or next((k for k, r in _TEMPO.items() if re.fullmatch(r, m["dopo"] or "")), "")
        if quale:
            return Voce(nudo, prezzo, tuple(u for u in unita if u not in _TEMPO), "oltre", 0, 0, quale)   # «ogni giorno in più dopo la settimana»: la settimana non e' la sua unita'
    if m := _FASCIA.search(n):
        return Voce(nudo, prezzo, unita, "fascia", int(m["da"]), int(m["a"]), _quale(m))
    if not set(unita) & set(_TEMPO) and (m := _BLOCCO.search(n)) and _quanto(m["n"]) > 1:
        return Voce(nudo, prezzo, unita, "blocco", _quanto(m["n"]), 0, _quale(m))
    if not set(unita) & set(_TEMPO) and _SETTIMANA_INTERA.search(n):
        return Voce(nudo, prezzo, unita, "blocco", 7, 0, "giorno")
    if _UNA_VOLTA.search(insieme):
        return Voce(nudo, prezzo, tuple(u for u in unita if u == "persona"), "una volta")
    return Voce(nudo, prezzo, unita, "")


# «150 km al giorno compresi, poi 0,20 € al km»: si pagano solo quelli in piu'. Moltiplicati tutti, il furgone che conveniva sembrava il piu' caro (25/12/2026).
_KM = r"(?:km|chilometr[oi]|kilomet(?:er|re)s?|kilometern?|kilometros?|quilometros?)"
_SI_PAGA_IN_PIU = re.compile(r"\b(?:in piu|extra|ecceden\w+|oltre|aggiuntiv\w+|supplementar\w+|ulterior\w+|success?iv\w+|additional|excess|further|zusatzlich\w*|mehr|weitere\w?|supplementaires?|adicional\w*|excedente\w*|mais)\b")
_SONO_COMPRESI = r"(?:compres[oaie]|inclus[oaie]|gratis|gratuit[oaie]|included|free|inklusive|inbegriffen|frei|compris(?:es)?|incluid[oa]s|libres?|livres?)"
_COMPRESI = re.compile(rf"\b{_KM}\s(?:gia\s)?{_SONO_COMPRESI}\b[^|\d]{{0,20}}\|?\s?(?P<n>\d{{1,3}}(?:[.\s]\d{{3}})*)\b(?P<dopo>[^|;]{{0,30}})|(?<![\d.,])(?P<n2>\d{{1,3}}(?:[.\s]\d{{3}})*)\s{_KM}(?P<dopo2>(?:\s?/\s?[a-z]{{1,9}}|\s(?:al|per|pro|par|por|a|ao|ogni|je)\s[a-z]{{2,9}})?)\s?[(,]?\s?(?:sono |gia |are |sind |sont |estan )?{_SONO_COMPRESI}\b(?P<dopo3>[^|;.]{{0,20}})")
_SENZA_LIMITE = re.compile(rf"\b{_KM}\s(?:illimitat\w+|unlimited|unbegrenzt|illimites?|ilimitad\w+)|\b(?:unlimited|unbegrenzte?)\s(?:mileage|{_KM})")


def _km_compresi(righe) -> tuple[int, str] | None:
    """(quanti chilometri sono compresi, ogni quanto): (150, "giorno"), (300, "") per tutto il noleggio, (-1, "") senza limite. None = non lo dice, o lo dice in due modi."""
    trovati = set()
    for r in list(righe)[:400]:
        p = _piano(str(r)[:600])
        if _SENZA_LIMITE.search(p):
            trovati.add((-1, ""))
        for m in _COMPRESI.finditer(p):
            dopo = f"{m['dopo'] or ''} {m['dopo2'] or ''} {m['dopo3'] or ''}"
            trovati.add((int(re.sub(r"\D", "", m["n"] or m["n2"])), next((k for k in ("giorno", "notte", "settimana", "mese") if _AL[k].search(dopo)), "")))
    return trovati.pop() if len(trovati) == 1 else None


def _euro(x: float) -> str:
    intero, dec = f"{x:,.2f}".split(".")
    return intero.replace(",", ".") + "," + dec + " €"


def _per(prezzo: float, unita, q: dict, tempo: int | None = None, base: str = "") -> tuple[float | None, str]:
    """Il prodotto e come si scrive: (20.0, «5,00 € × 2 persone × 2 viaggi = 20,00 €»). None = una quantita' non l'ha detta."""
    fattori, manca = [], ""
    for u in unita:
        if u == base and tempo is not None:
            continue
        if u in q:
            fattori.append((q[u], _PIU[u] if q[u] != 1 else u))
        else:
            manca = u
    if tempo is not None:
        fattori.append((tempo, _PIU[base] if tempo != 1 else base))
    if manca:
        return None, f"{_euro(prezzo)} {_AL_[manca]}, e quant{'e' if manca in ('persona', 'notte', 'settimana', 'ora') else 'i'} {_PIU[manca]} non e' chiaro"
    if not fattori or all(n == 1 for n, _c in fattori):
        return prezzo, _euro(prezzo)
    fa = prezzo
    for n, _c in fattori:
        fa *= n
    return round(fa, 2), f"{_euro(prezzo)} × " + " × ".join(f"{n} {c}" for n, c in fattori) + f" = {_euro(round(fa, 2))}"


def conta(v: Voce, q: dict, tutte: list[Voce]) -> tuple[float | None, str]:
    """Quanto fa quella voce con le quantita' dell'utente, e come si dice. None = non si sa, o non lo riguarda."""
    nome = f"{v.nome}: " if v.nome else ""
    if v.genere == "dubbio":
        return None, f"attento: «{v.nome}»"
    if v.genere == "km in piu":
        ha, quanti = q.get("km"), q.get(v.base, 0) if v.base else 1
        if v.n == -1:
            return 0.0, f"{nome}niente, i km sono senza limite"
        if v.n < 0 or ha is None or not quanti:
            return None, f"{nome}{_euro(v.prezzo)} al km, solo per quelli in piu' dei compresi" + (f" ({v.n} {_AL_[v.base] if v.base else 'in tutto'})" if v.n > 0 else "")
        dentro, come = v.n * quanti, f"{v.n} × {quanti} {_PIU[v.base] if quanti != 1 else v.base} = {v.n * quanti} compresi" if v.base else f"{v.n} compresi"
        if ha <= dentro:
            return 0.0, f"{nome}niente ({ha} km, e {come})"
        return round((ha - dentro) * v.prezzo, 2), f"{nome}{_euro(v.prezzo)} × {ha - dentro} km ({ha} meno i {come}) = {_euro(round((ha - dentro) * v.prezzo, 2))}"
    if v.tetto and q.get(v.tetto[1], 0) > v.tetto[0]:
        quanti, base = v.tetto
        if not _TASSA.search(_piano(v.nome)):
            return None, f"{nome}{_euro(v.prezzo)}, e vale al massimo per {quanti} {_PIU[base]}"
        fa, detto = conta(v._replace(tetto=()), {**q, base: quanti, **({"giorno": quanti, "notte": quanti} if base in ("giorno", "notte") else {})},
                          tutte)   # la tassa di soggiorno oltre quelle notti non si paga
        return fa, f"{detto} (si paga al massimo per {quanti} {_PIU[base]})"
    if v.genere == "scelta":
        fa, detto = _per(v.prezzo, v.unita, q)
        return fa, f"{nome}{detto} (SOLO se l'utente lo vuole)"
    if v.genere == "una volta":
        fa, detto = _per(v.prezzo, v.unita, q)
        return fa, f"{nome}{detto}, una volta sola"
    if v.genere in ("blocco", "oltre", "dal", "fascia"):
        ha = q.get(v.base)
        if ha is None:
            return None, f"{nome}{_euro(v.prezzo)}"
        if v.genere == "blocco":
            if not v.unita or set(v.unita) <= set(q):
                fa, detto = _per(v.prezzo, v.unita, q)
                return fa, f"{nome}{detto} per {v.n} {_PIU[v.base]}" + (f", e ne restano {ha - v.n}" if ha > v.n else "")
            return None, f"{nome}{_euro(v.prezzo)}"
        if v.genere == "oltre":
            blocco = next((b.n for b in tutte if b.genere == "blocco" and b.base == v.base), 0)
            if not blocco:
                return None, f"{nome}{_euro(v.prezzo)}"
            if ha <= blocco:
                return None, f"{nome}non serve, i {_PIU[v.base]} sono {ha}"
            fa, detto = _per(v.prezzo, v.unita, q, ha - blocco, v.base)
            return fa, f"{nome}{detto}"
        if v.genere == "dal":
            if ha < v.n:
                return None, f"{nome}non c'entra, i {_PIU[v.base]} sono {ha}"
            fa, detto = _per(v.prezzo, v.unita or (v.base,), q, ha - v.n + 1, v.base)
            return fa, f"{nome}{detto}, e solo quelli prima al prezzo pieno"
        if not v.n <= ha <= v.m:
            return None, f"{nome}non c'entra, i {_PIU[v.base]} sono {ha}"
        fa, detto = _per(v.prezzo, v.unita, q)
        return fa, f"{nome}{detto}" + ("" if v.unita else f" (non dice se al {v.base} o in tutto)")
    fa, detto = _per(v.prezzo, v.unita, q)
    return fa, f"{nome}{detto}" + ("" if v.unita else " (non dice ogni quanto: guarda se e' una volta sola)")


def _insieme(voci_: list[Voce], q: dict) -> tuple[float, str] | None:
    """«Settimana intera 45 €» + «ogni giorno in piu' 9,50 €»: quanto fanno insieme per i giorni dell'utente."""
    for b in (v for v in voci_ if v.genere == "blocco"):
        ha = q.get(b.base)
        if ha is None or ha <= b.n:
            continue
        for o in (v for v in voci_ if v.genere == "oltre" and v.base == b.base):
            x, y = _per(b.prezzo, b.unita, q)[0], _per(o.prezzo, o.unita, q, ha - b.n, o.base)[0]
            if x is not None and y is not None:
                return round(x + y, 2), f"{b.nome or 'il pacchetto'} + {ha - b.n} {_PIU[b.base] if ha - b.n != 1 else b.base} in più = {_euro(round(x + y, 2))}"
    return None


def _pezzi(detto: str) -> str:
    """«Tre camere doppie» → «3 camere». "" = una sola, o non lo dice."""
    return next((f"{_quanto(m['n'])} {m['cosa']}" for m in _PEZZI.finditer(detto) if _quanto(m["n"]) > 1), "")


def _non_ci_stanno(v: Voce, q: dict) -> bool:
    """Una camera doppia, e loro sono in quattro: quante ne servono non lo dice il prezzo."""
    m = _LETTI.search(_piano(v.nome))
    return bool(m) and "persona" not in v.unita and q.get("persona", 1) > (_quanto(m["n"]) if m["n"] else {"uno": 1, "due": 2, "tre": 3, "quattro": 4}[m.lastgroup])


_ALLOGGIO = re.compile(r"\b(?:pernottament\w*|camer[ae]|stanz[ae]|pension[ei]?|mezza|b&b|bed and breakfast|rooms?|suite|zimmer|ubernachtung\w*|halbpension|vollpension|chambres?|nuitee|habitacion\w*"
                       r"|quartos?|alloggi\w*|appartament\w*|all inclusive)\b")
# «Adulti» e «Bambini», «Tenda» e «Auto»: si pagano tutti e due, nominarne uno non vuol dire scegliere quello
_SI_AGGIUNGE = re.compile(r"\b(?:adult\w*|bambin\w*|bimb\w*|ragazz\w*|neonat\w*|figli\w*|infant\w*|child\w*|kids?|erwachsene\w*|kind\w*|enfant\w*|nin[oa]s?|crianca\w*|person\w*|ospit\w*|guests?"
                          r"|resident\w*|tend[ae]|tents?|zelt\w*|tente\w*|piazzol\w*|pitch|auto|"
                          r"macchin\w*|cars?|voiture\w*|coche\w*|carro\w*|moto\w*|camper|roulotte|caravan|wohnmobil|bici\w*|can[ei]|dogs?|hund\w*|chien\w*|perro\w*|animal\w*|elettric\w*|corrente"
                          r"|parchegg\w*|garage|lettin\w*|ombrellon\w*|sdraio|cabin[ae]|casc\w*|guid[ae])\b")


def _scelto(posti: list[Voce], detto: str, dove: str) -> Voce | None:
    """Fra «Pernottamento», «Mezza pensione» e «Pensione completa», quella che ha nominato lui. None = nessuna, piu' di una, o voci che forse si sommano."""
    parole = [{p for p in re.findall(r"[a-z]{4,}", _piano(v.nome)) if p not in _PAROLE_VUOTE} for v in posti]
    sue = [p - set().union(*(x for j, x in enumerate(parole) if j != i)) for i, p in enumerate(parole)]
    if not (set.intersection(*parole) or all(_ALLOGGIO.search(_piano(v.nome)) for v in posti)) or any(_SI_AGGIUNGE.fullmatch(p) for s in sue for p in s):
        return None
    dette = set(re.findall(r"[a-z]{4,}", detto)) - set(re.findall(r"[a-z]{4,}", _piano(dove)))
    nominate = [v for v, s in zip(posti, sue) if s and s <= dette]
    return nominate[0] if len(nominate) == 1 else None


def _da_scegliere(vv: list[Voce]) -> list[Voce]:
    """Le voci che si escludono: due camere, tre trattamenti, tre giri in barca. Le tasse e le pulizie si aggiungono."""
    return [v for v in dict.fromkeys(vv) if v.genere == "" and v.unita and _tipo_di_prezzo(v) == "posto"]


def totale(vv: list[Voce], q: dict, detto: str = "", dove: str = "") -> float | None:
    """Quanto viene in tutto, quando non c'e' niente da scegliere: una voce sola che va a tempo (o la strada che costa meno fra il prezzo al giorno e il pacchetto), piu' quelle a persona, a viaggio e una volta sola. None = lo decide l'AI."""
    if _pezzi(detto) or _SCONTI.search(detto) or any(v.genere == "dubbio" for v in vv):
        return None
    vv = list(dict.fromkeys(vv))   # la stessa riga letta due volte conta una volta
    if len(posti := _da_scegliere(vv)) > 1:
        if not (suo := _scelto(posti, detto, dove)):
            return None
        vv = [v for v in vv if v == suo or v not in posti]
    if any(_non_ci_stanno(v, q) for v in vv):
        return None
    a_tempo, blocchi, resto = [], False, 0.0
    for v in vv:
        if v.genere == "scelta":
            continue
        if _NON_SI_SOMMA.search(_TETTO.sub("", _piano(v.nome)) if v.tetto else _piano(v.nome)) and v.genere not in ("dal", "oltre"):
            return None
        fa, _detto = conta(v, q, vv)
        if v.genere in ("dal", "fascia"):
            if fa is None and q.get(v.base) is not None:
                continue   # non lo riguarda
            return None
        if v.genere in ("blocco", "oltre"):
            blocchi = True
            if q.get(v.base) is None:
                return None
            continue
        if fa is None or v.genere == "" and not v.unita:
            return None
        if set(v.unita) & set(_TEMPO) and not (set(v.unita) - set(_TEMPO)) or v.genere == "" and set(v.unita) & set(_TEMPO) and not a_tempo:
            a_tempo.append((v, fa))
        else:
            resto += fa
    if blocchi:
        insieme = _insieme(vv, q)
        if not insieme or len(a_tempo) > 1:
            return None
        return round(min([insieme[0], *(fa for _v, fa in a_tempo)]) + resto, 2)
    if len(a_tempo) > 1 and len({(v.unita, _tipo_di_prezzo(v)) for v, _fa in a_tempo}) == 1:
        return None   # «posto scoperto 7 € al giorno», «posto coperto 9 € al giorno»: o l'uno o l'altro
    if any(_tipo_di_prezzo(v) == "posto" for v, _fa in a_tempo[1:]):
        return None
    return round(sum(fa for _v, fa in a_tempo) + resto, 2) if a_tempo or resto else None


def _tipo_di_prezzo(v: Voce) -> str:
    """Il posto dove si sta (una camera, un parcheggio, un noleggio) si sceglie; una tassa o un'assicurazione si aggiungono. «Pernottamento e colazione» e' un posto, «colazione» da sola no."""
    nome = _piano(v.nome)
    if re.search(r"\b(?:tass[ae]|imposta|assicurazion\w*|pulizi\w*|navett\w*|lenzuol\w*|biancheria|asciugaman\w*|servizi\w*|commission\w*|tax\w*|fees?|insurance|cleaning|shuttle|linen|service|kurtaxe"
                 r"|steuer|versicherung|reinigung|"
                 r"taxe|assurance|menage|impuesto|seguro|limpieza|imposto|limpeza)\b", nome):
        return "in piu'"
    if _ALLOGGIO.search(nome):
        return "posto"
    return "in piu'" if re.search(r"\b(?:colazion\w*|breakfast|fruhstuck|petit|desayuno)\b", nome) else "posto"


def _righe_di_tabella(righe: list[str]) -> dict[str, list[str]]:
    """«Struttura | A notte | Pulizie» e sotto una riga per ogni casa: i prezzi di ognuna, con la loro intestazione davanti."""
    fuori: dict[str, list[str]] = {}
    testa: list[str] = []
    for r in righe[:400]:
        celle = [c.strip() for c in str(r).split("|")]
        if len(celle) < 3:
            testa = []
        elif not any(_SOLDI.search(c) for c in celle) and all(0 < len(c) <= 60 for c in celle):
            testa = celle
        elif testa and len(testa) == len(celle) and celle[0] and not _SOLDI.search(celle[0]):
            messe = [f"{t} | {c}" for t, c in zip(testa[1:], celle[1:]) if _SOLDI.search(c)]
            if messe:
                fuori.setdefault(celle[0][:80], []).extend(messe)
    return fuori if len(fuori) >= 2 else {}


def _posti(pagine: dict) -> dict[str, list[Voce]]:
    fuori: dict[str, list[Voce]] = {}
    for nome, righe in list((pagine or {}).items())[:MASSIMO_POSTI]:
        per_riga = _righe_di_tabella(list(righe))
        dubbi = [Voce(" ".join(str(r).split())[:90], 0.0, (), "dubbio") for r in list(righe)[:400] if (p := _piano(str(r)[:600])) and (_SCONTI.search(re.sub(r"\b(?:iva|vat|mwst|tva)\b[^"
                r"|;.]{0,20}\b(?:incl|compres)\w*", "", p))
                                                                                                              or not _SOLDI.search(str(r)[:600]) and _TASSA.search(p) and _TETTO.search(p))][:2]
        for chi, rr in (per_riga or {str(nome): righe}).items():
            if vv := [v for v in voci(rr) if v.prezzo > 0]:
                compresi = _km_compresi(righe)
                vv = [v._replace(genere="km in piu", n=compresi[0] if compresi else -2, base=compresi[1] if compresi else "") if v.unita == ("km",) and v.genere in ("", "oltre") and (compresi or _SI_PAGA_IN_PIU.search(_piano(v.nome))) else v for v in vv]
                fuori[chi] = vv[:MASSIMO_VOCI] + dubbi
    return dict(list(fuori.items())[:MASSIMO_POSTI])


def _serve(chiesto, q: dict, posti: dict[str, list[Voce]]) -> bool:
    if not q or not posti or not _COSTO.search(_piano(str(chiesto or "")[:4000])):
        return False
    usate = [set(v.unita) | ({v.base} if v.base else set()) for vv in posti.values() for v in vv]
    return any(q.get(u, 1) > 1 for uu in usate for u in uu)


_MISURE = {"metri cubi": r"metri cubi|mc|m3|m³|cubic met(?:er|re)s|kubikmeter|metres? cubes?|metros cubicos", "metri quadri": r"metri quadr(?:i|ati)|mq|m2|m²|square met(?:er|re)s|quadratmeter|qm|metres? carres?|metros cuadrados|metros quadrados",
           "posti": r"posti(?: a sedere| letto)?|seats|sitze|sitzplatze|places|plazas|lugares|asientos", "litri": r"litri|lt|liters?|litres?|litros", "kg": r"kg|chil[io]|kilos?", "GB": r"gb|giga(?:byte)?s?|go",
           "pollici": r"pollici|inch(?:es)?|zoll|pouces|pulgadas|polegadas", "camere": r"camere(?: da letto)?|bedrooms|schlafzimmer|chambres|habitaciones|dormitorios|quartos", "cm": r"cm|centimetr[oi]|centimet(?:er|re)s?|zentimeter|centimetros?",
           "metri": r"metr[oi]|met(?:er|re)s?"}
_LIMITE = r"(?P<{0}>\d{{1,5}}(?:[.,]\d{{1,2}})?)\s?(?:{1})(?![\w²³])"
_ALMENO = r"\b(?:almeno|minimo|non meno di|at least|minimum|mindestens|au moins|al menos|pelo menos|como minimo)\s(?:di\s|da\s|of\s|de\s)?"
_AL_MASSIMO = r"\b(?:al massimo|massimo|non piu di|at most|no more than|hochstens|maximal|au maximum|au plus|como maximo|no maximo)\s(?:di\s|da\s|of\s|de\s)?"


def _vuole_misure(sua: str) -> list[tuple[str, str, float]]:
    """«Un furgone da almeno 12 metri cubi» -> [("metri cubi", "almeno", 12.0)]."""
    fuori = []
    for che, forme in _MISURE.items():
        for come, davanti in (("almeno", _ALMENO), ("al massimo", _AL_MASSIMO)):
            trovati = {m["n"] for m in re.finditer(davanti + _LIMITE.format("n", forme), sua)}
            if len(trovati) == 1:
                fuori.append((che, come, conti_giusti.numero(trovati.pop())))
    return fuori


def non_basta(sua: str, righe) -> str:
    """«8 metri cubi, e ne vuole almeno 12». "" = va bene, o la pagina non lo dice chiaro."""
    testo = " \n ".join(_piano(str(r)[:300]) for r in list(righe)[:200])
    for che, come, quanto in _vuole_misure(sua):
        detti = {conti_giusti.numero(m["n"]) for m in re.finditer(r"(?<![\w.,/-])" + _LIMITE.format("n", _MISURE[che]), testo)}
        suo = next(iter(detti)) if len(detti) == 1 else None
        if suo is not None and (suo < quanto if come == "almeno" else suo > quanto):
            return f"{suo:g} {che}, e l'utente ne vuole {come} {quanto:g}"
    return ""


_MENO_CARO = re.compile(r"\bmeno\b|\bpiu (?:economic|convenient|bass)\w*|\bconvien\w*|\brisparmi\w*|\bcheap\w*|\bless\b|\blowest\b|\bbest price\b|\bgunstig\w*|\bbillig\w*|\bmoins\b|\bmenos\b|\bmas barat\w*|\bmais barat\w*")


def _classifica(sua: str, totali: dict[str, float | None], fuori: dict[str, str]) -> str:
    """Si sa il totale di tutti quelli che vanno bene: qual e' il meno caro lo dice il programma."""
    buoni = {n: t for n, t in totali.items() if n not in fuori}
    if not _MENO_CARO.search(sua) or len(buoni) + len(fuori) < 2 or not buoni or None in buoni.values():
        return ""
    fila = sorted(buoni.items(), key=lambda x: x[1])
    return ("\nDAL MENO CARO, contando tutto: " + ", ".join(f"{n} {_euro(t)}" for n, t in fila[:12]) + "." + (" Fuori, perche' non vanno bene: " + "; ".join(f"{n} ({p})" for n, p in list(fuori.items())[:8]) + "." if fuori else ""))


def nota(chiesto, pagine: dict) -> str:
    """I prezzi gia' moltiplicati per quello che ha detto l'utente, pagina per pagina. "" = non serve."""
    q = quantita(chiesto)
    posti = _posti(pagine) if q else {}
    if not _serve(chiesto, q, posti):
        return ""
    righe, sua, totali = [], _piano(str(chiesto or "")[:4000]), {}
    scarsi = {n: p for n in posti if n in (pagine or {}) and (p := non_basta(sua, pagine[n]))}
    for nome, vv in posti.items():
        dette = [d for v in vv for _fa, d in [conta(v, q, vv)]]
        if due := _insieme(vv, q):
            dette.append(due[1])
        fa, scelte = totale(vv, q, sua, nome), _da_scegliere(vv)
        totali[nome] = fa
        righe.append(f"- {nome}: " + (f"NON VA BENE ({scarsi[nome]}). " if nome in scarsi else "") + "; ".join(dette) + (f" → IN TUTTO {_euro(fa)}" + (f" con «{suo.nome}»" if len(scelte) > 1 and (suo := _scelto(scelte, sua, nome)) else "")
                                                         + (" senza quello che e' a scelta" if any(v.genere == "scelta" for v in vv) else "") if fa is not None else ""))
    detto = ", ".join(f"{n} {_PIU[k] if n != 1 else k}" for k, n in q.items() if any(k in v.unita or k == v.base for vv in posti.values() for v in vv))
    return (f"\n\n(CONTI GIA' FATTI, coi prezzi letti e quello che ha detto l'utente ({detto}). Ogni prezzo ha la sua unita': quello a viaggio o una volta sola non si moltiplica per i giorni.\n" + "\n".join(righe)[:6000]
            + _classifica(sua, totali, scarsi)
            + "\nPer ognuno somma soltanto le voci che servono, una sola fra quelle che si escludono, e di' il totale." + (f" L'utente parla di {cose}: un prezzo a pezzo va moltiplicato anche per quelle." if (cose := _pezzi(sua)) else "")
            + (" C'e' di mezzo uno sconto: qui i prezzi sono pieni." if _SCONTI.search(sua) else "") + ")")


RIGHE = 200   # di una pagina se ne guardano tante cosi'


def aggiungi(stato: dict, chiesto, pagine: dict) -> str:
    """La nota coi conti sotto alle pagine appena lette; i prezzi si tengono per il controllo finale. Le stesse pagine una volta sola."""
    visti, nuove = stato.setdefault("prezzi_letti", {}), {str(n)[:120]: [str(r) for r in list(righe)[:RIGHE]] for n, righe in (pagine or {}).items()}
    if not nuove or all(visti.get(n) == r for n, r in nuove.items()) or not (testo := nota(chiesto, nuove)):
        return ""
    visti.update(nuove)
    stato["letti_pc"] = [*(stato.get("letti_pc") or [])[-60:], testo]   # sono numeri che ha davanti, non inventati
    return testo


_PAGINA = re.compile(r"^(?:Browser di Jack, mano|Mano) \d{1,3}: «([^»\n]{0,200})»", re.M)


def della_pagina(stato: dict, nome: str, esito) -> str:
    """Una pagina aperta da sola: gli stessi conti, sui suoi prezzi."""
    if nome not in ("pc_browser_leggi", "pc_browser_clicca", "pc_browser_apri") or not isinstance(esito, str) or "€" not in esito and not re.search(r"(?i)\beur|\$|£|\bchf\b", esito):
        return ""
    from . import estranei, per_ognuno
    righe = per_ognuno._righe_utili(esito[esito.index("Nella pagina si legge"):] if "Nella pagina si legge" in esito else esito if nome == "pc_browser_leggi" else "")
    chi = next((r for r in righe[:4] if 3 <= len(r) <= 80 and not _SOLDI.search(r) and "|" not in r and " " in r), "") or (m[1] if (m := _PAGINA.search(esito)) else "questa pagina")
    if sum(1 for r in righe if _DA.search(r)) >= 2:   # un elenco con «da 7,00 € al giorno»: i prezzi veri stanno nella pagina di ognuno
        return ""
    return aggiungi(stato, estranei.intera(stato), {chi: righe})


def _somme(numeri: list[float]) -> set[float]:
    fuori = {0.0}
    for n in numeri[:9]:
        fuori |= {round(x + n, 2) for x in fuori}
    return fuori - {0.0}


def _ammessi(vv: list[Voce], q: dict) -> set[float]:
    fatti = [fa for v in vv for fa, _d in [conta(v, q, vv)] if fa is not None]
    fatti += [v.prezzo * n for v in vv for u in v.unita if (n := q.get(u))]
    if due := _insieme(vv, q):
        fatti.append(due[0])
    return _somme(fatti) | {round(v.prezzo, 2) for v in vv}


def _non_si_sa(vv: list[Voce], q: dict) -> bool:
    """Li' il totale puo' essere giusto e non venire dai prezzi: uno sconto, un prezzo che non dice ogni quanto, una quantita' che manca, piu' persone che letti."""
    return any(v.genere == "dubbio" or v.genere == "" and (not v.unita or conta(v, q, vv)[0] is None) or _non_ci_stanno(v, q) for v in vv)


def _non_e_il_meno_caro(sua: str, q: dict, posti: dict[str, list[Voce]], pagine: dict, risposta) -> str:
    """«Quello che costa meno e' il Mulo», e il programma sa che e' il Bue. "" = e' lui, o non lo dice chiaro."""
    # la pagina con l'elenco di tutti non e' uno di loro
    elenchi = {n for n in posti if n in pagine and len({a for a in posti if a != n and _chiave(a, posti)} & {a for r in list(pagine[n])[:400] for a in posti if _piano(str(r)[:120]) in (_piano(a), _chiave(a, posti))}) >= 2}
    posti = {n: vv for n, vv in posti.items() if n not in elenchi}
    scarsi = {n for n in posti if n in pagine and non_basta(sua, pagine[n])}
    totali = {n: totale(vv, q, sua, n) for n, vv in posti.items() if n not in scarsi}
    if not _MENO_CARO.search(sua) or len(posti) < 2 or not totali or None in totali.values():
        return ""
    minimo = min(totali.values())
    vince, chiavi = {n for n, t in totali.items() if abs(t - minimo) < 0.01}, {n: _chiave(n, posti) for n in posti}
    for frase in re.split(r"(?<=[.!?;])\s|\n", str(risposta or "")[:12_000]):
        piatta = _piano(frase)
        qui = [n for n, c in chiavi.items() if c and re.search(rf"(?<!\w){re.escape(c)}(?!\w)", piatta)]
        if len(qui) == 1 and qui[0] not in vince and _E_LUI.search(piatta) and not _MA_NON_E_LUI.search(piatta):
            chi = " o ".join(f"«{n[:60]}»" for n in vince)
            return (f"Hai scritto che costa meno «{qui[0][:60]}», e non e' cosi': " + (f"non va bene ({non_basta(sua, pagine[qui[0]])}). " if qui[0] in scarsi else f"li' viene {_euro(totali[qui[0]])}. ")
                    + f"Contando tutto, quello che costa meno e' {chi}, {_euro(minimo)}. Correggi la risposta.")
    return ""


_E_LUI = re.compile(r"\b(?:il|la|quello|quella|lo|e il|e la)\s(?:che (?:vi |ti |le |gli )?(?:cost|vien|spend)\w* (?:di )?meno|(?:piu |meno )(?:economic|convenient|car)\w*)|\bconvien\w*\b|\b(?:cost\w*|spend\w*|vien\w*) (?:\w+ ){0,3}meno (?:di tutt\w|degli altri|delle altre)|\bcheapest\b|\bbest (?:deal|price)\b|\bam (?:gunstigsten|billigsten)\b"
                    r"|\bgunstigste\w*|\bbilligste\w*|\ble (?:moins cher|plus economique)\b|\b(?:el|la|o|a) mas (?:barat|economic)\w*|\b(?:o|a) mais (?:barat|economic)\w*")
_MA_NON_E_LUI = re.compile(r"\bnon\b|\bnot\b|\bno\b|\bnicht\b|\bpas\b|\bnao\b|\bse\b|\bif\b|\bwenn\b|\bsi\b|\bsembra\w*|\bal giorno\b|\bper day\b|\bpro tag\b|\bdopo\b|\bsecond\w*|\bpero\b|\bma\b|\bbut\b|\baber\b|\bmais\b|\bpiccol\w*|\besclus\w*|\btranne\b|\brispetto\b|\bcontro\b")


def non_torna(chiesto, pagine: dict, risposta) -> str:
    """Il totale detto per uno di quei posti non viene da nessuna somma dei suoi prezzi: i conti giusti, detti a Jack. "" = torna, o non si puo' dire."""
    q, sua = quantita(chiesto), _piano(str(chiesto or "")[:4000])
    posti = _posti(pagine) if q else {}
    if len(posti) < 1 or not _serve(chiesto, q, posti) or _pezzi(sua) or _SCONTI.search(sua):
        return ""
    if no := _non_e_il_meno_caro(sua, q, posti, pagine, risposta):
        return no
    ammessi = {n: _ammessi(vv, q) for n, vv in posti.items()}
    tutti = set().union(*ammessi.values())
    detti = {round(conti_giusti.numero(m["a"] or m["b"]), 2) for m in _SOLDI.finditer(str(chiesto or "")[:4000])}   # «il budget e' 400 euro»: li ha detti lui, e «ve ne avanzano 100» e' un conto giusto
    larghi = tutti | {round(abs(a - b), 2) for a in list(tutti)[:120] for b in list(tutti)[:120]} | {round(a / (n * m), 2) for a in tutti for n in q.values() for m in (1,
            *q.values()) if n and m} | detti | {round(abs(a - b), 2) for a in tutti for b in detti}
    chiavi = {n: _chiave(n, posti) for n in posti}
    for riga in str(risposta or "")[:12_000].splitlines():
        piatta = _piano(riga)
        qui = [n for n, c in chiavi.items() if c and c in piatta]
        if len(qui) != 1 or _non_si_sa(posti[qui[0]], q) or any(q.get(k, n) != n for k, n in quantita(riga).items()):   # «per 5 notti invece…»: parla d'altro
            continue
        for m in _SOLDI.finditer(riga):
            detto = round(conti_giusti.numero(m["a"] or m["b"]), 2)
            if detto and not any(abs(detto - x) < 0.02 for x in larghi) and not re.search(r"(?:\b(?:circa|quasi|about|around|etwa|environ|unos|sui|sotto i|oltre i|piu di|meno di)|[~≈])\s*$",
                    _piano(riga[max(0, m.start() - 14):m.start()])) \
                    and not re.match(r"\s*(?:circa|about|ca\b|environ)", _piano(riga[m.end():m.end() + 10])):
                dette = "; ".join(d for v in posti[qui[0]] for _fa, d in [conta(v, q, posti[qui[0]])])
                return (f"Per «{qui[0][:60]}» hai scritto {_euro(detto)}, e con i suoi prezzi non viene in nessun modo. Con quello che ha detto l'utente i prezzi fanno: {dette[:900]}. "
                        "Quello che si paga a viaggio o una volta sola non si moltiplica per i giorni. Rifai il totale di ognuno con calcola, sommando solo le voci che servono, e guarda se quello che costa meno resta lo stesso.")
    return ""


def _chiave(nome: str, posti) -> str:
    """Le parole che distinguono un posto dagli altri: di «Parcheggio Cometa», «cometa»."""
    parole = _piano(nome).split()
    altre = [set(_piano(n).split()) for n in posti if n != nome]
    sue = [p for p in parole if len(p) >= 3 and not any(p in a for a in altre)]
    return " ".join(sue[:1]) if sue else _piano(nome) if altre else ""
