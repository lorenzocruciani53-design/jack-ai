"""Le spese mediche da portare al CAF: quali vanno bene, quali no e perche', contate dal programma (2/1/2027).

Provando Jack con un'AI vera, su dodici ricevute: ci ha messo il medico pagato in contanti, ha lasciato fuori lo scontrino della farmacia, non ha detto che su una non c'e' scritto come e' stata pagata, e ha contato due volte
la stessa. I fatti stanno scritti (quando, quanto, per chi, come), e le regole sono sempre quelle: conta il giorno in cui si paga; medici, dentisti e ottici solo con carta, bancomat o bonifico; farmacia e ticket anche in
contanti; creme e integratori no; il veterinario va a parte.
- vuole(chiesto):  parla di spese mediche da scalare, o di CAF e 730 con delle ricevute;
- leggi(testo):  i fatti di una ricevuta, com'e' scritta;
- nota(stato, chiesto, testi):  l'elenco gia' pronto, il totale, e chi resta fuori col perche';
- fermo(stato, a):  il foglio che l'AI sta per creare non ha quelle righe: "" = va bene. Le ricevute messe a parte, in un foglio o sotto un titolo di quelle che restano fuori, non contano;
- totale_in_fondo(stato, a):  l'elenco e' giusto, il totale in fondo l'ha chiesto e non c'e': lo mette il programma.
Nel dubbio si dice il dubbio: una ricevuta che non si e' capita sta scritta nella nota, non sparisce.
Le regole scritte in un documento dell'utente valgono di piu', e si dice. Solo regole. Sta sul server."""
from __future__ import annotations

import datetime
import re
from decimal import Decimal, InvalidOperation

from .quale_riga import liscio

_SPESE = re.compile(r"\b(?:spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae])\b[^.!?\n]{0,30}\b(?:medic(?:he|a|o|i)|sanitari[ae]|dal dottore|del dentista|della farmacia|veterinari\w+)\b")
_DA_SCALARE = re.compile(r"\b(?:caf|730|detra\w{2,8}|detrazion[ei]|scalar\w{1,3}|scaric(?:are|arle|o)|dichiarazione|modello unico|commercialista|patronato)\b")
_CARTE = re.compile(r"\b(?:spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae])\b")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_DATA = re.compile(rf"\b(\d{{1,2}})(?:°|º)?(?:[/.-](\d{{1,2}})[/.-]| (?:di )?({'|'.join(MESI)}) )(\d{{4}}|\d{{2}})\b")
_CIFRA = r"(?:\d{1,3}(?:\.\d{3}){1,3}|\d{1,7})"
_SOLDI = re.compile(rf"(?<![\d.,/])({_CIFRA},\d{{2}})(?![\d,/])|(?:€|\beuro?\b)\s{{0,3}}({_CIFRA}(?:\.\d{{2}})?)(?![\d/]|[.,]\d|\s?cent)|(?<![\d.,/])({_CIFRA}(?:\.\d{{2}})?)\s{{0,3}}(?:€|euro?\b)(?!\s{{0,3}}\d)")   # «80,00», «euro 80», «80 €»
_TONDO = re.compile(rf"\b(?:totale|importo|a pagare|da pagare|pagato)\b[\s:=.-]{{1,12}}({_CIFRA}(?:\.\d{{2}})?)$")   # «Totale: 80», senza euro
_E_RICEVUTA = re.compile(r"\b(?:ricevuta|fattura|scontrino|documento commerciale|parcella|ticket|quietanza)\b")
_EMESSA = re.compile(r"\b(?:ricevuta|fattura|scontrino|documento commerciale|parcella|quietanza)\b[^\n\d]{0,30}\d")
_NUMERO = re.compile(r"\b(?:ricevuta|fattura|scontrino|documento|parcella|quietanza|ticket|doc)\b(?:[^\n\d]{0,30}?\b(?:n|nr|num|numero)\b[\s.:°º]{0,4}|\s)([a-z]{0,4}[-/]?\d[\w/-]{0,15})(?![\w,]|\s?(?:€|euro))")
_NUMERO_SOLO = re.compile(r"(?m)^\s{0,6}(?:n|nr|num|numero)\b[\s.:°º]{1,4}([a-z]{0,4}[-/]?\d[\w/-]{0,15})(?![\w,])")
_PER_CHI = re.compile(r"(?im)\b(?:paziente|cliente|assistit[oa]|intestat[oa] a|intestatari[oa]|spett\.? ?le|prestazione (?:resa )?a|per il signor|per la signora|sig\.?(?:ra)?)\s{0,2}[:.]?\s{1,3}([A-ZÀ-Ý][\w'’]{1,30}(?:[ \t]{1,2}[A-ZÀ-Ý][\w'’]{1,30}){0,3})")
_DOPO_IL_NOME = re.compile(r"(?i)\s(?:nat[oa]|c\.?f|codice|cod|residente|via|il|del|data|tel|di anni)\b.*")
_NASCITA = re.compile(r"\b(?:nat[oa]|nascita|nasc|d\.n)\b[^\d]{0,60}$")   # «nata a Parma il 12/03/1980»: non e' il giorno della ricevuta
_NON_PAGATA = re.compile(r"\b(?:non (?:e'? |risulta )?(?:ancora )?(?:stat[ao] )?(?:pagat|saldat)[ao]|da saldare|in attesa di pagamento|scadenza (?:del )?pagamento|(?:pagamento|pagare|saldo|versare)\b[^\n]{0,60}\b(?:entro|scadenza|(?:30|60|90) (?:gg|giorni)))\b")
_DA_PAGARE = re.compile(r"\bda pagare\b")   # «Totale da pagare 120,00», e sotto «Pagamento: bancomat»: e' pagata
_E_STATA_PAGATA = re.compile(r"\b(?:(?:pagat|saldat)[oa] (?:il|l'|in|con|a mezzo|tramite|mediante)\b|pagato:|quietanzat[oa]|per quietanza|(?:ricevo|ricevut[oa]) (?:in )?(?:il )?pagamento)")
_PAGATA = re.compile(r"\b(?:pagat[oa]|saldat[oa]|incassat[oa]|pagamento|quietanzat[oa])\b")
_TRACCIATO = re.compile(r"\b(carta(?: di (?:credito|debito))?|bancomat|pagobancomat|bonifico|pos|assegno|satispay|paypal|bollettino|pagopa|addebito|apple pay|google pay|carte|pagamento elettronico|mastercard|visa)\b")
_CONTANTI = re.compile(r"\b(?:contant[ei]|cash)\b")
_VETERINARIO = re.compile(r"\bveterinari\w*\b")
_PUBBLICO = r"(?:a\.?s\.?l\b|ausl\b|ats\b|asst\b|usl\b|a?ulss\b|asp\b|aou\b|irccs\b|azienda (?:sanitaria|ospedalier\w|usl|socio|universitaria|unita)|ospedal[ei]\b|policlinico\b|presidio ospedaliero|servizio sanitario|cup\b)"
_ASL = re.compile(rf"^\W{{0,3}}(?:regione [\w' -]{{2,30}}[,:-] ?)?(?:la |l'|il )?{_PUBBLICO}|\b(?:emess[ao] da|rilasciat[ao] da|a favore di|beneficiario:?|creditore:?) ?(?:la |l'|il |dall')?{_PUBBLICO}")   # solo se e' lei a fare la ricevuta: «gia' primario Ospedale San Carlo» e' un privato
_TICKET = re.compile(r"(?<!senza )(?<!non e' un )(?<!non e un )(?<!soggetto a )(?<!no )\bticket\b")
_PRIVATO = re.compile(r"^\W{0,3}(?:dott|dr\b|d\.ssa|prof|studio|ambulatorio|medico|sig)")
_FARMACIA = re.compile(r"\b(?:farmacia|farmaceutic\w+|parafarmacia)\b")
_LI_VICINO = re.compile(r"\b(?:presso|sopra|sotto|accanto|vicino|fronte|dietro|ricetta|ritir\w+)\b")
_OTTICO = re.compile(r"\bottic[ao]\b")
_BUONA = re.compile(r"\b(?:farmac[oi]|medicinal[ei]|medicin[ae]|dispositiv[oi] medic[oi]|disp\.? med\w*|ticket|omeopatic[oi]|galenic[oi]|sop|otc|tachipirina|paracetamolo|ibuprofene|aspirina|cardioaspirina|amoxicillina|antibiotic[oi]|aerosol|siringhe|insulina)\b")
_NON_BUONA = re.compile(r"\b(?:parafarmac[oi]\w*|cosmetic\w*|crema viso|integrator[ei]|alimentar\w*|igiene|shampoo|dentifrici\w*|profum\w*|bagnoschiuma|deodorant\w|sapone|rossetto|non detraibil\w)\b")
_NON_UN_PRODOTTO = re.compile(r"\b(?:iva|contant\w|cash|resto|sconto|sub ?totale|pagat\w|pagamento|elettronic\w|arrotondament\w|punti|bollo|credito|debito|bancomat|carta|pos|satispay|capitale|abbuono|omaggio|importo|tot)\b")
_DETRAIBILE = re.compile(r"(?<!non )\bdetraibil\w")
_ISTRUZIONI = re.compile(r"\b(?:vanno bene|portate(?:ci)?|non mettete\w*|si scalano|si detraggono|chiedete|istruzioni|bisogna|ricordatevi|gentili client\w)\b")   # il foglio del CAF con le regole non e' una ricevuta
_TOTALE = re.compile(r"\b(?:totale|importo|da pagare|netto a pagare)\b")
_TOTALE_VERO = re.compile(r"\b(?:totale|netto a pagare|da pagare)\b")
_NON_IL_TOTALE = re.compile(r"\b(?:superior[ei]|oltre (?:i |gli |euro |€ ?)?\d|di cui|(?:totale|importo) iva(?! (?:compres|inclus))|capitale|cap\.? ?soc|non detraibil\w)\b")   # «bollo di 2,00 euro per importo superiore a 77,47»


