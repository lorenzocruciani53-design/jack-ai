"""«Mio nipote è allergico alla frutta secca: le ricette che può mangiare me le copi in una cartella?» (1/1/2027).

Provando Jack con un'AI vera: ha letto sedici ricette, ha scritto che escludeva le tagliatelle col pesto di pistacchi, e le ha copiate fra quelle buone. Con un'allergia non ci si affida a chi legge in fretta: le parole
le cerca il programma, riga per riga.
- vietati():  che cosa non puo' mangiare, dalle parole dell'utente (allergie, intolleranze, celiachia, vegetariani e vegani): le parole sicure e quelle che di solito ne contengono;
- cerca():    in un testo, le righe dove c'e'. «Noce di vitello», «una noce di burro», «latte di riso», «senza uova» non contano,
              e «farina (senza glutine)» nemmeno: l'esenzione vale per la parola che le sta accanto, nella stessa voce. Nel dubbio e' «da guardare», mai pulita;
- nota():     sotto ai documenti letti: in quali c'e', con la riga, in quali forse, in quali niente;
- fermo():    sta per mettere fra quelli buoni un documento dove c'e' scritto: quello resta fuori, e si dice. Solo nella raccolta di quelle che puo' mangiare: il modulo della mensa che l'utente ha chiesto passa, e la stessa chiamata rifatta passa sempre;
- manca():    nella risposta sta fra quelle che puo' mangiare: la si fa ricontrollare, una volta.
Non decide che una cosa e' sicura: dice dove c'e' scritto. Le etichette dei prodotti le guarda una persona."""
from __future__ import annotations

import fnmatch
import re

from . import estranei

_I = re.IGNORECASE

# la pasta col suo nome, e quella che si fa anche senza grano
_PASTE = (r"(?:spaghett|vermicell|bucatin|tagliolin|tagliatell|tonnarell|strozzapret|cavatell|capellin|rigaton|fusill|maccheron|pennett|ditalin|paccher|cannellon|orecchiett|trofiett|trenett|bavett|reginett|mafaldin|garganell|scialatiell|pizzoccher|agnolott|cappellett|cappellacc|tortellin|tortellon|raviol|culurgion|"
          r"linguin|lasagnett|passatell|maltagliat|pappardell|fettuccin|anellett|quadrucc|tortiglion|cas[ae]recc|sedanin|conchiglion)\w{1,4}|trofi[ae]|penne|lasagn[ae]|ditali|zit[ei]|pici|bigoli|malloreddus|cavatappi|mezze maniche|risoni|pastina|fregol[ae]|fregula|noodles|ramen|udon|conchigli[ae](?! (?:di (?:san|mare)|sant))")
_SENZA_GRANO = r"(?:riso|mais|ceci|lenticchi[ae]|legumi|piselli|quinoa|teff|sorgo|amaranto|miglio|manioca|tapioca|soia|patate|castagn[ae]|cocco|mandorl[ae]|nocciol[ae]|noci|pistacchi[oi]?|carrub[ae]|guar|lupini|canapa|konjac|zucca|grano saraceno)"
_ANCHE_GRANO = r"(?! di (?:mais|patate|castagn[ae]|ceci|soia|mandorl[ae]|nocciol[ae]|cocco|legumi|lenticchie|quinoa|piselli|zucca)\b)"   # il pane di mais quasi sempre ha anche la farina: «forse»
_LATTICINI = (r"latte|lattosio|burro|panna|formagg\w+|mozzarell\w+|parmigiano|parmesan|reggiano|grana(?: padano)?|pecorino|ricott\w+|mascarpone|yogh?o?urt|besciamella|b[eé]chamel|gorgonzola|stracchino|stracciatella|fontina|provol\w+|scamorz\w+|caprin[oi]|feta|emmenth?al\w*|gruy[eè]re|groviera|brie|camembert|roquefort|robiol\w|crescenza|certosa|"
              r"taleggio|asiago|montasio|edam|gouda|cheddar|halloumi|caciott\w|caciocavallo|cacioricotta|cacio|burrat\w|fior ?di ?latte|sottilett\w|squacquerone|squaquerone|casatella|giuncata|primo ?sale|quark|skyr|latticello|kefir|caseina|siero di latte|ghi|ghee|cr[eèé]me fra[iî]che|panna cotta|dulce de leche|cheesecake|tiramis[uù]|tzatziki|nutella|cappuccin[oi]|caff[eè] ?latte|caffell?atte|salsa (?:olandese|bernese)|hollandaise|crema (?:inglese|catalana|chantilly)|cr[eèé]me (?:br[uû]l[eé]e|caramel)|polenta (?:concia|uncia)|"
              r"gelat[oi]|crema pastic(?:c?i?e|ce)ra|philadelphia|milk|butter|cream|cheese|whey|buttermilk|custard")
_LATTICINI_FORSE = r"crem[ae] (?:spalmabil[ei]|(?:di |al |alla |alle |ai |all['’])?(?:nocciol\w|gianduia|gianduja|pistacch\w+|mandorl\w|cacao|cioccolat\w|whisky|limone|caff[eè]|vaniglia))|(?:crema|salsa) gianduia|gianduia|gianduja|gianduiott[oi]|quiche|souffl[eèé]|gratin\w{0,4}|budin[oi]|semifredd[oi]|pancakes?|waffles?|muffins?|pesto|cioccolat\w+|biscott[oi]|pasta (?:sfoglia|frolla|bris[eé]e)|brioche|croissants?|margarina|pur[eèé]|prosciutto cotto|wurstel|dado|pan ?carr[eèé]|caramello|mou|toffee|cr[eê]pes?|crespelle|bign[eè]|profiterol\w*"
_COPPA = r"(?<!\bla )(?<!della )(?<!alla )coppa"   # il salume; «riempite la coppa» e' da guardare, e «in una coppa» non lo e' mai (_NON_PER)

