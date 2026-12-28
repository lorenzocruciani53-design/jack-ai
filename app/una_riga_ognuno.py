"""«Fammi un foglio con la persona, il corso e la scadenza»: una riga per ogni documento letto (26/12/2026).

Con un'AI vera, sette attestati letti bene e nel foglio cinque righe; una era di «Marco Brini», che non esiste. Lo stesso giorno cinque preventivi ancora validi, e nel foglio quattro: mancava proprio
quello che l'utente non aveva mai aperto. La risposta diceva «ci sono tutti». Contare i documenti e le righe lo sa fare il codice, senza chiedere niente all'AI:
- di ogni riga si cerca il suo documento: quello in cui stanno piu' caselle, almeno due;
- dalle righe riconosciute si impara dove sta ogni colonna («la ditta e' la prima riga», «il corso viene dopo "ha frequentato il corso"», «la scadenza e' la data accanto a "valido fino al"»);
- i documenti dello stesso genere sono quelli in cui quelle colonne ci sono: il calendario dei corsi e le misure del vano no;
- se l'utente ne vuole solo una parte («quelli ancora validi», «entro marzo») contano quelli (entro_quando.py); con «i tre meno cari», «quelle di luglio», «per persona» qui si sta zitti.
Se ne manca uno il foglio non si crea ancora, e la chiamata giusta e' gia' scritta. La seconda volta, se ogni casella si legge con certezza, le righe le mette l'app; se no il foglio si fa com'e', e in
fondo alla risposta si dice chi manca. Solo codice, sul server.
- nel_foglio(): prima di crea_file. da_aggiungere(): prima di pc_foglio «aggiungi». verita(): la frase in fondo."""
from __future__ import annotations

import collections
import copy
import datetime
import itertools
import json
import re

from . import di_quale_documento, documenti, entro_quando, nessuno_fuori, numeri_in_ordine, ordine_chiesto, tabelle_scritte
from .di_chi_e import _FOGLI, _NON_NOMI
from .in_quale_cartella import _NOMI, _PRIMA_IL_COGNOME
from .quale_riga import liscio

_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()   # stavano in in_quale_cartella, che adesso li prende da nomi_da_esempio

_I = re.IGNORECASE
QUANTI, RIGHE, COLONNE = 40, 120, 12
_LEGANO = frozenset("di del della dello dei degli delle dell d il lo la l i gli le un uno una al alla of the a an der die das le les de du des el los las do da dos das".split())
_SIGLE = frozenset("srl srls spa snc sas ss ltd llc inc gmbh ag sa".split())

# ---- quali vuole l'utente. Se li sceglie in un modo che qui non si sa contare, si sta zitti

_IN_FILA = re.compile(r"\b(?:in|per)\s(?:ordine|fila)\b[^.;:!?\n]{0,120}|\bdal(?:la|le|l['’])?\s(?:[^\W\d_]{3,14}\s)?(?:più|piu['’]?|meno)\b[^.;:!?\n]{0,80}|\bordin(?:at|al)\w{1,3}\b[^.;:!?\n]{0,100}|\b(?:sort|order)(?:ed)?\s(?:by|from)\b[^.;:!?\n]{0,100}|"
                      r"\b(?:mett\w{1,6}|con|prima|in cima|per prim[ie]|first)\s(?:prima\s)?(?:quell[ie]|the)\s(?:che scad|più|piu|with the|expiring)[^.;:!?\n]{0,60}|\bfrom the \w{4,12} to\b[^.;:!?\n]{0,60}|«[^«»\n]{0,80}»|\"[^\"\n]{0,80}\"|“[^“”\n]{0,80}”|"
                      r"\b(?:chiamal\w{1,2}|salval\w{1,2}|call it|name it)\s[^,.;:!?\n]{2,60}", _I)
_ENTRO = re.compile(r"\b(?:entro|prima della fine|before|by|within|bis|avant|antes)\s[^,.;:!?\n]{2,45}(?:(?<=\d),\s?(?:19|20)\d\d\b)?", _I)
_SOLO_QUELLI = re.compile(r"\b(?:solo|soltanto|solamente|only|just|nur|seulement|s[oó]lo|apenas)\s(?:[^\W\d_]{1,9}['’]?\s){0,4}(?=¤)", _I)
_TEMPI = "|".join(_MESI) + r"|january|february|march|april|may|june|july|august|september|october|november|december"
_RESTRINGE = re.compile(
    r"\b(?:più|piu['’]?|meno)\s(?:di\s|d['’]|car|cost|econom|bass|alt|vecch|recent|nuov|vicin|lontan|grand|gross|piccol|important|urgent|convenient|interessant)\w*|"
    r"\b(?:i|le|gli|the|primi|prime|first|top)\s(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|two|three|four|five|six|ten|\d{1,2})\b|\b(?:i|le|gli|the|die|les|los|las|os|as)\s(?:prim[ie]|ultim[ie]|first|last|top|best|cheapest|oldest|newest|latest)\b|"
    r"\bmiglior\w*|\bpeggior\w*|\b(?:the\s)?(?:cheapest|best|worst|most expensive)\b|\b(?:sopra|sotto|oltre|superior[ei]|inferior[ei]|maggior[ei]|minor[ei]|almeno|massimo|more than|less than|over|under|above|below|at least|at most|mehr als|weniger als|über|unter|plus de|moins de|más de|menos de|mais de)\b|"
    r"\d\s?(?:€|\beuro\b)|\bquell[ie]\s(?!(?:[^\W\d_]{1,9}['’]?\s){0,3}¤|che\s(?:ci sono|c['’]è|trovi|hai (?:letto|aperto|trovato)|ho (?:messo|salvato|scaricato|raccolto|scansionato|qui|lì|nella|dentro|in)|stanno|sono (?:nella|dentro|qui|lì|in))\b|(?:nella|della|dentro|in quella|qui|lì)\b)[^\W\d_]{2,}|\bthe ones\s(?!¤)|\bchi\sha\s(?!(?:[^\W\d_]{1,9}['’]?\s){0,3}¤)|"
    rf"\b(?:{_TEMPI})\b|\b(?:19|20)\d\d\b|\b(?:trimestr|semestr|settiman|quest['’]ann|l['’]ann|(?:quest[oi]|prossim[oaie]|scors[oaie])\s(?:mes|ann|giorn|\d|due|tre)|(?:mes[ei]|ann[oi])\s(?:scors|prossim)|last year|this year|last month|this month)\w*|"
    r"\b(?:per|a|by|pro|par|por)\s(?:ogni\s|ciascun\w?\s|singol\w\s|ogni singol\w\s|each\s|every\s|jede\w?\s|chaque\s|cada\s)?(?:person|operai|dipendent|collaborator|client|fornitor|mes[ei]\b|ann[oi]\b|categor|tip[oi]\b|alunn|alliev|student|pazient|soci[oa]?\b|ditt[ae]\b|aziend|repart|giorn|settiman|month|year|customer|"
    r"supplier|employee|category|week|kunde|monat|mois\b|mes\b)\w*|\braggrupp\w+|\bgrouped\b|\bgroup by\b", _I)
