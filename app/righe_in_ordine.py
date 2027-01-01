"""«Scrivici questi che sono rimasti indietro, in ordine di data insieme agli altri» (1/1/2027, con un'AI vera).

Jack ha aggiunto il 20, il 28 e il 30 dicembre in fondo, sotto al 29, e ha detto «le ho messe in ordine di data». Se nel foglio le righe andavano in ordine di data, dopo un'aggiunta le rimette in ordine l'app (il saldo riga per riga si rifa' da solo: foglio._a_catena).
Solo se l'ordine c'era davvero, e se l'utente non le vuole in fondo. Solo regole, sta sul server.
Da soli si ordina solo quando non si rovina niente: con righe senza data (la seconda spesa di quel giorno, «GENNAIO», «ANNO 2027») o con le fatture numerate in fila le righe nuove restano in fondo, e Jack lo dice.
Degli altri conti che cambierebbero (il saldo di fine mese in un altro foglio) se ne accorge il PC, che ha le formule: foglio._si_puo_ordinare."""
from __future__ import annotations

import datetime
import re

from . import conti_a_programma
from .quale_riga import liscio

_IN_FONDO = re.compile(r"\b(?:in fondo|alla fine|per ultim\w|sotto (?:a )?tutt\w|in coda|at the (?:end|bottom)|così come (?:sono|vengono)|non (?:cambiare|toccare|spostare) l'ordine)\b(?! (?:deve|devono|torna|tornano|i totali|il totale))")
_IN_ORDINE = re.compile(r"\b(?:in|per|nell'?|seguendo l'?) ?(?:ordine|fila)\b|\bordinat\w+\b|\bal (?:loro|suo) posto\b|\bin mezzo agli altri\b|\bsorted\b|\bin (?:date )?order\b|\bby date\b|\bper data\b|\bcronologic\w+")

_SOLDI = re.compile(r"sald|total|cassa|import|euro|prezz|quant")   # «Saldo progressivo» cresce sempre, ma non sono numeri dati in fila
_NUMERATA = re.compile(r"(?:n|nr|nro|num|no|numero|prog|progressivo|protocollo|prot|fattura|fatture|ricevuta|ricevute|bolla|ddt|documento|doc|ordine|pratica|scontrino|tessera|rif|id|invoice|number|receipt|order)\b")


def _giorno(v) -> datetime.date | None:
    return v.date() if isinstance(v, datetime.datetime) else v if isinstance(v, datetime.date) else None


