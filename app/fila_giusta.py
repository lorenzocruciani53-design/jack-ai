"""Un ordine che rispetta tutte le regole, e dei turni fatti giusti: li cerca il computer (1/1/2027).

«Nessuno deve fare due balli uno dietro l'altro»: l'AI sceglieva un ordine a occhio, diceva che andava bene, e Anna ballava due volte di fila. Queste due funzioni le chiama il programmino scritto dall'AI (in_fila.py).
- in_fila():  tutte le cose in fila, e chi non puo' stare vicino non ci sta;
- turni():    chi fa che cosa e quando, senza chi non puo', e con lo stesso numero di turni a testa.
Se un ordine non esiste si dice, e si da' quello con meno contatti. «Non si puo'» solo quando le ha provate tutte: se e' finito il tempo, «non l'ho trovato». Una regola che non si capisce ferma tutto: ignorata in silenzio,
Ada faceva il turno proprio il lunedi' che non poteva. Solo regole, con un tetto ai tentativi e al tempo (il programmino intero ha due secondi e mezzo)."""
from __future__ import annotations

import datetime
import random
import re
import time
from functools import lru_cache

from .quale_riga import liscio
from .scorte import GIORNI, MESI

TENTATIVI, COSE, POSTI, IN_TUTTO, TEMPO = 20_000, 80, 200, 300, .8
_TUTTI = re.compile(r"(?:tutt[ie](?: quanti| quante)?|tutt[oa] (?:il|la|lo) \w{1,20}|everyone|everybody|all)(?: (?:tranne|meno|eccetto|escluso|esclusa|except) (.{1,300}))?")


class Impossibile(Exception):
    """Non c'e' un modo di rispettare tutto: il testo dice perche'."""


def _piano(x) -> str:
    return " ".join(str(x).lower().split())


def _nomi(v) -> set[str]:
    if isinstance(v, str):
        v = re.split(r"\s*[,;/&\n]\s*|\s+e\s+|\s+and\s+", v)
    return {p for x in (v or ()) if (p := _piano(x))}


def _chi_c_e(v, ognuno: set[str]) -> set[str]:
    """Le persone di una cosa: «tutti» e' ognuno, e «tutti tranne Ada» anche (1/1/2027: dopo «Girotondo: tutti» veniva il ballo di Ada)."""
    fuori = set()
    for x in [v] if isinstance(v, str) else v or ():
        m = _TUTTI.fullmatch(_piano(x))
        fuori |= {"tutti"} | ognuno - _nomi(m[1]) if m else _nomi(x) if isinstance(v, str) else _nomi([x])
    return fuori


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
    if not (non_vicini or chi or prima or posti or vicini or primo not in (None, "") or ultimo not in (None, "")):
        raise Impossibile("non c'e' nessuna regola: chi c'e' in ogni cosa va in chi={nome: [persone]}, le coppie da tenere lontane in non_vicini")
    vietati: list[set[int]] = [set() for _ in nomi]
    di: dict[int, set[str]] = {}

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
        ognuno = {p for v in chi.values() for p in _nomi(v) if not _TUTTI.fullmatch(p)}
        di = {posto[_quale(k, nomi, "chi")]: _chi_c_e(v, ognuno) for k, v in chi.items()}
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
            if conto[0] > tetto or not conto[0] % 20 and time.thread_time() > scade:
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
    def trovata(fila: list[int], certo: bool) -> tuple[list, list[tuple], bool]:
        restano = [(nomi[fila[p]], nomi[fila[(p + d) % n]]) for p in range(n) for d in range(1, distanza + 1) if (p + d < n or in_tondo and n > 2) and fila[(p + d) % n] in vietati[fila[p]]]
        return [nomi[i] for i in fila], list({frozenset(c): c for c in restano}.values()), certo   # a un tavolo tondo da quattro la stessa coppia si trova girando da tutte e due le parti

    minimo = _contatti_per_forza(di, insieme, n, distanza, in_tondo)
    for perdona in range(minimo, n * distanza + 1):   # finche' le prova tutte, la prima che va e' la migliore
        fila, tutte = prova(perdona, TENTATIVI)
        for seme in range(0 if fila or tutte else 25):   # da dove e' partito non ci arriva: si riparte da altre parti
            if time.thread_time() > scade or (fila := prova(perdona, 800, random.Random(seme))[0]):
                break
        if fila:
            return trovata(fila, True)
        if not tutte:
            break
    else:
        raise Impossibile("non c'e' nessun ordine che rispetti i posti fissi e chi deve venire prima: due regole si contraddicono")
    # troppe da provare: una qualunque, poi una con meno contatti, e cosi' via finche' c'e' tempo
    scade, migliore, contatti, seme, certo = time.thread_time() + TEMPO, None, n * distanza + 1, 0, False
    while contatti > perdona and time.thread_time() < scade:
        fila, tutte = prova(contatti - 1, 800 if seme % 4 else 4000, random.Random(seme) if seme else None)
        seme += 1
        if fila:
            migliore, seme = fila, 0
            contatti = sum(fila[(p + d) % n] in vietati[fila[p]] for p in range(n) for d in range(1, distanza + 1) if p + d < n or in_tondo and p + d - n < p - distanza)
        elif tutte:
            certo = True
            break
    if migliore is None:
        raise Impossibile("un ordine che rispetti i posti fissi e chi deve stare accanto o venire prima non l'ho trovato in tempo: togli le regole che non servono")
    return trovata(migliore, certo or contatti <= perdona)