_LASCIA_FUORI = re.compile(r"\b(?:tranne|eccetto|esclus[oaie]|esclud\w{1,6}|salvo\s(?:quell|il|la)\w*|lasci\w{0,5}\s(?:fuori|stare|perdere|da parte)|non\s(?:metter|inserir|consider|contar|includer|aggiunger)\w*|senza\squell[oaie]|except|leav\w{1,3}\s(?:[^\W\d_]{2,12}\s){0,3}(?:out|off)|exclud\w+|skip|außer|sauf|excepto|"
                           r"a parte (?:quell|chi)\w*|meno (?:quell|chi)\w*|alcun[ie]|qualcun[oa]|some of|chi\s(?:non|manca)|se\s(?:invece\s)?(?:non|manca|mancano|a\s\w{1,10}|uno|una|un|qualcun\w|in\sun\w{0,2}|nell?a?|c['’]è)|(?:elenco|lista|foglio|nota)\sa parte|if\s(?:the|one|any|some|there|it)|who(?:ever)?\s(?:has|hasn['’]t|doesn['’]t|is not|isn['’]t))\b", _I)


def _tutti_o_quali(chiesto: str, oggi: datetime.date, che: str = "foglio") -> tuple[bool, dict | None]:
    """(si puo' dire quali documenti vuole nel foglio, o nella lettera, la condizione sulla scadenza, None = tutti)."""
    chiesto = chiesto[:6000]
    sue = di_quale_documento.di(chiesto, che)[0] or chiesto
    if _LASCIA_FUORI.search(chiesto):
        return False, None
    v, li = entro_quando.del_documento(chiesto, che, oggi)
    if v and not li and not re.search(r"\btutt[ie]\b|\ball\b", sue, _I):   # la condizione l'ha detta per un'altra cosa, e qui forse vale e forse no
        return False, None
    v = v if li else None
    if not v and di_quale_documento.rimanda(sue) and entro_quando.in_tutto(chiesto, oggi):   # «quelli scaduti spostali. Poi fammi un foglio con la ditta e il prezzo di quelli»: quali?
        return False, None
    resto = _IN_FILA.sub(" , ", sue)
    if v:
        for via in (_ENTRO, entro_quando._VALIDI, entro_quando._GIA, entro_quando._SCADE, entro_quando._GLI_ALTRI):
            resto = via.sub(" ¤ ", resto)
        resto = _SOLO_QUELLI.sub(" ", " ".join(resto.split()))
    return not _RESTRINGE.search(resto) and not nessuno_fuori._SOLO_ALCUNI.search(resto), v


# ---- le caselle e i documenti

_DA_FINIRE = re.compile(r"\+|\bpiù\b|\bpiu['’]|\boltre\b|\besclus[oaie]\b|\ba parte\b|\bnon (?:compres|inclus)\w|\bda aggiungere\b|\bexcl\w*|\bplus\b|\bnot included\b|\bzzgl\b|\bhors taxes?\b|\bsin iva\b", _I)   # «1.200,00 euro + IVA»: il prezzo finito non c'e' scritto, va contato
_NUMERI = re.compile(r"(?<![\w.,/-])(?:\d{1,3}(?:[.']\d{3})+(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,2})?)(?![\w/]|[.,]\d)")


def _parole(t) -> tuple:
    """Le parole che contano: «di PRIMO SOCCORSO (12 ore)» e «primo soccorso» sono lo stesso corso."""
    corto = re.sub(r"\s?\([^()]{0,60}\)\s*\Z", "", str(t)[:300])
    p = re.findall(r"[^\W_]+", liscio(corto if corto.strip() else str(t)[:300]))
    while len(p) > 1 and p[0] in _LEGANO:
        p = p[1:]
    return tuple(p)


def _casella(v) -> tuple:
    """(che cos'e', il valore): «giorno», «numero», «testo», «conto» (una formula), "" vuota."""
    if ordine_chiesto._vuoto(v) or isinstance(v, bool):
        return "", None
    if isinstance(v, str) and v.startswith("="):
        return "conto", v
    if (n := ordine_chiesto._numero(v)) is not None:
        return "numero", round(n, 2)
    if (g := ordine_chiesto._giorno(v)) and len(re.findall(r"[^\W\d_]{3,}", str(v)[:80])) <= 4:
        return "giorno", g.date()
    return ("testo", p) if (p := _parole(v)) else ("", None)


# Chi e, e che corso, scritti in due modi: «Partecipante: Bruni Marco / Corso: antincendio» e «Si attesta che MARCO BRUNI / ha frequentato il corso di PRIMO SOCCORSO (12 ore)». Con un modo solo nel foglio, dell'altro l'app
# sapeva solo dire che mancava, e un'AI vera non l'ha rimesso (27/12/2026)
_DUE_MODI = {
    "persona": re.compile(r"(?im)^(?:partecipante|nominativo|nome e cognome|cognome e nome|corsista|participant|attendee|teilnehmer(?:in)?)\s?:\s{0,3}(?P<x>[^\n:]{3,60})$|"
                          r"\b(?:si (?:attesta|certifica|dichiara) che|this is to certify that|this certifies that|hiermit wird bescheinigt, dass|se certifica que|nous certifions que)\s{1,3}(?:(?:il|la|lo)\s)?(?:sig(?:\.ra|\.na|nora?|\.)?\s{1,2}|mr\.?\s|mrs\.?\s|ms\.?\s|herr\s|frau\s)?"
                          r"(?P<y>[^\W\d_][\w'’.-]{1,30}(?:[ ][^\W\d_][\w'’.-]{1,30}){1,3})(?=\s*(?:\n|,|$|\bha\s|\bhas\s))"),
    "corso": re.compile(r"(?im)^(?:corso|titolo del corso|course|kurs|curso)\s?:\s{0,3}(?P<x>[^\n:]{3,90})$|"
                        r"\b(?:ha (?:frequentato|superato|completato|seguito)(?: con (?:profitto|esito positivo))?|has (?:attended|completed))\s{1,3}(?:il|the)\s(?:corso|course)(?: di formazione)?(?:\s(?:di|su|in|per|on|of))?\s{1,3}[«\"“]?(?P<y>[^\n»\"”:]{3,90})"),
}


