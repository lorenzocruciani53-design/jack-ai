"""«Che film danno stasera?», e la risposta comincia alle 11:10 (28/12/2026, tre volte su quattro con un'AI vera).

I siti dei cinema scrivono gli orari di tutto il giorno, e l'AI li ricopia tutti: chi chiede di stasera deve cercarsi i suoi. Qui, sulla risposta finita e senza un'altra domanda all'AI, restano quelli dalle 18 in poi: dalla fila
degli orari spariscono quelli del pomeriggio, e il film che c'e' solo di pomeriggio esce dall'elenco e dai pulsanti (una riga in fondo lo dice). Solo per film e spettacoli: di un treno contano anche partenza e arrivo, di un
negozio l'apertura. Le forme vengono da 32 risposte vere: «12.00 – 15.20 – **19.00**», «17:20 IT, 20:40 VOS», «Versione originale con sottotitoli: 12:00», il titolo in una riga e gli orari in quella sotto."""
from __future__ import annotations

import re

from . import lo_fa_jack

DALLE = 18   # e fino alle 4 di notte
_DI_STASERA = re.compile(r"(?i)\b(?:stasera|stanotte|quest[ao] (?:sera|notte)|tonight|this evening|esta noche|ce soir|heute abend|hoje à noite|esta noite)\b")
_SPETTACOLI = re.compile(r"(?i)\b(?:film\w*|cinema\w*|spettacol\w+|proiezion\w+|multisala|multiplex|teatr\w+|uci\b|the space|movies?|shows?|screenings?|kino|cine\b|pel[ií]culas?|filme?s?)\b")
_ANCHE_PRIMA = re.compile(r"(?i)\b(?:pomeriggi\w*|mattin\w*|oggi|giornata|tutt[oi] (?:il giorno|gli orari|gli spettacoli)|all day|today|afternoon|matinee|dalle|entro|prima delle|alle \d|verso le|domani|settiman\w+)\b")
_UN_ORA = r"\d{1,2}[:.]\d\d"
# «Dalle 16 alle 20», «la cassa apre alle 15:30», «17:30-19:45»: un'apertura o una durata, e non si taglia. La parola deve stare davanti all'ora: «Open World» e «Dopo mezzanotte» sono film.
_IN_MEZZO = re.compile(r"(?i)\b(?:dalle|fino a(?:lle)?|entro le|prima delle|dopo le|from|until|till|between|opens?(?: at| from)?|closes?(?: at)?|(?:apre|aprono|chiude|chiudono|apertura|chiusura|biglietteria|cassa)\b[^\n\d|;(]{0,25})\s?(?:alle )?(?:ore )?\d"
                       rf"|\d[:.]\d\d\s?(?:[-–—→>]|a(?:lle)?\s|to\s)\s?{_UN_ORA}")
# «Treno: 17:45», «Ritrovo dei ballerini: 17:00», «Bus 12: 17:20, 17:50, 18:20»: chi stasera va a teatro parte di pomeriggio, e quelle ore restano (30/12/2026).
_UN_MEZZO = (r"(?:tren[oi]|regional[ei](?: veloc[ei])?|intercity|frecci(?:arossa|argento|abianca)|bus|autobus|pullman|corrier[ae]|metro(?:politana)?|tram|filobus|navett[ae]|traghett[oi]|aliscaf[oi]|vol[oi]|taxi|trains?|buses|coach|subway|shuttle|ferry|flights?|"
             r"zug|züge|busse|u-bahn|s-bahn|straßenbahn|fähre|flug|flüge|métro|navettes?|autocar|tren|trenes|autobús|autobuses|comboios?|autocarros?)")
