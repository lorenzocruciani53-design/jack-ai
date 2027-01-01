"""«Fammelo in un file nuovo, che quello di adesso mi serve per l'archivio così com'è» (1/1/2027).

Provando Jack con un'AI vera: aveva riscritto sopra allo statuto, e l'originale era finito nel Cestino. Quando l'utente dice che quello di prima deve restare, le modifiche vanno in una copia, e la copia la fa l'app.
- vuole():   lo ha detto proprio (non basta «un file nuovo»: «segna la spesa in spese.xlsx e il totale mettilo in un file nuovo» cambia anche spese.xlsx);
- nuovo():   come si chiama la copia;
- cambia():  questa chiamata cambierebbe un file che c'era gia'?
Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_DI_ADESSO = r"(?:di (?:adesso|ora|prima|partenza|oggi)|attual\w|vecchi\w|original\w|che (?:c'e|ho|abbiamo)(?: gia| adesso| ora)?)"
# «L'originale», «il file di adesso»: e' il file. «Quello di adesso» puo' essere un prezzo: conta solo se si parla anche di un file nuovo, di una copia, dell'archivio
_QUELLO = rf"(?:l'?original(?:e|i)\b|(?:il file|il documento|il word|l'excel|il foglio|la versione|la lettera|il contratto) {_DI_ADESSO}|il vecchio (?:file|documento|word|foglio)|the (?:original|old|current)(?: one| file| version)?)"
_QUELLO_E_BASTA = rf"(?:quell[oa] {_DI_ADESSO}|(?:il|la) mi[oa](?! \w*(?:copia|nuov))|quell[oa] vecchi\w|(?:il|la) vecchi[oa](?=[ ]?(?:$|[.,;:!?)]| (?:lasci|tien|ten|non|mi|ci|deve|dev|resta|rest|cosi|conserv|com|lo|la|va)\w*)))"
_UN_ALTRO_FILE = re.compile(r"\b(?:(?:file|documento|word|pdf|copia|versione) (?:nuov\w|divers\w|a parte|separat\w)|(?:nuov\w|altr\w|seconda|un') (?:file|documento|copia|versione)|una copia|un'?altr[oa] uguale|(?:in|per l')\s?archivio|altro nome|nome (?:nuovo|diverso)|new (?:file|copy|version)|copy)\b")
_TOCCA = r"(?:tocc|cambi|modific|rovin|sovrascriv|perd|sostitu|touch|chang)"
# Il file prima, il verbo dopo: il verbo deve parlare di lui («lascialo», «non toccarlo», «mi serve»). «Il contratto che ho ha la data sbagliata, mettici 3 marzo e lascia tutto il resto» vuole cambiare proprio quello (1/1/2027)
_RESTA_LUI = (rf"(?<!\bil )(?:(?:non|senza) (?:\w{{2,5}} )?{_TOCCA}\w*(?:lo|la)\b|non (?:me |ce )?(?:lo|la) (?:\w{{2,8}} )?{_TOCCA}\w*|non (?:va|deve|si|dev'essere) (?:\w{{2,8}} )?{_TOCCA}\w*|(?:lascia|lasciar|lasciate|lasciami|tieni|tienimi|tener|tenete|tengo|conserva|conservar|conservami|mantieni|mantener)(?:me|te|ce)?l[oa]\b(?! (?:in (?:formato|word|pdf|excel|una|due)|di (?:una|due)|vuot|apert|chius|bianc))|"
              r"(?<!non )(?<!non ce )(?:mi|ci) serv\w+|(?:lo|la) (?:voglio|vorrei|vogliamo|devo|dobbiamo|tengo|teniamo) (?:tener|conserv)?\w*|(?:voglio|vorrei|devo) (?:tener|conserv)\w+|(?:deve|dovrebbe|ha da) (?:restar|rimaner)\w*|(?:resta|resti|restare|rimane|rimanga|rimanere) (?:com\W?e|cosi|intatt|dov\W?e|in archivio|nell'archivio|quell)\w*|cosi com\W?e|intatt\w|"
              r"(?:keep|leave) it|don'?t (?:touch|change) it|must stay|untouched|as it is)")
_LASCIA = rf"(?:(?:non|senza) (?:\w{{2,5}} ){{0,2}}{_TOCCA}\w*(?: (?:proprio|mai|direttamente|assolutamente))?|(?:lascia|lasciar|lasciam|lasciate|tieni|tienim|tener|tenete|conserv|mantieni|mantener)\w*(?: (?:anche|pure|sempre|comunque|stare|intatt\w|cosi|com'e))*|keep|leave|don'?t (?:touch|change)|without (?:touch|chang)ing)"
# «Non farlo sullo stesso file», «non toccare proprio l'originale»: col «non» davanti e' il contrario, e si guarda la frase da capo fino li' (1/1/2027)
_NIENTE_COPIE = re.compile(r"\b(?:non|senza|niente|no) (?!(?:ce |ne |ci )?(?:ho|hai|abbiamo|avevo|esist\w+|sono|trovo)\b)(?:\w{2,6} ){0,2}(?:copi[ae]\b(?! (?:ugual|identic|complet|esatt|co[nil]))|cop(?:y|ies)\b|copiar\w*\b(?! (?:i|gli|anche|quell\w+|nomi|cognomi|dati)\b))|"
                           r"(?:^|[.,;:!?\n]|\b(?:ma|pero|anzi)\b|\be (?=(?:scrivi|lavora|salva|fai|fa|modifica|cambia|correggi|usa|metti|togli)(?:l[oaie])?\b))(?:(?!\b(?:non|senza|mai|ne|nemmeno|neanche|nessun\w*|evit\w+|invece|anziche|piuttosto|guai|vietato)\b)[^.,;:!?\n]){0,100}?"
                           r"(?:\b(?:sullo|nello|dallo) stesso (?:file|documento|word|foglio)\b(?! (?:c'e|ci|ho|hai|abbiamo|trov\w+|sono|sta|stanno|compa\w+)\b)|\b(?:cambi|modific|corregg|aggiorn|sovrascriv|sistem|us|tien|ten)\w* (?:\w+ )?lo stesso file\b|"
                           r"\b(?:direttamente|proprio) (?:sull'|nell'|dall'|sul |nel |dal )original\w+|\b(?:cambi|modific|corregg|aggiorn|sovrascriv|sistem|tocc|us|lavor|anonimizz|rend)\w* (?:pure |anche )?(?:direttamente|proprio) (?:l'|il |la )?original\w+)(?! (?:(?!(?:e|che) )\w+ )?(?:no|non|mai)\b)|"
                           r"\blasciami solo quell")
_NOME = r"(?:[^.;\n]|\.(?=\w))"   # «una copia di contratto.docx e lì…»: il punto del nome non chiude la frase


def _legame(q: str, testo: str) -> bool:
    """Il file e «deve restare» stanno insieme, e fra l'uno e l'altro non c'e' un'altra cosa: «il foglio di adesso: la domenica lasciala vuota»."""
    if re.search(rf"\b{_LASCIA} {q}", testo):
        return True
    for m in re.finditer(rf"\b{q}({_NOME}{{0,70}}?)(?<![\w'])({_RESTA_LUI})", testo):
        donna = re.match(r"(?:la|quella) ", m[0])
        suo = re.search(r"l([oa])$", m[2].split(" ")[0]) or re.match(rf"non (?:me |ce )?l([oa]) ", m[2]) or re.search(r"l([oa])$", m[2])
        if suo and (suo[1] == "a") != bool(donna) or re.search(r"(?:^|[ ,:])(?:il|lo|la|i|gli|le|l'|un|una) ?[\w.]+(?: \w+)? $", m[1]) and not re.match(r"(?:mi|ci) serv", m[2]):
            continue
        return True
    return False


