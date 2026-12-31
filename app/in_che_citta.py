"""«Che film danno stasera su ucicinemas.it?»: in quale citta' lo sa solo lui (30/12/2026).

Con un'AI vera due errori opposti. La domanda giusta («quale cinema UCI vuoi che guardi?», coi film gia' elencati) tornava indietro tre volte, e l'AI spinta ad andare avanti ha scelto Milano da sola.
- manca():  la risposta che chiede la citta', quando nessuno l'ha mai detta, va bene cosi'. Prima pero' gli si da' quello che si vede anche senza saperla; e se Jack la sa gia' non la chiede.
- scelta(): una citta' che l'utente non ha mai nominato Jack non la scrive, non la apre e non la cerca. Se le sedi sono poche le legge tutte l'app, e se ne ha detta una si apre quella.
- chiedila(): l'AI da' i film e poi dice «per gli orari guarda sul sito, o scegli un cinema»: la domanda la fa l'app, e gli orari li guarda Jack.
- con_la_sede(): «costa 39 €», e quello e' il prezzo di Lecce: la risposta dice di quale sede e', con quelle delle altre; e se lui ha detto Taranto, il dato e' quello di Taranto.
Nel dubbio (un posto l'ha gia' detto, la cosa sta in un posto solo) valgono i controlli di sempre. Solo regole, sul server."""
from __future__ import annotations

import re

from . import al_posto_suo, cerca_bene, cielo, estranei, fino_ai_risultati, lo_fa_jack, mai_cercato, tappe, testo_interno

_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio
_CAPOLUOGHI = frozenset(p for citta in cerca_bene._REGIONI.values() for c in citta for p in c.split("-") if len(p) > 3 and p not in ("emilia", "calabria", "valentia", "piceno", "carrara", "urbino", "cesena"))
_TUTTI = (cielo._POSTI | _CAPOLUOGHI | {"aquila", "milan", "rome", "florence", "venice", "naples", "turin", "london", "paris", "berlin", "madrid", "barcelona", "lisbon", "munich", "vienna", "bracciano"}) - {"bracciano"}
# Sono anche parole qualunque: «le marche», «fermo», «un prato», «la massa».
_ANCHE_ALTRO = frozenset("marche fermo prato massa lodi potenza imperia como enna asti alba nizza malta capri salento creta reggio spezia vibo ascoli monaco sofia latina".split())
# «Films in Milan»: nel sito c'e' scritto Milano. «Il Milan» invece e' la squadra.
_DETTE_FUORI = {"milan": "milano", "mailand": "milano", "rome": "roma", "florence": "firenze", "florenz": "firenze", "florencia": "firenze", "venice": "venezia", "venedig": "venezia", "venise": "venezia", "venecia": "venezia", "naples": "napoli", "neapel": "napoli", "napoles": "napoli",
                "turin": "torino", "genoa": "genova", "padua": "padova", "bolonia": "bologna", "bologne": "bologna"}
_LA_SQUADRA = re.compile(r"\b(?:il|del|al|dal|col|sul|nel|ac|a\.c\.|contro|forza)\W{1,3}$", _I)
_PAROLA = re.compile(r"[^\W\d_]{3,30}")

_FILM = re.compile(r"\b(?:film\w{0,3}|cinema\w{0,3}|multisala|multiplex|proiezion[ei]|movies?|showtimes?|pelicul\w{1,3}|cine|kinos?|filme[ns]?)\b", _I)
_ALTRI_POSTI = (r"farmaci[ae]|guardia medica|pronto soccorso|ristorant[ei]|pizzeri[ae]|trattori[ae]|osteri[ae]|sushi|supermercat[oi]|negozi\w?|filial[ei]|sed[ei]|punt[oi] vendita|uffici\w?|sportell[oi]|bancomat|benzina(?:io|i)?|distributor[ei]|parchegg\w{1,2}|palestr[ae]|piscin[ae]|"
                r"appartament[oi]|monolocal[ei]|bilocal[ei]|affitt\w{1,3}|coinquilin[oi]|teatr[oi]|centr[oi] commercial[ei]|ospedal[ei]|bibliotec\w{1,2}|canil[ei]|gattil[ei]|pharmac(?:y|ies)|restaurants?|stores?|shops?|branch(?:es)?")
_CAMBIA = re.compile(rf"\b(?:{_ALTRI_POSTI}|{mai_cercato.SERVIZI})(?!\w)", _I)

# «Di che città parli?», «Quale città o sede preferisci?», «Qual è il cinema più vicino a te?»: come lo chiedono 16 risposte vere.
_POSTO = (r"(?:citta|paese|comune|provincia|regione|zona|quartiere|localita|cinema|sala|sede|filiale|negozio|punto vendita|ristorante|ufficio|sportello|farmacia|palestra|teatro|multisala|uci|city|town|area|location|branch|store|shop|theat(?:er|re)|venue|"
          r"ciudad|cine|tienda|sucursal|barrio|ville|quartier|magasin|agence|stadt|kino|filiale|cidade|loja|bairro)")
_QUALE = (r"(?:(?:in|di|da|a|per|su|nel|from|de|en|dans|à|aus|em)\s)?(?:che|qual[ei]?|which|what|que|cual(?:es)?|quel(?:le)?s?|welche[rsnm]?|qual)(?:\s(?:e|sono|is|are|es|est|ist))?(?:\s(?:il|la|the|el|le|die|das|o|a))?"
          r"(?:\s(?:tu[oa]|vostr[oa]|your|tu|votre|ta|ton|deine|sua))?")
_CHIEDE = re.compile(rf"\b{_QUALE}\s{_POSTO}\b[^.!?\n]{{0,200}}\?|"
                     r"\b(?:da\s)?dove\s(?:ti trovi|sei|abiti|vivi|stai|vi trovate|state|ti trovi adesso)\b[^.!?\n]{0,120}\?|\bwhere\s(?:are you|do you live|you are)\b[^.!?\n]{0,120}\?|\bdonde\s(?:estas|vives)\b[^.!?\n]{0,120}\?|"
                     r"\bou\s(?:es-tu|etes-vous|habites-tu|habitez-vous)\b[^.!?\n]{0,120}\?|\bwo\s(?:bist|wohnst)\sdu\b[^.!?\n]{0,120}\?|\bonde\s(?:voce esta|mora)\b[^.!?\n]{0,120}\?|"
                     rf"\b(?:dimmi|scrivimi|fammi sapere|indicami|mi (?:serve|servirebbe|manca|basta)(?: sapere)?|(?:serve|servirebbe|devo|ho bisogno di|occorre|bisogna|basta) sapere|tell me|let me know|dime|dis-moi|sag mir)\s"
                     rf"(?:solo\s|in\s|prima\s)?(?:{_QUALE}|(?:la|il)(?:\s(?:tua|tuo))?|your|tu|ta|deine)\s{_POSTO}\b", _I)
_NE_OFFRE = re.compile(rf"\b(?:un ?'? ?altr[oa]|altr[ie]|anche|another|other|otr[oa]s?)\s(?:\w{{1,12}}\s)?{_POSTO}\b", _I)   # «Vuoi che guardi un altro cinema di Bologna?»: ha gia' risposto, e ne offre un altro
# «Uno qualsiasi», «scegli tu»: allora si' che sceglie Jack.
_FAI_TU = re.compile(r"\b(?:scegli(?:ne)? (?:tu|un[oa]?)|(?:un[oa]?|una citta|un cinema|dove) (?:qualsiasi|qualunque|a caso|vuoi|ti pare|capita)|qualsiasi (?:citta|cinema|posto|va bene)|fai tu|decidi tu|come vuoi|non importa (?:dove|quale)|(?:e|va) (?:uguale|bene (?:tutto|qualsiasi|ovunque))|ovunque|dappertutto|"
                     r"in tutt[ae] (?:italia|le (?:citta|sedi)|i cinema)|tutt[ie] (?:le (?:citta|sedi)|i (?:cinema|negozi))|in italia|anywhere|any (?:city|cinema|one)|you (?:choose|pick)|elige tu|choisis)\b", _I)