def _carta(dove: str, testo: str, oggi: datetime.date) -> dict:
    """Un documento letto, coi posti in cui puo' stare una colonna: {posto: {"testo", "giorni", "numeri"}}. Un posto che c'e' due volte, con due cose diverse, non vale."""
    righe = [" ".join(r.split())[:300] for r in str(testo or "")[:20_000].splitlines() if r.strip()][:80]
    campi, doppi, insiemi, giorni_suoi, numeri_suoi = {}, set(), [], set(), set()

    def campo(posto, testo, giorni=(), numeri=()):
        testo = testo.strip(" \t:;,.|*-–—")
        if not testo and not giorni and not numeri:
            return
        nuovo = {"testo": testo, "parole": None, "giorni": set(giorni), "numeri": set(numeri)}
        if posto in campi and liscio(campi[posto]["testo"]) != liscio(testo):
            doppi.add(posto)
        campi.setdefault(posto, nuovo)

    for i, r in enumerate(righe):
        pezzi = [(m.end(), liscio(m[0])) for m in itertools.islice(re.finditer(r"[^\W_]+", r), 60)]
        giorni = [(da, g) for da, g, _f in numeri_in_ordine._date(r, oggi)]
        numeri = [(m.start(), round(numeri_in_ordine._valore(m[0]), 2)) for m in itertools.islice(_NUMERI.finditer(r), 30)]
        insiemi.append({p for _a, p in pezzi})
        giorni_suoi |= {g for _da, g in giorni}
        numeri_suoi |= {n for _da, n in numeri}
        if i < 4:
            campo(("riga", i), r, (g for _da, g in giorni), (n for _da, n in numeri))
        for k in range(1, min(len(pezzi), 7)):
            da = pezzi[k - 1][0]
            subito = lambda x, da=da, r=r: x >= da and not re.search(r"[^\W\d_]", r[da:x])  # noqa: E731 - la data e l'importo valgono solo se vengono subito dopo quelle parole: «valido 60 giorni dal 12/01» non e' «valido fino al 12/01»
            campo(("dopo", " ".join(p for _a, p in pezzi[:k]), r[da:da + 2].strip()[:1] == ":"), r[da:], (g for x, g in giorni if subito(x)), [n for x, n in numeri if subito(x)][:1])
        if 0 < len(pezzi) <= 4 and not numeri and not giorni and i + 1 < len(righe) and not re.search(r":\s?\S", r):   # «Scadenza», e sotto la data
            sotto = righe[i + 1]
            campo(("sotto", " ".join(p for _a, p in pezzi), True), sotto, (g for _da, g, _f in numeri_in_ordine._date(sotto, oggi)), (round(numeri_in_ordine._valore(m[0]), 2) for m in itertools.islice(_NUMERI.finditer(sotto), 30)))
    tutto = "\n".join(righe)[:8000]
    for posto, come in _DUE_MODI.items():
        for m in itertools.islice(come.finditer(tutto), 6):
            campo((posto,), m["x"] or m["y"])
    for posto in doppi:
        campi.pop(posto, None)
    if g := entro_quando.di(testo, oggi):
        campi["scadenza",] = {"testo": "", "parole": None, "giorni": {g}, "numeri": set()}
    totale, tutti = numeri_in_ordine.importo_di("\n".join(righe))
    if totale is not None and not any(_DA_FINIRE.search(r) and (numeri_in_ordine._SOLDI.search(r) or re.search(r"\biva\b|\bvat\b|\btax", r, _I)) for r in righe):
        campi["totale",] = {"testo": "", "parole": None, "giorni": set(), "numeri": {round(totale, 2)}}
    campo(("file",), re.sub(r"\.\w{1,5}$", "", re.split(r"[\\/]", dove)[-1]))
    return {"dove": dove, "nome": re.split(r"[\\/]", dove)[-1], "righe": righe, "campi": campi, "insiemi": insiemi, "giorni": giorni_suoi, "numeri": numeri_suoi | {round(n, 2) for n in tutti}}


def _ci_sta(cella: tuple, carta: dict) -> bool:
    tipo, v = cella
    return v in carta["giorni"] if tipo == "giorno" else v in carta["numeri"] if tipo == "numero" else tipo == "testo" and any(all(p in r for p in v) for r in carta["insiemi"])


def _pari(cella: tuple, campo: dict) -> int | None:
    """2 = c'e' scritto quello, 1 = in parte («Verdalba» per «Infissi Verdalba»), 0 = un'altra cosa. None = li' non c'e' niente di quel genere."""
    tipo, v = cella
    if tipo in ("giorno", "numero"):
        suoi = campo["giorni" if tipo == "giorno" else "numeri"]
        return None if not suoi else 2 if suoi == {v} else 0
    if tipo != "testo" or not campo["testo"]:
        return None
    if campo["parole"] is None:
        campo["parole"] = _parole(campo["testo"])
    suoi = campo["parole"]
    if v == suoi or 2 <= len(v) <= 4 and sorted(v) == sorted(suoi):
        return 2
    return 1 if any(len(p) >= 4 and p in suoi for p in v) else 0


# ---- il foglio della chiamata

_E_UNA_SCADENZA = re.compile(r"\bscad|\bvalid\w{0,2} fino|\bfino al\b|\bexpir|\bvalid (?:until|thru|through|to)\b|\bgultig bis|\bablauf|\becheance|\bvencim|\bcaduc")   # il nome di una colonna, senza accenti

_TUTTO_COMPRESO = re.compile(r"\b(?:finit|total|compless|tutto compres|ivat[oa]|con (?:l[' ]?)?iva|gesamt|all in)")   # nella colonna «Prezzo finito» 1.190 e' solo la porta, senza montaggio e IVA (AI vera, 28/12/2026)
_E_UN_PREZZO = re.compile(r"\b(?:prezz|cost|total|import|spes|price|amount|preis|prix|prec|valor)")


def _tavola(fogli: list) -> dict | None:
    """Il foglio coi dati: le righe, quella coi nomi delle colonne, i totali in fondo. None = non c'e', o ce n'e' piu' d'uno."""
    pieni = [i for i, (_n, r) in enumerate(fogli) if sum(any(not ordine_chiesto._vuoto(c) for c in x) for x in r) > 2]
    if len(pieni) != 1:
        return None
    righe = [list(r) for r in fogli[pieni[0]][1]]
    larga = max(len(r) for r in righe)
    if not 2 <= larga <= COLONNE or len(righe) > 400:
        return None
    righe = [r + [""] * (larga - len(r)) for r in righe]
    cima = next((i for i, r in enumerate(righe) if sum(not ordine_chiesto._vuoto(c) for c in r) > 1), 0)
    if any(_casella(c)[0] in ("giorno", "numero") for c in righe[cima]):
        cima -= 1   # i nomi delle colonne non ci sono
    in_fondo = lambda r: bool((p := next((str(c) for c in r if not ordine_chiesto._vuoto(c)), "")) and (documenti._TOTALE.match(p) or ordine_chiesto._IN_FONDO.match(p))) or not any(  # noqa: E731
        not ordine_chiesto._vuoto(c) for c in r) or any(isinstance(c, str) and ordine_chiesto._SU_TUTTE.match(c) for c in r)
    fine = len(righe)
    while fine > cima + 1 and in_fondo(righe[fine - 1]):
        fine -= 1
    if fine - cima < 3 or any(in_fondo(r) for r in righe[cima + 1:fine]):
        return None
    return {"quale": pieni[0], "righe": righe, "cima": cima, "fine": fine, "larga": larga}


def _letti(stato: dict) -> list[tuple[str, str]]:
    """I documenti letti in una stessa cartella, i fogli no, e la copia identica una volta sola."""
    per_cartella: dict[str, dict] = {}
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        if testo and not str(dove).lower().endswith(_FOGLI):
            per_cartella.setdefault(re.sub(r"[\\/]?[^\\/]*$", "", str(dove)), {}).setdefault(" ".join(str(testo)[:20_000].split()), (str(dove), str(testo)))
    return list(max(per_cartella.values(), key=len, default={}).values())[:QUANTI]


def _riconosci(celle: list[list], carte: list[dict], conta: list[int]) -> tuple[dict[int, int], dict[int, list[int]], dict[int, list[int]]]:
    """({riga: il suo documento}, {riga che non si riconosce: i documenti che forse sono li'}, {riga: i due documenti di cui ha preso un pezzo per uno})."""
    di_chi, forse, pari = {}, {}, {}
    piene = [[r[j] for j in conta if r[j][0] in ("giorno", "numero", "testo")] for r in celle]
    punti = [[sum(_ci_sta(c, carta) for c in r) for carta in carte] for r in piene]
    for k in range(len(carte)):   # l'elenco che li nomina gia' tutti non e' uno di loro
        if len(celle) > 2 and sum(p[k] >= 2 and p[k] == max(p) for p in punti) * 10 >= len(celle) * 6:
            for p in punti:
                p[k] = 0
    for i, (piene, punti) in enumerate(zip(piene, punti)):
        meglio = max(punti, default=0)
        primi = [k for k, p in enumerate(punti) if p == meglio]
        if meglio >= 2 and meglio * 2 >= len(piene) and len(primi) == 1:
            di_chi[i] = primi[0]
        elif meglio:
            forse[i] = primi
            if meglio >= 2 and meglio * 2 >= len(piene) and meglio < len(piene) and len(primi) == 2:
                pari[i] = primi
    # Una riga per documento: «Michela Bruni | primo soccorso | 2030-10-09» somiglia uguale a due attestati di Michela. Se uno ha gia' la sua riga e' dell'altro, con una casella sbagliata;
    # se nessuno dei due ce l'ha e' fatta con un pezzo dell'uno e un pezzo dell'altro (un'AI vera, 26/12/2026)
    miste = {}
    for i, primi in pari.items():
        liberi = [k for k in primi if k not in di_chi.values()]
        if len(liberi) == 1:
            di_chi[i] = liberi[0]
            forse.pop(i)
        elif len(liberi) == 2:
            miste[i] = liberi
    return di_chi, forse, miste


