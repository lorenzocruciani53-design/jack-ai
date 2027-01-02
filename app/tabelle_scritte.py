"""Il contenuto di un documento, comunque lo scriva un'AI (25/12/2026). «Fammi un Excel con le ricevute»: la tabella arrivava come testo («Data,Negozio,Importo» e sotto le righe) al posto delle
liste; Jack rispondeva «servono le righe», l'AI ripeteva la stessa chiamata altre tre volte, e se ne andava mezzo minuto. Qui si capisce da soli: testo coi separatori, tabella col segno |,
righe coi nomi delle colonne, intestazioni a parte, una scheda per ogni riga, dati messi sotto un altro nome."""
from __future__ import annotations

import csv
import json
import re
from itertools import combinations

MAX_RIGHE = 2000
_I = re.IGNORECASE
_RIGHE = ("righe", "rows", "dati", "data", "valori", "values", "celle", "tabella", "table", "contenuto", "content", "testo", "text")
_COLONNE = ("colonne", "intestazioni", "intestazione", "columns", "headers", "header")
_NOMI = ("nome", "titolo", "name", "title", "heading")
_PUNTI = ("punti", "elenco", "voci", "items", "bullets", "list")
_TESTI = ("testo", "contenuto", "content", "text", "corpo", "body", "paragrafi", "paragrafo", "paragraphs", "righe", "lines")
_LINEA = re.compile(r"^(?=[^=_-]*[=_-])[\s|:+=_-]{3,}$")   # |---|---|
_CENTESIMI, _INTERI = re.compile(r"\d{2}(?:\s?(?:€|euro|eur|%))?|\d\s?%", _I), re.compile(r"(?:€\s?)?-?\d{1,3}(?:\.?\d{3}){0,5}")
_NUMERO = re.compile(r"[€$\s]*-?\d[\d.]*\s*[€$%]?")
# Le colonne dove una virgola puo' essere quella dei decimali: «Importo», «Prezzo»; «Eta'» e «Quantita'» no.
_CON_LA_VIRGOLA = re.compile(r"import|prezz|cost|total|spes|euro|€|\beur\b|incass|saldo|valore|\biva\b|nett|lord|tariff|quota|scont|percent|%|tass[oi]|pes[oi]\b|\bkg\b|litr|metri|altezz|larghezz|lunghezz|medi[ao]|temperat|"
                             r"amount|price|\bsum\b|balance|\bfees?\b|\brates?\b|weight|preis|betrag|summe|kosten|precio|prix|montant|coût|preço|custo", _I)
_SOLO_RIGHE = ("righe", "rows", "tabella", "table", "celle", "dati", "valori", "values")   # «data», «testo» e «contenuto» sono anche nomi di colonne
_COPPIA = re.compile(r"^(?:[-•*]\s{1,3})?\*{0,2}([^:*|]{1,40})\*{0,2}:\*{0,2}\s{1,5}(\S.{0,300})$")


def _pieno(v) -> bool:
    return v not in (None, "", [], {})


def _spezza(riga: str, sep: str) -> list[str]:
    if sep == "|":
        return [c.strip().strip("*").strip() for c in riga.strip().strip("|").split("|")]
    try:
        return [c.strip() for c in next(csv.reader([riga], delimiter=sep, skipinitialspace=True), [])]
    except csv.Error:
        return [c.strip() for c in riga.split(sep)]


def _centesimi(riga: str, celle: list[str], testa: list[str]) -> list[str] | None:
    """«14/12/2026, Vivaio, 132,75»: la virgola dei centesimi non e' una colonna in piu'. None = ci sono piu' celle che colonne e non si capisce quali unire («Via Roma, 12, 45»): non si indovina,
    un numero sbagliato in un foglio Excel non lo vede nessuno («Latte,1,20,2» era diventato 1 e 20,2; 25/12/2026)."""
    di_troppo, crude = len(celle) - len(testa), riga.split(",")
    if di_troppo <= 0:
        return celle
    spazi = [c[:1].isspace() for c in crude] if len(crude) == len(celle) and '"' not in riga else [False] * len(celle)   # «132,75» e' tutto attaccato, «Vivaio, 132» no
    unibili = [i for i in range(1, len(celle)) if _CENTESIMI.fullmatch(celle[i]) and _INTERI.fullmatch(celle[i - 1]) and not spazi[i]]
    if di_troppo > 4 or len(unibili) > 8:
        return None
    modi = []
    for quali in combinations(unibili, di_troppo):
        nuova, colonne = [], []
        for i, c in enumerate(celle):
            if i in quali:
                nuova[-1] += f",{c}"
                colonne.append(len(nuova) - 1)
            else:
                nuova.append(c)
        if len(set(colonne)) == di_troppo and (any(spazi) or all(_CON_LA_VIRGOLA.search(testa[k]) for k in colonne)):
            modi.append(nuova)
    return modi[0] if len(modi) == 1 else None


def dal_testo(testo) -> list[list] | None:
    """Le righe di una tabella scritta come testo, la prima coi nomi delle colonne. [] = non e' una tabella; None = lo e', ma le sue virgole si possono leggere in piu' modi."""
    voci = [r.strip() for r in str(testo or "")[:400_000].replace("\r", "\n").split("\n")]
    voci = [r for r in voci if r and not r.startswith("```") and not _LINEA.match(r[:300])][:MAX_RIGHE]
    for sep in ("\t", "|", ";", ","):
        da = next((i for i, r in enumerate(voci[:3]) if len(_spezza(r, sep)) > 1), None)   # sopra ci puo' stare il titolo
        if da is None:
            continue
        if sep == "," and sum("\t" in r for r in voci) * 2 > len(voci):   # le colonne le divide il tab, e la virgola e' quella dei centesimi: «1.950,00» diventava due caselle (AI vera, 27/12/2026)
            return []
        testa, corpo = _spezza(voci[da], sep), [_spezza(r, sep) for r in voci[da + 1:]]
        if sep == ";" and "; " not in voci[da]:   # «10455;Set regalo; tre pezzi;3»: quel punto e virgola e' del nome, e la riga scivolava di una casella (AI vera, 1/1/2027)
            corpo = [unite if len(c) > len(testa) and len(unite := [x.strip().strip('"') for x in re.split(r";(?! )", r)]) == len(testa) else c for r, c in zip(voci[da + 1:], corpo)]
        bastano = max(1, len(corpo) - 2)   # in fondo ci puo' stare un totale
        if sep == ",":
            unite = [_centesimi(r, c, testa) for r, c in zip(voci[da + 1:], corpo)]
            dubbie, giuste = sum(c is None for c in unite), sum(c is not None and len(c) == len(testa) for c in unite)
            if dubbie:
                una_tabella = giuste or len(testa) > 2 or any(_NUMERO.fullmatch(x) for c in corpo for x in c)
                return None if una_tabella and dubbie + giuste >= bastano else []
            corpo = unite
        if corpo and sum(len(c) == len(testa) for c in corpo) >= bastano:
            return [testa, *corpo]
    return []


