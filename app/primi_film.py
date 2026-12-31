"""«Guidami a vedere che film danno stasera su…», e in quale citta' non l'ha detto: i film li elenca l'app, dalle pagine che ha appena letto, e poi chiede la citta' (in_che_citta.py).

Con un'AI piccola, sulla richiesta vera (30/12/2026), una volta su due l'elenco era sbagliato: gli stessi trenta titoli due volte di fila, le prevendite dette per stasera, «la risposta completa e' gia' stata
fornita». Eppure i titoli nelle pagine si riconoscono: sotto a ogni film c'e' scritto come si proietta («2D, IMAX»), oppure stanno tutti di fila sotto a «Film in programmazione». Se la pagina e' fatta in un
altro modo, o ha chiesto anche altro, qui non si tocca niente e risponde l'AI."""
import re
from urllib.parse import urlsplit

from . import basta_cosi, in_che_citta, note_tradotte, programma_film

_I = re.IGNORECASE
MENO_DI, PIU_DI = 4, 80   # tre titoli possono essere le locandine della pagina iniziale; e oltre gli ottanta non e' il programma di una catena
_liscio, _piatto = in_che_citta._liscio, programma_film._piatto

_UN_FORMATO = r"(?:isense|imax|xl|[234] ?d|4 ?dx|screen ?x|(?:dolby )?atmos|dolby(?: (?:cinema|vision))?|infinity vision|\d senses|70 ?mm|laser)"
_COME_SI_PROIETTA = re.compile(rf"(?=.{{0,120}}\b(?:[23] ?d|imax|isense|4 ?dx|screen ?x)\b){_UN_FORMATO}(?:(?:\s?[-–,/|+&·•]\s?|\s){_UN_FORMATO}){{0,14}}", _I)
_IN = frozenset(("in", "in:", "formato", "formato:", "formati", "formati:", "disponibile in", "disponibile in:"))
_IN_SALA = re.compile(r"(?:(?:i|tutti i|gli) )?(?:nostri )?film (?:(?:ora |adesso |attualmente )?in (?:programmazione|sala|programma)|(?:ora |adesso )?al cinema)|tutti i film|(?:ora|adesso|oggi) (?:al cinema|in sala)|in programmazione|now showing", _I)
_NON_ANCORA = re.compile(r"\b(?:pre-?vendit\w|prossimamente|prossime uscite|in arrivo|coming soon|presto (?:al cinema|in sala)|advance (?:sales?|tickets?|booking)|upcoming|pre-?sales?)\b", _I)
# Il menu di un sito sotto a «Al cinema», la durata e il genere sotto a ogni titolo: qui non si distinguono dai film, e l'elenco lo fa l'AI.
_NON_E_UN_TITOLO = re.compile(r"\b(?:abbonament\w|promozion\w|promo|offert\w|fidelity|card|newsletter|lavora con noi|contatt\w{1,2}|chi siamo|privacy|cookie|faq|assistenza|regolament\w|accedi|login|registrati|iscriviti|carrello|shop|gift|regala|scuole?|news|"
                              r"informazioni|dove siamo|instagram|facebook|menu|bar|food|parcheggi\w|prenota|acquista|compra|scheda|trailer|dettagli|scopri|vedi|mostra|filtra|cerca|genere|regia|cast|durata|min|minuti|bigliett\w|orari\w?|sale|sala)\b|"
                              r"\b\d{2,3}\s?(?:['’′]|min)|^(?:azione|commedia|drammatico|animazione|avventura|horror|thriller|fantascienza|fantasy|biografico|documentario|musicale|sentimentale|storico|giallo|western|famiglia)$", _I)
_LA_LINGUA = re.compile(r"\b(?:lingua|versione) originale\b|\boriginal version\b|\bv\.?o\.?s?\b", _I)
_PRIMA_DEL_TITOLO = re.compile(rf"\s*(?P<a>\(\s?[^()]{{2,30}}\s?\)|[^()–—|]{{2,30}}?)\s*(?:[-–—|:]\s*)?$")
_NELLA_PAGINA = re.compile(r"(?m)^NELLA PAGINA (?:«(?P<nome>[^»\n]{1,80})» \((?P<va>[^)\n]{1,300})\)|INIZIALE):$")
_ALTRO_CHE_VUOLE = re.compile(r"\b(?:prezz\w{1,2}|cost\w{1,4}|quanto|bigliett\w{1,2}|tram\w|attor\w|regist\w|voto|voti|prices?|tickets?|cost)\b", _I)

