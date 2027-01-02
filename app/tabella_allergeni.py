"""«Mi fai il cartello degli allergeni da appendere in rosticceria? Le ricette sono nel Word, le schede dei prodotti comprati nei PDF» (2/1/2027).

Provando Jack con un'AI vera: ha dimenticato il sedano nel brodo e le tracce scritte in una scheda, e ha inventato gli allergeni di un prodotto di cui la scheda non c'era. Su quel cartello ci fa conto chi e' allergico:
le parole le confronta il programma, ingrediente per ingrediente.
- vuole():     chiede la tabella (il cartello, l'elenco, il foglio) degli allergeni dei piatti;
- piatti():    dal ricettario, ogni piatto coi suoi ingredienti, e quali sono comprati gia' pronti (l'asterisco, o il segno spiegato nel testo);
- scheda():    dalla scheda di un produttore, che cosa contiene e di che cosa ci possono essere tracce. «Senza glutine» e «non contiene latte» non contano;
- conta():     le due cose insieme. X = c'e', T = solo tracce. Di un prodotto senza scheda non si indovina niente: si dice che manca. Un piatto fatto con un altro piatto (il ragu' nelle lasagne) prende anche i suoi;
- nota():      il conto gia' fatto, sotto ai documenti letti;
- sbagliata(): la tabella che sta per consegnare, casella per casella.
Le parole degli ingredienti sono quelle di allergia.py; qui ci sono solo quelle in piu'. Dichiarare assente un allergene che c'e' e' l'errore piu' grave: quello che non si sa va nei dubbi,
e un ingrediente che nessun elenco conosce si dice («non_riconosciuti»). Solo regole, sta sul server."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

from . import allergia
from .quale_riga import liscio

_I = re.IGNORECASE
ALLERGENI = ("Glutine", "Crostacei", "Uova", "Pesce", "Arachidi", "Soia", "Latte", "Frutta a guscio", "Sedano", "Senape", "Sesamo", "Solfiti", "Lupini", "Molluschi")   # l'ordine del Regolamento UE 1169/2011
MASSIMO_PIATTI, MASSIMO_CASELLE = 120, 30
_GRUPPO = {"Glutine": "glutine", "Crostacei": "crostacei", "Uova": "uova", "Pesce": "pesce", "Arachidi": "arachidi", "Soia": "soia", "Latte": "latte", "Frutta a guscio": "frutta secca", "Sedano": "sedano", "Senape": "senape", "Sesamo": "sesamo", "Molluschi": "molluschi"}

# quelle che in allergia.py mancano, o che li' sono solo un dubbio: la salsa di soia ha il grano, e chi impana usa il pane
_CERTE = {
    "Glutine": r"glutine|salsa di soia|shoyu|avena|malto d['’]? ?orzo|impanat\w+|(?:im)?panatur\w(?! di (?:mais|riso|mandorl|noc|pistacch))|panat[oaie]|pastella|calamarat\w|lumaconi|panettone|pandoro|sfogliatell[ae]|panzerott[oi]|calzon[ei]",
    "Crostacei": r"mo?l?eche|krill|chele|pannocchie di mare",
    "Uova": r"pan di spagna|ovoprodott\w|lisozima",
    "Pesce": r"lompo|storione|rombo|rombi|scorfan[oi]|lampug[ah]e?|lucci[oi]?|lucioperca|lavarell[oi]|coregon[ei]|salmerin[oi]|ombrin[ae]|alalunga|tonnett[oi]|sardella|rosamarina|gianchetti|aguglie|cicerelli|latterini|eglefino|limanda|molva|verdesca|gattuccio|garum|dashi|katsuobushi|ali di razza",
    "Latte": r"pesto|latticin[oi]|caseinat\w|lattoalbumin\w|siero del latte|cioccolato bianco|(?<!carne di )(?<!bresaola di )(?<!salame di )bufala|parmigiana|tom[ae]|tomin[oi]|raschera|bitto|castelmagno|fontal|fonduta|dolcelatte|zola|chantilly|pannacotta",
    "Frutta a guscio": r"pesto|frutta (?:con|in) (?:il )?guscio",
    "Soia": r"soja", "Arachidi": r"", "Sedano": r"mirepoix", "Senape": r"", "Sesamo": r"",
    "Solfiti": r"solfit[oi]|anidride solforosa|(?:di)?ossido di zolfo|(?:meta)?bisolfit\w|metabisolfit\w|e ?22[0-8]",
    "Lupini": r"lupin[oi]",
    "Molluschi": r"cap+asant[ae]|seppiett[ae]|totanett[oi]|piovr[ae]|arsell[ae]|canestrelli di mare|murici|garusoli|bovoletti|patelle|chiocciol[ae]|escargots?|tartufi di mare|datteri di mare|abalone",
}
_FORSE = {
    "Glutine": r"olive (?:all')?ascolan[ae]|mozzarell\w in carrozza|croccante|nachos|briciole|kebab|brodo|crema pasticc?i?era|surimi|miso|teriyaki|ketchup|lecca lecca|sciroppo di glucosio", "Pesce": r"salsa (?:verde|tonnata)|insalata russa", "Uova": r"olive (?:all')?ascolan[ae]|mozzarell\w in carrozza|panettone|pandoro|sfogliatell[ae]|cannol[oi]|salsa (?:verde|tonnata|rosa|cocktail)|pastella|tempura|purè|(?:im)?panatur\w", "Latte": r"puré|purea|olive (?:all')?ascolan[ae]|panettone|pandoro|sfogliatell[ae]|cannol[oi]|crocchett[ae]|kebab",
    "Soia": r"lecitin[ae]|proteine vegetali|(?:panna|burro|formaggio|mozzarella|maionese|(?:ham)?burger|latte|bevanda|polpett[ae]) (?:vegetal[ei]|vegan[aoie])", "Sedano": r"odori|verdure miste|misto (?:di )?verdure|giardiniera|ketchup|insaporitore", "Senape": r"giardiniera|insaporitore|salsa (?:rosa|cocktail|barbecue|bbq)", "Sesamo": r"semi misti|mix di semi|ai cereali|multicereali|ai semi",
    "Solfiti": r"vin[oi]|vin ?santo|prosecco|spumante|champagne|marsala|sherry|madeira|vermou?th?|sidro|sangria|aceto|aceti|balsamico|uv(?:a|etta|ette) (?:passa|passe|sultanina|secca)|uvetta|sultanina|zibibbo|(?:albicocch?e|prugne|fichi|datteri|mele|pere|ananas|frutta|cocco) (?:secch[ei]|secca|disidratat\w|essiccat\w)|frutta candita|canditi|sottaceti|giardiniera|crauti|mostarda",
}
# qui la parola c'e' e l'allergene no
_NON_LO_E = {
    "Glutine": r"\blievito (?:secco |fresco |naturale )?di birra\b|\bfarin[ae] (?:gialla|bramata|fioretto|(?:per|da|di) polenta)\b|\bfarin[ae] di (?:semi (?:di )?(?:carrub\w|guar|lino|zucca|girasole|chia|senape)|senape|pisello|fav[ae]|canapa|chia|lino|banan\w|cicerchi[ae]|roveja|vinaccioli|psillio|semi)\b|\bpasta (?:di|d['’]) ?(?:pistacch\w|nocciol\w|cacao|caff[eè]|peperon\w|aglio|datteri|miso|olive|vaniglia|wasabi)\b|\bsalsa di soia senza glutine\b",
    "Frutta a guscio": r"\bpesc(?:a|he) ?noc[ei]\b", "Molluschi": r"\bcalamarat\w\b|\b(?:pasta|formato) lumach\w\b",
}
# dubbi che servono a chi ha un allergico in casa, e qui no: i pinoli non sono fra i 14, e dell'olio di semi si parla solo se e' di arachidi
_DUBBIO_INUTILE = {"Frutta a guscio": r"pinoli|arachid\w+|noccioline|nuts?|pesto", "Arachidi": r"olio di semi|nuts?", "Glutine": r"lievito|amido di mais"}
_IL_LIEVITO_IN_POLVERE = re.compile(r"\blievito (?:per|in polvere|chimico|istantaneo|vanigliato)\b", _I)
# l'olio di soia raffinato e' esentato dal Regolamento, la «colla di pesce» oggi e' quasi sempre di maiale, il pangrattato di mais a volte ha anche il grano: si guarda l'etichetta
_DA_GUARDARE = (("Soia", re.compile(r"\bolio (?:di semi )?di soia\b", _I)), ("Pesce", re.compile(r"\b(?:colla|gelatina) di pesce\b", _I)), ("Glutine", re.compile(r"\b(?:pan ?grattato|pane grattugiato|grissini|crackers?) (?:di|al) (?:mais|riso)\b", _I)))
_UNA_NOCE = re.compile(r"\b(?:noc[ei]|nocciola|mandorla)\b", _I)   # «una noce di burro»: allergia.py la toglie tutta, ma il burro c'e'
_BURRO_NOCCIOLA = re.compile(r"\bburro nocciola\b", _I)   # il burro fuso scuro: burro, e niente nocciole
# roba gia' composta, che cosa c'e' dentro non si sa
_NON_SI_SA = re.compile(r"(?<!\w)(?:sals(?:a|e|ina|ine)(?! (?:(?:di |al |ai )?(?:pomodor\w+|soia|basilico|yogh?urt|ostriche)|tartara|olandese|bernese|aioli|worcester\w*|besciamella|tahin\w?))|dad[oi](?! di (?:prosciutt|pancett|speck|pan|manzo|pollo|tonno|salmone|zucc|patat|pomodor|verdur))|(?:brodo|insaporitore|dressing|marinat(?:a|ura)|spezie(?! fresche)|(?:mix|misto|miscela) (?!(?:di )?mare\b)(?:di |per )?\w+|"
                        r"preparat[oi](?: per)?|ripien[oi]|farcitura|farcia|glassa|topping|ketchup|fondo bruno|sugo pronto|crema spalmabile|aromi(?: naturali)?|condimento|estratto (?:di carne|per brodo)))(?!\w)", _I)
# quelli senza allergeni: servono solo a sapere se un ingrediente si conosce o no
_SICURI = re.compile(r"(?<!\w)(?:patat|pomodor|cipoll|carot|zucchin|melanzan|peperon|insalat|lattug|rucol|radicchi|cavol|broccol|spinac|biet|fagiol|pisell|cec[ei]\b|lenticch|fav[ae]\b|fung|porcin|champignon|tartuf|asparag|carciof|finocch|cetriol|zucc[ah]|zuccher|mais\b|ris[oi]\b|risott|polent|quinoa|aglio|gran[oa] sarac|prezzemol|basilic|origano|rosmarin|salvia|timo\b|alloro|ment[au]|maggioran|pep[ei]\b|sal[ei]\b|"
                     r"oli[oi]\b|oliv[ae]\b|capper|limon|aranc|mandarin|mel[ae]\b|per[ae]\b|pesc(?:a|he)\b|fragol|banan|mirtill|lampon|cilieg|uva\b|pinoli|castagn|marron|cocco|acqua|ghiaccio|manzo|vitell|maial|suin|bovin|poll[oi]\b|tacchin|agnell|abbacchi|conigli|anatr|gallin|carn[ei]|macinat|hamburger|arrost|porchett|pancett|guancial|prosciutt|bresaol|speck|lard[oi]\b|strutto|salam|salsicc|nduja|cotic|costin|stinco|feg?at|tripp|"
                     r"fecol|maizena|amid|lievit|bicarbonat|vanigli|vanillin|cannell|chiod|garofan|noc[ei] moscat|zafferan|curcum|curry|paprik|zenzer|miele|caff|cacao|t[eè]\b|aneto|erb[ae]|scalogn|porr[oi]\b|verz|cicori|friariell|cim[ae] di rap|scarol|indivi|barbabietol|rap[ae]\b|ravanell|avocad|mango|kiwi|melon|anguri|fich|prugn|albicocc|datter|ananas|verdur|ortagg|misticanz|odori|passat|pelat|"
                     r"concentrat|gelatin|agar|ginepr|semi di (?:girasol|zucc|lino|finocch|cumin|papaver|chia)|cumin|coriandol|cardamom|liquirizi|sciropp|margarin|melass|marmellat|confettur|rum\b|brandy|cognac|whisky|grappa|liquor|alchermes|guacamol|tabasco|colorant|gomma|cotechin|zampon|lampredott|colla di pesce|farina (?:di|gialla)|latte di)", _I)


def _modo(*pp) -> re.Pattern:
    return re.compile(rf"(?<!\w)(?:{'|'.join(filter(None, pp)) or '(?!)'})(?!\w)", _I)


def _modelli() -> dict:
    fuori = {}
    for a in ALLERGENI:
        g = _GRUPPO.get(a, "")
        certe, forse = allergia._GRUPPI[g][1:] if g else ("", "")
        certe, forse = "|".join(filter(None, (certe, _CERTE.get(a)))), "|".join(filter(None, (forse, _FORSE.get(a))))
        vegane = rf"(?<!\w)(?:{certe}){allergia._VEGANA}" if g in allergia._VEGANE else ""
        fuori[a] = (g, _modo(certe), _modo(forse), _modo(certe, forse), re.compile("|".join(filter(None, (_NON_LO_E.get(a), allergia._NON_PER.get(g), vegane))) or "(?!)", _I), re.compile(_DUBBIO_INUTILE.get(a) or "(?!)", _I))
    return fuori


_MODELLI = _modelli()


def _dritto(t) -> str:
    """Accenti composti, apostrofi dritti, spazi semplici: nei PDF «è» sono spesso due caratteri."""
    return unicodedata.normalize("NFC", str(t or "")).replace("’", "'").replace("‘", "'").replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n")


def _dentro(t: str, etichetta: bool) -> tuple[dict, dict]:
    certi, forse, t = {}, {}, _BURRO_NOCCIOLA.sub("burro", t)
    if not etichetta:
        for a, modello in _DA_GUARDARE:
            if m := modello.search(t):
                forse[a] = m[0]
                t = t[:m.start()] + " · " + t[m.end():]
    for a, (g, certe, dubbie, tutte, non_e, inutile) in _MODELLI.items():
        if not tutte.search(t):
            continue
        qui, guarda, _ = allergia._esente(g, non_e.sub(" · ", t), tutte)
        qui, code = allergia._pulita(qui if a == "Frutta a guscio" else _UNA_NOCE.sub("un pezzo", qui))
        if m := certe.search(qui):
            certi[a] = allergia._parola(m)
            forse.pop(a, None)
        elif m := next((x for x in dubbie.finditer(qui) if not inutile.fullmatch(x[0]) or a == "Glutine" and _IL_LIEVITO_IN_POLVERE.search(t)), None) or tutte.search(guarda) or next((x for _p, coda in code if (x := certe.search(coda))), None):
            forse.setdefault(a, allergia._parola(m))
    return certi, forse


@lru_cache(maxsize=8192)
def _di(cosa: str) -> tuple[dict, dict, dict]:
    """Di un ingrediente: quelli che ci sono, quelli in tracce («cioccolato (può contenere tracce di soia)»), quelli in dubbio, ognuno con la parola che lo dice."""
    t, tracce = " ".join(_dritto(cosa).split())[:400], {}
    if m := allergia._TRACCE.search(t):
        fine = t.find(")", m.end())
        coda, t = t[m.start():fine if fine > 0 else len(t)], t[:m.start()] + (t[fine:] if fine > 0 else "")
        tracce = {a: coda[:60] for a in _nominati(coda)}
    certi, forse = _dentro(t, False)
    if _NON_SI_SA.search(t):
        forse.update({a: t for a in ALLERGENI if a not in certi and a not in forse})
    return certi, {a: p for a, p in tracce.items() if a not in certi}, {a: p for a, p in forse.items() if a not in tracce}


def _noto(cosa: str) -> bool:
    """C'e' una parola che si conosce. Anche «pane senza glutine»: si sa che cos'e'."""
    return any(_di(cosa)) or bool(_SICURI.search(t := _dritto(cosa)[:400])) or any(m[3].search(t) for m in _MODELLI.values())


# ---------------------------------------------------------------- il ricettario
_QUANTO = r"(?:\d{1,5}(?:[.,/]\d{1,3})?(?:\s?[-–x]\s?\d{1,4})?|[½¼¾⅓⅔])"
_MISURA = (r"(?:kg|hg|gr|g|grammi|grammo|chil[oi]|ett[oi]|ml|cl|dl|lt|l|litr[oi]|cucchiai(?:o|ate|ata)?|cucchiain[oi]|tazz(?:a|e|ina|ine)|bicchier(?:e|i|ino|ini)|pizzic(?:o|hi)|spicchi?o?|fett(?:a|e|ina|ine)|fogli[ae]|foglioline|ramett[oi]|rametti|mazzett[oi]|ciuff(?:o|i|etto)|manciat[ae]|bustin[ae]|bust[ae]|confezion[ei]|pezz[oi]|pz|"
           r"scatol(?:a|e|etta|ette)|vasett[oi]|barattol[oi]|cost[ae]|gamb[oi]|goccia|gocce|filo|goccio|spruzzat[ae]|presa|rotol[oi]|panett[oi]|nod[oi]|porzion[ei])\b\.?")
_UNO = r"(?:un[oa]?|un'|due|tre|quattro|cinque|sei|sette|otto|dieci|mezz[oaie]|qualche|alcun[ie]|poc[oa]|circa)"
_PRIMA = re.compile(rf"(?:(?:circa|ca\.?|n\.)\s)?(?:{_QUANTO}\s?(?:{_MISURA})?|(?:{_MISURA})\s?{_QUANTO}(?!\w)|{_UNO}(?:\s|(?<='))(?:{_MISURA}))\s{{0,3}}(?:(?:di|del|dello|della)\s|d['’]\s?|dell['’]\s?)?", _I)
_UNO_SOLO = re.compile(r"(?:un[oa]?|due|tre|quattro|cinque|sei|mezz[oaie]|qualche|poc[oa])\s(?=[^\W\d_]{3})", _I)
_DOPO = re.compile(rf"[\s,:(\[–-]{{1,4}}(?:circa\s|ca\.?\s|n\.\s?)?(?!0{{1,2}}\b)(?:{_QUANTO}\s?(?:{_MISURA})?|(?:{_MISURA})\s?{_QUANTO})[\s)\]]{{0,3}}\Z", _I)
_QB = re.compile(r"[\s,:(–-]{0,4}\b(?:q\.?\s?b\b\.?|quanto basta|a piacere|a gusto)\)?", _I)
_COMPRATI = re.compile(r"\b(?:comprat|confezionat|acquistat|industrial|preconfezionat)[oaie]{1,2}\b(?! (?:\w{1,8} ){0,2}(?:mercato|pescheria|macell\w+|ortolan\w|contadin\w|fruttivendol\w))|\bgi[aà] pront[oaie]\b|\bdi marca\b|\bprodott[oi] finit[oi]\b|\b(?:del|dal) (?:produttore|fornitore)\b", _I)
_TRA_PARENTESI = re.compile(r"\s{0,3}[(\[]\s?(?:[^()\[\]]{0,30}\b)?(?:comprat|confezionat|acquistat|industrial|preconfezionat|pront|vedi scheda|con scheda|v\. ?scheda|scheda)[^()\[\]]{0,30}[)\]]", _I)
_NOSTRI = re.compile(r"\b(?:facciamo|prepariamo|produciamo|fatt[oaie] (?:da )?(?:noi|in casa)|nostr[oaie]|artigianal[ei]|di casa)\b", _I)
_SEGNO = r"\*{1,3}|[°#§†‡^~▲●◆★☆•]|\([A-Za-z]{1,3}\)|\[[A-Za-z]{1,3}\]"
_SPIEGA = re.compile(rf"\b(?:segnat|indicat|contrassegnat|marcat|evidenziat)\w{{1,2}} (?:con|da|dal|col|dalla|in) (?:il |la |un |una |l')?(?:simbolo |segno |lettera |sigla )?[«\"'(]?(?P<a>{_SEGNO})|^[\s«\"'(-]{{0,4}}(?P<b>{_SEGNO}|[A-Z]{{1,2}}(?=\s?=))[»\"')]?\s?[=:–-]?\s?(?:i |gli |= )?(?:sono )?(?:prodott|ingredient|comprat|confezion|acquist|articol|surgelat|congelat|gi[aà] pront|facoltativ|a piacere|fatt)", _I)
_PUNTO = re.compile(r"[-–—•·▪◦●○►➢✓‣]\s{0,4}")
_CHIAVE = re.compile(r"([^:|]{2,80}?)\s?:(?!\d)\s{0,4}(.*)\Z", re.S)
_FERMA = re.compile(r"(?:procediment\w|preparazione|esecuzione|svolgimento|come si (?:fa|prepara)|istruzioni|metodo|cottura|passaggi|modalita.{0,40})\Z")
_DA_SALTARE = re.compile(r"(?:temp[oi]\b.{0,40}|porzion\w.{0,20}|dosi\b.{0,40}|per \d+ (?:person\w|porzion\w)|not[ae]\b.{0,20}|prezz\w.{0,30}|costo.{0,30}|conservazione|legenda|temperatura.{0,20}|attrezzatur\w|servi\w+|presentazione|difficolta|categoria|avvertenz\w|attenzione|fonte|autore|autrice|data|aggiornat\w.{0,20}|vin[oi] consigliat\w|abbinament\w|variant\w|consigli\w?.{0,20}|calorie|resa|peso.{0,20}|valori nutrizionali|locale|ditta|indirizzo|telefono|tel|email|scheda|schede|cartella|file|"
                         r"foglio|pagina|ricettario|menu|colonne|righe|regole)\Z")
_IL_NOME = re.compile(r"(?:nome(?: del)?(?: piatto| della ricetta)?|piatto|ricetta|titolo|pietanza)(?: n?\.? ?\d{1,3})?\Z")
_UNA_PARTE = re.compile(r"(?:per (?:il |la |lo |l'|i |gli |le )?.{2,40}|(?:l'|il |la |lo )?(?:impasto|ripieno|farcitura|condimento|farcia|pastella|panatura|impanatura|decorazione|guarnizione|copertura|base|salsa|marinatura|marinata|crema|sugo|finitura))\Z")
_SEZIONE = re.compile(r"(?:(?:i |gli |le |nostri |nostre ){0,2}(?:antipast[oi]|prim[oi]|second[oi]|contorn[oi]|dolc[ei]|dessert|panin[oi]|pizze|focacce|insalate|fritti|stuzzichini|aperitiv[oi]|salse|preparazioni(?: di base)?|basi|bevande|zuppe|piatti (?:unici|freddi|caldi)|piadine|torte|gelati|colazion[ei])(?: (?:piatt[oi]|di (?:carne|pesce|terra|mare)|vegetarian[ie]|fredd[ie]|cald[ie])){0,2})\Z")
_VERBO = re.compile(r"(?:\d{1,2}[.)]\s?)?(?:far(?:e|la|lo|li|le)?|fate|lasciar\w*|lessar\w*|lessate|lavar\w*|lavate|tagliar\w*|tagliate|cuocer\w*|cuocete|cuoci|mescolar\w*|mescolate|unir\w*|unite|aggiunger\w*|aggiungete|condir\w*|condite|frigger\w*|friggete|infornar\w*|infornate|servir\w*|servite|mettere|metterl\w|mettete|scolar\w*|scolate|soffrigger\w*|rosolar\w*|impastar\w*|impastate|sbatter\w*|sbattete|preparar\w*|preparate|tritar\w*|tritate|"
                    r"versar\w*|versate|scaldar\w*|pulir\w*|pulite|sbucciar\w*|stender\w*|bollir\w*|portar\w*|coprir\w*|formar\w*|passar\w*|in una ciotola|in una padella|in una pentola|nel frattempo|a parte)\b|(?!bicchiere|polvere|paniere)[a-zà-ù]{3,13}(?:are|ere|ire|urre|arre|orre)\s", _I)
_IN_SCHEDA = re.compile(r"(?:non contiene|contiene|contengono|pu[oò]'? contenere|possono contenere)\b", _I)


def _chiave_piatto(nome) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", liscio(_dritto(nome))).split())


def _segni(testo: str) -> tuple[dict[str, bool], bool, str, bool]:
    """({segno: vuol dire comprato?}, e' al contrario («con l'asterisco quelli fatti da noi, gli altri sono comprati»), il testo senza le frasi che lo spiegano, l'asterisco e' spiegato?). In molti menu l'asterisco vuol dire «surgelato»: se lo dice, non e' comprato."""
    segni, contrario, righe = {}, False, []
    for riga in testo.split("\n"):
        if len(riga) > 3000 or not ("asterisc" in riga.lower() or _COMPRATI.search(riga) or _SPIEGA.search(riga)):
            righe.append(riga)
            continue
        resta = []
        for frase in re.split(r"(?<=[.;])\s+(?=[A-ZÀ-Ú(«*])|(?<=\))\s", riga):
            s = "**" if re.search(r"\b(?:due|doppio) asterisc", frase, _I) else "*" if "asterisc" in frase.lower() else (m["a"] or m["b"]) if (m := _SPIEGA.search(frase)) else ""
            if not s:
                resta.append(frase)
                continue
            parti = re.split(r"[,;:(]\s?|\s(?:mentre|invece|e gli altri|e quelli)\s", frase)
            sua = next((i for i, p in enumerate(parti) if s in p or "asterisc" in p.lower()), 0)
            suo = " ".join(parti[sua:sua + 2]) if not _COMPRATI.search(parti[sua]) and not _NOSTRI.search(parti[sua]) else parti[sua]
            senza = re.search(r"\b(?:senza|non hanno|privi d)\b[^,;]{0,20}asterisc", frase, _I)
            if _NOSTRI.search(suo) and not _COMPRATI.search(suo) or senza:
                segni[s], contrario = False, bool(_COMPRATI.search(frase)) and not (senza and _NOSTRI.search(suo))
                if senza and _NOSTRI.search(suo):   # «quelli senza asterisco li facciamo noi»
                    segni[s] = True
            else:
                segni[s] = bool(_COMPRATI.search(frase) or re.search(r"\b(?:prodott\w|schede?|etichett\w|marc[ah]e?|pront[oaie])\b", frase, _I)) and not (re.search(r"\b(?:surgelat|congelat|abbattut|facoltativ|a piacere|senza glutine|stagion)", frase, _I) and not _COMPRATI.search(frase))
        righe.append(" ".join(resta))
    spiegata = "*" in segni
    segni.setdefault("*", not segni.get("**"))
    return segni, contrario, "\n".join(righe), spiegata


def _a_voci(t: str) -> list[str]:
    """Gli ingredienti di una riga. Le virgole dentro alle parentesi e quelle dei numeri non dividono."""
    if allergia._TRACCE.match(t):   # «Può contenere tracce di noci, soia e latte»: e' una cosa sola
        return [t]
    for conta_parentesi in (True, False):
        voci, da, fondo = [], 0, 0
        for i, c in enumerate(t):
            if c in "([":
                fondo += conta_parentesi
            elif c in ")]":
                fondo = max(0, fondo - 1)
            elif fondo == 0 and (c in ";•\n" or c == "," and not (t[i - 1:i].isdigit() and t[i + 1:i + 2].isdigit()) or c in "/+" and t[i - 1:i] == " " == t[i + 1:i + 2]):
                voci.append(t[da:i])
                da = i + 1
        voci.append(t[da:])
        if not fondo:   # una parentesi mai chiusa si mangerebbe tutto il resto
            break
    voci = [v for v in (x.strip() for x in voci) if v]
    if len(voci) == 1 and t.count(" - ") > 1:
        voci = [v.strip() for v in t.split(" - ") if v.strip()]
    if voci and len(voci[-1]) < 200 and (len(voci) > 1 or not voci[0].endswith(("*", ")"))) and (m := re.fullmatch(r"([^()]{2,90}?) ed? ([^()]{2,90}(?:\([^()]{0,90}\)[^()]{0,5})?)", voci[-1])):
        voci[-1:] = [re.sub(r"^ed? ", "", m[1]), m[2]]
    return voci


def _voce(t: str, segni: dict[str, bool], contrario: bool) -> tuple[str, bool]:
    """Il nome senza quantita' ne' segni, e se e' comprato."""
    t, comprato, segnato = re.sub(r"^ed? ", "", " ".join(t.split())), False, False
    if m := re.search(r"\*{1,3}", t):
        segnato, comprato = True, segni.get(m[0], segni["*"])
        t = re.sub(r"\s{0,2}\*{1,3}\s{0,2}", " ", t).strip()
    for s, vuol_dire in segni.items():
        if s[0] != "*" and (t.endswith((" " + s, s) if not s.isalpha() else " " + s) or t.startswith(s) and not s.isalpha()):
            segnato, comprato = True, comprato or vuol_dire
            t = t.removeprefix(s).removesuffix(s).strip()
    if contrario:
        comprato = not segnato
    if m := _TRA_PARENTESI.search(t):
        t, comprato = _TRA_PARENTESI.sub(" ", t), comprato or not re.search(r"mercato|pescheria|macell|ortolan|contadin|fruttivendol", m[0], _I)   # «orata (comprata in pescheria)» non ha un'etichetta
    elif m := re.search(r"[\s,-]{1,3}(?:comprat|confezionat|acquistat|industrial|preconfezionat|gi[aà] pront)[oaie]{1,2}\Z", t, _I):
        t, comprato = t[:m.start()], True
    t = _QB.sub(" ", t).strip(" \t.,;:–—-•")
    for modello in (_PRIMA, _UNO_SOLO):
        if (m := modello.match(t)) and re.search(r"[^\W\d_]{2}", t[m.end():]):
            t = t[m.end():]
            break
    if (m := _DOPO.search(t[-60:])) and re.search(r"[^\W\d_]{2}", t[:len(t) - len(m[0])]):
        t = t[:len(t) - len(m[0])]
    t = " ".join(t.split()).strip(" .,;:–—-")
    return (t[:200] if re.search(r"[^\W\d_]{2}", t) and not re.fullmatch(rf"(?:{_QUANTO}\s?)?(?:{_MISURA})", t, _I) else ""), comprato


