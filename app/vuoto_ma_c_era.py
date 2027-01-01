"""«Uniscimi i due elenchi del coro, ognuno una volta sola, e il telefono e la mail presi da dove ci sono» (1/1/2027).

Provando Jack con un'AI vera: quattordici persone, tutte, in ordine, e a Marta Conti e a Bruno Tozzi il telefono vuoto. Nell'altro elenco c'era. La risposta diceva «telefono e mail presi da dove c'erano».
Mettere insieme due tabelle e' un lavoro da programma: prima che il foglio nuovo sia scritto, le caselle vuote si cercano per nome nei documenti letti in questa richiesta.
- pulito(): le riempie, se l'utente vuole unire degli elenchi o ha chiesto proprio quel dato, e quando si sa di chi sono e di che cosa: la stessa colonna («Telefono mamma» con «Telefono mamma»; «Cell.» con «Telefono» solo se di telefoni ce n'e' uno per parte), la stessa persona (mai fra due omonimi, mai dal solo nome
  di battesimo), e mai se l'utente ha detto di togliere qualcosa. Nel dubbio la casella resta vuota: un numero sbagliato e' peggio (ricontrollo dell'1/1/2027). Se in due elenchi ce n'e' uno diverso non sceglie, e lo dice. E se deve unire gli elenchi e qualcuno e' rimasto fuori, lo fa rimettere (una volta).
Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from collections import Counter

from .quale_riga import liscio

# (che cos'e', come si puo' chiamare la colonna e basta, quando il nome ne parla anche solo). «Telefono papà», «Telefono fisso», «Mail del commercialista» ne parlano, ma valgono solo fra colonne con quel nome
_GENERI = (("la mail", re.compile(r"(?:indirizzo |contatto )?(?:(?:e-? ?)?mail|posta(?: elettronica)?)(?: address)?"), re.compile(r"mail|\bposta\b")),
           ("il telefono", re.compile(r"(?:(?:n\.?|num\.?|numero|recapito)(?: di)? ?)?(?:tel\.?|telefon[oi]|telefonico|cell\.?|cellulare|phone(?: number)?|mobile)(?: ?[/e] ?(?:tel\.?|telefono|cell\.?|cellulare))?"), re.compile(r"\btel\b|\btelef|\bcell|\bphone|\bmobile\b|\bfisso\b|whatsapp")),
           ("la data di nascita", re.compile(r"(?:data (?:di )?)?nascita|nat[oa](?: il)?|(?:date of )?birth(?: ?date|day)?"), re.compile(r"nascit|\bnat[oa]\b|birth")),
           ("l'indirizzo", re.compile(r"indirizzo(?: di casa| di residenza)?|via|residenza|(?:home )?address"), re.compile(r"indirizz|\bvia\b|residenz|\baddress")),
           ("il codice fiscale", re.compile(r"codice fiscale|c\.? ?f\.?|cod\.? ?fisc(?:ale|\.)?"), re.compile(r"codice fisc|^c\.? ?f\.?$|^cod\.? ?fisc")), ("la citta'", re.compile(r"citta(?: di residenza)?|comune(?: di residenza)?|city"), re.compile(r"\bcitta\b|\bcomune\b|\bcity\b")),
           ("l'IBAN", re.compile(r"(?:codice )?iban"), re.compile(r"\biban\b")), ("la partita IVA", re.compile(r"partita iva|p\.? ?iva"), re.compile(r"partita iva|p\.? ?iva")))
_COGNOME, _NOME = re.compile(r"\bcognome|\bsurname|\blast name"), re.compile(r"\bnome\b|\bnominativo|\bname\b|\bcontatto\b|\bsoci[oa]\b|\bclient[ei]\b|\balliev[oi]\b|\balunn[oi]\b|\biscritt[oi]\b|\bpersona\b|\bragione sociale|\bditta\b|\bfornitor[ei]\b")
_UNISCE = re.compile(r"\bunisc\w*|\bunir\w*|\bunit[oaie]\b|\bfond(?:i|ere|imi|ili)\b|\b(?:mett\w*|metter\w*) (?:tutt[oi] )?insieme|\b(?:un|uno|una) (?:sol[oa]|unic[oa])\b|\b(?:elenco|foglio|file|lista|rubrica|tabella) (?:sol[oa]|unic[oa])\b|\bmerge\b|\bcombin\w+|\bone (?:single )?(?:list|file|sheet)\b")
_VUOTA = re.compile(r"\(vuota\)|[-–—/.?]*|n\.?d\.?|n/a|none|null|manca(?:nte)?|non (?:c'e|presente|disponibile|indicat[oa])", re.I)
_LA_VUOLE_VUOTA = re.compile(r"\bvuot\w+|\bin bianco\b|\ba mano\b|\bda (?:riempire|compilare|scrivere|completare)\b|\bli (?:metto|scrivo|riempio) io\b|\b(?:la|lo|li|le) (?:riempio|compilo|completo|scrivo) io\b|\bblank\b|\bempty\b"
                             r"|\b(?:spazi\w?|casell\w+|post[oi]|righ\w+|colonn\w+) (?:\w+ ){0,2}?(?:per|dove|in cui)\b|\bfirm(?:a|e|are|ano|ino)\b|\b(?:scriv|riemp|compil|mett|aggiung)\w* loro\b|\bloro (?:ci |lo |la |li |le )?(?:scriv|riemp|compil|mett)\w+|\b(?:blank )?space for\b|\bsign(?:ature|atures|ing)?\b")
_TOGLIE = re.compile(r"\b(?:tog\w{2,7}|tolt[oaie]|cancell\w+|elimin\w+|lev(?:a|ami|alo|ala|ali|ale|are)|rimuov\w+|nascond\w+|copr(?:i|ire|ilo|ila)|oscur\w+|senza|privacy|anonim\w+|non (?:lo|la|li|le) (?:vuol|dev|dat|dar|metter)\w*|non (?:metter|scriver|riportar)\w*|remove|delete|without|hide)\b")   # «togli il telefono di Ada, che non lo vuole dare»
# Di chi, e di che cosa, si parla in una frase con un «non», un «tranne», un «solo», un «vecchio»: quello l'app non lo riempie, in nessun caso. «Ada non vuole che si veda», «preferisce non darlo», «quello che c'e' non vale piu'»,
# «di Ada metti solo il nome» erano dodici modi su tredici che l'elenco delle parole per «togliere» non conosceva (ricontrollo dell'1/1/2027)
_UN_NO = re.compile(r"\b(?:non|senza|tranne|eccetto|salvo|meno|sol[oa]|soltanto|solamente|mai|nessun\w*|sbagliat\w+|vecchi\w?|cambiat\w+|privacy|riservat\w+|segret\w+|anonim\w+|nascond\w+|copr\w+|oscur\w+|tog\w{2,7}|tolt\w|lev\w+|cancell\w+|elimin\w+|rimuov\w+|preferi\w+|rifiut\w+|lasci\w+|"
                    r"esclu\w+|a parte|not|don't|doesn't|without|except|only|hide|remove|never)\b")
_UNO_SOLO = re.compile(r"\b(?:un[oa]?|foglio|file|elenco|lista|excel|tabella|documento|rubrica|volta|riga) (?:sol[oa]|unic[oa])\b|\b(?:senza|non) (?:\w+ ){0,2}?(?:ripet\w+|dopp\w+|duplic\w+)(?: (?:nessun\w?|i nomi|le persone|nomi))?|\bnon (?:dimentic|perd|salt|lasci\w* fuori)\w*(?: nessun\w?)?")
_I_DATI = re.compile(r"\b(?:dati|recapit\w+|contatt\w+|anagrafic\w+|rubric\w+|riferiment\w+|complet\w+|pulit\w+|in ordine|ordinat\w+|sistem\w+|uguale|copia\w*|details|contacts?)\b")
_I_DOPPIONI = re.compile(r"\b(?:tog\w{2,7}|cancell\w+|elimin\w+|lev\w{1,5}|rimuov\w+|senza|remove|without)\s(?:\w+\s){0,3}?(?:dopp\w+|duplicat\w+|ripe(?:tu|ti|te)\w+|duplicates?)\b")
_NON_TUTTI = re.compile(r"\b(?:sol(?:o|tanto|amente) (?:i|gli|le|la|il|l'|quell\w|chi|se|con|dei|degli|delle|per)\b|tranne|eccetto|esclus\w|esclud\w+|salvo|a parte|meno (?:quell|chi)|(?:quell[ie]|tutt[ie]|gente|soci|iscritt[ie]|person[ae]) (?:che|con|senza)\b|only|\bunder\b|\bover\b|\b(?:sotto|sopra|oltre|almeno|fino a) (?:(?:i|gli|le|ai|agli) )?(?:\d|\w+ anni)|\b(?:min|magg)iorenn|\bdel (?:consiglio|direttivo|gruppo)\b)")
_DITTA = re.compile(r"\bragione sociale|\bditta\b|\bfornitor[ei]\b|\bcliente?\b|\bcompany\b")
_MASSIMO = 3000


def _genere(nome) -> str:
    n = liscio(nome).strip()
    if re.search(r"\b(?:luogo|provincia|comune|paese|stato|citta|nazione|regione|ospedale|place) (?:di|of) (?:nascita|birth)|\bnat[oa] (?:a|in)\b", n):   # «Luogo di nascita» non e' la data (ricontrollo dell'1/1/2027: nessuno aveva piu' il telefono)
        return ""
    return next((g for g, _tutto, r in _GENERI if r.search(n)), "") if len(n) < 40 else ""


def _stessa_colonna(una: str, i: int, sua: dict[int, str], altra: str, k: int, loro: dict[int, str]) -> bool:
    """«Telefono papà» e «Telefono papà»; «Cell.» e «Telefono» se di telefoni ce n'e' uno solo di qua e uno solo di la'."""
    a, b = (re.sub(r"[\W_]+", " ", liscio(x)).strip() for x in (una, altra))
    if a == b:
        return list(sua.values()).count(sua[i]) == 1 or a != ""
    tutto = next(r for g, r, _ in _GENERI if g == sua[i])
    return sua[i] == loro[k] and all(list(x.values()).count(sua[i]) == 1 for x in (sua, loro)) and all(tutto.fullmatch(liscio(x).strip(" :*")) for x in (una, altra))


