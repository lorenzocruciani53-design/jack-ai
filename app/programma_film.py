"""«Bentornati al Sud alle 21:20», e quell'ora era di un altro film (30/12/2026).

Le pagine vere dei cinema, lette da un'AI vera: quindici film e novanta orari, uno per riga, col titolo cinquanta righe piu' su. Tre risposte su cinque mettevano gli orari sotto al film sbagliato, e una di sette film ne diceva uno.
Mettere insieme titolo, orari e prezzi non e' un lavoro da AI: lo fa il codice, che non si confonde.
- leggi():         da una pagina, ogni titolo con le sue ore, com'e' la proiezione («2D ENG») e quanto costa;
- con_la_pagina(): quello che legge l'AI comincia dal programma gia' messo insieme, per il giorno e le ore che vuole l'utente;
- aggiusta():      prima che la risposta arrivi all'utente: orari o prezzi sotto al film sbagliato, film che mancano. L'elenco giusto lo scrive l'app, senza richiederlo all'AI;
Vale nel browser di Jack e in chat. Nel dubbio la risposta resta com'e': se la richiesta ha una condizione che qui non si capisce («per bambini», «sotto gli 8 euro»), non manca niente. Solo regole, sul server.
Per un sito nuovo: prima la sua pagina in tests/test_programma_film.py."""
from __future__ import annotations

import datetime
import re
import unicodedata
from collections.abc import Awaitable, Callable

from . import cerca_bene, estranei, giorno_giusto, lavoro_pc, lo_fa_jack, mai_cercato, pagina_del_dato, per_intero, solo_stasera, webpage
from .lo_fa_jack import _I, _liscio

Ora = tuple[int, int]
Uno = tuple[Ora, str, str]   # (l'ora, com'e' la proiezione o in che sala, il prezzo)
Film = dict[str, list[Uno]]

DOVE = ("pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi", "pc_browser_elementi", "pc_browser_scrivi", "pc_browser_aspetta", "leggi_pagina_web")
_FINO = 5   # le proiezioni dopo mezzanotte sono della sera prima
_ORA = pagina_del_dato._UN_ORA
_CHE_GIORNO_E = re.compile(r"(?i)\b(?:programmazione|spettacoli|orari|proiezioni|film|showtimes?)\b[^\n]{0,30}?\b(?:di|del|per|oggi,?|for|on)\s+(?P<g>(?:luned|marted|mercoled|gioved|venerd|sabato|domenica)\w{0,2},?\s+\d{1,2}\s+[a-z]{3,10})\b")
_MYMOVIES = re.compile(r"(?i)\n\W{0,6}guarda il trailer\W{0,6}\n")
_IN_UNA_RIGA = re.compile(r"^(?P<t>[^\n]{1,100}?)(?: \([^()\n]{3,90}\))?: (?P<sale>[A-Z(][^\n]*\d{1,2}[:.]\d{2}[^\n]*)$")   # «SALUTE! (Commedia, 97 minuti): CINEMA EUROPA 15:30 17:30; …» (cerca_bene.film_in_sala)


_DOVE_SIAMO = re.compile(r"(?:PC\w*: )?(?:Browser di Jack, m|M)ano \d{1,2}: «")


def _in_ore(x: str) -> Ora:
    o, m = re.split(r"[:.]", x)
    return int(o), int(m)


def scritta(ora: Ora) -> str:
    return f"{ora[0]}:{ora[1]:02d}"


def _righe(testo: str) -> list[str]:
    """Le righe della pagina, senza quella dell'app che dice dove siamo: «Mano 1: «UCI Cinemas» (https://…):»."""
    _testa, segno, dentro = testo.partition("CHE COSA C'E' SCRITTO:")
    righe = [r.strip() for r in (dentro.partition("\nQUELLO CHE SI PUO' PREMERE:")[0] if segno else testo).split("\n") if r.strip()]
    return righe[1:] if righe and _DOVE_SIAMO.match(righe[0]) else righe


_PICCOLE = frozenset("a ad al allo alla ai agli alle di del dello della dei degli delle da dal dallo dalla dai dagli dalle in nel nello nella nei negli nelle su sul sullo sulla sui sugli sulle con per tra fra e ed o il lo la i gli le un uno una the of and to at".split())
_FORMATI = rf"(?:{pagina_del_dato._UN_FORMATO}|{pagina_del_dato._CON_UN_FORMATO})(?:\s(?:{pagina_del_dato._UN_FORMATO}|{pagina_del_dato._CON_UN_FORMATO}))*"
_IN_TESTA = re.compile(rf"(?i)^\W*(?P<f>{_FORMATI})(?:\)\s|\s?[-–—:|]\s)(?=\S)")
_IN_CODA = re.compile(rf"(?i)(?<=\S)(?:\s[-–—|]\s|\s\()(?P<f>{_FORMATI})\W*$")


def _bello(titolo: str) -> str:
    """«BENTORNATI AL SUD» -> «Bentornati al Sud»; «HEXE – IL REGNO» -> «Hexe – Il Regno»."""
    if not titolo.isupper():
        return titolo
    parole = titolo.split()
    return " ".join(p if re.fullmatch(r"[IVX]{2,4}\W?|[^A-Z]*", p) else p.lower() if n and p.lower() in _PICCOLE and parole[n - 1][-1] not in "-–—:.!?" else
                    re.sub(r"(?<!\d)[^\W\d_]+|[^\W\d_]{2,}", lambda m: m[0].lower() if m.start() and m.string[m.start() - 1].isdigit() else m[0].capitalize(), p) if "'" not in p and "’" not in p else p[:1] + p[1:].lower() for n, p in enumerate(parole))


def _separa(titolo: str) -> tuple[str, str]:
    """«Infinity Vision – Avengers: Doomsday» -> («Avengers: Doomsday», «Infinity Vision»); «(Lingua Originale) Dune» -> («Dune», «Lingua Originale»)."""
    formati = []
    for regola in (_IN_TESTA, _IN_CODA):
        if (m := regola.search(titolo)) and pagina_del_dato._COM_E.match(m["f"]) and (m[0].strip()[0] == "(" or m["f"].lower() not in ("it", "hi", "en")):   # «IT - CAPITOLO DUE» e' un film
            formati.append(m["f"])
            titolo = (titolo[:m.start()] + titolo[m.end():]).strip()
    return titolo, " ".join(formati)


def _in_che_lingua(prima: str) -> str:
    """«… 17:30 (versione originale con sottotitoli: 21:15)»: com'e' la proiezione che viene subito dopo. "" = come le altre."""
    da = prima.rfind("(")
    dentro = re.split(r"[:\d]", prima[da + 1:])[0] if da > prima.rfind(")") else ""
    return " ".join(re.sub(r"(?i)\bcon\b", " ", dentro).split()) if _ALTRA_LINGUA.search(dentro) or _I_SOTTOTITOLI.search(dentro) else ""


def _del_cinema(come: str) -> tuple[str, str]:
    """«@CINEMA LUMIERE (versione originale sottotitoli)» -> (il nome, com'e' la proiezione)."""
    m = re.fullmatch(r"@?(.*?)(?: \(((?:versione|lingua)?[^()]*)\))?", come)
    return (m[1], m[2]) if m[2] and (_ALTRA_LINGUA.search(m[2]) or _I_SOTTOTITOLI.search(m[2])) else (come.lstrip("@"), "")


def dei_cinema(testo) -> Film:
    """I film di una citta', ognuno coi suoi cinema, come li da' cerca_bene.film_in_sala. {} = la pagina non e' cosi'."""
    un_film = bool(_MYMOVIES.search(testo))   # li' anche la pagina di un film solo e' fatta cosi', coi cinema della provincia uno sotto l'altro
    if un_film:
        testo = cerca_bene.film_in_sala(testo, 60)
    fuori: Film = {}
    for m in (m for r in _righe(testo)[:400] if (m := _IN_UNA_RIGA.match(r[:9000]))):
        sue = fuori.setdefault(_bello(m["t"].strip(" *-•·")), [])
        for sala in re.split(r";\s", m["sale"]):
            ore = list(_ORA.finditer(sala))
            nome = cerca_bene.BIGLIETTI.sub("", sala[:ore[0].start()] if ore else "")
            nome = " ".join((nome[:nome.rfind("(")] if nome.rfind("(") > nome.rfind(")") else nome).split()).strip(" ,:(")   # «CINEMA LUMIERE (versione originale con sottotitoli: 18:45)»: la parentesi e' della lingua
            sue += [(_in_ore(o[0]), f"@{nome}{f' ({vo})' if (vo := _in_che_lingua(sala[:o.start()])) else ''}", "") for o in ore]
    quante = sum(map(len, fuori.values()))
    return fuori if sum(map(bool, fuori.values())) >= (1 if un_film else 2) and quante * 2 >= len(_ORA.findall(testo)) else {}   # «Biglietteria: Lun 15:30» in una pagina fatta diversamente: non e' un elenco di film


# comingsoon.it, la pagina di un cinema: il titolo, sotto fra parentesi quello originale, la scheda, e poi una riga per ogni sala: «18.20 / 10,90€ - 21.45 / 10,90€» (31/12/2026).
_SU_COMINGSOON = re.compile(r"(?i)\(https?://(?:www\.)?comingsoon\.it/cinema/")
_IL_CINEMA_LI = re.compile(r"(?i)^Cinema (.{3,90}?) film in programmazione orari sale$")
_CHIUSO_LI = re.compile(r"(?i)\bprogrammazione delle sale cinematografiche (?:è|e') temporaneamente sospesa\b")
_TITOLO_ORIGINALE = re.compile(r"\( ?[^\n]{1,160} ?\)")
_SOTTO_AL_TITOLO = re.compile(r"(?:Genere|Durata|Uscita al cinema|Cast|Regia):|Scheda Film$|Orari e prezzi$")
_FINITE_LE_SALE = re.compile(r"(?:Acquista\b.{0,20}\bbigliett\w|Trova in altri cinema|Informazioni su|Scheda Film|Trailer)\b", _I)
_VO_LI = re.compile(r"\bV\.? ?O\b\.?")
_ORE_COI_PREZZI = re.compile(r"(?:(?:^| - )\d{1,2}[.:]\d{2}(?: / \d{1,3}(?:[.,]\d{1,2})? ?€)?){1,24}")
_UN_ORA_COL_PREZZO = re.compile(r"(\d{1,2}[.:]\d{2})(?: / (\d{1,3}(?:[.,]\d{1,2})?) ?€)?")
_COMINCIA_CON_UN_ORA = re.compile(r"\d{1,2}[.:]\d{2}(?!\d)")
RIGHE_PRIMA = 20   # fra «Orari e prezzi» e le ore: il nome della sala, i posti, «| V.O.», «Dolby Atmos»


def _di_comingsoon(righe: list[str]) -> Film:
    """{} = la pagina e' di un'altra cosa, o e' fatta in un modo che non si capisce: con un titolo che non si trova, le sue ore finivano sotto al film di prima (31/12/2026)."""
    fuori: Film = {}
    titolo, scheda, ore, com_e = "", False, 0, ""
    for i, r in enumerate(righe[:3000]):
        if i and i + 1 < len(righe) and _TITOLO_ORIGINALE.fullmatch(r) and _SOTTO_AL_TITOLO.match(righe[i + 1]):
            titolo, scheda, ore, com_e = _bello(righe[i - 1]), True, 0, ""
            fuori.setdefault(titolo, [])
        elif i and r != "Orari e prezzi" and _SOTTO_AL_TITOLO.match(r) and (not scheda or r.startswith("Genere:")) and not _TITOLO_ORIGINALE.fullmatch(righe[i - 1]):   # senza la riga fra parentesi
            sopra = righe[i - 1]
            titolo, scheda, ore, com_e = "" if len(sopra) > 120 or not re.search(r"\w", sopra) or sopra.endswith(":") or _SOTTO_AL_TITOLO.match(sopra) or _FINITE_LE_SALE.match(sopra) or _ORE_COI_PREZZI.fullmatch(sopra) else _bello(sopra), True, 0, ""
            if titolo:
                fuori.setdefault(titolo, [])
        elif r == "Orari e prezzi":
            if not (titolo and scheda):   # ci sono delle ore, e di che film non si sa
                return {}
            scheda, ore, com_e = False, RIGHE_PRIMA, ""   # di sale ce ne puo' essere piu' d'una
        elif ore and _ORE_COI_PREZZI.fullmatch(r[:600]):
            fuori[titolo] += [x for m in _UN_ORA_COL_PREZZO.finditer(r[:600]) if (x := (_in_ore(m[1]), com_e, m[2] or "")) not in fuori[titolo]]
            ore, com_e = RIGHE_PRIMA, ""
        elif ore and _COMINCIA_CON_UN_ORA.match(r):   # delle ore scritte in un altro modo: saltarle direbbe che quel film finisce prima
            return {}
        elif ore:
            ore = 0 if len(r) > 90 or _FINITE_LE_SALE.match(r) else ore - 1
            com_e = "VO" if _VO_LI.search(r) else com_e
    return fuori if any(fuori.values()) else {}


def leggi(testo, giorno=None) -> Film:
    """Ogni film della pagina con le sue proiezioni. Quelli che quel giorno non ci sono restano, senza ore. {} = la pagina non e' il programma di un cinema."""
    testo = str(testo or "")[:200_000]
    if citta := dei_cinema(testo):
        return citta if di_piu_cinema(citta) else {t: [(o, _del_cinema(c)[1], p) for o, c, p in ore] for t, ore in citta.items()}
    if _MYMOVIES.search(testo):   # quel giorno non lo danno: i voti dei critici («2.50») non sono orari
        return {}
    righe = _righe(testo)
    if (sue := _di_comingsoon(righe)) or "Orari e prezzi" in righe and any(r.startswith("Trova in altri cinema") for r in righe):   # e' la pagina di quel sito, e non si e' capita: gli altri modi di leggerla metterebbero le ore sotto al film sbagliato
        return sue
    fuori: Film = {}
    for t, ore in pagina_del_dato.programma(righe, giorno).items():
        nudo, sala = _separa(t)
        qui = fuori.setdefault(_bello(nudo), [])
        qui += [x for o, come, costa in ore if (x := (_in_ore(o), f"{sala} {come}".strip(), costa)) not in qui]
    # «Avengers a Bologna», e sotto i cinema coi loro paesi: presi per film, a «Bologna» andavano gli orari di un cinema (30/12/2026). Li' il codice non sa leggere, e non dice niente.
    paesi = [t for t, ore in fuori.items() if ore and _piatto(t) in cerca_bene.cielo._POSTI]
    return {} if len(paesi) > 1 or paesi and re.search(rf"\b{re.escape(_piatto(paesi[0]))}\b", _piatto(testo[:300])) else fuori


