"""Nel PDF c'e' scritto «Sarti: 1.650 euro», e nella risposta «Sarti: 2.040 euro» (1/1/2027).

Provando Jack con un'AI vera: il file l'aveva creato coi prezzi presi com'erano, poi aveva rifatto il conto, e quello giusto l'ha detto solo in chat. L'utente il foglio lo fa vedere a un altro, e li' il prezzo e' sbagliato.
Qui si guarda l'ultimo file creato in questa richiesta: per ogni riga della risposta con un nome e una sola cifra di soldi, la riga del file con quel nome deve avere la stessa cifra. Se ne ha un'altra, e quella della risposta
nel file non c'e' da nessuna parte, si chiede di rifare il file. Una volta sola. Due cifre diverse possono essere giuste tutte e due («35 al mese» e «420 all'anno», «900 euro» e «30 a testa», «prima 30», «risparmi 319», «circa 1.650»):
se una delle due righe dice una cosa cosi' e l'altra no, non si confrontano. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_SOLDI = re.compile(r"(?<![\w.,])(?:€\s?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:,\d{1,2})?)|(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:,\d{1,2})?)\s?(?:€|euro\b))(?!\d)", re.I)
_RIGA = re.compile(r"\s{0,6}(?:\||[-•*–]\s|\d{1,2}[.)]\s)")
_CORTE = frozenset("il lo la i gli le di del della dei un una e con per totale prezzo costo ditta impresa studio signor signora".split())

# ogni quanto, o per chi: puo' dirlo anche la riga sopra all'elenco, o il titolo della colonna
_OGNI_QUANTO = re.compile(r"\b(?:all'anno|l'anno|in un anno|ogni anno|annu\w+|al mese|ogni mese|mensil\w*|in un mese|a settimana|settimanal\w*|al giorno|giornalier\w|all'ora|orari[oa]|a notte|a testa|ciascun\w|ognun\w|(?:a|per) persona|cadaun\w|l'un[oa]|al (?:kg|chilo|metro|mq|litro|pezzo)|unitari\w|a year|per year|yearly|a month|per month|monthly|each|per person)\b")
# la cifra non e' il prezzo di quella cosa: e' una differenza, quello di prima, quello che manca, una cifra tonda
_UN_ALTRA_COSA = re.compile(r"\b(?:risparm\w+|differenz\w+|in (?:piu|meno)|di (?:piu|meno)|aument\w+|rincar\w+|ribass\w+|scont\w+|ridott\w|vecchi\w|prima|er[ao]|erano|costava\w*|pagav\w+|scors\w|precedent\w|ancora|rest[aio]\w{0,4}|rimane\w*|rimangono|manc\w+|dev[eio]\w{0,3}|devono|dovr\w+|avanz\w+|circa|quasi|intorno|sui|poco|meta|"
                            r"doppio|accont\w+|anticip\w+|caparra|cauzion\w+|rat[ae]|pagat\w|versat\w|dat[oaie]|senza|esclus\w|netto|lordo|imponibile|guadagn\w+|incass\w+|da (?:pagare|dare|avere|versare)|fino a|massim\w|minim\w|medi[ao]|budget|limite|piu iva|about|around|almost|save\w*|saving\w*|more|less|was|before|left|remaining|deposit|without|excluding)\b|~|≈|\+ ?iva|%")


def _soldi(t: str) -> list[float]:
    return [float((a or b).replace(".", "").replace(",", ".")) for a, b in _SOLDI.findall(t)]


def _righe_del_file(argomenti: dict) -> list[str]:
    """Il contenuto di crea_file, una riga per volta: le righe delle tabelle con le celle unite."""
    fuori: list[str] = []

    def dentro(x, fondo: int = 0) -> None:
        if fondo > 6 or len(fuori) > 3000:
            return
        if isinstance(x, str):
            fuori.extend(x[:60_000].split("\n"))
        elif isinstance(x, dict):
            if x and all(not isinstance(v, (list, dict)) for v in x.values()) and not {"testo", "titolo"} & set(x):
                fuori.append(" | ".join(map(str, x.values())))
            else:
                for v in x.values():
                    dentro(v, fondo + 1)
        elif isinstance(x, list):
            if x and all(not isinstance(v, (list, dict)) for v in x):
                fuori.append(" | ".join(map(str, x)))
            else:
                for v in x:
                    dentro(v, fondo + 1)
    for k in ("sezioni", "righe", "testo", "contenuto", "tabella", "fogli"):
        dentro(argomenti.get(k))
    return [r for r in fuori if r.strip()]


def l_ultimo(stato: dict) -> tuple[str, list[str]] | None:
    """(il titolo, le righe) dell'ultimo crea_file riuscito dopo l'ultima richiesta."""
    from .ragionamento import fallito
    esiti, trovato = {}, None
    for m in reversed(stato.get("messages") or []):
        if not isinstance(m, dict):
            continue
        if m.get("role") == "tool":
            esiti[m.get("tool_call_id")] = str(m.get("content") or "")
        for c in reversed(m.get("tool_calls") or []):
            f = (c or {}).get("function") or {}
            esito = esiti.get(c.get("id"), "") if isinstance(c, dict) else ""
            if f.get("name") != "crea_file" or " creato" not in esito[:80] or fallito("crea_file", esito):
                continue
            try:
                a = json.loads(f.get("arguments") or "{}", strict=False)
            except ValueError:
                return None
            if isinstance(a, dict):
                trovato = str(a.get("titolo") or a.get("nome") or "il file"), _righe_del_file(a)
                return trovato if trovato[1] else None
    return trovato


def _nome(riga: str) -> list[str]:
    """Le parole del nome con cui comincia una riga: «| **Nuova Tinta** | 1.969 euro |» → nuova, tinta."""
    r = re.sub(r"^\s*(?:\||[-•*–]\s|\d{1,2}[.)]\s)+\s*", "", re.sub(r"[*_`]", "", riga))
    testa = re.split(r"\s*(?:\||:|\s[–—-]\s|,|\()", r, maxsplit=1)[0]
    parole = [p for p in re.findall(r"[^\W\d_]{2,}", liscio(testa)) if p not in _CORTE]
    return parole if 1 <= len(parole) <= 5 and any(len(p) > 3 for p in parole) else []


_DIFFERENZE = re.compile(r"\b(?:risparm\w+|differenz\w+|scont\w+|aument\w+|rest[ao]\w{0,2}|manc\w+|acconti?|anticip[oi]|prezz[oi] (?:vecchi\w?|di prima)|prima (?:costava\w*|era\w*|del)|savings?|before)\b")


def _quali(r: str, regola) -> set[str]:
    return {" ".join(m[0].split()) for m in regola.finditer(liscio(r).replace("’", "'"))}


def manca(stato: dict, risposta) -> str:
    if stato.get("file_e_risposta") or not isinstance(risposta, str) or not (f := l_ultimo(stato)):
        return ""
    titolo, righe = f
    tutti = {x for r in righe for x in _soldi(r)}
    if not tutti:
        return ""
    # il nome sta davanti alla cifra, e non in mezzo a una lettera: «la gita di Pasqua con Sarti e Nuova Tinta costa 50 euro» non e' il prezzo di Nuova Tinta
    liscie, diversi = [(set(p), s, r) for r in righe if (s := _soldi(r)) and len(p := re.findall(r"[^\W\d_]{2,}", liscio(r[:_SOLDI.search(r).start()]))) <= 10], []
    nel_file, sopra, testata = {x for r in righe for x in _quali(r, _OGNI_QUANTO)}, "", ""
    for r in risposta[:20_000].split("\n"):
        if not _RIGA.match(r):
            sopra, testata = (re.split(r"[.!?;]\s", r.strip()[-300:])[-1] if r.strip() else sopra), ""   # «Ho aumentato del 10%. Adesso costano:»: conta l'ultima frase
            continue
        if r.lstrip()[:1] == "|" and not testata:
            testata = r
        if len(detti := set(_soldi(r))) != 1 or not (nome := _nome(r)) or (detto := next(iter(detti))) in tutti:
            continue
        sue = [(s, f) for p, s, f in liscie if set(nome) <= p]
        if len(sue) != 1 or len(set(sue[0][0])) != 1:
            continue
        sua, riga_del_file = sue[0][0][0], sue[0][1]
        ogni = _quali(f"{sopra}\n{testata}\n{r}", _OGNI_QUANTO)
        if ogni - nel_file or _quali(riga_del_file, _OGNI_QUANTO) - ogni or _quali(r, _UN_ALTRA_COSA) ^ _quali(riga_del_file, _UN_ALTRA_COSA) or _quali(f"{testata}\n{sopra}", _DIFFERENZE) or abs(detto - sua) < 1:
            continue
        diversi.append((" ".join(nome).title(), sua, detto))
    if not diversi or len(diversi) > 12:
        return ""
    stato["file_e_risposta"] = True
    bello = lambda v: f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".").removesuffix(",00")  # noqa: E731
    return (f"nel file che hai creato («{titolo[:80]}») e nella risposta ci sono due cifre diverse: " + "; ".join(f"{n}, nel file {bello(a)} euro e nella risposta {bello(b)}" for n, a, b in diversi)
            + ". Guarda nei documenti qual e' quella giusta. Se e' quella della risposta, rifai il file intero con crea_file, con lo stesso titolo e le cifre giuste (e in ordine, se l'utente l'ha chiesto); se e' quella del file, correggi la risposta")


# ---- la casella scritta nel foglio, e il conto detto nella risposta (2/1/2027: «Da pagare: 30» nel foglio delle prenotazioni, e «pagano 39 euro» nella risposta)
_DA_PAGARE = re.compile(r"\b(?:da (?:pagare|versare|incassare|dare)|dovut[oi]|total[ei]|conto|import[oi]|prezzo|quota|costo|euro|paga|pagano|spesa)\b|€")
_IN_TUTTO = re.compile(r"\b(?:total[ei]|in tutto|quanto (?:pag|dev|vien|spend|cost)\w+|pagano|da pagare|devono(?: dare| pagare)?|il conto)\b")
_DI_TUTTI = re.compile(r"\b(?:mese|mesi|anno|finora|fino a (?:oggi|ora|qui)|foglio|colonna|complessiv\w|cassa|saldo|incass\w+|elenco|lista|tutt[ie] (?:gli|le|i)|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b")


# Il conto e' quello di chi sta nella riga solo se la risposta lo fa vedere pezzo per pezzo, o se dice «pagano 39 euro» e la casella e' quella di quanto paga. «Il totale ora e' 1.450» e «la cena costa 480» sono altre cifre (2/1/2027)
_QUANTO_PAGA = re.compile(r"\b(?:da (?:pagare|versare)|dovut[oi]|total[ei]|conto|paga|pagano)\b")
_PAGA_LUI = re.compile(r"(?<!altri )(?<!altre )\b(?:pagano|paga|pagate|deve pagare|devono pagare|il conto (?:viene|e'?|fa|sono))\b(?! (?:tutti|il gruppo|gli altri))")


def _si_vede(detto: float, sua: float, dette: list[float], testo: str) -> bool:
    """I pezzi del conto stanno nella risposta: «24 € + 9 € + 6 €», «due adulti da 15 e un bambino da 6»."""
    pezzi = sorted({x for x in dette if abs(x - detto) > 0.005 and x > 0})[:10]
    volte = {1, *(int(x) for x in re.findall(r"(?<![\d.,])\d{1,2}(?![\d.,]*\d)", testo)), *(n for p, n in _QUANTI_SONO.items() if re.search(rf"\b{p}\b", testo))}
    volte = sorted(v for v in volte if 0 < v <= 60)[:10]
    somme = {(0.0, 0)}
    for x in pezzi:
        somme |= {(round(s + x * v, 2), q + 1) for s, q in somme for v in volte if s + x * v < detto + 0.005}
        if len(somme) > 4000:
            return False
    return any(q >= 2 and abs(s - detto) < 0.005 for s, q in somme)


# «deve ancora 150 euro», «con l'IVA sono 244», «con questo hai speso 42»: un'altra cifra, e non quella della riga
_NON_E_LA_RIGA = re.compile(r"\b(?:ancora|rest\w{1,5}|manc\w{1,5}|iva|sconto|con questo|con quest[ae]|adesso|ormai|hai speso|avete speso|abbiamo speso|ho speso|speso|conto corrente|banca|a testa|ciascun\w|l['’]uno|acconto|caparra|total[ei] (?:dell[ea]|de[il]|degli) \w+ (?:e|e'|sono|sale|arriva|diventa))\b")
_QUANTI_SONO = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "dodici": 12}


def _per_quanti(sua: float, detto: float, testo: str) -> bool:
    """«Quota 25», e «sono in quattro, in tutto fanno 100»: e' lo stesso conto."""
    volte = detto / sua if sua else 0
    return 2 <= volte <= 60 and abs(volte - round(volte)) < 1e-6 and round(volte) in {*(int(x) for x in re.findall(r"(?<![\d.,])\d{1,2}(?![\d.,]*\d)", testo)), *(n for p, n in _QUANTI_SONO.items() if re.search(rf"\b{p}\b", testo))}