_CAP_O_VIA = re.compile(r"\b\d{5}\b|\b(?:via|piazza|viale|corso|largo|vicolo|contrada|borgo)\s(?-i:[A-ZÀ-Þ])\w")
# «All'UCI Meridiana», «al cinema Aurora», «il Decathlon di Surbo»: il posto e' quello.
_UN_LOCALE = re.compile(r"\b(?-i:(?:[Cc]inema|[Mm]ultisala|[Tt]eatro|[Rr]istorante|[Pp]izzeria|[Cc]entro [Cc]ommerciale|[Oo]spedale|[Bb]iblioteca|[Pp]alestra|[Ff]armacia|[Nn]egozio)\s(?:[A-ZÀ-Þ][\w'’-]+))|"
                        r"\b(?-i:(?:[Aa]ll['’]|[Aa]l\s|[Aa]lla\s|[Aa]llo\s|[Dd]el\s|[Dd]ell['’]|[Nn]ell['’]|[Aa]t the\s|[Aa]t\s)[A-ZÀ-Þ][\w-]+\s[A-ZÀ-Þ][\w'’-]+)|(?-i:\b[A-ZÀ-Þ][\w-]{2,}\s(?:di|a|ad|in)\s[A-ZÀ-Þ][\w'’-]{2,})")
_DI_ALTRI = re.compile(r"\b(?:madr[ei]|mamma|padr[ei]|papa|figli[oa]?|sorell[ae]|fratell[oi]|nonn[oaie]|amic[oaihe]{1,2}|mogli[ei]|marit[oi]|collegh?[aei]|zi[oaie]|cugin[oaie]|fidanzat[oaie]|compagn[oaie]|ex|suocer[oaie]|cognat[oaie]|cane|gatto|vacanz\w|mare|montagna|affitta\w{0,3}|vend\w{1,4})\b", _I)
_ABITA = re.compile(r"\b(?:abit\w{1,4}|viv\w{1,4}|risied\w{1,3}|resident\w|sta|casa|citt[aà])\b[^.\n;,]{0,24}?(?:\b(?:a|ad|in|di)|:)\s(?P<dove>(?-i:[A-ZÀ-Þ])[\w'’-]{2,24}(?:\s(?:(?:di|del|della|sul)\s)?(?-i:[A-ZÀ-Þ])[\w'’-]{2,24}){0,2})", _I)


def _posti(testo, qualunque: bool = False) -> set[str]:
    """I posti nominati: «Milano», «reggio emilia». Le parole che vogliono dire anche altro («fermo», «prato») solo con la maiuscola, o se qualunque=True."""
    fuori, testo = set(), str(testo or "")[:20_000]
    for m in _PAROLA.finditer(testo):
        if (liscia := _liscio(p := m[0])) in _DETTE_FUORI or liscia in _TUTTI and (qualunque or liscia not in _ANCHE_ALTRO or p[0].isupper()):
            if liscia not in ("milan", "genoa") or not _LA_SQUADRA.search(testo[max(0, m.start() - 12):m.start()]):
                fuori.add(_DETTE_FUORI.get(liscia, liscia))
    if {"reggio", "calabria"} <= fuori and not re.search(r"(?<!reggio )(?<!reggio di )\bcalabria\b", " ".join(testo.lower().split())):   # «Reggio Calabria» e' una citta' sola
        fuori.discard("calabria")
    return fuori


_CITTA_E_ZONA = re.compile(rf"\b({'|'.join(sorted((re.escape(c) for c in _TUTTI if len(c) > 3), key=len, reverse=True))})(est|ovest|nord|sud|centro)\b", _I)
_ATTACCATE = re.compile(r"(?<=[a-zà-ÿ]{3})(?=[A-ZÀ-Þ][a-zà-ÿ]{2})")


def _staccate(testo) -> str:
    """«Al RomaEst», «al romaest»: «Roma Est»."""
    return _CITTA_E_ZONA.sub(r"\1 \2", _ATTACCATE.sub(" ", str(testo or "")[:6000]))


def _sue(stato: dict) -> list[str]:
    """Quello che ha detto lui in questa chat, l'ultimo messaggio per primo. A «il primo» o «ok» conta anche la frase di Jack a cui risponde."""
    prima = [(chi, str(t or "")) for chi, t in stato.get("detti_prima") or ()]
    adesso = str(stato.get("richiesta_intera") or stato.get("chiesto") or stato.get("user_message") or "")
    sue = [adesso, *[t for chi, t in reversed(prima) if chi == "user" and not testo_interno.e_una_nota(t)]]
    if tappe.attive(stato):   # «1. la palestra di Lecce… 2. quella di Taranto…»: in ognuna la sua, e poi quella detta per tutte
        sue[:1] = [tappe.adesso(stato), f"{stato['tappe']['chiesto']}\n{stato['tappe'].get('ripreso') or ''}"]
    if len(adesso.split()) <= 4 and not _posti(adesso) and (sua := next((t for chi, t in reversed(prima) if chi == "assistant"), "")):
        sue.append(sua if adesso.strip() else "")
    return [_staccate(t) for t in sue[:40]]


def _detto(stato: dict, sedi=(), lei: str = "") -> bool:
    """Il posto l'ha gia' detto, o ha detto che va bene uno qualunque. sedi: quelle della pagina davanti, e lei e' quella che l'AI sta aprendo; «la Palestra Faro» e' il nome di tutte, e «che tempo fa a Lecce?» parlava d'altro."""
    chiesto = str(lo_fa_jack.le_sue_parole(stato) or "")[:3000]
    if _FAI_TU.search(_liscio(chiesto)) or _CAP_O_VIA.search(chiesto) or stato.get("con_foto") or stato.get("con_allegati"):
        return True
    if sedi:
        dette = _dette_da_lui(stato, sedi, False)
        return lei in dette or not lei and bool(dette) or not dette and any(_posti(t) for t in _sue(stato)) or bool(_QUELLA_LI.search(_liscio(chiesto)))
    return any(_posti(t) for t in _sue(stato)) or bool(cerca_bene.capisci(chiesto).dove or _UN_LOCALE.search(chiesto))


def _voci_davanti(stato: dict) -> dict[int, tuple]:
    chi = stato.get("elenco_davanti") or ("", "", "")
    return ((stato.get("elenchi_pc") or {}).get(chi) or {}) if chi[0] == "browser" else {}


def _elenco_di_posti(stato: dict) -> dict[int, set[str]]:
    """Le voci della pagina che nominano un posto, quando sono un elenco di sedi: almeno quattro di tre posti diversi, o anche solo due della stessa catena (_sedi). {} = non lo e'."""
    voci = {n: p for n, v in _voci_davanti(stato).items() if len(v) > 1 and len(str(v[1])) <= 160 and (p := _posti(v[1]))}
    return voci if len(voci) >= 4 and len(set().union(*voci.values())) >= 3 else {n: _posti(v) or {_liscio(v)} for n, v in _sedi(stato).items()}


# «Palestra Faro Lecce» e «Palestra Faro Bari», e la citta' mai detta: con meno di quattro sedi ne apriva una a caso, e rispondeva «39 €» (30/12/2026).
POCHE = 6   # le sedi che l'app legge tutte da sola: di piu', si chiede quale
_LA_VIA = re.compile(r"\b(?:via|viale|v\.le|piazza|p\.zza|piazzale|corso|c\.so|largo|vicolo|strada|contrada|str\.)\s.*$", _I)
_PARLA_DI_SEDI = re.compile(r"\b(?:(?:le|nostre|tutte le) sedi|(?:i|nostri|tutti i) (?:negozi|punti vendita|centri|cinema|ristoranti)|punti vendita|dove siamo|dove trovarci|(?:scegli|seleziona|trova|cerca|cambia) (?:(?:la|il|una|un|tua|tuo|altra|altro|vicin[ao]) ){0,3}(?:sede|negozio|punto vendita|citta|palestra|filiale|cinema|ristorante|centro|agenzia|farmacia)|"
                            r"our (?:locations|stores|branches|shops)|(?:choose|select|find) (?:a |your |the )?(?:location|store|branch|city|shop)|nuestras (?:sedes|tiendas)|nos (?:agences|magasins|clubs)|unsere (?:standorte|filialen)|nossas lojas)\b", _I)
