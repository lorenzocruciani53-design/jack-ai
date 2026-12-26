"""«Quelli scaduti spostali in una cartella Scaduti. Con quelli ancora validi fammi un foglio Excel. Poi scrivimi la lettera per la ditta che costa meno»: ogni documento ha la sua frase (26/12/2026).

Con un'AI vera una lettera giusta è stata fermata: nella richiesta c'era «scaduti», e l'app pretendeva i preventivi scaduti dentro alla lettera che ne accettava uno valido. Quella parola parlava dello
spostamento. Una condizione («scaduti», «validi», «entro marzo») vale per un documento solo se sta nelle sue parole, o in quelle a cui rimanda.
- pezzi(): la richiesta divisa dove comincia un'altra cosa da fare, e di ognuna il genere: «foglio», «lettera», «sposta», «guarda», «altro», "" (non si sa, o continua quella di prima);
- di():    le parole che parlano di quel documento, e i pezzi che vengono prima, dal più vicino, fino a uno spostamento: li' si arriva solo se rimanda indietro («…chiedendo di rifarli»);
- rimanda(): «quelli», «l'elenco», «rifarli»: parla di cose dette prima.
Solo regole, niente AI."""
from __future__ import annotations

import re

_I = re.IGNORECASE
_FOGLIO = re.compile(r"\b(?:fogl(?:io|i|ietto)\b(?!\s(?:word|di carta|a4))|excel|xlsx?|tabell(?:a|e|ina)|(?:spread|work)?sheets?|workbooks?|tabellen?|tableaux?|tableur|hojas?|planilhas?)\b", _I)
_LETTERA = re.compile(r"\b(?:letter(?:a|e|ina|s)?|e-?mails?|mail|pec|messaggio|messaggino|raccomandat[ae]|sollecit[oi]|comunicazion[ei]|relazion[ei]|avvis[oi]|promemoria|riassunt[oi]|volantin[oi]|(?:in|un|una|il|file|documento|formato)\s(?:word|pdf|docx?)|message|memo|report|brief|nachricht|"
                      r"lettres?|courrier|cartas?|mensaje|mensagem|correo)\b", _I)
# «Un elenco in Excel» e' un foglio, «un elenco dei corsi scaduti» da solo no: valgono se non c'e' altro
_SCRITTO = re.compile(r"\b(?:elenc(?:o|hi|hino)|list(?:a|e|ina)|file di testo|(?:un|nel|nuovo|a)\s(?:documento|file)|a\slist|the\slist|liste|dokument|lista)\b", _I)
_SCRIVE_A = re.compile(r"\bscriv\w{1,8}\s(?:a|ad|al|allo|alla|ai|agli|alle|che|per)\s(?!(?:mano|fianco|lato|penna|parte|macchina|ognun|ciascun)\w{0,2}\b)|\bscriv\w{1,8}\sall['’]|\bscriv(?:igli|ile|iamogli|iamole|ergli|erle|etegli)\b|\b(?:alla?|allo|ai|agli|alle|all['’])\s?[^,;:.\n]{2,60}\sscriv(?:i|ere|ete|iamo)\b|"
                       r"\brispond\w{1,5}\b|\bwrite\s(?:to|them|him|her|back)\b|\b(?:e-?)?mail\s(?:the|to|them|him|her|my)\b|\breply\b|\bschreib\w{0,2}\s(?:an|dem|der|den|ihm|ihr|ihnen)\b|\b[ée]cri\w{0,3}\s(?:à|au|aux|leur|lui)\b|\bescrib\w{1,4}\s(?:a|al)\b|\bescrev\w{1,4}\s(?:a|ao|à|para)\b", _I)
