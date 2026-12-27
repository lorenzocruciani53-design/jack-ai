"""«Poi scrivimi la lettera in Word per la ditta che costa meno», e la lettera non nasce (AI vera, 27/12/2026).

Fatto il foglio Excel, l'AI ha risposto «Adesso crea la lettera in Word per la ditta che offre il prezzo piu' basso…» e si e' fermata li': l'utente legge un lavoro finito, e la lettera non c'e'.
- manca():  la richiesta (la tappa in corso, o tutta quando non e' a tappe) chiede con le sue parole di fare un documento Word, in questo lavoro di documenti Word non ne e' nato nessuno, e la risposta
            non dice che non l'ha fatto ne' gli chiede qualcosa: glielo si dice una volta, con lo strumento;
- verita(): se risponde lo stesso come se niente fosse, l'utente lo sa.
Solo quando «Word» e' detto chiaro, e solo se va fatto: «apri la lettera in Word che ho sul desktop» parla di un file che c'e' gia', e «scrivimi due righe per Anna» si puo' scrivere in chat.
Se ha scritto dentro a un programma (magari proprio Word, sullo schermo) non si sa: tace. Solo regole. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import azioni_pc, pc_pagina

_FRASI = re.compile(r"(?<=[.!?;])\s{1,40}|\n{1,40}")   # non il punto di «.docx»
# «scrivimi la lettera in Word», «fammi … e una lettera in Word», «prepara un documento Word», «mi serve un file .docx»
_VA_FATTO = re.compile(r"\b(?:scriv\w{1,6}|fa(?:i|mmi|cci|mmene|tem[ie])?|prepar\w{1,6}|cre[ai]\w{0,5}|gener\w{1,5}|stend\w{1,5}|butt\w{1,3} giu|mi serv\w{1,4}|ho bisogno|vorrei|voglio|write|make|create|prepare|draft|i need|"
                       r"schreib\w{0,3}|erstell\w{0,3}|redige\w{0,2}|ecri\w{0,3}|escrib\w{0,3}|escrev\w{0,3}|haz(?:me)?|faz(?:\w{0,3})?)\b")
_IN_WORD = re.compile(r"\b(?:in|su|con|formato|in formato|file|documento|un|il|as|a|in a|als|en|em|(?:documento|file|lettera|testo) di)\s(?:documento\s|file\s|un\s|a\s)?(?:microsoft\s)?word\b|\.docx?\b")
# «apri il file Word che ho sul desktop», «nella lettera in Word che c'e' nei Documenti», «il documento Word di ieri»: c'e' gia'
# «gli appunti, che sono i file di testo e quelli di Word, in una cartella Appunti»: sono i suoi file, da spostare (visto sulle richieste vere, 27/12/2026)
_C_E_GIA = re.compile(r"\b(?:quell[ie]|(?:i|gli|le|dei|degli|delle|tutti i|tutte le|questi|queste)\s(?:file|documenti|lettere|testi)|files|documents)\s(?:(?:di|in|fatti con|fatti in|scritti in)\s)?word\b|"
                      r"\bword\b(?:\s[^\s.!?;,:]{1,14}){0,2}?\s(?:che (?:ho|c['’ ]?e|ce|sta|si chiama|trovi|ti ho|avevo|abbiamo)|gia|esistente|allegat\w|aperto|che e)\b|\bword\sdi (?:ieri|prima|stamattina|oggi)\b|"
                      r"\b(?:apri\w{0,3}|aprimi|leggi\w{0,3}|guarda\w{0,3}|controlla\w{0,3}|correggi\w{0,3}|modifica\w{0,3}|cambia\w{0,3}|aggiorna\w{0,3}|rinomina\w{0,3}|sposta\w{0,3}|stampa\w{0,3}|open|read|edit|fix|print)\b[^.!?;\n]{0,60}\bword\b|"
                      r"\b(?:nel|nella|dal|dalla|sul|sulla|del|della|quel|quella|questo|questa|that|this|from the|in the)\s(?:\w{2,14}\s){0,2}(?:in\s)?word\b")
# la risposta dice da se' che non c'e', o che non e' riuscita
_LO_DICE = re.compile(r"\bnon\s(?:ho|l['’ ]?ho|sono riuscit\w|riesco|posso|e stat\w)\b[^.!?\n]{0,60}\b(?:letter\w|document\w|word|fogli\w|excel|scritt[oa]|creat[oa]|fatt[oa])\b|\b(?:manca|resta|rimane)\b[^.!?\n]{0,40}\b(?:letter\w|document\w|word|fogli\w|excel)\b|"
                      r"\b(?:haven['’ ]?t|have not|couldn['’ ]?t|could not|unable)\b[^.!?\n]{0,60}\b(?:letter|document|word|file|sheet|spreadsheet|excel)\b")
_SCRIVONO = ("pc_scrivi", "pc_incolla", "pc_tasti", "pc_passi", "pc_browser_scrivi", "pc_file_scrivi", "pc_documento")
_IN_TESTA = re.compile(r"\W{0,4}(?:e\s|ed\s|and\s|poi\s){0,2}(?:un['’]\s?|un[ao]?\s|l[ae]\s|il\s|an?\s|the\s)(?:[^\W\d_]{2,14}\s){1,2}?(?:in\s|di\s|con\s)?word\b")
_E_WORD = re.compile(r"wordprocessingml|msword|opendocument\.text|^word\b|\.(?:docx?|odt|rtf)\b", re.I)


_E_EXCEL = re.compile(r"spreadsheetml|ms-excel|opendocument\.spreadsheet|text/csv|^excel\b|\.(?:xlsx?|ods|csv)\b", re.I)
_FOGLIO_EXCEL = re.compile(r"\b(?:fogli[oa]|tabella|file|documento|sheet|spreadsheet|tabelle|tabla|feuille|hoja|folha)\s(?:di\s|in\s|su\s|de\s)?excel\b|\bexcel\s(?:file|sheet|spreadsheet|table)\b|\bexcel\b")


def _come_word(t: str) -> str:
    """La frase del foglio Excel, letta con le stesse regole di Word: «un foglio Excel con…» = «un file word con…»."""
    return _FOGLIO_EXCEL.sub("file word", re.sub(r"\bword\b|\.docx?\b", " ", t)).replace("file file word", "file word").replace(".xlsx", ".docx")


def _lo_chiede(chiesto, tipo: str = "word") -> str:
    """La frase in cui chiede di fare un documento Word, o un foglio Excel. "" = non lo chiede, o parla di uno che c'e' gia'."""
    if not isinstance(chiesto, str):
        return ""
    for frase in _FRASI.split(chiesto[:6000]):
        t = pc_pagina.piano(frase[:600])
        t = _come_word(t) if tipo == "excel" else t
        m = _IN_WORD.search(t)
        if m and (_VA_FATTO.search(t[:m.start()]) or _IN_TESTA.match(t)) and not _C_E_GIA.search(t):   # in testa: la tappa «Una lettera in Word per il Centro…», tagliata da «fammi un foglio…, e una lettera…»
            return " ".join(frase.split())
    return ""