# gruppo: (come lo dice chi ne parla, le parole che lo sono, quelle che di solito ne contengono)
_GRUPPI = {
    "frutta secca": (r"frutta (?:secca|a guscio)|noc(?:e|i)|nocciol[ae]|mandorl[ae]|pistacchi[oi]?|anacard[oi]|(?:tree )?nuts?|walnuts?|hazelnuts?|almonds?|pistachios?|cashews?",
                     r"noc[ei]|gherigli\w?|nocciol[ae]|nocciolat[oaie]|mandorl\w+|pistacch\w+|anacard[oi]|pecan|macadamia|gianduia|gianduja|gianduiott[oi]|nutella|rocher|marzapane|pasta reale|amarett[oi]|torron[ei]|torroncin[oi]|pralin\w+|frangipane|orzata|nocino|dukkah|ricciarell[oi]|cantucc\w+|baci di dama|granella(?! di (?:zucchero|cioccolato|cocco))|"
                     r"walnuts?|hazelnuts?|almonds?|pistachios?|cashews?|pecans?|macadamias?|marzipan|praline|nougat|frutta (?:secca|a guscio)|tree nuts",
                     r"pesto|pinoli|(?<!\w )croccante(?= sbriciol| trit)|(?<!olio di )(?<!semi di )arachid\w+|noccioline|(?:di|del|il|col|un|con) croccante(?=\s*(?:$|[,;.)]|sbriciol|trit|a pezz|alle|di (?:noc|mand|sesamo)))|mortadella|mu[eë]sli|granola|crema spalmabile|cioccolat\w+|panforte|panpepato|pampepato|pandoro|panettone|colomba pasquale|cannoli|cassata|strudel|romesco|creme? di nocciola|nuts?|baklava|biscott[oi]"),
    "arachidi": (r"arachid[ei]|noccioline|peanuts?", r"arachid\w+|noccioline|peanuts?|satay", r"olio di semi(?! di (?:girasole|mais|lino|soia|sesamo))|frutta secca|mu[eë]sli|cioccolat\w+|nuts?"),
    "latte": (r"latte|latticini|formaggi[oi]?|caseina|proteine del latte|milk|dairy", _LATTICINI, _LATTICINI_FORSE),
    "lattosio": (r"lattosio|lactose", _LATTICINI, _LATTICINI_FORSE),   # non lo digerisce: il latte delattosato gli va bene. Chi e' allergico al latte no
    "uova": (r"uov[ao]|eggs?", r"uov[aoe]|tuorl[oi]|album[ei]|maionese|mayonnaise|frittat[ae]|omelett\w*|mering\w+|macarons?|zabaione|zabaglione|crema (?:pastic(?:c?i?e|ce)ra|inglese)|savoiardi|carbonara|aioli|salsa (?:olandese|bernese|tartara)|hollandaise|cr[eèé]me (?:caramel|br[uû]l[eé]e)|souffl[eèé]|quiche|eggs?|eggnog|mayo|custard",
             r"(?:tagliatell|pappardell|fettuccin|tagliolin|tonnarell|garganell|maltagliat|tortellin|raviol|agnolott|cappellett|passatell)\w{1,4}|pasta (?:fresca|frolla|all[’']uovo)|brioche|biscott[oi]|cotolett\w+|impanat\w+|panat\w+|polpett\w+|pan di spagna|lasagn[ae]|gnocchi|crespelle|cr[eê]pes?|pancakes?|waffles?|muffins?|plum ?cakes?|ciambell\w+|bign[eè]|profiterol\w*|insalata russa|tiramis[uù]|zuppa inglese|semifreddo|surimi|gelato"),
    "glutine": (r"glutine|celiac[oaih]\w*|celiachi[ae]|frumento|grano|gluten|wheat|coeliac",
                rf"farin[ae]|pane{_ANCHE_GRANO}|panini?{_ANCHE_GRANO}|pangrattato|pan grattato|panure|panko|pan ?(?:carr[eèé]|bauletto|brioche)|pasta|pastafrolla|pastasfoglia|sfogli[ae](?! di)|frolla|bris[eèé]e?|semola|semolino|cous ?cous|farro|orzo|orzotto|segale|kamut|spelta|triticale|crusca|seitan|bulgur|grano|frumento|crostin[oi]|crostoni|bruschett[ae]|grissin[oi]|biscott[oi]{_ANCHE_GRANO}|frollin[oi]|"
                rf"wafers?|fette biscottate|pizz[ae]{_ANCHE_GRANO}|focacci[ae]{_ANCHE_GRANO}|baguettes?|ciabatt[ae]|toast|tramezzin\w|savoiardi|pan di spagna|gnocch\w{{1,5}}{_ANCHE_GRANO}|besciamella|b[eé]chamel|{_PASTE}|(?:\d+\s?(?:g|gr|grammi|kg|hg|ett[oi])\.? (?:di )?|pasta (?:tipo |formato )?\(?)farfalle|farfalle(?=[ ,:(]{{1,3}}(?:\d|pasta|al |alla |ai |con ))|"
                r"piadin[ae]|crackers?|fr[ei]sell[ei]|taralli|tarallucci|brioche|cornetti?|croissants?|vol[- ]au[- ]vent|birra|lievito madre|flour|bread|wheat|barley|rye|breadcrumbs|couscous",
                r"salsa di soia|dado|polpett\w+|impanat\w+|panat\w+|pastella|tempura|cotolett\w+|crocchett\w+|suppl[iì]|arancin[ei]|pane|panini?|biscott[oi]|pizz[ae]|focacci[ae]|gnocch\w{1,5}|farfalle(?! di (?:zucchero|cioccolat|ostia|carta|pasta di zucchero))|in crosta|crosta (?:di pane|croccante)|crostat[ae]|crespelle|cr[eê]pes?|tortill\w+|pancakes?|waffles?|muffins?|plum ?cakes?|ciambell\w+|strudel|bign[eè]|profiterol\w*|cannoli|bab[aà]|krapfen|cheesecake|tiramis[uù]|"
                r"cereali|soba|amido|malto|avena|wurstel|salsicci\w+|soy sauce|lievito(?! di birra| madre)"),
    "pesce": (r"pesce|fish", r"pesce|pesci|tonno|tonnat[oaie]|salmone|acciug\w+|alici|alice(?= (?:sott|sala|marin|fresc))|merluzzo|baccal[aà]|stoccafisso|branzino|orat[ae]|sgombr[oi]|sardin[ae]|sarde|trot[ae]|platessa|sogliol[ae]|nasello|pesce spada|spigol[ae]|cernia|trigli[ae]|dentice|cefalo|ricciola|sarago|halibut|pangasio|persico|palombo|anguill[ae]|capitone|gallinell[ae](?! (?:d['’]acqua|ruspant|da cortile|novell))|scorfan[oi]|romb[oi]|ombrin[ae]|lampug[ah]e?|palamit[ae]|muggin[ei]|storione|aring[ah]\w?|rana pescatrice|coda di rospo|"
              r"bottarga|caviale|colatura|cacciucco|bagna c[aà]u?da|sushi|sashimi|surimi|nam pla|fish|tuna|salmon|anchov\w+|cod|haddock|trout|herrings?|mackerel|sardines?|sea ?bass|swordfish", r"frutti di mare|(?:insalata|misto|zuppa|fritto|antipasto) (?:di )?(?:mare|misto)|(?:alla )?pescatora|paranza|paella|brodetto|puttanesca|caesar|worcester\w*"),
    "crostacei": (r"crostace[oi]|gamber\w+|shellfish|shrimps?|prawns?", r"gamber\w+|scamp[oi]|aragost\w+|granchi\w?|gran[cs]eol\w|canocchi[ae]|astic[ei]|mazzancoll\w+|crostace[oi]|cicale di mare|surimi|bisque|shrimps?|prawns?|lobster|crab|langoustines?|crayfish", r"frutti di mare|misto mare|(?:insalata|fritto|antipasto) (?:di )?(?:mare|misto)|(?:alla )?pescatora|zuppa di pesce|cacciucco|paella|scoglio"),
    "molluschi": (r"mollusch[oi]|cozz[ae]|vongol[ae]|frutti di mare", r"cozz[ae]|vongol[ae]|calamar\w+|polp[oi]|polip[oi]|polipett[oi]|seppi[ae]\w?|seppiolin[ae]|totan[oi]|ostric\w+|capp?esant[ae]|conchiglie di san \w+|moscardin[oi]|tellin[ae]|cannolicch[io]{1,2}|fasolari|mollusch[oi]|lumach[ei]|frutti di mare|mussels?|clams?|scallops?|oysters?|squid|octopus", r"nero di seppia|misto mare|(?:insalata|fritto|antipasto) (?:di )?(?:mare|misto)|(?:alla )?pescatora|zuppa di pesce|cacciucco|paella|scoglio"),
    "soia": (r"soia|soya?", r"soia|tofu|edamame|miso|tempeh|soya?|tamari|shoyu|teriyaki|natto", r"dado|burger vegetal\w|margarina|cioccolat\w+"),
    "sesamo": (r"sesamo|sesame", r"sesamo|tahin\w?|sesame|hummus|gomasio|za['’]?atar", r"grissini|burger buns|panini? (?:da|per) hamburger|falafel|halva"),
    "sedano": (r"sedano|celery", r"sedano|celery", r"dado|brodo|soffritto|minestron[ei]|rag[uù]"),
    "senape": (r"senape|mustard", r"senape|mostarda|mustard|dijon", r"maionese|curry|vinaigrette"),
    "maiale": (r"maiale|suino|pork", rf"maiale|suin[oi]|prosciutt\w+|salam[ei]|salamin[oi]|salamell[ae]|salumi|affettati misti|salsicci\w+|pancett\w+|speck|guanciale|lardo|strutto|mortadella|cotechin\w|zampone|porchetta|culatello|{_COPPA}|capp?ocoll[oi]|capicoll[oi]|lonz[ae]|lonzin[oi]|arista|finocchiona|soppressat[ae]|ventricina|cotic[ah]e?|cotenn[ae]|ciccioli|['’]?nduja|pork|bacon|ham",
               r"wurstel|rag[uù]|macinat\w+|carne|polpett\w+|carbonara|amatriciana|gelatina|colla di pesce|coppa|costine|stinco"),
    "carne": (r"carne|meat", rf"carn[ei]|manzo|vitello|vitellone|pollo|galletto|gallina|cappone|tacchino|faraona|anatra|quagli[ae]|maiale|prosciutt\w+|salam[ei]|salamin[oi]|salamell[ae]|salumi|affettati misti|salsicci\w+|pancett\w+|speck|guanciale|wurstel|rag[uù]|agnello|abbacchio|capretto|coniglio|cinghiale|capriolo|cervo|lepre|lardo|strutto|mortadella|bresaola|{_COPPA}|capp?ocoll[oi]|capicoll[oi]|"
              r"lonz[ae]|lonzin[oi]|arista|culatello|porchetta|finocchiona|soppressat[ae]|ciccioli|['’]?nduja|zampone|ossobuco|ossibuchi|arrosticin[oi]|polpett\w+|macinat\w+|bistecc\w+|cotolett\w+|hamburger|scaloppin\w|trippa|fegat\w+|brodo di (?:carne|pollo|manzo|gallina)|cotechin\w|beef|chicken|pork|bacon|ham|turkey|lamb|veal|meat",
              r"brodo(?! vegetale| di (?:verdur\w|pesce))|dado|sugo|arrosto|spezzatino|carpaccio|tartare|stinco|costine|coppa|gelatina|carbonara|amatriciana|parmigiano"),
    "miele": (r"miele", r"miele|honey|idromele", r"torron[ei]|panforte"),
    "frutta": (r"frutta(?! (?:secca|a guscio))|fruit", r"frutta(?! (?:secca|a guscio|martorana))|macedoni[ae]|fruits?", r"marmellat\w+|confettur\w+|succo (?:di|d['’]) ?\w+|mel[ae]|per[ae]|pesca|pesche|albicocc\w+|fragol\w+|ciliegi?e|ciliegia|kiwi|banan[ae]|aranc[ei]|arancia|limon[ei]|mandarin[oi]|ananas|mango|uva|fichi|prugn[ae]|melon[ei]|anguria|lampon[ei]|mirtill[oi]|ribes"),
    "frutti di bosco": (r"frutti (?:di bosco|rossi)|berries", r"frutti (?:di bosco|rossi)|lampon[ei]|mirtill[oi]|mor[ae]|ribes|fragol\w+|(?:straw|blue|rasp|black)?berr(?:y|ies)", r"marmellat\w+|confettur\w+|sciroppo"),
}
_PAROLE_DI_TUTTI = "|".join(f"(?:{g[0]})" for g in _GRUPPI.values())
# e' allergico solo alle noci: quali parole sono proprio quelle. «nocciol» prima di «noc»
_UNA_PER_UNA = {"nocciol": r"nocciol[ae]|nocciolat[oaie]|gianduia|gianduja|gianduiott[oi]|nutella|rocher|hazelnuts?|baci di dama", "noc": r"noc[ei]|gherigli\w?|nocino|walnuts?", "mandorl": r"mandorl\w+|marzapane|pasta reale|amarett[oi]|orzata|ricciarell[oi]|cantucc\w+|frangipane|almonds?|marzipan", "pistacch": r"pistacch\w+|pistachios?", "anacard": r"anacard[oi]|cashews?",
                "walnut": r"noc[ei]|walnuts?", "hazelnut": r"nocciol[ae]|nutella|hazelnuts?", "almond": r"mandorl\w+|marzipan|almonds?", "pistachio": r"pistacch\w+|pistachios?", "cashew": r"anacard[oi]|cashews?"}
