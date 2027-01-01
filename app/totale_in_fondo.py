"""«…e in fondo il totale?», e in fondo al foglio il totale non c'era (1/1/2027).

Provando Jack con un'AI vera: cinque rimborsi letti giusti, il foglio sul desktop, il totale scritto nella risposta e non nel foglio; e la prima riga era gia' un rimborso, senza i nomi delle colonne. Due cose che si vedono
dalle righe stesse, senza chiederle a un'AI:
- nel_foglio():  l'utente ha chiesto il totale in fondo, il foglio nuovo ha una colonna di soldi sola e nessuna riga di totale: la mette l'app, con la formula;
- coi_nomi():    la prima riga ha gia' una data o un importo, come tutte le altre: sopra ci vanno i nomi delle colonne.
Nel dubbio il foglio resta com'e': due colonne di soldi, righe lunghe diverse, un totale gia' scritto da qualche parte."""
from __future__ import annotations

import re

from . import casella_di_chi, documenti
from .quale_riga import liscio

_I = re.IGNORECASE
_VUOLE = re.compile(r"\b(?:la|una)\s{1,3}(?:riga|voce)\s{1,3}(?:(?:del|di|con|col|per)\s{1,3})?(?:(?:il|la)\s{1,3})?(?:total[ei]|somma)\b|\b(?:facci(?:ci)?|mettici|aggiungici|mettimi|facendoci)\s{1,3}(?:anche\s{1,3})?(?:il|la)\s{1,3}(?:totale|somma)\b|\b(?:in fondo|alla fine|sotto|in basso|(?:nell['’])?ultima riga|at the (?:end|bottom))\b[^.;:!?\n]{0,25}\b(?:total[ei]?|somma|sum)\b|\b(?:total[ei]?|somma|sum)\b[^.;:!?\n]{0,15}\b(?:in fondo|alla fine|in basso|(?:nell['’])?ultima riga|at the (?:end|bottom))\b|"
                    r"\b(?:col|con (?:il|un|anche il)|with (?:the|a)) total[ei]?\b(?!\s{1,3}(?:di|del|dei|delle|della|per|of|by|for)\b)", _I)
