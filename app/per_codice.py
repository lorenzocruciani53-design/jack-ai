"""«Compilami la colonna Arrivati con quanti pezzi sono arrivati in tutto di ogni articolo, e dimmi quali non tornano» (25/12/2026).

Quattro bolle, nove articoli. Provando Jack con un'AI vera, le somme le ha fatte a mente: 20 litri di latte invece di 16, 5 aranciate invece di 10, e 6 scatole di cannucce che non sono mai arrivate. Quando piu'
documenti hanno la stessa tabella (un codice o un nome, e una quantita'), le somme voce per voce le fa l'app:
- nota():      le somme con i loro addendi, la chiamata pronta per riempire la colonna del foglio, e quali non tornano. La copia uguale di un documento si conta una volta sola;
- sbagliati(): sta per scrivere nel foglio un numero che da quei documenti non viene;
- a_mente():   lo sta dicendo all'utente.
Nel dubbio stanno zitti tutti e tre: «1,250» che puo' essere un chilo e un quarto o milleduecentocinquanta, una riga che non si legge, una bolla e la sua fattura, «Latte» e «Latte intero», due unita' di misura.
Una contestazione sbagliata farebbe scrivere a Jack un numero falso; se tace, i conti li fa l'AI coi documenti davanti.
Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, nomi_da_esempio, pronti_fogli, somme
from .quale_riga import liscio

# Le intestazioni, senza accenti e in minuscolo.
_COD = re.compile(r"cod(?:ice)?\.?(?: (?:art(?:icolo)?|prod(?:otto)?|merce)\.?)?|art(?:icolo)?\.? ?(?:n\.?|nr\.?|num\.?)|sku|rif(?:erimento)?\.?|ref(?:erence|erenz|erencia)?\.?|codes?(?: article| produit)?|(?:item|product|part|article) (?:code|no\.?|number|id)|"
                  r"art(?:ikel)?[-.]{0,2} ?(?:nr\.?|nummer)|codigo(?: .{1,12})?|matricola|ean")
_DES = re.compile(r"descrizione(?: .{1,20})?|articol[oi]|prodott[oi]|merc[ei]|voc[ei]|nome|material[ei]|descriptions?|items?|products?|articles?|goods|beschreibung|bezeichnung|artikel|produkte?|ware|designations?|produits?|descripcion|articulos?|productos?|descricao|"
                  r"artigos?|produtos?")
_QTA = re.compile(r"q(?:uantit(?:a|e)s?'?|\.?t?a\.?'?|ta?\.?|te?\.?)|pezzi|pz\.?|colli|n\.? ?(?:pezzi|colli)|consegnat[ioae]|arrivat[ioae]|ricevut[ioae]|qty\.?|quantity|pieces|pcs\.?|units|delivered|received|menge|anzahl|stuck(?:zahl)?|geliefert|livree?s?|"
                  r"recue?s?|cantidad|cant\.?|unidades|uds?\.?|entregad[oa]s?|recibid[oa]s?|quantidade|qtde?\.?|entregues?|recebid[oa]s?")
_UM = re.compile(r"u\.? ?m\.?|unita(?: di misura)?|unit|uom|einheit|unite|unidad|unidade")
_ALTRE = re.compile(r"prezzo.{0,12}|import[oi]|iva|sconto|lotto|note|price|amount|vat|total[ei]?|preis|betrag|mwst|prix|montant|tva|precio|importe|preco|valor|colore|taglia|peso|kg")
_ATTESI = re.compile(r"ordinat|previst|attes|richiest|da consegnar|da ricever|ordered|expected|planned|requested|bestellt|soll|erwartet|command|attendu|prevu|pedid|previst|esperad|encomend")
_CONFRONTA = re.compile(r"torn(?:a|an|i|in|ano)\b|\bmanc\w+|\bdifferen\w+|corrispond|combac|quadr|confront|match|missing|short\b|differ|stimm|\bfehl|abweich|manqu|ecart|\bfalt|cuadr|coincid|\bbat[ea]", re.IGNORECASE)
_VUOTA = ("", "(vuota)", "-", "–")
_FOGLI = (".xlsx", ".xlsm")
_TAGLIATO = 5900   # di un documento piu' lungo resta solo l'inizio (dentro_i_documenti.py)
# Le unita' attaccate al numero: quelle che dicono la stessa cosa stanno insieme.
_UNITA = {u: k for k, uu in {
    "pz": "pz pezzi pezzo n nr pcs pc piece pieces ea stk stck stuck st ud uds un und unita unidad unidades unite unites unidade pza pzas", "kg": "kg kgs chili chilo kilo "
        "kilos", "g": "g gr grammi", "l": "l lt litri litro liter litre litres litros",
    "ml": "ml", "cl": "cl", "m": "m mt metri metro meter metre metres metros", "mq": "mq m2 m²", "mc": "mc m3 m³", "colli": "colli collo", "conf": "conf cf confezioni confezione pack packs paket pakete "
        "paquet paquets", "casse": "casse cassa cs case cases caisse caisses",
    "bott": "bt bott bottiglie bottiglia bottle bottles fl flasche flaschen bouteille bouteilles botella botellas garrafa garrafas", "cart": "ct crt cartoni cartone carton cartons karton "
        "kartons", "sacchi": "sacchi sacco sac sacs sack sacke saco sacos bag bags",
    "scat": "sc scatole scatola box boxes caja cajas cx caixa caixas boite boites kiste kisten", "rotoli": "rt rotoli rotolo roll rolls rolle rollen rollo rollos rolo "
        "rolos", "paia": "paia paio pair pairs paar paire paires"}.items() for u in uu.split()}
_QUANTO = re.compile(r"([-−–+]?) ?(\d(?:[\d.,'’ ]{0,14}\d)?) ?((?:m[23²³]|[^\W\d_]{1,12})\.?)?")
_PREZZO = re.compile(r"(?:[€$£] ?)?-?(?:\d{1,3}(?:\.\d{3})+(,)\d{1,2}|\d{1,3}(?:,\d{3})+(\.)\d{1,2}|\d{1,6}([.,])\d{1,2}|0([.,])\d{3})(?: ?(?:[€$£%]|eur|euro|kg|lt?))?", re.IGNORECASE)
_MILLE = re.compile(r"[-−–+]? ?[1-9]\d{0,2}[.,]\d{3}(?!\d)")
_CON_LA_VIRGOLA = re.compile(r"\b(?:quantita|q\.?ta|articol[oi]|prodott[oi]|descrizione|menge|anzahl|stuckzahl|beschreibung|bezeichnung|quantites?|designations?|produits?|quantidade|qtde?|descricao|"
                             r"artigos?|produtos?)\b")
_COL_PUNTO = re.compile(r"\b(?:qty|quantity|items?|products?|goods|description|price)\b")
_IN_LETTERE = re.compile(r"(?:un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici|venti|mezz[oa]|one|two|three|four|five|six|ten|twelve|half|eins?|eine|zwei|drei|vier|funf|sechs|zehn|une|deux|"
                         r"trois|quatre|cinq|dix|dos|tres|cuatro|cinco|diez|dois|duas|quatro|dez)\b")
_NON_QUANTI = re.compile(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\d{4}-\d{2}-\d{2}|\d{1,2}[:.]\d{2}(?::\d{2})?$|\+?\d{2,4}[ /.-]\d{4,}|\d{8,}")   # una data, un'ora, un telefono
# Che documento e': una bolla e la sua fattura parlano della stessa merce, e un reso non si aggiunge.
_GENERI = re.compile(r"\b(?:(?P<ordine>ordin[ei]\b|order\b|bestellung|auftrag|commande\b|pedidos?\b|encomenda)|(?P<preventivo>preventiv|offert|quot(?:e|ation)|angebot|devis\b|presupuest|orcament|pro ?forma)|"
                     r"(?P<consegna>boll[ae]\b|ddt\b|d\.d\.t|consegn|trasport|delivery|packing|lieferschein|livraison|albaran|remito)|(?P<fattura>fattur|invoice|rechnung|factur|fatura)|"
                     r"(?P<ricevuta>ricevut|scontrin|receipt|quittung|kassenbon|recus?\b|recib|ticket))")
_SUO_NUMERO = re.compile(r"\b(?:boll[ae]|ddt|document|fattur|ricevut|scontrin|deliver|invoice|receipt|lieferschein|rechnung|quittung|livraison|factur|recu|albaran|recib|fatura)[^\n]{0,40}?"
                         r"(?:\b(?:n|nr|num|no|numero|number|nummer)[.°º:]{0,2}|#) ?(\d[\d/-]{0,14})")
_RESO = re.compile(r"\b(?:res[oi]\b|nota (?:di |de )?(?:credito|reso)|restituzion|credit note|returns?\b|returned\b|refund|gutschrift|retoure|ruck(?:sendung|lieferung)|avoir\b|retours?\b|devoluc)")
# Un documento che non vale piu', o non ancora; e una nota che cambia quello che dice la tabella («mancano 10 viti», «non consegnato»).
_NON_VALE = re.compile(r"\b(?:annullat|stornat|bozza|bozze|sostituisce|sostituit|non valid|void\b|cancell?ed|draft|supersed|replaces|replaced|storniert|entwurf|ungultig|ersetzt|annule[es]?\b|brouillon|remplace|anulad|borrador|"
                       r"sustitu|cancelad|rascunho|substitu)")
_CORRETTA = re.compile(r"\b(?:corrett[oa]|rettific|correct(?:ed|ion)|amended|revised|korrig|berichtigt|corrig|rectifi|corregid|rectificad|retificad)")
_NON_TUTTO = re.compile(r"\b(?:manc(?:a|ano|ante|anti|ava|avano)|non (?:consegnat|arrivat|ricevut|pervenut|spedit)\w+|danneggiat\w+|rott[oaie]|scartat\w+|respint\w+|rifiutat\w+|res[oiae]|restituit\w+|da (?:consegnare|ricevere|spedire)|"
                        r"arretrat\w+|a saldo|in meno|in piu|missing|damaged|broken|rejected|returned|not (?:delivered|received|shipped)|back ?order\w*|fehl(?:t|en|end\w*|menge)|beschadigt\w*|nicht (?:geliefert|erhalten)|"
                        r"zuruck\w*|nachlieferung|manqu\w+|endommage\w*|casse[es]?|refuse[es]?|non (?:livre|recu)\w*|reliquat|falt[ae]n?|danad\w+|rot[oa]s?|rechazad\w+|no (?:entregad|recibid)\w+|pendientes?|"
                        r"danificad\w+|quebrad\w+|nao (?:entregue|recebid)\w*|pendentes?)\b")
_E_UNA_NOTA = re.compile(r"\W*(?:not[ae]|n\.? ?b|p\.? ?s|attenzione|avvis[oi]|osservazion\w+|annotazion\w+|notes?|remarks?|attention|warning|hinweis\w*|bemerkung\w*|achtung|remarques?|observa\w+|atencion|atencao|aviso)\b")
_DATATO = re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}(?:\.|st|nd|rd|th)? (?:de )?[^\W\d_]{3,10}\.?,? (?:de )?(?:19|20)\d\d\b|\bn(?:r|um|o)?[.°º]{0,2} ?\d{2,}", re.IGNORECASE)
_IN_PIU = re.compile(r"\(\d{1,3}\)|\b(?:copia|copy|kopie|copie)\b(?: (?:di|of|von|de)\b)?(?: ?\d{1,2}\b)?")   # «aprile (2)», «Copia di aprile»


def _letture(t, dec: str = "") -> tuple[tuple[float, ...], str]:
    """(i numeri che puo' voler dire, l'unita'). «1.200,00» sono milleduecento e «0,500» mezzo; «1,250», se non si sa qual e' il segno dei decimali, sono due letture. () = non e' un numero."""
    m = _QUANTO.fullmatch(" ".join(str(t).split()))
    unita = liscio(m[3] or "").strip(".") if m else ""
    if not m or unita and unita not in _UNITA:
        return (), ""
    c, spazi = re.sub(r"['’ ]", " ", m[2]), False
    if " " in c:   # «1 200»
        if not re.fullmatch(r"\d{1,3}(?: \d{3})+(?:[.,]\d{1,4})?", c):
            return (), ""
        c, spazi = c.replace(" ", ""), True
    segni = re.findall(r"[.,]", c)
    intero, _, coda = c.rpartition(segni[-1]) if segni else (c, "", "")
    if not segni:
        valori = [float(c)]
    elif len(set(segni)) == 2:   # l'ultimo e' quello dei decimali
        valori = [float(re.sub(r"\D", "", intero) + "." + coda)] if re.fullmatch(r"\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*", intero) else []
    elif len(segni) > 1:
        valori = [float(re.sub(r"\D", "", c))] if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", c) else []
    elif len(coda) != 3 or len(intero) > 3 or intero.startswith("0") or spazi or dec == segni[0]:
        valori = [float(f"{intero}.{coda}")]
    else:
        valori = [float(intero + coda)] + ([] if dec else [float(f"{intero}.{coda}")])
    return tuple(-v if m[1] and m[1] != "+" else v for v in valori), _UNITA.get(unita, "")


def _numero(t, dec: str = "") -> float | None:
    """«1.200,00» sono milleduecento, «2,5» due e mezzo. None = non e' un numero, o potrebbe esserne due."""
    v, _unita = _letture(t, dec)
    return v[0] if len(v) == 1 else None


def _del_foglio_excel(t: str) -> float | None:
    """In un foglio di Excel il punto e' sempre quello dei decimali."""
    return float(t) if re.fullmatch(r"-?\d{1,15}(?:\.\d{1,15})?", str(t).strip()) else _numero(t)


def _bello(n: float) -> int | float:
    return int(n) if n == int(n) else round(n, 3)


def _celle(riga: str) -> list[str]:
    for sep in ("|", "\t", ";"):
        if sep in riga:
            return [c.strip() for c in riga.strip().strip("|").split(sep)]
    return [c.strip() for c in re.split(r"\s{2,}", riga.strip())]


def _che(intestazione: str) -> str:
    t = liscio(intestazione).strip(" :.")
    return "cod" if _COD.fullmatch(t) else "qta" if _QTA.fullmatch(t) else "des" if _DES.fullmatch(t) else "um" if _UM.fullmatch(t) else "altro" if _ALTRE.fullmatch(t) else ""


def _testata(riga: str) -> list[str] | None:
    """Che cosa c'e' in ogni colonna: «Codice   Quantità   Descrizione» → ["cod", "qta", "des"]. None = non e' un'intestazione."""
    if len(riga) > 200 or not re.search(r"[^\W\d_]{2}", riga) or re.search(r"\d{3}", riga):
        return None
    celle = _celle(riga)
    if len(celle) == 1:   # un PDF che ha perso gli spazi larghi: parola per parola, e devono essere tutte intestazioni
        celle = riga.split()
        if not all(_che(c) for c in celle):
            return None
    tipi = [_che(c) for c in celle]
    return tipi if len(tipi) <= 12 and tipi.count("qta") == 1 and ("cod" in tipi or "des" in tipi) else None


def _forma(tipi: list[str]) -> re.Pattern:
    """La riga letta tutta insieme, quando le colonne non si dividono bene: un codice, un numero, delle parole."""
    pezzi, visto = [], set()
    for t in tipi:
        nome = f"?P<{t}>" if t and t not in visto else "?:"
        visto.add(t)
        pezzi.append({"cod": rf"({nome}\S{{1,24}})", "qta": rf"({nome}[-−–+]?\d(?:[\d.,]{{0,13}}\d)?(?: ?(?:pz|pezzi|kg|lt?|colli|pcs|stk?|bt|cf|conf|ct)\b\.?)?)", "um": rf"({nome}\S{{1,20}})", "des": rf"({nome}\S.{{0,120}}?)"}.get(t, r"(?:\S{1,20})"))
    return re.compile(r"\s{1,40}".join(pezzi), re.IGNORECASE)


def _leggi(testo) -> dict:
    """La tabella di un documento com'e' scritta: "righe" [(codice, nome, quanto, unita')], "altre" le righe con dei numeri che non si sono capite, "dubbio" una voce con una quantita' che non si legge."""
    fuori: dict = {"righe": [], "altre": [], "note": [], "titolo": "", "segni": set(), "dubbio": False}
    tipi, forma, vuote, prima = None, None, 0, []
    for riga in str(testo or "")[:60_000].splitlines()[:1500]:
        if t := _testata(riga):
            tipi, forma, vuote = t, _forma(t), 0
            fuori["titolo"], prima = "\n".join([fuori["titolo"], *prima]), []
            continue
        if not (r := riga.strip()):
            continue
        prima.append(r[:300])
        fuori["note"].append(r[:300])
        if not tipi:
            continue
        celle, dati, quanta, divise = _celle(riga), {}, tipi.index("qta"), "|" in r or "\t" in r or ";" in r
        if divise and 1 < len(celle) < len(tipi) + 2:   # le ultime caselle vuote non sempre ci sono
            celle = celle[:-1] if len(celle) > len(tipi) and not celle[-1] else [*celle, *[""] * (len(tipi) - len(celle))]
        pari = len(celle) == len(tipi)
        if pari and _letture(celle[quanta])[0]:
            dati = {t: c for t, c in reversed(list(zip(tipi, celle))) if t in ("cod", "des", "qta", "um")}
        elif not (divise and pari) and len(r) <= 200 and (m := forma.fullmatch(r)):   # «2 conf. da 50», nella sua casella, non sono 50
            dati = m.groupdict()
        fuori["segni"] |= {next(filter(None, m.groups())) for c in celle if (m := _PREZZO.fullmatch(c))}
        cod, des = (dati.get("cod") or "").strip(), (dati.get("des") or "").strip()
        if _letture(dati.get("qta") or "")[0] and (cod or des) and not somme._DI_TOTALE.match(liscio(cod or des)) and ("cod" not in tipi or re.search(r"\d|^[A-Z]{2,}", cod)):
            um = liscio(dati.get("um") or "").strip(".")
            fuori["righe"].append((cod, des, dati["qta"], _UNITA.get(um, um) or _letture(dati["qta"])[1]))
            fuori["dubbio"] |= bool(_NON_TUTTO.search(liscio(r))) and not re.match(r"[-−–]", dati["qta"].strip())   # «Dadi M8 | 50 | non consegnato»; «resi | -2» invece torna
            vuote = 0
            prima.pop()
            fuori["note"].pop()
            continue
        if re.search(r"\d", r):
            fuori["altre"].append(r[:400])
        if pari and not somme._DI_TOTALE.match(liscio(r)):
            suo = dict(reversed(list(zip(tipi, celle))))
            q, chi = liscio(suo["qta"]), suo.get("cod") if "cod" in tipi else suo.get("des")
            if dati:   # il numero c'e', e manca il codice: di chi e'?
                fuori["dubbio"] |= not cod and bool(des)
            elif chi and ("cod" not in tipi or re.search(r"\d", chi)) and not _NON_QUANTI.match(q) and (re.match(r"\W{0,3}[\d½¼¾]", q) or _IN_LETTERE.match(q)):
                fuori["dubbio"] = True
        vuote += 1
        if vuote > 6 and fuori["righe"]:   # la tabella e' finita da un pezzo
            tipi = None
    return fuori if len(fuori["righe"]) < 1000 else {**fuori, "righe": [], "dubbio": True}


def _decimali(lette: list[dict], testi: list[str]) -> str:
    """Il segno dei decimali di quei documenti: con un prezzo «1,20» accanto, «1.250» sono milleduecentocinquanta. "" = non si sa."""
    segni = set().union(*(x["segni"] for x in lette))
    if segni:
        return segni.pop() if len(segni) == 1 else ""
    t = liscio("\n".join(x[:3000] for x in testi))
    dec = "," if _CON_LA_VIRGOLA.search(t) and not _COL_PUNTO.search(t) else "." if _COL_PUNTO.search(t) and not _CON_LA_VIRGOLA.search(t) else ""
    quante = [r[2] for x in lette for r in x["righe"]]
    dubbie = [q for q in quante if _MILLE.match(q)]
    if dec and any(dec not in q for q in dubbie) and len(dubbie) == len(quante):   # «6.000», «8.000», e nessun «6»: potrebbe essere un programma che scrive sempre tre decimali
        return ""
    return dec


def tabella(testo) -> list[tuple[str, str, float]]:
    """[(codice, descrizione, quantita')] di un documento: una bolla, una ricevuta, un ordine. [] = dentro non c'e' una tabella cosi'."""
    letta = _leggi(testo)
    dec = _decimali([letta], [str(testo or "")])
    return [(c, d, q) for c, d, quanto, _um in letta["righe"] if (q := _numero(quanto, dec)) is not None]


# «Quante viti sono arrivate il 12 dicembre?», «che cosa c'e' nella prima bolla?»: non e' il totale di tutte.
_UN_DOCUMENTO = (r"(?:boll[ae]|ddt|consegn[ae]|ricevut[ae]|fattur[ae]|scontrin[oi]|deliver(?:y|ies)(?: notes?)?|receipts?|invoices?|lieferschein\w*|lieferung|belege?|rechnung|livraisons?|recus?|factures?|albaran\w*|recibos?|"
                 r"entregas?|facturas?|faturas?)")
_MESE = r"(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|okt|dec|dez|mai|juin|juil|aout|ene|abr|out)[a-z]{0,8}"
_UN_GIORNO = (rf"(?:\d{{1,2}}[/.-]\d{{1,2}}\b|\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}(?:\.|st|nd|rd|th|er|o)? (?:de |of |di )?{_MESE}\b|{_MESE} \d{{1,2}}(?:st|nd|rd|th)?\b|oggi|ieri|stamattina|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|"
              r"domenica|today|yesterday|heute|gestern|hier\b|aujourd'hui|hoy|ayer|hoje|ontem|(?:mon|tues|wednes|thurs|fri|satur|sun)day)")
_UNA_PARTE = re.compile(rf"\b(?:prim[ao]|second[ao]|terz[ao]|quart[ao]|ultim[ao]|first|second|third|last|erste[nr]?|zweite[nr]?|letzte[nr]?|premiere?|deuxieme|derniere?|primer[ao]?|segund[ao]|primeir[ao]) {_UN_DOCUMENTO}\b"
                        rf"|\b(?:arrivat|consegnat|ricevut|arrived|delivered|received|geliefert|erhalten|arrive|livre|recu|llega|recibi|entrega|chega|recebi)\w*(?:(?!\b(?:ordin|order|bestell|command|pedid|encomend|fogli|file))[^.?!;:]){{0,30}}? {_UN_GIORNO}"
                        rf"|\bam {_UN_GIORNO} (?:geliefert|erhalten|angekommen|eingegangen)|^\W*(?:il |on |am |le |el |em )?{_UN_GIORNO}[ ,]")
_NUMERATI = re.compile(rf"\b{_UN_DOCUMENTO}\b((?:[^\d.?!;:]{{0,25}}\d[\d/-]{{0,14}}){{1,12}})")


_SOLDI = re.compile(r"[€$£]|\b(?:spes[oaie]|spend\w*|spent|cost[aoi]\w*|pagat\w*|pagare|prezz\w+|euro|ausgegeben|kost\w+|bezahl\w*|depens\w+|cout\w*|prix|paye\w*|gast\w+|cuest\w+|precio\w*|custa\w*|preco\w*)\b")
_PEZZI = re.compile(r"\b(?:quant[iea]|quantit\w+|pezzi|arrivat\w*|how many|quantit(?:y|ies)|pieces|wie viele|stuck|menge|combien de|quantites?|cuant[oa]s|cantidad\w*|quant[oa]s|quantidade\w*)\b")


def _solo_una_parte(chiesto: str, documenti) -> bool:
    """Chiede di qualcuno di quei documenti, e non di tutti insieme; o dei soldi, e non dei pezzi."""
    t = liscio(chiesto)
    if _UNA_PARTE.search(t) or _SOLDI.search(t) and not _PEZZI.search(t):
        return True
    detti = {n for m in _NUMERATI.finditer(t) for n in re.findall(r"\d+", m[1])}
    suoi = [bool(detti & set(re.findall(r"\d+", _corto(d)))) for d in documenti]
    return any(suoi) and not all(suoi)


def _cartella(dove: str) -> str:
    return re.sub(r"[\\/][^\\/]*$", "", str(dove)).replace("\\", "/")


def _corto(dove: str) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


def _codice(c: str) -> str:
    """«A-101», «A 101» e «a101» sono lo stesso codice."""
    return re.sub(r"[\W_]+", "", liscio(c)).lstrip("0")


def _nome(d: str) -> str:
    return " ".join(re.findall(r"\w+", liscio(d)))


def _parole(d: str) -> list[str]:
    return [p for p in _nome(d).split() if len(p) > 2 or p.isdigit()]


def _uguali(a: str, b: str) -> bool:
    """La stessa parola, anche al plurale: «sacco» e «sacchi»; non «pane» e «panettone»."""
    n = max(len(a), len(b)) - 2
    return a == b or n >= 2 and not a[0].isdigit() and a[:max(n, 3)] == b[:max(n, 3)]


def _somiglia(a: str, b: str) -> bool:
    """Uno dei due nomi sta tutto dentro all'altro: «Latte» e «Latte intero 1 L» potrebbero essere la stessa cosa."""
    pa, pb = sorted((_parole(a), _parole(b)), key=len)
    return bool(pa) and all(any(_uguali(x, y) for y in pb) for x in pa)


def _estranei(a: str, b: str) -> bool:
    """Due nomi senza una parola in comune."""
    pa, pb = _parole(a), _parole(b)
    return bool(pa and pb) and not any(_uguali(x, y) for x in pa for y in pb)


def _accorda(lette: dict[str, list]) -> dict[str, list] | None:
    """Le stesse voci scritte in modi diversi («A-1» e «A1», o col codice in una bolla e col solo nome in un'altra) diventano una sola. None = non si sa se sono la stessa."""
    scritti: dict[str, dict[str, list[str]]] = {}   # codice nudo -> {com'e' scritto: i nomi che ha accanto}
    for righe in lette.values():
        for cod, des, _q, _um in righe:
            if cod:
                scritti.setdefault(_codice(cod), {}).setdefault(liscio(cod), []).append(des)
    vero: dict[str, tuple[str, str]] = {}   # com'e' scritto -> (codice, nome) di quella voce
    for modi in scritti.values():
        fatti: list[tuple[str, str]] = []
        for modo, nomi in modi.items():
            nomi = [n for n in nomi if n]
            if any(_estranei(nomi[0], n) for n in nomi[1:]):   # lo stesso codice per due cose
                return None
            nome = nomi[0] if nomi else ""
            if fatti and (not nome or not all(n for _m, n in fatti)):
                return None
            suo = next((x for x in fatti if not _estranei(x[1], nome)), None)
            fatti += [] if suo else [(modo, nome)]
            vero[modo] = suo or (modo, nome)
    per_nome: dict[str, set[str]] = {}
    for modo, nome in vero.values():
        if nome:
            per_nome.setdefault(_nome(nome), set()).add(modo)
    fuori, dove, unita, nomi_di = {}, {}, {}, {}
    for d, righe in lette.items():
        for cod, des, q, um in righe:
            if cod:
                k, nome = vero[liscio(cod)]
                cod, des = cod if k == liscio(cod) else k.upper(), des or nome
            elif len(gia := per_nome.get(_nome(des), ())) > 1:
                return None
            elif gia:
                k = next(iter(gia))
                cod = k.upper()
            else:
                k = "\n" + _nome(des)
            fuori.setdefault(d, []).append((cod, des, q))
            dove.setdefault(k, set()).add(d)
            unita.setdefault(k, set()).add(um)
            nomi_di.setdefault(k, des)
    if any(len(u - {"pz"} | ({""} if "pz" in u else set())) > 1 for u in unita.values()):   # sei bottiglie e due cartoni non fanno otto
        return None
    voci = list(nomi_di.items())
    for n, (k, a) in enumerate(voci):
        for j, b in voci[n + 1:]:
            if not dove[k] & dove[j] and (_nome(a) == _nome(b) if "\n" not in (k[:1], j[:1]) else _somiglia(a, b)):   # nello stesso documento sono due voci; in due documenti chissa'
                return None
    return fuori


def _una_copia(a: str, b: str, testo: str) -> bool:
    """Due file con lo stesso testo: e' una copia se lo dice il nome, o se dentro c'e' il numero o la data del documento. Le ricevute uguali di marzo e di aprile sono due acquisti."""
    nudo = lambda d: _nome(_IN_PIU.sub(" ", liscio(_corto(d).rpartition(".")[0]).replace("_", " ")))  # noqa: E731
    return nudo(a) == nudo(b) or bool(_DATATO.search(testo[:1500]))


def _che_documento(dove: str, letta: dict) -> str:
    nome = liscio(re.sub(r"[_\d]+", " ", _corto(dove)))
    m = _GENERI.search(nome) or _GENERI.search(liscio(letta["titolo"]))
    return "reso" if _RESO.search(nome) or _RESO.search(liscio(letta["titolo"])) else m.lastgroup if m else ""


def _gruppo(stato: dict) -> tuple[dict[str, list], list[tuple[str, str]], list[str]]:
    """({documento: righe}, [(copia, di chi)], [ancora da leggere]) della cartella dell'ultimo documento letto con una tabella cosi'. Tutto vuoto anche quando qualcosa non si capisce."""
    niente: tuple = ({}, [], [])
    letti = {d: t for d, t in (stato.get("documenti_letti") or {}).items() if not d.lower().endswith((*_FOGLI, ".csv", ".ods"))}
    tutte = {d: _leggi(t) for d, t in letti.items()} if len(letti) > 1 else {}
    con = {d: x for d, x in tutte.items() if x["righe"]}
    if len(con) < 2:
        return niente
    qui = _cartella(list(con)[-1])
    con = {d: x for d, x in con.items() if _cartella(d) == qui}
    uniche, copie, visti = {}, [], {}
    for d in sorted(con, key=lambda x: (len(_corto(x)), x)):   # «bolla 5530.pdf» prima di «bolla 5530 (1).pdf»
        testo = " ".join(letti[d].split())
        if testo not in visti:
            visti[testo], uniche[d] = d, con[d]
        elif _una_copia(d, visti[testo], letti[d]):
            copie.append((_corto(d), _corto(visti[testo])))
        else:
            return niente
    mancano, letti_li = [], {_corto(d).lower(): d for d in letti if _cartella(d) == qui}
    tipi = {_corto(d).rpartition(".")[2].lower() for d in con}
    del_nome = lambda f: set(re.findall(r"[^\W\d_]{3,}", liscio(f.rpartition(".")[0])))  # noqa: E731
    parole = set.intersection(*(del_nome(_corto(d)) for d in con))   # «bolla»: quella che hanno tutti nel nome
    for t in reversed(stato.get("letti_pc") or []):
        cartella, file = nomi_da_esempio.nell_elenco(t)
        if cartella and cartella.replace("\\", "/").rstrip("/").endswith(qui.split("/")[-1]) and file:
            uguali = {x.strip(): y.strip() for riga in re.findall(r"Identici, stesso contenuto byte per byte: ([^\n]+?)\. Gli altri", t) for x, y in re.findall(r"([^=,;]+?) = ([^=,;]+)", riga)}
            for f in file:
                if f.lower() in letti_li or f.rpartition(".")[2].lower() not in tipi or parole and not parole & del_nome(f):
                    continue
                gemello = uguali.get(f) or next((a for a, b in uguali.items() if b == f), "")
                if gemello and gemello.lower() in letti_li:
                    if not _una_copia(f, gemello, letti[letti_li[gemello.lower()]]):
                        return niente
                    copie.append((f, gemello))
                else:
                    mancano.append(f)
            break
    if len(uniche) < 2:
        return {}, copie, mancano
    righe = _senza_dubbi(uniche, {d: letti[d] for d in uniche},
                         {d: letti[d] for d in letti_li.values() if d not in con and _corto(d).rpartition(".")[2].lower() in tipi and (not parole or parole & del_nome(_corto(d)))}, bool(parole))
    return (righe, copie, mancano) if righe else niente


def _smentisce(nota: str) -> bool:
    """Una riga fuori dalla tabella che la cambia: «ANNULLATA», «Note: mancano 10 viti», «5 pezzi danneggiati»."""
    return bool(_NON_VALE.search(nota) or _NON_TUTTO.search(nota) and (_E_UNA_NOTA.match(nota) or re.search(r"\d", nota) or _IN_LETTERE.search(nota) or len(nota.split()) <= 6))


def _senza_dubbi(lette: dict[str, dict], testi: dict[str, str], senza: dict[str, str], stesso_nome: bool) -> dict[str, list] | None:
    """{documento: [(codice, nome, quanti)]}, o None se qualcosa in quei documenti non si capisce. «senza»: quelli della stessa cartella dove una tabella non si e' vista."""
    if any(x["dubbio"] for x in lette.values()) or any(len(t) >= _TAGLIATO for t in testi.values()):
        return None
    if any(_NON_VALE.search(t) or _CORRETTA.search(t) for d, x in lette.items() for t in (liscio(_corto(d).replace("_", " ")), liscio(x["titolo"]))) or any(_smentisce(liscio(r)) for x in lette.values() for r in x["note"]):
        return None
    generi = {_che_documento(d, x) for d, x in lette.items()} - {""}
    if len(generi) > 1 or "reso" in generi:   # la bolla e la sua fattura, o la merce tornata indietro
        return None
    numeri = [m[1] for x in lette.values() if (m := _SUO_NUMERO.search(liscio(x["titolo"])))]
    if len(numeri) != len(set(numeri)):   # la bolla 5512 e la bolla 5512 corretta
        return None
    if not (righe := _accorda({d: x["righe"] for d, x in lette.items()})):
        return None
    codici = {liscio(c) for x in lette.values() for c, _d, _q, _u in x["righe"] if c}
    forme = {re.sub(r"[^\W\d_]", "a", re.sub(r"\d", "9", c)) for c in codici}
    nomi = {n for x in lette.values() for _c, d, _q, _u in x["righe"] if len(n := _nome(d)) >= 3}
    def nomina(r: str) -> bool:
        """Una riga che non si e' capita, e che parla di una voce con un altro numero accanto."""
        t = liscio(r)
        primo = (t.split() or [""])[0]
        if somme._DI_TOTALE.match(t):
            return False
        if codici and re.search(r"\d", t[len(primo):]) and (primo in codici or re.search(r"\d", primo) and re.sub(r"[^\W\d_]", "a", re.sub(r"\d", "9", primo)) in forme):
            return True
        n = f" {_nome(t[len(primo):] if primo in codici else t)} "
        return any(f" {x} " in n and re.search(r"\d", n.replace(f" {x} ", " ", 1)) for x in nomi)
    if any(nomina(r) for x in lette.values() for r in x["altre"]):
        return None
    if any(stesso_nome or len(t.strip()) < 40 or any(nomina(r) for r in t.splitlines() if re.search(r"\d", r)) for t in senza.values()):   # una bolla scritta in un altro modo: i suoi pezzi mancherebbero
        return None
    dec = _decimali(list(lette.values()), list(testi.values()))
    fuori = {d: [(c, n, _numero(q, dec)) for c, n, q in rr] for d, rr in righe.items()}
    return None if any(q is None for rr in fuori.values() for _c, _n, q in rr) else fuori


def _somme(uniche: dict[str, list]) -> dict[str, tuple[str, str, list[float]]]:
    """{chiave: (codice, descrizione, [quanti in ogni documento])}. La chiave e' il codice, o il nome quando di codici non ce n'e'."""
    fuori: dict[str, tuple[str, str, list[float]]] = {}
    for righe in uniche.values():
        for cod, des, q in righe:
            k = liscio(cod or des)
            c, d, qq = fuori.get(k) or (cod, des, [])
            fuori[k] = (c, d or des, [*qq, q])
    return fuori


def _di_chi(voci: dict, col_codice: bool):
    """La funzione che da una casella del foglio dice quale voce e': dal codice, anche scritto senza trattini, o dal nome."""
    chiavi: dict[str, list[str]] = {}
    for k, (c, d, _qq) in voci.items():
        if x := _codice(c) if col_codice else _nome(d):
            chiavi.setdefault(x, []).append(k)
    return lambda cella: chiavi.get(_codice(cella) if col_codice else _nome(cella)) or []


def _foglio(stato: dict, voci: dict, chiesto: str) -> dict | None:
    """Il foglio dell'utente dove ci sono le stesse voci: quale colonna le nomina, quale e' da riempire, e quella dell'ordine. None anche quando una riga del foglio non si sa che voce e': lo zero sarebbe falso."""
    for dove, testo in reversed(list((stato.get("documenti_letti") or {}).items())):
        if not dove.lower().endswith(_FOGLI):
            continue
        for pezzo in re.split(r"(?m)^\[Foglio: ", testo)[1:] or [testo]:
            nome, _, dentro = pezzo.partition("]\n") if "]\n" in pezzo[:120] else ("", "", pezzo)
            righe = [_celle(r) for r in dentro.split("\n\n")[0].splitlines() if "|" in r]
            testa = next((i for i, r in enumerate(righe[:15]) if len(r) >= 2 and len([c for c in r if c not in _VUOTA]) >= 2 and not any(_letture(c)[0] for c in r)), None)
            if testa is None:
                continue
            nomi, corpo = righe[testa], [r for r in righe[testa + 1:] if len(r) == len(righe[testa])]
            for col_codice in (True, False):   # se di codici non ce n'e', il foglio ha solo i nomi
                chi_e = _di_chi(voci, col_codice)
                chi = max(range(len(nomi)), key=lambda i: sum(bool(chi_e(r[i])) for r in corpo), default=0)
                if sum(bool(chi_e(r[chi])) for r in corpo) >= max(2, len(voci) // 2):
                    break
            else:
                continue
            if len(testo) >= _TAGLIATO:   # e' stato tagliato: le altre righe non si vedono
                return None
            corpo = [r for r in corpo if r[chi] not in _VUOTA and not somme._DI_TOTALE.match(liscio(r[chi]))]
            des = next((i for i, n in enumerate(nomi) if _DES.fullmatch(liscio(n))), chi)
            quali = [chi_e(r[chi]) for r in corpo]
            prese = {k for kk in quali for k in kk}
            if any(len(kk) > 1 for kk in quali) or sum(map(len, quali)) != len(prese):   # due voci per una riga, o due righe per una voce
                return None
            for r, kk in zip(corpo, quali):
                if kk and _estranei(r[des], voci[kk[0]][1]) or not kk and any(_somiglia(r[des], d) for k, (_c, d, _q) in voci.items() if d and (k not in prese or _nome(r[des]) == _nome(d))):
                    return None
            vuote = [i for i, n in enumerate(nomi) if n not in _VUOTA and corpo and all(r[i] in _VUOTA for r in corpo)]
            dette = pronti_fogli._nominate([nomi[i] for i in vuote], chiesto)
            meta = next((i for i in vuote if nomi[i] in dette), vuote[0] if len(vuote) == 1 and _QTA.fullmatch(liscio(nomi[vuote[0]])) else None)
            attesi = next((i for i, n in enumerate(nomi) if _ATTESI.match(liscio(n)) and i != meta and any(_del_foglio_excel(r[i]) is not None for r in corpo)), None)
            return {"dove": dove, "foglio": nome if testo.count("[Foglio: ") > 1 else "", "nomi": nomi, "corpo": corpo, "quali": [kk[0] if kk else None for kk in quali],
                    "chi": chi, "des": des, "meta": meta, "attesi": attesi, "voci": voci}
    return None


def _nel_foglio(f: dict) -> list[tuple[str, str, int | float, float | None]]:
    """[(codice, nome, arrivati, ordinati)] per ogni riga del foglio."""
    return [(r[f["chi"]], r[f["des"]], _bello(sum(f["voci"][k][2])) if k is not None else 0, _del_foglio_excel(r[f["attesi"]]) if f["attesi"] is not None else None) for r, k in zip(f["corpo"], f["quali"])]


def nota(stato: dict, chiesto) -> str:
    """Le somme gia' fatte, sotto ai documenti appena letti. "" = non servono, o ne mancano da leggere."""
    chiesto = str(chiesto or "")[:6000]
    if not somme.vuole(chiesto):
        return ""
    uniche, copie, mancano = _gruppo(stato)
    if len(uniche) < 2 or _solo_una_parte(chiesto, [*uniche, *mancano]):
        return ""
    chiave = (frozenset(uniche), frozenset(copie), tuple(mancano), any(d.lower().endswith(_FOGLI) for d in stato.get("documenti_letti") or {}))
    if stato.get("contati") == chiave:
        return ""
    stato["contati"] = chiave
    qui = _cartella(next(iter(uniche)))
    if mancano:
        return (f"\n\nPer sommare voce per voce mancano ancora da leggere: {', '.join(mancano[:12])}. Leggili insieme, le somme le fa l'app: pc_file_leggi "
                + json.dumps({"azione": "leggi", "cartella": qui, "file": mancano[:12]}, ensure_ascii=False))
    voci = _somme(uniche)
    righe = [f"- {' '.join(x for x in (c, d) if x)}: {_bello(sum(qq))}" + (f" ({' + '.join(str(_bello(q)) for q in qq)})" if len(qq) > 1 else "") for c, d, qq in list(voci.values())[:60]]
    fuori = (f"\n\nCONTI GIA' FATTI da Jack, voce per voce, su {len(uniche)} documenti ({', '.join(_corto(d) for d in uniche)}): sono esatti, usa questi e non rifarli a mente.\n" + "\n".join(righe))
    if copie:
        fuori += "\nNon contati, perche' sono copie uguali: " + ", ".join(f"{a} (= {b})" for a, b in dict.fromkeys(copie)) + "."
    if f := _foglio(stato, voci, chiesto):
        fuori += (del_foglio := _del_foglio(f, chiesto))
        if pronti_fogli.dentro(chiesto):
            al_posto_suo.promessa(stato, del_foglio)
    return fuori


def _del_foglio(f: dict, chiesto: str) -> str:
    tutte, fuori = _nel_foglio(f), ""
    if f["attesi"] is not None and _CONFRONTA.search(liscio(chiesto)):
        ordine = f["nomi"][f["attesi"]]
        no = [f"{c} {n if n != c else ''} ({_bello(o)} in «{ordine}», {q} nei documenti)".replace("  ", " ") for c, n, q, o in tutte if o is not None and abs(o - q) >= 0.0005]
        senza = [c for c, _n, _q, o in tutte if o is None]   # la casella dell'ordine e' vuota, o non e' un numero: non si puo' dire che torna
        fuori += (f"\nCONFRONTO con la colonna «{ordine}» di «{_corto(f['dove'])}»: "
                  + (f"non tornano {len(no)}: " + "; ".join(no[:30]) + f". Gli altri {len(tutte) - len(no) - len(senza)} tornano." if no else "tornano tutti." if not senza else "gli altri tornano.")
                  + (f" Senza un numero in «{ordine}»: {', '.join(senza[:10])}." if senza else ""))
    if f["meta"] is not None:
        righe = [{f["nomi"][f["chi"]]: c, f["nomi"][f["meta"]]: q} for c, _n, q, _o in tutte]
        fuori += (f"\nPer riempire la colonna «{f['nomi'][f['meta']]}», la chiamata pronta (quello che nei documenti non c'e' e' 0): pc_foglio "
                  + json.dumps({"file": [f["dove"]], **({"foglio": f["foglio"]} if f["foglio"] else {}), "che": "compila", "righe": righe[:200]}, ensure_ascii=False))
    if in_piu := [" ".join(x for x in (c, d) if x) for k, (c, d, _q) in f["voci"].items() if k not in f["quali"]]:
        fuori += f"\nNei documenti c'e' anche quello che nel foglio non c'e': {', '.join(in_piu[:10])}. Dillo all'utente."
    return fuori


# ------------------------------------------------------------------ il numero sbagliato, prima che ci arrivi

def _conti(stato: dict, chiesto: str) -> dict | None:
    if not somme.vuole(chiesto):
        return None
    uniche, _copie, mancano = _gruppo(stato)
    f = _foglio(stato, _somme(uniche), chiesto) if len(uniche) >= 2 and not mancano and not _solo_una_parte(chiesto, uniche) else None
    return {**f, "numeri": {n for d in uniche for n in re.findall(r"\d+", _corto(d))}} if f else None   # «bolla 5512»: un numero che dice quale documento


def _stesso(scritto, giusto: float) -> bool:
    """Quello che sta per scrivere puo' essere il numero giusto? «3,55» e 3.55 si'. Una formula non si giudica."""
    if isinstance(scritto, (int, float)):
        return abs(scritto - giusto) < 0.0005
    testo = str(scritto).strip()
    return testo.startswith("=") or any(abs(v - giusto) < 0.0005 for v in _letture(testo)[0])


def sbagliati(stato: dict, a: dict, chiesto) -> str:
    """Sta per scrivere in quella colonna un numero che dai documenti non viene. La seconda volta passa: forse vuole altro."""
    chiesto = str(chiesto or "")[:6000]
    righe, file = a.get("righe"), a.get("file")
    if a.get("che") != "compila" or not isinstance(righe, list) or not (f := _conti(stato, chiesto)) or f["meta"] is None:
        return ""
    file = [file] if isinstance(file, str) else list(file or []) if isinstance(file, (list, tuple)) else []
    if file and _corto(f["dove"]).lower() not in [_corto(x).strip().lower() for x in file]:   # e' un altro foglio
        return ""
    chi, meta = f["nomi"][f["chi"]], f["nomi"][f["meta"]]
    tutte = _nel_foglio(f)
    giusti = {(_codice if f["chi"] != f["des"] else _nome)(c): (n, q) for c, n, q, _o in tutte}
    per_nome = {_nome(n): (c, q) for c, n, q, _o in tutte}
    no, detti = [], 0
    for r in [r for r in righe if isinstance(r, dict)][:300]:
        suo = {liscio(str(k)): v for k, v in r.items()}
        scritto = suo.get(liscio(meta))
        if scritto is None:
            continue
        detti += 1
        cella = str(suo.get(liscio(chi)) or "")
        trovato = giusti.get(_codice(cella) if f["chi"] != f["des"] else _nome(cella)) if cella else None
        trovato = trovato or next((per_nome[_nome(str(v))] for v in suo.values() if _nome(str(v)) in per_nome), None)
        if trovato and not _stesso(scritto, trovato[1]):
            no.append(f"{suo.get(liscio(chi)) or trovato[0]}: hai messo {scritto}, e fa {trovato[1]}")
    mancano = len(tutte) - detti
    if not detti or not no and mancano <= 0 or stato.get("conti_detti") == (firma := json.dumps(righe, ensure_ascii=False, sort_keys=True, default=str)[:20_000]):
        return ""
    stato["conti_detti"] = firma
    return ("NON SCRITTO: " + ("i numeri non sono quelli dei documenti. " + "; ".join(no[:12]) + "." if no else f"ne mancano {mancano}: vanno riempite tutte, e quello che nei documenti non c'e' e' 0.")
            + _del_foglio(f, "").split("\nNei documenti")[0].replace("la chiamata pronta", "la chiamata giusta"))


# Un numero nella risposta, col segno di quello che conta: un prezzo, una data e «in 3 bolle» non sono pezzi arrivati.
_DETTO = re.compile(r"(?<![\w.,/:€$£-])(?<![€$£] )(\d{1,6}(?:[.,]\d{1,3}){0,3})(?![\w/:]|[.,]\d| ?(?:€|\$|£|%|euro?s?\b|dollar|percent|per cento|prozent)| ?(?:documenti|boll[ae]|ddt|"
                    r"consegn[ae]|ricevut[ae]|fattur[ae]|scontrin[oi]|file|volt[ae]|giorn[oi]|"
                    r"deliver(?:y|ies)|documents?|receipts?|invoices?|times?|days?|lieferung|lieferscheine?|belege?|mal\b|tage?\b|livraisons?|bons?\b|recus?|fois|jours?|entregas?|albaran|recib|facturas?|"
                    r"veces|dias?|vezes)|"
                    r"\.? (?:de )?(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|okt|dec|dez|mai|juin|juil|aout|ene|abr|out)[a-z]{0,8}\b)")


def a_mente(stato: dict, chiesto, risposta) -> str:
    """Nella risposta, accanto a una voce, c'e' un numero che non e' quello dei documenti, e quello giusto non c'e'. "" = va bene."""
    chiesto = str(chiesto or "")[:6000]
    if not isinstance(risposta, str) or not (f := _conti(stato, chiesto)):
        return ""
    righe, no, tutte = [r for r in risposta[:12_000].splitlines() if 3 < len(r) <= 400], [], _nel_foglio(f)
    for (c, n, q, o), k in zip(tutte, f["quali"]):
        chi = [liscio(x) for x in (n, c) if len(liscio(x)) >= 3]
        for r in righe:
            t = liscio(r)
            uno = next((x for x in chi if re.search(rf"(?<!\w){re.escape(x)}(?!\w)", t)), "")
            if not uno or sum(liscio(x[1]) in t for x in tutte) > 1:   # una riga con due voci non si sa di chi e' il numero
                continue
            scritti = _DETTO.findall(t.replace(uno, " ; ").replace(liscio(c), " ; "))
            detti = [v for x in scritti if x not in f["numeri"] and (v := _letture(x)[0])]
            c_e = lambda x: any(abs(v - x) < 0.0005 for vv in detti for v in vv)  # noqa: E731
            if not detti or c_e(q) or o is not None and c_e(abs(o - q)):
                continue
            # «4 nella prima, 6 nella seconda, 6 nella terza», «bolla 5512: 4»: e' quanti ce n'erano in ogni documento, non il totale
            buoni = [*((o,) if o is not None else ()), *(f["voci"][k][2] if k is not None and (len(detti) > 1 or len(detti) < len(scritti)) else ())]
            if not all(any(abs(v - b) < 0.0005 for v in vv for b in buoni) for vv in detti):
                no.append(f"{n if n != c else c}: hai scritto {', '.join(str(_bello(vv[0])) for vv in detti[:3])}, e nei documenti fa {q}")
                break
    if not no:
        return ""
    return "I numeri non sono quelli dei documenti. " + "; ".join(no[:12]) + "." + _del_foglio(f, "quali non tornano").split("\nPer riempire")[0] + "\nCorreggi la risposta, e il foglio se li hai gia' scritti li'."