def di_piu_cinema(film: Film) -> bool:
    """Per dei_cinema(): lo stesso giorno in cinema diversi."""
    return len({_del_cinema(come)[0] for ore in film.values() for _o, come, _p in ore}) > 1


def giorno_mostrato(testo) -> tuple[int, int] | None:
    """(il giorno, il mese) che la pagina sta mostrando: «Stai guardando la programmazione di mercoledì 30 dicembre»."""
    giorni = {g for m in _CHE_GIORNO_E.finditer(str(testo or "")[:60_000]) if (g := pagina_del_dato._di_che_giorno(m["g"].replace(",", " ")))}
    return giorni.pop() if len(giorni) == 1 else None


# ------------------------------------------------------------------ che cosa vuole l'utente

_CHE_FILM = re.compile(
    r"\b(?:che|quali|quanti|tutti i|gli altri|i|elenco dei|lista dei) (?:\w+ )?(?:film|spettacoli|proiezioni|titoli)\b|\b(?:cosa|che cosa|che|quali) (?:danno|fanno|c'e|ci sono|proiettano|programmano|mettono|trasmettono|si puo vedere|posso vedere)\b|"
    r"\b(?:programmazione|cartellone|palinsesto|programma del cinema)\b|\bfilm (?:in programma\w*|in sala|al cinema)\b|\bwhat(?:'s| is)? (?:on|playing|showing)\b|\b(?:what|which|all the) (?:movies|films)\b", _I)
_GLI_ORARI = re.compile(r"\b(?:a che ora|a che ore|che ora|che orari|gli orari|orari\w?|quando|spettacoli|proiezioni|what time|when|showtimes?|times)\b", _I)
_IN_INGLESE = re.compile(r"\b(?:in inglese|in english)\b", _I)
_IN_ORIGINALE = re.compile(r"\b(?:(?:in )?(?:versione|lingua) original[ei]|in originale|v\.? ?o\.?\b|vost?\b|coi sottotitoli|con (?:i )?sottotitoli|sottotitolat\w|original (?:version|language)|subtitle[sd])", _I)
_I_SOTTOTITOLI = re.compile(r"(?i)\bsottotitol\w+(?:\s(?:in\s)?(ita\w*|eng?|ing\w+))?|\bsub\.? ?(ita?|eng?)?\b|\bvost?\b|\bst\b")
_INGLESE = re.compile(r"(?i)\b(?:eng?|inglese|english)\b")
_ALTRA_LINGUA = re.compile(r"(?i)\b(?:hi|vo|v\. ?o\.?|originale|original|lingua originale)\b")
_DALLE = re.compile(r"\b(?:dopo|dalle|a partire dalle|after|from)\s(?:le\s|l')?(?P<o>\d{1,2})(?:[:.](?P<m>\d\d))?(?P<e> e mezz\w)?(?:\s?(?P<pm>pm))?\b(?!\s?(?:euro|€|film|anni|/|\.\d))", _I)
_ENTRO_LE = re.compile(r"\b(?:prima delle|entro le|fino alle|before|until|by)\s(?P<o>\d{1,2})(?:[:.](?P<m>\d\d))?(?P<e> e mezz\w)?(?:\s?(?P<pm>pm))?\b(?!\s?(?:euro|€|film|anni))", _I)
_FRA_LE = re.compile(r"\b(?:dalle|tra le|fra le|from|between)\s(?P<o>\d{1,2})(?:[:.](?P<m>\d\d))?\s(?:alle|e le|to|and)\s(?P<o2>\d{1,2})(?:[:.](?P<m2>\d\d))?\b", _I)
_DOPO_MEZZANOTTE = re.compile(r"\b(?:dopo|dalla|passata|oltre)\s(?:la\s)?mezzanotte\b|\b(?:after|past) midnight\b", _I)
_ENTRO_MEZZANOTTE = re.compile(r"\b(?:prima (?:di|della)|entro(?: la)?|fino a(?:lla)?)\smezzanotte\b|\b(?:before|by|until) midnight\b", _I)
_POMERIGGIO = re.compile(r"\b(?:pomeriggi\w*|afternoon|dopo pranzo)\b", _I)
_MATTINA = re.compile(r"\b(?:mattin\w*|morning)\b", _I)
_SERA = re.compile(r"\b(?:sera|serata|pm|evening)\b", _I)
_TUTTO_IL_GIORNO = re.compile(r"\b(?:pomeriggi\w*|mattin\w*|tutto il giorno|tutta la giornata|afternoon|all day|morning)\b", _I)
_UNA_DATA = re.compile(r"\b\d{1,2}(?:/\d{1,2}(?:/\d{2,4})?| (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|dec)[a-z]*)\b", _I)
# Le parole che qui si capiscono. Con una che non c'e' («per bambini», «sotto gli 8 euro», «in 3D», «tre») la richiesta ha una condizione, e l'app non dice che manca qualcosa.
_SI_CAPISCE = frozenset(
    "guidami guidarmi guida aiutami aiutarmi aiuti fammi farmi fai fare dimmi dirmi dire dici dicci dammi darmi vai vado andare andiamo apri aprire aprimi entra entrare cerca cercami cercare trova trovami trovare guarda guardami guardare controlla "
    "controllami leggi leggimi mostra mostrami mostrarmi elenca elencami vedi vedere vedermi vediamo sapere saper scopri puoi potresti riesci vorrei voglio vogliamo vorremmo devo dovrei posso possiamo mi ci ti si se ed anche poi pure per favore "
    "cortesia piacere grazie ciao jack ehi ok che chi cosa quale quali quanti quanto quanta come dove quando ad al allo alla alle agli ai da dal dalla dalle dallo dagli dai di del dello della delle degli dei in nel nello nella nelle negli nei con "
    "col su sul sullo sulla sulle tra fra il lo la gli le un uno una sono sia siano ce ne qui li sito siti web internet online pagina sezione www https http com it film films spettacolo spettacoli proiezione proiezioni titolo titoli cinema cinemas sala sale "
    "multisala programma programmi programmazione cartellone palinsesto orario orari ora ore prezzo prezzi costo costi costa costano biglietto biglietti euro danno fanno dare proiettano programmano passano daranno faranno esserci disponibili "
    "disponibile tutti tutto tutte qualsiasi qualunque qualche lista elenco completo completa precisi preciso oggi stasera stanotte sera serata notte domani dopodomani pomeriggio mattina mattino giorno giornata mettono trasmettono possono offrono lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio "
    "febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre questo questa quel quello quella inglese originale lingua versione sottotitoli sottotitolati "
    "coi vo adesso subito bene allora quindi portami scrivimi scrivi verifica consulta interessa interessano noi io tu te me mio mia attualmente momento corso relativi rispettivi ognuno ogni ciascuno ciascun nome nomi inizio inizia iniziano comincia "
    "cominciano partono stanno sta dando facendo proiettando previsti previste programmati programmate preciso esatti esatto esatta "
    "what which when where is are the on in at of to for tonight today tomorrow movie movies playing showing show shows showtimes times time list all tell me my you can please find check look go and with much how do does price prices ticket "
    "tickets english from by this evening afternoon theater theatre there they there's what's".split())


def _sue(stato: dict) -> str:
    """Quello che vuole, con la richiesta di prima se questa la continua («Bologna», sotto a «che film danno stasera su ucicinemas.it»). Una riga per messaggio, la piu' nuova per prima."""
    if intera := stato.get("richiesta_intera"):   # a tappe vale la tappa: «crea il file spesa.txt» non e' una condizione sui film
        tappa = _liscio(estranei.chiesto(stato))[:1500]
        return tappa if solo_stasera._SPETTACOLI.search(tappa) else f"{tappa}\n{_liscio(intera)[:1500]}"
    adesso, prima = mai_cercato._richieste(stato)
    return "\n".join(dict.fromkeys(_liscio(r)[:1500] for r in (adesso, *lo_fa_jack.le_sue_parole(stato).split("\n"), prima) if r and r.strip()))


def _minuti(m: re.Match, sera: bool) -> int:
    o = int(m["o"])
    return (o + 12 if (sera or m["pm"]) and o < 12 else 24 if o == 0 else o) * 60 + int(m["m"] or (30 if m["e"] else 0))


def _tardi(ora: Ora) -> int:
    return (ora[0] + 24 if ora[0] < _FINO else ora[0]) * 60 + ora[1]


def fascia(sue: str) -> tuple[int, int]:
    """(da, a) in minuti: «stasera» dalle 18, «dopo le 21», «prima delle 20», «nel pomeriggio». (0, 1800) = tutto il giorno. Fra piu' messaggi vale l'ultimo che parla di ore o di un giorno: «e domani?», sotto a «che film danno stasera», e' tutto domani."""
    che = next((r for r in sue.split("\n") if any(x.search(r) for x in (solo_stasera._DI_STASERA, solo_stasera._ANCHE_PRIMA, _FRA_LE, _DALLE, _ENTRO_LE, _DOPO_MEZZANOTTE, _ENTRO_MEZZANOTTE, _SERA, _POMERIGGIO, _MATTINA)) or cerca_bene.capisci(r).giorni), "")
    if m := _FRA_LE.search(che):
        da, a = (int(m[x]) * 60 + int(m[y] or 0) for x, y in (("o", "m"), ("o2", "m2")))
        da, a = (da + 720, a + 720) if a < 720 and not _MATTINA.search(che) else (da, a)
        return (da, a) if da < a else (0, 30 * 60)
    sera = bool(solo_stasera._DI_STASERA.search(che) or _SERA.search(che))
    da, a = solo_stasera.DALLE * 60 if sera and not _TUTTO_IL_GIORNO.search(che) else 0, 30 * 60
    if not sera and _POMERIGGIO.search(che):
        da, a = 12 * 60, 19 * 60
    elif not sera and _MATTINA.search(che):
        da, a = _FINO * 60, 13 * 60
    if m := _DALLE.search(che):
        da = _minuti(m, sera or int(m["o"]) < 10 and not _MATTINA.search(che))   # «dopo le 8»: al cinema sono le 20
    if m := _ENTRO_LE.search(che):
        a = _minuti(m, sera or int(m["o"]) < 10)
    if _DOPO_MEZZANOTTE.search(che):   # le 0:10 sono della stessa sera: si contano come le 24:10 (_tardi)
        da = 24 * 60
    if _ENTRO_MEZZANOTTE.search(che):
        a = 24 * 60
    return (da, a) if da < a else (0, 30 * 60)


def _come_lo_vuole(sue: str, come: str) -> bool:
    """La proiezione e' nella lingua che ha chiesto. «sottotitoli ENG» non e' un film in inglese."""
    if _IN_INGLESE.search(sue):
        return bool(_INGLESE.search(_I_SOTTOTITOLI.sub(" ", come)))
    return not _IN_ORIGINALE.search(sue) or bool(_INGLESE.search(come) or _ALTRA_LINGUA.search(come) or _I_SOTTOTITOLI.search(come))


_ORIGINALE = re.compile(r"(?i)\b(?:vost?|v\. ?o\.?|vo|originale|original)\b")   # in che lingua, non lo dice


def _nella_lingua(film: Film, sue: str) -> Film:
    """Le proiezioni nella lingua che ha chiesto, se la pagina la dice. I titoli restano tutti."""
    tutte = [c for ore in film.values() for _o, c, _p in ore]
    dice = any(_INGLESE.search(c) or _ALTRA_LINGUA.search(c) or _I_SOTTOTITOLI.search(c) or re.search(r"(?i)\b[23]d\b", c) for c in tutte)
    if _IN_INGLESE.search(sue) and not any(_come_lo_vuole(sue, c) for c in tutte) and any(_ORIGINALE.search(c) for c in tutte):   # «versione originale» e basta: se quelli in inglese ci sono, sono fra questi
        return {t: [x for x in ore if _ORIGINALE.search(x[1])] for t, ore in film.items()}
    return {t: [x for x in ore if _come_lo_vuole(sue, x[1])] for t, ore in film.items()} if dice and (_IN_INGLESE.search(sue) or _IN_ORIGINALE.search(sue)) else film


def _senza_lingua(film: Film, sue: str) -> bool:
    """Li voleva in inglese, o in lingua originale, e la pagina non dice in che lingua sono: di nessuno si puo' dire che lo e' (30/12/2026)."""
    return bool(_IN_INGLESE.search(sue) or _IN_ORIGINALE.search(sue)) and not any(_INGLESE.search(c) or _ALTRA_LINGUA.search(c) or _I_SOTTOTITOLI.search(c) or re.search(r"(?i)\b[23]d\b", c) for ore in film.values() for _o, c, _p in ore)


def _voluti(film: Film, sue: str) -> Film:
    """Le proiezioni che gli interessano: nelle ore che ha detto, nella lingua che ha chiesto, e del film che ha nominato."""
    da, a = fascia(sue)
    nominati = _nominati(sue, film, nella_richiesta=True)
    fuori = {t: [x for x in ore if da <= _tardi(x[0]) <= a] for t, ore in _nella_lingua(film, sue).items() if not nominati or t in nominati}
    return {t: ore for t, ore in fuori.items() if ore}


def _li_vuole(sue: str, programma: dict) -> str:
    """"tutti" = li vuole tutti; "suoi" = gli orari dei film che ha nominato; "" = uno solo, un consiglio, o una condizione che qui non si capisce."""
    film = programma["film"]
    nominati = _nominati(sue, film, nella_richiesta=True)
    vuole = "suoi" if nominati and _GLI_ORARI.search(sue) else "tutti" if not nominati and _CHE_FILM.search(sue) else ""
    return "" if not vuole or _senza_lingua(film, sue) or _che_altro(sue, programma) else vuole