_NON_DICONO_QUALE = frozenset("centro nord sud est ovest via piazza sede sedi negozio negozi italia nuova nuovo citta centre center city store shop club del della dei delle dal con per the and tutte tutti vai home".split())
_UNA_SEDE = r"(?:sed[ei]|citta|palestr[ae]|negozi\w?|cinema|post[oi]|filial[ei]|centr[oi]|punt[oi] vendita|ristorant[ei]|farmaci[ae]|agenzi[ae]|locations?|stores?|branch(?:es)?|shops?|cit(?:y|ies))"
_PIU_D_UNA = re.compile(rf"\b(?:(?:altr[eaio]|ogni|quale|quali|tutt[ei] (?:le|i|gli)|(?:all|every|each|other)(?: the)?) {_UNA_SEDE}|tutte e (?:due|tre|quattro)|confront\w{{1,6}}|paragon\w{{1,4}}|rispetto a\w{{0,3}}|differenz[ae]|ovunque|dappertutto|ognun[oa]|ciascun[oa]|dove (?:costa|conviene|spendo)|"
                        r"(?:la|il) piu (?:economic|vicin|car)\w{1,3}|compared?|cheapest|nearest)\b", _I)
# «Clicca sulla seconda», «la palestra a Surbo»: quale, l'ha detto.
_QUELLA_LI = re.compile(r"\b(?:(?:il|la|sul|sulla|al|alla|nel|nella|quell[oa]) (?:prim|second|terz|quart|quint|ultim)[oa]|(?:il |la )?numero \d{1,2}|the (?:first|second|third|last)(?: one)?)\b", _I)


def _le_parole(testo) -> set[str]:
    return {_DETTE_FUORI.get(p, p) for p in map(_liscio, _PAROLA.findall(str(testo or "")[:20_000]))}


def _le_sue(parole: dict, chi) -> set[str]:
    """Le parole che dicono quale: di «Palestra Faro Lecce», «lecce». Quelle di tutte le altre voci no."""
    return parole[chi] - set.intersection(*parole.values()) - _NON_DICONO_QUALE


def _sedi(stato: dict) -> dict[int, str]:
    """Le sedi della stessa catena fra le voci della pagina davanti, anche due sole: hanno una parola uguale e cambiano nel posto, o sono i posti e basta. {numero: nome}, {} = non c'e' un elenco cosi'."""
    voci = {n: " ".join(str(v[1]).split()) for n, v in _voci_davanti(stato).items() if len(v) > 1 and v[0] in ("link", "pulsante", "scheda", "voce di menu", "voce di elenco") and 2 < len(str(v[1])) <= 90}
    parole = {n: p for n, v in voci.items() if 0 < len(p := _le_parole(_LA_VIA.sub(" ", v))) <= 7}
    gruppi: dict[str, dict[int, set[str]]] = {}
    for n, p in parole.items():
        if posti := _posti(_LA_VIA.sub(" ", voci[n])):
            for k in p - posti - _TUTTI - _NON_DICONO_QUALE or {""}:
                gruppi.setdefault(k, {})[n] = posti
    catena = max((g for _k, g in sorted(gruppi.items()) if len(g) >= 2 and len(set().union(*g.values())) >= 2), key=len, default={})
    if not catena:   # «Palestra Faro Nardò», «Palestra Faro Surbo»: i paesi non si conoscono tutti, ma e' la pagina a dire «scegli la tua sede»
        if not _PARLA_DI_SEDI.search(_liscio(f"{(stato.get('titoli_pc') or [''])[-1]} {str((stato.get('letti_pc') or [''])[-1])[:6000]}")):
            return {}
        casa, prime = _liscio(" ".join(map(str, (stato.get("browser_dove") or {}).values()))), {n: _liscio(voci[n].split()[0]) for n in parole}
        quanti = {k: {n for n in parole if prime[n] == k and voci[n].split()[-1][:1].isupper()} for k in {k for k in prime.values() if len(k) > 3 and (k in casa or _CAMBIA.search(k))}}
        catena = dict.fromkeys(max((g for _k, g in sorted(quanti.items()) if len({voci[n] for n in g}) >= 2), key=len, default=()))
    if not catena:
        return {}
    di_tutte = set.intersection(*[parole[n] for n in catena])
    catena = [n for n in catena if not di_tutte or parole[n] - di_tutte - _NON_DICONO_QUALE]   # «Palestra Faro», e basta: e' la pagina iniziale
    vicine = lambda n: any(abs(n - m) <= 3 for m in catena if m != n)  # noqa: E731
    fra = lambda n: any(n - 3 <= m < n for m in catena) and any(n < m <= n + 3 for m in catena)  # noqa: E731
    fuori = {n: voci[n] for n, p in parole.items() if n in catena or (fra(n) and len(p) <= 4 if not di_tutte else di_tutte < p and p - di_tutte - _NON_DICONO_QUALE and vicine(n) and voci[n].split()[-1][:1].isupper())}
    return fuori if len(set(fuori.values())) >= 2 else {}


def _dette_da_lui(stato: dict, sedi: list[str], certo: bool = True) -> list[str]:
    """Le sedi che ha nominato lui: hanno una parola sua («Taranto»), e non e' una parola di tutte. [] = nessuna. certo: per aprirne un'altra al posto di quella dell'AI deve averlo detto adesso, e come si dice un posto; «un film sul mare» non e' il «Verdolini Mare»."""
    if len(sedi) < 2:
        return []
    parole, di_jack = {v: _le_parole(v) for v in sedi}, next((_staccate(t) for chi, t in reversed(stato.get("detti_prima") or ()) if chi == "assistant"), None)
    from . import nella_sua_citta   # solo qui: si appoggia a questo
    casa = str((stato.get("dove_pc") or {}).get(stato.get("elenco_davanti")) or "").lower()
    for i, t in enumerate(_sue(stato)):
        if certo and i > tappe.attive(stato) and t != di_jack and not estranei._un_seguito(_sue(stato)[0]):   # «che tempo fa a Lecce?», e adesso tutt'altro
            return []
        t = re.sub(r"(?i)\bnon\s(?:a|ad|in|di|quell[aoe] di|per)\s[^\W\d_]{3,30}", " ", t)
        dette, posti, maiuscole = _le_parole(t), _posti(t, True), {_liscio(p) for p in _PAROLA.findall(t) if p[0].isupper()}
        dopo = {_liscio(p) for p in re.findall(r"(?i)\b(?:a|ad|at|in|sede (?:di|a)|negozio (?:di|a)|quell[aoe] (?:di|a))\s([^\W\d_]{3,30})", t)}
        punti = {}
        for v in sedi:
            sue, comuni = _le_sue(parole, v), parole[v] - _le_sue(parole, v)
            if t == di_jack:   # «ok», «il primo»: conta la frase di Jack, e li' il nome ci dev'essere tutto
                punti[v] = len(sue) if sue and sue <= dette else 0
            else:
                punti[v] = len((sue | comuni & _NON_DICONO_QUALE) & dette) if sue & (dette & (posti | maiuscole | dopo) if certo else dette) else 0
        if any(punti.values()):
            return [v for v, quante in punti.items() if quante == max(punti.values())]
        if t != di_jack and (tutte := nella_sua_citta._per_nome(sedi, t, re.sub(r"^https?://", "", casa).split("/")[0], posti)):   # «romaest»
            return tutte
    return []


