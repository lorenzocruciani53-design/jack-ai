"""Nel curriculum le esperienze vanno dalla più nuova alla più vecchia, e il lavoro nuovo era finito sotto a quello di prima (1/1/2027, con un'AI vera: «l'ho messo per primo», ed era secondo).

Un documento con le voci datate in ordine (un curriculum, un diario, un registro): una voce nuova va al posto che le tocca. Se è finita altrove la sposta l'app, con le sue righe e il loro aspetto.
Solo se l'ordine c'era davvero prima del cambio, se la voce fuori posto è quella nuova, e se l'utente non ha detto lui dove metterla.
Si guarda solo la sua sezione: «aggiungi fra i corsi l'HACCP di marzo 2025», messo giusto in cima a «Scuola e corsi», finiva in «Esperienze di lavoro» sopra al lavoro di adesso. Da una sezione all'altra una voce non si sposta mai, e se non si capisce dove finisce una sezione non si tocca niente. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_TIPI = (".docx", ".odt", ".txt", ".md")
_MESI = {m: i for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)}
_MESI |= {m[:3]: i for m, i in list(_MESI.items())} | {m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
_NOMI = "|".join(sorted(map(re.escape, _MESI), key=len, reverse=True))
# Il giorno, il mese o l'anno con cui comincia la riga: «Gennaio 2024 - in corso», «03/2024 - 10/2026», «2019-2021», «12/03/2026 - Cambio olio», «Dal 2018 al 2020»
_INIZIA = re.compile(rf"^[-–—•*\s]{{0,6}}(?:(?:dal?|from|since)\s)?(?:(?P<g>\d{{1,2}})[°º]?\s)?(?:(?P<nome>{_NOMI})\.?\s(?:del\s)?(?P<a1>(?:19|20)\d\d)|(?:(?P<g2>\d{{1,2}})[/.])?(?P<m2>\d{{1,2}})[/.](?P<a2>(?:19|20)\d\d)|(?P<a3>(?:19|20)\d\d))(?!\d)(?P<resto>.{{0,200}})")
_PERIODO = re.compile(rf"^\s?(?:[-–—]|a(?:l)?\b|to\b|fino a\w*)\s?(?:(?:al\s)?(?:\d{{1,2}}[°º]?\s)?(?:(?:{_NOMI})\.?\s)?(?:\d{{1,2}}[/.]){{0,2}}(?:19|20)\d\d|in corso|oggi|presente?|adesso|ora|now|today|attuale\w*)")
_LO_DICE_LUI = re.compile(r"\b(?:in fondo|alla fine|per ultim\w|sott?o (?:ai?|al|all|alla|alle|agli|il|la|l|lo|quell\w*|i|le)|dopo (?:il|la|lo|l|quell\w*|i|gli|le)|prima (?:dei?|dell?|della|delle|di (?:quell\w*|tutt\w))|dal (?:piu' |piu )?vecchi\w|al posto d\w+|at the (?:end|bottom)|below|after the)\b")


def _data(riga: str) -> tuple[int, int, int] | None:
    m = _INIZIA.match(liscio(riga)[:300])
    if not m:
        return None
    anno, mese, giorno = int(m["a1"] or m["a2"] or m["a3"]), _MESI.get(m["nome"] or "", 0) or int(m["m2"] or 0), int(m["g"] or m["g2"] or 0)
    return (anno, mese, giorno) if mese <= 12 and giorno <= 31 else None


def _periodo(riga: str) -> bool:
    m = _INIZIA.match(liscio(riga)[:300])
    return bool(m and _PERIODO.match(m["resto"]))


def _righe(testo) -> list[str]:
    return [r.strip() for r in str(testo or "")[:400_000].replace("\r\n", "\n").split("\n") if r.strip()]


def _corto(p) -> str:
    return re.split(r"[\\/]", str(p or ""))[-1].lower()


def _letto_prima(stato: dict, file: str) -> str:
    return next((str(t) for d, t in (stato.get("documenti_letti") or {}).items() if _corto(d) == _corto(file)), "")


def segna(stato: dict, azione: str, a: dict) -> None:
    """Dopo un cambio riuscito: in quel documento e' entrata una riga che comincia con una data."""
    f = a.get("file")
    f = f[0] if isinstance(f, list) and len(f) == 1 else f
    if azione != "cambia_testo" or not isinstance(f, str) or not f.lower().endswith(_TIPI):
        return
    prima = {_data(r) for r in _righe(a.get("cerca"))}
    if any((d := _data(r)) and d not in prima for r in _righe(a.get("testo"))) and _letto_prima(stato, f):
        stato.setdefault("voci_datate", {})[f] = _letto_prima(stato, f)


