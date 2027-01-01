"""«Ho tagliato i primi 42 secondi del video e i sottotitoli arrivano in ritardo»: i tempi li sposta un programma, non l'AI a mano (1/1/2027).

Provando Jack con un'AI vera: le sottrazioni le aveva fatte giuste, e poi ricopiando dodici sottotitoli ha messo il tempo di uno sotto al testo di un altro. Con un film intero sono mille. Qui:
- di_quanto(): i secondi da togliere o da aggiungere, dalle parole dell'utente. None = non si capisce, o dice due cose diverse: decide l'AI;
- sposta():    il file coi tempi spostati, senza quelli finiti nel pezzo tagliato, numerato da 1;
- nota():      per l'AI, che lo scrive mettendo «FILE PREPARATO» al posto del testo (file_preparato.py) e poi fa le altre correzioni.
Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_PAROLE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "tredici": 13, "quattordici": 14, "quindici": 15, "sedici": 16, "diciassette": 17, "diciotto": 18, "diciannove": 19}
for _k, _d in enumerate(("venti", "trenta", "quaranta", "cinquanta"), 2):
    _PAROLE |= {_d: _k * 10} | {(_d[:-1] if u[0] in "uo" else _d) + u: _k * 10 + n for u, n in list(_PAROLE.items())[2:11] if n < 10 and u != "una"} | {_d[:-1] + "uno": _k * 10 + 1, _d[:-1] + "un": _k * 10 + 1}
_N = r"(?<![\w.,])(?:\d{1,5}(?:[.,]\d{1,3})?(?!\d)|(?:" + "|".join(sorted(_PAROLE, key=len, reverse=True)) + r")(?!\w))"
_TEMPO = rf"(?:(?P<m>{_N}|prim[oi]) minut[oi](?:(?P<mezzo> e mezzo)|(?: e|,)? (?P<ms>{_N})(?: second[oi])?(?! minut))?|(?P<mezz>mezzo) (?P<che>second[oi]|minuto)|(?P<s>{_N}) ?(?:second[oi]|sec|s)\b(?P<emezzo> e mezzo)?|(?P<mm>\d{{1,3}}):(?P<ss>\d\d)(?: minuti)?)"
_TAGLIATI = re.compile(rf"\b(?:tagliat\w|tolt\w|levat\w|cancellat\w|eliminat\w|accorciat\w|cut|removed|trimmed)\b[^.!?\n]{{0,50}}?\b(?:prim[ie]|inizi\w+|first|dall'inizio|il (?=primo minuto))\b[^.!?\n\d]{{0,24}}?{_TEMPO}(?! (?:finali|alla fine|in fondo))")
_TAGLIATI_3 = re.compile(rf"\bi prim[io]\b[^.!?\n\d]{{0,6}}?{_TEMPO}[^.!?\n]{{0,20}}?\b(?:li ho (?:tagliat|tolt|levat)i|non ci sono piu)\b")
_TAGLIATI_2 = re.compile(rf"\b(?:tagliat\w|tolt\w|levat\w)\b[^.!?\n]{{0,30}}?{_TEMPO}[^.!?\n]{{0,24}}?\b(?:all'inizio|dall'inizio|iniziali|in testa|di sigla)\b")
_TAGLIATA_LA_SIGLA = re.compile(rf"\b(?:tagliat\w|tolt\w|levat\w)\b[^.!?\n]{{0,16}}?\b(?:sigla|titoli di testa|intro)\b[^.!?\n\d]{{0,30}}?{_TEMPO}")
_AGGIUNTI = re.compile(rf"\b(?:aggiunt\w|mess\w|added)\b[^.!?\n]{{0,50}}?{_TEMPO}[^.!?\n]{{0,40}}?\b(?:all'inizio|inizial\w|in testa|prima|sigla|titoli di testa)\b")
_AGGIUNTA_LA_SIGLA = re.compile(rf"\b(?:aggiunt\w|mess\w|added)\b[^.!?\n]{{0,24}}?\b(?:sigla|titoli di testa|intro)\b[^.!?\n\d]{{0,30}}?{_TEMPO}")
# Un difetto si racconta all'indicativo: «arrivano 3 secondi prima». «Mettili 3 secondi prima», «devono uscire 3 secondi prima» e' l'ordine, e va dall'altra parte (ricontrollo dell'1/1/2027: li spostava al contrario)
_ADESSO = r"\b(?:arriva(?:no)?|compai(?:ono|e)|compar(?:e|iscono)|appai(?:ono|e)|appar(?:e|iscono)|esc(?:ono|e)|part(?:ono|e)|sono|stanno|vengono|inizia(?:no)?|comincia(?:no)?|vanno|li (?:vedo|leggo)|si vedono)\b"
_ORDINE = r"\b(?:mett\w{1,6}|spost\w{1,8}|fall[ie]|fai|far(?:e|l[ie])|facciano|dev(?:ono|e)|dovrebbero|vogli(?:o|amo)|vorrei|serv(?:ono|e)|bisogna|port(?:a|al[ie]|ami|arl[ie]))\b"
# «prima della riunione», «prima di sparire» e' un altro discorso; «prima della voce», «prima che parli» no
_FERMO = r"(?! (?:di|del|dello|della|dell'|dei|degli|delle|il|la|l'|le|i) (?!voc|audio|parlat|quando|batt|suon|video|attor|dialog|dovut|necess|personagg))"
_RIT = tuple(re.compile(x) for x in (rf"\b(?:in ritardo|troppo tardi|tardi|con un ritardo)\b[^.!?\n\d]{{0,12}}?{_TEMPO}", rf"{_TEMPO}[^.!?\n\d]{{0,6}}?\b(?:in ritardo|di ritardo|troppo tardi)\b", rf"{_ADESSO}[^.!?\n\d]{{0,30}}?{_TEMPO}[^.!?\n\d]{{0,8}}?\bdopo\b{_FERMO}", rf"\b(?:sono|restano) indietro di {_TEMPO}"))
_ANT = tuple(re.compile(x) for x in (rf"\b(?:in anticipo|troppo presto|con un anticipo)\b[^.!?\n\d]{{0,12}}?{_TEMPO}", rf"{_TEMPO}[^.!?\n\d]{{0,6}}?\b(?:in anticipo|di anticipo|troppo presto)\b", rf"{_ADESSO}[^.!?\n\d]{{0,30}}?{_TEMPO}[^.!?\n\d]{{0,8}}?\bprima\b{_FERMO}", rf"\b(?:sono|vanno) avanti di {_TEMPO}"))
_ANTICIPA = re.compile(rf"\b(?:anticip(?:a|al[ie]|ami|amel[ie]|are|arl[ie])|(?:spost|tir|port)\w{{1,8}} (?:tutt[ie] )?(?:all')?indietro)\b[^.!?\n\d]{{0,30}}?{_TEMPO}")
_RITARDA = re.compile(rf"\b(?:posticip(?:a|al[ie]|ami|amel[ie]|are|arl[ie])|ritard(?:a|al[ie]|ami|amel[ie]|are|arl[ie])|(?:spost|port)\w{{1,8}} (?:tutt[ie] )?(?:in )?avanti)\b[^.!?\n\d]{{0,30}}?{_TEMPO}")
_METTILI_PRIMA = re.compile(rf"{_ORDINE}[^.!?\n\d]{{0,40}}?{_TEMPO} (?:piu )?(?:prima|indietro)\b{_FERMO}")
_METTILI_DOPO = re.compile(rf"{_ORDINE}[^.!?\n\d]{{0,40}}?{_TEMPO} (?:piu )?(?:dopo|avanti|piu tardi)\b{_FERMO}")
# Solo un pezzo, o un tempo che non c'entra: decide l'AI
# «Quelli che stavano nel pezzo tagliato toglili e gli altri rinumerali da 1» e' quello che si fa comunque: non e' «solo un pezzo» (AI vera, 1/1/2027: il programma si fermava li', e l'AI i tempi li sbagliava)
_COL_TAGLIO = re.compile(r"\bquell[ie] (?:che )?(?:(?:stavano|stanno|erano|sono|c'erano|cadevano|cadono|finivano|finiscono|capitavano|capitano|ricadevano|ricadono|parlavano) )?(?:tutt[ie] )?(?:dentro |compres[ie] )?(?:nel|nella|in quel|in quella|in quei|al|alla|nei|dei|del|della) (?:pezz\w|parte|tratto|sigla|intro|taglio|minut\w|second\w|prim[io] (?:\d+|\w+) \w+)(?: (?:che ho )?(?:tagliat|tolt|levat|eliminat)\w)?\b"
                         r"|\b(?:tutti )?gli altri (?:me li |li |vanno |vann\w )?(?:ri)?numer\w+|\b(?:ri)?numer\w+ (?:tutti )?gli altri\b")
_SOLO_UN_PEZZO = re.compile(r"\b(?:solo (?!che\b)|soltanto|ultim\w|numero \d|riga \d|in poi|gli altri|dal minuto|dal secondo|dalla meta|a meta|verso la fine|alla fine arriv\w+|second[ao] (?:parte|meta)|ogni (?:riga|sottotitolo)|almeno|restare|durare|dopo (?:\d+ minut|(?:il|i) (?!prim)\w+ minut)\w*|quelli (?:dopo|prima|del|che)|dopo i primi (?:\d+|\w+) minut\w)\b")
_NON_E_IL_VIDEO = re.compile(r"\b(?:rumor|music|audio|volum|fruscio|sottofond|logo|scritt|canzon|suon|color|luc[ei]|nei prim|dai prim)\w*")
_RIGA = re.compile(r"^[ \t]{0,8}(?:(\d{1,3}):)?(\d{1,2}):(\d\d)([.,])(\d{1,3})[ \t]{0,8}-->[ \t]{0,8}(?:(\d{1,3}):)?(\d{1,2}):(\d\d)[.,](\d{1,3})([^\n]{0,200})$", re.M)
_RESTO = re.compile(r"\b(?:corregg\w+|sostitu\w+|scritt\w (?:male|sbagliat\w)|cambi\w+|si scrive|si chiama|tradu\w+)\b")
MASSIMO = 3_000_000


def _n(x) -> float:
    return 1 if x in ("primo", "primi") else _PAROLE[x] if x in _PAROLE else float(str(x).replace(",", "."))


def _secondi(m: re.Match) -> float:
    g = m.groupdict()
    if g["s"]:
        return _n(g["s"]) + (.5 if g["emezzo"] else 0)
    if g["mezz"]:
        return 30 if g["che"] == "minuto" else .5
    if g["m"]:
        return _n(g["m"]) * 60 + (30 if g["mezzo"] else _n(g["ms"]) if g["ms"] else 0)
    return int(g["mm"]) * 60 + int(g["ss"])


def di_quanto(chiesto) -> float | None:
    """Meno: vanno prima. «Arrivano 3 secondi in ritardo» → -3.0."""
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    trovati = set()
    for segno, quali in ((-1, (_TAGLIATI, _TAGLIATI_2, _TAGLIATI_3, _TAGLIATA_LA_SIGLA, *_RIT, _ANTICIPA, _METTILI_PRIMA)), (1, (_AGGIUNTI, _AGGIUNTA_LA_SIGLA, *_ANT, _RITARDA, _METTILI_DOPO))):
        for r in quali:
            for m in r.finditer(piano):
                if r in (_TAGLIATI, _TAGLIATI_2, _AGGIUNTI) and _NON_E_IL_VIDEO.search(m[0]):   # «ho levato il rumore nei primi 30 secondi»
                    return None
                trovati.add(segno * _secondi(m))
    trovati -= {0}
    return trovati.pop() if len(trovati) == 1 and not _SOLO_UN_PEZZO.search(_COL_TAGLIO.sub(" ", piano)) else None


def _scrivi(ms: int, ore: bool, segno: str) -> str:
    s, ms = divmod(ms, 1000)
    return (f"{s // 3600:02d}:" if ore or s >= 3600 else "") + f"{s // 60 % 60:02d}:{s % 60:02d}{segno}{ms:03d}"


def sposta(testo, secondi: float) -> dict:
    """{"testo", "quanti", "via": [i testi tolti], "a_meta": quanti cominciavano nel pezzo tagliato e finiscono dopo}. {} = non sono sottotitoli."""
    testo = str(testo or "").replace("\r\n", "\n").lstrip("\ufeff")
    if len(testo) > MASSIMO or len(trovate := list(_RIGA.finditer(testo))) < 1:
        return {}
    if len(trovate) != testo.count("-->"):   # una riga dei tempi scritta in un modo che non si legge: non si sposta niente a meta'
        return {}
    di, pezzi, via, a_meta = round(secondi * 1000), [], [], 0
    ms = lambda h, mi, s, f: ((int(h or 0) * 60 + int(mi)) * 60 + int(s)) * 1000 + int(f.ljust(3, "0"))  # noqa: E731
    vtt = testo.lstrip().upper().startswith("WEBVTT")
    if vtt:   # le note, lo stile e i nomi dei blocchi restano dove sono
        for blocco in re.split(r"\n[ \t]*\n+", testo.strip("\n")):
            sue = list(_RIGA.finditer(blocco))
            if len(sue) != 1:
                if sue:
                    return {}
                pezzi.append(blocco)
                continue
            m = sue[0]
            da, a = ms(m[1], m[2], m[3], m[5]) + di, ms(m[6], m[7], m[8], m[9]) + di
            if a <= 0:
                via.append(" ".join(blocco[m.end():].split())[:80])
                continue
            a_meta += da < 0
            pezzi.append(f"{blocco[:m.start()]}{_scrivi(max(da, 0), bool(m[1]), m[4])} --> {_scrivi(a, bool(m[6]), m[4])}{m[10].rstrip()}{blocco[m.end():]}")
        quanti = len(trovate) - len(via)
        return {"testo": "\n\n".join(pezzi) + "\n", "quanti": quanti, "via": via, "a_meta": a_meta, "numerati": False} if quanti else {}
    prima = lambda m: testo[:m.start()].rstrip("\n").rsplit("\n", 1)[-1].strip()  # noqa: E731
    numerato = all(re.fullmatch(r"\d{1,6}", prima(m)) for m in trovate)
    for i, m in enumerate(trovate):
        da, a = ms(m[1], m[2], m[3], m[5]) + di, ms(m[6], m[7], m[8], m[9]) + di
        corpo = testo[m.end():trovate[i + 1].start() if i + 1 < len(trovate) else len(testo)].strip("\n")
        if i + 1 < len(trovate) and numerato:   # il numero del prossimo sta in fondo a questo
            corpo = re.sub(r"(?:^|\n)[ \t]*\d{1,6}[ \t]*\Z", "", corpo)
        corpo = corpo.strip("\n").rstrip()
        if a <= 0:
            via.append(" ".join(corpo.split())[:80])
            continue
        a_meta += da < 0
        pezzi.append(f"{len(pezzi) + 1}\n{_scrivi(max(da, 0), bool(m[1]), m[4])} --> {_scrivi(a, bool(m[6]), m[4])}{m[10].rstrip()}\n{corpo}\n")
    if not pezzi:
        return {}
    return {"testo": "\n".join(pezzi), "quanti": len(pezzi), "via": via, "a_meta": a_meta, "numerati": True}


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
    stato["sottotitoli_pronti"] = _tempi(c["testo"])
    stato["file_preparato"] = {"testo": c["testo"], "righe": [], "campi": [], "segno": ";", "note": [], "saltate": []}
    nuovo = re.search(r"\b(?:una copia|file nuovo|nuovo file|altro file|a parte|senza toccare|non toccare|lascia\w* (?:com'e|quello|l'originale))\b", piano)   # se no si aggiusta quello che ha
    quanto = f"{abs(di):g}".replace(".", ",")
    return (f"\n\nFILE GIA' PREPARATO da Jack con un programma: {quali[0]}, coi tempi {'anticipati' if di < 0 else 'spostati avanti'} di {quanto} second{'o' if abs(di) == 1 else 'i'} uno per uno, {c['quanti']} sottotitol{'o' if c['quanti'] == 1 else 'i'}{(' numerato 1' if c['quanti'] == 1 else ' numerati da 1') if c['numerati'] else ''}"
            + (f"; tolti {len(c['via'])} che stavano tutti nel pezzo tagliato ({'; '.join(f'«{v}»' for v in c['via'][:6])})" if c["via"] else "") + (f"; {c['a_meta']} che cominciava prima del taglio adesso comincia da zero" if c["a_meta"] else "")
            + f". I tempi non rifarli tu. Scrivilo con pc_file_cambia {{\"azione\": \"scrivi\", \"file\": [\"{quali[0]}\"], \"testo\": \"FILE PREPARATO\"{'' if nuovo else ', \"sostituisci\": true'}}}: al posto di quelle due parole Jack mette tutto il contenuto."
            + (" Le altre correzioni che ha chiesto falle subito dopo, sul file nuovo, con «cambia_testo»." if _RESTO.search(piano) else "") + f"\nComincia cosi':\n{c['testo'][:400]}")


_UNO = re.compile(r"(?:(\d{1,2}):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})\s{0,4}-->\s{0,4}(?:(\d{1,2}):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})")


def _tempi(testo) -> list[tuple[int, int]]:
    ms = lambda o, m, s, x: ((int(o or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int(x.ljust(3, "0"))  # noqa: E731
    return [(ms(*m.groups()[:4]), ms(*m.groups()[4:])) for m in _UNO.finditer(str(testo or "")[:2_000_000])]


def fermo(stato: dict, a: dict) -> str:
    """I tempi li ha rifatti a mano, e uno non torna (1/1/2027: 2:46,6 meno 42 secondi faceva 2:04,3). Una volta sola: "" = va bene, o sono altri sottotitoli."""
    giusti = stato.get("sottotitoli_pronti")
    if not giusti or stato.get("sottotitoli_detto") or not isinstance(a.get("testo"), str) or "-->" not in a["testo"]:
        return ""
    suoi = _tempi(a["testo"])
    if suoi == giusti or len(set(suoi) & set(giusti)) * 2 < len(giusti) and len(suoi) != len(giusti):
        return ""
    stato["sottotitoli_detto"] = True
    bello = lambda x: " --> ".join(_scrivi(t, True, ",") for t in x)  # noqa: E731
    diversi = [f"{bello(s)} invece di {bello(g)}" for s, g in zip(suoi, giusti) if s != g][:3] if len(suoi) == len(giusti) else [f"sono {len(suoi)} invece di {len(giusti)}"]
    return ("NON SCRITTO ANCORA: i tempi non sono quelli calcolati dal programma (" + "; ".join(diversi) + "). Rifai la stessa chiamata con \"testo\": \"FILE PREPARATO\": Jack ci mette tutti i sottotitoli coi tempi giusti. Le correzioni alle parole falle dopo, con «cambia_testo». Se invece l'utente voleva proprio i tuoi, ripeti questa chiamata.")