def _titolo(t: str) -> str:
    t = re.sub(r"^(?:#{1,6}\s?|\d{1,3}\s?[.)°]\s{0,3}|[-–—•·▪◦●○►]\s{0,3})", "", " ".join(t.split()).replace("**", "").strip())
    t = re.sub(r"^(?:ricetta|piatto)\s?(?:n[.°]?\s?)?\d{0,3}\s?[:.–-]\s?", "", t, flags=_I)
    t = re.sub(r"\s{0,3}[(–-]?\s?(?:(?:€|euro)\s?\d{1,3}(?:[.,]\d{1,2})?|\d{1,3}(?:[.,]\d{1,2})?\s?(?:€|euro))\)?\Z", "", t, flags=_I)
    t = re.sub(r"\s{0,3}[(,–-]?\s?(?:per|x)\s\d{1,3}\s(?:person\w|porzion\w|pezzi)\)?\Z", "", t, flags=_I)
    return t.strip(" *:;.,–—-")[:120]


def _che_riga(t: str) -> str:
    """Di che tipo e' una riga del ricettario."""
    piano = liscio(t).strip(" :.*#")
    if re.match(r"ingredient[ie]?(?: ?\([^()]{0,30}\)?| (?:per|x) [^:,]{1,30}| principali| necessari)?\Z", piano):
        return "ingredienti"
    if " | " in t:
        return "tabella"
    if _SEZIONE.match(piano):
        return "sezione"
    if t.startswith("#") or re.fullmatch(r"\*\*[^*]{2,90}\*\*:?", t):
        return "titolone"
    if _FERMA.match(piano) and len(t) < 50:
        return "ferma"
    if (m := _CHIAVE.match(t)) and not re.search(r"\d\Z", m[1][-1:]) or t.endswith(":") and len(t) < 90:
        return "chiave"
    if _DA_SALTARE.match(piano) or re.fullmatch(r"(?:dosi )?(?:per|x) \d{1,3} (?:person\w|porzion\w|pezzi)", piano):
        return "salta"
    if _VERBO.match(t):
        return "prosa"
    if re.match(rf"(?:{_MISURA}\s?)?{_QUANTO}(?!\s?[.)])", t, _I) or _DOPO.search(t[-60:]) and not re.search(r"\b(?:19|20)\d\d\Z|€", t) or _QB.search(t):
        return "quantita"
    if "," in re.sub(r"\([^()]{0,200}\)", "", t[:2000]):
        return "elenco"
    lettera = next((c for c in t if c.isalpha()), "")
    if lettera.islower():
        return "minuscola"
    return "prosa" if t.endswith((".", "!", "?")) and len(t.split()) > 3 or len(t) > 90 else "titolo"