def _numero(v) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    t = re.sub(r"[€\s]|euro", "", str(v or "").lower())
    return float(t.replace(".", "").replace(",", ".")) if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:,\d{1,2})?", t) else float(t) if re.fullmatch(r"\d{1,7}\.\d{1,2}", t) else None


def _scritte(stato: dict) -> list[tuple[str, str, float]]:
    """(il file, la colonna, la cifra): le caselle di soldi scritte coi pc_foglio riusciti di questa richiesta, le ultime per ogni colonna."""
    from .ragionamento import fallito
    esiti, fuori = {}, {}
    for m in reversed(stato.get("messages") or []):
        if not isinstance(m, dict):
            continue
        if m.get("role") == "tool":
            esiti[m.get("tool_call_id")] = str(m.get("content") or "")
        for c in reversed(m.get("tool_calls") or []):
            f = (c or {}).get("function") or {}
            if f.get("name") != "pc_foglio" or not (esito := esiti.get(c.get("id"))) or fallito("pc_foglio", esito) or esito.startswith("NON "):
                continue
            try:
                a = json.loads(f.get("arguments") or "{}", strict=False)
            except ValueError:
                continue
            if not isinstance(a, dict) or a.get("che") not in ("aggiungi", "compila", "scrivi"):
                continue
            file = str(a["file"][0] if isinstance(a.get("file"), list) and a["file"] else a.get("file") or "").strip('[]"\' ')   # «["Documenti/posti.xlsx"]» scritto come testo
            righe = [r for r in a.get("righe") or [] if isinstance(r, dict)] if isinstance(a.get("righe"), list) else []
            if len(righe) == 1:
                stato["riga_scritta"] = " ".join(f"{k} {v}" for k, v in righe[0].items())[:600]
            for col, v in [(k, v) for r in righe for k, v in r.items()] + ([(a.get("colonna"), a.get("valore"))] if a["che"] == "scrivi" else []):
                if _DA_PAGARE.search(liscio(str(col or ""))) and (n := _numero(v)) is not None:
                    fuori.setdefault((file, str(col)), []).append(n)
    return [(file, col, nn[0]) for (file, col), nn in fuori.items() if len(nn) == 1]


