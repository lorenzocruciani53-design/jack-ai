"""«Scrivi in alto che i prezzi valgono dal primo febbraio»: una riga con una frase, in cima o in fondo a un foglio Excel che c'e' gia' (1/1/2027).

Una mano cosi' non c'era: la frase finiva nella casella A1, al posto del nome della prima colonna, o in fondo come se fosse un altro prodotto. Qui:
- in cima: se sopra la tabella c'e' posto ci va li'; se no entrano delle righe nuove, e tutto quello che c'era scende con le sue formule, i colori, i grafici, i filtri (foglio._Mossa). Se un titolo c'e' gia', va subito sotto;
- in fondo: due righe sotto l'ultima cosa scritta, e non si sposta niente;
- se quella frase c'e' gia', lo si dice e non la si scrive due volte.

- fai(dati, nome, a): (il file nuovo, che cosa e' successo), come foglio.fai. «a»: {"valore": la frase, "dove": "in cima" | "in fondo", "foglio"}.

Gira sul PC, da nel_foglio. Niente librerie in piu'."""
from __future__ import annotations

import re
from types import SimpleNamespace

from . import foglio
from .foglio import Errore, GiaCosi, _attributi, _con, _segno, lettera

LUNGA = 600
_IN_FONDO = re.compile(r"\b(?:fondo|basso|sotto|fine|bottom|below|end)\b", re.I)


def _nuda(t) -> str:
    return " ".join(re.sub(r"[\W_]+", " ", str(t if t is not None else "")).lower().split())


def _blocca_anche_questa(testa: str, quante: int) -> str:
    """I nomi delle colonne che restano fermi quando si scorre: adesso stanno piu' giu', e fermi devono restare loro."""
    def una(m: re.Match) -> str:
        a = _attributi(m[2])
        if a.get("state") not in ("frozen", "frozenSplit") or not re.fullmatch(r"\d{1,6}", str(a.get("ySplit") or "")) or not int(a["ySplit"]):
            return m[0]
        return f"<{m[1]}{m[0][1 + len(m[1]):].split(None, 1)[0]}{_con(m[2], ySplit=int(a['ySplit']) + quante)}{m[3]}>"
    return _segno("pane").sub(una, testa)


def _fine(f, r: int, c: int) -> int:
    """L'ultima riga di una casella: se e' unita a quelle sotto, la loro."""
    return next((r2 for c1, r1, c2, r2 in f.unite() if c1 <= c <= c2 and r1 <= r <= r2), r)


def _metti(L) -> None:
    a = L.a
    frase = " ".join(str(a.get("valore") if a.get("valore") is not None else "").split())
    if not frase or len(frase) > LUNGA:
        raise Errore("manca la frase da scrivere: mettila in «valore»" if not frase else f"la frase e' troppo lunga: al massimo {LUNGA} lettere")
    L.scegli()
    f = L.f
    piene = {r: cc for r, cc in ((r, [c for c, k in f.celle[r].items() if f.piena(k)]) for r in sorted(f.celle)) if cc}
    for r, cc in piene.items():
        if any(_nuda(f.si_legge(r, c)) == _nuda(frase) for c in cc):
            raise GiaCosi(f"«{frase[:120]}» c'e' gia', alla riga {r}")
    t = min((t for t in f.tabelle if t.testa or t.dati), key=lambda t: t.testa or min(t.dati), default=None)   # la prima dall'alto: la scritta e' del foglio, non di una tabella
    testa = (t.testa or min(t.dati)) if t else min(piene, default=0)
    colonna = t.c1 if t else min((min(cc) for cc in piene.values()), default=1)
    entrano, modello = 0, 0
    if _IN_FONDO.search(str(a.get("dove") or "")):
        riga = max((_fine(f, r, c) for r, cc in piene.items() for c in cc), default=-1) + 2
    else:
        sopra = [r for r in piene if r < testa]
        if not piene:
            riga = 1
        elif sopra and len(sopra) <= 4:   # c'e' gia' un titolo: subito sotto, e il vuoto prima della tabella resta
            riga, modello = max(_fine(f, r, c) for r in sopra for c in piene[r]) + 1, max(sopra)
            entrano = 0 if testa - riga >= 2 else 1
        elif sopra:   # sopra c'e' altro (un riepilogo, un'intestazione lunga): in cima a tutto
            riga, entrano, colonna = 1, 2, min(min(piene[r]) for r in sopra)
        else:
            riga = max(1, testa - 2)
            entrano = max(0, 3 - testa)
    if entrano:
        quella = t or SimpleNamespace(foglio=f, c1=colonna, c2=colonna, testa=testa, prima=testa, ultima=max(piene))
        L.muovi(foglio._Mossa(quella, da=riga, quante=entrano))
        if riga == 1 or modello:
            f.testa = _blocca_anche_questa(f.testa, entrano)
        modello = modello if modello < riga else 0
    aspetto = f.celle.get(modello, {}).get(colonna, (0,))[0] if modello else 0
    L.metti(riga, colonna, L.libro.casella_di_testo(0 if L.libro.stili.genere(aspetto) != "" and L.libro.stili.vistoso(aspetto) else aspetto, frase))
    L.righe, L.prima, L.come_e = [riga], [], lambda: [f"{lettera(colonna)}{riga}: {f.si_legge(riga, colonna)}"]
    L.altro = lambda: {"scese": entrano, "scritta": frase}


def fai(dati: bytes, nome: str, a: dict) -> tuple[bytes, dict]:
    if not nome.lower().endswith(foglio.TIPI):
        raise Errore("so cambiare solo i fogli .xlsx e .xlsm: un altro tipo aprilo col suo programma e salvalo come .xlsx")

    def fatto() -> tuple[bytes, dict]:
        L = foglio._Lavoro(foglio._Libro(dati), {k: a[k] for k in ("valore", "dove", "foglio") if a.get(k) not in (None, "")})
        _metti(L)
        return L.finito()
    return foglio._al_sicuro(fatto)


def racconto(r: dict, dove: str, farei: bool = False) -> str:
    nel, n, scese = f"{dove}, foglio «{r.get('foglio')}»", (r.get("righe") or [0])[0], int(r.get("scese") or 0)
    if farei:
        return f"{nel}: «{r.get('scritta')}», alla riga {n}"
    return (f"Scritto in {nel}, riletto: {'; '.join(map(str, r.get('dopo') or []))}" + (f". Quello che c'era e' sceso di {'una riga' if scese == 1 else f'{scese} righe'}, con le sue formule: i nomi delle colonne ci sono ancora tutti" if scese else "") + ".")