_NON_SOPRA = re.compile(r"\b(?:senza|non) (?:\w{2,5} )?(?:sovrascriver|sostituir)\w* (?:il (?:file|documento|foglio|vecchio|word)|l'(?:original|excel))|\b(?:salv\w+|fa\w+) (?:\w+ )?con un altro nome\b|\bsave (?:it )?(?:as|under) (?:a )?(?:new|another|different)\b")
_COPIA_E_CAMBIA = re.compile(rf"\b(?:fa\w*|prepar\w*|crea\w*|make|voglio|vorrei) (?:\w{{2,4}} )?(?:una copia|a copy)\b(?! (?:di (?:sicurezza|riserva|backup|scorta)|(?:in|nell'|per l')\s?archivio|(?:in|nella|nell'|sul|sulla|dentro)\b)){_NOME}{{0,60}}\b(?:e|and|dove|con)\b{_NOME}{{0,30}}\b(?:cambi|modific|togli|aggiung|corregg|sostitu|aggiorn|lavor|chang|edit|remov|updat|alza|abbass|aument|mett)\w*")
_NELLA_SUA_COPIA = re.compile(rf"\b(?:copia|duplica)\w*\b{_NOME}{{1,90}}\b(?:nella|sulla|dalla) copia\b")
_NELLA_COPIA = re.compile(r"\b(?:nella|sulla|quella|la|the|dalla) cop(?:ia|y)\b|\bin quella\b")
_COPIATO = re.compile(r"Copiat\w in (.{1,300}?): 1\b[^«(.]{0,60}(?: ?\(.{0,900}?\))?\. «([^»]{1,200})»")   # il nome e' quello dopo la parentesi: dentro c'e' quello che c'era gia'
_MODIFICA = ("cambia_testo", "sposta_righe", "foglio", "scrivi")
_SI = ("true", "si", "sì", "1")
_TIPI = (".docx", ".docm", ".odt", ".xlsx", ".xlsm", ".ods", ".txt", ".md", ".csv", ".rtf", ".pptx")


