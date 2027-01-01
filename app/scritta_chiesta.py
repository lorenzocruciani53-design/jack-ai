"""«Alza i prezzi del 10% e scrivi in alto che valgono dal primo febbraio»: la frase che l'utente vuole in cima (o in fondo) al foglio, e il resto della richiesta (1/1/2027).

Il PC la sa mettere senza toccare niente (scritta_nel_foglio.py); qui, sul server, si capisce se la vuole, che cosa dice e dove va; e se l'AI la sta scrivendo nella casella A1, al posto del nome della colonna, o in fondo come se
fosse un prodotto, la sua chiamata diventa quella giusta. Solo regole."""
from __future__ import annotations

import re

from .quale_riga import liscio

DA_VERSIONE = 29   # pc_strumenti.VERSIONE: da qui pc_foglio sa fare «scritta»
_METTI = r"(?:scriv|mett|aggiung|inserisc)(?:i|ici|imi|ete|eteci|ere|erci|a|ilo|ila)"
_SOPRA = r"(?:in (?:alto|cima|testa)|all['’]inizio|sopra(?: a tutto)?)"
_SOTTO = r"(?:in (?:fondo|basso)|alla fine|sotto(?: a tutto)?)"
_DEL_FOGLIO = r"(?:,? (?:al|del|nel|sul|alla|della|nella|sulla) (?:foglio|listino|tabella|file|pagina|excel))?"
_CHE = r"che (?P<che>(?:il|lo|la|i|gli|le|un|una|dal|dalla|da|per|ogni|quest[oaie]|si|sono|non|tutt[ie]|siamo|è|e'|l['’]|nel|in|a|i prezzi|valgono|vale)\b[^;!?\n]{3,240})"
_COSA = r"(?:una? |la |il |questa |questo )?(?:scritta|frase|nota|riga|titolo|avviso|avvertenza)(?: con scritto| che dic[ea]| dove c['’]è scritto)?:? "
_QUALE = r"(?:[«\"“](?P<detta>[^«»\"“”\n]{3,300})[»\"”]|(?P<nuda>(?-i:[A-ZÀ-Ý0-9])[^.;:!?\n,«»\"“”]{2,120}))"
_FORME = tuple(re.compile(f, re.I) for f in (
    rf"\b{_METTI} (?:(?:anche|pure|poi) )?(?P<dove>{_SOPRA}|{_SOTTO}){_DEL_FOGLIO},? (?:(?:anche|pure) )?(?:{_COSA}{_QUALE}|{_CHE}|[«\"“](?P<sola>[^«»\"“”\n]{{3,300}})[»\"”])",
    rf"\b(?P<dove>{_SOPRA}|{_SOTTO}){_DEL_FOGLIO},? (?:ci |mi )?{_METTI} (?:(?:anche|pure) )?(?:{_COSA}{_QUALE}|{_CHE}|[«\"“](?P<sola>[^«»\"“”\n]{{3,300}})[»\"”])",
    rf"\b{_METTI} (?:(?:anche|pure|poi) )?(?:{_COSA})?[«\"“](?P<detta>[^«»\"“”\n]{{3,300}})[»\"”],? (?P<dove>{_SOPRA}|{_SOTTO})\b",
    # dettato a voce, senza virgolette: «una riga in cima con scritto turni di febbraio», «in testa al foglio scrivi TURNI FEBBRAIO»
    rf"\b(?P<dove>{_SOPRA}|{_SOTTO}){_DEL_FOGLIO},? (?:con|ci (?:sia|fosse|sta|deve essere|va)|che (?:ci sia|c['’]è|dica)|mettici|metti|dove c['’]è)? ?scritt[oa]:? [«\"“]?(?P<dettata>[^;:?\n«»\"“”]{{3,200}})",
    rf"\b(?:{_METTI} (?P<dove>{_SOPRA}){_DEL_FOGLIO}|(?P<dove2>{_SOPRA}){_DEL_FOGLIO},? scriv(?:i|ici|imi)):? (?P<nuda>(?-i:[A-ZÀ-Ý])[^.;:!?\n,«»\"“”€]{{4,120}})(?=[.;!?\n]|, |$)",
    r"\b(?:write|add|put|insert) (?P<dove>at the (?:top|bottom)|on top)(?: of the (?:sheet|table|file))?:? (?:that (?P<che>[^;!?\n]{3,240})|[«\"“](?P<detta>[^«»\"“”\n]{3,300})[»\"”])",
    r"\b(?:write|add|put|insert) (?:the (?:title|note|line) )?[«\"“](?P<detta>[^«»\"“”\n]{3,300})[»\"”],? (?P<dove>at the (?:top|bottom)|on top)\b"))