_ALTRE_COSE = (rf"(?:{_UN_MEZZO}|(?:come|per) (?:arrivare|andare|tornare|andarci|tornarci)|partenz[ae]|part(?:ite|iamo|ire)|arriv(?:[oi]|ate|iamo|are)|(?:andata|ritorno)(?!\s(?:di|d|de[il]|dell\w*|a|al|alla|in|the|e)\b)|coincidenz[ae]|fermat[ae]|ritrov[oi]|appuntament[oi]|raduno|convocazion[ei]|accoglienza|accredit[oi]|registrazion[ei]|"
               r"check-?in|prov[ae]|trucco|riscaldament[oi]|apertur[ae]|porte|cancelli|ingress[oi]|biglietteri[ae]|botteghino|cass[ae]|parchegg(?:io|i)|cen[ae]|pranz[oi]|aperitiv[oi]|merend[ae]|ristorant[ei]|pizzeri[ae]|tramonto|"
               r"departures?|arrivals?|depart|arrive|leave|doors?|gates?|meeting(?: point)?|meet|rehearsals?|box office|parking|dinner|lunch|drinks|getting there|abfahrt|ankunft|treffpunkt|treffen|einlass|abendessen|anfahrt|hinfahrt|rückfahrt|"
               r"départ|arrivée|rendez-vous|ouverture|répétition|dîner|salida|llegada|encuentro|ensayo|puertas|partida|chegada|encontro|ensaio|portas|jantar)")
_PRIMA_DI = (r"(?:(?:il|la|lo|i|gli|le|un|una|the|an?|der|die|das|el|los|las|les?|os?|as?|prim[oaie]|second[oaie]|ultim[oaie]|prossim[oaie]|miglior[ei]?|altr[oaie]|unic[oa]|tuo|tua|vostr[oa]|first|last|next|best|letzter|nächster|erster|dernier|premier|prochain|último|próximo|"
             r"primer|orari[oi]?(?: d(?:i|ei|el|ella|elle))?|or[ae]|alle|con|col|in|\d{1,3})\s|l'){0,4}")
_COMINCIA_DA_ALTRO = re.compile(rf"(?i)^[\s*_|#>\W]{{0,12}}(?:\d{{1,2}}[.)]\s)?[\s*_|\W]{{0,8}}{_PRIMA_DI}{_ALTRE_COSE}(?!\w)")
_C_E_UN_MEZZO = re.compile(rf"(?i)(?<!\w){_UN_MEZZO}(?!\w)")
_PARLA_DI_ALTRO = re.compile(rf"(?i)(?<!\w){_ALTRE_COSE}(?!\w)")
# «Che film danno stasera, e che autobus ci va?»: due cose insieme. Li' si taglia solo quello che e' di certo un film.
_VUOLE_ANCHE = re.compile(rf"(?i)(?<!\w)(?:{_UN_MEZZO}|cen(?:[aoi]|are|iamo)|ristorant[ei]|pizzeri[ae]|mangi\w+|ritrov[oi]|parchegg\w+|dinner|parking|abendessen|dîner|jantar)(?!\w)")
_COL_TRATTINO = re.compile(rf"(?<![\d:.]){_UN_ORA}(?:\s?[-–—]\s?{_UN_ORA}){{2,60}}(?![\d:.])")   # tre o piu' ore col trattino sono un elenco
_ANCHE_DUE = re.compile(_COL_TRATTINO.pattern.replace("{2,60}", "{1,60}"))   # e in quella tabella anche due
_IN_GRASSETTO = re.compile(rf"\*\*((?:ore )?{_UN_ORA}(?:[^*\n|]{{0,160}}{_UN_ORA})?)\*\*")
_COME = r"(?:versione originale|lingua originale|v\.?o\.?s?\.?(?![a-z])|vost\b|sub ita\b|ita(?:liano)?\b|it\b|eng?\b|inglese|[23]d\b|imax\b|atmos\b|dolby(?: atmos)?|4dx\b)"
_NOTA = rf"(?:\s?\((?![^()\n]{{0,40}}\d[:.]\d\d)[^()\n]{{1,40}}\)|\s{_COME}){{0,2}}"
_ELEMENTO = re.compile(r"(?<![\d:.,/€-])(?<!€ )(?:ore\s)?(?P<h>[01]?\d|2[0-3])[:.][0-5]\d(?![:.]?\d|\s?(?:€|euro\b|h\b))(?i:" + _NOTA + ")")
_STACCO = re.compile(r"\s?[,;/·•]\s?(?:(?:e|o|ed|and|or)\s)?(?:alle\s)?|\s(?:e|o|ed|and|or)\s(?:alle\s|at\s)?|\s{1,3}")
_VOCE = re.compile(r"^(?P<s>[ \t]*)(?:[-*•·–]|(?P<n>\d{1,2})[.)])[ \t]+\S")
_TITOLO = re.compile(r"^\s{0,3}(?:(?P<h>#{1,6})\s|\*\*[^*\n]{1,140}\*\*)")
# Quello che resta in una riga di soli orari: «Sala 3: 14:10, 16:30 (versione originale)».
_ETICHETTE = re.compile(rf"(?i)\b(?:sala|schermo|or[ae]|orari[oi]?|spettacoli|alle|anche|con|in|sottotitol\w+|sottotitolat\w|originale|versione|lingua|{_COME[3:-1]})\b\.?")
_SOLO_DI_POMERIGGIO = "Gli altri ci sono solo di pomeriggio."
_SCELTA = re.compile(r"(?m)^[ \t]*```scelta[ \t]*\n(?P<dentro>.{0,3000}?)\n[ \t]*```[ \t]*$", re.S)