def fuori_posto(testo, foglio, nuove: int, senza_data=None) -> tuple[str, str, bool] | None:
    """(il foglio, la colonna, dal piu' nuovo) da mettere in ordine. None = lo sono gia', o non c'era un ordine. «senza_data(colonna)»: quante delle righe nuove li' non hanno niente."""
    tutte = nuove
    tt = conti_a_programma.tabelle(testo)
    for nome, righe in tt.items():
        if foglio and liscio(str(foglio)).strip() != liscio(nome).strip() or not righe:
            continue
        for k in righe[0]:
            giorni = [g for r in righe if (g := _giorno(r.get(k)))]
            nuove = tutte - (senza_data(k) if senza_data else 0)
            if nuove < 1:
                continue
            altri = sum(r.get(k) is not None for r in righe) - len(giorni)
            if altri > max(1, len(giorni) // 3) or len(giorni) < nuove + 4:   # «ANNO 2026», «ANNO 2027» fra le date: la colonna e' quella lo stesso
                continue
            prima = giorni[:-nuove]
            if len(set(prima)) < 3:
                continue
            for verso in (False, True):
                if prima == sorted(prima, reverse=verso):
                    return None if giorni == sorted(giorni, reverse=verso) else (nome, k, verso)
            break   # la prima colonna di date non era in ordine: le altre non contano
    return None


def _righe_di(testo, foglio: str) -> list[dict]:
    return next((rr for n, rr in conti_a_programma.tabelle(testo).items() if n == foglio), [])


def senza_giorno(righe: list[dict], colonna: str) -> list[str]:
    """Le righe senza data in mezzo alle altre, con le loro parole. I totali, dopo l'ultima data, non contano."""
    con = [i for i, r in enumerate(righe) if _giorno(r.get(colonna))]
    return [" ".join(str(next((v for v in r.values() if v is not None), "")).split())[:40] for r in righe[:con[-1] if con else 0] if not _giorno(r.get(colonna))]


def _quanto_vale(v) -> tuple[str, tuple[int, ...]] | None:
    """9 → 9, «9/2026», «FT-009»: le lettere intorno, e i numeri. None = non e' un numero di quelli che si danno in fila."""
    if isinstance(v, bool) or not isinstance(v, (int, str)) or isinstance(v, str) and (len(v) > 30 or not re.search(r"\d", v)):
        return None
    return re.sub(r"\d+", "#", str(v).strip().lower()), tuple(int(n) for n in re.findall(r"\d{1,12}", str(v)))


def fila_rotta(righe: list[dict], colonna: str, nuove: int, al_contrario: bool) -> str:
    """La colonna dei numeri dati in fila (fattura 1, 2, 3…) che mettendo in ordine di data non lo sarebbe piu'. "" = nessuna. La fattura 9 finiva prima della 8 (1/1/2027)."""
    righe = [r for r in righe if _giorno(r.get(colonna))]
    dopo = sorted(righe, key=lambda r: _giorno(r[colonna]), reverse=al_contrario)
    for k in righe[0] if righe else ():
        valori = lambda rr: [q for r in rr if (q := _quanto_vale(r.get(k)))]  # noqa: E731, B023
        prima, poi = valori(righe[:-nuove]), valori(dopo)
        if k == colonna or _SOLDI.search(liscio(k)) or len(prima) < 3 or len(prima) * 10 < 9 * (len(righe) - nuove) or len({s for s, _n in prima}) > 1:
            continue
        numeri = [n for _s, n in prima]
        di_uno = all(sum(abs(x - y) for x, y in zip(a, b)) == 1 for a, b in zip(numeri, numeri[1:]))   # senza un nome che lo dica: solo se sono proprio 1, 2, 3
        verso = 1 if numeri[0] < numeri[-1] else -1
        in_fila = lambda nn: all((a < b) if verso > 0 else (a > b) for a, b in zip(nn, nn[1:]))  # noqa: E731, B023
        a_rovescio = lambda nn: [n[::-1] for n in nn]  # noqa: E731
        for come in (lambda nn: nn, a_rovescio):   # «2026/8» e «8/2026»
            if in_fila(come(numeri)) and (di_uno or _NUMERATA.search(liscio(k))) and not in_fila(come([n for s, n in poi if s == prima[0][0]])):
                return k
    return ""


async def dopo(stato: dict, a: dict, esito: dict, testo, chiesto, chiedi) -> str:
    """Dopo «aggiungi»: le righe nuove al loro posto, o in fondo se spostandole si rovina qualcosa. Torna quello che Jack deve saperne."""
    m = re.match(r"Aggiunt[ae] (\d+) rig", str(esito.get("testo") or ""))
    nuove, piano = int(esito.get("righe") or 0) if str(esito.get("righe") or "").isdigit() else int(m[1]) if m else 0, liscio(str(chiesto or "")[:6000])
    vuole = bool(_IN_ORDINE.search(piano))
    scritte = re.findall(r"(?m)^- riga \d+: (.*)$", str(esito.get("testo") or ""))
    nude = lambda k: sum(f"{k}: " not in r for r in scritte) if any(f"{k}: " in r for r in scritte) else 0  # noqa: E731
    if not esito.get("ok") or not 0 < nuove <= 200 or _IN_FONDO.search(piano) and not vuole or not (c := fuori_posto(testo, a.get("foglio"), nuove, nude)):
        return ""
    righe = _righe_di(testo, c[0])
    senza, fila = senza_giorno(righe, c[1]), fila_rotta(righe, c[1], nuove - nude(c[1]), c[2])
    if senza or nude(c[1]):   # «DICEMBRE», la seconda voce di quel giorno: finirebbero tutte in fondo, lontano dal loro giorno (1/1/2027)
        quali = f" ({', '.join(f'«{s}»' for s in senza[:3])})" if senza else ""
        return _in_fondo(c[1], vuole, (f"ci sono righe senza data{quali}, e in ordine di data finirebbero lontano dal loro posto" if len(senza) != 1 else f"c'e' una riga senza data{quali}, e in ordine di data finirebbe lontano dal suo posto") + ". Non usare «ordina»")
    if fila and not vuole:
        return _in_fondo(c[1], vuole, f"i numeri di «{fila}» sono in fila, e in ordine di data non lo sarebbero piu'")
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    r = await chiedi({**{k: a[k] for k in ("cartella", "pc", "parole_sue") if a.get(k)}, "azione": "foglio", "file": file, "foglio": c[0], "che": "ordina", "colonna": c[1], **({"al_contrario": True} if c[2] else {})})
    if r.get("ok") and int(r.get("quanti") or 0):
        stato.setdefault("rimesse_in_ordine", []).append(c[1])
        return (f"\n(Dall'app: in quel foglio le righe andavano in ordine di «{c[1]}», e le nuove erano finite in fondo: adesso sono al loro posto, in mezzo alle altre, e i conti si sono rifatti. I numeri di riga qui sopra non valgono piu'. Dillo in poche parole.)"
                + (f"\n(I numeri di «{fila}» pero' adesso non sono piu' in fila: di' anche questo.)" if fila else ""))
    perche = str(r.get("errore") or "quel foglio non lo permette").partition("\n")[0].replace(" Non ho cambiato niente.", "")[:400]
    return _in_fondo(c[1], vuole, perche + (" Quel saldo, adesso, le righe nuove non le conta: di' anche questo" if "guarda il saldo della riga" in perche else ""))


def _in_fondo(colonna: str, vuole: bool, perche: str) -> str:
    """Le righe nuove restano dove sono: Jack lo dice, e dice perche'. Mai «le ho messe in ordine»."""
    testa = f"Dall'app: le righe nuove sono IN FONDO, e non in ordine di «{colonna}» come le vuole l'utente. In ordine non si possono mettere" if vuole else f"Dall'app: in quel foglio le righe andavano in ordine di «{colonna}», ma le nuove sono IN FONDO, e li' le ho lasciate"
    return f"\n({testa}: {perche.strip().rstrip('.')}. Di' all'utente che sono in fondo, e perche'.)"
