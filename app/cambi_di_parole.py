"""Una parola cambiata per sbaglio non si rimette a posto cambiandola al contrario, e un prezzo non si aumenta cambiando le parole accanto (25/12/2026).

Provando Jack con un'AI vera. «Le torte intere costano 2 euro in piu', tranne quelle senza glutine»: Jack ha cambiato «Torte intere» in «senza glutine», se n'e' accorto, e ha cambiato «senza glutine» in
«Torte intere»: cosi' sono diventate «Torte intere» anche le scritte «senza glutine» che nel listino c'erano gia'. I prezzi erano rimasti quelli.
- al_contrario: il cambio opposto all'ultimo fatto diventa «annulla», che rimette il file com'era byte per byte;
- numeri: l'utente parla di prezzi, quantita', percentuali da cambiare, e la chiamata tocca solo parole: non si fa, e si dice la strada giusta;
- nel_campo: «nel bigliettino metti Buon compleanno Pina invece di Auguri Pina», e davanti c'e' un campo con «Auguri Pina»: la chiamata gia' scritta. Senza, l'AI ha premuto «Salva» e basta."""
from __future__ import annotations

import json
import re

from . import elenco_visto
from .quale_riga import liscio

_I = re.IGNORECASE


def _file(a: dict) -> str:
    f = a.get("file")
    f = [f] if isinstance(f, str) else list(f or [])
    return re.split(r"[\\/]", str(f[0]))[-1].strip().lower() if len(f) == 1 else ""


def _pari(x) -> str:
    return " ".join(str(x or "").split()).lower()


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dopo una cosa fatta sui file: se era un cambio di parole, qual era. Una cosa diversa in mezzo, e «annulla» non torna piu' su quello."""
    if azione == "cambia_testo" and int(esito.get("quanti") or 0) and _file(a) and _pari(a.get("cerca")) and _pari(a.get("testo")):
        stato["ultimo_cambio"] = (_file(a), _pari(a["cerca"]), _pari(a["testo"]))
    elif int(esito.get("quanti") or 0) or azione == "annulla":
        stato.pop("ultimo_cambio", None)


def al_contrario(stato: dict, azione: str, a: dict) -> bool:
    ultimo = stato.get("ultimo_cambio")
    return bool(azione == "cambia_testo" and ultimo and ultimo == (_file(a), _pari(a.get("testo")), _pari(a.get("cerca"))) and ultimo[1] != ultimo[2])


_SOLDI = r"(?:euro|eur\b|€|\$|£|%|per ?cento|percent|prozent|centesimi|cents?\b|pour ?cent|por ?ciento|por ?cento)"
_DI_QUANTO = re.compile(
    rf"\d\s?{_SOLDI}[^.;\n]{{0,12}}\b(?:in )?(?:piu|meno|more|less|mehr|weniger|(?:de|en) (?:plus|moins)|mas|menos|mais)\b|"
    rf"\b(?:piu|meno|more|less|mehr|weniger)\b[^.;\n]{{0,8}}\d+(?:[.,]\d+)?\s?{_SOLDI}|"
    r"\b(?:aument|rincar|alza|abbass|ridu[cr]|scont|maggior|diminui|raise|increas|lower|reduc|discount|erhoh|senk|rabatt|augment|baiss|sub[ei]|rebaj|desconto|descuento)\w*\b[^.;\n]{0,70}\d", _I)
_PAROLA_CON_PAROLA = re.compile(r"\b(?:sostitui\w*|rimpiazz\w*|al posto d\w+|invece d\w+|la (?:parola|scritta)|rinomin\w*|cambia(?:re|mi)?\s+[«\"“'][^»\"”'\n]{1,80}[»\"”']|replace|instead of|the word|ersetz\w*|statt|remplac\w*|au lieu|reemplaz\w*|en lugar)\b", _I)


# «Piu' di 600 euro al mese non puo' spendere»: e' un tetto, non un prezzo da cambiare. Fermava la firma da mettere in una lettera (27/12/2026)
_UN_LIMITE = re.compile(r"\b(?:piu|meno|more|less|mehr|weniger)\s{1,3}(?:di|che|than|als)\b", _I)


