"""Un ordine che rispetta tutte le regole, e dei turni fatti giusti: li cerca il computer (1/1/2027).

«Nessuno deve fare due balli uno dietro l'altro»: l'AI sceglieva un ordine a occhio, diceva che andava bene, e Anna ballava due volte di fila. Queste due funzioni le chiama il programmino scritto dall'AI (in_fila.py).
- in_fila():  tutte le cose in fila, e chi non puo' stare vicino non ci sta;
- turni():    chi fa che cosa e quando, senza chi non puo', e con lo stesso numero di turni a testa.
Se un ordine non esiste si dice, e si da' quello con meno contatti. Solo regole, con un tetto ai tentativi."""
from __future__ import annotations

import random
import re
import time

TENTATIVI, COSE, POSTI, IN_TUTTO, TEMPO = 20_000, 80, 200, 300, 1.3


class Impossibile(Exception):
    """Non c'e' un modo di rispettare tutto: il testo dice perche'."""


def _piano(x) -> str:
    return " ".join(str(x).lower().split())


def _nomi(v) -> set[str]:
    if isinstance(v, str):
        v = re.split(r"\s*[,;/&\n]\s*|\s+e\s+|\s+and\s+", v)
    return {p for x in (v or ()) if (p := _piano(x))}


def _quale(x, nomi: list, che: str):
    """Il nome com'e' nell'elenco: «le Farfalline» e «farfalline» sono la stessa cosa."""
    if x in nomi:
        return x
    uguali = [n for n in nomi if _piano(n) == _piano(x)] or [n for n in nomi if len(_piano(x)) >= 4 and (_piano(x) in _piano(n) or _piano(n) in _piano(x))]
    if len(uguali) != 1:
        raise Impossibile(f"{che}: «{str(x)[:60]}» non e' fra i nomi da mettere in fila ({', '.join(str(n)[:40] for n in nomi[:30])})")
    return uguali[0]