def vuole(chiesto) -> bool:
    t = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return bool(_SPESE.search(t) and (_DA_SCALARE.search(t) or re.search(r"\b(?:elenco|foglio|excel|totale|somma\w*|quant[oe])\b", t))) and not re.search(r"\b(?:assicurazione|polizza|rimborso della)\b", t)


def _data(m: re.Match) -> datetime.date | None:
    try:
        anno = int(m[4]) + (2000 if len(m[4]) == 2 else 0)
        return datetime.date(anno, int(m[2]) if m[2] else MESI.index(m[3]) + 1, int(m[1]))
    except ValueError:
        return None


def _euro(s: str) -> Decimal:
    """«1.250,00», «1.250», «80», «80.00»"""
    s = s.replace(".", "").replace(",", ".") if "," in s or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s) else s
    try:
        return Decimal(s)
    except InvalidOperation:
        return Decimal(0)


def _soldi(riga: str) -> list[Decimal]:
    """Gli importi di una riga (liscia), anche tondi: «Totale: 80 euro» faceva sparire la ricevuta (2/1/2027)."""
    if re.search(r"\bcap(?:itale|\.)? ?soc", riga):
        return []
    return [_euro(m[1] or m[2] or m[3]) for m in _SOLDI.finditer(riga)] or ([_euro(m[1])] if (m := _TONDO.search(riga.rstrip(" .-"))) else [])


def _date(t: str) -> list[datetime.date]:
    """I giorni scritti, senza quello in cui e' nato il paziente."""
    return [d for m in list(_DATA.finditer(t))[:20] if not _NASCITA.search(t[max(0, m.start() - 80):m.start()]) and (d := _data(m))]


def scritto(v: Decimal) -> str:
    intero, cent = f"{v:.2f}".split(".")
    return re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ".", intero) + "," + cent


def bella(d: datetime.date | None) -> str:
    return f"{d.day:02d}/{d.month:02d}/{d.year}" if d else "giorno non scritto"


def _un_altro_foglio(lisce: list[str], t: str) -> bool:
    """Le istruzioni del CAF: parlano di ricevute, e magari di un importo «per esempio». Una ricevuta con in fondo «Gentili clienti, ad agosto siamo chiusi» no (2/1/2027)."""
    if not _ISTRUZIONI.search(t):
        return False
    return not _EMESSA.search(t) or not any(_TOTALE.search(r) and _soldi(r) for r in lisce) and not _PAGATA.search(t) or any(re.search(r"\b(?:caf|istruzioni|promemoria|patronato|cosa portare|che cosa portare)\b", r) for r in lisce[:3])


def _righe(testo) -> tuple[list[str], list[str], str]:
    righe = [r.strip() for r in str(testo or "")[:20_000].split("\n") if r.strip()][:120]
    return righe, [liscio(r).replace("’", "'") for r in righe], liscio(str(testo or "")[:20_000]).replace("’", "'")