def in_quale_file(stato: dict) -> str:
    """Il documento da rileggere prima di rispondere. "" = niente da guardare."""
    return next((f for f in stato.get("voci_datate") or {} if f not in stato.get("voci_guardate", ())), "")


_IN_CIMA = re.compile(r"\b(?:in cima|all'inizio|(?:per|come) prim[oa]|al primo posto|at the top|first)\b")
# Le parole con cui si chiama una parte del documento: «Scuola e corsi», «Esperienze di lavoro», «Prossime scadenze». Serve una di queste, e nessuna parola che non sia qui o fra quelle di contorno
_TITOLI = frozenset("""esperienza esperienze lavoro lavori carriera impieghi istruzione formazione scuola scuole studi titoli corsi attestati certificazioni certificati abilitazioni patenti patentini lingue competenze capacita abilita conoscenze
volontariato associazioni hobby interessi sport premi riconoscimenti pubblicazioni progetti stage tirocini attivita contatti profilo obiettivi referenze informazioni scadenze appuntamenti visite esami spese entrate uscite interventi manutenzione manutenzioni
riparazioni pagamenti viaggi concorsi mostre concerti education experience employment training courses skills languages volunteering awards certifications projects interests publications references""".split())
_CONTORNO = frozenset("""di e ed del della delle dei degli d da in nel nella per con a ai al alla il lo la i le gli l un una mio mia miei mie altro altra altri altre ulteriori prossimo prossima prossimi prossime passati passate precedenti fatti fatte svolti svolte frequentati seguiti
principali recenti professionale professionali lavorativa lavorative lavorativo lavorativi scolastica scolastiche scolastico personale personali aggiuntive extra linguistiche informatiche digitali tecniche culturali sportive sociali studio titolo aggiornamento specializzazione casa
and other work professional personal my""".split())


def _titolo(riga: str) -> bool:
    """Di sicuro e' il nome di una parte del documento."""
    parole = re.findall(r"[^\W\d_]+", liscio(riga[:120]))
    return riga.startswith("#") or len(riga) <= 80 and 0 < len(parole) <= 7 and any(p in _TITOLI for p in parole) and all(p in _TITOLI or p in _CONTORNO for p in parole) and not riga.endswith((".", ";", ","))


def _pare_un_titolo(riga: str) -> bool:
    """Corta, senza un punto in fondo: potrebbe esserlo."""
    return len(riga) <= 80 and len(riga.split()) <= 8 and riga[:1].isalnum() and not riga.endswith((".", ";", ","))


def _spoglia(riga: str) -> bool:
    """Nella riga c'e' solo la data: quello che c'e' sotto e' la voce, e non un titolo."""
    return not re.search(r"[^\W\d_]{3}", _PERIODO.sub("", _INIZIA.match(liscio(riga)[:300])["resto"]))


def _staccate(testo) -> set[str]:
    """Le righe con un vuoto sopra e non sotto: «(vuoto) Cose che so fare / 2019 …»."""
    righe = [r.strip() for r in str(testo or "")[:400_000].replace("\r\n", "\n").split("\n")]
    return {liscio(r) for prima, r, dopo in zip(["", *righe], righe, [*righe[1:], ""]) if r and not prima and dopo}


