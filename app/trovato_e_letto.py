"""«Sul display lampeggia AL 07, il libretto è un PDF e sta nei Download: che vuol dire, e che cosa posso fare io?» (1/1/2027, con un'AI vera): Jack ha cercato «AL 07», ha trovato il libretto giusto, e non l'ha aperto.
Ha risposto a memoria (due ore di attesa invece di 45 minuti) e in fondo ha chiesto se doveva leggerlo. Al «sì» ha detto che di libretti non ne aveva trovati.
«Che cosa si deve portare alla visita?»: delle quattro cose scritte nella lettera la ricerca ne mostrava una, e Jack ha detto solo quella (2/1/2027).
Se quello che la ricerca trova e' un documento solo, e l'utente vuole sapere che cosa c'e' scritto, l'app lo apre subito: la risposta nasce da li'. Solo regole, sul server."""
from __future__ import annotations

import re

from . import da_un_file, documento_detto, estranei, lavoro_pc, parole_vicine
from .quale_riga import liscio

_SI_LEGGE = re.compile(r"(?i)\.(?:pdf|docx?|odt|rtf|txt|md|pages)$")
_DENTRO_UNO = re.compile(r"(?m)^C'E' SCRITTO DENTRO questo documento(?: \(non tutte le parole di «[^»\n]{1,200}»\))?(?:, ma non ho fatto in tempo a guardarli tutti)?:\n- (.{1,300}?), \d\d/\d\d/\d{4}")
_NOME_UNO = re.compile(r"^Trovati 1 con «[^»]{1,200}» in [^\n]{1,300}:\n- (.{1,300}?) — ")
_CHIEDE = re.compile(r"\?|\b(?:mi dici|dimmi|mi sai dire|mi spieghi|spiegami|fammi sapere|vorrei sapere|non (?:capisco|ho capito)|tell me|explain)\b")
# «Dove sta il contratto?», «trovami il libretto», «in quale documento c'è scritto…»: il documento, e non quello che dice
_QUALE_E_DOVE = re.compile(r"^(?:\w+ ){0,6}?(?:dove\b|dov'|in (?:quale|che) (?:file|documento|cartella|foglio)|quale (?:file|documento)|trovami|cercami|trova|cerca|ce l'ho|esiste|where|which|find)\b")
# «Nei Download c'è la lettera dell'ospedale. Quando deve andare, e che cosa si deve portare?»: dice dov'e', e chiede che cosa c'e' scritto (2/1/2027)
_C_E_E_CHIEDE = re.compile(r"\b(?:c'e'?|ci sono|ho|sta|stanno|trovi)\b[^?]{3,300}?[.;,:!\n-] ?(?:e |mi dici |sai )?(?:quando|quanto|quant[ie]|che cosa|cosa|che|come|a che|entro|chi|qual[ei]|perche'?|devo|dobbiamo|deve|posso)\b[^?]{2,300}\?")
_E_POI = re.compile(r"\b(?:e|poi) (?:dimmi|mi dici|spiegami|mi spieghi|che cosa|cosa|quanto|quando|come|tell me|what|how)\b")


def quale(stato: dict, azione: str, testo) -> str:
    """Il documento da aprire adesso, o "". `testo` = quello che ha risposto la ricerca."""
    chiesto, t = str(estranei.chiesto(stato) or "")[:6000], str(testo or "")
    if azione != "cerca" or not t or stato.get("modo") == "piano" or lavoro_pc.c_e_scritto(chiesto) or parole_vicine.non_lo_sa(chiesto):
        return ""
    piano = liscio(chiesto)
    if not _CHIEDE.search(piano) or _QUALE_E_DOVE.search(piano) and not _E_POI.search(piano) or not (documento_detto._serve_dentro(chiesto, 0, 0) or _C_E_E_CHIEDE.search(piano)):
        return ""
    dentro, nome = _DENTRO_UNO.search(t), _NOME_UNO.search(t)
    trovati = {m[1].strip() for m in (dentro, nome) if m}
    if len(trovati) != 1 or "SCRITTO DENTRO" in t and not dentro:   # uno per il nome e un altro per quello che c'e' scritto: sceglie l'AI
        return ""
    dove = trovati.pop()
    corto = re.split(r"[\\/]", dove)[-1].lower()
    gia = {re.split(r"[\\/]", str(d))[-1].lower() for d in stato.get("documenti_letti") or ()}
    return dove if _SI_LEGGE.search(dove) and da_un_file.si_legge(dove) and corto not in gia else ""


_LA_COSA = re.compile(r"\b(?:il|lo|la|l'|i|gli|le|un|uno|una|un'|del|dello|della|dell'|dei|degli|delle|al|allo|alla|all'|dal|dalla|dall'|nel|nella|nell'|sul|sulla|sull'|col|mio|mia|nostro|nostra|the|my|our) ?([a-z]{5,})")
_DI_TUTTI = re.compile(r"^(?:contratt|document|fogl|cartell|pagin|librett|manual|lettera|ricevut|bollett|fattur|testo|download|deskt|scrivan|prima|dopo|fine|mese|anno|giorn|settiman|volta|scadenz|data|date|parte|cosa|cose|punto|regol|condizion|clausol|articol|righe|nome|numero|prezz|cost|soldi|euro|stess|altr|"
                       r"primo|secondo|ultim|prossim|risposta|domand|motiv|modo|caso|penal|disdett|recess|pagament|rata|rate|somma|total|computer|mail|allegat|contract|document|file|letter|folder|answer)")


def di_altro(chiesto, cercata, testo) -> str:
    """La cosa di cui parla la domanda, se nel documento trovato non c'e' nemmeno nominata: «se disdico la palestra quanto pago di penale?», e la penale trovata era quella dell'affitto (1/1/2027)."""
    cosa, dentro = set(re.findall(r"[a-z]{4,}", liscio(str(cercata or "")))), liscio(str(testo or "")[:200_000])
    dette = [w for w in dict.fromkeys(_LA_COSA.findall(liscio(str(chiesto or "")[:3000]).replace("’", "'"))) if not _DI_TUTTI.match(w) and w not in cosa]
    return dette[0] if dette and not any(w[:max(4, len(w) - 2)] in dentro for w in dette) else ""


def non_parla(cosa: str, dove: str) -> str:
    return f"\n(Dall'app: ATTENZIONE, in «{dove}» non si parla mai di «{cosa}»: quello che c'e' scritto puo' essere di un'altra cosa. Prima di rispondere guarda negli altri documenti; se non c'e', dillo, e non dare questi numeri come se fossero i suoi.)"


def detto(cercata, dove: str) -> str:
    return f"\n(Dall'app: «{str(cercata or '')[:80]}» sta solo in «{dove}», e l'ho gia' aperto. Per quello che ha chiesto l'utente valgono le parole e i numeri scritti qui sopra, non quello che sai tu.)"