def una_cifra(stato: dict) -> bool:
    """In un foglio ha scritto una cifra sola da pagare: se il conto e' sbagliato va corretto anche li'."""
    return len(_scritte(stato)) == 1


def casella(stato: dict, risposta) -> str:
    """Una riga sola scritta nel foglio, con la sua cifra; e nella risposta il conto e' un altro."""
    if stato.get("casella_e_risposta") or not isinstance(risposta, str) or len(scritte := _scritte(stato)) != 1:
        return ""
    file, colonna, sua = scritte[0]
    dette = _soldi(risposta[:20_000])
    if not dette or any(abs(x - sua) < 0.01 for x in dette):
        return ""
    conti = {max(s) for r in re.split(r"\n|(?<=[.!?;])\s", risposta[:20_000]) if (s := _soldi(r)) and _IN_TUTTO.search(p := liscio(re.sub(r"[*_`]", "", r))) and not _DI_TUTTI.search(p) and not _NON_E_LA_RIGA.search(p)}
    if len(conti) != 1 or (detto := conti.pop()) != max(dette) or _per_quanti(sua, detto, liscio(f"{risposta[:3000]} {stato.get('riga_scritta') or ''}")):
        return ""
    frasi, numeri = liscio(re.sub(r"[*_`]", "", risposta[:20_000])), _soldi(risposta[:20_000]) + [float((x or y).replace(",", ".")) for x, y in re.findall(r"\bda (\d{1,4}(?:,\d{1,2})?)\b|(?<![\d.,])(\d{1,4},\d\d)(?![\d,])", risposta[:20_000])]
    if not _si_vede(detto, sua, numeri, frasi[:3000]) and not (_QUANTO_PAGA.search(liscio(colonna)) and _PAGA_LUI.search(frasi)):
        return ""
    stato["casella_e_risposta"] = True
    bello = lambda v: f"{v:.2f}".replace(".", ",").removesuffix(",00")  # noqa: E731
    nome = re.split(r"[\\/]", file)[-1][:80]
    return (f"nel foglio «{nome}», nella colonna «{colonna[:60]}», hai scritto {bello(sua)}, e nella risposta il conto e' {bello(detto)} euro. Rifai il conto coi prezzi e le regole che hai letto, e metti la cifra giusta "
            "in tutti e due: nel foglio correggi quella casella sola (che «scrivi»). Se sono due cose diverse lascia tutto com'e', e ripeti la risposta")