def _confini(righe: list[str], date: dict[int, tuple], i: int, staccate: set[str]) -> dict[int, bool]:
    """{dove comincia un'altra parte: sicuro, o solo forse}. Forse = una riga corta in piu' sotto a una voce, che le voci accanto non hanno; una scritta tutta grande; una coi due punti; una staccata dalle altre."""
    inizi, sotto = sorted(date), {j + 1 for j in date if _spoglia(righe[j])}
    sicuri = {k for k, r in enumerate(righe) if k not in date and _titolo(r) and (k not in sotto or r.startswith("#"))}
    quante, parte, n = {}, {}, 0   # quante righe ha ogni voce, e in che parte sta
    for j, dopo in zip(inizi, [*inizi[1:], len(righe)]):
        quante[j], parte[j] = next((k for k in range(j + 1, dopo) if k in sicuri), dopo) - j, n
        n += quante[j] < dopo - j
    vecchie, grandi, forse = [j for j in inizi if j != i], sum(r.isupper() for r in righe) * 2 > len(righe), set()
    for x, j in enumerate(vecchie):
        if any(quante[j] > quante[v] and parte[j] == parte[v] for v in vecchie[max(0, x - 1):x + 2]):
            forse.add(j + quante[j] - 1)
    if len({quante[j] for j in vecchie if parte[j] == parte[i]}) > 1:   # le voci non sono tutte lunghe uguali: la riga corta subito sopra alla voce nuova puo' essere il nome della sua parte
        forse.add(i - 1)
    forse |= {k for k, r in enumerate(righe) if k > inizi[0] and k not in date and (r.endswith(":") or r.isupper() and not grandi or liscio(r) in staccate)}
    return {**{k: False for k in forse - sotto - date.keys() if k >= 0 and _pare_un_titolo(righe[k])}, **{k: True for k in sicuri}}


def _solo_aggiunta(vecchie: list[str], nuove: list[str], i: int, fine: int, date: dict[int, tuple]) -> bool:
    """La voce e' entrata intera fra due righe che prima erano attaccate, e sotto comincia un'altra voce, un'altra parte o niente. Se sopra alla data c'e' un'altra riga nuova (il mestiere, o il titolo di una parte nuova) la voce non e' tutta qui."""
    chi = lambda r: _data(r) or liscio(r)  # noqa: E731 - «Gennaio 2024 - in corso» diventata «Gennaio 2024 - ottobre 2026» e' sempre lei
    sopra, sotto = chi(nuove[i - 1]) if i else None, chi(nuove[fine]) if fine < len(nuove) else None
    return (fine == len(nuove) or fine in date or _titolo(nuove[fine])) and (sopra, sotto) in set(zip([None, *map(chi, vecchie)], [*map(chi, vecchie), None]))


def _finita(riga: str, comincia: tuple) -> tuple:
    """Quando e' finita: un lavoro «in corso» non e' ancora finito, e sta in cima anche se e' cominciato prima degli altri."""
    m = _INIZIA.match(liscio(riga)[:300])
    if not (p := _PERIODO.match(m["resto"])):
        return comincia
    if not (anno := re.search(r"(?:19|20)\d\d", p[0])):
        return 9999, 0, 0
    mese = re.search(rf"\b({_NOMI})\b", p[0]) or re.search(r"(\d{1,2})[/.](?:19|20)\d\d", p[0])
    return int(anno[0]), (_MESI.get(mese[1]) or int(mese[1])) if mese else 0, 0


def _versi(giorni: list) -> set[int]:
    """-1 = dal piu' nuovo, 1 = dal piu' vecchio. Vuoto = non c'e' un ordine."""
    return set() if len(set(giorni)) < 2 else {v for v, ok in ((-1, all(x >= y for x, y in zip(giorni, giorni[1:]))), (1, all(x <= y for x, y in zip(giorni, giorni[1:])))) if ok}


def _nelle_altre(date: dict[int, tuple], confini: dict[int, bool], da: int, a: int) -> set[int]:
    """In che verso vanno le altre parti del documento, quelle con almeno tre date."""
    tagli = [-1, *sorted(confini), 10 ** 9]
    parti = [[d for j, d in sorted(date.items()) if x < j < y] for x, y in zip(tagli, tagli[1:]) if x != da and y != a]
    return set().union(*(_versi(p) for p in parti if len(p) > 2))


