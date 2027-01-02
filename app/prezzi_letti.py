"""«Il prezzo minimo è 19 €», e nei risultati che aveva davanti c'era scritto 27 (29/12/2026).

Fra 126 risposte vere di un'AI con dei prezzi dentro, quattro ne avevano almeno uno che non stava in niente di quello che aveva letto: la pagina di Spotify diceva 11,99 €, e nella risposta c'erano anche 13,99 e 17,99
per gli altri abbonamenti. Chi ci crede sbaglia i conti. Come orari_letti.py, ma per i soldi, in chat e in Jack Code. Per i documenti e le somme c'è già soldi_letti.py: qui si guarda solo quello che si va a vedere sul web.
- inventati(): i prezzi della risposta che non ha letto, che nessuno le ha detto e che non vengono da un conto;
- manca():     la risposta torna indietro una volta, coi prezzi letti davvero;
- dillo():     se li ridice, l'utente sa che non li ha letti in nessuna pagina.
Solo regole, niente AI. Nel dubbio la risposta resta com'è. Sta sul server."""
from __future__ import annotations

import bisect
import itertools
import re
from typing import NamedTuple

from . import conti_giusti, estranei, lo_fa_jack, mai_cercato, per_intero, somme, testo_interno

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio
VOLTE = 1
QUANTO_SI_GUARDA = 1_500_000   # caratteri, dalle letture piu' recenti: oltre, non si dice niente
# «Di solito si parte da 30 €», «circa 200 euro»: dice da se' che non l'ha letto.
_A_OCCHIO = re.compile(r"\b(?:circa|quasi|grosso modo|piu o meno|intorno a\w*|attorno a\w*|(?:sui|sugli|sulle)(?=\s(?:€\s?)?\d)|di solito|in genere|generalmente|normalmente|solitamente|in media|mediamente|tipicamente|indicativ\w*|stim[aeio]\w*|orientativ\w*|approssimativ\w*|a memoria|"
                       r"potrebb\w+|dovrebb\w+|probabil\w+|ipotizz\w+|(?:puo|possono) (?:costare|arrivare)|preventiv\w+|about|around|usually|typically|roughly|approx\w*|estimated?|generally|normalmente|alrededor|aproximad\w+|environ|ungefahr|etwa|ca\.|cerca de)(?!\w)|[≈~]", _I)
_TUTTI_A_OCCHIO = re.compile(r"\bprezz\w+\W{1,4}(?:\w+\W{1,3}){0,3}(?:indicativ\w+|orientativ\w+|stimat\w+|approssimativ\w+|medi\b(?!\s(?:di|del|dell\w*|dei)\b))|\b(?:indicative|approximate|estimated) prices?\b", _I)
# «Sotto i 500 €», «oltre i 1.800 €»: e' un limite, non un prezzo. «Più di 40 €» si', «più 40 € di consegna» no: quello e' un prezzo, e con «più» davanti passava qualunque cifra (30/12/2026).
_UN_LIMITE = re.compile(r"\b(?:(?:sotto|sopra|oltre|entro|massimo|max|minimo|fino|under|over|below|above|budget|tetto|limite|soglia)\b(?:\W{1,3}(?:di|a|ai|i|gli|le|the|to|than|tuo|tuoi|vostro)){0,3}|(?:meno|piu|less|more|up)\s(?:di|dei|degli|than|to)(?:\W{1,3}(?:i|gli|le|the))?)\W{0,4}$", _I)
# Un preventivo, un viaggio da organizzare o un piano di spesa li fa Jack, coi suoi numeri. «Ho un budget di 500 euro, trovami un frigorifero», «il listino della pizzeria», «qualche esempio di hotel», «al piano di sotto»: li' i prezzi sono veri (30/12/2026).
_FAMMI = r"\b(?:f(?:ammi|armi|accio|acciamo|are|ai)|scriv\w+|prepar\w+|crea\w*|invent\w+|gener\w+|propon\w+|calcol\w+|compil\w+|organizz\w+|pianific\w+|ipotizz\w+|make|write|create|draft|build|plan)\b[^.?!\n]{0,40}"
_LI_FA_JACK = re.compile(rf"\bpreventiv\w+|{_FAMMI}\b(?:budget|listino|tariffari\w*|price list)\b|\bpiano (?:di (?!sotto|sopra|mezzo)|per\b)|\bstima\w*|\bipotizz\w+|\bquanto (?:chiedo|chiedere|devo chiedere|posso chiedere|faccio pagare)\b|\ba quanto (?:lo|la|li|le) (?:vendo|metto)\b|"
                         r"\bitinerari\w*|\bbusiness plan\b|\bestimate\b|\binvent(?!ari)\w+|\bimmagin(?:a|iamo|ati|iamoci|are)\b|\b(?:un|qualche|degli|alcuni|due|tre|an|some) (?:esempi\w*|examples?) (?:di|of|per|for) (?:fattur\w+|scontrin\w+|listin\w+|preventiv\w+|budget|bilanci\w*|cont[oi]|calcol\w+|tabell\w+|menu|volantin\w+|annunc\w+|contratt\w+|invoice\w*|receipts?)\b", _I)
_I_SUOI_SOLDI = re.compile(r"\b(?:prestit\w+|mutu[oi]|debit[oi]|finanziament[oi]|risparmi|da parte|sul conto|loan|mortgage|savings)\b", _I)
_TANTI = re.compile(r"\s?(?:[km]\b|mila\b|milion\w+|miliard\w+|thousand\b|million\w*|billion\w*|tausend\b)", _I)
_UN_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")
# Accanto a un numero senza centesimi: «19 febbraio», «ore 19», «19:30», «16 GB», «4 persone» non sono prezzi.
_NON_SOLDI = re.compile(r"\d|[.,:/]\d|[°º%:]|\s?(?:(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|dec)[a-z]*|[gtm]b|[cmk]?m|mq|m2|[kg]?g|gr|[mc]?l|litri|k?w|v|hz|min\w*|or[ae]|h|hours?|giorn\w+|nott\w+|settiman\w+|mes[ei]|ann[oi]|"
                        r"person[ae]|adult\w+|bambin\w+|osp\w+|stell\w+|recension\w+|risultat\w+|vot[oi]|post[oi]|pagin\w+|pollici|sec\w*|days?|nights?|weeks?|months?|years?|people|guests?|adults?|stars?|reviews?|results?|ratings?|offers?|offert\w+|inch\w*|volte)\b", _I)
