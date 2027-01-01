"""La lista della spesa che resta (1/1/2027): «aggiungi latte e uova alla lista della spesa», «cosa c'è nella lista?», «togli il latte», «svuotala».

Sta nel registro personale (registro.py), con una categoria sua: cosi' l'AI la legge e la cambia coi suoi strumenti, esce nell'esportazione e si cancella con l'account.
Una lista scritta in chat da Jack («ecco la spesa per la settimana») e' un'altra cosa: se la chat ne ha una, ci pensa l'AI, che la vede. Senza una parola capita, si tace."""
from __future__ import annotations

import re

from . import registro

CATEGORIA = "lista della spesa"
TITOLO = "**Lista della spesa**"
MASSIMO = 200
_LISTA = r"(?:(?:la |mia |nostra )*(?:lista (?:della |per la |di )?spesa|lista delle cose da comprare))"
_DENTRO = rf"(?:(?:nella|alla|sulla|in|a|su) {_LISTA})"
_DALLA = rf"(?:(?:dalla|nella|da) {_LISTA})"
_PRIMA = r"(?:(?:ok|allora|senti|scusa|ehi|jack|per favore|ora|adesso|poi|e|mi|puoi|potresti|riesci a|vorrei)[, ]+)*"
_FINE = r"(?:[, ]+(?:per favore|grazie|per piacere))?[ .!?]*"
_METTI = r"(?:aggiung(?:i|ere|imi|ici)|mett(?:i|ere|imi|ici)|segna(?:re|mi|ci)?|scriv(?:i|ere|imi|ici)|inseris(?:ci|cimi)|inserire)"
_LEVA = r"(?:togli(?:ere|mi)?|leva(?:re|mi)?|cancella(?:re|mi)?|elimina(?:re|mi)?|rimuov(?:i|ere)|depenna|spunta|toglimi)"
_AGGIUNGI = (re.compile(rf"(?i)\A{_PRIMA}{_METTI} (?:anche )?(?P<cose>.+?) {_DENTRO}{_FINE}\Z"), re.compile(rf"(?i)\A{_PRIMA}{_METTI} (?:anche )?{_DENTRO}[:,]? (?:anche )?(?P<cose>.+?){_FINE}\Z"),
             re.compile(rf"(?i)\A{_LISTA}[:,] ?(?:aggiungi )?(?P<cose>.+?){_FINE}\Z"))
_TOGLI = (re.compile(rf"(?i)\A{_PRIMA}{_LEVA} (?P<cose>.+?) {_DALLA}{_FINE}\Z"), re.compile(rf"(?i)\A{_PRIMA}{_LEVA} {_DALLA}[:,]? (?P<cose>.+?){_FINE}\Z"))
_SVUOTA = re.compile(rf"(?i)\A{_PRIMA}(?:svuota(?:re|mi)?|azzera(?:re)?|cancella(?:re|mi)?(?: tutta)?|elimina(?:re)?(?: tutta)?|pulisci|togli tutto da(?:lla)?|cancella tutto da(?:lla)?) {_LISTA}{_FINE}\Z")
_VEDI = re.compile(rf"(?i)\A{_PRIMA}(?:(?:che )?cosa (?:c'è|c'e|ho messo|ho scritto|ho|abbiamo|manca) {_DENTRO}|(?:mostra(?:mi)?|legg(?:i|imi)|fammi (?:vedere|sentire|leggere)|dimmi|apri(?:mi)?|ricordami|rileggimi|vedere|dammi|qual è|com'è) "
                   rf"(?:cosa c'è )?(?:{_LISTA}|{_DENTRO})|(?:mia |la mia ){_LISTA})(?: (?:ora|adesso|finora))?{_FINE}\Z")