# nella stessa frase: «non voglio il totale in fondo», «il totale in fondo lo metto io», «togli il totale»
_NON_LO_VUOLE = re.compile(r"\b(?:non(?!\s{1,3}(?:ti\s{1,3})?(?:dimentic|scord)\w*)|senza|niente|togli\w*|toglier\w*|leva\w*|elimina\w*|evita\w*|salta\w*|lascia\w*\s{1,3}(?:perdere|stare)|(?:lo|la)\s{1,3}(?:metto|faccio|scrivo|aggiungo|calcolo)\s{1,3}io|ci\s{1,3}penso\s{1,3}io|no|without|don['’]t)\b", _I)
# «le fatture (il totale sta in fondo)»: dice dove leggerlo
_STA_LI = re.compile(r"\b(?:total[ei]?|somma)\s{1,3}(?:(?:gi[aà]|sempre)\s{1,3})?(?:sta\b|stanno\b|è\b|e['’]\s|sono\b|c['’]è|si\s{1,3}trova|lo\s{1,3}trovi|è\s{1,3}scritt|scritt[oa]\b|che\b)|\b(?:leggi|prendi|guarda|usa)\s{1,3}(?:il|la|solo il)\s{1,3}(?:total|somma)", _I)
_GIA = re.compile(r"\b(?:(?:sub|sotto)?total[ei]?|tot|parzial[ei]|riporto|somma|in tutto|complessiv\w*|sum|summe|gesamt)\b", _I)
_DI_SOLDI = re.compile(r"\b(?:rat[ae]|import\w*|spes[ae]|prezz\w*|cost\w*|euro|eur|quot[ae]|rimbors\w*|incass\w*|pagat\w*|pagament\w*|ricav\w*|speso|dare|avere|dovut\w*|restituire|ridare|amount|price|cost|total\w*)\b|€", _I)
_NON_SI_SOMMA = re.compile(r"\b(?:n|nr|num|numero|anno|cod\w*|id|telefon\w*|cell\w*|cap|tessera|eta|civico|matricola|posto|tavolo|riga|percentual\w*|iva|sconto|voto|media|saldo|progressiv\w*|giacenz\w*|contachilometri|contatore|lettura|temperatur\w*|gradi)\b|%", _I)
# il prezzo di uno solo: con accanto le quantita' la somma dei prezzi non e' il totale (10 viti a 2 euro e 5 dadi a 3 euro non fanno 5)
_DI_UNO = re.compile(r"\b(?:prezz\w*|cost[oi]|tariff\w*|paga|cad\w*|unit\w*|listino|price|rate|cost)\b|\b(?:al|all|a)\b\s?(?:kg|chilo|etto|litro|metro|mq|pezzo|giorno|ora|testa|notte|persona|mese)\b|(?:€|euro|eur)\s?/", _I)
_ENTRATE = re.compile(r"\b(?:entrat[ae]|incass\w*|accredit\w*|ricav\w*|avere|vers\w*|stipendi\w*|pension[ei]|guadagn\w*|tredicesima|paghetta|reddito|cassa integrazione|(?:mi|ci) dev\w+|salary|income)\b", _I)
_USCITE = re.compile(r"\b(?:uscit[ae]|spes[ae]|addebit\w*|cost[oi]|dare|preliev\w*|pagament\w*|rimbors\w*|affitto|mutuo|bollett\w*|luce|gas|acqua|rat[ae]|assicurazion\w*|benzina|condominio|tass[ae]|canone|internet|abbonament\w*|(?<!mi )(?<!ci )dev[oi]|dobbiamo|rent|bills?)\b", _I)
# non possono che entrare: con queste accanto alle spese la somma non vuol dire niente, qualunque cosa dica la richiesta
_DI_SICURO_ENTRA = re.compile(r"\b(?:entrat[ae]|stipendi\w*|pension[ei]|accredit\w*|guadagn\w*|tredicesima|paghetta|reddito|(?:mi|ci) dev\w+)\b", _I)
_OGNI_QUANTO = (("mese", re.compile(r"\b(?:al|ogni) mese\b|\bmensil\w*", _I)), ("anno", re.compile(r"\ball['’]anno\b|\bogni anno\b|\bannu\w+", _I)), ("settimana", re.compile(r"\b(?:a|alla|ogni) settimana\b|\bsettimanal\w*", _I)), ("giorno", re.compile(r"\b(?:al|ogni) giorno\b|\bgiornalier\w*", _I)))
# «10 pz», «2 kg», «8»: quanti, e di che cosa. «500 g» con «al kg» no: li' il conto non e' una moltiplicazione e basta
_UNITA = (("pezzo", r"pz|pezz[oi]|scatol[ae]|confezion[ei]|pacc(?:o|hi)|bottigli[ae]|sacc(?:o|hi)|rotol[oi]|lattin[ae]|copi[ae]|unit[aà]"), ("kg", r"kg|chil[oi]"), ("litro", r"l|lt|litr[oi]"), ("metro", r"m|mt|metr[oi]"), ("ora", r"h|or[ae]"),
          ("giorno", r"gg|giorn[oi]"), ("notte", r"nott[ei]"), ("persona", r"person[ae]"))
