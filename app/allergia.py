"""«Mio nipote è allergico alla frutta secca: le ricette che può mangiare me le copi in una cartella?» (1/1/2027).

Provando Jack con un'AI vera: ha letto sedici ricette, ha scritto che escludeva le tagliatelle col pesto di pistacchi, e le ha copiate fra quelle buone. Con un'allergia non ci si affida a chi legge in fretta: le parole
le cerca il programma, riga per riga.
- vietati():  che cosa non puo' mangiare, dalle parole dell'utente (allergie, intolleranze, celiachia, vegetariani e vegani): le parole sicure e quelle che di solito ne contengono;
- cerca():    in un testo, le righe dove c'e'. «Noce di vitello», «una noce di burro», «latte di riso», «senza uova» non contano;
- nota():     sotto ai documenti letti: in quali c'e', con la riga, in quali forse, in quali niente;
- fermo():    sta per mettere fra quelli buoni un documento dove c'e' scritto: quello resta fuori, e si dice;
- manca():    nella risposta sta fra quelle che puo' mangiare: la si fa ricontrollare, una volta.
Non decide che una cosa e' sicura: dice dove c'e' scritto. Le etichette dei prodotti le guarda una persona."""
from __future__ import annotations

import re

from . import estranei

_I = re.IGNORECASE