def _da_dove(j: int, coppie: list[tuple[list, dict]]) -> dict[tuple, int]:
    """I posti dei documenti da cui viene la colonna j, con quante righe lo dicono. Una casella che nel suo documento non sta da nessuna parte e' un errore dell'AI, e pesa meno di una presa da un altro posto."""
    voti: dict[tuple, list[int]] = {}
    for celle, carta in coppie:
        inventata = not _ci_sta(celle[j], carta)
        for posto, campo in carta["campi"].items():
            if (esito := _pari(celle[j], campo)) is not None:
                voti.setdefault(posto, [0, 0, 0, 0])[3 if inventata and not esito else esito] += 1
    solo_uno = lambda p: p[0] in ("scadenza", "totale", *_DUE_MODI) or p[0] in ("dopo", "sotto") and (p[2] or " " in p[1])  # noqa: E731 - una riga sola basta se il posto ha un nome: «Partecipante:», «ha frequentato il corso»
    return {p: si for p, (no, parte, si, strane) in voti.items() if si and no * 3 <= si and strane < max(2, si + parte) and (si + parte >= 2 or not no and not strane and solo_uno(p))}


def _preso(carta: dict, posti: dict[tuple, int], tipo: str, esempi: list) -> tuple | None:
    """(il valore, com'e' scritto) di quella colonna in quel documento. None = non c'e', o due posti dicono due cose diverse. esempi: le caselle di quella colonna."""
    trovati = {}
    for p in posti:
        if not (campo := carta["campi"].get(p)):
            continue
        if p[0] in ("riga", "file") and tipo == "testo" and ((w := _parole(campo["testo"])) and all(x in _NON_NOMI or x in _LEGANO or x.isdigit() for x in w) or len(w) > 2 + max(len(e[1]) for e in esempi)
                                                             or any(c.isdigit() for c in campo["testo"]) and not any(any(x.isdigit() for x in e[1]) for e in esempi)):
            continue   # «PREVENTIVO» in cima, o un indirizzo: qui la ditta non e' nella prima riga
        if tipo in ("giorno", "numero"):
            if len(suoi := campo["giorni" if tipo == "giorno" else "numeri"]) == 1:
                trovati[next(iter(suoi))] = ""
        elif campo["testo"] and len(w := _parole(campo["testo"])) <= 12 and w:
            trovati.setdefault(tuple(sorted(w)), campo["testo"])
    return next(iter(trovati.items())) if len(trovati) == 1 else None


# ---- come si scrive una casella: come le altre della sua colonna

def _la_piu_usata(forme):
    forme = [f for f in forme if f]
    return collections.Counter(forme).most_common(1)[0][0] if forme else None


def _forma_del_giorno(v):
    t = str(v).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        return ("iso",)
    if m := re.fullmatch(r"(\d{1,2})([/.-])(\d{1,2})\2(\d{4}|\d{2})", t):
        return ("cifre", m[2], len(m[4]), len(m[1]) == 1 or len(m[3]) == 1)
    return ("parole", m[2][:1].isupper()) if (m := re.fullmatch(r"\d{1,2} ([^\W\d_]+) (\d{4})", t)) and liscio(m[1]) in _MESI else None


def _giorno_come(g: datetime.date, esempi: list) -> str:
    forme = [_forma_del_giorno(e) for e in esempi]
    forma = _la_piu_usata([f if not f or f[0] != "cifre" else f[:3] for f in forme]) or ("cifre", "/", 4)
    if forma[0] == "iso":
        return g.isoformat()
    if forma[0] == "parole":
        return f"{g.day} {_MESI[g.month - 1]} {g.year}"
    corti = any(f and f[0] == "cifre" and f[3] for f in forme)
    return forma[1].join((str(g.day) if corti else f"{g.day:02d}", str(g.month) if corti else f"{g.month:02d}", str(g.year)[-forma[2]:]))


_SOLDI_COME = re.compile(r"\s{0,3}(?P<a>€\s?|euro\s|eur\s)?(?P<n>\d{1,3}(?:\.\d{3})+|\d+)(?P<c>[.,]\d{1,2})?(?P<b>\s?€|\s?euro|\s?eur)?\s{0,3}", _I)


def _numero_come(n: float, esempi: list):
    if any(isinstance(e, (int, float)) for e in esempi):
        return int(n) if n == int(n) and not any(isinstance(e, float) and e != int(e) for e in esempi) else n
    forme = [m for e in esempi if (m := _SOLDI_COME.fullmatch(str(e)))]
    if not forme:
        return int(n) if n == int(n) else n
    punti = any("." in m["n"] for m in forme) or not any(len(m["n"]) > 3 for m in forme)
    virgola = _la_piu_usata([m["c"][0] if m["c"] else "" for m in forme]) or ("" if n == int(n) else ",")
    intero, resto = divmod(round(n * 100), 100)
    scritto = (f"{intero:,}".replace(",", ".") if punti and virgola != "." else str(intero)) + (f"{virgola}{resto:02d}" if virgola else "")
    return (_la_piu_usata([m["a"] for m in forme if m["a"]]) or "") * (sum(bool(m["a"]) for m in forme) * 2 > len(forme)) + scritto + (_la_piu_usata([m["b"] for m in forme if m["b"]]) or "") * (sum(bool(m["b"]) for m in forme) * 2 > len(forme))


def _prima_il_nome(v) -> bool | None:
    """«Marco Bruni» sì, «Bruni Marco» no. None = non si sa, o non e' una persona."""
    p = [liscio(x) in _NOMI for x in str(v).split()]
    return p[0] if 2 <= len(p) <= 3 and p[0] != p[-1] else None


def _col_nome_davanti(v: str, davanti: bool) -> str:
    p = v.split()
    if _prima_il_nome(v) in (None, davanti):
        return v
    return " ".join([p[-1], *p[:-1]] if davanti else [*p[1:], p[0]])


def _lettere(t: str) -> str:
    """Come sono scritte le parole: «PRIMO SOCCORSO», «primo soccorso», «Primo Soccorso», «Primo soccorso»."""
    lunghe = [p for p in re.findall(r"[^\W\d_]{3,}", str(t)) if liscio(p) not in _LEGANO]
    if not lunghe:
        return ""
    if all(p.isupper() for p in lunghe):
        return "GRANDI"
    if all(p.islower() for p in lunghe):
        return "piccole"
    return "Ogni Parola" if all(p[0].isupper() for p in lunghe) and len(lunghe) > 1 else "La prima" if lunghe[0][0].isupper() and all(p[1:].islower() for p in lunghe) else ""