_MUOVE = re.compile(r"\b(?:spost(?:a|ali|ale|aci|aceli|acele|ami|amele|ameli|are|arli|arle|arci|ate|iamo|iamoli)|butt(?:a|ali|ale|are|arli|arle|ate|iamo)|archivi(?:a|ali|ale|are|arli|arle|ate|amo)|cancell(?:a|ali|ale|are|arli|arle|ate|iamo)|elimin(?:a|ali|ale|are|arli|arle|ate|iamo)|cestin(?:a|ali|ale|are|arli|arle)|"
                    r"tog?li(?:li|le|mi|ere|erli|erle)?|lev(?:a|ali|ale|are|arli|arle)|separ(?:a|ali|ale|are|arli|arle)|scart(?:a|ali|ale|are)|infil(?:a|ali|ale|are)|vanno|vadano|move|moving|delete|remove|throw|trash|discard|archive|get rid|verschieb\w{0,3}|lösch\w{0,3}|entfern\w{0,3}|déplac\w{0,3}|supprim\w{0,3}|jett?e\w{0,2}|"
                    r"borr\w{1,3}|muev\w{1,4}|muév\w{1,5}|elimín\w{1,4}|mova\w{0,2}|mover|apag\w{1,3})\b|"
                    r"\b(?:met+(?:i|ili|ile|imi|imeli|imele|ere|erli|erle|ete|iamo|iamoli)|put|leg\w{0,2}|mets|pon\w{0,4})\b[^,;:.\n]{0,70}?\b(?:in|nel|nella|nell['’]|dentro|da parte|a parte|via|altrove|into|aside|away|weg|dans|en|em)\b", _I)
_CE_LO_METTE = re.compile(r"\b(?:met+ici|met+erci|aggiungi(?:ci|li|le)?|inserisci(?:ci|li|le)?|scrivici|elenca(?:li|le)?|includi|add|include|list)\b", _I)
_GUARDA = re.compile(r"\b(?:guard(?:a|ami|are|ate|ali|ale)|cerc(?:a|ami|are|ali|ale)|trov(?:a|ami|are|ali|ale)|controll(?:a|ami|are|ali|ale)|verific(?:a|are|ali|ale)|legg(?:i|imi|ere|ili|ile)|apri(?:li|le|mi)?|ved(?:i|ere|iamo)|dimmi|dirmi|sapere|quali?|quant[ie]|look|find|check|read|open|tell\sme|show|which|see|"
                     r"schau\w{0,2}|such\w{0,2}|prüf\w{0,2}|lies|regard\w{0,2}|cherch\w{0,2}|vérifi\w{0,2}|lis|busc\w{1,2}|mira\w{0,2}|revis\w{1,2}|procur\w{1,2}|verifi\w{1,3})\b", _I)
_ALTRO = re.compile(r"\b(?:rinomin(?:a|ali|ale|are)|stamp(?:a|ali|ale|are)|convert\w{1,4}|unisci\w{0,2}|unire|copi(?:a|ali|ale|are)|traduc\w{1,3}|cre(?:a|ami|are)|fam+i|fai|fare|prepar(?:a|ami|are)|mand(?:a|agli|ale|ami|are)|invi(?:a|agli|ale|are)|allega\w{0,3}|compil\w{1,4}|calcol\w{1,4}|sommami|somma|"
                    r"rename|print|convert|merge|copy|translate|create|make|prepare|draft|write|send|attach|erstell\w{0,2}|mach\w{0,2}|sende\w{0,2}|crée\w{0,2}|fais|faites|envoi\w{0,3}|haz\w{0,2}|crea\w{0,2}|envía\w{0,3}|faça\w{0,2}|cri[ae]\w{0,2}|envi[ae]\w{0,2})\b", _I)
_FA = re.compile(r"\b(?:scriv(?:i|imi|ere|iamo|ete|ici)|fam+i|fam+ene|fai|fanne|cre(?:a|ami)|prepar(?:a|ami)|serve|servono|vorrei|voglio|write|make|create|prepare|draft|need|want|schreib\w{0,2}|fais|haz\w{0,2}|faça)\b", _I)
_UNO_NUOVO = re.compile(r"\A[\s,;:]{0,4}(?:(?:e|ed|poi|anche|and|then|also|und|dann|et|puis|y|luego|depois|infine|quindi|mentre|invece)\s){0,3}(?:un|una|uno|la|il|le|i|due|nel|nella|sul|sulla|per la|per il|a|an|the|in the|ein|eine|im|la|le|une|el|los|uma|o)\s(?:\w{2,14}\s){0,2}?(?P<che>[\w-]{3,20})", _I)
_TAGLI = re.compile(r"[,;:]\s{1,2}|\s(?=(?:e|ed|poi|and|then|und|dann|et|puis|y|luego|depois|quindi|infine|mentre|but|ma)\s)", _I)
_RIMANDA = re.compile(r"\b(?:quell[ie]|quest[ie]|quei|loro|stess[ie]|ognun[oa]|ciascun[oa]|l['’]elenco|la lista|them|those|these|each|the list|\w{2,14}r(?:li|le|ne)|rifalli|rifalle|sie|diese|alle|les|ceux|celles|chacune?|ellos|ellas|estos|estas|eles|elas|estes|cada)\b", _I)


