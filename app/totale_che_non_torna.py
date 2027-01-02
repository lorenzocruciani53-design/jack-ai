"""«Il totale in fondo non mi torna, trovami che cosa non va e sistemalo»: Jack ha rifatto il conto a mente, non ha visto ne' l'importo scritto come testo ne' la somma che si fermava quattro righe prima della fine,
non ha cambiato niente, e ha risposto «Ho sistemato il foglio scrivendo il totale corretto» (1/1/2027).

Qui il foglio lo guarda un programma, casella per casella, dal file vero:
- sicuri, con la chiamata di pc_foglio gia' scritta e provata su una copia: numeri scritti come testo, somme che lasciano fuori righe o contano due volte un subtotale, il titolo o se' stesse, il totale battuto a mano;
- solo segnalati, perche' decide l'utente: righe identiche, righe nascoste, un segno meno che stona, formule in errore, un numero diventato data, una riga calcolata in un altro modo, il calcolo su «manuale».
  Un segnalato si corregge solo se l'utente ha detto quanto deve venire, e cosi' viene proprio quello. Le righe doppie non si tolgono mai da sole.
Se non trova niente, o non e' sicuro, non dice niente. Le chiamate le fa l'AI, o l'app se lei risponde senza averle fatte; manca() guarda che siano fatte e che la spiegazione ci sia, dillo() la aggiunge.
Un importo come «238,50», scritto come testo ma gia' all'italiana, pc_foglio lo lascia com'e' («c'e' gia' scritto»): li' si scrive «=238,5», che e' un numero vero e la somma lo conta."""
from __future__ import annotations

import json
import re
import time

from . import al_posto_suo, argini, conti_foglio as conti, foglio
from .quale_riga import liscio

MASSIMO, RIGHE, TEMPO = 1_500_000, 6000, 8.0   # byte del file, righe di un foglio, secondi
_I = re.I

# ---------------------------------------------------------------- che cosa ha chiesto

_CONTO = r"(?:total\w{0,3}|somm[ae]|cont[oi]|calcol[oi]|cifr[ae]|import[oi]|numer[oi] in fondo|saldo|risultat[oi]|formul[ae]|sum)"
_STORTO = (r"(?:non (?:(?:mi|ci|gli|le|ti|vi|si|me|lo|la|li|ne) ){0,2}(?:torna\w{0,3}|quadra\w{0,3}|combacia\w{0,3}|coincid\w{1,4}|corrispond\w{1,4}|aggiorna\w{0,3}|funziona\w{0,3}|arriva\w{0,3}|da (?:il|la) \w{3,12} giust\w|(?:viene|vengono|esce|escono|e|sono|somma|sommano|conta|contano|prende|prendono|calcola|comprende) (?:\w{1,12} )?(?:giust\w|corrett\w|bene|uguale?i?|tutto|tutti|tutte)|cambia(?! niente)|va(?: bene)?\b)"
           r"|(?:e|sono|viene|vengono|risulta|era|sembra|esce|fa|dice|da) (?:\w{1,10} )?(?:sbagliat\w|sballat\w|errat\w|stran\w|(?:troppo|piu) (?:alt|bass|poc|grand|piccol)\w)|(?<!ho )(?<!abbiamo )(?:sbagliat|sballat)\w|\btroppo (?:alt|bass)\w|dice [\d.,]{1,14} (?:euro )?(?:e non|invece|ma)\b"
           r"|doesn'?t (?:add up|match|update|look right)|(?:is|are|looks) (?:wrong|off|incorrect)|not adding up)")
_NON_TORNA = re.compile(rf"\b(?:{_CONTO}|excel|foglio|tabella|sheet|spreadsheet)\b[^.?!\n]{{0,90}}?\b{_STORTO}|\b{_STORTO}[^.?!\n]{{0,50}}?\b{_CONTO}\b|\b(?:excel|foglio) non (?:mi )?(?:somma|conta|calcola)\b", _I)
_CERCA = re.compile(r"\b(?:trov\w{1,8}|cerc\w{1,8}|cap\w{1,6}|scopr\w{1,6}|ved\w{1,6}|guard\w{1,8}|controll\w{1,8}|dimmi|dirmi|dici|find|check)\b[^.?!\n]{0,40}?\b(?:error[ei]|sbagli\w{0,4}|che (?:cosa )?(?:c'e (?:che )?)?non va|cosa (?:c'e (?:che )?)?non va|dove sbagli\w|perche non torna|mistakes?|errors?|what'?s wrong)\b", _I)
_DI_UN_FOGLIO = re.compile(r"\b(?:excel|xlsx|fogli[oa]|tabell\w|total[ei]|somm[ae]|formul[ae]|conti|calcoli|spreadsheet|sheet)\b", _I)
_E_GIUSTO = re.compile(rf"\b(?:controll|guard|verific|ved)\w{{1,8}} [^.?!\n]{{0,30}}?\b(?:che|se) [^.?!\n]{{0,20}}?\b{_CONTO}\b[^.?!\n]{{0,40}}?\b(?:giust\w|torn\w{{1,3}}|corrett\w|quadr\w{{1,3}})\b", _I)
_RIFA = r"(?:sistem|corregg|aggiust|ripar|rimedi|risolv|fix)\w{0,10}"
_SISTEMA = re.compile(rf"\b{_RIFA}\b|\b(?:ri)?mett\w{{0,8}} (?:\w{{1,12}} ){{0,3}}?(?:a posto|apposto|giust\w|in ordine|in regola|la formula|come (?:si )?deve)\b|\bfa(?:llo|lla|mmelo|mmela|i|rlo|rla|r)? (?:in modo che )?(?:tornare|torni|quadrare|quadri)\b|\brif(?:allo|alla|ammelo|ammela|arlo|arla) (?:giust\w|bene|corrett\w)|\bcorrect (?:it|them|the|this|that)\b", _I)
# «non sistemarlo», «prima di correggerlo dimmelo», «l'ho già sistemato io», «il sistema di cassa», «come lo sistemo?»: la parola c'e', e non e' un ordine. «Non correggere altro» non c'entra
_NON_E_UN_ORDINE = re.compile(rf"\b(?:il|un|del|nel|dal|al|col|sul|con|di|quel|questo|nostro|vostro|mio|stesso) sistema\b|\bnon (?:\w{{1,8}} ){{0,3}}?a far\w{{0,3}} (?:tornare|quadrare)\b"
                              rf"|\b(?:non|senza|don'?t|do not|without) (?:(?:mi|me|te|lo|la|li|le|ci|si|devi|dovete|voglio|vorrei|che|tu|serve|importa|bisogna|stare|star|provare|a|ad|ancora|subito|pero|we|you|to|want|need) ){{0,5}}{_RIFA}\b(?! (?:\w{{1,8}} )?(?:altr\w|resto|nient\w|nulla|else|anything))"
                              rf"|\b(?:prima di|prima che|before) (?:\w{{1,5}} ){{0,2}}{_RIFA}\b|\b(?:conviene|come|how) (?:(?:lo|la|li|si|posso|devo|potrei|potremmo|puo|faccio|fare|a|ad|per|do|can|i|to|we) ){{0,4}}{_RIFA}\b"
                              rf"|\b(?:ho|hai|ha|abbiamo|avevo|avevi|aveva|gia|e|stat[oa]) (?:(?:gia|appena|anche|poi|stat[oa]) ){{0,2}}(?:sistemat|aggiustat|riparat|risolt|rimediat)\w\b", _I)
_MA_NON = re.compile(r"\b(?:non|senza) (?:(?:mi|me|lo|la|li|ci|devi|voglio|vorrei|che|tu) ){0,4}(?:tocc|cambi|modific|sistem|corregg|aggiust|scriv)\w{0,6}(?: (?:niente|nulla|il foglio|il file|ancora|per ora|qualcosa|da solo))|\b(?:lo|la|le|li) (?:sistemo|correggo|cambio|aggiusto|faccio|metto a posto) (?:poi )?(?:io|da me|da sol[oa])\b|\b(?:ci penso|decido|faccio) (?:poi )?(?:io|da me|da sol[oa])\b"
                     r"|\bsolo (?:dirmi|dimmi|sapere|capire)\b|\b(?:don'?t|do not) (?:touch|change|fix)\b|\bi'?ll (?:fix|do|correct)\b", _I)
