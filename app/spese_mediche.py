"""Le spese mediche da portare al CAF: quali vanno bene, quali no e perche', contate dal programma (2/1/2027).

Provando Jack con un'AI vera, su dodici ricevute: ci ha messo il medico pagato in contanti, ha lasciato fuori lo scontrino della farmacia, non ha detto che su una non c'e' scritto come e' stata pagata, e ha contato due volte
la stessa. I fatti stanno scritti (quando, quanto, per chi, come), e le regole sono sempre quelle: conta il giorno in cui si paga; medici, dentisti e ottici solo con carta, bancomat o bonifico; farmacia e ticket anche in
contanti; creme e integratori no; il veterinario va a parte.
- vuole(chiesto):  parla di spese mediche da scalare, o di CAF e 730 con delle ricevute;
- leggi(testo):  i fatti di una ricevuta, com'e' scritta;
- nota(stato, chiesto, testi):  l'elenco gia' pronto, il totale, e chi resta fuori col perche';
- fermo(stato, a):  il foglio che l'AI sta per creare non ha quelle righe: "" = va bene. Le ricevute messe a parte, in un foglio o sotto un titolo di quelle che restano fuori, non contano;
- totale_in_fondo(stato, a):  l'elenco e' giusto, il totale in fondo l'ha chiesto e non c'e': lo mette il programma.
Nel dubbio si dice il dubbio: una ricevuta che non si e' capita sta scritta nella nota fra quelle da guardare, non sparisce e non passa per una che non si scala. E se nella richiesta c'e' un limite (una persona, un periodo, un tipo,
una soglia) che il programma non e' sicuro di aver capito, fermo() tace: fermava il foglio giusto (2/1/2027).
Le regole scritte in un documento dell'utente valgono di piu', e si dice. Solo regole. Sta sul server."""
from __future__ import annotations

import datetime
import re
from decimal import Decimal, InvalidOperation

from .quale_riga import liscio

_SPESE = re.compile(r"\b(?:spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae])\b[^.!?\n]{0,30}\b(?:medic(?:he|a|o|i)|sanitari[ae]|d(?:al|el|ai|ei|a|i) (?:dottor[ei]|dentist[ai]|medic[oi]|specialist[ai]|ocul?ist[ai]|farmacist[ai])|(?:della|delle|in|dalla) farmaci[ae]|veterinari\w+)\b")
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
_PER_CHI = re.compile(r"(?im)(?:\b(?:paziente|cliente|assistit[oa]|intestat[oa] a|intestatari[oa]|intestazione|destinatari[oa]|nome e cognome|cognome e nome|nominativo|a favore di|a nome di|spett\.? ?le|prestazione (?:resa )?a|per il signor|per la signora|signor(?:a|e|ina)?|sig\.?(?:\.?[rn]a)?)|^[ \t]{0,6}per(?=[ \t]{0,2}:))\s{0,2}[:.]?\s{1,3}([A-ZÀ-Ý][\w'’]{1,30}(?:[ \t]{1,2}[A-ZÀ-Ý][\w'’]{1,30}){0,3})")
_NOME = r"[A-ZÀ-Ý](?:[a-zà-ÿ'’]{1,20}|[A-ZÀ-Ý'’]{1,20})"
_PER_RIGA = re.compile(rf"(?m)^[ \t]{{0,6}}({_NOME}(?: {_NOME}){{1,2}})(?:,? nat[oa]\b|[ \t]{{0,4}}\n\s{{0,6}}(?:(?:[Vv]i(?:a|ale)|VIA|[Pp]iazza|PIAZZA|[Cc]orso|CORSO)\s|(?:[Cc]\.? ?[Ff]\b|[Cc]odice [Ff]iscale|CODICE FISCALE)))")   # «GIADA BRUNI», e sotto «via Lunga 3, Parma»
_NON_UNA_PERSONA = re.compile(r"(?:studio|dott\w*|dr|prof\w*|medico|ambulatorio|centro|clinica|casa|farmacia|parafarmacia|ottica|azienda|asl|ausl|ospedale|policlinico|poliambulatorio|laboratorio|istituto|ditta|societa|cliente|paziente|intestat\w+|via|piazza|ricevuta|fattura|totale|visita|il|la|lo|le|di|del|dei)\b")
_DOPO_IL_NOME = re.compile(r"(?i)\s(?:nat[oa]|c\.?f|codice|cod|residente|via|il|del|data|tel|di anni)\b.*")
_NASCITA = re.compile(r"\b(?:nat[oa]|nascita|nasc|d\.n)\b[^\d]{0,60}$")   # «nata a Parma il 12/03/1980»: non e' il giorno della ricevuta
_NON_PAGATA = re.compile(r"\b(?:non (?:e'? |risulta )?(?:ancora )?(?:stat[ao] )?(?:pagat|saldat)[ao]|da saldare|in attesa di pagamento|scadenza (?:del )?pagamento|(?:pagamento|pagare|saldo|versare)\b[^\n]{0,60}\b(?:entro|scadenza|(?:30|60|90) (?:gg|giorni)))\b")
_DA_PAGARE = re.compile(r"\bda pagare\b")   # «Totale da pagare 120,00», e sotto «Pagamento: bancomat»: e' pagata
_E_STATA_PAGATA = re.compile(r"\b(?:(?:pagat|saldat)[oa] (?:il|l'|in|con|a mezzo|tramite|mediante)\b|pagato:|quietanzat[oa]|per quietanza|(?:ricevo|ricevut[oa]) (?:in )?(?:il )?pagamento)")
_PAGATA = re.compile(r"\b(?:pagat[oa]|saldat[oa]|incassat[oa]|pagamento|quietanzat[oa])\b")
_TRACCIATO = re.compile(r"\b(carta(?: di (?:credito|debito))?|bancomat|pagobancomat|bonific[oi]|bonif|pos|assegn[oi]|satispay|paypal|bollettino|pagopa|addebito|apple pay|google pay|carte|(?:pagamento |moneta )?elettronic[oa]|mastercard|visa|maestro|v-?pay|american express|amex|nexi|sumup|post[ea] ?pay|postamat|revolut|hype|prepagata|contactless|tracciat\w|tracciabil\w|(?:home|internet) banking|mybank|(?:con|a) (?:debito|credito)\b|(?:con|su|tramite) c\.? ?c\b)")
_CONTANTI = re.compile(r"\b(?:contant[ei]|cash)\b")
_UNA_REGOLA = re.compile(r"\b(?:solo se|se pagat\w|accett\w+|obbligator\w|ricord\w+|si prega|preferi\w+|e' possibile|possono|si puo|qualora|in caso di|devono|vanno)\b")   # «Si accettano bancomat e carte» non dice come ha pagato
_VETERINARIO = re.compile(r"\bveterinari\w*\b")
_DAL_VETERINARIO = re.compile(r"\b(?:visit\w|prestazion\w|ambulatorio|clinica|medic[oi]|chirurg\w|studio|ospedale|centro|dott\w*|dr)\b[^\n]{0,30}\bveterinari")
_PUBBLICO = r"(?:a\.?s\.?l\b|ausl\b|ats\b|asst\b|usl\b|a?ulss\b|asp\b|aou\b|irccs\b|azienda (?:sanitaria|ospedalier\w|usl|socio|universitaria|unita)|ospedal[ei]\b|policlinico\b|presidio ospedaliero|servizio sanitario|cup\b)"
_ASL = re.compile(rf"^\W{{0,3}}(?:regione [\w' -]{{2,30}}[,:-] ?)?(?:la |l'|il )?{_PUBBLICO}|\b(?:emess[ao] da|rilasciat[ao] da|a favore di|beneficiario:?|creditore:?) ?(?:la |l'|il |dall')?{_PUBBLICO}")   # solo se e' lei a fare la ricevuta: «gia' primario Ospedale San Carlo» e' un privato
_TICKET = re.compile(r"(?<!senza )(?<!non e' un )(?<!non e un )(?<!soggetto a )(?<!no )\bticket\b")
_PRIVATO = re.compile(r"^\W{0,3}(?:dott|dr\b|d\.ssa|prof|studio|ambulatorio|medico|sig)")
_FARMACIA = re.compile(r"\b(?:farmacia|farmaceutic\w+|parafarmacia)\b")
_LI_VICINO = re.compile(r"\b(?:presso|sopra|sotto|accanto|vicino|fronte|dietro|ricetta|ritir\w+)\b")
_OTTICO = re.compile(r"\bottic[ao]\b")
_DI_SICURO = re.compile(r"(?<!non e' un )(?<!non un )(?<!non )\b(?:farmac[oi]|medicinal[ei]|dispositiv[oi] medic[oi]|disp\.? med\w*|ticket|sop|otc)\b")   # «Dispositivo medico igiene nasale», «Farmaco shampoo»: l'ha scritto la farmacia (2/1/2027)
_BUONA = re.compile(r"\b(?:farmac[oi]|medicinal[ei]|medicin[ae]|dispositiv[oi] medic[oi]|disp\.? med\w*|ticket|omeopatic[oi]|galenic[oi]|sop|otc|tachipirina|paracetamolo|ibuprofene|aspirina|cardioaspirina|amoxicillina|antibiotic[oi]|aerosol|siringhe|insulina)\b")
_NON_BUONA = re.compile(r"\b(?:parafarmac[oi]\w*|cosmetic\w*|crema viso|integrator[ei]|alimentar\w*|igiene|shampoo|dentifrici\w*|profum\w*|bagnoschiuma|deodorant\w|sapone|rossetto|non detraibil\w|(?:uso )?veterinari\w*|antiparassitari\w*|antipulci)\b")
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
    """Chi l'ha fatta: contano le prime righe, non una parola in mezzo al curriculum del medico. «Farmacia San Marco, omeopatia, veterinaria» e' la farmacia: li' decide il prodotto (2/1/2027)."""
    testa, privato = lisce[:5], bool(lisce and _PRIVATO.search(lisce[0]))
    suoi = [_LI_VICINO.split(r)[0] for r in lisce]   # «Studio Neri, sopra la clinica veterinaria» e' di Neri
    if suoi and (m := _VETERINARIO.search(suoi[0])) and not ((f := _FARMACIA.search(suoi[0])) and f.start() < m.start()):
        return "veterinario"
    if any(_FARMACIA.search(r) and not _LI_VICINO.search(r) and not (privato and i and not re.match(r"\W{0,3}(?:\w{3,10} )?(?:para)?farmacia", r)) for i, r in enumerate(testa)):
        return "farmacia"
    if any(_VETERINARIO.search(r) for r in suoi[:5] if not privato) or any(map(_DAL_VETERINARIO.search, suoi)):
        return "veterinario"
    if not privato and any(_ASL.search(r) for r in testa) or _TICKET.search(t):
        return "asl"
    return "farmacia" if not privato and _FARMACIA.search(t) else "ottico" if _OTTICO.search(t) else "privato"