def _dipende(stato: dict) -> str:
    """"film", "sedi" (una farmacia, un negozio) o "elenco" (e' il sito a chiedere quale sede). "" = il posto non c'entra."""
    f = _liscio(str(lo_fa_jack.le_sue_parole(stato) or "")[:3000])
    return "film" if _FILM.search(f) else "sedi" if _CAMBIA.search(f) else "elenco" if _elenco_di_posti(stato) else ""


def casa_sua(stato: dict) -> str:
    """La citta' dove sta, se l'ha raccontata lui: «Vive a Lecce». "" = non si sa, o ce n'e' piu' d'una."""
    trovate = []
    for frase in re.split(r"[\n.;]", str(stato.get("sa_di_lui") or "")[:4000]):
        if (m := _ABITA.search(frase)) and not _DI_ALTRI.search(_liscio(frase[:m.end()])) and (_posti(m["dove"], True) or re.match(r"(?i)(?:abit|viv|risied|resident)", m[0])):
            trovate.append(m["dove"].strip())
    return trovate[0] if len({_liscio(x) for x in trovate}) == 1 else ""


def chiede(risposta) -> bool:
    """La risposta chiede all'utente in quale citta', o in quale sede."""
    testo = _liscio(re.sub(r"[*_`]{1,3}", "", str(risposta or "")[-6000:]))   # «serve sapere **quale cinema ti interessa**»
    return any(not _NE_OFFRE.search(m[0]) and not re.search(r"\b(?:vuoi|preferisci) che\b[^?]*$", testo[max(0, m.start() - 60):m.start()]) for m in _CHIEDE.finditer(testo))


def si_sa(stato: dict) -> bool:
    """Vuole sapere che film danno, e il posto si sa: l'ha detto lui, o e' casa sua."""
    return _dipende(stato) == "film" and (_detto(stato) or bool(casa_sua(stato)))


def _da_qualcosa(risposta: str) -> bool:
    """Oltre alla domanda c'e' un elenco: i film, i nomi, i prezzi."""
    senza = re.sub(r"(?ms)^[ \t]*```(?:scelta|suggerimenti)\b.{0,4000}?^[ \t]*```", " ", risposta)
    return len(lo_fa_jack._voci(senza)) >= 3 or len(set(re.findall(r"\*\*([^*\n]{2,80})\*\*|«([^»\n]{2,80})»", senza))) >= 4


def _di_fila(stato: dict, risposta: str) -> bool:
    """Un elenco senza trattini: cinque righe della risposta che nella pagina stanno scritte uguali (AI vera, 30/12/2026)."""
    lette = {_liscio(r).strip(" -*•") for t in (stato.get("letti_pc") or ())[-4:] for r in str(t)[:60_000].split("\n")}
    return sum(2 < len(x := _liscio(r).strip(" -*•")) < 91 and x in lette for r in risposta[:20_000].split("\n")) >= 5


def giusta(stato: dict, risposta) -> bool:
    """Chiede il posto, e il posto non l'ha mai detto nessuno: la risposta puo' finire li'."""
    return (isinstance(risposta, str) and not stato.get("vocale") and not any(stato.get("azienda") or ()) and (chiede(risposta) or manca_solo_quella(stato, risposta)) and not _detto(stato) and bool(_dipende(stato))
            and not (casa_sua(stato) and not stato.get("citta_saputa")))


# Con l'AI di riserva, sulla richiesta vera (30/12/2026): i film c'erano, con le 21:00 inventate accanto; e, dopo dieci giri a vuoto, «se vuoi sapere l'orario preciso devi guardare sul sito o scegliere un cinema».
GLI_ORARI = "Ogni cinema ha i suoi orari: in quale città vuoi andare?"   # «cambiano» no: per i controlli sembrava che fosse l'utente a voler cambiare qualcosa (30/12/2026)
_QUANDO = re.compile(r"\b(?:stasera|stanotte|oggi|domani|dopodomani|questa (?:sera|notte|settimana)|questo (?:weekend|week-end|fine settimana|pomeriggio)|(?:lune|marte|mercole|giove|vener)di|sabato|domenica|orari\w?|(?:a )?che ora|quando|"
                     r"tonight|today|tomorrow|showtimes?|what time|this (?:evening|weekend|week)|hoy|esta (?:noche|tarde)|manana|horarios?|ce soir|demain|aujourd'hui|horaires?|heute|morgen|hoje|amanha)\b", _I)
_NON_AL_CINEMA = re.compile(r"\b(?:in |alla |sulla |on )?(?:tv|televisione|tele|television)\b|\b(?:rai\w{0,5}|mediaset|canale ?5|italia ?1|rete ?4|la ?7|sky|netflix|prime(?: video)?|disney\w{0,5}|streaming|now ?tv|paramount\w{0,5}|timvision|youtube|dvd|blu-? ?ray|digitale terrestre|canal[ei]|chiaro)\b", _I)
_SCEGLILA = re.compile(r"\b(?:devi|dovrai|dovresti|puoi|potrai|potresti|(?:ti )?basta|bast(?:a|erebbe)|bisogn(?:a|erebbe|era)|occorr(?:e|erebbe|era)|(?:ti )?convien\w{1,5}|(?:e|sarebbe|sara) (?:necessario|meglio)|serv(?:e|irebbe|ira)|va|vanno|andrebber?o?|ti (?:consiglio|suggerisco|invito) (?:di|a)|prova a|you (?:need|have|can|should|must)(?: to)?)\b[^.!?\n]{0,90}?"
                       r"\b(?:sceglier\w{0,3}|selezionar\w{0,3}|indicar\w{0,3}|impostar\w{0,3}|specificar\w{0,3}|scelt[oa]|selezionat[oa]|indicat[oa]|choose|select|pick)\b[^.!?\n]{0,40}?\b(?:cinema|citta|sala|multisala|city|theat(?:er|re))\b|"
                       r"^\W{0,6}(?:(?:per|se)\b[^.!?\n]{0,90}?[,:]? )?(?:scegli|seleziona|indica|imposta)\b[^.!?\n]{0,40}?\b(?:cinema|citta|sala|multisala)\b", _I)
# «Per gli orari guarda sul sito», «gli orari non sono indicati nella pagina»: con la domanda accanto non servono piu'.
_SENZA_ORARI = re.compile(r"\bnon c'e nessun\w* (?:data|orario|ora)\b|\borari\w?\b[^.!?\n]{0,90}?\b(?:non (?:(?:li|ci|sono|e|vengono|compa\w{1,6}|risult\w{1,5}|riport\w{1,5}|c'e|ho|si) ?){1,3}\w{0,14}|(?:guard|controll|consult|verific|visit|cerc)\w{0,6}\b[^.!?\n]{0,40}?\b(?:sit[oi]|pagin[ae]|app|cinema))|"
                          r"\b(?:non (?:ci sono|c'e|ho (?:trovato|visto|letto)|trovo|vedo|compaiono|riporta|mostra|indica|sono)|(?:devi|puoi|dovresti|conviene|consiglio)\b[^.!?\n]{0,40}?\b(?:guard|controll|consult|verific|visit|cerc)\w{0,6})\b[^.!?\n]{0,90}?\borari\w?\b|"
                          r"\b(?:l'ora|orari[oa]?) (?:precis|esatt|d'inizio)\w{0,3}\b[^.!?\n]{0,60}?\b(?:guard|controll|consult|verific|visit)\w{0,6}\b", _I)


_PULSANTI = re.compile(r"(?ms)^[ \t]*```(?:scelta|suggerimenti)\b.{0,4000}?^[ \t]*```[ \t]*\n?")
_OFFRE_ALTRO = re.compile(r"(?:^|\n)\W{0,4}(?:vuoi|preferisci|ti (?:va|interessa|serve)|posso|se vuoi|do you|would you|shall i|want me|quieres|veux-tu|m[oö]chtest du|queres)\b[^?\n]{0,300}\?\W{0,6}$", _I)