def _da_cambiare(t: str):
    """Il primo punto in cui chiede di cambiare dei numeri, o None."""
    return next((m for m in _DI_QUANTO.finditer(t) if not (re.match(r"(?:piu|meno|more|less|mehr|weniger)\b", m[0], _I) and _UN_LIMITE.match(m[0]))), None)


def numeri(chiesto, a: dict, nuovi=()) -> str:
    """Il rifiuto per un cambio di sole parole quando l'utente ha chiesto di cambiare dei numeri. "" = si puo' fare. nuovi: i documenti nati in questa richiesta, che si finiscono come si vuole."""
    if _file(a) in {re.split(r"[\\/]", str(n))[-1].strip().lower() for n in nuovi if n}:
        return ""
    if not isinstance(chiesto, str) or re.search(r"\d", f"{a.get('cerca')}{a.get('testo')}"):
        return ""
    t = liscio(chiesto[:4000])
    m = _da_cambiare(t)
    if not m or _PAROLA_CON_PAROLA.search(t):
        return ""
    cerca, nuovo = _pari(a.get("cerca")), _pari(a.get("testo"))
    if cerca and nuovo and re.search(rf"{re.escape(liscio(cerca))}\W{{0,3}}\s(?:in|con|to|with|by|mit|durch|par|por)\s\W{{0,3}}{re.escape(liscio(nuovo))}", t):
        return ""
    quale = _file(a)
    detto = (f"NON CAMBIATO: l'utente ha chiesto di cambiare dei numeri («{chiesto[max(0, m.start() - 25):m.end() + 5].strip()}»), e questa chiamata cambia solo parole («{str(a.get('cerca'))[:40]}» in «{str(a.get('testo'))[:40]}»): "
             "le scritte devono restare come sono. ")
    if quale.endswith((".xlsx", ".xlsm")):
        giusta = {"file": a.get("file"), "che": "scrivi", "quale": "<le righe da cambiare: una parola che c'e' scritta>", "tutte": True, "tranne": "<le parole di quelle da lasciare come sono, se ce ne sono>",
                  "colonna": "<la colonna dei numeri>", "valore": "<+2, -1,50, +10%>"}
        return detto + "In un foglio Excel si fa in una volta: pc_foglio con " + json.dumps(giusta, ensure_ascii=False) + "."
    return detto + "Leggi il file, e cambia i numeri uno per uno: in «cerca» il pezzo di riga col numero vecchio, in «testo» lo stesso pezzo col numero nuovo."


# ---- «metti X invece di Y», in un campo che si vede