# gruppo: (come lo dice chi ne parla, le parole che lo sono, quelle che di solito ne contengono)
_GRUPPI = {
    "frutta secca": (r"frutta (?:secca|a guscio)|noc(?:e|i)|nocciol[ae]|mandorl[ae]|pistacchi[oi]?|anacard[oi]|(?:tree )?nuts?|walnuts?|hazelnuts?|almonds?|pistachios?|cashews?",
                     r"noc[ei]|gherigli\w?|nocciol[aei]\w?|nocciolat[oaie]|mandorl\w+|pistacch\w+|anacard[oi]|pecan|macadamia|gianduia|gianduja|gianduiott[oi]|nutella|marzapane|amarett[oi]|torron[ei]|torroncin[oi]|pralin\w+|frangipane|orzata|ricciarell[oi]|cantucc\w+|baci di dama|granella(?! di (?:zucchero|cioccolato|cocco))|"
                     r"croccante (?:di|alle|con|sbriciolat\w)[^\n]{0,20}|walnuts?|hazelnuts?|almonds?|pistachios?|cashews?|pecans?|macadamias?|marzipan|praline|nougat|frutta (?:secca|a guscio)|tree nuts",
                     r"pesto|pinoli|mortadella|mu[eë]sli|granola|crema spalmabile|cioccolat\w+|panforte|pandoro|panettone|creme? di nocciola|nuts?|baklava|biscott[oi]"),
    "arachidi": (r"arachid[ei]|noccioline|peanuts?", r"arachid\w+|noccioline|peanuts?|satay", r"olio di semi(?! di (?:girasole|mais|lino|soia|sesamo))|frutta secca|mu[eë]sli|cioccolat\w+|nuts?"),
    "latte": (r"lattosio|latte|latticini|formaggi[oi]?|caseina|proteine del latte|lactose|milk|dairy",
              r"latte|lattosio|burro|panna|formagg\w+|mozzarell\w+|parmigiano|grana(?: padano)?|pecorino|ricotta|mascarpone|yogh?urt|besciamella|gorgonzola|stracchino|fontina|provol\w+|scamorza|caprino|feta|emmental|gruyere|brie|robiola|crescenza|taleggio|asiago|caciotta|caciocavallo|kefir|caseina|siero di latte|"
              r"gelato|crema pasticc?era|philadelphia|milk|butter|cream|cheese|whey|buttermilk", r"pesto|cioccolat\w+|biscott[oi]|pasta (?:sfoglia|frolla|brisée)|brioche|margarina|pur[eèé]|prosciutto cotto|wurstel|dado|pancarr[eè]"),
    "uova": (r"uov[ao]|eggs?", r"uov[aoe]|tuorl[oi]|album[ei]|maionese|mayonnaise|frittat[ae]|mering\w+|zabaione|zabaglione|crema pasticc?era|savoiardi|carbonara|eggs?|mayo", r"tagliatelle|pappardelle|fettuccine|pasta (?:fresca|frolla|all[’']uovo)|brioche|biscott[oi]|cotoletta|impanat\w+|polpett\w+|pan di spagna|lasagn[ae]|gnocchi|crespelle|cr[eê]pes?|gelato"),
    "glutine": (r"glutine|celiac[oaih]\w*|celiachi[ae]|frumento|grano|gluten|wheat|coeliac",
                r"farina|pane|panini?|pangrattato|pan grattato|pancarr[eè]|pasta|semola|semolino|cous ?cous|farro|orzo|segale|seitan|bulgur|grano|frumento|crostin[oi]|crostoni|grissini|biscott[oi]|fette biscottate|pizza|focacci[ae]|savoiardi|pan di spagna|gnocchi|besciamella|ditalini|tagliatelle|spaghetti|penne|lasagn[ae]|"
                r"fusilli|rigatoni|maccheroni|linguine|pappardelle|fettuccine|tortellini|ravioli|piadin[ae]|crackers?|freselle|taralli|brioche|cornetti?|birra|lievito madre|flour|bread|wheat|barley|rye|breadcrumbs|noodles|couscous",
                r"salsa di soia|dado|polpett\w+|impanat\w+|amido|malto|avena|wurstel|salsicci\w+|soy sauce|lievito(?! di birra| madre)"),
    "pesce": (r"pesce|fish", r"pesce|tonno|salmone|acciug\w+|alic[ei]|merluzzo|baccal[aà]|stoccafisso|branzino|orata|sgombro|sardin[ae]|sarde|trota|platessa|sogliola|nasello|pesce spada|spigola|cernia|bottarga|colatura|surimi|fish|tuna|salmon|anchov\w+|cod", r"frutti di mare|brodetto|puttanesca|worcester\w*"),
    "crostacei": (r"crostace[oi]|gamber\w+|shellfish|shrimps?|prawns?", r"gamber\w+|scamp[oi]|aragost\w+|granchi\w?|astic[ei]|mazzancoll\w+|crostace[oi]|cicale di mare|surimi|shrimps?|prawns?|lobster|crab", r"frutti di mare|misto mare|zuppa di pesce|paella|scoglio"),
    "molluschi": (r"mollusch[oi]|cozz[ae]|vongol[ae]|frutti di mare", r"cozz[ae]|vongol[ae]|calamar\w+|polp[oi]|seppi[ae]\w?|totan[oi]|ostric\w+|capesant[ae]|moscardin[oi]|mollusch[oi]|lumach[ei]|frutti di mare|mussels|clams|squid|octopus", r"nero di seppia|misto mare|zuppa di pesce|paella|scoglio"),
    "soia": (r"soia|soya?", r"soia|tofu|edamame|miso|tempeh|soya?|tamari", r"dado|burger vegetal\w|margarina|cioccolat\w+"),
    "sesamo": (r"sesamo|sesame", r"sesamo|tahin\w?|sesame|hummus|za['’]?atar", r"grissini|burger buns|panini? (?:da|per) hamburger|falafel|halva"),
    "sedano": (r"sedano|celery", r"sedano|celery", r"dado|brodo|soffritto|minestron[ei]|rag[uù]"),
    "senape": (r"senape|mustard", r"senape|mostarda|mustard", r"maionese|curry|vinaigrette"),
    "maiale": (r"maiale|suino|pork", r"maiale|suin[oi]|prosciutt\w+|salam[ei]|salsicci\w+|pancetta|speck|guanciale|lardo|strutto|mortadella|cotechin\w|zampone|porchetta|culatello|coppa|ciccioli|nduja|pork|bacon|ham", r"wurstel|rag[uù]|macinat\w+|carne|polpett\w+|carbonara|amatriciana|gelatina"),
    "carne": (r"carne|meat", r"carn[ei]|manzo|vitello|pollo|tacchino|maiale|prosciutt\w+|salam[ei]|salsicci\w+|pancetta|speck|guanciale|wurstel|rag[uù]|agnello|coniglio|lardo|strutto|mortadella|bresaola|polpett\w+|macinat\w+|bistecc\w+|cotolett\w+|hamburger|scaloppin\w|trippa|fegat\w+|brodo di (?:carne|pollo|manzo|gallina)|"
              r"cotechin\w|beef|chicken|pork|bacon|ham|turkey|lamb|veal|meat", r"brodo(?! vegetale| di (?:verdur\w|pesce))|dado|sugo|arrosto|gelatina|carbonara|amatriciana|parmigiano"),
    "miele": (r"miele", r"miele|honey", r"torron[ei]|panforte"),
}
_PAROLE_DI_TUTTI = "|".join(f"(?:{g[0]})" for g in _GRUPPI.values())
_CHI = re.compile(r"\b(?:(?:allergic|intollerant)[oaieh]{1,2}|allergi[ae]|intolleranz[ae])\s+(?:(?:grav\w+|fort\w+|seri\w+|anche|molto|solo)\s+){0,2}(?:all['’]|(?:allo|alla|agli|alle|verso|ad|al|ai|a)\b)\s{0,2}(?P<cosa>[^.;!?\n]{2,160})|"
                  r"\b(?:allergic to|allergy to|intolerant to)\s+(?P<cosa2>[^.;!?\n]{2,160})|\b(?P<dieta>celiac[oai]|celiachia|coeliac|celiac disease|vegan[oaie]?|vegetarian[oaie]?|(?:lactose|gluten) intolerant|nut allergy|(?:non (?:pu[oò]|possono|posso|deve) mangiare|non mangi(?:a|ano|o))\s+(?P<cosa3>[^.;!?\n]{2,80}))", _I)