def _modo(r: str) -> str:
    """Come dice una riga (liscia): "contanti", "carta" (qualunque pagamento tracciato), "?" (tutti e due), "" (non lo dice)."""
    if not (di_carta := _TRACCIATO.search(r)) and not _CONTANTI.search(r) or _UNA_REGOLA.search(r) or re.search(r"\b(?:iban|coordinate)\b", r) and not _E_STATA_PAGATA.search(r) or _DA_PAGARE.search(r) or _NON_PAGATA.search(r) or (soldi := _soldi(r)) and not any(soldi):   # «Contanti 0,00»
        return ""
    return "?" if di_carta and _CONTANTI.search(r) else di_carta[1] if di_carta else "contanti"


def _come(lisce: list[str], pagate: list[str]) -> str:
    """Prima le righe che parlano di pagamento, dall'ultima; se no quelle corte in fondo: «Contanti 52,90», «POS», «Carta **** 1234»."""
    if detto := next((m for r in reversed(pagate) if (m := _modo(r))), ""):
        return detto
    modi = [m for k, r in enumerate(lisce) if k and (k >= len(lisce) - 8 or len(r) < 40) and (m := _modo(r))]
    return "" if not modi else "?" if "?" in modi or "contanti" in modi and set(modi) != {"contanti"} else modi[0]


def _di_chi(righe: list[str]) -> str:
    """La persona per cui e' la ricevuta, se c'e' scritta"""
    dove = next((i + 1 for i, r in enumerate(righe) if _E_RICEVUTA.search(liscio(r))), len(righe))   # prima c'e' il nome di chi la fa
    for m in [*list(_PER_CHI.finditer("\n".join(righe)))[:12], *list(_PER_RIGA.finditer("\n".join(righe[dove:])))[:4]]:
        nome = _DOPO_IL_NOME.sub("", re.sub(r"\s+", " ", m[1])).strip()
        if nome and not _NON_UNA_PERSONA.match(liscio(nome)) and not (m.re is _PER_RIGA and any(_NON_UNA_PERSONA.fullmatch(p) for p in liscio(nome).split())):
            return nome
    return ""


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
        if _NON_BUONA.search(r) and not (_DI_SICURO.search(r) and not _VETERINARIO.search(r)):
            no += soldi[-1]
        elif _BUONA.search(r) or _DI_SICURO.search(r):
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
    """{"chi", "tipo", "per", "fatta": data, "pagata": data | None, "come": "carta" | "contanti" | "" (non lo dice) | "?" (tutti e due), "importo": Decimal, "fuori": Decimal (creme e simili), "da_pagare": bool, "numero", "non_so": [prodotti]}"""
    righe, lisce, t = _righe(testo)
    if len(righe) < 3 or len(t) > 6000 or not _E_RICEVUTA.search(t) or not any(map(_soldi, lisce)) or not (date := _date(t)) or t.lstrip().startswith("[foglio:") or _un_altro_foglio(lisce, t):
        return None
    chi = next((r for r in righe if re.search(r"[^\W\d_]{3}", r) and not r.startswith(("[", "«", "#"))), righe[0])[:80]
    tipo = _tipo([r for r in lisce if re.search(r"[^\W\d_]{3}", r) and not r.startswith(("[", "«", "#"))], t)
    modi = [r for r in lisce if _modo(r)]
    in_sospeso = bool(_DA_PAGARE.search(t)) and not (modi and not (all("bonif" in r for r in modi) and re.search(r"\b(?:iban|coordinate|entro|scadenza)\b", t)))   # «Totale da pagare», e sotto non dice che e' stata pagata
    da_pagare = bool(_NON_PAGATA.search(t) or in_sospeso) and not _E_STATA_PAGATA.search(t)
    pagate = [r for r in lisce if _PAGATA.search(r) and not _DA_PAGARE.search(r) and not _TOTALE.fullmatch(r.split(" euro")[0].strip())]
    come = "" if da_pagare else _come(lisce, pagate)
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
    per = _di_chi(righe)
    senza_date = _DATA.sub(" ", t)
    numero = m[1].strip("/-") if (m := _NUMERO.search(senza_date) or _NUMERO_SOLO.search(senza_date)) else ""
    return {"chi": chi, "tipo": tipo, "per": per, "fatta": fatta, "pagata": None if da_pagare else quando or fatta, "giorno_detto": quando is not None, "come": come, "importo": importo, "fuori": no,
            "da_pagare": da_pagare, "in_sospeso": da_pagare and not _NON_PAGATA.search(t), "incerto": incerto, "non_so": non_so[:6], "numero": numero, "uguale": " ".join(t.split()),
            "parla_di_animali": tipo not in ("veterinario", "farmacia") and bool(_VETERINARIO.search(t)), "parole": frozenset() if per else frozenset(liscio(p) for p in re.findall(r"\b[A-ZÀ-Ý][\w'’]{2,20}", "\n".join(righe))[:200])}


