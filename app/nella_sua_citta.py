"""«Dimmi quali danno a Milano», e di cinema a Milano quel sito ne ha quattro: si leggono tutti e quattro, e lo fa l'app (30/12/2026).

Con un'AI vera, su ucicinemas.it: ha scritto «Milano» venti volte in una ricerca che non rispondeva, ha aperto l'elenco dei cinema e l'ha richiuso, e all'utente ha detto «apri il film che ti interessa e scegli il cinema di Milano».
- la pagina davanti non parla del suo posto, e una voce porta all'elenco delle sedi («Cinema», «I nostri negozi»): si apre quella;
- l'elenco delle sedi e' davanti: quelle del suo posto si aprono una per una e si leggono, tutte in una volta. Se ne ha detta una («Bicocca»), solo lei.
- il programma davanti e' di oggi, e lui ha detto «domani»: si preme quel giorno, qui e in ognuna.
Solo per chi vuole sapere una cosa che cambia da una sede all'altra (il programma di un cinema, gli orari e il telefono di un negozio), e solo nel posto che ha detto lui. Aprire e leggere non cambia niente, e nel dubbio non si fa:
resta all'AI. Sta sul server."""
from __future__ import annotations

import re

from . import al_posto_suo, cerca_bene, cerco_ancora, giorno_giusto, in_che_citta, lo_fa_jack, mai_cercato, pc_pagina, per_ognuno, programma_film

SEDI = 6   # quante se ne leggono in una volta: le altre le dice pc_ognuno, e le chiede l'AI
LI = 10   # su comingsoon: di venti capoluoghi guardati, in diciassette ci stanno tutti (31/12/2026)
_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio
_APRONO = ("link", "pulsante")
# Quello che cambia da un cinema all'altro. «Quali cinema ci sono a Milano?» no: la risposta e' l'elenco.
_UN_PROGRAMMA = re.compile(r"\b(?:film\w{0,3}|dann[oa]|fann[oa]|proiett\w{1,5}|proiezion\w|spettacol\w{1,2}|programm\w{1,8}|orar\w{1,2}|a che ora|che ore|quando|prezz\w{1,2}|quanto cost\w{1,4}|movies?|showtimes?|screening\w?|what time|how much|"
                           r"pelicul\w{1,3}|a que hora|cuanto|seances?|a quelle heure|combien|filme[ns]?|um wieviel uhr|wann|horarios?|que horas|quanto custa)\b", _I)
# Un treno, un volo, un pacco: l'elenco nomina la partenza e l'arrivo, e non e' una sede.
_UN_VIAGGIO = re.compile(r"\b(?:tren[oi]|vol[oi]|aere[oi]|aeroport\w{1,2}|bus|pullman|autobus|corriera|traghett\w{1,2}|nav[ei]|partenz\w|arriv\w{1,4}|andata|ritorno|viaggi\w{0,4}|spedi\w{1,8}|corrier[ei]|pacc(?:o|hi)|tratt[ae]|distanz\w|chilometr\w|km|meteo|previsioni|"
                         r"trains?|flights?|ferry|weather|shipping|vuelos?|zug|zuge|flug|vols?|voos?|trem)\b", _I)
_DAVANTI = (r"(?:(?:i|le|gli|tutt[ie]|nostr[ie]|scopri|trova|cerca|scegli|guarda|vedi|vai|elenco|lista|mappa|il|la|un|una|tuo|tua|tuoi|tue|ai|alle|dei|delle|al|alla|piu|vicin[oi]|cambia|seleziona|orari|find|choose|select|our|all|your|a|the|see|nuestros|todos|nos|tous|unsere|alle|"
            r"nossos|encuentra|trouvez|trouver|votre) ){0,5}")