_CIBO = re.compile(r"\b(?:ricett\w+|men[uù]|piatt[oi]|mangi\w+|cucin\w+|ingredient\w+|merend\w+|dolc[ei]|tort[ae]|pranz\w+|cen[ae]|colazion\w|prodott[oi]|spesa|cib[oi]|aliment\w+|recipes?|meals?|dish(?:es)?|eat|food|ingredients?|snacks?|cake|mensa|buffet|catering)\b", _I)
_ELENCO_DI_PERSONE = re.compile(r"\b(?:chi (?:è|e['’]|sono|ha)|quali (?:bambin|ospit|invitat|alunn|client|person|ragazz)\w+|quant[ie] (?:bambin|ospit|invitat|alunn|person|sono)\w*|who is|who are)\b[^.?!\n]{0,40}\b(?:allergi|intolleran|celiac|vegan|vegetarian)", _I)

_NO = r"(?:senza|priv[oaie] di|non contiene|non contengono|zero|no|free from|without|sin|ohne)"
_NIENTE = re.compile("|".join((
    r"\b(?:gluten|lactose|dairy|nut|egg|milk)[- ]free\b", r"\b(?:de)?lattosat[oaie]\b",
    r"\bnoc[ei] (?:moscat[ae]|di (?:vitello|manzo|bue|maiale|prosciutto|burro|margarina|strutto|lardo|sugna|cocco|cola|capesant\w|tonno|spalla))\b", r"\bnoce? del(?:la)? (?:prosciutto|coscia)\b", r"\bnutmeg\b|\bcoconuts?\b|\bdoughnuts?\b|\bbutternut\b",
    r"\b(?:delle dimensioni|grand[ei]|gross[ae]|pezz[oi]) (?:come |quanto |di |d['’])?(?:di )?una (?:noce|nocciola|mandorla)\b", r"\bnoccioli? (?:dell?[aeo']?|delle|di|degli)\b")), _I)