# ---- chi non ci va
_PARENTI = r"(?:figli[aoe]|moglie|marito|madre|padre|mamma|papa|sorella|fratello|nonn[aoi]|suocer[aoi]|zi[aoi]|compagn[ao])"
_IN_MEZZO = (rf"le|la|il|lo|i|gli|quelle|quella|quello|quelli|cose|roba|spese|spesa|ricevute|ricevuta|scontrini|scontrino|fatture|fattura|carte|medic\w{{1,3}}|sanitari\w|nell'elenco|nella lista|nel foglio|nel conto|nel totale|anche|neanche|nemmeno|neppure|pero|pure|"
             rf"di|del|della|dei|mi[ao]|mie|miei|nostr\w|{_PARENTI}|signor[ae]?|e|ne|per|contare|considerare|mettere|includere|conto")
_NON_METTERE = r"(?:mett\w{1,8}|inser\w{2,8}|inclu\w{2,6}|consider\w{2,5}|cont(?:are|arle|arla|armi|i|ate|iamo)|conteggi\w{1,5}|calcol\w{1,5}|aggiung\w{1,5}|voglio|vorrei|serv(?:e|ono)|port\w{1,5}|sommar\w{0,3}|segnar\w{0,3}|riport\w{1,4}|comprend\w{2,4}|tener\w{0,2}|ci vanno|ci va) "
_ESCLUDI = r"(?:esclud\w{1,6}|togli\w{0,5}|leva\w{0,4}|lasci\w{1,6} (?:fuori|stare|perdere)|salta\w{0,3}|ignor\w{1,4}|scart\w{1,5}|elimin\w{1,5})"
_DOPO_NO = (r"(?:no\b(?!\s?\?|\s(?:so|ho|problem))|non (?:(?:va|vanno)(?: (?:mess|contat|inserit|inclus|considerat|portat)\w|(?=\s?(?:[,.;!?)]|$)))|serv(?:e|ono)\b|c'entra|ci va|(?:la|le|lo) (?:mett|cont[ai]|vogli|consider|port)|mett\w{1,8}|contar|inclu|consider)|"
            rf"(?:la|le|lo) {_ESCLUDI}|(?:e'? |sono |va |vanno )?(?:esclus[aoie]\b|da escludere|fuori\b|a parte\b)|lascial[aeo] (?:fuori|stare|perdere)|escludil[aeo]|toglil[aeo])")


_SE_LE_SCALA = r"se (?:le|la|lo) (?:scala|detrae|porta|fa|mette) (?:lei|lui|da sol\w|per conto)"


def _detto_di_no(t: str, p: str, cognomi: str, mezzo: str) -> bool:
    """«Marta no, che adesso lavora», «tranne quelle di Marta», «non mettere Marta». «Non dimenticare quelle di Marta» e «non so se Marta ha speso di piu'» no: uscivano le sue (2/1/2027)."""
    dopo = r"(?!(?: \w{2,20})? (?:due volte|doppi\w|insieme|tra|fra|prima|dopo)\b| non (?:avrei|saprei|riesc|ce la)| che (?:la|lo) conosc)"
    sue = rf"\b{p}(?: (?:{cognomi}))?"
    for m in re.finditer(rf"{sue},? (?:(?:invece|pero|quest'anno|stavolta|proprio|adesso|ormai) ){{0,2}}(?:{_DOPO_NO}|{_SE_LE_SCALA})|{sue} e (?:(?:{mezzo}) ){{1,6}}{_DOPO_NO}", t):   # anche «Luca e Marta no»
        if re.search(rf"{sue},? si\b(?=\s?[,.;!]|$)", t[m.end():]):   # «Marta no, scusa, Luca no, Marta si'»
            continue
        if (di_che := re.search(r"\b([a-z]{3,20}) (?:di |del |della |d')(?:mi[ao] \w{2,12} )?$", t[max(0, m.start() - 50):m.start()])) and not re.fullmatch(r"(?:quell[aeio]|spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae]|cos[ae]|roba|cart[ae]|medic\w{1,3}|sanitari\w|tutt[eio])", di_che[1]):   # «le creme di Anna non metterle»: le altre sue si'
            continue
        if not re.search(r"\b(?:esclus|tolt|scartat|fuori)\w{0,2},? (?:ma |e |mentre |invece )?(?:quell\w (?:di |del |della )?)?$", t[max(0, m.start() - 40):m.start()]):   # «quelle di Luca vanno escluse, quelle di Marta no»
            return True
    if re.search(rf"\bne (?:(?:quelle|quella|di|per) ){{0,2}}{p}\b[^.!?]{{0,40}} ne\b|\bne\b[^.!?]{{1,40}} ne (?:(?:quelle|quella|di|per) ){{0,2}}{p}\b|\bnon (?:serve|occorre|c'e' bisogno) che (?:tu )?(?:mett\w{{1,3}}|cont\w{{1,3}}) (?:(?:{mezzo}) ){{0,7}}{p}\b", t):
        return True
    if re.search(rf"{sue} (?:se )?(?:le|la|lo) (?:fa|porta|scala|mette|detrae|paga)\b[^.!?]{{0,30}} (?:quindi|percio|dunque|allora) non (?:serv(?:e|ono)\b|(?:le |la )?(?:mett|cont|vann))", t):   # «quelle di Marta le fa suo marito, quindi non servono»
        return True
    if re.search(rf"\b(?:tranne|senza|salvo|eccetto|fuorche|tutt[ie] meno|a parte|esclus[aoie]) (?:(?:{mezzo}) ){{0,7}}(?:d')?{p}\b{dopo}|\bnon (?:{_NON_METTERE})?(?:(?:{mezzo}) ){{0,7}}(?:d')?{p}\b{dopo}(?! (?:\w{{2,20}} )?se\b)", t):
        return True
    return any(not re.search(r"\b(?:non|senza|mai)(?: \w{1,12})? $", t[max(0, m.start() - 30):m.start()]) for m in re.finditer(rf"\b{_ESCLUDI} (?:(?:{mezzo}) ){{0,7}}(?:d')?{p}\b", t))


def _piana(chiesto: str) -> str:
    return re.sub(r"\s+", " ", liscio(chiesto).replace("’", "'").replace("piu'", "piu").replace("pero'", "pero"))


def _persone(nomi: set[str]) -> dict[str, list[str]]:
    return {n: pp for n in sorted(nomi)[:60] if (pp := re.findall(r"[^\W\d_]{2,}", liscio(n)))}


def _chi_e(suoi: dict[str, list[str]]) -> dict[str, set[str]]:
    """{parola: le persone che indica}: «Bruni» e' di tutta la famiglia e non dice chi, «Anna» si'."""
    fuori: dict[str, set[str]] = {}
    for n, pp in suoi.items():
        altri = {p for x in suoi.values() if not set(x) <= set(pp) and not set(pp) <= set(x) for p in x}
        for p in [p for p in pp if len(p) > 2 and (p not in altri or all(x[0] == p for x in suoi.values() if p in x))]:
            fuori.setdefault(p, set()).add(n)
    return fuori


