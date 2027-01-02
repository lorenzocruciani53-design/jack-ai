"""«Segna che Conti ha pagato», e di Conti ce ne sono due (25/12/2026).

Provando Jack con un'AI vera: nel programma del condominio c'erano Conti Sara, interno 3, e Conti Paolo, interno 11. L'AI ha preso la prima, ha risposto «Yes» alla finestra di conferma e ha
detto fatto: aveva pagato Paolo. Una persona avrebbe chiesto. Qui a chiedere e' l'app, prima del gesto e senza AI, e solo quando non c'e' altro modo di saperlo:

- nella riga (o nella voce del menu, o accanto al pulsante) c'e' un nome detto dall'utente, e ce n'e' un'altra con quel nome e niente di diverso fra quello che ha detto lui;
- le parole che le distinguono («Paolo», «11») non stanno ne' nella richiesta, ne' in quello che ha scritto prima nella chat, ne' in un'altra cosa che Jack ha letto;
- vuole cambiare qualcosa: per guardare si guardano tutte e due;
- lo stato non basta a capirlo (una e' gia' «Pagata»), e non ha detto «tutti», «le fatture di», «l'ultima».

Lo stesso quando preme il pulsante che fa quello che ha chiesto l'utente («Segna come pagata»), e la riga non l'ha ancora scelta nessuno, o e' scelta una delle due (26/12/2026).
Se non ha ancora cambiato niente la domanda la scrive l'app e la richiesta finisce li'; se no la dice all'AI, che racconta anche quello che ha gia' fatto."""
from __future__ import annotations

import difflib
import re

from . import alle_italiano, conoscenti, conti_detti, controllo_finale, date_campo, elenco_visto, guarda_sul_sito, pc_pagina, quando_detto
from .quale_riga import liscio

_I = re.IGNORECASE
_RIGHE = ("riga", "voce di elenco", "voce", "scelta")
_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_SCRIVE = ("pc_scrivi_testo", "pc_browser_scrivi")
_PEZZO = re.compile(r"[^\W\d_]{2,}|\d+")
# Parole che non dicono chi e': stanno nelle richieste e nelle caselle di tutti.
_COMUNI = frozenset("""il lo la gli le un uno una di del dello della dei degli delle da dal dalla dai in nel nella nei nelle su sul sulla sui con per tra fra che chi non anche come piu ed ma se al alla ai alle allo mi ti ci vi
                    signor signora signori sig dott dottor dottoressa avv ing prof ditta societa srl spa snc sas azienda cliente clienti fornitore paziente socio socia condomino inquilino famiglia euro eur numero num nome cognome
                    ha hanno ho e sono sta stato stata fatto fatta oggi ieri domani adesso ora poi via piazza viale corso piano interno scala camera tavolo posto programma sito pagina elenco lista tabella riga scheda gestionale
                    mr mrs ms miss the of to in on at for and has have is are was his her their this that with from paid customer client name number der die das den dem des ein eine und hat ist fur von mit herr frau le les des du
                    et a est pour avec monsieur madame el los las y ha han es para con senor senora o os as em um uma e tem senhor senhora""".split())
# «Tutti», «il primo», «quello di sopra»: se le righe sono di persone diverse valgono solo quando parlano della persona. «Conti ha pagato la prima rata», «tutta la quota», «Prima apri il programma…» non dicono
# quale dei due Conti, e prima bastavano a non chiedere: l'AI segnava pagata Sara (25/12/2026).
_NON_IMPORTA = re.compile(r"\ba caso\b|\bqualsiasi\b|\bqualunque\b|\bun[oa] de[il]l?[ei]? (?:due|tre)\b|\bnon importa (?:quale|chi)\b|\be' (?:uguale|indifferente)\b|\bindifferente\b|\bwhichever\b|\beither\b|\bany (?:of|one)\b|\begal\b|\bpeu importe\b|\bcualquiera\b|\bqualquer\b", _I)
_TUTTI = re.compile(r"\b(?:tutt[ie]|tutta (?:la )?(?:roba|merce)|tutto (?:quello|quanto|cio)|entramb[ie]|ogni|ognun[oa]|ciascun[oa]?|both|all|every|each|beide[ns]?|jede[nrs]?|tous|toutes|chaque|les deux|tod[oa]s|amb[oa]s|cada)\b", _I)
_ORDINE = r"(?:prim|second|terz|quart|ultim|penultim|altr)[oa]"
_QUALE_LO_DICE = re.compile(r"\b(?:(?:il|lo|la|l'|al|alla|del|della|dell'|nel|nella|sul|sulla|quell[oa]|sua|suo) ?(?:" + _ORDINE + r"|(?:nuov|vecchi|precedent|successiv|prossim|recent)\w*(?! (?:programm|gestional|sit|app\b|version|pagin|portal|sistem|finestr|softwar)))|" + _ORDINE +
                            r" (?:fattur|rig|voc|rat|sched|pratic|ordin|bollett|preventiv|document|appuntament|prenotazion|moviment)\w*|(?:piu'?|meno) (?:recent|vecchi|nuov|alt|bass|car|economic|grand|piccol|lont|vicin)\w*|\w+ (?:vecchi|nuov|precedent|recent|success)\w*|"
                            r"quell[oa] (?:di|del|dell'|della|con|da|in|al|alla|che|sopra|sotto|a destra|a sinistra)|first|last|latest|second|newest|oldest|recent|next|previous|"
                            r"erste[nrs]?|letzte[nrs]?|neueste[nrs]?|n[aä]chste[nrs]?|premi[eè]re?|derni[eè]re?|prochaine?|primer[oa]?|[uú]ltim[oa]|pr[oó]xim[oa]|primeir[oa])\b", _I)
_TITOLO = r"(?:signor[aei]?|sig\.?(?:ra|na|ri)?|dott\.?(?:or|oressa|ssa)?|avv\.?(?:ocat[oa])?|prof\.?(?:essore|essoressa|ssa)?|mr|mrs|ms|miss|herrn?|frau|monsieur|madame|senora?|senhora?|coniugi|fratelli|sorelle|famigli[ae])\.?"
# «La signora Conti», «il signor Conti»: dei nomi in -a e in -o si sa chi e'.
_DONNA = re.compile(r"\b(?:signora|signorina|sig\.? ?(?:ra|na)\b|dottoressa|dott\.? ?ssa|avvocata|professoressa|mrs|ms|miss|frau|madame|mademoiselle|senora|senhora)\.? ?$|\bla $", _I)
_UOMO = re.compile(r"\b(?:signore?|sig|dottore?|dott|avvocato|avv|professore?|mr|herrn?|monsieur|senor|senhor)\.? ?$|\bil $", _I)
_DI_BATTESIMO = conoscenti.NOMI | frozenset("sandra sandro sergio ivo ada elsa ines dante oscar igor nora gina pino tito olga irma ida iole lea zoe leda dino renzo enzo rita bruno silvio silvia ugo elda marta piero nino tina lina".split())
_UOMINI_IN_A = frozenset("""andrea luca nicola mattia elia tobia enea gianluca battista giambattista zaccaria isaia geremia barnaba gianmaria joshua noa sasha simone davide giuseppe michele gabriele raffaele daniele samuele emanuele
                         pasquale cesare ettore salvatore achille ercole oreste clemente felice carmine giovanni luigi gianni gigi nanni dionigi ivan christian cristian kevin thomas manuel samuel gabriel daniel david michael omar""".split())
