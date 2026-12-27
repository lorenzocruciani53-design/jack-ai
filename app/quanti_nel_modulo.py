"""Quante persone, nel modulo che ha davanti (26/12/2026): chi_viene.py sa contare, qui ci sono la pagina, le parole dell'utente e quello che il sito ha gia' detto.

Il treno storico, con un'AI vera: la regola («dai 13 anni in su: adulti») stava nella pagina «Biglietti», e nessuno l'ha aperta. Il sito l'ha ripetuta rifiutando il modulo, e l'AI ha aggiunto il tredicenne agli adulti
senza accorgersi che c'era gia': cinque posti per quattro persone, e «prenotazione completata». Scrivere in un campo non manda niente a nessuno: quello che parte l'utente lo vede e lo conferma, come sempre.

tariffe():       e' comparso il modulo, ancora vuoto, e la regola delle eta' non si sa: la pagina coi prezzi la guarda l'app, una volta per sito, e i numeri li da' gia' contati;
da_mettere():    sta per premere «Prenota»: i campi da correggere;
dopo_il_no():    il sito ha rifiutato e dice la regola: si rifa' il conto. Se rifiuta proprio questi numeri, non si toccano piu';
verita():        e' partito per piu' persone, o per meno, di quelle che ha detto l'utente: glielo si dice, e lo fa correggere lui. Una seconda volta non si prenota mai."""
from __future__ import annotations

import re
from itertools import islice

from . import chi_viene, elenco_visto, estranei, ha_risposto, pc_pagina

_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO", "L'utente NON")
_QUI = re.compile(r"(?:Browser di Jack, mano \d{1,3}|Mano \d{1,3}): «[^»\n]{0,300}» \((https?://[^\s)]{1,400})\)")
_DICE = re.compile(r"NON ACCETTATO: [^\n]{1,300}Dice:\n((?:· [^\n]*\n){1,40})")
_PARLA = re.compile(r"\b(?:adult\w*|ragazz\w*|bambin\w*|bimb\w*|minor[ei]\w*|neonat\w*|eta|anni|person[ae]|ospit[ei]|copert[oi]|partecipant[ei]|passegger[oi]|viaggiator[ei]|child(?:ren)?|kids?|infants?|ages?|aged|years|guests?|people|passengers?)\b")
_IN_PARCHEGGIO = re.compile(r"\b(?:parcheggi\w*|sosta|garage|autorimess\w*|posto (?:auto|moto|barca|camper)|parking|camper|piazzol\w*|ormegg\w*|campeggi\w*)\b|sosta|parking|parchegg")   # li' «Posti» sono le macchine
_SOLO_POSTI = re.compile(r"\W*(?:(?:n|nr|num|numero|quanti|number of|how many)\W{0,3})?(?:di\s)?(?:posti|seats)\W*")
_SOLO_IL_NO = re.compile(r"(?:[\w']+\s){0,5}non (?:e'?|sono|risulta(?:no)?) (?:ancora )?(?:stat\w (?:ancora )?)?(?:prenotat|registrat|confermat|riservat|salvat)\w|(?:[\w']+\s){0,5}(?:is|are|was|were|has|have) not (?:yet )?(?:been )?(?:booked|reserved|confirmed|registered|saved)(?: yet)?")
CERCA = re.compile(r"(?i)^(?:cerca|trova|verifica|controlla|vedi|mostra|aggiorna|modifica (?:la )?ricerca|search|find|check|show|see|update)\b(?!.{0,30}\b(?:sito|site|website)\b)")   # «Verifica disponibilità»: il prezzo dipende da quanti sono
_TARIFFE = (re.compile(r"(?:(?:le|i|nostre|nostri)\s)?(?:tariffe|prezzi|listino|riduzioni|costi|prices?|pricing|fares?|rates|admission)(?:\s(?:e|and|&|per|dei|delle|di|for)\s.{1,40}|\s(?:prezzi|biglietti|ingresso|bambini|ragazzi|ridott[ei]))?"),
            re.compile(r"(?:(?:i|nostri)\s)?(?:biglietti|biglietteria|tickets?)(?:\s(?:e|and|&)\s(?:tariffe|prezzi|orari|riduzioni|abbonamenti|prices|fares))?"),
            re.compile(r"(?:orari|info|informazioni|orari e info)(?:\se|,|\sand)?\s(?:prezzi|tariffe|biglietti|prices|fares)|quanto (?:costa|si paga)\b.{0,30}|how much\b.{0,30}"),
            re.compile(r"regolamento|condizioni(?: di (?:viaggio|trasporto|vendita))?|domande frequenti|faq|terms(?: and conditions)?"))