# dove finisce la frase, se poi chiede un'altra cosa: «…dal primo febbraio, e poi salvalo»
_E_POI = re.compile(r"(?:,? e (?:poi )?|, (?:poi )?)(?=(?:(?:me|te|ce)l[oa] )?(?:salv|mand|stamp|dimmi|fammi|mett|scriv|aggiung|togl|cambi|color|ordin|apri|chiud|alz|abbass|cre|prepar|controll|lasc)\w*\b)", re.I)
_NEL_DOCUMENTO = re.compile(r"\b(?:word|lettera|docx?|mail|messaggio|sito|pagina web|presentazione)\b", re.I)


def chiesta(chiesto) -> dict | None:
    """{"frase", "dove", "resto": la richiesta senza quel pezzo}. None = non la chiede, o non si sa che cosa scrivere."""
    t = " ".join(str(chiesto or "")[:8000].split(" ")) if isinstance(chiesto, str) else ""
    trovate = [m for f in _FORME for m in f.finditer(t)]
    if not trovate:
        return None
    m = min(trovate, key=lambda x: (x.start(), -x.end()))
    if any(x.start() > m.end() for x in trovate) or re.search(r"\bnon\s*$", t[:m.start()], re.I):   # due scritte diverse: le fa l'AI, una per volta
        return None
    g = m.groupdict()
    dove = g.get("dove") or g.get("dove2") or ""
    if g.get("dettata"):   # finisce dove finisce un «che»: al punto, o dove chiede un'altra cosa
        g["che"] = g["dettata"]
    prima = t[m.start():m.start(next(k for k, v in g.items() if v and k not in ("dove", "dove2", "che"))) if not (g.get("che") and not g.get("dettata")) else m.start("che")]
    if g.get("nuda") and "scriv" not in prima.lower() and re.search(r"al posto d", t[max(0, m.start() - 60):m.end()], re.I):
        return None
    if re.search(r"\briga\b(?! (?:con scritto|che dic|dove))", prima, re.I):   # «aggiungi in fondo la riga Verdolini 30 euro»: e' un'altra voce della tabella
        return None
    frase, fine = g.get("detta") or g.get("sola") or g.get("nuda") or "", m.end()
    if not frase:
        frase, inizio = g.get("che") or "", m.start("dettata" if g.get("dettata") else "che")
        if taglio := re.search(r"\.(?:\s|$)", frase):
            fine, frase = inizio + taglio.start(), frase[:taglio.start()]
        if taglio := _E_POI.search(frase):
            fine, frase = inizio + taglio.start(), frase[:taglio.start()]
    elif g.get("nuda") and (taglio := _E_POI.search(frase)):
        fine, frase = m.start("nuda") + taglio.start(), frase[:taglio.start()]
    frase = " ".join(frase.split()).strip(" ,.")
    if g.get("nuda") and t[fine:fine + 1] == "!":   # «la scritta Grazie!»
        frase, fine = frase + "!", fine + 1
    davanti = t[:m.start()]
    if g.get("dettata"):   # «aggiungi una riga in cima con scritto…», «vorrei che in alto ci fosse scritto…»: il verbo e' di questa
        davanti = re.sub(rf"(?:^|(?<=[.;,!?])|(?<= e)|(?<= poi))\s*(?:{_METTI}|vorrei|voglio|deve esserci)(?: [^\s.;,!?]+){{0,4}}\s*$", "", davanti, flags=re.I)
    if g.get("che") and re.match(r"(?:valgono|sono|cambiano|partono|aumentano)\b", frase, re.I) and re.search(r"\bprezz", t[:m.start()], re.I):   # «alza i prezzi e scrivi in alto che valgono dal primo febbraio»: chi, da sola la frase non lo dice
        frase = "I prezzi " + frase
    intorno = t[max(0, m.start() - 160):m.start()].rsplit(".", 1)[-1]
    if len(frase) < 3 or _NEL_DOCUMENTO.search(intorno) and not re.search(r"\b(?:fogli|excel|listin|tabell|xls)", intorno, re.I):
        return None
    if re.match(r"(?:valgono|valide?|validi)\b", frase, re.I) and len(frase.split()) < 2:
        return None
    return {"frase": frase[:1].upper() + frase[1:], "dove": "in fondo" if re.fullmatch(_SOTTO + "|at the bottom", dove, re.I) else "in cima", "resto": re.sub(r"(?:,| e| poi| ed)* ?(?=[.;!?](?:\s|$)|$)", "", " ".join((davanti + " " + t[fine:]).split()).lstrip(" ,.;")).strip()}


