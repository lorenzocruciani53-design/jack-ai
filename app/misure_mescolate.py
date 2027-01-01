"""«pasta: 7497.5 g» (1/1/2027).

Provando Jack Code con un'AI vera: la lista della spesa doveva togliere quello che c'era in dispensa, «attento che li' ho messo quasi tutto in chili». Il programma ha tolto 2,5 da 7500: i chili dai grammi. L'ha lanciato,
ha copiato l'uscita nella risposta e ha detto «sottrae cio' che avete gia'». Dal numero si vede: rimettendoci 2,5 torna tondo, e nella dispensa quel 2,5 ha un'altra misura.
storte(): le righe dell'uscita dove e' successo. Ne servono due, o una coi decimali che non dovevano esserci: un numero solo puo' tornare tondo per caso. Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

# quanto vale ogni misura in quella piu' piccola della sua famiglia
_FAMIGLIE = ({"g": 1, "gr": 1, "grammi": 1, "grammo": 1, "hg": 100, "etti": 100, "etto": 100, "kg": 1000, "chili": 1000, "chilo": 1000, "q": 100_000, "quintali": 100_000, "mg": .001}, {"ml": 1, "millilitri": 1, "cl": 10, "dl": 100, "l": 1000, "lt": 1000, "litri": 1000, "litro": 1000},
             {"mm": 1, "cm": 10, "dm": 100, "m": 1000, "mt": 1000, "metri": 1000, "metro": 1000, "km": 1_000_000}, {"s": 1, "sec": 1, "secondi": 1, "min": 60, "minuti": 60, "h": 3600, "ore": 3600, "ora": 3600})
_MISURA = "|".join(sorted({u for f in _FAMIGLIE for u in f}, key=len, reverse=True))
_NUMERO = r"\d{1,9}(?:[.,]\d{1,6})?"
_QUANTO = re.compile(rf"(?<![\w.,])({_NUMERO})\s?({_MISURA})(?!\w)")
_NELL_USCITA = re.compile(rf"(?P<nome>[a-z][a-z' ]{{1,40}}?)\s{{0,20}}[:=|\-–—\t ]\s{{0,20}}(?P<n>{_NUMERO})\s?(?P<u>{_MISURA})(?!\w)")


def _n(t: str) -> float:
    return float(t.replace(",", "."))


def _bello(x: float) -> str:
    return f"{x:.6f}".rstrip("0").rstrip(".").replace(".", ",")


def _famiglia(u: str) -> dict | None:
    return next((f for f in _FAMIGLIE if u in f), None)


def _quantita(testo: str) -> dict[str, tuple[float, str]]:
    """{nome: (quanto, misura)} da una tabella con il nome, un numero e una misura. Un nome che torna due volte non conta."""
    fuori, doppi = {}, set()
    for riga in testo.splitlines()[:5000]:
        segno = next((s for s in (";", "\t", "|", ",") if riga.count(s) >= 2), "")
        campi = [liscio(c).strip() for c in riga.split(segno)] if segno else []
        numeri = [c for c in campi if re.fullmatch(_NUMERO, c)]
        misure = [c for c in campi if c.strip(".") in _MISURA.split("|")]
        insieme = [m for c in campi if (m := _QUANTO.fullmatch(c))]
        nomi = [c for c in campi if re.fullmatch(r"[a-z][a-z' ]{1,40}", c) and c not in misure]
        if nomi and (len(numeri) == 1 and len(misure) == 1 or len(insieme) == 1):
            quanto = (_n(numeri[0]), misure[0].strip(".")) if len(numeri) == 1 and misure else (_n(insieme[0][1]), insieme[0][2])
            if nomi[0] in fuori:
                doppi.add(nomi[0])
            fuori[nomi[0]] = quanto
    return {k: v for k, v in fuori.items() if k not in doppi and v[0] > 0}


def _tondo(x: float, di: int = 10) -> bool:
    return abs(x / di - round(x / di)) < 1e-6


def storte(dati: dict[str, str], uscita: str) -> list[tuple[str, str, str, str]]:
    """[(la riga dell'uscita, il file, com'e' scritto li', quanto fa in quella misura)]"""
    fuori, uguali, certa, guardate = [], [], False, 0
    righe: dict[str, list] = {}
    for riga in str(uscita or "").splitlines()[:2000]:
        if m := _NELL_USCITA.search(" ".join(liscio(riga[:600]).split(" "))[:600]):
            righe.setdefault(m["nome"].strip(), []).append((riga.strip(), m))
    for file, testo in dati.items():
        for nome, (v, u) in _quantita(testo).items():
            famiglia = _famiglia(u)
            for riga, m in righe.get(nome, ()):
                if m["u"] not in famiglia:
                    continue
                giusto = famiglia[u] / famiglia[m["u"]]
                guardate += giusto != 1
                if _tondo(n := _n(m["n"]), 5):
                    continue
                if giusto == 1:   # 300 g in dispensa, e «749,7 g»: li ha portati in chili. Da sola non basta
                    if not _tondo(n, 1) and v >= 10 and _tondo(n + v * .001):
                        uguali.append((riga, file, f"{_bello(v)} {u}", f"{_bello(v)} {m['u']}"))
                    continue
                for scala in (1, 1 / giusto):   # il numero nudo, o girato al contrario. Le altre (x10, x0,1) fra chili e grammi non c'entrano: «197 g» con 0,3 kg in dispensa era giusto (ricontrollo dell'1/1/2027)
                    if abs(scala - giusto) > 1e-9 and v * scala < n * 10 and _tondo(n + v * scala) and n + v * scala > 0:
                        certa = certa or not _tondo(n, 1) and _tondo(n + v * scala, 100)
                        fuori.append((riga, file, f"{_bello(v)} {u}", f"{_bello(v * giusto)} {m['u']}"))
                        break
    return fuori + uguali if certa or len(fuori) > 1 and len(fuori) * 2 > guardate else []   # per caso capita a una riga, non a piu' di meta'


def detto(dati: dict[str, str], uscita: str) -> str:
    """Da dire a Jack. "" = le misure tornano, o non si sa."""
    male = storte(dati, uscita)
    if not male:
        return ""
    riga, file, com_e, quanto = male[0]
    return (f"Sembra che il programma mescoli le misure. Nella prova e' uscito «{riga[:160]}», e in «{re.split(r'[\\/]', file)[-1]}» quella quantita' e' {com_e}, cioe' {quanto}: nel conto pare entrato il numero com'e' scritto"
            + (f" (lo stesso in altre {len(male) - 1} righe)" if len(male) > 1 else "") + ". Porta tutto nella stessa misura, in un punto solo, prima di sommare, togliere o confrontare; poi ricontrolla a mano una riga dell'uscita. Se invece il conto di quella riga torna, lascialo cosi'.")
