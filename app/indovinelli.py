"""Gli indovinelli e i trabocchetti che si mandano in chat (1/1/2027): le macchine e i pezzi, le ninfee, la lumaca nel pozzo, il mattone e mezzo, «tutte tranne 9», le magliette al sole, le sorelle dei fratelli; e le serie di numeri.

Un'AI veloce risponde di fretta come una persona distratta: 100 minuti, 24 giorni, 8 pecore. Qui il ragionamento arriva gia' fatto accanto alla domanda (`fatti`), coi numeri di chi scrive e non quelli del libro;
le serie (`risposta`) le continua il programma solo se la regola e' una e si vede."""
from __future__ import annotations

import math
import re

from .conti_detti import _N, _num, cifre, scritto

_NUMERI = re.compile(r"(?<![\w.,])-?\d+(?:,\d+)?(?![\w]|[.,]\d)")


def _quanti(t: str) -> int:
    return len(re.findall(r"\d+(?:[.,]\d+)?", t))


def _macchine(t: str) -> list[str]:
    """«Se 5 macchine fanno 5 pezzi in 5 minuti, quanto ci mettono 100 macchine a fare 100 pezzi?»"""
    m = re.search(r"\b(\d+) ([a-z]{3,12}) (?:fanno|producono|prendono|mangiano|acchiappano|catturano|costruiscono|fa|depongono|cuociono) (\d+) ([a-z]{3,12}) in (\d+) (minuti|minuto|ore|ora|giorni|giorno)\b", t)
    if not m or _quanti(t) != 5:
        return []
    chi, cosa, tempo = int(m[1]), int(m[3]), int(m[5])
    if not chi or not cosa or not tempo:
        return []
    resto = t[m.end():]
    unita = m[6]
    chi2 = re.search(rf"\b(\d+) {m[2][:-1]}\w*", resto)
    cosa2 = re.search(rf"\b(\d+) {m[4][:-1]}\w*", resto)
    tempo2 = re.search(rf"\b(\d+) {unita[:-1]}\w*", resto)
    uno = f"1 di {m[2]} per 1 di {m[4]} impiega {scritto(round(tempo * chi / cosa, 4))} {unita}"
    if chi2 and cosa2 and not tempo2:
        v = tempo * chi * int(cosa2[1]) / (cosa * int(chi2[1])) if int(chi2[1]) else 0
        return [f"{uno}; {chi2[1]} insieme per {cosa2[1]} ci mettono {scritto(round(v, 4))} {unita}"] if v else []
    if cosa2 and tempo2 and not chi2 and int(tempo2[1]):
        v = chi * int(cosa2[1]) * tempo / (cosa * int(tempo2[1]))
        return [f"{uno}; per {cosa2[1]} in {tempo2[1]} {unita} ne servono {scritto(math.ceil(v - 1e-9))}"]
    return []


def _raddoppia(t: str) -> list[str]:
    if not re.search(r"\braddoppia\w*\b|\bil doppio ogni\b", t) or not re.search(r"\bmeta\b", t) or _quanti(t) != 1:
        return []
    m = re.search(r"\b(\d+) (giorni|minuti|ore|settimane|mesi|anni)\b", t)
    if not m or not re.search(r"\bogni (?:giorno|minuto|ora|settimana|mese|anno)\b", t) or int(m[1]) < 2:
        return []
    return [f"raddoppiando ogni volta, metà è l'ultimo passo prima della fine: dopo {int(m[1]) - 1} {m[2]}, non {scritto(int(m[1]) / 2)}"]


def _tranne(t: str) -> list[str]:
    m = re.search(r"\b(?:muoiono|scappano|scappano via|si rompono|cadono|spariscono|vende|perde|volano via|morirono|muore|si spengono|si perdono|fuggono)\b[^.?!\d]{0,20}\btutt[ei] (?:tranne|meno|eccetto|escluse?|esclusi)(?: le| i)? (\d+)\b", t)
    if not m or _quanti(t) != 2 or not re.search(r"\b(?:quant[ei]|restano|rimangono)\b", t):
        return []
    return [f"«tutte tranne {m[1]}» vuol dire che ne restano {m[1]}"]