def _mezzo(suoi: dict[str, list[str]]) -> str:
    return "|".join([_IN_MEZZO, *sorted({re.escape(p) for pp in suoi.values() for p in pp})])


def _detti_di_no(t: str, suoi: dict[str, list[str]]) -> set[str]:
    via, mezzo = set(), _mezzo(suoi)
    for p, chi in _chi_e(suoi).items():
        for n in chi - via:
            if _detto_di_no(t, re.escape(p), "|".join(map(re.escape, suoi[n])), mezzo):
                via.add(n)
    return via


def _esclusi(chiesto: str, nomi: set[str]) -> set[str]:
    """Le persone che l'utente non vuole nell'elenco."""
    suoi = _persone(nomi)
    return _detti_di_no(_piana(chiesto), suoi) | (set(suoi) - (_solo_di(chiesto, nomi) or set(suoi)))


_SOLO = re.compile(r"\b(?:solo|soltanto|solamente|unicamente|esclusivamente)\b")
_LE_SPESE_DI = re.compile(r"\b(?:spes[ae]|ricevut[ae]|scontrin[oi]|fattur[ae])(?: (?:medic\w{1,3}|sanitari\w))?(?: (?:del |nel |dell'anno |per il )?20\d\d)?(?= (?:di|d') ?[a-z])")
_NON_E_UN_LIMITE = re.compile(r"\b(?:non|senza|tranne|salvo|eccetto|esclus\w|escludi|togli|anche|compres\w|fuori|dimentic\w+|cominci\w+|inizi\w*|parti|prima)\b[^.;!?]{0,25}$")
_LO_CHIEDE = re.compile(r"\b(?:elenco|lista|foglio|tabella|excel|totale|somm\w{0,5}|quanto|prepar\w{0,5}|fammi|fai|fare|serv\w{1,4}|vogli\w|vorrei|raccogli\w{0,3})\b[^.;!?]{0,30}$")
_IO_SONO = re.compile(r"\b(?:io sono|mi chiamo|sono) ([a-z]{3,20})\b")


def _solo_di(chiesto: str, nomi: set[str]) -> set[str] | None:
    """«Solo quelle di Anna», «le spese mediche di Anna e di Luca», «solo me e Luca, io sono Anna»: le persone che vuole. None = non mette questo limite, o non si capisce (2/1/2027)."""
    t, suoi = _piana(chiesto), _persone(nomi)
    chi_e, parole = _chi_e(suoi), set(_mezzo(suoi).split("|")) | {"mi", "d"}
    in_mezzo = re.compile(rf"(?:{_IN_MEZZO}|d|metti|metto|fammi|inserisci)")
    io = next((chi_e[m[1]] for m in _IO_SONO.finditer(t) if m[1] in chi_e), set())
    for m in [*_SOLO.finditer(t), *_LE_SPESE_DI.finditer(t)][:12]:
        prima = t[max(0, m.start() - 50):m.start()]
        if _NON_E_UN_LIMITE.search(prima) or re.search(r"\b(?:ho|ha|abbiamo|c'e'|ci sono|e'|sono) $", prima) or m.re is _LE_SPESE_DI and not _LO_CHIEDE.search(prima) and not re.search(r"(?:^|[.;!?:] ?)(?:le |gli |i )?$", prima):   # «ho solo Anna a carico», «nella cartella ci sono le ricevute di Anna»
            continue
        voluti, k, ultimo, resto = set(), 0, -1, re.findall(r"[a-z]+|[^\sa-z]", t[m.end():m.end() + 200])
        while k < len(resto):
            p = resto[k]
            if p in chi_e:
                voluti, ultimo = voluti | chi_e[p], k
            elif p == "me" and io:
                voluti, ultimo = voluti | io, k
            elif not (p in parole or in_mezzo.fullmatch(p) or p == "," and voluti and k + 1 < len(resto) and resto[k + 1] in chi_e):
                break
            k += 1
        dopo, coda = resto[ultimo + 1] if ultimo + 1 < len(resto) else "", re.split(r"[.,;:!?]", " ".join(resto[ultimo + 1:]))[0]
        if re.search(r"\b(?:non|no|gia|escl\w*|togli\w*|fuori)\b", coda) or m.re is _LE_SPESE_DI and {n for p in set(re.findall(r"[a-z]{3,}", t)) if p in chi_e for n in chi_e[p]} - voluti - _detti_di_no(t, suoi):   # nomina anche un altro
            continue
        if voluti and (not dopo or dopo in (",", ".", ";", ":", "!", "?", ")", "per", "del", "dell", "dal", "da", "in", "con", "col", "nel", "al", "a", "che", "quest") and not re.match(r", no\b", " ".join(resto[ultimo + 1:ultimo + 3]))):
            return voluti if voluti != set(suoi) else None
    return None


# i limiti che questo programma non sa contare: se ce n'e' uno l'elenco giusto puo' essere un altro, e fermo() tace (2/1/2027: bloccava il foglio giusto)
_LIMITE = re.compile(rf"\b(?:(?:sopra|sotto|oltre|superior\w|inferior\w|maggior\w|minor\w|piu di|meno di|almeno|a partire da\w{{0,2}}|fino a\w{{0,2}}|entro) (?:a |ai |i |gli |di |le |un |importo |€ ?|euro )?\d|(?:sopra|sotto|oltre|superior\w|inferior\w) (?:a |alla |la )?(?:franchigia|media|soglia)|"
                     rf"(?:da|dal|dall'|di|del|dell'|in|nel|entro|dopo|prima|fino a|a|ad|al|solo|mese di) (?:\d{{1,2}} |primo )?(?:{'|'.join(MESI)})\b|(?:semestr|trimestr|quadrimestr|bimestr|estat|invern|primaver|autunn)\w|ultim[aeio] (?:\w{{2,10}} )?(?:ann|mes|settiman|giorn)\w|(?:primi|prime) \w{{2,10}} mes|anno (?:appena|scolastico|fiscale)|"
                     rf"(?:spese|ricevute|scontrini|fatture|quelle) (?:medic\w{{1,3}} |sanitari\w )?(?:mie|sue|(?:del|della|dell'|dei|delle|dal|di|d'|per) ?(?:la |le |il |i |gli |l')?(?:me\b|lui\b|lei\b|mi[aeo]\b|miei\b|su[ao]\b|tu[tt]?[ao]\b|{_PARENTI}|bambin|farmaci|dentist|ottic|oculist|occhial|ortoped|fisioter|psicol|dermatol|ginecol|pediatr|cardiol|medico|specialist|visit|ticket|asl\b|ospedal|esam|analisi|laborator|privat|ricover|apparecch))|"
                     rf"separat\w|divis[aeio]\b|distint\w|(?:un|uno|una) (?:foglio|elenco|file|tabella|documento)? ?(?:per|a) (?:ogni|ciascun\w|testa|persona|anno)|per (?:ogni|ciascun\w) (?:persona|anno|familiare)|uno a testa|comincia\w{{0,3}}|inizia\w{{0,3}}|per ora|intanto|per adesso|al massimo|le prime|i primi|le ultime|gli ultimi)|(?<!\d)'\d\d\b")