_QUANTI = re.compile(r"(\d{1,5}(?:[.,]\d{1,3})?)\s?([^\W\d_]{1,12})?\.?")
_COLONNA_QUANTI = re.compile(r"\b(?:quant\w*|qta|q ta|qt|pezzi|pz|ore|giorni|giornate|kg|chili|litri|metri|notti|persone|copie|confezioni|scatole)\b", _I)
_UNO_PER_UNO = re.compile(r"\bl['’]un[oa]\b|\bcadaun\w*|\bcad\b|\bciascun\w*|\bal (?:kg|chilo|litro|metro|pezzo|giorno)\b|\ba (?:pezzo|testa|persona|notte)\b|\ball['’]ora\b|\bunitari\w|\borari[oa]\b|\beach\b|\bper (?:hour|unit)\b|(?:€|euro|eur)\s?/", _I)
# «il totale delle ore»: il totale di che cosa
_DI_CHE = re.compile(r"\b(?:total[ei]?|somma)\s{1,3}(?:(?:di\s{1,3}(?:tutt[ei]\s{1,3})?|d(?:el|ella|ei|egli|elle|ello)\s{1,3}|dell['’]\s?|of\s{1,3}(?:the\s{1,3})?)(?:(?:le|i|gli)\s{1,3})?)(?P<che>[^\W\d_]{2,20})", _I)
_SENZA_NOMI = re.compile(r"\bsenza\s{1,3}(?:i\s{1,3}|le\s{1,3}|l['’])?(?:nomi|intestazion\w)", _I)
_PARLA_DI_SOLDI = re.compile(r"\b(?:euro|sold[io]|spes[ae]|speso|pagat\w*|pagare|cost\w*|prezz\w*|import\w*|rimbors\w*|ridare|incass\w*|fattur\w*|bollett\w*|ricevut\w*|scontrin\w*)\b|€", _I)
_PARLA_D_ALTRO = re.compile(r"\b(?:pes[oi]|vot[oi]|punt[oi]|punteggi\w*|ore|orari\w*|chil[oi]|kg|km|chilometri|metri|litri|pression\w*|temperatur\w*|passi|altezz\w*|misur\w*|minuti|tempi|gol|presenze|et[aà])\b", _I)



def _il_suo(argomenti: dict) -> tuple[str, list] | None:
    """(dove stanno le righe, le righe), se il foglio e' uno solo."""
    fogli = argomenti.get("fogli")
    if isinstance(fogli, list) and fogli:
        return ("fogli", fogli[0]["righe"]) if len(fogli) == 1 and isinstance(fogli[0], dict) and _tabella(fogli[0].get("righe")) else None
    return ("tabella", argomenti["tabella"]) if _tabella(argomenti.get("tabella")) else None


def _tabella(righe) -> bool:
    return isinstance(righe, list) and 3 <= len(righe) <= 500 and all(isinstance(r, list) for r in righe) and 2 <= len(righe[0]) <= 20 and all(len(r) == len(righe[0]) for r in righe)


def _con(argomenti: dict, dove: str, righe: list) -> dict:
    return {**argomenti, "tabella": righe} if dove == "tabella" else {**argomenti, "fogli": [{**argomenti["fogli"][0], "righe": righe}]}


def _pieno(v) -> bool:
    return bool(str(v if v is not None else "").strip())


def _tipo(v) -> str:
    """«data», «soldi», «numero», «testo» o «»."""
    if not _pieno(v):
        return ""
    if isinstance(v, bool):
        return "testo"
    if isinstance(v, (int, float)):
        return "numero"
    t = str(v).strip()
    if documenti._GIORNO.fullmatch(t):
        return "data"
    if documenti._SOLDI.fullmatch(t):
        return "soldi"
    return "numero" if isinstance(documenti._numero(t), (int, float)) and not re.fullmatch(r"0\d+", t) else "testo"


def _un_anno(v) -> bool:
    return bool(re.fullmatch(r"(?:19|20)\d\d(?:\.0)?", str(v if v is not None else "").strip())) and not isinstance(v, bool)


def _colonna(righe: list[list], j: int) -> str:
    """Di che cosa e' fatta tutta la colonna. "" = di cose diverse."""
    tipi = {t for r in righe if (t := _tipo(r[j]))}
    return tipi.pop() if len(tipi) == 1 else "soldi" if tipi == {"numero", "soldi"} else ""


