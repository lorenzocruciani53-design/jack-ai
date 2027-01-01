"""«Ho tagliato i primi 42 secondi del video e i sottotitoli arrivano in ritardo»: i tempi li sposta un programma, non l'AI a mano (1/1/2027).

Provando Jack con un'AI vera: le sottrazioni le aveva fatte giuste, e poi ricopiando dodici sottotitoli ha messo il tempo di uno sotto al testo di un altro. Con un film intero sono mille. Qui:
- di_quanto(): i secondi da togliere o da aggiungere, dalle parole dell'utente. None = non si capisce, o dice due cose diverse: decide l'AI;
- sposta():    il file coi tempi spostati, senza quelli finiti nel pezzo tagliato, numerato da 1;
- nota():      per l'AI, che lo scrive mettendo «FILE PREPARATO» al posto del testo (file_preparato.py) e poi fa le altre correzioni.
Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_PAROLE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50, "mezzo": .5}
_N = r"(?:\d{1,5}(?:[.,]\d{1,3})?|" + "|".join(_PAROLE) + ")"
_TEMPO = rf"(?:(?P<m>{_N}) minut[oi](?:(?: e|,)? (?:(?P<ms>{_N})(?: second[oi])?|(?P<mezzo>mezzo)))?|(?P<s>{_N}) second[oi](?P<emezzo> e mezzo)?|(?P<mm>\d{{1,3}}):(?P<ss>\d\d)(?: minuti)?)"
_TAGLIATI = re.compile(rf"\b(?:tagliat\w|tolt\w|levat\w|cancellat\w|eliminat\w|accorciat\w|cut|removed|trimmed)\b[^.!?\n]{{0,50}}?\b(?:prim[ie]|inizi\w+|first|dall'inizio)\b[^.!?\n\d]{{0,24}}?{_TEMPO}(?! (?:finali|alla fine|in fondo))")
_TAGLIATI_2 = re.compile(rf"\b(?:tagliat\w|tolt\w|levat\w)\b[^.!?\n]{{0,30}}?{_TEMPO}[^.!?\n]{{0,24}}?\b(?:all'inizio|dall'inizio|iniziali|in testa|di sigla)\b")
_AGGIUNTI = re.compile(rf"\b(?:aggiunt\w|mess\w|added)\b[^.!?\n]{{0,50}}?{_TEMPO}[^.!?\n]{{0,40}}?\b(?:all'inizio|inizial\w|in testa|prima|sigla|titoli di testa)\b")
_RITARDO = re.compile(rf"(?:\b(?:in ritardo|troppo tardi)\b[^.!?\n\d]{{0,12}}?{_TEMPO}|{_TEMPO}[^.!?\n]{{0,12}}?\b(?:in ritardo|di ritardo|dopo|troppo tardi)\b)".replace("?P<", "?P<A", 7).replace("?P<", "?P<B").replace("?P<BA", "?P<A"))
_ANTICIPO = re.compile(rf"(?:\b(?:in anticipo|troppo presto)\b[^.!?\n\d]{{0,12}}?{_TEMPO}|{_TEMPO}[^.!?\n]{{0,12}}?\b(?:in anticipo|di anticipo|prima|troppo presto)\b)".replace("?P<", "?P<A", 7).replace("?P<", "?P<B").replace("?P<BA", "?P<A"))
_ANTICIPA = re.compile(rf"\b(?:anticip(?:a|al[ie]|ami|are|arl[ie])|spost\w{{1,6}} indietro|tir\w{{1,6}} indietro)\b[^.!?\n\d]{{0,30}}?{_TEMPO}")
_RITARDA = re.compile(rf"\b(?:posticip(?:a|al[ie]|ami|are|arl[ie])|ritard(?:a|al[ie]|ami|are|arl[ie])|spost\w{{1,6}} (?:in )?avanti)\b[^.!?\n\d]{{0,30}}?{_TEMPO}")
_RIGA = re.compile(r"^[ \t]{0,8}(?:(\d{1,3}):)?(\d{1,2}):(\d\d)([.,])(\d{1,3})[ \t]{1,8}-->[ \t]{1,8}(?:(\d{1,3}):)?(\d{1,2}):(\d\d)[.,](\d{1,3})([^\n]{0,200})$", re.M)
_RESTO = re.compile(r"\b(?:corregg\w+|sostitu\w+|scritt\w (?:male|sbagliat\w)|cambi\w+|si scrive|si chiama|tradu\w+)\b")
MASSIMO = 3_000_000


def _n(x) -> float:
    return _PAROLE[x] if x in _PAROLE else float(str(x).replace(",", "."))


def _secondi(m: re.Match) -> float:
    d = m.groupdict()
    for davanti in ("", "A", "B"):
        g = lambda k: d.get(davanti + k)  # noqa: B023, E731
        if g("s"):
            return _n(g("s")) + (.5 if g("emezzo") else 0)
        if g("m"):
            return _n(g("m")) * 60 + (_n(g("ms")) if g("ms") else 30 if g("mezzo") else 0)
        if g("mm"):
            return int(g("mm")) * 60 + int(g("ss"))
    return 0


def di_quanto(chiesto) -> float | None:
    """Meno: vanno prima. «Arrivano 3 secondi in ritardo» → -3.0."""
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    trovati = {segno * _secondi(m) for segno, quali in ((-1, (_TAGLIATI, _TAGLIATI_2, _RITARDO, _ANTICIPA)), (1, (_AGGIUNTI, _ANTICIPO, _RITARDA))) for r in quali for m in r.finditer(piano)} - {0}
    return trovati.pop() if len(trovati) == 1 else None


def _scrivi(ms: int, ore: bool, segno: str) -> str:
    s, ms = divmod(ms, 1000)
    return (f"{s // 3600:02d}:" if ore or s >= 3600 else "") + f"{s // 60 % 60:02d}:{s % 60:02d}{segno}{ms:03d}"


def sposta(testo, secondi: float) -> dict:
    """{"testo", "quanti", "via": [i testi tolti], "a_meta": quanti cominciavano nel pezzo tagliato e finiscono dopo}. {} = non sono sottotitoli."""
    testo = str(testo or "").replace("\r\n", "\n").lstrip("\ufeff")
    if len(testo) > MASSIMO or len(trovate := list(_RIGA.finditer(testo))) < 1:
        return {}
    di, pezzi, via, a_meta = round(secondi * 1000), [], [], 0
    vtt = testo.lstrip().upper().startswith("WEBVTT")
    for i, m in enumerate(trovate):
        ms = lambda h, mi, s, f: ((int(h or 0) * 60 + int(mi)) * 60 + int(s)) * 1000 + int(f.ljust(3, "0"))  # noqa: E731
        da, a = ms(m[1], m[2], m[3], m[5]) + di, ms(m[6], m[7], m[8], m[9]) + di
        corpo = testo[m.end():trovate[i + 1].start() if i + 1 < len(trovate) else len(testo)].strip("\n")
        if i + 1 < len(trovate):   # il numero del prossimo sta in fondo a questo
            corpo = re.sub(r"(?:^|\n)[ \t]*\d{1,6}[ \t]*\Z", "", corpo)
        corpo = corpo.strip("\n").rstrip()
        if a <= 0:
            via.append(" ".join(corpo.split())[:80])
            continue
        a_meta += da < 0
        pezzi.append(("" if vtt and not re.search(r"\n[ \t]*\d{1,6}[ \t]*\n[^\n]*-->", "\n" + testo) else f"{len(pezzi) + 1}\n") + f"{_scrivi(max(da, 0), bool(m[1]), m[4])} --> {_scrivi(a, bool(m[6]), m[4])}{m[10].rstrip()}\n{corpo}\n")
    if not pezzi:
        return {}
    return {"testo": ("WEBVTT\n\n" if vtt else "") + "\n".join(pezzi), "quanti": len(pezzi), "via": via, "a_meta": a_meta}


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Il file e' pronto, e come si scrive. Una volta, e solo se di sottotitoli ne ha letto uno solo fra quelli nominati."""
    if stato.get("file_preparato") or (di := di_quanto(chiesto)) is None:
        return ""
    piano = liscio(str(chiesto or "")[:6000])
    quali = [d for d, t in testi.items() if d.lower().endswith((".srt", ".vtt")) and _RIGA.search(str(t or "")[:20_000])]
    if len(quali) > 1:
        quali = [d for d in quali if liscio(re.split(r"[\\/]", d)[-1].rsplit(".", 1)[0]) in piano]
    if len(quali) != 1 or not (c := sposta(testi[quali[0]].partition("\n\n(Testo scritto da altri")[0], di)):
        return ""
    stato["file_preparato"] = {"testo": c["testo"], "righe": [], "campi": [], "segno": ";", "note": [], "saltate": []}
    nuovo = re.search(r"\b(?:una copia|file nuovo|nuovo file|altro file|a parte|senza toccare|non toccare|lascia\w* (?:com'e|quello|l'originale))\b", piano)   # se no si aggiusta quello che ha
    quanto = f"{abs(di):g}".replace(".", ",")
    return (f"\n\nFILE GIA' PREPARATO da Jack con un programma: {quali[0]}, coi tempi {'anticipati' if di < 0 else 'spostati avanti'} di {quanto} second{'o' if abs(di) == 1 else 'i'} uno per uno, {c['quanti']} sottotitoli numerati da 1"
            + (f"; tolti {len(c['via'])} che stavano tutti nel pezzo tagliato ({'; '.join(f'«{v}»' for v in c['via'][:6])})" if c["via"] else "") + (f"; {c['a_meta']} che cominciava prima del taglio adesso comincia da zero" if c["a_meta"] else "")
            + f". I tempi non rifarli tu. Scrivilo con pc_file_cambia {{\"azione\": \"scrivi\", \"file\": [\"{quali[0]}\"], \"testo\": \"FILE PREPARATO\"{'' if nuovo else ', \"sostituisci\": true'}}}: al posto di quelle due parole Jack mette tutto il contenuto."
            + (" Le altre correzioni che ha chiesto falle subito dopo, sul file nuovo, con «cambia_testo»." if _RESTO.search(piano) else "") + f"\nComincia cosi':\n{c['testo'][:400]}")