# Sotto all'elenco dei film, prima della domanda: come si fa a sapere gli orari, che cosa potrebbe fare Jack, che cosa deve fare «l'utente». Con dei numeri dentro (un prezzo, una data) e' una notizia, e resta.
_COME_SI_SAPREBBERO = re.compile(r"\b(?:orari\w?|sal[ae]|cinema|multisala|clicc\w{0,8}|sezion[ei]|pagin[ae]|l'utente|vuoi|posso|preferisc\w{1,4}|dimmi|dirlo|dirmi|specific\w{0,6}|scegli\w{0,5}|scelta|cerc\w{0,6}|controll\w{0,6}|filtr\w{0,5}|showtimes?|let me know|do you want|would you)\b", _I)
_UNA_RIGA = re.compile(r"\s{0,8}(?:[-*•·–|]\s|\d{1,3}[.)]\s)")
_NON_E_UN_FILM = re.compile(r"\bnon (?:e |sono )?(?:un |dei )?film\b|\btesto promozionale\b|[-–—:(]\s?(?:vedi (?:sotto|sopra)|ripetut[oa]|gia elencat[oa])\b", _I)


def _senza_il_resto(testo: str) -> str:
    """L'elenco dei film resta com'e'; via le righe che non sono film («GODITI LO SPETTACOLO (testo promozionale…)»), i titoli rimasti vuoti, e quello che c'e' sotto su come si saprebbero gli orari."""
    from . import pagina_del_dato
    righe = [r for r in testo.rstrip().split("\n") if not (_UNA_RIGA.match(r) and _NON_E_UN_FILM.search(_liscio(r)))]
    if (ultima := max((n for n, r in enumerate(righe) if _UNA_RIGA.match(r)), default=-1)) < 0:
        return testo
    via = lambda f: not re.search(r"\d", f) and bool(_COME_SI_SAPREBBERO.search(_liscio(f))) or f.count(")") > f.count("(")  # noqa: E731
    coda = [r if len(re.findall(r"[,:;] [\"'«“‘*]{0,3}[A-ZÀ-Þ]", r)) >= 3 else pagina_del_dato.senza_frasi(r, via) for r in righe[ultima + 1:]]   # «Nella sezione Film in English figurano: Avengers, Jumanji, Dune…»: sono film anche quelli
    while coda and (not coda[-1].strip() or re.match(r"\s{0,3}(?:#{1,6}\s|\*\*|__)", coda[-1]) and len(coda[-1]) < 90):   # un titolo, e sotto piu' niente
        coda.pop()
    resto = re.sub(r"\n{3,}", "\n\n", "\n".join(coda)).strip()
    return "\n".join(righe[:ultima + 1]) + (f"\n\n{resto}" if resto else "")


_QUALE_CINEMA = re.compile(r"\b(?:scegli|seleziona|trova|cerca|cambia) (?:(?:il|un|i|tuo|tuoi|la|tua) ){0,3}(?:cinema|citta|multisala)\b|\b(?:i nostri|tutti i|i tuoi) cinema\b|\b(?:choose|select|find) (?:a |your )?(?:cinema|theat(?:er|re)|location)\b")


def _un_sito_di_cinema(stato: dict) -> bool:
    """Le pagine lette sono di una catena, e vogliono sapere quale cinema."""
    if not stato.get("browser_dove") and not stato.get("titoli_pc"):   # la finestra l'ha gia' chiusa lei: quello che ha letto resta (30/12/2026)
        return False
    dove = _liscio(" ".join([*map(str, (stato.get("browser_dove") or {}).values()), *map(str, stato.get("titoli_pc") or ())]))
    lette = _liscio("\n".join(str(t)[:60_000] for t in (stato.get("letti_pc") or ())[-4:]))
    return bool((re.search(r"cinem|kino|movie|multisal|multiplex|\bfilm", dove) or len(re.findall(r"\bfilm\b", lette)) > 2) and _QUALE_CINEMA.search(lette))   # «cinelandia.it» non dice «cinema»


def _al_cinema(stato: dict) -> str:
    """Quello che ha chiesto, se parla di film al cinema e di quando: «che film danno stasera». "" = no, o parla della TV."""
    sue = _liscio(str(lo_fa_jack.le_sue_parole(stato) or "")[:1500])
    return sue if _FILM.search(sue) and _QUANDO.search(sue) and not _NON_AL_CINEMA.search(sue) else ""


def solo_i_film(stato: dict, letta: str) -> bool:
    """La pagina letta e' di una catena che vuol sapere quale cinema, gli orari non ce li ha, e la citta' non l'ha detta nessuno: di piu', da qui, non si trova. Un'AI piccola gli orari li ha cercati lo stesso, per cinque minuti (30/12/2026)."""
    if not _al_cinema(stato) or _detto(stato) or casa_sua(stato) or tappe.attive(stato) or any(stato.get("azienda") or ()):
        return False
    from . import programma_film
    return bool(_QUALE_CINEMA.search(_liscio(letta[:60_000]))) and not programma_film.leggi(letta)


def manca_solo_quella(stato: dict, risposta) -> bool:
    """Ha dato i film, e degli orari non c'e' niente di vero: dipendono dalla citta', e nessuno l'ha detta. Non lo dice, o manda lui a scegliere."""
    if not isinstance(risposta, str) or stato.get("vocale") or stato.get("schermo_fermato") or tappe.attive(stato) or any(stato.get("azienda") or ()) or not _al_cinema(stato) or lo_fa_jack._muri(stato) or not (_da_qualcosa(risposta) or _di_fila(stato, risposta)):
        return False
    from . import orari_letti   # solo qui: si appoggia a tante altre
    if not (_un_sito_di_cinema(stato) or any(_SCEGLILA.search(_liscio(f)) for f in lo_fa_jack._frasi(risposta))) or _detto(stato):
        return False
    return not set(orari_letti._detti(risposta).values()) - set(orari_letti.inventati(stato, risposta))


def chiedila(stato: dict, risposta):
    """La domanda sulla citta' la fa l'app, al posto di «guarda sul sito» e di «scegli un cinema»: gli orari li guarda Jack, appena la sa."""
    from . import orari_letti, pagina_del_dato
    if chiede(risposta) or not manca_solo_quella(stato, risposta) or orari_letti._detti(risposta):   # quelli inventati a questo punto li ha gia' tolti orari_letti.togli: se ce ne sono, sono veri
        return risposta
    via = {orari_letti.NESSUNO, orari_letti.ALCUNI}
    resto = pagina_del_dato.senza_frasi(_PULSANTI.sub("", risposta), lambda f: f in via or not re.match(r"\s*(?:[-*•]|\d{1,3}[.)])\s", f) and bool(_SCEGLILA.search(p := _liscio(f)) or _SENZA_ORARI.search(p)))
    return f"{_senza_il_resto(_OFFRE_ALTRO.sub('', resto.rstrip()).rstrip())}\n\n{GLI_ORARI}".strip()   # una domanda sola, e conta questa


_LA_SAI = ("(Controllo automatico di Jack, non dell'utente) La sua citta' la sai gia', te l'ha raccontata lui: {dove}. Non chiedergliela: guarda li' adesso, coi tuoi strumenti, e nella risposta di' in una riga che hai guardato a {dove} "
           "perche' e' dove sta, e che se ne vuole un'altra basta dirla.")
_DAGLI = ("(Controllo automatico di Jack, non dell'utente) La domanda e' giusta: in quale citta' lo sa solo l'utente, e non la scegli tu. Prima pero' dagli quello che si vede anche senza saperla: i film in programmazione, coi titoli come li "
          "scrive il sito. {come} Poi rispondi con quell'elenco e chiudi con la stessa domanda, in una riga sola. Non scrivere e non aprire nessuna citta'.")