# Dopo che Jack ha mostrato la lista: «aggiungi il burro», «e il pane», «togli il latte», «svuotala»
_ANCORA = re.compile(rf"(?i)\A{_PRIMA}(?:{_METTI}(?: anche)?|anche) (?P<cose>.+?){_FINE}\Z")
_TOGLI_ANCORA = re.compile(rf"(?i)\A{_PRIMA}{_LEVA} (?P<cose>.+?){_FINE}\Z")
_SVUOTALA = re.compile(rf"(?i)\A{_PRIMA}(?:svuotala|cancellala(?: tutta)?|azzerala|togli tutto|cancella tutto|eliminala){_FINE}\Z")
_ARTICOLO = re.compile(r"(?i)\A(?:(?:anche|pure|e)\s)*(?:(?:il|lo|la|i|gli|le|del|dello|della|dei|degli|delle) |(?:l|dell)['’] ?)?")
_NON_E_UNA_COSA = re.compile(r"(?i)\b(?:quell[oaie]|quest[oaie]|ci[oò]|tutt[oaie]|ingredient[ei]|occorrente|necessario|cos[ae]|che|per|come|quando|quanto|se|non|solit[oaie]|altr[oaie]|stess[oaie]|mi|ti|ci|si|è|sono|serv\w+|manc\w+|finit\w+|ricett\w+|"
                             r"ricord\w+|domani|oggi|ieri|stasera|promemoria|invece|al posto|poi|prim[aoie]|ultim[aoie]|second[aoie]|lista|euro)\b|[€$:;?!/\\<>{}\[\]*|\n]|https?|www|@")


def _cose(testo: str) -> list[str]:
    """«2 litri di latte, le uova e del pane» → le tre cose. [] se dentro c'e' altro."""
    pezzi = [p.strip(" .,\"«»“”") for p in re.split(r",(?!\d)|\s(?:e|ed|più|piu)\s", " " + testo.strip() + " ")]
    cose = []
    for p in pezzi:
        if not p:
            continue
        cosa = _ARTICOLO.sub("", p, count=1).strip()
        if not 2 <= len(cosa) <= 40 or len(cosa.split()) > 6 or _NON_E_UNA_COSA.search(cosa) or not re.search(r"[a-zà-ÿ]{2}", cosa, re.I):
            return []
        cose.append(cosa)
    return cose if len(cose) <= 30 else []