_DONNE = frozenset("adele irene beatrice alice matilde rachele clotilde cloe zoe noemi ester esther miriam carmen ines iris nives agnese dafne penelope celeste selene edith judith ingrid sarah deborah rachel nicole michelle maribel mercedes consuelo rosario".split())
MASSIMO = 6   # oltre, un nome cosi' non dice quasi niente: e' una parola qualunque della tabella


def _parole(t) -> set[str]:
    return {str(int(p)) if p.isdigit() and len(p) < 16 else p for p in _PEZZO.findall(liscio(str(t or ""))[:6000])}


def _radice(p: str) -> str:
    """«pagato» e «Pagata», «consegnato» e «consegnati»."""
    return p[:max(5, len(p) - 1)] if len(p) >= 6 else p


def _di_tutti(righe: dict[int, list[str]]) -> set[str]:
    """Le caselle che si ripetono in mezza tabella («Da pagare», «Attivo»): dicono com'e', non chi e'."""
    volte: dict[str, int] = {}
    for celle in righe.values():
        for c in {liscio(c) for c in celle if c}:
            volte[c] = volte.get(c, 0) + 1
    return {c for c, n in volte.items() if n >= max(3, len(righe) * 0.34)}


def _lo_sa(stato: dict, solo_sue: set[str], degli_altri: list[set[str]], nome: set[str]) -> bool:
    """Quello che distingue questa riga («Paolo», «11») l'ha detto prima l'utente, o sta in qualcos'altro che Jack ha letto insieme a quel nome, e quello delle altre no.
    Un testo dove ci sono tutti e due (la tabella stessa, letta come pagina) non dice niente: prima bastava rileggerla per «sapere» chi era (25/12/2026)."""
    from .testo_interno import e_una_nota
    testi = [m["content"] for m in (stato.get("messages") or [])[-60:] if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str) and not m["content"].lstrip().startswith("(") and not e_una_nota(m["content"])]
    testi += [str(t) for t in (stato.get("documenti_letti") or {}).values()] + [str(t) for t in (stato.get("letti_pc") or [])[-30:]]
    for t in testi:
        suo = False
        for r in str(t)[:20_000].splitlines():
            pp = _parole(r) if len(r) < 1500 else set()
            if not nome <= pp:
                continue
            if any(pp & a for a in degli_altri):
                suo = False
                break
            suo = suo or bool(pp & solo_sue) and not elenco_visto._RIGA.match(r)
        if suo:
            return True
    return False


def _in_fila(t) -> list[str]:
    return [str(int(p)) if p.isdigit() and len(p) < 16 else p for p in _PEZZO.findall(liscio(str(t or ""))[:6000])]


def _detta(cella: str, dette: list[str]) -> bool:
    """L'utente l'ha detta tutta, di fila: «Bar Sole» in «elimina il cliente Bar Sole», «Conti Paolo» in «la signora Bassi e Paolo Conti». «Marta Lavoro» in «di' a Marta che esco dal lavoro» no."""
    sue = [p for p in _in_fila(cella) if p not in _COMUNI] or _in_fila(cella)
    if not sue or len(sue) > 12:
        return False
    prima = set(sue)
    for i, p in enumerate(dette):
        if p not in prima:
            continue
        restano, salti = set(prima), 0
        for q in dette[i:i + len(prima) + 3]:
            if q in restano:
                restano.discard(q)
            elif q in _COMUNI:
                salti += 1
            else:
                break
            if not restano:
                return True
    return False


_FINO_ALL_ORA = re.compile(r"(?i)\s(?:\d{1,2}[:.]\d{2}\b|ieri\b|oggi\b|lun\w*\b|mar(?:ted\w*)?\b|mer\w*\b|gio\w*\b|ven\w*\b|sab\w*\b|dom\w*\b|yesterday\b|today\b|\d{1,2}/\d{1,2}(?:/\d{2,4})?\b)")


def _senza_messaggio(righe: dict[int, list[str]]) -> dict[int, list[str]]:
    """Un elenco di chat: «Marta 21:40 ok a dopo», «Calcetto 20:10 Marta: ci sono». Chi e' sta prima dell'ora; quello che c'e' dopo l'ha scritto qualcuno."""
    if any(len(c) != 1 for c in righe.values()):
        return righe
    tagli = {n: _FINO_ALL_ORA.search(c[0], 1) for n, c in righe.items()}
    if sum(m is not None for m in tagli.values()) < max(2, len(righe) * 0.6):
        return righe
    return {n: [c[0][:tagli[n].start()].strip() or c[0]] if tagli[n] else c for n, c in righe.items()}


def _sesso(parole: set[str]) -> str:
    """Dai nomi di persona italiani: «Sara» f, «Paolo» e «Andrea» m. "" se non si capisce."""
    detti = {"f" if p in _DONNE else "m" if p in _UOMINI_IN_A or p.endswith("o") else "f" if p.endswith("a") else "" for p in parole if p.isalpha() and len(p) >= 3 and p not in _COMUNI}
    return detti.pop() if len(detti) == 1 else ""


def _la_cella(celle: list[str], parola: str) -> tuple[int, str]:
    """La casella piu' corta con quella parola, e la sua colonna."""
    return min(((i, c) for i, c in enumerate(celle) if parola in _parole(c)), key=lambda x: len(x[1]), default=(99, ""))


