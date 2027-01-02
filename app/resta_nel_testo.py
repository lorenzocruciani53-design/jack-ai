"""«Per le prenotazioni non c'è più Renato ma Gina, cambialo dove c'è»: cambiato nel testo, e in fondo alla pagina c'erano ancora Renato e il suo numero (AI vera, 1/1/2027).

Lo stesso programma diceva «Il pranzo comincia alle 12.30» sotto alla tabella dove Jack aveva appena scritto 13:30. Dopo un «cambia_testo» riuscito si riguarda il resto del documento, quello che Jack ha letto con dentro i suoi cambiamenti:
- un telefono o una mail che ha appena tolto, e che c'e' ancora altrove;
- un nome che l'utente ha detto di sostituire, e c'e' ancora;
- un'ora o un prezzo che ha appena cambiato, e una frase che parla della stessa cosa dice ancora quello di prima.
nota(): sotto all'esito, cosi' si cambia subito. manca(): una volta, se risponde e c'e' ancora. Nel dubbio si chiede di guardare, non si cambia niente da soli. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_TELEFONO = re.compile(r"(?<![\w/.,])\+?\d[\d .\-/]{5,20}\d(?![\w/])")
_DATA = re.compile(r"^\d{1,2}[./-]\d{1,2}[./-](?:\d{2}){1,2}$|^\d{4}-\d\d-\d\d")
_MAIL = re.compile(r"[\w.+-]{1,64}@[\w-]{1,64}(?:\.[\w-]{2,24}){1,3}")
_ORA = re.compile(r"(?<![\d.,:])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d.,:]\d|\d| ?(?:euro|€|eur\b|kg|m\b|cm\b|%))")
_PREZZO = re.compile(r"(?<![\d.,])(\d{1,6}(?:[.,]\d{2})?) ?(?:euro|eur\b|€)|(?:€|euro) ?(\d{1,6}(?:[.,]\d{2})?)(?![\d.,]\d)", re.I)
_NOME = re.compile(r"\b[A-ZÀ-Þ][a-zà-ÿ'’]{2,30}\b")
_DOVUNQUE = r"\b(?:dove (?:c'e|sta|compare|e scritt\w)|dappertutto|ovunque|in tutt\w|da tutte le parti|everywhere|wherever)\b"
# le parole che stanno in ogni riga non dicono di che cosa parla
_VUOTE = frozenset("alle dalle ore dopo prima della delle degli dello nella nelle sono viene comincia inizia apertura chiusura piazza sala sabato domenica lunedi martedi mercoledi giovedi venerdi gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre "
                   "novembre dicembre euro persona persone solo tutto tutti anche ogni giorno mattina pomeriggio sera prezzo costo totale intero ridotto".split())


def _cifre(t: str) -> str:
    return re.sub(r"\D", "", t)


def _telefoni(t: str) -> dict[str, str]:
    return {_cifre(m[0])[-9:]: m[0].strip() for m in _TELEFONO.finditer(t) if 7 <= len(_cifre(m[0])) <= 14 and not _DATA.match(m[0].strip())}


def _ore(t: str) -> dict[str, str]:
    return {f"{int(m[1])}:{m[2]}": m[0] for m in _ORA.finditer(t)}


def _prezzi(t: str) -> dict[str, str]:
    return {re.sub(r"[.,]00$", "", m[1] or m[2]).replace(".", ","): m[0].strip() for m in _PREZZO.finditer(t)}


def _di_che(t: str) -> set[str]:
    return {p[:6] for p in re.findall(r"[^\W\d_]{4,}", liscio(t)) if p not in _VUOTE}


def _sostituiti(nomi: set[str], chiesto: str) -> set[str]:
    """Di quei nomi, quelli che l'utente ha detto di cambiare con un altro. «Sposta Marco al tavolo 3» non lo e'."""
    t, fuori = liscio(chiesto), set()
    for n in nomi:
        p = re.escape(liscio(n))
        if re.search(rf"\b(?:non (?:c'e|e|ci sara|sara) piu|al posto d\w{{1,4}}|invece (?:di|che)|sostitui\w+|rimpiazz\w+|cambia\w*|corregg\w+|al posto|instead of|replace)\s(?:\w+\s){{0,2}}{p}\b", t) \
                or re.search(rf"\b{p}\b", t) and re.search(_DOVUNQUE, t):
            fuori.add(n)
    return fuori


def _file(a: dict) -> str:
    f = a.get("file")
    f = f[0] if isinstance(f, (list, tuple)) and len(f) == 1 else f
    return re.split(r"[\\/]", f)[-1].strip().lower() if isinstance(f, str) and "*" not in f else ""


def _letto(stato: dict, chi: str) -> str:
    for dove, t in reversed(list((stato.get("documenti_letti") or {}).items())):
        if re.split(r"[\\/]", str(dove))[-1].strip().lower() == chi and isinstance(t, str):
            return t[:200_000]
    return ""


def _cambia(testo: str, cerca: str, nuovo: str) -> str:
    if cerca in testo:
        return testo.replace(cerca, nuovo)
    pezzi = [re.escape(p) for p in cerca.split()][:80]
    return re.sub(r"\s{1,6}".join(pezzi), lambda _m: nuovo, testo, flags=re.I) if pezzi else testo


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dopo una cosa riuscita su un file: com'e' adesso, e che cosa ne ha tolto."""
    chi, qui = _file(a), stato.setdefault("testo_cambiato", {})
    if not chi or not int(esito.get("quanti") or 0):
        return
    if azione != "cambia_testo":
        if azione in ("annulla", "scrivi") and not a.get("in_fondo") and not a.get("in_cima"):
            qui.pop(chi, None)
        return
    c = qui.get(chi) or {"adesso": _letto(stato, chi), "via": []}
    cerca, nuovo = str(a.get("cerca") or "").strip(), str(a.get("testo") or "").strip()
    if not c["adesso"] or not cerca:
        return
    c["adesso"] = _cambia(c["adesso"], cerca, nuovo)
    c["via"] = [*c["via"], (cerca[:600], nuovo[:600])][-40:]
    qui[chi] = c