def _contenuto(d: dict):
    """Quello che c'e' sotto «righe», «dati», «contenuto»… Una parola sola no: «data» e «testo» sono anche nomi di colonne."""
    return next((d[k] for k in _RIGHE if isinstance(d.get(k), (list, dict)) and d[k] or isinstance(d.get(k), str) and "\n" in d[k].strip()), None)


def _per_colonna(d: dict) -> bool:
    """{"data": ["14/12", …], "negozio": […], "importo": […]}: una lista per ogni colonna. Presa «data» per «i dati», restava un foglio con le sole date."""
    return len(d) > 1 and not any(k in d for k in (*_COLONNE, *_SOLO_RIGHE)) and all(isinstance(v, list) and v and not any(isinstance(x, (list, dict)) for x in v) for v in d.values())


def _aperto(dato):
    """Un elenco spedito come testo («[{\"titolo\": …}]»): torna l'elenco. Il 25/12/2026 un contratto in Word e' uscito con dentro le parentesi e i «\\n»."""
    if isinstance(dato, str) and dato.lstrip()[:1] in ("[", "{"):
        # «[{"titolo": …, "testo": "…"}» senza la «]» in fondo, o tagliato a meta' di una frase: un'AI vera l'ha mandato cosi' quattro volte in un lavoro, e la lettera in Word e' nata con dentro le
        # parentesi e le virgolette al posto del testo (27/12/2026). Si prova a chiuderlo
        for coda in ("", "]", "}", "}]", '"}]', '"}', '"]') if dato.rstrip()[-1:] in ("]", "}") else ("]", "}", "}]", '"}]', '"}', '"]') if _E_UN_ELENCO.match(dato) else ():
            try:
                letto = json.loads(dato.rstrip() + coda, strict=False)
            except (ValueError, RecursionError):   # mille parentesi una dentro l'altra
                continue
            return letto if isinstance(letto, (list, dict)) and letto and (isinstance(letto, dict) or any(isinstance(x, (list, dict)) for x in letto)) else dato
        return _aperto(dritta) if (dritta := _raddrizzata(dato)) else dato
    return dato


_UNA_RIGA_IN_PIU = re.compile(r"\]\s{0,20}\]\s{0,20},\s{0,20}\[")


def _raddrizzata(dato: str) -> str:
    """«[{"nome": "Foglio1", "righe": [["Negozio", "Importo"]], ["Rossi", 12], ["Verdi", 8]]}]»: l'elenco delle righe chiuso dopo la prima. Rifiutato, e rifacendolo l'AI ha cambiato un numero giusto (27/12/2026)."""
    if '"righe"' not in dato[:2000] or not _UNA_RIGA_IN_PIU.search(dato[:200_000]):
        return ""
    prima = _UNA_RIGA_IN_PIU.sub("], [", dato, count=1)
    return prima if prima.count("[") == prima.count("]") else ""


_E_UN_ELENCO = re.compile(r"\s{0,20}(?:\[\s{0,20})?\{\s{0,20}\"[^\"\n]{1,40}\"\s{0,4}:")   # «[{"titolo":»: e' un elenco di parti, non un testo che comincia con una parentesi


_NOME_CASELLA = ("colonna", "column", "col", "campo", "field", "intestazione", "header", "chiave", "key", "etichetta", "label")
_IN_CASELLA = ("valore", "value", "val", "contenuto", "content", "testo", "text", "dato", "data")


def _una_casella(d) -> tuple[str, object] | None:
    """{"colonna": "Persona", "valore": "Ada Neri"}: una casella, non una riga."""
    if not isinstance(d, dict) or len(d) != 2:
        return None
    sue = {str(k).strip().lower(): v for k, v in d.items()}
    n, v = next((k for k in _NOME_CASELLA if k in sue), None), next((k for k in _IN_CASELLA if k in sue), None)
    if not n and set(sue) == {"titolo", "testo"}:   # {"titolo": "Persona", "testo": "Ada Neri"}: scritte come le sezioni di un Word
        n, v = "titolo", "testo"
    return (str(sue[n]).strip(), sue[v]) if n and v and isinstance(sue[n], str) and sue[n].strip() and not isinstance(sue[v], (list, dict)) else None


def _da_caselle(dato: list) -> list[list] | None:
    """Le righe scritte una casella alla volta, tutte in fila o una lista per riga: con un'AI vera il foglio e' nato con le colonne «colonna» e «valore», e i nomi veri dentro alle righe (27/12/2026).
    In fila comincia una riga nuova quando torna la prima colonna. Un giro solo puo' essere una tabella vera di due colonne («Campo», «Valore»): resta com'e'. None = non e' scritto cosi'."""
    if all(isinstance(r, list) and r for r in dato):
        giri = [[_una_casella(c) for c in r] for r in dato[:MAX_RIGHE]]
        if not all(all(g) for g in giri):
            return None
    else:
        caselle, giri = [_una_casella(d) for d in dato], []
        if not all(caselle):
            return None
        for c in caselle:
            if not giri or c[0] == giri[0][0][0]:
                giri.append([])
            giri[-1].append(c)
        if len(giri) < 2:
            return None
    if any(len({n for n, _v in g}) != len(g) for g in giri) or max(map(len, giri)) < 2:
        return None
    if isinstance(dato[0], dict) and {str(k).strip().lower() for k in dato[0]} == {"titolo", "testo"} and len({tuple(n for n, _v in g) for g in giri}) > 1:   # «titolo» e «testo» possono essere anche due colonne vere: qui sono caselle solo se ogni giro ha le stesse
        return None
    nomi = list(dict.fromkeys(n for g in giri for n, _v in g))
    return [nomi, *[[dict(g).get(n, "") for n in nomi] for g in giri[:MAX_RIGHE]]]