def in_fila(nomi, non_vicini=(), chi=None, primo=None, ultimo=None, prima=(), posti=None, distanza=1, in_tondo=False, vicini=()) -> tuple[list, list[tuple], bool]:
    """(l'ordine, le coppie vicine che non si e' potuto evitare, se e' sicuro che di meglio non c'e')."""
    nomi = list(nomi or ())
    if not 2 <= len(nomi) <= COSE or len({_piano(n) for n in nomi}) != len(nomi):
        raise Impossibile("metti_in_fila vuole da 2 a 80 nomi, tutti diversi: se due cose hanno lo stesso nome, aggiungi qualcosa che le distingue")
    n, posto = len(nomi), {x: i for i, x in enumerate(nomi)}
    vietati: list[set[int]] = [set() for _ in nomi]

    def vieta(a, b):
        if a != b:
            vietati[a].add(b)
            vietati[b].add(a)
    for c in non_vicini or ():
        if not isinstance(c, (list, tuple, set)) or len(c) != 2:
            raise Impossibile("non_vicini e' una lista di coppie di nomi")
        a, b = (posto[_quale(x, nomi, "non_vicini")] for x in c)
        vieta(a, b)
    if chi:
        chi = dict(chi)
        if not {_piano(k) for k in chi} & {_piano(x) for x in nomi} and {_piano(x) for x in nomi} & {p for v in chi.values() for p in _nomi(v)}:   # {"Comune": ["Lea", "Pia"]}: al contrario
            chi = {x: [k for k, v in chi.items() if _piano(x) in _nomi(v)] for x in nomi}
        di = {posto[_quale(k, nomi, "chi")]: _nomi(v) for k, v in dict(chi).items()}
        for a in di:
            for b in di:
                if a < b and di[a] & di[b]:
                    vieta(a, b)
    fissi: dict[int, int] = {}
    for dove, x in [(0, primo), (n - 1, ultimo), *((int(p) - 1, k) for k, p in dict(posti or {}).items())]:
        if x is None or x == "":
            continue
        i = posto[_quale(x, nomi, "il posto fisso")]
        if not 0 <= dove < n or fissi.get(dove, i) != i or any(v == i and k != dove for k, v in fissi.items()):
            raise Impossibile(f"«{nomi[i]}» non puo' stare al posto {dove + 1}: quel posto e' gia' di un altro, o non c'e'")
        fissi[dove] = i
    dopo = [set() for _ in nomi]   # chi deve venire prima di lui
    for c in prima or ():
        if not isinstance(c, (list, tuple)) or len(c) != 2:
            raise Impossibile("prima e' una lista di coppie (quello che viene prima, quello che viene dopo)")
        a, b = (posto[_quale(x, nomi, "prima")] for x in c)
        dopo[b].add(a)
    insieme = [set() for _ in nomi]   # Ciro accanto alla mamma
    for c in vicini or ():
        if not isinstance(c, (list, tuple, set)) or len(c) != 2:
            raise Impossibile("vicini e' una lista di coppie di nomi")
        a, b = (posto[_quale(x, nomi, "vicini")] for x in c)
        insieme[a].add(b)
        insieme[b].add(a)
        vietati[a].discard(b)
        vietati[b].discard(a)
    if any(len(x) > 2 for x in insieme):
        raise Impossibile("uno non puo' stare accanto a piu' di due altri")
    distanza, di_chi, scade = max(1, min(int(distanza or 1), 6)), {i: p for p, i in fissi.items()}, time.thread_time() + TEMPO

    def prova(perdona: int, tetto: int, a_caso: random.Random | None = None):
        """La fila, o None. Il secondo valore: le ha provate tutte, e quindi non c'e' davvero."""
        fila, usati, conto = [], set(), [0]

        def guai(i: int, p: int) -> int:
            g = sum(fila[q] in vietati[i] for q in range(max(0, p - distanza), p))
            if in_tondo and n > 2:
                g += sum(fila[(p + d) % n] in vietati[i] for d in range(1, distanza + 1) if p + d >= n and (p + d) % n < p - distanza)
            return g

        def accanto(i: int, p: int) -> bool:
            """Chi doveva stare accanto a uno gia' seduto ci sta, e quello prima non resta senza il suo."""
            prima_di_lui = fila[p - 1] if p else None
            giro = {fila[0]} if in_tondo and p == n - 1 and p else set()
            if any(j in usati and j != prima_di_lui and j not in giro and not (in_tondo and j == fila[0]) for j in insieme[i]):
                return False
            if in_tondo and p and fila[0] in insieme[i] and fila[0] != prima_di_lui and p != n - 1:
                return False
            if p:
                restano = insieme[prima_di_lui] - usati
                if restano and i not in restano and not (in_tondo and p == 1 and len(restano) == 1):
                    return False
                if len(restano) > 1 and not (in_tondo and p == 1):
                    return False
            if in_tondo and p == n - 1 and insieme[fila[0]] - usati - {i}:
                return False
            return not (insieme[i] - usati and p == n - 1 and not in_tondo)

        def avanti(p: int, resta: int) -> bool:
            conto[0] += 1
            if conto[0] > tetto or not conto[0] % 200 and time.thread_time() > scade:
                conto[0] = tetto + 1
                return False
            if p == n:
                return True
            quali = [fissi[p]] if p in fissi else [i for i in range(n) if i not in usati and i not in di_chi]
            liberi = [i for i in range(n) if i not in usati]
            # prima chi ha meno compagni possibili fra quelli che restano, poi com'erano
            voti = sorted((g, -len(vietati[i].intersection(liberi)) + (a_caso.random() * 3 if a_caso else 0), i) for i in quali if i not in usati and not dopo[i] - usati and accanto(i, p) and (g := guai(i, p)) <= resta)
            for g, _v, i in voti:
                fila.append(i)
                usati.add(i)
                if avanti(p + 1, resta - g):
                    return True
                fila.pop()
                usati.discard(i)
                if conto[0] > tetto:
                    return False
            return False
        return (list(fila), True) if avanti(0, perdona) else (None, conto[0] <= tetto)
    certo = True
    for perdona in range(0, n * distanza + 1):
        fila, tutte = prova(perdona, TENTATIVI)
        for seme in range(0 if fila or tutte else 25):   # da dove e' partito non ci arriva: si riparte da altre parti
            if fila := prova(perdona, 800, random.Random(seme))[0]:
                break
        if not fila:
            certo = certo and tutte
            scade = max(scade, time.thread_time() + .05)
        if fila:
            vicini = [(nomi[fila[p]], nomi[fila[(p + d) % n]]) for p in range(n) for d in range(1, distanza + 1) if (p + d < n or in_tondo and n > 2) and fila[(p + d) % n] in vietati[fila[p]]]
            return [nomi[i] for i in fila], vicini, certo
    raise Impossibile("non c'e' nessun ordine che rispetti i posti fissi e chi deve venire prima: due regole si contraddicono")