# «latte di riso» per chi non puo' bere latte, «farina di mais» per il celiaco: solo per quel gruppo
_NON_PER = {
    "latte": r"\b(?:latte|burro|panna|yogh?urt|formaggio|ricotta|gelato|crema|cream|milk|butter|cheese)\s+(?:(?:di|alla|al|d['’])\s*)?(?:soia|riso|avena|cocco|mandorl\w|nocciol\w|canapa|cacao|arachid\w|karit\w|vegetal\w|vegan\w|anacard\w)\b|\b(?:soy|rice|oat|almond|coconut|peanut|cocoa)\s+(?:milk|butter|cream)\b|\blattedi\b",
    "glutine": r"\b(?:farina|pane|pasta|semola|biscotti|gnocchi|pizza|flour|amido|cous ?cous|crackers?|spaghetti|penne|noodles)\s+(?:di\s+|d['’])(?:riso|mais|mandorl\w|ceci|castagn\w|cocco|grano saraceno|lenticchie|patate|tapioca|quinoa|teff|sorgo|amaranto|nocciol\w|zucchero|sale|soia|piselli|manioca|miglio)\b|\bgrano saraceno\b|\bpasta (?:di|d['’]) ?(?:acciug\w+|peperoncino|pomodoro|oliv\w+|curry|sesamo)\b|"
               r"\b(?:rice|corn|almond|coconut|chickpea|buckwheat) (?:flour|noodles|pasta|bread)\b|\bbuckwheat\b",
    "uova": r"\buov[oa] (?:di (?:cioccolat\w|pesce|lompo|salmone|storione|trota|pasqua|lino)|pasqual\w)\b|\beggplants?\b",
    "pesce": r"\bpesce (?:finto|d['’]aprile)\b",
    "frutta secca": r"\bolio di nocciolo\b",
    "carne": r"\b(?:carne|pollo|hamburger|wurstel|salsicc\w+|rag[uù]|polpett\w+|cotolett\w+|macinat\w+)\s+(?:vegetal\w|vegan\w|vegetarian\w|di (?:soia|seitan|ceci|lenticchie|verdur\w|melanzan\w|legumi|tofu|zucchin\w|patate|tonno|pesce|merluzzo|ricotta|pane))\b",
    "maiale": r"\bprosciutt\w di (?:tacchino|pollo)\b",
}
_SENZA = re.compile(rf"\b{_NO}\s", _I)
_VOCE = re.compile(r"[^\W\d_]{2,30}(?:\s(?:secca|a guscio|di\s[^\W\d_]{2,20}))?(?P<e>\s?,\s?(?:(?:e|o|n[eé])\s)?|\s(?:e|o|ed|n[eé]|and|or)\s)?", _I)


def _pulita(t: str) -> str:
    """Via «senza noci, nocciole e mandorle», «noce di vitello», «una noce di burro»: il resto e' quello che c'e' dentro."""
    pezzi, da = [], 0
    for m in _SENZA.finditer(t):
        if m.start() < da:
            continue
        fine = m.end()
        for _ in range(8):
            if not (v := _VOCE.match(t, fine)):
                break
            fine = v.end()
            if not v["e"]:
                break
        pezzi.append(t[da:m.start()])
        da = fine
    return _NIENTE.sub(" ", " ".join([*pezzi, t[da:]]))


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
             "the and with any all other kind his her lei lui loro figlio figlia nipote ospite bambino bambina marito moglie amico amica grave gravissima forte seria dalla dal alla allo alle agli".split())