def _uguali(stato: dict, righe: dict[int, list[str]], numero: int, chiesto: str) -> tuple[list[int], int, bool]:
    """(le righe che, per quello che ha detto l'utente, vanno bene quanto questa; quella che ha detto proprio lui, se e' un'altra; se nelle caselle col nome c'e' scritto lo stesso)."""
    righe, in_fila = _senza_messaggio(righe), _in_fila(chiesto)
    in_cifre = _in_fila(conti_detti.cifre(chiesto[:3000])) if re.search(r"[^\W\d_]{3}", chiesto) else []   # «dell'interno undici», «i settanta euro»
    dette = {p for p in (*in_fila, *in_cifre) if p not in _COMUNI and (len(p) >= 3 or p.isdigit())}
    tutti, mia, niente = _di_tutti(righe), righe[numero], ([], 0, False)
    chi = lambda celle: set().union(*(_parole(c) for c in celle if liscio(c) not in tutti), set())  # noqa: E731
    di_chi = {n: chi(c) for n, c in righe.items()}
    tutte, doppie = set().union(*di_chi.values(), set()), lambda p: re.sub(r"([a-z])\1", r"\1", p)  # noqa: E731
    a_modo_suo = {doppie(p) for p in dette - tutte if len(p) >= 5 and p.isalpha()}
    dette |= {p for p in tutte - dette if len(p) >= 5 and p.isalpha() and doppie(p) in a_modo_suo}   # «quello della matina»: gli chiedeva se la mattina o il pomeriggio (26/12/2026)
    nome = {p for p in dette & di_chi[numero] if not p.isdigit()} | _scritto_male(chiesto, di_chi, numero)
    nome = {p for p in nome if sum(p in pp for pp in di_chi.values()) <= MASSIMO}
    if not nome:
        return niente
    altre = [n for n, pp in di_chi.items() if n != numero and nome <= pp and dette & pp == dette & di_chi[numero] and righe[n] != mia]
    if not altre:
        return niente
    # In un'altra colonna, piu' a destra, e' un'altra cosa: l'agente di quella fattura, chi ha scritto l'ultimo messaggio.
    altre = [n for n in altre if len(mia) < 2 or not all(_la_cella(righe[n], p)[0] > _la_cella(mia, p)[0] for p in nome)]
    # Il nome intero vince: «Marta», e ci sono «Marta» e «Marta Lavoro».
    detta = {c: _detta(c, in_fila) for n in (numero, *altre) for p in nome for c in (_la_cella(righe[n], p)[1],)}

    def meglio(a: int, b: int) -> bool:
        coppie = [(_la_cella(righe[a], p)[1], _la_cella(righe[b], p)[1]) for p in nome]
        coppie = [(x, y) for x, y in coppie if liscio(x) != liscio(y)]
        return bool(coppie) and all(detta[x] and not detta[y] for x, y in coppie)
    altre = [n for n in altre if not meglio(numero, n)]
    giuste = [n for n in altre if meglio(n, numero)]
    if giuste:
        return [], giuste[0] if len(giuste) == 1 else 0, False
    # Lo stato le distingue («Pagata», «Da pagare»), e lui ne ha parlato: ci ha gia' pensato chi sceglie.
    stati = {n: {_radice(p) for c in righe[n] if liscio(c) in tutti for p in _parole(c)} for n in (numero, *altre)}
    lui = {_radice(p) for p in dette}
    altre = [n for n in altre if stati[n] & lui == stati[numero] & lui]
    if not altre:
        return niente
    stessa = all(any(liscio(a) == liscio(b) and nome <= _parole(a) for a in mia for b in righe[n]) for n in altre)
    # Cognome e nome in due colonne: «il signor Rinaldi» fra Sandra e Sergio e' Sergio, e glielo chiedeva lo stesso (1/1/2027)
    accanto = lambda celle: {p for i in {_la_cella(celle, x)[0] for x in nome} for c in (*celle[max(0, i - 1):i], *celle[i + 1:i + 2]) if len(pp := _parole(c)) == 1 for p in pp if p in _DI_BATTESIMO and p not in nome}  # noqa: E731 - in fondo alla riga c'e' l'istruttore
    nomi = {n: pp if len(pp := accanto(righe[n])) == 1 else set() for n in (numero, *altre)}
    if all(nomi.values()) and len({frozenset(x) for x in nomi.values()}) == len(nomi):
        vanno = {n: _va_bene(chiesto, nome, nomi[n]) for n in nomi}
        if vanno[numero] and not any(vanno[n] for n in altre):
            return niente
        if not vanno[numero] and sum(vanno.values()) == 1:
            return [], next(n for n in altre if vanno[n]), False
    if not stessa:
        solo = {n: set().union(*(_parole(_la_cella(righe[n], p)[1]) for p in nome)) - nome for n in (numero, *altre)}
        vanno = {n: _va_bene(chiesto, nome, solo[n]) for n in solo}   # «Conti P.», «la signora Conti», «Paolino Conti»
        if vanno[numero] and not all(vanno[n] for n in altre):
            altre = [n for n in altre if vanno[n]]
        elif not vanno[numero] and any(vanno.values()):
            bene = [n for n in altre if vanno[n]]
            return [], bene[0] if len(bene) == 1 else 0, False
    solo_mie = di_chi[numero] - set().union(*(di_chi[n] for n in altre), set())
    if not altre or solo_mie and _lo_sa(stato, solo_mie, [di_chi[n] - di_chi[numero] for n in altre], nome):
        return niente
    return altre, 0, stessa


def _scritto_male(chiesto: str, di_chi: dict[int, set[str]], numero: int) -> set[str]:
    """«Segna che Contti ha pagato»: un nome proprio che nell'elenco non c'e', quasi uguale a uno che c'e'."""
    fuori, tutte = set(), set().union(*di_chi.values(), set())
    for m in list(re.finditer(r"(?<=[a-zà-ù,;:] )[A-ZÀ-Ü][\w'’]{3,20}", chiesto[:3000]))[:12]:
        p = liscio(m[0])
        if p in tutte or p in _COMUNI:
            continue
        fuori |= {q for q in di_chi[numero] if len(q) >= 4 and abs(len(q) - len(p)) <= 1 and q[0] == p[0] and difflib.SequenceMatcher(None, p, q).ratio() >= 0.86}
    return fuori


def _va_bene(chiesto: str, nome: set[str], solo: set[str]) -> bool:
    """Di «Conti» ha detto qualcosa in piu', e a questa persona va bene? «Conti P.», «Paolino Conti», «la signora Conti». False anche se non ha detto niente."""
    testo, di_loro = re.sub(r"\s+", " ", liscio(chiesto[:3000])), {p for p in solo if p.isalpha() and len(p) >= 3 and p not in _COMUNI}
    for m in list(re.finditer(rf"(?<!\w)(?:{'|'.join(map(re.escape, sorted(nome, key=len, reverse=True)))})(?!\w)", testo))[:8]:
        prima, dopo = testo[max(0, m.start() - 40):m.start()], testo[m.end():m.end() + 30]
        iniziale = re.match(r" ([a-z])(?:\.|(?=[ ,;]|$))(?!\w)", dopo)
        iniziale = iniziale if iniziale and (dopo[iniziale.end() - 1:iniziale.end()] == "." or iniziale[1] not in "aeioy") else re.search(r"(?<![\w.'])([a-z])\. ?$", prima)
        if iniziale and any(p[0] == iniziale[1] for p in di_loro):
            return True
        vicine = [x for x in (re.search(r"([^\W\d_]{4,20}) $", prima), re.match(r" ([^\W\d_]{4,20})(?!\w)", dopo)) if x and x[1] not in _COMUNI]
        if any(difflib.SequenceMatcher(None, x[1], p).ratio() >= 0.79 and x[1][0] == p[0] for x in vicine for p in di_loro):
            return True
        voluto = "f" if _DONNA.search(prima) else "m" if _UOMO.search(prima) else ""
        if voluto and _sesso(di_loro) == voluto:
            return True
    return False