_CHI = re.compile(r"\b(?:(?:allergic|intollerant)[oaieh]{1,2}|allergi[ae]|intolleranz[ae])\s+(?:(?:grav\w+|fort\w+|seri\w+|anche|molto|solo|soprattutto|specialmente|purtroppo|invece|pure)\s+){0,2}(?:all['’]|(?:allo|alla|agli|alle|verso|ad|al|ai|a)\b)\s{0,2}(?P<cosa>[^.;!?\n]{2,160})|"
                  r"\b(?:allergic to|allergy to|intolerant to)\s+(?P<cosa2>[^.;!?\n]{2,160})|\b(?P<dieta>celiac[oai]|celiachia|coeliac|celiac disease|vegan[oaie]?|vegetarian[oaie]?|(?:lactose|gluten) intolerant|nut allergy|(?:non (?:pu[oò]|possono|posso|deve) mangiare|non mangi(?:a|ano|o))\s+(?P<cosa3>[^.;!?\n]{2,80}))", _I)
_BASTA_QUI = re.compile(r"\b(?:quindi|perci[oò]|per cui|e vorrei|e mi|mi (?:fai|dici|guardi|cerchi|prepari)|che non pu[oò]|ma (?:pu[oò]|non)|and i|so i)\b|,\s*(?=(?:non|e non|guard|fai|dimmi|mi)\b)|[,:]?\s*\b(?:a parte|tranne|eccetto|mentre|il resto|tutto il resto|perch[eé]|except|but)\b|,\s*(?:il|lo|la|le|i|gli|l')\s?\w+ (?:invece|pu[oò]|possono|continua|vanno?)\b|"
                        r"[,:]?\s*\b(?:(?:quali|quale|che|dimmi|cosa) (?:(?:delle|dei|di) (?:mie |miei |queste |questi )?)?(?:ricett|piatt|merend|men[uù]|cos[ae]|dolc|tort|primi|secondi|pranz|cen[ae]|gli |le |posso|puo|pu[oò]|possono)|what|which)", _I)
_CIBO = re.compile(r"\b(?:ricett\w+|men[uù]|piatt[oi]|mangi\w+|cucin\w+|ingredient\w+|merend\w+|dolc[ei]|tort[ae]|pranz\w+|cen[ae]|colazion\w|prodott[oi]|spesa|cib[oi]|aliment\w+|recipes?|meals?|dish(?:es)?|eat|food|ingredients?|snacks?|cakes?|mensa|buffet|catering)\b", _I)
_ELENCO_DI_PERSONE = re.compile(r"\b(?:chi (?:è|e['’]|sono|ha)|quali (?:bambin|ospit|invitat|alunn|client|person|ragazz)\w+|quant[ie] (?:bambin|ospit|invitat|alunn|person|sono)\w*|who is|who are)\b[^.?!\n]{0,40}\b(?:allergi|intolleran|celiac|vegan|vegetarian)", _I)

_NO = r"(?:senza|priv[oaie] di|non contiene|non contengono|zero|no|free from|without|sin|ohne)"
_NIENTE = re.compile("|".join((
    r"\b(?:gluten|lactose|dairy|nut|egg|milk)[- ]free\b", r"\b(?:de)?lattosat[oaie]\b",
    r"\bnoc[ei](?: (?:abbondante|generosa|piccola|grossa|bella|scarsa|piccole|abbondanti))? (?:moscat[ae]|(?:di|d['’]) ?(?:vitello|manzo|bue|maiale|prosciutto|burro|margarina|strutto|lardo|sugna|panna|cocco|cola|capesant\w|tonno|spalla))\b", r"\bnoce? del(?:la)? (?:prosciutto|coscia)\b", r"\bnutmeg\b|\bcoconuts?\b|\bdoughnuts?\b|\bbutternut\b",
    r"\b(?:burro|margarina|strutto)\s?[:,(]?\s?(?:una|due|1|2)\s(?:piccol[ae] |bella )?noc[ei]\b(?! di)", r"\b(?:delle dimensioni|grand[ei]|gross[ae]|pezz[oi]) (?:come |quanto |di |d['’])?(?:di )?una (?:noce|nocciola|mandorla)\b", r"\ba mandorla\b|\b(?:color[ei]?|burro) nocciola\b")), _I)
_CIBO_DENTRO = re.compile(r"\b(?:burro|margarina|strutto|lardo|sugna|panna|vitello|manzo|bue|maiale|prosciutto|tonno|capesant\w)\b", _I)


def _di_che_e(m) -> str:
    """«Una noce di burro» non ha noci, ma il burro si': per chi e' allergico al latte passava per buona (2/1/2027)."""
    return f" {x[0]} " if (x := _CIBO_DENTRO.search(m[0])) else " "


# le verdure e il resto di cui si fanno polpette, bistecche e ragu' senza carne
_DI_VERDURA = (r"(?:soia|seitan|tofu|tempeh|legumi|cec[ei]|lenticchi[ae]|fagiol\w+|fav[ae]|pisell[oi]|verdur[ae]|ortaggi|melanzan[ae]|zucchin[ae]|zucca|spinac[io]|biet\w+|patat[ae]|carot[ae]|cavol\w+|broccol[oi]|verza|carciof[oi]|fungh[io]|fungo|porcin[oi]|barbabietol[ae]|rap[ae]|asparag[io]|porr[oi]|cipoll[ae]|peperon[ei]|pomodor[oi]|sedano rapa|cicori[ae]|ortich[ae]|"
               r"pan[ei]|ris[oi]|quinoa|miglio|avena|farro|orzo|bulgur|polenta|mais|cous ?cous|semolino|ricott[ae]|formaggi?o?|mozzarell[ae]|provola|uov[ao]|noc[ei]|nocciole|mandorle|tonno|pesce|merluzzo|salmone|baccal[aà]|alici|acciughe|sarde|gamber\w+|sepp[ie]\w?|polpo)")