def _contatti_per_forza(di: dict[int, set[str]], insieme: list[set[int]], n: int, distanza: int, in_tondo: bool) -> int:
    """Quanti contatti restano comunque: chi suona in 20 brani su 24 ne ha per forza due di fila (1/1/2027: provando da zero, 17 secondi)."""
    peggio = 0
    for p in {p for v in di.values() for p in v}:
        sue = {i for i, v in di.items() if p in v}
        while accanto := next((i for i in sue if insieme[i] & sue), None):   # quelle che devono stare accanto non contano come contatto
            sue.discard(accanto)
        peggio = max(peggio, sum(max(0, 2 * len(sue) - n - (0 if in_tondo else d)) for d in range(1, distanza + 1) if not in_tondo or 2 * d < n))
    return peggio


# ------------------------------------------------------------------ i turni

_MOMENTI = {**{x: g for g, modi in zip(GIORNI, ("lun monday mondays mon", "martedi tuesday tuesdays tue", "mer wednesday wednesdays wed", "gio thursday thursdays thu", "ven friday fridays fri", "sab sabati saturday saturdays sat", "dom domeniche sunday sundays sun")) for x in (g, *modi.split())},
            **{x: m for m, modi in zip(MESI, ("gen january jan", "feb february", "march", "april apr", "mag may", "giu june jun", "lug july jul", "ago august aug", "set sett september sep sept", "ott october oct", "nov november", "dic december dec")) for x in (m, *modi.split())}}
_NIENTE = frozenset("il lo la i gli le l di del della dello ogni tutti tutte alla al in on the every ore ora".split())
_PARTI = frozenset("mattina mattino pomeriggio sera notte giorno settimana turno morning afternoon evening night day week shift".split())   # quello che si puo' aggiungere a un giorno senza cambiarlo: «solo lunedì» e «dopo lunedì» no
_DATA = re.compile(r"\b(?:(?P<anno>\d{4})-(?P<m1>\d{1,2})-(?P<g1>\d{1,2})|(?P<g2>\d{1,2})[/.](?P<m2>\d{1,2})(?:[/.](?P<a2>\d{4}|\d{2}))?)\b(?!:)")
_ORA = re.compile(r"\b(?:(?:ore|alle|dalle|h) ?)(\d{1,2})\b(?!:)|\b(\d{1,2}:\d{2})\b")


def _un_giorno(g: int, m: int, a: int | None) -> str:
    try:
        d = datetime.date((a + 2000 if a < 100 else a) if a else 2000, m, g)
    except ValueError:
        return ""
    return f"{GIORNI[d.weekday()]} {g} {MESI[m - 1]} {d.year}" if a else f"{g} {MESI[m - 1]}"