_DOPO = r"(?: (?:e (?:orari|contatti|indirizzi|mappa)|in italia|italia|vicin[oi] a te|piu vicin[oi]|vicin[oi]|uci|the space|in sala|near you|near me))?"
_LE_SALE = re.compile(rf"{_DAVANTI}(?:cinemas?|sale(?: cinematografiche)?|sala|multisala|multiplex|cines|kinos?|theat(?:er|re)s?){_DOPO}", _I)
_LE_SEDI = re.compile(rf"{_DAVANTI}(?:negozi|negozio|punt[oi] vendita|sed[ei]|filial[ei]|agenzi[ae]|palestr[ae]|centri|store locator|stores?|store finder|shops?|branch(?:es)?|locations?|dove siamo|dove trovarci|trovaci|where we are|find us|tiendas?|sucursales|magasins?|agences?|"
                      rf"filialen?|standorte|lojas?|dove ci trovi){_DOPO}|(?:i|le) nostr[ie] (?:farmacie|ristoranti|supermercati|saloni|concessionarie|officine|biblioteche|showroom|cliniche|ambulatori|sportelli|uffici|hotel|scuole)", _I)
# Il sito di un cinema solo: gli orari sono li', e «Cinema» racconta la sala.
_HA_GIA_GLI_ORARI = re.compile(r"\b(?:programmazione|orari|spettacoli|showtimes|calendario|in programmazione|cartelera|horarios)\b", _I)
_UN_ORA = re.compile(r"\d{1,2}[:.]\d\d\b")
# «gio 31 dic», «giovedì 31 dicembre», «Thu 31», «31/12», «Domani»: il pulsante di un giorno, e nient'altro.
_SETTIMANA = ("lun mon", "mar tue", "mer wed", "gio thu", "ven fri", "sab sat", "dom sun")
_MESI = ("gen jan", "feb", "mar", "apr", "mag may", "giu jun", "lug jul", "ago aug", "set sep", "ott oct", "nov", "dic dec")
_UN_GIORNO = re.compile(r"(?:(?P<nome>lun|mar|mer|gio|ven|sab|dom|mon|tue|wed|thu|fri|sat|sun)[a-z]{0,8}[.,]? ?)?(?P<n>\d{1,2})(?:(?: |/|-|\.(?=\d\d?(?:\D|$))| di )(?P<mese>\d{1,2}|(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|dec)[a-z]{0,8}))?\.?(?:[ /.-]20\d\d)?(?: ?\(\d{1,3}(?: [a-z]{1,12})?\))?")
_PRIMA_IL_MESE = re.compile(r"\b(jan(?:uary)?|feb(?:ruary)?|march|(?:(?<=mon |tue |wed |thu |fri |sat |sun )|(?<=, ))mar|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?) (\d{1,2})\b(?!:)")   # «Thursday, December 31»; «martedì 8» e «mar 8» non sono marzo
_SOLO_IL_NOME = re.compile(r"(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day|lun|mar|mer|gio|ven|sab|dom|mon|tue|wed|thu|fri|sat|sun)\.?")   # sette giorni in fila, col nome e basta (30/12/2026)
_DOMANI = re.compile(r"(?P<q>domani|dopodomani|tomorrow)\b.{0,24}")
_E_QUESTO = re.compile(r"\((?:aperta|sei qui|selezionat[oa]|attiv[oa]|premuto)\b")
_DI_CONTORNO = frozenset("cinema cinemas film sale sala tutti tutte negozi negozio punti vendita sedi sede filiali orari programmazione a ad in di del della i le gli il la e the in all stores shops provincia citta".split())


def _nudo(nome) -> str:
    return " ".join(re.sub(r"[^\w' ]+", " ", _liscio(str(nome or ""))).split())


def _voci(stato: dict) -> dict[int, str]:
    """Quello che si puo' aprire nella pagina davanti: {numero: nome}. «Acquista a Milano» no."""
    davanti = (stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}
    return {n: str(v[1]) for n, v in davanti.items() if v[0] in _APRONO and 2 < len(str(v[1])) <= 160 and not al_posto_suo._FA_QUALCOSA.match(str(v[1]).strip())}


def _dove(stato: dict) -> tuple[str, str]:
    """(il nome del sito: «ucicinemas», l'indirizzo e il titolo della pagina, in parole). «?q=Milano» no: e' quello che ha scritto Jack nella ricerca."""
    casa, _, resto = str((stato.get("dove_pc") or {}).get(stato.get("elenco_davanti")) or "").partition("//")[2].partition("/")
    pezzi = casa.lower().split(".")
    return pezzi[-2] if len(pezzi) > 1 else "", _nudo(re.sub(r"[-_/+%.]+", " ", re.sub(r"[?#].*", "", resto))) + " " + _nudo((stato.get("titoli_pc") or [""])[-1])