_PIATTI = r"(?:carne|pollo|(?:ham)?burger|wurstel|nuggets|salsicc\w+|salam[ei]|salamin[oi]|rag[uù]|sugo|brodo|polpett\w+|cotolett\w+|bistecc\w+|scaloppin\w+|medaglion\w+|macinat\w+|spezzatin[oi]|arrost[oi]|straccett[oi]|carpacci[oi]?|tartare|kebab|bresaola|prosciutto|arrosticin[oi])"
_SENZA_CARNE = rf"\b{_PIATTI}(?:\s(?!con\b|e\b|di\b|al\w*\b|carne\b)[^\W\d_]{{3,14}})?\s(?:di|d['’])\s?{_DI_VERDURA}\b|\b{_PIATTI}\s(?:vegetal\w|vegan\w|vegetarian\w|veg)\b|\bsalam[ei] (?:dolc[ei]|turc[oa]|(?:di|al) (?:cioccolat\w+|cacao|biscott\w+|fichi))\b|\buova in trippa\b"
_UN_VASO = (r"\b(?:in|nella|dalla|sulla|ogni|ciascuna|per|una|a|stessa|grande)\s(?:(?:una|ogni|ciascuna|grande|ampia|piccola|bella|stessa|la)\s){0,2}coppa\b(?!\s(?:di (?:parma|testa|maiale|suino)|piacentin\w|stagionat\w|affettat\w|a fett\w|nostran\w))|"
            r"\bcoppa\s(?:(?:di|da|con|del|della)\s)?(?:gelat\w+|frutta|macedonia|champagne|spumante|panna|martini|vetro|cristallo|fragol\w+|crema|yogh?urt|vino|cocktail)\b")
# «latte di riso» per chi non puo' bere latte, «farina di mais» per il celiaco: solo per quel gruppo
# «di» e' quello di cui e' fatto, «alla» e' il gusto: il gelato alla nocciola e lo yogurt al cocco il latte ce l'hanno (2/1/2027: passavano per buoni a chi non lo puo' avere). Il gelato di nocciola e' sempre un gusto
_DI_PIANTA = r"(?:soia|riso|avena|cocco|mandorl\w|nocciol\w|noci|canapa|cacao|arachid\w|karit\w|anacard\w|pistacch\w|macadamia|farro|orzo|miglio|quinoa|pisell\w|castagn\w|sesamo)"
_DI_LATTE = (rf"\b(?!burro nocciola\b)(?:(?:latte|burro|panna|yogh?urt|formaggio|ricotta)\s+(?:di\s+|d['’]\s*){_DI_PIANTA}|latte\s+(?:soia|riso|avena|cocco|mandorl\w)|burro\s+(?:cacao|arachid\w|karit\w)|(?:panna|yogh?urt|formaggio|gelato|cappuccino|caff[eè] ?latte)\s+(?:(?:alla|di|con latte di)\s+)?soia|(?:gelato|crema)\s+di\s+(?:soia|riso|avena)|crema\s+di\s+(?:cocco|arachid\w)|"
             r"(?:latte|burro|panna|yogh?urt|formaggio|ricotta|gelato|crema|cream|milk|butter|cheese)\s+(?:vegetal\w|vegan\w)|(?:gelato|yogh?urt|crema)\s+(?:al|alla|alle|allo|ai|di)\s+[^\W\d_]{3,14}\s+(?:vegetal\w|vegan\w))\b|"
             r"\b(?:soy|rice|oat|almond|coconut|peanut|cocoa)\s+(?:milk|butter|cream)\b|\bcream of tartar\b|\bbutter (?:beans?|lettuce)\b")
_NON_PER = {
    "latte": _DI_LATTE, "lattosio": _DI_LATTE,
    "glutine": rf"\b(?:farin[ae]|flour|amido|fecola|semola|pasta|{_PASTE})\s+(?:(?:integrale|bianca|fine|fresca|secca)\s+)?(?:di\s+|d['’]\s?|100 ?% (?:di )?(?:farina di )?){_SENZA_GRANO}\b|\b(?:pane|biscotti|pizza|crackers?|gnocchi|cous ?cous|focacci[ae]|grissini)\s+di\s+riso\b|\bcous ?cous di (?:{_SENZA_GRANO}|cavolfiore|verdure)\b|\bgrano saraceno\b|"
               r"\b(?:spaghett\w+|tagliatell\w+|tagliolin\w|lasagn[ae]|linguine|cannelloni|noodles)\s+di\s+(?:zucchin\w|melanzan\w|carot\w|cetriol\w|seppi\w)\b|\b(?:pasta|farina|biscotti) (?:di|d['’]) ?(?:acciug\w+|alici|peperoncino|pomodoro|oliv\w+|curry|sesamo|zucchero|sale|cacao|legumi)\b|\b(?:rice|corn|almond|coconut|chickpea|buckwheat) (?:flour|noodles|pasta|bread)\b|\bbuckwheat\b",
    "uova": r"\buov[oa] (?:di (?:cioccolat\w|pesce|lompo|salmone|storione|trota|pasqua|lino)|pasqual\w)\b|\beggplants?\b|\bfrittat\w di (?:ceci|farina di ceci)\b",
    "pesce": r"\bpesce (?:finto|d['’]aprile)\b",
    "frutta secca": r"\bolio di nocciolo\b",
    "carne": rf"{_SENZA_CARNE}|{_UN_VASO}|\buov[oa] (?:\w+ )?di (?:gallina|quaglia|anatra|oca)\b",
    "maiale": rf"{_SENZA_CARNE}|{_UN_VASO}|\b(?:prosciutt\w|bresaola|speck|bacon) di (?:tacchino|pollo|manzo|cavallo)\b|\b(?:carne|macinat\w|polpett\w+|rag[uù])(?: (?:macinata|tritata|magra))? di (?:manzo|vitello|pollo|tacchino|agnello|bovino|cavallo|coniglio)\b",
}
_NON_PER["pesce"] += r"|\bcarpaccio di (?:manzo|zucchine)\b"
_SENZA = re.compile(rf"\b{_NO}\s", _I)
_VOCE = re.compile(r"[^\W\d_]{2,30}(?:\s(?:secca|a guscio|di\s[^\W\d_]{2,20}))?(?P<e>\s?,\s?(?:(?:e|o|n[eé])\s)?|\s(?:e|o|ed|n[eé]|and|or)\s)?", _I)

# «300 g di farina (senza glutine)»: l'esenzione vale per la parola che le sta accanto, nella stessa voce dell'elenco
_IL_TUTTO = {"glutine": r"glutine|gluten", "latte": r"latte|latticini|(?:proteine|derivati) del latte|milk|dairy", "lattosio": r"lattosio|lactose|latte|latticini|milk|dairy", "frutta secca": r"frutta (?:secca|a guscio)|(?:tree )?nuts?"}
_UN_TUTTO = re.compile(r"(?:glutine|gluten|lattosio|lactose|latticini|dairy|zuccher\w|sale|lievito|frutta (?:secca|a guscio)|nuts?)\b", _I)
_ALTRE_COSE = r"(?:uov[ao]|latte|lattosio|latticini|glutine|zuccher\w|lievit\w|sale|burro|soia|noci|frutta secca|grassi|conservanti|coloranti|additivi|gluten|dairy|nuts?|eggs?)"
_INSIEME = lambda g: rf"(?:{_ALTRE_COSE}(?:{'' if g in _IN_PIU else '(?!,)'}\s?,\s?|\s(?:e|o|ed|n[eé]|and|or)\s)(?:senza\s)?){{0,5}}"  # noqa: E731 - «pasta senza glutine, uova»: le uova possono esserci
_IN_PIU = {"glutine": r"|\b(?:per|ai)\s(?:i\s)?celiac(?:i|he)\b|\b(?:de|s)glutinat[oaie]\b", "lattosio": r"|\b(?:de)?lattosat[oaie]\b|\bdelattosizzat[oaie]\b"}
_DICHIARATE = {g: re.compile(rf"\b{_NO}\s{_INSIEME(g)}(?:{_IL_TUTTO.get(g, v[0])})(?!\w)|\b(?P<prima>(?:{_IL_TUTTO.get(g, v[0])})[- ]?free)\b{_IN_PIU.get(g, '')}", _I) for g, v in _GRUPPI.items()}
_CONFINE = re.compile(r"[;!?•|:]|,(?!\d)|(?<!\b[gnl])(?<!\bgr)(?<!\bkg)(?<!\bml)(?<!\bcl)(?<!q\.b)\.(?!\d)|\s[-–—]\s")
_STACCA = re.compile(r"\b(?:con|col|a parte|non|insieme|più|poi|nel|nella|nello|nei|nelle|negli|in un[oa]?|su|sul|sulla|sullo|sui|sulle|with|plus|into|on|to)\b|[+&/]", _I)
_STACCA_POCO = re.compile(r"\b(?:al|alla|allo|ai|alle|agli|anche|eventualmente|volendo|magari|meglio)\b(?! chitarra)", _I)
_E_POI = re.compile(r"\b(?:e|ed|o|oppure|and|or)\b", _I)
_SE_SERVE = re.compile(r"\s{0,4}\)?\s{0,4}(?:(?:se|quando|in caso|a piacere|volendo|facoltativ\w)\b|(?:per|if) (?:chi|i celiac\w|gli intoll\w+|gli osp\w+|lui|lei|you)\b|o(?:ppure)? (?:normal\w|tradizional\w|classic\w|comun\w|00|di grano|quell[ao])\b)", _I)
_SOLA = re.compile(r"\s*(?:$|[,;.|)\]])")
_VEGANE = {"latte", "lattosio", "uova", "carne", "pesce", "maiale", "crostacei", "molluschi", "miele"}
_VEGANA = r"(?:\s(?:da|per)\s[^\W\d_]{2,15}|\s(?:fresc|grattugiat|spalmabil|fus|macinat|affettat|montat|liquid)[^\W\d_]{1,3}){0,2}\s\(?(?:100 ?% )?(?:vegetal[ei]|vegan[oaie]|veg)\b"