def _presto(ora: str) -> bool:
    return 5 <= int(ora) < DALLE


def _le_file(riga: str) -> list[list]:
    """Le file di orari della riga: ognuna e' un elenco di (stacco da quello prima, trovato). Col punto («20.30») e' un orario solo in una fila, o dopo «alle»: «voto 7.50» no."""
    file, ultima = [], None
    for m in _ELEMENTO.finditer(riga):
        if ultima and (stacco := _STACCO.fullmatch(riga, ultima.end(), m.start())):
            file[-1].append((stacco[0], m))
        else:
            file.append([("", m)])
        ultima = m
    return [f for f in file if len(f) > 1 or ":" in f[0][1][0] or re.search(r"(?i)\b(?:alle|ore|at)\s\Z", riga[:f[0][1].start()]) or f[0][1][0].lower().startswith("ore")
            or riga[:f[0][1].start()].rstrip().endswith("|") and riga[f[0][1].end():].lstrip().startswith("|")]   # da solo nella sua casella


def _senza_il_pezzo(riga: str, a: int, b: int) -> str:
    """La riga senza il pezzo che dice solo ore del pomeriggio (da a a b): una parentesi, una casella, un cinema fra due «;», «Versione originale con sottotitoli: 12:00.». Se non si capisce dove finisce resta com'e'."""
    p, q = riga.rfind("(", 0, a), riga.find(")", b)
    if p >= 0 and q >= 0 and ")" not in riga[p:a] and "(" not in riga[b:q]:
        return riga[:p].rstrip() + riga[q + 1:]
    if riga.lstrip().startswith("|"):
        p, q = riga.rfind("|", 0, a), riga.find("|", b)
        return riga[:p + 1] + " — " + riga[q:] if riga[:p].count("|") >= 1 and q >= 0 else riga
    p, q = riga.rfind(";", 0, a), riga.find(";", b)
    if p >= 0:
        return riga[:p] + (riga[q:] if q >= 0 else "")
    if q >= 0 and (tratti := list(re.finditer(r"\s[—–-]\s", riga[:a]))):
        return riga[:tratti[-1].end()].rstrip() + riga[q + 1:]
    p, q = riga.rfind(". ", 0, a), riga.find(".", b)
    if p >= 0 and a - p <= 60 and (q < 0 or q - b <= 30) and riga[p - 1:p].isalnum():
        return riga[:p + 1] + (riga[q + 1:] if q >= 0 else "")
    return riga


def _compatto(testo: str) -> str:
    return re.sub(r"[\W_]+", "", testo).lower()