def righe(dato, in_fila: bool = True) -> list[list]:
    """Le righe di una tabella: liste, testo coi separatori, o un oggetto per ogni riga («{"Data": …, "Negozio": …}»). in_fila: poche parole corte scritte in fila sono i nomi delle colonne (solo_nomi), una riga
    sola; se no una voce per riga, come in un Word o in un PDF, dove una lista e' un elenco («Pane», «Latte», «Uova» erano finiti su una riga sola di una tabella; 27/12/2026)."""
    dato = _aperto(dato)
    if isinstance(dato, str):
        return dal_testo(dato) or []
    if isinstance(dato, dict):
        dentro = None if _per_colonna(dato) else _contenuto(dato)
        if dentro is not None and (trovate := righe(dentro, in_fila)):
            return trovate
        if dato and all(isinstance(v, list) and not any(isinstance(x, (list, dict)) for x in v) for v in dato.values()):   # una lista per ogni colonna
            lungo = min(MAX_RIGHE, max(map(len, dato.values())))
            return [[str(k) for k in dato], *[[v[i] if i < len(v) else "" for v in dato.values()] for i in range(lungo)]]
        return []
    if not isinstance(dato, list) or not dato:
        return []
    if (scritte := _da_caselle(dato)) is not None:
        return scritte
    if all(isinstance(r, dict) for r in dato):
        nomi = list(dict.fromkeys(str(k) for r in dato[:MAX_RIGHE] for k in r))
        return [nomi, *[[r.get(k, "") for k in nomi] for r in dato[:MAX_RIGHE]]]
    if all(isinstance(r, str) for r in dato):
        trovate = dal_testo("\n".join(dato))
        return [] if trovate is None else trovate or ([list(dato)] if in_fila and solo_nomi(dato) else [[r] for r in dato])
    return [r for r in dato if isinstance(r, list)]


def solo_nomi(dato) -> bool:
    """«tabella»: ["Ditta", "Prezzo finito", "Valido fino"]: sono i nomi delle colonne, in fila, non tre righe. Con un'AI vera il foglio era nato con una colonna sola, «Ditta», e sotto «Prezzo finito» e
    «Valido fino»: da li' cinquantaquattro domande per riempirlo, e non c'e' riuscita (26/12/2026). Poche parole corte, senza numeri: una riga sola, e chi la legge dice che mancano i dati."""
    return (isinstance(dato, list) and 2 <= len(dato) <= 12 and all(isinstance(r, str) and 0 < len(r.strip()) <= 40 and "\n" not in r.strip() and not re.search(r"\d", r) for r in dato)
            and len({r.strip().lower() for r in dato}) == len(dato))


_TRA_DUE_VOCI = r"\s{0,3}(?:[,;]\s{0,3}(?:(?:e|ed|o|and|or|und|et|y)\s{1,3})?|\n\s{0,3}(?:[-•*]\s{0,3})?|(?:e|ed|o|and|or|und|et|y)\s{1,3})"
_PARLA_DI_COLONNE = re.compile(r"\b(?:colonn[ae]|intestazion[ei]|camp[oi]|columns?|headers?|headings?|fields?|spalten?|colonnes?|columnas?|colunas?)\b", _I)
# Parole che di solito sono il nome di una colonna, non una voce: «nome, cognome e telefono» lo dice anche chi vuole tre colonne
_DA_COLONNA = re.compile(r"\b(?:nom[ei]|cognom\w|nominativ\w|dat[ae]|giorn[oi]|mes[ei]|ann[oi]|or[ae]|orari\w?|import\w|prezz\w|cost[oi]|total\w|quantit\w|descrizion\w|not[ae]|telefon\w{0,3}|cellular\w|e-?mail|indirizz\w|citt[aà]|"
                         r"provinc\w{1,2}|ditt[ae]|aziend\w|negozi\w?|fornitor\w|client\w|categori\w|tip[oi]|stat[oi]|scadenz\w|valid\w{1,3}|codic\w|numer\w|articol\w|prodott\w|cors[oi]|person\w|et[aà]|ruol\w|iva|scont\w|sald\w|"
                         r"pagat\w|titol\w|autor\w|marc[ah]\w?|modell\w|targ[ah]\w?|misur\w|pes[oi]|unit[aà]|valor\w|luog\w{1,2}|"
                         r"names?|surname|dates?|days?|months?|years?|times?|hours?|amounts?|prices?|costs?|totals?|quantity|qty|description|notes?|phones?|address|city|company|shop|store|supplier|customers?|category|"
                         r"types?|status|due|codes?|numbers?|items?|products?|age|role|vat|discount|balance|paid|title|author|brand|model|weight|value|datum|preis|betrag|menge|prix|montant|fecha|precio|nombre)\b", _I)


def gia_dette(voci, chiesto) -> bool:
    """Le voci scritte in fila stanno gia' nella richiesta, una dopo l'altra («…con gli invitati alla cena: Anna, Marco, Luca e Sara»), anche con un titolo sopra: sono un elenco, non i nomi delle colonne.
    Se la richiesta parla di colonne, o una voce e' una parola da colonna («nome», «prezzo»), non si sa: False."""
    c = str(chiesto or "")[:6000]
    if not isinstance(voci, list) or not 2 <= len(voci) <= 12 or not all(isinstance(v, str) and 0 < len(v.strip()) <= 40 for v in voci):
        return False
    for sue in (voci, voci[1:]):
        if len(sue) > 1 and not any(_DA_COLONNA.search(v) for v in sue) and _in_vista(sue, c):
            return True
    return False


def _in_vista(voci, c: str) -> bool:
    """Dopo i due punti o su righe loro («con gli invitati: Anna, Marco»), fra parentesi, o tutte con la maiuscola: sono voci. «Con squadra, vittorie e sconfitte: Verdalba 7 e 2» sono colonne."""
    m = re.search(_TRA_DUE_VOCI.join(rf"(?<!\w)(?:(?:il|lo|la|i|gli|le)\s{{1,2}}|l['’])?{re.escape(v.strip())}(?!\w)" for v in voci), c, _I)
    if not m or _PARLA_DI_COLONNE.search(c[:m.start()]) or _PARLA_DI_COLONNE.search(c[m.end():m.end() + 25]) and not re.search(r"\bcolonna vuota", c, _I):   # «…e accanto una colonna vuota per segnare chi viene»: quelle di prima sono le voci
        return False
    return bool(re.search(r"(?:^|[:\n(])\s{0,3}(?:[-•*]\s{0,3})?$", c[:m.start()])) or all(re.search(rf"(?<!\w){re.escape(v.strip()[:1].upper() + v.strip()[1:])}(?!\w)", m[0]) for v in voci)