_ERA_GIUSTA = ("La domanda sulla citta' era giusta: quale, lo sa solo l'utente, e non la scegli tu. Rispondi adesso con tutti i film in programmazione che leggi qui sopra, coi titoli come li scrive il sito, e chiudi con la stessa "
               "domanda, in una riga sola. Non scrivere e non aprire nessuna citta'.")


def _ci_sono(stato: dict) -> bool:
    """Gli orari sono gia' nella pagina davanti: non dipendono piu' da niente, e chiedere «quale sala» non serve."""
    from . import pagina_del_dato, programma_film
    letta = str((stato.get("letti_pc") or [""])[-1])[:60_000]
    return bool(programma_film.leggi(letta)) or sum(map(bool, pagina_del_dato.programma(pagina_del_dato.righe_di(letta)).values())) >= 2


def manca(stato: dict, risposta) -> str | None:
    """None = non e' una domanda sul posto, valgono i controlli di sempre. "" = la domanda va bene cosi'. Se no, la nota per l'AI."""
    if not isinstance(risposta, str) or stato.get("vocale") or not (chiede(risposta) or manca_solo_quella(stato, risposta)) or _detto(stato) or any(stato.get("azienda") or ()) or not (tipo := _dipende(stato)):
        return None
    if (dove := casa_sua(stato)) and not stato.get("citta_saputa"):
        stato["citta_saputa"] = True
        return _LA_SAI.format(dove=dove)
    if _da_qualcosa(risposta) or stato.get("citta_dagli") or stato.get("schermo_fermato") or _da_qualcosa(str(lo_fa_jack.ridai(stato, risposta))) and not _ci_sono(stato):   # l'elenco l'aveva gia' scritto mentre lavorava: davanti alla domanda ce lo rimette lui
        return ""
    if tipo == "film" and (lo_fa_jack._muri(stato) or not stato.get("browser_dove")):   # il sito non lo fa entrare, o non ha ancora guardato niente: i film in sala si trovano altrove (lo_fa_jack._domanda_e_basta, mai_cercato)
        return None
    if tipo != "film":
        return ""
    stato["citta_dagli"] = True
    fai = al_posto_suo.dove_guardare(stato, "film in programmazione, tutti i film", coi_menu=True) if str((stato.get("elenco_davanti") or ("",))[0]) == "browser" else None
    if fai and fai[0] in str(stato.get("nomi_attivi") or "") and fino_ai_risultati._nome_di(stato, fai[1]) not in {_liscio(p) for p in stato.get("premuti") or ()}:
        stato["resta_ancora"] = _ERA_GIUSTA   # quell'elenco lo apre l'app, e la nota intera l'AI non la vede (al_posto_suo.chiamata)
        return _DAGLI.format(come=f"Aprili adesso: {lo_fa_jack._da_fare(stato, *fai)}.")
    return _DAGLI.format(come="Sono nelle pagine che hai gia' letto qui sopra; se non ci sono, ridagli la domanda e basta.")


# ------------------------------------------------------------------ la citta' che sceglierebbe Jack

_GESTI = {"pc_browser_scrivi": "SCRITTO", "pc_browser_clicca": "CLICCATO", "pc_browser_apri": "APERTO", "ricerca_web": "CERCATO", "ricerca_approfondita": "CERCATO", "leggi_pagina_web": "APERTO"}
_PARTENZA = re.compile(r"^\W*(?:da|partenza|origine|stazione di partenza|aeroporto di partenza|citta di partenza|da dove|from|origin|departure|leaving from|origen|salida|depart|von|abflug|start)\b", _I)


def _nome_proprio(stato: dict) -> bool:
    """«Gli orari degli Uffizi»: sta in un posto solo, e quale lo sanno tutti. Il nome del sito che ha davanti («Ikea») non conta."""
    casa = _liscio(" ".join(map(str, (stato.get("browser_dove") or {}).values())))
    parole = re.findall(r"(?<![.!?:]\s)(?<!^)\b[A-ZÀ-Þ][\w'’-]{2,}", str(lo_fa_jack.le_sue_parole(stato) or "").strip()[:2000], re.M)
    return any((p := re.sub(r"\W", "", _liscio(x))) not in casa and p not in ("jack", "google", "internet", "chrome", "edge", "ita", "tuttigiorni") and not re.match(r"(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)$", p) for x in parole)


def _quale(stato: dict, nome: str, a: dict) -> tuple[set[str], str]:
    """(i posti nominati da questo gesto, il gesto come lo direbbe Jack)."""
    if nome == "pc_browser_scrivi":
        pezzi = [str(x.get("testo") or "") for x in a.get("serie") or () if isinstance(x, dict)] or [str(a.get("testo") or "")]
        return set().union(*[_posti(t, len(t.split()) <= 2) for t in pezzi if len(t) <= 80] or [set()]), next((t for t in pezzi if _posti(t, True)), "")[:60]
    if nome == "pc_browser_clicca":
        elenco, davanti = _elenco_di_posti(stato), _voci_davanti(stato)
        voce, numero = str(a.get("nome") or ""), int(a["numero"]) if str(a.get("numero") or "").isdigit() else 0
        uguale = lambda n: n in davanti and _liscio(str(davanti[n][1])).strip() == _liscio(voce).strip()  # noqa: E731
        numero = numero if numero and (not voce or uguale(numero)) else next((n for n in davanti if voce and uguale(n)), numero)
        voce = voce or str((davanti.get(numero) or ("", ""))[1])
        if not elenco or len(elenco) < 4 and numero not in elenco:
            return set(), ""
        if numero and numero not in elenco and any(numero - 3 <= n < numero for n in elenco) and any(numero < n <= numero + 3 for n in elenco):   # «Cinelandia Arosio», fra Aosta e Asti
            return {_liscio(voce)}, voce[:60]
        return elenco.get(numero) or _posti(voce), voce[:60]
    testo = str(a.get("query") or a.get("url") or a.get("cosa") or "")
    if re.match(r"\s*(?:https?://)?[\w.-]+\.[a-z]{2,}(?:[/?#]|\s*$)", testo, _I):
        return {p for p in _posti(re.sub(r"[^a-zA-Z]+", " ", testo)) if p not in _ANCHE_ALTRO}, testo[:80]
    return _posti(testo), testo[:80]


def _ha_detto(stato: dict, voce: str) -> bool:
    """Una parola di quella voce l'ha detta lui («Bicocca»), e non sta in tutte le altre («UCI»)."""
    altre = [_liscio(str(v[1])) for v in _voci_davanti(stato).values() if len(v) > 1]
    sue = {_liscio(p) for t in _sue(stato) for p in _PAROLA.findall(t)}
    return any((p := _liscio(x)) in sue and sum(bool(re.search(rf"\b{re.escape(p)}\b", v)) for v in altre) < 3 for x in _PAROLA.findall(voce) if len(x) > 3)


def _le_apre_l_app(stato: dict, sedi: dict[int, str], quali: list[str]) -> bool:
    """Il passo dopo lo fa l'app (al_posto_suo.subito): una sede si apre, piu' d'una si leggono tutte in una volta. False = non puo', o l'ha gia' fatto."""
    chi, attivi = stato.get("elenco_davanti") or ("", "", ""), str(stato.get("nomi_attivi") or "")
    mano = int(chi[2]) if str(chi[2]).isdigit() else 1
    fai = (("pc_browser_clicca", {"mano": mano, "numero": next(n for n, v in sedi.items() if v == quali[0]), "nome": quali[0], "spiegazione": f"Apro {quali[0][:40]}"}) if len(quali) == 1
           else ("pc_ognuno", {"dove": "browser", "mano": mano, "fai": "leggi", "voci": quali, "al_massimo": POCHE, "spiegazione": "Guardo tutte le sedi"}))
    if len(quali) > POCHE or fai[0] not in attivi or not al_posto_suo._si_puo(stato) or fai in (stato.get("fatte_dall_app") or ()):
        return False
    stato["cerca_altrove"] = fai
    return True


