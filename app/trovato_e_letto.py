"""«Sul display lampeggia AL 07, il libretto è un PDF e sta nei Download: che vuol dire, e che cosa posso fare io?» (1/1/2027, con un'AI vera): Jack ha cercato «AL 07», ha trovato il libretto giusto, e non l'ha aperto.
Ha risposto a memoria (due ore di attesa invece di 45 minuti) e in fondo ha chiesto se doveva leggerlo. Al «sì» ha detto che di libretti non ne aveva trovati.
Se quello che la ricerca trova e' un documento solo, e l'utente vuole sapere che cosa c'e' scritto, l'app lo apre subito: la risposta nasce da li'. Solo regole, sul server."""
from __future__ import annotations

import re

from . import da_un_file, documento_detto, estranei, lavoro_pc, parole_vicine
from .quale_riga import liscio

_SI_LEGGE = re.compile(r"(?i)\.(?:pdf|docx?|odt|rtf|txt|md|pages)$")
_DENTRO_UNO = re.compile(r"(?m)^C'E' SCRITTO DENTRO questo documento(?:, ma non ho fatto in tempo a guardarli tutti)?:\n- (.{1,300}?), \d\d/\d\d/\d{4}")
_NOME_UNO = re.compile(r"^Trovati 1 con «[^»]{1,200}» in [^\n]{1,300}:\n- (.{1,300}?) — ")
_CHIEDE = re.compile(r"\?|\b(?:mi dici|dimmi|mi sai dire|mi spieghi|spiegami|fammi sapere|vorrei sapere|non (?:capisco|ho capito)|tell me|explain)\b")
# «Dove sta il contratto?», «trovami il libretto», «in quale documento c'è scritto…»: il documento, e non quello che dice
_QUALE_E_DOVE = re.compile(r"^(?:\w+ ){0,6}?(?:dove\b|dov'|in (?:quale|che) (?:file|documento|cartella|foglio)|quale (?:file|documento)|trovami|cercami|trova|cerca|ce l'ho|esiste|where|which|find)\b")
_E_POI = re.compile(r"\b(?:e|poi) (?:dimmi|mi dici|spiegami|mi spieghi|che cosa|cosa|quanto|quando|come|tell me|what|how)\b")


def quale(stato: dict, azione: str, testo) -> str:
    """Il documento da aprire adesso, o "". `testo` = quello che ha risposto la ricerca."""
    chiesto, t = str(estranei.chiesto(stato) or "")[:6000], str(testo or "")
    if azione != "cerca" or not t or stato.get("modo") == "piano" or lavoro_pc.c_e_scritto(chiesto) or parole_vicine.non_lo_sa(chiesto):
        return ""
    piano = liscio(chiesto)
    if not _CHIEDE.search(piano) or _QUALE_E_DOVE.search(piano) and not _E_POI.search(piano) or not documento_detto._serve_dentro(chiesto, 0, 0):
        return ""
    dentro, nome = _DENTRO_UNO.search(t), _NOME_UNO.search(t)
    trovati = {m[1].strip() for m in (dentro, nome) if m}
    if len(trovati) != 1 or "SCRITTO DENTRO" in t and not dentro:   # uno per il nome e un altro per quello che c'e' scritto: sceglie l'AI
        return ""
    dove = trovati.pop()
    corto = re.split(r"[\\/]", dove)[-1].lower()
    gia = {re.split(r"[\\/]", str(d))[-1].lower() for d in stato.get("documenti_letti") or ()}
    return dove if _SI_LEGGE.search(dove) and da_un_file.si_legge(dove) and corto not in gia else ""


def detto(cercata, dove: str) -> str:
    return f"\n(Dall'app: «{str(cercata or '')[:80]}» sta solo in «{dove}», e l'ho gia' aperto. Rispondi con quello che c'e' scritto qui sopra, coi suoi numeri, e non con quello che sai tu: non chiedere se deve essere letto.)"