# «Solo quelli dopo le 21»: la condizione e' l'ora, e l'ora si capisce. «Solo i titoli», «solo quelli per bambini» no (UCI, Roma, 30/12/2026: a chi lo dice cosi' l'app non aggiungeva i cinema saltati dall'AI).
_SOLO_QUELLI = re.compile(r"\b(?:(?:ma |e |pero |tutti |tutte )?(?:solo|soltanto|solamente|only|just)(?: tutt[ie])? (?:(?:quell[ie]|the ones|ones|gli spettacoli|i film|le proiezioni) )?|(?:quell[ie]|the ones) )(?:(?:che|which|that) (?:cominciano|iniziano|partono|sono|ci sono|start|begin|are) )?"
                          r"(?=(?:dopo|dalle|a partire dalle|prima delle|entro le|fino alle|tra le|fra le|di stasera|di questa sera|della sera|after|from|before|until|between)\b)", _I)


def _che_altro(sue: str, programma: dict) -> list[str]:
    """Le parole della richiesta che qui non si capiscono: «per bambini», «all'Aurora» quando la pagina e' di tutta la citta'. I titoli dei film, i giorni, le ore e la citta' si capiscono."""
    t = _SOLO_QUELLI.sub(" ", sue)
    for regola in (_FRA_LE, _DALLE, _ENTRO_LE, _DOPO_MEZZANOTTE, _ENTRO_MEZZANOTTE, _UNA_DATA, lavoro_pc._INDIRIZZO):
        t = regola.sub(" ", t)
    piatto = _piatto(t)
    for da, a, _chi in reversed(_dove_sono(piatto, _forme(programma["film"], True))) if _nominati(sue, programma["film"], nella_richiesta=True) else ():
        piatto = f"{piatto[:da]} {piatto[a:]}"
    return [p for p in re.findall(r"[a-z0-9]+", piatto) if (len(p) > 1 or p.isdigit()) and p not in _SI_CAPISCE and p not in programma["parole"] and not (len(p) > 3 and cerca_bene._zona(p))]


# «Vai su thespacecinema.it e dimmi che film danno a Bologna»: il sito non si apre, e la pagina trovata al suo posto ha tutti i cinema di Bologna. A lui interessano quelli di The Space (AI vera, 30/12/2026).
_UN_SITO = re.compile(r"(?<![\w@.-])(?:https?://)?(?:www\.)?([a-z0-9][a-z0-9-]{2,40})\.(?:it|com|eu|net|cinema)\b", _I)
_DI_TUTTI = re.compile(r"cinemas?|multisala|multiplex")


def _della_catena(film: Film, sue: str) -> Film:
    """Solo i cinema della catena di cui ha detto il sito. {} = non ne ha detto nessuno, o in quella citta' non ce n'e'."""
    siti = {s for m in _UN_SITO.finditer(sue) if len(s := _DI_TUTTI.sub("", m[1].lower().replace("-", ""))) > 2}

    def sua(come: str) -> bool:
        parole = [w for w in re.findall(r"[a-z0-9]+", _piatto(_del_cinema(come)[0])) if not _DI_TUTTI.fullmatch(w)] if come.startswith("@") else []
        return any("".join(parole[:n]) in siti for n in range(1, len(parole) + 1))
    suoi = {t: [x for x in ore if sua(x[1])] for t, ore in film.items()} if siti else {}
    return suoi if any(suoi.values()) else {}


def _solo_quel_cinema(programma: dict, sue: str) -> dict:
    """La pagina ha tutti i cinema della citta', e lui ne ha detto uno («all'Odeon»), o il sito di una catena: solo quelli. {} = quello che ha detto li' non c'e', e la lista degli altri non gli serve."""
    if not programma["piu_cinema"]:
        return programma
    altro, film = [p for p in _che_altro(sue, programma) if len(p) > 2], _della_catena(programma["film"], sue)
    if altro:
        film = {t: [x for x in ore if set(altro) & set(re.findall(r"[a-z0-9]+", _piatto(x[1])))] for t, ore in programma["film"].items()}
    elif not film:
        return programma
    return {**programma, "film": film, "piu_cinema": di_piu_cinema(film), "altri": frozenset(x[0] for ore in programma["film"].values() for x in ore)} if any(film.values()) else {}


# ------------------------------------------------------------------ i titoli, come li scrive chi risponde

def _piatto(testo: str) -> str:
    """Senza accenti e in minuscolo, lungo uguale: i posti restano gli stessi."""
    return "".join((unicodedata.normalize("NFKD", c)[:1] or c).lower()[:1] or c for c in testo)


_PEZZO_DI_NIENTE = re.compile(r"^(?:parte|part|capitolo|chapter|episodio|volume|vol|live|la serie|il film|the movie|evento|anteprima|extended|director)\b")


# «IT», «X», «Up», «300», «Domani», «Info» sono anche dei film, e in mezzo a una risposta parole qualunque: «18:30 (IT)», «300 posti», «e domani». Li' sono il film solo in testa a una riga, in grassetto o fra virgolette (30/12/2026).
_A_INIZIO_RIGA = "(?m:^|" + "|".join(rf"(?<=^{p})" for p in (r"[-*•·–|] ", r" {2}[-*•·–] ", r" {3}[-*•·–] ", r" {4}[-*•·–] ", r"\d[.)] ", r"\d\d[.)] ", "## ", "### ")) + r"|(?<=\*\*)|(?<=__)|(?<=[«\"“]))"
_E_POI = r"(?m:(?=[*_»\"”]{0,3}\s?(?:$|[-:–—(|,]|(?:alle |ore )?\d{1,2}[:.]\d\d)))"


def _qualunque(parole: tuple[str, ...]) -> bool:
    return len("".join(parole)) <= 2 or all(p.isdigit() or p in _SI_CAPISCE or p in ("info", "extra", "trailer", "scheda", "dettagli", "more") for p in parole)


def _forme(titoli, di_lui: bool = False) -> list[tuple[re.Pattern, frozenset[str]]]:
    """Com'e' scritto un titolo in una risposta: intero, senza il sottotitolo («Avengers»), con un altro segno in mezzo («Jumanji: Open World»). Le forme lunghe prima; una che vale per due titoli li dice tutti e due. di_lui: in quello che ha scritto l'utente."""
    conta: dict[tuple[str, ...], set[str]] = {}
    for t in list(titoli)[:80]:
        for n, p in enumerate((t, *re.split(r"\s[-–—|]\s|:\s|\s\(|\)", t))):
            parole = tuple(re.findall(r"[a-z0-9]+", _piatto(p)))
            while len(parole) > 2 and parole[-1] in ("c", "a"):   # «Lucio C.A.»: contenuto alternativo
                parole = parole[:-1]
            if not parole or n and (len("".join(parole)) < 4 or _PEZZO_DI_NIENTE.match(" ".join(parole))):
                continue
            conta.setdefault(parole, set()).add(t)
            if len(parole) >= 5 and len("".join(parole[:3])) >= 8:   # «BTS World Tour» per «BTS World Tour ‘ARIRANG’ In Jakarta»
                conta.setdefault(parole[:3], set()).add(t)
    prima, poi = ("(?<![a-z0-9.@/-])", r"(?![a-z0-9]|[.@/-][a-z0-9])") if di_lui else (_A_INIZIO_RIGA, _E_POI)   # «ucicinemas.it» non e' «It»
    return [(re.compile((prima if (strano := _qualunque(parole)) else "(?<![a-z0-9])") + r"[^a-z0-9\n]{0,4}".join(map(re.escape, parole)) + (poi if strano else "(?![a-z0-9])")), frozenset(chi)) for parole, chi in sorted(conta.items(), key=lambda x: -len(" ".join(x[0])))]


def _dove_sono(piatto: str, forme) -> list[tuple[int, int, frozenset[str]]]:
    """Dove si parla di quale film: (da, a, i titoli)."""
    fuori: list[tuple[int, int, frozenset[str]]] = []
    for forma, chi in forme:
        for m in forma.finditer(piatto):
            if not any(m.start() < a and da < m.end() for da, a, _c in fuori):
                fuori.append((m.start(), m.end(), chi))
    return sorted(fuori, key=lambda x: x[:2])


def _nominati(testo: str, film, nella_richiesta: bool = False) -> set[str]:
    """I film di cui si parla. Nella richiesta un titolo fatto di parole di tutti i giorni («Domani») non conta: «che film danno domani»."""
    piatto = _piatto(testo or "")
    return set().union(*(chi for da, a, chi in _dove_sono(piatto, _forme(film, nella_richiesta)) if not nella_richiesta or set(re.findall(r"[a-z0-9]+", piatto[da:a])) - _SI_CAPISCE), set())


# ------------------------------------------------------------------ la risposta: ogni orario sotto al suo film

_DOPO_MEZZOGIORNO = re.compile(r"(?i)\s?p\.?m\b")
_SOLDI = re.compile(r"(?<![\d.,])(\d{1,3}[.,]\d\d)\s?(?:€|euro?\b)|€\s?(\d{1,3}[.,]\d\d)(?!\d)")
_A_PARTIRE = re.compile(r"(?i)\b(?:da|from|ab|desde|dès|à partir de|a partire da|a partir de)\s?$")
_NON_UNO_SPETTACOLO = re.compile(r"(?i)\b(?:verso|circa|intorno|attorno|finisc\w*|finir\w*|termin\w*|chiud\w*|apr(?:e|ono|ira)|apertura|chiusura|aggiornat\w*|vero inizio|pubblicit\w*|trailer|biglietteria|around|ends?|closes?|opens?|until)\b[^.;:\n]{0,24}$")   # «il film vero comincia verso le 21:45», «la biglietteria apre alle 15:30»
# «Dopo le 18:30 non c'e' niente per bambini (Hexe e' alle 16:00)»: 18:30 e' un limite, non l'ora di un film. L'app lo dava al film dopo, e al posto di una risposta giusta metteva l'elenco di tutta Roma (AI vera, 31/12/2026)
_UN_LIMITE = re.compile(r"(?:\b(?:dopo|oltre) le|\bprima delle|\bentro le|\bfino alle|\b(?:after|before|until|nach|vor|après|avant)|\b(?:después de|antes de|depois d|antes d)(?:e )?l?as)\s[*_]{0,3}$", _I)
_UNA_VOCE = re.compile(r"^\s*(?:[-*•·–]\s|\d{1,2}[.)]\s|\||#{1,6}\s|\*\*|__)")
_NON_E_UN_NOME = re.compile(
    r"\b(?:(?:sala|screen) ?\w{0,3}|[23]d|imax|4dx|xl|isense|screenx|luxe|dolby|atmos|infinity vision|ita|it|italian\w|en|eng|inglese|hindi|vos?t?|vo|versione|lingua|original\w|sottotitol\w+|sub|or[ae]|orari\w?|spettacol\w|proiezion\w|alle|dalle|prim\w|second\w|terz\w|ultim\w|di|del|della|e|ed|o|anche|poi|con|coi|"
    r"in|a|da|il|la|lo|le|i|gli|stasera|sera|serale|serali|pomeriggio|oggi|domani|prezz\w|bigliett\w|costa\w*|intero|euro|standard|normale|times?|showtimes?|at|and|the|dub\w*|sub\w*|english|original|version|screen|tonight|cinemas?|uci|the space|multisala)\b", _I)
_UN_ALTRO = re.compile(r"\b(?:altr[oi]|other) (?:titol|film|spettacol|movie)", _I)
SCONOSCIUTO = frozenset(("?",))


def _segni(risposta: str, film: Film) -> list[tuple[int, list[tuple[int, str, object]]]]:
    """Riga per riga, in fila: ("t", titoli), ("o", l'ora), ("p", il prezzo). I riquadri di codice e i pulsanti no."""
    dove, fuori, a, dentro = _dove_sono(_piatto(risposta), _forme(film)), [], 0, False
    for n, riga in enumerate(risposta.split("\n")):
        da, a = a, a + len(riga) + 1
        if riga.lstrip().startswith("```"):
            dentro = not dentro
            continue
        if dentro:
            continue
        qui: list[tuple[int, str, object]] = [(x - da, "t", chi) for x, _y, chi in dove if da <= x < a]
        for m in _ORA.finditer(riga):
            prima = max((y - da for x, y, _chi in dove if da <= x and y - da <= m.start()), default=0)   # «Jumanji - Open World: 21:00»: «Open» e' nel titolo, e non dice quando apre
            if _NON_UNO_SPETTACOLO.search(riga[max(prima, m.start() - 60):m.start()]) or _UN_LIMITE.search(riga[max(prima, m.start() - 24):m.start()]):
                continue
            o, minuti = _in_ore(m[0])
            qui.append((m.start(), "o", (o + 12 if o < 12 and _DOPO_MEZZOGIORNO.match(riga, m.end()) else o, minuti)))
        qui += [(m.start(), "p", ("da " if _A_PARTIRE.search(riga[:m.start()]) else "") + (m[1] or m[2]).replace(".", ",")) for m in _SOLDI.finditer(riga)]
        fuori.append((n, sorted(qui, key=lambda x: x[0])))
    return fuori


def _nome(riga: str) -> str:
    """Il nome in testa a una riga, tolte le parole che non sono un nome: «- Sala 3, in inglese:» -> ""."""
    return " ".join(_NON_E_UN_NOME.sub(" ", re.sub(r"[^\w\s]", " ", _piatto(riga))).split())


def _di_uno_solo(programmi: list[dict]) -> list[frozenset[str]]:
    """Le parole che dicono di quale cinema si parla, una serie per ogni programma letto: «bicocca», «lissone». Quelle di tutti («milano», «uci») no."""
    if len(programmi) < 2:
        return []
    tutte, titoli = [w for p in programmi for w in p["parole"]], set(re.findall(r"[a-z0-9]+", _piatto(" ".join(t for p in programmi for t in p["film"]))))
    return [frozenset(w for w in p["parole"] - titoli if len(w) > 2 and tutte.count(w) == 1 and w not in _SI_CAPISCE) for p in programmi]