def non_capita(file: str, testo) -> str:
    """Sembra una ricevuta e non si e' saputa leggere: perche'. "" = non e' una ricevuta. Prima spariva in silenzio, e il totale sembrava giusto (2/1/2027)."""
    righe, lisce, t = _righe(testo)
    if t.lstrip().startswith("[foglio:"):
        return ""
    if re.search(r"\b(?:scontrino|ricevuta|fattura|parcella|quietanza)\b", re.sub(r"[\W_\d]+", " ", liscio(_nome(file)).rpartition(".")[0])) and len(t.strip()) < 40:
        return "dentro non c'e' testo che si riesca a leggere (forse e' una foto)"
    if not _E_RICEVUTA.search(t[:1500]) or _un_altro_foglio(lisce, t) or not re.search(r"\d", t) or not _EMESSA.search(t[:1500]) and not any(_E_RICEVUTA.search(r) for r in lisce[:4]):
        return ""
    if re.match(r"\W{0,3}(?:ciao|car[oaie]\b|gentil|buon|salve|spett|egreg)", t) and not any(map(_soldi, lisce)):   # «Ciao Ada, ti mando la ricevuta alle 18»
        return ""
    return "non si capisce l'importo" if not any(map(_soldi, lisce)) else "non c'e' scritto il giorno" if not _date(t) else "non si capisce com'e' fatta"


def _tipo(lisce: list[str], t: str) -> str:
    """Chi l'ha fatta: contano le prime righe, non una parola in mezzo al curriculum del medico."""
    testa, privato = lisce[:5], bool(lisce and _PRIVATO.search(lisce[0]))
    if _VETERINARIO.search(t):
        return "veterinario"
    if any(_FARMACIA.search(r) and not _LI_VICINO.search(r) and not (privato and i and not re.match(r"\W{0,3}(?:\w{3,10} )?(?:para)?farmacia", r)) for i, r in enumerate(testa)):
        return "farmacia"
    if not privato and any(_ASL.search(r) for r in testa) or _TICKET.search(t):
        return "asl"
    return "farmacia" if not privato and _FARMACIA.search(t) else "ottico" if _OTTICO.search(t) else "privato"


def _dal_banco(lisce: list[str], totale: Decimal | None) -> tuple[Decimal, Decimal, list[str], bool]:
    """Lo scontrino della farmacia: (quello che si scala, creme e simili, i prodotti che non si sa, se l'importo e' da ricontrollare)."""
    buone, no, ignote, non_so = Decimal(0), Decimal(0), Decimal(0), []
    for r in lisce:
        if not (soldi := _soldi(r)) or _TOTALE.search(r) and not _NON_BUONA.search(r):
            if soldi and _DETRAIBILE.search(r):   # «Totale detraibile 6,50»
                return soldi[-1], max((totale or soldi[-1]) - soldi[-1], Decimal(0)), [], False
            continue
        if _TOTALE.search(r):
            continue
        if _NON_BUONA.search(r):
            no += soldi[-1]
        elif _BUONA.search(r):
            buone += soldi[-1]
        elif not _NON_UN_PRODOTTO.search(r) and not _E_RICEVUTA.search(r):
            ignote += soldi[-1]
            non_so.append(re.sub(r"\s{2,}", " ", r)[:60])
    somma = buone + ignote
    if totale is None:
        return somma, no, non_so, bool(non_so)
    if not no and not buone:   # solo il totale, o nomi che non dicono niente
        return totale, no, non_so, True
    if somma + no == totale:
        return somma, no, non_so, bool(non_so)
    return (somma if Decimal(0) < somma <= totale else max(totale - no, Decimal(0))), no, non_so, True   # uno sconto, o una riga che non si e' letta


def leggi(testo) -> dict | None:
    """{"chi", "tipo", "per", "fatta": data, "pagata": data | None, "come": "carta" | "contanti" | "" | "?" (tutti e due), "importo": Decimal, "fuori": Decimal (creme e simili), "da_pagare": bool, "numero", "non_so": [prodotti]}"""
    righe, lisce, t = _righe(testo)
    if len(righe) < 3 or len(t) > 6000 or not _E_RICEVUTA.search(t) or not any(map(_soldi, lisce)) or not (date := _date(t)) or t.lstrip().startswith("[foglio:") or _un_altro_foglio(lisce, t):
        return None
    chi = next((r for r in righe if re.search(r"[^\W\d_]{3}", r) and not r.startswith(("[", "«", "#"))), righe[0])[:80]
    tipo = _tipo([r for r in lisce if re.search(r"[^\W\d_]{3}", r) and not r.startswith(("[", "«", "#"))], t)
    modi = [r for r in lisce if (_TRACCIATO.search(r) or _CONTANTI.search(r)) and not _DA_PAGARE.search(r) and not _NON_PAGATA.search(r)]
    in_sospeso = bool(_DA_PAGARE.search(t)) and not (modi and not (all("bonifico" in r for r in modi) and re.search(r"\b(?:iban|coordinate|entro|scadenza)\b", t)))   # «Totale da pagare», e sotto non dice che e' stata pagata
    da_pagare = bool(_NON_PAGATA.search(t) or in_sospeso) and not _E_STATA_PAGATA.search(t)
    pagate = [r for r in lisce if _PAGATA.search(r) and not _DA_PAGARE.search(r) and not _TOTALE.fullmatch(r.split(" euro")[0].strip())]
    pagamento = next((r for r in reversed(pagate) if _CONTANTI.search(r) or _TRACCIATO.search(r)), "")
    if not pagamento and not da_pagare:   # «Contanti 52,90» su una riga sua, in fondo allo scontrino
        sue = [r for r in lisce[-6:] if _CONTANTI.search(r) or _TRACCIATO.search(r)]
        pagamento = sue[0] if len(sue) == 1 else ""
    come = "" if da_pagare or not pagamento else "?" if _CONTANTI.search(pagamento) and _TRACCIATO.search(pagamento) else "contanti" if _CONTANTI.search(pagamento) else _TRACCIATO.search(pagamento)[1]
    quando = next((d[0] for r in reversed(pagate) if (d := _date(r))), None)
    vicine = [d for d in date if d.year >= max(x.year for x in date) - 2]   # non quella di un'autorizzazione del 1998
    fatta = next((d[0] for r in lisce if (_E_RICEVUTA.search(r) or re.match(r"\W{0,3}data\b(?! (?:di )?nascita)", r)) and not _PAGATA.search(r) and (d := _date(r))), vicine[0])
    totali = [(bool(_TOTALE_VERO.search(r)), s[-1]) for r in lisce if _TOTALE.search(r) and not _NON_IL_TOTALE.search(r) and (s := _soldi(r))]
    totale = next((v for vero, v in reversed(totali) if vero), totali[-1][1] if totali else None)
    importi = [v for r in lisce if not _NON_IL_TOTALE.search(r) for v in _soldi(r)] or [v for r in lisce for v in _soldi(r)]
    no, non_so, incerto = Decimal(0), [], totale is None and len(set(importi)) > 1
    importo = totale if totale is not None else max(importi)
    if tipo == "farmacia":
        importo, no, non_so, incerto = _dal_banco(lisce, totale if totale is not None or len(importi) > 1 else importi[0])
    per = _DOPO_IL_NOME.sub("", re.sub(r"\s+", " ", m[1])).strip() if (m := _PER_CHI.search("\n".join(righe))) else ""
    senza_date = _DATA.sub(" ", t)
    numero = m[1].strip("/-") if (m := _NUMERO.search(senza_date) or _NUMERO_SOLO.search(senza_date)) else ""
    return {"chi": chi, "tipo": tipo, "per": per, "fatta": fatta, "pagata": None if da_pagare else quando or fatta, "giorno_detto": quando is not None, "come": come, "importo": importo, "fuori": no,
            "da_pagare": da_pagare, "in_sospeso": da_pagare and not _NON_PAGATA.search(t), "incerto": incerto, "non_so": non_so[:6], "numero": numero, "uguale": " ".join(t.split())}


