"""Che cosa e' cambiato fra due elenchi, due fogli o due versioni di un testo: il confronto lo fa il programma (31/12/2026).

«Nei Documenti ci sono gita prima e gita adesso: chi si e' aggiunto, chi non viene piu', chi ha cambiato fermata?». Un'AI confronta quindici righe a memoria, e a trenta ne salta: qui le righe si
mettono in coppia dal nome (la colonna che le distingue), e si dice chi c'e' solo di qua, chi solo di la', che cosa e' diverso negli altri, e quante sono. Vale anche per due testi lunghi (un
contratto e quello corretto): frase per frase.
Non si dice mai «aggiunto» o «tolto»: quale dei due e' il piu' nuovo lo sa la richiesta. E se i due documenti non parlano della stessa cosa non si dice niente.
Solo conti: niente da chiamare."""
from __future__ import annotations

import datetime
import difflib
import re
import unicodedata
from collections import Counter

_I = re.IGNORECASE
RIGHE, VOCI, LUNGA = 6000, 60, 260        # righe da confrontare; differenze da scrivere; lettere di ognuna
PAROLE = 400                              # una frase piu' lunga non si mette accanto a tutte le altre: due testi senza punti tenevano fermo tutto per 8 secondi
IN_COMUNE = 0.3                           # quante devono essere le stesse, nel piu' corto, perche' siano due versioni della stessa cosa

_CAMBIATO = re.compile(
    r"\b(?:cos[a']?|che|quali?|dove|dimmi|chi)\b[^.!?\n]{0,60}?\b(?:cambiat[oaie]|cambia(?:no)?|divers[oaie]|modificat[oaie])\b|\bdifferen(?:za|ze|t[ei])\b|\bdifferisc\w+|"
    r"\b(?:confront|paragon|mett\w{1,4}\s{1,3}a\s{1,3}confronto)\w*|"
    r"\b(?:chi|quali?|cosa|che)\b[^.!?\n]{0,50}?\b(?:si\s{1,3}(?:[eè]['’]?|sono)\s{1,3}aggiunt[oaie]|aggiunt[oaie]|tolt[oaie]|sparit[oaie]|mancan?o?|in\s{1,3}pi[uù]['’]?|in\s{1,3}meno|non\s{1,3}(?:viene|vengono|c['’][eè]|ci\s{1,3}sono|risulta\w*)(?:\s{1,3}pi[uù]['’]?)?)\b|"
    r"\b(?:in\s{1,3}tutt[ei]\s{1,3}e\s{1,3}due|in\s{1,3}entramb[ei]|in\s{1,3}comune|nell['’]\s?altr[oa]|nel\s{1,3}(?:primo|secondo)|nella\s{1,3}(?:prima|seconda))\b|"
    r"\b(?:what(?:['’]s|\s{1,3}(?:is|has|have))?\s{1,3}(?:\w+\s{1,3}){0,3}(?:changed|different)|differences?|compare|who\s{1,3}(?:was|is|has)\s{1,3}(?:added|missing|removed)|in\s{1,3}both|"
    r"unterschied\w*|vergleich\w*|diff[ée]ren\w+|compar\w+|diferencia\w*|diferen[çc]a\w*)\b", _I)
# «Confronta i preventivi e dimmi quale conviene», «che differenza c'e' fra SPID e CIE»: e' un'altra domanda.
_CONVIENE = re.compile(r"\b(?:conviene|convenient\w+|costa\s{1,3}(?:di\s{1,3})?(?:meno|pi[uù])|miglior\w*|cheap\w*|best)\b", _I)
_IN_COMUNE = re.compile(r"\b(?:in\s{1,3}tutt[ei]\s{1,3}e\s{1,3}due|in\s{1,3}entramb[ei]|in\s{1,3}comune|in\s{1,3}both|ugual[ei]|stess[ei])\b", _I)