def _uno_per_uno(programmi: list[dict]) -> list[dict]:
    """La pagina con tutti i cinema della citta' vale una pagina per ognuno: «Odeon: 21:15», e quell'ora e' dell'Europa (30/12/2026)."""
    fuori = []
    for p in programmi:
        nomi = list(dict.fromkeys(_del_cinema(c)[0] for ore in p["film"].values() for _o, c, _x in ore)) if p["piu_cinema"] else []
        fuori += [{**p, "piu_cinema": False, "nome": " ".join(re.findall(r"[a-z0-9]+", _piatto(n.partition(",")[0]))), "film": {t: [x for x in ore if _del_cinema(x[1])[0] == n] for t, ore in p["film"].items()},
                   "parole": p["parole"] | frozenset(w for w in re.findall(r"[a-z0-9]{3,}", _piatto(n.partition(",")[0])) if w not in cerca_bene.cielo._POSTI), "sale": frozenset(re.findall(r"[a-z0-9]{2,}", _piatto(n)))} for n in nomi] or [p]   # «The Space Cinema, Bologna»: il paese non dice quale
    return fuori


def coppie(risposta: str, film: Film, parole=frozenset(), cinema=(), nomi=()) -> list[tuple[int, frozenset[str] | None, Ora, tuple[str, ...], int | None]]:
    """(la riga, i titoli, l'ora, i prezzi detti, di quale cinema) per ogni orario della risposta. SCONOSCIUTO = sta sotto a un nome che nella pagina non c'e'; None = non si capisce di che film parla, o di che cinema.
    parole: quelle della pagina che non sono titoli. «Bicocca: 12:10» sotto a un film e' il cinema, non un altro film. cinema: _di_uno_solo(). nomi: come si chiama ognuno, per intero («cinema roma»: una parola sola che dica quale non c'e')."""
    righe, fuori, attuale, qui = risposta.split("\n"), [], None, None
    ore_di = lambda chi: {o for t in chi for o, _c, _p in film.get(t, ())}  # noqa: E731

    def chi_e(testo: str, con_le_ore: bool, voce: bool):
        nome = _nome(testo)
        if voce and _UN_ALTRO.search(_piatto(testo)):
            return SCONOSCIUTO
        if not (suo := set(re.findall(r"[a-z]{3,}", nome))):
            return attuale
        if suo <= set(parole):
            return attuale if con_le_ore else None
        return SCONOSCIUTO if voce and len(nome.split()) <= 9 else None   # in mezzo a una frase non si sa: «lo spettacolo piu' tardi e' alle 23:05»

    def di_dove(riga: str) -> int | None:
        dette, piatta = set(re.findall(r"[a-z0-9]{3,}", _piatto(riga))), f" {' '.join(re.findall(r'[a-z0-9]+', _piatto(riga)))} "
        quali = [i for i, n in enumerate(nomi) if " " in n and f" {n} " in piatta]
        quali = [i for i in quali if not any(nomi[i] != nomi[j] and nomi[i] in nomi[j] for j in quali)] or [i for i, sue in enumerate(cinema) if sue & dette]
        return quali[0] if len(quali) == 1 else -1 if quali else None
    for n, segni in _segni(risposta, film):
        riga = righe[n]
        ore, titoli = [(p, v) for p, che, v in segni if che == "o"], [(p, v) for p, che, v in segni if che == "t"]
        dove = di_dove(riga) if cinema else None
        if ore:
            if titoli:   # «Dune: 21:40» e «21:40 – Dune»: dei due modi di leggerla vale quello che torna meglio con la pagina
                modi = ([next((c for p, c in reversed(titoli) if p < o), titoli[0][1]) for o, _v in ore], [next((c for p, c in titoli if p > o), titoli[-1][1]) for o, _v in ore])
                chi = min(modi, key=lambda m: sum(v not in ore_di(c) for (_p, v), c in zip(ore, m)))
            else:
                chi = [chi_e(riga[:ore[0][0]], True, bool(_UNA_VOCE.match(riga)))] * len(ore)
            prezzi, quale = tuple(v for _p, che, v in segni if che == "p"), qui if dove is None else None if dove < 0 else dove
            fuori += [(n, c, v, prezzi, quale) for (_p, v), c in zip(ore, chi)]
        elif dove is not None:   # «**Bicocca**»: da qui in giu' si parla di quel cinema
            qui = None if dove < 0 else dove
        elif cinema and not titoli and re.match(r"\s{0,3}(?:#{1,6}\s|\*\*|__)", riga) and _nome(riga):   # «**Roma**», e quale dei due sia non si sa: di certo non quello di prima (la Bologna di MYmovies, 30/12/2026)
            qui = None
        if titoli:
            attuale = titoli[-1][1]
        elif not ore and _UNA_VOCE.match(riga):
            attuale = chi_e(riga, False, True)   # «- **Un altro film**», e sotto i suoi orari
    return fuori


def _soldi(x: str) -> int:
    intero, _, cent = str(x or "").replace(".", ",").partition(",")
    return int(intero) * 100 + int((cent + "00")[:2]) if intero.isdigit() else -1


def _prezzo_giusto(detti, veri: set[str]) -> bool:
    """Fra i prezzi della riga c'e' quello di questa proiezione. «Da 7,90 €» va bene anche per quella che costa di piu'."""
    return any(_soldi(d[3:]) <= max(map(_soldi, veri)) if d.startswith("da ") else _soldi(d) in {_soldi(v) for v in veri} for d in detti)


def _insieme(film: list[Film]) -> Film:
    """I programmi di piu' cinema, uno sopra all'altro."""
    fuori: Film = {}
    for uno in film:
        for t, ore in uno.items():
            qui = fuori.setdefault(t, [])
            qui += [x for x in ore if x not in qui]
    return fuori


def sbagliate(risposta: str, programmi: list[dict], sue: str = "") -> list[tuple[str, Ora, str]]:
    """(il film come l'ha chiamato, l'ora, di chi e' davvero) per gli orari messi sotto al film sbagliato; coi prezzi sbagliati, al posto del film c'e' il prezzo giusto. Se di una riga si sa il cinema, vale quello che c'e' li'."""
    programmi = _uno_per_uno(programmi)
    ognuno = [_nella_lingua(p["film"], sue) for p in programmi]
    film, parole = _insieme(ognuno), frozenset().union(*(p["parole"] | p.get("sale", frozenset()) for p in programmi))
    tutte, fuori = coppie(risposta, film, parole, _di_uno_solo(programmi), [p.get("nome", "") for p in programmi]), []
    in_elenco = len({t for _n, c, *_x in tutte if c and c != SCONOSCIUTO for t in c}) >= 2
    altri = frozenset().union(*(p.get("altri") or () for p in programmi))   # le ore degli altri cinema della stessa pagina (_solo_quel_cinema)
    for _n, chi, ora, detti, quale in tutte:
        qui = film if quale is None else ognuno[quale]
        di_chi = [t for t, ore in qui.items() if any(o == ora for o, _c, _p in ore)]
        if chi is None or not di_chi and ora not in altri and (quale is None or not any(o == ora for ore in film.values() for o, _c, _p in ore)):
            continue
        if chi == SCONOSCIUTO:
            if in_elenco and di_chi:
                fuori.append(("?", ora, di_chi[0]))
            continue
        nome = min(chi, key=len)
        if not any(t in di_chi for t in chi):
            fuori.append((nome, ora, di_chi[0] if di_chi else "di un altro cinema"))
        elif detti and (veri := {p for t in chi for o, _c, p in qui.get(t, ()) if o == ora and p}) and not _prezzo_giusto(detti, veri):
            fuori.append((nome, ora, f"{min(veri, key=_soldi)} €"))
    return list(dict.fromkeys(fuori))


def mancanti(risposta: str, voluti: Film, come: str, parole=frozenset()) -> tuple[list[str], dict[str, list[Ora]]]:
    """(i film che voleva e che nella risposta non ci sono, le ore che mancano a quelli che ci sono). Una risposta senza nessun orario puo' dire solo i titoli."""
    detti: dict[str, set[Ora]] = {}
    for _n, chi, ora, *_x in coppie(risposta, voluti, parole):
        for t in chi or ():
            detti.setdefault(t, set()).add(ora)
    nominati = _nominati(re.sub(r"```.*?```", " ", risposta, flags=re.S), voluti)
    senza = [t for t in voluti if t not in nominati] if come == "tutti" else []
    if not any(t in voluti for t in detti):
        return senza, {}
    ore = {t: sorted({o for o, _c, _p in ore} - detti.get(t, set()), key=_tardi) for t, ore in voluti.items() if t in nominati}
    return senza, {t: oo for t, oo in ore.items() if oo}


# ------------------------------------------------------------------ in che sala

# «I primi due sono in sala XL - Infinity Vision, il terzo in IMAX», e in quel cinema i tre film in inglese erano tutti in 2D (UCI Bicocca, 30/12/2026, con un'AI vera).
_UNA_SALA = re.compile(r"\b(?:(imax)|(xx?l)|(i-?sense)|([34]dx?)|(screenx)|(dolby|atmos)|(infinity)(?= vision| -|\W|$)|(luxe)|(hfr)|(70 ?mm))\b", _I)
_IN_QUELLA_SALA = re.compile(r"\b(?:in|sal[ae]|format[oi]|version[ei]|proiettat\w|proiezion\w|schermo|screens?|halls?|formats?|with|con|auf|im|en|dans|em)\b[^.;\n]{0,24}$", _I)
_DI_UN_ALTRA_COSA = re.compile(r"\b(?:non|nessun\w*|senza|solo|soltanto|solamente|tranne|invece|not|no|none|only|without|except|kein\w*|nur|pas|seulement|sauf|sin|ningun\w*|sem|apenas|italian\w*|doppiat\w*|dubbed|doblad\w*|menu|pop ?corn|bibit\w*|taglia)\b", _I)


def _sale(testo: str) -> set[str]:
    """I formati speciali nominati: «XL - INFINITY VISION» -> {"xl", "infinity"}. «2D» non e' speciale."""
    return {re.sub(r"\W", "", m[0]).lower().replace("atmos", "dolby") for m in _UNA_SALA.finditer(testo or "")}


# «Vale anche per altre sale UCI di Milano.», sotto agli orari di una sola: ogni cinema ha i suoi (30/12/2026, con un'AI vera).
_GLI_ALTRI = (r"\b(?:altr[ie]|tutt[ie]|qualsiasi|qualunque|ogni|other|all|every|ander\w+|alle[nr]?|autres?|tou(?:s|tes)|otr[oa]s|tod[oa]s|outr[oa]s)\b[^.;:!?\n]{0,30}\b(?:cinemas?|sale|sed[ie]|multisala|multiplex|uci|the space|cinelandia|theat(?:er|re)s?|"
              r"locations?|venues?|kinos?|cines?|salles|salas)\b")
_LO_STESSO = r"\b(?:val(?:e|gono|id[oaie]|ables?|en)|stess[oiae]|identic\w|ugual[ei]|same|identical|appl(?:y|ies)|gelten|gilt|gleich\w*|dasselbe|memes?|mism[oa]s?|mesm[oa]s?|igual(?:es)?|iguais)\b"
_VALE_ANCHE = re.compile(rf"{_LO_STESSO}[^.;:!?\n]{{0,80}}{_GLI_ALTRI}|{_GLI_ALTRI}[^.;:!?\n]{{0,60}}{_LO_STESSO}", _I)
_DI_QUALCOS_ALTRO = re.compile(r"\b(?:non|not?|nicht|kein\w*|pas|tesser[ae]|cards?|carta|scont\w+|bigliett\w+|tickets?|abbonament\w+|promo\w*|offert\w+|coupon|voucher|buon[io]|gift|menu|convenzion\w+|prezz\w+|tariff\w+|cost\w+|prices?|preis\w*|prix|precios?|precos?|"
                               r"regol\w+|policy|parcheggi\w*|indirizz\w+|potrebb\w+|forse|probabil\w+|may|might|probably)\b", _I)


def _senza_gli_altri(stato: dict, risposta: str) -> str:
    """Toglie «vale anche per gli altri cinema» se quei cinema non li ha letti nessuno. Una tessera o uno sconto valgono dove vogliono; se lo dice la pagina, resta."""
    if not _VALE_ANCHE.search(_liscio(risposta)) or any(p["piu_cinema"] for p in stato["programmi"].values()) or any(_di_altri(stato)):
        return risposta
    from . import orari_letti   # qui: si appoggia a questo
    falsa = lambda f: not f.rstrip().endswith("?") and bool(_VALE_ANCHE.search(nuda := _liscio(f))) and not _DI_QUALCOS_ALTRO.search(nuda) and not _ORA.search(f)  # noqa: E731
    return risposta if any(_VALE_ANCHE.search(_liscio(t[:200_000])) for t in orari_letti._testi(stato)) else _senza_le_frasi(risposta, falsa)


def _senza_le_frasi(risposta: str, falsa: Callable[[str], bool]) -> str:
    """Senza le frasi false, fuori dall'elenco e dai riquadri. Una riga che resta vuota se ne va."""
    fuori, dentro = [], False
    for riga in risposta.split("\n"):
        dentro ^= riga.lstrip().startswith("```")
        if not dentro and not riga.lstrip().startswith("```") and not _UNA_VOCE.match(riga):
            pezzi = re.split(r"(?<=[.!?…])(?=\s)", riga)
            tieni = [f for f in pezzi if not falsa(f)]
            if len(tieni) < len(pezzi) and not (riga := " ".join("".join(tieni).split())):
                continue
        fuori.append(riga)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(fuori)).strip() if fuori != risposta.split("\n") else risposta


def _senza_sale_finte(stato: dict, risposta: str) -> str:
    """Toglie le frasi che mettono i film in una sala dove non sono. Solo se la pagina dice com'e' ogni proiezione, e nessuna di quelle che voleva e' cosi': le righe con gli orari le guarda _sale_storte()."""
    if not _UNA_SALA.search(risposta):
        return risposta
    sue = _sue(stato)
    buoni = _buoni(stato, sue)[0]
    film = _insieme([_voluti(p["film"], sue) for p in _di_quali(risposta, buoni)]) if buoni else {}
    detti = _nominati(risposta, film)
    film = {t: ore for t, ore in film.items() if t in detti}
    come = [c for ore in film.values() for _o, c, _p in ore]
    if not come or any(not re.search(r"\b2d\b", c, _I) and not _sale(c) or c.startswith("@") for c in come):   # la pagina non lo dice, o non per tutte
        return risposta
    return _senza_le_frasi(risposta, lambda f: bool(_UNA_SALA.search(f)) and _in_una_sala_finta(f, film))