def _vuoto(v) -> bool:
    return v is None or len(v := str(v).strip()) < 40 and bool(_VUOTA.fullmatch(v))


def _chi(campi: list, quali: list[int]) -> frozenset:
    return frozenset(re.findall(r"[^\W\d_]{2,}", liscio(" ".join(str(campi[i]) for i in quali if i < len(campi) and not _vuoto(campi[i])))))


def _colonne(testa: list) -> tuple[list[int], dict[int, str]]:
    """(le colonne del nome, {colonna: che cosa c'e'}). [] = non e' una tabella di persone."""
    piani = [liscio(c).strip() for c in testa]
    generi = {i: g for i, c in enumerate(testa) if (g := _genere(c)) and piani.count(piani[i]) == 1}   # «Madre | Telefono | Padre | Telefono»: quale dei due non si sa
    nomi = [next((i for i, p in enumerate(piani) if r.search(p) and i not in generi and (r is _COGNOME or not _COGNOME.search(p) or "nome e cognome" in p or "cognome e nome" in p)), None) for r in (_COGNOME, _NOME)]
    return list(dict.fromkeys(i for i in nomi if i is not None)), generi


def _tabelle(testo: str) -> list[tuple[list[str], list[list[str]]]]:
    """Le tabelle di persone di un documento letto: «a | b | c», o un csv con «;» o col tabulatore."""
    fuori, adesso = [], None
    for riga in str(testo or "").splitlines()[:_MASSIMO]:
        if len(riga) > 4000:
            adesso = None
            continue
        segno = next((s for s in (" | ", ";", "\t") if s in riga), "")
        campi = [c.strip() for c in riga.split(segno)] if segno else []
        if len(campi) < 2:
            adesso = adesso if riga.strip() and not riga.lstrip().startswith("[") else None
            continue
        nomi, generi = ([], {}) if re.search(r"\d{4}|@", riga) else _colonne(campi)
        if nomi and generi:
            adesso = (campi, [])
            fuori.append(adesso)
        elif adesso:
            adesso[1].append(campi)
    return [t for t in fuori if t[1]]


