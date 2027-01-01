"""«Togli dallo statuto l'articolo 5 e rinumera quelli dopo; nel testo ogni tanto c'è "vedi l'articolo tale", devono tornare anche quelli» (1/1/2027).

Statuti, regolamenti, contratti: togliere un articolo e' un lavoro da computer. Un numero sbagliato in mezzo a undici articoli non lo vede nessuno, e l'AI riscriveva tutto il documento a mano. Qui:
- chiesto_via():  quale articolo (o punto, clausola, capitolo) vuole tolto, e se vuole gli altri in fila;
- senza():        le righe nuove: via quell'articolo, un numero in meno a quelli dopo, e i rimandi che tornano. «L'articolo 36 del Codice civile» non e' di questo documento, e resta;
- prepara(), nota(), sua(), fermo():  la chiamata gia' pronta per l'AI, e chi riscrive tutto a mano si ferma una volta.
Se i numeri non sono in fila, o non si capisce dove finisce l'articolo, non si fa niente e decide l'AI. Sta sul server."""
from __future__ import annotations

import json
import re

from . import originale_resta
from .quale_riga import liscio

PRONTO = "PRONTO"
TIPI = (".docx", ".docm", ".odt", ".txt", ".md")
_CHE = r"articol[oi]|artt?\.?|clausol[ae]|punt[oi]|capitol[oi]|paragraf[oi]|§|article|clause|section|chapter"
_NUMERI = {"primo": 1, "secondo": 2, "terzo": 3, "quarto": 4, "quinto": 5, "sesto": 6, "settimo": 7, "ottavo": 8, "nono": 9, "decimo": 10, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12}
_TOGLI = r"(?:togli|tolg|elimin|cancell|lev|rimuov|abol|sopprim|via|remov|delet)\w*"
_QUALE = rf"(?:l'|il |la |lo |the )?(?P<che>{_CHE}) ?(?:numero |n\.? ?)?(?P<n>\d{{1,3}}|{'|'.join(_NUMERI)})\b"
_IN_FILA = re.compile(r"\b(?:ri-?numer\w*|renumber\w*|numerazion\w*|scal(?:a|are|ano|ino|ali)\b|(?:rimett|mett|sistem|aggiust|corregg)\w* (?:\w+ ){0,4}(?:numer\w+|in fila)|(?:i|gli altri|tutti i) numeri (?:\w+ ){0,3}(?:tornino|tornano|devono|giust\w|in fila|a posto))\b")
_PAROLE = {"articolo": r"(?:articol[oi]|artt?\.?|article)", "clausola": r"(?:clausol[ae]|clause)", "punto": r"punt[oi]", "capitolo": r"(?:capitol[oi]|cap\.?|chapter)", "paragrafo": r"(?:paragraf[oi]|par\.?|§§?|section)"}
_TITOLO = {"articolo": r"(?:articolo|art\.?|article)", "clausola": r"(?:clausola|clause)", "punto": r"punto", "capitolo": r"(?:capitolo|cap\.?|chapter)", "paragrafo": r"(?:paragrafo|par\.?|§|section)"}   # uno solo: «artt. 2-3» non e' un titolo
_DI_FUORI = re.compile(r"^[^.;:\n]{0,70}?\b(?:cod(?:ice|\.)|c\.? ?c\.?\b|c\.? ?p\.?\b|legge|l\. ?\d|d\.? ?lgs|d\.? ?l\.|d\.? ?p\.? ?r|decreto|costituzione|gdpr|regolamento (?:ue|europeo|\(ue\)|comunale|edilizio|di polizia)|direttiva|ccnl|contratto collettivo|testo unico|t\.? ?u\.?|trattato|dello statuto (?:dei|comunale|della regione)|statuto dei lavoratori)", re.I)
_TRA = r"(?:\s{0,2}(?:,|;|e|ed|o|od|oppure|-|–|al|a|fino all?'?|and|or|to)\s{0,2}(?:l'|il |la |all'|dell'|the )?)"


def chiesto_via(chiesto) -> tuple[str, int] | None:
    """(«articolo», 5). None = non l'ha chiesto, o ne vuole togliere piu' d'uno."""
    piano = liscio(str(chiesto or "")[:5000]).replace("’", "'")
    trovati = {(next(k for k, v in _PAROLE.items() if re.fullmatch(v, m["che"])), int(n) if (n := m["n"]).isdigit() else _NUMERI[n]) for m in _trova(piano)}
    if any(re.match(r" ?(?:,|e|ed|and) (?:l'|il |la |anche )?(?:\d{1,3}\b|" + "|".join(rf"{x}\b" for x in _NUMERI) + ")", piano[m.end("n"):]) for m in _trova(piano)):
        return None   # «gli articoli 5 e 6»
    return trovati.pop() if len(trovati) == 1 and _IN_FILA.search(piano) else None