def _in_una_sala_finta(frase: str, film: Film) -> bool:
    if _ORA.search(frase) or frase.rstrip().endswith("?") or _DI_UN_ALTRA_COSA.search(_liscio(frase)):
        return False
    nuda = _liscio(frase)
    dette = {s for m in _UNA_SALA.finditer(nuda) if _IN_QUELLA_SALA.search(nuda[:m.start()]) for s in _sale(m[0])}
    nominati = _nominati(frase, film)
    ognuno = {t: {s for _o, c, _p in film[t] for s in _sale(c)} for t in nominati or film}
    if len(nominati) > 1 and len(dette) == 1 and not re.search(r"\b(?:2d|normal\w+|standard|classic\w+|mentre|while)\b", nuda):   # «Avengers e Dune sono in XL»: tutti e due
        return any(not dette <= sue for sue in ognuno.values())
    return bool(dette - set().union(*ognuno.values()))


def _sale_storte(risposta: str, programmi: list[dict], sue: str) -> bool:
    """«21:20 (IMAX)», e quella proiezione e' in XL: l'elenco lo riscrive l'app."""
    if not _UNA_SALA.search(risposta):
        return False
    ognuno, righe = [p["film"] for p in programmi], risposta.split("\n")
    film, parole = _insieme(ognuno), frozenset().union(*(p["parole"] for p in programmi))
    for n, chi, ora, _detti, quale in coppie(risposta, film, parole, _di_uno_solo(programmi)):
        if not chi or chi == SCONOSCIUTO:
            continue
        come = [c for t in chi for o, c, _p in (film if quale is None else ognuno[quale]).get(t, ()) if o == ora]
        for m in _ORA.finditer(righe[n]):
            accanto = re.match(r"\s?\(([^()\n]{2,60})\)", righe[n][m.end():])
            if accanto and come and all(c and not c.startswith("@") for c in come) and _in_ore(m[0]) == ora and _sale(accanto[1]) - {s for c in come for s in _sale(c)}:
                return True
    return False


# ------------------------------------------------------------------ come si scrive

_PAROLE = {
    "": ("in inglese", "in hindi", "in lingua originale", "coi sottotitoli", "coi sottotitoli in inglese", "in 3D", "Ecco che cosa c'è in programma"),
    "en": ("in English", "in Hindi", "in the original language", "with subtitles", "with English subtitles", "in 3D", "Here's what's on"),
    "de": ("auf Englisch", "auf Hindi", "im Original", "mit Untertiteln", "mit englischen Untertiteln", "in 3D", "Das läuft"),
    "fr": ("en anglais", "en hindi", "en version originale", "avec sous-titres", "avec sous-titres anglais", "en 3D", "Voici le programme"),
    "es": ("en inglés", "en hindi", "en versión original", "con subtítulos", "con subtítulos en inglés", "en 3D", "Esto es lo que hay en cartelera"),
    "pt": ("em inglês", "em hindi", "em versão original", "com legendas", "com legendas em inglês", "em 3D", "Eis o que está em cartaz"),
}


def _come(come: str, lingua: str = "") -> str:
    """«2D ENG sottotitoli ITA» -> «in inglese, coi sottotitoli»; «XL - INFINITY VISION» resta; «2D» da solo non dice niente."""
    if come.startswith("@"):   # il nome di un cinema (dei_cinema)
        nome, vo = _del_cinema(come)
        return f"{_bello(nome)}{f' ({_come(vo, lingua)})' if vo else ''}"
    inglese, hindi, originale, sotto, sotto_inglese, tre, _ecco = _PAROLE.get(lingua) or _PAROLE["en"]
    fuori, coda = [], []
    if m := _I_SOTTOTITOLI.search(come):
        coda.append(sotto_inglese if re.match(r"(?i)en|ing", m[1] or m[2] or "") else sotto)
        come = _I_SOTTOTITOLI.sub(" ", come)
    for regola, detto in ((_INGLESE, inglese), (re.compile(r"(?i)\bhi\b"), hindi), (_ALTRA_LINGUA, originale), (re.compile(r"(?i)\b3d\b"), tre)):
        if regola.search(come):
            fuori.append(detto)
            come = regola.sub(" ", come)
    resto = " ".join(re.sub(r"(?i)\b(?:2d|ita?|italiano|in|versione|lingua)\b", " ", come).split()).strip(" -–,")
    return ", ".join([*([resto] if resto else []), *fuori, *coda])


def una_riga(titolo: str, ore: list[Uno], lingua: str = "") -> str:
    """«**Il faro** – 18:40, 22:20 (7,90 €); XL: 21:20 (9,90 €)»: quelle normali per prime."""
    insieme: dict[tuple[str, str], list[Ora]] = {}
    for o, come, costa in ore:
        qui = insieme.setdefault((_come(come, lingua), costa), [])
        if o not in qui:
            qui.append(o)
    pezzi = [f"{c + ': ' if c else ''}{', '.join(map(scritta, sorted(oo, key=_tardi)))}{f' ({p} €)' if p else ''}" for (c, p), oo in sorted(insieme.items(), key=lambda x: bool(x[0][0]))]
    return f"**{titolo.strip()}** – {'; '.join(pezzi)}"


def elenco(voluti: Film, lingua: str = "") -> str:
    return "\n".join(f"- {una_riga(t, ore, lingua)}" for t, ore in voluti.items())


def _data(chi) -> str:
    return f"{chi[0]} {giorno_giusto.MESI[chi[1] - 1]}" if chi and chi[1] else ""


# ------------------------------------------------------------------ quello che legge l'AI

_BLOCCO = "IL PROGRAMMA DI QUESTA PAGINA, gia' messo insieme dall'app"