def _schedario(testi) -> tuple[list, dict, set]:
    """([(colonna, generi, {chi: valore} per ogni colonna…)], {chi: come si scrive}, chi non si sa se e' uno o due) da tutti gli elenchi letti."""
    colonne, gente, incerti, nascite = [], {}, set(), {}
    for testo in testi:
        for testa, righe in _tabelle(testo):
            nomi, generi = _colonne(testa)
            visti = [_chi(r, nomi) for r in righe]
            volte = Counter(visti)
            rovescio = bool(_COGNOME.search(liscio(testa[nomi[0]])) and len(nomi) > 1)
            ditte = any(_DITTA.search(liscio(testa[i])) for i in nomi)
            suoi: dict[int, dict] = {i: {} for i in generi}
            for r, chi in zip(righe, visti):
                if not chi:
                    continue
                if volte[chi] > 1 or len(chi) < 2 and not ditte:   # due «Ugo Conti» nello stesso elenco, o solo «Marta»: non si sa di chi e'
                    incerti.add(chi)
                gente.setdefault(chi, " ".join(r[i] for i in sorted(nomi, reverse=rovescio) if i < len(r)))
                for i, g in generi.items():
                    if i < len(r) and not _vuoto(r[i]):
                        suoi[i][chi] = r[i]
                        if g in _DISTINGUE:
                            nascite.setdefault((chi, g), set()).add(_nudo(g, r[i]))
            colonne += [(testa[i], i, generi, suoi[i]) for i in generi]
    return colonne, gente, incerti | {chi for (chi, _g), v in nascite.items() if len(v) > 1}