# Quello che non torna e' gia' a posto, non gli interessa, e' una frase da scrivere, o e' un altro numero
_GIA_A_POSTO = re.compile(rf"\b(?:l'ho|l'abbiamo|l'ha|(?:ho|abbiamo|ha)(?= (?:gia |appena |poi )?\w{{6,12}} (?:il|la|i|le|tutt\w|quel\w{{0,2}}) ?(?:{_CONTO}|tutto))) (?:gia |appena |poi )?(?:sistemat|corrett|aggiustat|risolt|riparat|rimess|mess\w a posto)\w{{0,2}}\b|\blo so(?: gia| bene)? che\b|\bnon (?:mi |ci |ti )?(?:interessa|importa|preoccup\w+|serve (?:che|sistem))", _I)
_LASCIA = re.compile(r"\blascia(?:lo|la|li|mi|melo)? (?:\w{1,8} )?(?:cosi|stare|perdere|com'e|sbagliat\w)\b", _I)
_ANCORA = re.compile(r"\b(?:ancora|lo stesso|uguale|ma niente|ma non|(?:adesso|ora|pero) non|continua\w*|di nuovo|volte)\b", _I)
_DA_SCRIVERE = re.compile(r"\b(?:aggiung|mett|scriv|segn|inser|annot|nota)\w{0,8} [^.?!\n:]{0,60}:[^.?!\n]*|\b(?:scriv|mand|prepar|fa)\w{0,8} (?:\w{1,12} ){0,3}?(?:mail|email|messaggi\w|letter\w|whatsapp)\b[^.?!\n]*|\b(?:l'altra volta|la volta scorsa|l'ultima volta|una volta)\b[^.?!\n]*", _I)
_ALTRO_NUMERO = re.compile(r"\bcont[oi] corrent[ei]\b|\b(?:il )?(?:numer[oi]|risultat[oi]) (?:di|del|della|dell'|dello|delle|dei) ?(?:telefon|cellular|fattur|civic|ordin|pratic|partit|gar|protocoll|test|esam|cas|conto)\w*", _I)
_ALTRA_COSA = re.compile(r"\b(?:nome|nomi|cognome|indirizz\w|telefon\w+|cellulare|titol\w|dat[ae]|iban|mail|email|civico|targa|codic\w|partita)\b", _I)
_DI_CONTI = re.compile(rf"\b{_CONTO}\b|\b(?:quadr|torn)\w{{1,3}}\b", _I)
_IN_ALTRE_PAROLE = re.compile(rf"\b(?:c'e|trovo|vedo|ho|mi (?:trovo|da|viene|esce|risulta|resta)|ballano|ballan) (?:\w{{1,8}} ){{0,2}}?(?:una |la )?(?:differenza|scarto|ammanco) (?:di (?:circa |quasi )?(?:€ ?)?\d|di (?:poch|qualche)|nei? cont|nel (?:fogli|total)|sul total|in cassa|fra (?:il )?total|tra (?:il )?total)[^.!\n]{{0,60}}\b(?:da dove|perche|come mai|non (?:capisco|trovo|so|torna)|dove (?:sta|nasce|sbaglio))\b|\bnon mi trovo (?:\w{{1,8}} ){{0,2}}?(?:col|con (?:il|la|i|le)|nel|nei) {_CONTO}\b|\bnon (?:\w{{1,8}} ){{0,3}}?a far\w{{0,3}} (?:tornare|quadrare)\b|\b(?:qualcosa|cosa) (?:che )?non (?:mi )?(?:quadra|torna|va)\b[^.?!\n]{{0,40}}?\b(?:excel|foglio|tabella|{_CONTO})\b|\bmanca qualcosa [^.?!\n]{{0,20}}?\b{_CONTO}\b"
                              rf"|\b(?:total\w|somma|conto|risultato) (?:\w{{1,12}} ){{0,3}}?divers\w (?:da|dal|dalla|rispetto|di)\b|\b(?:excel|foglio) (?:mi )?(?:somma|conta|calcola) male\b|\bho sbagliat\w (?:\w{{1,10}} ){{0,3}}?{_CONTO}\b|\bc'e (?:un |uno |qualche )?(?:errore|sbaglio) (?:\w{{1,10}} ){{0,3}}?(?:excel|foglio|{_CONTO})\b"
                              rf"|\bperche (?:\w{{1,8}} ){{0,3}}?(?:viene|vengono|da|dice|segna|esce) (?:€ ?)?[\d.,]{{1,14}} (?:euro )?(?:e non|invece|anziche|mentre)\b|#(?:valore|rif|nome|n/d|num|value|ref|name)\b"
                              rf"|\b{_CONTO}\b[^.?!\n]{{0,40}}?\b(?:(?:mi )?da|segna|mostra|esce|fa|viene|e) (?:un |sempre )?(?:errore|zero|0)\b(?![.,]\d)|\b(?:esce|da|compare|c'e) (?:un )?errore (?:\w{{1,8}} ){{0,2}}?{_CONTO}\b|\b{_CONTO}\b[^.?!\n]{{0,40}}?\bnon (?:mi )?(?:viene|vengono)(?= ?(?:$|[.,;:?!]))|\b{_CONTO}\b[^.?!\n]{{0,40}}?\bnon tien\w{{1,4}} conto\b", _I)


def _piano(t) -> str:
    return re.sub(r"(?<=[aeiou])'(?=[\s.,;:?!]|$)", "", " ".join(liscio(str(t or "")[:8000]).replace("’", "'").split()))   # «e' sbagliato», scritto senza accenti


def _non_torna(t: str) -> bool:
    """«Il nome nella tabella è sbagliato» non e' un conto."""
    if _IN_ALTRE_PAROLE.search(t):
        return True
    for m in _NON_TORNA.finditer(t):
        a = max(t.rfind(x, 0, m.start()) for x in ".?!\n") + 1
        if not _ALTRA_COSA.search(t, a, m.end()) or _DI_CONTI.search(t, a, m.end()):
            return True
    return False


def chiede(chiesto) -> bool:
    """Dice che un conto del foglio non torna, o vuole che si trovi l'errore. «Non mi tornava, ma l'ho già sistemato», «lascialo così» no."""
    t = _ALTRO_NUMERO.sub(" codice ", _DA_SCRIVERE.sub(" ", _piano(chiesto)))
    if (m := _LASCIA.search(t)) and not re.search(r"\b(?:resto|altr\w)\b", t[max(0, m.start() - 40):m.start()]):
        return False
    if (m := _GIA_A_POSTO.search(t)) and not _ANCORA.search(t, m.end()) and not (m[0][0] not in "ln" and _non_torna(re.sub(r"^[^,.;:!?]{0,200}", "", t[m.end():]))):
        return False
    return bool(_non_torna(t) or _E_GIUSTO.search(t) or _CERCA.search(t) and _DI_UN_FOGLIO.search(t))


def vuole_sistemato(chiesto) -> bool:
    """«Sistemalo». «Dimmi solo che cosa non va», «non cambiare niente», «non sistemarlo», «prima di correggerlo dimmelo» no."""
    t = _piano(chiesto)
    return bool(_SISTEMA.search(_NON_E_UN_ORDINE.sub(" ", t))) and not _MA_NON.search(t)


def quale(chiesto, testi: dict) -> str:
    """Il foglio di cui parla: l'unico letto, o quello che nomina lui."""
    fogli = [d for d in testi if str(d).lower().endswith(foglio.TIPI)]
    if len(fogli) < 2:
        return fogli[0] if fogli else ""
    t = set(re.findall(r"\w{3,}", _piano(chiesto)))
    detti = [d for d in fogli if (suoi := {p for p in re.findall(r"\w{3,}", _piano(re.split(r"[\\/]", d)[-1].rpartition(".")[0])) if not p.isdigit()}) and suoi <= t]
    return detti[0] if len(detti) == 1 else ""


_IMPORTO = re.compile(r"(?<![\w.,/:-])(?:€ ?)?(\d{1,3}(?:[.' ]\d{3}){1,3}(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,2})?)(?![\w/:]|[.,]\d)")
_DEVE_VENIRE = re.compile(r"\b(?:dovre\w{0,5}|dev(?:e|ono) (?:\w{1,10} )?(?:venire|fare|essere|dare|uscire|risultare|tornare|segnare)|aspett\w{1,4}|giust\w|calcolatrice|a mano (?:mi |ci )?(?:viene|vengono|fa|esce|risulta|da|sono)|(?:secondo|a|per) (?:me|lei|lui|loro|noi)\b|(?:banca|ragionier\w|commercialista|contabile|estratto conto|scontrini)|should|expect\w{0,3}|supposed)\b[^.?!]{0,50}$")
_VIENE = re.compile(r"\b(?:vien[ei]|vengono|risulta\w{0,2}|fa(?:nno)?|fare|esce|escono)\b[^.?!]{0,30}$")
_E_STORTO = re.compile(r" ?(?:euro|€)?,? ?(?:e |ma |pero )?(?:(?:e|mi sembra|non e) )?(?:sbagliat\w|stran\w|possibil\w|impossibil\w|troppo|poc\w|tant\w)")
_DI_UNA_RIGA = re.compile(r"\b(?:rig[ah]e?|voc[ei]|fattur[ae]|casell[ae]|cell[ae]|prezz[oi]|quot[ae]|pag(?:are|ato|a|o)|aggiunt\w|scritt\w|mess\w|inserit\w|tolt\w|di [A-Za-z]{3,}) [^.;:?!]{0,40}$")
_E_QUELLO = re.compile(r" ?(?:euro|€)?,? ?(?:(?:e'?|era|sarebbe) (?:il |la |quell[oa] )?(?:\w{1,10} )?giust\w|con la calcolatrice|a mano\b|is (?:right|correct))")
_AL_POSTO = re.compile(r"\b(?:invece (?:di|che)|anziche|al posto di|e non|instead of|not)(?: i| gli| euro)? ?€? ?$")
_MI_DICE = re.compile(r"\b(?:total\w|somm[ae]|excel|foglio|mi|li|qui|c'e) (?:\w{1,10} )?(?:dice|da|segna|mostra|scritto|says|shows) (?:\w{1,8} )?€? ?$")


def attesi(chiesto) -> list[float]:
    """Quanto deve venire, se l'ha detto: «a lei vengono 10.514,40 euro», «dovrebbe fare 2.910,95», «mi dà 2.228 invece di 2.910,95», «mi viene 2.228 e non 2.910,95». «La riga del gas deve essere 45» no."""
    t, sicuri, al_posto, forse = _piano(chiesto), [], [], []
    for m in list(_IMPORTO.finditer(t))[:30]:
        prima, poi = t[max(0, m.start() - 75):m.start()], t[m.end():m.end() + 40]
        if (n := _numero(m[1])) is None or n < 1 or _MI_DICE.search(prima) or re.fullmatch(r"(?:19|20)\d\d", m[1]) and not re.match(r" ?(?:€|euro)", poi) and not re.search(r"(?:fare|essere|venire|fa|viene|vengono|dare|e non|invece (?:di|che)|anziche) $", prima):
            continue
        suo = re.split(r"[,;:]\s", re.split(r"\b(?:ma|mentre|pero|invece)\b", prima)[-1])[-1]   # quello che si dice di questo numero, non di quello prima
        if _AL_POSTO.search(prima):
            al_posto.append(n)
        elif _DI_UNA_RIGA.search(suo) and not re.search(r"\b(?:total\w|somm[ae])\b", suo):
            continue
        elif _DEVE_VENIRE.search(suo) or _E_QUELLO.match(poi):
            sicuri.append(n)
        elif _VIENE.search(suo) and not _E_STORTO.match(poi):
            forse.append(n)
    return list(dict.fromkeys(sicuri or al_posto or forse))


# ---------------------------------------------------------------- numeri scritti come testo

def _numero(t, col_punto: bool = False) -> float | None:
    """«238.50», «1.250,00 €», « 48 », «'12», «12,50-»: quanto fa. None = non e' un numero solo, o non si sa quale («1,250»; «1.250» dove gli altri hanno il punto dei decimali)."""
    t = re.sub(r"[\s\u00a0\u202f]+", " ", str(t or "")[:60]).replace("−", "-").strip(" '’`")
    t = re.sub(r"(?i)^(?:€|eur\b|euro\b)\s?|\s?(?:€|eur|euro)$", "", t).strip()
    if t[:1] + t[-1:] == "()":   # «(20,00)»: per chi tiene i conti e' un meno, per gli altri uno da non contare
        return None
    meno = t[:1] == "-" or t[-1:] == "-"
    t = re.sub(r"(?i)^(?:€|eur\b|euro\b)\s?", "", t.strip("- "))
    if re.fullmatch(r"[1-9]\d{0,2}(?:[ .'’]\d{3}){1,3},\d{1,2}", t):
        t = re.sub(r"[ .'’]", "", t).replace(",", ".")
    elif re.fullmatch(r"[1-9]\d{0,2}(?:[ ,'’]\d{3}){1,3}\.\d{1,2}", t):
        t = re.sub(r"[ ,'’]", "", t)
    elif re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3}){1,3}", t) and (not col_punto or t.count(".") > 1):
        t = t.replace(".", "")
    elif re.fullmatch(r"(?:0|[1-9]\d{0,8})(?:[.,]\d{1,2})?", t):
        t = t.replace(",", ".")
    else:
        return None
    return -float(t) if meno else float(t)