_PRIMA_NON_SOLDI = re.compile(r"(?:\b(?:ore|alle|dalle|n\.|nr|num\w*|pag\.?|anni|at|um|art\.?|via [^\n]{0,30}|mano|piano|sala|tel[^\n]{0,20}|(?:ore|giorni|hours|days) su|\d (?:di|of|su|von|de)|(?:pulsante|link|casella|scheda|elemento|scelta):)\s?|\+\d[\d ]{0,14}|[/:#+])$", _I)
_COI_SOLDI = re.compile(r"\s?(?:[-–/]\s?\d{1,5}(?:[.,]\d\d)?\s?)?(?:€|euro\b|eur\b|\$|£|usd\b|chf\b|gbp\b)", _I)   # «216 €», «30/40 €»
_SOLDI_PRIMA = re.compile(r"(?:€|\$|£|\b(?:eur|euro|usd|chf|gbp))\s?$", _I)
_VALUTE = {"euro": re.compile(r"€|\b(?:euro|eur)\b", _I), "dollari": re.compile(r"\$|\b(?:usd|dollar\w*)\b", _I), "sterline": re.compile(r"£|\b(?:gbp|sterlin\w+)\b", _I), "franchi": re.compile(r"\b(?:chf|franchi svizzeri)\b", _I)}
# Quando un numero viene da un conto, la frase di solito lo dice.
_INSIEME = re.compile(r"\+|\b(?:total\w*|in tutto|in totale|insieme|complessiv\w+|somm\w+|fanno|diventano|si arriva a|arrivi a|spend\w+|pag(?:hi|ate|ano|a|o|are|heresti|herai|hereste|heranno|hera)|viene\b|vengono|altogether|combined|insgesamt|zusammen|au total|en total)\b", _I)
_DIFFERENZA = re.compile(r"\b(?:rispar\w+|differenz\w+|(?:rest|rimang|avanz|manc)(?:a|ano|i|ono|erebbero|erebbe|eranno|era)\b|(?:left|remaining|spare)\b|codice|coupon|promo\w*|buono|sald[oi]|interess[ei]|interests?|zinsen|intereses|in (?:piu|meno)|(?:piu|meno) (?:del\w*|dell'\w+|rispetto|di quell\w)|piu (?:car\w|economic\w|alt\w|bass\w)|meno car\w|scont\w+|costa (?:di )?(?:piu|meno)|iva|sav(?:e|es|ing|ings)|cheaper|discount|off|difference|vat|ahorr\w+|economis\w+|spar(?:en|st))\b|%", _I)
# «In un anno», «andata e ritorno»: quante volte, detto a parole.
_VOLTE_A_PAROLE = tuple((re.compile(r, _I), v) for r, v in ((r"\bann[oi]\b|\bannu(?:o|a|i|e|ale|ali|almente)\b|\byear\w*|\bannual\w*|\bjahr\w*|\ban(?:s|nees?)?\b|\banos?\b", (12, 52, 365)), (r"\bsettiman\w+|\bweek\w*|\bwoche\w*|\bsemain\w+|\bseman\w+", (7, 5, 2)),
                                                            (r"\bmes[ei]\b|\bmensil\w*|\bmonth\w*|\bmonat\w*|\bmois\b|\bmes(?:es)?\b", (30, 31, 4)), (r"\bandata e ritorno\b|\ba/r\b|\bround[- ]trip\b|\bcoppia\b|\bentramb\w+|\btutti e due\b|\bida y vuelta\b|\baller[- ]retour\b|\bhin und zuruck\b|\bdoppi\w+", (2,))))
# «In due anni», «per tre settimane»: quel prezzo al mese, o al giorno, ventiquattro volte (30/12/2026).
_PERIODI = tuple((re.compile(rf"(?<![\d.,])(\d{{1,2}}) (?:{r})\b", _I), v) for r, v in ((r"ann[oi]|years?|jahren?|ans?|anos?", (12, 52, 365)), (r"mes[ei]|months?|monate?n?|mois|meses", (4, 30)), (r"settiman[ae]|weeks?|wochen?|semaines?|semanas?", (7, 5))))
# «A testa», «al mese», «l'uno»: il prezzo puo' venire da una divisione, e per quanto non c'e' scritto.
_DIVISO = tuple((re.compile(r, _I), v) for r, v in ((r"\b(?:meta|mezz[oa]|half|halb\w*|moitie|demi\w*|mitad|metade)\b", (2,)),
    (r"\b(?:al mese|mensil\w*|(?:a|per) month|monthly|pro monat|monatlich\w*|par mois|(?:al|por|ao) mes|mensuel\w*|mensal\w*)\b", (12, 24, 36, 48)), (r"\b(?:al giorno|giornalier\w*|(?:a|per) day|daily|pro tag|par jour|(?:al|por) dia)\b", (7, 30, 31, 365)),
    (r"\b(?:a|alla) settimana\b|\bsettimanal\w*|\b(?:a|per) week\b|\bweekly\b|\bpro woche\b|\bpar semaine\b|\b(?:por|a la) semana\b", (4, 52))))
# «225 € a testa»: per quanti, l'ha detto qualcuno o sta scritto accanto a quel prezzo («fino a 6 persone»). Prima andava bene qualunque numero da 2 a 14, e «25 € a notte» veniva dai 100 € di cauzione (30/12/2026).
_A_TESTA = re.compile(r"\b(?:a testa|a persona|per persona|ciascun\w*|l'un[oa]|cadaun\w*|a (?:notte|seduta|lezione|pezzo|porzione|bottiglia)|al (?:pezzo|kg|chilo|metro)|ogni|singol\w|in (?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci)|diviso|dividend\w*|rate?|famigli\w+|grupp\w+|tutti|ognun\w*|copp(?:ia|ie)|blocchett\w+|"
                      r"carnet|pacchett\w+|each|(?:per|a) (?:person|night)|family|group|pro (?:person|nacht)|par (?:personne|nuit)|por (?:persona|noche|pessoa|noite))\b", _I)