def _testo_come(grezzo: str, esempi: list, davanti: bool | None) -> str:
    corto = re.sub(r"\s?\([^()]{0,60}\)\s*\Z", "", grezzo)
    t = " ".join((corto if corto.strip() and not any(re.search(r"\)\s*\Z", str(e)) for e in esempi) else grezzo).split()).strip(" .,;:")
    p = t.split()
    while len(p) > 1 and liscio(re.sub(r"['’].*", "", p[0]).strip(":;,.")) in _LEGANO and not p[0][:1].isupper():
        p = [p[0][2:], *p[1:]] if re.match(r"[ld]['’]\w", p[0], _I) else p[1:]
    t, come = " ".join(p), _la_piu_usata([_lettere(e) for e in esempi])
    suo = _lettere(t)
    if come == "piccole" and suo in ("GRANDI", "La prima", "Ogni Parola"):
        t = t.lower()
    elif come == "GRANDI":
        t = t.upper()
    elif suo in ("GRANDI", "piccole") and come in ("Ogni Parola", "La prima"):
        t = " ".join(x.lower() if n and liscio(x) in _LEGANO else x.capitalize() if len(x) > 3 or not n or not suo == "GRANDI" or liscio(x) not in _SIGLE else x.capitalize() for n, x in enumerate(t.split())) if come == "Ogni Parola" else t[:1].upper() + t[1:].lower()
    elif suo == "GRANDI":
        t = t.title()
    return _col_nome_davanti(t, davanti) if davanti is not None else t


# ---- quello che manca

_NOME_E_COGNOME = re.compile(r"\b[A-ZÀ-Þ][\w'’]{1,24}(?:[ \t]{1,3}[A-ZÀ-Þ][\w'’]{1,24}){1,3}")


def _d_altro(carta: dict, messe: list[dict], chiesto: str) -> bool:
    """Parla d'altro: una cosa che l'utente ha nominato («portoncino») sta in tutti quelli messi, e in questo no."""
    detti = {p[:6] for p in re.findall(r"[^\W\d_]{5,}", liscio(_NOME_E_COGNOME.sub(" ", chiesto[:6000])))}   # «firmato Ettore Salvi» no: e' un nome, non la cosa di cui si parla
    detti -= {m[:6] for m in _TEMPI.split("|")}   # «entro la fine di marzo»: un attestato senza «marzo» sembrava parlare d'altro (27/12/2026)
    di = lambda c: {p[:6] for r in c["insiemi"] for p in r if len(p) >= 5}  # noqa: E731
    return bool(len(messe) > 1 and detti & set.intersection(*map(di, messe)) - di(carta))