def _esente(g: str, t: str, parole) -> tuple[str, str, set[str]]:
    """(il testo senza le voci dichiarate buone: «farina 00 senza glutine»; quelle da guardare: «pane e pasta senza glutine»; le parole che qui erano buone). parole: quelle del gruppo."""
    trovate = list(_DICHIARATE[g].finditer(t)) if g in _DICHIARATE else []
    if g == "latte":   # il latte senza lattosio resta latte, e quello che viene dopo la virgola e' un'altra cosa
        t = re.sub(r"\b(?:senza lattosio|lactose[- ]?free|(?:de)?lattosat[oaie])\b", lambda m: "·" * len(m[0]), t, flags=_I)
    if not trovate:
        return t, "", set()
    via, guarda = [], []
    for m in trovate:
        base = max(0, m.start() - 140)
        prima = t[base:m.start()]
        confini = list(_CONFINE.finditer(prima))
        da, a = confini[-1].end() if confini else 0, len(prima)
        attaccata = prima.rstrip()[-1:].isalnum()
        if confini and not prima[da:].strip(" ([") and confini[-1][0].strip() in (",", "|", ":", "-", "–", "—") and _SOLA.match(t, m.end()):   # «farina, senza glutine,»: parla di quella prima
            da, a, attaccata = confini[-2].end() if len(confini) > 1 else 0, confini[-1].start(), True
        da = max([da, *(da + x.end() for x in _STACCA.finditer(prima[da:a]))])
        poco = max((da + x.end() for x in _STACCA_POCO.finditer(prima[da:a])), default=da)
        e_poi = max((poco + x.end() for x in _E_POI.finditer(prima[poco:a])), default=poco)
        vicine = [(base + e_poi + x.start(), base + e_poi + x.end()) for x in parole.finditer(prima[e_poi:a])]
        vicine = [x for x in vicine if len(t[x[1]:base + a].split()) <= 4]
        if m["prima"] and not vicine:   # «gluten free pasta»
            dopo = t[m.end():m.end() + 50]
            if (x := parole.search(dopo)) and len(dopo[:x.start()].split()) < 3 and not re.search(r"[(),;.:|]", dopo[:x.start()]) and not _E_POI.search(dopo[:x.start()]):
                vicine = [(m.end() + x.start(), m.end() + x.end())]
        (guarda if _SE_SERVE.match(t, m.end()) or m[0].lower().endswith(("celiaci", "celiache")) and not re.match(r"\s*(?:$|[^\w\s]|e\b|certificat)", t[m.end():]) else via).extend(vicine)
        if e_poi > poco and vicine or poco > da:   # «pane e pasta senza glutine», «lasagne al forno senza glutine»: anche le altre, forse
            guarda += [(base + da + x.start(), base + da + x.end()) for x in parole.finditer(prima[da:e_poi])]
        if attaccata and g != "frutta secca":   # se no «senza glutine, pane, olio» farebbe sparire anche il pane
            via.append((m.start(), m.end()))
    lettere, buone = list(t), {t[x:y].lower() for x, y in [*via, *guarda]}
    for x, y in [*via, *guarda]:
        lettere[x:y] = "·" * (y - x)
    return "".join(lettere), " · ".join(t[x:y] for x, y in guarda), buone


def _pulita(t: str) -> tuple[str, list[tuple[str, str]]]:
    """Via «senza noci, nocciole e mandorle», «noce di vitello», «una noce di burro»: il resto e' quello che c'e' dentro. Poi le code: in «pasta senza zucchero, uova, latte» le uova possono esserci: (la prima parola, le altre)."""
    pezzi, code, da = [], [], 0
    for m in _SENZA.finditer(t):
        if m.start() < da:
            continue
        fine, prima, coda = m.end(), "", 0
        for _ in range(8):
            if not (v := _VOCE.match(t, fine)):
                break
            prima, fine = prima or v[0], v.end()
            if not v["e"]:
                break
            if not coda and "," in v["e"]:
                coda = fine
        if coda and coda < fine:
            code.append((prima, t[coda:fine]))
        pezzi.append(t[da:m.start()])
        da = fine
    return _NIENTE.sub(_di_che_e, " ".join([*pezzi, t[da:]])), code


def _a_pezzi(riga: str) -> list[str]:
    """Una riga lunghissima (un documento tutto in un paragrafo) a pezzi, con un po' di quello prima."""
    return [riga] if len(riga) <= 2000 else [riga[i:i + 2000] for i in range(0, len(riga), 1900)]


def _intorno(riga: str, parola: str) -> str:
    """Le parole intorno, da mostrare."""
    i = riga.find(parola)
    return riga if len(riga) <= 140 else ("…" if i > 60 else "") + riga[max(0, i - 60):i + 80].strip() + "…"


_TRACCE = re.compile(r"\b(?:pu[oò] contenere|possono contenere|tracce di|prodotto in uno stabilimento|may contain|traces of)\b", _I)
_DIETE = {"vegan": ("carne", "pesce", "crostacei", "molluschi", "latte", "uova", "miele"), "vegetar": ("carne", "pesce", "crostacei", "molluschi"), "celiac": ("glutine",), "coeliac": ("glutine",), "lactose": ("latte",), "gluten": ("glutine",), "nut al": ("frutta secca",)}
_VUOTE = set("quali quale quanto quanti ricette ricetta piatti piatto menu che chi con per una uno gli del della dei delle degli dello nel nella non può puo anche solo tipo cioè cioe come quindi tutte tutti tutto cose cosa roba molto poco ogni genere varie vari altro altra altri altre più piu suoi suo sua mio mia nemmeno neanche sono quando mangia mangiare niente nulla oggi sera "
             "the and with any all other kind his her lei lui loro figlio figlia nipote ospite bambino bambina marito moglie amico amica grave gravissima forte seria dalla dal alla allo alle agli "
             "quasi dopo prima troppo troppa troppi troppe molta molti molte poca pochi poche tanto tanta tanti tante parecchio parecchie parecchi sempre mai soprattutto specialmente fuori dentro insieme bene male ancora già adesso domani ieri stasera forse proprio davvero però invece oltre appena spesso subito pure circa almeno certo certi certe certa diversi diverse alcuni alcune qualche qualcosa qualunque qualsiasi due tre "
             "cibo cibi alimento alimenti prodotto prodotti sostanza sostanze ingrediente ingredienti proteina proteine derivati tracce secca guscio festa cena pranzo merenda colazione sabato domenica lunedì martedì mercoledì giovedì venerdì settimana grazie ciao scusa vorrei viene vengono mamma papà nonno nonna casa very also some many food foods things "
             "polline pollini graminacee parietaria polvere acari gatto gatti cane cani pelo peli muffa muffe nichel lattice penicillina aspirina antibiotici antibiotico farmaco farmaci medicine medicina insetti vespe profumi sole ambrosia betulla pollen dust cats dogs latex penicillin".split())
_UNA_COSA = re.compile(r"(?P<dopo>\A|,|\b(?:e|o|ed|n[eé]|and|or)\s)\s*(?:(?P<a>al|allo|alla|alle|ai|agli|to)\s+|(?P<a2>all')\s?|(?:il|lo|la|le|i|gli|the)\s+|l'\s?)?(?P<parola>uva|[^\W\d_]{4,30})(?=(?P<fine>\s*(?:[,.:;()!?]|\Z|(?:e|o|ed|n[eé]|and|or)\s)|))", _I)


def _forme(parola: str, inglese: bool) -> str:
    """«fragole»: fragola, fragole, fragoline. «Pesche» non e' «pesce», e «aglio» non e' «agli»."""
    p = parola.lower()
    if inglese:
        return f"{p[:-3] if p.endswith('ies') else p[:-1]}(?:y|ies)" if p.endswith(("ies", "y")) else re.sub(r"(?:(?<=[ohx])es|(?<=[^s])s)\Z", "", p) + "(?:e?s)?"
    if p[-1] not in "aeio" or len(p) < 4 or p.endswith("glio"):
        return p
    if p.endswith(("che", "ghe", "chi", "ghi")):
        return f"{p[:-2]}(?:a|o|h[ei])"
    if p.endswith(("ca", "ga", "co", "go")):
        return f"{p[:-1]}(?:{p[-1]}|h[ei])"
    return f"{p[:-2] if p.endswith(('cia', 'gia', 'cie', 'gie', 'chio', 'ghio', 'cio', 'gio')) else p[:-1]}(?:[aeio]|i[aeo]|(?:in|ett|ott|on)[aeio])"