def _quando(sue: str) -> str:
    da, a = fascia(sue)
    if da == 24 * 60:
        return ", dopo mezzanotte"
    ora = lambda m: scritta((m // 60 % 24, m % 60))  # noqa: E731
    alle = "a mezzanotte" if a == 24 * 60 else f"alle {ora(a)}"
    return f", dalle {ora(da)} in poi" if da and a >= 30 * 60 else f", dalle {ora(da)} {alle}" if da else f", fino {alle}" if a < 30 * 60 else ""


def blocco(programma: dict, sue: str, giorno) -> str:
    """Le righe da mettere davanti a quello che ha letto l'AI. "" = qui non c'e' niente da mettere insieme."""
    film, suo = programma["film"], programma["giorno"]
    if sum(map(bool, film.values())) < 2 and sum(map(len, film.values())) < 3:
        return ""
    voluti, data, quando = _voluti(film, sue), _data(suo), _quando(sue)
    testa = f"{_BLOCCO}{f' ({data})' if data else ''}: ogni film coi suoi orari, com'e' la proiezione e quanto costa. Usa questo: titoli e orari non accoppiarli tu."
    if suo and suo != (giorno.day, giorno.month):
        testa += f" ATTENZIONE: la pagina adesso mostra il {data}, e l'utente vuole il {_data((giorno.day, giorno.month))}: premi quel giorno nella pagina, e rileggi."
    if _senza_lingua(film, sue):
        testa += " ATTENZIONE: la pagina non dice in che lingua sono, e l'utente voleva saperlo. Diglielo, e non dire che sono in inglese o in lingua originale."
    elif _IN_INGLESE.search(sue) and voluti and not any(_come_lo_vuole(sue, c) for ore in film.values() for _o, c, _p in ore) and any(_ORIGINALE.search(c) for ore in voluti.values() for _o, c, _p in ore):
        testa += " La pagina dice «versione originale», e non in che lingua: dillo anche all'utente."
    if not voluti:
        return f"{testa} Di quello che ha chiesto (in quelle ore, o in quella lingua) qui non c'e' niente: dillo, e di' che cosa c'e' invece.\n{elenco({t: ore for t, ore in film.items() if ore})}\n"
    fuori = [t for t, ore in film.items() if ore and t not in voluti]
    return (f"{testa} Quello che vuole l'utente{quando}:\n{elenco(voluti)}\n" + (f"(Ci sono anche, ma non come vuole lui: {', '.join(fuori[:20])}.)\n" if fuori else "")
            + (f"L'utente li vuole tutti: nella risposta vanno tutti e {len(voluti)}, ognuno coi suoi orari.\n" if len(voluti) > 1 and _li_vuole(sue, programma) == "tutti" else ""))


def _titolo(testo: str) -> tuple[str, str]:
    """(il titolo della pagina, l'indirizzo) dalla prima riga: «Mano 1: «UCI Cinemas | UCI Cinemas Bicocca | Milano» (https://…):»."""
    m = re.search(r"«(?P<t>.{1,240}?)»\s\((?P<u>https?://[^\s)]+)\)", testo[:900], re.S)
    return (" ".join(m["t"].split()), m["u"]) if m else ("", "")


_SOLO_DEL_SITO = re.compile(r"(?i)\b(?:programmazione|orari|biglietti|prenota|film in sala|fast food|mymovies|cinemap|comingsoon|home)\b")


def _il_cinema(titolo: str) -> str:
    """«UCI Cinemas | UCI Cinemas Bicocca | Milano» -> «UCI Cinemas Bicocca, Milano»; «Cinema Cinelandia Como | Cinema, fast food» -> «Cinema Cinelandia Como»; «UCI Cinemas | UCI Luxe Maximo | Roma» -> «UCI Luxe Maximo, Roma»."""
    nudo = lambda p: set(re.findall(r"[a-z0-9]+", _piatto(p))) - {"cinema", "cinemas"}  # noqa: E731
    pezzi = [q for p in re.split(r"\s?[|·]\s?", titolo) if (q := p.partition(":")[0].strip()) and not _SOLO_DEL_SITO.search(q)]
    pezzi = [p for p in dict.fromkeys(pezzi) if not any(p != q and (p.lower() in q.lower() or nudo(p) < nudo(q)) for q in pezzi)]
    return ", ".join(pezzi) if pezzi and len(", ".join(pezzi)) <= 80 else ""


def _nome_del_cinema(testo: str, url: str) -> str:
    """Letta dal server la pagina non dice il suo titolo: e' la riga che somiglia di piu' all'indirizzo («/cinema/uci-cinemas-bicocca-milano»)."""
    sue = set(re.findall(r"[a-z0-9]{3,}", _piatto(url.partition("://")[2].partition("/")[2])))
    quanto_ = lambda r: len(sue & set(re.findall(r"[a-z0-9]{3,}", _piatto(r))))  # noqa: E731
    migliore = max((r.strip() for r in testo.split("\n")[:80] if 3 < len(r.strip()) <= 90), key=quanto_, default="")
    return migliore if quanto_(migliore) >= 2 else ""


def _senza_le_ore(righe: list[str]) -> list[str]:
    """Il resto della pagina: orari, prezzi e formati stanno gia' nel programma messo insieme."""
    nuda = lambda r: pagina_del_dato._ETICHETTA.sub("", r.strip(" ·…"))  # noqa: E731
    return [r for r in righe if not (n := nuda(r)) or not (pagina_del_dato._SOLO_IL_DATO.match(n) and (_ORA.search(n) or "€" in n) or pagina_del_dato._COM_E.match(n) or pagina_del_dato._COSTA.match(n))]


def _corte(righe: list[str]) -> dict[str, bool]:
    """Ogni riga corta della pagina, e se sotto ha degli orari: li' in mezzo ci sono i titoli, anche quelli che l'app non ha capito."""
    fuori, sotto = {}, 99
    for r in reversed(righe[:3000]):
        if len(r) <= 90 and (nuda := " ".join(re.findall(r"[a-z0-9]+", _piatto(r)))):
            fuori[nuda] = fuori.get(nuda, False) or sotto < 16
        sotto = 0 if _ORA.search(r) else sotto + 1
    return fuori


def _sotto_ai_giorni(righe: list[str]) -> bool:
    """«SABATO 26», e sotto le ore di quel giorno. La fila dei giorni da premere («gio 31 dic») no."""
    return any(pagina_del_dato._di_che_giorno(r) and any(_ORA.search(x) for x in righe[i + 1:i + 3]) for i, r in enumerate(righe[:3000]))


def _dentro(uno: Film, altro: Film) -> bool:
    """Tutto quello che c'e' in uno c'e' anche nell'altro."""
    return all((t, o) in {(t2, o2) for t2, ore2 in altro.items() for o2, _c, _p in ore2} for t, ore in uno.items() for o, _c, _p in ore)


_LETTA = re.compile(r"\s*(?:PC\w*: )?Mano \d{1,2}: «(?!.{0,900}, dove si parla di «)", re.S)
_NON_ANDATA = re.compile(r"\s*(?:PC\w*: )?(?:Errore|NON [A-Z]|FERMATO|PAUSA|SENZA EFFETTO|L'utente)")
QUANTO = 60_000   # il programma di un multisala e' lungo il triplo di quello che di solito si legge dal server


def quanto(stato: dict) -> dict:
    """Quanta pagina leggere (webpage.leggi_pagina), quando chiede dei film: con 12.000 lettere degli ultimi non si sapeva niente."""
    return {"massimo": QUANTO} if solo_stasera._SPETTACOLI.search(_sue(stato)) else {}


def _non_danno_niente(stato: dict, esito: str) -> bool:
    """Su comingsoon.it un cinema con la programmazione sospesa: li' stasera non danno niente, e la pagina lo dice. Va segnato: senza, l'elenco degli altri cinema restava da scrivere all'AI (due su cinque a Pescara, 31/12/2026)."""
    titolo, url = _titolo(esito)
    if not _SU_COMINGSOON.search(f"({url})") or not _CHIUSO_LI.search(esito[:20_000]):
        return False
    oggi, dove, tutti = cerca_bene.oggi_da_lui(), re.sub(r"[?#].*", "", url), stato.setdefault("programmi", {})
    if not any(u == dove for u, _n in tutti):
        tutti[(dove, len(tutti))] = {"film": {}, "giorno": (oggi.day, oggi.month), "titolo": _IL_CINEMA_LI.sub(r"\1", titolo), "parole": frozenset(), "piu_cinema": False, "righe": {}}
    return True


async def con_la_pagina(stato: dict, nome: str, argomenti: dict, esito, leggi_tutto: Callable[[object], Awaitable[str]] | None = None):
    """Quello che ha dato lo strumento, col programma gia' messo insieme davanti. leggi_tutto(mano): la pagina intera, dal PC."""
    dal_server = nome == "leggi_pagina_web"
    corto = lambda t: t[:webpage.MAX_CHARS] if dal_server and isinstance(t, str) else t  # noqa: E731
    if isinstance(esito, str) and _LETTA.match(esito) and _non_danno_niente(stato, esito):
        return corto(esito)
    if not isinstance(esito, str) or not dal_server and nome not in DOVE and "Browser di Jack, mano " not in esito[:900] or _NON_ANDATA.match(esito) or _BLOCCO in esito or (quante := len(_ORA.findall(esito[:200_000]))) < (1 if _LETTA.match(esito) else 2):
        return corto(esito)
    sue, (titolo, url) = _sue(stato), _titolo(esito)
    url = url or str(argomenti.get("url") or "")
    if not (solo_stasera._SPETTACOLI.search(sue) or pagina_del_dato._UN_PROGRAMMA.search(f"{titolo} {url}")) or cerca_bene._MOTORI.match(re.sub(r"(?i)^https?://", "", url)):
        return corto(esito)
    intera = esito
    if not dal_server and leggi_tutto and (not _LETTA.match(esito) or "\n… (parte " in esito or argomenti.get("parte")):   # l'elenco dei pulsanti, un pezzo solo, le righe intorno a una parola: li' i titoli e le ore non sono in fila
        intera = await leggi_tutto(argomenti.get("mano")) or esito
    dove, sparsi = re.sub(r"[?#].*", "", url), stato.get("orari_sparsi") or []
    if not any(u == dove for u, _n in stato.get("programmi") or ()):   # fino a prova contraria: dopo una pagina che qui non si sa leggere, non si dice che mancano dei film
        stato["film_non_capito"], stato["orari_sparsi"] = len(_ORA.findall(intera)) >= 4 if quante > 1 else stato.get("film_non_capito"), [*sparsi[-3:], intera[:QUANTO]]
    if not dal_server and not _LETTA.match(intera):
        return esito
    voluti = che_giorni(sue)
    mostra, a_giorni = giorno_mostrato(intera), _sotto_ai_giorni(_righe(intera))
    giorno = voluti[0] if voluti else cerca_bene.oggi_da_lui()
    if len(voluti) > 1 and a_giorni:   # «nel fine settimana», e la pagina ha sotto a ogni film i suoi giorni: qui se ne saprebbe mettere insieme uno solo
        return corto(esito)
    film = leggi(intera, giorno)
    tutte = [x for ore in film.values() for x in ore]
    if not tutte or len(tutte) == 1 and quante == 1 and not tutte[0][1] and not tutte[0][2]:   # un'ora sola in tutta la pagina: e' una proiezione se c'e' anche com'e' o quanto costa. «Info e prenotazioni: dalle 17:00» no
        return corto(esito)
    stato["film_non_capito"], stato["orari_sparsi"] = False, sparsi
    titolo = _IL_CINEMA_LI.sub(r"\1", titolo or _titolo(intera)[0] or (_nome_del_cinema(intera, url) if dal_server else ""))
    via = "\n".join(r for r in intera.split("\n")[:120] if re.search(r"(?i)^\W*(?:via|viale|piazza|corso|largo|strada|centro commerciale)\b", r))
    oggi = cerca_bene.oggi_da_lui()
    suo = mostra[:2] if mostra else (giorno.day, giorno.month) if a_giorni else (oggi.day, oggi.month) if _MYMOVIES.search(intera) or _SU_COMINGSOON.search(f"({url})") else None   # li' c'e' solo «OGGI AL CINEMA», e gli altri giorni stanno dietro a «vedi tutte le date»
    tutti = stato.setdefault("programmi", {})
    qui = next((p for (u, _n), p in tutti.items() if u == dove and p["giorno"] == suo and (_dentro(film, p["film"]) or _dentro(p["film"], film))), None)   # la stessa pagina, con un filtro in piu' o in meno. Lo stesso indirizzo con altri orari e' un altro cinema («?cinema=12»)
    if qui is None:
        qui = tutti[(dove, len(tutti))] = {"film": {}, "giorno": suo, "titolo": titolo, "parole": frozenset(), "piu_cinema": di_piu_cinema(dei_cinema(intera)), "righe": {}}
    qui["film"] = _insieme([qui["film"], film])
    qui["parole"] = qui["parole"] | frozenset(re.findall(r"[a-z0-9]{2,}", _piatto(f"{titolo} {url} {via}")))
    qui["righe"] = {r: sopra or qui["righe"].get(r, False) for r, sopra in {**qui["righe"], **_corte(_righe(intera))}.items()}
    if (altro_giorno := suo and suo != (giorno.day, giorno.month)) and dei_cinema(intera):
        esito = f"(ATTENZIONE: qui ci sono solo gli orari del {_data(suo)}, e l'utente vuole il {_data((giorno.day, giorno.month))}. Non darli come se fossero di quel giorno: cercali sul sito del cinema.)\n{esito}"
    if dal_server and _MYMOVIES.search(esito) and (corte := cerca_bene.film_in_sala(esito)):   # gli orari li' arrivano dopo dodicimila caratteri di menu e di recensioni
        testa = esito.partition("\n")[0] + "\n" if altro_giorno else ""
        return corto(f"{testa}{_BLOCCO} ({_data(suo)}): ogni film, e dopo i due punti ogni cinema coi suoi orari. Usa questo, e a ogni cinema dai solo i suoi.\n{corte[:9000]}\n\n" + "\n".join(_senza_le_ore(esito[len(testa):].split("\n"))))
    if dei_cinema(esito) or not (davanti := blocco({**qui, "film": film}, sue, giorno)):
        return corto(esito)   # i cinema di una citta': li' titolo e orari stanno gia' sulla stessa riga (cerca_bene.film_in_sala)
    if giorno != cerca_bene.oggi_da_lui() and not suo:
        davanti += f"(La pagina non dice di che giorno sono: prima di dare questi orari controlla che siano del {_data((giorno.day, giorno.month))}.)\n"
    testa, _, corpo = esito.partition("\n")
    if dal_server:
        testa, corpo = "", esito
    return corto(f"{testa}\n{davanti}\n".lstrip("\n") + "\n".join(_senza_le_ore(corpo.split("\n")) if nome in ("pc_browser_leggi", "leggi_pagina_web") else [corpo]))


def letto(stato: dict) -> str:
    """Tutto quello che c'era nei programmi, ore e prezzi: l'app l'ha letto anche quando all'AI ha fatto vedere solo la sera (orari_letti.py, prezzi_letti.py)."""
    return "\n".join(elenco({t: ore for t, ore in p["film"].items() if ore}) for p in (stato.get("programmi") or {}).values())


# ------------------------------------------------------------------ prima di rispondere

_GIORNI = "luned marted mercoled gioved venerd sabato domenica".split()
_UN_GIORNO = re.compile(rf"\b(?:(?P<nome>{'|'.join(_GIORNI)})i?|(?P<n>\d{{1,2}}) (?P<mese>{'|'.join(giorno_giusto.MESI)})|(?P<dopo>domani|dopodomani|tomorrow))\b")


def _un_altro_giorno(testo: str, giorno) -> bool:
    """Ci si parla di un giorno che non e' quello: «domani: 21:15», «sabato 2 gennaio»."""
    oggi = cerca_bene.oggi_da_lui()
    for m in _UN_GIORNO.finditer(_liscio(testo)):
        if m["nome"] and _GIORNI.index(m["nome"]) != giorno.weekday() or m["n"] and (int(m["n"]), giorno_giusto.MESI.index(m["mese"]) + 1) != (giorno.day, giorno.month):
            return True
        if m["dopo"] and (giorno - oggi).days != (2 if m["dopo"] == "dopodomani" else 1):
            return True
    return False


def _senza_titoli(testo: str, film: Film) -> str:
    """«**Domani** – 21:00» e' il film, non il giorno dopo."""
    for da, a, _chi in reversed(_dove_sono(_piatto(testo), _forme(film))):
        testo = testo[:da] + " " * (a - da) + testo[a:]
    return testo


def che_giorni(sue: str) -> list:
    """I giorni che vuole: quelli del messaggio di adesso, se no quelli di prima. [] = non l'ha detto."""
    return list(cerca_bene.capisci(sue.split("\n")[0]).giorni or cerca_bene.capisci(sue).giorni or [])


def _buoni(stato: dict, sue: str) -> tuple[list[dict], object]:
    """(i programmi letti che sono del giorno che vuole lui, quel giorno). ([], None) = vuole piu' giorni."""
    giorni, oggi = che_giorni(sue), cerca_bene.oggi_da_lui()
    if len(giorni) > 1:
        return [], None
    giorno = giorni[0] if giorni else oggi
    return [p for p in (stato.get("programmi") or {}).values() if (p["giorno"] == (giorno.day, giorno.month) if p["giorno"] else giorno == oggi)], giorno


def _di_quali(risposta: str, programmi: list[dict]) -> list[dict]:
    """I cinema di cui parla la risposta, fra quelli letti: «Bicocca», «Lissone». Se non si capisce, tutti."""
    dette = set(re.findall(r"[a-z0-9]{3,}", _piatto(risposta)))
    return [p for p, sue in zip(programmi, _di_uno_solo(programmi)) if sue & dette] or programmi


def _sono_film(risposta: str, film: Film, parole, altri=frozenset()) -> list[int]:
    """Le righe della risposta che parlano dei film della pagina. Quelle di altro («Trattoria Da Verdolini: aperta fino alle 23») no. altri: ore di un altro cinema, o di nessuno, messe sotto a questi film."""
    ore_qui, tutte = {o for ore in film.values() for o, _c, _p in ore} | set(altri), coppie(risposta, film, parole)
    sue = {n for n, segni in _segni(risposta, film) if any(che == "t" for _p, che, _v in segni)} | {n for n, chi, o, *_x in tutte if chi and chi != SCONOSCIUTO and o in ore_qui}
    nessuno, righe = sorted({n for n, chi, o, *_x in tutte if chi == SCONOSCIUTO and o in ore_qui}), risposta.split("\n")
    for n in nessuno:   # «- **Un altro film**», e le sue ore nelle righe sotto
        su = next((k for k in range(n - 1, max(-1, n - 6), -1) if k in sue or righe[k].strip() and not _UNA_VOCE.match(righe[k])), -1)
        sue |= {n} if su in sue or n + 1 in sue else set()
    return sorted(sue | {n for n in nessuno if n + 1 in sue})


def _senza_un_film(risposta: str, film: Film, parole) -> list[tuple[int, str, list[Ora]]]:
    """(la riga, il nome, i suoi orari) delle voci che non parlano di nessun film della pagina: «- **Il ritorno di Verdolini** – 20:45»."""
    fuori, righe, aperta = [], risposta.split("\n"), False
    for n, segni in _segni(risposta, film):
        ore = [(p, v) for p, che, v in segni if che == "o"]
        testa = righe[n][:ore[0][0]] if ore else righe[n]
        if any(che == "t" for _p, che, _v in segni):
            aperta = False
        elif _UNA_VOCE.match(righe[n]) and set(re.findall(r"[a-z]{3,}", _nome(testa))) - set(parole):
            m = re.search(r"\*\*(.{1,120}?)\*\*|[«“\"]([^«»“”\"]{1,120})[»”\"]", testa)
            fuori.append((n, " ".join(re.findall(r"[a-z0-9]+", _piatto((m[1] or m[2]) if m else re.split(r"\s[-–—(|]", re.sub(r"^\W+", "", testa))[0]))), [v for _p, v in ore]))
            aperta = True
        elif aperta:
            fuori[-1][2].extend(v for _p, v in ore)
    return fuori


def _letto_male(voci: list[tuple[int, str, list[Ora]]], programmi: list[dict], ore_qui: set[Ora]) -> bool:
    """Per l'app non e' un film, e nella pagina quel nome sta proprio sopra a degli orari: il titolo l'ha letto male l'app, e l'elenco dell'AI non si tocca (30/12/2026)."""
    sopra = {r for p in programmi for r, vicina in (p.get("righe") or {}).items() if vicina}
    return any(nome and set(ore) & ore_qui and (nome in sopra or " " in nome and any(r.startswith(f"{nome} ") for r in sopra)) for _n, nome, ore in voci)


def _mai_sentiti(stato: dict, risposta: str, voci: list[tuple[int, str, list[Ora]]], programmi: list[dict], quando) -> list[Ora]:
    """Gli orari dei film che non stanno scritti da nessuna parte, ne' loro ne' le loro ore, in mezzo a un elenco di film veri: «Il ritorno di Verdolini – 20:45, 22:45» (30/12/2026). La cena, il treno e quello che ha detto l'utente non si toccano."""
    from . import orari_letti   # qui: si appoggia a questo
    voci = [(n, nome, ore) for n, nome, ore in voci if ore and not solo_stasera._COMINCIA_DA_ALTRO.match(nome) and not _UN_ALTRO.search(nome) and not _un_altro_giorno(risposta.split("\n")[n], quando)]
    if not voci or stato.get("film_non_capito") or orari_letti._LI_FA_JACK.search(sue := _sue(stato)) or solo_stasera._VUOLE_ANCHE.search(sue):
        return []
    letti = [_piatto(t[:200_000]) for t in (*orari_letti._testi(stato), *(t for tt in _di_altri(stato) for t in tt), estranei.intera(stato), *(str(t or "") for _chi, t in stato.get("detti_prima") or ()))]
    voci = [(nome, ore) for _n, nome, ore in voci if not any(_detto_altrove("?", o, letti, []) for o in ore)]
    testi = [set(re.findall(r"[a-z0-9]+", t)) for t in letti] if voci else []
    testi += [{w for r in p.get("righe") or () for w in r.split()} for p in programmi] if voci else []
    return [o for nome, ore in voci if (parole := {w for w in nome.split() if len(w) > 3 and w not in _SI_CAPISCE}) and not any(parole <= t for t in testi) for o in ore]


def _di_altri(stato: dict) -> tuple[list[str], list[str]]:
    """Le altre cose lette che hanno degli orari: (le pagine di film che qui non si sanno mettere insieme, i risultati delle ricerche)."""
    nomi = {c.get("id"): (c.get("function") or {}).get("name") for m in stato.get("messages") or () if isinstance(m, dict) for c in m.get("tool_calls") or ()}
    cercate = [per_intero.di(m["content"]) for m in stato.get("messages") or () if isinstance(m, dict) and m.get("role") == "tool" and isinstance(m.get("content"), str) and str(nomi.get(m.get("tool_call_id"))).startswith("ricerca")]
    return tuple([_piatto(t[:QUANTO]) for t in testi if _ORA.search(t)] for testi in (stato.get("orari_sparsi") or (), cercate[-6:]))


def _detto_altrove(nome: str, ora: Ora, sparsi: list[str], cercate: list[str]) -> bool:
    """«Dune alle 22:00» non sta nel programma che si e' letto, ma nella pagina di quel cinema, aperta dopo la lista della citta', c'e' (30/12/2026): non e' sbagliato. In una ricerca l'ora deve stare vicino al titolo."""
    quando = re.compile(rf"(?<!\d)0?{ora[0]}[:.h]{ora[1]:02d}(?!\d)" + (rf"|(?<!\d)0?{ora[0] - 12}[:.]{ora[1]:02d}\s?p\.?m" if 12 < ora[0] < 24 else ""))
    if any(quando.search(t) for t in sparsi):
        return True
    forme = _forme([nome], True) if nome != "?" and cercate else []
    return any(quando.search(t, max(0, da - 160), a + 900) for t in cercate for da, a, _chi in _dove_sono(t, forme)[:60])


_CONTA_I_FILM = re.compile(r"\b(?:\d{1,2}|un|uno|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|one|two|three|four|five|six|seven|eight|nine|ten) (?:\w+ )?(?:film|spettacol\w|proiezion\w|titol\w|movies?|shows?|screenings?)\b|\b(?:solo|soltanto|solamente|unic\w|only|nur|seulement|s[oó])\b", _I)
_NON_SERVE_PIU = re.compile(r"\b(?:altr[ie]|tutti gli|gli|suoi|other|the) (?:film|orari|titoli|spettacoli|movies|times|showtimes)\b|\b(?:altr[ie]|other) (?:cinemas?|sale|sedi|multisala)\b|\bla sua pagina\b|"
                            r"\borari (?:precis|esatt|complet|dettagliat)\w+\b|\b(?:ogni|la|le|quest[ae]) pagin[ae]\b[^.\n]{0,20}\b(?:mostr|riport|contien|contengon|elenc|indic)\w*", _I)


# Le risposte da premere in fondo: «- Avengers alle 22:20» li' dentro sembrava una riga dell'elenco, e ne restava solo «- No, va bene così» (30/12/2026, con un'AI vera).
_I_PULSANTI = re.compile(r"[ \t]*```[ \t]{0,3}(?:scelta|scelte|opzioni|suggeriment[io])\b", _I)


def _pulsanti_giusti(stato: dict, blocco: str) -> str:
    """Un pulsante con l'ora di un altro film si toglie; se ne resta uno solo, non c'e' piu' niente da scegliere."""
    sue = _sue(stato)
    if not (buoni := _buoni(stato, sue)[0]):
        return blocco
    voci = [r for r in blocco.split("\n") if _UNA_VOCE.match(r)]
    storti = [r for r in voci if sbagliate(r.replace("`", ""), buoni, sue)]
    if not storti:
        return blocco
    return "\n".join(r for r in blocco.split("\n") if r not in storti) if len(voci) - len(storti) >= 2 else re.sub(r"(?s)^.*?```.*?(?:```|\Z)", "", blocco, count=1)


def _tutti_insieme(programmi: list[dict]) -> dict:
    """I programmi di piu' cinema come se fosse uno solo: per capire la richiesta, un film che danno solo in uno vale per tutti."""
    return {"film": _insieme([p["film"] for p in programmi]), "parole": frozenset().union(*(p["parole"] for p in programmi))}


def _in_ognuno(programmi: list[dict], sue: str) -> list[Film]:
    """Quello che voleva, cinema per cinema. Se ha nominato un film, chi non lo da' non ha niente: non tutti gli altri suoi film."""
    suoi = _nominati(sue, _insieme([p["film"] for p in programmi]), nella_richiesta=True)
    return [{t: ore for t, ore in _voluti(p["film"], sue).items() if not suoi or t in suoi} for p in programmi]


def _mai_lette(stato: dict, risposta: str, programmi: list[dict], sue: str) -> list[tuple[str, Ora, str]]:
    """Gli orari messi sotto ai film di questi cinema e che non stanno scritti da nessuna parte: «21:45» per «21:30», o quelli di oggi quando voleva domani. [] = nel dubbio: c'e' una condizione che qui non si capisce."""
    from . import orari_letti   # qui: si appoggia a questo
    if _che_altro(sue, insieme := _tutti_insieme(programmi)):
        return []
    film, parole = insieme["film"], insieme["parole"]
    qui, mai = {o for ore in film.values() for o, _c, _p in ore}, orari_letti.mai_lette(stato, risposta)
    return list(dict.fromkeys((min(chi, key=len), ora, "di nessuno") for _n, chi, ora, *_x in coppie(risposta, film, parole, _di_uno_solo(programmi)) if chi and chi != SCONOSCIUTO and ora not in qui and ora[0] % 24 * 60 + ora[1] in mai))


def _cinema_saltati(risposta: str, programmi: list[dict], sue: str) -> bool:
    """Li voleva tutti, i cinema della sua citta' li ha letti tutti l'app, e nella risposta ne manca uno che quella sera ha dei film."""
    con = [w for w, suoi in zip(_di_uno_solo(programmi), _in_ognuno(programmi, sue)) if w and suoi]
    if any(w & set(re.findall(r"[a-z0-9]{3,}", _piatto(sue))) for w in con):   # «all'UCI Roma Est»: degli altri non gli importa
        return False
    dette = set(re.findall(r"[a-z0-9]{3,}", _piatto(risposta)))
    return len(con) > 1 and any(not w & dette for w in con) and bool(_li_vuole(sue, _tutti_insieme(programmi)))


def _film_saltati(risposta: str, programmi: list[dict], sue: str, giorno) -> bool:
    """I cinema ci sono, ma sotto a uno mancano dei film: alla Bicocca quella sera erano otto, e nella risposta ne restavano quattro (30/12/2026, con un'AI vera). Un film che oggi e' gia' cominciato puo' averlo lasciato fuori apposta."""
    if _li_vuole(sue, _tutti_insieme(programmi)) != "tutti":
        return False
    programmi = _uno_per_uno(programmi)
    insieme, adesso, sotto = _tutti_insieme(programmi), cerca_bene.ADESSO.get() or datetime.datetime.now(), {}
    da = adesso.hour * 60 + adesso.minute if giorno == adesso.date() else 0
    for _n, chi, _ora, _detti, quale in coppie(risposta, insieme["film"], insieme["parole"], _di_uno_solo(programmi), [p.get("nome", "") for p in programmi]):
        if quale is not None and chi and chi != SCONOSCIUTO:
            sotto.setdefault(quale, set()).update(chi)
    return any(t not in sotto[n] and any(_tardi(o) >= da for o, _c, _p in ore) for n, suoi in enumerate(_in_ognuno(programmi, sue)) if n in sotto for t, ore in suoi.items())


# Quello che l'AI aveva scritto dei cinema al posto dell'elenco: «- **UCI Lissone** – 5 film, orari simili.». Sotto all'elenco vero non serve piu'.
_QUANTI_NE_DANNO = re.compile(r"\b(?:film|orari\w?|spettacol\w+|proiezion\w+|titol\w+|programma\w*|movies?|shows?|showtimes?|screenings?)\b", _I)


def _gia_detto_del_cinema(riga: str, cinema: list[frozenset[str]]) -> bool:
    """Una voce che di un cinema dice solo quanti film da', o il nome e basta. L'indirizzo, il parcheggio e le offerte restano."""
    piatta = _piatto(riga)
    if not _UNA_VOCE.match(riga) or not any(w & set(re.findall(r"[a-z0-9]{3,}", piatta)) for w in cinema):
        return False
    return bool(_QUANTI_NE_DANNO.search(piatta)) or not set(re.findall(r"[a-z]{4,}", _nome(riga))) - frozenset().union(*cinema) - _SI_CAPISCE - cerca_bene.cielo._POSTI


# «I film in inglese di stasera: …», e la pagina non dice in che lingua sono: la risposta deve dirlo. Le stesse parole sono in note_tradotte.py.
NON_DICE_LA_LINGUA = "Attenzione: il sito non dice in che lingua sono queste proiezioni. Prima di andare chiedilo al cinema."
_PARLA_DI_LINGUA = re.compile(r"\b(?:lingu[ae]|inglese|original[ei]|v\. ?o\.?|vost?|sottotitol\w+|english|languages?|subtitle\w*)\b", _I)
_NON_SI_SA = re.compile(r"\b(?:non|nessun\w*|senza|not|no|\w{2,6}n't)\b[^.\n]{0,60}?\b(?:dic\w+|dett\w|specific\w*|indic\w*|scritt\w|riport\w*|chiar\w|precis\w*|mostr\w*|segnal\w*|informazion\w*|say|specif\w*|mention\w*|show|state|written|clear|information)\b", _I)
_NESSUNO_IN = re.compile(r"\b(?:nessun\w*|non (?:ci sono|c'e|danno|fanno|ne danno|ho trovato|trovo|risultan?o?)|no|none|not)\b[^.\n]{0,60}\b(?:inglese|original[ei]|sottotitol\w+|english|subtitle\w*)\b", _I)   # «nessun film in inglese», e la pagina non lo dice: nemmeno questo si sa


def _dice_la_lingua(stato: dict, risposta):
    """Mette l'avviso, se serve. Non quando la lingua l'ha letta da un'altra parte (la pagina «Film in lingua originale», una ricerca), o quando la risposta lo dice gia'."""
    if not isinstance(risposta, str) or not stato.get("programmi") or stato.get("vocale") or stato.get("concluso") or stato.get("schermo_fermato") or len(risposta) > 30_000:
        return risposta
    from . import basta_cosi, come_lo_voleva, orari_letti   # qui: si appoggiano a questo
    sue = _sue(stato)
    buoni, _giorno = _buoni(stato, sue)
    if not buoni or not _senza_lingua(insieme := _insieme([p["film"] for p in buoni]), sue) or basta_cosi.vuole_un_testo(stato):
        return risposta
    piatta = _liscio(nuda := re.sub(r"```.*?```", " ", risposta, flags=re.S))
    if any(_NON_SI_SA.search(f) and _PARLA_DI_LINGUA.search(f) for f in re.split(r"(?<=[.!?;])\s", piatta)) or not _NESSUNO_IN.search(piatta) and not _nominati(nuda, insieme):
        return risposta
    if any(_PARLA_DI_LINGUA.search(t[:200_000]) for t in orari_letti._testi(stato)):
        return risposta
    return come_lo_voleva.sopra_la_domanda(risposta, NON_DICE_LA_LINGUA)


def _testa(buoni: list[dict], sue: str, giorno, lingua: str) -> str:
    """«Ecco che cosa c'e' in programma stasera (30 dicembre):»."""
    posto = ", ".join(p for p in (_il_cinema(buoni[0]["titolo"]) if len(buoni) == 1 else "", _data((giorno.day, giorno.month)) if not lingua else "") if p)
    quando = "" if lingua else _quando(sue).replace(",", "") if not solo_stasera._DI_STASERA.search(sue) else " stasera" if fascia(sue) == (solo_stasera.DALLE * 60, 30 * 60) else f" stasera{_quando(sue)}"
    return f"{(_PAROLE.get(lingua) or _PAROLE['en'])[-1]}{quando}{f' ({posto})' if posto else ''}:"


def _uno_sotto_l_altro(scelti: list[tuple[dict, Film]], lingua: str) -> str:
    return "\n\n".join(f"**{_il_cinema(p['titolo']) or p['titolo'][:60]}**\n{elenco(v, lingua)}" for p, v in scelti if v)


_NIENTE_LI = {"": "Niente di quello che cerchi, invece, da {}.", "en": "Nothing like that at {}.", "de": "Nichts davon läuft im {}.", "fr": "Rien de tel au {}.", "es": "En {} no hay nada así.", "pt": "No {} não há nada assim."}
# «Che film danno stasera a Bari?», l'ultimo dell'anno: al Galleria i film c'erano, ma tutti prima delle 18, e «niente di quello che cerchi» faceva pensare ad altro (31/12/2026).
_STASERA_LI = {"": "Stasera niente, invece, da {}: gli spettacoli di oggi sono prima.", "en": "Nothing tonight at {}: today's shows are earlier.", "de": "Heute Abend läuft nichts im {}: Die Vorstellungen von heute sind früher.",
               "fr": "Rien ce soir au {} : les séances d'aujourd'hui sont plus tôt.", "es": "En {} no hay nada esta noche: las sesiones de hoy son antes.", "pt": "No {} não há nada esta noite: as sessões de hoje são mais cedo."}


def _solo_prima(film: Film, sue: str) -> bool:
    """Vuole quelli di stasera, e li' oggi l'ultimo comincia prima."""
    ore = [_tardi(o) for quando in film.values() for o, *_x in quando]
    return bool(ore) and bool(solo_stasera._DI_STASERA.search(sue)) and max(ore) < solo_stasera.DALLE * 60 <= fascia(sue)[0]


def _una_sola(stato: dict, fatte) -> bool:
    """Nella sua citta' ce n'e' una, l'ha aperta l'app, ed e' la pagina davanti: «Cinema Cinelandia Como», dall'elenco delle citta' di cinelandia.it. Con un'AI piccola la risposta giusta tornava indietro, e la seconda diceva «hai gia' visto tutti i film» (31/12/2026).
    La pagina di una citta' su un sito che parla di tutti i cinema («Programmazione Como - Trovacinema») no: li' dentro possono essercene tanti."""
    from . import in_che_citta, mai_cercato, nella_sua_citta   # qui: si appoggiano a mezzo programma
    dove, letti = re.sub(r"[?#].*", "", str((stato.get("dove_pc") or {}).get(stato.get("elenco_davanti")) or "")), stato.get("programmi") or {}
    if stato.get("ognuno_letti") or not dove or {u for u, _n in letti} != {dove}:
        return False
    if "lette" in fatte:   # l'elenco era di cinema, e della sua citta' c'era solo lei
        return True
    casa, (detto, prima) = nella_sua_citta._dove(stato)[0], mai_cercato._richieste(stato)
    posti = in_che_citta._posti(detto) or in_che_citta._posti(prima)
    pezzi = [q for p in letti.values() for q in re.split(r"\s?[|·]\s?|\s[-–—]\s", str(p["titolo"]))]
    return "citta" in fatte and len(casa) > 3 and any(casa in re.sub(r"[^a-z0-9]+", "", _piatto(q)) and in_che_citta._posti(q) & posti for q in pezzi)


def gia_dato(stato: dict, film: list[Film]) -> bool:
    """Lo stesso elenco gliel'ha dato Jack un messaggio fa. Col «sì» a «vuoi un altro giorno o un altro cinema?» vuole altro, e quale glielo chiede l'AI: non lo stesso elenco da capo (31/12/2026)."""
    from . import estranei   # qui: si appoggia a mezzo programma
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or ()) if chi != "user"), "")
    if not ultima or not estranei._un_seguito(estranei._richiesta(stato)):
        return False
    detto, ore = _piatto(ultima), {_in_ore(m[0]) for m in _ORA.finditer(ultima)}
    return all(_piatto(t) in detto and {o for o, *_x in quando} <= ore for f in film for t, quando in f.items())