def _degli_spettacoli(riga: str, file: list[list], film=(), solo_film: bool = False) -> list[list]:
    """Le file di orari che sono di uno spettacolo: non quelle del treno, del ritrovo, della cena. film: i titoli letti, che possono avere un treno dentro. solo_film: vale solo quello che e' di certo un film."""
    fuori, da = [], 0
    for n, f in enumerate(file):
        a, z = f[0][1].start(), f[-1][1].end()
        prima, da = riga[da:a], z
        if any(t in _compatto(prima) for t in film):
            fuori.append(f)
            continue
        dopo = riga[z:file[n + 1][0][1].start() if n + 1 < len(file) else len(riga)]
        in_prosa = n or not (_VOCE.match(riga) or _TITOLO.match(riga) or riga.lstrip().startswith("|"))
        altro = _COMINCIA_DA_ALTRO.match(prima) or in_prosa and _PARLA_DI_ALTRO.search(re.split(r"[.;(]\s?", re.sub(r"\*\*[^*\n]*\*\*|«[^»\n]*»", " ", prima))[-1]) or not re.search(r"[^\W\d_]{2}", prima) and _COMINCIA_DA_ALTRO.match(dopo)
        if not altro and not solo_film:
            fuori.append(f)
    return fuori


def _riga(riga: str, col_trattino: re.Pattern = _COL_TRATTINO, film=(), solo_film: bool = False) -> tuple[str, bool, bool]:
    """(la riga con le sue ore di stasera, aveva degli orari, ne resta qualcuno)."""
    nuda = col_trattino.sub(lambda m: re.sub(r"\s?[-–—]\s?", ", ", m[0]), _IN_GRASSETTO.sub(r"\1", riga))
    if _IN_MEZZO.search(nuda) or not (file := _degli_spettacoli(nuda, _le_file(nuda), film, solo_film)):
        return riga, False, False
    if not any(not _presto(m["h"]) for f in file for _s, m in f):
        return riga, True, False
    nuova = nuda
    for f in reversed(file):
        tardi = [(s, m) for s, m in f if not _presto(m["h"])]
        if tardi and len(tardi) < len(f):
            nuova = nuova[:f[0][1].start()] + "".join((s if i else "") + m[0] for i, (s, m) in enumerate(tardi)) + nuova[f[-1][1].end():]
        elif not tardi:
            nuova = _senza_il_pezzo(nuova, f[0][1].start(), f[-1][1].end())
    return (riga if nuova == nuda else nuova), True, True


def _margine(riga: str) -> int:
    return len(riga) - len(riga.lstrip(" \t"))


def _livello(riga: str) -> int:
    """1-6 un titolo coi cancelletti, 7 uno in grassetto, da 10 in su una voce col suo rientro; 0 = una riga qualunque."""
    if m := _VOCE.match(riga):
        return 10 + len(m["s"])
    m = _TITOLO.match(riga)
    return (len(m["h"]) if m["h"] else 7) if m else 0


def _solo_ore(riga: str) -> bool:
    return not re.search(r"[^\W\d_]{2}", _ETICHETTE.sub(" ", _ELEMENTO.sub(" ", re.sub(r"[*_()|]", " ", riga))))


def _sotto(righe: list[str], livelli: list[int], i: int) -> range:
    """La voce (o il titolo) con tutto quello che le sta sotto."""
    mio, fine, vuota = livelli[i], i + 1, False
    un_film = mio == 7 and i + 1 < len(righe) and not livelli[i + 1] and bool(_ELEMENTO.search(righe[i + 1])) and _solo_ore(righe[i + 1])   # il titolo, e subito sotto i suoi orari: finisce alla prima riga vuota
    for j in range(i + 1, len(righe)):
        if not righe[j].strip():
            if un_film:
                break
            vuota = True
            continue
        if livelli[j] and livelli[j] <= mio or not livelli[j] and vuota and (mio == 7 and not righe[j].lstrip().startswith("|") or mio >= 10 and _margine(righe[j]) <= mio - 10):
            break
        fine, vuota = j + 1, False
    return range(i, fine)