def _euro(v) -> str:
    return f"{v:,.2f}".translate(str.maketrans(",.", ".,")) if type(v) in (int, float) else str(v)


def _per_la_casella(v: float) -> str | float:
    """Come si scrive in «valore»: «-12,50» pc_foglio lo leggerebbe come «togli 12,50»."""
    return v if v < 0 else f"{v:.2f}".replace(".", ",")


def _in_italiano(formula: str) -> str:
    return "=" + re.sub(r"(?i)\bSUBTOTAL\(", "SUBTOTALE(", re.sub(r"(?i)\bSUM\(", "SOMMA(", formula)).replace(",", ";")


# ---------------------------------------------------------------- il foglio, com'e' fatto

_SOMMA = re.compile(r"\b(?P<che>SUM|SUBTOTAL)\(\s{0,3}(?:(?P<k>9|109)\s{0,3},)?(?P<dentro>[^()]{2,300})\)", _I)
_A_PIU = re.compile(r"\+?(?:\$?[A-Z]{1,3}\$?\d{1,7}\+){1,300}\$?[A-Z]{1,3}\$?\d{1,7}", _I)
_TOTALE = re.compile(r"(?i)^\W{0,3}(?:tot\b|total\w{0,3}\b|somm[ae]\b|sum\b|grand total|complessiv\w)")
_A_META = re.compile(r"\b(?:parzial\w|trimestr\w{1,2}|semestr\w{1,2}|quadrimestr\w{1,2}|bimestr\w{1,2}|settiman\w{1,2}|fino a\w{0,2}|esclus\w|senza|prim[io]|ultim[io]|solo|accont[oi]|a oggi|al \d{1,2}|imponibile|netto)\b")
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_TOTALE_E_BASTA = re.compile(r"tot(?:\.|ale)?(?: (?:generale|complessivo|finale|spese|euro|anno|annuo|in euro|(?:19|20)\d\d)){0,3}")
_NON_E_UN_DATO = re.compile(r"^\W{0,3}(?:iva|i\.v\.a|imponibile|scont[oi]|accont[oi]|sald[oi]|budget|previst\w|differenz\w|media|rest[oa]|residu\w|da pagare|ritenuta|bollo|arrotond\w{1,8}|riport[oi]|anno precedente|di cui|nota|note|subtotal\w|total\w|fond[oi]|(?:in )?cassa|giacenza|anticip[oi]|caparr[ae]|trattenut[ae]|\w{3,12} inizial[ei])\b")
_RENDE = re.compile(r"\b(?:stornat\w|storn[oi]|rimbors\w{1,4}|res[oi]|scont\w{1,2}|accredit\w{1,2}|restitu\w{1,5}|nota di credito|accont\w{1,2}|detra\w{1,5}|refund|credit|abbuon\w|recuper\w)\b")
_ESCE = re.compile(r"\b(?:pagat\w|pagament\w|uscit\w|spes[ae]|preliev\w|prelevat\w|addebit\w|trattenut\w|ritenut\w|versat\w|versament\w|bonific\w|giroconto)\b")   # in una cassa il meno e' suo
_QUANTE = re.compile(r"\b(?:quantita|q\.? ?ta|qta|q|pezzi|pz|n|nr|num|numero|ore|giorni|notti|persone|copie|kg|km|colli|litri|mq|ml|presenze)\b")
_DI_SOLDI = re.compile(r"\b(?:euro|import\w|spes[ae]|cost[oi]|totale|incass\w{1,2}|entrat[ae]|uscit[ae]|pagat\w|amount|dare|avere|ricav\w|fatturat\w)\b|€")


_COME_IN_EXCEL = {"#VALUE!": "#VALORE!", "#REF!": "#RIF!", "#NAME?": "#NOME?", "#N/A": "#N/D", "#NULL!": "#NULLO!"}


def _casa(r: int, c: int) -> str:
    return f"{conti.lettera(c)}{r}"


def _di_fila(righe) -> str:
    """«7», «29-32», «5, 9 e 12-14»."""
    pezzi = []
    for r in sorted(righe):
        if pezzi and r == pezzi[-1][1] + 1:
            pezzi[-1][1] = r
        else:
            pezzi.append([r, r])
    detti = [str(a) if a == b else f"{a}-{b}" for a, b in pezzi]
    return detti[0] if len(detti) == 1 else ", ".join(detti[:-1]) + " e " + detti[-1]


class _Aperto:
    """Il file aperto, con tutti i conti rifatti adesso (quelli salvati possono essere vecchi)."""

    def __init__(self, dati: bytes):
        self.L = foglio._Libro(dati)
        if any(len(f.celle) > RIGHE for f in self.L.fogli):
            raise foglio.Errore("troppo lungo")
        self.conti = foglio._Conti(self.L)
        self.conti.riempi()
        self.formule = self.conti.formule()
        self.conti.scadenza = time.monotonic() + 3
        self.amb = foglio._Ambiente(self.L, scadenza=self.conti.scadenza, da_fare=set(self.formule))
        self.veri = self.conti.rifai(self.amb, self.formule, set(self.formule), lambda _d: True)

    def val(self, f, r: int, c: int):
        v = self.veri.get((f.chiave, r, c), foglio._IGNOTO)
        return f.valore(r, c) if v is foglio._IGNOTO else v

    def num(self, f, r: int, c: int) -> float | None:
        v = self.val(f, r, c)
        return v if type(v) in (int, float) else None

    def testo(self, f, r: int, c: int) -> str:
        """Il testo battuto a mano in una casella. "" = e' altro."""
        k = f.celle.get(r, {}).get(c)
        v = f.leggi_valore(k) if k and k[3] is None and k[1] in ("s", "str", "inlineStr") else None
        return v if isinstance(v, str) else ""

    def nome_riga(self, f, r: int, c: int) -> str:
        """Le parole davanti a una casella: «TOTALE»."""
        return next((" ".join(f.si_legge(r, q).split()) for q in sorted(f.celle.get(r, ()), reverse=True) if q < c and self.testo(f, r, q).strip()), "")

    def somme(self) -> list[dict]:
        """Le formule che sommano una colonna: dove stanno, quale colonna, quali righe."""
        fuori = []
        for (q, r, c), formula in self.formule.items():
            if type(formula) is not str or len(formula) > 1500 or re.search(r"/\s?2\b", formula):   # SOMMA(tutto)/2: i subtotali contati due volte apposta
                continue
            mm = list(_SOMMA.finditer(formula))
            a_piu = not mm and bool(_A_PIU.fullmatch(formula.replace(" ", "")))
            if not a_piu and len(mm) != 1:
                continue
            dentro = formula if a_piu else f"SUM({mm[0]['dentro']})"
            zone = self.conti.zone(self.amb, (q, r, c), dentro)
            if not zone or any(len(z) != 5 or z[0] != zone[0][0] or z[1] != z[3] or z[1] != zone[0][1] for z in zone) or zone[0][0] not in self.L.per_nome:
                continue
            g = self.L.per_nome[zone[0][0]]
            righe = {x for _f, _c1, r1, _c2, r2 in zone for x in (range(r1, r2 + 1) if r2 - r1 < 50_000 else [y for y in g.celle if r1 <= y <= r2])}
            if len(righe) < 2:
                continue
            rif = conti.riferimenti(dentro)
            fuori.append({"f": self.L.per_nome[q], "r": r, "c": c, "g": g, "col": zone[0][1], "righe": righe, "formula": formula, "m": mm[0] if mm else None, "che": (mm[0]["che"].upper() if mm else ""), "k": mm[0]["k"] if mm else None,
                          "zone": [(z[2], z[4]) for z in zone], "rif": rif[0] if rif and "[" not in dentro and len(rif) == len(zone) else None})
        return fuori


_DI_TUTTO = re.compile(r"(?:tot|total\w{0,3}|somm[ae]|sum|grand|general\w|complessiv\w|final\w|(?:19|20)\d\d|ann[ou]\w?|mese|mensil\w|euro|eur|in|di|del|dei|delle|della|la|le|il|i|per|tutt\w|import\w|spes[ae]|cost[oi]|fattur[ae]|quot[ae]|moviment\w|acquist\w|ordin[ei]|or[ae]|pezzi|punti|quantita|iva|inclusa|compresa)")


def _di_che_cosa(nome: str, t, f, col: int) -> bool:
    """«Totale spese» e' di tutto; «Totale pagato», «Totale Q1», «Totale soci» solo se lo dicono anche il foglio o le colonne."""
    intorno = _piano(f"{f.nome} {t.foglio.nome} {t.nomi.get(t.c1) or ''} {t.nomi.get(col) or ''}")
    return all(_DI_TUTTO.fullmatch(p) or p in _MESI or len(p) > 3 and p[:-1] in intorno for p in re.findall(r"\w+", _piano(nome)))


def _mese_di(A: _Aperto, t, r: int) -> int:
    for c in range(t.c1, t.c2 + 1):
        k = t.foglio.celle.get(r, {}).get(c)
        if k and foglio._specie(t.foglio, k) == "data" and type(v := t.foglio.leggi_valore(k)) in (int, float):
            return conti.in_data(int(v), A.L.dal_1904).month
    return 0


def _e_di_meno_apposta(A: _Aperto, t, nome: str, dentro: list[int], fuori: list[int]) -> bool:
    """«Totale gennaio», «Totale primo trimestre», «Totale bar»: quelle righe non le conta perche' non c'entrano."""
    piana = _piano(nome)
    if _A_META.search(piana) or any(_NON_E_UN_DATO.match(_piano(next((t.foglio.si_legge(r, c) for c in range(t.c1, t.c2 + 1) if A.testo(t.foglio, r, c).strip()), ""))) for r in fuori):
        return True
    if mese := next((i for i, m in enumerate(_MESI, 1) if re.search(rf"\b{m}\b", piana)), 0):
        return any(_mese_di(A, t, r) != mese for r in fuori)
    parole = {p for p in re.findall(r"\w{3,}", piana) if not _TOTALE.match(p)}
    righe = {r: set(re.findall(r"\w{3,}", _piano(t.in_parole(r)))) for r in (*dentro[:200], *fuori)}
    return any(all(p in righe[r] for r in dentro[:200]) and not any(p in righe[r] for r in fuori) for p in parole)