_DICE = {   # l'inizio, le prevendite, «(anche IMAX)»
    "": ("Ecco i film in programma su {}:", "**In prevendita**, quindi non è detto che ci siano già stasera:", "anche"),
    "en": ("Here are the films listed on {}:", "**On advance sale**, so they may not be showing yet:", "also"),
    "de": ("Diese Filme stehen auf {}:", "**Im Vorverkauf**, laufen also vielleicht noch nicht:", "auch"),
    "fr": ("Voici les films à l'affiche sur {} :", "**En prévente**, donc peut-être pas encore en salle :", "aussi"),
    "es": ("Estas son las películas que hay en {}:", "**En preventa**, así que puede que aún no se proyecten:", "también"),
    "pt": ("Estes são os filmes em cartaz em {}:", "**Em pré-venda**, por isso podem ainda não estar em exibição:", "também"),
}


def pagine(letta: str) -> list[tuple[str, str, list[str]]]:
    """Le pagine di una lettura sola: [(nome, indirizzo, righe)]. La guida mette insieme quella dov'e' arrivata e le altre sezioni; la pagina iniziale in fondo non serve."""
    testa, _, resto = str(letta or "").partition("\n")
    m = re.search(r"«(?P<nome>[^»\n]{0,200})» \((?P<va>https?://[^)\s]{1,400})\)", testa)
    if not m:
        return []
    resto = resto.split("\nI PULSANTI DELLA PAGINA:\n")[0]
    segni = list(_NELLA_PAGINA.finditer(resto))
    pezzi = [(m["nome"], m["va"], resto[:segni[0].start()] if segni else resto)]
    pezzi += [(s["nome"], s["va"], resto[s.end():dopo.start() if dopo else len(resto)]) for s, dopo in zip(segni, [*segni[1:], None]) if s["nome"]]
    return [(nome, va, [x for r in testo.split("\n") if (x := " ".join(r.split()))]) for nome, va, testo in pezzi]


def _coi_formati(righe: list[str]) -> list[tuple[str, bool]]:
    """Sotto a ogni film c'e' come si proietta. [(titolo, in prevendita)]"""
    di_chi = {}
    for n, r in enumerate(righe):
        if n and len(r) <= 200 and _COME_SI_PROIETTA.fullmatch(r):
            sopra = n - 2 if righe[n - 1].lower() in _IN else n - 1
            if sopra >= 0:
                di_chi[sopra] = n
    fuori, dopo, fino = [], False, -1
    for n, r in enumerate(righe):
        if n in di_chi:
            if not re.search(r"[^\W_]", r) or len(r) > 90 or _NON_E_UN_TITOLO.search(_liscio(r)) or _COME_SI_PROIETTA.fullmatch(r):
                return []
            fuori.append((r, dopo))
            fino = di_chi[n]
        elif n > fino:
            dopo = bool(_NON_ANCORA.search(_liscio(r))) and len(r) <= 60
    return fuori


def _tutti_di_fila(righe: list[str]) -> list[tuple[str, bool]]:
    """Sotto a «Film in programmazione», uno per riga, fino a «Scegli il cinema» o alla prima riga che non e' un titolo."""
    for n, r in enumerate(righe):
        if len(r) > 45 or not _IN_SALA.fullmatch(_liscio(r)):
            continue
        fila, grandi = [], None
        for x in righe[n + 1:n + 2 + PIU_DI]:
            maiuscola = x == x.upper()
            if len(x) > 90 or x.endswith((".", ":", "…")) or in_che_citta._QUALE_CINEMA.search(_liscio(x)) or _NON_ANCORA.search(_liscio(x)) or grandi is not None and grandi and not maiuscola:
                break
            grandi = maiuscola if grandi is None else grandi and maiuscola
            fila.append(x)
        if len(fila) > MENO_DI and len(set(fila)) == len(fila) and not any(_NON_E_UN_TITOLO.search(_liscio(x)) or not re.search(r"[^\W_]", x) for x in fila) and sum(bool(in_che_citta._posti(x)) for x in fila) < 3:
            return [(x, False) for x in fila]
    return []


def titoli(righe: list[str]) -> list[tuple[str, bool]]:
    """I film di una pagina, ognuno una volta sola: [(titolo, sta solo fra le prevendite o i prossimi)]. [] = non si capisce."""
    trovati = _coi_formati(righe) or _tutti_di_fila(righe)
    unici: dict[str, list] = {}
    for t, dopo in trovati:
        unici.setdefault(_piatto(t), [t, False])[1] |= dopo
    return [(t, dopo) for t, dopo in unici.values()] if len(unici) <= PIU_DI else []