def parla_di_colonne(voci, chiesto) -> bool:
    """La richiesta dice «colonne», o almeno una di queste e' una parola da colonna: scritte in fila sono i nomi delle colonne."""
    return bool(_PARLA_DI_COLONNE.search(str(chiesto or "")[:6000])) or isinstance(voci, list) and any(isinstance(v, str) and _DA_COLONNA.search(v[:60]) for v in voci[:12])


def elenchi_in_fila(argomenti: dict, chiesto) -> dict:
    """«righe»: ["Anna", "Marco", "Luca"], e nella richiesta c'e' «gli invitati: Anna, Marco e Luca»: una voce per riga, in ogni foglio e in ogni tipo di file, prima che qualcuno le prenda per tre colonne."""
    if not isinstance(argomenti, dict):
        return argomenti
    una = lambda voci: [[v] for v in voci] if isinstance(voci, list) and all(isinstance(v, str) for v in voci) and gia_dette(voci, chiesto) else None  # noqa: E731
    fuori = dict(argomenti)
    if sue := una(_aperto(fuori.get("tabella"))):
        fuori["tabella"] = sue
    suoi = _aperto(fuori.get("fogli"))
    if isinstance(suoi, list) and any(isinstance(f, dict) and una(_aperto(f.get("righe"))) for f in suoi):
        fuori["fogli"] = [{**f, "righe": una(_aperto(f.get("righe"))) or f.get("righe")} if isinstance(f, dict) else f for f in suoi]
    return fuori


def fogli(dato, in_fila: bool = True) -> list[dict]:
    """[{"nome", "righe"}], qualunque cosa ci sia al posto di «fogli»."""
    dato = _aperto(dato)
    if isinstance(dato, str):
        dato = [{"righe": dato}]
    elif isinstance(dato, dict):
        dato = [{"righe": dato}] if _per_colonna(dato) else [dato] if _contenuto(dato) is not None or any(k in dato for k in (*_SOLO_RIGHE, *_COLONNE)) else [{"nome": k, "righe": v} for k, v in dato.items()]
    if not isinstance(dato, list) or not dato:
        return []
    if all(isinstance(r, (list, str)) for r in dato) or all(isinstance(r, dict) and not _per_colonna({k: v for k, v in r.items() if k not in _NOMI})
                                                                 and _contenuto(r) is None and not any(k in r for k in (*_SOLO_RIGHE, *_COLONNE)) for r in dato):
        dato = [{"righe": dato}]   # le righe messe direttamente al posto dei fogli
    fuori = []
    for f in dato:
        if not isinstance(f, dict):
            continue
        f = {k: _aperto(v) for k, v in f.items()}   # «righe»: "[[\"Persona\", \"Corso\"], …]", scritte come testo: tornava «servono le righe» (26/12/2026)
        colonne = {k: v for k, v in f.items() if k not in _NOMI}
        testa = next((f[k] for k in _COLONNE if _pieno(f.get(k))), None)
        if isinstance(testa, str):
            testa = next((_spezza(testa, s) for s in ("\t", "|", ";", ",") if s in testa), [testa])
        sue = righe(colonne if _per_colonna(colonne) else _contenuto(f), in_fila and not (isinstance(testa, list) and len(testa) == 1))   # «colonne»: ["Invitati"], e le voci in fila: la colonna e' una, le voci stanno sotto
        if isinstance(testa, list) and [str(x) for x in testa] != [str(x) for x in (sue[:1] or [[]])[0]]:
            sue = [testa, *sue]
        if sue:
            fuori.append({"nome": next((str(f[k]) for k in _NOMI if _pieno(f.get(k))), ""), "righe": sue})
    return fuori


def _a_parole(valore, punti: bool = False) -> str:
    if isinstance(valore, list):
        return "\n".join(("- " if punti else "") + _a_parole(v) for v in valore if _pieno(v))
    if isinstance(valore, dict):
        return "\n".join(f"{k}: {_a_parole(v)}" for k, v in valore.items() if _pieno(v))
    return "" if valore is None else str(valore)


def a_barre(v) -> str:
    """Delle righe ([[…], […]] o [{…}, {…}]) scritte come «| Nome | Punti |»: dentro a un capitolo diventano una tabella vera (documenti.py). "" = non sono righe di una tabella (2/1/2027)."""
    if not (isinstance(v, list) and len(v) >= 2 and (all(isinstance(r, (list, tuple)) for r in v) or all(isinstance(r, dict) for r in v))):
        return ""
    nomi = list(dict.fromkeys(str(k) for r in v for k in r)) if isinstance(v[0], dict) else None
    righe = [nomi, *([r.get(k) for k in nomi] for r in ({str(k): x for k, x in r.items()} for r in v))] if nomi else [list(r) for r in v]
    if max(map(len, righe)) < 2 or any(isinstance(x, (list, dict, tuple)) for r in righe for x in r):
        return ""
    dentro = lambda x: "" if x is None else " ".join(str(x).replace("|", "/").split())  # noqa: E731
    righe = [[dentro(x) for x in r] + [""] * (max(map(len, righe)) - len(r)) for r in righe]
    return "\n".join("| " + " | ".join(r) + " |" for r in (righe[0], ["---"] * len(righe[0]), *righe[1:]))


_BARRE = re.compile(r"\|(?:[^|\n]*+\|){2,40}")


def blocchi(testo: str) -> list[tuple[str, object]]:
    """Il testo di un capitolo diviso in («testo», parole) e («tabella», righe): «| Ada | 3 |» scritto riga sotto riga e' una tabella, e nel Word si vedevano le barrette (2/1/2027)."""
    fuori, sciolte, barre = [], [], []

    def chiudi():
        righe = [_spezza(r, "|") for r in barre if not _LINEA.match(r[:300])]
        if len(righe) >= 2 or righe and len(barre) >= 2:
            if sciolte:
                fuori.append(("testo", "\n".join(sciolte)))
                sciolte.clear()
            larga = max(map(len, righe))
            fuori.append(("tabella", [r + [""] * (larga - len(r)) for r in righe]))
        else:
            sciolte.extend(barre)
        barre.clear()
    for r in str(testo).split("\n"):
        if len(s := r.strip()) < 20_000 and s[:1] == "|" and (_BARRE.fullmatch(s) or _LINEA.match(s[:300])):
            barre.append(s)
            continue
        if barre:
            chiudi()
        sciolte.append(r)
    chiudi()
    if any(x.strip() for x in sciolte) or not fuori:
        fuori.append(("testo", "\n".join(sciolte)))
    return fuori