_SOLO_LE_BUONE = re.compile(r" (?:(?:quell[ei]|le|i|gli|con|le spese|le ricevute|gli scontrini|e|a|se|ed|esclusivamente) ){0,3}(?:che (?:si (?:posson\w|poss\w|scal\w+|detra\w+|port\w+)|vanno|van |valgono|servono|serve|contano|posso|sono (?:detraibil|valid|giust|a posto|scalabil|buon)|il caf)|detraibil|scalabil|valid|giust|buon|ammess|pagat|tracciabil|tracciat|medic|sanitari|spese medic|spese sanit|l'elenco|un foglio|un elenco|una tabella|il totale|una domanda|una cosa|un dubbio|in excel|un excel)")
_SOLO_PAROLE = re.compile(r"\b(?:non (?:\w{2,12} )?|da |una |un |mi |la )$")
_SENZA_CHE_COSA = re.compile(rf"\b(?:tranne|salvo|eccetto|fuorche|senza|{_ESCLUDI}|non (?:mettere|inserire|includere|contare|considerare|voglio|metterci|aggiungere)) ([^.;!?]{{0,60}})")
_LO_SA_GIA = re.compile(r"(?:\b(?:non|due volte|doppi\w*|cio che|il superfluo|crem\w|integrator\w|cosmetic\w|veterinari\w|animal\w|gatt\w|can[ei]|contant\w|parafarmac\w|il totale|la somma|totale|inventar\w|sbagli\w|problem\w|fretta|chieder\w*|cambiar\w*|toccar\w*|cancellar\w*|spostar\w*|dimentic\w*|altro|commenti|spiegazion\w|20\d\d)\b|^$)")


def _limite_non_sicuro(chiesto: str, nomi: set[str], anni: frozenset) -> bool:
    """Nella richiesta c'e' un limite (una persona, un periodo, un tipo, una soglia) che qui non si e' capito con certezza?"""
    t = re.sub(r"\bd'", "di ", _piana(chiesto))
    senza_gennaio = re.sub(r"\b(?:da|dal) (?:(?:1|primo) )?gennaio (?:20\d\d )?(?:a|al|fino a|fino al) (?:31 )?dicembre\b|\b(?:dal|da) (?:1|primo) gennaio\b(?= 20\d\d)", " ", t)
    if _LIMITE.search(senza_gennaio):
        return True
    suoi, voluti = _persone(nomi), _solo_di(chiesto, nomi)
    chi_e, via = _chi_e(suoi), _esclusi(chiesto, nomi)
    detti = {n for p in set(re.findall(r"[a-z]{3,}", t)) if p in chi_e for n in chi_e[p]}
    if voluti is None and (restano := detti - via):   # «comincia con quelle di Anna»; «io e Renzo» invece sono tutti
        altri = set(suoi) - via - restano
        if len(altri) > 1 or altri and not re.search(r"\b(?:io|me|mie|mia|noi|nostre)\b", t):
            return True
    for m in list(_SOLO.finditer(t))[:10]:
        if voluti is None and not _SOLO_PAROLE.search(t[:m.start()][-20:]) and not _SOLO_LE_BUONE.match(t[m.end():m.end() + 90]):
            return True
    if anni and {int(x) for x in re.findall(r"(?<![\d/.,-])(20\d\d)(?![\d/.,-]\d|\d)", t)[:30]} - anni - {max(anni) + 1}:   # un altro anno nominato, e non e' quello della dichiarazione
        return True
    return not via and any(not _LO_SA_GIA.search(m[1]) for m in list(_SENZA_CHE_COSA.finditer(t))[:10])   # «senza le visite sportive»


def _nome_detto(chiesto: str, r: dict) -> str:
    """Sulla ricevuta non c'e' scritto per chi e', ma c'e' il nome di uno che l'utente non vuole: «giada». "" = no"""
    if r["per"] or not r["parole"]:
        return ""
    t = _piana(chiesto)
    return next((p for p in sorted({p for p in re.findall(r"[a-z]{3,20}", t) if p in r["parole"] and not _NON_UNA_PERSONA.fullmatch(p) and not _COMUNI.fullmatch(p)})[:20] if _detto_di_no(t, p, "-", _IN_MEZZO)), "")


_COMUNI = re.compile(r"(?:ricevut[ae]|fattur[ae]|scontrin[oi]|euro|data|visit[ae]|totale|importo|pagat[aoie]|pagamento|spes[ae]|medic[aoie]|mediche|contanti|bancomat|carta|farmaci[ae]?|dentist[aie]|ottic[ao]|dottor\w*|sanitari[ao]|numero|iva|bollo|non|con|per|solo|tutto|del|che)")


def _parente_fuori(chiesto: str) -> str:
    """«Mia figlia no, che lavora»: non dice come si chiama, e il programma non sa chi e'."""
    t = re.sub(r"\s+", " ", liscio(chiesto).replace("’", "'").replace("pero'", "pero"))
    return next((m[0] for m in re.finditer(rf"\b{_PARENTI}\b", t) if _detto_di_no(t[max(0, m.start() - 80):m.end() + 40], m[0], "-", _IN_MEZZO)), "")


# ---- di che anno
_ANNO = re.compile(r"(?<![\d/.,-])(20\d\d)(?!\d|[/.,-]\d| ?(?:euro|€))|(?<=di )quest'anno\b|(?<=speso )quest'anno\b|(?<=medic[ah] )quest'anno\b|(?<=mediche )quest'anno\b|(?<=[ld]l')anno (?:scorso|passato|precedente|in corso|corrente)\b|(?<=l')anno (?:scorso|passato)\b")
_DI_CHE = re.compile(r"\b(?:(spes[aeo]\b|spend\w|pagat\w|ricevut[ae]\b|scontrin[oi]\b|fattur[ae]\b|parcell[ae]\b)|(730\b|dichiarazion[ei]\b|modello\b|unico\b|denuncia\b|precompilat\w)|(caf\b|patronato\b|commercialista\b|present\w|redditi?\b))")
_MESE_PRIMA = re.compile(rf"\b(?:{'|'.join(MESI)}) $")
_GIA_FATTE = re.compile(r",? (?:(?!20\d\d)[\w']{1,8} ){0,4}?(?:gia|no|a parte)\b")   # «quelle del 2025 le ho gia' portate»
_LE_SUE_SPESE = re.compile(r"\b(?:spes[ae]|quell[ei]|ricevut[ae]|scontrin[oi]|fattur[ae]|pagat[aeio]|elenco)(?: (?:medic\w{1,3}|sanitari\w|pagat\w|fatt\w))?(?: (?:del|nel|dal|per il|di|dell'anno|nell'anno))? ?$")
_DA_GENNAIO = re.compile(r"\b(?:da|dal|a|al|fino a|fino al|entro il) (?:(?:1|primo|31) )?(?:gennaio|dicembre) $")