_QUANTI_ANNI = re.compile(r"\b(?:quant\w+ anni|eta|how old|ages?)\b[^.!?]{0,120}\?")
_CHIEDE_ALTRO = re.compile(r"\b(?:prenot|compr|cerc|trov|apr|ordin|iscriv|registr|cancell|annull|book|order|buy|find|open|search|cancel)\w*|\b(?:vai|andiamo|fammi|mi fai|potresti|puoi|vorrei|voglio|volevo|mi serve|go to|can you|could you|i want|i need)\b|\w\.[a-z]{2,6}\b")


def _host(indirizzo) -> str:
    """trenostorico-verdolini.test, anche per prenota.trenostorico-verdolini.test."""
    host = re.sub(r"^https?://|[/:?#].*$", "", str(indirizzo or "").strip().lower())
    pezzi = host.split(".")
    if len(pezzi) < 3 or re.fullmatch(r"[\d.]+", host):
        return host
    return ".".join(pezzi[-3 if len(pezzi[-1]) == 2 and len(pezzi[-2]) <= 3 else -2:])


def _sito(stato: dict, a: dict) -> str:
    mano = str((a or {}).get("mano") or 1)
    return _host((stato.get("browser_dove") or {}).get(mano) or (stato.get("pagina_di") or {}).get(mano) or "")


# ---------------------------------------------------------------- chi viene

def _risposte(prima: list, adesso: str) -> list[tuple[str, str]]:
    """Quello che l'utente ha scritto dopo la richiesta vera, ognuno con la domanda di Jack che aveva davanti: [(domanda, risposta)]."""
    vera, fila = estranei._richiesta_vera(prima), [*prima, ("user", adesso)]
    k = max((i for i, (x, t) in enumerate(prima) if x == "user" and t == vera), default=len(fila))
    return [(next((t for x, t in reversed(fila[:i]) if x != "user"), ""), t) for i, (x, t) in enumerate(fila) if i > k and x == "user"]


def _della_tappa(stato: dict, detto: str, gente: list | None) -> list | None:
    """Un lavoro a tappe: «un tavolo per 4» sta nella tappa del tavolo, e in quella dopo («i biglietti del treno») non vale. gente: chi viene, letto in tutta la richiesta."""
    tappe, questa = stato.get("tappe") or {}, stato.get("chiesto")
    if not stato.get("richiesta_intera") or not tappe.get("tutte") or not isinstance(questa, str) or questa == detto:
        return gente
    if tappe.get("ripreso") and chi_viene.ne_parla(tappe["ripreso"]):   # «sì, ma siamo in 5»
        return chi_viene.persone(tappe["ripreso"])
    if sua := chi_viene.persone(questa):
        return (gente if len(gente) == len(sua) else None) if gente else None if chi_viene.ci_ripensa(detto.replace(questa, " . ", 1)) else sua
    return gente if gente and (chi_viene.per_tutto(detto) or not any(chi_viene.persone(x.get("fai")) for x in tappe["tutte"])) else None