def parti(dato) -> list[dict]:
    """[{"titolo", "testo"}]: le parti di un documento, anche se sono un testo solo o hanno i nomi di un'altra lingua."""
    dato = _aperto(dato)
    fuori = []
    for s in dato if isinstance(dato, list) else [dato] if isinstance(dato, (str, dict)) and dato else []:
        if isinstance(s, dict):
            titolo = next((k for k in ("titolo", *_NOMI) if isinstance(s.get(k), str)), "")
            pezzi = [a_barre(s[k]) or _a_parole(s[k], k in _PUNTI) for k in dict.fromkeys((*_TESTI, *_PUNTI, *_SOLO_RIGHE)) if _pieno(s.get(k))]
            if not pezzi:
                pezzi = [_a_parole(v) for k, v in s.items() if k != titolo and _pieno(v)]
            fuori.append({"titolo": s.get(titolo) or "", "testo": "\n".join(pezzi)})
        elif isinstance(s, (str, int, float, list)):
            fuori.append({"titolo": "", "testo": _a_parole(s)})
    return fuori


def _schede(testo: str) -> dict:
    """«Data: 14/12/2026», «Negozio: Vivaio», «Importo: 132,75», una sotto l'altra: i dati di una riga sola."""
    voci = [r.strip() for r in testo.splitlines() if r.strip()]
    trovate = [m.groups() for r in voci if (m := _COPPIA.match(r))]
    return {k.strip(): v.strip().strip("*") for k, v in trovate} if len(trovate) > 1 and len(trovate) >= len(voci) - 1 else {}


_UNA_PERSONA = re.compile(r"[A-ZÀ-Þ][\w'’.-]*(?:\s[A-ZÀ-Þ][\w'’.-]*){1,3}")


def _a_giri(pezzi: list[dict]) -> list[dict]:
    """Una sezione per ogni casella: «Nome» Sonia, «Telefono» 333…, e poi «Nome» Ines, «Telefono»… I titoli che ricominciano sono le colonne, ogni giro e' una riga. [] = non e' cosi'.
    Sei curriculum erano finiti in un foglio con una colonna sola (25/12/2026)."""
    nomi, testi = [p["titolo"].strip().rstrip(":") for p in pezzi], [p["testo"].strip() for p in pezzi]
    if len(pezzi) < 4 or not all(nomi) or nomi.count(nomi[0]) < 2 or any("\n" in t or len(t) > 400 for t in testi):
        return []
    giri = []
    for n, t in zip(nomi, testi):
        if n == nomi[0]:
            giri.append({})
        if n in giri[-1]:
            return []
        giri[-1][n] = t
    return giri if all(len(g) > 1 for g in giri) or len(giri) > 2 and sum(len(g) > 1 for g in giri) >= len(giri) - 1 else []


_VOCE_IN_FILA = re.compile(r"(?:\A|(?<=[.;,\n])\s{1,4})[-•*]{0,2}\s{0,3}(?P<k>[^\W\d_][^:.;,\n]{1,40}?)\*{0,2}:\*{0,2}\s{1,3}")


def _voci_in_fila(pezzi: list[dict]) -> list[dict]:
    """«Argo» e sotto «Peso: 34 kg. Gatti: No, li rincorre.», tutto su una riga: le stesse voci in ogni parte vanno a capo. La prima parte puo' essere una presentazione.
    Cinque cani messi in un foglio diviso alle virgole, e di chi fosse ogni peso non c'era scritto (AI vera, 27/12/2026). [] = non e' cosi'."""
    for quali in (pezzi, pezzi[1:]):
        if len(quali) < 2 or not all(p["titolo"].strip() and len(p["testo"]) <= 600 for p in quali):
            continue
        nomi = [[m["k"].strip().lower() for m in _VOCE_IN_FILA.finditer(p["testo"])] for p in quali]
        sempre = set(nomi[0]).intersection(*nomi)
        if len(sempre) < 2 or any(n.count(k) > 1 for n in nomi for k in sempre):
            continue
        fuori = []
        for p in quali:
            tagli = [m for m in _VOCE_IN_FILA.finditer(p["testo"]) if m["k"].strip().lower() in sempre]
            if p["testo"][:tagli[0].start()].strip():
                break   # prima c'e' una frase, e non si butta via
            fuori.append({**p, "testo": "\n".join(f"{m['k'].strip()}: {' '.join(p['testo'][m.end():b.start() if b else len(p['testo'])].split()).rstrip('.;, ')}" for m, b in zip(tagli, [*tagli[1:], None]))})
        if len(fuori) == len(quali):
            return fuori
    return []


def _col_titolo(pezzi: list[dict]) -> list[dict]:
    """Una sezione per ogni persona o cosa: «Sonia Ferri», e sotto «Telefono: …», «Lavoro: …». Il titolo e' un dato anche lui, e va nella prima colonna: senza, non si sapeva di chi erano i telefoni."""
    schede = [_schede(p["testo"]) for p in pezzi]
    titoli = [p["titolo"].strip().rstrip(":") for p in pezzi]
    if len(pezzi) < 2 or not all(schede) or not all(titoli) or len({t.lower() for t in titoli}) < len(titoli) or any(t.lower() in (v.lower() for v in s.values()) for t, s in zip(titoli, schede)):
        return []
    if len({re.sub(r"[\d\W]+", "", t).lower() for t in titoli}) == 1:   # «Ricevuta 1», «Ricevuta 2»: li ha solo contati
        return []
    colonna = "Nome" if all(_UNA_PERSONA.fullmatch(t) for t in titoli) else "Voce"
    return [{colonna if colonna not in s else f"{colonna} ": t, **s} for t, s in zip(titoli, schede)] if len(set(schede[0]).intersection(*schede)) > 0 else []