# ---- chi non ci va
_PARENTI = r"(?:figli[aoe]|moglie|marito|madre|padre|mamma|papa|sorella|fratello|nonn[aoi]|suocer[aoi]|zi[aoi]|compagn[ao])"
_IN_MEZZO = (rf"le|la|il|lo|i|gli|quelle|quella|quello|quelli|cose|roba|spese|spesa|ricevute|ricevuta|scontrini|scontrino|fatture|fattura|carte|medic\w{{1,3}}|sanitari\w|nell'elenco|nella lista|nel foglio|nel conto|nel totale|anche|neanche|nemmeno|neppure|pero|pure|"
             rf"di|del|della|dei|mi[ao]|mie|miei|nostr\w|{_PARENTI}|signor[ae]?|e|ne|per|contare|considerare|mettere|includere|conto")
_NON_METTERE = r"(?:mett\w{1,8}|inser\w{2,8}|inclu\w{2,6}|consider\w{2,5}|cont(?:are|arle|arla|armi|i|ate|iamo)|conteggi\w{1,5}|calcol\w{1,5}|aggiung\w{1,5}|voglio|vorrei|serv(?:e|ono)|port\w{1,5}|sommar\w{0,3}|segnar\w{0,3}|riport\w{1,4}|comprend\w{2,4}|tener\w{0,2}|ci vanno|ci va) "
_ESCLUDI = r"(?:esclud\w{1,6}|togli\w{0,5}|leva\w{0,4}|lasci\w{1,6} (?:fuori|stare|perdere)|salta\w{0,3}|ignor\w{1,4}|scart\w{1,5}|elimin\w{1,5})"
_DOPO_NO = (r"(?:no\b(?!\s?\?|\s(?:so|ho|problem))|non (?:(?:va|vanno)(?: (?:mess|contat|inserit|inclus|considerat|portat)\w|(?=\s?(?:[,.;!?)]|$)))|serv(?:e|ono)\b|c'entra|ci va|(?:la|le|lo) (?:mett|cont[ai]|vogli|consider|port)|mett\w{1,8}|contar|inclu|consider)|"
            rf"(?:la|le|lo) {_ESCLUDI}|(?:e'? |sono |va |vanno )?(?:esclus[aoie]\b|da escludere|fuori\b|a parte\b)|lascial[aeo] (?:fuori|stare|perdere)|escludil[aeo]|toglil[aeo])")


def _detto_di_no(t: str, p: str, cognomi: str, mezzo: str) -> bool:
    """«Marta no, che adesso lavora», «tranne quelle di Marta», «non mettere Marta». «Non dimenticare quelle di Marta» e «non so se Marta ha speso di piu'» no: uscivano le sue (2/1/2027)."""
    dopo = r"(?!(?: \w{2,20})? (?:due volte|doppi\w|insieme|tra|fra|prima|dopo)\b)"
    if re.search(rf"\b{p}(?: (?:{cognomi}))?,? (?:(?:invece|pero|quest'anno|stavolta|proprio|adesso|ormai) ){{0,2}}{_DOPO_NO}", t):
        return True
    if re.search(rf"\b(?:tranne|senza|salvo|eccetto|fuorche|tutt[ie] meno|a parte|esclus[aoie]) (?:(?:{mezzo}) ){{0,7}}(?:d')?{p}\b{dopo}|\bnon (?:{_NON_METTERE})?(?:(?:{mezzo}) ){{0,7}}(?:d')?{p}\b{dopo}(?! (?:\w{{2,20}} )?se\b)", t):
        return True
    return any(not re.search(r"\b(?:non|senza|mai)(?: \w{1,12})? $", t[max(0, m.start() - 30):m.start()]) for m in re.finditer(rf"\b{_ESCLUDI} (?:(?:{mezzo}) ){{0,7}}(?:d')?{p}\b", t))


def _esclusi(chiesto: str, nomi: set[str]) -> set[str]:
    """Le persone che l'utente non vuole nell'elenco."""
    t, via = re.sub(r"\s+", " ", liscio(chiesto).replace("’", "'").replace("piu'", "piu").replace("pero'", "pero")), set()
    suoi = {n: pp for n in list(nomi)[:60] if (pp := re.findall(r"[^\W\d_]{2,}", liscio(n)))}
    mezzo = "|".join([_IN_MEZZO, *sorted({re.escape(p) for pp in suoi.values() for p in pp})])
    for n, pp in suoi.items():
        altri = {p for x in suoi.values() if not set(x) <= set(pp) and not set(pp) <= set(x) for p in x}   # «Bruni» e' di tutta la famiglia, e non dice chi
        for p in [p for p in pp if len(p) > 2 and (p not in altri or all(x[0] == p for x in suoi.values() if p in x))]:
            if _detto_di_no(t, re.escape(p), "|".join(map(re.escape, pp)), mezzo):
                via.add(n)
    return via


def _parente_fuori(chiesto: str) -> str:
    """«Mia figlia no, che lavora»: non dice come si chiama, e il programma non sa chi e'."""
    t = re.sub(r"\s+", " ", liscio(chiesto).replace("’", "'").replace("pero'", "pero"))
    return next((m[0] for m in re.finditer(rf"\b{_PARENTI}\b", t) if _detto_di_no(t[max(0, m.start() - 80):m.end() + 40], m[0], "-", _IN_MEZZO)), "")