def _sua(history) -> tuple[bool, bool]:
    """(l'ultima risposta di Jack mostrava questa lista, nella chat ce n'e' un'altra scritta da lui)."""
    dette = [x["content"] for x in list(history or ())[-12:] if x.get("role") == "assistant" and isinstance(x.get("content"), str)]
    return bool(dette) and TITOLO in dette[-1], any(TITOLO not in d and re.search(r"(?i)\bspesa\b|da comprare", d) and len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s", d)) >= 3 for d in dette)


def chiesto(testo, history=None) -> tuple[str, list[str]] | None:
    """("aggiungi" | "togli" | "svuota" | "vedi", cose), o None."""
    if not isinstance(testo, str) or not 5 <= len(testo) <= 300 or "\n" in testo.strip():
        return None
    t = " ".join(testo.replace("’", "'").split())
    mostrata, altra = _sua(history)
    if altra:
        return None
    if re.search(r"(?i)\blista\b", t):
        if _SVUOTA.match(t):
            return "svuota", []
        if _VEDI.match(t):
            return "vedi", []
        for cosa, modi in (("togli", _TOGLI), ("aggiungi", _AGGIUNGI)):
            for modo in modi:
                if m := modo.match(t):
                    return (cosa, cose) if (cose := _cose(m["cose"])) else None
        return None
    if not mostrata or len(t) > 120:
        return None
    if _SVUOTALA.match(t):
        return "svuota", []
    for cosa, modo in (("togli", _TOGLI_ANCORA), ("aggiungi", _ANCORA)):
        if m := modo.match(t):
            return (cosa, cose) if (cose := _cose(m["cose"])) else None
    return None


def _radice(cosa: str) -> tuple:
    """«2 litri di latte» e «Latte»: la stessa parola, al singolare o al plurale."""
    t = re.sub(r"(?i)\b(?:\d+(?:[.,]\d+)?|un[oa']?|due|tre|quattro|cinque|sei|dieci|kg|g|gr|grammi|ett[oi]|chil[oi]|l|litr[oi]|ml|bottigli[ae]|pacc[oh]i?|pacchett[oi]|confezion[ei]|scatol[ae]|lattin[ae]|cass[ae]|mezz[oa]|po'?|di|d|da)\b", " ", cosa.lower().replace("'", " "))
    return tuple(re.sub(r"(?:[hi]?[aeiou])\Z", "", p) if len(p) > 3 else p for p in re.findall(r"[a-zà-ÿ]+", t)) or (cosa.lower(),)


def di(username: str) -> list[dict]:
    return [v for v in registro.tutte(username) if v.get("categoria") == CATEGORIA]


def _in_fila(cose: list[str]) -> str:
    return cose[0] if len(cose) == 1 else ", ".join(cose[:-1]) + " e " + cose[-1]


def _mostra(username: str, vocale: bool) -> str:
    cose = [v["descrizione"] for v in di(username)]
    if not cose:
        return "La lista della spesa è vuota." if vocale else f"{TITOLO}: è vuota."
    if vocale:
        return f"Nella lista della spesa {'c’è' if len(cose) == 1 else 'ci sono'}: {_in_fila(cose)}."
    return TITOLO + "\n\n" + "\n".join(f"- {c}" for c in cose)


def fai(username: str, cosa: str, cose: list[str], vocale: bool = False) -> tuple[str, str]:
    """(quello che si dice, la ricevuta o ""). ValueError se non si e' potuto salvare."""
    ora = di(username)
    if cosa == "vedi":
        if not ora:
            return ("La lista della spesa è vuota." if vocale else f"{TITOLO}: è vuota. Dimmi per esempio «aggiungi latte e uova alla lista della spesa»: la tengo io, e la ritrovi in ogni chat."), ""
        return _mostra(username, vocale), ""
    if cosa == "svuota":
        if not ora:
            return _mostra(username, vocale), ""
        registro.elimina(username, [v["id"] for v in ora])
        cerano = _in_fila([v["descrizione"] for v in ora])
        return f"Ho svuotato la lista della spesa. C'{'era' if len(ora) == 1 else 'erano'}: {cerano}.", "Lista della spesa svuotata"
    gia = {_radice(v["descrizione"]): v for v in ora}
    if cosa == "aggiungi":
        nuove, doppie = [], []
        for c in cose:
            r = _radice(c)
            (doppie if r in gia else nuove).append(gia[r]["descrizione"] if r in gia else c)
            gia.setdefault(r, {"descrizione": c})
        if len(ora) + len(nuove) > MASSIMO:
            raise ValueError(f"la lista tiene al massimo {MASSIMO} cose")
        if nuove:
            registro.aggiungi(username, [{"categoria": CATEGORIA, "descrizione": c} for c in nuove])
        detto = " ".join(([f"Nella lista ho messo {_in_fila(nuove)}."] if nuove else []) + ([f"C'era già: {_in_fila(doppie)}."] if doppie else []))
        return detto if vocale else f"{detto}\n\n{_mostra(username, False)}", f"Nella lista della spesa: {_in_fila(nuove)}" if nuove else ""
    via, mancano = [], []
    for c in cose:
        r = _radice(c)
        trovate = [v for v in ora if _radice(v["descrizione"]) == r] or [v for v in ora if set(r) <= set(_radice(v["descrizione"]))]
        if len(trovate) > 1:
            return f"Nella lista ci sono {_in_fila([v['descrizione'] for v in trovate])}: quale tolgo?" + ("" if vocale else f"\n\n{_mostra(username, False)}"), ""
        (via.append(trovate[0]) if trovate else mancano.append(c))
    if via:
        registro.elimina(username, [v["id"] for v in via])
    tolte = _in_fila([v["descrizione"] for v in via]) if via else ""
    detto = " ".join(([f"Tolto dalla lista: {tolte}."] if via else []) + ([f"Nella lista non c'era: {_in_fila(mancano)}."] if mancano else []))
    return detto if vocale else f"{detto}\n\n{_mostra(username, False)}", f"Tolto dalla lista della spesa: {tolte}" if via else ""
