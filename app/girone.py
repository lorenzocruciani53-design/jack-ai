"""Il calendario di un torneo «tutti contro tutti» (2/1/2027).

Otto coppie di briscola, una si ritira, due una sera non ci sono, il circolo e' chiuso un venerdi': i programmi scritti dall'AI sbagliavano le combinazioni, e quello scritto a mano faceva giocare
chi si era ritirato e saltava due partite. Qui le partite le combina il codice: ognuno incontra tutti gli altri una volta, mai due volte nello stesso giorno, mai quando ha detto che non c'e',
e mai piu' partite dei campi che ci sono. Si usano i primi giorni buoni, e se non ci si sta si dice perche'.

- calendario(): le partite, in ordine di giorno;
- uguali(): due programmi che hanno messo dentro le stesse squadre, gli stessi giorni e gli stessi impegni vanno d'accordo, anche se le partite sono uscite in un altro ordine."""
from __future__ import annotations

import datetime
import random
import re

from .quale_riga import liscio

SQUADRE, GIORNI, CAMPI = 24, 120, 40
GIRI = 60_000      # quanti scambi si provano per accorciare, e poi per trovarne uno qualunque


class Impossibile(ValueError):
    """Con questi giorni e questi impegni non ci si sta: e' sicuro."""


class NonTrovato(Impossibile):
    """Non si e' trovato, ma non vuol dire che non ci sia: «impossibile» era falso in 70 tornei stretti su 1.548 (2/1/2027)."""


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
    for _ripresa in range(40):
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
            meglio = None
            for p in (storte if len(storte) < 5 else caso.sample(storte, 4)):   # fra poche partite storte, lo scambio che ne lascia di meno
                qui = pesa(p, dove[p]) - 2 - (quante[dove[p]] <= campi and max(0, quante[dove[p]] - campi + 1))
                for g in puo[p]:
                    if g != dove[p] and (vietato.get((p, g), 0) <= giro) and (meglio is None or (v := (pesa(p, g) - qui, caso.random())) < meglio[0]):
                        meglio = ((pesa(p, g) - qui, caso.random()), p, g)
            if meglio is None:
                continue
            _, p, g = meglio
            vietato[p, dove[p]] = giro + 5 + caso.randrange(9)
            sposta(p, g)
    return None


def _chi(x, squadre: list) -> int | None:
    """Quale squadra e': com'e' scritta, o con una parte del nome («Ugo Verdi» di «Ugo Verdi e Ada Neri»)."""
    if x in squadre:
        return squadre.index(x)
    suo = set(re.findall(r"\w+", liscio(str(x))))
    trovate = [i for i, s in enumerate(squadre) if suo and suo <= set(re.findall(r"\w+", liscio(str(s))))]
    return trovate[0] if len(trovate) == 1 else None


_MESI = "gen feb mar apr mag giu lug ago set ott nov dic".split()