# ---- di che anno
_ANNO = re.compile(r"(?<![\d/.,-])(20\d\d)(?!\d|[/.,-]\d| ?(?:euro|€))|(?<=di )quest'anno\b|(?<=speso )quest'anno\b|(?<=medic[ah] )quest'anno\b|(?<=mediche )quest'anno\b|(?<=[ld]l')anno (?:scorso|passato|precedente|in corso|corrente)\b|(?<=l')anno (?:scorso|passato)\b")
_DI_CHE = re.compile(r"\b(?:(spes[aeo]\b|spend\w|pagat\w|ricevut[ae]\b|scontrin[oi]\b|fattur[ae]\b|parcell[ae]\b)|(730\b|dichiarazion[ei]\b|modello\b|unico\b|denuncia\b|precompilat\w)|(caf\b|patronato\b|commercialista\b|present\w|redditi?\b))")
_MESE_PRIMA = re.compile(rf"\b(?:{'|'.join(MESI)}) $")
_GIA_FATTE = re.compile(r",? (?:[\w']{1,8} ){0,4}?(?:gia|no|a parte)\b")   # «quelle del 2025 le ho gia' portate»
_DA_GENNAIO = re.compile(r"\b(?:da|dal|a|al|fino a|fino al|entro il) (?:(?:1|primo|31) )?(?:gennaio|dicembre) $")


def _anni(chiesto: str, pagate: set[int], oggi: datetime.date | None = None) -> tuple[frozenset, str]:
    """(gli anni in cui devono essere state pagate, che cosa dire). Il 730 del 2027 riguarda le spese del 2026: restavano fuori tutte (2/1/2027)."""
    oggi = oggi or datetime.date.today()
    t = re.sub(r"\s+", " ", re.sub(r"\b730 ?/ ?(?=\d\d\b)", "730 20", re.sub(r"\b730 ?/ ?(?=20\d\d\b)", "730 ", liscio(chiesto[:6000]).replace("’", "'").replace("°", ""))))
    fatte, fine_, atto = [], 0, 0
    for m in _ANNO.finditer(t):
        prima = re.split(r"[.!?;]", t[max(0, m.start() - 90):m.start()])[-1]
        if _MESE_PRIMA.search(prima) and not _DA_GENNAIO.search(prima) or re.search(r"\b(?:non|tranne|esclus\w|senza|salvo|eccetto)\b(?! (?:dimentic|scord))[^,]{0,25}$", prima) or _GIA_FATTE.match(t[m.end():m.end() + 50]):
            continue
        n = int(m[1]) if m[1] else oggi.year - bool(re.search(r"scors|passat|preced", m[0]))
        che = ([x for x in _DI_CHE.finditer(prima)] or [None])[-1]
        if not m[1] and not che:
            continue
        if che and (che[2] or che[3] and ("redditi" in che[0] and re.search(r"\b(?:dichiarazion|modello|denuncia)", prima) or "reddit" not in che[0] and re.search(r"\bnel(?:l'| )$", prima))):   # «da portare al CAF nel 2027»
            atto = atto or n
        elif not fatte or re.fullmatch(r",? ?(?:(?:e|ed|o) (?:anche )?(?:quelle )?)?(?:del |nel |dell'|per il )?", t[fine_:m.start()]):   # «del 2025 e del 2026»
            fatte.append(n)
            fine_ = m.end()
    if fatte:
        return frozenset(fatte), "" if pagate & set(fatte) or not pagate else f"Nel {' o nel '.join(map(str, sorted(set(fatte))))} non ne risulta pagata nessuna, e queste sono del {', '.join(map(str, sorted(pagate)))}: chiedi all'utente di che anno le voleva."
    if not atto:
        return frozenset(), ""
    if atto - 1 not in pagate and atto in pagate:
        return frozenset((atto,)), f"La dichiarazione del {atto} riguarda le spese pagate nel {atto - 1}, ma le ricevute sono del {atto}: ho contato quelle pagate nel {atto}. Dillo, e chiedi se va bene."
    return frozenset((atto - 1,)), f"La dichiarazione del {atto} riguarda le spese pagate nel {atto - 1}: ho contato quelle. Dillo."


def conta(ricevute: dict[str, dict], chiesto: str, anni: frozenset = frozenset()) -> dict:
    """{"buone": [(file, ricevuta)], "fuori": [(file, ricevuta, perche')], "totale": Decimal}"""
    via = _esclusi(chiesto, {r["per"] for r in ricevute.values() if r["per"]})
    buone, fuori, viste = [], [], {}
    for file, r in sorted(ricevute.items(), key=lambda x: (x[1]["pagata"] or datetime.date.max, len(x[0]), x[0])):
        chiave = (liscio(r["chi"]), r["fatta"], r["pagata"], r["importo"], liscio(r["per"]))
        gia = next((f for f in viste.get(chiave, ()) if not r["numero"] or not ricevute[f]["numero"] or r["numero"] == ricevute[f]["numero"]), None)   # due ticket uguali dello stesso giorno, n. 101 e n. 102, sono due (2/1/2027)
        if gia is not None:
            perche = (f"e' la stessa di «{_nome(gia)}», salvata due volte: si conta una volta sola" if r["uguale"] == ricevute[gia]["uguale"] or r["numero"] and r["numero"] == ricevute[gia]["numero"] else
                      f"sembra la stessa di «{_nome(gia)}» (stesso giorno, stesso importo, stessa persona), ma il numero della ricevuta non c'e' su tutte e due: l'ho contata una volta, e va chiesto")
        elif r["per"] in via:
            perche = f"e' di {r['per']}, che l'utente ha detto di non mettere"
        elif r["tipo"] == "veterinario":
            perche = "e' del veterinario: non e' una spesa medica della famiglia, si scala a parte"
        elif r["in_sospeso"]:
            perche = "c'e' scritto «da pagare», e non dice se poi e' stata pagata: va chiesto, prima di metterla"
        elif r["da_pagare"]:
            perche = "non e' ancora stata pagata: conta il giorno in cui si paga, non la data della fattura"
        elif anni and r["pagata"] and r["pagata"].year not in anni:
            perche = f"e' stata pagata il {bella(r['pagata'])}, non nel {' o nel '.join(map(str, sorted(anni)))}: conta il giorno del pagamento"
        elif r["tipo"] not in ("farmacia", "asl") and r["come"] == "contanti":
            perche = "e' di un privato, pagata in contanti: si scala solo con carta, bancomat o bonifico"
        elif r["tipo"] not in ("farmacia", "asl") and r["come"] == "?":
            perche = "parla sia di contanti sia di carta o bancomat, e non si capisce come e' stata pagata: va chiesto, prima di metterla"
        elif r["tipo"] not in ("farmacia", "asl") and not r["come"]:
            perche = "non c'e' scritto come e' stata pagata: va chiesto a chi l'ha fatta, prima di metterla"
        elif not r["importo"]:
            perche = "dentro ci sono solo prodotti che non si scalano (creme, integratori, parafarmaci)"
        else:
            viste.setdefault(chiave, []).append(file)
            buone.append((file, r))
            continue
        viste.setdefault(chiave, []).append(file)
        fuori.append((file, r, perche))
    return {"buone": buone, "fuori": fuori, "totale": sum((r["importo"] for _f, r in buone), Decimal(0))}