def adesso(stato: dict, a: dict) -> str:
    """Il testo del documento com'e' adesso, coi cambi fatti in questa richiesta. "" = non l'ha letto."""
    return str(((stato.get("testo_cambiato") or {}).get(_file(a)) or {}).get("adesso") or "")


def _rimasti(c: dict, chiesto: str) -> list[tuple[str, str]]:
    """[(il dato di prima, la riga dove c'e' ancora)]."""
    righe, fuori = [" ".join(r.split()) for r in c["adesso"].split("\n")[:6000] if r.strip()], []
    for cerca, nuovo in c["via"]:
        for prendi in (_telefoni, lambda t: {m[0].lower(): m[0] for m in _MAIL.finditer(t)}):
            via = {k: v for k, v in prendi(cerca).items() if k not in prendi(nuovo)} if nuovo and prendi(nuovo) else {}
            fuori += [(v, r) for k, v in via.items() for r in righe if k in prendi(r)]
        nomi = {m[0] for m in _NOME.finditer(cerca)} - {m[0] for m in _NOME.finditer(nuovo)}
        for n in _sostituiti(nomi, chiesto) if nuovo else ():
            fuori += [(n, r) for r in righe if re.search(rf"\b{re.escape(n)}\b", r)]
        for prendi in (_ore, _prezzi):
            prima, dopo = prendi(cerca), prendi(nuovo)
            if len(prima) != 1 or len(dopo) != 1 or prima.keys() == dopo.keys() or not (di := _di_che(cerca) & _di_che(nuovo)):
                continue
            (k, v), = prima.items()
            # solo una frase: un'altra riga di tabella alla stessa ora e' un'altra cosa (un altro giorno)
            fuori += [(v, r) for r in righe if " | " not in r and k in prendi(r) and not dopo.keys() & prendi(r).keys() and di & _di_che(r)]
    return list({(liscio(v), r): (v, r) for v, r in fuori}.values())


def _dette(quali: list[tuple[str, str]]) -> str:
    return "; ".join(f"«{v}» in «{r[:160]}»" for v, r in quali[:5])


def nota(stato: dict, a: dict, chiesto) -> str:
    c = (stato.get("testo_cambiato") or {}).get(_file(a))
    quali = [q for q in _rimasti(c, str(chiesto or "")[:6000]) if q not in c.setdefault("detti", [])] if c else []
    if not quali:
        return ""
    c["detti"] += quali
    return f"\n(Dall'app: in questo stesso documento c'e' ancora {_dette(quali)}. Se e' la stessa cosa va cambiata anche li', adesso, con un'altra chiamata; se e' un'altra, lasciala.)"