def _formula_nuova(s: dict, pezzi: list[tuple[int, int]], che: str = "") -> str:
    """La stessa formula con le righe giuste; tutto il resto («*1,22», il foglio davanti) resta com'era."""
    q, lettera = s["rif"], conti.lettera(s["col"])
    dentro = ",".join(f"{q.dove}{q.fc1}{lettera}{q.fr1}{a}" + (f":{q.fc1}{lettera}{q.fr1}{b}" if b > a else "") for a, b in pezzi)
    davanti = che or ("SUM(" if not s["m"] else f"{s['che']}({s['k']}," if s["k"] else f"{s['che']}(")
    return f"{davanti}{dentro})" if not s["m"] else s["formula"][:s["m"].start()] + davanti + dentro + ")" + s["formula"][s["m"].end():]


def _guasti_della_somma(A: _Aperto, s: dict, tutte: list[dict], deve: list[float]) -> list[dict]:
    """Che cosa non va in una somma: le righe che conta, e quelle che non conta."""
    f, g, col, r, c = s["f"], s["g"], s["col"], s["r"], s["c"]
    t = next((t for t in g.tabelle if t.c1 <= col <= t.c2 and any(x in s["righe"] for x in t.dati)), None)
    li = f is g and c == col
    if not t and not g.nascosto and li:
        return _manca_un_parziale(A, s)
    if not t or g.nascosto or f is g and r in t.dati:   # un progressivo riga per riga: ognuna si ferma dove deve
        return []
    suo = next(((a, b) for a, b, tot in t.gruppi if li and r == tot), None)
    D = [x for x in t.dati if (not suo or suo[0] <= x <= suo[1]) and (A.num(g, x, col) is not None or _numero(A.testo(g, x, col)) is not None)]
    dentro = [x for x in D if x in s["righe"]]
    if len(dentro) < 2 or not s["rif"] and not any(x == r and li for x in s["righe"]):
        return []
    fuori, dove, nome = [x for x in D if x not in s["righe"]], f"{_casa(r, c)}" + (f" del foglio «{f.nome}»" if f is not g else ""), A.nome_riga(f, r, c)
    guasti, com_e = [], f"La formula {'del totale' if not nome or _TOTALE_E_BASTA.fullmatch(_piano(nome).strip(' :')) else f'di «{nome[:50]}»'}, in {dove}, "
    doppi, strani = [], []
    for x in sorted(x for x in s["righe"] if x in t.totali and not (li and x == r) and A.num(g, x, col)):
        k = g.celle[x][col][3]
        if type(k) is str and "SUBTOTAL(" in k.upper() and s["che"] == "SUBTOTAL":
            continue
        sopra = [y for y in t.dati if max([q for q in t.totali if q < x], default=0) < y < x]
        somma = sum(A.num(g, y, col) or 0 for y in sopra)
        (doppi if len([y for y in sopra if y in s["righe"]]) > 1 and abs(somma - A.num(g, x, col)) < 0.005 else strani).append(x)
    titolo = [x for x in s["righe"] if x <= t.cima and A.num(g, x, col) is not None] if t.testa else []
    se_stessa = li and r in s["righe"]
    if strani or suo is None and t.gruppi and fuori and doppi:
        return []
    if fuori:
        altre = any(o is not s and o["g"] is g and o["col"] == col and not (o["f"] is g and o["r"] in t.dati) and not (o["righe"] & set(dentro)) and o["righe"] & set(fuori) for o in tutte)
        if altre or _e_di_meno_apposta(A, t, nome, dentro, fuori) or not (_TOTALE.match(nome) or li and r in t.totali):
            fuori = []
    di_tutto = _di_che_cosa(nome, t, f, col)
    in_mezzo = [x for x in fuori if dentro[0] < x < dentro[-1]]
    if not (fuori or doppi or titolo or se_stessa) or not s["rif"]:
        return []
    pezzi, buone = [], sorted({*dentro, *fuori})
    for x in buone:
        if pezzi and not any(pezzi[-1][1] < y < x for y in doppi):
            pezzi[-1][1] = x
        else:
            pezzi.append([x, x])
    if not doppi:   # le righe vuote gia' pronte che contava continua a contarle
        prima, ultima = min(a for a, _b in s["zone"]), max(b for _a, b in s["zone"])
        pezzi[0][0] = prima if t.cima < prima < pezzi[0][0] and not titolo else pezzi[0][0]
        pezzi[-1][1] = ultima if pezzi[-1][1] < ultima < (r if li else min([x for x in t.totali if x > buone[-1]], default=ultima + 1)) and ultima - pezzi[-1][1] < 2000 else pezzi[-1][1]
    nuova = _formula_nuova(s, [tuple(p) for p in pezzi])
    vecchia = _in_italiano(s["formula"])[:160]
    perche = []
    if fuori:
        quanto = sum(A.num(g, x, col) if A.num(g, x, col) is not None else _numero(A.testo(g, x, col)) for x in fuori)
        quali = f"{'la riga' if len(fuori) == 1 else 'le righe'} {_di_fila(fuori)}"
        ferma = f"si ferma‹va› alla riga {max(dentro)}" if fuori[0] > dentro[-1] else f"comincia‹va› dalla riga {min(dentro)}" if fuori[-1] < dentro[0] else "salta‹va› delle righe"
        perche.append(("fuori", f"{ferma} e lascia‹va› fuori {quali} ({_euro(quanto)}{' in tutto' if len(fuori) > 1 else ''})"))
    if doppi:
        perche.append(("doppio", f"conta‹va› due volte le stesse righe: dentro alla somma {'c’è' if len(doppi) == 1 else 'ci sono'} anche {'il totale parziale della riga' if len(doppi) == 1 else 'i totali parziali delle righe'} {_di_fila(doppi)} ({_euro(sum(A.num(g, x, col) for x in doppi))})"))
    if titolo:
        perche.append(("titolo", f"conta‹va› anche il titolo della colonna, in {_casa(titolo[0], col)} ({g.si_legge(titolo[0], col)}), come se fosse un importo"))
    if se_stessa:
        perche.append(("se stessa", "comprende‹va› anche la sua stessa casella: gira in tondo, e Excel non la calcola"))
    for i, (che, frase) in enumerate(perche):
        guasti.append({"che": che, "s": s, "posti": [_casa(r, c)], "righe": fuori if che == "fuori" else doppi, "frase": com_e + frase, "vecchia": vecchia, "nuova": nuova if not i else "", "sicuro": che != "fuori" or not in_mezzo and di_tutto})
    return guasti


def _manca_un_parziale(A: _Aperto, s: dict) -> list[dict]:
    """Il totale dell'anno somma i totali dei mesi, e l'ultimo mese non c'e'."""
    g, col, r, c = s["g"], s["col"], s["r"], s["c"]
    t = next((t for t in g.tabelle if t.c1 <= col <= t.c2 and s["righe"] <= {tot for _a, _b, tot in t.gruppi}), None)
    mancano = [tot for _a, _b, tot in t.gruppi if max(s["righe"]) < tot < r and A.num(g, tot, col)] if t and s["rif"] and max(s["righe"]) < r else []
    if not mancano or _A_META.search(_piano(A.nome_riga(g, r, c))) or not all(_TOTALE.match(A.nome_riga(g, x, c)) for x in (r, *mancano)):
        return []
    dove, aggiunte = _casa(r, c), [f"{s['rif'].fc1}{conti.lettera(col)}{s['rif'].fr1}{x}" for x in mancano]
    nuova = s["formula"] + "".join("+" + q for q in aggiunte) if not s["m"] else s["formula"][:s["m"].end() - 1] + "".join("," + q for q in aggiunte) + s["formula"][s["m"].end() - 1:]
    return [{"che": "fuori", "s": s, "posti": [dove], "righe": mancano, "vecchia": _in_italiano(s["formula"])[:160], "nuova": nuova, "sicuro": True,
             "frase": f"La formula del totale, in {dove}, somma i totali parziali ma lascia‹va› fuori {'quello della riga' if len(mancano) == 1 else 'quelli delle righe'} {_di_fila(mancano)} ({_euro(sum(A.num(g, x, col) for x in mancano))})"}]