def _nome(file: str) -> str:
    return re.split(r"[\\/]", file)[-1]


_IN_FONDO = re.compile(r"\b(?:in fondo|in calce|ultima riga|alla fine)\b[^.!?\n]{0,40}\b(?:totale|somma)\b|\b(?:totale|somma)\b[^.!?\n]{0,40}\b(?:in fondo|in calce|ultima riga|alla fine)\b")
_COL_TOTALE = re.compile(r"\b(?:col|con il|e il|e anche il|piu il|con la|e la) (?:totale|somma)\b")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    chiesto = str(chiesto or "")[:6000]
    if not vuole(chiesto):
        return ""
    suo = liscio(chiesto)
    stato["spese_col_totale"] = max(stato.get("spese_col_totale", 0), 2 if _IN_FONDO.search(suo) else 1 if _COL_TOTALE.search(suo) else 0)
    tutte, storte = stato.setdefault("ricevute_mediche", {}), stato.setdefault("ricevute_non_capite", {})
    nuove, strane = {}, {}
    for f, t in list(testi.items())[:300]:
        if f in tutte:
            continue
        if r := leggi(t):
            nuove[f] = r
        elif perche := non_capita(f, t):
            strane[f] = perche
        elif len(str(t or "")) < 20_000 and _IN_FONDO.search(liscio(str(t or ""))):   # le istruzioni del CAF: «In fondo il totale»
            stato["spese_col_totale"] = 2
    if not nuove and strane.keys() <= storte.keys() or len(tutte) > 300:
        return ""
    tutte.update(nuove)
    storte.update(strane)
    for f in nuove:
        storte.pop(f, None)
    if not tutte or len(tutte) + len(storte) < 2:
        return ""
    anni, detto = _anni(chiesto, {r["pagata"].year for r in tutte.values() if r["pagata"]})
    x = stato["spese_mediche"] = {**conta(tutte, chiesto, anni), "parente": _parente_fuori(chiesto), "storte": dict(storte)}
    righe = ["\n\nSPESE MEDICHE, gia' controllate da un programma ricevuta per ricevuta, con le regole solite della dichiarazione (conta il giorno del pagamento; i privati solo con carta, bancomat o bonifico; farmacia e ticket anche in contanti; creme e "
             "integratori no; il veterinario a parte). Se un documento dell'utente dice una regola diversa vale la sua; se no usa queste, senza rifarle.", *([detto] if detto else []),
             f"VANNO BENE, {len(x['buone'])} (giorno del pagamento | per chi | chi ha fatto la ricevuta | importo):"]
    for f, r in x["buone"]:
        righe.append(f"- {bella(r['pagata'])} | {r['per'] or 'nome non scritto'} | {r['chi']} | {scritto(r['importo'])}   («{_nome(f)}»" + (f"; tolti {scritto(r['fuori'])} di prodotti che non si scalano" if r["fuori"] else "")
                     + (f"; non si capisce se si scalano, e sono contati: {', '.join(r['non_so'])}" if r["non_so"] else "; l'importo ricontrollalo" if r["incerto"] else "")
                     + ("; il giorno del pagamento non c'e', e' quello della ricevuta" if not r["giorno_detto"] and r["tipo"] not in ("farmacia", "asl") else "") + ")")
    righe.append(f"Totale: {scritto(x['totale'])}")
    if len(anni) > 1:
        righe.append("Anno per anno: " + "; ".join(f"{a} {scritto(sum((r['importo'] for _f, r in x['buone'] if r['pagata'].year == a), Decimal(0)))}" for a in sorted(anni)))
    if dubbie := [f"«{_nome(f)}»" for f, r in x["buone"] if r["incerto"]]:
        righe.append(f"ATTENZIONE: nel totale l'importo di {', '.join(dubbie[:20])} non e' sicuro. Dillo.")
    if x["parente"] and not _esclusi(chiesto, {r["per"] for r in tutte.values() if r["per"]}):
        righe.append(f"ATTENZIONE: l'utente non vuole quelle di un parente ({x['parente']}), e non dice il nome: qui sono contate tutte. Se nella chat c'e' scritto chi e', togli le sue e rifai il totale; se no chiedilo.")
    else:
        x["parente"] = ""
    if storte:
        righe += [f"NON LE HO SAPUTE LEGGERE, {len(storte)}, e NON sono nel totale: guardale tu una per una, e nella risposta dille.", *(f"- «{_nome(f)}»: sembra una ricevuta, ma {p}" for f, p in list(storte.items())[:40])]
    if x["fuori"]:
        righe += [f"RESTANO FUORI, {len(x['fuori'])}: nella risposta dille tutte, col perche'.", *(f"- «{_nome(f)}»: {r['chi']}, {r['per'] or 'nome non scritto'}, {scritto(r['importo'])} euro: {p}" for f, r, p in x["fuori"])]
    return "\n".join(righe)


# ---------------------------------------------------------------- il foglio che l'AI sta per creare
_QUELLE_FUORI = re.compile(r"\b(?:esclus[aeio]\b(?! (?:le|la|gli|i|il|quell\w|quant\w|veterinari\w|contant\w|iva)\b)|non (?:sono |e'? )?(?:detraibil\w|scalabil\w|scalat\w|scal\w{2,4}|si \w+|va\b|vanno\b|ammess\w|inclus\w|inserit\w|considerat\w|contat\w|mess[aeio]\b|nel totale)|fuori\b|scartat\w|scarti\b|da (?:chiedere|verificare|controllare|chiarire)|lasciat[aeio] (?:fuori|da parte)|in sospeso|tolte\b|eliminat\w)")
_QUELLE_DENTRO = re.compile(r"\b(?:vanno bene|da portare|detraibil\w|scalabil\w|buone|ammesse|incluse|si scalano|elenco|spese mediche|totale)\b")
_MOTIVO = re.compile(r"(?:motiv\w*|perche|causa|ragione)\b")
_SI_O_NO = re.compile(r"(?:si )?(?:detrai\w*|scala\w*|va bene|vanno bene|ok|port\w*|ammess\w*|inclus\w*|conta\w*|nel totale)\b")


def _valore(c) -> Decimal | None:
    """Una casella che e' solo un importo: 20.4, «22,50 €», «€ 1.250,00»"""
    s = re.sub(r"(?i)\s|€|euro?\b", "", str(c if c is not None and not isinstance(c, bool) else "")[:40])
    return _euro(s) if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", s) else Decimal(s.replace(",", ".")) if re.fullmatch(r"\d{1,7}(?:[.,]\d{1,2})?", s) else None