def _dice_quale(chiesto: str, tutto: str, nome: set[str], stessa: bool) -> bool:
    """Ha detto lui quale, o che li vuole tutti. stessa: la persona e' una sola (due fatture di Rossi), e «la prima», «tutte» parlano della cosa."""
    if _NON_IMPORTA.search(liscio(chiesto[:4000])):
        return True
    if stessa:
        return bool(_TUTTI.search(liscio(chiesto[:4000])) or _QUALE_LO_DICE.search(liscio(chiesto[:4000])) or
                    re.search(r"\b(?:gli|i|le|dei|degli|delle|the|die|les|los|las|os|as)\s{1,3}\w{3,20}(?:\s{1,3}\w{3,20}){0,2}\s{1,3}(?:di|del|della|dei|of|von|vom|de|do|da)\b", chiesto, _I))   # «segna consegnati gli ordini di Rossi»: tutti
    testo = re.sub(r"\s+", " ", alle_italiano.senza(liscio(tutto[:4000])))
    # «Tutti i licei della zona», e nell'elenco c'e' scritto «Liceo»: li vuole tutti (25/12/2026)
    forme = "|".join(re.escape(p[:-1]) + r"\w{1,2}" for p in sorted(nome) if len(p) >= 5)
    if forme and re.search(rf"\b(?:tutt[ie]|ogni|ciascun\w?|all|every|each|alle|jede\w?|tous|toutes|chaque|todos|todas|cada)(?: (?:i|gli|le|the|die|les|los|las|os|as))? (?:\w{{2,14}} )?(?:{forme})\b", testo):
        return True
    n = rf"(?:{'|'.join(map(re.escape, sorted(nome, key=len, reverse=True)))})(?!\w)"
    di_lui = r"(?:di |del |dello |della |dell'|dei |degli |delle |of |the |de |von |do |da )?"
    return any(re.search(r, testo) for r in (
        rf"\b(?:tutt[ie]|entramb[ie]|ogni|both|all|every|each|beide|alle|tous|toutes|todos|todas|ambos)(?: e (?:due|tre|quattro))?(?: \w+){{0,3}} {di_lui}(?:{_TITOLO} )?{n}",   # tutti i Conti, tutte le quote di Conti
        rf"{n}[^.!?\n]{{0,60}}\b(?:tutt[ie] e (?:due|tre|quattro)|entramb[ie]|both|alle beide|tous les deux|los dos|os dois)\b(?! (?:i|gli|le|the|die|les|los|las|os|as)\b)",
        rf"\b(?:i|gli|dei|degli|ai|agli|coi|dai|les|los|dos)(?: (?:due|tre|quattro))?(?: {_TITOLO})? {n}|(?:i|the) (?:due|two|three) {n}|(?<! e )(?<! ed )(?<!, ){n} hanno\b",   # «Bassi e Conti hanno pagato»: sono in due anche con un Conti solo
        rf"\b{_ORDINE}(?: (?:dei|delle|di|dell'))?(?: (?:due|tre|quattro))?(?: {_TITOLO})? {n}|\b(?:first|last|second|other)(?: of the)?(?: two| three)? {n}",
        rf"{n} ?[,(;:–-] ?(?:(?:il|la|l'|lo) ?(?:{_ORDINE}|piu |maggior|minor|giovan|anzian|vecchi|padre|madre|figli|nonn|marit|mogli|fratell|sorell)|quell[oa]\b|the (?:one|first|last|second)\b)",
        rf"{n}[^.!?\n]{{0,80}}[,(;–-] ?quell[oa] (?:che|con|coi|col|al|alla|all'|in (?:alto|basso|cima|fondo)|di (?:sopra|sotto|destra|sinistra)|sopra|sotto|a (?:destra|sinistra)|piu|(?:del |della |dell')(?!mese|settiman|anno|\d|genn|febb|marz|apri|magg|giug|lugl|agos|sett|otto|nove|dice))",
        rf"\b(?:il|la|quell[oa]|al|alla|del|della|dal|dalla) (?:{_TITOLO} )?{n} (?:di|del|della|dell'|che|al|alla|all'|con|coi|piu|sopra|sotto|giovane|vecchio|anzian[oa])\b",
        r"\bpiu (?:giovan|anzian|vecchi)\w*",
        rf"\b(?:il|la|l'|quell[oa]) ?{_ORDINE}(?= ?(?:$|[.,;:!?)]|de(?:i|lle) (?:due|tre)\b|dell'elenco|della (?:lista|tabella)|in (?:alto|basso|cima|fondo)|di (?:quest|quell)))"))


_MESI = {nome: n for n, nomi in enumerate(("gennaio january januar janvier enero janeiro", "febbraio february februar fevrier febrero fevereiro", "marzo march marz mars marco", "aprile april avril abril", "maggio may mai mayo maio", "giugno june juni juin junio junho",
                                           "luglio july juli juillet julio julho", "agosto august aout", "settembre september septembre septiembre setembro", "ottobre october oktober octobre octubre outubro", "novembre november noviembre novembro",
                                           "dicembre december dezember decembre diciembre dezembro"), 1) for nome in nomi.split()}
_DEL_MESE = re.compile(r"\b(?:di|del mese di|of|for|vom|von|de|do mes de) (" + "|".join(sorted(_MESI, key=len, reverse=True)) + r")\b(?! (?:scors|prossim))")
_DEL_GIORNO = re.compile(r"(?i)\b(?:del|dell['’]\s?|di|of|from|vom|du|do)\s{0,2}(?:(?:luned|marted|mercoled|gioved|venerd)[iì]\s|sabato\s|domenica\s)?(\d{1,2}(?:[/.-]\d{1,2}(?:[/.-]\d{2,4})?|(?:°|º|\.)?\s(?:di\s)?[^\W\d_]{3,12}(?:\s(?:del\s)?\d{4})?))")


def _dal_giorno(righe: dict[int, list[str]], quali: list[int], chiesto: str) -> int:
    """«La fattura del 12 novembre di Conti», «quella di dicembre»: la data ne indica una sola. 0 = non la dice, o vale per piu' d'una."""
    oggi = quando_detto.datetime.date.today()
    date = {n: [k for c in righe[n] if re.search(r"\d", c) for k in [date_campo._giorni(c[:40], oggi)] if k] for n in quali}
    detti = {(m, g) for x in _DEL_GIORNO.findall(chiesto[:4000]) for _a, m, g in date_campo._giorni(x, oggi)[:1]}
    if detti:
        giuste = [n for n in quali if any((m, g) in detti for k in date[n] for _a, m, g in k[:1])]
    else:
        mesi = {_MESI[m] for m in _DEL_MESE.findall(liscio(chiesto[:4000]))}
        nomi = {m for m, n in _MESI.items() if n in mesi}
        giuste = [n for n in quali if mesi and (any(m in mesi for k in date[n] for _a, m, _g in k[:1]) or nomi & _parole(" ".join(righe[n])))] if len(mesi) == 1 else []
    return giuste[0] if len(giuste) == 1 else 0


_QUANTI = {"due": 2, "tre": 3, "quattro": 4, "two": 2, "three": 3, "four": 4, "zwei": 2, "drei": 3, "deux": 2, "trois": 3, "dos": 2, "tres": 3, "duas": 2, "dois": 2}
_TUTTO_DI_LUI = re.compile(r"\b(?:ha|hanno|ho|has|have|hat|a) (?:gia |appena )?(?:pagat|saldat|ritirat|consegnat|restituit|ricevut|paid|settled|bezahlt|paye|pagad)\w* (?:tutto|everything|all|alles|tout|todo|tudo)\b(?! (?:il|la|lo|l'|tranne|meno))|\b(?:i suoi|le sue|i loro|le loro|all (?:his|her|their)) (?!dati|genitori|figli)\w{4,}")