def coi_nomi(argomenti: dict, chiesto) -> dict:
    """«Nome», «Data» e «Importo» sopra a un foglio che comincia subito coi dati. Solo se di ogni colonna si capisce che cos'e'."""
    suo, chiesto = _il_suo(argomenti), str(chiesto or "")[:6000]
    if not suo or _SENZA_NOMI.search(chiesto):
        return argomenti
    dove, righe = suo
    if any(_tipo(c) in ("data", "soldi", "numero") and not any(_tipo(r[j]) == _tipo(c) or {_tipo(r[j]), _tipo(c)} == {"soldi", "numero"} for r in righe[1:]) for j, c in enumerate(righe[0])):
        return argomenti   # «Nome | 04/01/2027», e sotto le presenze da segnare: quella data e' il nome della colonna (il quarto ricontrollo, 1/1/2027)
    if not any(_tipo(c) in ("data", "soldi", "numero") for c in righe[0]) or any(_un_anno(c) and not all(_un_anno(r[j]) for r in righe[1:] if _pieno(r[j])) for j, c in enumerate(righe[0])):
        return argomenti   # la prima riga e' di parole, o e' «Voce | 2026»: sono i nomi delle colonne
    dati = [r for r in righe if not any(_GIA.search(str(c)) for c in r if isinstance(c, str))]
    nomi = []
    for j in range(len(righe[0])):
        che = _colonna(dati, j)
        if che == "data":
            nome = "Data"
        elif che == "soldi" or che == "numero" and _PARLA_DI_SOLDI.search(chiesto) and not _PARLA_D_ALTRO.search(chiesto) and any(isinstance(documenti._numero(r[j]), float) for r in dati):
            nome = "Importo"
        elif che == "testo":
            persone = sum(liscio(str(r[j]).split()[0]) in casella_di_chi._DI_PERSONA for r in dati if _pieno(r[j]))
            nome = "Nome" if 2 * persone >= len(dati) else "Voce"
        else:
            return argomenti
        nomi.append(nome)
    return _con(argomenti, dove, [nomi, *righe]) if len(dati) >= 2 and len(set(nomi)) == len(nomi) else argomenti


def _lo_vuole(chiesto: str) -> re.Match | None:
    """Il punto dove chiede il totale in fondo. None = non lo chiede, non lo vuole, lo mette lui, o dice solo dove leggerlo."""
    for m in _VUOLE.finditer(chiesto):
        inizio = max((x.end() for x in re.finditer(r"[.;:!?\n(]|,(?!\d)", chiesto[:m.start()])), default=0)
        fine = next((m.end() + x.start() for x in re.finditer(r"[.;:!?\n)]|,(?!\d)", chiesto[m.end():])), len(chiesto))
        frase = chiesto[inizio:fine]
        if not _NON_LO_VUOLE.search(frase) and not _STA_LI.search(frase):
            return m
    return None


def _colonna_da_sommare(testa: list, dati: list, chiesto: str, m: re.Match) -> int | None:
    """La colonna che da' il totale, se e' una sola e la somma vuol dire qualcosa."""
    nomi = [re.sub(r"\biva (?:inclus|compres)[ao]\b", " ", liscio(str(t))) for t in testa]
    tutte = [j for j in range(len(testa)) if _colonna(dati, j) in ("soldi", "numero")]
    numeri = [j for j in tutte if not _NON_SI_SOMMA.search(nomi[j])]
    di_soldi = [j for j in tutte if _colonna(dati, j) == "soldi" or _DI_SOLDI.search(nomi[j]) or _DI_UNO.search(nomi[j]) or "€" in str(testa[j])]
    if (d := _DI_CHE.search(chiesto, m.start())) and not _DI_SOLDI.search(che := liscio(d["che"])) and not _PARLA_DI_SOLDI.search(che):   # «il totale delle ore»
        sua = [j for j in numeri if any(p[:4] == che[:4] for p in nomi[j].split())]
        return sua[0] if len(sua) == 1 else None
    if not di_soldi:
        return numeri[0] if len(tutte) == 1 and numeri else None
    buone = [j for j in di_soldi if j in numeri]
    con_quanti = any(j not in tutte and (_COLONNA_QUANTI.search(nomi[j]) or all(isinstance(r[j], str) and (q := _quanti(r[j])) and q[1] for r in dati)) for j in range(len(testa)))   # «10 pz» accanto al prezzo: la somma dei prezzi non e' il conto
    if len(di_soldi) != 1 or len(buone) != 1 or _DI_UNO.search(nomi[buone[0]]) and (len(tutte) > 1 or con_quanti):
        return None
    return buone[0]