# «9,90 € per tutte e tre le proiezioni», e di sera ne e' rimasta una; «Di seguito solo le prime due:», e sotto c'e' quella delle 21:20 (UCI Meridiana, 30/12/2026, con un'AI vera).
_A_PAROLE = ("zero un due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split(), "zero one two three four five six seven eight nine ten eleven twelve".split())
_N = rf"(?:{'|'.join(p for lista in _A_PAROLE for p in lista[2:])}|\d{{1,3}})"
_COSE = r"(?:film|titoli|spettacoli|proiezioni|orari|films|movies|shows|showings|screenings|showtimes)"
_TUTTI_E = re.compile(rf"(?i)\b(?P<t>tutt[ie]) e {_N}\b(?=\s(?:i|gli|le)\s|\s?[.,;:)]|\s*$)|\b(?P<a>all) {_N}(?=\s(?:\w{{1,20}}\s)?{_COSE}\b)")
_I_PRIMI = re.compile(rf"(?i)\b(?:i|gli|le|the)\s(?:prim|ultim|first|last)[ie]?\s{_N}\s(?P<cosa>{_COSE})\b")
_SOLO_I_PRIMI = re.compile(rf"(?i)^(?=.{{1,140}}:\**\s*$).*\b(?:i|gli|le|the)\s(?:prim|ultim|first|last)[ie]?\s{_N}\s?(?:\([^()]{{1,60}}\)\s?)?:\**\s*$")
_QUANTI = re.compile(rf"(?i)(?P<ci>\bci\ssono\s)?(?P<art>\b(?:i|gli|le|the)\s)?(?P<g>\*\*)?(?<![\w:.,])(?P<n>{_N})(?P<s>\s(?P<cosa>{_COSE}))\b")
_ARTICOLO = {"film": "i", "titoli": "i", "spettacoli": "gli", "orari": "gli", "proiezioni": "le"}
_UNO_SOLO = {"film": "un film", "titoli": "un titolo", "spettacoli": "uno spettacolo", "orari": "un orario", "proiezioni": "una proiezione"}


def _numero(parola: str) -> int:
    return int(parola) if parola.isdigit() else next(lista.index(parola.lower()) for lista in _A_PAROLE if parola.lower() in lista)


def _le_ore(riga: str) -> list[str]:
    return [m[0] for f in _le_file(_IN_GRASSETTO.sub(r"\1", riga)) for _s, m in f]


def _quante(righe: list[str]) -> list[int]:
    """Quanti orari ci sono: contati tutti, e contati una volta sola quelli uguali (detti nella frase e poi nell'elenco)."""
    ore = [o for r in righe for o in _le_ore(r)]
    return [len(ore), len(set(ore))]


def _coi_conti(vecchia: str, riga: str, ore: tuple, film: tuple) -> str | None:
    """La riga coi numeri che tornano ancora, dopo aver tolto il pomeriggio. ore, film: (quanti prima, quanti adesso). None = annunciava solo quanti erano, e va via."""
    if _SOLO_I_PRIMI.match(riga):
        return None
    riga = _TUTTI_E.sub(lambda m: m["t"] or m["a"], riga)
    riga = _I_PRIMI.sub(lambda m: (a.capitalize() if m[0][0].isupper() else a) + " " + m["cosa"] if (a := _ARTICOLO.get(m["cosa"].lower(), "the")) else m[0], riga)
    qui = (_quante([vecchia]), _quante([riga]))

    def giusto(m: re.Match) -> str:
        n, di_film = _numero(m["n"]), m["cosa"].lower() in ("film", "titoli", "films", "movies")
        for prima, adesso in (film,) if di_film else (qui, ore) if qui[0][0] else (ore,):
            if n in adesso:   # quello era gia' il conto della sera
                return m[0]
            if n not in prima:
                continue
            nuovo = adesso[prima.index(n)]
            if nuovo == 1 and m["cosa"].lower() in _UNO_SOLO and not m["art"]:
                return ("c'è " if m["ci"] and m["ci"][0] == "c" else "C'è " if m["ci"] else "") + (m["g"] or "") + _UNO_SOLO[m["cosa"].lower()]
            if nuovo > 1:
                lista = next((x for x in _A_PAROLE if m["n"].lower() in x), None)
                return (m["ci"] or "") + (m["art"] or "") + (m["g"] or "") + (lista[nuovo] if lista and nuovo < len(lista) else str(nuovo)) + m["s"]
        return (m["ci"] or "") + m["art"] + (m["g"] or "") + m["cosa"] if m["art"] else m[0]
    return _QUANTI.sub(giusto, riga)


def _quanti_film(righe: list[str], livelli: list[int], nuove: list, via: set) -> tuple:
    """(quanti film nell'elenco, quanti ne restano): le voci coi loro orari, o le righe della tabella."""
    conta = {}
    for i, r in enumerate(righe):
        tabella = r.lstrip().startswith("|")
        if (tabella and nuove[i][1] or livelli[i] and any(nuove[j][1] for j in _sotto(righe, livelli, i))) and not _solo_ore(r):
            tutti, restano = conta.get(k := "|" if tabella else livelli[i], (0, 0))
            conta[k] = (tutti + 1, restano + (i not in via))
    tutti, restano = max(conta.values(), default=(0, 0))
    return [tutti], [restano]


def _sotto_ad_altro(righe: list[str], livelli: list[int], film=()) -> set[int]:
    """«**Treni da Bari**», «Bus per il cinema:», e sotto le ore: quelle righe parlano di quello."""
    fuori: set[int] = set()
    for i, r in enumerate(righe):
        if i in fuori or _ELEMENTO.search(r) or not (livelli[i] or r.rstrip(" *_").endswith(":")) or any(t in _compatto(r) for t in film):
            continue
        if _COMINCIA_DA_ALTRO.match(r) or not livelli[i] and _C_E_UN_MEZZO.search(r) and not re.search(r"(?i)\b(?:film|spettacoli|proiezioni|titoli|movies|shows)\b", r):
            if livelli[i]:
                fuori.update(_sotto(righe, livelli, i))
                continue
            for j in range(i + 1, len(righe)):
                if righe[j].strip() and livelli[j] < 10 and not righe[j].lstrip().startswith("|"):
                    break
                fuori.add(j)
    return fuori


def togli_il_pomeriggio(testo: str, film=(), solo_film: bool = False) -> tuple[str, list[str]]:
    """(il testo con gli orari dalle 18 in poi, i film usciti dall'elenco). Se di sera non c'e' niente resta tutto com'e'. film, solo_film: come in _degli_spettacoli()."""
    righe, nuove, dentro = testo.split("\n"), [], False
    livelli = [_livello(r) for r in righe]
    altro = _sotto_ad_altro(righe, livelli, film)
    col_trattino = _ANCHE_DUE if _COL_TRATTINO.search(testo.replace("**", "")) else _COL_TRATTINO
    for i, riga in enumerate(righe):
        dentro ^= riga.lstrip().startswith("```")
        nuove.append((riga, False, False) if dentro or i in altro or riga.lstrip().startswith("```") else _riga(riga, col_trattino, film, solo_film))
    if not any(resta for _r, _c, resta in nuove) or not any(c_era and (not resta or r != vecchia) for vecchia, (r, c_era, resta) in zip(righe, nuove)):
        return testo, []
    via, dentro_a = set(), set()
    for i in range(len(righe)):
        if righe[i].lstrip().startswith("|"):
            via.update([i] if nuove[i][1] and not nuove[i][2] else [])
        elif livelli[i] and i not in via:
            sue = _sotto(righe, livelli, i)
            if any(nuove[j][1] for j in sue) and not any(nuove[j][2] for j in sue):
                via.update(sue)
            else:
                dentro_a.update(sue)
    via.update(j for j in dentro_a if not livelli[j] and nuove[j][1] and not nuove[j][2] and _solo_ore(righe[j]))
    usciti = [righe[i] for i in sorted(via) if (livelli[i] or righe[i].lstrip().startswith("|")) and not _solo_ore(righe[i])]
    fuori, conta = [], {}
    ore = _quante([r for r, n in zip(righe, nuove) if n[1]]), _quante([n[0] for i, n in enumerate(nuove) if n[1] and i not in via])
    film, dentro = _quanti_film(righe, livelli, nuove, via), False
    for i, (r, _c, _resta) in enumerate(nuove):
        dentro ^= r.lstrip().startswith("```")
        if not dentro and i not in via and (r := _coi_conti(righe[i], r, ore, film)) is None:
            continue
        m = _VOCE.match(r)
        if m and m["n"]:   # 1. 4. 5. -> 1. 2. 3.
            conta = {k: v for k, v in conta.items() if k <= len(m["s"])}
        if i in via:
            if m and m["n"]:
                conta.setdefault(len(m["s"]), int(m["n"]) - 1)
            continue
        if m and m["n"]:
            conta[len(m["s"])] = n = conta[len(m["s"])] + 1 if len(m["s"]) in conta else int(m["n"])
            r = r[:m.start("n")] + str(n) + r[m.end("n"):]
        elif r.strip() and not m and not _margine(r):
            conta = {}
        fuori.append(r)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(fuori)).strip("\n"), usciti