def _parole(testo) -> set[str]:
    return set(re.findall(r"[^\W\d_]{4,}", _nudo(testo)))


def _di_quale(voci: list[str], sue: set[str], posti: set[str]) -> list[str]:
    """«Bicocca»: le voci che hanno una parola sua, che non sta in tutte le altre («UCI Cinemas») e non e' il posto. [] = non ne ha detta nessuna."""
    parole = {v: _parole(v) for v in voci}
    volte = lambda p: sum(p in x for x in parole.values())  # noqa: E731
    return [v for v, x in parole.items() if any(p in sue and p not in posti and volte(p) < min(3, len(voci)) for p in x)] if len(voci) > 1 else []


def _per_nome(voci: list[str], vuole: str, sito: str, posti: set[str]) -> list[str]:
    """«All'UCI Roma Est», «a Porta di Roma»: le voci dette col loro nome intero, comunque sia attaccato («RomaEst»). «Est» e' troppo corta per riconoscerla da sola, e si leggevano tutte e quattro (30/12/2026)."""
    dette, fuori = _nudo(vuole).split()[:600], []
    for v in voci:
        nome = _nudo(v.partition("|")[0]).split()
        while nome and (nome[0] in sito or nome[0] in _DI_CONTORNO):
            nome.pop(0)
        if len(uno := "".join(nome)) > 4 and uno not in posti and any(uno.startswith(p) and "".join(dette[i:j]) == uno for i, p in enumerate(dette) for j in range(i + 1, i + len(nome) + 2)):
            fuori.append(v)
    return fuori


def _tagliato(stato: dict) -> bool:
    """L'elenco di questa pagina e' piu' lungo di quello che si e' visto: quelle del suo posto possono stare in fondo."""
    qui = str((stato.get("dove_pc") or {}).get(stato.get("elenco_davanti")) or "-")
    visto = next((t for t in reversed([str(t)[:80_000] for t in (stato.get("letti_pc") or [])[-8:]]) if t.lstrip().startswith("Browser di Jack") and qui[:100] in t[:900]), "")
    return per_ognuno._TAGLIATO in visto


def _una_catena(voci: list[str]) -> bool:
    """«Verdolini Aurora | Milano», «Verdolini Centro | Lecce»: cominciano uguale, o sono i nomi dei posti e basta."""
    nomi = [_nudo(v) for v in dict.fromkeys(voci)]
    prime = [n.split()[0] for n in nomi if n]
    return bool(prime) and (max(prime.count(p) for p in set(prime)) * 10 >= len(prime) * 6 or sum(len(n.split()) <= 2 for n in nomi) * 10 >= len(nomi) * 6)


def _e_del_giorno(nome: str, giorno) -> bool | None:
    """Il pulsante di quel giorno (True), di un altro (False), o di un'altra cosa (None)."""
    nome = " ".join(_liscio(nome).split())
    if m := _DOMANI.fullmatch(nome):
        return (giorno - cerca_bene.oggi_da_lui()).days == (2 if m["q"] == "dopodomani" else 1)
    if m := _SOLO_IL_NOME.fullmatch(nome):
        return (giorno - cerca_bene.oggi_da_lui()).days <= 6 and nome[:3] in _SETTIMANA[giorno.weekday()]
    nome = _PRIMA_IL_MESE.sub(r"\2 \1", nome)
    if not (m := _UN_GIORNO.fullmatch(nome)) or not (m["nome"] or m["mese"]):
        return False if re.fullmatch(r"(?:oggi|today)\b.{0,24}", nome) else None
    if m["nome"] and m["nome"] not in _SETTIMANA[giorno.weekday()] or int(m["n"]) != giorno.day:
        return False
    return not m["mese"] or (int(m["mese"]) == giorno.month if m["mese"].isdigit() else m["mese"][:3] in _MESI[giorno.month - 1])