_SENZA_PER_CHI = re.compile(r"\bsenza (?P<cosa>[^.;:!?\n]{2,60}?),? (?:per|perch[eé]|visto che|siccome|che|dato che)\b[^.;!?\n]{0,50}?\b(?P<come>allergic|intollerant)[oaieh]{1,2}\b(?!\s+(?:al|all['’]|alla|allo|ai|agli|alle|a)\b)", _I)


def vietati(chiesto) -> dict[str, tuple[str, str]]:
    """{gruppo: (le parole sicure, quelle che di solito ne contengono)}. {} = non parla di che cosa qualcuno non puo' mangiare."""
    t = str(chiesto or "").replace("’", "'")[:8000]
    if m := _SENZA_PER_CHI.search(t):   # «ricette senza uova per mia nipote allergica» (2/1/2027)
        t += f"\n{'intollerante' if m['come'].lower().startswith('int') else 'allergica'} a {m['cosa'].strip()}."
    fuori: dict[str, tuple[str, str]] = {}
    for m in _CHI.finditer(t):
        if re.search(r"\b(?:non|not) (?:(?:è|e'|sono|sia|era|is|are)(?: (?:vero|detto|certo))?(?: che)? ?)?(?:più |piu )?\Z", t[max(0, m.start() - 30):m.start()], _I):   # «non è allergico alle uova»
            continue
        dieta = (m["dieta"] or "").lower()
        if gruppi := next((g for k, g in _DIETE.items() if dieta.startswith(k)), None):
            fuori.update({g: _GRUPPI[g][1:] for g in gruppi})
            continue
        cosa = _BASTA_QUI.split(m["cosa"] or m["cosa2"] or m["cosa3"] or "", maxsplit=1)[0]
        for g, (detto, _certe, _forse) in _GRUPPI.items():
            nominate = [x[0].lower() for x in re.finditer(rf"\b(?:{detto})(?!\w)", cosa, _I)]
            if not nominate:
                continue
            if g == "lattosio" and m[0][:6].lower() == "allerg":   # «allergico al lattosio»: puo' essere il latte, e li' non si rischia
                g = "latte"
            certe, forse = _GRUPPI[g][1:]
            if g == "frutta secca" and not re.search(r"frutta (?:secca|a guscio)|\bnuts?\b", cosa, _I) and len(set(nominate)) < 3:   # solo le noci: le altre si dicono, e non si escludono
                scelte = [next((v for k, v in _UNA_PER_UNA.items() if n.startswith(k)), "") for n in nominate]
                fuori[g] = ("|".join(dict.fromkeys(filter(None, scelte))) or certe, f"{certe}|{forse}")
            else:
                fuori[g] = (certe, forse)
        if m["cosa3"]:   # «non può mangiare troppo salato», «… cibi fritti», «… la sera»: una parola qualunque non e' un cibo vietato. «Fragole», «ceci» e «pomodori» si'
            for x in _UN_CIBO.finditer(re.split(r"\b(?:troppo|troppa|troppi|troppe|molto|molta|molti|molte|la sera|di sera)\b", cosa, maxsplit=1, flags=_I)[0]):
                fuori.setdefault(x[1].lower(), (_forme(x[1], False), ""))
            continue
        for x in list(_UNA_COSA.finditer(re.sub(rf"\b(?:{_PAROLE_DI_TUTTI})(?!\w)", " § ", cosa, flags=_I)))[:8]:   # «alle fragole», «al kiwi»
            parola = x["parola"]
            if x["dopo"] and not x["a"] and not x["a2"] and (x["fine"] is None or parola != parola.lower() and cosa != cosa.upper()):   # «…, e viene sabato», «…, Nico»
                continue
            if parola.lower() in _VUOTE or parola.lower().endswith("mente") or re.search(rf"\b(?:è|e'|ha|viene|di nome|si chiama)\s+{parola}", cosa, _I):
                continue
            fuori.setdefault(parola.lower(), (_forme(parola, bool(m["cosa2"])), ""))
    if "latte" in fuori:
        fuori.pop("lattosio", None)
    return fuori


_UN_CIBO = re.compile(r"(?:\A|,|\b(?:e|o|ed|n[eé])\s)\s*(?:(?:né|ne)\s)?(?:il |lo |la |le |i |gli |l['’] ?)?(fragol[ae]|ceci|fagioli|fave|lenticchie|piselli|pomodor[oi]|peperon[ei]|melanzan[ae]|zucchin[ae]|cipoll[ae]|aglio|patat[ae]|carot[ae]|spinaci|fungh[io]|banan[ae]|kiwi|aranc[ei]|limon[ei]|mandarini|pesche|albicocche|ciliegie|uva|mel[ae]|per[ae]|ananas|mango|melon[ei]|anguri[ae]|"
                      r"avocado|cioccolat[oa]|cacao|caff[eè]|zucchero|mais|riso|sedano|peperoncino|lampon[ei]|mirtill[oi]|legumi|cavol[oi]|broccol[oi]|asparagi|carciof[oi]|strawberr(?:y|ies)|tomato(?:es)?|onions?|garlic|beans|chickpeas|chocolate|sugar)(?!\w)(?=\s*(?:$|[,.;:!?)]|(?:e|o|ed|n[eé]|and|or|quindi|perch[eé])\b))", _I)


def serve(chiesto) -> dict[str, tuple[str, str]]:
    t = str(chiesto or "")[:8000]
    return vietati(t) if _CIBO.search(t) and not _ELENCO_DI_PERSONE.search(t) else {}


_L_ARTICOLO = re.compile(r"(?:\b(?:il|lo|la|i|gli|le|the|(?:de|da|ne|su|a)(?:l|llo|lla|i|gli|lle)|col|coi)\s|l['’])\s?\Z", _I)
_PARENTI = (re.compile(rf"pasta|{_PASTE}", _I), re.compile(r"formagg\w+|mozzarell\w+|ricott\w+|stracchino|scamorz\w+|provol\w+|robiol\w|caciott\w", _I))


def cerca(testo, no: dict[str, tuple[str, str]]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """([(la parola, la riga)] dove c'e', le righe dove forse)."""
    modo = lambda *pp: re.compile(rf"(?<!\w)(?:{'|'.join(filter(None, pp)) or '(?!)'})(?!\w)", _I)  # noqa: E731
    modelli = {g: (modo(certe), modo(dubbie), modo(certe, dubbie), re.compile("|".join(filter(None, (_NON_PER.get(g), rf"(?<!\w)(?:{certe}{'|' if dubbie else ''}{dubbie}){_VEGANA}" if g in _VEGANE else ""))) or "(?!)", _I)) for g, (certe, dubbie) in no.items()}
    buone: dict[str, set[str]] = {g: set() for g in no}   # «300 g di farina senza glutine», e poi «unite la farina»: e' quella
    viste, titolo = [], True
    for netta in (p for riga in str(testo or "")[:400_000].split("\n") for p in _a_pezzi(" ".join(riga.split())) if re.search(r"[^\W\d_]{2}", p)):
        in_cima, titolo = titolo and not any(x.isdigit() for x in netta), False
        if not (qui_ce := [g for g, m in modelli.items() if m[2].search(netta)]):
            continue
        tracce, leggera = _TRACCE.search(netta), {}
        for g in qui_ce:
            certe, dubbie, tutte, non_lo_e = modelli[g]
            buone[g].update(x[0].lower() for m in non_lo_e.finditer(netta) for x in tutte.finditer(m[0]))
            qui, guarda, sue = _esente(g, non_lo_e.sub(" ", netta), tutte)
            buone[g] |= sue
            if g == "frutta secca":
                buone[g].update(x[0].lower() for m in _NIENTE.finditer(netta) for x in certe.finditer(m[0]))
            if qui not in leggera:
                leggera[qui] = _pulita(qui)
            qui, code = leggera[qui]
            ci_sono = []
            for m in certe.finditer(qui):
                ci_sono.append((_parola(m), in_cima or bool(_L_ARTICOLO.search(qui[max(0, m.start() - 8):m.start()]))))
                if not ci_sono[-1][1]:
                    break
            dubbia = dubbie.search(qui) or tutte.search(guarda) or next((x for prima, coda in code if (_UN_TUTTO.match(prima) or not certe.match(prima)) and (x := certe.search(coda))), None)
            if ci_sono or dubbia:
                viste.append((g, netta, tracce, ci_sono, _parola(dubbia) if dubbia else ""))
    si, forse = [], []
    for g, buone_qui in buone.items():
        parenti = [p for p in _PARENTI if any(p.fullmatch(b) for b in buone_qui)] if g in ("glutine", "latte", "lattosio") else []
        buone[g] = lambda p, qui=buone_qui, pp=parenti: p.lower() in qui or any(x.fullmatch(p) for x in pp)
    for g, netta, tracce, ci_sono, dubbia in viste:
        certa = next((p for p, quella in ci_sono if not quella or not buone[g](p)), "")
        (si if certa and not tracce else forse).append((p := certa or dubbia or ci_sono[0][0], _intorno(netta, p)))
    return list(dict.fromkeys(si)), list(dict.fromkeys(forse))


def _parola(m) -> str:
    """«300 g di farfalle»: farfalle."""
    return re.sub(r"\A\d.*\s", "", m[0])


def _solo(dove) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


def _guardati(stato: dict) -> dict:
    return stato.setdefault("allergia", {"no": {}, "forse": {}, "niente": [], "gruppi": []})


_QUANTO_NE_VUOLE = re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:g|gr|grammi|kg|hg|ett[oi]|ml|cl|dl|l|litr[oi]|cucchia\w+|bicchier\w+|tazz\w+|spicch\w+|uov[ao]|cups?|tbsp|tsp|oz)\b", _I)
_UN_MODULO = re.compile(r"_{4,}|\.{8,}|(?:\[\s?\][^\n\[]{0,40}){2}|[☐□]|\bfirma\b|\bautorizz\w+|\bsottoscritt[oa]\b|\bcodice fiscale\b|\bdata di nascita\b", _I)
_NOME_DI_MODULO = re.compile(r"\b(?:modul[oi]|certificat[oi]|allergi[ae]|intolleranz[ae]|(?:elenco|lista) (?:alunn|bambin|class|invitat|ospit)\w*)\b", _I)