def da_spostare(prima, dopo, chiesto) -> tuple[list[str], str, str] | None:
    """(le righe della voce nuova, «prima» o «dopo», la riga accanto a cui vanno). None = e' gia' al suo posto, o non si sa."""
    vecchie, nuove = _righe(prima), _righe(dopo)
    if not vecchie or not nuove or len(nuove) > 3000 or any(" | " in r for r in nuove) or _LO_DICE_LUI.search(liscio(str(chiesto or "")[:6000])):
        return None
    c_erano = {liscio(r) for r in vecchie}
    date_prima = {d for r in vecchie if (d := _data(r))}
    date = {i: d for i, r in enumerate(nuove) if (d := _data(r))}
    entrate = [i for i, d in date.items() if liscio(nuove[i]) not in c_erano and d not in date_prima]   # «in corso» → «ottobre 2026»: cambia la riga, non la data in cui comincia
    if len(entrate) != 1 or len(date) < 3:
        return None
    i, quando = entrate[0], date[entrate[0]]
    fine = i + 1
    while fine < len(nuove) and liscio(nuove[fine]) not in c_erano and fine not in date:
        fine += 1
    confini = _confini(nuove, date, i, _staccate(dopo))
    if not _solo_aggiunta(vecchie, nuove, i, fine, date) or any(i < k < fine for k in confini):
        return None
    da, a = max((k for k in confini if k < i), default=-1), min((k for k in confini if k > i), default=10 ** 9)
    accanto = _accanto(nuove, [(j, d) for j, d in date.items() if da < j < a and j != i], i, quando, _nelle_altre(date, confini, da, a))
    if accanto is None or accanto == fine:
        return None
    if any(da < j < accanto and j != i for j in date):   # va fra due voci; «mettila in cima»: non ce la si toglie
        if _IN_CIMA.search(liscio(str(chiesto or "")[:6000])):
            return None
    elif not confini.get(da, True) or da >= 0 and min(accanto, i) != da + 1:
        return None   # se va in cima, la cima della sua parte dev'essere sicura: fra il titolo e la prima data non c'e' altro
    blocco = nuove[i:fine]
    return (blocco, "prima", nuove[accanto]) if len(blocco) <= 12 and all(sum(liscio(x) == liscio(r) for x in nuove) == 1 for r in [*blocco, nuove[accanto]]) else None


def _accanto(nuove: list[str], sue: list[tuple[int, tuple]], i: int, quando: tuple, altre: set[int]) -> int | None:
    """La prima voce della sua parte che le deve stare sotto. None = e' gia' a posto, o non si sa."""
    versi = _versi([d for _j, d in sue])
    vuote = [_spoglia(nuove[j]) and (j + 1 == len(nuove) or _data(nuove[j + 1]) is not None) for j, _d in sue]
    if len(versi) != 1 or any(vuote) and not all(vuote):
        return None   # senza un ordine; o con la data sotto al mestiere, e non sopra
    verso, = versi
    if len(sue) == 2 and altre != {verso} and (-verso in altre or not all(_periodo(nuove[j]) for j in (i, *dict(sue)))):
        return None   # due voci sole non fanno un ordine, se il resto del documento non va allo stesso modo
    finisce = lambda j, d: (_finita(nuove[j], d), d)  # noqa: E731
    posti = set()
    for di in [lambda _j, d: d] + [finisce] * (verso in _versi([finisce(j, d) for j, d in sue])):   # in fila per quando comincia, o anche per quando finisce: se i due non dicono lo stesso posto non si sa
        sua = di(i, quando)
        if all(di(j, d) == sua or (di(j, d) > sua) == ((verso < 0) == (j < i)) for j, d in sue):
            return None
        posti.add(next((j for j, d in sue if (di(j, d) < sua if verso < 0 else di(j, d) > sua)), None))   # None: andrebbe in fondo, e dove finisce l'ultima voce non si sa
    return posti.pop() if len(posti) == 1 else None


def da_fare(stato: dict, file: str, dopo: str, chiesto) -> tuple[str, dict] | None:
    """La chiamata che la mette al suo posto. Una volta per documento."""
    stato.setdefault("voci_guardate", []).append(file)
    if not (m := da_spostare((stato.get("voci_datate") or {}).get(file), dopo, chiesto)):
        return None
    return "pc_file_cambia", {"azione": "sposta_righe", "file": [file], "righe": [{"riga": r, m[1]: m[2]} for r in m[0]]}


def nota_dopo(c: dict) -> str:
    prima = c["righe"][0]
    return (f"(Controllo automatico di Jack, non dell'utente) In quel documento le voci sono in ordine di data, e quella nuova («{prima['riga'][:120]}») era fuori posto: l'app l'ha appena messa prima di «{prima['prima'][:120]}», senza cambiarne una parola. "
            "Adesso ridai la risposta, con tutto quello che hai cambiato e con la voce nuova al posto dov'e' adesso.")