def _le_righe(testo: str, spiegata: bool) -> list[dict]:
    """Le righe che contano: {"t", "k" (che tipo), "punto" (aveva il pallino), "rientro", "stacco" (prima c'era una riga vuota)}. spiegata: il testo dice che cosa vuol dire l'asterisco, e allora «* maionese» puo' non essere un pallino."""
    grezze = [r for r in testo.split("\n")][:8000]
    con_stella = sum(1 for r in grezze if re.match(r"\s{0,12}\*\s", r))
    stella_e_punto = con_stella > 1 and not any(re.match(r"\s{0,12}[-–•·▪◦]\s{0,4}\S", r) for r in grezze) and con_stella * 2 >= sum(1 for r in grezze if (x := r.strip()) and x[:1] != "*" and x[:1].islower()) + 2 and not (spiegata and not any(re.search(r"\w\s?\*", r) for r in grezze))
    fuori, stacco = [], True
    for r in grezze:
        t = r.strip()
        if "\t" in t:
            prima, dopo = t.split("\t", 1)
            t = f"{prima.strip()} | {' '.join(dopo.split())}" if "," in dopo else " ".join(t.split())
        if not t:
            stacco = True
            continue
        if re.fullmatch(r"\[[^\[\]]{1,80}\]|[-=_*~|: ]{2,}|(?:pag\w{0,4}\.? ?)?\d{1,4}(?:\s?(?:/|di)\s?\d{1,4})?", t, _I) or re.match(r"\((?:In cima a|In fondo a|Nota (?:a piè|in fondo)|Commento)\b", t):
            continue
        punto = False
        if m := _PUNTO.match(t):
            t, punto = t[m.end():], True
        elif stella_e_punto and re.match(r"\*\s", t):
            t, punto = t[1:].strip(), True
        if not t:
            continue
        pezzi = re.split(r"(?<=[.;])\s+(?=[A-ZÀ-Ú][^:;.,|\n]{2,60}:\s)", t[:20_000]) if t.count(":") > 1 and " | " not in t else [t[:20_000]]   # «Insalata: a, b. Patatine: c, d», tutto su una riga
        for p in pezzi:
            if m := re.match(r"([A-ZÀ-Ú][^,:|()–—]{2,70}?)\s[-–—]\s(?=[^,|]{2,80},|ingredienti\s?:|Ingredienti\s?:)", p):   # «Insalata di mare - gamberetti, sedano»
                p = f"{m[1]}: {p[m.end():]}"
            fuori.append({"t": p.strip(), "k": _che_riga(p.strip()), "punto": punto, "rientro": len(r) - len(r.lstrip()), "stacco": stacco})
            stacco = False
    menu = [x for x in fuori if x["k"] in ("titolo", "elenco", "prosa", "minuscola") and re.fullmatch(r"[^,:|()]{3,70}\([^()]{2,600}[,;][^()]{2,600}\)\W{0,2}", x["t"][:1400])]
    if len(menu) > 1 and len(menu) * 5 >= len(fuori) * 3:   # «Insalata di mare (gamberetti, sedano)», come nei menu
        for x in menu:
            nome, _, voci = x["t"].partition("(")
            x.update(t=f"{nome.strip()}: {voci.rstrip(' .;').removesuffix(')')}", k="chiave", punto=False)
    return fuori


_COLONNA_PIATTO = re.compile(r"(?:nome(?: del)? ?)?(?:piatt\w|ricett\w|pietanz\w|portat\w|prodott\w|nome|articol\w|preparazion\w|gust\w|specialita)\b")
_COLONNA_INGREDIENTI = re.compile(r"(?:elenco |lista )?(?:degli )?(?:ingredient\w|composizion\w|contiene|cosa c'?e|che cosa c)")
_COLONNA_COMPRATI = re.compile(r".{0,30}(?:comprat|confezionat|acquistat|gia pront|industrial|preconfezionat)")
_SI = re.compile(r"(?:si|s|x|✓|✔|vero|yes|\*|comprat\w|confezionat\w|acquistat\w)\W{0,2}\Z")
_VUOTA = ("", "(vuota)", "-", "–", "—", "(vuoto)")


def _tabella(righe: list[str], apri, metti, prima) -> bool:
    """Le righe «a | b | c». prima: il titolo che c'era sopra, per le tabelline «Ingrediente | Quantità». True = ha messo qualcosa."""
    celle = [[c.strip() for c in r.strip().strip("|").split("|")] for r in righe]
    capo, da, fatto = {}, 0, False
    for i, r in enumerate(celle[:4]):
        nomi = [liscio(c) for c in r]
        ing = next((j for j, c in enumerate(nomi) if _COLONNA_INGREDIENTI.match(c) and not _COLONNA_COMPRATI.match(c)), None)
        if ing is not None and len(r) > 1:
            capo, da = {"i": ing, "p": next((j for j, c in enumerate(nomi) if j != ing and _COLONNA_PIATTO.match(c)), None), "c": next((j for j, c in enumerate(nomi) if j != ing and _COLONNA_COMPRATI.match(c)), None)}, i + 1
            break
    if not capo:
        buone = [r for r in celle if len(r) > 1]
        if buone and sum("," in r[1] for r in buone) * 2 >= len(buone):
            capo = {"i": 1, "p": 0, "c": None}
        elif buone and prima and sum(bool(_voce(r[1], {"*": True}, False)[0]) for r in buone) * 2 < len(buone):   # «farina | 200 g»
            capo = {"i": 0, "p": None, "c": None}
        else:
            return False
    nome = prima
    for r in celle[da:]:
        prendi = lambda j, r=r: r[j] if j is not None and j < len(r) and r[j] not in _VUOTA else ""  # noqa: E731
        if capo["p"] is not None:
            nome = _titolo(prendi(capo["p"])) or nome
        if not nome:
            continue
        voci, suoi = _a_voci(prendi(capo["i"])), prendi(capo["c"])
        if voci or suoi:
            apri(nome)
            tutti = bool(_SI.match(liscio(suoi)))
            fatto = bool(metti(voci, tutti)) or fatto
            if suoi and not tutti and not re.match(r"(?:no|n|nessun\w*|niente)\W{0,2}\Z", liscio(suoi)):
                metti(_a_voci(suoi), True)
    return fatto