def _lumaca(t: str) -> list[str]:
    su = re.search(rf"\b(?:sale|salendo|si arrampica|avanza|sale di)(?: di)? {_N} ?(?:m|metri|cm|metro)\b", t)
    giu = re.search(rf"\b(?:scende|scivola|torna indietro|ridiscende|cade)(?: giu)?(?: di| indietro di)? {_N}\b", t)
    if not su or not giu or _quanti(t) != 3:
        return []
    s, g = _num(su[1]), _num(giu[1])
    alto = [x for x in (_num(n) for n in re.findall(r"\d+(?:,\d+)?", t[:su.start()] + " " + t[su.end():giu.start()] + " " + t[giu.end():]))]
    if len(alto) != 1 or s <= g or alto[0] <= 0:
        return []
    h = alto[0]
    giorni = 1 if h <= s else math.ceil((h - s) / (s - g) - 1e-9) + 1
    return [f"ogni giorno intero guadagna {scritto(s - g)}, ma l'ultimo giorno arriva in cima e non scende più: esce il giorno {giorni}"]


def _mattone(t: str) -> list[str]:
    t = re.sub(r"\bpesa un (chilo|etto|grammo)\b", r"pesa 1 \1", t)
    m = re.search(rf"\bpesa {_N} ?(kg|chil[oi]|ett[oi]|gramm[oi]|g) (?:e|piu|piu il peso di) mezzo \w+", t)
    if not m or _quanti(t) != 1:
        return []
    return [f"se pesa {m[1]} {m[2]} più metà di sé stesso, l'altra metà è {m[1]} {m[2]}: in tutto pesa {scritto(_num(m[1]) * 2)} {dict(chilo='chili', etto='etti', grammo='grammi').get(m[2], m[2])}"]


def _al_sole(t: str) -> list[str]:
    m = re.search(r"\b(?:asciug\w+|cuocer\w*|cuoci\w*|cuoce|cuociono|boll\w+)\b", t)
    if not m or _quanti(t) != 3 or not re.search(r"\bsole\b|\bstendino\b|\bstes\w+|\bpentola\b|\bstessa acqua\b|\binsieme\b", t) or not re.search(r"\bquanto\b", t):
        return []
    tempo = re.search(r"\b(\d+) (ore|ora|minuti)\b", t)
    return [f"stanno tutte insieme, nello stesso momento: il tempo non aumenta, sono sempre {tempo[1]} {tempo[2]} (se c'è posto per tutte)"] if tempo else []


def _sorelle(t: str) -> list[str]:
    m = re.search(r"\b(?:ha|ho) (\d+) fratelli\b[^?!]{0,25}?\b(?:ogni|ognuno|ciascun\w*)(?: fratello| dei fratelli| di loro)? (?:ha|hanno) (\d+|una) sorell[ae]\b", t)
    if not m or not re.search(r"\bquante sorelle\b", t):
        return []
    n = 1 if m[2] == "una" else int(m[2])
    if re.search(r"\b(?:ho|abbiamo)\b", t[:m.end()]) and not re.search(r"\bsono una (?:ragazza|femmina|donna)\b", t):
        return []
    nome = re.search(r"\b([a-z]+a) ha \d+ fratelli", t)
    return [f"le {n} sorelle di ogni fratello sono tutte le femmine della famiglia, {nome[1].capitalize()} compresa: quindi lei di sorelle ne ha {n - 1}"] if nome and n >= 1 else []