def _guasti_delle_righe(A: _Aperto, s: dict) -> list[dict]:
    """Che cosa non va nelle caselle che la somma guarda, o dovrebbe guardare."""
    g, col = s["g"], s["col"]
    t = next((t for t in g.tabelle if t.c1 <= col <= t.c2 and any(x in s["righe"] for x in t.dati)), None)
    righe = [x for x in (t.dati if t else sorted(x for x in s["righe"] if x in g.celle)) if not (g is s["f"] and x == s["r"])]
    if t and t.gruppi and s["f"] is g and (suo := next(((a, b) for a, b, tot in t.gruppi if s["r"] == tot), None)):
        righe = [x for x in righe if suo[0] <= x <= suo[1]]
    chi = lambda x: f"riga {x}" + (f", {d}" if t and (d := next((" ".join(p.split())[:50] for q in sorted(range(t.c1, t.c2 + 1), key=lambda q: -len(A.testo(g, x, q))) if q != col and (p := A.testo(g, x, q)).strip()), "")) else "")  # noqa: E731
    scritti = {x: A.testo(g, x, col) for x in righe if A.testo(g, x, col).strip()}
    col_punto = any(re.search(r"\d\.\d{1,2}\D*$", v) for v in scritti.values())
    numeri = {x: v for x in righe if (v := A.num(g, x, col)) is not None}
    alto = max(map(abs, numeri.values()), default=0)
    fuori_scala = lambda v, n: bool(re.fullmatch(r"\D*[1-9]\d{0,2}\.\d{3}\D*", v)) and 0 < alto * 20 < abs(n) and abs(n) / 1000 <= alto * 20   # «1.250» chili, e gli altri sono 0,9 e 1,1  # noqa: E731
    testi = {x: n for x, v in scritti.items() if (n := _numero(v, col_punto)) and not fuori_scala(v, n)}   # uno zero scritto come testo non cambia la somma
    guasti, di = [], f" del foglio «{g.nome}»" if g is not s["f"] else ""
    if testi and len(testi) + len(numeri) > 1:
        detti = [f"{_casa(x, col)}{di} ({chi(x)}){' c’è scritto' if len(testi) == 1 else ''} «{scritti[x].strip()}»" for x in testi]
        guasti.append({"che": "testo", "s": s, "posti": [_casa(x, col) for x in testi], "righe": list(testi), "valori": testi, "scritti": [scritti[x].strip() for x in testi], "parole": [chi(x).partition(", ")[2] for x in testi],
                       "frase": f"In {detti[0]} come testo e non come numero: la somma lo salta‹va›" if len(testi) == 1 else f"In {len(testi)} caselle l'importo ‹è› scritto come testo e non come numero, e la somma le salta‹va›: {'; '.join(detti[:6])}{f'; e altre {len(detti) - 6}' if len(detti) > 6 else ''}", "sicuro": True})
    strambi = {x: v for x, v in scritti.items() if x not in testi and re.search(r"[1-9]", v) and len(v) < 40 and len(numeri) > 1}
    for x, v in list(strambi.items())[:5]:
        if m := re.fullmatch(r"([1-9]\d{0,2})[.,](\d{3})", v.strip(" \u00a0€'")):   # «1,250»: milleduecentocinquanta, o uno e venticinque?
            due = [float(m[1] + m[2]), float(f"{m[1]}.{m[2]}")]
            guasti.append({"che": "testo", "s": s, "posti": [_casa(x, col)], "righe": [x], "scritti": [v.strip()], "parole": [chi(x).partition(", ")[2]], "due": [{x: n} for n in due], "sicuro": False,
                           "frase": f"In {_casa(x, col)}{di} ({chi(x)}) c’è scritto «{v.strip()}» come testo e non come numero, e la somma lo salta‹va›: non si capisce se sono {_euro(due[0])} o {_euro(due[1])}"})
            continue
        guasti.append({"che": "parole", "s": s, "posti": [_casa(x, col)], "righe": [x], "scritti": [v.strip()], "frase": f"In {_casa(x, col)}{di} ({chi(x)}) c'è scritto «{v.strip()}», che non è un numero: la somma non lo conta", "sicuro": False})
    if not t:
        return guasti
    nascoste = {x: n for x, n in A.amb.nascoste(g.chiave).items() if numeri.get(x) and x in s["righe"]}
    saltate = [x for x, n in nascoste.items() if s["che"] == "SUBTOTAL" and (n == 2 or s["k"] == "109")]
    if nascoste and len(nascoste) < len(numeri):
        quanto, quali = _euro(sum(numeri[x] for x in nascoste)), f"{'La riga' if len(nascoste) == 1 else 'Le righe'} {_di_fila(nascoste)}{di} {'è nascosta' if len(nascoste) == 1 else 'sono nascoste'}{' da un filtro' if 2 in nascoste.values() else ''}"
        if len(saltate) == len(nascoste):
            guasti.append({"che": "nascoste", "s": s, "posti": [], "righe": list(nascoste), "frase": f"{quali}, e il totale conta solo quelle che si vedono: restano fuori {quanto}", "sicuro": False, "vale": -sum(numeri[x] for x in nascoste)})
        elif not saltate:
            guasti.append({"che": "nascoste", "s": s, "posti": [], "righe": list(nascoste), "frase": f"{quali}, ma il totale le conta lo stesso: valgono {quanto}", "sicuro": False, "vale": sum(numeri[x] for x in nascoste), "visibili": s["rif"] is not None and s["che"] == "SUM"})
    viste, doppie = {}, []
    for x in righe:
        pezzi = tuple(" ".join(g.si_legge(x, q).split()).lower() for q in range(t.c1, t.c2 + 1))
        if numeri.get(x) and sum(1 for p in pezzi if p) >= 3:
            if pezzi in viste:
                doppie.append((viste[pezzi], x))
            viste[pezzi] = x
    if doppie and len(doppie) * 4 <= len(righe):
        quali = "; ".join(f"{a} e {b} ({t.in_parole(b)[:110]})" for a, b in doppie[:4])
        guasti.append({"che": "doppie", "s": s, "posti": [], "righe": [b for _a, b in doppie], "frase": f"Queste righe{di} sono identiche: {quali}. Può essere la stessa cosa segnata due volte: contata una volta sola sono {_euro(sum(numeri[b] for _a, b in doppie))} in meno", "sicuro": False, "vale": sum(numeri[b] for _a, b in doppie)})
    meno = [x for x, v in numeri.items() if v < 0 and g.celle[x][col][3] is None]
    if len(numeri) > 4 and 0 < len(meno) <= max(1, len(numeri) // 10) and not any(_RENDE.search(n := _piano(t.in_parole(x))) or _ESCE.search(n) for x in meno):
        for x in meno:
            guasti.append({"che": "segno", "s": s, "posti": [_casa(x, col)], "righe": [x], "valori": {x: -numeri[x]}, "frase": f"In {_casa(x, col)}{di} ({chi(x)}) c'è {_euro(numeri[x])}, col segno meno, e tutti gli altri sono positivi: viene tolto invece che sommato", "sicuro": False, "vale": 2 * numeri[x]})
    specie = {x: foglio._specie(g, g.celle[x][col]) for x in numeri}
    for x in [x for x, q in specie.items() if q == "data"][:3] if sum(1 for q in specie.values() if q == "data") * 4 < len(numeri) else []:
        guasti.append({"che": "data", "s": s, "posti": [_casa(x, col)], "righe": [x], "frase": f"In {_casa(x, col)}{di} ({chi(x)}) Excel ha preso l'importo per una data ({g.si_legge(x, col)}), e nella somma {'vale' if x in s['righe'] else 'varrebbe'} {_euro(numeri[x])}", "sicuro": False})
    return guasti + _altra_formula(A, s, t, numeri, di)


def _altra_formula(A: _Aperto, s: dict, t, numeri: dict, di: str) -> list[dict]:
    """In tutte le righe «quantita' per prezzo», e in una un numero battuto a mano, o un'altra formula."""
    g, col = s["g"], s["col"]
    forme = {x: conti.sposta(k[3], giu=1000 - x) for x in numeri if type((k := g.celle[x][col])[3]) is str and not _SOMMA.search(k[3])}
    if len(forme) < 3:
        return []
    di_tutte = max(set(forme.values()), key=list(forme.values()).count)
    if sum(1 for v in forme.values() if v == di_tutte) < max(3, 0.7 * len(numeri)):
        return []
    fuori = []
    for x in [x for x in numeri if forme.get(x) != di_tutte][:3]:
        giusta = conti.sposta(di_tutte, giu=x - 1000)
        v = A.conti.una(A.amb, (g.chiave, x, col), giusta, lambda _d: True)
        if type(v) in (int, float) and abs(v - numeri[x]) > 0.005:
            come = f"è calcolato in un altro modo (={g.celle[x][col][3]})" if x in forme else "è scritto a mano"
            fuori.append({"che": "altra formula", "s": s, "posti": [_casa(x, col)], "righe": [x], "scrivi": (g.nome, _casa(x, col), "=" + giusta), "frase": f"In {_casa(x, col)}{di} {_euro(numeri[x])} {come}; col conto di tutte le altre righe (={giusta}) verrebbe {_euro(v)}", "sicuro": False, "vale": numeri[x] - v})
    return fuori


def _a_mano(A: _Aperto, somme: list[dict], deve: list[float], non_si_aggiorna: bool) -> list[dict]:
    """Il totale battuto come numero, al posto della formula."""
    fuori = []
    for f in A.L.fogli:
        for t in f.tabelle if not f.nascosto else ():
            for r in t.totali if not t.gruppi else ():
                if not (m := next((c for c in range(t.c1, t.c2 + 1) if _TOTALE.match(A.testo(f, r, c))), 0)) or _A_META.search(_piano(A.testo(f, r, m))):
                    continue
                for c in range(m + 1, t.c2 + 1):
                    k = f.celle.get(r, {}).get(c)
                    if not k or k[3] is not None or (v := A.num(f, r, c) if k[1] == "n" else _numero(A.testo(f, r, c))) is None:
                        continue
                    righe = [x for x in t.dati if x < r]
                    nn = {x: n for x in righe if (n := A.num(f, x, c) if A.num(f, x, c) is not None else _numero(A.testo(f, x, c))) is not None}
                    if any(s["f"] is f and s["c"] == c and len(s["righe"] & set(nn)) * 2 > len(nn) for s in somme) or any(_NON_E_UN_DATO.match(n := _piano(A.nome_riga(f, x, c))) or _RENDE.search(n) and nn[x] > 0 for x in nn):
                        continue   # la somma c'e' gia', e questo e' un altro numero; l'IVA e lo sconto stanno fra le righe: 300, 66, e il totale e' 366
                    if len(nn) < 2 or any(x in t.totali for x in range(righe[0], r)) or len(nn) < 0.5 * len(righe) or foglio._specie(f, k) == "data":
                        continue
                    veri, fila, pari = sum(nn.values()), 0.0, lambda a, b: abs(a - b) < 0.006
                    parti = {round(fila := fila + n, 2) for n in nn.values()} | {round(veri - n, 2) for n in nn.values()}
                    nome, giusto = _piano(t.nomi.get(c) or ""), pari(v, veri)
                    quante = [q for q in range(t.c1, t.c2 + 1) if q != c and _QUANTE.search(_piano(t.nomi.get(q) or "")) and sum(A.num(f, x, q) is not None for x in nn) * 2 > len(nn) and [A.num(f, x, q) for x in nn] != list(range(1, len(nn) + 1))]   # «N.» 1, 2, 3 conta le righe
                    torna_gia = any(pari(v, sum(n * (A.num(f, x, q) or 0) for x, n in nn.items())) for q in range(t.c1, t.c2 + 1) if q != c)   # quantita' per costo
                    segni = {0.0}
                    for n in list(nn.values()) if len(nn) <= 12 else ():   # 1.500 di stipendio, 600 e 100 di uscite: 800
                        segni = {round(x + y, 2) for x in segni for y in (n, -n)}
                    if not giusto and not any(pari(veri, x) for x in deve) and (torna_gia or round(v, 2) in segni or quante and not (round(v, 2) in parti and re.search(r"import|total|spes", nome))):
                        continue
                    sicuro = non_si_aggiorna if giusto else any(pari(veri, x) for x in deve) or bool(_DI_SOLDI.search(nome)) and (round(v, 2) in parti or not deve and bool(_TOTALE_E_BASTA.fullmatch(_piano(A.testo(f, r, m)).strip(" :"))))
                    if not sicuro or re.search(r"\b(?:unitari\w|medi[ao]|percentual\w|aliquota)\b|%", nome) or any(pari(v, veri * x) for x in (1.22, 1.1, 1.04, 1.05)):
                        continue
                    col = conti.lettera(c)
                    fuori.append({"che": "a mano", "s": {"f": f, "r": r, "c": c, "g": f, "col": c, "righe": set(righe), "che": "", "k": None, "rif": None, "zone": [], "formula": ""}, "posti": [_casa(r, c)], "righe": [], "vecchia": "", "nuova": f"SUM({col}{righe[0]}:{col}{righe[-1]})",
                                  "frase": f"Il totale in {_casa(r, c)} ‹è› un numero scritto a mano ({f.si_legge(r, c)}), non una formula: quando cambia una riga non si aggiorna" + ("" if giusto else f", e le righe sopra fanno {_euro(veri)}"), "sicuro": True})
    return fuori


def _errori(A: _Aperto, s: dict) -> list[dict]:
    """Il totale da' #VALORE!: la casella da cui parte."""
    f, r, c = s["f"], s["r"], s["c"]
    if not isinstance(A.val(f, r, c), conti.Sbaglio):
        return []
    g, x, q, visti = f, r, c, set()
    for _ in range(50):
        visti.add((g.chiave, x, q))
        k = g.celle.get(x, {}).get(q)
        if not k or type(k[3]) is not str:
            break
        avanti = next(((A.L.per_nome[z[0]], y, d) for z in A.conti.zone(A.amb, (g.chiave, x, q), k[3]) if len(z) == 5 and z[0] in A.L.per_nome for y in range(z[2], min(z[4], z[2] + RIGHE) + 1) if y in A.L.per_nome[z[0]].celle
                       for d in range(z[1], min(z[3], z[1] + 60) + 1) if d in A.L.per_nome[z[0]].celle[y] and isinstance(A.val(A.L.per_nome[z[0]], y, d), conti.Sbaglio) and (z[0], y, d) not in visti), None)
        if not avanti:
            break
        g, x, q = avanti
    sbaglio = _COME_IN_EXCEL.get(str(A.val(g, x, q)), str(A.val(g, x, q)))
    k, dove = g.celle.get(x, {}).get(q), f"{_casa(x, q)}" + (f" del foglio «{g.nome}»" if g is not f else "")
    formula = f" (={k[3][:120]})" if k and type(k[3]) is str else ""
    guarda = [(h, y, d) for z in (A.conti.zone(A.amb, (g.chiave, x, q), k[3]) if formula else ()) if len(z) == 5 and z[2] == z[4] and z[1] == z[3] and (h := A.L.per_nome.get(z[0])) and (A.testo(h, y := z[2], d := z[1]).strip())]
    causa = "; ".join(f"in {_casa(y, d)} c'è scritto «{A.testo(h, y, d).strip()[:40]}», che non è un numero" for h, y, d in guarda[:3])
    return [{"che": "errore", "s": s, "posti": [_casa(x, q)], "righe": [x], "scritti": [sbaglio], "frase": f"L'errore del totale parte da {dove}, che dà {sbaglio}{formula}" + (f": {causa}" if causa else ""), "sicuro": False}]


# ---------------------------------------------------------------- le chiamate, provate su una copia

def _prova(dati: bytes, nome: str, chiamate: list[dict]) -> bytes | None:
    try:
        for a in chiamate:
            dati = foglio.fai(dati, nome, a)[0]
        return dati
    except Exception:  # noqa: BLE001 - quella chiamata cosi' non va: non si propone
        return None


def _casella(dati: bytes, f: str, casella: str):
    """(il numero che c'e' scritto o None, il tipo della casella)"""
    L = foglio._Libro(dati)
    foglio._Conti(L).riempi()
    c, r = re.fullmatch(r"([A-Z]+)(\d+)", casella).groups()
    k = L.per_nome[f.lower()].celle.get(int(r), {}).get(conti.numero(c), (0, "n", None, None))
    v = L.per_nome[f.lower()].leggi_valore(k)
    return v if type(v) in (int, float) else None, k


def _scrivi_numeri(dati: bytes, nome: str, g, valori: dict[int, float], col: int) -> tuple[bytes, list[dict]] | None:
    """Quei testi diventano numeri veri. Prima si prova col numero, com'e'; dove pc_foglio lascia il testo di prima, con «=238,5»."""
    come = {x: _per_la_casella(v) for x, v in valori.items()}
    a_formula = lambda v: "=" + f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")  # noqa: E731

    def fatte() -> list[dict]:
        if len(come) < 3:
            return [{"che": "scrivi", "foglio": g.nome, "casella": _casa(x, col), "valore": v} for x, v in come.items()]
        return [{"che": "compila", "foglio": g.nome, "righe": [{"quale": f"riga {x}", conti.lettera(col): v} for x, v in come.items()]}]
    for _volta in range(2):
        nuovi, riusciti = dati, set()
        for a in fatte():
            nuovi = _prova(nuovi, nome, [a]) or nuovi
        L = foglio._Libro(nuovi)
        foglio._Conti(L).riempi()
        h = L.per_nome[g.chiave]
        riusciti = {x for x, v in valori.items() if type(n := h.valore(x, col)) in (int, float) and abs(n - v) < 1e-6}
        if len(riusciti) == len(valori):
            return nuovi, fatte()
        come.update({x: a_formula(valori[x]) for x in valori if x not in riusciti})
    return None


def _scrivi_formula(dati: bytes, nome: str, f: str, casella: str, formula: str) -> tuple[bytes, list[dict]] | None:
    """La formula com'e' in Excel in italiano; se non torna uguale, com'e' nel file."""
    for detta in (_in_italiano(formula), "=" + formula) if not re.search(r"\d\.\d|[A-Z]{4,}\(", re.sub(r"(?i)\b(?:SUM|SUBTOTAL)\(", "", formula)) else ("=" + formula,):
        a = {"che": "scrivi", "foglio": f, "casella": casella, "valore": detta}
        if (nuovi := _prova(dati, nome, [a])) and _casella(nuovi, f, casella)[1][3] == formula:
            return nuovi, [a]
    return None


def diagnosi(dati: bytes, nome: str, chiesto="") -> dict | None:
    """Che cosa non va nei totali di quel file, e come si sistema. None = niente di sicuro da dire."""
    if not dati or len(dati) > MASSIMO or not str(nome).lower().endswith(foglio.TIPI):
        return None
    fine, deve, piana = time.monotonic() + TEMPO, attesi(chiesto), _piano(chiesto)
    A = _Aperto(dati)
    somme, guasti, visti = A.somme(), [], set()
    a_mano = _a_mano(A, somme, deve, bool(re.search(r"\bnon si aggiorna|\bnon cambia|doesn'?t update", piana)))
    for s in [s for s in somme if not s["f"].nascosto][:40] + [q["s"] for q in a_mano]:
        for q in (*_guasti_delle_righe(A, s), *_guasti_della_somma(A, s, somme, deve), *_errori(A, s)):
            if (chiave := (q["che"], q["s"]["g"].chiave, tuple(q["posti"]), tuple(q["righe"]))) not in visti:
                visti.add(chiave)
                guasti.append(q)
    guasti += a_mano
    manuale = re.search(r"<(?:\w+:)?calcPr\b[^<>]{0,400}\bcalcMode\s{0,3}=\s{0,3}[\"']manual", A.L.testo(A.L.pezzo))
    fermi = [s for s in somme if not s["f"].nascosto and type(v := A.val(s["f"], s["r"], s["c"])) in (int, float) and type(q := s["f"].valore(s["r"], s["c"])) in (int, float) and abs(v - q) > 0.005] if manuale else []
    if fermi:
        s = fermi[0]
        guasti.append({"che": "manuale", "s": s, "posti": [_casa(s["r"], s["c"])], "righe": [], "sicuro": False, "frase": f"In questo file Excel ha il calcolo su «manuale»: {_casa(s['r'], s['c'])} mostra ancora {_euro(s['f'].valore(s['r'], s['c']))}, e rifatto adesso verrebbe {_euro(A.val(s['f'], s['r'], s['c']))}. Si rimette da Formule, Opzioni di calcolo, Automatico (o F9 per una volta)"})
    if not guasti:
        return None
    # il totale di cui parla: quello coi guasti sicuri; fra piu' di uno, quello che l'utente nomina o il primo
    sicuri = [q for q in guasti if q["sicuro"]]
    s = next((q["s"] for q in sicuri if q.get("nuova")), (sicuri or guasti)[0]["s"])
    for t in s["f"].tabelle:   # sbagliato e' il totale di marzo, e lui guarda quello dell'anno, che viene da li'
        if s["f"] is s["g"] and s["r"] in {tot for _a, _b, tot in t.gruppi} and (giu := [x for x in t.totali if x > s["r"] and x not in {tot for _a, _b, tot in t.gruppi} and (s["f"].chiave, x, s["c"]) in A.formule]):
            s = {**s, "r": giu[-1]}
    foglio_s, casella, chiamate = s["f"].nome, _casa(s["r"], s["c"]), []
    prima, adesso = s["f"].valore(s["r"], s["c"]), dati
    deve = [x for x in deve if type(prima) not in (int, float) or abs(x - prima) > (0.006 if x % 1 else 1)]   # «mi viene 2.228, ma dovrebbe essere 2.910,95»

    def fai(q: dict) -> bool:
        nonlocal adesso
        if time.monotonic() > fine:
            return False
        if "valori" in q:
            esito = _scrivi_numeri(adesso, nome, q["s"]["g"], q["valori"], q["s"]["col"]) if len(q["valori"]) <= 300 else None
        elif q.get("scrivi"):
            esito = _scrivi_formula(adesso, nome, *q["scrivi"][:2], q["scrivi"][2][1:])
        else:
            esito = _scrivi_formula(adesso, nome, q["s"]["f"].nome, _casa(q["s"]["r"], q["s"]["c"]), q["nuova"])
        if not esito:
            return False
        adesso, q["chiamate"] = esito
        q["dopo"] = _casella(adesso, foglio_s, casella)[0]
        chiamate.extend(q["chiamate"])
        return True
    for q in sicuri:
        if "valori" in q or q.get("nuova"):
            q["fatto"] = fai(q)
        else:   # la stessa formula ha due guasti: la corregge una chiamata sola
            q["fatto"] = next((p.get("fatto", False) for p in sicuri if p["s"] is q["s"] and p.get("nuova")), False)
    dopo = _casella(adesso, foglio_s, casella)[0]
    torna = lambda v: next((x for x in deve if type(v) in (int, float) and abs(v - x) < 0.006), None)  # noqa: E731
    dubbi = [q for q in guasti if not q["sicuro"]]
    if deve and torna(dopo) is None and type(dopo) in (int, float):
        for q in dubbi:   # quello che ha detto lui decide: se cosi' viene il suo numero, era quello
            if q["che"] == "nascoste" and q.get("visibili") and q["s"] is s and torna(dopo - q["vale"]) is not None:
                q["nuova"] = _formula_nuova(s, s["zone"], "SUBTOTAL(109,")
            if not (q.get("nuova") or q.get("scrivi") or q["che"] == "segno" or q.get("due")):
                continue
            tieni, quante = adesso, len(chiamate)
            for valori in q.get("due") or [q.get("valori")]:
                if valori:
                    q["valori"] = valori
                if fai(q) and torna(q["dopo"]) is not None:
                    q["sicuro"] = q["fatto"] = True
                    break
                adesso = tieni
                del chiamate[quante:]
                q.pop("chiamate", None)
                q.pop("dopo", None)
            if q.get("fatto"):
                dopo = q["dopo"]
                break
        for q in dubbi:
            if not q.get("fatto") and q.get("vale") is not None and torna(dopo - q["vale"]) is not None:
                q["spiega"] = True
    for q in dubbi:
        q.pop("nuova", None) if not q.get("fatto") else None
    tutti = [q for q in guasti if q["sicuro"]] + [q for q in guasti if not q["sicuro"]]
    return {"guasti": [{k: v for k, v in q.items() if k not in ("s", "nuova", "scrivi", "valori", "visibili", "due")} | {"foglio": q["s"]["f"].nome, "nuova": _in_italiano(q["nuova"]) if q.get("nuova") else ""} for q in tutti], "foglio": foglio_s, "casella": casella,
            "nome": A.nome_riga(s["f"], s["r"], s["c"]), "prima": prima, "dopo": dopo, "chiamate": chiamate, "deve": deve, "torna": next((x for x in deve if type(dopo) in (int, float) and abs(dopo - x) < (0.006 if x % 1 else 1)), None), "gia": torna(prima)}   # «dovrebbe fare 1910», e sono 1.910,95


# ---------------------------------------------------------------- quello che legge l'AI, e quello che legge l'utente

def _frase(q: dict, ieri: bool) -> str:
    """Al presente finche' e' rotto, al passato quando l'ha sistemato."""
    t = q["frase"].replace("‹va›", "va" if ieri else "").replace("‹è›", "era" if ieri else "è")
    t = t.replace("dentro alla somma ci sono", "dentro alla somma c’erano").replace("dentro alla somma c’è", "dentro alla somma c’era").replace(" c’è scritto «", " c’era scritto «") if ieri else t
    return t.replace("’", "'")


def _in_json(doc: str, a: dict) -> str:
    return "pc_foglio con " + json.dumps({"file": doc, **a}, ensure_ascii=False)


def nota(d: dict, doc: str, sistemare: bool) -> str:
    """La diagnosi per l'AI, con le chiamate gia' scritte."""
    righe, n = [], 0
    for q in d["guasti"]:
        n += 1
        riga = f"{n}. {_frase(q, False)}."
        if q.get("nuova"):
            riga += f" Adesso è {q['vecchia']}, deve essere {q['nuova']}." if q.get("vecchia") else f" Ci va {q['nuova']}."
        if q.get("dopo") is not None and q.get("fatto"):
            riga += f" Corretto questo, {d['casella']} diventa {_euro(q['dopo'])}."
        if not q.get("fatto"):
            riga += " È proprio la differenza col numero che ha detto l'utente." if q.get("spiega") else ""
            riga += " Non toglierle tu: chiedi all'utente." if q["che"] == "doppie" else " Da dire all'utente, senza cambiarlo." if not q["sicuro"] else " Con pc_foglio non si riesce a cambiarla: dillo all'utente."
        righe.append(riga)
    fuori = (f"\n\nPERCHE' IL TOTALE NON TORNA (il foglio l'ha guardato un programma, casella per casella: e' sicuro, non rifare il conto). Nel foglio «{d['foglio']}», {d['casella']}{f' ({chi})' if (chi := d['nome'][:60]) else ''} adesso dice {_euro(d['prima']) if d['prima'] is not None else 'niente'}.\n" + "\n".join(righe))
    if d["chiamate"]:
        fuori += "\nIl totale nuovo lo rifa' Excel quando si apre il file." if d["dopo"] is None else f"\nDopo le correzioni {d['casella']} = {_euro(d['dopo'])}" + (", proprio quello che deve venire." if d["torna"] is not None else f". L'utente ha detto {' o '.join(map(_euro, d['deve'][:3]))}: non e' uguale, diglielo." if d["deve"] else ".")
        fuori += ("\nDA FARE ADESSO, nell'ordine: " if sistemare else "\nSe l'utente vuole che lo sistemi: ") + " ; poi ".join(_in_json(doc, a) for a in d["chiamate"]) + "\nNon scrivere il totale a mano: e' una formula, si aggiorna da sola. Il resto del foglio non si tocca."
    return fuori + "\nNella risposta di' con parole semplici TUTTI i punti qui sopra (quale casella, che cosa c'era, perche' il totale veniva sbagliato) e quanto viene il totale." + ("" if sistemare or not d["chiamate"] else " Non hai cambiato niente: dillo, e chiedi se vuole che lo sistemi tu.")


_PAROLE = {
    "testo": r"\btest[oi]\b|\bcome (?:una )?(?:parola|scritta)|\bnon (?:\w+ ){0,5}numer|\bpunto\b|\bvirgola\b|\bapostrof|\bsimbolo\b|\bspazi|\bas text\b|\bnot a number\b", "parole": r"\bnumer|\btest[oi]\b|\bnon (?:\w+ ){0,3}(?:cont|somm)",
    "fuori": r"\b(?:somma|formula|totale|conto|calcolo|intervallo|sum|range)\b[^.!?\n]{0,120}?(?:\bferma|\bultim|\bfino a|\brig[ah]|\bcompren|\barriv|\besclu|\bfuori\b|\bnon (?:\w+ ){0,3}(?:cont|prend)|\bmanca|\bsalta|\bcominci|\bstop|\bleft out|\bmiss|\blast)|\brigh?[ae]\b[^.!?\n]{0,80}\b(?:fuori|esclus|non (?:\w+ ){0,3}(?:cont|somm|compre))",
    "doppio": r"\bdue volte\b|\bdoppi|\bsubtotal|\bparzial|\btwice\b|\bdouble", "titolo": r"\btitolo\b|\bintestazion|\bheader\b|\bnome della colonna", "se stessa": r"\bs[eé] stess|\bcircolar|\bsua (?:stessa )?casella|\bitself\b|\bin tondo",
    "a mano": r"\ba mano\b|\bnon (?:\w+ ){0,4}formula|\bnumero (?:fisso|scritto)|\bnon si aggiorna|\btyped\b|\bhard", "nascoste": r"\bnascost|\bfiltr|\bhidden", "doppie": r"\bdoppi|\bdue volte|\bugual|\bidentic|\bripetut|\btwice|\bduplic",
    "segno": r"\bsegno\b|\bnegativ|\bmeno\b|\bminus", "data": r"\bdat[ae]\b", "errore": r"\berror|#\w", "altra formula": r"\ba mano\b|\bformula|\bcalcolat", "manuale": r"\bmanual|\bf9\b|\bautomatic"}


def _spiegato(q: dict, risposta: str) -> bool:
    """La risposta dice quel guasto: la parola giusta e, per le caselle, quale."""
    t = _piano(re.sub(r"[*_`]", "", risposta))
    if not re.search(_PAROLE[q["che"]], t):
        return False
    if q["che"] not in ("testo", "parole", "segno", "data", "altra formula") or len(q["posti"]) > 3:
        return True
    cifre = re.sub(r"\D", "", t)
    parole = {p for s in q.get("parole") or () for p in re.findall(r"\w{4,}", _piano(s))}
    return any(re.search(rf"\b{p.lower()}\b", t) for p in q["posti"]) or any(re.search(rf"\brig[ah]e? {r}\b", t) for r in q["righe"]) or any(len(x := re.sub(r"\D", "", s).lstrip("0")) > 1 and x in cifre for s in q.get("scritti") or ()) or any(p in t for p in parole)


def _taci(stato: dict) -> bool:
    return stato.get("modo") == "piano" or not stato.get("sul_pc") or bool(stato.get("detto_no"))


def _metti(stato: dict, T: dict, chiamate: list[dict], rimaste: bool) -> None:
    """Quelle da fare, e via quelle di prima: se l'AI risponde senza averle fatte, le fa l'app."""
    vecchie = T["da_fare"]
    T["da_fare"] = [("pc_foglio", {"file": T["doc"], **a}) for a in chiamate]
    for lista in ("da_fare_lei", "manca_di_sicuro", "gia_chieste"):
        if stato.get(lista):
            stato[lista] = [c for c in stato[lista] if c not in vecchie]
    if T["sistemare"] and T["da_fare"]:
        stato["gia_chieste"] = [*(stato.get("gia_chieste") or []), *T["da_fare"]]
        al_posto_suo.promessa(stato, T["da_fare"])
        if rimaste:   # in quel foglio ha gia' scritto: senza questo sembrerebbero fatte anche queste
            stato["manca_di_sicuro"] = [*(stato.get("manca_di_sicuro") or []), *T["da_fare"]]


def _restano(dati: bytes, chiamate: list[dict], d: dict | None) -> list[dict]:
    """Delle correzioni dette all'inizio, quelle che nel file ancora non ci sono (magari ha scritto il totale a mano, o una formula ancora corta)."""
    nuove, L = (d or {}).get("chiamate") or [], foglio._Libro(dati)
    foglio._Conti(L).riempi()
    toccate = {a["casella"] for a in nuove if a.get("casella")}

    def fatta(f: str, casella: str, v) -> bool:
        lettera, r = re.fullmatch(r"([A-Z]+)(\d+)", casella).groups()
        g = L.per_nome.get(f.lower())
        k = g.celle.get(int(r), {}).get(conti.numero(lettera), (0, "n", None, None)) if g else None
        if k is None or casella in toccate:   # quella nuova la dice gia' com'e' adesso
            return True
        if isinstance(v, str) and v.startswith("=") and not re.fullmatch(r"=-?[\d,]+", v):
            return type(k[3]) is str
        n, adesso = _numero(str(v).strip("=").replace(".", ",")), g.leggi_valore(k)
        return type(adesso) in (int, float) and n is not None and abs(adesso - n) < 0.006
    fuori = []
    for a in chiamate:
        if a["che"] == "compila":
            if righe := [x for x in a["righe"] if not all(fatta(a["foglio"], k + x["quale"].split()[-1], v) for k, v in x.items() if k != "quale")]:
                fuori.append({**a, "righe": righe})
        elif not fatta(a["foglio"], a["casella"], a["valore"]):
            fuori.append(a)
    return fuori + [a for a in nuove if a not in fuori]


async def _guarda(doc: str, chiesto: str, prendi) -> dict | None:
    try:
        dati, nome, _dove = await prendi(doc)
        return await argini.in_corsia("documenti", diagnosi, dati, nome or doc, chiesto) if dati else None
    except Exception as exc:  # noqa: BLE001 - un controllo in piu' non deve mai far cadere la lettura
        print(f"[totale che non torna] saltato: {type(exc).__name__}")
        return None


async def dal_file(stato: dict, chiesto: str, testi: dict, prendi) -> str:
    """Ha letto il foglio, e l'utente dice che il totale non torna: la diagnosi. "" = non c'entra, o non c'e' niente di sicuro da dire."""
    if stato.get("totale_storto") or not stato.get("sul_pc") or not testi or not chiede(chiesto) or not (doc := quale(chiesto, testi)) or doc in stato.setdefault("totali_guardati", set()):
        return ""
    stato["totali_guardati"].add(doc)
    if not (d := await _guarda(doc, chiesto, prendi)):
        return ""
    T = stato["totale_storto"] = {"doc": doc, "d": d, "sistemare": vuole_sistemato(chiesto) and stato.get("modo") != "piano", "da_fare": [], "chiamate": d["chiamate"]}
    _metti(stato, T, d["chiamate"], False)
    return nota(d, doc, T["sistemare"])


async def dopo(stato: dict, a: dict, chiesto: str, prendi) -> str:
    """Ha cambiato qualcosa: si riguarda il file vero, e si dice che cosa manca ancora."""
    T, corto = stato.get("totale_storto"), lambda x: re.split(r"[\\/]", str((x[0] if isinstance(x, list) and x else x) or ""))[-1].lower().removesuffix(".xlsx")
    if not T or a.get("file") and corto(a["file"]) != corto(T["doc"]):
        return ""
    try:
        dati, _nome, _dove = await prendi(T["doc"])
        T["adesso"] = (await argini.in_corsia("documenti", _casella, dati, T["d"]["foglio"], T["d"]["casella"]))[0] if dati else None
    except Exception:  # noqa: BLE001
        return ""
    d = await _guarda(T["doc"], chiesto, prendi)
    try:   # righe entrate, uscite o rimesse in ordine: le caselle di prima non sono piu' quelle
        restano = T["chiamate"] = await argini.in_corsia("documenti", _restano, dati, T["chiamate"] if a.get("che") in ("scrivi", "compila") else [], d)
    except Exception:  # noqa: BLE001
        return ""
    T["cambiato"] = True
    _metti(stato, T, restano, True)
    quanto = f"\nRiletto adesso il file: {T['d']['casella']} dice {_euro(T['adesso'])}" if T["adesso"] is not None else "\nRiletto adesso il file"
    if restano:
        return f"{quanto}, e non basta ancora. Da fare: " + " ; poi ".join(_in_json(T["doc"], x) for x in restano)
    return f"{quanto}" + (": e' quello che deve venire." if T["adesso"] is not None and any(abs(T["adesso"] - x) < (0.006 if x % 1 else 1) for x in T["d"]["deve"]) else ".") + " Le correzioni sono finite: adesso di' all'utente che cosa non andava, punto per punto, e quanto viene."


def manca(stato: dict, risposta) -> str:
    """Sta per rispondere, e le correzioni non sono nel file, o non dice che cosa non andava. Una volta sola."""
    T = stato.get("totale_storto")
    if not T or T.get("detto") or _taci(stato) or not isinstance(risposta, str) or not risposta.strip():
        return ""
    muti = [q for q in T["d"]["guasti"] if not _spiegato(q, risposta)]
    if not (T["sistemare"] and T["da_fare"]) and not muti:
        return ""
    T["detto"] = True
    fuori = "NON CAMBIATO ANCORA: nel foglio il totale e' ancora sbagliato. Fallo adesso: " + " ; poi ".join(_in_json(T["doc"], {k: v for k, v in a.items() if k != "file"}) for _n, a in T["da_fare"]) + ". " if T["sistemare"] and T["da_fare"] else ""
    return fuori + (f"All'utente non hai detto che cosa non andava: {' '.join(_frase(q, bool(T.get('cambiato'))) + '.' for q in muti)} Ridai la risposta con dentro anche questo, in parole semplici." if muti else "")


def dillo(stato: dict, risposta: str) -> str:
    """Alla fine la spiegazione manca ancora, o il foglio e' rimasto a meta': si aggiunge."""
    T = stato.get("totale_storto")
    if not T or _taci(stato) or not isinstance(risposta, str) or not risposta.strip():
        return risposta
    muti, rotto = [q for q in T["d"]["guasti"] if not _spiegato(q, risposta)], T["sistemare"] and bool(T["da_fare"])
    testo, blocchi = risposta, ""
    if m := re.search(r"```(?:suggerimenti|scelta)\b.*\Z", testo, re.S):
        testo, blocchi = testo[:m.start()], m[0]
    pezzi = [testo.rstrip()]
    if muti:
        ieri = bool(T.get("cambiato")) and not rotto
        pezzi.append(("Che cosa non andava nel foglio:\n" if ieri else "Che cosa non va nel foglio:\n") + "\n".join(f"- {_frase(q, ieri and bool(q.get('fatto')))}." for q in muti[:6]))
    if rotto and T.get("cambiato"):
        pezzi.append(f"Attenzione: nel foglio il totale in {T['d']['casella']} non è ancora a posto.")
    return "\n\n".join([*pezzi, *([blocchi] if blocchi else [])]) if len(pezzi) > 1 else risposta


# ---------------------------------------------------------------- «ho messo la formula», e non ha cambiato niente

_COSA = r"(?:total[ei]|somm[ae]|formul[ae]|fogli[oa]|file|cont[oi]|calcol[oi]|importi?|numer[oi]|cifr[ae]|casell[ae]|celle?a?|righ?[ae]|colonn[ae]|error[ei]|tabell[ae]|valor[ei])"
_L_HO_FATTO = re.compile(rf"(?i)\bho (?:(?:già|appena|anche|ora|adesso|quindi|poi|subito) )?(?:sistemat|corrett|aggiornat|cambiat|modificat|sostituit|aggiustat|riparat|rimess|mess|scritt|riscritt|inserit|fatto tornare)[oaie]? (?:a posto |apposto )?(?:(?:tutt[oaie]|anche|lì|là|dentro|in fondo) )?(?:(?:il|lo|la|i|gli|le|un|una|quell[oaie]|quest[oaie]) |l['’])(?:\w{{1,14}} ){{0,2}}?{_COSA}\b"
                         r"|\b(?:I|I['’]ve|I have) (?:now |also |just )?(?:fixed|corrected|repaired|updated) (?:the|your|it|that)\b")
_ADESSO_TORNA = re.compile(rf"(?i)\b(?:adesso|ora|now) (?:\w{{1,12}} ){{0,3}}?(?:(?:il|la|lo|i|le|the) |l['’]){_COSA}\b(?: [\w'’«».,€]{{1,20}}){{0,5}}? (?:(?:è|e'|sono|is) (?:\w{{1,10}} )?(?:giust[oaie]|corrett[oaie]|a posto|sistemat[oaie]|esatt[oaie]|right|correct|fixed)|torna(?:no)?\b|quadra(?:no)?\b|si aggiorna(?:no)?\b|arriva fino|comprende|adds up)"
                           rf"|\b(?:il|la|lo|i|le) {_COSA} (?:\w{{1,12}} ){{0,2}}?(?:adesso|ora) (?:(?:è|e'|sono) (?:\w{{1,10}} )?(?:giust[oaie]|corrett[oaie]|a posto|sistemat[oaie]|esatt[oaie])|torna(?:no)?\b|quadra(?:no)?\b|si aggiorna(?:no)?\b)")
_NON_E_LUI = re.compile(r"(?i)\b(?:non|nessun\w|niente|senza|se|quando|finch[eé]|una volta|dopo che|basta|vuoi|puoi|posso|potrei|dovresti|verrebbe|sarebbe|nella risposta|qui sopra|if|when|once|would|already|già giust\w)\b")


_CHIUDE = re.compile(r"[!?\n]|(?<!\d)\.|\.(?!\d)")


def frase_intera(t: str, a: int, b: int) -> tuple[int, int]:
    """Da dove a dove va la frase che sta fra «a» e «b». Il punto di «2.910,95» non la chiude: tolta la bugia, all'utente restava «910,95.» (1/1/2027)."""
    da, fine = max(0, a - 1500), _CHIUDE.search(t, b, b + 1500)
    return max([m.end() for m in _CHIUDE.finditer(t, da, a + 1)] or [da]), fine.start() if fine else min(len(t), b + 1500)


def raccontato(risposta: str) -> str:
    """«Ho corretto la formula che non arrivava in fondo», «adesso il totale è giusto»: la frase che racconta un cambiamento. «Ho ricalcolato», «ho trovato», «ho controllato» no. Chi chiama sa gia' che non e' cambiato niente."""
    t = re.sub(r"[*_`]", "", risposta[:30_000])
    for come in (_L_HO_FATTO, _ADESSO_TORNA):
        for m in list(come.finditer(t))[:20]:
            da, a = frase_intera(t, m.start(), m.end())
            inizio = max(da, *(t.rfind(x, da, m.start()) + 1 for x in ":;"))
            # «la formula che non arrivava in fondo»: quel «non» parla del guasto, e si guarda solo quello che viene prima
            if not _NON_E_LUI.search(t[inizio:m.end()]) and not re.match(r"(?i)[^.!?\n]{0,30}?\b(?:che (?:ti )?avevo|di prima|preceden\w+|mio|miei|nella chat|in chat|nella risposta|qui(?! (?:dentro|nel))|di seguito|(?:che )?mi hai (?:incollat|scritt|mandat)\w)\b|[^.!?\n]{0,60}:\s{0,3}\n\s{0,3}\|", t[m.end():]):   # «ho messo i numeri in tabella qui sotto»: quella l'ha fatta davvero
                return " ".join(t[da:a].split())[:150]
    return ""
