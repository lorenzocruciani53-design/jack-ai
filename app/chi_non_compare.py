"""Il programma gira, e qualcuno è sparito senza che nessuno lo dica (2/1/2027).

La classifica di una regata si bloccava su un tempo «RIT». Un'AI vera ha fatto saltare le righe che non si leggevano: niente più errore, e con le barche ritirate erano sparite anche quella che aveva vinto («58:12», senza le
ore) e la terza. All'utente ha detto «adesso funziona».
Dopo ogni comando che legge un file di dati, l'app confronta le righe del file con quello che è uscito. Si parla solo delle righe che non compaiono E che hanno qualcosa scritto in un modo che fra quelle uscite non c'è mai
(«RIT» fra i tempi, una casella vuota): chi è rimasto fuori perché il programma sceglie non c'entra. Solo regole, sta sul server."""
from __future__ import annotations

import csv
import re

from .quale_riga import liscio

_I = re.I
RIGHE, VOLTE = 3000, 3
_DATI = re.compile(r"[\"']([^\"'\n|<>]{1,200}\.(?:csv|tsv))[\"']|(?<![\w\"'])([^\s\"'|<>;&]{1,200}\.(?:csv|tsv))(?![\w.])", _I)
_SCRIVE = re.compile(r"(?:-o|--out(?:put)?|--uscita|>{1,2})\s{0,3}=?\s{0,3}[\"']?\Z", _I)


def dati_nel_comando(comando) -> list[str]:
    """I file di dati nominati nel comando, non quelli dove scrive."""
    c = str(comando or "")[:2000]
    return list(dict.fromkeys(m[1] or m[2] for m in _DATI.finditer(c) if not _SCRIVE.search(c[max(0, m.start() - 20):m.start()])))[:3]


def _tabella(testo: str) -> tuple[list[str], list[list[str]]] | None:
    righe = [r for r in str(testo or "").lstrip("\ufeff").split("\n") if r.strip()][:RIGHE]
    if len(righe) < 5:
        return None
    segno = max(";\t,|", key=righe[0].count)
    if not righe[0].count(segno):
        return None
    try:
        divise = [[c.strip() for c in r] for r in csv.reader(righe, delimiter=segno)]
    except csv.Error:
        return None
    capo = divise[0]
    buone = [r for r in divise[1:] if len(r) == len(capo)]
    return (capo, buone) if len(buone) >= 4 and len(buone) >= 0.8 * (len(divise) - 1) and not any(re.fullmatch(r"[\d.,:/-]+", c) for c in capo) else None


def _forma(valore: str) -> str:
    """«1:02:07» → «9:9:9», «RIT» → «a»."""
    return re.sub(r"[^\W\d_]+", "a", re.sub(r"\d+", "9", " ".join(valore.split())))


def spariti(testo: str, uscita: str) -> list[tuple[str, str, str]]:
    """[(chi, la colonna, che cosa c'è scritto)] delle righe che non compaiono e hanno un valore diverso da tutti quelli usciti."""
    if not (t := _tabella(testo)):
        return []
    capo, righe = t
    fuori, meglio = liscio(str(uscita or "")[:400_000]), None
    for k in range(len(capo)):
        nomi = [liscio(r[k]) for r in righe]
        if sum(bool(re.search(r"[a-z]{3}", n)) for n in nomi) < 0.9 * len(nomi) or len(set(nomi)) < 0.9 * len(nomi):
            continue
        usciti = [n in fuori for n in nomi]
        if (quanti := sum(usciti)) >= max(3, 0.3 * len(nomi)) and (meglio is None or quanti > meglio[0]):
            meglio = (quanti, k, usciti)
    if not meglio or all(meglio[2]):
        return []
    _quanti, chi, usciti = meglio
    visti = [r for r, si in zip(righe, usciti) if si]
    trovati = []
    for r, si in zip(righe, usciti):
        if si:
            continue
        for k in range(len(capo)):
            if k == chi:
                continue
            forme = {_forma(v[k]) for v in visti}
            con_numeri = all("9" in f for f in forme)   # una colonna di numeri, di date, di tempi
            if con_numeri and len(forme) <= 4 and _forma(r[k]) not in forme:
                trovati.append((r[chi], capo[k], r[k]))
                break
    return trovati if 0.6 * usciti.count(False) <= len(trovati) <= 0.6 * len(righe) else []   # se ne mancano tanti scritti come gli altri, il programma sceglie (i primi cinque, quelli sopra i 100)


def dopo(stato: dict, dati: dict[str, str], uscita: str) -> str:
    """Da aggiungere al risultato di un comando andato bene. dati: {file nominato nel comando: testo}."""
    persi = stato.setdefault("spariti_in_uscita", {})
    fuori = []
    for nome, testo in dati.items():
        if quali := spariti(testo, uscita):
            if persi.get(nome) != quali:
                fuori.append((nome, quali))
            persi[nome] = quali
        else:
            persi.pop(nome, None)
    if not fuori or stato.get("spariti_detti", 0) >= VOLTE:
        return ""
    stato["spariti_detti"] = stato.get("spariti_detti", 0) + 1
    return "".join(f"\n\n(Controllo fatto da Jack: le righe di «{n}» contro quello che è uscito) Non compaiono: {_detti(q)}. Gli altri in quella colonna sono scritti in un altro modo: il programma li ha saltati, o non li ha capiti. Guardali uno per "
                   "uno: se è un valore buono scritto diverso va letto giusto; se è un caso a parte (un ritirato, un assente, una casella vuota) chi legge deve vederlo lo stesso, per esempio in fondo e senza conti, oppure l'utente deve "
                   "sapere chi è rimasto fuori e perché." for n, q in fuori)


def _detti(quali) -> str:
    return "; ".join(f"«{chi}» ({col}: «{v}»)" if v else f"«{chi}» ({col}: vuoto)" for chi, col, v in quali[:10]) + (f" e altri {len(quali) - 10}" if len(quali) > 10 else "")


def manca(stato: dict, risposta) -> str:
    """Sta per dire che funziona, qualcuno non compare ancora, e non lo dice. Una volta sola."""
    persi = {n: q for n, q in (stato.get("spariti_in_uscita") or {}).items() if q}
    if not persi or stato.get("spariti_alla_fine") or stato.get("detto_no") or not isinstance(risposta, str):
        return ""
    detta = liscio(risposta)
    taciuti = {n: t for n, q in persi.items() if (t := [x for x in q if liscio(x[0]) not in detta])}
    if not taciuti:
        return ""
    stato["spariti_alla_fine"] = True
    return ("(Controllo automatico di Jack, non dell'utente) Nell'uscita del programma non compaiono: " + "; ".join(f"da «{n}» {_detti(t)}" for n, t in taciuti.items())
            + ", e nella risposta non lo dici. Se dovevano esserci correggi il programma adesso, rilancialo e guarda che ci siano; se è giusto che restino fuori, di' all'utente chi sono e perché, coi nomi. Scrivi la risposta intera: quella di prima non "
            "l'ha vista, e di questo controllo non parlare.")