_COL_RESTO = re.compile(r"\b(?:col|con|coll[aeo]|compres\w+|inclus\w+|montat[oaie]|installat[oaie]|spedit[oaie]|consegnat[oaie]|piu|aggiung\w+|anche|contand\w+|with|including|plus|mit|inklusive|avec|compris|com)\b", _I)
_CENTO_COSE = re.compile(r"(?<![\d.,/:])(\d{1,3}(?:\.\d{3})|\d{2,6})\s?(?:kwh|smc|mc|m3|litr[oi]|l\b|km|chilometr\w+|kg|chil[oi]|mq|m2|metr\w+|grammi|pezz\w+|copi\w+|pagin\w+|person\w+|invitat\w+|bottigl\w+|ore|giorn\w+|minut\w+|liters?|litres?|miles?|hours|days|people|guests)\b", _I)   # «200 kWh», «45 litri»
_MILLE_COSE = re.compile(r"(?<![\d.,/:])(\d{1,3}\.\d{3}|(?!(?:19|20)\d\d\b)\d{4,6})\s(?!(?:euro|eur|usd|chf|gbp|dollar\w*|sterlin\w*|franch\w*|mila|mille|milion\w*|miliard\w*)\b)[^\W\d_]{4,}", _I)   # «1.500 volantini»
# «Quindici invitati», «una dozzina», «drei Nächte»: oltre a quelli di somme.py.
_A_PAROLE = {**somme._A_PAROLE, "tredici": "13", "quattordici": "14", "quindici": "15", "sedici": "16", "diciotto": "18", "venti": "20", "venticinque": "25", "trenta": "30", "quaranta": "40", "cinquanta": "50", "cento": "100", "mille": "1000", "dozzina": "12", "paio": "2",
             "zwei": "2", "drei": "3", "vier": "4", "fünf": "5", "funf": "5", "sechs": "6", "sieben": "7", "acht": "8", "neun": "9", "zehn": "10", "deux": "2", "trois": "3", "quatre": "4", "cinq": "5", "sept": "7", "huit": "8", "neuf": "9", "dix": "10",
             "dos": "2", "tres": "3", "três": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8", "nueve": "9", "diez": "10", "dois": "2", "duas": "2", "quatro": "4", "sete": "7", "oito": "8", "dez": "10"}
_UNA_PAROLA = re.compile(r"\b(?:" + "|".join(_A_PAROLE).replace("|cento|", "|(?<!per )cento|") + r")\b", _I)
# «300 grammi», «due etti», «un chilo e mezzo», «7,5 ore»: un pezzo di quello che costa «al kg», «al litro», «l'ora» (30/12/2026).
_PESI = re.compile(r"(?<![\d.,])(\d{1,4}(?:[.,]\d{1,3})?)( e mezz[oa])? ?(grammi|gr?|ml|cl|dl|ett[oi]|kg|chil[oi]|litr[oi]|lt?|or[ae]|h|mq|m2|metr[oi]|m|km|kwh|smc|mc|m3|liters?|litres?|hours?|grams?|pounds?|lbs?|stunden|heures?|horas?)\b( e mezz[oa]\b)?", _I)
_QUANTO_PESA = {"g": 1000, "gr": 1000, "grammi": 1000, "gram": 1000, "grams": 1000, "ml": 1000, "cl": 100, "dl": 10, "etto": 10, "etti": 10}
# «2 € a persona a notte», «20 € l'ora»: si moltiplica anche per due cose insieme (due persone per sette notti).
_L_UNO = re.compile(r"\s?(?:/|al? |all['’]|per |l['’]|ogni |cad|ciascun|pro |par |por )\s?(?:person\w*|test[ae]\b|adult\w+|bambin\w+|alunn\w+|ospit\w+|nott\w+|giorn\w+|or[ae]\b|h\b|mes[ei]?\b|settiman\w+|lezion\w+|sedut\w+|past[oi]\b|corsa\b|viaggi\w+|"
                    r"tratt\w+|pezz\w+|un[oa]\b|night\w*|day\w*|hour\w*|month\w*|week\w*|guest\w*|nacht\b|tag\b|stunde\b|monat\b|nuit\b|jour\b|heure\b|noche\b|dia\b|hora\b)", _I)
# «24 rate da 29,90 €», «25 € per 24 mesi»: quante sono lo dice la pagina, e nella risposta c'e' gia' il conto fatto.
_QUANTE_RATE = re.compile(r"(?<![\d.,])(\d{1,3}) (?:[^\W\d_]{3,12} )?(?:rat[ae]|mensilit\w+|quote|canoni|mesi|settimane|pagamenti|instal\w+|months?|payments?|raten|mensualit\w+|cuotas|meses|parcelas)(?: mensili)?(?: (?:da|di|a|of|von|de|x))? ?(?:€ ?)?$", _I)
_PER_QUANTE_RATE = re.compile(r"\s?(?:€|euro\b|eur\b)?(?: ?/ ?mese| al mese| mensili| a rata| a month)?,? ?(?:x|×|per|for|pour|fur|für|por) ?(\d{1,3}) (?:rat[ae]|mesi|mensilit\w+|settimane|months?|raten|monate|mois|meses|cuotas)\b", _I)
_A_MISURA = re.compile(r"\s?(?:/|al? |all['’]|per |il |l['’]|the |pro |par |por |le |la )\s?(?:kg|chil|g\b|100 ?g|ett|hg\b|litr|liter|l\b|mq|m2|m²|metr|m\b|or[ae]\b|h\b|hour|stunde|heure|hora|km|kwh|smc|mc\b|m3|m³|lbs?\b|pound)", _I)
_DURA = re.compile(r"(?<![\d.,])(\d{1,2}) (?:nott\w|giorn\w|mes[ei]|settiman\w|lezion\w|sedut\w|incontr\w|nights?|days?|weeks?|months?|tage?|nachte?|nächte|nuits?|jours?|noches|dias|días|noites)\b", _I)
# «1 euro = 1,08 dollari»: 200 dollari sono 185,19 € (30/12/2026).
_CAMBIO = re.compile(r"(?<![\d.,])1(?:[.,]0+)? ?(?:€|\$|£|eur\w*|usd|dollar\w*|gbp|sterlin\w*|chf|franc\w*|yen|jpy)[^\d\n]{1,25}(\d{1,4}[.,]\d{2,6})(?!\d)", _I)
_PERCENTO = re.compile(r"(?<![\d.,])(\d{1,2}(?:[.,]\d)?) ?%")
_CON_L_IVA = re.compile(r"\b(?:iva|vat|tva|mwst|ust|imponibil\w*|scorpor\w*|nett[oi])\b", _I)
_DUE_COSE = re.compile(r"[^\W\d_]{3,} (?:e|ed|and|und|et|y|\+) (?:[^\W\d_]{1,3} |l'|\d{1,2} )?(?!mezz[oa]\b)[^\W\d_]{3,}[^\n.;€$£]{0,30}$", _I)   # «Visita e vaccino 63 €»
_L_UNO_PRIMA = re.compile(r"\b(?:giornalier\w|a (?:persona|testa|notte)|al giorno|singol\w|adult[oi]|inter[oi]|bigliett[oi]|daily|per (?:person|night|day))[ :=(–-]{0,4}(?:€ ?)?$", _I)   # «skipass giornaliero 48 €»
_ANDATA_E_RITORNO = _VOLTE_A_PAROLE[3][0]


def _davanti(stato: dict) -> list[str]:
    """Quello che l'AI aveva davanti, dal piu' recente: pagine, risultati, schede, quello che ha detto l'utente e quello che si erano detti prima. Le risposte di adesso no: sono quelle da controllare."""
    messaggi = [per_intero.di(m["content"]) for i, m in enumerate(stato.get("messages") or ()) if (i or not isinstance(m, dict) or m.get("role") != "system") and isinstance(m, dict) and isinstance(m.get("content"), str) and (m.get("role") in ("tool", "system") or m.get("role") == "user" and not testo_interno.e_una_nota(m["content"]))]
    # Dei ricordi contano le righe coi soldi: fra le istruzioni ci sono numeri d'ogni genere, e «5 €» risultava letto sempre (30/12/2026).
    altri = [str(stato.get("accanto") or "")] + ["\n".join(r for r in str(stato.get(k) or "").split("\n") if somme._SOLDI.search(r)) for k in ("ricordi", "sa_di_lui")] + [estranei.intera(stato)] + [str(t) for _chi, t in stato.get("detti_prima") or ()]
    from . import programma_film   # qui: si appoggia a mezzo programma
    return [t[:200_000] for t in (programma_film.letto(stato), *altri, *reversed(messaggi), *(str(t) for t in reversed(stato.get("letti_pc") or ()))) if t]


# «2,5 milioni di euro», «350mila euro»: nella risposta e' «2.500.000 €» (30/12/2026).
_TANTI_LETTI = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{1,3})?)\s?(mila|milion[ei]|miliard[oi]|mln|mld|thousand|k(?=\s?(?:€|euro\b|eur\b))|million\w{0,2}|billion\w{0,2}|mill[oó]n(?:es)?|milh[aãoõ]\w{1,2}|mille|mil|tausend)\b", _I)


def _tondi(fonti: list[str]) -> set[float]:
    fuori = set()
    for t in fonti:
        for m in itertools.islice(_TANTI_LETTI.finditer(t), 300):
            u = m[2].lower()
            volte = 1e9 if u.startswith(("miliard", "mld", "billion")) else 1e6 if u.startswith(("milion", "mln", "million", "millon", "millón", "milh")) else 1e3
            fuori.add(round(float(m[1].replace(",", ".")) * volte, 2))
    return fuori


_MILLE_FISSO = re.compile(r"(?<=\d)[\u00a0\u202f'’](?=\d{3}(?!\d))")   # «1'299.00», «1 299,00 €» alla francese: il separatore e' uno solo
_MILLE_SPAZIO = re.compile(r"(?<![\d.,/:])(\d{1,3}) (?=\d{3}(?:[.,]\d{2})?\s?(?:€|euro\b|eur\b|chf\b|\$|£))", _I)   # «1 299 €»


def _unite(testo: str) -> str:
    """«1 299,00 €» e «1'299» come «1.299»: lunghe uguali, cosi' ogni cosa resta al suo posto."""
    return _MILLE_SPAZIO.sub(r"\1.", _MILLE_FISSO.sub(".", testo))