def _nome(riga: str) -> str:
    """«- **Il faro** — commedia, 15:30» -> «ilfaro»."""
    nudo = re.sub(r"^[\s|]*(?:[-*•·–]\s|\d{1,2}[.)]\s|#{1,6}\s)?\s*", "", riga)
    m = re.match(r"\*\*([^*\n]+)\*\*", nudo)
    return re.sub(r"[\W_]+", "", (m[1] if m else re.split(r"\s[—–|(-]|:\s|\s\|", nudo)[0]).lower())


def _tutto(voce: str) -> str:
    return re.sub(r"[\W_]+", "", re.sub(r"^\s*(?:[-*•·–]|\d{1,2}[.)])\s", "", voce)).lower()


def _senza_i_loro_pulsanti(testo: str, usciti: list[str]) -> str:
    """«Quale film ti interessa?» col pulsante di un film che stasera non c'e'."""
    nomi, restano = {n for r in usciti if len(n := _nome(r)) >= 3}, _nome_dei_rimasti(testo)

    def meno(m: re.Match) -> str:
        righe = m["dentro"].split("\n")
        tenute = [r for r in righe if not (_VOCE.match(r) and (n := _tutto(r)) and n not in restano and _nome(r) not in restano and any(n == x or min(len(n), len(x)) >= 6 and (n.startswith(x) or x.startswith(n)) for x in nomi))]
        if len(tenute) == len(righe):
            return m[0]
        return "```scelta\n" + "\n".join(tenute) + "\n```" if sum(bool(_VOCE.match(r)) for r in tenute) >= 2 else ""
    return _SCELTA.sub(meno, testo).rstrip() if nomi else testo