def _anni(chiesto: str, pagate: set[int], oggi: datetime.date | None = None) -> tuple[frozenset, str]:
    """(gli anni in cui devono essere state pagate, che cosa dire). Il 730 del 2027 riguarda le spese del 2026: restavano fuori tutte (2/1/2027)."""
    oggi = oggi or datetime.date.today()
    t = re.sub(r"\s+", " ", re.sub(r"\b730 ?/ ?(?=\d\d\b)", "730 20", re.sub(r"\b730 ?/ ?(?=20\d\d\b)", "730 ", liscio(chiesto[:6000]).replace("’", "'").replace("°", ""))))
    fatte, fine_, atto, chiare = [], 0, 0, False
    for m in _ANNO.finditer(t):
        prima = re.split(r"[.!?;]", t[max(0, m.start() - 90):m.start()])[-1]
        if _MESE_PRIMA.search(prima) and not _DA_GENNAIO.search(prima) or re.search(r"\b(?:non|tranne|esclus\w|senza|salvo|eccetto)\b(?! (?:dimentic|scord))[^,]{0,25}$", prima) or _GIA_FATTE.match(t[m.end():m.end() + 50]):
            continue
        n = int(m[1]) if m[1] else oggi.year - bool(re.search(r"scors|passat|preced", m[0]))
        che = ([x for x in _DI_CHE.finditer(prima)] or [None])[-1]
        if not m[1] and not che:
            continue
        chiara = bool(_LE_SUE_SPESE.search(prima))
        if che and (che[2] or che[3] and ("redditi" in che[0] and re.search(r"\b(?:dichiarazion|modello|denuncia)", prima) or "reddit" not in che[0] and re.search(r"\bnel(?:l'| )$", prima))) or re.search(r"\b(?:caf|patronato|commercialista) $", prima) and n not in pagate and n - 1 in pagate:   # «da portare al CAF nel 2027», «la cartella CAF 2027»
            atto = atto or n
        elif fatte and m[1] and re.fullmatch(r" (?:al|a|fino al|e il) ", t[fine_:m.start()]) and re.search(r"\b(?:dal|da|tra il|fra il|tra|fra) 20\d\d$", t[:fine_]) and 0 < n - fatte[-1] < 16:   # «dal 2024 al 2026»: anche quello in mezzo (2/1/2027)
            fatte += range(fatte[-1] + 1, n + 1)
            fine_ = m.end()
        elif not fatte or chiara and not chiare or re.fullmatch(r",? ?(?:(?:e|ed|o) (?:anche )?(?:quelle )?)?(?:del |nel |dell'|per il )?", t[fine_:m.start()]):   # «del 2025 e del 2026»
            if fatte and chiara and not chiare and not re.fullmatch(r",? ?(?:(?:e|ed|o) (?:anche )?(?:quelle )?)?(?:del |nel |dell'|per il )?", t[fine_:m.start()]):   # «nel 2025 mi hanno bocciato le spese, rifammi quelle del 2026»
                fatte = []
            chiare = chiare or chiara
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
    """{"buone": [(file, ricevuta)], "fuori": [(file, ricevuta, perche')], "guardare": {i file fra quelli fuori che sembrano spese mediche e non si sono capiti}, "totale": Decimal}"""
    nomi = {r["per"] for r in ricevute.values() if r["per"]}
    via, solo, suoi = _esclusi(chiesto, nomi), _solo_di(chiesto, nomi), _persone(nomi)
    meta = {n for n, pp in suoi.items() if solo and n not in solo and any(set(pp) < set(suoi[s]) for s in solo)}   # vuole solo Anna Bruni, e qui c'e' scritto «Sig.ra Bruni»
    buone, fuori, viste, guardare = [], [], {}, set()
    for file, r in sorted(ricevute.items(), key=lambda x: (x[1]["pagata"] or datetime.date.max, len(x[0]), x[0])):
        chiave = (liscio(r["chi"]), r["fatta"], r["pagata"], r["importo"], liscio(r["per"]))
        gia = next((f for f in viste.get(chiave, ()) if not r["numero"] or not ricevute[f]["numero"] or r["numero"] == ricevute[f]["numero"]), None)   # due ticket uguali dello stesso giorno, n. 101 e n. 102, sono due (2/1/2027)
        if gia is not None:
            perche = (f"e' la stessa di «{_nome(gia)}», salvata due volte: si conta una volta sola" if r["uguale"] == ricevute[gia]["uguale"] or r["numero"] and r["numero"] == ricevute[gia]["numero"] else
                      f"sembra la stessa di «{_nome(gia)}» (stesso giorno, stesso importo, stessa persona), ma il numero della ricevuta non c'e' su tutte e due: l'ho contata una volta, e va chiesto")
        elif r["per"] in via - meta:
            perche = f"e' di {r['per']}, che l'utente ha detto di non mettere" if not solo or r["per"] in solo else f"e' di {r['per']}, e l'utente vuole solo quelle di {' e '.join(sorted(solo))}"
        elif r["tipo"] == "veterinario":
            perche = "e' del veterinario: non e' una spesa medica della famiglia, si scala a parte"
        elif r["in_sospeso"]:
            perche = "c'e' scritto «da pagare», e non dice se poi e' stata pagata: va chiesto, prima di metterla"
            guardare.add(file)
        elif r["da_pagare"]:
            perche = "non e' ancora stata pagata: conta il giorno in cui si paga, non la data della fattura"
        elif anni and r["pagata"] and r["pagata"].year not in anni:
            perche = f"e' stata pagata il {bella(r['pagata'])}, non nel {' o nel '.join(map(str, sorted(anni)))}: conta il giorno del pagamento"
        elif r["tipo"] not in ("farmacia", "asl") and r["come"] == "contanti":
            perche = "e' di un privato, pagata in contanti: si scala solo con carta, bancomat o bonifico"
        elif r["tipo"] not in ("farmacia", "asl") and r["come"] == "?":
            perche = "parla sia di contanti sia di carta o bancomat, e non si capisce come e' stata pagata: va chiesto, prima di metterla"
            guardare.add(file)
        elif r["tipo"] not in ("farmacia", "asl") and not r["come"]:
            perche = "non c'e' scritto come e' stata pagata: va chiesto a chi l'ha fatta, prima di metterla"
            guardare.add(file)
        elif not r["importo"]:
            perche = "dentro ci sono solo prodotti che non si scalano (creme, integratori, parafarmaci)"
        elif r.get("parla_di_animali"):
            perche = "parla anche di veterinario, e non si capisce se e' per una persona o per un animale: va guardata, prima di metterla"
            guardare.add(file)
        elif solo and (not r["per"] or r["per"] in meta):
            perche = (f"c'e' scritto solo «{r['per']}»" if r["per"] else "non c'e' scritto di chi e'") + f", e l'utente vuole solo quelle di {' e '.join(sorted(solo))}: va guardata, prima di metterla"
            guardare.add(file)
        elif nome := _nome_detto(chiesto, r):
            perche = f"non si capisce di chi e', e sopra c'e' scritto «{nome.capitalize()}», che l'utente ha detto di non mettere: va guardata, prima di metterla"
            guardare.add(file)
        else:
            viste.setdefault(chiave, []).append(file)
            buone.append((file, r))
            continue
        viste.setdefault(chiave, []).append(file)
        fuori.append((file, r, perche))
    return {"buone": buone, "fuori": fuori, "guardare": guardare, "totale": sum((r["importo"] for _f, r in buone), Decimal(0))}


def _nome(file: str) -> str:
    return re.split(r"[\\/]", file)[-1]