# «Aperto 9.00-19.00», «4,5 stelle», «4,7 su 5»: non sono prezzi, e «9 €», «19 €», «4,50 €» risultavano letti (30/12/2026). «18.20 / 10,90€» invece e' un'ora col suo prezzo, e non «18,20 su 10»: Jack diceva di non averlo letto (31/12/2026).
_NON_PREZZI = re.compile(r"(?:\b(?:ore|dalle|alle|h|at|from|to|um|von|bis|de|a|las?)\s)?(?<![\d.,])[0-2]?\d[.:][0-5]\d\s?(?:[-–—/]|alle|to|bis|a)\s?[0-2]?\d[.:][0-5]\d(?!\d|[.,]\d|\s?(?:€|euro\b|eur\b|\$|£))|\b(?:ore|dalle|alle|ultimo ingresso|apertura|chiusura|inizio|partenz\w+|arriv\w+)\s[0-2]?\d[.:,][0-5]\d(?!\d|[.,]\d|\s?(?:€|euro\b|eur\b))|"
                         r"(?<![\d.,])\d{1,2}[.,]\d\d?\s?(?:/\s?(?:5|10)\b(?![.,]\d|\s?(?:€|euro\b|eur\b))|(?:su|out of|von|sur|de) (?:5|10)\b(?![.,]\d|\s?(?:€|euro\b|eur\b))|stell\w+|stars?\b|sterne\b|etoiles\b|★|⭐|punti\b)", _I)


def _interi(i: int) -> set[str]:
    return {str(i), f"{i:,}", f"{i:,}".replace(",", ".")}


def _forme(v: float) -> set[str]:
    """Come puo' essere scritto quel prezzo: «1.099,00», «1,099.00», «1099.0»; «349 €» anche dove c'e' 349,90 (o 348,99); «112,59» anche «11259», che nella pagina ha i centesimi in piccolo."""
    i, c = int(v), round((v - int(v)) * 100)
    if c:
        return {f"{x}{s}{c:02d}" for x in _interi(i) for s in ".,"} | ({f"{x}{s}{c // 10}" for x in _interi(i) for s in ".,"} if c % 10 == 0 else set())
    return {f"{x}{s}{d:02d}" for x in _interi(i) for s in ".," for d in range(100)} | {f"{x}{s}{d}" for x in _interi(i) for s in ".," for d in range(10)} | {f"{x}{s}{d:02d}" for x in _interi(i - 1) for s in ".," for d in range(50, 100)}


def _in_mille(i: int) -> str:
    """Le migliaia, staccate in qualunque modo: «1 099», «1.099», «1'099»."""
    return r"[.,'’ \u00a0\u202f]?".join(f"{i:,}".split(","))


def _c_e(v: float, numeri: set[str], fonti: list[str]) -> bool:
    """Quel prezzo sta scritto in quello che ha letto."""
    if _forme(v) & numeri:
        return True
    i, c = int(v), round((v - int(v)) * 100)
    if c:   # «€239» a capo «90», «7 ,90», «12 euro e 50»
        a_pezzi = somme.coi_centesimi_a_parte(i, f"{c:02d}")   # anche «11259 €»; «250 g» invece non e' 2,50 €
        return any(a_pezzi.search(t) for t in fonti)
    intero = re.compile(rf"(?<!\d)(?<!\d[.,:]){_in_mille(i)}(?!\d)")
    for t in fonti:
        for m in itertools.islice(intero.finditer(t), 300):
            dopo = t[m.end():m.end() + 16]
            prima = t[max(0, m.start() - 40):m.start()]
            if _COI_SOLDI.match(dopo) or _SOLDI_PRIMA.search(prima) or not (_NON_SOLDI.match(dopo) or _PRIMA_NON_SOLDI.search(prima) or re.match(r"[.)]\s", dopo) and not t[t.rfind("\n", 0, m.start()) + 1:m.start()].strip()):
                if not 1900 <= i <= 2100 or not m[0].isdigit() or _COI_SOLDI.match(dopo) or _SOLDI_PRIMA.search(prima):   # «2026» da solo e' un anno
                    return True
    return False


_ALL_UNITA = re.compile(r"\s?(?:€|euro|eur)?\s?(?:/|al |a |per |il |pro |le |par )\s?(?:kwh|smc|mc|m3|l\b|litr\w+|liter|litre|kg|chilo|km|min\w*)", _I)


def _valore(scritto, davanti: bool = False, dopo: str = "", intero: bool = False) -> float | None:
    """Quanto fa quella cifra. «€1,299», con la valuta davanti, e' all'inglese; «1,759 €» e «0,129 €» hanno tre decimali: «0,129 €/kWh» diventava 129 € (30/12/2026). intero: senza arrotondare ai centesimi."""
    scritto = str(scritto).rstrip(".,")
    if re.fullmatch(r"[0-3]?\d[.,][01]?\d[.,](?:19|20)?\d\d", scritto) and not re.fullmatch(r"\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*(?:[.,]\d{1,2})?", scritto):   # «il 20.12.2026 € 45»
        return None
    if davanti and re.fullmatch(r"[1-9]\d{0,2},\d{3}", scritto) and not _ALL_UNITA.match(dopo):   # «$1,299»
        scritto = scritto.replace(",", "")
    try:
        v = conti_giusti.numero(scritto)
    except (ValueError, ArithmeticError):
        return None
    return v if intero else round(v, 2)


# «| Visita | 75 |» sotto «Prezzo in euro»: la valuta sta nell'intestazione, e quei prezzi non li guardava nessuno (30/12/2026).
_COLONNA_DI_PREZZI = re.compile(r"(?:prezz|cost|tariff|import|spes|quot|canon|price|fee|preis|prix|preci|prec)\w{0,12}[^|]{0,30}(?:€|\beuro?\b)|^\W{0,3}(?:€|euro|eur)\W{0,3}$", _I)
_CELLA_NUDA = re.compile(r"[\s*_~]*(\d[\d.,]{0,14}\d|\d)(€)?[\s*_~]*(?=\||$)")


def _in_tabella(testo: str) -> list[re.Match]:
    fuori, dove, colonne = [], 0, None
    for riga in testo.split("\n"):
        if not riga.lstrip().startswith("|"):
            colonne = None
        elif colonne is None:
            colonne = {i for i, c in enumerate(riga.split("|")) if _COLONNA_DI_PREZZI.search(c)}
        elif colonne:
            da = dove
            for i, c in enumerate(riga.split("|")):
                if i in colonne and (m := _CELLA_NUDA.match(testo, da, da + len(c) + 1)) and not m[2]:
                    fuori.append(m)
                da += len(c) + 1
        dove += len(riga) + 1
    return fuori[:60]


# «Margherita 6,50» a capo «Diavola 8,00»: nei menu' la valuta non c'e' (30/12/2026). «Bici da 16 pollici, da 1,05 a 1,20 metri» non e' un prezzo.
_NOME_DAVANTI = re.compile(r"[^\W\d_]{3,}[ .:…·|\t–-]{1,40}$")
_CHIUDE = re.compile(r"[ \t]*(?:$|[\n|;/•·–-]|,\s)|\s+[A-ZÀ-Ú]")


def _detti(testo: str, quanti: int = 60, intero: bool = False, nudi: bool = False) -> list[tuple[re.Match, float]]:
    """I prezzi scritti con la valuta accanto, da un euro in su. intero: con tutti i decimali, e anche sotto l'euro («0,25 €/kWh»). nudi: anche quelli di un menu', senza valuta."""
    return [(m, v) for m in itertools.islice(somme._SOLDI.finditer(testo), quanti * 3) if (m[1] or m[2] or nudi and "," in m[3] and _CHIUDE.match(testo, m.end()) and _NOME_DAVANTI.search(testo[max(0, m.start() - 60):m.start()])) and (v := _valore(m[1] or m[2] or m[3], bool(m[1]), testo[m.end():m.end() + 16], intero)) is not None and (v >= 1 or intero and v > 0) and not _TANTI.match(testo[m.end():m.end() + 12])][:quanti]


def _a_cifre(testo: str) -> str:
    return _UNA_PAROLA.sub(lambda m: _A_PAROLE[m[0].lower()], testo)


def _quanti(testo: str) -> set[int]:
    """I numeri piccoli di quella frase, anche a parole: «due persone», «3 notti», «sconto del 20%»."""
    return {int(n) for n in re.findall(r"(?<![\d.,])\d{1,3}(?!\d|[.,]\d|\s?€)", _a_cifre(testo))} - {0, 1}   # «siamo in 6, grazie»