def _quanti(v) -> tuple[float, str] | None:
    """(quanti, l'unita' o «»). None = non e' una quantita'."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v), ""
    if not (m := _QUANTI.fullmatch(" ".join(str(v if v is not None else "").split()))):
        return None
    unita = next((u for u, come in _UNITA if m[2] and re.fullmatch(come, m[2], _I)), "")
    return (float(m[1].replace(",", ".")), unita) if unita or not m[2] else None


def _quanto_costa(v) -> float | None:
    n = documenti._numero(re.sub(r"(?i)\s?(?:€|euro?|eur)\s?", "", str(v if v is not None else "")).strip()) if not isinstance(v, (int, float)) else v
    return float(n) if isinstance(n, (int, float)) and not isinstance(n, bool) else None


def _quanti_per_prezzo(testa: list, dati: list, chiesto: str) -> tuple[int, int, list[float]] | None:
    """«10 viti a 2 euro l'una e 5 dadi a 3»: (la colonna di quanti, quella del prezzo di uno, quanto fa ogni riga). None = non e' quel caso, o non torna tutto."""
    nomi = [liscio(str(t)) for t in testa]
    prezzi = [j for j in range(1, len(testa)) if (_DI_UNO.search(nomi[j]) or "€" in str(testa[j])) and all(_quanto_costa(r[j]) is not None for r in dati)]
    quanti = [j for j in range(1, len(testa)) if j not in prezzi and _COLONNA_QUANTI.search(nomi[j]) and all(_quanti(r[j]) for r in dati)]
    if len(prezzi) != 1 or len(quanti) != 1 or not _UNO_PER_UNO.search(f"{testa[prezzi[0]]} | {chiesto}") or any(_colonna(dati, j) in ("soldi", "numero") for j in range(len(testa)) if j not in (prezzi[0], quanti[0])) or any(re.fullmatch(r"import\w|total\w", n) for n in nomi):
        return None
    di_che = next((u for u, come in _UNITA if re.search(rf"(?:\bal |\ball['’ ]|\ba |/\s?)(?:{come})\b", nomi[prezzi[0]], _I)), "ora" if re.search(r"\borari[oa]\b", nomi[prezzi[0]]) else "")
    if di_che and any(u and u != di_che for r in dati for _n, u in [_quanti(r[quanti[0]])]):
        return None
    return quanti[0], prezzi[0], [round(_quanti(r[quanti[0]])[0] * _quanto_costa(r[prezzi[0]]), 2) for r in dati]


def _entra(riga: list) -> bool | None:
    """Quei soldi entrano? None = non si sa."""
    parole = " | ".join(str(c) for c in riga if _tipo(c) == "testo")
    entra, esce = bool(_ENTRATE.search(parole)), bool(_USCITE.search(parole))
    return entra if entra != esce else True if _DI_SICURO_ENTRA.search(parole) else None


def nel_foglio(argomenti: dict, chiesto) -> tuple[dict, str]:
    """(gli argomenti di crea_file, che cosa ci ha messo l'app). Da chiamare solo per un Excel."""
    chiesto = str(chiesto or "")[:6000]
    argomenti = coi_nomi(argomenti, chiesto)
    if not (m := _lo_vuole(chiesto)) or not (suo := _il_suo(argomenti)):
        return argomenti, ""
    dove, righe = suo
    testa, dati = righe[0], righe[1:]
    if any(_tipo(c) in ("data", "soldi", "numero") for c in testa) or any(isinstance(c, str) and (c.startswith("=") or _GIA.match(c.strip(" *-–:.\"'«")) or j == 0 and _GIA.search(c)) for r in dati for j, c in enumerate(r)):
        return argomenti, ""
    parole = " | ".join(str(c) for r in dati for c in r if _tipo(c) == "testo")
    if x := _quanti_per_prezzo(testa, dati, chiesto):
        _q, p, quanto = x
        scritto = (lambda v: f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".") + " €") if any(_tipo(r[p]) == "soldi" for r in dati) else (lambda v: v)
        lettera, ultima = chr(65 + len(testa)), ["Totale", *[""] * (len(testa) - 1)]
        nuove = [[*testa, "Importo"], *([*r, scritto(v)] for r, v in zip(dati, quanto)), [*ultima, f"=SUM({lettera}2:{lettera}{len(righe)})"]]
        return _con(argomenti, dove, nuove), f" C'e' anche la colonna «Importo», quantita' per prezzo, e in fondo la riga «Totale»: fa {sum(quanto):.2f}. L'aveva chiesto l'utente: diglielo.".replace(".", ",", 1)
    j = _colonna_da_sommare(testa, dati, chiesto, m)
    if not j or sum(_pieno(r[j]) for r in dati) < 2:
        return argomenti, ""
    lettera = chr(65 + j)
    if len({quando for r in dati for quando, come in _OGNI_QUANTO if any(come.search(c) for c in r if isinstance(c, str))}) > 1:   # 25 al mese e 350 all'anno non fanno 375
        return argomenti, " In fondo il totale non c'e': alcune cifre sono al mese e altre all'anno, e cosi' come sono non si sommano. Se serve, riportale tutte alla stessa durata, e poi la somma."
    una_parte_sola = bool(_ENTRATE.search(nome := liscio(str(testa[j]))) or _USCITE.search(nome) or _USCITE.search(chiesto) and not _ENTRATE.search(chiesto)) and not _DI_SICURO_ENTRA.search(parole)
    if not una_parte_sola and _ENTRATE.search(parole) and _USCITE.search(parole):   # entrate e uscite nella stessa colonna: sommarle insieme non dice niente
        versi = [_entra(r) for r in dati]
        if None in versi or _colonna(dati, j) not in ("soldi", "numero") or any((n := _quanto_costa(r[j])) is None or n < 0 for r in dati) or len(dati) > 60:
            return argomenti, " In fondo il totale non c'e': nella stessa colonna ci sono soldi che entrano e soldi che escono, e sommarli insieme non dice niente. Se serve, di' quanto resta: entrate meno uscite."
        resta = ["Totale (entrate meno uscite)", *[""] * (len(testa) - 1)]
        resta[j] = "=" + "".join(("+" if v else "-") + f"{lettera}{n}" for n, v in enumerate(versi, 2)).lstrip("+")
        fa = sum((1 if v else -1) * _quanto_costa(r[j]) for v, r in zip(versi, dati))
        return _con(argomenti, dove, [*righe, resta]), f" In fondo c'e' anche il totale, entrate meno uscite: fa {fa:.2f}. L'aveva chiesto l'utente: diglielo.".replace(".", ",", 1)
    ultima = ["Totale", *[""] * (len(testa) - 1)]
    ultima[j] = f"=SUM({lettera}2:{lettera}{len(righe)})"
    return _con(argomenti, dove, [*righe, ultima]), f" In fondo c'e' anche la riga «Totale», con la somma di «{str(testa[j])[:40]}»: l'aveva chiesta l'utente."