_DISTINGUE = ("la data di nascita", "il codice fiscale", "la citta'")   # diversi: sono due persone con lo stesso nome


def _nudo(genere: str, valore) -> str:
    valore = str(valore)
    if genere == "il telefono":
        return re.sub(r"\D", "", valore)[-9:]
    if genere == "la data di nascita" and (m := re.match(r"\s*(?:(\d{4})-(\d{1,2})-(\d{1,2})|(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}))", valore)):
        return "-".join(str(int(x)) for x in ((m[1], m[2], m[3]) if m[1] else (m[6], m[5], m[4])))
    return re.sub(r"\W", "", liscio(re.sub(r"\([^()]{0,40}\)", "", valore) if genere == "la citta'" else valore))


def _da_non_riempire(chiede: str, gente: dict) -> tuple[set, set]:
    """(le persone, le cose) di cui si parla in una frase con un «non», o in quella accanto."""
    frasi = re.split(r"[.;!?\n]+", _UNO_SOLO.sub(" ", chiede))
    no = [i for i, f in enumerate(frasi) if _UN_NO.search(f)]
    vicine = {p for i in no for f in frasi[max(0, i - 1):i + 2] for p in re.findall(r"[^\W\d_]{3,}", f)}
    return {chi for chi in gente if chi & vicine} if vicine else set(), {g for g, _t, r in _GENERI for i in no if r.search(frasi[i])}


def _non_ci_sono(gente: dict, scritti: set) -> list[str]:
    """Chi manca. «Ada Rossi» c'e' anche se e' scritta «Ada Rossi Verdi». Per parole: con mille nomi per parte ognuno contro tutti ci metteva dei secondi."""
    per_parola: dict[str, list] = {}
    for s in scritti:
        for p in s:
            per_parola.setdefault(p, []).append(s)
    return [v for chi, v in gente.items() if chi not in scritti and not any(chi <= s or s <= chi for p in chi for s in per_parola.get(p, ())[:400])]


def _le_righe(a: dict) -> list[tuple[list, list]]:
    """Le tabelle che sta per scrivere: [(i nomi delle colonne, le righe)], le righe sono quelle vere (liste o dizionari), da cambiare li'."""
    fuori = []
    for f in [a, *(f for f in (a.get("fogli") if isinstance(a.get("fogli"), list) else ()) if isinstance(f, dict))]:
        for k in ("righe", "tabella"):
            righe = f.get(k)
            if not isinstance(righe, list) or len(righe) < 2:
                continue
            if all(isinstance(r, dict) for r in righe):
                fuori.append((list(dict.fromkeys(str(c) for r in righe for c in r)), righe))
            elif all(isinstance(r, list) for r in righe):
                fuori.append(([str(c) for c in righe[0]], righe[1:]))
    return fuori


def _un_altro(chi: frozenset, campi: list, generi: dict[int, str], colonne: list) -> bool:
    """Nella riga c'e' gia' la data di nascita (o il codice fiscale), e negli elenchi e' un'altra: e' un'altra persona."""
    return any(g in _DISTINGUE and i < len(campi) and not _vuoto(campi[i]) and any(g2.get(k) == g and chi in suoi and _nudo(g, suoi[chi]) != _nudo(g, campi[i]) for _n, k, g2, suoi in colonne) for i, g in generi.items())