def piatti(testo) -> list[dict]:
    """[{"piatto", "ingredienti": [(nome, comprato)]}]; con "scritti": [allergeni] se il ricettario ha gia' una riga «Allergeni: …» per quel piatto, e "nel_procedimento": {allergene: parola} se si legge solo li' («friggere in olio di arachidi»)."""
    segni, contrario, pulito, spiegata = _segni(_dritto(str(testo or "")[:400_000]))
    righe, fuori = _le_righe(pulito, spiegata), {}
    blocchi = sum(r["stacco"] for r in righe)
    ora = {"corrente": "", "attesa": "", "ferma": False, "sotto": False, "messi": 0, "in_riga": False}   # in_riga: il piatto di adesso era «Piatto: a, b», tutto su una riga

    def apri(nome):
        nome = _titolo(nome)
        if k := _chiave_piatto(nome):
            fuori.setdefault(k, {"piatto": nome, "ingredienti": []})
            ora.update(corrente=k, attesa="", ferma=False, in_riga=False)

    def metti(voci, comprati=False):
        if ora["attesa"]:
            apri(ora["attesa"])
        if not ora["corrente"] or len(fuori) > 400 or ora["messi"] > 6000:
            return 0
        suoi = fuori[ora["corrente"]]["ingredienti"]
        for v in voci[:120]:
            nome, comprato = _voce(v[:600], segni, contrario)
            if nome and len(suoi) < 120 and (nome, comprato or comprati) not in suoi:
                suoi.append((nome, comprato or comprati))
                ora["messi"] += 1
        return len(suoi)

    def nel_testo(t):
        """Il procedimento non si conta fra gli ingredienti, ma quello che nomina non si butta."""
        if ora["corrente"]:
            for v in _pezzetti(t[:3000]):
                for a, p in _dentro(v, False)[0].items():
                    fuori[ora["corrente"]].setdefault("nel_procedimento", {}).setdefault(a, p)

    n, i, fino = len(righe), 0, -1
    while i < n:
        x = righe[i]
        t, k = x["t"], x["k"]
        dopo = next((righe[j] for j in range(i + 1, min(n, i + 6)) if righe[j]["k"] != "salta" and not (righe[j]["k"] == "chiave" and _DA_SALTARE.match(liscio(righe[j]["t"].split(":")[0]).strip()))), None)
        i += 1
        if i - 1 <= fino:   # un blocco «titolo, e sotto gli ingredienti» tutti con la maiuscola
            metti([t])
            continue
        if k == "tabella":
            j, pieni = i, [t]
            barre = t.count("|")
            while j < n and not righe[j]["stacco"]:
                r = righe[j]["t"]
                if pieni[-1].count("|") + r.count("|") <= barre and (pieni[-1].count("|") < barre or righe[j]["k"] in ("minuscola", "quantita", "elenco") and r[:1].islower()):   # una casella con piu' righe
                    pieni[-1] += "\n" + r
                elif righe[j]["k"] == "tabella":
                    pieni.append(r)
                else:
                    break
                j += 1
            i = j
            _tabella(pieni, apri, metti, ora["attesa"] or (fuori[ora["corrente"]]["piatto"] if ora["corrente"] else ""))
            continue
        if k == "salta":
            continue
        if k == "sezione":   # «Secondi»: non e' un ingrediente del primo, e nemmeno un piatto, se sotto non ci sono ingredienti
            ora.update(attesa=_titolo(t) if dopo and dopo["k"] in ("elenco", "minuscola", "quantita", "ingredienti") or dopo and dopo["punto"] else "", corrente="", ferma=False, sotto=False)
            continue
        if k == "ferma":
            ora.update(ferma=True, sotto=False)
            continue
        if k == "ingredienti":
            if ora["attesa"]:
                apri(ora["attesa"])
            ora.update(ferma=False, sotto=True)
            continue
        if k == "chiave":
            m = _CHIAVE.match(t) or re.match(r"(.{1,90}):()\Z", t)
            nome, valore = (m[1].strip(), re.sub(r"^ingredienti\s?:\s?", "", m[2].strip(), flags=_I)) if m else (t.rstrip(":"), "")
            piano = liscio(_titolo(nome))
            if re.match(r"ingredient[ie]?\b", piano):
                if ora["attesa"]:
                    apri(ora["attesa"])
                ora.update(ferma=False, sotto=not valore)
                metti(_a_voci(valore))
            elif re.match(r"allergen", piano):
                if (ora["corrente"] or ora["attesa"]) and (scritti := _nominati(valore)):
                    if ora["attesa"]:
                        apri(ora["attesa"])
                    gia = fuori[ora["corrente"]].setdefault("scritti", [])
                    gia.extend(a for a in ALLERGENI if a in scritti and a not in gia)
            elif _FERMA.match(piano):
                ora.update(ferma=True, sotto=False)
                nel_testo(valore)
            elif _IL_NOME.match(piano) and valore:
                ora.update(attesa=_titolo(valore), corrente="", ferma=False, sotto=False)
            elif _DA_SALTARE.match(piano) or _IN_SCHEDA.match(valore):
                pass
            elif _UNA_PARTE.match(piano) and not (ora["in_riga"] and valore and not piano.startswith("per ")) and (ora["corrente"] or ora["attesa"]) and (not valore or not ora["attesa"] or not x["stacco"]):
                ora.update(ferma=False, sotto=False)
                metti(_a_voci(valore))
            elif not valore:
                if not (nome[:1].islower() and ora["sotto"]):
                    ora.update(attesa=_titolo(nome), corrente="", ferma=False, sotto=False)
            elif not _voce(valore, segni, contrario)[0]:   # «Farina: 200 g»
                if not ora["ferma"]:
                    metti([nome + ("*" if "*" in valore else "")])
            elif next((c for c in nome if c.isalpha()), "A").islower() and (ora["corrente"] or ora["attesa"]):   # «besciamella: latte, burro, farina», fra gli ingredienti
                if not ora["ferma"]:
                    metti([f"{nome} ({valore})"])
            elif len(voci := _a_voci(valore)) > 1 or "*" in valore or _noto(valore[:200]) and len(valore.split()) < 9:
                if _VERBO.match(valore) and not any(_noto(v[:200]) for v in voci):
                    continue
                ora.update(attesa="", sotto=False)
                apri(nome)
                metti(voci)
                ora["in_riga"] = True
            continue
        if k == "titolone":
            ora.update(attesa=_titolo(t), corrente="", ferma=False, sotto=False)
            continue
        ce_gia = bool(ora["corrente"] and fuori[ora["corrente"]]["ingredienti"])
        if x["punto"]:
            if dopo and dopo["punto"] and dopo["rientro"] > x["rientro"] and k in ("titolo", "elenco"):   # «- Insalata di mare», e sotto, piu' dentro, i suoi
                ora.update(attesa=_titolo(t), corrente="", ferma=False, sotto=False)
            elif not ora["ferma"] and k != "prosa":
                metti(_a_voci(t))
            else:
                nel_testo(t)
            continue
        buona_dopo = dopo and (dopo["k"] == "ingredienti" or dopo["k"] == "chiave" and liscio(dopo["t"]).startswith("ingredient"))
        if k in ("quantita", "minuscola") or k == "elenco" and not (t[:1].isupper() and (ce_gia or not ora["corrente"] and not ora["attesa"]) and not t.endswith(",") and dopo and dopo["k"] in ("elenco", "ingredienti") and not ora["sotto"] and len(t) < 90 and "*" not in t or buona_dopo):
            if not ora["ferma"]:
                metti(_a_voci(t))
            else:
                nel_testo(t)
            continue
        if k == "prosa":
            if ce_gia and (ora["ferma"] or _VERBO.match(t)):
                ora.update(ferma=True, sotto=False)
                nel_testo(t)
            elif ora["sotto"]:
                metti(_a_voci(t))
            continue
        # da qui: comincia con la maiuscola e non ha virgole. Un titolo, o un ingrediente?
        if not buona_dopo and (re.search(r"\*\Z|\*\)", t) or _TRA_PARENTESI.search(t)):
            if not ora["ferma"]:
                metti([t])
            continue
        if ora["sotto"] and not buona_dopo and not ora["ferma"] and not (x["stacco"] and ce_gia and dopo and dopo["k"] in ("elenco", "minuscola", "chiave")):
            metti([t])
            continue
        if ora["ferma"] and not buona_dopo and not (dopo and (dopo["punto"] or dopo["k"] in ("quantita", "tabella") or dopo["k"] in ("elenco", "minuscola") and not dopo["t"].endswith("."))):
            continue
        if ce_gia and not x["stacco"] and not ora["ferma"] and len(t.split()) < 4 and i > 1 and righe[i - 2]["k"] in ("quantita", "titolo") and righe[i - 2]["t"][:1].isupper() and not buona_dopo and _noto(t):   # «Farina 200 g», «Sale», «Olio 20 g»
            metti([t])
            continue
        if x["stacco"]:
            j = i
            while j < n and not righe[j]["stacco"] and righe[j]["k"] in ("titolo", "quantita") and not righe[j]["punto"]:
                j += 1
            if j - i >= 2 and (j == n or righe[j]["stacco"]) and (blocchi > 2 or all(r["k"] == "quantita" or _noto(r["t"]) for r in righe[i:j])):
                fino = j - 1
        ora.update(attesa=_titolo(t), corrente="", ferma=False, sotto=False)
    return [p for p in fuori.values() if p["ingredienti"] and any(comprato or _noto(nome) for nome, comprato in p["ingredienti"])]


# ---------------------------------------------------------------- le schede dei produttori
# come l'allergene si chiama in una colonna o in un elenco ufficiale: si guarda solo l'inizio, «Latte e prodotti a base di latte (incluso lattosio)»
_NOMI = {
    "Glutine": r"glut|cereal|frument|grano|wheat", "Crostacei": r"crost[a.]|crust", "Uova": r"uov|egg", "Pesce": r"pesc[ei]|fish", "Arachidi": r"arach|peanut", "Soia": r"so[iyj]a?\b", "Latte": r"latt|lact|milk", "Frutta a guscio": r"frutta (?:a|con|in|sec)|guscio|noci\b|nuts|tree nut|f\. ?a? ?guscio",
    "Sedano": r"sedan|celery", "Senape": r"senap|mustard", "Sesamo": r"sesam", "Solfiti": r"solfi|anidride|so2|sulph|sulf", "Lupini": r"lupin", "Molluschi": r"mollus",
}
_COLONNE = {a: re.compile(rf"(?:n?\.?\s?\d{{1,2}}\s?[.):–-]?\s{{0,2}})?(?:presenza di |contiene |allergene:? |semi di |derivati del |a base di )?(?:{p})") for a, p in _NOMI.items()}
_NEGLI_ELENCHI = {a: re.compile(rf"\b(?:{p})", _I) for a, p in {"Glutine": r"glutine|cereal\w|gluten", "Crostacei": r"crostace", "Uova": r"uov[ao]\b|eggs?\b", "Pesce": r"pesc[ei]\b|fish\b", "Arachidi": r"arachid", "Soia": r"so[ij]a\b", "Latte": r"latt(?:e|osio|icin\w)\b|milk\b", "Frutta a guscio": r"frutta (?:a guscio|con guscio|in guscio|secca)|nuts\b",
                                                                 "Sedano": r"sedano\b", "Senape": r"senape\b", "Sesamo": r"sesamo\b", "Solfiti": r"solfit|anidride solforosa", "Lupini": r"lupin", "Molluschi": r"mollusch"}.items()}
_PASSO = re.compile(
    r"(?P<no>\bnon (?:contiene|contengono|sono (?:presenti|contenuti)|(?:è|e') presente|(?:si )?(?:utilizza|lavora|usa|tratta)\w*)\b|\ballergeni (?:assenti|non presenti)\b|\bassenti\s?:|\b(?:esente|esenti) da\b|\bpriv[oaie] di\b|\bassenza di\b)|(?P<senza>\bsenza\b|\b[a-z]{3,9}[- ]free\b)|"
    r"(?P<tracce>\b(?:pu[oò]'?|possono|potrebbe|potrebbero) (?:\w{2,12} )?contenere\b|\btracce\b|\bstabiliment\w\b|\bline[ae] (?:di produzione|dove|che|in cui|su cui)\b|\bcontaminazion\w\b|\bmay contain\b|\btraces\b)|"
    r"(?P<contiene>\b(?:contiene|contengono|contains)\b|\ballergeni\b[^:.\n]{0,40}:|\bpresenti\s?:)|(?P<ingr>\b(?:ingredienti|composizione|ingredients)\b\s?:?)", _I)