def _tante(testo: str) -> set[int]:
    """«200 kWh», «45 litri», «2.700 kWh»: quante ne servono."""
    testo = _a_cifre(testo)
    return {n for r in (_CENTO_COSE, _MILLE_COSE) for m in itertools.islice(r.finditer(testo), 20) if 1 < (n := int(m[1].replace(".", ""))) < 1_000_000}


def _parti(testo: str) -> set[float]:
    """«300 grammi» -> 0,3 di un chilo e 3 di un etto; «un chilo e mezzo», «7,5 ore»."""
    fuori: set[float] = set()
    testo = re.sub(r"\bmezz(?:[oa] |')(?=chil|litr|ett|or[ae]\b|metr)", "0,5 ", re.sub(r"\bun(?:[oa] | |')(?=chil|litr|ett|or[ae]\b|metr)", "1 ", _a_cifre(testo)))
    for m in itertools.islice(_PESI.finditer(testo), 12):
        n, su = conti_giusti.numero(m[1]) + (0.5 if m[2] or m[4] else 0), _QUANTO_PESA.get(m[3].lower(), 1)
        fuori |= {n / su} | ({n / 100} if su == 1000 else {n} if su == 10 else set())
    return {x for x in fuori if 0 < x < 100_000 and x != 1}


def _per_quanto(frase: str, chiesto: str) -> set[int]:
    """Per quanto si puo' moltiplicare o dividere senza che il numero ci sia scritto: «in un anno» dodici, «andata e ritorno» due, «a testa» non si sa."""
    return ({v for r, volte in _VOLTE_A_PAROLE if r.search(frase) or r.search(chiesto) for v in volte} | {v for r, volte in _DIVISO if r.search(frase) for v in volte}
            | {n * v for t in (_a_cifre(frase), _a_cifre(chiesto)) for r, volte in _PERIODI for m in itertools.islice(r.finditer(t), 6) if (n := int(m[1])) > 1 for v in volte})


def _da_un_conto(v: float, buoni: list[float], quanti: set[int], frase: str, a_naso: set[int] = frozenset()) -> bool:
    """«In due spendete 54 €», «27 € a testa», «143,88 € all'anno», «risparmi 8 €», «28,99» detto «29 €»: viene da quelli letti."""
    def uguali(a: float, b: float) -> bool:
        return abs(a - b) < 0.011
    if v == int(v) and any(abs(v - b) < 1 for b in buoni):
        return True
    if any(uguali(v, b * n) or uguali(v * n, b) or uguali(v, round(b / n, 2)) or v == int(v) and abs(v - b / n) < 1 and v > 10 and (n in quanti or n in (12, 30, 365)) for b in buoni for n in quanti | a_naso):
        return True
    percento = {float(p.replace(",", ".")) for p in re.findall(r"(?<![\d.,])(\d{1,2}(?:[.,]\d{1,2})?) ?%", frase)} | {float(p) for p in quanti if p < 100} | {4.0, 10.0, 22.0}
    if _DIFFERENZA.search(frase) and (any(uguali(v, abs(a - b) * n) or v == int(v) and abs(v - abs(a - b) * n) < 1 for a in buoni[:20] for b in buoni[:20] for n in (1, *sorted(quanti | a_naso)[:12])) or any(abs(v - b * k) < 1 if v == int(v) else uguali(v, round(b * k, 2)) for b in buoni for p in percento for k in ((100 - p) / 100, (100 + p) / 100, p / 100, *((100 / (100 + p), p / (100 + p)) if _CON_L_IVA.search(frase) else ())))):
        return True
    if _INSIEME.search(frase):
        centesimi, insieme = round(v * 100), {0}
        for b in buoni[:12]:
            insieme |= {x + round(b * 100) * n for x in insieme for n in (1, 2)} if len(insieme) < 20_000 else set()
        return centesimi in insieme or v == int(v) and any(abs(centesimi - x) < 100 for x in insieme)
    return False


def _tutti_insieme(v: float, qui: list[float], quanti: set[int], frase: str) -> bool:
    """«210 € per sei menu, 15 € di coperti e 36 € di vino: 261 €»: la somma di quelli della stessa frase. «234 €: 64 € a notte per tre notti, 2 € a persona a notte…»: ognuno per quante volte serve."""
    centesimi, soldi = round(v * 100), [round(x * 100) for x in qui[:7]]
    if len(soldi) >= 2 and centesimi in (somma := sum(soldi), *(somma - x for x in soldi if len(soldi) > 2)):
        return True
    volte = sorted(n for n in quanti if n <= 60)[:5]
    volte = sorted({1, *volte, *(a * b for a in volte for b in volte if a != b and a * b <= 60)})[:9]
    if not 2 <= len(soldi) <= 4 or len(volte) < 2 or not _INSIEME.search(frase):
        return False
    return any(sum(x * n for x, n in zip(soldi, come)) == centesimi for come in itertools.product(volte, repeat=len(soldi)))


class _Letto(NamedTuple):
    """Un prezzo di una pagina con quello che gli sta attorno: lo si guarda una volta sola, e i conti dopo sono solo numeri."""
    euro: float
    nome: str                # le parole davanti: «birra media»
    stacco: int              # quanti caratteri da quello prima
    a_capo: bool
    percento: list[float]    # «129 €, saldi -30%»
    rate: int                # «24 rate da 25 €»
    l_uno: bool              # «a persona», «a notte», «l'ora»
    durano: set[int]         # «7 notti»
    a_misura: bool           # «al kg», «al litro»
    tante: set[int]          # «consumo 18 litri»
    vicini: set[int]         # i numeri piccoli li' accanto


def _attorno(testo: str) -> tuple[list[_Letto], list[float]]:
    """I prezzi di una pagina, e quelli coi decimali per esteso («1,759 €/l», «0,08 € l'uno»)."""
    fuori, prima = [], -10_000
    for m, x in _detti(testo, 400, nudi=True):
        dietro, dopo = testo[max(0, m.start() - 160):m.start()], testo[m.end():m.end() + 160]
        rate = _QUANTE_RATE.search(dietro[-50:]) or _PER_QUANTE_RATE.match(dopo[:40])
        l_uno, a_misura = bool(_L_UNO.match(dopo[:40]) or _L_UNO_PRIMA.search(dietro[-30:])), bool(_A_MISURA.match(dopo[:40]))
        fuori.append(_Letto(x, _liscio(testo[max(prima, m.start() - 60, 0):m.start()]), m.start() - prima, "\n" in testo[max(prima, 0):m.start()], [float(p.replace(",", ".")) for p in _PERCENTO.findall(f"{dietro[-60:]} {dopo[:60]}")[:4]], int(rate[1]) if rate else 0, l_uno,
                            {int(n) for n in _DURA.findall(f"{dietro} {dopo}")} if l_uno else set(), a_misura, _tante(f"{dietro} {dopo}") if a_misura else set(), _quanti(f"{dietro[-100:]} {dopo[:100]}")))
        prima = m.end()
    return fuori, [x for m, x in _detti(testo, 300, intero=True) if x < 1 or round(x, 2) != x or _ALL_UNITA.match(testo[m.end() - 1:m.end() + 16]) or _ALL_UNITA.match(testo[m.end():m.end() + 16])]