_VIA_1 = re.compile(rf"\b{_TOGLI}\b[^.;!?\n]{{0,60}}?\b{_QUALE}")
_VIA_2 = re.compile(rf"\b{_QUALE}[^.;!?\n]{{0,60}}?\b(?:va |da |deve essere |e da )?(?:togliere|tolto|tolta|eliminar\w|eliminat\w|cancellar\w|cancellat\w|levat\w|levar\w|abolit\w|removed|deleted)\b")


def _trova(piano: str):
    return [*_VIA_1.finditer(piano)] or [*_VIA_2.finditer(piano)]


def _titoli(righe: list[str], parola: str) -> list[tuple[int, int]]:
    """[(riga, numero)] dei titoli: «Articolo 5 - La quota», «Art. 5», e per i punti anche «5. La quota»."""
    come = re.compile(rf"\s{{0,6}}(?:#{{1,4}}\s+)?(?:\*\*)?{_TITOLO[parola]}\s{{0,3}}(?:n\.?\s?)?(\d{{1,3}})(?!\d)(?![\w-]*\s?(?:bis|ter|quater))\s{{0,3}}(?=$|[-–—](?!\s?\d)|[:.)*(]|(?-i:[A-ZÀ-Ý\"«]))", re.I)
    fuori = [(i, int(m[1])) for i, r in enumerate(righe) if len(r) < 200 and (m := come.match(r))]
    if not fuori and parola != "articolo":
        nudo = re.compile(r"\s{0,6}(?:#{1,4}\s+)?(?:\*\*)?(\d{1,3})\s?[.)]\s+\S")
        fuori = [(i, int(m[1])) for i, r in enumerate(righe) if (m := nudo.match(r))]
    return fuori


def senza(righe: list[str], parola: str, n: int) -> tuple[list[str], list[str], int] | None:
    """(le righe nuove, le righe dove si nominava proprio quello tolto, quanti rimandi sono cambiati). None = non si capisce."""
    titoli = _titoli(righe, parola)
    numeri = [k for _i, k in titoli]
    if len(numeri) < 2 or numeri != list(range(numeri[0], numeri[0] + len(numeri))) or numeri[0] not in (0, 1) or n not in numeri or n == numeri[-1]:
        return None   # l'ultimo: dove finisce non si sa, sotto possono esserci le firme
    if any(re.search(rf"\b{_PAROLE[parola]}\s?\d+\s?-?\s?(?:bis|ter|quater)\b", r, re.I) for r in righe):
        return None
    k, ultimo = numeri.index(n), numeri[-1]
    da, a = titoli[k][0], titoli[k + 1][0]
    if sotto := next((i for i in range(da + 1, a) if re.match(r"\s{0,6}(?:#{1,4}\s+)?(?:\*\*)?(?:titolo|capo|sezione|parte|allegat\w)\s+(?:[IVXLC]+|\d+|[A-Z])\b", righe[i], re.I)), None):
        a = sotto   # «CAPO III», fra un articolo e l'altro: resta
    capi, rotti, quanti = {i for i, _n in titoli}, [], 0
    rimando = re.compile(rf"(?<![\w.]){_PAROLE[parola]}\s{{0,3}}(?:n\.?\s?)?\d{{1,3}}(?![\d])(?:{_TRA}\d{{1,3}}(?![\d]))*", re.I)
    un_numero = re.compile(r"\d{1,3}")
    nudi = not any(re.match(rf"\s{{0,6}}(?:#{{1,4}}\s+)?(?:\*\*)?{_PAROLE[parola]}", righe[i], re.I) for i, _n in titoli)

    def meno(m) -> str:
        return str(int(m[0]) - 1) if n < int(m[0]) <= ultimo else m[0]

    fuori = []
    for i, r in enumerate(righe):
        if da <= i < a:
            continue
        pezzi, dove, mio = [], 0, False
        if i in capi:   # il titolo: solo il suo numero
            t = un_numero.search(r)
            pezzi, dove = [r[:t.start()], meno(t)], t.end()
        for m in rimando.finditer(r, dove):
            if _DI_FUORI.match(r[m.end():m.end() + 90]) or nudi and parola != "punto":
                continue
            suoi = [int(x) for x in un_numero.findall(m[0])]
            mio = mio or n in suoi
            nuovo = un_numero.sub(meno, m[0])
            quanti += nuovo != m[0]
            pezzi += [r[dove:m.start()], nuovo]
            dove = m.end()
        intera = "".join(pezzi) + r[dove:]
        fuori.append(intera)
        if mio:
            rotti.append(intera)
    return fuori, rotti, quanti