_SEPARATORI = ("|", "\t", ";", " - ", " – ", " — ", ": ", ",")
_VOCE = re.compile(r"^[\s>]{0,20}(?:[-•*–·]\s{1,4}|\d{1,4}\s{0,2}[.)\]]\s{1,4}|\[[ xX]?\]\s{0,4})")
_SPUNTA = re.compile(r"^[\s>]{0,20}(?:[-•*–·]\s{1,4})?\[([ xX]?)\]\s{0,4}(?=\S)")
_FOGLIO = re.compile(r"^\[(?:Foglio|Pagina)[^\]\n]{0,80}\]$|^[\s|=_*#-]+$", _I)
_TOTALE = re.compile(r"^\W{0,4}(?:(?:total[ei]?|in\s+tutto|gesamt)\b|(?:somma|sum|summe)\b(?=[\s.]{0,3}(?:[:=|;,\t-]|€|\d|$)))", _I)   # «Somma Luigi» e' una persona
_TOTALE_E_BASTA = re.compile(r"^\W{0,4}(?:total[ei]?|in\s+tutto|gesamt|somma|sum|summe)(?:\s+(?:general[ei]|complessiv[oaie]|final[ei]|parzial[ei]|in|euro|eur|iva|inclus[ao]|iscritti|persone|partecipanti|ore|spese|fatture|mese|anno|di|del))*\W*\d*\W*$", _I)
_FRASE = re.compile(r"(?<=[.!?;])\s+(?=[A-ZÀ-Ý«\"“(\d])")
_NUMERO = re.compile(r"[€$£]?\s{0,2}(-?\d{1,3}(?:[.\s]\d{3})+|-?\d+)(?:[.,](\d{1,2}))?\s{0,2}(?:€|euro|eur|\$|£)?", _I)
_GIORNO = re.compile(r"(?:(?P<a>\d{4})-(?P<m>\d{1,2})-(?P<g>\d{1,2})(?:[T ]00:00(?::00)?)?|(?P<g2>\d{1,2})[/.-](?P<m2>\d{1,2})[/.-](?P<a2>\d{4}|\d{2}))")


def vuole(chiesto) -> bool:
    """Chiede che cosa c'e' di diverso fra due cose scritte. Quale conviene, no."""
    t = str(chiesto or "")[:4000]
    return bool(_CAMBIATO.search(t)) and not _CONVIENE.search(t)