def _pastiglie(t: str) -> list[str]:
    m = re.search(r"\b(\d+) (?:pastiglie|pillole|compresse|pasticche)\b[^.?!]{0,40}\buna? ?ogni (mezz'ora|ora|(\d+) (?:ore|minuti))|\b(\d+) (?:pastiglie|pillole|compresse|pasticche)\b[^.?!]{0,30}\bogni (mezz'ora)\b", t)
    if not m or not re.search(r"\bquanto\b", t) or re.search(r"\bgiorn", t):
        return []
    n = int(m[1] or m[4])
    ogni = m[2] or m[5]
    passo = 30 if ogni == "mezz'ora" else 60 if ogni == "ora" else int(m[3]) * (60 if "ore" in ogni else 1)
    if n < 2 or _quanti(t) != 1 + bool(m[3]):
        return []
    tot = (n - 1) * passo
    return [f"la prima si prende subito: fra la prima e l'ultima ci sono {n - 1} intervalli, cioè {tot // 60} ore e {tot % 60} minuti" if tot % 60 and tot > 60 else f"la prima si prende subito: fra la prima e l'ultima ci sono {n - 1} intervalli, cioè {tot // 60 if tot >= 60 else tot} {'minuti' if tot < 60 else 'ora' if tot == 60 else 'ore'}"]


_FISSI = (
    (r"\bsuper[oai]\w* (?:il|quello) (?:che e )?(?:secondo|in seconda posizione)\b.{0,40}\b(?:posizione|posto|arriv\w+|sono)\b", "chi supera il secondo prende il suo posto: è secondo, non primo"),
    (r"\bquant\w+ volte (?:si puo|puoi|posso) (?:togliere|sottrarre) \d+ da \d+", "è un indovinello: una volta sola, perché la seconda volta il numero di partenza è già cambiato; come divisione invece il risultato è quante volte ci sta"),
    (r"\bquanti mesi (?:hanno|ci sono con|con) 28 giorni\b", "tutti e dodici hanno almeno 28 giorni; febbraio è l'unico che ne ha solo 28 (29 negli anni bisestili)"),
    (r"\bpesa di piu (?:un|1) (?:chilo|kg|quintale|tonnellata) di \w+ o (?:un|1) (?:chilo|kg|quintale|tonnellata) di \w+", "pesano uguale: la quantità è la stessa, cambia solo quanto spazio occupano"),
    (r"\banimali\b.{0,30}\bmose\b.{0,20}\barca\b|\bmose\b.{0,30}\banimali\b.{0,20}\barca\b", "l'arca era di Noè, non di Mosè"),
    (r"\b(?:dove|in che (?:stato|paese)) (?:si )?(?:seppellisc\w+|vanno seppelliti|sotterr\w+) i (?:superstiti|sopravvissuti)\b", "i superstiti sono vivi: non si seppelliscono"),
    (r"\bquanti quadrati\b.{0,25}\b(?:scacchiera|8 ?x ?8|8 per 8)\b", "contando quelli di tutte le misure sono 204 (64 + 49 + 36 + 25 + 16 + 9 + 4 + 1); le caselle sono 64"),
    (r"\bdivid\w+ (\d+) per (?:un )?mezzo\b", "dividere per mezzo è come moltiplicare per 2"),
    (r"\b(?:lavare|lavo|lavaggio)\b.{0,25}\b(?:macchina|auto)\b.{0,40}\bautolavaggio\b.{0,50}\ba piedi\b", "per lavare la macchina all'autolavaggio la macchina deve essere lì: a piedi non serve"),
)
_RE_FISSI = tuple((re.compile(r), d) for r, d in _FISSI)


def fatti(t: str) -> list[str]:
    """`t` e' gia' liscio: minuscolo, senza accenti, coi numeri in cifre."""
    if len(t) > 600:
        return []
    for regola in (_macchine, _raddoppia, _tranne, _lumaca, _mattone, _al_sole, _sorelle, _pastiglie):
        if note := regola(t):
            return note
    return next(([d] for r, d in _RE_FISSI if r.search(t)), [])