_IN_FONDO = re.compile(r"\b(?:in fondo|in calce|ultima riga|alla fine)\b[^.!?\n]{0,40}\b(?:totale|somma)\b|\b(?:totale|somma)\b[^.!?\n]{0,40}\b(?:in fondo|in calce|ultima riga|alla fine)\b")
_COL_TOTALE = re.compile(r"\b(?:col|con il|e il|e anche il|piu il|con la|e la) (?:totale|somma)\b")
# «il totale in fondo non serve», «senza il totale», «col totale in alto», «il totale me lo scrivi qui in chat»: non lo vuole li' (2/1/2027: lo aggiungeva lo stesso)
_NIENTE_TOTALE = re.compile(r"(?<!non )\bsenza (?:mettere |scrivere |aggiungere )?(?:il |la |un |nessun |righe? (?:del |di |con il ))?(?:total[ei]|somm[ae])\b|\b(?:non|niente|nessun) (?:mi |ci |c'e' bisogno (?:del |di )?)?(?:(?:serv\w{1,4}|occorr\w{1,3}|vogli\w|vorrei|mett\w{1,8}|aggiung\w{1,6}|scriv\w{1,7}|far\w{0,3}|calcol\w{1,5}) )?(?:anche )?(?:il |la |un |nessun |righe? (?:del |di |con il ))?(?:total[ei]|somm[ae])\b|"
                            r"\b(?:totale|somma)\b[^.!?;\n]{0,40}?(?:\bnon (?:mi |ci )?(?:serv|occorr|import|(?:lo|la) (?:vogli|mett|scriv|aggiung)|mett|scriv|aggiung|vogli|va\b)|\bno\b(?! ?\?)|\b(?:lo|la) (?:facci|mett|calcol|somm|aggiung)[a-z]{0,4}o? (?:poi )?io\b|\b(?:in alto|in cima|all'inizio|sopra|nella prima riga|a voce|a parte|in un altro foglio)\b|(?<!anche )\b(?:qui|in chat|nella chat|nella risposta|a me)\b)")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    chiesto = str(chiesto or "")[:6000]
    if not vuole(chiesto):
        return ""
    suo = liscio(chiesto)
    stato["spese_col_totale"] = -1 if _NIENTE_TOTALE.search(re.sub(r"\s+", " ", suo).replace("’", "'")) else max(stato.get("spese_col_totale", 0), 2 if _IN_FONDO.search(suo) else 1 if _COL_TOTALE.search(suo) else 0)
    tutte, storte = stato.setdefault("ricevute_mediche", {}), stato.setdefault("ricevute_non_capite", {})
    nuove, strane = {}, {}
    for f, t in list(testi.items())[:300]:
        if f in tutte:
            continue
        if r := leggi(t):
            nuove[f] = r
        elif perche := non_capita(f, t):
            strane[f] = perche
        elif stato["spese_col_totale"] >= 0 and len(str(t or "")) < 20_000 and _IN_FONDO.search(liscio(str(t or ""))):   # le istruzioni del CAF: «In fondo il totale»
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
    x = stato["spese_mediche"] = {**conta(tutte, chiesto, anni), "parente": _parente_fuori(chiesto), "storte": dict(storte), "anni": anni}
    x["non_sicuro"] = _limite_non_sicuro(chiesto, {r["per"] for r in tutte.values() if r["per"]}, anni)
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
    if x["non_sicuro"] and not x["parente"]:
        righe.append("ATTENZIONE: nella richiesta sembra esserci un limite (di chi, di quando, di che tipo, di quanto) che questo programma non e' sicuro di aver capito, e qui non l'ha contato. Rileggi la richiesta: se l'utente ne vuole solo una parte togli le altre e rifai il totale.")
    if storte:
        righe += [f"NON LE HO SAPUTE LEGGERE, {len(storte)}, e NON sono nel totale: guardale tu una per una, e nella risposta dille.", *(f"- «{_nome(f)}»: sembra una ricevuta, ma {p}" for f, p in list(storte.items())[:40])]
    for in_testa, queste in ((lambda n: f"DA GUARDARE, {n}: sembrano spese mediche, ma una cosa non si e' capita. NON sono nel totale, e non dire che non si scalano: riguarda la ricevuta, e quello che non c'e' chiedilo all'utente. Nella risposta dille tutte.", [y for y in x["fuori"] if y[0] in x["guardare"]]),
                             (lambda n: f"RESTANO FUORI, {n}: nella risposta dille tutte, col perche'.", [y for y in x["fuori"] if y[0] not in x["guardare"]])):
        if queste:
            righe += [in_testa(len(queste)), *(f"- «{_nome(f)}»: {r['chi']}, {r['per'] or 'nome non scritto'}, {scritto(r['importo'])} euro: {p}" for f, r, p in queste)]
    return "\n".join(righe)


# ---------------------------------------------------------------- il foglio che l'AI sta per creare
_QUELLE_FUORI = re.compile(r"\b(?:esclus[aeio]\b(?! (?:le|la|gli|i|il|quell\w|quant\w|veterinari\w|contant\w|iva)\b)|non (?:sono |e'? )?(?:detraibil\w|scalabil\w|scalat\w|scal\w{2,4}|si \w+|va\b|vanno\b|ammess\w|inclus\w|inserit\w|considerat\w|contat\w|mess[aeio]\b|nel totale)|fuori\b|scartat\w|scarti\b|da (?:chiedere|verificare|controllare|chiarire)|lasciat[aeio] (?:fuori|da parte)|in sospeso|tolte\b|eliminat\w)")
_QUELLE_DENTRO = re.compile(r"\b(?:vanno bene|da portare|detraibil\w|scalabil\w|buone|ammesse|incluse|si scalano|elenco|spese mediche|totale)\b")
# il nome di un foglio, o una riga che fa da titolo, che forse dice «queste restano fuori»: «Queste no», «Pagate in contanti», «Ricevute con problemi», «Anno sbagliato» (2/1/2027: il lavoro giusto veniva fermato)
_FORSE_FUORI = re.compile(r"(?:\bno\b|\bcontant\w|\bproblem\w|\bdubb\w|\bincert\w|\bdoppi\w|\bduplicat\w|\bveterinar\w|\banimal\w|\baltr[aeio]\b|\brest\w{1,4}\b|\brimast\w|\banno\b|\bsbagliat\w|\bnon\b|\bsenza\b|\bmanca\w*|\bda (?:vedere|rivedere|sistemare|pagare|guardare|capire)|\battenzione\b|\bprivat\w|\bnote?\b|\bvecchi\w|\bsospes\w|\bmotiv\w|\bperche\b|\btutte\b|^20\d\d$|\(20\d\d\)|\bdel 20\d\d\b)")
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


def _forse(titolo: str) -> bool:
    return bool(_FORSE_FUORI.search(titolo)) and not re.search(r"\b(?:esclus[aeio]|senza|tranne) (?:le |la |gli |i |il |quell\w )?(?:veterinari|contant|crem)|\bvanno bene\b|\bsi scalano\b", titolo.replace("non vanno bene", ""))


def _dell_elenco(nome: str, righe: list, buone: list[dict], forse: set | None = None) -> list[int]:
    """Le righe (il loro posto) che fanno parte dell'elenco: non quelle di un foglio «Spese escluse», ne' sotto un titolo «Lasciate fuori», ne' quelle col motivo per cui restano fuori. Un'AI le metteva li', in ordine, e il lavoro giusto veniva fermato due volte (2/1/2027).
    forse: ci finiscono quelle sotto un nome come «Queste no» o «Pagate in contanti», che non si sa se sono dell'elenco."""
    incerte = _forse(liscio(nome).replace("’", "'"))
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
            incerte = _forse(piene[0]) or incerte and not _QUELLE_DENTRO.search(piene[0])
            motivo, si_no = ([], []) if fuori_ or _QUELLE_DENTRO.search(piene[0]) else (motivo, si_no)
            continue
        if isinstance(r, dict) or len(piene) > 1 and all(_valore(c) is None and len(c) < 60 for c in piene) and not any(_soldi(c) for c in piene):
            if testa := [i for i, c in enumerate(nomi) if _MOTIVO.match(c)]:
                motivo = testa
            if testa := [i for i, c in enumerate(nomi) if _SI_O_NO.match(c)]:
                si_no = testa
        if not piene or fuori_ or any(_QUELLE_FUORI.search(c) for c in celle if not _valore(c)) and any(_valore(c) is not None or _soldi(c) for c in piene) or any(i < len(celle) and re.fullmatch(r"no\b.{0,80}", celle[i]) for i in si_no):
            continue
        if incerte and forse is not None:
            forse.add(k)
        dentro.append((k, any(i < len(celle) and len(celle[i]) > 2 and not re.match(r"(?:ok|va bene|vanno bene|detraibil|si scala)\b", celle[i]) for i in motivo), celle))
    if motivo and any(m for _k, m, _c in dentro):   # «Motivo»: perche' resta fuori, o il motivo della visita? Se ce l'hanno anche quelle buone non vuol dire niente
        valori = {r["importo"] for r in buone}
        if not any(m and any(_valore(c) in valori and _valore(c) is not None for c in celle) and any(liscio(r["chi"]).split(" ")[-1] in " ".join(celle) for r in buone if r["importo"] in map(_valore, celle)) for _k, m, celle in dentro):
            return [k for k, m, _c in dentro if not m]
    return [k for k, _m, _c in dentro]