def _celle(r) -> list[str]:
    return [str(c if c is not None else "")[:400] for c in (list(r.values()) if isinstance(r, dict) else r)[:40]]


def _tabelle(a: dict) -> list[tuple[str, list]]:
    """[(come si chiama, le righe)]. Una parte col solo titolo («Lasciate fuori») da' il nome a quella dopo."""
    fuori, prima = [], ""
    for f in a.get("fogli") or []:
        if isinstance(f, dict) and isinstance(f.get("righe"), list):
            fuori.append((str(f.get("nome") or f.get("titolo") or "")[:200], f["righe"]))
    if isinstance(a.get("tabella"), list):
        fuori.append(("", a["tabella"]))
    for s in a.get("sezioni") if isinstance(a.get("sezioni"), list) else []:
        if isinstance(s, dict):
            sotto = m[1] if (m := re.search(r"([^\n]{1,100}):\s{0,3}$", str(s.get("testo") or "")[-400:])) else ""
            prima = str(s.get("titolo") or s.get("nome") or sotto or prima)[:200]
            if isinstance(s.get("tabella"), list):
                fuori.append((prima, s["tabella"]))
    return fuori


def _dell_elenco(nome: str, righe: list, buone: list[dict]) -> list[int]:
    """Le righe (il loro posto) che fanno parte dell'elenco: non quelle di un foglio «Spese escluse», ne' sotto un titolo «Lasciate fuori», ne' quelle col motivo per cui restano fuori. Un'AI le metteva li', in ordine, e il lavoro giusto veniva fermato due volte (2/1/2027)."""
    if _QUELLE_FUORI.search(liscio(nome).replace("’", "'")):
        return []
    dentro, fuori_, motivo, si_no = [], False, [], []
    for k, r in enumerate(righe[:3000]):
        if not isinstance(r, (list, tuple, dict)):
            continue
        celle = [liscio(c).replace("’", "'").strip() for c in _celle(r)]
        nomi = [liscio(str(c)[:400]).replace("’", "'").strip() for c in list(r)[:40]] if isinstance(r, dict) else celle
        piene = [c for c in celle if c]
        if len(piene) == 1 and _valore(piene[0]) is None and len(piene[0]) < 160:   # una riga che fa da titolo
            fuori_ = bool(_QUELLE_FUORI.search(piene[0])) or fuori_ and not _QUELLE_DENTRO.search(piene[0])
            motivo, si_no = ([], []) if fuori_ or _QUELLE_DENTRO.search(piene[0]) else (motivo, si_no)
            continue
        if isinstance(r, dict) or len(piene) > 1 and all(_valore(c) is None and len(c) < 60 for c in piene) and not any(_soldi(c) for c in piene):
            if testa := [i for i, c in enumerate(nomi) if _MOTIVO.match(c)]:
                motivo = testa
            if testa := [i for i, c in enumerate(nomi) if _SI_O_NO.match(c)]:
                si_no = testa
        if not piene or fuori_ or any(_QUELLE_FUORI.search(c) for c in celle if not _valore(c)) and any(_valore(c) is not None or _soldi(c) for c in piene) or any(i < len(celle) and re.fullmatch(r"no\b.{0,80}", celle[i]) for i in si_no):
            continue
        dentro.append((k, any(i < len(celle) and len(celle[i]) > 2 and not re.match(r"(?:ok|va bene|vanno bene|detraibil|si scala)\b", celle[i]) for i in motivo), celle))
    if motivo and any(m for _k, m, _c in dentro):   # «Motivo»: perche' resta fuori, o il motivo della visita? Se ce l'hanno anche quelle buone non vuol dire niente
        valori = {r["importo"] for r in buone}
        if not any(m and any(_valore(c) in valori and _valore(c) is not None for c in celle) and any(liscio(r["chi"]).split(" ")[-1] in " ".join(celle) for r in buone if r["importo"] in map(_valore, celle)) for _k, m, celle in dentro):
            return [k for k, m, _c in dentro if not m]
    return [k for k, _m, _c in dentro]


def _numeri(a: dict, buone: list[dict]) -> tuple[list[Decimal], str]:
    """Gli importi scritti nelle righe dell'elenco che l'AI sta per mettere nel file (e tutto il testo, liscio)."""
    fuori, testo = [], []
    for nome, righe in _tabelle(a):
        for k in _dell_elenco(nome, righe, buone):
            celle = _celle(righe[k])
            testo.append(liscio(" | ".join(celle)))
            if re.search(r"\btotale\b", testo[-1]):
                continue
            for c in celle:
                if (v := _valore(c)) is not None:
                    fuori.append(v)
                elif v := _soldi(liscio(c)):
                    fuori.append(v[0])
    return fuori, "\n".join(testo)


def _storto(x: dict, a: dict) -> tuple[list[str], list[str]] | None:
    """(quelle che mancano, quelle di troppo); None = e' un altro documento"""
    buone = [r for _f, r in x["buone"]]
    numeri, testo = _numeri(a, buone)
    if len(numeri) < 2 or sum(liscio(r["chi"]).split(" ")[-1] in testo or r["importo"] in numeri for r in buone) < 2:
        return None
    buoni, visti, mancano = [r["importo"] for r in buone], {}, []
    for r in buone:
        visti[r["importo"]] = visti.get(r["importo"], 0) + 1
        if numeri.count(r["importo"]) < visti[r["importo"]] and not (r["tipo"] == "farmacia" and liscio(r["chi"]) in testo and r["importo"] in (a_ + b_ for i, a_ in enumerate(numeri) for b_ in numeri[i + 1:])):
            mancano.append(f"{r['chi']}, {scritto(r['importo'])}")
    troppe = [f"{r['chi']}, {scritto(r['importo'])} ({p})" for _f, r, p in x["fuori"] if r["importo"] in numeri and (r["importo"] not in buoni or numeri.count(r["importo"]) > buoni.count(r["importo"])) and liscio(r["chi"]).split(",")[0] in testo]
    return mancano, troppe


def fermo(stato: dict, a: dict) -> str:
    """Il foglio con le spese che non ha le righe giuste. Due volte al massimo."""
    x = stato.get("spese_mediche")
    if not x or not x["buone"] or stato.get("spese_mediche_dette", 0) >= 2 or not (storto := _storto(x, a)):
        return ""
    mancano, troppe = ([] if x.get("parente") else storto[0]), storto[1]
    if not mancano and not troppe:
        return ""
    stato["spese_mediche_dette"] = stato.get("spese_mediche_dette", 0) + 1
    return ("NON CREATO ANCORA: l'elenco non torna con le ricevute. " + (f"Mancano: {'; '.join(mancano[:20])}. " if mancano else "") + (f"Ci sono, e non ci vanno: {'; '.join(troppe[:20])}. " if troppe else "")
            + f"Il totale giusto e' {scritto(x['totale'])}" + (", senza quelle che il programma non ha saputo leggere" if x.get("storte") else "") + ". Rifai la chiamata con le righe giuste: quelle sotto «VANNO BENE», e nessun'altra. Quelle che restano fuori, se le vuoi scrivere, vanno in un foglio a parte o sotto un titolo «Restano fuori».")