def prepara(stato: dict, chiesto, testi: dict[str, str]) -> dict | None:
    """{"dove", "in", "parola", "n", "rotti"}: il documento, e dove va quello nuovo. None = non serve."""
    if stato.get("articoli") or not stato.get("sul_pc") or not (via := chiesto_via(chiesto)):
        return None
    buoni = [(d, fatto) for d, t in list(testi.items())[:8] if str(d).lower().endswith(TIPI) and (fatto := senza(str(t or "").split("\n")[:4000], *via))]
    if len(buoni) != 1:
        return None
    dove, (_righe, rotti, quanti) = buoni[0]
    nuovo = originale_resta.nuovo(dove) if (resta := originale_resta.vuole(chiesto)) else dove
    stato["articoli"] = {"dove": dove, "in": nuovo, "resta": resta, "parola": via[0], "n": via[1], "rotti": [" ".join(r.split())[:160] for r in rotti], "rimandi": quanti, "fatto": ""}
    return stato["articoli"]


def chiamata(c: dict) -> tuple[str, dict]:
    return "pc_file_cambia", {"azione": "scrivi", "file": [c["in"]], "testo": PRONTO, **({} if c["resta"] else {"sostituisci": True})}


def nota(stato: dict) -> str:
    if not (c := stato.get("articoli")):
        return ""
    return (f"\n\n(Dall'app, non dall'utente) Il documento senza {c['parola']} {c['n']} e' gia' pronto: quelli dopo sono rinumerati, {c['rimandi']} rimandi nel testo sono corretti, e titoli, grassetti e intestazione restano com'erano. Non riscriverlo a mano: pc_file_cambia {json.dumps(chiamata(c)[1], ensure_ascii=False)}"
            + (f". Il file di adesso («{originale_resta.solo(c['dove'])}») resta com'e', come vuole l'utente. Se ha detto lui come chiamare quello nuovo, cambia solo il nome in «file»" if c["resta"] else "") + "."
            + (f" ATTENZIONE, dillo all'utente: l'{c['parola']} {c['n']} era nominato anche qui, e ora non c'e' piu': «" + "»; «".join(c["rotti"][:4]) + "». Quelle parole le decide lui." if c["rotti"] else ""))


def sua(stato: dict, azione: str, a: dict) -> bool:
    return bool(stato.get("articoli")) and azione == "scrivi" and "dati" not in a and bool(re.fullmatch(rf"\W*{PRONTO}\W*", str(a.get("testo") or "").strip()))


def ritira(stato: dict) -> None:
    """E' fatto: la promessa, che ha il nome scelto dall'app, non vale piu'."""
    for k in ("da_fare_lei", "manca_di_sicuro", "date_pronte"):
        if stato.get(k):
            stato[k] = [c for c in stato[k] if c[1].get("testo") != PRONTO]


def fermo(stato: dict, azione: str, a: dict) -> str:
    """Riscrive tutto lo statuto a mano, o cambia un numero alla volta: una volta si ferma. "" = si puo'."""
    c = stato.get("articoli")
    if not c or c["fatto"] or c.get("detto") or azione not in ("scrivi", "cambia_testo", "crea_file"):
        return ""
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    lungo = len(re.findall(rf"(?im)^\W{{0,6}}{_PAROLE[c['parola']]}\s?\d", str(a.get("testo") or ""))) >= 3
    if not lungo and not (azione == "cambia_testo" and file and liscio(originale_resta.solo(file[0])) == liscio(originale_resta.solo(c["dove"]))):
        return ""
    c["detto"] = True
    return f"NON SCRITTO ANCORA: il documento nuovo e' gia' pronto, con i numeri giusti e l'aspetto di prima. Mettilo con pc_file_cambia {json.dumps(chiamata(c)[1], ensure_ascii=False)}. Le altre modifiche falle dopo, su quel file. Se invece serve proprio questa, ripeti la stessa chiamata."