def _i_giorni(quali, giorni: list, chi) -> list:
    """Le date in cui uno non puo'. «29 gennaio», «venerdì 29/1», «5 e 12 febbraio» si cercano fra i giorni in cui si gioca; quello che non si capisce si dice, e non si salta: la squadra giocava la sera in cui non c'era (2/1/2027)."""
    fuori: list = []
    for q in quali if isinstance(quali, (list, tuple, set, frozenset)) else [quali]:
        if isinstance(q, (list, tuple, set, frozenset)):
            fuori += _i_giorni(q, giorni, chi)
        elif q is None or q == "":
            continue
        elif isinstance(q, str) and giorni and isinstance(giorni[0], datetime.date):
            t, trovate = liscio(q), []
            _D = r"\d{1,2}°?(?:[/.]\d{1,2}(?:[/.]\d{2,4})?|(?:\s+di)?\s+(?:" + "|".join(_MESI) + r")[a-z]*(?:\s+\d{4})?)"
            piu_giorni = re.search(rf"\b(?:tra|fra)\b|{_D}\s*(?:-|–|—|\ba(?:l|ll')?\b)\s*(?:il\s+|l')?\d|\b(?:tranne|solo|soltanto|eccetto|salvo|escluso|non|meno|parte)\b", t) or next((m for m in re.finditer(r"(?<![\d/.])(\d{1,2})\s*[-–—]\s*(\d{1,2})\s+(?:di )?(?:" + "|".join(_MESI) + ")", t) if int(m[2]) != int(m[1]) + 1), None)   # un periodo, o un «solo»: letto come due giorni la squadra giocava il giorno in cui non c'era (un revisore, 2/1/2027)
            t = re.sub(r"(?<![\d/.])(\d{1,2})/(\d{1,2})(?=\s+(?:di )?(?:" + "|".join(_MESI) + "))", r"\1 e \2", t)   # «5/6 febbraio»
            t = re.sub(r"(?<![\d/.])(\d{1,2})\s*[-–—]\s*(\d{1,2})(?=\s+(?:di )?(?:" + "|".join(_MESI) + "))", r"\1 e \2", t)   # «5-6 febbraio»: i periodi lunghi si sono gia' fermati
            for m in re.finditer(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", t):
                trovate.append((int(m[3]), int(m[2]), int(m[1])))
            t = re.sub(r"\d{4}-\d{1,2}-\d{1,2}", " ", t)
            for m in re.finditer(r"(?<!\d)(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?(?!\d)", t):
                trovate.append((int(m[1]), int(m[2]), int(m[3]) + (2000 if len(m[3]) < 4 else 0) if m[3] else None))
            t = re.sub(r"(?<!\d)\d{1,2}[/.]\d{1,2}(?:[/.]\d{2,4})?(?!\d)", " ", t)
            for m in re.finditer(r"((?:(?<!\d)\d{1,2}(?:°)?(?:\s*,\s*|\s+e(?:d)?\s+(?:il |l')?|\s*-\s*(?=\d)))*(?<!\d)\d{1,2})°?\s+(?:di )?(" + "|".join(_MESI) + r")[a-z]*(?:\s+(\d{4}))?", t):
                trovate += [(int(x), _MESI.index(m[2]) + 1, int(m[3]) if m[3] else None) for x in re.findall(r"\d{1,2}", m[1])]
            resto = re.sub(r"\d{1,2}(?:°)?(?:\s*,\s*|\s+e(?:d)?\s+(?:il |l')?)?(?=[\d\s,e]*\s(?:di )?(?:" + "|".join(_MESI) + r"))|(?<= )\d{4}|\d{1,2}°?\s+(?:di )?(?:" + "|".join(_MESI) + r")", " ", t)
            if piu_giorni or not trovate or re.search(r"\d", resto) or re.search(r"\b(?:dal|dall'|fino|tutt[iaeo]|ogni|prima|dopo|da)\b", t):
                raise Impossibile(f"in «non_puo» per {str(chi)[:60]!r} c'e' {q[:60]!r}, che non si legge come una data: mettici le date, una per una, con data(...)")
            for g, mese, anno in trovate:
                stessi = [x for x in giorni if (x.day, x.month) == (g, mese) and anno in (None, x.year)]
                if not stessi and anno and any((x.day, x.month) == (g, mese) for x in giorni):
                    raise Impossibile(f"in «non_puo» per {str(chi)[:60]!r} c'e' {q[:60]!r}: quel giorno si gioca, ma in un altro anno. Controlla l'anno")
                fuori += stessi   # fuori dai giorni in cui si gioca non conta
        elif isinstance(q, datetime.datetime):
            fuori.append(q.date() if giorni and not isinstance(giorni[0], datetime.datetime) else q)
        elif giorni and type(q) is not type(giorni[0]) and q not in giorni:
            raise Impossibile(f"in «non_puo» per {str(chi)[:60]!r} c'e' {str(q)[:60]!r}, che non e' dello stesso tipo dei giorni: servono date, come in «giorni»")
        else:
            fuori.append(q)
    return fuori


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
        for g in _i_giorni(quali, giorni, chi):
            if g in giorni:   # un giorno in cui non si gioca comunque non conta
                mancano[giorni.index(g)].add(i)
    tutte, insieme = n * (n - 1) // 2, min(campi, n // 2)
    for i, s in enumerate(squadre):
        if (ci_sono := sum(i not in m for m in mancano)) < n - 1:
            raise Impossibile(f"{str(s)[:60]!r} deve giocare {n - 1} partite, e i giorni in cui c'e' sono {ci_sono}")
    servono = -(-tutte // insieme)
    if servono > len(giorni):
        raise Impossibile(f"le partite sono {tutte} e al massimo {insieme} per giorno: servono almeno {servono} giorni, e ce ne sono {len(giorni)}")
    ci_stanno = [min(insieme, (n - len(m)) // 2) for m in mancano]   # se mancano in sei su otto, quella sera si gioca una partita sola
    if sum(ci_stanno) < tutte:
        raise Impossibile(f"le partite sono {tutte}, e contando chi manca ogni giorno se ne possono giocare al massimo {sum(ci_stanno)}: servono altri giorni, o piu' campi")
    for a in range(n):
        for b in range(a + 1, n):
            if all(a in m or b in m for m in mancano):
                raise Impossibile(f"{str(squadre[a])[:60]!r} e {str(squadre[b])[:60]!r} non ci sono mai lo stesso giorno, e devono giocare fra loro")
    # il primo numero di giorni con cui ci si potrebbe stare: con meno non si prova nemmeno
    minimo = next(q for q in range(1, len(giorni) + 1) if sum(ci_stanno[:q]) >= tutte and all(sum(i not in m for m in mancano[:q]) >= n - 1 for i in range(n))
                  and all(any(a not in m and b not in m for m in mancano[:q]) for a in range(n) for b in range(a + 1, n)))
    caso, trovato = random.Random(7), None

    def prova(quanti: int, giri: int):
        return (_a_turni(n, mancano[:quanti], caso) if insieme == n // 2 else None) or _a_scambi(n, mancano[:quanti], insieme, caso, [giri])
    for quanti in range(minimo, min(len(giorni), minimo + 3) + 1):
        if trovato := prova(quanti, GIRI // 6):
            break
    if not trovato and len(giorni) > minimo + 3:   # con tutti i giorni che ci sono e' piu' facile; poi si accorcia
        alto, basso = len(giorni), minimo + 4
        if trovato := prova(alto, GIRI // 2):
            alto = max(i for i, pp in enumerate(trovato) if pp) + 1
            while basso < alto:
                mezzo = (basso + alto) // 2
                if altro := prova(mezzo, GIRI // 8):
                    trovato, alto = altro, max(i for i, pp in enumerate(altro) if pp) + 1
                else:
                    basso = mezzo + 1
    for quanti in (len(giorni), *range(minimo, len(giorni))) if not trovato else ():   # un'ultima volta, con calma
        if trovato := prova(quanti, GIRI):
            break
        if quanti != len(giorni):
            break
    if not trovato:
        raise NonTrovato("non ho trovato un calendario in cui ci stiano tutte; non e' detto che sia impossibile, ma con un giorno in piu' o un campo in piu' sarebbe piu' facile")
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


def messo_dentro(squadre: list, giorni: list, campi: int, non_puo: dict | None, partite=()) -> dict:
    """Quello che il programma ha deciso lui: chi gioca, quando, e chi manca; e le partite che sono uscite."""
    return {"partite": [(str(g), squadre.index(a), squadre.index(b)) for g, _campo, a, b in partite], "squadre": [str(s) for s in squadre], "giorni": sorted(map(str, giorni)), "campi": campi, "mancano": sorted((i, str(g)) for chi, quali in (non_puo or {}).items() if (i := _chi(chi, squadre)) is not None for g in _i_giorni(quali, sorted(giorni), chi) if g in giorni)}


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


def _quel_giorno(cella, giorno: str) -> bool:
    """La cella e' quel giorno: la data, o «venerdì 22 gennaio», «22/1»."""
    if str(cella) == giorno or str(cella)[:10] == giorno:
        return True
    if not isinstance(cella, str) or not (m := re.fullmatch(r"\d{4}-(\d\d)-(\d\d)", giorno)):
        return False
    c, g, mese = liscio(cella[:80]), int(m[2]), int(m[1])
    return bool(re.search(rf"(?<!\d)0?{g}(?:°)? (?:di )?{_MESI[mese - 1]}|(?<!\d)0?{g}[/.-]0?{mese}(?!\d)", c))


def resto_delle_righe(righe: list[dict], messo: dict) -> set | None:
    """Ogni riga e' una delle partite combinate, ognuna una volta sola: allora quello che c'e' in piu' nelle righe (l'ora, il posto). None = non sono quelle: le date spostate di un giorno, la stessa squadra scritta due volte (2/1/2027)."""
    parole = lambda s: set(re.findall(r"\w+", liscio(str(s))))  # noqa: E731
    nomi, libere, in_piu = [parole(s) for s in messo.get("squadre") or ()], list(messo.get("partite") or ()), set()
    if len(libere) != len(righe):
        return None
    for r in righe:
        celle = [(k, c, {i for i, n in enumerate(nomi) if n and n <= parole(c)}) for k, c in r.items()]
        ci_sono = [x for _k, _c, q in celle for x in q]
        sua = [p for p in libere if ci_sono.count(p[1]) == 1 == ci_sono.count(p[2]) and any(_quel_giorno(c, p[0]) for _k, c, _q in celle)]
        if len(sua) != 1:
            return None
        libere.remove(sua[0])
        in_piu |= {(liscio(str(k)), liscio(str(c)).strip()) for k, c, q in celle if not q and not _quel_giorno(c, sua[0][0]) and not isinstance(c, (int, float)) and c not in (None, "") and not re.fullmatch(r"(?:\w+ )?\d{1,3}|(?:lun|mar|mer|gio|ven|sab|dom)\w*", liscio(str(c)).strip())}
    return in_piu