def scegli_il_giorno(stato: dict) -> tuple[str, dict] | None:
    """Il programma che c'e' davanti e' di oggi, e lui ne vuole un altro: il pulsante di quel giorno. None = va bene com'e', o non c'e'."""
    chi, sue = stato.get("elenco_davanti") or ("", "", ""), programma_film._sue(stato)
    giorni = programma_film.che_giorni(sue)
    if chi[0] != "browser" or len(giorni) != 1 or giorni[0] <= cerca_bene.oggi_da_lui() or "pc_browser_clicca" not in str(stato.get("nomi_attivi") or "") or not _del_cinema(stato, _liscio(sue)):
        return None
    pagina = re.sub(r"[?#].*", "", str((stato.get("dove_pc") or {}).get(chi) or ""))
    righe, fatte = (stato.get("righe_pc") or {}).get(chi) or {}, stato.setdefault("della_citta", set())
    di = {n: (si, str(v[1])) for n, v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).items() if v[0] in (*_APRONO, "scheda") and (si := _e_del_giorno(str(v[1]), giorni[0])) is not None}
    suo = next((n for n, (si, _v) in di.items() if si), None)
    if suo is None or len(di) < 2 or ("giorno", pagina) in fatte or _E_QUESTO.search(_liscio(str(righe.get(suo) or ""))):
        return None
    fatte.add(("giorno", pagina))
    return "pc_browser_clicca", {"mano": int(chi[2]) if str(chi[2]).isdigit() else 1, "numero": suo, "nome": di[suo][1], "spiegazione": f"Guardo {giorno_giusto.dice(giorni[0])}"}


def _del_cinema(stato: dict, vuole: str) -> bool:
    """Parla di film, o il sito e' di un cinema."""
    return bool(in_che_citta._FILM.search(vuole) or re.search(r"cinem|kino|movie|multisal|multiplex", " ".join(_dove(stato)[:1])))


def _porta_alle_sedi(voce: str, sito: str, film: bool) -> bool:
    """«Cinema», «I nostri negozi», «Sedi cinema Cinelandia» su cinelandia.it."""
    parole = _nudo(voce).split()
    senza = [p for p in parole if len(p) < 3 or p not in sito]
    forme = {" ".join(x) for x in (parole, senza, [p for p in senza if p not in ("cinema", "cinemas")]) if x}
    return any(_LE_SEDI.fullmatch(f) or film and _LE_SALE.fullmatch(f) for f in forme)


# comingsoon.it, la pagina di una citta': «3 Cinema a Pescara», e sotto i loro nomi. Li' gli orari stanno nella pagina di ogni cinema. Ci si arriva quando MYmovies non ha ancora i film del giorno, o il sito che voleva lui non fa entrare
# Jack: con un'AI vera, «gli orari non sono scritti su quella pagina: prova a cercare sul sito del cinema» (Pescara), e venticinque domande all'AI per aprirne uno (The Space, Bologna; computer veri, 31/12/2026).
_CITTA_LI = re.compile(r"//(?:www\.)?comingsoon\.it/cinema/[\w-]+/?$")
_QUANTI_LI = re.compile(r"(\d{1,3}) Cinema a (\S.{1,49})")
_UNA_RIGA_LI = re.compile(r"(?m)^\s{0,9}\d{1,3} Cinema a \S.{1,49}$")   # una riga intera: nell'elenco dei pulsanti c'e' «Cinema a Pescara (di: 3 Circus … 1 Cinema a Montesilvano The Spa)», e sembrava di averla gia' letta (computer vero, 31/12/2026)


def _la_citta_letta(stato: dict, pagina: str) -> str:
    return next((str(t)[:20_000] for t in reversed(stato.get("letti_pc") or ()) if pagina.rstrip("/") in str(t)[:900] and _UNA_RIGA_LI.search(str(t)[:20_000])), "")