_BASTA = re.compile(r"(?:conservare\b|conservazione\b|modalit[aà]|da consumar|valori nutrizional|informazioni nutrizional|dichiarazione nutrizional|valore energetico|energia\b|peso\b|formato\b|lotto\b|tmc\b|shelf|scadenza|codice|cod\.|ean\b|produttore|prodotto da\b|distribuit|confezionato da\b|sede\b|stabilimento (?:di produzione)?\s?:|istruzion|preparazione\b|avvertenz|nome\b|denominazione\b|descrizione\b|marchio|marca\b|certificazion|imballo|imballaggio|caratteristic|revisione|rev\.|data\b|scheda\b|uso\b|dosi\b|pagina\b|abbinament|consigli|ideale\b|suggeriment|utilizz|impiego|gusto\b|sapore|aspetto\b|colore\b|odore\b|ottim[oaie]\b|origine\b|paese\b)", _I)
_COMINCIA = re.compile(r"(?:(?-i:[A-ZÀ-Ý])[^:|]{2,45}:|ingredienti\b|contiene\b|non contiene\b|pu[oò]'? contenere\b|possono contenere\b|allergeni\b|senza\b|prodotto in\b)", _I)
_COMPONENTE = re.compile(r"[A-ZÀ-Ý][^:.]{2,45}:")   # «Farcitura: …», «Emulsionante: lecitina di soia», dopo il punto: sono ancora ingredienti
_VALORE = r"(?:si|sì|no|x|presente|assente|presenti|assenti|tracce|possibile|possibili tracce|✓|✔|-|–)"
_RIGA_SCRITTA = re.compile(rf"\A(?P<n>[^|:\n]{{3,200}}?)[\s:.…]{{1,40}}(?P<v>{_VALORE}(?:[\s/]{{1,20}}{_VALORE}){{0,2}})\.?\Z", _I)
_NOME_PRODOTTO = re.compile(r"(?:nome(?: del)?(?: prodotto| commerciale)?|prodotto|nome commerciale|articolo|denominazione(?: del)?(?: prodotto| commerciale| di vendita| legale| dell'alimento)?|descrizione(?: prodotto| articolo)?)\s?[:|]\s{0,4}(.{0,160})\Z", _I)
_SOLO_ETICHETTA = re.compile(r"(?:nome(?: del)? prodotto|nome commerciale|denominazione(?: del)?(?: prodotto| commerciale| di vendita| legale| dell'alimento)?)()", _I)   # «Nome prodotto», e il nome nella riga sotto
_NON_E_UN_NOME = re.compile(r"\A(?:\W*+(?:scheda|specifica|codice|cod\b|rev\b|revisione|pag\b|pagina|data\b|via\b|viale|piazza|tel\b|telefono|fax|www|http|ean\b|ingredient|allergen|contiene|pu[oò] contenere|lotto|informazioni|documento|azienda|produttore|prodotto da|p\. ?iva|partita iva|sede|\d+\W*\Z)|.{0,80}(?:\bs\.? ?r\.? ?l\b|\bs\.? ?p\.? ?a\b|\bs\.? ?n\.? ?c\b|@))", _I)


def _allergene(t) -> str:
    """Il nome di una colonna: quale dei 14 e', o "" ."""
    piano = liscio(_dritto(t)).strip(" *#_\n")
    return next((a for a, m in _COLONNE.items() if m.match(piano)), "") if 1 < len(piano) < 260 else ""


def _pezzetti(t: str):
    """Le voci di un'etichetta, corte: le parentesi qui dividono, tranne quando dicono «senza»."""
    for v in re.split(r"[,;•\n]|\s-\s|\s/\s|\((?!\s?(?:senza|priv|gluten|non))", t):
        for i in range(0, len(v), 260):
            if v[i:i + 300].strip():
                yield v[i:i + 300].strip()


def _nominati(t: str) -> set[str]:
    """Gli allergeni detti in «Contiene: …» o «può contenere tracce di …»."""
    fuori = set()
    for v in _pezzetti(t[:20_000]):
        if re.search(r"\b(?:no|assent[ei]|non present[ei])\b\W{0,3}\Z", v, _I):
            continue
        fuori.update(_scritti(v))
        netto = allergia._SENZA.split(v)[0] if allergia._SENZA.search(v) else v
        fuori.update(a for a, m in _NEGLI_ELENCHI.items() if a not in fuori and m.search(netto))
    return fuori


@lru_cache(maxsize=8192)
def _scritti(v: str) -> frozenset:
    return frozenset(_dentro(v, True)[0])


def _chiusa(t: str, da: int) -> int:
    """Se da qui si e' dentro a una parentesi, dove finisce; se no -1."""
    fondo = 0
    for c in t[max(0, da - 2000):da]:
        fondo = fondo + 1 if c == "(" else max(0, fondo - 1) if c == ")" else fondo
    return t.find(")", da) if fondo else -1


def _tabellina(righe: list[str]) -> tuple[set, set, set[int]]:
    """«Glutine | NO | SI», «Latte: presente»: (contiene, tracce, le righe usate)."""
    contiene, tracce, usate, ordine = set(), set(), set(), []
    for i, r in enumerate(righe):
        if len(r) > 420:
            continue
        if "|" in r:
            celle = [liscio(c).strip(" .*") for c in r.strip().strip("|").split("|")]
            a, resto = _allergene(celle[0]), celle[1:]
            if not a:
                if any(re.match(r"(?:presen|contien|si\Z|assen|no\Z|tracce|contamin|cross|puo cont)", c) for c in resto):
                    ordine = ["t" if re.search(r"tracc|contamin|cross|puo cont", c) else "n" if re.match(r"assen|no\Z|non ", c) else "c" if re.match(r"presen|contien|si\Z|ingred", c) else "" for c in resto]
                    usate.add(i)
                continue
            if not all(c in ("", "(vuota)") or re.fullmatch(_VALORE, c, _I) for c in resto[:3]):
                continue
        elif (m := _RIGA_SCRITTA.match(r)) and (a := _allergene(m["n"])) and not re.search(r"\b(?:ingredient\w|possono|pu[oò]|essere|sono|contien\w|in)\b", m["n"], _I) and not {x for x, y in _NEGLI_ELENCHI.items() if y.search(re.sub(r"\([^()]*\)?", "", m["n"]))} - {a}:   # «soia e latte: tracce» sono due, e non e' una riga di tabella
            resto = [liscio(x) for x in re.findall(_VALORE, m["v"], _I)]
        else:
            continue
        usate.add(i)
        for j, c in enumerate(resto[:3]):
            che = ordine[j] if j < len(ordine) and ordine[j] else "ct"[min(j, 1)]
            if re.match(r"tracce|possibil", c):
                tracce.add(a)
            elif re.fullmatch(r"si|x|present[ei]|✓|✔", c) and che != "n":
                (contiene if che == "c" else tracce).add(a)
    return contiene, tracce, usate


def _il_nome(righe: list[str]) -> str:
    detto = ""
    for i, r in enumerate(righe[:60]):
        if m := _NOME_PRODOTTO.match(r.strip()) or _SOLO_ETICHETTA.fullmatch(r.strip()):
            valore = (m[1] or "").strip(" |") or next((x.strip() for x in righe[i + 1:i + 3] if x.strip()), "")
            if valore and not re.match(r"(?:denominazione|descrizione)", r.strip(), _I):
                detto = valore
                break
            detto = detto or valore
    if not detto:
        for r in righe[:40]:
            r = r.strip()
            if m := re.match(r"\W{0,4}scheda(?: tecnica| prodotto| del prodotto| di prodotto| informativa| tecnica prodotto| tecnica di prodotto)?(?: (?:di|del|della|n\.? ?\d{1,6}))?\s?[:–—-]?\s{0,3}(.{3,100})\Z", r, _I):
                if not _NON_E_UN_NOME.match(m[1]) and not re.match(r"(?:tecnica|prodotto|del prodotto|informativa)\W{0,3}\Z", m[1], _I):
                    detto = m[1]
                    break
            r = re.split(r"\bingredienti\b", r, maxsplit=1, flags=_I)[0].strip()
            if re.search(r"[^\W\d_]{3}", r) and not _NON_E_UN_NOME.match(r) and not r.startswith("["):
                detto = r
                break
    detto = re.split(r"\s[|]\s|\bingredienti\b|\s(?:cod(?:ice)?\.?|ean|art\.)\s", detto, maxsplit=1, flags=_I)[0]
    detto = re.sub(r"[\s,(–-]{1,4}\d{1,5}(?:[.,]\d{1,3})?\s?(?:kg|g|gr|ml|cl|l|lt|pz|pezzi)\b.*\Z", "", detto[:160], flags=_I)
    return " ".join(detto.split()).strip(" .,:;–—-«»\"*#")[:100]


_SEGNI_DI_SCHEDA = (re.compile(r"(?m)^\W{0,4}scheda\b", _I), re.compile(r"\b(?:pu[oò]'? contenere|possono contenere)\b", _I), re.compile(r"\bstabiliment\w\b", _I), re.compile(r"\b(?:kcal|kj|valori nutrizionali|dichiarazione nutrizionale)\b", _I), re.compile(r"\b(?:peso netto|tmc|lotto|ean|shelf life|da consumarsi|conservare (?:in|a|al)|termine minimo)\b", _I),
                    re.compile(r"(?m)^\W{0,4}(?:produttore|prodotto (?:da|e confezionato)|distribuito da|nome prodotto|prodotto\s?:|denominazione)", _I), re.compile(r"(?m)(?:^\W{0,4}|[.;]\s{1,3})(?:contiene|allergeni)\b", _I))
_SEGNI_DI_RICETTA = (re.compile(r"\b(?:procedimento|svolgimento|per \d{1,3} persone|dosi per|porzioni)\b", _I), re.compile(r"\b\d{1,4}\s?(?:g|gr|grammi|kg|ml|cl|l)\.? (?:di|d')|\b\d{1,2} uova\b|\bcucchiai", _I), re.compile(r"\bq\.? ?b\b", _I))
_INGREDIENTI = re.compile(r"(?m)^[^\n]{0,80}?\b(?:ingredienti|ingredients|composizione)\b(?: [^:\n]{1,40})?\s{0,3}(?::|$)", _I)


def _leggi_scheda(t: str, per_forza: bool = False) -> dict | None:
    """{"nome", "contiene", "tracce", "testa" (le parole prima degli ingredienti)}. per_forza: poche righe che potrebbero essere anche una ricetta («Patatine / Ingredienti: patate, olio»), e si sa gia' che e' un prodotto comprato."""
    t = re.sub(r"(?<=[^\W\d_])-\n(?=[^\W\d_])", "", _dritto(t)[:60_000])   # «FRU-» e sotto «MENTO»
    quante = len(_INGREDIENTI.findall(t))
    if not t.strip() or not (_PASSO.search(t) or quante):
        return None
    righe = t.split("\n")
    contiene, tracce, usate = _tabellina(righe)
    if not per_forza:
        pro = sum(bool(m.search(t)) for m in _SEGNI_DI_SCHEDA) + bool(contiene or tracce or usate) + (1 if re.search(r"\d\s?%", t) else 0)
        pro += 2 if (m := _INGREDIENTI.search(t)) and any(_scritti(p) for p in re.findall(r"\b[A-ZÀ-Ý]{4,}\b", t[m.end():m.end() + 1500])) and re.search(r"[a-zà-ù]{4}", t[m.end():m.end() + 300]) else 0
        contro = sum(bool(m.search(t)) for m in _SEGNI_DI_RICETTA) + 2 * (quante > 1) + 3 * bool(re.search(r"asterisc", t, _I) or re.search(r"(?i)ricett(?:ario|e\b)", t[:300]))
        if not pro or pro <= contro or not contro and pro < 3 and not quante and len(piatti(t)) > 1:
            return None
    # le frasi: un PDF va a capo dove capita
    frasi, buffer = [], []
    for i, r in enumerate(righe):
        r = r.strip()
        if i in usate or re.fullmatch(r"\[[^\[\]]{1,60}\]", r):
            continue
        if not r or not (buffer and (r[0].islower() or buffer[-1][-1] in ",(")) and (_COMINCIA.match(r) or _BASTA.match(r)):   # una riga che comincia a meta' di un elenco non e' una frase nuova
            frasi.append(" ".join(buffer))
            buffer = []
        if r:
            buffer.append(r)
    frasi.append(" ".join(buffer))
    frasi = [f.strip() for x in frasi for f in re.split(r"(?<=[.!])\s+(?=[A-ZÀ-Ý«\"])", x) if f.strip()]
    sospeso, dopo_gli_ingredienti, letto = "", False, bool(usate)
    for frase in frasi:
        passi = [(m.lastgroup, m.start(), m.end()) for m in _PASSO.finditer(frase)]
        if _BASTA.match(frase.lstrip(" -–—•*")) and not (passi and passi[0][0] in ("tracce", "contiene", "ingr")):
            sospeso, dopo_gli_ingredienti = "", False
            continue
        modo, da, pila = sospeso, 0, []
        sospeso = ""
        if not modo and dopo_gli_ingredienti:
            modo = "ingr" if _COMPONENTE.match(frase) else "maiuscole"
        pezzi = []
        for che, inizio, fine in [*passi, ("", len(frase), len(frase))]:
            while pila and pila[-1][1] < inizio:   # la parentesi si e' chiusa: si torna a quello che si diceva prima
                prima, chiusa = pila.pop()
                pezzi.append((modo, frase[da:chiusa]))
                modo, da = prima, chiusa
            if not che:
                pezzi.append((modo, frase[da:]))
                break
            if che == "senza" and modo not in ("", "maiuscole") or che == "tracce" and modo == "no" and not re.match(r"(?:pu|pos|pot)", frase[inizio:], _I):
                continue
            if modo in ("", "maiuscole") and che == "tracce" and re.match(r"\W*tracce", frase[inizio:], _I):   # «soia e latte possono essere presenti in tracce»
                pezzi.append(("tracce", frase[da:inizio]))
            else:
                pezzi.append((modo, frase[da:inizio]))
            if (chiusa := _chiusa(frase, inizio)) >= 0:
                pila.append((modo, chiusa))
            modo, da = "no" if che == "senza" else che, fine
            letto = letto or che in ("ingr", "contiene", "tracce")
        for m_, p in pezzi:
            if m_ == "ingr":
                contiene |= {a for v in _pezzetti(p) for a in _scritti(v)}
                dopo_gli_ingredienti = True
            elif m_ == "contiene":
                contiene |= _nominati(p)
                if re.search(r"\btracce\b", p, _I):
                    tracce |= _nominati(p)
            elif m_ == "tracce":
                tracce |= _nominati(p)
            elif m_ == "maiuscole":
                contiene |= {a for v in _pezzetti(p) for x in re.findall(r"\b[A-ZÀ-Ý]{4,}(?:[ '][A-ZÀ-Ý]{2,}){0,4}\b", v) for a in _scritti(x)}
        if passi and not re.search(r"[^\W\d_]{2}", frase[passi[-1][2]:]):   # «Ingredienti:», e l'elenco sotto
            sospeso = modo if modo in ("ingr", "contiene", "tracce", "no") else ""
    nome = _il_nome(righe)
    if not letto or not nome and not per_forza:
        return None
    m = _INGREDIENTI.search(t)
    testa = t[:min(800, m.start() if m else 800)] + " " + " ".join(x for x in re.findall(r"(?im)^\W{0,4}(?:produttore|prodotto da|prodotto e confezionato da|distribuito da|marca|marchio|azienda)\b.{0,120}", t)[:4])
    return {"nome": nome, "contiene": contiene, "tracce": tracce - contiene, "testa": testa, "righe": [x.strip() for x in righe[:40] if x.strip()]}