# ---- «Ivo Conti (modificato)»: quella nota non l'ha chiesta nessuno, e il nome non e' piu' lui
_NOTA = re.compile(r"\s{0,3}[(\[]\s{0,2}(?P<che>modificat|aggiornat|corrett|rettificat|cambiat|aggiunt|nuov|updated|modified|corrected|changed|added|new)\w{0,2}\s{0,2}[)\]]\s{0,3}$", _I)


def _un_nome(t: str) -> bool:
    """«Ivo Conti», «Haddad Leila»: due o tre parole con la maiuscola, o un nome di persona."""
    parole = t.split()
    return 1 <= len(parole) <= 4 and all(re.fullmatch(r"[^\W\d_][^\W\d_'’.-]*(?:['’.-][^\W\d_]*)*", p) for p in parole) and (liscio(parole[0]) in casella_di_chi._DI_PERSONA or liscio(parole[-1]) in casella_di_chi._DI_PERSONA or
                                                                                                                                len(parole) >= 2 and all(p[0].isupper() for p in parole))


def senza_note(righe, detto):
    """Le righe da scrivere in un foglio dell'utente, coi nomi puliti. detto: la sua richiesta e i documenti letti. Solo i nomi di persona, e solo se quella parola non l'ha detta nessuno: «iPhone 13 (nuovo)» resta."""
    if not isinstance(righe, list):
        return righe
    detto = str(detto or "").lower()
    pulito = lambda v: _NOTA.sub("", v) if isinstance(v, str) and len(v) < 200 and (m := _NOTA.search(v)) and m["che"].lower() not in detto and _un_nome(v[:m.start()].strip()) else v  # noqa: E731
    return [{k: pulito(v) for k, v in r.items()} if isinstance(r, dict) else [pulito(v) for v in r] if isinstance(r, list) else r for r in righe]