@lru_cache(maxsize=2048)
def _segni_di(t: str) -> frozenset[str]:
    """Le parole di un momento, scritte in un modo solo: «Lun. 04/01», «lunedì 4 gennaio» e una data vera si riconoscono."""
    t = _DATA.sub(lambda m: f" {_un_giorno(int(m['g1'] or m['g2']), int(m['m1'] or m['m2']), int(m['anno'] or m['a2'] or 0) or None) or m[0].replace('/', 'x')} ", liscio(t[:200]))
    ore = [m[2] or f"{m[1]}:00" for m in _ORA.finditer(t)]
    parole = re.findall(r"[^\W_]+", _ORA.sub(" ", re.sub(r"(\d ?)mar\b", r"\1marzo", t)))
    return frozenset([*(x.zfill(5) for x in ore), *(_MOMENTI.get(p) or (str(int(p)) if p.isdecimal() else "martedi" if p == "mar" else p) for p in parole if p not in _NIENTE)])


def _segni(x) -> frozenset[str]:
    if isinstance(x, (list, tuple, set, frozenset)):
        return frozenset().union(*map(_segni, x))
    if isinstance(x, datetime.date):
        return _segni_di(f"{x.day:02}/{x.month:02}/{x.year}")
    return _segni_di(str(x))


def _che_giorno(s: frozenset[str]) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """(il giorno della settimana, il numero e il mese, l'anno) di un momento."""
    numeri = {x for x in s if x.isdecimal()}
    return s & frozenset(GIORNI), frozenset(x for x in s if x in MESI or x in numeri and int(x) <= 31), frozenset(x for x in numeri if int(x) > 31)


def _dove(x, posti: list, segni: list[frozenset[str]], che: str) -> set[int]:
    """I posti di cui parla: «lunedì» sono tutti i lunedi'. Vuoto = un giorno che qui non c'e'. Se non si capisce, Impossibile: prima si saltava zitti, e Ada si trovava di turno quel lunedi' (1/1/2027)."""
    if esatti := {j for j, p in enumerate(posti) if p == x}:
        return esatti
    s = _segni(x)
    settimana, giorno, anno = _che_giorno(s)
    suoi, altro, numeri = [_che_giorno(p) for p in segni], s - settimana - giorno - anno, {g for g in giorno if g.isdecimal()}
    if s and (dentro := {j for j, p in enumerate(segni) if s <= p}):   # «lunedì», e i posti sono «lunedì 4 gennaio», «lunedì 11 gennaio»
        return dentro
    chiaro = len(settimana) < 2 and len(numeri) < 2 and all(x in _PARTI or ":" in x for x in altro)   # «dal 4 al 6» non sono il 4 e il 6
    if chiaro and (intorno := {j for j, p in enumerate(segni) if p and p <= s}):   # «sabato mattina», e i posti sono i giorni
        return intorno
    fuori_periodo = False
    if chiaro and numeri and len(giorno) == 2:   # una data e «4 gennaio mattina», scritte con parole diverse
        if stesso := {j for j, (_w, g, a) in enumerate(suoi) if giorno == g and (not anno or not a or anno == a) and altro <= segni[j]}:
            return stesso
        fuori_periodo = all(len(g) == 2 and (g != giorno or anno and a and anno != a) for _w, g, a in suoi)
    elif chiaro and s and not altro and not anno:   # solo «domenica», solo «31», solo «febbraio»
        fuori_periodo = all(w if settimana else any(y.isdecimal() == bool(numeri) for y in g) for w, g, _a in suoi) and not (settimana and giorno)
    if not fuori_periodo:
        raise Impossibile(f"{che}: «{str(x)[:60]}» non si capisce a quale posto corrisponde. Scrivilo com'e' in «posti», che sono: {', '.join(str(p)[:40] for p in posti[:8])}. Se quest'anno non c'e' piu', toglilo dai divieti")
    return set()