def _li_vuole_tutti(chiesto: str, chi: set[str], quanti: int) -> bool:
    """«Conti ha saldato le due fatture», «Conti non viene piu': togli i suoi appuntamenti», «la famiglia Conti»."""
    t = liscio(chiesto[:4000])
    if any(_QUANTI[m] == quanti for m in re.findall(r"(?<!per )(?<!verso )(?<!dopo )(?<!prima del)\b(?:le|i|gli|entrambi i|entrambe le|the|die|les|los|las|os|as) (" + "|".join(_QUANTI) + r")\b(?! (?:e|di notte|di pomeriggio|del|meno)\b)", t)):
        return True
    return bool(_TUTTO_DI_LUI.search(t) or chi and re.search(rf"\b(?:la famiglia|i signori|i coniugi|i fratelli|le sorelle|the family) (?:\w{{2,12}} )?(?:{'|'.join(map(re.escape, sorted(chi)))})\b", t))


def _accanto(stato: dict, a: dict, detto: str) -> tuple[dict[int, list[str]], int]:
    """In una pagina: «7. pulsante: Elimina (di: Conti Sara)», «9. pulsante: Elimina (di: Conti Paolo)». ({numero: [di chi e']}, quale sta per premere)."""
    testo = str((stato.get("letti_pc") or [""])[-1])
    trovate = [(int(m[1]), pc_pagina.nome_pulito(m[3]), g[1], m[2]) for m in elenco_visto._RIGA.finditer(testo[-60_000:]) if m[2] in ("pulsante", "link", "casella") and (g := re.search(r" \(di: ([^()\n]{3,200})", m[3]))]
    try:
        numero = int(a.get("numero") or 0)
    except (TypeError, ValueError):
        numero = 0
    mio = next((x for x in trovate if x[0] == numero), None)
    if not mio or mio[3] == "link" and set(_in_fila(mio[1])) <= set(_in_fila(detto)) and not controllo_finale._DA_FARE.search(mio[1]):   # il reparto «Corsa», in cima e in mezzo alla pagina delle scarpe da corsa: ha detto proprio quello
        return {}, 0
    return {n: [di] for n, nome, di, _tipo in trovate if nome == mio[1]}, numero


def _per_la_riga(elenco: dict, tipo: str, suo: str, chiesto: str, scelte=()) -> tuple[dict[int, list[str]], int]:
    """«Segna come pagata» vale per la riga scelta nell'elenco: ({numero: caselle}, quella scelta, o la prima di cui puo' parlare l'utente). ({}, 0) = quel pulsante fa altro."""
    if tipo not in ("pulsante", "voce di menu") or not suo:
        return {}, 0
    righe = {n: [c.strip() for c in v[1].split("|")] for n, v in elenco.items() if v[0] in _RIGHE and "|" in v[1]}
    if not 2 <= len(righe) <= 400:
        return {}, 0
    from . import la_sua_riga, mai_cominciato   # solo qui: si appoggiano a questo
    if la_sua_riga._UNA_NUOVA.search(chiesto[:3000]) or not mai_cominciato._punti(suo.split(" > ")[-1], " ".join(liscio(chiesto[:3000]).split()), mai_cominciato._parole(chiesto), set()):
        return {}, 0
    if scelte := [n for n in righe if n in scelte]:
        return (righe, scelte[0]) if len(scelte) == 1 else ({}, 0)
    return righe, next(iter(la_sua_riga.quali(righe, chiesto)), 0)


def _titoli(stato: dict) -> list[str]:
    m = list(re.finditer(r"\(Tabella, colonne: ([^\n]{1,600})\)", str((stato.get("letti_pc") or [""])[-1])[-60_000:]))
    return [t.strip() for t in m[-1][1].split("|")] if m else []


def _descritta(celle: list[str], altre: list[list[str]], titoli: list[str], nome: set[str]) -> str:
    """«Conti Paolo (interno 11, 70,00 euro)»."""
    chi = next((c for c in celle if nome <= _parole(c)), "") or next((c for c in celle if nome & _parole(c)), celle[0])
    diverse = [i for i, c in enumerate(celle) if c and c != chi and any(i >= len(b) or liscio(b[i]) != liscio(c) for b in altre)]
    in_piu = [f"{titoli[i].lower()} {celle[i]}" if i < len(titoli) and titoli[i] and re.fullmatch(r"[\d.,/ -]{1,12}", celle[i]) else celle[i] for i in diverse]
    return " ".join(chi.split())[:70] + (f" ({', '.join(x[:40] for x in in_piu[:2])})" if in_piu else "")


_NUMERI = ("", "", "due", "tre", "quattro", "cinque", "sei")
_SOLO_GUARDA = re.compile(r"\?|\b(?:dimmi|dirmi|dicci|guard|mostr|ved[ie]|vedere|cerc|trov|legg|controll|verific|quant[oaie]|qual[ei]?\b|apri|aprimi|elenc|sai\b|sapere|tell|show|find|look|check|read|how|what|which|open|list|zeig|such|pr[üu]f|montre|cherche|lis\b|muestra|busca|mostre|procure)", _I)
_E_SUCCESSO = re.compile(r"\b(?:ha|hanno|e'|è|sono|has|have|is|are|hat|haben|ist|a|ont|est|han|foi|pagou)\s{1,3}(?:gi[aà]\s{1,3}|appena\s{1,3}|just\s{1,3}|already\s{1,3})?(?:\w{2,20}(?:at|ut|it|ett|ess|ort|ert|ost|vers|ris|int)[oaie]|paid|returned|bezahlt|pay[eé]|pagado|pago)\b", _I)


def _vuole_cambiare(chiesto: str) -> bool:
    """Anche «Conti ha pagato la quota di dicembre», detto e basta: a chi ha davanti il programma del condominio lo si dice perche' lo segni."""
    return controllo_finale.da_fare(chiesto) or bool(_E_SUCCESSO.search(chiesto[:1500])) and not _SOLO_GUARDA.search(chiesto[:1500])


# «Bruno quello del magazzino», «il Conti di Latina», «Serra, la maestra»: dopo il nome dice lui quale, con una parola che sta nella sua riga. «Conti ha pagato» no: quello e' il lavoro da fare.
_POI_DICE = r"(?: ?\((?=\w)|[\s,(–-]{1,4}(?:quell[oa] (?:li |la )?)?(?:di|del|dello|della|dell'|dei|degli|delle|al|allo|alla|all'|in|nel|nella|a|da|il|la|lo|l'|che (?:sta|lavora|abita|vive|fa|e'|viene)(?: (?:in|a|al|alla|nel|nella|il|la|di|del|della))?|from|of|the|in the|from the) ?)((?:[\w']+ ?){1,3})"


_LO_METTE = re.compile(r"\b(?:spost|mett|segn|assegn|pass|cambi|port|aggiung|iscriv|mand|invi|da(?:i|gli|lle)?\b|fiss|prenot|inser|scriv|registr|promuov|trasfer|togl|lev|move|put|set|assign|add|mark)\w*\b[^.;\n]{0,45}$")
_DICE_QUALE = re.compile(r" ?\(|\s?,|[\s,(–-]{1,4}(?:quell[oa]\b|di\b|del\b|dello\b|della\b|dell'|dei\b|degli\b|delle\b|che\b|from\b|of\b)")