def scheda(testo) -> dict | None:
    """{"nome", "contiene", "tracce"} dalla scheda di un produttore; None se non lo e' (una ricetta, una lettera)."""
    s = _leggi_scheda(str(testo or ""))
    return {k: s[k] for k in ("nome", "contiene", "tracce")} if s else None


def _piu_schede(testo: str) -> list[dict]:
    """Le schede di un documento: una, o tante una sotto all'altra nello stesso PDF."""
    t = _dritto(testo)[:400_000]
    for segno in (r"(?im)^\W{0,4}scheda (?:tecnica|prodotto|del prodotto|informativa|n\b)", r"(?im)^\W{0,4}(?:nome (?:del )?)?prodotto\s?:", r"(?im)^\W{0,4}denominazione[^:\n]{0,30}:"):
        inizi = [m.start() for m in re.finditer(segno, t)][:80]
        if len(inizi) > 1:
            parti = [t[a:b] for a, b in zip([0, *inizi[1:]], [*inizi[1:], len(t)])]
            if sum(bool(_PASSO.search(p)) for p in parti) == len(parti):
                lette = [s for p in parti if (s := _leggi_scheda(p))]
                if len(lette) == len(parti):
                    return lette
    capi = [m.start() for m in _INGREDIENTI.finditer(t)][:80]
    if len(capi) > 1:
        capi = [_titolo_sopra(t, x) for x in capi][1:]
        lette = [_leggi_scheda(t[x:y]) for x, y in zip([0, *capi], [*capi, len(t)])]
        if all(lette):
            return lette
    return [s] if (s := _leggi_scheda(t)) else []


def _titolo_sopra(t: str, dove: int) -> int:
    """Dove comincia la riga del nome, sopra a «Ingredienti»."""
    for _ in range(3):
        a = t.rfind("\n", 0, max(0, dove - 1)) + 1
        if t[a:dove].strip():
            return a
        dove = a
    return dove


_IN_UNA_RIGA = re.compile(r"(?m)^[ \t]{0,8}(?:[-–•*]\s?)?(?P<nome>[^:|\n]{3,80}?)\s?[:–-]\s(?P<dice>(?:contiene|contengono|pu[oò]'? contenere|possono contenere)[^\n]{2,1500})$", _I)
_POCO = frozenset("di d del dello della dei degli delle al allo alla ai agli alle con per e ed il lo la i gli le un una in da a o l all dell fatto fatta fatti fatte casa nostro nostra nostri nostre noi vedi ricetta surgelato surgelata surgelati surgelate congelato congelata congelati congelate confezionato confezionata confezionati confezionate pronto pronta pronti pronte gia busta bustina barattolo "
                  "vasetto scatola secchio secchiello tubo tubetto fresco fresca freschi fresche kg gr ml cl pz tipo classico classica classici classiche intero intera scheda tecnica prodotto pdf docx doc txt".split())


def _parole(t) -> list[str]:
    """Le parole che contano di un nome, senza l'ultima vocale: «crocchetta» e «crocchette» sono la stessa."""
    return [p[:-1] if len(p) > 3 and p[-1] in "aeiou" else p for p in re.findall(r"[a-z]{2,}|\d{2,}", liscio(_dritto(t))[:300]) if p not in _POCO]


_SOLO_SCHEDA = re.compile(r"\W{0,4}scheda(?: (?:tecnica|informativa|di|del|prodotto|n\.?|\d{1,6})){0,4}\W{0,4}\Z", _I)


def _altri_nomi(schede: list[dict]) -> None:
    """In cima a ogni scheda c'e' il nome del fornitore, e il prodotto viene dopo: la riga sotto a «Scheda del prodotto», e quella che le altre schede con lo stesso nome non hanno."""
    gruppi: dict[str, list[dict]] = {}
    for s in schede:
        righe, s["nomi"] = s.get("righe") or [], [s["nome"]]
        gruppi.setdefault(liscio(s["nome"]), []).append(s)
        sotto = next((i for i, r in enumerate(righe[:12]) if i and _SOLO_SCHEDA.match(r)), None)
        if sotto is not None and (n := _il_nome(righe[sotto + 1:sotto + 3])):
            s["nomi"].append(n)
    for uguali in gruppi.values():
        if len(uguali) > 1:
            comuni = set.intersection(*(set(map(liscio, s.get("righe") or [])) for s in uguali))
            for s in uguali:
                if n := _il_nome([r for r in s.get("righe") or [] if liscio(r) not in comuni]):
                    s["nomi"].append(n)


def _quale_scheda(nome: str, schede: list[dict], comprato: bool) -> dict | None:
    """La scheda di quel prodotto: tutte le sue parole, marca compresa. Un'altra marca non vale, e fra due che vanno bene uguale non si sceglie."""
    sue = list(dict.fromkeys(_parole(nome)))
    if not sue:
        return None
    buone = []
    for s in schede:
        p = s.get("_p")
        if p is None:
            p = s["_p"] = ([set(_parole(n)) for n in dict.fromkeys(s.get("nomi") or [s["nome"]])], re.sub(r"[^a-z0-9]", "", liscio(s.get("file", ""))), set(_parole(s.get("testa", ""))))
        suoi, file, testa = p
        quanto = []
        for suo in suoi:
            c_e = lambda x, suo=suo, file=file: x in suo or len(x) > 2 and x in file  # noqa: E731
            if (c_e(sue[0]) or len(sue) > 1 and sue[0] in testa) and all(c_e(x) or x in testa for x in sue) or len(suo) > 1 and suo <= set(sue):
                quanto.append(len(suo ^ set(sue)))
        if quanto:
            buone.append((min(quanto), s))
    if not buone or not comprato and len(sue) < 2:
        return None
    buone.sort(key=lambda x: x[0])
    if len(buone) > 1:
        uguali = all((b["contiene"], b["tracce"]) == (buone[0][1]["contiene"], buone[0][1]["tracce"]) for _n, b in buone)
        if not uguali and (len(sue) < 2 or buone[0][0] == buone[1][0]):
            return None
    return buone[0][1]


# ---------------------------------------------------------------- il conto
def _corto(nome: str) -> str:
    return " ".join(re.sub(r"\([^()]{0,300}\)", " ", nome).split())[:60] or nome[:60]


def conta(testi: dict[str, str]) -> dict:
    """{"piatti": {piatto: {allergene: "X" | "T"}}, "perche": {(piatto, allergene): ingrediente}, "schede_mancanti": {prodotto: [piatti]}, "dubbi": [ingredienti]}.
    In piu': "dubbi_dove" {ingrediente: {"piatti", "allergeni"}}, "non_riconosciuti" {ingrediente: [piatti]}."""
    schede, ricette, forse_schede = [], [], []
    for dove, testo in list((testi or {}).items())[:80]:
        testo, file = str(testo or "")[:400_000], re.split(r"[\\/]", str(dove))[-1]
        if lette := _piu_schede(testo):
            schede += [{**s, "file": file if len(lette) == 1 else ""} for s in lette]
            continue
        suoi = piatti(testo)
        if len(suoi) < 2 and (s := _leggi_scheda(testo, True)) and len(_INGREDIENTI.findall(testo[:60_000])) == 1 and not any(c for p in suoi for _n, c in p["ingredienti"]):
            forse_schede.append(({**s, "file": file}, suoi))
            continue
        for m in list(_IN_UNA_RIGA.finditer(testo))[:200]:   # «Maionese Fior d'Oro: contiene uova e senape», in fondo alle ricette
            if s := _leggi_scheda(f"{m['nome'].strip(' *')}\n{m['dice']}", True):
                schede.append({**s, "nome": m["nome"].strip(" *"), "file": ""})
        ricette += suoi
    _altri_nomi(schede)
    comprati = {n for p in ricette for n, c in p["ingredienti"] if c}
    for s, suoi in forse_schede:   # una ricetta da sola nel suo file, o la scheda di un prodotto che non ne contiene? La scheda e' di una cosa comprata
        if any(_quale_scheda(n, [s], True) for n in comprati):
            schede.append(s)
        else:
            ricette += suoi
    tutti: dict[str, dict] = {}
    for p in ricette[:400]:
        c = tutti.setdefault(_chiave_piatto(p["piatto"]), {"piatto": p["piatto"], "ingredienti": [], "scritti": [], "nel_procedimento": {}})
        c["ingredienti"] += [x for x in p["ingredienti"] if x not in c["ingredienti"]]
        c["scritti"] += p.get("scritti", [])
        c["nel_procedimento"].update(p.get("nel_procedimento", {}))
    per_nome = {frozenset(_parole(c["piatto"])): k for k, c in tutti.items() if _parole(c["piatto"])}
    def da_solo(k: str) -> dict:
        """Il piatto coi suoi ingredienti; "altri": quelli che hanno una ricetta loro, [(come l'ha scritto, quale piatto)]."""
        r = {"x": {}, "t": {}, "manca": [], "forse": {}, "ignoti": [], "altri": []}
        for nome, comprato in tutti[k]["ingredienti"]:
            corto = _corto(nome)
            if (nome, comprato) not in trovate:
                trovate[nome, comprato] = _quale_scheda(nome, schede, comprato) if schede else None
            s = trovate[nome, comprato]
            for q, che in (("x", "contiene"), ("t", "tracce")) if s else ():
                for a in s[che]:
                    r[q].setdefault(a, f"{corto} (scheda)")
            if comprato:
                if not s:
                    r["manca"].append(corto)
                    if _NON_SI_SA.search(nome):
                        r["forse"].setdefault(corto, set(ALLERGENI))
                continue
            if (altro := per_nome.get(frozenset(_parole(nome)))) and altro != k:   # «ragù»: la sua ricetta c'e', un po' piu' in la', e vale piu' della parola
                r["altri"].append((corto, altro))
                continue
            certi, tracce, forse = _di(nome)
            if not (certi or tracce or forse or s) and not _noto(nome):
                r["ignoti"].append(corto)
            for a, p in certi.items():
                r["x"].setdefault(a, corto if liscio(p) in liscio(corto) else f"{corto} ({p})")
            for a in tracce:
                r["t"].setdefault(a, corto)
            if forse and not s:
                r["forse"].setdefault(corto, set()).update(forse)
        for a in tutti[k]["scritti"]:
            r["x"].setdefault(a, "scritto nel ricettario")
        return r

    def intero(k: str) -> dict:
        """Lui, e tutti i piatti che ci sono dentro, una volta ciascuno."""
        r = {"x": dict(soli[k]["x"]), "t": dict(soli[k]["t"]), "manca": list(soli[k]["manca"]), "forse": {n: set(aa) for n, aa in soli[k]["forse"].items()}, "ignoti": list(soli[k]["ignoti"])}
        visti, coda = {k}, [(corto, altro) for corto, altro in soli[k]["altri"]]
        while coda:
            corto, altro = coda.pop(0)
            if altro in visti:
                continue
            visti.add(altro)
            suo = soli[altro]
            for q in ("x", "t"):
                for a, p in suo[q].items():
                    r[q].setdefault(a, f"{corto}: {p}")
            r["manca"] += suo["manca"]
            r["ignoti"] += suo["ignoti"]
            for n, aa in suo["forse"].items():
                r["forse"].setdefault(n, set()).update(aa)
            coda += [(corto, x) for _n, x in suo["altri"]]
        for a in _di(piatto := tutti[k]["piatto"])[0]:   # «Pizza margherita: pomodoro, mozzarella»: la pasta non l'ha scritta, ma c'e'
            if a not in r["x"] and a not in r["t"]:
                r["forse"].setdefault(f"«{piatto}», dal nome del piatto", set()).add(a)
        for a, p in tutti[k]["nel_procedimento"].items():
            if a not in r["x"]:
                r["forse"].setdefault(f"{p} (solo nel procedimento)", set()).add(a)
        return r

    trovate: dict = {}
    soli = {k: da_solo(k) for k in tutti}
    fuori = {"piatti": {}, "perche": {}, "schede_mancanti": {}, "dubbi": [], "dubbi_dove": {}, "non_riconosciuti": {}, "schede": len(schede)}
    con_solfiti = re.compile(r"\b(vino|aceto|marsala|prosecco|spumante|uvetta|uva passa)\b[^.;\n]{0,60}?\bcontien\w{1,4} (?:anche )?(?:i )?solfiti\b", _I)
    detti = {m[1].lower() for t in list((testi or {}).values())[:80] for m in con_solfiti.finditer(str(t or "")[:400_000])}   # «il vino che usiamo contiene solfiti», detto una volta per tutte
    for k, c in tutti.items():
        r, piatto = intero(k), c["piatto"]
        for d in detti:
            if "Solfiti" not in r["x"] and (n := next((x for x, aa in r["forse"].items() if "Solfiti" in aa and re.search(rf"\b{d}\b", x, _I)), "")):
                r["x"]["Solfiti"] = n
        fuori["piatti"][piatto] = {a: "X" if a in r["x"] else "T" for a in ALLERGENI if a in r["x"] or a in r["t"]}
        for a in fuori["piatti"][piatto]:
            fuori["perche"][piatto, a] = r["x"].get(a) or r["t"][a]
        for nome in dict.fromkeys(r["manca"]):
            quale = next((x for x in fuori["schede_mancanti"] if _parole(x) == _parole(nome)), nome)
            if piatto not in fuori["schede_mancanti"].setdefault(quale, []):
                fuori["schede_mancanti"][quale].append(piatto)
        for nome, aa in r["forse"].items():
            if aa := [a for a in ALLERGENI if a in aa and a not in r["x"]]:
                d = fuori["dubbi_dove"].setdefault(nome, {"piatti": [], "allergeni": []})
                d["piatti"].append(piatto)
                d["allergeni"] = [a for a in ALLERGENI if a in aa or a in d["allergeni"]]
        for nome in dict.fromkeys(r["ignoti"]):
            fuori["non_riconosciuti"].setdefault(nome, []).append(piatto)
    fuori["dubbi"] = list(fuori["dubbi_dove"])
    return fuori