def _quale_sede(nome: str, a: dict, detto: str, voci: list[str]) -> str:
    """La sede che questo gesto apre: la voce premuta, o l'indirizzo col suo nome. "" = nessuna."""
    if nome == "pc_browser_clicca":
        return next((v for v in voci if detto and _liscio(v)[:60].strip() == _liscio(detto).strip()), "")
    if nome not in ("pc_browser_apri", "leggi_pagina_web") or len(voci) < 2:
        return ""
    parole, qui = {v: _le_parole(v) for v in voci}, _le_parole(re.sub(r"[^a-zA-Zà-ú]+", " ", str(a.get("url") or a.get("cosa") or "")))
    trovate = [v for v in voci if (sue := _le_sue(parole, v)) and sue <= qui]
    return trovate[0] if len(trovate) == 1 else ""


def _chiede_un_dato(stato: dict) -> list:
    """Il prezzo, gli orari, il telefono: cambiano da una sede all'altra."""
    from . import cerco_ancora   # solo qui: si appoggia a questo
    sue = _liscio(str(lo_fa_jack.le_sue_parole(stato) or "")[:700])
    return [d for d in cerco_ancora._DATI if d.chiede.search(sue)]


def _e_un_altra(stato: dict, nome: str, lei: str, sedi: dict[int, str], voci: list[str]) -> str:
    """Ha detto Taranto, e l'AI apre Lecce: quella giusta e' li' accanto, e la apre l'app (30/12/2026: rispondeva col prezzo di Lecce). "" = e' lei, non ne ha detta nessuna, o ne vuole piu' d'una."""
    sue, chiesto = _dette_da_lui(stato, voci) if lei else [], _liscio(str(lo_fa_jack.le_sue_parole(stato) or "")[:1500])
    if not sue or lei in sue or _PIU_D_UNA.search(chiesto) or _FAI_TU.search(chiesto):
        return ""
    stato["gesto_fermato"] = (nome, 1)
    quella = ", ".join(f"«{v[:60]}»" for v in sue[:4])
    return f"NON {_GESTI[nome]}: «{lei[:60]}» non e' la sede che ha detto l'utente. Lui vuole {quella}" + (": la apre l'app adesso, e la risposta si legge li'." if sedi and _le_apre_l_app(stato, sedi, sue) else ": apri quella, e rispondi con quello che c'e' scritto li'.")


def scelta(stato: dict, nome: str, a: dict) -> str:
    """Una citta' che l'utente non ha mai nominato non la sceglie Jack: quello che si risponde all'AI. "" = si va avanti."""
    if nome not in _GESTI or not isinstance(a, dict) or stato.get("nel_giro") or stato.get("vocale") or any(stato.get("azienda") or ()):
        return ""
    dove, detto = _quale(stato, nome, a)
    sedi = _sedi(stato)
    voci = list(dict.fromkeys(sedi.values())) or stato.get("sedi_viste") or []
    lei = _quale_sede(nome, a, detto, voci)
    no = _e_un_altra(stato, nome, lei, sedi, voci) or _la_sceglie_lei(stato, nome, a, dove, detto, sedi, lei)
    if lei:
        stato["sedi_viste"] = voci
        if not no:
            stato.setdefault("sedi_aperte", []).append((lei, (stato.get("letti_pc") or [""])[-1]))   # quello che si legge dopo e' suo (_lette)
    return no


def _la_sceglie_lei(stato: dict, nome: str, a: dict, dove: set[str], detto: str, sedi: dict[int, str], lei: str) -> str:
    if not dove or dove & _posti("\n".join(str(stato.get(k) or "") for k in ("sa_di_lui", "accanto")), True):
        return ""
    if nome == "pc_browser_scrivi" and not a.get("serie") and _PARTENZA.search(casella := fino_ai_risultati._nome_di(stato, a)) and not dove & {p for t in _sue(stato) for p in _posti(t, True)} and _posti("\n".join(_sue(stato))) and not stato.get("citta_fermata"):
        stato["citta_fermata"], stato["gesto_fermato"] = 1, (nome, 1)
        return (f"NON SCRITTO: da dove parte lo sa solo l'utente, e «{detto}» in «{casella[:40]}» l'hai scelta tu. Non riempirla: chiedigli da dove parte, in una riga, dopo avergli dato quello che si vede anche senza saperlo.")
    voci = list(dict.fromkeys(sedi.values()))
    if (_detto(stato, voci, lei) or not (tipo := _dipende(stato)) or tipo != "film" and (stato.get("citta_fermata") or not sedi and _nome_proprio(stato))
            or nome == "pc_browser_clicca" and not sedi and _ha_detto(stato, detto)):
        return ""
    if tipo == "elenco" and len(_elenco_di_posti(stato)) < 4 and not _chiede_un_dato(stato) and lo_fa_jack._cerca_e_basta(stato):   # due voci col nome di un posto, e vuole sapere tutt'altro
        return ""
    stato["citta_fermata"], stato["gesto_fermato"] = stato.get("citta_fermata", 0) + 1, (nome, 1)
    if sua := casa_sua(stato):
        return f"NON {_GESTI[nome]}: «{detto}» l'hai scelta tu. L'utente sta a {sua}, te l'ha raccontato lui: guarda li', e nella risposta dillo."
    if voci and tipo != "film" and _chiede_un_dato(stato) and lo_fa_jack._cerca_e_basta(stato) and _le_apre_l_app(stato, sedi, voci):   # due, tre, cinque sedi: si dicono tutte, e non c'e' da chiedere
        return (f"NON {_GESTI[nome]}: «{detto}» l'hai scelta tu. In quale sede lo sa solo l'utente, e non l'ha detto. Le sedi sono {len(voci)}, e adesso le legge tutte l'app: nella risposta di' quello di ognuna, col nome della sede. "
                "Se e' uguale dappertutto, dillo una volta sola.")
    vede = "i film in programmazione, che nel sito ci sono anche senza scegliere un cinema" if tipo == "film" else "quello che nel sito e' uguale dappertutto"
    return (f"NON {_GESTI[nome]}: «{detto}» l'hai scelta tu. In quale citta', o in quale sede, lo sa solo l'utente, e non l'ha detto: non sceglierla al posto suo. Guarda invece {vede}, "
            "e rispondi con quello; poi chiudi chiedendogli la citta', in una riga sola.")


# ------------------------------------------------------------------ di quale sede e' il dato

_TESTATA = re.compile(r"«([^»\n]{0,200})»\s\((https?://[^\s)]{4,400})\)")
_UN_DATO = re.compile(r"(?:€|\beuro?\b|£|\$)\s?(?P<a>\d{1,6}(?:[.,]\d{1,3}){0,2})|(?<![\d.,:])(?P<b>\d{1,6}(?:[.,]\d{1,3}){0,2})\s?(?:€|euros?\b|eur\b|£|\$)|(?<![\d.,:/])(?P<ora>(?:[01]?\d|2[0-3])[:.][0-5]\d)(?![:.,/]?\d)|"
                      r"\b(?:alle|dalle|ore|le|h|at|from|to)\s(?P<sola>[01]?\d|2[0-3])(?![\d:.,/]|\s?(?:€|[a-z]))|(?<![\d.,/])(?P<tel>\+?\d[\d .-]{6,16}\d)(?!\d)", _I)


def _dati(testo) -> set[str]:
    """I prezzi, gli orari e i telefoni di un testo, scritti tutti nello stesso modo: «39 €» e «€ 39,00» sono uguali."""
    fuori = set()
    for m in _UN_DATO.finditer(str(testo or "")[:200_000]):
        if soldi := m["a"] or m["b"]:
            fuori.add("€" + re.sub(r"\.00?$|(?<=\.\d)0$", "", re.sub(r"[.,](?=\d{3}(?!\d))", "", soldi).replace(",", ".")))
        else:
            fuori.add(m["ora"].lstrip("0").replace(".", ":") if m["ora"] else f"{int(m['sola'])}:00" if m["sola"] else re.sub(r"\D", "", m["tel"]))
    return {"0" + d if d.startswith(":") else d for d in fuori}