def _stessa_riga(stato: dict, suo: frozenset, altro: frozenset) -> bool:
    """«Irene Verdi» fra gli allievi e «Ugo Verdi» fra chi paga, nella stessa riga: non sono due scelte, e' la stessa cosa (le lettere della scuola di musica, 2/1/2027)."""
    insieme = False
    for t in [*(stato.get("letti_pc") or [])[-20:], *list((stato.get("documenti_letti") or {}).values())[-10:]]:
        for riga in str(t)[-60_000:].splitlines():
            if len(riga) < 2000 and "|" in riga and altro <= (pp := set(_in_fila(riga))):
                if not suo <= pp:
                    return False
                insieme = True
    return insieme


def _della_sua_riga(stato: dict, chiavi: list[frozenset], nome: set[str], tutto: str) -> frozenset | None:
    """Chi e', da quello che l'utente ha detto subito dopo il nome e che sta scritto solo nella riga di uno di loro. None = non si sa (1/1/2027: «Bruno quello del magazzino», e chiedeva quale dei due Bruno)."""
    piano = " ".join(liscio(tutto[:6000]).split())
    dette = set()
    for m in re.finditer(rf"\b(?:{'|'.join(map(re.escape, sorted(nome, key=len, reverse=True)))})\b(?P<come>{_POI_DICE})", piano):
        if _LO_METTE.search(piano[max(0, m.start() - 70):m.start()]) and not _DICE_QUALE.match(m["come"]):   # «sposta Conti al giovedì»: e' dove deve andare, non quale dei due
            continue
        dette |= _parole(m[2])
    for m in re.finditer(rf"\b(?:{'|'.join(map(re.escape, sorted(nome, key=len, reverse=True)))})\b (?:dal|dalla|dall'|dallo|da|from) ?([\w']{{4,}}) (?:al|alla|all'|allo|a|to)\b", piano):   # «sposta Conti dal martedì al giovedì»: e' quello del martedi'
        dette |= _parole(m[1])
    dette = dette - _COMUNI - nome
    dette = {p for p in dette if len(p) >= 4 and not p.isdigit()}
    if not dette:
        return None
    sue: dict[frozenset, set[str]] = {k: set() for k in chiavi}
    for t in [*(stato.get("letti_pc") or [])[-20:], *list((stato.get("documenti_letti") or {}).values())[-10:]]:
        for riga in str(t)[-60_000:].splitlines():
            if len(riga) < 2000 and (di_chi := [k for k in chiavi if k <= (pp := _parole(riga))]) and len(di_chi) == 1:
                sue[di_chi[0]] |= pp & dette
    con = [k for k, v in sue.items() if v - set().union(*(x for j, x in sue.items() if j != k))]
    return con[0] if len(con) == 1 else None


def _omonimi(stato: dict, testo, tutto: str, per_trovare_la_riga: bool = False) -> tuple[set[str], list[str]]:
    """L'AI sta per scrivere «Conti Sara», e l'utente ha detto «Conti»: ({"conti"}, ["Conti Sara", "Conti Paolo"]) se fra le cose lette ce n'e' un altro. Solo nomi propri: 2-5 parole, quelle in piu' con la maiuscola."""
    testo = " ".join(str(testo or "").split()) if isinstance(testo, str) else ""
    parole = _in_fila(testo)
    if not 2 <= len(parole) <= 5 or len(testo) > 60 or any(p.isdigit() for p in parole):
        return set(), []
    dette = set(_in_fila(tutto))
    nome = {p for p in parole if p in dette and p not in _COMUNI and len(p) >= 3}
    in_piu = {p for p in parole if p not in dette and p not in _COMUNI and len(p) >= 3}
    if not nome or not in_piu or not _nomi_propri(testo, in_piu):
        return set(), []
    suo, trovati = nome | in_piu, {}
    for t in [str(t) for t in (stato.get("letti_pc") or [])[-20:]] + [str(t) for t in (stato.get("documenti_letti") or {}).values()][-10:]:
        for pezzo in re.split(r"[|\n\t·;,:()«»→/\"]|\s[-–]\s", t[-40_000:]):
            pezzo = pezzo.strip(" .*-•")
            if not 3 < len(pezzo) <= 60 or not nome <= (pp := {p for p in _in_fila(pezzo) if p not in _COMUNI}) or not 2 <= len(pp) <= 5 or any(p.isdigit() for p in pp):
                continue
            if _nomi_propri(pezzo, pp - nome):
                trovati.setdefault(frozenset(pp), pezzo)
    if frozenset(suo) not in trovati:
        return set(), []
    altri = [k for k in trovati if not suo <= k and not any(x < k and x != nome for x in trovati)]   # «Conti Paolo ha versato» e' ancora Conti Paolo
    if per_trovare_la_riga:   # il nome serve solo a trovare la riga: se ci sono tutti e due, la riga e' quella. Per togliere o cambiare proprio quel nome no: «Lunedì | Ada Verdi | Ugo Verdi» sono due persone
        altri = [k for k in altri if not _stessa_riga(stato, frozenset(suo), k)]
    if not altri or len(altri) > MASSIMO - 1:
        return set(), []
    if giusto := _della_sua_riga(stato, [frozenset(suo), *altri], nome, tutto):
        if giusto == frozenset(suo):
            return set(), []
        stato["sua_riga"] = trovati[giusto]
        return nome, [testo, trovati[giusto]]
    solo = {k: set(k) - nome for k in (frozenset(suo), *altri)}
    vanno = {k: _va_bene(tutto, nome, v) for k, v in solo.items()}
    if vanno[frozenset(suo)] and not all(vanno[k] for k in altri) or _lo_sa(stato, in_piu, [solo[k] - in_piu for k in altri], nome):
        return set(), []
    return nome, [testo, *(trovati[k] for k in altri)]


def _nomi_propri(testo: str, parole: set[str]) -> bool:
    """Quelle parole, li', cominciano tutte con la maiuscola: «Conti Sara» si', «Conti correnti» no."""
    scritte = {liscio(p): p for p in _PEZZO.findall(testo)}
    return bool(parole) and all((x := scritte.get(p)) and x[0].isupper() for p in parole)


# Aperta la scheda «Quote», l'app credeva di aver gia' cambiato qualcosa: la domanda l'ha lasciata scrivere all'AI, che ha scelto Conti Sara da sola e ha segnato pagata quella (26/12/2026). Una scheda aperta, una riga
# scelta, un link, una finestra portata davanti: finora ha solo guardato in giro.
_GIRANO = frozenset((*_CLICCA, "pc_finestre", "pc_finestre_sposta", "pc_apri", "pc_browser_apri", "pc_passi"))
_HA_GIRATO = re.compile(r"adesso e' (?:apert|scelt)[oa]\b|\bera gia' (?:apert|scelt)[oa]\b|si e' spostato il cursore|adesso sei su «|non vedo differenze|non e' cambiato niente")
_HA_TOCCATO = re.compile(r"\bcontiene\b|\bspuntat|\bvuoto\b|\bha risposto\b|un'altra finestra|\bho scelto\b|\bl'ho\b|\bavvisa\b")