# ---------------------------------------------------------------- dentro a Jack
_ALLERGENE = r"\ba[l]{1,2}erg(?:e|i|ie)n[ie]?\b|\ballergens?\b"
_FOGLIO = r"\b(?:tabell\w{1,4}|cartell[oi]n?[oi]?|cartellon[ei]|fogli\w{0,4}|elenc\w{1,3}|list[ae]|prospett\w|schema|griglia|matrice|registr\w|document\w|avvis[oi]|libro|file|excel|word|pdf|chart|table|matrix|sheet|sign|menu|locandin\w)\b"
_PIATTO = r"\b(?:piatt[oi]|ricett\w{1,5}|menu|pietanz\w|portat\w|dolc[ei]|panin[oi]|pizz[ae]|gelat[oi]|tort[ae]|prodott[oi]|banco|vetrina|rosticceria|gastronomia|cucina|bar|agriturismo|ristorante|trattoria|pizzeria|pasticceria|gelateria|mensa|locale|negozio|dishes|recipes|food|vend\w{1,5}|facciamo|prepariamo|cuciniamo|ingredient\w)\b"
_CHIEDE = re.compile(rf"(?:{_FOGLIO}).{{0,160}}?(?:{_ALLERGENE})|(?:{_ALLERGENE}).{{0,160}}?(?:{_FOGLIO})")
_PER_OGNI = re.compile(rf"(?:{_ALLERGENE}).{{0,80}}?\b(?:(?:ogni|ciascun|ognuno dei|tutti i|tutte le|dei miei|dei nostri|nei miei|nei nostri|nelle mie|nelle nostre|delle mie|delle nostre|di questi|di queste|in questi|in queste|each|my) )(?:singol\w )?(?:piatt|ricett|pietanz|prodott|dish|recipe)|\b(?:ogni|ciascun|tutti i|tutte le|each) (?:singol\w )?(?:piatt|ricett|pietanz|prodott|dish|recipe)\w{{0,3}}\b.{{0,80}}?(?:{_ALLERGENE})")
_FARLO = re.compile(r"\b(?:fa(?:mmi|cci|i|lla|llo|re|rmi|rla|rlo|cciamo|rci)?|mi f[ae]i|prepar\w{1,6}|cre(?:a|ami|are|armi|i)|scriv\w{1,6}|compil\w{1,6}|complet\w{1,6}|riemp\w{1,6}|aggiorn\w{1,6}|sistem\w{1,6}|controll\w{1,6}|corregg\w{1,6}|serve|servirebbe|servono|vorrei|voglio|mi occorre|ho bisogno|bisogna fare|devo fare|dobbiamo fare|dammi|mett\w{1,5}|segn\w{1,5}|ricav\w{1,5}|tira(?:mi)? fuori|genera\w{0,3}|make|create|prepare|write|build|need)\b")
_ALTRO = re.compile(r"\b(?:traduc\w{1,6}|stamp\w{1,6}|mand\w{1,6}|invi\w{1,6}|apr\w{1,6}|trov\w{1,6}|cerc\w{1,6}|elimin\w{1,6}|cancell\w{1,6}|spost\w{1,6}|rinomin\w{1,6}|append\w{1,6}|translate|print|send|open|find|delete)\b")
_E_UNA_DOMANDA = re.compile(r"\b(?:che cos ?'?e|cos'?e|cosa (?:e|sono)|obbligator\w{1,3}|quanto costa|mult[ae]|sanzion\w{1,3}|chi controlla|(?:devo|dobbiamo|bisogna|si deve) (?:avere|esporre|tenere|appendere|mettere)|dove (?:si |lo |la |li |devo )?(?:mett|append|espo|attacc)\w{0,6}|che legge|quale legge|quali sono i (?:14|quattordici)|a cosa serve)\b")
_NO_GRAZIE = re.compile(rf"\b(?:non (?:mi |ci |ti )?(?:serv\w{{1,4}}|(?:vogliamo|voglio|vorrei|fare|farmi|mettere) (?:il|la|un|una|nessun\w?)|occorr\w|interess\w)|lascia (?:stare|perdere))\b.{{0,50}}?(?:{_ALLERGENE})|\bsenza (?:gli |i )?(?:\d\d )?(?:{_ALLERGENE})")


def vuole(chiesto) -> bool:
    """Chiede la tabella, il cartello, l'elenco o il foglio degli allergeni dei piatti."""
    t = " ".join(re.sub(r"[?!.,;:«»\"()]", " ", liscio(str(chiesto or "")[:6000])).split())
    t = re.sub(r"\b(cartell\w{1,3}|tabell\w|elenco) delle (?:allergie|intolleranze)\b", r"\1 degli allergeni", t)
    if not re.search(_ALLERGENE, t) or _NO_GRAZIE.search(t):
        return False
    foglio, ogni, farlo = _CHIEDE.search(t), _PER_OGNI.search(t), _FARLO.search(t)
    if not foglio and not ogni or not farlo and (_ALTRO.search(t) or _E_UNA_DOMANDA.search(t)) or _E_UNA_DOMANDA.search(t) and not re.search(r"\b(?:fammi|mi fai|prepar\w+|crea\w*|compil\w+|devo fare|dobbiamo fare|(?:mi|ci) serv\w+|vorrei|(?:mi|ci) occorre|ho bisogno)\b", t):
        return False
    if _ALTRO.search(t) and not re.search(r"\b(?:fa(?:mmi|i|re|rmi|lla|llo)|mi f[ae]i|prepar\w+|cre[ai]\w*|compil\w+|complet\w+|riemp\w+|serve|make|create)\b", t):
        return False
    if ogni:
        return True
    return bool(re.search(r"\b(?:tabell|cartell[oi]|cartellin|cartellon|prospett|matrice|griglia|registr|chart|table|matrix|sign|locandin)", foglio[0]) or re.search(_PIATTO, re.sub(_ALLERGENE, " ", t)))


def _dove(piatti_: list[str], quanti: int = 6) -> str:
    return ", ".join(piatti_[:quanti]) + (f" e altri {len(piatti_) - quanti}" if len(piatti_) > quanti else "")


def nota(testi: dict[str, str], chiesto) -> str:
    """Il conto gia' fatto, sotto ai documenti letti."""
    if not vuole(chiesto):
        return ""
    c = conta(testi)
    if len(c["piatti"]) < 2:
        return ""
    righe, mancano = [], {}
    for prodotto, dove in c["schede_mancanti"].items():
        for p in dove:
            mancano.setdefault(p, []).append(prodotto)
    for p, aa in list(c["piatti"].items())[:MASSIMO_PIATTI]:
        detti = ", ".join(f"{s} {a} ({re.sub(r' .scheda.$', ', scheda', c['perche'][p, a])})" for a, s in aa.items())
        righe.append(f"- {p}: {detti or 'nessuno dei 14 fra gli ingredienti scritti'}" + (f" — DA CONFERMARE, manca la scheda di: {_dove(mancano[p])}" if p in mancano else ""))
    fuori = "\n\nALLERGENI DEI PIATTI, gia' contati da un programma parola per parola (ricette e schede): copia questi nella tabella, non rifarli.\nX = lo contiene, T = solo tracce; le altre caselle restano vuote.\n" + "\n".join(righe)
    if len(c["piatti"]) > MASSIMO_PIATTI:
        fuori += f"\n(altri {len(c['piatti']) - MASSIMO_PIATTI} piatti non sono in questo conto: fai prima questi, e dillo all'utente)"
    if c["schede_mancanti"]:
        fuori += "\nPRODOTTI COMPRATI DI CUI MANCA LA SCHEDA: " + "; ".join(f"{k} (in {_dove(v)})" for k, v in list(c["schede_mancanti"].items())[:40]) + ". Quello che contengono non si sa: non indovinare: lascia la casella da confermare (un «?», non vuota: vuota vorrebbe dire che non c'e') e dillo all'utente."
    if dubbi := [(k, v) for k, v in c["dubbi_dove"].items() if k not in c["schede_mancanti"]]:
        fuori += "\nIN DUBBIO, dal ricettario non si capisce: " + "; ".join(f"{k} (in {_dove(v['piatti'], 3)}: {'non si sa che cosa c' + chr(39) + 'e dentro' if len(v['allergeni']) > 8 else 'forse ' + ', '.join(v['allergeni'])})" for k, v in dubbi[:40]) + ". Non metterli come certi e non darli per assenti: dillo all'utente, che guardi l'etichetta."
    if c["non_riconosciuti"]:
        fuori += "\nINGREDIENTI CHE IL PROGRAMMA NON CONOSCE, guardali tu: " + "; ".join(f"{k} (in {_dove(v, 3)})" for k, v in list(c["non_riconosciuti"].items())[:30]) + "."
    return fuori


# ---------------------------------------------------------------- la tabella che sta per consegnare
_LEGENDA = re.compile(r"(?:^|[\s«\"'(,;|])(?P<s>\([a-z]{1,2}\)|[^\s\w(),.;:|=«»\"']{1,2}|[A-Za-z]{1,2})[»\"')]?\s{0,2}(?P<u>[=:→–-])?\s{0,2}(?:dove |se |quando )?(?:l'|un )?(?:allergene )?(?:(?:c'e|ci sono|e|solo|possibil\w|presenza di|presenza in) ){0,3}(?P<che>tracce|contiene tracce|puo contenere|possono|contaminazion|contiene|present|ingredient|assent|non contiene|non present|da confermare|da verificare|manca|scheda)")