def _scritto_come(v: Decimal, esempio):
    """Il totale scritto come gli altri importi della colonna: un numero, «22,50 €», «€ 22,50», «22.50»"""
    if not isinstance(esempio, str):
        return float(v)
    s = f"{v:.2f}" if re.search(r"\.\d\d\D{0,6}$", esempio) and "," not in esempio else scritto(v)
    return f"€ {s}" if re.match(r"\s{0,3}€", esempio) else f"{s} €" if re.search(r"€\s{0,3}$", esempio) else f"{s} euro" if re.search(r"(?i)euro\s{0,3}$", esempio) else s


def totale_in_fondo(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per Jack, ""), come gli altri passaggi prima di un documento. Le righe sono giuste, il totale in fondo l'ha chiesto lui o il foglio del CAF, e l'AI l'ha dimenticato o messo in un foglio a parte:
    la riga «Totale» la mette il programma, senza rimandarla indietro (2/1/2027). Solo se e' sicuro: un elenco solo, una colonna sola che fa proprio quel totale."""
    x, quanto = stato.get("spese_mediche"), stato.get("spese_col_totale", 0)
    if not x or len(x["buone"]) < 2 or not quanto or not isinstance(a, dict) or _storto(x, a) != ([], []):
        return a, "", ""
    buone = [r for _f, r in x["buone"]]
    tabelle = [(righe, dentro) for nome, righe in _tabelle(a) if (dentro := _dell_elenco(nome, righe, buone))]
    col_totale = [righe for righe, _d in tabelle if any(re.search(r"\b(?:totale|somma)\b", liscio(" ".join(_celle(r)))) for r in righe[:3000] if isinstance(r, (list, tuple, dict)))]
    if quanto < 2 and col_totale:   # non ha detto «in fondo», e il totale c'e' gia' da qualche parte
        return a, "", ""
    buoni = []
    for righe, dentro in tabelle:
        chiavi = list(righe[dentro[0]]) if isinstance(righe[dentro[0]], dict) else None
        suoi = [(list(righe[k].values()) if isinstance(righe[k], dict) else list(righe[k])) for k in dentro]
        if chiavi is not None and any(not isinstance(righe[k], dict) or list(righe[k]) != chiavi for k in dentro):
            continue
        con = [(k, r) for k, r in zip(dentro, suoi) if any(_valore(c) is not None for c in r)]   # senza la testata
        larga = max(map(len, suoi))
        colonne = [i for i in range(1, larga) if len(con) >= 2 and all(i < len(r) and _valore(r[i]) is not None for _k, r in con) and sum(_valore(r[i]) for _k, r in con) == x["totale"]]
        if len(colonne) == 1 and not any(righe is y for y in col_totale):
            buoni.append((righe, con, colonne[0], larga, chiavi))
    if len(buoni) != 1:
        return a, "", ""
    righe, con, i, larga, chiavi = buoni[0]
    valore, ultima = _scritto_come(x["totale"], con[-1][1][i]), con[-1][0]
    if ultima + 1 < len(righe) and isinstance(righe[ultima + 1], (list, tuple, dict)) and sum(bool(c.strip()) for c in _celle(righe[ultima + 1])) > 1:   # sotto ce n'e' altre, non staccate: il totale finirebbe in mezzo
        return a, "", ""
    riga = ["Totale", *([""] * (larga - 1))]
    riga[i] = valore
    nuove = [*righe[:ultima + 1], dict(zip(chiavi, riga)) if chiavi else riga, *righe[ultima + 1:]]

    def solo_quello(f) -> bool:   # il foglio «Totale» con dentro quella riga e basta
        piene = [[c for c in _celle(r) if c.strip()] for r in f["righe"] if isinstance(r, (list, tuple, dict)) and any(c.strip() for c in _celle(r))] if isinstance(f, dict) and isinstance(f.get("righe"), list) else []
        return len(piene) == 1 and len(piene[0]) == 2 and bool(re.search(r"\b(?:totale|somma)\b", liscio(piene[0][0]))) and _valore(piene[0][1]) == x["totale"]
    a, tolto = dict(a), False
    if isinstance(a.get("fogli"), list):
        resto = [f for f in a["fogli"] if not solo_quello(f)]
        tolto = len(resto) < len(a["fogli"])
        a["fogli"] = [{**f, "righe": nuove} if isinstance(f, dict) and f.get("righe") is righe else f for f in resto]
    if a.get("tabella") is righe:
        a["tabella"] = nuove
    if isinstance(a.get("sezioni"), list):
        a["sezioni"] = [{**s, "tabella": nuove} if isinstance(s, dict) and s.get("tabella") is righe else s for s in a["sezioni"]]
    return a, f" In fondo all'elenco l'app ha messo la riga «Totale», {scritto(x['totale'])}, come chiesto" + (" (e ha tolto il foglio a parte che aveva solo quella)." if tolto else "."), ""


def manca(stato: dict, risposta, chiesto) -> str:
    """«Dimmi quali hai lasciato fuori e perche'», e nella risposta ne mancano. Una volta."""
    x, t = stato.get("spese_mediche"), liscio(str(risposta or "")[:20_000])
    if not x or not x["fuori"] or stato.get("spese_fuori_dette") or not re.search(r"\b(?:fuori|esclus\w+|scartat\w+|non vanno|perche)\b", liscio(str(chiesto or "")[:6000])):
        return ""
    def detta(r) -> bool:
        parole = [p for p in re.findall(r"[a-z]{4,}", liscio(r["chi"])) if p not in ("dott", "dottssa", "dottoressa", "studio", "ambulatorio", "azienda", "farmacia", "della", "dell")]
        return any(p in t for p in parole) or scritto(r["importo"]) in t or str(int(r["importo"])) in re.findall(r"\d+", t)
    mancano = [f"- {r['chi']}, {scritto(r['importo'])} euro: {p}" for _f, r, p in x["fuori"] if not detta(r)][:20]
    if not mancano:
        return ""
    stato["spese_fuori_dette"] = True
    return "(Controllo automatico di Jack, non dell'utente) Nella risposta mancano alcune ricevute lasciate fuori, che l'utente ha chiesto di sapere col perche':\n" + "\n".join(mancano) + "\nRiscrivi la risposta intera con queste dentro, in parole semplici."