def _gesti(stato: dict) -> list[tuple[str, str, str]]:
    """Tutti i gesti di questa richiesta, uno per uno: di una fila intera (pc_passi) quelli che ha dentro."""
    return [f for f in (*(stato.get("fatti_prima") or ()), *(stato.get("fatti_pc") or ()), *(stato.get("gesti_di_fila") or ())) if f[0] != "pc_passi" and controllo_finale._ha_cambiato(*f)]


def _ha_solo_aperto(stato: dict, cosa: str, riscontro: str) -> bool:
    """Quel clic ha aperto una scheda o una pagina, o ha scelto una riga, e basta. cosa: il nome di quello che ha premuto."""
    detto = re.sub(r"«[^»]{0,300}»", "«»", riscontro)
    if not _HA_GIRATO.search(detto) or _HA_TOCCATO.search(detto):
        return False
    letti = [str(t) for t in (stato.get("letti_pc") or [])[-20:]]
    e_un = lambda tipo: bool(cosa) and any(f". {tipo}: {cosa}" in t for t in letti)  # noqa: E731
    return not e_un("scelta") and ("adesso sei su «" not in detto or e_un("link"))   # «Bonifico» scelto in un modulo, e un pulsante che manda a un'altra pagina, sono gia' qualcosa


def _solo_girato(stato: dict) -> bool:
    from . import verita   # solo qui: si appoggia a tante altre
    if stato.get("fatte_prima") or verita._cambiano(stato) - _GIRANO:
        return False
    for nome, argomenti, esito in _gesti(stato):
        if nome == "pc_finestre" and not re.search(r'"(?:affianca|metti)"', argomenti):
            continue
        if nome not in _CLICCA or not _ha_solo_aperto(stato, (re.search(r"Cliccato «([^»\n]{1,200})»", esito) or ("", ""))[1], (re.search(r"\((?:CONTROLLO|SENZA EFFETTO)[^\n]{0,1200}", esito) or ("",))[0]):
            return False
    return True


def _risolto(stato: dict, riga: list[str]) -> str:
    """Quel gesto adesso va bene: di quel nome non c'e' piu' niente da chiedere."""
    for nome in [n for n in stato.get("quale_aspetta") or {} if set(n.split()) <= _parole(" ".join(riga))]:
        del stato["quale_aspetta"][nome]
    return ""


def _chiedi(stato: dict, tutto: str, chi: set[str], belle: list[str], chiave) -> str:
    """La domanda: pronta per l'utente se non e' ancora cambiato niente, se no la dice all'AI. Se l'AI ci riprova da sola la fa l'app comunque: quale dei due lo sa solo l'utente."""
    stato.setdefault("chiesto_quale", set()).add(chiave)
    volte, quale = stato.setdefault("chiesto_quante", {}), " ".join(sorted(chi))
    volte[quale] = volte.get(quale, 0) + 1
    if volte[quale] > 3:
        return ""
    detto = " ".join(dict.fromkeys(p for p in re.findall(r"[^\W\d_]{2,}", tutto) if liscio(p) in chi))[:60] or " ".join(p.capitalize() for p in sorted(chi))[:60]
    quanti = _NUMERI[len(belle)]
    stato.setdefault("quale_aspetta", {})[quale] = (detto, quanti, belle)
    from . import quale_fatto, verita   # solo qui: si appoggiano a tante altre
    if quale_fatto._in_italiano(tutto[:3000]) and (volte[quale] > 1 or not (stato.get("fatte_prima") or stato.get("detto_no")) and (not verita._cambiano(stato) or _solo_girato(stato))):   # in un'altra lingua la domanda la scrive l'AI
        stato["domanda_pronta"] = (detto, quanti, belle)
    return (f"NON FATTO: l'utente ha detto solo «{detto}», e qui ce ne sono {quanti}: {'; '.join(f'«{b}»' for b in belle)}. Non scegliere tu: finisci quello che non dipende da questo, poi chiedigli quale, con queste scelte.")


def nel_file(stato: dict, a: dict, chiesto, tutto) -> str:
    """Come fermo(), per un foglio o un testo da cambiare senza aprirlo: «quale»: «Conti Sara», e l'utente ha detto Conti."""
    if not isinstance(a, dict) or not isinstance(tutto, str) or not isinstance(chiesto, str) or not _vuole_cambiare(chiesto):
        return ""
    righe = [r for r in (a.get("righe") if isinstance(a.get("righe"), list) else [])[:3] if isinstance(r, dict)]
    if len(righe) > 2:
        return ""   # tante righe insieme: non ha scelto uno
    for testo in (a.get("quale"), a.get("cerca"), *(v for r in righe for v in list(r.values())[:3])):
        nome, belle = _omonimi(stato, testo, tutto, testo is a.get("quale") and bool(a.get("colonna")) and not a.get("cerca") and not righe)
        if testo and not belle:
            _risolto(stato, [str(testo)[:300]])
        if sua := stato.pop("sua_riga", ""):   # dice lui quale, e l'AI ha preso l'altro
            return f"NON FATTO: questo è «{' '.join(str(testo).split())[:60]}», ma da come l'ha detto l'utente è «{sua}»: nella sua riga c'è scritto quello che ha detto lui. Rifai la stessa chiamata con «{sua}», senza chiedere niente."
        if belle and not _dice_quale(chiesto, tutto, nome, False) and (no := _chiedi(stato, tutto, nome, belle, frozenset(belle))):
            return no
    return ""