def _liscio(testo: str) -> str:
    senza = "".join(c for c in unicodedata.normalize("NFD", testo.casefold()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w€$%,./:+<>=✓✔✗✘✕✖☑☐☒★☆✅❌⭐❗❤👍👎🟢🟡🔴⚠-]+", " ", senza.replace("’", " ").replace("'", " ")).split()).strip(" .,:")


def _valore(testo: str) -> str:
    """Lo stesso valore scritto in due modi e' uguale: 12,50 e 12.5 €; 7/1/2027 e 2027-01-07 00:00:00."""
    t = testo.strip()
    if g := _GIORNO.fullmatch(t):
        anno = int(g["a"] or g["a2"])
        try:
            return datetime.date(anno + 2000 if anno < 100 else anno, int(g["m"] or g["m2"]), int(g["g"] or g["g2"])).isoformat()
        except ValueError:
            return _liscio(t)
    if re.fullmatch(r"-?0[.,]\d{1,6}", t):   # 0,500 e 0,5
        return f"{float(t.replace(',', '.')):g}"
    if (n := _NUMERO.fullmatch(t)) and not re.match(r"0\d", n[1]):   # 00184 e 007 non sono 184 e 7
        return f"{float(re.sub(r'[.\s]', '', n[1]) + '.' + (n[2] or '0')):.2f}" + "".join(x for x in "$£" if x in t)
    return _liscio(t) or t   # «?» non e' una casella vuota


def _nome(testo: str) -> str:
    """«Rossi Anna» e «Anna Rossi» sono la stessa persona. I numeri no: il 3 maggio non e' il 5 marzo, e «via Roma 12, 3» non e' «via Roma 3, 12»."""
    parole = re.findall(r"\w+", _valore(testo))
    return " ".join([*sorted(p for p in parole if not p[0].isdigit()), *(p for p in parole if p[0].isdigit())]) or _valore(testo)


def _righe(testo) -> list[str]:
    fuori = []
    for riga in str(testo or "").replace("\r", "").split("\n"):
        casella = _SPUNTA.match(riga)
        riga = (riga[casella.end():] if casella else _VOCE.sub("", riga)).strip()
        if casella and riga:   # «[ ] pane» e «[x] pane»: cambia proprio quello
            riga = f"{riga} | {'spuntato' if casella[1].strip() else 'non spuntato'}"
        if riga and not _FOGLIO.match(riga):
            fuori.append(riga)
        if len(fuori) > RIGHE:
            return []   # troppo lungo per dire «ho confrontato tutto»
    return fuori


def _titolo(testo) -> str:
    """La prima riga, se sotto ce n'e' una vuota o se finisce coi due punti: dice che cos'e' l'elenco, non e' una voce."""
    righe = str(testo or "").replace("\r", "").strip("\n \t").split("\n")
    return _VOCE.sub("", righe[0]).strip() if len(righe) > 2 and righe[0] and (not righe[1].strip() or righe[0].rstrip().endswith(":")) and not _FOGLIO.match(righe[0]) else ""


def _taglia(riga: str, sep: str) -> list[str]:
    return [c.strip() for c in (re.split(r"(?<!\d),|,(?!\d)", riga) if sep == "," else riga.split(sep))]   # «Pane, 1,50»: la virgola dei decimali non divide le colonne


def _celle(riga: str, sep: str, colonne: int) -> list[str]:
    """«Anna, Roma, niente noci, vegetariana» fra righe di tre: quello in piu' sta nell'ultima. Persa, «in tutto» era sbagliato (31/12/2026, controllo del codice)."""
    c = _taglia(riga, sep)
    return c if len(c) <= colonne else [*c[:colonne - 1], (sep if sep.startswith(" ") else f"{sep} ").join(c[colonne - 1:])]


def _e_totale(riga: str, sep: str, ultima: bool) -> bool:
    """La riga dei totali: quella che dice solo «Totale», o l'ultima che comincia cosi'. «Totale Energia» in mezzo agli altri e' un fornitore."""
    return bool(_TOTALE.match(riga)) and (ultima or bool(_TOTALE_E_BASTA.match(_taglia(riga, sep)[0])))


def _tabella(a: list[str], b: list[str]) -> tuple[str, int] | None:
    """(il segno che divide le colonne, quante sono): lo stesso in quasi tutte le righe di tutti e due. None = non sono elenchi a colonne."""
    for sep in _SEPARATORI:
        quante = [Counter(n for r in righe if (n := len(_taglia(r, sep))) > 1) for righe in (a, b)]
        if not all(quante):
            continue
        colonne = quante[0].most_common(1)[0][0]
        if colonne == quante[1].most_common(1)[0][0] and all(q[colonne] >= max(2, 0.6 * len(righe)) for q, righe in zip(quante, (a, b))):
            return sep, colonne
    return None


# La riga dei nomi delle colonne si riconosce da come si chiamano. «Rossi Anna; Pisa», uguale in tutti e due e senza numeri, era presa per quella: una persona spariva, e «in tutto» era uno in meno (31/12/2026, controllo del codice).
_TESTATE = frozenset((
    "nome nomi cognome nominativo nominativi cliente clienti socio soci allievo allievi alunno alunni iscritto iscritti partecipante partecipanti persona persone ospite ospiti invitato invitati paziente dipendente operaio volontario atleta giocatore bambino bambini figlio genitore referente responsabile autore "
    "chi cosa quando dove data date giorno ora ore orario orari mese anno settimana scadenza inizio fine arrivo partenza prezzo prezzi costo costi importo importi totale quota quote euro eur € saldo acconto caparra tariffa sconto iva quantita qta q.ta qt pezzi numero num n nr id codice cod articolo prodotto prodotti voce voci descrizione "
    "categoria tipo marca modello taglia colore misura peso stato note nota annotazioni telefono cellulare cell tel email mail e-mail indirizzo citta comune paese provincia cap fermata fermate pagato pagata turno ruolo mansione reparto classe corso livello attivita servizio servizi fornitore ditta azienda negozio posto camera stanza tavolo menu "
    "allergie intolleranze dieta presenza presente firma posizione squadra gara tempo punti punteggio voto materia argomento titolo compito fatto spuntato risposta conferma ingrediente dose percorso mezzo targa km auto animale razza eta nascita sesso gruppo sezione parte "
    "name names surname date day time price cost amount total quantity qty item product code phone address city notes status type category description "
    "datum preis menge betrag telefon adresse stadt bemerkung nom prenom prix quantite montant ville adresse fecha nombre apellido precio cantidad importe direccion ciudad").split())
_LEGA = frozenset("di del della dei delle da dal in a al e il la lo i le per con ultimo ultima prossimo prossima primo prima nuovo nuova medio media unitario unitaria of per the und".split())


def _e_testata(riga: list[str]) -> bool:
    """I nomi delle colonne: almeno meta' delle caselle sono parole da intestazione («Quota 2026», «Data di nascita»)."""
    piene = [c for c in riga if c]
    if any(re.search(r"\d", re.sub(r"\([^)]{0,30}\)|\b(?:19|20)\d\d\b", " ", c)) and not re.search(r"[^\W\d_]{3,}", re.sub(r"(?i)\b(?:euro?|eur|pezzi|kg|ore)\b", " ", c)) for c in piene):
        return False   # «Auto | 300», «Acconto | 500 euro»: un importo e' un dato, e quella e' una riga come le altre (1/1/2027)
    buone = 0
    for c in piene:
        parole = _liscio(re.sub(r"\([^)]{0,30}\)|\b(?:19|20)\d\d\b|[/.:]", " ", c)).split()
        buone += bool(parole) and any(p in _TESTATE for p in parole) and all(p in _TESTATE or p in _LEGA for p in parole)
    if buone:   # «Voce | 2025 | 2026»
        buone += sum(bool(re.fullmatch(r"(?:19|20)\d\d", c.strip())) for c in piene)
    return len(piene) > 1 and 2 * buone >= len(piene)


_DI_COLONNA = frozenset("voce voci nome nomi nominativo cognome mese anno prodotto prodotti articolo articoli descrizione categoria data giorno cliente clienti socio servizio servizi corso materia codice numero n name item product month category description".split())


def _un_dato_in_cima(x: list[str], y: list[str]) -> bool:
    """«Acconto | 2000» e sotto «Acconto | 1950»: sembrano anni, e sono soldi cambiati (il quarto ricontrollo, 1/1/2027: la riga spariva dal confronto). «Voce | 2025» e «Voce | 2026» no."""
    return bool(x and y) and _liscio(x[0]) == _liscio(y[0]) and _liscio(x[0]) not in _DI_COLONNA and any(a != b and re.fullmatch(r"(?:19|20)\d\d", (a if re.fullmatch(r"(?:19|20)\d\d", a.strip()) else b).strip()) and re.search(r"\d", a) and re.search(r"\d", b) for a, b in zip(x[1:], y[1:]))


def _di_fila(valori: list[str]) -> bool:
    return len(valori) > 1 and [v.strip(".)° ") for v in valori] == [str(i) for i in range(1, len(valori) + 1)]


def _chiave(a: list[list[str]], b: list[list[str]], colonne: int) -> tuple[int, ...] | None:
    """La colonna (o le due) che distingue una riga dall'altra, e che si ritrova in tutti e due."""
    buone = [c for c in range(colonne) if not (_di_fila([r[c] for r in a]) and _di_fila([r[c] for r in b]))]
    prove = [(c,) for c in buone] + [(c, d) for i, c in enumerate(buone) for d in buone[i + 1:i + 3]]
    migliore, quanto = None, IN_COMUNE
    for prova in prove[:24]:
        ka, kb = ([_firma(r, prova) for r in righe] for righe in (a, b))
        if any(len(set(k)) < 0.9 * len(k) or sum(not x.strip() for x in k) > 0.03 * len(k) for k in (ka, kb)):
            continue
        comuni = len(set(ka) & set(kb)) / min(len(ka), len(kb))
        if comuni > quanto + (0.05 if migliore else 0):
            migliore, quanto = prova, comuni
    return migliore


def _che_e(riga: list[str], chiave: tuple[int, ...]) -> str:
    """«A1» da solo non dice niente: «A1 (Vite)»."""
    if not any(re.search(r"\d", riga[c]) for c in chiave):
        return ""
    return next((f" ({x})" for c, x in enumerate(riga) if c not in chiave and re.search(r"[^\W\d_]{3}", x) and not re.search(r"\d", x)), "")


def _per_nome(righe: list[list[str]], chiave: tuple[int, ...]) -> dict[str, list[str]]:
    """{chi e': la sua riga}. Scritto due volte, la seconda conta come un'altra: «rossi anna (2)»."""
    fuori: dict[str, list[str]] = {}
    for r in righe:
        base = nome = _firma(r, chiave)
        n = 1
        while nome in fuori:
            n += 1
            nome = f"{base} ({n})"
        fuori[nome] = r
    return fuori


def _due_persone(a: str, b: str) -> bool:
    """«Rossi Mario» e «Rossi Maria»: cambia solo l'ultima vocale di un nome, sono due persone."""
    pa, pb = a.split(), b.split()
    return len(pa) == len(pb) and any(x != y and x[:-1] == y[:-1] and x[-1:] in "aeiou" and y[-1:] in "aeiou" for x, y in zip(pa, pb))


def _firma(riga: list[str], colonne: tuple[int, ...]) -> str:
    return " ".join(_nome(riga[c]) for c in colonne)


def _corta(testo: str) -> str:
    testo = " ".join(testo.split())
    return testo if len(testo) <= LUNGA else testo[:LUNGA - 1].rstrip() + "…"


def _elenco(titolo: str, voci: list[str]) -> str:
    if not voci:
        return f"- {titolo}: nessuna"
    return f"- {titolo} ({len(voci)}): " + "; ".join(_corta(v) for v in voci[:VOCI]) + (f"; … e altre {len(voci) - VOCI}" if len(voci) > VOCI else "")


def _numerati(testo) -> bool:
    """Un elenco coi numeri davanti: una classifica, dove il posto conta."""
    righe = [r for r in str(testo or "").splitlines() if r.strip()][:RIGHE]
    return len(righe) > 1 and sum(bool(re.match(r"\s{0,20}\d{1,4}\s?[.)°]\s", r)) for r in righe) >= 0.8 * len(righe)


def _spostate(prima: list[str], dopo: list[str], na: str, nb: str, come: dict[str, str]) -> list[str]:
    posti = {k: n for n, k in enumerate(dopo, 1)}
    mosse = [f"{come[k]} dal posto {i} al {posti[k]}" for i, k in enumerate(prima, 1) if posti.get(k, i) != i]
    return [_elenco(f"Hanno cambiato posto (prima in «{na}», poi in «{nb}»)", mosse)] if mosse and set(prima) == set(dopo) else []


def _altro_ordine(prima: list[str], dopo: list[str], nb: str, come: dict[str, str]) -> list[str]:
    """Le stesse, in un altro ordine: si dice, e com'e' quello nuovo."""
    if prima == dopo or sorted(prima) != sorted(dopo):
        return []
    return [f"- Sono le stesse ma in un altro ordine. In «{nb}»: " + "; ".join(_corta(come[k]) for k in dopo[:VOCI]) + ("; …" if len(dopo) > VOCI else "")]


def _solo_segni(a: list[str], b: list[str], na: str, nb: str) -> list[str]:
    """Le stesse parole con accenti, apostrofi, maiuscole o punteggiatura diversi: «che cosa mi hanno corretto?»."""
    di_la: dict[str, list[str]] = {}
    for r in b:
        di_la.setdefault(_liscio(r) or r, []).append(" ".join(r.split()))
    cambi = []
    for r in a:
        if (altre := di_la.get(_liscio(r) or r)) and (sua := " ".join(r.split())) != (x := altre.pop(altre.index(sua)) if sua in altre else altre.pop(0)):
            cambi.append(_che_parole(sua, x))
    return [_elenco(f"Stesse parole, ma cambiano accenti, apostrofi, maiuscole o punteggiatura (prima in «{na}», poi in «{nb}»)", cambi)] if cambi else []


def _a_colonne(a: list[str], b: list[str], na: str, nb: str, comuni_anche: bool, voci: dict, numerati: bool = False) -> list[str] | None:
    """Due elenchi con le stesse colonne: riga per riga, dal nome."""
    come = _tabella(a, b)
    if not come:
        return None
    sep, colonne = come
    totali = [{i for i, r in enumerate(righe) if _e_totale(r, sep, i == len(righe) - 1)} for righe in (a, b)]
    ra, rb = ([c for i, r in enumerate(righe) if i not in t and len(c := _celle(r, sep, colonne)) == colonne] for righe, t in zip((a, b), totali))
    qui, li = (bool(len(r) > 1 and _e_testata(r[0])) for r in (ra, rb))
    if (qui or li) and ra and rb and _un_dato_in_cima(ra[0], rb[0]):
        qui = li = False
    testa, altra = ra[0] if qui else None, rb[0] if li else None
    forse = "" if qui or li or not ra or not rb or [_liscio(x) for x in ra[0]] != [_liscio(x) for x in rb[0]] or any(re.search(r"\d", x) for x in ra[0]) or sep not in "|\t;," or ra[0][-1].endswith("spuntato") else ", ".join(ra[0])
    ra, rb = ra[qui:], rb[li:]
    if not ra or not rb or not (chiave := _chiave(ra, rb, colonne)):
        return None
    da, db = _per_nome(ra, chiave), _per_nome(rb, chiave)
    ferme = {c for c in range(colonne) if _di_fila([r[c] for r in ra]) and _di_fila([r[c] for r in rb])}
    solo_a, solo_b = [k for k in da if k not in db], [k for k in db if k not in da]
    come_si_chiama = {k: " ".join(r[c] for c in chiave) + _che_e(r, chiave) for d in (da, db) for k, r in d.items()}
    diverse, uguali, dove_cambia = [], [], {}
    for k, prima in da.items():
        if k not in db:
            continue
        cambi = [(c, prima[c], db[k][c]) for c in range(colonne) if c not in chiave and c not in ferme and _valore(prima[c]) != _valore(db[k][c])]
        if cambi and _che_e(prima, chiave) != _che_e(db[k], chiave):   # «12:30 (Zumba): in «A» Boxe, in «B» Zumba»
            come_si_chiama[k] = " ".join(prima[c] for c in chiave)
        if cambi:
            dove_cambia[come_si_chiama[k]] = {c for c, _x, _y in cambi}
            diverse.append(f"{come_si_chiama[k]}: " + ", ".join((f"{(testa or altra)[c]} " if (testa or altra) and (testa or altra)[c] else "") + f"in «{na}» {x or 'vuoto'}, in «{nb}» {y or 'vuoto'}" for c, x, y in cambi))
        else:
            uguali.append(come_si_chiama[k])
    simili = []
    for k in list(solo_a):   # «Bianci Ugo» e «Bianchi Ugo»: forse e' lui, scritto male
        vicina = difflib.get_close_matches(k, solo_b, 1, 0.86) if len(solo_a) * len(solo_b) <= 20_000 and len(k) <= 120 else []
        if vicina and not re.search(r"\d", k + vicina[0]) and not _due_persone(k, vicina[0]):
            simili.append(f"«{come_si_chiama[k]}» in «{na}» e «{come_si_chiama[vicina[0]]}» in «{nb}»")
            solo_a.remove(k)
            solo_b.remove(vicina[0])

    def intera(r: list[str]) -> str:
        return (sep if sep.startswith(" ") else ", ").join(x for c, x in enumerate(r) if x and c not in ferme)

    voci.update({"solo di la'": [come_si_chiama[k] for k in solo_b], "solo di qua": [come_si_chiama[k] for k in solo_a], "cambiate": list(dove_cambia), "colonne": dove_cambia})
    fuori = [_elenco(f"Solo in «{nb}»", [intera(db[k]) for k in solo_b]), _elenco(f"Solo in «{na}»", [intera(da[k]) for k in solo_a]),
             _elenco("In tutti e due, ma con qualcosa di diverso", diverse)]
    if simili:
        fuori.append(_elenco("Forse la stessa, scritta in due modi (dillo, non dare per certo)", simili))
    fuori.append(f"- Uguali in tutti e due: {len(uguali)}" + (": " + "; ".join(uguali[:VOCI]) if comuni_anche and uguali else ""))
    if ferme or numerati:
        fuori += _spostate(list(da), list(db), na, nb, come_si_chiama)
    elif not solo_a and not solo_b and not diverse:
        fuori += _altro_ordine(list(da), list(db), nb, come_si_chiama)
    if testa and altra and [_liscio(x) for x in testa] != [_liscio(x) for x in altra]:
        fuori.append(f"- I nomi delle colonne: in «{na}» {', '.join(testa)}; in «{nb}» {', '.join(altra)}")
    altre = [[r for i, r in enumerate(righe) if i in t or len(_celle(r, sep, colonne)) != colonne] for righe, t in zip((a, b), totali)]
    if not any(i in t and not _TOTALE_E_BASTA.match(_taglia(r, sep)[0]) or i not in t and i > 0 and len(_celle(r, sep, colonne)) != colonne for righe, t in zip((a, b), totali) for i, r in enumerate(righe)):   # se una riga non si e' capita, il conto lo farebbe sbagliato
        fuori.append(f"- In tutto: {len(rb)} in «{nb}», {len(ra)} in «{na}»" + (" (senza contare le intestazioni)" if testa or altra or len(ra) < len(a) or len(rb) < len(b) else f" (contando anche la prima riga, «{_corta(forse)}»)" if forse else ""))
    lisce = [{_liscio(r) for r in x} for x in altre]
    for nome, righe, di_la in ((na, altre[0], lisce[1]), (nb, altre[1], lisce[0])):
        if diverse_fuori := [r for r in righe if _liscio(r) not in di_la]:
            fuori.append(_elenco(f"Altre righe scritte solo in «{nome}»", diverse_fuori))
    return fuori


def _che_parole(prima: str, dopo: str) -> str:
    """Di due frasi quasi uguali, solo il pezzo che cambia, con due parole intorno."""
    p, d = prima.split(), dopo.split()
    if len(p) + len(d) > 2 * PAROLE:
        return f"«{_corta(prima)}» → «{_corta(dopo)}»"
    pezzi = [x for x in difflib.SequenceMatcher(None, p, d, autojunk=False).get_opcodes() if x[0] != "equal"]
    if not pezzi or len(pezzi) > 4:
        return f"«{_corta(prima)}» → «{_corta(dopo)}»"
    return ", ".join(f"«{_corta(' '.join(p[max(0, a - 3):b + 2]))}» → «{_corta(' '.join(d[max(0, c - 3):e + 2]))}»" for _, a, b, c, e in pezzi)


def _a_frasi(a: list[str], b: list[str], na: str, nb: str, comuni_anche: bool, voci: dict, numerati: bool = False) -> list[str] | None:
    """Due testi, o due elenchi di una parola per riga: frase per frase."""
    fa, fb = ([f.strip() for r in righe for f in (_FRASE.split(r) if len(r) > 50 else [r]) if f.strip()] for righe in (a, b))
    if not fa or not fb:
        return None
    la, lb = [_liscio(f) or f for f in fa], [_liscio(f) or f for f in fb]
    ca, cb = Counter(la), Counter(lb)
    comuni = sum((ca & cb).values())
    resto_a, resto_b = ([f for f, k in zip(frasi, lisce) if not (via := conta[k]) or conta.subtract([k]) or via < 0] for frasi, lisce, conta in ((fa, la, Counter(ca & cb)), (fb, lb, Counter(ca & cb))))
    cambiate, quante = [], {g: Counter(g.split()) if len(g) <= 12 * PAROLE else Counter() for g in resto_b}
    if len(resto_a) * len(resto_b) <= 10_000:
        for f in list(resto_a):
            if not 4 <= len(f.split()) <= PAROLE:
                continue   # «Bianchi Ugo» e «Bianchi Anna» sono due persone
            quale, quanto, sue = None, 0.55, Counter(f.split())
            simili = sorted(((2 * sum((sue & c).values()) / (sue.total() + c.total()), i) for i, g in enumerate(resto_b) if (c := quante[g]) and abs(c.total() - sue.total()) < 0.6 * (c.total() + sue.total())), reverse=True)[:3]
            for almeno, i in simili:   # le tre che hanno piu' parole in comune: con tutte, novanta frasi lunghe tenevano fermo il server per mezzo minuto
                if almeno > quanto and (r := difflib.SequenceMatcher(None, f.split(), resto_b[i].split(), autojunk=False).ratio()) > quanto:
                    quale, quanto = resto_b[i], r
            if quale is not None:
                cambiate.append(_che_parole(f, quale))
                resto_a.remove(f)
                resto_b.remove(quale)
    if comuni + len(cambiate) < IN_COMUNE * min(len(fa), len(fb)):
        return None
    if max(len(f.split()) for f in fa + fb) <= 4:
        voci.update({"solo di la'": resto_b, "solo di qua": resto_a})
    fuori = [_elenco(f"Solo in «{nb}»", [f"«{f}»" for f in resto_b]), _elenco(f"Solo in «{na}»", [f"«{f}»" for f in resto_a])]
    if cambiate or max(map(len, fa)) > 60:
        fuori.append(_elenco(f"In tutti e due, ma cambiate (prima com'e' in «{na}», poi in «{nb}»)", cambiate))
    fuori.append(f"- Uguali in tutti e due: {comuni}" + (": " + "; ".join(_corta(f) for f, k in zip(fa, la) if cb[k])[:3000] if comuni_anche and comuni else ""))
    if numerati and len(set(la)) == len(la):
        fuori += _spostate(la, lb, na, nb, dict(zip(la, fa)))
    elif not cambiate and not resto_a and not resto_b and len(set(la)) == len(la):
        fuori += _altro_ordine(la, lb, nb, dict(zip(lb, fb)))
    return fuori + _solo_segni(fa, fb, na, nb)


def confronto(prima: str, dopo: str, nome_prima: str, nome_dopo: str, comuni_anche: bool = False, voci: dict | None = None) -> str:
    """Le differenze, scritte. In «voci» i nomi, per controllare poi che nella risposta ci siano tutti. "" = non sono due versioni della stessa cosa, o sono troppo lunghi per dire di averli guardati tutti."""
    a, b, voci = _righe(prima), _righe(dopo), {} if voci is None else voci
    if not a or not b:
        return ""
    if [_liscio(x) for x in a] == [_liscio(x) for x in b]:
        if segni := _solo_segni(a, b, nome_prima, nome_dopo):
            return f"- Le stesse {len(a)} righe, nello stesso ordine: le parole non cambiano.\n" + segni[0]
        return f"- Sono uguali: le stesse {len(a)} righe, nello stesso ordine."
    ta, tb = _titolo(prima), _titolo(dopo)
    if ta and tb and a[0] == ta and b[0] == tb:
        a, b = a[1:], b[1:]
    else:
        ta = tb = ""
    numerati = _numerati(prima) and _numerati(dopo)
    fuori = _a_colonne(a, b, nome_prima, nome_dopo, comuni_anche, voci, numerati) or _a_frasi(a, b, nome_prima, nome_dopo, comuni_anche, voci, numerati)
    if fuori and _liscio(ta) != _liscio(tb):
        fuori.append(f"- Il titolo in «{nome_prima}» e' «{_corta(ta)}», in «{nome_dopo}» e' «{_corta(tb)}»")
    return "\n".join(fuori) if fuori else ""


def _nome_del_file(dove: str) -> str:
    return re.split(r"[\\/]", dove.rstrip("\\/"))[-1]


def _nominato(dove: str, chiesto: str) -> int:
    """Dove, nella richiesta, si parla di quel file. -1 = non lo nomina."""
    return _liscio(chiesto).find(_liscio(re.sub(r"\.[A-Za-z0-9]{1,5}$", "", _nome_del_file(dove))))


def quali(chiesto, letti: dict[str, str]) -> tuple[str, str] | None:
    """I due documenti da mettere a confronto: i due che ha nominato, o gli unici due che ha letto."""
    pieni = [d for d, t in letti.items() if str(t or "").strip()]
    detti = sorted((p, d) for d in pieni if (p := _nominato(d, str(chiesto or ""))) >= 0)
    if len(detti) == 2 and detti[0][0] != detti[1][0]:
        return detti[0][1], detti[1][1]
    return (pieni[0], pieni[1]) if len(pieni) == 2 else None


def nota(stato: dict, chiesto, letti: dict[str, str], a_meta=()) -> str:
    """Sotto ai documenti appena letti: che cosa cambia fra i due. Una volta sola per coppia."""
    if not vuole(chiesto):
        return ""
    miei = stato.setdefault("da_confrontare", {})
    miei.update({str(d): str(t or "") for d, t in letti.items() if d and d not in set(a_meta)})
    if not (due := quali(chiesto, miei)) or due in stato.setdefault("confrontati", []):
        return ""
    prima, dopo = due
    na, nb = _nome_del_file(prima), _nome_del_file(dopo)
    if na.lower() == nb.lower():
        na, nb = prima, dopo   # lo stesso nome in due cartelle
    voci: dict = {}
    testo = confronto(miei[prima], miei[dopo], na, nb, bool(_IN_COMUNE.search(str(chiesto))), voci)
    if not testo:
        return ""
    stato["confrontati"].append(due)
    stato["voci_diverse"] = voci
    return (f"\n\nCONFRONTO GIA' FATTO da Jack fra «{na}» e «{nb}», riga per riga, esatto: rispondi con questo, senza rifarlo a memoria e senza saltare nessuno. "
            f"Quale dei due e' il piu' nuovo lo dice la richiesta (o il nome): da li' si capisce chi si e' aggiunto e chi non c'e' piu'.\n{testo}")


def saltate(stato: dict, risposta) -> str:
    """Ne ha detti due e ce n'erano tre: quali ha lasciato fuori. Di un gruppo che non nomina proprio non si dice niente: forse non gliel'hanno chiesto."""
    detta = f" {_liscio(str(risposta or ''))} "
    fuori, gruppi = [], dict(stato.get("voci_diverse") or {})
    dove_cambia = gruppi.pop("colonne", {})
    for voci in gruppi.values():
        if not 2 <= len(voci) <= 30:
            continue
        mancano = [v for v in voci if not all(f" {p} " in re.sub(r"[^\w]+", " ", detta) for p in re.findall(r"\w+", _liscio(v.split(" (")[0])))]
        if dove_cambia and mancano and all(v in dove_cambia for v in voci):   # «chi ha cambiato fermata?»: chi ha cambiato solo il telefono non manca
            dette = set().union(*(dove_cambia[v] for v in voci if v not in mancano))
            mancano = [v for v in mancano if dove_cambia[v] & dette]
        if mancano and len(mancano) < len(voci):
            fuori += mancano
    return "Nel confronto gia' fatto ci sono anche questi, e nella risposta non li hai detti: " + "; ".join(_corta(v) for v in fuori) + ". Rifai la risposta con tutti, ognuno al suo posto." if fuori else ""