def _simile(a, b) -> bool:
    """«PREZZI VALIDI DAL 1 FEBBRAIO 2027» e «I prezzi valgono dal 1 febbraio 2027»: la stessa cosa."""
    p = lambda x: {q[:5] for q in re.findall(r"[^\W_]{2,}", liscio(str(x if x is not None else "")).replace("primo", "1"))} - {"il", "la", "le", "di", "da", "dal", "che", "sono", "gli", "con", "per"}  # noqa: E731
    x, y = p(a), p(b)
    return len(x) > 1 and len(x & y) >= max(2, 0.6 * min(len(x), len(y)))


def giusta(a: dict, chiesto) -> dict:
    """La chiamata dell'AI che mette quella frase in una casella o in una riga: diventa «scritta». Le altre restano come sono."""
    if a.get("che") not in ("scrivi", "aggiungi", "compila", "scritta") or not (c := chiesta(chiesto)):
        return a
    if a["che"] == "scritta":
        return {**a, "dove": a.get("dove") or c["dove"], "valore": a.get("valore") or c["frase"]}
    if a["che"] == "scrivi":
        suo = a.get("valore")
    else:
        righe = a.get("righe") if isinstance(a.get("righe"), list) else []
        valori = [v for r in righe for v in (r.values() if isinstance(r, dict) else r if isinstance(r, list) else [r]) if str(v if v is not None else "").strip()]
        suo = valori[0] if len(righe) == 1 and len(valori) == 1 else None
    if not isinstance(suo, str) or not _simile(suo, c["frase"]):
        return a
    return {"che": "scritta", "valore": suo.strip(), "dove": c["dove"], **({"foglio": a["foglio"]} if a.get("foglio") else {})}


_LISTE = ("da_fare_lei", "manca_di_sicuro", "date_pronte")


def _e_lui(chiesto, doc: str) -> bool:
    """Il foglio di cui parla: il suo nome, o una parola del suo nome, e' nella richiesta."""
    nome = re.split(r"[\\/]", doc)[-1].rpartition(".")[0]
    t = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(str(chiesto or "")[:8000]))}
    return any(p[:5] in t for p in re.findall(r"[^\W\d_]{4,}", liscio(nome)))


def promessa(stato: dict, chiesto, doc: str) -> None:
    """Ha guardato quel foglio: se poi risponde senza averci messo la frase, la mette l'app. Solo se e' il foglio nominato, e uno solo."""
    if stato.get("scritta_fatta") or not str(doc).lower().endswith((".xlsx", ".xlsm")) or not (c := chiesta(chiesto)) or not _e_lui(chiesto, doc):
        return
    prima = stato.setdefault("scritta_da_mettere", doc)
    if prima != doc:   # due fogli che vanno bene: quale sia lo sa lei
        _via(stato)
        return
    from . import al_posto_suo   # solo qui: si appoggia a tante altre
    sua = ("pc_foglio", {"file": [doc], "che": "scritta", "valore": c["frase"], "dove": c["dove"]})
    al_posto_suo.promessa(stato, [sua])
    if sua not in (stato.get("manca_di_sicuro") or ()):   # anche se in quel foglio ha gia' cambiato dell'altro
        stato["manca_di_sicuro"] = [*(stato.get("manca_di_sicuro") or ()), sua]


def _via(stato: dict) -> None:
    for k in _LISTE:
        if stato.get(k):
            stato[k] = [x for x in stato[k] if not (isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[1], dict) and x[1].get("che") == "scritta")]


def fatta(stato: dict, a: dict) -> None:
    """La frase adesso nel foglio c'e': non la si mette un'altra volta, nemmeno con altre parole."""
    if a.get("che") == "scritta":
        stato["scritta_fatta"] = True
        _via(stato)