# ------------------------------------------------------------------------------------------------ le serie di numeri
def _prossimo(s: list[float]) -> tuple[float, str] | None:
    """Il numero dopo e la regola, se di regole semplici ce n'e' una sola che va bene; se due danno numeri diversi si tace."""
    d = [b - a for a, b in zip(s, s[1:])]
    trovati: list[tuple[float, str]] = []
    if len(set(d)) == 1:
        return (s[-1] + d[0], f"ogni volta si {'aggiunge' if d[0] > 0 else 'toglie'} {scritto(abs(d[0]))}") if d[0] else None
    if all(x for x in s) and len({round(b / a, 9) for a, b in zip(s, s[1:])}) == 1:
        r = s[1] / s[0]
        trovati.append((s[-1] * r, f"ogni volta si moltiplica per {scritto(r)}" if abs(r) >= 1 else f"ogni volta si divide per {scritto(round(1 / r, 4))}"))
    if len(s) >= 5 and all(c == a + b for a, b, c in zip(s, s[1:], s[2:])):
        trovati.append((s[-1] + s[-2], "ogni numero è la somma dei due prima"))
    if len(s) >= 4:
        r = [math.isqrt(int(x)) if x >= 0 and x == int(x) else -1 for x in s]
        if all(a * a == x for a, x in zip(r, s)) and all(b - a == 1 for a, b in zip(r, r[1:])):
            trovati.append(((r[-1] + 1) ** 2, f"sono i quadrati: {r[0]}², {r[1]}², {r[2]}²…"))
        c = [round(abs(x) ** (1 / 3)) for x in s]
        if all(a ** 3 == x for a, x in zip(c, s)) and all(b - a == 1 for a, b in zip(c, c[1:])):
            trovati.append(((c[-1] + 1) ** 3, f"sono i cubi: {c[0]}³, {c[1]}³, {c[2]}³…"))
        if all(x == int(x) and x > 1 and all(int(x) % k for k in range(2, math.isqrt(int(x)) + 1)) for x in s) and s[-1] < 10 ** 6:
            def dopo(n):
                n += 1
                while any(n % k == 0 for k in range(2, math.isqrt(n) + 1)):
                    n += 1
                return n
            if all(dopo(int(a)) == b for a, b in zip(s, s[1:])):
                trovati.append((dopo(int(s[-1])), "sono i numeri primi"))
        dd = [b - a for a, b in zip(d, d[1:])]
        if not trovati and len(dd) >= 2 and len(set(dd)) == 1:
            trovati.append((s[-1] + d[-1] + dd[0], f"la differenza cresce di {scritto(dd[0])} ogni volta: {', '.join(scritto(x) for x in d)}" if dd[0] > 0 else f"la differenza cala di {scritto(-dd[0])} ogni volta: {', '.join(scritto(x) for x in d)}"))
    return trovati[0] if len({round(x[0], 6) for x in trovati}) == 1 else None


_SERIE = re.compile(r"(?:(?:continua|completa|qual è il (?:numero )?(?:prossimo|successivo)(?: numero)?(?: (?:di|della|nella))?|(?:trova )?(?:il )?(?:numero )?(?:mancante|successivo|prossimo)|che numero (?:viene dopo|segue|manca)|quale numero (?:viene dopo|segue|manca)|cosa viene dopo|trova il numero (?:successivo|mancante)) ?(?:la |questa |nella |della )?(?:serie|sequenza|successione)?(?: numerica| di numeri)?:? )?"
                    r"((?:-?\d{1,9}(?:,\d{1,3}(?= |;))?(?:[,;]? |[,;] ?|-(?=\d))){3,14}-?\d{1,9})(?:[,;]? ?(?:\?+|\.{2,3}|…|_+))?(?:[,;]? (?:che|quale|qual è il) (?:numero )?(?:viene dopo|segue|successivo|prossimo|numero dopo|dopo))?")


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 7 <= len(testo) <= 160 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip().lower()
    chiede = bool(re.search(r"[a-z]{4}|\?|\.\.|…|_", t))
    m = _SERIE.fullmatch(t.strip(" ")) or _SERIE.fullmatch(t.strip(" ?.!"))
    if not m or not chiede:   # quattro numeri e basta possono essere qualunque cosa
        return ""
    numeri = [float(x.replace(",", ".")) for x in re.split(r"[,;]? |[,;] ?|(?<=\d)-", m[1]) if x]
    if len(numeri) < 4 or not (p := _prossimo(numeri)):
        return ""
    return f"**{scritto(round(p[0], 6))}**: {p[1].rstrip('…')}."