def _non_e_una_ricetta(dove, testo) -> bool:
    """Il modulo della mensa, l'elenco delle allergie della classe: c'e' scritto «frutta secca», e non si mangia."""
    t = str(testo or "")[:20_000]
    return not _QUANTO_NE_VUOLE.search(t) and bool(_UN_MODULO.search(t) or _NOME_DI_MODULO.search(re.sub(r"[_\-]+", " ", _solo(dove))) or _NOME_DI_MODULO.search(t.strip().split("\n")[0][:200]))


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto ai documenti letti: dove c'e' quello che non puo' mangiare."""
    if not (no := serve(chiesto)):
        return ""
    c, righe, moduli = _guardati(stato), [], []
    c["gruppi"] = list(no)
    for dove, testo in testi.items():
        si, forse = cerca(testo, no)
        for k in ("no", "forse"):
            c[k].pop(dove, None)
        if (si or forse) and _non_e_una_ricetta(dove, testo):
            moduli.append(f"- «{_solo(dove)}»: non e' una ricetta, anche se c'e' scritto {(si or forse)[0][0]}.")
            c.setdefault("altro", []).append(dove)
        elif si:
            c["no"][dove] = si
            righe.append(f"- «{_solo(dove)}»: C'E' — " + "; ".join(f"{p} (nella riga «{r}»)" for p, r in si[:4]))
        elif forse:
            c["forse"][dove] = forse
            righe.append(f"- «{_solo(dove)}»: da guardare, di solito ne contiene o puo' averne tracce — " + "; ".join(f"{p} (nella riga «{r}»)" for p, r in forse[:3]))
        elif dove not in c["niente"]:
            c["niente"].append(dove)
    puliti = [_solo(d) for d in testi if d in c["niente"] and d not in c["no"] and d not in c["forse"] and d not in c.get("altro", [])]
    if not righe and not puliti:
        return ""
    return (f"\n\nCHE COSA NON PUO' MANGIARE ({', '.join(no)}): cercato dal computer parola per parola in quello che hai appena letto.\n" + "\n".join(righe + moduli) + (f"\n- Nessuna di quelle parole: {', '.join(f'«{x}»' for x in puliti[:60])}." if puliti else "")
            + "\nQuelli con «C'E'» non vanno mai fra quelli che puo' mangiare. Quelli «da guardare» decidili tu dalla riga, e all'utente di' in una frase perche' e di controllare l'etichetta. Il resto leggilo lo stesso: il computer cerca le parole che conosce.")


_BUONE = re.compile(r"(?<!\bnon )(?<!\bnon ne )(?<!\bnon li )(?<!\bnon le )\b(?:pu[oò]|possono|posso|potrebbe|potrebbero) mangiar\w{1,3}\b|\b(?:adatt|sicur|permess|compatibil|buon)[aeoi]\b|\bvanno bene\b|\bva bene\b|\bsenza\b|\b(?:can eat|safe|suitable)\b", _I)
_LE_ALTRE = re.compile(r"\b(?:quell[eio]|i piatti|le ricette|i file)\s+(?:che\s+)?(?:(?:lui|lei)\s+)?(?:non (?:pu[oò]|possono|posso|vanno|va)|con (?:dentro )?(?:le|la|il|i|gli|lo)|vietat\w|proibit\w|pericolos\w|da evitare)|\b(?:le|gli) altr[ei]\b[^.\n]{0,30}\b(?:(?:mett|spost|copi|butt|cancell|elimin)|(?:in|nella|dentro)\b)|\b(?:can['’]?t|cannot) eat\b", _I)
_METTE = re.compile(r"\b(?:copi|spost|mett|stamp|salv(?!i[ae]\b)|port(?!at)|comprim|zipp|unisc|unir|raccogl|raggrupp|riunisc|mand(?!or))\w*", _I)
_QUELLE_BUONE = re.compile(r"\b(?:quell[eio]|(?:le|i|gli) (?:ricette|piatti|file|documenti|schede|dolci))\b(?:(?!\bnon\b)[^.;!?\n]){0,40}?\b(?:pu[oò]|possono|posso|potrebbe|adatt\w+|sicur\w+|buon[ei]|van(?:no)? bene|va bene|compatibil\w+|permess\w+|senza|giust[ei])\b", _I)
# «copiamele», «me le metti in una cartella»: tutte insieme, e non «copiami il modulo»
_LE_METTE = re.compile(r"\b(?:copi|spost|mett|stamp|salv|port|comprim|zipp|unisc|raccogl|raggrupp|riunisc|mand)(?!abil|ibil)\w{0,6}(?:[mc]el[ei]|[aei]l[ei])\b|\b(?:me |te |ce )?(?:le|li) (?:copi|mett|spost|stamp|salv|port|raccogl|unisc|comprim|mand|raggrupp)\w{1,4}\b|\bme ne (?:fai|fa|crei|prepari)\b|\b(?:fammi|fai|cre[ai]\w*|prepar\w+) (?:una|la) cartella\b", _I)
_TUTTA = re.compile(r"\b(?:copia di (?:sicurezza|riserva|scorta)|backup|(?:copi|spost|zipp|comprim|stamp)\w*(?: \w+){0,3} (?:tutta la cartella|la cartella intera|tutte le (?:mie )?ricette))\b", _I)
_POSTI_COMUNI = ("", "desktop", "documenti", "download", "scrivania")
_COMUNI = set("ricetta ricette file documento documenti cartella desktop download scrivania copia della delle dello degli dei con per alla alle nuovo nuova the".split())


def _nomi(a: dict) -> list[str]:
    f = a.get("file")
    return [x.strip() for v in (f if isinstance(f, list) else [f]) if v for x in str(v).split(";") if x.strip()]


def _senza_tipo(nome) -> str:
    return re.sub(r"\.\w{1,5}\Z", "", _solo(nome)).strip().lower()


def _e_quello(dove: str, detto: str, cartella: str) -> bool:
    """Il file della chiamata e' quello letto? «Scuola/menu.txt» non e' «Ricette/menu.txt»; senza «.docx» e con «*» vale lo stesso."""
    letto, suo = ([p for p in re.split(r"[\\/]+", x.lower()) if p] for x in (str(dove), f"{cartella}/{detto}"))
    if not letto or not suo or not (fnmatch.fnmatchcase(letto[-1], suo[-1]) or "." not in suo[-1] and letto[-1].rsplit(".", 1)[0] == suo[-1]):
        return False
    return len(letto) < 2 or len(suo) < 2 or letto[-2] == suo[-2]