def gia_pronta(stato: dict, una: bool | None = None, certa: bool = False) -> str:
    """I cinema della sua citta' li ha aperti tutti l'app (nella_sua_citta.py), e di ognuno ha capito il programma: l'elenco lo scrive lei, subito, e all'AI non si chiede piu' niente. "" = resta all'AI: voleva un consiglio, un confronto, altro oltre ai film, o di uno il programma non s'e' capito.
    Con un'AI piccola, su ucicinemas.it (30/12/2026): una volta «i dati li hai gia'», senza dirne nessuno; una volta otto letture sbagliate e due minuti d'attesa. E i dati c'erano gia' tutti."""
    fatte = stato.get("della_citta") or ()
    quante = next((x[1] for x in fatte if isinstance(x, tuple) and x[0] == "quante"), 0)
    if any(stato.get(k) for k in ("film_non_capito", "vocale", "concluso", "schermo_fermato", "richiesta_intera")) or not (una := quante < 2 and _una_sola(stato, fatte) if una is None else una) and (quante < 2 or "lette" not in fatte):
        return ""
    from . import basta_cosi, note_tradotte   # qui: si appoggiano a mezzo programma
    sue = _sue(stato)
    buoni, giorno = _buoni(stato, sue)
    if not (len(buoni) == 1 if una else len(buoni) == len(stato.get("programmi") or ()) == quante == stato.get("ognuno_letti")) or any(p["piu_cinema"] or not _il_cinema(p["titolo"]) for p in buoni) or _li_vuole(sue, _tutti_insieme(buoni)) not in ("tutti", "suoi") or basta_cosi.vuole_un_testo(stato):
        return ""
    scelti = list(zip(buoni, _in_ognuno(buoni, sue)))
    if not any(v for _p, v in scelti) or gia_dato(stato, [v for _p, v in scelti]):   # di quello che ha chiesto non c'e' niente da nessuna parte: che cosa dirgli lo decide l'AI
        return ""
    lingua = note_tradotte.di_chi_legge(next((str(t) for chi, t in reversed(stato.get("detti_prima") or ()) if chi != "user"), ""), sue)
    if una and not certa and not blocco(buoni[0], sue, giorno):   # un film solo, con un'ora o due: il titolo potrebbe averlo letto male, e guarda l'AI
        return ""
    if una:   # il nome del cinema sta gia' nella prima riga
        return f"{_testa(buoni, sue, giorno, lingua)}\n\n{elenco(scelti[0][1], lingua)}"
    from . import film_in_chat   # qui: importa lui questo
    insieme = lambda nomi: ", ".join(nomi) if lingua or len(nomi) < 2 else f"{', '.join(nomi[:-1])} e {nomi[-1]}"  # noqa: E731
    di_chi = lambda come: [f"**{_il_cinema(p['titolo'])}**" for p, v in scelti if not v and (bool(p["film"]), _solo_prima(p["film"], sue)) == come]  # noqa: E731
    prima, vuoti, senza_orari = di_chi((True, True)), di_chi((True, False)), di_chi((False, False))   # di chi li' oggi non ha nessun film non si sa: su un altro sito puo' averli
    return "\n\n".join([_testa(buoni, sue, giorno, lingua), _uno_sotto_l_altro(scelti, lingua), *(frase.format(insieme(nomi)) for frase, nomi in ((_STASERA_LI.get(lingua) or _STASERA_LI["en"], prima), (_NIENTE_LI.get(lingua) or _NIENTE_LI["en"], vuoti), ((film_in_chat._FRASI.get(lingua) or film_in_chat._FRASI["en"])[1], senza_orari)) if nomi)])