def _genere(t: str) -> str:
    """Che cosa si fa in quel pezzo."""
    f, l_ = _FOGLIO.search(t), _LETTERA.search(t)
    if f or l_:
        return "foglio" if f and (not l_ or f.start() < l_.start()) else "lettera"
    if _SCRIVE_A.search(t):
        return "lettera"
    if _CE_LO_METTE.search(t):   # «mettici anche quelli scaduti»: continua il documento di prima
        return ""
    if _MUOVE.search(t):
        return "sposta"
    if _SCRITTO.search(t):
        return "lettera"
    return "guarda" if _GUARDA.search(t) else "altro" if _ALTRO.search(t) else ""


def _comincia(c: str, ultimo: list) -> bool:
    """Con queste parole comincia un'altra cosa da fare? «…, fammi un foglio» sì; «per ognuno scrivi chi è» e «i corsi già scaduti» continuano quella di prima."""
    if not ultimo[0]:   # «Con quelli ancora validi, fammi un foglio»: le parole prima sono le sue
        return False
    g = _genere(c)
    if g in ("foglio", "lettera"):
        return bool(_FA.search(c) or _SCRIVE_A.search(c) or (m := _UNO_NUOVO.match(c)) and _genere(m[0]) == g)
    return g in ("sposta", "altro") or g == "guarda" and bool(re.match(r"[\s,;:]{0,4}(?:(?:e|ed|poi|and|then)\s){0,2}(?:mi\s)?(?:guard|cerc|trov|control|verific|legg|apri|dimmi|look|find|check|read|tell)", c, _I))


def pezzi(chiesto) -> list[tuple[str, str]]:
    """[(genere, parole)], nell'ordine in cui li dice."""
    fuori: list[list] = []
    for frase in re.split(r"(?<=[.!?])\s{1,9}|\n|;", str(chiesto or "")[:6000])[:120]:
        if not frase.strip():
            continue
        tagli, da = [m.start() for m in _TAGLI.finditer(frase)][:200], len(fuori)
        for a, b in zip([0, *tagli], [*tagli, len(frase)]):
            c = frase[a:b]
            if not c.strip():
                continue
            if len(fuori) == da or _comincia(c, fuori[-1]):
                fuori.append([_genere(c), c.strip()])
            else:
                fuori[-1][1] += c
                fuori[-1][0] = fuori[-1][0] or _genere(c)
    return [(g, t) for g, t in fuori]


def di(chiesto, che: str) -> tuple[str, list[tuple[str, str]]]:
    """(le parole su quel documento, i pezzi prima dal piu' vicino fino a uno spostamento o a un altro lavoro). Se quel documento non lo nomina: ("", tutto quello che non e' uno spostamento)."""
    tutti, suoi, dentro = pezzi(chiesto), [], False
    for g, t in tutti:
        dentro = g == che or dentro and not g   # «Chiedi di rifare quelli scaduti», dopo «Scrivi al centro»: parla ancora della lettera
        if dentro:
            suoi.append(t)
    if not suoi:
        return "", [x for x in reversed(tutti) if x[0] not in ("sposta", "altro", "foglio" if che == "lettera" else "lettera")]
    prima = []
    for g, t in reversed(tutti[:next(i for i, x in enumerate(tutti) if x[0] == che)]):
        if g in ("sposta", "altro"):
            break
        prima.append((g, t))
        if g == "foglio" or g == "lettera":
            break
    return "\n".join(suoi), prima


def rimanda(testo) -> bool:
    return bool(_RIMANDA.search(str(testo or "")[:3000]))