def _numeri(a: dict, buone: list[dict]) -> tuple[list[Decimal], str, list[Decimal]]:
    """(gli importi scritti nelle righe dell'elenco che l'AI sta per mettere nel file, tutto il testo liscio, gli importi sotto un titolo che forse vuol dire «fuori»)."""
    fuori, testo, incerti = [], [], []
    for nome, righe in _tabelle(a):
        forse = set()
        for k in _dell_elenco(nome, righe, buone, forse):
            celle = _celle(righe[k])
            testo.append(liscio(" | ".join(celle)))
            if re.search(r"\btotale\b", testo[-1]):
                continue
            for c in celle:
                if (v := _valore(c)) is not None or (v := (_soldi(liscio(c)) or [None])[0]) is not None:
                    (incerti if k in forse else fuori).append(v)
    return fuori, "\n".join(testo), incerti


def _storto(x: dict, a: dict) -> tuple[list[str], list[str]] | None:
    """(quelle che mancano, quelle di troppo); None = e' un altro documento"""
    buone = [r for _f, r in x["buone"]]
    certi, testo, incerti = _numeri(a, buone)
    numeri = certi + incerti
    if len(numeri) < 2 or sum(liscio(r["chi"]).split(" ")[-1] in testo or r["importo"] in numeri for r in buone) < 2:
        return None
    buoni, visti, mancano = [r["importo"] for r in buone], {}, []
    for r in buone:
        visti[r["importo"]] = visti.get(r["importo"], 0) + 1
        if numeri.count(r["importo"]) < visti[r["importo"]] and not (r["tipo"] == "farmacia" and liscio(r["chi"]) in testo and r["importo"] in (a_ + b_ for i, a_ in enumerate(numeri[:400]) for b_ in numeri[i + 1:400])):
            mancano.append(f"{r['chi']}, {scritto(r['importo'])}")
    troppe = [f"{r['chi']}, {scritto(r['importo'])} ({p})" for f, r, p in x["fuori"] if f not in x.get("guardare", ()) and r["importo"] in certi and (r["importo"] not in buoni or certi.count(r["importo"]) > buoni.count(r["importo"])) and liscio(r["chi"]).split(",")[0] in testo]
    return mancano, troppe


def fermo(stato: dict, a: dict) -> str:
    """Il foglio con le spese che non ha le righe giuste. Una volta sola per documento, e la stessa chiamata ripetuta passa. Se l'utente ha messo un limite che qui non si e' sicuri di aver capito non dice niente (2/1/2027)."""
    x = stato.get("spese_mediche")
    if not x or not x["buone"] or x.get("non_sicuro") or not isinstance(a, dict):
        return ""
    dette, questo = list(stato.get("spese_mediche_dette") or []), liscio(str(a.get("nome") or a.get("file") or a.get("titolo") or ""))[:80]
    if questo in dette or len(dette) >= 2 or not (storto := _storto(x, a)):
        return ""
    mancano, troppe = ([] if x.get("parente") else storto[0]), storto[1]
    if not mancano and not troppe:
        return ""
    stato["spese_mediche_dette"] = [*dette, questo]
    return ("NON CREATO ANCORA: l'elenco non torna con le ricevute. " + (f"Mancano: {'; '.join(mancano[:20])}. " if mancano else "") + (f"Ci sono, e non ci vanno: {'; '.join(troppe[:20])}. " if troppe else "")
            + f"Il totale giusto e' {scritto(x['totale'])}" + (", senza quelle che il programma non ha saputo leggere" if x.get("storte") else "") + ". Rifai la chiamata con le righe giuste: quelle sotto «VANNO BENE», e nessun'altra. Quelle che restano fuori, se le vuoi scrivere, vanno in un foglio a parte o sotto un titolo «Restano fuori». "
            "Se invece l'utente ha chiesto proprio cosi', ripeti la chiamata com'era: questa volta passa.")


def _scritto_come(v: Decimal, esempio):
    """Il totale scritto come gli altri importi della colonna: un numero, «22,50 €», «€ 22,50», «22.50»"""
    if not isinstance(esempio, str):
        return float(v)
    s = f"{v:.2f}" if re.search(r"\.\d\d\D{0,6}$", esempio) and "," not in esempio else scritto(v)
    return f"€ {s}" if re.match(r"\s{0,3}€", esempio) else f"{s} €" if re.search(r"€\s{0,3}$", esempio) else f"{s} euro" if re.search(r"(?i)euro\s{0,3}$", esempio) else s


_FORMULA = re.compile(r"\s{0,3}=.{0,40}?\b(?:sum|somma|subtotal\w?|aggregat\w?|somma\.se|sumif|matr\.somma\.prodotto)\w{0,10}\(|\s{0,3}=\s?\$?[a-z]{1,2}\$?\d{1,4}(?:\s?\+\s?\$?[a-z]{1,2}\$?\d{1,4})+\s{0,3}$", re.I)   # «=SUM(D2:D4)», «=D2+D3+D4»


def _il_totale_c_e(a: dict, totale: Decimal) -> bool:
    """Una formula che somma in una casella, anche senza scritto «Totale», o il totale scritto nel testo di un Word sotto (o sopra) la tabella: uno basta (2/1/2027: ne metteva due)."""
    if any(_FORMULA.match(c) for _n, righe in _tabelle(a) for r in righe[:3000] if isinstance(r, (list, tuple, dict)) for c in _celle(r)):
        return True
    testi = [str(v)[:20_000] for s in (a.get("sezioni") if isinstance(a.get("sezioni"), list) else [])[:200] if isinstance(s, dict) for v in s.values() if isinstance(v, str) or isinstance(v, list) and v and all(isinstance(y, str) for y in v)] + [str(a.get(k) or "")[:20_000] for k in ("testo", "contenuto", "nota", "note", "sottotitolo") if not isinstance(a.get(k), dict)]
    for y in testi:
        for riga in re.split(r"[\n;]|\.\s|', '", liscio(y)[:20_000]):
            if re.search(r"\b(?:total[ei]|tot|somma|in tutto|complessiv\w{1,5})\b", riga) and (totale in _soldi(riga) or any(_valore(c) == totale for c in re.findall(r"\d[\d.,]{0,12}\d", riga)[:20])):
                return True
    return False


def totale_in_fondo(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per Jack, ""), come gli altri passaggi prima di un documento. Le righe sono giuste, il totale in fondo l'ha chiesto lui o il foglio del CAF, e l'AI l'ha dimenticato o messo in un foglio a parte:
    la riga «Totale» la mette il programma, senza rimandarla indietro (2/1/2027). Solo se e' sicuro: un elenco solo, una colonna sola che fa proprio quel totale, e il totale che non c'e' ancora."""
    x, quanto = stato.get("spese_mediche"), stato.get("spese_col_totale", 0)
    if not x or len(x["buone"]) < 2 or quanto < 1 or not isinstance(a, dict) or _storto(x, a) != ([], []) or _il_totale_c_e(a, x["totale"]):
        return a, "", ""
    buone = [r for _f, r in x["buone"]]
    tabelle = []
    for nome, righe in _tabelle(a):
        forse = set()
        if dentro := [k for k in _dell_elenco(nome, righe, buone, forse) if k not in forse]:
            tabelle.append((righe, dentro))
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