def vietati(chiesto) -> dict[str, tuple[str, str]]:
    """{gruppo: (le parole sicure, quelle che di solito ne contengono)}. {} = non parla di che cosa qualcuno non puo' mangiare."""
    t = str(chiesto or "").replace("’", "'")[:8000]
    fuori: dict[str, tuple[str, str]] = {}
    for m in _CHI.finditer(t):
        if re.search(r"\b(?:non|not) (?:(?:è|e'|sono|sia|era|is|are)(?: (?:vero|detto|certo))?(?: che)? ?)?(?:più |piu )?\Z", t[max(0, m.start() - 30):m.start()], _I):   # «non è allergico alle uova»
            continue
        dieta = (m["dieta"] or "").lower()
        if gruppi := next((g for k, g in _DIETE.items() if dieta.startswith(k)), None):
            fuori.update({g: _GRUPPI[g][1:] for g in gruppi})
            continue
        cosa = re.split(r"\b(?:quindi|perci[oò]|per cui|e vorrei|e mi|mi (?:fai|dici|guardi|cerchi|prepari)|che non pu[oò]|ma (?:pu[oò]|non)|and i|so i)\b|,\s*(?=(?:non|e non|guard|fai|dimmi|mi)\b)|[,:]?\s*\b(?:a parte|tranne|eccetto|mentre|il resto|tutto il resto|perch[eé]|except|but)\b|,\s*(?:il|lo|la|le|i|gli|l')\s?\w+ (?:invece|pu[oò]|possono|continua|vanno?)\b", m["cosa"] or m["cosa2"] or m["cosa3"] or "", maxsplit=1)[0]
        trovato = False
        for g, (detto, certe, forse) in _GRUPPI.items():
            nominate = [x[0] for x in re.finditer(rf"\b(?:{detto})(?!\w)", cosa, _I)]
            if not nominate:
                continue
            trovato = True
            if g == "frutta secca" and not re.search(r"frutta (?:secca|a guscio)|\bnuts?\b", cosa, _I) and len(set(map(str.lower, nominate))) < 3:   # solo le noci: le altre si dicono, e non si escludono
                sue = {"noc": "nocciol" if False else r"noc[ei]|gherigli\w?|walnuts?", "nocciol": r"nocciol\w+|gianduia|gianduja|gianduiott[oi]|nutella|hazelnuts?|baci di dama", "mandorl": r"mandorl\w+|marzapane|amarett[oi]|orzata|ricciarell[oi]|cantucc\w+|frangipane|almonds?|marzipan", "pistacch": r"pistacch\w+|pistachios?", "anacard": r"anacard[oi]|cashews?",
                       "walnut": r"noc[ei]|walnuts?", "hazelnut": r"nocciol\w+|nutella|hazelnuts?", "almond": r"mandorl\w+|marzipan|almonds?", "pistachio": r"pistacch\w+|pistachios?", "cashew": r"anacard[oi]|cashews?"}
                scelte = [v for n in nominate for k, v in sue.items() if n.lower().startswith(k) and not (k == "noc" and n.lower().startswith("nocciol"))]
                fuori[g] = ("|".join(dict.fromkeys(scelte)) or certe, f"{certe}|{forse}")
            else:
                fuori[g] = (certe, forse)
        for parola in re.findall(r"(?:^|,|\b(?:e|o|ed|n[eé]|and|or)\s)\s*(?:(?:il|lo|la|le|i|gli|al|allo|alla|alle|ai|agli|the)\s+|(?:all|l)'\s?)?([^\W\d_]{4,})", re.sub(rf"\b(?:{_PAROLE_DI_TUTTI})(?!\w)", " ", cosa, flags=_I))[:6] if not m["cosa3"] or not trovato else []:   # «alle fragole», «al kiwi»
            if parola.lower() not in _VUOTE and not (trovato and parola.lower() in ("secca", "guscio", "proteine", "derivati")) and not re.search(rf"(?i)\b(?:è|e'|ha|viene|di nome|si chiama)\s+{parola}", cosa):
                radice = re.escape(parola.lower()[:-1] if len(parola) > 4 and parola[-1].lower() in "aeiou" else parola.lower())
                fuori.setdefault(parola.lower(), (rf"{radice}\w{{0,2}}", ""))
                if trovato:
                    break
    return fuori


def serve(chiesto) -> dict[str, tuple[str, str]]:
    t = str(chiesto or "")[:8000]
    return vietati(t) if _CIBO.search(t) and not _ELENCO_DI_PERSONE.search(t) else {}