def _riga_col_titolo(pezzi: list[dict]) -> list[list]:
    """La prima parte coi nomi delle colonne («Ditta\\tPrezzo\\tScadenza»), e poi una parte per riga: nel titolo la prima casella, nel testo le altre (AI vera, 27/12/2026)."""
    if len(pezzi) < 3 or any("\n" in p["testo"].strip() for p in pezzi) or not all(p["titolo"].strip() for p in pezzi[1:]):
        return []
    for sep in ("\t", "|", ";"):
        testa, corpo = _spezza(pezzi[0]["testo"].strip(), sep), [_spezza(p["testo"].strip(), sep) for p in pezzi[1:]]
        if len(testa) > 2 and all(testa) and all(len(c) == len(testa) - 1 for c in corpo):
            return [testa, *([p["titolo"].strip(), *c] for p, c in zip(pezzi[1:], corpo))]
    return []


def dalle_parti(dato, titolo: str = "") -> list[dict]:
    """I fogli di un Excel il cui contenuto e' arrivato come parti di un testo: le tabelle che ci sono, o una scheda per riga, o una voce per riga."""
    pezzi = parti(dato)
    if una := _a_giri(pezzi) or _col_titolo(pezzi) or _col_titolo(_voci_in_fila(pezzi)):   # prima di cercare le tabelle scritte: in «Importo: 132,75» la virgola non divide due colonne
        return [{"nome": titolo, "righe": righe(una)}]
    if una := _riga_col_titolo(pezzi):
        return [{"nome": titolo, "righe": una}]
    lette = [(p, dal_testo(p["testo"])) for p in pezzi]
    if any(r is None for _p, r in lette):
        return []   # una tabella con le virgole dei centesimi mescolate a quelle delle colonne: la rifa' chi sa che cosa c'e' dentro
    if trovati := [{"nome": p["titolo"] or titolo, "righe": r} for p, r in lette if r]:
        return trovati
    if len(pezzi) > 1 and (una := dal_testo("\n".join(p["testo"].strip() for p in pezzi if p["testo"].strip()))):   # ogni sezione e' una riga: la prima coi nomi, poi i dati (25/12/2026)
        return [{"nome": next((p["titolo"] for p in pezzi if p["titolo"]), titolo), "righe": una}]
    schede = [s for p in pezzi for blocco in re.split(r"\n\s{0,20}\n", p["testo"]) if (s := _schede(blocco))]
    if len(schede) > 1 and len(set(schede[0]).intersection(*schede)) > 1:
        return [{"nome": titolo, "righe": righe(schede)}]
    if len(schede) == 1:
        return [{"nome": titolo, "righe": [["Voce", "Valore"], *map(list, schede[0].items())]}]
    colonne = [[r.strip() for r in p["testo"].strip().splitlines()] for p in pezzi]
    if len(pezzi) > 1 and all(p["titolo"].strip() for p in pezzi) and len({p["titolo"].strip().lower() for p in pezzi}) == len(pezzi) and len({len(c) for c in colonne}) == 1 and len(colonne[0]) > 1 and all(
            len(r) <= 120 for c in colonne for r in c):   # ogni sezione e' una colonna: «Nome» con sotto i sei nomi, «Telefono» coi sei telefoni
        return [{"nome": titolo, "righe": [[p["titolo"].strip() for p in pezzi], *[[re.sub(r"^[-•*]\s{1,5}", "", c[i]) for c in colonne] for i in range(len(colonne[0]))]]}]
    voci = [re.sub(r"^(?:[-•*]|\d{1,3}[.)])\s{1,5}", "", r.strip()) for p in pezzi for r in p["testo"].splitlines() if r.strip()]
    return [{"nome": titolo, "righe": [[titolo or "Voce"], *[[v] for v in voci]]}] if len(voci) > 1 and all(len(v) <= 80 for v in voci) else []


_JSON_ROTTO = re.compile(r'\A\s{0,20}[\[{]\s{0,20}[\[{"]')


def colonne_storte(argomenti: dict, dai_documenti: bool) -> str:
    """Prima di sistemati(). Un Excel chiesto con una sezione per colonna, e le colonne non sono lunghe uguali («Persona» con quattro nomi, «Corso» con tre corsi, «Scadenza» con due date): quale casella va con
    quale non si sa, e usciva un foglio con una colonna sola, tre volte di fila (un'AI vera, 26/12/2026). O un elenco spedito come testo e rimasto a meta': nel foglio finivano le parentesi. "" = non e' cosi'.
    dai_documenti: il foglio si fa dai documenti letti. Se no una sezione per gruppo («Frutta», «Verdura») puo' essere quello che voleva."""
    if not isinstance(argomenti, dict) or _pieno(argomenti.get("fogli")) or _pieno(argomenti.get("tabella")) or not _pieno(argomenti.get("sezioni")):
        return ""
    sezioni = _coi_capi(_aperto(argomenti["sezioni"]))
    if isinstance(sezioni, str) and _JSON_ROTTO.match(sezioni[:200]) and re.search(r'"(?:titolo|testo|righe|nome|tabella|title|text|rows)"\s{0,5}:', sezioni[:4000]):
        return "NON CREATO: «sezioni» e' arrivato rotto, un elenco scritto come testo che non si chiude, e nel foglio sarebbero finite le parentesi. " + COME_SI_FA
    if not dai_documenti:
        return ""
    pezzi = parti(sezioni)[:40]
    colonne = [[r for r in p["testo"].strip().splitlines()[:500] if r.strip()] for p in pezzi]
    nomi = [p["titolo"].strip() for p in pezzi]
    if not 2 <= len(pezzi) <= 30 or not all(0 < len(n) <= 60 for n in nomi) or len({n.lower() for n in nomi}) != len(nomi):
        return ""
    if len({len(c) for c in colonne}) == 1 or max(map(len, colonne)) < 2 or any(len(r) > 120 for c in colonne for r in c):
        return ""
    quante = ", ".join(f"«{n[:40]}» {len(c)}" for n, c in zip(nomi, colonne))
    return f"NON CREATO: hai scritto una sezione per colonna, e non sono lunghe uguali ({quante}): cosi' non si sa quale casella va con quale. Un foglio si scrive una riga alla volta. " + COME_SI_FA


_DI_CREA_FILE = {"formato", "titolo", "sezioni", "tabella", "fogli", "in", "cartella", "file", "nome", "spiegazione"}
_CHE_COSA_C_E = {*_TESTI, *_PUNTI, *_RIGHE, *_COLONNE, "sezione", "sections", "section"}