def _tutti_i_posti(v, posti: list, segni: list[frozenset[str]], che: str, visti: dict[str, set[int]]) -> set[int]:
    if isinstance(v, str) and v not in posti:
        v = [v] if any(_segni(v) <= p for p in segni) else [x for x in re.split(r"\s{0,5}[,;\n]\s{0,5}|\s(?:e|and)\s", v[:2000]) if x.strip()]
    elif not isinstance(v, (list, set, frozenset)) and (not isinstance(v, tuple) or v in posti):
        v = [v]
    fuori: set[int] = set()
    for x in v:
        if x is not None and x != "":
            if (chiave := f"{type(x).__name__} {x}") not in visti:
                visti[chiave] = _dove(x, posti, segni, che)
            fuori |= visti[chiave]
    return fuori


def turni(posti, persone, quanti=1, non_puo=None, massimo=None, riposo=0, fissi=None) -> dict:
    """{posto: [chi]}, nell'ordine dei posti: a ognuno lo stesso numero di turni, o il meno diverso che si trova. «riposo»: quanti posti deve saltare dopo averne fatto uno."""
    posti, persone = list(posti or ()), list(persone or ())
    if not 1 <= len(posti) <= POSTI or not 1 <= len(persone) <= COSE or len(set(map(str, posti))) != len(posti) or len({_piano(p) for p in persone}) != len(persone):
        raise Impossibile("turni vuole una lista di posti (date o nomi, tutti diversi) e una di persone, tutte diverse")
    segni, servono = [_segni(p) for p in posti], [1 if isinstance(quanti, dict) else int(quanti or 0)] * len(posti)
    if isinstance(quanti, dict):   # {"sabato": 2}: tutti i sabati; e quello detto per un giorno solo vince
        for dove, q in sorted(((_dove(k, posti, segni, "quanti"), int(q or 0)) for k, q in quanti.items()), key=lambda x: -len(x[0])):
            for i in dove:
                servono[i] = q
    riposo, tutti = max(0, min(int(riposo or 0), 30)), sum(servono)
    if min(servono) < 0 or tutti > IN_TUTTO:
        raise Impossibile(f"i turni da coprire sono {tutti}: qui se ne fanno {IN_TUTTO} alla volta")
    no: list[set[int]] = [set() for _ in persone]   # i posti che non puo'
    visti: dict[str, set[int]] = {}
    for k, v in dict(non_puo or {}).items():
        no[persone.index(_quale(k, persone, "non_puo"))] |= _tutti_i_posti(v, posti, segni, f"non_puo di {str(k)[:40]}", visti)
    gia: dict[int, set[int]] = {}
    for k, v in dict(fissi or {}).items():
        if len(dove := _dove(k, posti, segni, "fissi")) != 1:
            raise Impossibile(f"fissi: «{str(k)[:40]}» non e' uno dei posti: scrivilo com'e' in «posti»")
        gia[i := dove.pop()] = {persone.index(_quale(x, persone, "fissi")) for x in (v if isinstance(v, (list, tuple, set)) else [v])}
        if len(gia[i]) > servono[i]:
            raise Impossibile(f"per «{posti[i]}» servono {servono[i]} persone, e in fissi ce ne sono {len(gia[i])}")
    massimo = int(massimo) if massimo else tutti
    for k, chi in enumerate(persone):
        suoi = sorted(i for i, kk in gia.items() if k in kk)
        if male := [i for i in suoi if i in no[k]]:
            raise Impossibile(f"«{chi}» in fissi ha «{posti[male[0]]}», e in non_puo c'e' che quel giorno non puo'")
        if len(suoi) > massimo or any(b - a <= riposo for a, b in zip(suoi, suoi[1:])):
            raise Impossibile(f"«{chi}» in fissi ha troppi turni, o troppo vicini per il riposo chiesto")
    possono = [{k for k in range(len(persone)) if i not in no[k]} for i in range(len(posti))]
    for i, p in enumerate(posti):
        if len(possono[i]) < servono[i]:
            raise Impossibile(f"per «{p}» servono {servono[i]} persone e possono solo in {len(possono[i])}")
    al_piu = [min(massimo, _al_piu([i for i in range(len(posti)) if servono[i] and i not in no[k]], riposo)) for k in range(len(persone))]
    if sum(al_piu) < tutti:
        raise Impossibile(f"con queste regole si coprono al massimo {sum(al_piu)} turni su {tutti}: servono piu' persone, o meno riposo")
    alto, tutte = -(-tutti // len(persone)), False
    for giro, (su, giu) in enumerate(((0, 1), (1, 1), (0, 2), (1, 2), (2, 3), (4, 5), (tutti, tutti))):   # prima pari, poi il meno diverso che si riesce; chi puo' poco ne fa quanti puo'
        tetto, scade = min(alto + su, massimo), time.thread_time() + (TEMPO if not giro else TEMPO / 6)
        almeno = [min(x, max(0, alto - giu)) for x in al_piu]
        for seme in range(40):
            scelti, tutte = _copri(servono, possono, gia, tetto, almeno, riposo, no, (TENTATIVI // 8 if not seme else 500), scade, random.Random(seme) if seme else None)
            if scelti:
                return {p: [persone[k] for k in sorted(scelti[i])] for i, p in enumerate(posti)}
            if tutte or time.thread_time() > scade:
                break
    if tutte:
        raise Impossibile("con queste regole i turni non si riescono a coprire tutti: servono piu' persone, o meno riposo")
    raise Impossibile("un modo di coprire tutti i turni con queste regole non l'ho trovato in tempo, e non e' detto che non ci sia: togli le regole che l'utente non ha chiesto, o dividi il periodo in due")


def _al_piu(suoi: list[int], riposo: int) -> int:
    """Quanti turni puo' fare una persona, al massimo, fra quei posti."""
    quanti, libero = 0, -1
    for i in suoi:
        if i >= libero:
            quanti, libero = quanti + 1, i + riposo + 1
    return quanti


def _copri(servono, possono, gia, tetto: int, almeno: list[int], riposo: int, no, tentativi: int, scade: float, a_caso) -> tuple[list[set[int]] | None, bool]:
    """(chi in ogni posto, o None; se le ha provate tutte). Comincia ogni volta dal posto dove possono in meno: in fila si arrivava in fondo e mancava proprio quello (1/1/2027)."""
    n, liberi, mancano = len(servono), [set(x) for x in possono], list(servono)
    scelti, fatti, conto = [set() for _ in servono], [0] * len(almeno), 0

    def metti(k: int, i: int) -> list[int]:
        scelti[i].add(k)
        fatti[k] += 1
        mancano[i] -= 1
        via = [j for j in (range(n) if fatti[k] >= tetto else range(max(0, i - riposo), min(n, i + riposo + 1))) if k in liberi[j]]
        for j in via:
            liberi[j].discard(k)
        return via

    def quanto_vicino(k: int, i: int) -> int:
        return min((abs(i - j) for j in range(n) if k in scelti[j]), default=n)

    def avanti() -> bool:
        nonlocal conto
        conto += 1
        if conto > tentativi or not conto % 20 and time.thread_time() > scade:
            conto = tentativi + 1
            return False
        aperti = [(len(liberi[i]) - mancano[i], i) for i in range(n) if mancano[i]]
        if not aperti:
            return all(f >= a for f, a in zip(fatti, almeno))
        largo, i = min(aperti)
        if largo < 0 or sum(max(0, a - f) for f, a in zip(fatti, almeno)) > sum(mancano):
            return False
        tolti = []
        for k in sorted(liberi[i], key=lambda k: (fatti[k] - len(no[k]) / 1000 + (a_caso.random() * 1.5 if a_caso else 0), -quanto_vicino(k, i), k)):   # chi ne ha fatti meno, e aspetta da piu' tempo
            if len(liberi[i]) < mancano[i]:
                break
            via = metti(k, i)
            if avanti():
                return True
            scelti[i].discard(k)
            fatti[k] -= 1
            mancano[i] += 1
            for j in via:
                liberi[j].add(k)
            if conto > tentativi:
                return False
            liberi[i].discard(k)   # con lui qui le ha gia' viste tutte
            tolti.append(k)
        liberi[i].update(tolti)
        return False
    for i, kk in gia.items():
        for k in kk:
            metti(k, i)
    return (scelti, True) if avanti() else (None, conto <= tentativi)
