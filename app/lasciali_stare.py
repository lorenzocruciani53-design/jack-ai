"""«Copiamelo», e l'AI spostava; «i file che ci sono già lasciali stare», e ci aggiungeva due righe inventate (1/1/2027).

- copia(): chi ha chiesto una copia non si trova la cartella di partenza vuota: «sposta» diventa «copia»;
- fermo(): ha detto di non toccare i file che ci sono gia': chi ne vuole cambiare uno che lui non ha nominato si ferma, una volta per file.
Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

# Il verbo, non «una copia di sicurezza» e «la copia della carta d'identità»
_COPIA = re.compile(r"\b(?:copi(?:ami|amel[oiae]|amene|al[oiae]|are|arl[oiae]|armel[oiae]|ate|atel[oiae])|ricopi(?:a|ami|al[oiae]|are)|duplica(?:mi|l[oiae]|re)?|kopier\w{0,3}|copiez?[- ](?:les?|moi)|copia(?:me|melos?))\b"
                    r"|(?:\A|[,.;:!?]\s?|\b(?:e|poi|mi|e poi|ora|adesso|per favore|and|please|then) )(?:copia|copy|copie) (?=(?:i|il|le|lo|la|gli|l'|tutt\w|quell\w|quest\w|nell\w|sull\w|in|su|solo|solamente|anche|the|them|it|all|these|those|les?|los|las) ?)")
# ha detto anche di portarli via di li': allora non si sa
_SPOSTA = re.compile(r"\b(?:spost\w*|lev(?:a|al[oaie]|ami|are|arl[oaie])\b|spari\w*|non lasciar\w*|mett(?:i|il[oaie]|imel[oaie]|ere|erl[oaie])\b|raggrupp\w*|sistem\w*|divid\w*|separ(?:a|al[oaie]|ale|are)\b|smist\w*|organizz\w*|raccogl\w*|muov\w*|trasfer\w*|archivi\w*|riordin\w*|ordin(?:a|ami|ali)\b|svuot\w*|togli\w*|tolt\w*|elimin\w*|cancell\w*|taglia\w*|porta\w* via|move\w*|cut|remove|verschieb\w*|deplac\w*|mueve\w*)")
# I FILE che ci sono gia': «le opere che ci sono già lasciale stare», «quelli già segnati non toccarli» sono righe dentro al file che va cambiato
_NON_TOCCARE = re.compile(r"\b(?:file|documenti|foto|cartelle|files|documents|photos)\b[^.;\n]{0,45}\b(?:c(?:i |')?(?:sono|stanno|erano) gia|gia (?:li|presenti|ci sono)|ho gia|ci sono|esistono gia|already (?:there|exist\w*))\b[^.;\n]{0,25}"
                          r"\b(?:lascial[ie]|lascia(?:re|mel[ie])?\b[^.;\n]{0,12}\b(?:stare|cosi|come)|non (?:me )?(?:l[ie] )?(?:tocc\w+|cambi\w+|modific\w+)|non vanno toccat\w|leave|don'?t touch)"
                          r"|\bnon (?:toccare|cambiare|modificare) (?:i|gli altri|nessun|quei|altri) (?:file|documenti)\b")
_UNA_COPIA = re.compile(r"\b(?:fa(?:i|mmi|mmene|re|cci)|crea(?:mi)?|make) (?:una |due |a |un'altra )?cop(?:ia|ie|y|ies)\b(?:[^.;\n]{0,80}?\b(?:e|and) (?:poi )?(?:metti(?:la|le|mela|mele)?|put (?:it|them))\b)?")
_CAMBIA = ("cambia_testo", "correggi", "riscrivi", "traduci", "sposta_righe", "rinomina")
_SI = ("true", "si", "sì", "1")


def copia(a: dict, intera) -> tuple[dict, str]:
    """(la chiamata, quello che si dice all'AI)."""
    detto = liscio(str(intera or "")[:8000])
    if a.get("azione") != "sposta":
        return a, ""
    senza = _UNA_COPIA.sub(" ", detto)   # «fai una copia e mettila sul desktop»
    altro = re.search(r"\b(?:foto|immagini|file|documenti|cartell\w|foglio|ricevut\w|fattur\w)\b.*\b(?:foto|immagini|file|documenti|foglio|ricevut\w|fattur\w)\b", detto)   # parla di due cose: la copia puo' essere dell'altra
    if not (_COPIA.search(detto) or senza != detto and not altro) or _SPOSTA.search(senza):
        return a, ""
    return {**a, "azione": "copia"}, " (L'utente ha chiesto una copia: li ho copiati, e dov'erano ci sono ancora.)"


def _file(a: dict) -> list[str]:
    voci = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    return [str(x) for x in voci if x]


def _nominato(file: str, detto: str) -> bool:
    nome = liscio(re.split(r"[\\/]", file)[-1])
    corto = re.sub(r"\.[a-z0-9]{1,5}$", "", nome)
    return bool(nome) and (nome in detto or len(corto) > 3 and bool(re.search(rf"\b{re.escape(corto)}\b", detto)) or any(re.search(rf"\b{re.escape(p[:-1])}\w{{0,3}}\b", detto) for p in re.findall(r"[^\W\d_]{5,}", corto)))


def fermo(stato: dict, azione: str, a: dict, intera) -> str:
    """Il rifiuto. "" = puo'."""
    detto = liscio(str(intera or "")[:8000])
    if not (azione in _CAMBIA or azione == "foglio" and a.get("che") not in (None, "", "guarda") or azione == "scrivi" and any(str(a.get(k)).lower() in _SI or k == "cerca" and str(a.get(k) or "").strip() for k in ("in_fondo", "in_cima", "cerca"))) or not _NON_TOCCARE.search(detto):
        return ""
    fatti = " ".join(liscio(str(x.get("file") or "")) for x in stato.get("scritti_davvero") or () if x.get("nuovo"))
    for file in _file(a):
        corto = liscio(re.split(r"[\\/]", file)[-1])
        if _nominato(file, detto) or corto and corto in fatti or corto in stato.setdefault("lasciati_stare", []):
            continue
        stato["lasciati_stare"].append(corto)
        return (f"NON FATTO: l'utente ha detto di lasciar stare i file che ci sono già, e «{re.split(r'[\\/]', file)[-1]}» non l'ha chiesto lui. Non cambiarlo e non aggiungerci niente: vai avanti con quello che ha chiesto. "
                "Solo se l'ha chiesto davvero, con altre parole, rifai questa stessa chiamata.")
    return ""