def _l_ha_nominato(t: str, dove: str, letti: list[str]) -> bool:
    """«Copiami il modulo mensa sul desktop»: quel documento l'ha voluto l'utente. Le parole del suo nome stanno accanto a «copiami», e non dove parla di quelle che puo' mangiare."""
    pezzi = [p for p in re.split(r"[.;:!?\n]+|,\s|\s(?:e|ed|poi)\s(?=(?:poi |anche |dopo )?(?:mi |me |ce |te )?(?:l[aoe] |li |l')?(?:copi|spost|mett|stamp|salv|port|mand|zipp|comprim|unisc))", t.lower())
             if _METTE.search(p) and not _QUELLE_BUONE.search(p) and not re.search(r"\b(?:pu[oò]|possono|posso) mangiar|\bse (?:va|vanno) bene\b|\badatt", p)]

    def quanto(d: str) -> float:
        parole = set(re.findall(r"[^\W\d_]{3,30}", _senza_tipo(d))) - _COMUNI
        return max((sum(bool(re.search(rf"\b{p[:-1] if len(p) > 4 else p}", x)) for p in parole) / len(parole) for x in pezzi), default=0) if parole else 0
    mio = quanto(dove) if pezzi else 0
    return mio == 1 or mio >= 0.5 and all(mio > quanto(d) for d in letti if d != dove)


def _dove_vanno(t: str, arrivo: str) -> str:
    """Il posto dove le sta mettendo: «buone» = l'utente ci vuole quelle che puo' mangiare, «altre» = quelle che non puo', «forse» = ha chiesto tutt'e due e questo posto non l'ha detto. "" = non c'entra."""
    frasi = [f for f in re.split(r"[.;!?\n]+", t) if f.strip()]
    di_buone = lambda f: bool(_QUELLE_BUONE.search(f) and _METTE.search(f) or _LE_METTE.search(f) and not _LE_ALTRE.search(f))  # noqa: E731
    buone = any(map(di_buone, frasi))
    if arrivo not in _POSTI_COMUNI:
        dette = [f for f in frasi if arrivo in f.lower()]
        for f in dette:
            prima = f[:f.lower().index(arrivo)]
            altre, sue = (max((m.start() for m in r.finditer(prima)), default=-1) for r in (_LE_ALTRE, _QUELLE_BUONE))
            if altre > sue:
                return "altre"
            if di_buone(f) or buone and re.search(r"\b(?:chiam\w+|cartella|nome)\b", f, _I) and not _METTE.search(f):
                return "buone"
        if any(_METTE.search(f) for f in dette):   # ci va un'altra cosa
            return ""
    return ("forse" if _LE_ALTRE.search(t) else "buone") if buone else ""


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Sta per mettere fra quelli buoni un documento dove c'e' scritto: resta fuori (e «a» cambia). Solo se sta raccogliendo quelle che puo' mangiare; un documento che l'utente ha chiesto per nome passa, e la stessa chiamata rifatta passa sempre. "" = avanti."""
    c = stato.get("allergia") or {}
    if azione not in ("copia", "sposta", "comprimi", "stampa", "unisci") or not c.get("no") or not _BUONE.search(t := str(chiesto or "")[:8000].replace("’", "'")):
        return ""
    detti, cartella, arrivo = _nomi(a), str(a.get("cartella") or ""), _senza_tipo(a.get("in") or "")
    tutti = not detti or any(ch in x for x in detti for ch in "*?")
    insieme, posto, raccolte = tutti or len(detti) > 1, _dove_vanno(t, arrivo), c.setdefault("raccolte", [])
    if insieme and arrivo not in _POSTI_COMUNI and posto != "altre":
        raccolte.append(arrivo)
    di_chi = {x: [d for d in c["no"] if _e_quello(d, x, cartella)] for x in detti or ["*"]}
    dentro = list(dict.fromkeys(d for dd in di_chi.values() for d in dd))
    if not dentro and posto == "buone" and detti and all("." not in _solo(x) for x in detti):   # la cartella intera
        intere = {_solo(x).lower() for x in detti}
        dentro = [d for d in c["no"] if intere & set(re.split(r"[\\/]+", str(d).lower())[:-1])]
        tutti = bool(dentro)
    letti = [*c["no"], *c.get("forse", {}), *c.get("niente", []), *c.get("altro", [])]
    suoi = [d for d in dentro if not tutti and _l_ha_nominato(t, d, letti)]
    c.setdefault("suoi", []).extend(suoi)
    dentro = [d for d in dentro if d not in suoi]
    if not dentro or not insieme and not posto and arrivo not in raccolte or tutti and posto != "buone" and _TUTTA.search(t):
        return ""
    firma = "|".join((azione, cartella.lower(), *sorted(x.lower() for x in detti), str(a.get("in") or "").lower()))
    if firma in stato.setdefault("allergia_detto", []):
        return ""
    perche = "; ".join(f"«{_solo(d)}» ha {c['no'][d][0][0]} (riga «{c['no'][d][0][1]}»)" for d in dentro)
    if posto != "buone" and (posto or _LE_ALTRE.search(t) or re.search(r"\bnon?\b|evitare|vietat", arrivo)):   # forse e' proprio la cartella di quelle che non puo'
        stato["allergia_detto"].append(firma)
        return f"NON CREATO: {perche}. Se questa e' la cartella di quelle che puo' mangiare, rifai la chiamata senza; se e' quella delle altre, rimandala uguale."
    if tutti:
        stato["allergia_detto"].append(firma)
        buoni = [_solo(d) for d in [*c.get("niente", []), *c.get("forse", {})] if d not in c["no"]]
        return f"NON CREATO: cosi' ci vanno anche quelle che non puo' mangiare: {perche}. Scrivi in «file» solo i nomi buoni" + (f": {'; '.join(buoni[:60])}" if buoni else "") + ". Se l'utente le vuole proprio tutte, rimandala uguale."
    restano = [x for x in detti if not set(di_chi[x]) & set(dentro)]
    if not restano:
        stato["allergia_detto"].append(firma)
        return f"NON CREATO: {perche}. Fra quelle che puo' mangiare non va: resta fuori. Solo se e' un documento che l'utente ha chiesto proprio lui, rimanda la chiamata uguale."
    a["file"] = restano
    stato["allergia_tolte"], stato["allergia_tolte_da"] = perche, firma
    return ""


def tolte(stato: dict, testo) -> str:
    """Da mettere in fondo al risultato: che cosa e' rimasto fuori, e perche'."""
    perche, firma = stato.pop("allergia_tolte", ""), stato.pop("allergia_tolte_da", "")
    if firma:   # adesso l'AI lo sa: se la rimanda uguale e' perche' la vuole cosi'
        stato.setdefault("allergia_detto", []).append(firma)
    return f"{testo} LASCIATE FUORI dal computer, perche' non puo' mangiarle: {perche}. Nella risposta mettile fra quelle che non puo' mangiare." if perche else str(testo or "")


_RIGA_NO = re.compile(r"\b(?:non|no|esclus\w+|escludo|evit\w+|contien\w+|contengon\w+|ha|hanno|fuori|tranne|lasciat\w+|vietat\w+|allerg\w+|attenzione|pericolos\w+|scartat\w+|c['’]?(?:è|e['’])|per via|a causa|perch[eé]|not|avoid|contains?|excluded|except)\b|❌|🚫|⚠|✗|✘", _I)


def manca(stato: dict, risposta) -> str:
    """Una ricetta dove c'e' scritto, nella risposta, senza una parola che dica che non va."""
    c = stato.get("allergia") or {}
    if not c.get("no") or not isinstance(risposta, str) or not _BUONE.search(str(estranei.intera(stato))[:8000].replace("’", "'")):
        return ""
    righe, sopra, storte = risposta.split("\n"), False, []
    for r in righe:
        nuda = r.strip()
        titolo = bool(nuda) and (nuda.endswith((":", ":**")) or nuda.startswith("#") or re.fullmatch(r"\*\*[^*]{3,80}\*\*:?", nuda) is not None)
        if titolo:
            sopra = bool(_RIGA_NO.search(nuda))
        if sopra or _RIGA_NO.search(nuda):
            continue
        storte += [d for d in c["no"] if not (d in c.get("suoi", []) and _METTE.search(nuda)) and re.search(rf"(?<!\w){re.escape(_solo(d).rsplit('.', 1)[0])}(?!\w)", nuda, _I)]
    if not storte:
        return ""
    return "nella risposta " + "; ".join(f"«{_solo(d).rsplit('.', 1)[0]}» sembra fra quelle che puo' mangiare, ma c'e' {c['no'][d][0][0]} (riga «{c['no'][d][0][1]}»)" for d in dict.fromkeys(storte)) + ". Correggila: e' un'allergia o un divieto, e un errore fa male. Se l'avevi gia' messa fra quelle che non puo', scrivilo in quella stessa riga."