def _conti_dalle_pagine(attorno: list[tuple[list[_Letto], list[float]]], quanti: set[int], frase: str, insieme: bool, coppie: set[int], parti: set[float]) -> set[int]:
    """In centesimi, quello che si ottiene coi prezzi letti anche se la risposta non li ridice: «200 €, sconto 20%» -> 160 e 40; «4,90 € di spedizione» accanto a «20 €» -> 24,90; «adulti 12 €, bambini 6 €» per due e due -> 36;
    «26,90 € al mese, attivazione 19,90 €» in un anno -> 342,70; «0,25 €/kWh» per 200 kWh -> 50; «2 € a persona a notte» in due per sette notti -> 28; «32 € al kg» per 300 grammi -> 9,60; «24 rate da 25 €» -> 600."""
    fuori, volte, pochi, iva = set(), (1, *sorted(n for n in quanti if n <= 6)), (1, *(n for n in quanti if n <= 20)), bool(_CON_L_IVA.search(frase))
    tante = sorted(n for n in quanti if n <= 60)[:8] if insieme or any(r.search(frase) for r, _v in _VOLTE_A_PAROLE) else ()
    for prezzi, precisi in attorno:
        fuori |= {round(x * n * 100 + k) for x in precisi for n in quanti if n > 1 for k in (0, 0.001)}   # «45 litri a 1,759 €»: coi decimali che ha
        riga: list[int] = []
        for i, p in enumerate(prezzi):
            x, vicino = p.euro, i > 0 and p.stacco < 160
            riga = [*riga, round(x * 100)] if vicino and not p.a_capo else [round(x * 100)]
            for n in tante if 2 <= len(riga) <= 6 else ():
                giro = {0}
                for y in riga:
                    giro |= {g + k for g in giro for k in (y, y * n)}
                fuori |= giro
            esatti = {round(x * k) for q in p.percento for k in (100 - q, 100 + q, q, *((10_000 / (100 + q), 100 * q / (100 + q)) if iva else ()))}   # «viene 90,30 €», e la parola sconto non la dice
            if p.rate:
                tutte = round(x * p.rate * 100)
                esatti |= {tutte, *({tutte + round(prezzi[i - 1].euro * 100)} if vicino else ()), *({tutte + round(prezzi[i + 1].euro * 100)} if i + 1 < len(prezzi) and prezzi[i + 1].stacco < 160 else ())}
            fuori |= {y for c in esatti for y in (c, c // 100 * 100, round(c / 100) * 100)}
            if p.l_uno:   # e quante notti sono puo' dirlo la pagina
                fuori |= {round(x * n * 100) for n in coppie} | {round(x * a * b * 100) for a in p.durano for b in pochi}
            if p.a_misura:   # e «consumo 18 litri» puo' averlo scritto la pagina
                fuori |= {round(x * n * 100) for n in (*parti, *p.tante)}
            if vicino and insieme:
                fuori |= {round(100 * (x * a + prezzi[i - 1].euro * b)) for a in volte for b in volte}
                if i > 1:
                    fuori.add(round(100 * (x + prezzi[i - 1].euro + prezzi[i - 2].euro)))
    return fuori


def _per_o_diviso(v: float, prezzi: list[float], quanti) -> bool:
    """E' uno di quei prezzi (in ordine) per una di quelle quantita', o diviso."""
    for n in quanti:
        for meno, piu in (((v - 0.011) / n, (v + 0.011) / n), ((v - 0.0051) * n, (v + 0.0051) * n)):
            if (i := bisect.bisect_right(prezzi, meno)) < len(prezzi) and prezzi[i] < piu:
                return True
    return False


def _delle_cose_dette(v: float, pezzo: str, attorno: list[tuple[list[_Letto], list[float]]], quanti: set[int]) -> bool:
    """«Margherita e birra media: 11 €»: i prezzi, sparsi in un menu' lungo, delle cose che nomina proprio li' (30/12/2026)."""
    radici, gruppi = [re.escape(p[:max(4, len(p) - 1)]) for p in dict.fromkeys(re.findall(r"[^\W\d_]{4,}", _liscio(pezzo)))][-8:], {}
    if len(radici) < 2:
        return False
    una = re.compile(r"\b(?:" + "|".join(radici) + ")")
    for p in (p for prezzi, _precisi in attorno for p in prezzi):
        if dette := frozenset(una.findall(p.nome)):
            gruppi.setdefault(dette, set()).add(round(p.euro * 100))
    insieme, volte = {0}, (1, *sorted(n for n in quanti if n <= 20)[:2])
    for soldi in list(gruppi.values())[:5]:
        insieme |= {p + c * n for p in insieme for c in sorted(soldi)[:4] for n in volte} if len(insieme) < 5000 else set()
    return round(v * 100) in insieme


def _frase(testo: str, m: re.Match) -> tuple[int, int]:
    """La riga o la frase dove sta quel prezzo. «9.50 €» e «ca. 9 €» non la spezzano."""
    da = max(testo.rfind("\n", 0, m.start()) + 1, max((x.end() for x in re.finditer(r"[^\W\d_]{3}[.!?;] ", testo[max(0, m.start() - 400):m.start()])), default=0) + max(0, m.start() - 400) if m.start() else 0)
    dopo = re.search(r"\n|[.!?;](?= |$)", testo[m.end():])
    return da, m.end() + (dopo.start() if dopo else len(testo))


def _in_testa(testo: str, da: int) -> str:
    """Di una riga di tabella, l'intestazione: «| Voce | Prezzo indicativo |»."""
    if not testo[da:da + 3].lstrip().startswith("|"):
        return ""
    righe = testo[:da].split("\n")[:-1]
    prima = list(itertools.takewhile(lambda r: r.lstrip().startswith("|"), reversed(righe)))
    return prima[-1] if prima else ""


def _un_altra_valuta(testo: str, m: re.Match, fonti: list[str]) -> bool:
    """«$112» nella pagina e «circa 103 €» nella risposta: l'ha convertito."""
    sua = next((k for k, r in _VALUTE.items() if r.search(m[0])), "")
    return bool(sua) and not any(_VALUTE[sua].search(t) for t in fonti) and any(r.search(t) for k, r in _VALUTE.items() if k != sua for t in fonti)


_VIRGOLA_O_PUNTO = str.maketrans(",.", ".,")
_RISULTATO = re.compile(r"(?m)= ?(\d{1,9}\.\d{3,15})\s{0,3}$")


def inventati(stato: dict, risposta, senza_niente: bool = False, a_occhio: bool = False) -> list[str]:
    """I prezzi, com'e' scritto nella risposta, che non vengono da niente. [] = vanno bene, o qui non si puo' dire. senza_niente: anche se non ha ancora letto niente (mai_cercato._a_mente). a_occhio: anche quelli detti col «circa» (cerco_ancora.py)."""
    if not isinstance(risposta, str) or not (senza_niente or stato.get("letto_web") or stato.get("letti_pc") or stato.get("a_mente")) or any(stato.get(k) for k in ("documenti_letti", "con_allegati", "con_foto", "vocale")) or stato.get("modo") == "piano":
        return []
    testo = _unite(re.sub(r"```.*?```", lambda m: " " * len(m[0]), risposta[:16_000], flags=re.S))
    chiesto = _liscio(f"{estranei.chiesto(stato)}\n{estranei.intera(stato)}")
    if not (detti := _detti(testo) + [(m, v) for m in _in_tabella(testo) if (v := _valore(m[1])) is not None and v >= 1]) or _LI_FA_JACK.search(chiesto) or not a_occhio and _TUTTI_A_OCCHIO.search(_liscio(testo)) or not mai_cercato._dal_web(stato, mai_cercato._richieste(stato), mai_cercato._da_comprare):
        return []
    fonti = _davanti(stato)
    if sum(map(len, fonti)) > QUANTO_SI_GUARDA:
        return []
    fonti = [_NON_PREZZI.sub(lambda m: " " * len(m[0]), _MILLE_FISSO.sub(".", t)) for t in fonti]
    numeri = {n for t in fonti for n in set(_UN_NUMERO.findall(t))} | {n for t in fonti for m in _MILLE_SPAZIO.finditer(t) for n in _UN_NUMERO.findall(_unite(t[m.start():m.end() + 8]))[:1]}
    letto = {v: _c_e(v, numeri, fonti) for v in {v for _m, v in detti}}
    for m, v in detti:   # «1,911 €/l», e nella pagina «sulle autostrade è 1,911»: tre decimali, e senza «€» risultava inventato. Lo stesso per il risultato della calcolatrice, «64.2096» (30/12/2026)
        if not letto[v] and (re.fullmatch(r"\d{1,2}[.,]\d{3}", scritto := m[1] or m[2] or "") and {scritto, scritto.translate(_VIRGOLA_O_PUNTO)} & numeri or any(abs(v - float(n)) < 0.0051 for t in fonti for n in _RISULTATO.findall(t)[:20])):
            letto[v] = True
    # «Ho 8000 euro e un prestito di 7500, lo chiudo?», «chiudine una parte, 4.000 €»: e' una proposta sui suoi soldi, non un prezzo (31/12/2026).
    suoi = [v for _m, v in _detti(chiesto, intero=True)] if _I_SUOI_SOLDI.search(chiesto) else []
    mai = [(m, v) for m, v in detti if not letto[v] and not (suoi and v % 50 == 0 and v <= max(suoi))]
    if not mai:
        return []
    attorno = [_attorno(t) for t in dict.fromkeys(fonti)]
    if not a_occhio and mai_cercato._VA_BENE_A_OCCHIO.search(chiesto) and {p.euro for prezzi, _precisi in attorno for p in prezzi} <= _quanti(chiesto) | {v for _m, v in _detti(estranei.intera(stato))}:   # «consigliami un telefono sotto i 300 euro, a occhio», e di prezzi letti non ce n'e'
        return []
    pagine, tondi, sue, sue_parti = sorted({p.euro for prezzi, _precisi in attorno for p in prezzi})[:600], _tondi(fonti), _quanti(chiesto) | _tante(chiesto), _parti(chiesto)
    letti = list(dict.fromkeys([*(v for _m, v in detti if letto[v]), *(v for _m, v in _detti(estranei.intera(stato)))]))   # «ho 100 euro»: «ti restano 36 €»
    prima = {n for n in _quanti(_liscio(" ".join(str(x)[:1500] for chi, x in stato.get("detti_prima") or () if chi == "user"))) if n <= 60}   # «siamo in sei», detto prima
    cambi = {c for t in fonti for m in itertools.islice(_CAMBIO.finditer(t), 20) if (c := _valore(m[1], intero=True))}
    resta, gia, conti = [], set(), {}
    for m, v in mai:
        da, fine = _frase(testo, m)
        if (v, da) in gia or v in pagine or v in tondi:
            continue
        gia.add((v, da))
        frase = _liscio(testo[da:fine])
        if not a_occhio and _A_OCCHIO.search(_liscio(testo[max(da, m.start() - 70):min(fine, m.end() + 24)])) or not a_occhio and _A_OCCHIO.search(_liscio(_in_testa(testo, da))) or _UN_LIMITE.search(_liscio(testo[da:m.start()])) or re.match(r"\s?(?:€\s?)?\+(?!\s?\d)", testo[m.end():m.end() + 4]) or _un_altra_valuta(testo, m, fonti):
            continue
        if any(_valore(c["risultato"]) == v for c in conti_giusti._UGUALE.finditer(testo[da:fine + 1])) or somme._torna_a_parole(testo, m, m[1] or m[2], fonti):
            letti.append(v)
            continue
        if cambi and any(abs(v * c - n) < 0.006 * max(1, c) or abs(v - n * c) < 0.006 * max(1, c) for n in {conti_giusti.numero(x) for x in conti_giusti._NUMERO.findall(f"{chiesto} {frase}")[:40]} for c in cambi if n >= 1 and n != v):
            letti.append(v)
            continue
        resta.append((m, v, da, fine, frase, sue | _quanti(testo[da:m.start()] + " " + testo[m.end():fine]) | _tante(testo[da:fine]), _per_quanto(frase, chiesto)))

    def torna(m, v, da, fine, frase, quanti, a_naso) -> bool:
        if "|" in testo[da:fine] and "%" in (testata := _in_testa(testo, da)) and any(abs(v - b * float(p.replace(",", ".")) / 100) < 1 for b in letti for p in re.findall(r"(?<![\d.,])(\d{1,2}(?:[.,]\d{1,2})?) ?%", testata)[:6]):   # «Imposta 15%» sta sopra la colonna (30/12/2026)
            return True
        if _da_un_conto(v, letti, quanti, frase, a_naso) or _tutti_insieme(v, [x for n, x in detti if n is not m and da <= n.start() < fine and x in letti], quanti | a_naso, frase):
            return True
        poche = sorted(n for n in quanti if n <= 60)[:6]
        coppie, parti, doppi = {a * b for a, b in itertools.combinations(poche, 2)}, _parti(testo[da:fine]) | sue_parti, {n * 2 for n in poche} if _ANDATA_E_RITORNO.search(f"{frase} {chiesto}") else set()   # in tre, andata e ritorno: sei biglietti
        insieme, quanti = bool(_INSIEME.search(frase) or _COL_RESTO.search(frase) or _DUE_COSE.search(_liscio(testo[da:m.start()]))), quanti | a_naso | doppi
        if _per_o_diviso(v, pagine, [n for n in quanti if n <= 366]):   # «in due sono 54 €», e il prezzo a testa la risposta non lo dice
            return True
        if _A_TESTA.search(frase):
            if "vicini" not in conti:
                conti["vicini"] = {round(100 * x) for prezzi, _precisi in attorno for p in prezzi for n in p.vicini for x in (p.euro * n, p.euro / n)}
            if round(v * 100) in conti["vicini"] or prima and (_per_o_diviso(v, pagine, prima) or _per_o_diviso(v, sorted(letti), prima)):
                return True
        if _DIFFERENZA.search(frase) and len(pagine) <= 12 and any(abs(v - abs(a - b)) < 0.011 for a in letti for b in pagine):   # «7,50 € in meno dell'Aurora», e il prezzo dell'Aurora non lo ridice
            return True
        chiave = (frozenset(quanti), frozenset(coppie), frozenset(parti), insieme, bool(_CON_L_IVA.search(frase)), any(r.search(frase) for r, _v in _VOLTE_A_PAROLE))
        if chiave not in conti:
            conti[chiave] = _conti_dalle_pagine(attorno, quanti, frase, insieme, coppie, parti)
        return round(v * 100) in conti[chiave] or insieme and _delle_cose_dette(v, testo[da:m.start()], attorno, quanti - a_naso) or _COL_RESTO.search(frase) and len(pagine) <= 12 and any(abs(v - a - b) < 0.011 for a in letti for b in pagine)
    # Un conto si appoggia a un altro: «588 € in un anno», e poi «risparmi 189 €» (30/12/2026).
    while resta and (tornano := [x for x in resta[:60] if torna(*x)]):
        letti += [x[1] for x in tornano if x[1] not in letti]
        resta = [x for x in resta if x not in tornano]
    return list(dict.fromkeys(" ".join(x[0][0].split()) for x in resta if x[1] not in letti))   # «33,6 × 1,911 = 64,21 €», e sotto «Risultato: 64,21 €»


def _quelli_letti(stato: dict) -> str:
    righe = [" ".join(r.split())[:150] for t in _davanti({"messages": [m for m in stato.get("messages") or () if isinstance(m, dict) and m.get("role") == "tool"], "letti_pc": (stato.get("letti_pc") or [])[-4:]})[:8] for r in t.split("\n")[:900] if _detti(r[:400])]
    return "; ".join(f"«{re.sub(r'[«»]', '', r)}»" for r in list(dict.fromkeys(righe))[:5])


# Chi le dice i prezzi li vuole, o cerca una cosa che si paga: allora servono quelli veri. «Ristoranti di pesce a Lecce, sono con la mia ragazza» no.
_LI_CHIEDE = re.compile(r"\b(?:quant[oi]|prezz\w{1,3}|cost[aoi]\w{0,3}|spend\w{1,4}|spes[ae]|economic\w{1,2}|convenient\w|budget|euro|sotto (?:i|gli)|massimo|tariff\w{1,2}|cheap\w{0,3}|price[sd]?|how much|offert[ae]|scont\w{1,2}|compr\w{1,4}|acquist\w{1,4}|regal\w{1,3}|usat[oaie]|affitt\w{1,3}|"
                        r"hotels?|albergh?[oi]|b ?& ?b|bigliett[oi]|vol[oi]|tren[oi]|traghett[oi]|aere[io]|noleggi\w{0,3}|vacanz[ae]|preventiv[oi]|abbonament[oi]|cors[oi]|paga\w{0,4}|vale|valgono|tass[ae]|iva|poco|caro|cari|soldi|gratis)\b|[€$]", _I)
_FRA_PARENTESI = re.compile(r"\s?\((?:€{1,4}\s?[,–-]?\s?)?(?:circa |da |a partire da |in media |sui |sugli |intorno ai )?(?:€\s?)?\d[\d.,\s€–-]*(?:€|euro)?(?:,?\s?(?:a testa|a persona|a coppia|bevande escluse|vino escluso))*\)", _I)
_IN_CODA = re.compile(r"(?:\s[–—-]|,|:)\s(?:prezzo |costo |spesa |fascia )?(?:circa |da |sui |sugli |in media )?(?:€\s?)?\d[\d.,\s€–-]*(?:€|euro)?(?:\s(?:a testa|a persona|a coppia))?(?=[.\s]*$)", _I | re.M)
_TESTATA = re.compile(r"\b(?:prezz|cost|fascia|spesa|budget|price|tariff)|€", _I)


def _senza(testo: str, fuori: list[str]) -> str:
    """La risposta senza quei prezzi: la colonna della tabella, quelli fra parentesi, quelli in fondo alla riga. Dove stanno dentro a una frase restano."""
    dentro = lambda t: any(x in " ".join(t.split()) for x in fuori)  # noqa: E731
    righe, nuove, i = testo.split("\n"), [], 0
    while i < len(righe):
        j = i
        while j < len(righe) and righe[j].strip().startswith("|") and righe[j].strip().endswith("|"):
            j += 1
        if j - i > 2:
            celle = [[c.strip() for c in r.strip()[1:-1].split("|")] for r in righe[i:j]]
            quante = len(celle[0])
            via = {c for c in range(1, quante) if _TESTATA.search(celle[0][c]) and any(len(r) == quante and dentro(r[c]) for r in celle[2:])}
            nuove += [f"| {' | '.join(c for n, c in enumerate(r) if n not in via)} |" if len(r) == quante else righe[i + k] for k, r in enumerate(celle)] if via and quante - len(via) > 1 else righe[i:j]
            i = j
            continue
        nuove.append(_IN_CODA.sub(lambda m: "" if dentro(m[0]) else m[0], _FRA_PARENTESI.sub(lambda m: "" if dentro(m[0]) else m[0], righe[i])) if dentro(righe[i]) else righe[i])
        i += 1
    return "\n".join(nuove)


# «Mi fai un listino per il mio bar?», «una tabella d'esempio»: li' i prezzi li mette l'AI apposta.
_LI_VUOLE_FINTI = re.compile(r"\b(?:listin\w|men[uù]|tabell\w|esempi\w?|modell[oi] di|excel|fogli[oa]?|fattur\w|invent\w{1,4}|scriv\w{1,5}|csv|problem[ai]|eserciz\w{1,2}|volantin\w|cartell\w{1,3})\b", _I)
_TITOLO_COI_PREZZI = re.compile(r"(?m)^(#{1,4} [^\n(]{1,80}?) ?\([^()\n]{0,60}prezz[^()\n]{0,40}\)[ \t]*$", _I)


def _colonna_a_memoria(stato: dict, risposta: str) -> str:
    """«Secondo schermo», senza aver cercato niente: una tabella di monitor col prezzo di ognuno, messo a memoria (2/1/2027). Se ne va la colonna, il resto resta."""
    if any(stato.get(k) for k in ("letto_web", "letti_pc", "a_mente", "documenti_letti", "con_allegati", "con_foto", "vocale")) or stato.get("modo") == "piano" or "|" not in risposta or "```" in risposta[:16_000]:
        return risposta
    chiesto = _liscio("\n".join(mai_cercato._richieste(stato)))
    if _LI_CHIEDE.search(chiesto) or _LI_VUOLE_FINTI.search(chiesto):
        return risposta
    davanti = " ".join(_davanti(stato))[:400_000]
    fuori = [x for m in _in_tabella(risposta[:16_000]) if (x := " ".join(m[0].split())) and not any(n in davanti for n in _UN_NUMERO.findall(x))]
    nuova = _senza(risposta, list(dict.fromkeys([*fuori, *(" ".join(m[0].split()) for m, _v in _detti(risposta[:16_000]) if not any(n in davanti for n in _UN_NUMERO.findall(m[0])))]))[:80]) if "|" in risposta else risposta
    return _TITOLO_COI_PREZZI.sub(r"\1", nuova) if nuova != risposta else risposta


def non_chiesti(stato: dict, risposta):
    """«Ristoranti di pesce a Lecce»: i nomi erano giusti, e i prezzi li aveva messi a memoria, e nessuno li aveva chiesti. Rimandata indietro, la risposta tornava dopo altre sette ricerche con scritto «prezzo non trovato» in ogni riga
    (31/12/2026, con un'AI vera, 51 secondi). Si tolgono, e il resto e' quello. Se non vengono via tutti, decide il controllo di sotto."""
    if not isinstance(risposta, str) or "€" not in risposta and "euro" not in risposta:
        return risposta
    risposta = _colonna_a_memoria(stato, risposta)
    if not (fuori := inventati(stato, risposta)) or _LI_CHIEDE.search(_liscio("\n".join(mai_cercato._richieste(stato)))):
        return risposta
    nuova = _senza(risposta, fuori)
    return nuova if nuova != risposta and not inventati(stato, nuova) else risposta


def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per rifarla coi prezzi veri, "" se va bene cosi'."""
    if stato.get("prezzi_rimandati", 0) >= VOLTE or stato.get("schermo_fermato") or not (fuori := inventati(stato, risposta)):
        return ""
    stato["prezzi_rimandati"] = stato.get("prezzi_rimandati", 0) + 1
    if fai := lo_fa_jack.leggila(stato, f"i prezzi {', '.join(f'«{x}»' for x in fuori[:8])}"):   # la pagina e' li' davanti, e non l'ha letta
        return f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono prezzi che non hai letto: {', '.join(f'«{x}»' for x in fuori[:8])}. La pagina che hai davanti non l'hai letta tutta: leggila adesso, {fai}. Poi ridai la risposta coi prezzi scritti li'."
    letti = _quelli_letti(stato)
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono prezzi che non stanno scritti in niente di quello che hai letto: {', '.join(f'«{x}»' for x in fuori[:8])}. Un prezzo inventato fa sbagliare i conti a chi compra: non si scrive mai. "
            + (f"I prezzi che hai letto stanno qui: {letti}. " if letti else "") + "Ridai la risposta per intero coi prezzi che leggi davvero, ognuno accanto alla sua cosa; se ti serve, apri la pagina giusta o cerca ancora. Dove il prezzo non c'e' scritto dillo, e non metterne uno a memoria.")


NOTA = "Attenzione: questi prezzi non li ho letti in nessuna pagina: {}. Controllali prima di fidarti."


def dillo(stato: dict, risposta):
    """L'ultima difesa: se il prezzo inventato e' ancora li', l'utente lo sa."""
    if not (fuori := inventati(stato, risposta)):
        return risposta
    from . import come_lo_voleva   # solo qui
    return come_lo_voleva.sopra_la_domanda(risposta, NOTA.format(", ".join(f"«{x}»" for x in fuori[:5])))
