"""Il calendario di un torneo «tutti contro tutti» (2/1/2027).

Otto coppie di briscola, una si ritira, due una sera non ci sono, il circolo e' chiuso un venerdi': i programmi scritti dall'AI sbagliavano le combinazioni, e quello scritto a mano faceva giocare
chi si era ritirato e saltava due partite. Qui le partite le combina il codice: ognuno incontra tutti gli altri una volta, mai due volte nello stesso giorno, mai quando ha detto che non c'e',
e mai piu' partite dei campi che ci sono. Si usano i primi giorni buoni, e se non ci si sta si dice perche'.

- calendario(): le partite, in ordine di giorno;
- uguali(): due programmi che hanno messo dentro le stesse squadre, gli stessi giorni e gli stessi impegni vanno d'accordo, anche se le partite sono uscite in un altro ordine."""
from __future__ import annotations

import random
import re

from .quale_riga import liscio

SQUADRE, GIORNI, CAMPI = 24, 120, 40
GIRI = 60_000      # quanti scambi si provano, in tutto


class Impossibile(ValueError):
    """Con questi giorni e questi impegni non ci si sta."""


def _cerchio(n: int) -> list[list[tuple[int, int]]]:
    """I turni del girone all'italiana: se sono dispari, a ogni turno uno riposa."""
    chi = list(range(n)) + ([None] if n % 2 else [])
    fuori = []
    for _ in range(len(chi) - 1):
        fuori.append([(a, b) for a, b in zip(chi[:len(chi) // 2], reversed(chi[len(chi) // 2:])) if a is not None and b is not None])
        chi = [chi[0], chi[-1], *chi[1:-1]]
    return fuori


def _a_turni(n: int, giorni: list[set[int]], caso: random.Random) -> list[list[tuple[int, int]]] | None:
    """Un turno intero per giorno: si cerca quale turno va in quale giorno (chi manca deve essere quello che riposa)."""
    turni = _cerchio(n)
    if len(turni) > len(giorni):
        return None
    chi = list(range(n))
    for volta in range(60):
        if volta:
            caso.shuffle(chi)
        suoi = [[(chi[a], chi[b]) for a, b in t] for t in turni]
        va = [[g for g, no in enumerate(giorni) if not any(a in no or b in no for a, b in t)] for t in suoi]
        preso: dict[int, int] = {}

        def metti(t: int, visti: set[int]) -> bool:
            for g in va[t]:
                if g not in visti:
                    visti.add(g)
                    if g not in preso or metti(preso[g], visti):
                        preso[g] = t
                        return True
            return False
        if all(metti(t, set()) for t in sorted(range(len(suoi)), key=lambda t: len(va[t]))):
            return [suoi[preso[g]] if g in preso else [] for g in range(len(giorni))]
        if not any(giorni):   # senza impegni va sempre bene subito
            return None
    return None


def _a_scambi(n: int, giorni: list[set[int]], campi: int, caso: random.Random, giri: list[int]) -> list[list[tuple[int, int]]] | None:
    """Ogni partita nel giorno dove da' meno fastidio, spostandole finche' nessuna ne da'."""
    partite = [(a, b) for a in range(n) for b in range(a + 1, n)]
    puo = [[g for g, no in enumerate(giorni) if a not in no and b not in no] for a, b in partite]
    if not all(puo):
        return None
    for _ripresa in range(6):
        gioca = [[0] * len(giorni) for _ in range(n)]
        quante, dove, vietato = [0] * len(giorni), [-1] * len(partite), {}

        def pesa(p: int, g: int) -> int:
            a, b = partite[p]
            return gioca[a][g] + gioca[b][g] + max(0, quante[g] - campi + 1)

        def sposta(p: int, g: int) -> None:
            a, b = partite[p]
            if (era := dove[p]) >= 0:
                gioca[a][era] -= 1
                gioca[b][era] -= 1
                quante[era] -= 1
            dove[p] = g
            gioca[a][g] += 1
            gioca[b][g] += 1
            quante[g] += 1
        ordine = sorted(range(len(partite)), key=lambda p: (len(puo[p]), caso.random()))
        for p in ordine:
            sposta(p, min(puo[p], key=lambda g: (pesa(p, g), caso.random())))
        for giro in range(4_000 + 60 * len(partite)):
            storte = [p for p, (a, b) in enumerate(partite) if gioca[a][dove[p]] > 1 or gioca[b][dove[p]] > 1 or quante[dove[p]] > campi]
            if not storte:
                fuori: list[list[tuple[int, int]]] = [[] for _ in giorni]
                for p, g in enumerate(dove):
                    fuori[g].append(partite[p])
                return fuori
            giri[0] -= 1
            if giri[0] < 0:
                return None
            p = caso.choice(storte)
            libere = [g for g in puo[p] if g != dove[p] and vietato.get((p, g), 0) <= giro] or [g for g in puo[p] if g != dove[p]]
            if not libere:
                continue
            vietato[p, dove[p]] = giro + 6 + caso.randrange(8)
            sposta(p, min(libere, key=lambda g: (pesa(p, g), caso.random())))
    return None


def _chi(x, squadre: list) -> int | None:
    """Quale squadra e': com'e' scritta, o con una parte del nome («Ugo Verdi» di «Ugo Verdi e Ada Neri»)."""
    if x in squadre:
        return squadre.index(x)
    suo = set(re.findall(r"\w+", liscio(str(x))))
    trovate = [i for i, s in enumerate(squadre) if suo and suo <= set(re.findall(r"\w+", liscio(str(s))))]
    return trovate[0] if len(trovate) == 1 else None


def calendario(squadre: list, giorni: list, campi: int = 1, non_puo: dict | None = None) -> list[tuple]:
    """[(giorno, campo, squadra, squadra)], in ordine di giorno e di campo."""
    n = len(squadre)
    if not 2 <= n <= SQUADRE or len({liscio(str(s)) for s in squadre}) < n:
        raise Impossibile(f"le squadre devono essere da 2 a {SQUADRE}, e tutte diverse: sono {n}")
    if not giorni or len(giorni) > GIORNI or len(set(giorni)) < len(giorni):
        raise Impossibile(f"i giorni devono essere da 1 a {GIORNI}, tutti diversi: sono {len(giorni)}")
    if isinstance(campi, bool) or not isinstance(campi, int) or not 1 <= campi <= CAMPI:
        raise Impossibile("«campi» e' quante partite si possono giocare insieme in un giorno: un numero intero")
    giorni, mancano = sorted(giorni), [set() for _ in giorni]
    for chi, quali in (non_puo or {}).items():
        if (i := _chi(chi, squadre)) is None:
            raise Impossibile(f"in «non_puo» c'e' {str(chi)[:60]!r}, che non e' fra le squadre: i nomi devono essere gli stessi")
        for g in quali if isinstance(quali, (list, tuple, set, frozenset)) else [quali]:
            if g in giorni:   # un giorno in cui non si gioca comunque non conta
                mancano[giorni.index(g)].add(i)
    tutte, insieme = n * (n - 1) // 2, min(campi, n // 2)
    for i, s in enumerate(squadre):
        if (ci_sono := sum(i not in m for m in mancano)) < n - 1:
            raise Impossibile(f"{str(s)[:60]!r} deve giocare {n - 1} partite, e i giorni in cui c'e' sono {ci_sono}")
    servono = -(-tutte // insieme)
    if servono > len(giorni):
        raise Impossibile(f"le partite sono {tutte} e al massimo {insieme} per giorno: servono almeno {servono} giorni, e ce ne sono {len(giorni)}")
    caso, giri, trovato = random.Random(7), [GIRI], None
    for quanti in range(max(servono, n - 1 + n % 2 if insieme == n // 2 else servono), len(giorni) + 1):
        primi = mancano[:quanti]
        trovato = _a_turni(n, primi, caso) if insieme == n // 2 else None
        trovato = trovato or _a_scambi(n, primi, insieme, caso, parte := [min(giri[0], GIRI // 3)])
        if trovato:
            break
        giri[0] -= GIRI // 3 - max(parte[0], 0)
        if giri[0] <= 0:
            break
    if not trovato and giri[0] < GIRI:   # con tutti i giorni che ci sono e' piu' facile
        trovato = _a_scambi(n, mancano, insieme, caso, [GIRI])
    if not trovato:
        raise Impossibile("con questi giorni e questi impegni non si riesce a farle stare tutte: servono altri giorni, o piu' campi")
    casa, usati, fuori = [0] * n, [[0] * (insieme + 1) for _ in range(n)], []
    for g, pp in zip(giorni, trovato):
        liberi = list(range(1, len(pp) + 1))
        for a, b in sorted(pp):
            if (casa[a], a) > (casa[b], b):   # chi ha giocato meno volte per primo
                a, b = b, a
            casa[a] += 1
            casa[b] -= 1
            campo = min(liberi, key=lambda c: (usati[a][c] + usati[b][c], c))
            liberi.remove(campo)
            usati[a][campo] += 1
            usati[b][campo] += 1
            fuori.append((g, campo, squadre[a], squadre[b]))
    return sorted(fuori, key=lambda x: (giorni.index(x[0]), x[1]))


def messo_dentro(squadre: list, giorni: list, campi: int, non_puo: dict | None) -> dict:
    """Quello che il programma ha deciso lui: chi gioca, quando, e chi manca."""
    return {"squadre": [str(s) for s in squadre], "giorni": sorted(map(str, giorni)), "campi": campi, "mancano": sorted((i, str(g)) for chi, quali in (non_puo or {}).items() if (i := _chi(chi, squadre)) is not None for g in (quali if isinstance(quali, (list, tuple, set, frozenset)) else [quali]) if g in giorni)}


def uguali(a: dict, b: dict) -> bool:
    """Le stesse squadre (una puo' averle chiamate col solo primo nome), gli stessi giorni, gli stessi impegni."""
    if not a or not b or len(a["squadre"]) != len(b["squadre"]) or a["giorni"] != b["giorni"] or a["campi"] != b["campi"]:
        return False
    parole = lambda s: set(re.findall(r"\w+", liscio(s)))  # noqa: E731
    posto = {}
    for i, s in enumerate(a["squadre"]):
        quali = [j for j, x in enumerate(b["squadre"]) if parole(s) and (parole(s) <= parole(x) or parole(x) <= parole(s))]
        if len(quali) != 1:
            return False
        posto[i] = quali[0]
    return len(set(posto.values())) == len(posto) and sorted((posto[i], g) for i, g in a["mancano"]) == [tuple(x) for x in b["mancano"]]