_FERMO = r"(?=\s*(?:[.,;:!?\n)]|$|\s(?:e|ed|and|und|et|y)\s(?:poi\s)?(?:salva|chiud|mand|invi|conferm|registr|stamp|save|close|send|confirm|print|speicher|schlie|enregistr|ferm|envo|guard|cierr|envi)|\s(?:e|ed|and|und|et|y|poi|then|dann|puis|luego|ma|but|aber|mais|pero|mas)\s(?!\w{1,12}\s?$)|\s(?:nel|nella|nello|nell['’]|sul|sulla|in the|on the|im|auf|dans|sur|en el|en la|no|na)\s))"
_VAL = lambda k: r"[\s:]{1,3}[«\"“„'‘]?(?P<" + k + r">[^\n.;!?«»\"“”„]{1,90}?)[»\"”“'’]?"  # noqa: E731
_METTE = r"\b(?:metti(?:ci|lo|la|mi)?|scriv(?:i|ici|imi|erci)|mettere|scrivere|put|write|say|schreib\w*|setz\w*|mets|[eé]cri[st]\w*|pon\w{0,4}|escrib\w*|p[oõ]e\w{0,3}|coloc\w*|escrev\w*)"
_INVECE = r"(?:invece (?:di|del|della|dell['’])|al posto (?:di|del|della|dell['’])|anzich[eé]|instead of|in place of|rather than|statt|anstelle(?: von)?|au lieu d[eu']|[aà] la place d[eu']|en (?:lugar|vez) de|em vez de|no lugar de)"
_CAMBIA_CON = r"\b(?:cambia\w{0,3}|sostitu\w{1,6}|corregg\w{1,3}|modific\w{1,3}|change|replace|correct|[aä]nder\w{0,3}|ersetz\w{0,3}|remplac\w{1,3}|chang\w{1,3}|reemplaz\w{1,3}|sustitu\w{1,4}|troc\w{1,3}|mud[ae]\w{0,2}|substitu\w{1,3})"
_CON = r"(?:con|in|with|to|into|durch|zu|mit|par|avec|en|por|per|para)"
_FORME = [re.compile(_METTE + _VAL("nuovo") + rf"\s{_INVECE}" + _VAL("vecchio") + _FERMO, _I), re.compile(rf"\b{_INVECE}" + _VAL("vecchio") + rf"[,\s]{{1,3}}{_METTE}" + _VAL("nuovo") + _FERMO, _I),
          re.compile(_CAMBIA_CON + r"[\s:]{1,3}[«\"“„'‘](?P<vecchio>[^\n«»\"“”„]{1,90})[»\"”“'’]" + rf"\s{_CON}" + _VAL("nuovo") + _FERMO, _I)]


def coppie(chiesto) -> list[tuple[str, str]]:
    """[(quello che c'e' scritto adesso, quello che ci va)] detti dall'utente: «metti Buon compleanno Pina invece di Auguri Pina»."""
    fuori, t = [], str(chiesto or "")[:4000]
    for forma in _FORME:
        for m in forma.finditer(t):
            vecchio, nuovo = (" ".join(m[k].split()).strip(" ,'’\"") for k in ("vecchio", "nuovo"))
            if len(vecchio) >= 2 and len(nuovo) >= 1 and liscio(vecchio) != liscio(nuovo):
                fuori.append((vecchio, nuovo))
    return list(dict.fromkeys(fuori))[:8]


def nel_campo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """In un campo che ha davanti c'e' proprio quello che l'utente vuole cambiare: la chiamata pronta, una volta per campo."""
    if not isinstance(chiesto, str) or not nome.startswith("pc_") or nome in ("pc_browser_scrivi", "pc_scrivi_testo") or not (cc := coppie(chiesto)):
        return ""
    from . import al_posto_suo   # solo qui: si appoggia a questo
    note, fatte, dette = [], [], stato.setdefault("campi_da_cambiare", set())
    web = nome.startswith("pc_browser_")
    for n, v in list(elenco_visto._elenco(stato, nome, a).items())[:300]:
        if v[0] not in ("campo di testo", "area di testo") or not v[2] or len(v[2]) >= 58 or len(note) >= 3:
            continue
        for vecchio, nuovo in cc:
            dentro = re.compile(rf"(?<!\w){re.escape(vecchio)}(?!\w)", _I)
            if (v[1], vecchio) in dette or not dentro.search(v[2]) or len(vecchio) < 4 and liscio(vecchio) != liscio(v[2]):
                continue
            dette.add((v[1], vecchio))
            pronta = {**({"mano": a.get("mano") or 1} if web else {}), "numero": n, "nome": v[1], "testo": dentro.sub(lambda _m, x=nuovo: x, v[2]), "sostituisci": True}
            fatte.append(("pc_browser_scrivi" if web else "pc_scrivi_testo", pronta))
            note.append(f"In «{v[1][:50]}» c'e' «{v[2]}», che l'utente vuole cambiare: {'pc_browser_scrivi' if web else 'pc_scrivi_testo'} {json.dumps(pronta, ensure_ascii=False)}")
            break
    al_posto_suo.promessa(stato, fatte)
    return ("\n(Dall'app, la chiamata pronta: " + "; ".join(note) + ". Poi salva.)") if note else ""