def _nome_dei_rimasti(testo: str) -> set[str]:
    return {_nome(r) for r in _SCELTA.sub("", testo).split("\n")[:600] if _livello(r) or r.lstrip().startswith("|")}


_IN_CODA = re.compile(r"\n+[ \t]*(?:```|(?:\*\*|_)?[^\n]{3,200}\?(?:\*\*|_)?\s*\Z)")


def solo_quelli(stato: dict, testo):
    """La risposta finita, per chi ha chiesto di stasera."""
    if not isinstance(testo, str) or len(testo) > 20_000 or not re.search(r"\d[:.]\d\d", testo):
        return testo
    sue = lo_fa_jack.le_sue_parole(stato)[:2000]
    if not _DI_STASERA.search(sue) or not _SPETTACOLI.search(sue) or _ANCHE_PRIMA.search(sue):
        return testo
    titoli = [t for p in (stato.get("programmi") or {}).values() for t in p["film"]]
    noti = {c for t in titoli for x in (t, re.split(r"\s[-–—|]\s|:\s|\s\(", t)[0]) if len(c := _compatto(x)) >= 4}
    nuovo, usciti = togli_il_pomeriggio(testo, noti, bool(_VUOLE_ANCHE.search(sue)))
    if not usciti:
        return nuovo
    nuovo = _senza_i_loro_pulsanti(nuovo, usciti)
    m = _IN_CODA.search(nuovo, max(0, len(nuovo) - 1500))   # prima della domanda in fondo e dei pulsanti
    return nuovo[:m.start()].rstrip() + "\n\n" + _SOLO_DI_POMERIGGIO + "\n\n" + nuovo[m.start():].strip("\n") if m else nuovo.rstrip() + "\n\n" + _SOLO_DI_POMERIGGIO