def chi(stato: dict) -> list | None:
    """Chi viene, con le sole parole dell'utente. None = non lo dice, o Jack gli ha appena chiesto conferma per un altro numero di persone, e lui ha detto si'."""
    detto, adesso, prima = estranei.chiesto_da_lui(stato), estranei._richiesta(stato), [(x, t) for x, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    gente, risposte, ultimo = _della_tappa(stato, detto, chi_viene.persone(detto)), _risposte(prima, adesso) if detto != adesso else [], next((t for x, t in reversed(prima) if x != "user"), "")
    if gente is None and not risposte and ultimo and "?" in ultimo[-400:] and not stato.get("richiesta_intera") and not _PARLA.search(pc_pagina.piano(detto)) and not _CHIEDE_ALTRO.search(pc_pagina.piano(detto)):
        gente, risposte = chi_viene.persone(estranei._richiesta_vera(prima)[-3000:]), _risposte(prima, adesso)   # «il nome è Dario Lupi e il telefono 333 5550142»: risponde a una domanda di Jack, e chi viene l'aveva detto prima
    lo_dice_adesso = False
    for domanda, risposta in risposte:
        if (eta := chi_viene.solo_eta(risposta)) and _QUANTI_ANNI.search(pc_pagina.piano(domanda[-600:])):   # «Quanti anni hanno i ragazzi?» «9 e 13»
            senza = [k for k, p in enumerate(gente or []) if p.eta is None and p.minore is not False]
            gente = [p._replace(eta=eta[senza.index(k)], minore=eta[senza.index(k)] < 18) if k in senza else p for k, p in enumerate(gente)] if gente and len(senza) == len(eta) else None
        elif lo_dice_adesso := chi_viene.ne_parla(risposta):   # «Prenoto per 4?» «no, in 5»; «sì, ma senza mia moglie»: vale quello che ha detto adesso, se basta da solo
            gente = chi_viene.persone(risposta)
    if gente and not lo_dice_adesso and ultimo and (altri := chi_viene.persone(ultimo[-1500:])) and len(altri) != len(gente):
        return None
    return gente


# ---------------------------------------------------------------- le regole di questo sito

_UN_MASSIMO = re.compile(r"\b(?:massimo|max|fino a|non piu di|al massimo|maximum|max|up to|no more than|at most)\s(?:di\s|of\s)?(\d{1,2})\s(?:persone|posti|bigliett\w|ospiti|copert\w|partecipanti|passeggeri|people|guests|tickets|seats|persons)\b")
_CON_UN_ETA = re.compile(r"(?<![\d.,:/€$£-])\d{1,2}(?!\d|[.,:]\d|\s?(?:€|\$|£|euro?\b|%))")
_TITOLO_PREZZI = re.compile(r"\b(?:tariff\w+|prezz[oi]|bigliett\w+|ingress[oi]|listino|costi|prices?|fares?|tickets?|admission|rates)\b")
_SOLO_UN_PREZZO = re.compile(r"\W{0,9}(?:(?:ingresso|biglietto|entrata)\s)?(?:gratis|gratuit[oaie]|free|omaggio|(?:€|\$|£)\s?\d{1,4}(?:[.,]\d{1,2})?|\d{1,4}(?:[.,]\d{1,2})?\s?(?:€|\$|£|euro?|eur)|-?\s?\d{1,2}\s?%)\W{0,9}")


def _con_vicino(righe: list[str], cosa: tuple | None) -> list[str]:
    """Le righe con un numero, lette come chi guarda la pagina: «Ragazzi», «4-12 anni» e «8 €» una sotto l'altra sono una cosa sola, e quello che sta sotto «Miniclub» o «Menù» parla d'altro."""
    fuori, piani = [], {}

    def p(k: int) -> str:
        return piani[k] if k in piani else piani.setdefault(k, pc_pagina.piano(righe[k][:80]))

    for i in [k for k, r in enumerate(righe) if _CON_UN_ETA.search(r)][:300]:
        r = righe[i]
        for k in range(i - 1, max(-1, i - 5), -1):
            if _TITOLO_PREZZI.search(p(k)):
                break
            if cosa is not None and not re.search(r"\d", righe[k]) and chi_viene.parla_d_altro(p(k), cosa):
                r = ""
                break
        if r and i and len(r) < 60 and len(righe[i - 1]) < 40 and not re.search(r"\d", righe[i - 1]) and not chi_viene._VOCE.search(p(i)) and chi_viene._VOCE.search(p(i - 1)) and chi_viene._campo(righe[i - 1], "").tipo:
            r = f"{righe[i - 1]}: {r}"
        if r and len(r) < 100 and i + 1 < len(righe) and _SOLO_UN_PREZZO.fullmatch(p(i + 1)):
            r = f"{r}: {righe[i + 1]}"
        if r:
            fuori.append(r)
    return fuori


def _pagina_d_altro(testa: str, cosa: tuple | None) -> bool:
    """La pagina intera parla d'altro: «Miniclub - Hotel Verdolini», /servizi/animazione."""
    titolo, strada = re.search(r"«([^»]*)»", testa), re.search(r"https?://[^/\s)]+([^\s)?#]*)", testa)
    return cosa is not None and (chi_viene.parla_d_altro(re.sub(r"[\W_]+", " ", pc_pagina.piano(strada[1])), cosa) or bool(m := chi_viene._ALTRA_COSA.match(pc_pagina.piano(titolo[1]))) and chi_viene.parla_d_altro(m[0], cosa))


def _righe_del_sito(testo: str, sito: str, cosa: tuple | None = None) -> list[str]:
    """Le righe scritte dalla pagina, se e' di questo sito. Non i campi, dove c'e' quello che ha messo l'AI, e non le note dell'app."""
    testo = testo[:60_000]
    trovate, dove = [], [(m.start(), m.end(), _host(m[1])) for m in islice(_QUI.finditer(testo), 40)]
    for k, (da, fine, suo) in enumerate(dove):
        if suo != sito or len(trovate) > 300 or _pagina_d_altro(testo[da:fine], cosa):
            continue
        pezzo = testo[fine:dove[k + 1][0] if k + 1 < len(dove) else len(testo)]
        letta = testo.startswith("Mano ", da)   # pc_browser_leggi: solo parole della pagina
        sue = [r for r in pezzo.split("\n")[1:] if r.startswith("· ") or letta and r[:1] not in ("", "(", "·") and not r.startswith(_NON_ANDATA)]
        if letta and re.search(r"\n… \(parte \d", pezzo) and len(sue) > 1:   # la pagina continua: l'ultima riga e' tagliata a meta', «Adulti dai 1» invece di 13
            sue = sue[:-2] if sue[-1].startswith("… (parte") else sue[:-1]
        trovate += _con_vicino([(r if letta or len(r) < 222 else re.sub(r"\S*$", "", r)).lstrip("·… ") for r in sue], cosa)
    return trovate


def _del_rifiuto(testo: str, sito: str) -> list[str]:
    """«NON ACCETTATO: … Dice:», e sotto le parole del sito su questo modulo."""
    prima = _QUI.search(testo[:60_000])
    if not prima or "NON ACCETTATO" not in testo[:prima.start()] or all(_host(x[1]) != sito for x in islice(_QUI.finditer(testo[:60_000]), 40)):
        return []
    m = _DICE.search(testo[:prima.start()])
    return [r.lstrip("· ") for r in m[1].split("\n") if re.search(r"\d", r)] if m else []


def _cosa(stato: dict, sito: str) -> tuple:
    """(le parole dell'utente, quelle del sito): di che cosa parla la pagina che si e' andati a cercare."""
    titoli = [m[0][:400] for t in (stato.get("letti_pc") or [])[-8:] if isinstance(t, str) and sito in t for m in [_QUI.search(t[:60_000])] if m]
    return chi_viene.radici(estranei.chiesto_da_lui(stato)), chi_viene.radici(re.sub(r"https?://|www\.|Browser di Jack|[Mm]ano \d+", " ", " ".join([sito, *titoli])))


def _regole(stato: dict, sito: str, altre=(), dette=()) -> list:
    """Le fasce d'eta' che il sito ha scritto: nelle pagine gia' lette, in quella delle tariffe (altre: quella appena aperta), e nel rifiuto (dette), che parla proprio di questo modulo."""
    if not sito:
        return []
    cosa, quanto = _cosa(stato, sito), 0
    righe = dict.fromkeys([*(str(r) for r in altre), *((stato.get("tariffe_viste") or {}).get(sito) or ())])
    rifiuti = dict.fromkeys(str(r) for r in dette)
    for t in reversed(stato.get("letti_pc") or ()):   # dalle ultime
        if len(righe) > 600 or quanto > 1_000_000:
            break
        if isinstance(t, str) and sito in t:
            quanto += min(len(t), 60_000)
            righe |= dict.fromkeys(_righe_del_sito(t, sito, cosa))
            rifiuti |= dict.fromkeys(_del_rifiuto(t, sito))
    return list(dict.fromkeys([*chi_viene.fasce(list(righe)[:600], cosa), *chi_viene.fasce(list(rifiuti)[:60])]))


# ---------------------------------------------------------------- i numeri nel modulo

def _uguale(dentro: str, voluto: str) -> bool:
    """«9,13» e «9, 13», vuoto e zero, «4» e «4 persone»."""
    if pc_pagina.piano(dentro) == pc_pagina.piano(voluto):
        return True
    a, b = sorted(map(int, re.findall(r"\d{1,3}", dentro))), sorted(map(int, re.findall(r"\d{1,3}", voluto)))
    return a == b or not any(a) and not any(b)


def _di_un_altro(elenco: dict, nomi, bottone: str) -> bool:
    """Quei campi sono della ricerca in cima alla pagina («Adulti, Bambini, Cerca»), e sta per premere «Prenota» piu' sotto."""
    ultimo = max((n for n, v in elenco.items() if v[1] in nomi), default=0)
    for n, v in sorted(elenco.items()):
        if n > ultimo and v[0] == "pulsante" and v[1] and (CERCA.match(v[1]) or ha_risposto.finale(v[1])):
            return bool(CERCA.match(v[1])) and pc_pagina.corto(v[1]) != pc_pagina.corto(bottone)
    return False


def _al_massimo(stato: dict, sito: str) -> int:
    """Quanti ne prende il sito in una volta, se nelle ultime due pagine lo dice."""
    pagine = [t[:20_000] for t in (stato.get("letti_pc") or [])[-6:] if isinstance(t, str) and sito and sito in t][-2:]
    return min((int(m[1]) for t in pagine for m in _UN_MASSIMO.finditer(pc_pagina.piano(t))), default=chi_viene.PER_SEMPRE)


def nel_modulo(stato: dict, nome: str, a: dict, elenco: dict, dette=()) -> tuple[list[dict], dict]:
    """([i campi da correggere], {campo: valore} di tutti quelli che parlano di quante persone). ([], {}) = non si sa, e non si tocca niente."""
    sito = _sito(stato, a) if nome.startswith("pc_browser_") else ""
    if sito in (stato.get("persone_rifiutate") or ()) or not any(chi_viene._campo(v[1], "").tipo for v in elenco.values() if v[1] and v[0] in ("campo di testo", "menu a tendina")) or not (gente := chi(stato)):
        return [], {}
    if any(_SOLO_POSTI.fullmatch(pc_pagina.piano(v[1])) for v in elenco.values() if v[1]) and _IN_PARCHEGGIO.search(pc_pagina.piano(f"{estranei.chiesto_da_lui(stato)[:4000]} {sito}")):
        return [], {}
    if _al_massimo(stato, sito) < len(gente):   # «massimo 4 persone per prenotazione»: se l'AI ne ha messe meno, sa perche'
        return [], {}
    voluti = chi_viene.conto(gente, _regole(stato, sito, dette=dette), elenco, elenco_visto.scelte(stato, nome, a))
    return [{"numero": n, "nome": v[1], "testo": voluti[v[1]]} for n, v in sorted(elenco.items()) if v[1] in voluti and not _uguale(v[2], voluti[v[1]])], voluti


def _segna(stato: dict, voluti: dict) -> None:
    """Quelli gia' giusti valgono come messi: «i due ragazzi», e in «Ragazzi» va 1, non e' una dimenticanza (dato_rimasto)."""
    from . import dato_rimasto   # solo qui: si appoggia a fine_lavoro, che usa questo
    stato.setdefault("toccati_pc", set()).update(dato_rimasto._piano(n) for n in voluti)


def da_mettere(stato: dict, nome: str, a: dict, elenco: dict, bottone: str) -> list[dict]:
    """Sta per premere il pulsante in fondo: i campi delle persone da correggere. [] = vanno bene, o non si sa."""
    cose, voluti = nel_modulo(stato, nome, a, elenco)
    if not voluti or _di_un_altro(elenco, voluti, bottone):
        return []
    _segna(stato, voluti)
    return cose


def parla_di_persone(riga) -> bool:
    return bool(_PARLA.search(pc_pagina.piano(str(riga)[:600])))


def del_conto(riga) -> bool:
    """Una riga del rifiuto che non chiede altro, quando il conto e' rifatto: parla di persone, o dice soltanto «I posti non sono ancora prenotati.»."""
    frasi = [f.strip() for f in re.split(r"[.;:!?]", pc_pagina.piano(str(riga)[:600])) if f.strip()]
    return parla_di_persone(riga) or bool(frasi) and all(_SOLO_IL_NO.fullmatch(f) for f in frasi)


def dopo_il_no(stato: dict, nome: str, a: dict, elenco: dict, dette: list[str]) -> tuple[list[dict], dict]:
    """Il sito non l'ha preso: (i campi da correggere, tutti quelli delle persone col valore giusto). ([], {}) = non si sa, o non vuole proprio questi numeri: da qui in poi li mette l'AI."""
    cose, voluti = nel_modulo(stato, nome, a, elenco, dette)
    if voluti and not cose and rifiutati(stato, a, dette):
        return [], {}
    if voluti:
        _segna(stato, voluti)
    return cose, voluti


def rifiutati(stato: dict, a: dict, dette) -> bool:
    """Coi numeri contati qui il sito dice ancora di no, e parla di persone: si tiene a mente, e non ci si mette piu' contro l'AI. dette: le righe, o l'esito intero."""
    if isinstance(dette, str):
        dette = m[1].split("\n") if dette.startswith("NON ACCETTATO") and (m := _DICE.match(dette)) else []
    if si := any(parla_di_persone(r) for r in dette):
        stato.setdefault("persone_rifiutate", set()).add(_sito(stato, a))
    return si


# ---------------------------------------------------------------- la pagina coi prezzi

def _il_link(elenco: dict) -> str:
    """«Tariffe», «Biglietti e prezzi», «Quanto costa»: la pagina dove sta scritto da che eta' si paga da adulti. Mai «Acquista biglietti»."""
    link = [v[1] for v in elenco.values() if v[0] == "link" and v[1] and len(v[1]) < 60]
    return next((n for r in _TARIFFE for n in link if r.fullmatch(pc_pagina.piano(n).strip(" .:›>»→"))), "")


async def tariffe(stato: dict, nome: str, a: dict, esito: str, fai) -> str:
    """E' appena comparso il modulo che divide adulti e ragazzi, e l'utente ha detto delle eta': l'esito, coi numeri gia' contati. Se la regola non si sa ancora, prima si guarda la pagina coi prezzi: una volta per sito, e solo
    quando non c'e' niente di scritto da perdere (guarda_sul_sito.accanto fa lo stesso per «la zona guardala tu»)."""
    if nome not in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_elementi", "pc_browser_leggi") or a.get("serie") or esito.startswith(_NON_ANDATA) or stato.get("modo") == "piano":
        return esito
    elenco, sito, mano, fatti = elenco_visto._elenco(stato, "pc_browser_clicca", a), _sito(stato, a), str(a.get("mano") or 1), stato.setdefault("persone_dette", set())
    if not sito or sito in fatti or (stato.get("moduli_a_meta") or {}).get(mano) or not any(chi_viene._campo(v[1], "").tipo == "minori" for v in elenco.values() if v[1] and v[0] in ("campo di testo", "menu a tendina")) or not (gente := chi(stato)) or all(p.eta is None for p in gente):
        return esito
    fatti.add(sito)
    aperta, qui, cosa = "", _QUI.search(esito[:6000]), _cosa(stato, sito)
    sue = _righe_del_sito(esito, sito, cosa)
    if qui and not stato.get("toccati_pc") and chi_viene.manca_la_regola(gente, _regole(stato, sito, sue), elenco) and (link := _il_link(elenco)):
        base, davanti = {k: a[k] for k in ("mano", "pc") if a.get(k)}, stato.get("elenco_davanti")
        andata = await fai("pc_browser_clicca", {**base, "nome": link})
        letta = "Errore" if andata.startswith(_NON_ANDATA) else await fai("pc_browser_leggi", dict(base))
        if "… (parte 1 di " in letta and not chi_viene.fasce(_righe_del_sito(letta, sito, cosa), cosa):   # una pagina lunga: solo dove parla di anni
            letta = await fai("pc_browser_leggi", {**base, "cerca": "anni"})
        tornata = await fai("pc_browser_apri", {**base, "url": qui[1]})
        if tornata.startswith(("Errore", "FERMATO", "PAUSA")):
            return esito
        if davanti is not None:
            stato["elenco_davanti"] = davanti
        esito, elenco = tornata, elenco_visto._elenco(stato, "pc_browser_clicca", a)
        righe = [] if letta.startswith(_NON_ANDATA) else _righe_del_sito(letta, sito, cosa)
        letto = ([r for r in righe if chi_viene.fasce([r], cosa)] or [r for r in righe if chi_viene.fasce([r])])[:12]   # se parlano anche d'altro le legge l'AI, ma il conto non le usa
        stato.setdefault("tariffe_viste", {})[sito] = letto
        aperta = f"ho aperto io «{link[:60]}», e c'e' scritto: {'; '.join(f'«{r[:200]}»' for r in letto)}. " if letto else ""
    regole = _regole(stato, sito, sue)
    voluti = chi_viene.conto(gente, regole, {n: (t, x, "") for n, (t, x, _d) in elenco.items()}, elenco_visto.scelte(stato, "pc_browser_clicca", a))
    if not voluti or chi_viene.manca_la_regola(gente, regole, elenco):
        return esito + (f"\n(Il modulo divide per eta': {aperta}Conta con questo chi e' adulto e chi no, una persona una volta sola.)" if aperta else "")
    return esito + f"\n(Il modulo divide per eta': {aperta}Chi viene l'ho contato io, da quello che ha detto l'utente: {in_fila(voluti)}. Scrivi questi numeri, non altri.)"


def in_fila(voluti: dict) -> str:
    return ", ".join(f"«{v}» in «{n[:50]}»" for n, v in voluti.items() if v)


# ---------------------------------------------------------------- e' partito un altro numero

_CHI = r"(?:adult|ragazz|bambin|bimb|minor|neonat|child|kid|infant|person|ospit|copert|partecipant|passegger|viaggiator|people|guest|passenger)\w*"
_UN_NUMERO = re.compile(rf"(?P<chi>{_CHI})\s?(?:\([^()]{{1,30}}\)\s?)?[:=x]\s?(?P<n>\d{{1,2}})(?![\d:/%]|[.,]\d|\s?(?:€|euro|anni|years))|"
                        rf"(?<![\d.,:/€-])(?P<n2>\d{{1,2}})\s(?:x\s)?(?P<chi2>{_CHI})(?=\s*(?:[-,.;:!?()+&]|$)|\s(?:e|ed|and|per|for|il|on|alle|at|dal|from|con|with|in|a|\d+|(?:confermat|prenotat|registrat|confirm|book)\w*)\b)")
_UN_LIMITE = re.compile(r"\b(?:massimo|max|fino a|almeno|minimo|oltre|piu di|per ogni|up to|at least|at most|maximum|minimum|more than|ancora|rimast\w+|disponibil\w+|liber[ie]|left|available)\b")
_PRENOTATO = re.compile(r"\b(?:prenotat|prenotazion|confermat|riservat|registrat|iscritt|iscrizion|book|reserv|confirm|registered)")
_SOLO_QUELLO = re.compile(r"\([^()]{0,60}\)|\b(?:e|ed|and|per|for|x|in|tutto|totale|total)\b|[\W\d_]")
_VUOTO = re.compile(r"\W*(?:(?:scegli|seleziona|select|choose|nessun|none|no\b)[^\d]*)?")


def spedito(stato: dict, a: dict, bottone: str, elenco: dict, nuove: list[str]) -> None:
    """Il sito ha preso il modulo («Posti prenotati»): si tiene com'era, e che cosa ha risposto. A confrontarlo e' verita(), in fondo alla risposta."""
    if not any(ha_risposto.accettato(r) for r in nuove):
        return
    suoi = {n: v for n, v in elenco.items() if v[1] and v[0] in ("campo di testo", "menu a tendina") and chi_viene._campo(v[1], "").tipo}
    if suoi and _di_un_altro(elenco, {v[1] for v in suoi.values()}, bottone):
        suoi = {}
    stato["moduli_spediti"] = [*(stato.get("moduli_spediti") or [])[-4:], {"sito": _sito(stato, a), "elenco": suoi, "dice": [str(r)[:300] for r in nuove[:60]]}]


def _per_quanti(elenco: dict, dice: list[str], detto: str, sito: str) -> int:
    """Per quante persone e' partito: dai campi del modulo o, se li' non se ne parla, da quello che ha risposto il sito. 0 = non si sa."""
    letti = [chi_viene._campo(v[1], v[2] or "") for v in elenco.values()]
    contati, totale = [c for c in letti if c.tipo in ("adulti", "minori", "anziani")], [c for c in letti if c.tipo == "totale"]
    numero = lambda c: 0 if _VUOTO.fullmatch(pc_pagina.piano(c.dentro)) else chi_viene._numero(c.dentro)  # noqa: E731   «6+» = None
    if any(c.tipo == "altri" and numero(c) != 0 for c in letti) or len({c.nome for c in letti}) != len(letti):
        return 0
    if {"adulti", "minori"} <= {c.tipo for c in contati}:
        return 0 if None in (numeri := [numero(c) for c in contati]) else sum(numeri)
    if len(totale) == 1 and not contati:
        return 0 if _SOLO_POSTI.fullmatch(pc_pagina.piano(totale[0].nome)) and _IN_PARCHEGGIO.search(pc_pagina.piano(f"{detto[:4000]} {sito}")) else numero(totale[0]) or 0
    return 0 if letti else _nella_risposta(dice)


def _nella_risposta(dice: list[str]) -> int:
    """«Adulti: 4. Ragazzi: 1 (9 anni)», «5 persone», «Prenotazione confermata per 4 persone». Non «5 persone stanno guardando», e nemmeno «Camera per 2 persone: 80 euro»."""
    visti: dict[str, set] = {}
    for r in (pc_pagina.piano(str(x)[:300]) for x in dice):
        trovati = [] if _UN_LIMITE.search(r) else list(_UN_NUMERO.finditer(r))
        if any(m["n"] for m in trovati) or trovati and (_PRENOTATO.search(r) or not _SOLO_QUELLO.sub("", _UN_NUMERO.sub(" ", r))):
            for m in trovati:
                chi_e = m["chi"] or m["chi2"]
                visti.setdefault("adulti" if chi_e.startswith("adult") else "minori" if re.match(r"ragazz|bambin|bimb|minor|neonat|child|kid|infant", chi_e) else "totale", set()).add(int(m["n"] or m["n2"]))
    if any(len(n) > 1 for n in visti.values()):
        return 0
    return next(iter(visti["totale"])) if "totale" in visti else sum(next(iter(n)) for n in visti.values()) if {"adulti", "minori"} <= set(visti) else 0


def storto(stato: dict) -> tuple:
    """Quello che il sito ha accettato, confrontato con quello che ha detto l'utente: ("quanti", 5, 4) = partito per cinque, e sono in quattro; ("campo", «Adulti», «2», «3»). () = torna, o non si sa."""
    if not (moduli := stato.get("moduli_spediti")) or not (gente := chi(stato)):
        return ()
    contati: dict[str, list] = {}
    for m in moduli:
        if quanti := _per_quanti(m["elenco"], m["dice"], estranei.chiesto_da_lui(stato), m["sito"]):
            contati.setdefault(m["sito"], []).append((quanti, m))
    for tutti in contati.values():   # di ogni sito vale l'ultimo: il primo puo' averlo corretto. «Massimo quattro per prenotazione», e in sei sono 4 e 2
        quanti, m = tutti[-1]
        voluti = {} if m["sito"] in (stato.get("persone_rifiutate") or ()) else chi_viene.conto(gente, _regole(stato, m["sito"], m["dice"]), m["elenco"])
        numeri = {t: [chi_viene._numero(v) or 0 for n, v in voluti.items() if chi_viene._campo(n, "").tipo == t] for t in ("totale", "adulti", "minori", "anziani")}
        # il piccolo in braccio c'e' chi lo conta e chi no: se il sito l'ha scritto il conto lo sa, se no si tace
        dovuti = sum(numeri.pop("totale")) or sum(map(sum, numeri.values())) or (0 if any(p.eta is not None and p.eta <= 3 for p in gente) else len(gente))
        if dovuti and quanti != dovuti:
            if sum(q for q, _m in tutti) == dovuti:
                continue
            return ("quanti", quanti, dovuti)
        for _n, nome, dentro in m["elenco"].values():
            if nome in voluti and chi_viene._campo(nome, "").tipo in ("adulti", "minori", "anziani") and not _uguale(dentro, voluti[nome]):
                return ("campo", nome, dentro or "0", voluti[nome])
    return ()


_L_HA_DETTO = re.compile(rf"(?i)\b(?:invece (?:di|che)|anzich[eé]|al posto di|instead of|rather than)\s(?:\w+\s){{0,2}}?{chi_viene._N}|\b(?:di troppo|too many)\b")


def verita(stato: dict, risposta) -> str:
    """La nota in fondo alla risposta: «nel modulo che ho mandato le persone sono 5, ma da quello che mi hai scritto dovrebbero essere 4». "" = va bene cosi', o l'ha gia' detto lui. Rimandare al lavoro l'AI no: prenoterebbe
    un'altra volta."""
    male = storto(stato)
    if not male or not isinstance(risposta, str) or _L_HA_DETTO.search(risposta):
        return ""
    if male[0] == "quanti":
        nota = f"Attenzione: nel modulo che ho mandato le persone sono {male[1]}, ma da quello che mi hai scritto dovrebbero essere {male[2]}. Conviene farlo correggere."
    else:
        nota = f"Attenzione: nel modulo che ho mandato, in «{male[1][:60]}» c'è «{male[2][:20]}», ma dovrebbe esserci «{male[3][:20]}». Conviene farlo correggere."
    return "" if nota in risposta else nota