def cerca(testo, no: dict[str, tuple[str, str]]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """([(la parola, la riga)] dove c'e', le righe dove forse)."""
    si, forse = [], []
    for netta in (p for riga in str(testo or "")[:400_000].split("\n") for p in _a_pezzi(" ".join(riga.split())) if p):
        tracce, leggera = _TRACCE.search(netta), {}
        for g, (certe, dubbie) in no.items():
            qui = re.sub(_NON_PER[g], " ", netta, flags=_I) if g in _NON_PER else netta
            if g in _GRUPPI and g != "latte":   # «pasta senza glutine»: e' la pasta che non ne ha. Il latte senza lattosio invece resta latte
                qui = re.sub(rf"\b[^\W\d_]{{2,20}}(?: [^\W\d_]{{2,20}})? senza (?:{_GRUPPI[g][0]})(?!\w)|\b(?:gluten|egg|nut)[- ]free [^\W\d_]{{2,20}}", " ", qui, flags=_I)
            if qui not in leggera:
                leggera[qui] = _pulita(qui)
            qui = leggera[qui]
            if m := re.search(rf"(?<![\w])(?:{certe})(?!\w)", qui, _I):
                (forse if tracce else si).append((m[0], _intorno(netta, m[0])))
            elif dubbie and (m := re.search(rf"(?<![\w])(?:{dubbie})(?!\w)", qui, _I)):
                forse.append((m[0], _intorno(netta, m[0])))
    return list(dict.fromkeys(si)), list(dict.fromkeys(forse))


def _solo(dove) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


def _guardati(stato: dict) -> dict:
    return stato.setdefault("allergia", {"no": {}, "forse": {}, "niente": [], "gruppi": []})


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto ai documenti letti: dove c'e' quello che non puo' mangiare."""
    if not (no := serve(chiesto)):
        return ""
    c, righe = _guardati(stato), []
    c["gruppi"] = list(no)
    for dove, testo in testi.items():
        si, forse = cerca(testo, no)
        for k in ("no", "forse"):
            c[k].pop(dove, None)
        if si:
            c["no"][dove] = si
            righe.append(f"- «{_solo(dove)}»: C'E' — " + "; ".join(f"{p} (nella riga «{r}»)" for p, r in si[:4]))
        elif forse:
            c["forse"][dove] = forse
            righe.append(f"- «{_solo(dove)}»: da guardare, di solito ne contiene o puo' averne tracce — " + "; ".join(f"{p} (nella riga «{r}»)" for p, r in forse[:3]))
        elif dove not in c["niente"]:
            c["niente"].append(dove)
    puliti = [_solo(d) for d in testi if d in c["niente"] and d not in c["no"] and d not in c["forse"]]
    if not righe and not puliti:
        return ""
    return (f"\n\nCHE COSA NON PUO' MANGIARE ({', '.join(no)}): cercato dal computer parola per parola in quello che hai appena letto.\n" + "\n".join(righe) + (f"\n- Nessuna di quelle parole: {', '.join(f'«{x}»' for x in puliti[:60])}." if puliti else "")
            + "\nQuelli con «C'E'» non vanno mai fra quelli che puo' mangiare. Quelli «da guardare» decidili tu dalla riga, e all'utente di' in una frase perche' e di controllare l'etichetta. Il resto leggilo lo stesso: il computer cerca le parole che conosce.")


_BUONE = re.compile(r"(?<!\bnon )(?<!\bnon ne )(?<!\bnon li )(?<!\bnon le )\b(?:pu[oò]|possono|posso|potrebbe|potrebbero) mangiar\w{1,3}\b|\b(?:adatt|sicur|permess|compatibil|buon)[aeoi]\b|\bvanno bene\b|\bva bene\b|\bsenza\b|\b(?:can eat|safe|suitable)\b", _I)
_LE_ALTRE = re.compile(r"\b(?:quell[eio]|i piatti|le ricette|i file)\s+(?:che\s+)?(?:(?:lui|lei)\s+)?(?:non (?:pu[oò]|possono|posso|vanno|va)|con (?:dentro )?(?:le|la|il|i|gli|lo)|vietat\w|proibit\w|pericolos\w|da evitare)|\ble altre\b[^.\n]{0,30}\b(?:mett|spost|copi|butt|cancell|elimin)|\b(?:can['’]?t|cannot) eat\b", _I)


def _nomi(a: dict) -> list[str]:
    f = a.get("file")
    return [x.strip() for v in (f if isinstance(f, list) else [f]) if v for x in str(v).split(";") if x.strip()]


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Sta per mettere fra quelli buoni un documento dove c'e' scritto: resta fuori (e «a» cambia). Se ha chiesto anche quelli che non puo', o erano tutti, glielo si dice una volta. "" = avanti."""
    c = stato.get("allergia") or {}
    if azione not in ("copia", "sposta", "comprimi", "stampa", "unisci") or not c.get("no") or not _BUONE.search(t := str(chiesto or "")[:8000].replace("’", "'")):
        return ""
    cattivi = {_solo(d).lower(): (d, v) for d, v in c["no"].items()}
    detti = _nomi(a)
    tutti = not detti or any(ch in x for x in detti for ch in "*?")
    dentro = list(cattivi) if tutti else [_solo(x).lower() for x in detti if _solo(x).lower() in cattivi]
    if not tutti:   # il nome senza «.docx»
        dentro += [n for x in detti if "." not in _solo(x) for n in cattivi if n.rsplit(".", 1)[0] == _solo(x).lower()]
    if not dentro:
        return ""
    perche = "; ".join(f"«{_solo(cattivi[n][0])}» ha {cattivi[n][1][0][0]} (riga «{cattivi[n][1][0][1]}»)" for n in dict.fromkeys(dentro))
    senza = re.sub(r"\.\w+\Z", "", _solo(a.get("in") or "")).lower()
    if _LE_ALTRE.search(t) or re.search(r"\bnon\b|no\b|evitare|vietat", senza):   # forse e' proprio la cartella di quelle che non puo'
        firma = "|".join(sorted(dentro)) + senza
        if firma in stato.setdefault("allergia_detto", []):
            return ""
        stato["allergia_detto"].append(firma)
        return f"NON CREATO: {perche}. Se questa e' la cartella di quelle che puo' mangiare, rifai la chiamata senza; se e' quella delle altre, rimandala uguale."
    if tutti:
        buoni = [_solo(d) for d in [*c["niente"], *c["forse"]] if d not in c["no"]]
        return f"NON CREATO: cosi' ci vanno anche quelle che non puo' mangiare: {perche}. Scrivi in «file» solo i nomi buoni" + (f": {'; '.join(buoni[:60])}" if buoni else "") + "."
    restano = [x for x in detti if _solo(x).lower() not in dentro and not any(n.rsplit(".", 1)[0] == _solo(x).lower() for n in dentro)]
    if not restano:
        return f"NON CREATO: {perche}. Non puo' mangiarla: resta fuori."
    a["file"] = restano
    stato["allergia_tolte"] = perche
    return ""


def tolte(stato: dict, testo) -> str:
    """Da mettere in fondo al risultato: che cosa e' rimasto fuori, e perche'."""
    perche = stato.pop("allergia_tolte", "")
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
        storte += [d for d in c["no"] if re.search(rf"(?<!\w){re.escape(_solo(d).rsplit('.', 1)[0])}(?!\w)", nuda, _I)]
    if not storte:
        return ""
    return "nella risposta " + "; ".join(f"«{_solo(d).rsplit('.', 1)[0]}» sembra fra quelle che puo' mangiare, ma c'e' {c['no'][d][0][0]} (riga «{c['no'][d][0][1]}»)" for d in dict.fromkeys(storte)) + ". Correggila: e' un'allergia o un divieto, e un errore fa male. Se l'avevi gia' messa fra quelle che non puo', scrivilo in quella stessa riga."