def _su_comingsoon(letta: str, posti: set[str], vuole: str, al_massimo: int = LI) -> list[str]:
    """I cinema da aprire: quello che ha detto lui («su thespacecinema.it, a Bologna»), se no tutti quelli della citta', con la provincia se in tutto sono pochi. [] = sono troppi."""
    righe, suoi, intorno = [" ".join(r.split()) for r in letta.split("\n")], [], []
    for i, r in enumerate(righe):
        if m := _QUANTI_LI.fullmatch(r):
            (suoi if in_che_citta._posti(m[2]) & posti else intorno).extend(x for x in righe[i + 1:i + 1 + int(m[1])] if x and len(x) <= 80 and not _QUANTI_LI.fullmatch(x))
    attaccate = "".join(_nudo(vuole).split())
    di_nome = [v for v in dict.fromkeys(suoi) if len(uno := "".join(p for p in _nudo(v).split() if p not in posti)) > 5 and uno in attaccate]
    if di_nome or not suoi:
        return di_nome[:1]
    detto = _di_quale(list(dict.fromkeys(suoi)), _parole(vuole), posti | _DI_CONTORNO)
    tutti = detto or (list(dict.fromkeys(suoi + intorno)) if len(suoi + intorno) <= SEDI else list(dict.fromkeys(suoi)))
    return tutti if len(tutti) <= al_massimo else []