def aggiusta(stato: dict, risposta, alla_fine: bool = False):
    """La risposta coi film e gli orari giusti, tutti: se ne ha messi sotto al film sbagliato, o ne ha saltati, l'elenco lo riscrive l'app. Quello che c'era prima e dopo l'elenco resta, e i pulsanti in fondo sono un'altra cosa.
    alla_fine: si sta per rispondere, e a rileggere l'AI non ci torna piu'."""
    if isinstance(risposta, str) and stato.get("programmi") and len(risposta) < 30_000 and not (stato.get("vocale") or stato.get("concluso") or stato.get("schermo_fermato")):
        risposta = _senza_gli_altri(stato, _senza_sale_finte(stato, risposta))
        if alla_fine:
            risposta = _dice_la_lingua(stato, risposta)
    if not isinstance(risposta, str) or not stato.get("programmi") or not (m := _I_PULSANTI.search(risposta)):
        return _aggiusta(stato, risposta, alla_fine=alla_fine)
    detto, blocco = risposta[:m.start()], risposta[m.start():]
    nuovo, giusti = _aggiusta(stato, detto, True, alla_fine), _pulsanti_giusti(stato, blocco)
    return risposta if nuovo == detto and giusti == blocco else f"{nuovo.rstrip()}\n\n{giusti.strip()}".strip()


def _aggiusta(stato: dict, risposta, coi_pulsanti: bool = False, alla_fine: bool = False):
    if not isinstance(risposta, str) or not 0 < len(risposta.strip()) < 30_000 or stato.get("vocale") or not stato.get("programmi") or stato.get("concluso") or stato.get("schermo_fermato"):
        return risposta
    from . import basta_cosi, cerco_ancora, note_tradotte   # qui: si appoggiano a mezzo programma
    sue = _sue(stato)
    buoni, giorno = _buoni(stato, sue)
    buoni = [q for p in buoni if (q := _solo_quel_cinema(p, sue))]
    if not buoni or basta_cosi.vuole_un_testo(stato):
        return risposta
    tutti, parole = _insieme([p["film"] for p in buoni]), frozenset().union(*(p["parole"] | p.get("sale", frozenset()) for p in _uno_per_uno(buoni)))   # coi nomi dei cinema della pagina: «- **Aurora**: 18:20» non e' un film
    ore_qui, voci = {o for ore in tutti.values() for o, _c, _p in ore}, _senza_un_film(risposta, tutti, parole)
    if _letto_male(voci, buoni, ore_qui):
        return risposta
    in_elenco = len({t for _n, chi, *_x in coppie(risposta, tutti, parole) if chi and chi != SCONOSCIUTO for t in chi}) >= 2
    inventati = _mai_sentiti(stato, risposta, voci, buoni, giorno) if voci and in_elenco else []
    altri = frozenset(inventati).union(*(p.get("altri") or () for p in buoni))   # «- 18:00» e «- 21:15» sotto ad Avengers, ed erano di un altro cinema della stessa pagina (30/12/2026): sono righe da rifare anche quelle
    dove, uno = _sono_film(risposta, tutti, parole, altri), buoni[0] if len(buoni) == 1 and not buoni[0]["piu_cinema"] else None
    righe, vuole = risposta.split("\n"), _li_vuole(sue, uno) if uno and not stato.get("film_non_capito") else ""   # l'ultima pagina aperta qui non si sa leggere, e puo' avere altri film
    if not dove and vuole == "tutti" and _voluti(uno["film"], sue) and not risposta.rstrip().endswith("?") and "```" not in risposta and not coi_pulsanti and not any(_in_ore(m[0]) in ore_qui for m in _ORA.finditer(risposta)):   # li voleva tutti, e la risposta non ne dice nessuno: «non ho trovato film in inglese». Con le stesse ore sotto a un altro nome, il titolo l'ha letto male l'app
        dove, righe = [0], [""]
    if not dove or _un_altro_giorno(_senza_titoli("\n".join(righe[max(0, dove[0] - 1):dove[-1] + 1]), tutti), giorno) or any(r.lstrip().startswith("```") for r in righe[dove[0]:dove[-1]]):
        return risposta
    sparsi, cercate = _di_altri(stato)
    storte = [x for x in sbagliate(risposta, buoni, sue) if not _detto_altrove(x[0], x[1], sparsi, cercate)] + [("?", o, "di nessuno") for o in inventati] or not sparsi and not cercate and _sale_storte(risposta, buoni, sue)
    del_giro = "lette" in (stato.get("della_citta") or ()) and not stato.get("film_non_capito")   # i cinema della sua citta' li ha aperti tutti l'app (nella_sua_citta.py)
    storte = storte or (alla_fine or del_giro) and _mai_lette(stato, risposta, buoni, sue)
    if isinstance(storte, list) and any(chi != "?" for chi, *_x in storte):   # (True = la sala sbagliata, 30/12/2026: qui la chat cadeva) e quelle con un'ora che non sta da nessuna parte: «- 23:55», ultima dell'elenco
        dove = _sono_film(risposta, tutti, parole, altri | {x[1] for x in storte if x[0] != "?" and isinstance(x[1], tuple)}) or dove
        if _un_altro_giorno(_senza_titoli("\n".join(righe[max(0, dove[0] - 1):dove[-1] + 1]), tutti), giorno) or any(r.lstrip().startswith("```") for r in righe[dove[0]:dove[-1]]):
            return risposta
    saltati = del_giro and (_cinema_saltati(risposta, buoni, sue) or _film_saltati(risposta, buoni, sue, giorno))
    qui = buoni if saltati else _di_quali(risposta, buoni)
    scelti = [(p, v) for p, v in zip(buoni, _in_ognuno(buoni, sue)) if any(p is q for q in qui)]
    if not storte and not saltati and not (vuole and scelti[0][1] and any(mancanti(risposta, scelti[0][1], vuole, parole))):
        return risposta
    if sparsi and any(ora not in ore_qui and _detto_altrove("?", ora, sparsi, []) for n, _chi, ora, *_x in coppie(risposta, tutti, parole) if dove[0] <= n <= dove[-1]):
        return risposta   # in mezzo c'e' anche un cinema che ha letto e che qui non si sa mettere insieme: riscrivendo l'elenco si perderebbe
    if not vuole and not saltati:   # voleva un film solo, un consiglio, o i cinema sono tanti: di quelli che ha detto, con gli orari veri
        detti = _nominati("\n".join(righe[dove[0]:dove[-1] + 1]), tutti)
        scelti = [(p, {t: x for t, x in v.items() if t in detti} or v) for p, v in scelti]
    if not any(v for _p, v in scelti):
        return risposta
    lingua = note_tradotte.di_chi_legge(risposta, lo_fa_jack.le_sue_parole(stato))
    capo, coda = righe[:dove[0]], [r for r in righe[dove[-1] + 1:] if not _NON_SERVE_PIU.search(_liscio(r))]
    if len(scelti) > 1:
        nomi = _di_uno_solo(_uno_per_uno(buoni))
        coda = [r for r in coda if not _gia_detto_del_cinema(r, nomi)]
    while len(buoni) > 1 and capo and (not capo[-1].strip() or _UNA_VOCE.match(capo[-1]) and not _ORA.search(capo[-1])):   # il nome del primo cinema: lo riscrive l'app
        capo.pop()
    while capo and capo[-1].lstrip().startswith("|"):   # era una tabella: la sua testa resterebbe da sola
        capo.pop()
    while coda and coda[0].lstrip().startswith("|"):
        coda.pop(0)
    testo = _liscio("\n".join(capo))
    from . import film_in_chat   # qui: importa lui questo
    if not testo or (_CONTA_I_FILM.search(testo) or cerco_ancora._NON_C_E.search(testo)) and not film_in_chat._che_genere(sue):   # «di film per bambini stasera non ce n'e'»: ha chiesto quelli, e la risposta e' quella riga
        capo = [_testa(buoni, sue, giorno, lingua)]
    if len(scelti) > 1:
        corpo = _uno_sotto_l_altro(scelti, lingua)
    else:
        corpo = elenco(scelti[0][1], lingua)
    return re.sub(r"\n{3,}", "\n\n", "\n".join([*capo, "", corpo, "", *coda])).strip()


def righe(stato: dict) -> tuple[str, list[str]]:
    """(il titolo della pagina, le righe del programma che voleva), per chi risponde al posto dell'AI (pagina_del_dato.py). ("", []) = non c'e', o non e' di quel giorno."""
    sue = _sue(stato)
    buoni, _giorno = _buoni(stato, sue)
    voluti = _voluti(buoni[0]["film"], sue) if len(buoni) == 1 else {}
    return (buoni[0]["titolo"], elenco(voluti).split("\n")) if voluti else ("", [])
