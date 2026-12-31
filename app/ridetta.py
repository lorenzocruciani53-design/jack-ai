"""«In quale città vuoi cercare gli orari?», «Milano», e tornava l'elenco di prima con la stessa domanda in fondo (30/12/2026, con un'AI vera, su ucicinemas.it).

Una domanda che ha gia' avuto la sua risposta non si rifa': la risposta che la ripete non parte, e l'AI va avanti con quello che lui ha detto. Senza AI, e nel dubbio la risposta resta:
- e' la stessa di prima, o quasi, con la stessa domanda in fondo;
- o richiede la citta', e lui l'ha appena detta.
Chi chiede di ripetere, o di cambiare un pezzo del testo di prima, la riceve quasi uguale perche' la voleva cosi'. E un permesso («Vuoi che la mandi?») si puo' richiedere sempre: da qui non parte mai niente verso nessuno.
Sta sul server: vale nella chat, in Jack Code e nel Team."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from . import azioni_pc, dopo_la_domanda, gia_concluso, in_che_citta, lo_fa_jack, mai_cercato, tappe

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio
UGUALI = 0.85   # quanto si devono somigliare: la seconda volta l'AI cambia una virgola
_LA_VUOLE_COSI = re.compile(r"\b(?:ripet|ridimm|ridamm|riscriv|rimand|rilegg|rifa|rifai|rived|ricontroll|cambi|mett|togl|tolg|corregg|aggiung|sostitu|modific|accorci|allung|sistem|aggiorn|traduc|copi|incoll|ristamp|salv)\w*|"
                            r"\b(?:di nuovo|da capo|un'altra volta|ancora|invece|al posto|piu|meno|senza|non ho capito|non si (?:legge|vede)|come prima|again|repeat|resend|rewrite|change|replace|add|remove|instead|shorter|longer|without|"
                            r"otra vez|repite|cambia|encore|repete|noch ?mal|wiederhol\w*|de novo)\b", _I)
_NOTA = ("(Controllo automatico di Jack, non dell'utente) Questa domanda gliel'hai gia' fatta, e lui ti ha gia' risposto: «{detto}».{vuole} Vai avanti adesso da li', coi tuoi strumenti, e rispondi con quello che trovi. "
         "Non rifare la stessa domanda e non ridare la risposta di prima: l'ha gia' letta.")


def _parole(testo) -> list[str]:
    return re.findall(r"\w+", _liscio(str(testo or "")[:6000]))


def _simili(a: list[str], b: list[str]) -> bool:
    return a == b or bool(a and b) and SequenceMatcher(None, a, b, autojunk=False).ratio() >= UGUALI


def _la_citta(detto: str, prima: str, risposta: str) -> bool:
    """La citta' l'ha appena detta, e la risposta la richiede. «In quale cinema di Milano?» e' un'altra domanda."""
    posti = in_che_citta._posti(detto, True)
    if not posti or len(detto.split()) > 6 or not in_che_citta.chiede(prima) or not in_che_citta.chiede(risposta):
        return False
    chiede = [m[0] for m in in_che_citta._CHIEDE.finditer(_liscio(dopo_la_domanda.coi_pulsanti(risposta)))]
    return bool(chiede) and not any(p in f for p in posti for f in chiede)


def manca(stato: dict, risposta) -> str:
    """La nota per l'AI, una volta sola; "" = la risposta va bene."""
    if not isinstance(risposta, str) or not risposta.strip() or stato.get("ridetta") or stato.get("vocale") or stato.get("schermo_fermato") or tappe.attive(stato):
        return ""
    detti = [(chi, t) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    if not detti or detti[-1][0] != "assistant":
        return ""
    prima, (detto, vuole) = detti[-1][1], mai_cercato._richieste(stato)
    detto = " ".join(detto.split())
    if not detto or len(detto) > 200 or detto.endswith("?") or _LA_VUOLE_COSI.search(_liscio(detto)) or dopo_la_domanda._SOLO_NO.fullmatch(_liscio(detto)) or dopo_la_domanda._LASCIA.search(_liscio(detto)):
        return ""
    if azioni_pc.offre_altro(dopo_la_domanda.coi_pulsanti(prima)):   # «C'è qualcos'altro che ti serve?»: cortesia, non una domanda da cui andare avanti
        return ""
    chiuse = [gia_concluso._ultima_domanda(t) for t in (prima, risposta)]
    if any(azioni_pc.chiede_permesso(d) for d in chiuse if d):
        return ""
    lette, nuove = _parole(prima), _parole(risposta)
    stessa = all(chiuse) and _simili(*map(_parole, chiuse)) and _simili(lette, nuove) and not (set(_parole(detto)) - set(lette)) & set(nuove)   # «Luca», e la lettera adesso comincia con «Ciao Luca»: l'ha ascoltato
    if not stessa and not _la_citta(detto, prima, risposta):
        return ""
    stato["ridetta"] = True
    return _NOTA.format(detto=re.sub(r"[«»]", "", detto)[:160], vuole=f" Quello che vuole e' sempre: «{re.sub(r'[«»]', '', ' '.join(vuole.split()))[:300]}»." if vuole else "")