def adesso(stato: dict) -> tuple[str, dict] | None:
    """Il passo che porta alle sedi del suo posto, o che le legge. None = resta all'AI."""
    chi, attivi = stato.get("elenco_davanti") or ("", "", ""), str(stato.get("nomi_attivi") or "")
    if (chi[0] != "browser" or "pc_browser_clicca" not in attivi or stato.get("vocale") or stato.get("ognuno_letti") or any(stato.get("azienda") or ()) or (stato.get("moduli_a_meta") or {}).get(str(chi[2]))
            or cerca_bene._MOTORI.match(re.sub(r"(?i)^https?://", "", str((stato.get("dove_pc") or {}).get(chi) or "")))):   # i risultati di un motore di ricerca non sono le sedi di nessuno
        return None
    detto, prima = map(in_che_citta._staccate, mai_cercato._richieste(stato))   # «RomaEst» e' a Roma
    vuole = _liscio(f"{prima}\n{detto}"[:4000])
    posti, film = in_che_citta._posti(detto) or in_che_citta._posti(prima), _del_cinema(stato, vuole)
    if film and _UN_PROGRAMMA.search(vuole) and lo_fa_jack._cerca_e_basta(stato) and (giorno := scegli_il_giorno(stato)):
        return giorno
    if not 1 <= len(posti) <= 2 or _UN_VIAGGIO.search(vuole) or not lo_fa_jack._cerca_e_basta(stato) or not (_UN_PROGRAMMA.search(vuole) if film else any(d.parola in ("orari", "telefono", "indirizzo") and d.chiede.search(vuole) for d in cerco_ancora._DATI)):
        return None
    fatte, mano, voci = stato.setdefault("della_citta", set()), int(chi[2]) if str(chi[2]).isdigit() else 1, _voci(stato)
    (sito, qui), aperte, dette = _dove(stato), stato.get("premuti") or (), _parole(vuole)
    clicca = lambda v: ("pc_browser_clicca", {"mano": mano, "numero": next(n for n, x in voci.items() if x == v), "nome": v, "spiegazione": f"Apro {v[:40]}"})  # noqa: E731
    di = {n: p for n, v in voci.items() if (p := in_che_citta._posti(v))}
    sue = list(dict.fromkeys(voci[n] for n, p in di.items() if p & posti))
    ci_siamo = any(re.search(rf"\b{re.escape(p)}\b", qui) for p in posti)
    della_casa = [v for v in sue if (p := _nudo(v).split()) and len(p[0]) > 2 and p[0] in sito]   # «UCI Cinemas Bicocca | Milano», su ucicinemas.it
    pagina = re.sub(r"[?#].*", "", str((stato.get("dove_pc") or {}).get(chi) or ""))
    if (film and ci_siamo and (("quante", 1) in fatte or "citta" in fatte and len(della_casa) < 2) and ("letta", pagina) not in fatte and "pc_browser_leggi" in attivi
            and not any(u == pagina for u, _n in stato.get("programmi") or ())):   # l'ha aperta l'app, ed e' una sola: gli orari stanno piu' giu' delle prime righe, e la legge subito (31/12/2026)
        fatte.add(("letta", pagina))
        return "pc_browser_leggi", {"mano": mano, "spiegazione": "Leggo gli orari"}
    if film and ci_siamo and "lette" not in fatte and _CITTA_LI.search(pagina) and all(g == cerca_bene.oggi_da_lui() for g in programma_film.che_giorni(programma_film._sue(stato))):   # li' danno solo quelli di oggi
        if not (letta := _la_citta_letta(stato, pagina)) and ("letta", pagina) not in fatte and "pc_browser_leggi" in attivi and any(_nudo(v).startswith("cinema a ") for v in voci.values()):
            fatte.add(("letta", pagina))
            return "pc_browser_leggi", {"mano": mano, "spiegazione": "Leggo quali cinema ci sono"}
        if (li := _su_comingsoon(letta, posti, vuole)) and sum(v in voci.values() for v in li) * 2 > len(li) and (len(li) == 1 or per_ognuno.NOME in attivi):   # in una pagina lunga l'elenco dei pulsanti finisce prima: quelli che mancano li cerca pc_ognuno per nome
            fatte |= {"lette", ("quante", len(li))}
            for chiave in [k for k in stato.get("programmi") or () if "mymovies.it" in str(k[0])]:   # quello che aveva MYmovies a quest'ora era a meta': qui ci sono tutti
                stato["programmi"].pop(chiave)
            return clicca(li[0]) if len(li) == 1 else (per_ognuno.NOME, {"dove": "browser", "mano": mano, "fai": "leggi", "voci": li, "al_massimo": LI, "spiegazione": "Guardo gli orari di ogni cinema"})
    if ci_siamo and (_parole(qui) - posti - {p for p in _parole(qui) if p in sito}) & (dette - _parole("cinema film programmazione orari negozi")):   # e' la pagina di quella che ha detto lui: «Bicocca | Milano»
        return None
    elenco = len(di) >= 4 and len(set().union(*di.values())) >= 3
    if elenco and not ci_siamo or len(della_casa) > (1 if ci_siamo else 0):
        if "lette" in fatte or not film and not in_che_citta._CAMBIA.search(vuole) and not _una_catena([voci[n] for n in di]):
            return None
        if elenco and "cercate" not in fatte and "pc_browser_elementi" in attivi and _tagliato(stato):
            fatte.add("cercate")
            dove = next((m[0] for m in in_che_citta._PAROLA.finditer(f"{detto}\n{prima}") if _liscio(m[0]) in posti), "") or sorted(posti)[0].capitalize()   # «in Milan»: nel sito e' «Milano»
            return "pc_browser_elementi", {"mano": mano, "cerca": dove, "spiegazione": f"Cerco {dove}"}
        sue = (della_casa if ci_siamo else sue) or sue
        solo_il_posto = [v for v in sue if not set(re.sub(r"\d+", " ", _nudo(v)).split()) - posti - _DI_CONTORNO]
        if len(solo_il_posto) == len(sue):   # un elenco di citta': «Milano», «Roma», «Torino»
            if "citta" in fatte or not sue or ci_siamo or pc_pagina.corto(sue[0]) in aperte:
                return None
            fatte.add("citta")
            return clicca(sue[0])
        sue = [v for v in sue if v not in solo_il_posto]
        sue = [v for v in _per_nome(sue, vuole, sito, posti) or _di_quale(sue, dette, posti) or sue if pc_pagina.corto(v) not in aperte]
        if not sue or len(sue) > (SEDI * 3 if film else 3) or len(sue) > 1 and (per_ognuno.NOME not in attivi or film and len(programma_film.che_giorni(programma_film._sue(stato))) > 1):
            return None
        fatte |= {"lette", ("quante", len(sue))}
        return clicca(sue[0]) if len(sue) == 1 else (per_ognuno.NOME, {"dove": "browser", "mano": mano, "fai": "leggi", "voci": sue, "al_massimo": SEDI, "spiegazione": f"Guardo tutte quelle di {' e '.join(sorted(p.capitalize() for p in posti))}"})
    if "sedi" in fatte or ci_siamo or sue or sum(bool(_UN_ORA.match(v)) for v in voci.values()) >= 3:
        return None
    porta = next((v for v in voci.values() if _porta_alle_sedi(v, sito, film) and pc_pagina.corto(v) not in aperte), None)
    if not porta or film and len(_nudo(porta).split()) == 1 and any(_HA_GIA_GLI_ORARI.search(_nudo(v)) for v in voci.values()):
        return None
    fatte.add("sedi")
    return clicca(porta)