def nel_foglio(stato: dict, a: dict) -> tuple[dict, str]:
    """Le righe da aggiungere a un foglio che c'e' gia' («aggiungimi al foglio dei soci quelli dell'altro elenco»): lo stesso. (la chiamata, la nota)"""
    righe = a.get("righe")
    if a.get("che") != "aggiungi" or not isinstance(righe, list) or not righe or not all(isinstance(r, dict) for r in righe):
        return a, ""
    nuovo = {"formato": "excel", "righe": [dict(r) for r in righe] + [{}]}   # con una riga sola non sarebbe una tabella
    _a, nota, _no = pulito(stato, nuovo, unisce=False, sul_suo=True)
    return ({**a, "righe": nuovo["righe"][:-1]}, nota) if nota else (a, "")


def pulito(stato: dict, a: dict, unisce: bool = True, sul_suo: bool = False) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per Jack, il rifiuto)"""
    if str(a.get("formato") or "") not in ("excel", "csv", "word", "pdf", "contatti") or a.get("azione") == "cambia_testo" or not (tabelle := _le_righe(a)):
        return a, "", ""
    from . import estranei   # solo qui: si appoggia a tante altre
    letti = [str(t) for t in (stato.get("documenti_letti") or {}).values() if t]
    colonne, gente, incerti = _schedario(letti)
    chiede = _I_DOPPIONI.sub(" ", liscio(estranei.intera(stato)))
    if not gente or _LA_VUOLE_VUOTA.search(chiede) or _TOGLIE.search(chiede):   # «la colonna del telefono lasciala vuota, la riempio io», «senza il numero di Ada, che non lo vuole dare»
        return a, "", ""
    lo_vuole = sul_suo or bool(_UNISCE.search(chiede) or _I_DATI.search(chiede))
    di_chi_no, che_no = _da_non_riempire(chiede, gente)
    messi, diversi, scritti, da_persone = [], [], set(), False
    for testa, righe in tabelle:
        nomi, generi = _colonne(testa)
        if not nomi:
            continue
        da_persone = True
        fonti = {i: [(g2, suoi) for altra, k, g2, suoi in colonne if _stessa_colonna(testa[i], i, generi, altra, k, g2)] for i in generi}
        tutte = [[r.get(c) for c in testa] if isinstance(r, dict) else list(r) for r in righe]
        volte = Counter(_chi(campi, nomi) for campi in tutte)
        for r, campi in zip(righe, tutte):
            if not (chi := _chi(campi, nomi)):
                continue
            scritti.add(chi)
            if chi in incerti or chi in di_chi_no or volte[chi] > 1 or _un_altro(chi, campi, generi, colonne):
                continue
            for i, g in generi.items():
                if i < len(campi) and not _vuoto(campi[i]) or g in che_no or not lo_vuole and not next(r for g2, _t, r in _GENERI if g2 == g).search(chiede):
                    continue
                valori = {_nudo(g, suoi[chi]): suoi[chi] for _g, suoi in reversed(fonti[i]) if chi in suoi}
                if not valori:
                    continue
                if len(valori) > 1:
                    diversi.append(f"{g} di {gente[chi]} ({' o '.join([*valori.values()][::-1][:3])})")
                    continue
                valore = next(iter(valori.values()))
                if isinstance(r, dict):
                    r[testa[i]] = valore
                else:
                    r.extend([""] * (i + 1 - len(r)))
                    r[i] = valore
                messi.append(f"{g} di {gente[chi]}")
    nota = f" (Ho riempito io le caselle vuote che negli elenchi letti c'erano: {', '.join(messi[:20])}{f' e altre {len(messi) - 20}' if len(messi) > 20 else ''}. Nel file ci sono gia': non rifarlo per questo.)" if messi else ""
    nota += f" (Queste caselle le ho lasciate vuote, perche' negli elenchi ci sono due valori diversi: {'; '.join(diversi[:8])}. Dillo all'utente.)" if diversi else ""
    fuori = _non_ci_sono(gente, scritti) if unisce and da_persone and len(letti) > 1 and not stato.get("uniti_detti") and _UNISCE.search(chiede) and not _NON_TUTTI.search(chiede) else []   # «solo quelli che hanno pagato»: chi resta fuori lo sa lei
    if fuori and len(fuori) * 2 < len(gente):
        stato["uniti_detti"] = True
        return a, "", (f"NON SCRITTO: l'utente vuole gli elenchi uniti, e nelle tue righe non ci sono: {', '.join(fuori[:30])}. Rimanda la stessa chiamata con tutti, {len(gente)} in tutto, ognuno una volta sola. "
                       "Se qualcuno non ci deve andare, ripeti questa stessa chiamata: la prossima volta passa.")
    return a, nota, ""