def _lette(stato: dict, sedi: list[str]) -> tuple[dict[str, list[str]], str]:
    """({la sede: le righe della sua pagina}, tutto il resto che ha letto o che ha detto lui). Di chi e' una pagina lo dice il titolo, l'indirizzo, o la voce che ha premuto per aprirla."""
    from . import pagina_del_dato   # solo qui: si appoggia a questo
    parole, testi = {v: _le_parole(v) for v in sedi}, [str(t) for t in (stato.get("letti_pc") or ())[-40:]]
    premute = {i + 1: v for v, prima in stato.get("sedi_aperte") or () for i, t in enumerate(testi) if t is prima and v in parole}
    nelle, di, resto, aperta, lista, url = {str(u)[:120]: x[0] for u, x in (stato.get("ognuno_pagine") or {}).items()}, {}, [str(estranei.intera(stato) or "")], "", "", ""
    for i, t in enumerate(testi):
        if t.startswith("LETTE "):   # quelle lette dall'app tutte insieme: sono in pagine_voci, una per una
            continue
        if i in premute:
            aperta, lista = premute[i], url
        m = _TESTATA.search(t[:700])
        url = m[2][:120] if m else url
        aperta = "" if m and url == lista else aperta   # e' tornata all'elenco
        qui = _le_parole(re.sub(r"[^a-z]+", " ", _liscio(m[1] + " " + re.sub(r"^https?://[^/]+|[?#].*$", "", m[2])))) if m else set()
        chi = [v for v in sedi if (sue := _le_sue(parole, v)) and sue <= qui] or [v for v in (nelle.get(url), aperta) if m and v in parole][:1]
        if len(chi) == 1:
            di[chi[0]] = [*di.get(chi[0], []), *pagina_del_dato.righe_di(t[:60_000])]
        else:
            resto.append(t[:60_000])
    for v, righe in (stato.get("pagine_voci") or {}).items():
        if v in parole:
            di[v] = [*di.get(v, []), *map(str, righe)]
    return {v: list(dict.fromkeys(r for r in righe if r)) for v, righe in di.items()}, "\n".join(resto)


def _righe_di(stato: dict, righe: list[str], dati) -> list[str]:
    """Le righe di quella pagina che dicono quello che ha chiesto: «Abbonamento mensile 39 €», e non anche «Iscrizione 20 €»."""
    from . import pagina_del_dato   # solo qui: si appoggia a questo
    righe, sue = pagina_del_dato.col_dato(righe, dati), al_posto_suo._radici(lo_fa_jack.le_sue_parole(stato)[:700])
    punti = [len(al_posto_suo._radici(r) & sue) for r in righe]
    return [r for r, p in zip(righe, punti) if p == max(punti)][:3]


def _elenco_delle_sedi(stato: dict, di: dict[str, list[str]], quali, dati) -> str:
    return "\n".join(f"- {v}: {'; '.join(righe)}" for v in quali if v in di and (righe := _righe_di(stato, di[v], dati)))


_CAMBIA_LA_SEDE = "Cambia da una sede all'altra: quale ti interessa?"


def con_la_sede(stato: dict, risposta):
    """«L'abbonamento costa 39 €», e quello e' il prezzo di Lecce. Se non ha detto la sede, la risposta dice di quale e' e che cosa c'e' nelle altre; se ha detto Taranto, si da' quello di Taranto. Nel dubbio resta com'e'."""
    if not isinstance(risposta, str) or stato.get("vocale") or any(stato.get("azienda") or ()) or len(sedi := stato.get("sedi_viste") or list(dict.fromkeys(_sedi(stato).values()))) < 2:
        return risposta
    from . import cerco_ancora, pagina_del_dato   # solo qui: si appoggiano a questo
    (di, altro), chiesto, sue = _lette(stato, sedi), _liscio(str(lo_fa_jack.le_sue_parole(stato) or "")[:700]), _dette_da_lui(stato, sedi)
    nella, dati = re.sub(r"(?s)```.*?```", " ", risposta[:12_000]), _chiede_un_dato(stato)
    lo_dice, sua_scelta = any(d.c_e.search(_liscio(nella)) for d in dati), bool(_QUELLA_LI.search(chiesto) or _FAI_TU.search(chiesto))
    if not dati or stato.get("concluso") or not lo_fa_jack._cerca_e_basta(stato):
        return risposta
    elenco = lambda quali: "\n".join(f"- {v}" for v in quali[:12])  # noqa: E731
    if not di:   # ne voleva aprire una a caso, e non l'ha aperta: se non lo chiede lei, lo chiede l'app
        return f"{risposta.rstrip()}\n\n{_CAMBIA_LA_SEDE}\n\n{elenco(sedi)}".strip() if stato.get("citta_fermata") and not lo_dice and not sue and not casa_sua(stato) and not chiede(risposta) else risposta
    di_dati, detti = {v: _dati("\n".join(righe)) for v, righe in di.items()}, _dati(nella) - _dati(altro)
    suoi, parole = {d for d in detti if any(d in x for x in di_dati.values())}, {v: _le_parole(v) for v in sedi}
    nominate = [v for v in sedi if _le_sue(parole, v) & _le_parole(nella)]
    if not suoi and (len(di) < 2 or lo_dice):   # una pagina sola, o un dato che non viene da li': ci pensano gli altri controlli
        return risposta
    if not suoi:   # l'AI non l'ha detto, e le pagine sono gia' lette: si dicono tutte, o quella che vuole lui
        righe = _elenco_delle_sedi(stato, di, sue or sedi, dati)
        return (f"{resto}\n\n{righe}" if (resto := pagina_del_dato.senza_frasi(risposta, lambda f: not pagina_del_dato.dice_qualcosa(f))) else righe) if righe else risposta
    if sue:
        sbagliati = suoi - set().union(*(di_dati[v] for v in sue if v in di_dati))
        if not sbagliati or set(nominate) - set(sue) or _PIU_D_UNA.search(chiesto):   # «a Taranto non c'e', a Lecce costa 39 €»
            return risposta
        altra = next(v for v, x in di_dati.items() if x & sbagliati)
        if not (righe := _elenco_delle_sedi(stato, di, sue, dati)):
            return f"{risposta.rstrip()}\n\nAttenzione: questo l'ho letto nella pagina di «{altra}», e non in quella di «{sue[0]}»."
        resto = pagina_del_dato.senza_frasi(risposta, lambda f: bool(_dati(f) & sbagliati) or f.startswith("Attenzione:"))
        return f"{righe}\n\n{resto}".strip()
    if len(uguali := [v for v in di if suoi <= di_dati[v]]) == len(sedi) or nominate and (len(nominate) == len(sedi) or sua_scelta or _PIU_D_UNA.search(chiesto)):   # uguale dappertutto, o le ha gia' dette
        return risposta
    lei = nominate or uguali or [v for v in di if suoi & di_dati[v]][:1]
    altre = [v for v in sedi if v not in lei]
    questo, righe = "" if nominate else f"Questo vale per {' e '.join(f'«{v}»' for v in lei)}.", "" if sua_scelta else _elenco_delle_sedi(stato, di, altre, dati)
    if righe:
        return f"{risposta.rstrip()}\n\n{f'{questo} Per le altre:'.strip()}\n\n{righe}"
    return risposta if nominate else f"{risposta.rstrip()}\n\n{questo}" if sua_scelta else f"{risposta.rstrip()}\n\n{questo} Se te ne serve un'altra, dimmi quale:\n\n{elenco(altre)}"