def coi_titoli(a: dict) -> dict:
    """«tabella»: ["Ditta", "Prezzo", "Scade il"], e in «fogli» le righe senza la testata: i titoli si perdevano, e la prima ditta faceva da titolo (AI vera, 27/12/2026)."""
    testa, suoi = a.get("tabella"), a.get("fogli")
    if not isinstance(testa, list) or not 2 <= len(testa) <= 40 or not all(isinstance(c, str) and c.strip() and not re.fullmatch(r"[\d.,/ €%-]+", c.strip()) for c in testa) \
            or not isinstance(suoi, list) or len(suoi) != 1 or not isinstance(suoi[0], dict) or not isinstance(righe_ := suoi[0].get("righe"), list) or not righe_ or not all(isinstance(r, list) and len(r) == len(testa) for r in righe_):
        return a
    if not any(re.search(r"\d", str(c)) for c in righe_[0]):   # la prima riga puo' essere gia' la testata
        return a
    return {**{k: v for k, v in a.items() if k != "tabella"}, "fogli": [{**suoi[0], "righe": [list(testa), *righe_]}]}


def sistemati(argomenti: dict, excel: bool, in_fila: bool | None = None) -> dict:
    """I dati di crea_file, col contenuto rimesso al posto giusto se era sotto un altro nome («contenuto», «testo», «dati», «colonne»). Solo quei nomi, o una tabella vera sotto un nome
    qualunque: con «lingua: italiano» e «stile: formale», e il contenuto dimenticato, usciva una lettera con scritto «italiano, formale» (25/12/2026). Cosi' invece l'AI si accorge che manca. in_fila: come in righe(); se non si dice, vale solo per un Excel."""
    a = {k: v if k in ("titolo", "formato", "spiegazione", "file", "nome", "cartella", "in") else _coi_capi(_aperto(v)) for k, v in argomenti.items()}
    a = coi_titoli(a) if excel else a
    if excel and _pieno(a.get("sezioni")) and not _pieno(a.get("fogli")) and not _pieno(a.get("tabella")) and (suoi := dalle_parti(a["sezioni"], str(a.get("titolo") or ""))):
        return {**{k: v for k, v in a.items() if k != "sezioni"}, "fogli": suoi}   # le righe scritte come testo («Persona;Corso;Scadenza»): per controllarle e metterle in ordine servono come righe (26/12/2026)
    altri = {str(k): v for k, v in a.items() if k not in _DI_CREA_FILE and _pieno(v) and (str(k).lower() in _CHE_COSA_C_E or isinstance(v, list) and any(isinstance(x, (list, dict)) for x in v))}
    if not altri or any(_pieno(a.get(k)) for k in ("sezioni", "fogli")) or _pieno(a.get("tabella")) and not any(k in altri for k in _COLONNE):
        return a
    if not any(k.lower() in _CHE_COSA_C_E for k in altri) and (excel or not any(k in x for v in altri.values() for x in v if isinstance(x, dict) for k in (*_TESTI, *_PUNTI))):
        suoi = fogli([{"nome": k, "righe": v} for k, v in altri.items()])   # «ricevute»: [{"data": …, "negozio": …}, …]
        if suoi and (excel or len(suoi) == 1):
            return {**a, "fogli": suoi} if excel else {**a, "tabella": suoi[0]["righe"]}
    if excel or _pieno(a.get("tabella")):
        suoi = fogli([{"nome": str(a.get("titolo") or ""), **altri, **({"righe": a["tabella"]} if _pieno(a.get("tabella")) else {})}], excel if in_fila is None else in_fila)
        return {**a, "fogli": suoi} if excel and suoi else {**a, "tabella": suoi[0]["righe"]} if suoi else {**a, "sezioni": parti(list(altri.values()))}
    sue = [x for v in altri.values() if isinstance(v, list) and any(isinstance(y, dict) for y in v) for x in parti(v)]   # «contenuto»: [{"titolo": …, "testo": …}]
    resto = {k: v for k, v in altri.items() if not (isinstance(v, list) and any(isinstance(y, dict) for y in v))}
    return {**a, "sezioni": [*(parti([{"titolo": "", **resto}]) if resto else []), *sue]}


# ---- gli a capo scritti: «Cordiali saluti,\nEttore Salvi», con la barra e la enne che si leggevano nella lettera (26/12/2026)

_UN_PERCORSO = re.compile(r"(?<![A-Za-z])[A-Za-z]:\\|\\\\[A-Za-z0-9]|\b(?i:users|utenti|documenti|documents|desktop|downloads?|scaricati|immagini|pictures|programmi|windows)\\(?!n(?:[A-ZÀ-Ý0-9\s\\]|\Z))")
_UN_PROGRAMMA = re.compile(r"\\n[\"'`]|[\"'`]\\n|\\(?:frac|sqrt|begin|end|left|right|sum|int|cdot|alpha|beta|text)\b")
_SCRITTO = re.compile(r"[ \t]{0,3}(?:\\r)?\\n[ \t]{0,3}")
_FILE_DI_TESTO = re.compile(r"(?i)\.(?:txt|md|markdown|csv|docx?|odt|rtf|xlsx?|pptx?|pdf)\Z")
_COL_TESTO = {*_TESTI, *_RIGHE, *_PUNTI, "titolo", "sottotitolo", "sezioni", "fogli", "diapositive"}


def a_capo_veri(testo):
    """«saluti,\\nEttore» scritto con la barra e la enne torna un a capo. Se c'e' un percorso (C:\\nuova), un pezzo di programma o una formula resta com'e'."""
    if not isinstance(testo, str) or "\\n" not in testo or len(testo) > 200_000 or _UN_PERCORSO.search(testo) or _UN_PROGRAMMA.search(testo):
        return testo
    tutti = testo.count("\\n") > 1 and "\n" not in testo.strip()   # «latte\\npane\\nuova»: nemmeno un a capo vero

    def cambia(m):
        prima, dopo = testo[max(0, m.start() - 2):m.start()], testo[m.end():m.end() + 1]
        e_lui = tutti or not prima or not dopo or prima[-1] in ".,;:!?)»”…\n" or prima == "\\n" or dopo in "\\\n-•*–—(«“" or dopo.isupper() or dopo.isdigit() or m[0][-1] != "n"
        return "\n" if e_lui else m[0]
    nuovo = _SCRITTO.sub(cambia, testo)
    return re.sub(r"\n{3,}", "\n\n", nuovo) if nuovo != testo else testo