def _ha_detto(piano: str) -> bool:
    return bool(_NON_SOPRA.search(piano) or _NELLA_SUA_COPIA.search(piano)) or _legame(_QUELLO, piano) or bool(_UN_ALTRO_FILE.search(piano)) and _legame(_QUELLO_E_BASTA, piano)


def vuole(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return not _NIENTE_COPIE.search(piano) and (_ha_detto(piano) or bool(_COPIA_E_CAMBIA.search(piano)))


def solo(p) -> str:
    return re.split(r"[\\/]", str(p or "").strip().rstrip("\\/"))[-1]


def nuovo(percorso: str) -> str:
    """«Documenti/statuto.docx» -> «Documenti/statuto (versione nuova).docx»."""
    davanti, punto, tipo = str(percorso).rpartition(".")
    return f"{davanti} (versione nuova){punto}{tipo}" if punto and "/" not in tipo else f"{percorso} (versione nuova)"


def copiato(stato: dict, azione: str, a: dict, testo) -> None:
    """La copia l'ha gia' fatta l'AI: si cambia quella, e non se ne fa un'altra."""
    di = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    if azione == "copia" and len(di) == 1 and di[0] and (m := _COPIATO.search(str(testo or ""))):
        stato.setdefault("copie_fatte", {})[liscio(solo(di[0]))] = f"{m[1].strip()}/{m[2]}"


def dove_e_andata(testo) -> str:
    """Il nome che la copia ha avuto davvero: «contratto (versione nuova).docx» c'era gia' da un altro giorno, e quella di oggi e' «… (2)» (1/1/2027)."""
    m = _COPIATO.search(str(testo or ""))
    return f"{m[1].strip()}/{m[2]}" if m else ""


def forte(chiesto) -> bool:
    """«L'originale non toccarlo», «cambialo nella copia»; non solo «fanne una copia e cambia la data»."""
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return _ha_detto(piano) or bool(_NELLA_COPIA.search(piano))


def _suo(stato: dict, file: str) -> bool:
    """Nato in questa richiesta: si puo' cambiare."""
    corto = liscio(solo(file))
    nati = [*(str(x.get("file") or "") for x in stato.get("scritti_davvero") or () if isinstance(x, dict) and x.get("nuovo")), *(stato.get("versioni_nuove") or {}).values()]
    if any(liscio(solo(n)) == corto for n in nati if n):
        return True
    for di, copia in (stato.get("copie_fatte") or {}).items():
        pezzi = [liscio(x) for x in re.split(r"[\\/]", str(file).strip()) if x]
        if corto == liscio(solo(copia)) and (corto != di or len(pezzi) > 1 and liscio(copia).replace("\\", "/").endswith("/".join(pezzi[-2:]))):
            return True
    return False


def cambia(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Il file di prima che questa chiamata cambierebbe, e deve restare. "" = si puo'."""
    if azione not in _MODIFICA or azione == "foglio" and a.get("che") in (None, "", "guarda") or not vuole(chiesto):
        return ""
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    if len(file) != 1 or not file[0] or not solo(file[0]).lower().endswith(_TIPI) or _suo(stato, file[0]):
        return ""
    if azione == "scrivi":   # uno scritto nuovo, con un nome che non c'e' ancora, non tocca niente
        corto = liscio(solo(file[0]))
        dentro = any(str(a.get(k)).lower() in _SI for k in ("in_fondo", "in_cima", "sostituisci")) or str(a.get("cerca") or "").strip()
        if not dentro and not any(liscio(solo(d)) == corto for d in stato.get("documenti_letti") or ()):
            return ""
    if liscio(solo(file[0])) in (stato.get("copie_fatte") or {}) and not forte(chiesto):
        return ""   # «fanne una copia e cambia la data»: com'era c'e' gia', nella copia
    return str(file[0])