def _le_tabelle(a: dict) -> tuple[list[list[list]], list[str]]:
    """(le tabelle, le altre scritte) di quello che sta per creare."""
    tabelle, scritte = [], [str(a.get("titolo") or ""), str(a.get("testo") or "")]

    def righe(x):
        if not isinstance(x, (list, tuple)):
            return
        x, nomi = list(x)[:1500], []
        fuori = []
        for r in x:
            if isinstance(r, dict):
                if not nomi:
                    nomi = list(dict.fromkeys(k for y in x if isinstance(y, dict) for k in y))[:80]
                    fuori.append(nomi)
                fuori.append([r.get(k) for k in nomi])
            elif isinstance(r, (list, tuple)):
                fuori.append(list(r)[:80])
            elif isinstance(r, str) and "|" in r:
                fuori.append([c.strip() for c in r[:4000].strip().strip("|").split("|")][:80])
        if fuori:
            tabelle.append(fuori)

    righe(a.get("tabella"))
    righe(a.get("righe"))
    for k, dentro in (("fogli", "righe"), ("sezioni", "tabella")):
        for f in (a.get(k) if isinstance(a.get(k), list) else [])[:60]:
            if isinstance(f, dict):
                righe(f.get(dentro) or f.get("righe") or f.get("tabella"))
                scritte += [str(f.get("titolo") or ""), str(f.get("testo") or "")[:20_000]]
    for t in scritte[1:60]:   # una tabella scritta a mano nel testo: «| Piatto | Glutine | …»
        if t.count("|") > 12:
            righe([r for r in t.split("\n") if "|" in r and not re.fullmatch(r"[\s|:-]{3,400}", r)])
    return tabelle, scritte


def _legenda(scritte: list[str]) -> dict[str, str]:
    fuori = {}
    for t in scritte:
        for m in _LEGENDA.finditer(liscio(_dritto(t[:20_000]))):
            if m["s"].strip("()").isalpha() and not m["u"]:
                continue
            fuori.setdefault(m["s"], "T" if re.match(r"tracce|contiene tr|puo|poss|contam", m["che"]) else "" if re.match(r"assent|non ", m["che"]) else "?" if re.match(r"da |manca|scheda", m["che"]) else "X")
    return fuori


def _casella(v, legenda: dict[str, str], stella: str) -> str | None:
    """Che cosa dice una casella: X, T, "" (non c'e'), "?" (da confermare). None = non si capisce, e allora si tace."""
    if v is None or isinstance(v, bool):
        return "X" if v else ""
    p = liscio(_dritto(v)).strip()
    if p in legenda:
        return legenda[p]
    p = p.strip(" .,()[]\n")
    if p in ("", "-", "–", "—", "/", "no", "n", "0", "0.0", "assente", "nessuno", "niente", "non contiene", "non presente", "(vuota)", "vuota", "_"):
        return ""
    if re.match(r"(?:non contiene|assente|no)\b(?!.{0,20}tracc)", p):
        return ""
    incerta = bool(re.search(r"\?|conferm|verific|controll|manca|n\.? ?d\b|dubbi|non si sa", p))
    if re.match(r"(?:t|tr|tracce|possibil\w|puo contenere|pc|solo tracce|no\W{1,3}(?:solo )?tracce)(?!\w)", p):
        return "T?" if incerta else "T"
    if re.match(r"(?:x|si|s|yes|contiene|presente|1|1\.0|c)(?!\w)|[✓✔☑✗✘✕✖×●■⬤⚫◆🔴✅❌]", p):
        return "X?" if incerta else "X"
    if p[:1] in "*○◦◯△":
        return stella
    return "?" if incerta or "scheda" in p else None


def sbagliata(a: dict, conto: dict) -> str:
    """Le caselle diverse dal conto, in una frase: «Insalata di mare / Sedano: manca la X (sedano); …». "" = giusta, o non e' quella tabella."""
    if not isinstance(a, dict) or not (conto or {}).get("piatti"):
        return ""
    tabelle, scritte = _le_tabelle(a)
    nomi = {_chiave_piatto(p): p for p in conto["piatti"]}
    lette, colonne, tutte_capite = {}, set(), True

    @lru_cache(maxsize=4096)
    def quale(c: str) -> str:
        """Il piatto di una riga: anche «Insalata di mare (con maionese)»."""
        k = _chiave_piatto(_titolo(c)) or _chiave_piatto(c)
        if not k or k in nomi:
            return nomi.get(k, "")
        vicini = [p for n, p in nomi.items() if len(n) > 4 and k.startswith(n + " ") or len(k) > 4 and n.startswith(k + " ")]
        return vicini[0] if len(vicini) == 1 else ""
    for righe in tabelle:
        for i, r in enumerate(righe[:8]):
            dove = {}
            for j, c in enumerate(r):
                if (x := _allergene(c)) and x not in dove.values():
                    dove[j] = x
            if len(dove) > 5:
                break
        else:
            continue
        corpo = righe[i + 1:]
        altre = [j for j in range(min(80, max(map(len, righe)))) if j not in dove][:8]
        trovati = {j: sum(bool(quale(str(x[j] or "")[:200])) for x in corpo if j < len(x)) for j in altre}
        if not trovati or not max(trovati.values()):
            continue
        sua = max(trovati, key=trovati.get)
        tutte_capite &= all(not str(r[j] or "").strip() or j == sua or re.match(r"(?:piatt|nome|ricett|note|ingredient|n\b|n\.|categor|prezz|sched|legenda|allergen|da conf|prodott|altro|tipo|pietanz|tracce|dubbi|portat)", liscio(str(r[j])).strip()) for j in altre if j < len(r))
        legenda = _legenda([*scritte, *(str(c) for x in [*righe[:i], *corpo] if sum(bool(str(c or "").strip()) for c in x) < 4 for c in x if c and len(str(c)) > 5)])
        segni = {liscio(str(x[j])).strip() for x in corpo for j in dove if j < len(x) and x[j] is not None}
        stella = "T" if any(s[:1] in "x✓✔●■⬤" and s for s in segni) or "si" in segni else "X"
        colonne |= set(dove.values())
        for x in corpo:
            if sua < len(x) and (p := quale(str(x[sua] or "")[:200])):
                for j, al in dove.items():
                    lette.setdefault(p, {}).setdefault(al, _casella(x[j] if j < len(x) else "", legenda, stella))
    if not lette:
        return ""
    manca, dubbi = {}, {}
    for prodotto, dove in (conto.get("schede_mancanti") or {}).items():
        certi, tracce, forse = _di(prodotto)
        for p in dove:
            manca.setdefault(p, []).append(prodotto)
            if not _NON_SI_SA.search(prodotto):
                dubbi.setdefault(p, set()).update(certi, tracce, forse)   # «pane per hamburger» senza scheda: la X sul glutine non se l'e' inventata, e non si fa togliere
    for nome, d in (conto.get("dubbi_dove") or {}).items():
        if nome not in (conto.get("schede_mancanti") or {}):
            for p in d["piatti"]:
                dubbi.setdefault(p, set()).update(d["allergeni"])
    ignoti = {p: n for n, dove in (conto.get("non_riconosciuti") or {}).items() for p in dove}
    guai, senza_colonna = [], {}
    for p, caselle in lette.items():
        giusti = conto["piatti"][p]
        certi, tracce, forse = _di(p)
        dubbi.setdefault(p, set()).update(certi, tracce, forse)   # quello che si capisce dal nome del piatto non si fa togliere
        for al in ALLERGENI:
            serve, c_e = giusti.get(al, ""), caselle.get(al, "")
            if al not in caselle:
                if serve and al not in colonne and tutte_capite:
                    senza_colonna.setdefault(al, []).append(p)
                continue
            if c_e is None or c_e.rstrip("?") == serve and c_e != "?":
                continue
            perche = (conto.get("perche") or {}).get((p, al), "")
            if serve:
                detto = f"manca la {serve}" if c_e in ("", "?") else "c'è una T e ci vuole la X" if serve == "X" else "c'è una X e ci vuole la T, sono solo tracce"
                if serve == "T" and c_e[:1] == "X" and al in dubbi.get(p, ()):
                    continue
                guai.append((c_e not in ("", "?"), f"{p} / {al}: {detto}" + (f" ({perche})" if perche else "")))
            elif c_e.endswith("?") or al in dubbi.get(p, ()):
                continue
            elif p in manca:
                guai.append((True, f"{p} / {al}: c'è una {c_e} e non va, non si può sapere: manca la scheda di {_dove(manca[p], 3)}, scrivi «da confermare»"))
            elif p in ignoti:
                guai.append((True, f"{p} / {al}: c'è una {c_e}, ma negli ingredienti scritti non si vede ({ignoti[p]}?): se non sai da dove viene, toglila"))
            else:
                guai.append((True, f"{p} / {al}: c'è una {c_e} e non va"))
    guai = [(False, f"manca la colonna {al}, che serve a {_dove(pp, 4)}") for al, pp in senza_colonna.items()] + guai
    guai.sort(key=lambda x: x[0])   # prima quelli che mancano: sono i piu' pericolosi
    return "; ".join(g for _d, g in guai[:MASSIMO_CASELLE]) + (f"; e altre {len(guai) - MASSIMO_CASELLE} caselle" if len(guai) > MASSIMO_CASELLE else "")


# ---------------------------------------------------------------- la tabella che c'e' gia', da finire
def chiamate(testi: dict[str, str], conto: dict, chiesto) -> list[tuple[str, dict]]:
    """Le righe vuote della tabella dell'utente, pronte da scrivere: X e T coi suoi segni, e «?» dove manca la scheda (una casella vuota direbbe che l'allergene non c'e'). [] = non c'e' una tabella cosi', o e' gia' piena."""
    if not vuole(chiesto) or len(conto.get("piatti") or {}) < 2:
        return []
    nomi = {_chiave_piatto(p): p for p in conto["piatti"]}
    non_si_sa: dict[str, set[str]] = {}
    for dove in (conto.get("schede_mancanti") or {}).values():
        for p in dove:
            non_si_sa.setdefault(p, set()).update(ALLERGENI)
    for nome, d in (conto.get("dubbi_dove") or {}).items():
        if nome not in (conto.get("schede_mancanti") or {}):
            for p in d["piatti"]:
                non_si_sa.setdefault(p, set()).update(d["allergeni"])
    trovate = []
    for dove, testo in list((testi or {}).items())[:80]:
        if not str(dove).lower().endswith((".xlsx", ".xlsm")):
            continue
        for pezzo in re.split(r"(?m)^(?=\[Foglio: )", str(testo or "")[:400_000]):
            foglio = re.match(r"\[Foglio: ([^\n]{1,60})\]", pezzo)
            righe = [[c.strip() for c in r.split(" | ")] for r in pezzo.split("\n") if " | " in r][:600]
            testa = next((i for i, r in enumerate(righe[:8]) if len({x for c in r if (x := _allergene(c))}) > 5), None)
            if not foglio or testa is None:
                continue
            capo = righe[testa]
            colonne = {}
            for c in capo:
                if x := _allergene(c):
                    colonne.setdefault(x, c)
            k = max(range(len(capo)), key=lambda j: sum(len(r) > j and _chiave_piatto(r[j]) in nomi for r in righe[testa + 1:]))
            if capo[k] in colonne.values() or len(set(capo)) != len(capo) or not capo[k] or capo[k] in _VUOTA:
                continue
            segni, vuote = {"X": [], "T": []}, []
            for r in righe[testa + 1:]:
                if len(r) != len(capo) or not (p := nomi.get(_chiave_piatto(r[k]))):
                    continue
                sue = {al: r[capo.index(c)] for al, c in colonne.items()}
                if all(v in ("", "(vuota)") for v in sue.values()):
                    vuote.append((r[k], p))
                else:
                    for al, v in sue.items():
                        if v not in _VUOTA and (s := conto["piatti"][p].get(al)) and len(v) < 12:
                            segni[s].append(v)
            if not vuote or len({n for n, _p in vuote}) != len(vuote):
                continue
            x, t = (max(set(segni[s]), key=segni[s].count) if segni[s] else s for s in "XT")
            if x == t:
                x, t = "X", "T"
            da_scrivere = []
            for nome, p in vuote:
                riga = {capo[k]: nome}
                for al, c in colonne.items():
                    if s := conto["piatti"][p].get(al):
                        riga[c] = (x if s == "X" else t)
                    elif al in non_si_sa.get(p, ()):
                        riga[c] = "?"
                if len(riga) > 1:
                    da_scrivere.append(riga)
            if da_scrivere:
                trovate.append(("pc_foglio", {"file": str(dove), "foglio": foglio[1].strip(), "che": "compila", "righe": da_scrivere}))
    return trovate if len(trovate) == 1 else []   # due tabelle uguali: quale, lo decide l'AI


def fermo(stato: dict, a: dict) -> str:
    """Sta per scrivere una tabella con delle caselle diverse dal conto: due volte al massimo, e mai la stessa chiamata due volte."""
    if not (conto := stato.get("allergeni_contati")) or stato.get("allergeni_detti", 0) >= 2 or not isinstance(a, dict):
        return ""
    uguale = repr(sorted((k, repr(v)) for k, v in a.items() if k in ("fogli", "tabella", "sezioni", "righe", "testo")))[:200_000]
    if stato.get("allergeni_gia") == uguale or not (no := sbagliata(a, conto)):
        return ""
    stato["allergeni_detti"], stato["allergeni_gia"] = stato.get("allergeni_detti", 0) + 1, uguale
    return f"NON SCRITTO ANCORA: nella tabella degli allergeni ci sono caselle diverse da quello che dicono le ricette e le schede. {no} Uno sbaglio qui fa male a qualcuno: correggile e rifai la stessa chiamata."