def fermo(stato: dict, nome: str, a: dict, chiesto, tutto=None) -> str:
    """Il motivo per non fare questo gesto, o "". Lascia in stato["domanda_pronta"] la domanda da fare all'utente, se non ha ancora cambiato niente."""
    if nome not in (*_CLICCA, *_SCRIVE) or not isinstance(a, dict) or not isinstance(chiesto, str) or not isinstance(tutto := tutto if isinstance(tutto, str) and tutto.strip() else chiesto, str):
        return ""
    if stato.get("wa_da_solo") or not _vuole_cambiare(chiesto):   # nelle chat che apre da solo sceglie gia' il codice, e se ce ne sono due chiede (pc_veloce.py)
        return ""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, bool(a.get("testo"))) if elenco else (0, "", "", "")
    titoli: list[str] = []
    del_pulsante = False
    if tipo == "menu a tendina" and guarda_sul_sito.scelta_sua(tutto, suo):   # «la zona non me la ricordo, guardala tu sul sito»: chiedergli quale non serve
        return ""
    if tipo == "menu a tendina":
        voci = [v for v in elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if v]
        scelta = pc_pagina.piano(a.get("testo") or a.get("voce") or "")
        righe = {k: [v] for k, v in enumerate(voci, 1)}
        numero = next((k for k, v in righe.items() if scelta and pc_pagina.piano(v[0]) == scelta), 0)
    elif a.get("testo") or nome in _SCRIVE:
        nomi, belle = _omonimi(stato, a.get("testo"), tutto)
        if sua := stato.pop("sua_riga", ""):
            return f"NON FATTO: da come l'ha detto l'utente è «{sua}»: nella sua riga c'è scritto quello che ha detto lui. Rifai la stessa chiamata con «{sua}», senza chiedere niente."
        return _chiedi(stato, tutto, nomi, belle, frozenset(belle)) if belle and not a.get("al_posto_di") and not _dice_quale(chiesto, tutto, nomi, False) else ""
    elif tipo in _RIGHE:
        righe = {n: [c for c in (x.strip() for x in v[1].split("|"))] for n, v in elenco.items() if v[0] == tipo and v[1].strip()}
        titoli = _titoli(stato)
    else:
        righe, numero = _accanto(stato, a, tutto)
        if not righe:
            righe, numero = _per_la_riga(elenco, tipo, suo, tutto, elenco_visto.righe_scelte(stato, nome, a))
            del_pulsante = bool(righe)
            titoli = _titoli(stato) if righe else titoli
    if numero not in righe or len(righe) < 2 or len(righe) > 400:
        return ""
    altre, giusta, stessa = _uguali(stato, righe, numero, tutto)
    risolto = lambda: _risolto(stato, righe[numero])  # noqa: E731
    if giusta and not del_pulsante and (chiave := ("altra", " | ".join(righe[numero]))) not in stato.setdefault("chiesto_quale", set()):
        stato["chiesto_quale"].add(chiave)
        return f"NON FATTO: questa è «{' '.join(' | '.join(righe[numero]).split())[:80]}», e l'utente ha detto proprio «{' '.join(righe[giusta][0].split())[:60] if len(righe[giusta]) == 1 else ' '.join(' | '.join(righe[giusta]).split())[:80]}»{f', che è il numero {giusta}' if tipo != 'menu a tendina' else ''}: scegli quello. Se vuoi davvero questo, rifai la stessa chiamata."
    if not altre or len(altre) > MASSIMO - 1:
        return "" if giusta else risolto()
    chi = {p for p in _parole(" ".join(righe[numero])) if p not in _COMUNI and not p.isdigit() and len(p) >= 3 and all(p in _parole(" ".join(righe[n])) for n in altre)}
    chi = chi & _parole(tutto) or chi & _scritto_male(tutto, {n: _parole(" ".join(righe[n])) for n in (numero, *altre)}, numero)
    if not chi or _dice_quale(chiesto, tutto, chi, stessa):
        return risolto()
    quali = sorted([numero, *altre])
    if _li_vuole_tutti(chiesto, chi, len(quali)):
        return risolto()
    if detta := _dal_giorno(righe, quali, chiesto):
        if detta == numero or (chiave := ("giorno", " | ".join(righe[numero]))) in stato.setdefault("chiesto_quale", set()):
            return risolto()
        stato["chiesto_quale"].add(chiave)
        return (f"NON FATTO: questa è «{' '.join(' | '.join(righe[numero]).split())[:80]}», e per la data che ha detto l'utente la sua è il numero {detta}, «{' '.join(' | '.join(righe[detta]).split())[:80]}»: scegli quella. "
                "Se vuoi davvero questa, rifai la stessa chiamata.")
    return _chiedi(stato, tutto, chi, [_descritta(righe[n], [righe[x] for x in quali if x != n], titoli, chi) for n in quali], frozenset(" | ".join(righe[n]) for n in quali))


_QUALE = re.compile(r"\b(?:quale|quali|chi|which|who|welche\w?|quel(?:le)?s?|cual(?:es)?|qual|quais)\b", _I)
_TUTTO_FATTO = re.compile(r"\b(?:tutto|tutti|tutte|completat\w*|finito|all done|everything)\b|^\W*(?:fatto|ecco|ok|perfetto|done)\W*$", _I)


def _gia_deciso(stato: dict, belle: list[str]) -> bool:
    """Intanto l'ha fatto su uno di loro: quale fosse l'ha letto da qualche parte, e non c'e' piu' niente da chiedere."""
    nomi = [n for b in belle if len(n := " ".join(liscio(b.partition(" (")[0]).split())) >= 3]
    return any(n in " ".join(liscio(f"{a} {e.partition(chr(10) * 2)[0]}").split()) for _g, a, e in _gesti(stato) for n in nomi)


def mai_fatta(stato: dict, risposta, a_tappe: bool = False) -> str:
    """Gli era stato detto di chiedere quale dei due, e risponde senza chiederlo («Bassi Carla e Conti Sara adesso sono pagate», 26/12/2026): la domanda la fa l'app, dopo quello che ha detto del resto."""
    aspetta = stato.get("quale_aspetta") or {}
    if not aspetta or stato.get("detto_no") or stato.get("schermo_fermato"):
        return ""
    from . import quale_fatto   # solo qui: si appoggia a tante altre
    nome, (detto, quanti, belle) = next(iter(aspetta.items()))
    testo, sue = str(risposta or "")[:6000], set(nome.split()) | {p for b in belle for p in _in_fila(b.partition("(")[0]) if len(p) >= 3 and p not in _COMUNI}
    chieste = re.findall(r"[^.!?\n]{0,300}\?", testo)   # «Vuoi che faccia altro?» non e' quella domanda; «Per Conti, intendi Sara o Paolo?» si', e anche «Quale dei due?» con i nomi sopra o sotto
    if any(sue & _parole(d) or _QUALE.search(d) and sue & _parole(testo) for d in chieste) or _gia_deciso(stato, belle):
        del stato["quale_aspetta"]
        return ""
    if not quale_fatto._in_italiano(str(stato.get("richiesta_intera") or stato.get("chiesto") or "")[:3000]):
        return ""
    stato["domanda_pronta"] = (detto, quanti, belle)
    resto = "\n".join(r for r in (" ".join(f for f in re.split(r"(?<=[.!?])\s+", riga) if f.strip() and not sue & _parole(f) and not _TUTTO_FATTO.search(f) and "?" not in f) for riga in testo.split("\n")) if r.strip(" -*•#"))
    fatta = domanda(stato, a_tappe)
    return f"{resto}\n\n{fatta}" if len(resto.split()) >= 4 and "```" not in resto else fatta


def domanda(stato: dict, a_tappe: bool = False) -> str:
    """La domanda gia' scritta, da mandare all'utente al posto di un altro giro. "" = non c'e'."""
    pronta = stato.pop("domanda_pronta", None)
    if not pronta:
        return ""
    stato.pop("quale_aspetta", None)
    detto, quanti, belle = pronta
    from . import verita   # solo qui: si appoggia a tante altre
    niente = not stato.get("fatte_prima") and (not verita._cambiano(stato) or _solo_girato(stato))
    testo = f"Di «{detto}» ce ne sono {quanti}, e non voglio cambiare {'quello sbagliato' if len(belle) == 2 else 'quelli sbagliati'}: {'per ora non ho toccato niente' if niente else 'qui mi sono fermato'}."
    if a_tappe:
        return f"{testo} Sono {', '.join(belle[:-1])} e {belle[-1]}. Quale intendi?"
    return f"{testo}\n\n```scelta\nQuale intendi?\n" + "\n".join(f"- {b}" for b in belle[:5]) + "\n```"