def turni(posti, persone, quanti=1, non_puo=None, massimo=None, riposo=0, fissi=None) -> dict:
    """{posto: [chi]}, nell'ordine dei posti: a ognuno lo stesso numero di turni, o uno di differenza. «riposo»: quanti posti deve saltare dopo averne fatto uno."""
    posti, persone = list(posti or ()), list(persone or ())
    if not 1 <= len(posti) <= POSTI or not 1 <= len(persone) <= COSE or len(set(map(str, posti))) != len(posti) or len({_piano(p) for p in persone}) != len(persone):
        raise Impossibile("turni vuole una lista di posti (date o nomi, tutti diversi) e una di persone, tutte diverse")
    servono = [int((quanti.get(p, 1) if isinstance(quanti, dict) else quanti) or 0) for p in posti]
    no: dict[int, set[int]] = {}
    for k, v in dict(non_puo or {}).items():
        i = persone.index(_quale(k, persone, "non_puo"))
        no[i] = {j for j, p in enumerate(posti) if p in (v if isinstance(v, (list, tuple, set)) else [v])}
    gia: dict[int, set[int]] = {}
    for k, v in dict(fissi or {}).items():
        if k not in posti:
            raise Impossibile(f"fissi: «{str(k)[:40]}» non e' fra i posti")
        gia[posti.index(k)] = {persone.index(_quale(x, persone, "fissi")) for x in (v if isinstance(v, (list, tuple, set)) else [v])}
    riposo, tutti, scade = max(0, min(int(riposo or 0), 30)), sum(servono), time.thread_time() + TEMPO
    if min(servono) < 0 or tutti > IN_TUTTO:
        raise Impossibile(f"i turni da coprire sono {tutti}: qui se ne fanno {IN_TUTTO} alla volta")
    possono = [sum(i not in no.get(k, ()) for k in range(len(persone))) for i in range(len(posti))]
    for i, p in enumerate(posti):
        if possono[i] < servono[i]:
            raise Impossibile(f"per «{p}» servono {servono[i]} persone e possono solo in {possono[i]}")
    alto = -(-tutti // len(persone))
    for largo in range(0, 6):
        tetto, conto = min(alto + largo, int(massimo)) if massimo else alto + largo, [0]
        fatti, scelti = [0] * len(persone), [set() for _ in posti]

        def avanti(i: int) -> bool:
            conto[0] += 1
            if conto[0] > TENTATIVI // 2 or time.thread_time() > scade:
                conto[0] = TENTATIVI
                return False
            if i == len(posti):
                return max(fatti) - min(fatti) <= 1 + largo
            return completa(i, sorted(gia.get(i, ())), servono[i])

        def completa(i: int, obbligati: list[int], mancano: int) -> bool:
            if mancano <= 0:
                return avanti(i + 1)
            quali = obbligati[:1] or [k for k in range(len(persone)) if k not in scelti[i] and i not in no.get(k, ()) and fatti[k] < tetto and not any(k in scelti[j] for j in range(max(0, i - riposo), i))]
            ultimo = lambda k: max((j for j in range(i) if k in scelti[j]), default=-1)   # noqa: E731 - chi aspetta da piu' tempo
            for k in sorted(quali, key=lambda k: (fatti[k] - len(no.get(k, ())) / 1000, ultimo(k), k)):
                scelti[i].add(k)
                fatti[k] += 1
                if completa(i, obbligati[1:], mancano - 1):
                    return True
                scelti[i].discard(k)
                fatti[k] -= 1
                if conto[0] > TENTATIVI // 2:
                    return False
            return False
        if avanti(0):
            return {p: [persone[k] for k in sorted(scelti[i])] for i, p in enumerate(posti)}
        if massimo and alto + largo >= int(massimo):
            break
    raise Impossibile("con queste regole i turni non si riescono a coprire tutti: servono piu' persone, o meno riposo")
