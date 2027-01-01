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
_ALTROVE = (r"(?:colonn\w|accanto|a fianco|di fianco|a parte|foglio nuovo|nuovo foglio|copia|altr[oa] (?:file|foglio|listino)|nuov[oa] (?:file|listino|versione|tabella)|(?:file|listino) nuovo|volantin\w*|messaggi\w*|whatsapp|pdf|"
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


def a_parte(piano: str) -> bool:
    return bool(_A_PARTE.search(piano))


def e_un_conto(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    senza = _NEGATO.sub(" ", piano)
    return bool(_E_UN_CONTO.search(piano)) and not _SCRIVE.search(senza) and (not ordina(senza) or bool(re.search(rf"\b(?:{_NON_TOCCARLO}|(?:fammi|farmi) (?:solo )?vedere)\b", piano)))