def _nato(stato: dict, tipo: str = "word") -> bool:
    """In questo lavoro quel documento e' nato, o Jack ha scritto dentro a un programma (e allora non si sa)."""
    e_lui = _E_WORD if tipo == "word" else _E_EXCEL
    if tipo == "excel" and (stato.get("messi_sul_pc") and any(_E_EXCEL.search(str(k)) for k in stato["messi_sul_pc"]) or any(
            isinstance(f, (list, tuple)) and len(f) == 3 and (f[0] == "pc_foglio" or f[0] in ("pc_file_cambia", "crea_file") and re.search(r"(?i)excel|\.?(?:xlsx?|csv|ods)\b", str(f[1])[:20_000])) and not str(f[2]).lstrip().startswith(("Errore", "NON ")) for f in stato.get("fatti_pc") or ())):
        return True   # ha lavorato su un foglio che c'era gia', o l'ha convertito
    if any(e_lui.search(str(k)) for k in stato.get("creati_qui") or ()):
        return True
    scritti = stato.get("scritti_qui") or {}
    if any(e_lui.search(str(k)) or isinstance(v, dict) and e_lui.search(str(v.get("file") or "")) for k, v in scritti.items()):
        return True
    return any(isinstance(f, (list, tuple)) and len(f) == 3 and f[0] in _SCRIVONO for f in stato.get("fatti_pc") or ())


def _mancano(stato: dict, risposta, chiesto) -> list[tuple[str, str]]:
    if not isinstance(risposta, str) or _LO_DICE.search(pc_pagina.piano(risposta[:4000])):
        return []
    return [(tipo, frase) for tipo in ("excel", "word") if (frase := _lo_chiede(chiesto, tipo)) and not _nato(stato, tipo)]


def manca(stato: dict, risposta, chiesto) -> str:
    """Detto a Jack prima che risponda. "" = va bene cosi'."""
    if not (tutti := _mancano(stato, risposta, chiesto)) or azioni_pc.domanda_vera(risposta):
        return ""
    chi = " e ".join({"word": "un documento Word", "excel": "un foglio Excel"}[t] for t, _f in tutti)
    come = " e ".join(f"«formato»: «{t}»" for t, _f in tutti)
    return (f"L'utente ha chiesto anche {chi} («{tutti[0][1][:300]}»), e in questo lavoro non {'l’hai creato' if len(tutti) == 1 else 'li hai creati'}: quel pezzo non e' fatto, e te l'ha gia' chiesto, non serve il suo permesso. "
            f"Fallo adesso con crea_file, {come}, con dentro tutto quello che deve contenere, e poi rispondi. Se ti manca un dato che sa solo lui, chiedigli quello.")


def verita(stato: dict, risposta, chiesto) -> str:
    """Gliel'hanno detto, e risponde come se niente fosse."""
    return "\n\n".join({"word": "Attenzione: il documento Word che avevi chiesto non l'ho creato.", "excel": "Attenzione: il foglio Excel che avevi chiesto non l'ho creato."}[t] for t, _f in _mancano(stato, risposta, chiesto))