def manca(stato: dict, risposta, chiesto) -> str:
    """Risponde, e quel dato c'e' ancora: una volta. Se lo dice lui, lo sa."""
    piano = liscio(str(risposta or "")[:20_000])
    if re.search(r"\b(?:rimast\w|lasciat\w|resta\w*|ancora)\b[^.!?\n]{0,80}\b(?:com'era|vecchi\w|di prima|in fondo|pagina)\b", piano):
        return ""
    for chi, c in (stato.get("testo_cambiato") or {}).items():
        quali = [q for q in _rimasti(c, str(chiesto or "")[:6000]) if q not in c.setdefault("richiesti", [])]
        if quali:
            c["richiesti"] += quali
            return (f"In «{chi}» hai cambiato quel dato, ma in un altro punto c'e' ancora quello di prima: {_dette(quali)}. Se parla della stessa cosa cambialo anche li' (pc_file_cambia, azione «cambia_testo», in «cerca» le parole di quella riga), "
                    "e poi rispondi; se e' un'altra cosa, rispondi com'eri pronto a fare.")
    return ""


_DA_TOGLIERE = re.compile(r"\W{0,3}(?:(?:togli\w*|rimuov\w+|elimin\w+|cancell\w+|via|vuot[ao]|niente|nulla|null|none|remove\w*|delete\w*|empty)\b(?:\s(?:questa|quella|la|tutta|intera|this|the|whole|row|line|riga|voce)){0,5})?\W{0,3}")


_E_UNA_CASELLA = re.compile(r"e' una casella di una tabella, e toglierla da sola lascerebbe il buco\. Sta in questa riga: «([^»\n]{1,1500})»\. Per togliere")
_VIA = re.compile(r"\b(?:togli|toglier|tolgo|elimin|cancell|leva|levar|leviamo|rimuov|via\b|non (?:\w+ ){0,4}piu\b|remove|delete|drop|take out)")


def la_riga_intera(a: dict, errore, chiesto) -> dict | None:
    """«Togli il servizio audio», e nella tabella «Servizio audio» e' il nome della riga: se ne va tutta la riga, non la casella (1/1/2027). None = la parola sta in mezzo alla riga, o non ha chiesto di togliere."""
    m = _E_UNA_CASELLA.search(str(errore or "")[:4000])
    cerca = liscio(str(a.get("cerca") or "")).strip()
    if not m or not cerca or not a.get("togli") or liscio(m[1].partition(" | ")[0]).strip() != cerca or not _VIA.search(liscio(str(chiesto or "")[:6000])):
        return None
    return {**a, "cerca": m[1]}


def una_per_una(a: dict) -> list[dict]:
    """Piu' parole da cambiare in una chiamata sola: {"cerca": ["{{nome}}", "{{corso}}"], "testo": ["Ferri", "yoga"]}. Prima si cercava la lista com'era scritta, e «non c'e' scritto» (2/1/2027). [] = e' una sola, o le due liste non vanno d'accordo."""
    cerca, testo = a.get("cerca"), a.get("testo")
    if isinstance(cerca, list) and len(cerca) == 1 and not isinstance(testo, list):
        return [{**a, "cerca": cerca[0]}] if isinstance(cerca[0], str) and cerca[0].strip() else []
    if not isinstance(cerca, list) or not 0 < len(cerca) <= 30 or not all(isinstance(x, str) and x.strip() for x in cerca):
        return []
    togli = str(a.get("togli")).lower() in ("true", "1", "si", "sì", "yes") and not testo
    if not togli and (not isinstance(testo, list) or len(testo) != len(cerca) or not all(isinstance(x, (str, int, float)) for x in testo)):
        return []
    return [{**a, "cerca": c, **({} if togli else {"testo": str(t)})} for c, t in zip(cerca, cerca if togli else testo)]


def togli_e_basta(a: dict) -> dict:
    """«togli»: true e in «testo» «rimuovi questa riga», o la stessa riga con una casella vuota: la riga va tolta, non riscritta (1/1/2027: nella tabella restava «15:00 |  | Piazza»)."""
    testo = a.get("testo")
    if a.get("azione") != "cambia_testo" or str(a.get("togli")).lower() not in ("true", "1", "si", "sì", "yes") or not isinstance(testo, str) or not testo.strip():
        return a
    caselle, prima = [x.strip() for x in testo.split("|")], [x.strip() for x in str(a.get("cerca") or "").split("|")]
    if _DA_TOGLIERE.fullmatch(liscio(testo[:200]).strip()) or len(prima) > 1 and len(caselle) == len(prima) and all(not x or x == y for x, y in zip(caselle, prima)) and caselle != prima:
        return {k: v for k, v in a.items() if k != "testo"}
    return a