def _coi_capi(v, chiave="", livello=0):
    if isinstance(v, str):
        if "\\n" in v and chiave in (*_NOMI, "sottotitolo") and not _UN_PERCORSO.search(v[:400]):   # un titolo sta su una riga sola
            return " ".join(_SCRITTO.sub(" ", v[:400]).split())
        return a_capo_veri(v)
    if livello > 8 or not isinstance(v, (list, dict)):
        return v
    return [_coi_capi(x, "", livello + 1) for x in v] if isinstance(v, list) else {k: _coi_capi(x, k, livello + 1) for k, x in v.items()}


def a_capo(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Prima di scrivere un documento, una presentazione o un file di testo (ai_router._ripulito_prima). I file di programma non si toccano."""
    file = a.get("file")
    nomi = [str(x).strip() for x in (file if isinstance(file, list) else [file]) if x]
    if any("." in re.split(r"[\\/]", n)[-1] and not _FILE_DI_TESTO.search(n) for n in nomi):
        return a, "", ""
    return {k: _coi_capi(v, k) if k in _COL_TESTO else v for k, v in a.items()}, "", ""


# ---- un comando finito nel testo: nella lettera si leggeva «[{"titolo": "Oggetto", "testo": "Gentile centro…» (26/12/2026)

_COMINCIA = re.compile(r"\s{0,9}(?:```(?:json)?\s{0,3})?(?:crea_(?:file|presentazione)\s?\(\s{0,3})?")
_UN_COMANDO = re.compile(_COMINCIA.pattern + r"[\[{][\[{\s]{0,8}[\"'](?:titolo|testo|sezioni|formato|title|text|content|contenuto)[\"']\s{0,3}:")
_VUOLE_IL_CODICE = re.compile(r"\bAPI\b|(?i:\b(?:json|javascript|python|script|xml|html|sorgente|programmator[ei]|sviluppator[ei]|(?:esempi\w?|pezz[oi]|righe) di codice|code (?:sample|example|snippet)s?|developers?)\b)")
_UNA_VOCE = re.compile(r"\"(titolo|testo|title|text|content|contenuto)\"\s{0,3}:\s{0,3}\"")


def _voce_per_voce(t: str) -> tuple[list[dict], bool]:
    """Un comando che non si apre («…"testo": "Il corso "antincendio" va rifatto"}]», con le virgolette dentro alle virgolette): (le sue parti, c'e' tutto)."""
    voci, fuori, tutto = list(_UNA_VOCE.finditer(t))[:200], [], True
    tutto = not voci or not t[:voci[0].start()].strip(" \t\n,[{")
    for m, poi in zip(voci, [*voci[1:], None]):
        dentro = t[m.end():poi.start() if poi else len(t)].rstrip()
        coda = re.search(r"\"[\s,}\]\[{)`]{0,12}\Z", dentro)
        tutto = tutto and bool(coda) and not re.search(r"\"\s{0,3}[,}]\s{0,3}\{?\s{0,3}\"\w{2,20}\"\s{0,3}:", dentro) and (bool(poi) or "}" in coda[0])
        testo = (dentro[:coda.start()] if coda else dentro).replace("\\\"", "\"").replace("\\n", "\n")
        titolo = m[1] in ("titolo", "title")
        if titolo or not fuori or fuori[-1]["testo"]:
            fuori.append({"titolo": "", "testo": ""})
        fuori[-1]["titolo" if titolo else "testo"] = testo
    return [p for p in fuori if p["titolo"] or p["testo"]], tutto and bool(fuori)


def senza_comandi(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Prima di crea_file: se il testo di una parte e' a sua volta un comando valgono le parti scritte li' dentro. Se e' tagliato, o non si legge, una volta si chiede di rifarlo."""
    testo_di = lambda s: s if isinstance(s, str) else next((s[k] for k in _TESTI if isinstance(s.get(k), str)), "") if isinstance(s, dict) else ""  # noqa: E731
    parti_sue = a["sezioni"] if isinstance(a.get("sezioni"), list) else [a.get("sezioni")]
    if a.get("azione") or not any(_UN_COMANDO.match(testo_di(s)[:200]) for s in parti_sue):
        return a, "", ""
    from . import estranei, strumento_giusto
    if _VUOLE_IL_CODICE.search(estranei.intera(stato)[:20_000]):
        return a, "", ""
    fuori, cambiato = [], False
    for s in parti_sue:
        if not _UN_COMANDO.match((testo := testo_di(s))[:200]):
            fuori.append(s)
            continue
        dentro = re.sub(r"[)\s`]{1,9}\Z", "", testo[_COMINCIA.match(testo).end():])
        letto = strumento_giusto._scritto(dentro) if dentro[-1:] in "]}" else None
        if isinstance(letto, dict) and _pieno(letto.get("sezioni")):
            letto = letto["sezioni"]
        sue, tutto = ([p for p in parti(letto) if p["titolo"] or p["testo"]], True) if letto else _voce_per_voce(dentro)
        if (not sue or not tutto) and not stato.get("comando_nel_testo"):
            stato["comando_nel_testo"] = True
            return a, "", (f"NON CREATO ANCORA: in «sezioni» c'e' un comando scritto a meta', e nel documento si leggerebbe «{testo.strip()[:60]}…». Rifai la chiamata con «sezioni» fatto cosi': "
                           "[{\"titolo\": \"\", \"testo\": \"il testo intero\"}], e per una tabella {\"titolo\": \"\", \"tabella\": [[\"Nome\", \"Prezzo\"], [\"…\", \"…\"]]}, tutte le righe in un elenco solo; dentro al testo le virgolette « ».")
        if not sue:
            fuori.append(s)
            continue
        if isinstance(s, dict) and str(s.get("titolo") or "").strip() and not sue[0]["titolo"]:
            sue[0]["titolo"] = s["titolo"]
        fuori, cambiato = [*fuori, *sue], True
    return ({**a, "sezioni": fuori} if cambiato else a), "", ""


COME_SI_FA = ("Per un foglio Excel servono le righe. Rifai la chiamata cosi': «fogli»: [{\"nome\": \"Foglio 1\", \"righe\": [[\"Data\", \"Negozio\", \"Importo\"], [\"14/12/2026\", \"Vivaio Verdi\", 132.75]]}], "
              "con una lista per ogni riga: la prima coi nomi delle colonne, poi i dati veri, i numeri scritti come numeri.")
