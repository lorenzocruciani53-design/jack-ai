"""«Quanto viene ogni articolo con lo sconto del 10 per cento?» vuole il conto, e il listino resta com'e' (ricontrollo dell'1/1/2027).

Jack riscriveva i prezzi anche a chi aveva detto «calcolami il prezzo scontato; il file non lo toccare»: «scontato» e «aumentati» contavano come ordini.
- ordina():     «aumentami tutto del 5 per cento», «vanno scontati del 10%»: e' un ordine, e va fatto dentro al file;
- a_parte():    un volantino, una colonna accanto, «fammi vedere come verrebbero»: il file di prima non si tocca;
- e_un_conto(): parla di prezzi aumentati o scontati, e non c'e' nessun ordine di scriverli;
- un_messaggio(): «scrivimi un messaggio per chi non ha pagato, guarda soci.xlsx»: il messaggio lo vuole qui, e soci.xlsx si legge e basta.
Solo regole, non si appoggia a nessuno. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_VERBI = r"(?:aument|alz|rialz|abbass|ritocc|scont|aggiorn|ricalcol|arrotond|raddoppi|dimezz)"
_ORDINE = re.compile(rf"\b{_VERBI}(?:a|ami|amel[ie]|al[ie]|are|armi|arl[ie]|iamo|iamol[ie])\b|\b(?:va|vanno|dev(?:e|ono) essere) (?:tutt[oaie] |poi )?{_VERBI}\w?at\w\b|"
                     rf"\b(?:mi|ci|me l[ie]) {_VERBI}i?\b|\bapplic(?:a|ami|are) (?:\w{{1,6}} ){{0,2}}(?:aument|scont|ribass|rincar)\w+|\b(?:increase|raise|lower|update|round)\b")
_NON_TOCCARLO = r"(?:(?:non|senza) (?:\w{2,6} ){0,2}(?:tocc|cambi|modific|rovin|sovrascriv)\w*|lasci\w* (?:com|stare|intatt|cosi)\w*|don't (?:change|touch)|do not (?:change|touch))"
_VUOLE_SAPERLO = r"(?:quant[oaie]|com['e]? ?(?:verr|vien|sarebb)\w*|se (?:\w{2,4} )?(?:aument|alz|scont|abbass)\w+|(?:fammi|fai|farmi) (?:solo |prima )?vedere|mostrami|dimmi|prova a|ipotesi|how much|what if)"
_ALTROVE = (r"(?:(?:un'?a?|(?:un')?altra|nuova|seconda|in) (?:\w+ )?colonna|colonna (?:nuova|in piu|accanto|a fianco|di fianco|a parte|dopo|vicin\w|vuota|\w{1,12} vuota)|(?:mett|scriv|riport)\w* (?:\w+ ){0,3}(?:nella|sulla) colonna|altro nome|nome (?:nuovo|diverso)|una tabella|accanto|a fianco|di fianco|a parte|foglio nuovo|nuovo foglio|copia|altr[oa] (?:file|foglio|listino)|nuov[oa] (?:file|listino|versione|tabella)|(?:file|listino) nuovo|volantin\w*|messaggi\w*|whatsapp|pdf|"
            r"cartell[oi]n?\w?|(?:un|in) elenco)")
_A_PARTE = re.compile(rf"\b(?:{_NON_TOCCARLO}|{_VUOLE_SAPERLO}|{_ALTROVE})\b")
_E_UN_CONTO = re.compile(rf"\b(?:{_VUOLE_SAPERLO}|calcol\w*|{_VERBI}\w?at\w|calculate|work out)\b")
_SCRIVE = re.compile(r"\b(?:aggiung|inseri|segna|annot|registr|riport|mett|scriv|compil|riemp|complet|aggiorna|cambi|modific|corregg|ordina|togli|elimin|cancell|rimuov|trascriv|salva|sostitu|sovrascriv|add|insert|fill|updat|chang|delet|remov|sort|enter|save|write)\w*")
_NEGATO = re.compile(rf"\b{_NON_TOCCARLO}")


_MESSAGGIO = re.compile(r"\b(?:scriv|prepar|fammi|fai|butta|detta|compon|inventa)\w*(?: giu)? (?:(?:un[ao]?|il|la|lo|l'|i|le|due|tre|qualche) ?)?(?:\w+ )?(?:messaggi\w*|mail|email|e-mail|sms|whatsapp|letter\w+|post|annunci\w*|invit\w+|avvis\w+|sollecit\w+|rispost\w+|discors\w+|bigliett\w+)\b"
                        r"(?! (?:in|nel|nella|dentro|su|sul|accanto)\b)")


def un_messaggio(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return bool(_MESSAGGIO.search(piano)) and not _SCRIVE.search(_NEGATO.sub(" ", _MESSAGGIO.sub(" ", piano)))


def parla(piano: str) -> bool:
    """Di prezzi da cambiare, come ordine o come domanda: il conto serve tutte e due le volte."""
    return bool(re.search(rf"\b(?:{_VERBI}|increase|raise|lower|update|round)", piano))


def ordina(piano: str) -> bool:
    """«piano»: il testo gia' passato da liscio()."""
    return bool(_ORDINE.search(piano))


