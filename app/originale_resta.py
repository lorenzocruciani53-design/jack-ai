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
_QUELLO_E_BASTA = rf"(?:quell[oa] {_DI_ADESSO}|quell[oa] vecchi\w|(?:il|la) vecchi[oa])"
_UN_ALTRO_FILE = re.compile(r"\b(?:(?:file|documento|word|pdf|copia|versione) (?:nuov\w|divers\w|a parte|separat\w)|(?:nuov\w|altr\w|seconda|un') (?:file|documento|copia|versione)|una copia|(?:in|per l')\s?archivio|altro nome|nome (?:nuovo|diverso)|new (?:file|copy|version)|copy)\b")
_RESTA = (r"(?:cosi com\W?e|com\W?e(?:ra)?\b|cosi com\W?e(?:ra)?|(?:non|senza) (?:\w{2,5} ){0,2}(?:tocc|cambi|modific|rovin|sovrascriv|perd)\w*|lasci\w+|tien\w+|tener\w*|conserv\w+|mi serv\w+|ci serv\w+|deve restare|rest(?:a|i|are)\b|rimang\w+|riman\w+|intatt\w|"
          r"don'?t (?:touch|change)|keep|leave|untouched|as it is)")
_legame = lambda q: rf"\b{q}\b[^.;\n]{{0,70}}?\b{_RESTA}|\b{_RESTA}[^.;:\n]{{0,25}}\b{q}\b"  # noqa: E731
_VUOLE = re.compile(_legame(_QUELLO) + r"|\b(?:senza|non) (?:\w{2,5} )?(?:sovrascriver|sostituir)\w* (?:il (?:file|documento|foglio|vecchio|word)|l'(?:original|excel))|\b(?:salv\w+|fa\w+) (?:\w+ )?con un altro nome\b|\bsave (?:it )?(?:as|under) (?:a )?(?:new|another|different)\b")
_VUOLE_SE = re.compile(_legame(_QUELLO_E_BASTA))
_COPIA_E_CAMBIA = re.compile(r"\b(?:fa\w*|prepar\w*|crea\w*|make) (?:\w{2,4} )?una copia\b(?! (?:di (?:sicurezza|riserva|backup|scorta)|(?:in|nell'|per l')\s?archivio|(?:in|nella|nell'|sul|sulla|dentro)\b))[^.;\n]{0,60}\b(?:e|and|dove|con)\b[^.;\n]{0,30}\b(?:cambi|modific|togli|aggiung|corregg|sostitu|aggiorn|lavor|chang|edit|remov|updat)\w*")
_NELLA_COPIA = re.compile(r"\b(?:nella|sulla|quella|la|the|dalla) cop(?:ia|y)\b|\bin quella\b")
_COPIATO = re.compile(r"Copiat\w in (.{1,300}?): 1\b.{0,120}?«([^»]{1,200})»")
_MODIFICA = ("cambia_testo", "sposta_righe", "foglio", "scrivi")
_SI = ("true", "si", "sì", "1")
_TIPI = (".docx", ".docm", ".odt", ".xlsx", ".xlsm", ".ods", ".txt", ".md", ".csv", ".rtf", ".pptx")


def vuole(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return bool(_VUOLE.search(piano) or _COPIA_E_CAMBIA.search(piano) or _UN_ALTRO_FILE.search(piano) and _VUOLE_SE.search(piano))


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


def forte(chiesto) -> bool:
    """«L'originale non toccarlo», «cambialo nella copia»; non solo «fanne una copia e cambia la data»."""
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return bool(_VUOLE.search(piano) or _NELLA_COPIA.search(piano) or _UN_ALTRO_FILE.search(piano) and _VUOLE_SE.search(piano))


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
