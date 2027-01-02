"""«In fondo c'è scritto da quando vale, mettici primo febbraio 2027» (1/1/2027).

Un listino in Excel con sotto «Listino in vigore dal 1° marzo 2026 - prezzi IVA inclusa»: Jack ha risposto «in fondo ho messo che vale dal 1° febbraio 2027» e la casella era rimasta quella di prima.
Quale riga sia si vede: e' l'unica, fuori dalle tabelle, con una data dentro. La casella la trova il programma, la data cambia e il resto della frase no. Nel dubbio resta com'e'."""
from __future__ import annotations

import io
import json
import re

from .data_in_fondo import _ANCHE_L_ALTRA, _IN_FONDO, _MESI, _NON_LA_VUOLE, _UNA_DATA, _come_quella, _di_che_giorno

_METTI = re.compile(r"\b(?:mett|scriv|cambi|aggiorn|corregg|sostitu|sistem|port|divent)\w*", re.I)
# dove sta: in fondo, in cima, «c'è scritto», «dove dice», «la data di validità», «vale dal»
_LI = re.compile(r"\b(?:c['’]?\s?[eè]['’]? scritt\w|dove (?:dice|c['’]?\s?[eè])|in cima|in testa|in alto|in vigore|validit[aà]|(?:da quando )?val(?:e|gono|ido|idi)|intestazione|titolo|data (?:di|del|in|che))\b", re.I)
_ALTRO = re.compile(r"\b(?:colonna|ogni riga|su ogni|tutte le righe|file nuovo|in una copia|promemoria|calendario|mail|messaggio)\b", re.I)
_PRIMO = re.compile(rf"\b(?:il |al |dal )?primo\s+(?=(?:{'|'.join(_MESI)})\b)", re.I)


_UNA_RIGA_NUOVA = re.compile(r"\b(?:mett|scriv|aggiung|inser)\w*\s+(?:\w+\s+){0,4}?(?:(?:il|un|come|questo|per) titolo|una? (?:riga|scritta|frase|nota|intestazione)|la scritta|scritto)\b|\btitolo\s*[«\"“:]", re.I)
_TRA_VIRGOLETTE = re.compile(r"«[^»\n]{0,300}»|\"[^\"\n]{0,300}\"|“[^”\n]{0,300}”")
_DI_VALIDITA = re.compile(r"\b(?:vigore|valid\w*|val(?:e|gono|evol\w)|decorr\w*|aggiornat\w*|dal(?:l['’])?|in uso|validit[aà]|scad\w*|prezzi (?:al|dal|del)|listino|edizione|versione|effective|valid|updated|as of)\b", re.I)


def _e_quella(riga: str, chiesto) -> bool:
    """La riga del foglio e' quella di cui parla: dice da quando vale, o ha una parola della richiesta che non e' un mese. «Prezzi concordati con Aldo il 3 marzo» non c'entra col listino (1/1/2027)."""
    suo = lambda t: set(re.findall(r"[^\W\d_]{5,}", _UNA_DATA.sub(" ", str(t)).lower())) - {"prezzi", "euro", "foglio", "listino", *_MESI}  # noqa: E731
    return bool(_DI_VALIDITA.search(_UNA_DATA.sub(" ", riga)) or _DI_VALIDITA.search(riga) or suo(riga) & suo(str(chiesto)[:6000]))


def _voluta(chiesto) -> re.Match | None:
    """La data detta in una frase che dice anche dove va. Una sola, se no niente."""
    trovate = []
    for frase in re.split(r"[;!?\n]|\.(?!\w)", str(chiesto or "")[:6000]):
        f = _PRIMO.sub(lambda m: re.sub(r"(?i)primo\s+", "1 ", m[0]), frase)
        date = list(_UNA_DATA.finditer(f))
        if _UNA_RIGA_NUOVA.search(f) or any(_UNA_DATA.search(v[0]) for v in _TRA_VIRGOLETTE.finditer(f)):   # «mettimi in cima il titolo «Listino in vigore dal 1 febbraio»»: e' una riga nuova
            continue
        if date and _METTI.search(f) and (_IN_FONDO.search(f) or _LI.search(f)) and not _NON_LA_VUOLE.search(f) and not _ALTRO.search(f) and not _ANCHE_L_ALTRA.search(f):
            trovate += date
    return trovate[0] if len(trovate) == 1 else None


def _sole(testo) -> list[str]:
    """Le righe fuori dalle tabelle: una casella piena e basta."""
    fuori = []
    for r in str(testo or "")[:400_000].split("\n"):
        piene = [c.strip() for c in r.split(" | ") if c.strip() and c.strip() != "(vuota)"]
        if len(piene) == 1 and not piene[0].startswith("[Foglio:"):
            fuori.append(piene[0])
    return fuori


def serve(chiesto, testi: dict) -> tuple[str, str, str] | None:
    """(il documento, la frase com'e', la frase con la data nuova)."""
    nuova = _voluta(chiesto)
    if not nuova:
        return None
    trovate = []
    for doc, testo in testi.items():
        if str(doc).lower().endswith((".xlsx", ".xlsm")):
            trovate += [(str(doc), r, d) for r in _sole(testo) if len(d := list(_UNA_DATA.finditer(r))) and len(re.findall(r"[^\W\d_]{2,}", _UNA_DATA.sub(" ", r))) >= 2]
    if len(trovate) != 1 or len(trovate[0][2]) != 1 or not _e_quella(trovate[0][1], chiesto) or _di_che_giorno(trovate[0][2][0]) == _di_che_giorno(nuova):
        return None
    doc, riga, (era,) = trovate[0]
    data = _come_quella(era, nuova)
    if re.match(r"1[°º]", era[0]) and re.match(r"1\s", data):
        data = f"1{era[0][1]}{data[1:]}"
    return doc, riga, riga[:era.start()] + data + riga[era.end():]


def chiamata(dati: bytes, doc: str, riga: str, dopo: str) -> tuple[str, dict] | None:
    """La casella con quella frase, se e' una sola."""
    import openpyxl   # solo qui: pesa
    w = openpyxl.load_workbook(io.BytesIO(dati), read_only=True)
    try:
        posti = [(f.title, c.coordinate) for f in w.worksheets for r in f.iter_rows(max_row=5000, max_col=60) for c in r if isinstance(c.value, str) and " ".join(c.value.split()) == " ".join(riga.split())]
    finally:
        w.close()
    return ("pc_foglio", {"file": [doc], "foglio": posti[0][0], "che": "scrivi", "casella": posti[0][1], "valore": dopo}) if len(posti) == 1 else None


def nota(c: tuple[str, dict], riga: str) -> str:
    return f"\n\n(La data che l'utente vuole cambiare sta qui: «{riga}». La chiamata e' gia' pronta: pc_foglio con {json.dumps(c[1], ensure_ascii=False)}. Il resto della frase resta com'e'.)"