_QUELLI_DI_PRIMA = r"(?:vecchi\w?|original\w+|attual\w+|precedent\w+|di (?:adesso|ora|prima|partenza|oggi)|che (?:c'e\w*|ci sono|c'erano|ho|abbiamo)(?: gia| adesso| ora)?|com'(?:e|era|erano)\b|old|current)"
_IL_FILE = re.compile(rf"\b(?:file|fogl\w+|listin\w+|original\w+|excel|document\w+|tabell\w+|niente|nulla|nothing|sheet|(?:prezz\w+|quell[ie]|quot\w+|tariff\w+|cifr\w+|import\w+|numer\w+|i|gli|le) {_QUELLI_DI_PRIMA}|(?:vecchi|old) (?:prezz|quot|tariff|import|pric)\w+)")
# «Tienimi anche i prezzi vecchi», «quelli originali mi servono»: quelli di prima devono restare da qualche parte
_RESTANO = re.compile(rf"\b(?:non|senza|lasc\w+|tien\w*|tener\w*|conserv\w+|serv\w+|rest(?:a|i|ano|ino|are)|riman\w+|mantien\w*|vogli\w*|fianco|accanto|keep)\b")
# «Fai finta», «quanto verrebbe», «scrivimeli qui», «solo per vedere»: lo vuole sapere, e il file non c'entra
_PER_SAPERE = re.compile(rf"\b(?:fa\w* finta|facendo finta|simul\w+|ipotizz\w+|ipotes\w+|immagin\w+|poniamo|supponi\w*|mettiamo che|metti che|solo per (?:vedere|sapere|curiosita)|giusto per|(?:verr|sar|cost|divent|far|arriv)\w{{0,8}}ebber?o?|se (?:io |li |le |lo |la |l')?{_VERBI}(?:o|i|assi|assimo|iamo|a|ano)|"
                         rf"(?:scriv|dim|dam|elenc|mand|mostr|fam|riport|met)\w*(?: \w+){{0,4}} (?:qui|qua|in chat|per messaggio|nella risposta|a voce)|qui in chat|what if|pretend)\b")
_FA_ALTROVE = re.compile(rf"\b(?:mett|scriv|fa(?:i|i?m+i|rmi|cci)?\b|salv|crea|prepar|vogli|vorrei|serv|mand|stamp|aggiung|put|make|save).*\b{_ALTROVE}\b|\b(?:fammi|farmi|fai) (?:solo |prima )?vedere\b|\bmostrami\b|\bprova a\b|\bipotesi\b|\bwhat if\b|\bse (?:\w{{2,4}} )?(?:aumenta|alza|sconta|abbassa)\w*ss\w+")


def _non_il_file(frase: str) -> bool:
    """«Il file non lo toccare», «senza toccarlo»: si'. «La chiave blindata lasciala com'è», «le borse non le toccare»: e' una riga sola."""
    return any(re.search(rf"\b{_NON_TOCCARLO}", p) and (_IL_FILE.search(p) or re.match(r"\W*(?:(?:ma|pero|e|pero'|but) )?(?:non|senza|don't|do not|without)\b", p) and len(p.split()) <= 5) for p in re.split(r"[,:(]|\b(?:ma|pero|but)\b", frase))


def a_parte(piano: str) -> bool:
    """Una frase per volta: «aumentami tutto del 5 per cento. Le offerte nell'altro foglio sono già collegate, dimmi solo quanto vengono» vuole i prezzi nuovi al loro posto (1/1/2027: ha fatto una colonna accanto, e le offerte
    sono rimaste quelle di prima)."""
    for frase in re.split(r"[.;!?\n]+(?=\s|$)", piano[:6000]):
        if _non_il_file(frase) or _FA_ALTROVE.search(frase) or _PER_SAPERE.search(frase) or re.search(rf"\b{_QUELLI_DI_PRIMA}", frase) and _RESTANO.search(frase):
            return True
        if _ORDINE.search(frase):
            # dentro all'ordine: «aumentami i prezzi in una colonna accanto», «alzali su una copia», «dimmi quanto viene se aumento…»
            senza = re.sub(rf"\b{_NON_TOCCARLO}", " ", frase)
            if re.search(rf"\b{_ALTROVE}\b", senza) or (m := re.search(rf"\b{_VUOLE_SAPERLO}\b", senza)) and m.start() < _ORDINE.search(frase).start():
                return True
    return not _ORDINE.search(piano) and bool(_A_PARTE.search(piano))


def e_un_conto(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    senza = _NEGATO.sub(" ", piano)
    return bool(_E_UN_CONTO.search(piano)) and not _SCRIVE.search(senza) and (not ordina(senza) or bool(re.search(rf"\b(?:{_NON_TOCCARLO}|(?:fammi|farmi) (?:solo )?vedere)\b", piano)))