def guarda(stato: dict, chiesto: str, righe: list[list], cima: int, fine: int, oggi: datetime.date, che: str = "foglio") -> dict | None:
    """Confronta le righe del foglio (da cima + 1 a fine) coi documenti letti. None = va bene, o non si puo' sapere. Se no: {"manca": [(documento, la sua riga o None)], "troppe": [(riga, documento)], "righe": quelle giuste,
    "certo": ogni casella si legge, "storte": [(documento, com'era, com'e')]}. che = «lettera»: le righe sono quelle di un elenco dentro al testo (elenco_nella_lettera.py), e torna {documento: le sue caselle}."""
    si_puo, v = _tutti_o_quali(chiesto, oggi, che)
    if not si_puo:
        return None
    carte = [_carta(d, t, oggi) for d, t in _letti(stato)]
    dati, larga = [list(r) for r in righe[cima + 1:fine]], len(righe[0])
    if len(carte) < 3 or not 2 <= len(dati) <= RIGHE:
        return None
    celle = [[_casella(c) for c in r] for r in dati]
    in_fila = [j for j in range(larga) if all(r[j] == ("numero", i + 1) for i, r in enumerate(celle))]   # 1, 2, 3…
    vuote = [j for j in range(larga) if all(not r[j][0] for r in celle)]
    conta = [j for j in range(larga) if j not in in_fila and j not in vuote]
    di_chi, incerte, miste = _riconosci(celle, carte, conta)
    diversi = set(di_chi.values())
    if len(conta) < 2 or len(diversi) < 2 or len(di_chi) * 2 < len(dati):
        return None

    coppie = [(celle[i], carte[k]) for i, k in di_chi.items()]
    if che == "lettera":   # qui si impara solo dalle righe tutte giuste: di «Marco Bruni – antincendio – 12/02/2027» in quel documento l'antincendio non c'e'
        coppie = [(r, c) for r, c in coppie if all(_ci_sta(r[j], c) for j in conta)]
        if len({c["dove"] for _r, c in coppie}) < 2:
            return None
    tipo = [_la_piu_usata([c[j][0] for c, _k in coppie if c[j][0] != "conto"]) or "" for j in range(larga)]
    posti = {j: _da_dove(j, coppie) for j in conta if tipo[j]}
    di_nome = set()
    for j in conta if cima >= 0 else ():   # la colonna si chiama «Scadenza»: e' la scadenza del documento. Una riga con la data del corso al posto della scadenza insegnava a prendere quella, e la riga pronta di un altro attestato usciva sbagliata (un'AI vera, 26/12/2026)
        con = [(r, c) for r, c in coppie if ("scadenza",) in c["campi"]]
        giuste = sum(_pari(r[j], c["campi"]["scadenza",]) == 2 for r, c in con)
        if tipo[j] == "giorno" and _E_UNA_SCADENZA.search(liscio(str(righe[cima][j])[:60])) and che != "lettera" and giuste and giuste * 2 >= len(con) and len(con) * 3 >= len(coppie) * 2:
            posti[j], di_nome = {("scadenza",): max(2, giuste)}, di_nome | {j}
    di_prezzo = set()
    for j in conta if cima >= 0 and che != "lettera" else ():   # la colonna si chiama «Prezzo finito», e quasi tutte le righe hanno il totale del loro documento: un prezzo che li' non c'e' scritto e' inventato. Rifacendo un foglio giusto 2.150 e' diventato 1.950 (AI vera, 27/12/2026)
        con = [(r, c) for r, c in coppie if ("totale",) in c["campi"] and r[j][0] == "numero"]
        giuste = sum(_pari(r[j], c["campi"]["totale",]) == 2 for r, c in con)
        if tipo[j] == "numero" and _E_UN_PREZZO.search(liscio(str(righe[cima][j])[:60])) and giuste >= 2 and giuste * 2 > len(con) and len(con) * 3 >= len(coppie) * 2:
            posti[j] = {("totale",): giuste}
            di_prezzo.add(j)
    prese = [{j: p for j in conta if posti.get(j) and (p := _preso(c, posti[j], tipo[j], [x[j] for x, _k in coppie if x[j][0] == tipo[j]]))} for c in carte]
    sapute = [j for j in conta if posti.get(j)]
    if len(sapute) < 2 or len(sapute) * 3 < len(conta) * 2:
        return None   # le colonne non vengono dai documenti, o non si capisce da dove
    testi = [j for j in sapute if tipo[j] == "testo"]
    for j in testi:   # «primo soccorso, carrello elevatore» in una casella sola: una riga per persona, non per documento
        valori = {p[j][0] for p in prese if j in p}
        if any(c[j][0] == "testo" and len({v2 for v2 in valori if set(v2) <= set(c[j][1])}) > 1 for c in celle):
            return None
        detti = set(re.findall(r"[^\W\d_]{4,}", liscio(di_quale_documento.di(chiesto, che)[0] or chiesto)))
        if any(0 < sum(p in x for x in valori) < len(valori) for p in detti):   # «i corsi di primo soccorso»: ne ha scelti lui
            return None

    # Le righe com'erano, coi valori che nel documento non ci sono rimessi giusti, e senza i doppioni
    esempi = {j: [dati[i][j] for i, k in di_chi.items() if j in prese[k] and _pari(celle[i][j], {"testo": prese[k][j][1], "parole": None, "giorni": {prese[k][j][0]}, "numeri": {prese[k][j][0]}}) == 2] for j in sapute}
    davanti = {}
    for j in testi:
        modi = [x for i in di_chi if (x := _prima_il_nome(dati[i][j])) is not None]
        davanti[j] = None if not modi else False if _PRIMA_IL_COGNOME.search(liscio(chiesto)) else True if "nome e cognome" in liscio(chiesto) else sum(modi) * 2 >= len(modi)

    def scritta(k, j):
        valore, grezzo = prese[k][j]
        return _giorno_come(valore, esempi[j]) if tipo[j] == "giorno" else _numero_come(valore, esempi[j]) if tipo[j] == "numero" else _testo_come(grezzo, esempi[j] or [x[j] for x in dati], davanti[j])

    if che == "lettera":   # quelle che nella lettera sono gia' giuste, e quelle che si leggono con certezza
        return {**{carte[k]["dove"]: [str(dati[i][j]) for j in conta] for i, k in di_chi.items() if all(_ci_sta(celle[i][j], carte[k]) for j in conta)},
                **{c["dove"]: [str(scritta(k, j)) for j in conta] for k, c in enumerate(carte) if len(prese[k]) == len(conta)}}
    def di_un_altro(i, j, k):   # Denis Galli, 06/11/2026, «Carrello elevatore»: nel suo attestato c'e' «Lavori in quota», e il carrello e' di Marco (AI vera, 27/12/2026). «Uso carrello» per «Uso del carrello elevatore» invece e' un riassunto
        sue_ = set(re.findall(r"[^\W\d_]{4,}", liscio(str(dati[i][j]))))
        parole = lambda n: set(re.findall(r"[^\W\d_]{4,}", liscio(str(prese[n][j][1]))))  # noqa: E731
        return bool(sue_) and not sue_ & parole(k) and any(n != k and j in prese[n] and sue_ <= parole(n) for n in range(len(carte)))
    storte, sue = [], collections.defaultdict(list)
    for i, k in di_chi.items():
        for j in sapute:
            if j not in prese[k] or celle[i][j][0] in ("", "conto"):
                continue
            un_nome = tipo[j] == "testo" and all(p[:1].isupper() for p in re.findall(r"[^\W\d_]{3,}", str(dati[i][j])) if liscio(p) not in _LEGANO)
            if j in di_prezzo and celle[i][j][0] == "numero" and (not _ci_sta(celle[i][j], carte[k]) or _TUTTO_COMPRESO.search(liscio(str(righe[cima][j])[:60])) and ("totale",) in carte[k]["campi"] and _pari(celle[i][j], carte[k]["campi"]["totale",]) == 0) or j in di_nome and celle[i][j][0] == "giorno" and celle[i][j][1] != prese[k][j][0] or tipo[j] == celle[i][j][0] and (tipo[j] == "giorno" or un_nome or di_un_altro(i, j, k)) and not _ci_sta(celle[i][j], carte[k]) and max(posti[j].values()) >= 2 and not (   # un importo no: «1.200 più IVA» l'ha contato l'AI, e nel documento non c'e'
                    un_nome and _pari(celle[i][j], {"testo": prese[k][j][1], "parole": None}) == 1):
                storte.append((k, dati[i][j], scritta(k, j)))
                dati[i][j] = storte[-1][2]
            elif tipo[j] == "testo" and davanti[j] is not None:
                dati[i][j] = _col_nome_davanti(str(dati[i][j]), davanti[j])
        sue[k].append(i)
    doppie = set()
    for k, ii in sue.items():
        for i in ii[1:]:
            if [_casella(c) for j, c in enumerate(dati[i]) if j not in in_fila] != [_casella(c) for j, c in enumerate(dati[ii[0]]) if j not in in_fila]:
                return None   # di quel documento ci sono due righe diverse: non e' una riga per documento
            doppie.add(i)

    simili = [k for k in range(len(carte)) if len(prese[k]) >= max(2, -(-len(sapute) * 2 // 3))]   # dello stesso genere: quasi tutte le colonne ci sono anche li'
    # Lo stesso attestato scritto in un altro modo («Si attesta che MARCO BRUNI» invece di «Partecipante: Bruni Marco»): le righe che ci sono non dicono dove leggerlo, ma la carta e' la stessa, e la sua riga manca
    cima_di = lambda c: {re.sub(r"\d+", "#", liscio(r)) for r in c["righe"][:4]}  # noqa: E731
    note = [cima_di(carte[k]) for k in diversi]
    simili += [k for k in range(len(carte)) if k not in simili and k not in diversi and prese[k] and any(len(cima_di(carte[k]) & t) >= 3 for t in note)]
    miste = {i: ks for i, ks in miste.items() if all(k in simili for k in ks)}
    # «Denis Galli | uso del carrello elevatore | 06/11/2028»: il nome e' di uno, il corso di un altro, la data di nessuno. Passava per «forse e' una di queste tre», le tre non le segnalava, e la riga tornava indietro fra quelle giuste (AI vera, 27/12/2026)
    for i, ks in incerte.items() if len(sapute) >= 3 else ():
        piene = [j for j in sapute if celle[i][j][0] in ("giorno", "numero", "testo")]
        inventata = any(celle[i][j][0] in ("giorno", "numero") and celle[i][j][0] == tipo[j] and not any(_ci_sta(celle[i][j], c) for c in carte) for j in piene)
        if i not in miste and len(piene) >= 3 and inventata and not any(sum(_ci_sta(celle[i][j], c) for j in piene) > 1 for c in carte) and (suoi := [k for k in ks if k in simili and k not in diversi]) and len(suoi) <= 4:
            miste[i] = suoi
    forse = {k for i, ks in incerte.items() if i not in miste for k in ks}
    quando = {k: g for k in range(len(carte)) if (g := next(iter(carte[k]["campi"].get(("scadenza",), {}).get("giorni") or ()), None))}
    voluti = {d for d, _g in entro_quando.voluti(quando, v, oggi)} if v else set(range(len(carte)))
    forse |= {k for k, g in quando.items() if v and v["entro"] and not v["scaduti"] and g < oggi}   # «quelli che scadono entro marzo»: e quelli gia' scaduti? Non l'ha detto, e qui non si decide
    troppe = [(i, k) for i, k in di_chi.items() if k in quando and k not in voluti and k not in forse]
    messe = [prese[k] for k in diversi]
    ditta = next(iter(testi), None)
    piu_d_uno = ditta is not None and len({m[ditta][0] for m in messe if ditta in m}) < sum(ditta in m for m in messe)   # dello stesso ce n'e' gia' piu' d'uno: due corsi della stessa persona
    manca, certo = [], True
    for k in simili:
        if k in diversi or k in forse or k not in voluti or _d_altro(carte[k], [carte[x] for x in diversi], chiesto):
            continue
        uguali = [m for m in messe if all(j in m and m[j][0] == prese[k][j][0] for j in prese[k] if tipo[j] == "testo")]
        if any(all(j in m and m[j][0] == p[0] for j, p in prese[k].items()) for m in messe) or uguali and len([j for j in prese[k] if tipo[j] == "testo"]) > 1:
            continue   # la copia di uno che c'e' gia', o lo stesso rifatto: quale vale lo sa chi l'ha letto
        intera = len(prese[k]) == len(conta) and not (uguali and not piu_d_uno)
        certo = certo and intera
        manca.append((k, intera))
    miste = {i: ks for i, ks in miste.items() if all(k not in voluti or any(k == m for m, _i in manca) for k in ks) and any(k == m for k in ks for m, _i in manca)}   # la riga va via solo se al suo posto arrivano quelle dei suoi documenti
    sicuri = lambda k: any(p[0] not in ("riga", "file") and p in carte[k]["campi"] for j in prese[k] for p in posti[j])  # noqa: E731
    # Di ogni documento la sua riga, com'e' giusta: serve anche alla lettera che si scrive dopo. Una casella che li' non si legge vale solo se c'e' scritta davvero
    sicura = lambda k, j: j in prese[k] or bool(sue.get(k)) and _ci_sta(_casella(dati[sue[k][0]][j]), carte[k])  # noqa: E731
    stato["righe_dei_documenti"] = {carte[k]["dove"]: ([str(scritta(k, j)) if j in prese[k] else str(dati[sue[k][0]][j]) for j in sapute], quando[k]) for k in {*simili, *diversi} if k in quando and all(sicura(k, j) for j in sapute)}
    stato["non_c_entrano"] = {c["dove"] for k, c in enumerate(carte) if k not in diversi and (v and k in quando and k not in voluti or not sicuri(k))}   # il calendario dei corsi, i preventivi scaduti: gli altri controlli non li cercano nel foglio
    if not manca and not troppe and not storte:
        return None
    nuove = [r for i, r in enumerate(dati) if i not in doppie and i not in {x for x, _k in troppe} and i not in miste]
    for k, intera in manca:
        if intera:
            nuove.append([scritta(k, j) if j in prese[k] else "" for j in range(larga)])
    for j in in_fila:
        for n, r in enumerate(nuove, 1):
            r[j] = n
    chi = lambda k: " | ".join(str(scritta(k, j)) for j in sapute if j in prese[k])[:200]  # noqa: E731
    return {"manca": [(carte[k], chi(k), intera) for k, intera in manca], "troppe": [(carte[k], quando[k]) for _i, k in troppe], "storte": [(carte[k], prima, dopo) for k, prima, dopo in storte],
            "miste": [(" | ".join(str(c) for c in dati[i])[:200], [carte[k]["nome"] for k in ks]) for i, ks in miste.items()], "righe": nuove, "certo": certo, "quanti": len(nuove) + sum(not i for _k, i in manca)}


def _coi_totali(righe: list[list], cima: int, fine: int, nuove: list[list]) -> list[list] | None:
    """Tutto il foglio con le righe nuove, e i totali in fondo rifatti. None = un totale non si sa rifare."""
    fondo = copy.deepcopy(righe[fine:])
    for r in fondo:
        for j, c in enumerate(r):
            if isinstance(c, str) and (m := re.fullmatch(r"(=[A-Za-z.]{2,12}\([A-Z]{1,3}\d{1,5}:[A-Z]{1,3})(\d{1,5})(\)\s*)", c)):
                if int(m[2]) != fine:
                    return None
                r[j] = f"{m[1]}{cima + 1 + len(nuove)}{m[3]}"
            elif isinstance(c, str) and c.startswith("=") and re.search(r"\d", c):
                return None
            elif (n := _casella(c))[0] == "numero":
                somma = lambda rr, j=j: round(sum(x[1] for y in rr if (x := _casella(y[j]))[0] == "numero"), 2)  # noqa: E731
                if abs(somma(righe[cima + 1:fine]) - n[1]) > 0.01:
                    return None
                r[j] = _numero_come(somma(nuove), [x[j] for x in righe[cima + 1:fine]])
    return [*righe[:cima + 1], *nuove, *fondo]


def _racconta(g: dict) -> str:
    pezzi = []
    if g["manca"]:
        pezzi.append(("mancano le righe di " if len(g["manca"]) > 1 else "manca la riga di ") + "; ".join(f"«{c['nome']}» ({chi if intera else ' / '.join(c['righe'][:7])[:300]})" for c, chi, intera in g["manca"][:12]))
    if g["troppe"]:
        pezzi.append("non ci va " + ", ".join(f"«{c['nome']}» (scade il {d.strftime('%d/%m/%Y')})" for c, d in g["troppe"][:12]))
    if g["storte"]:
        pezzi.append("; ".join(f"in «{c['nome']}» non c'e' scritto «{str(prima)[:60]}» ma «{str(dopo)[:60]}»" for c, prima, dopo in g["storte"][:8]))
    if g.get("miste"):
        pezzi.append("; ".join(f"la riga «{riga}» " + (f"mescola due documenti, {' e '.join(f'«{n}»' for n in nomi)}: ognuno ha la sua riga" if len(nomi) == 2 else "non e' di nessun documento: toglila") for riga, nomi in g["miste"][:6]))
    return ". ".join(p[:1].upper() + p[1:] for p in pezzi)


def _titolo(argomenti: dict) -> str:
    return str(argomenti.get("titolo") or "Foglio")[:80]


_CALCOLA = re.compile(r"\b(?:calcol\w*|promemoria|avvis\w*|ricorda\w*|(?:giorn[oi]|settiman[ae]|mes[ei]|ann[oi]) (?:prima|dopo)|turni|rate|appuntament\w*|remind\w*)\b", re.I)


def date_mai_lette(stato: dict, chiesto: str, argomenti: dict, oggi: datetime.date) -> str:
    """Sette attestati letti, e nel foglio sette scadenze che non stavano in nessuno: se le era inventate (27/12/2026). Se la maggior parte delle date non e' ne' nei documenti ne' nella richiesta non si crea, e
    gli si rimette davanti che cosa c'e' scritto. Due volte al massimo; chi deve calcolarle («un promemoria un mese prima») no."""
    letti = _letti(stato)
    if len(letti) < 3 or stato.get("date_mai_lette", 0) >= 2 or _CALCOLA.search(chiesto[:6000]):
        return ""
    solo = lambda t: {g for r in str(t)[:60_000].splitlines()[:600] for _da, g, _f in numeri_in_ordine._date(r, oggi)}  # noqa: E731
    scritto = [str(argomenti.get("testo") or ""), *(" ".join(str(c) for c in r) for _n, rr in documenti._i_fogli("", copy.deepcopy(argomenti.get("fogli")), copy.deepcopy(argomenti.get("tabella")), None) for r in rr),
               *(str(p.get("testo") or "") for p in tabelle_scritte.parti(argomenti.get("sezioni"))[:60])]
    dette = solo("\n".join(scritto)) - {oggi}
    if len(dette) < 3:
        return ""
    vere = solo(chiesto).union(*(solo(t) for _d, t in letti), *({g} for _d, t in letti if (g := entro_quando.di(t, oggi))))
    false = sorted(dette - vere)
    if len(vere) < 2 or len(false) * 2 < len(dette) or len(false) < 2:
        return ""
    stato["date_mai_lette"] = stato.get("date_mai_lette", 0) + 1
    testi = "\n".join(f"- «{re.split(r'[\\/]', d)[-1]}»: {' / '.join(' '.join(r.split()) for r in t.splitlines() if r.strip())[:420]}" for d, t in letti[:20])
    return (f"NON CREATO: {len(false)} date su {len(dette)} non sono scritte in nessuno dei documenti letti (per esempio {', '.join(g.strftime('%d/%m/%Y') for g in false[:3])}). Non si inventa niente: rifai la chiamata "
            f"copiando persone, corsi, importi e date da qui.\n{testi}")


def nel_foglio(stato: dict, chiesto, argomenti: dict, oggi: datetime.date | None = None) -> tuple[dict, str, str]:
    """Prima di creare un Excel: (gli argomenti, la nota per l'AI, perche' non si crea ancora)."""
    chiesto, oggi = str(chiesto or ""), oggi or datetime.date.today()
    if no := date_mai_lette(stato, chiesto, argomenti, oggi):
        return argomenti, "", no
    if len(stato.get("documenti_letti") or {}) < 3 or documenti.SINONIMI.get(che := str(argomenti.get("formato") or "").strip().lower().lstrip("."), che) != "excel":
        return argomenti, stato.pop("nota_della_lettera", ""), ""
    fogli = [(n, r) for n, r in documenti._i_fogli(str(argomenti.get("titolo") or ""), copy.deepcopy(argomenti.get("fogli")), copy.deepcopy(argomenti.get("tabella")), argomenti.get("sezioni"))]
    if not (t := _tavola(fogli)):
        return argomenti, "", ""
    g = guarda(stato, chiesto, t["righe"], t["cima"], t["fine"], oggi)
    fuori = stato.setdefault("righe_senza_posto", {})
    if not g:
        fuori.pop(_titolo(argomenti), None)
        return argomenti, "", ""
    tutte = _coi_totali(t["righe"], t["cima"], t["fine"], g["righe"]) if g["certo"] else None
    giusta = {k: v for k, v in argomenti.items() if k not in ("tabella", "sezioni", "fogli")}
    if tutte:
        giusta["fogli"] = [{"nome": n, "righe": tutte if i == t["quale"] else r} for i, (n, r) in enumerate(fogli)]
        ordine_chiesto.nel_documento(giusta, chiesto)
        tutte = giusta["fogli"][t["quale"]]["righe"]
    if not stato.get("una_riga_detta"):
        stato["una_riga_detta"] = True
        pronta = json.dumps(giusta["fogli"], ensure_ascii=False) if tutte else ""
        return argomenti, "", (f"NON CREATO ANCORA: nel foglio ci vuole una riga per ogni documento, e {_racconta(g)[:1].lower()}{_racconta(g)[1:]}. "
                               + (f"Rifai la chiamata con queste righe, tutte e senza cambiarle: «fogli»: {pronta}" if 0 < len(pronta) < 9000 else f"In tutto sono {g['quanti']}: rifai la chiamata con tutte le righe, copiando da qui quelle che mancano."))
    if not tutte:
        fuori[_titolo(argomenti)] = [(c["nome"], chi) for c, chi, _i in g["manca"]]
        return argomenti, "", ""
    fuori.pop(_titolo(argomenti), None)
    stato.setdefault("scritti_davvero", []).append({"testo": "\n".join(" | ".join(str(c) for c in r) for r in tutte)[:60_000], "detto": "", "file": liscio(_titolo(argomenti)), "nuovo": False})
    stato["righe_dell_app"] = stato["scritti_davvero"][-1]["testo"]
    return giusta, f" ATTENZIONE, le righe che hai mandato non erano quelle dei documenti: {_racconta(g)}. Le ho corrette io, e nel foglio adesso c'e' questo: {json.dumps(tutte, ensure_ascii=False)[:6000]}. Quando ne parli all'utente parla di queste.", ""


def da_aggiungere(stato: dict, chiesto, a: dict, oggi: datetime.date | None = None) -> str:
    """Prima di aggiungere piu' righe a un foglio che c'e' gia'. "" = va bene, o non si sa. Una volta sola: chi resta fuori lo dice nessuno_fuori.py."""
    righe, chiesto, oggi = a.get("righe"), str(chiesto or ""), oggi or datetime.date.today()
    if a.get("che") != "aggiungi" or stato.get("una_riga_detta") or stato.get("lasciati_fuori") or not isinstance(righe, list) or len(righe) < 2 or len(stato.get("documenti_letti") or {}) < 3:
        return ""
    nomi = list(dict.fromkeys(str(k) for r in righe if isinstance(r, dict) for k in r))
    tabella = [nomi, *[[r.get(k, "") for k in nomi] for r in righe]] if nomi and all(isinstance(r, dict) for r in righe) else [[""] * max(len(r) for r in righe), *map(list, righe)] if all(isinstance(r, list) and r for r in righe) else None
    if not tabella or not 2 <= len(tabella[0]) <= COLONNE or len({len(r) for r in tabella}) != 1:
        return ""
    g = guarda(stato, chiesto, tabella, 0, len(tabella), oggi)
    if not g or not (g["manca"] or g["troppe"]):   # anche quelle di troppo: «con quelli ancora validi», e fra le righe c'erano i due preventivi scaduti (26/12/2026)
        return ""
    gia = [liscio(t) for t in (*map(str, stato.get("letti_pc") or ()), *(x["testo"] for x in stato.get("scritti_davvero") or ()))]
    suoi = [c["nome"] for c, _chi, _i in g["manca"]]
    # C'e' gia' nel foglio, o l'ha scritta prima: le sue parole stanno in una riga che non e' del documento
    if any(sum(all(p in r for p in _parole(x)) for x in chi.split(" | ")) >= 2 for _c, chi, _i in g["manca"] for t in gia if not any(liscio(n) in t[:400] for n in suoi) for r in t.splitlines()):
        return ""
    stato["una_riga_detta"] = True
    pronta = json.dumps([dict(zip(nomi, r)) for r in g["righe"]] if nomi else g["righe"], ensure_ascii=False)
    return (f"NON SCRITTO ANCORA: ci vuole una riga per ogni documento, e {_racconta(g)[:1].lower()}{_racconta(g)[1:]}. "
            + (f"Rifai la chiamata con queste righe, tutte e senza cambiarle: «righe»: {pronta}" if g["certo"] and len(pronta) < 9000 else "Rifai la chiamata con tutte le righe, copiando da qui quelle che mancano."))


def _e_nato(stato: dict, titolo: str) -> bool:
    """Quel file c'e' davvero: dopo questo controllo un altro puo' averlo fermato, e di un file che non c'e' non si dice che cosa gli manca."""
    nati = [str(k).split(" ", 1)[-1] for k in stato.get("creati_qui") or {}] + [re.split(r"[\\/]", str(x))[-1] for k, f in (stato.get("scritti_qui") or {}).items() for x in (k, f.get("file"))]
    return any(liscio(n)[:80] == liscio(titolo) or n == "None" and titolo in ("Foglio", "la lettera") for n in nati)


def verita(stato: dict, risposta) -> str:
    """In fondo alla risposta: il foglio, o la lettera, l'ha fatto, ma di qualche documento la riga non c'e', o ce n'e' una che non ci va. "" = va bene, o la risposta lo dice gia'."""
    detto, note = liscio(str(risposta or "")[:20_000]), []
    for dove, frase in (("righe_senza_posto", "queste righe non ci sono"), ("righe_di_troppo", "queste righe sono di troppo")):
        for titolo, chi in (stato.get(dove) or {}).items():
            mai = [(n, c.split(" | ")[0]) for n, c in chi if liscio(n) not in detto and not (c and all(p in detto for p in _parole(c.split(" | ")[0])))]
            if mai and len(note) < 2 and _e_nato(stato, titolo):
                note.append(f"Attenzione: in «{titolo}» {frase}: {', '.join(f'«{c} ({n})»' if c else f'«{n}»' for n, c in mai[:12])}.")
    return "\n\n".join(note)