def _senza_doppioni(film: list[tuple[str, bool]]) -> list[tuple[str, bool, list[str]]]:
    """«ATMOS – AVENGERS» e «AVENGERS» sono lo stesso film: [(titolo, dopo, ["ATMOS"])]. Solo se quello che c'e' davanti e' un modo di proiettarlo."""
    fuori: dict[str, tuple] = {}
    for t, dopo in film:
        base, davanti = t, ""
        for altro, _d in film:
            if len(altro) < len(t) and t.endswith(altro) and (m := _PRIMA_DEL_TITOLO.fullmatch(t[:-len(altro)])) and t[:-len(altro)].rstrip()[-1:] in "-–—|:)":
                nome = m["a"].strip("() ")
                if (_LA_LINGUA.search(nome) or re.fullmatch(_UN_FORMATO, nome, _I)) and len(altro) < len(base):
                    base, davanti = altro, nome
        gia = fuori.setdefault(base, (base, [], []))
        gia[1].append(dopo)
        if davanti and davanti not in gia[2]:
            gia[2].append(davanti)
    return [(base, all(dopo), come) for base, dopo, come in fuori.values()]


def _in_quale_sito(stato: dict, sue: str) -> str:
    """Il sito della pagina letta, se e' quello che ha nominato lui."""
    m = re.search(r"\((https?://[^)\s]{4,400})\)", str((stato.get("letti_pc") or [""])[-1])[:700])
    casa = (urlsplit(m[1]).hostname or "").removeprefix("www.") if m else ""
    return casa if casa and any(p in casa.replace("-", "") for p in _sue_parole(sue)) else ""


def _sue_parole(sue: str) -> set[str]:
    return {p for p in re.findall(r"[a-z0-9]{3,40}", _piatto(sue.replace("-", ""))) if p not in programma_film._SI_CAPISCE}


def pronta(stato: dict) -> str:
    """La risposta intera: i film, le prevendite a parte, le altre sezioni in una riga, e la domanda sulla citta'. "" = la scrive l'AI."""
    letta = str((stato.get("letti_pc") or [""])[-1])[:80_000]
    if not letta or any(stato.get(k) for k in ("vocale", "concluso", "schermo_fermato", "richiesta_intera", "della_citta", "programmi")) or not in_che_citta.solo_i_film(stato, letta):
        return ""
    sue = programma_film._sue(stato)
    if not (casa := _in_quale_sito(stato, sue)) or _ALTRO_CHE_VUOLE.search(_liscio(sue)) or programma_film._PARLA_DI_LINGUA.search(_liscio(sue)) or basta_cosi.vuole_un_testo(stato):
        return ""
    lette = [(nome, titoli(righe)) for nome, _va, righe in pagine(letta)]
    principale = max(lette, key=lambda p: len(p[1]), default=("", []))
    if len(principale[1]) < MENO_DI or programma_film._li_vuole(sue, {"film": {t: [] for t, _d in principale[1]}, "parole": frozenset(p for p in _sue_parole(sue) if p in casa.replace("-", ""))}) != "tutti":
        return ""
    lingua = note_tradotte.di_chi_legge(next((str(t) for chi, t in reversed(stato.get("detti_prima") or ()) if chi != "user"), ""), sue)
    ecco, dopo, anche = _DICE.get(lingua) or _DICE["en"]
    film = _senza_doppioni(principale[1])

    def riga(t: str, come: list[str]) -> str:
        return f"- {programma_film._bello(t)}" + (f" ({anche} {', '.join(come)})" if come else "")   # «JUMANJI: OPEN WORLD» come lo scrive poi coi suoi orari
    adesso, poi = [riga(t, come) for t, d, come in film if not d], [riga(t, come) for t, d, come in film if d]
    if not adesso or programma_film.gia_dato(stato, [{t: [] for t, _d, _c in film}]):   # «non lo so», «sì»: l'elenco ce l'ha gia' davanti
        return ""
    pezzi = [ecco.format(casa), "\n".join(adesso), *([f"{dopo}\n" + "\n".join(poi)] if poi else [])]
    # La prima e' la pagina dov'e' arrivato: porta il titolo del sito, e di solito le locandine di quelli che sono gia' nell'elenco (cinelandia.it, 31/12/2026).
    if (qui := lette[0])[1] is not principale[1]:
        gia = [_piatto(t) for t, _d, _c in film]
        lette[0] = (qui[0].split("|")[0].strip(), [(t, d) for t, d in qui[1] if not any(_piatto(t).endswith(g) for g in gia)])
    pezzi += [f"**{nome}:** {', '.join(programma_film._bello(t) for t, _d in altri)}" for nome, altri in lette if altri and altri is not principale[1] and nome]
    return "\n\n".join([*pezzi, in_che_citta.GLI_ORARI])
