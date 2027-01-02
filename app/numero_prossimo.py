"""«Il numero va avanti come faccio sempre»: il numero della fattura nuova (2/1/2027).

Una fattura del 4 gennaio 2027, e nella cartella la 18/2025, la 1/2026 e la 16/2026: con un'AI vera e' uscita la 17/2026. Con l'anno dentro al numero si riparte da 1, e le sue carte lo dicono: dopo la 18/2025 c'e' la 1/2026.
- leggi(testi): il numero scritto in cima a ogni documento, con l'anno e la data.
- nota(stato, chiesto, testi, oggi): quale tocca a quello nuovo, per l'AI.
- fermo(stato, a): sta per creare il documento con un numero che c'e' gia', o con l'anno sbagliato. Una volta sola; la stessa chiamata ripetuta passa.
Parla solo se ne vuole una NUOVA e il numero non l'ha detto lui, e solo se i numeri che ci sono si capiscono tutti: due serie, un file non letto, una fattura ricevuta fra le sue → zitto. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re
from collections import Counter

from . import dentro_i_documenti, nomi_da_esempio
from .quale_riga import liscio

_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_TIPI = {"fattura": r"fattur[ae]", "ricevuta": r"ricevut[ae]", "parcella": r"parcell[ae]", "preventivo": r"preventiv[oi]", "notula": r"notul[ae]"}
_TIPO = "(?:" + "|".join(_TIPI.values()) + ")"
_N = r"(?:n\.?\s?[°ºo]?\.?|nr\.?|num\.?|numero|#)"
_DATA = r"(?:(?P<g>\d{1,2})[°º]?\s{1,3}(?P<mese>" + "|".join(_MESI) + r")(?:\s{1,3}(?P<a>20\d\d))?|(?P<g2>\d{1,2})[/.-](?P<m2>\d{1,2})(?:[/.-](?P<a2>20\d\d|\d\d))?)(?![\d/])"
_UNA_DATA = re.compile(r"(?<![\d/.-])" + _DATA)

# ---- il numero scritto in cima al documento
_NUMERO = r"(?:(?P<anno_prima>20\d\d)\s?(?P<fra1>[/-])\s?(?P<n1>\d{1,5})|(?P<n2>\d{1,7})(?:\s?(?P<fra2>[/-])\s?(?P<anno_dopo>20\d\d|\d\d))?)(?![\d.,/-]*\d)(?!\s?[/-]?\s?(?:[a-z]\b|pa\b|bis\b|ter\b|euro|€|%|giorni|pezzi|kg))"
# «Livia Conti - Fattura n. 16/2026», «FATTURA ACCOMPAGNATORIA N° 16 DEL 4/12», «Fattura del 12/12/2026 n. 17», «Ricevuta di pagamento n. 5»
_IN_CIMA = re.compile(rf"\A(?:(?P<davanti>.{{2,60}}?)\s?[-–—:,]\s{{0,3}})?{_TIPO}(?:\s[a-z]{{2,16}}){{0,3}}?(?:\s(?:del|in data)\s[\d/.-]{{6,10}})?,?\s{{0,3}}(?P<segno>{_N})?\s{{0,2}}:?\s{{0,2}}{_NUMERO}")
_DA_SOLO = re.compile(rf"\A(?:{_N}\s{{0,2}}(?:(?:della |di )?{_TIPO})?|{_TIPO}\s{_N})\s{{0,2}}:?\s{{0,2}}{_NUMERO}(?:\s(?:del|data|in data|-)\b.{{0,40}}|\s[\d/.-]{{8,10}})?\Z")
_INTESTATA = re.compile(rf"\A(?:.{{2,60}}?\s?[-–—:,]\s{{0,3}})?{_TIPO}\b")
_PARLA_DI_UNA = re.compile(r"\b(?:oggetto|rif|riferimento|vs|vostra|causale|allegat\w|come da|relativ\w)\b")
_ALTRO_FOGLIO = re.compile(r"\A\W{0,4}(?:sollecit|elenco|lista|nota di|note di|contratt|gentil|egregi|cara?\b|dichiaraz|ordine|riepilog|registro|lettera|estratto|promemoria|accordo|disdett|reclam|quietanza)|\bpro\s?-?forma\b|\bnota di credito\b")

# ---- la richiesta: ne vuole una nuova
_NUOVA = re.compile(rf"\b(?:prepar(?:i|a|ami|are|armi|eresti)|fai|fa|fammi|facci|fare|farmi|faresti|scriv(?:i|imi|ermi|ere)|cre(?:a|i|ami|are)|compil(?:a|i|ami|are)|emett(?:i|ere|imi)|gener(?:a|i|ami|are)|butta(?:mi)? giu'?|serve|servono|occorre|occorrono|ci vuole)\s(?:anche\s|adesso\s|ora\s|subito\s|pure\s|gia'\s)?"
                     rf"(?:(?:la|una|un|il|le|i|due|tre|quattro|cinque|sei|altre|altri)\s(?:(?:nuov[aeio]|prossim[aeio]|solit[aeio]|altr[aeio]|due|tre|quattro|second[ao]|sua|mia|sue|mie)\s){{0,2}}|un'altra\s(?:nuova\s)?)(?P<tipo>{_TIPO})\b(?!\s(?:pro\s?-?forma|di credito|vuot|tipo\b|modello|piu'?\s|in bianco|finta|di prova|che (?:ho|abbiamo|mi ha|c'e'|sta)))")
_E_NUOVA = re.compile(r"\bnumer[oi]\b[^.?!\n]{0,30}\b(?:avanti|segu\w+|progressiv\w|prossim\w|giust\w|solit\w|success\w+|dopo|di fila|in fila)|\b(?:prossimo|giusto|solito) numero\b|"
                      r"\b(?:uguale|uguali|come|identic[ao]|simile|tale e quale)\b[^.?!\n]{0,30}\b(?:altr[aei]|solit\w|prima|scors\w|precedent\w|quell[aeio]|vecchi\w*|ultim[aei]|passat\w)\b|"
                      rf"\b(?:nuov[ao]|prossim[ao])\s{_TIPO}|{_TIPO}\s(?:(?:nuov[ao]|a|ad|per|di)\s)?(?:per|a|ad)\s(?:i|il|lo|la|le|gli|un|una|l')?\s?(?:lavor|traduzion|consulenz|lezion|ore\b|prestazion|intervent|cliente|ditta|signor|dottor|condomini|comune|scuola|riparazion|fornitur)|"
                      r"\d\s?(?:euro|€)|€\s?\d|\b(?:con (?:la )?data|la data|datat[ao])\b")
_A_QUALCUNO = re.compile(rf"(?i:{_TIPO}\s(?:nuova\s)?(?:a|ad|per))\s(?:il\s|la\s|lo\s|i\s|gli\s|le\s)?[A-ZÀ-Ý][a-zà-ý]+")
_E_UNA_VECCHIA = re.compile(rf"\b(?:corregg\w{{0,4}}|rifa\w{{0,4}}|rifare|ristamp\w+|traduc\w+|sistem\w{{1,3}}|modific\w+|aggiorn\w{{1,3}}|riscriv\w+|copia|copie|duplic\w+|convert\w+|scordat\w|dimenticat\w|saltat\w|persa|arretrat\w)\b|\b{_TIPO}\s[^.?!\n]{{0,40}}\bin (?:ingles|frances|tedesc|spagnol)")
_NUMERO_SUO = re.compile(rf"\b(?:la|il|alla|al|dal|dalla|numero|n\.|{_TIPO})\s(?:numero\s)?(?:dieci|undici|dodici|tredici|quattordici|quindici|sedici|diciassette|diciotto|diciannove|venti\w{{0,10}}|trent\w{{0,10}}|quarant\w{{0,10}}|cinquant\w{{0,10}}|sessant\w{{0,10}}|cento\w{{0,16}}|[a-z]{{3,16}}esim[ao])\b|\bsenza (?:il )?numero|\bnumero (?:lo metto|ce lo metto|lascial|lo scriv|in bianco|non )")
_SENZA_NUMERI_ALTRI = re.compile(r"(?:€\s?\d[\d.,]*|\d[\d.,]*\s?(?:euro|€|eur\b|%|ore?\b|giorn\w|mes[ei]\b|pezz\w|cartell\w|pagin\w|parole|battute|metri|mq|kg|person\w|lezion\w|nott[ei]|minuti|ann[oi]\b|stanz\w|x\s?\d)|\bvia [a-z' ]{2,40},? \d{1,4}|\biva (?:al |del )?\d{1,2}\b|\b20\d\d\b)")
_LA_SUA_DATA = re.compile(rf"(?:\bla data (?:e'?|sia|sara'?|deve essere|metti(?:la)?|dev'essere)|\bcon (?:la )?data(?: del(?:l')?| di)?|\bdatat[ao](?: al| del)?|\bmettila (?:al|con data|in data|del)|[,;(] ?data(?: del)?|\b{_TIPO} (?:del|in data|al|datata))\s{{1,3}}(?:(?:giorno|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)'?,?\s)?{_DATA}")
_NELLA_CARTELLA = (".docx", ".doc", ".pdf", ".odt", ".rtf", ".xml", ".p7m")
_TROPPO = 5000   # «Fattura n. 451277/2026»: e' una bolletta, non una delle sue


def _piano(t) -> str:
    return re.sub(r"[ \t\xa0|]+", " ", liscio(str(t or "")).replace("’", "'"))


def _che_tipo(t: str) -> str:
    return next((n for n, p in _TIPI.items() if re.search(rf"(?<![a-z]){p}(?![a-z])", t)), "")


def _giorno(m: re.Match | None, oggi: datetime.date | None = None) -> datetime.date | None:
    """La data trovata; senza l'anno, quella piu' vicina a oggi."""
    if not m:
        return None
    g, mese = int(m["g"] or m["g2"]), _MESI.index(m["mese"]) + 1 if m["mese"] else int(m["m2"])
    anno = m["a"] or m["a2"]
    anni = [int(anno) + (2000 if len(anno) == 2 else 0)] if anno else [oggi.year - 1, oggi.year, oggi.year + 1] if oggi else []
    possibili = []
    for a in anni:
        try:
            possibili.append(datetime.date(a, mese, g))
        except ValueError:
            continue
    return min(possibili, key=lambda x: abs((x - oggi).days) if oggi else 0) if possibili else None


def _la_data(righe: list[str]) -> datetime.date | None:
    """La data del documento: quella scritta accanto a «data», o sulla riga del numero; se no la prima, e solo se ce n'e' una sola."""
    for r in righe:
        if re.match(r"\W{0,3}data\b(?! (?:di )?(?:scadenz|consegn|nascit|ordin|inizi))", r) and (g := _giorno(_UNA_DATA.search(r[:120]))):
            return g
    tutte = [g for r in righe for m in _UNA_DATA.finditer(r[:200]) if (m["a"] or m["a2"]) and (g := _giorno(m))]
    return tutte[0] if len({g.year for g in tutte}) == 1 else None


def _in_cima(testo) -> dict | None:
    """Il numero del documento, nelle prime righe: {"tipo", "n", "anno", "data", "scritto", …}. "n": None = e' una fattura, e il suo numero non si capisce. None = e' un altro documento."""
    righe = [r for x in _piano(str(testo or "")[:3000]).split("\n") if (r := x.strip(" #*\t"))][:14]
    tipo, trovato = "", None
    for k, r in enumerate(righe):
        if _ALTRO_FOGLIO.search(r[:120]) and not trovato:
            return None
        r = r[:200]
        m = _IN_CIMA.match(r)
        if m and (_PARLA_DI_UNA.search(m["davanti"] or "") or not m["segno"] and not (m["anno_dopo"] or m["anno_prima"]) and len(r) > m.end() + 30):
            m = None
        if m:
            tipo = _che_tipo(r[len(m["davanti"] or ""):])
        elif tipo:
            m = _DA_SOLO.match(r)
        elif (s := _INTESTATA.match(r)) and not _PARLA_DI_UNA.search(r[:s.end()]) and len(r) < 90:
            tipo, m = _che_tipo(r), _DA_SOLO.match(r)
        if m:
            trovato = m
            break
    if not tipo:
        return None
    data, niente = _la_data(righe), {"tipo": tipo, "n": None, "anno": None, "data": None, "righe": righe}
    if not trovato:
        return niente
    scritto, anno = trovato["n1"] or trovato["n2"], trovato["anno_prima"] or trovato["anno_dopo"]
    anno = None if not anno else int(anno) + (2000 if len(anno) == 2 else 0)
    if anno and data and not 0 <= data.year - anno <= 1 or not int(scritto):   # «5/12» e' la quinta di dicembre
        return niente
    pezzo = trovato.string[trovato.start("anno_prima") if trovato["n1"] else trovato.start("n2"):trovato.end("n1") if trovato["n1"] else trovato.end("anno_dopo") if trovato["anno_dopo"] else trovato.end("n2")]
    return {"tipo": tipo, "n": int(scritto), "anno": anno, "data": data, "scritto": re.sub(r"\s", "", pezzo), "cifre": len(scritto) if scritto[0] == "0" else 0, "prima": bool(trovato["n1"]), "fra": trovato["fra1"] or trovato["fra2"] or "",
            "corto": bool(trovato["anno_dopo"]) and len(trovato["anno_dopo"]) == 2, "righe": righe}


def leggi(testi: dict) -> dict[str, dict]:
    return {str(d): x for d, t in list((testi or {}).items())[:200] if (x := _in_cima(t))}


def _le_sue(suoi: dict[str, dict]) -> dict[str, dict] | None:
    """Solo quelle che ha fatto lui: in cima hanno tutte la stessa riga («Livia Conti, traduttrice»), e la fattura dell'idraulico no. None = non si capisce di chi sono."""
    if len(suoi) < 2:
        return suoi
    di_chi = {d: {re.sub(r"\A(?:da|emittente|fornitore|mittente)\s?:\s?", "", r) for r in x["righe"][:10] if len(re.findall(r"[a-z]{2,}", r)) > 1 and not re.match(r"(?:a|cliente|spett|data|total|pagament|operazion|destinatari|intestat\w)\b", r) and not re.search(rf"\b{_TIPO}\b", r)} for d, x in suoi.items()}
    quante = Counter(r for rr in di_chi.values() for r in rr)
    if not quante:
        return suoi
    n = max(quante.values())
    if n == len(suoi):
        return suoi
    if n < 2:
        return None
    fuori = []
    for riga in sorted(r for r, q in quante.items() if q == n):   # il nome, la via e il mestiere stanno in tutte: a parita' ne prendeva una a caso, e una volta si' e una no il numero non lo diceva (2/1/2027)
        mie, nome = {d: x for d, x in suoi.items() if riga in di_chi[d]}, " ".join(re.findall(r"[a-z]{2,}", riga)[:2])
        # una senza la sua riga: e' di un altro solo se il cliente e' lui
        if all(d in mie or any(re.match(r"(?:a|cliente|spett\S*|destinatari\w|intestat\w \w|intestatari\w)\b", r) and nome in r for r in x["righe"]) for d, x in suoi.items()) and mie not in fuori:
            fuori.append(mie)
    return fuori[0] if len(fuori) == 1 else None


def _cartella(d: str) -> str:
    return re.sub(r"[\\/]?[^\\/]*$", "", str(d)).replace("\\", "/").rstrip("/").lower()


def _le_altre(stato: dict, letti: dict[str, dict], tipo: str, prima: bool) -> dict[str, dict] | None:
    """Quelle della stessa cartella che non sono state lette: il numero sta nel nome del file («fattura 16-2026.docx»). None = ce n'e' una che non si capisce, o la cartella non e' stata guardata tutta."""
    stesso = lambda d, c: d == c or d.endswith("/" + c) or c.endswith("/" + d)  # noqa: E731
    dove = {_cartella(d) for d, x in letti.items() if x["tipo"] == tipo}
    gia = {re.split(r"[\\/]", str(d))[-1].lower() for d in (*letti, *(stato.get("documenti_letti") or ()), *(stato.get("letti_ora") or ()))}
    altro_nel_nome = lambda x: [p for p in re.findall(r"[a-z]{3,}", _piano(re.sub(r"\.\w{2,5}$", "", x))) if not re.fullmatch(_TIPO, p) and p not in _MESI]  # noqa: E731
    col_nome = all(altro_nel_nome(re.split(r"[\\/]", d)[-1]) for d, x in letti.items() if x["tipo"] == tipo)   # anche quelle lette hanno un nome in piu' («fattura 3-2026 Verdolini»)
    fuori, viste = {}, set()
    for testo in stato.get("letti_pc") or ():
        cartella, file = nomi_da_esempio.nell_elenco(str(testo))
        c = cartella.replace("\\", "/").rstrip("/").lower()
        if not file or not c or not (qui := next((d for d in dove if stesso(d, c)), None)):
            continue
        viste.add(qui)
        for f in file:
            nome = re.sub(r"[_\s]+", " ", _piano(re.sub(r"\.\w{2,5}$", "", f)))
            if f.lower() in gia or not f.lower().endswith(_NELLA_CARTELLA) or re.search(r"\bpro\s?-?forma|\bdi credito|\bbozza|\bcopia|\bmodello|\bsollecit|\belenco|\baccordo|\bcontratt", nome):
                continue
            suo = _che_tipo(nome)
            if suo and suo != tipo or not suo and _che_tipo(qui) != tipo and not re.search(r"\b(?:fatt?|ft|ric|prev|parc)\b", nome):
                continue
            n = re.search(r"(?<!\d)(?P<a1>20\d\d) ?[-/.] ?(?P<n1>\d{1,4})(?!\d)|(?<!\d)(?P<n2>\d{1,4}) ?[-/.] ?(?P<a2>20\d\d)(?!\d)", nome)
            if not suo or not n or len(re.findall(r"\d+", nome)) != 2 or n["n1"] and not prima or altro_nel_nome(nome) and not col_nome:   # «fattura Verdolini.pdf», «fattura 04-12-2026», «fattura telefono 11-2026»: il numero non si sa, o non e' una delle sue
                return None
            fuori[f] = {"tipo": tipo, "n": int(n["n1"] or n["n2"]), "anno": int(n["a1"] or n["a2"]), "data": None, "scritto": f"{n['n1'] or n['n2']}/{n['a1'] or n['a2']}"}
    for m in stato.get("messages") or ():   # «leggi» della cartella intera: le ha lette tutte
        for k in (m.get("tool_calls") or ()) if isinstance(m, dict) else ():
            try:
                a = json.loads(((k or {}).get("function") or {}).get("arguments") or "{}", strict=False)
            except (ValueError, TypeError, AttributeError):
                continue
            if isinstance(a, dict) and a.get("azione") == "leggi" and isinstance(a.get("cartella"), str) and a.get("file") in (None, "", "*", [], ["*"]):
                viste |= {d for d in dove if stesso(d, a["cartella"].replace("\\", "/").rstrip("/").lower())}
            if isinstance(a, dict) and a.get("azione") == "leggi":   # «file: [accordo, Documenti/fatture]»: la cartella detta fra i file si legge tutta (2/1/2027)
                viste |= {d for d in dove for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") if isinstance(a.get("file"), list) else []) if isinstance(f, str) and f.strip() and stesso(d, f.replace("\\", "/").strip().rstrip("/*").rstrip("/").lower())}
    return fuori if dove and dove <= viste else None


def _scrivi(come: dict, n: int, anno: int | None) -> str:
    """Il numero nuovo scritto come gli altri: «17/2026», «2026-017», «17/26»."""
    cifra = str(n).zfill(come["cifre"]) if come["cifre"] else str(n)
    if come["anno"] is None or anno is None:
        return cifra
    a = f"{anno % 100:02d}" if come["corto"] else str(anno)
    return f"{a}{come['fra']}{cifra}" if come["prima"] else f"{cifra}{come['fra']}{a}"


def prossimo(suoi: dict[str, dict], anno: int) -> dict | None:
    """Quale numero tocca in quell'anno: {"n", "scritto", "perche", "sicuro", "come"}. None = non si capisce."""
    vere = [x for x in suoi.values() if "prima" in x]   # lette davvero: come si scrive il numero lo dicono loro
    if not vere or len({(x["anno"] is None, x["prima"]) for x in vere}) > 1 or any(x["n"] is None or x["n"] > _TROPPO or (x["anno"] is None) != (vere[0]["anno"] is None) for x in suoi.values()):
        return None
    per_anno: dict[int, dict[int, dict]] = {}
    for d, x in suoi.items():
        a = x["anno"] or (x["data"].year if x["data"] else None)
        if a is None:
            return None
        per_anno.setdefault(a, {}).setdefault(x["n"], {**x, "file": re.split(r"[\\/]", d)[-1]})
    anni, con_l_anno = sorted(per_anno), vere[0]["anno"] is not None
    if anno < anni[-1]:
        if anno not in per_anno or not con_l_anno:
            return None
    come = {**max(vere, key=lambda x: (x["anno"] or 0, x["n"])), "cifre": max(x["cifre"] for x in vere)}
    fatto = lambda n, perche, sicuro=True: {"n": n, "scritto": _scrivi(come, n, anno), "perche": perche, "sicuro": sicuro, "come": come}  # noqa: E731
    if anno in per_anno:
        u = per_anno[anno][max(per_anno[anno])]
        return fatto(u["n"] + 1, f"l'ultima del {anno} che c'e' e' la {u['scritto']} («{u['file']}»)")
    salti = [(p, q, max(per_anno[p]), min(per_anno[q])) for p, q in zip(anni, anni[1:])]
    ripartono = [s for s in salti if s[3] <= s[2]]
    seguono = [s for s in salti if s[3] == s[2] + 1 or s[3] > s[2] and not con_l_anno and (g := per_anno[s[1]][s[3]]["data"]) and g.month < 3]   # la 119 di gennaio dopo la 118 di dicembre
    if ripartono and not seguono:
        p, q, ultimo, primo = ripartono[-1]
        detta = lambda a, n: f"la {per_anno[a][n]['scritto']}" + ("" if con_l_anno else f" del {a}")  # noqa: E731
        return fatto(1, f"del {anno} non ce n'e' ancora nessuna, e coi numeri riparte da 1 ogni anno (dopo {detta(p, ultimo)} c'e' {detta(q, primo)})")
    if seguono and not ripartono:
        tutti = max(n for nn in per_anno.values() for n in nn)
        return fatto(tutti + 1, f"i numeri vanno avanti anche quando cambia l'anno, e l'ultima che c'e' e' la {tutti}")
    if con_l_anno and not seguono:   # l'anno sta nel numero, e di anni se ne vede uno solo: quasi sempre si riparte, ma lo sa lui
        return fatto(1, f"del {anno} non ce n'e' ancora nessuna, e con l'anno nel numero di solito si riparte da 1 (l'ultima che c'e' e' la {per_anno[anni[-1]][max(per_anno[anni[-1]])]['scritto']})", False)
    return None


# «Che numero devo mettere sulla prossima fattura?», «qual e' l'ultimo numero di ricevuta che ho fatto?» (2/1/2027)
_CHE_NUMERO = re.compile(rf"\b(?:che|quale|qual e'?)\s(?:il\s|l')?(?P<quale>prossimo\s|ultimo\s)?numero\b(?!\s(?:di\s)?(?:telefon|cellular|civic|cont|partit|ordin))(?P<fra>[^.?!\n]{{0,60}}?)\b(?P<tipo>{_TIPO})\b")
_COL_SEGUENTE = re.compile(r"\bnumero (?:success\w+|seguente|che (?:viene|segue) ?(?:dopo)?|prossimo|nuovo)\b")
_COME_LA = re.compile(rf"\b(?:uguale|uguali|come|identic[ao]|simile)\s(?:a\s|al\s|alla\s|all'|la\s|il\s)(?:(?:{_TIPO}|n\.|numero)\s){{0,2}}\d{{1,5}}(?:\s?[/-]\s?\d{{2,4}})?\b")


def vuole(chiesto) -> str:
    """Il tipo di documento NUOVO che vuole, col numero da trovare. "" = non ne vuole uno nuovo, o il numero l'ha detto lui."""
    c = _piano(str(chiesto or "")[:6000])
    if (q := _CHE_NUMERO.search(c)) and (q["quale"] or re.search(r"\b(?:prossim|nuov|ultim|mett|dare\b|do\b|tocca|scriv|us[ao]\w{0,3}\b)", q["fra"])) and not re.search(r"\d", _UNA_DATA.sub(" ", q[0])):
        return _che_tipo(q["tipo"])
    if _COL_SEGUENTE.search(c):   # «uguale alla 12, ma col numero successivo»: il 12 non e' il numero che vuole
        c = _COME_LA.sub(" come l'altra ", c)
    m = _NUOVA.search(c)
    if not m or not (_E_NUOVA.search(c) or _A_QUALCUNO.search(str(chiesto)[:6000])) or _E_UNA_VECCHIA.search(c) or _NUMERO_SUO.search(c) or re.search(r"\d", _SENZA_NUMERI_ALTRI.sub(" ", _UNA_DATA.sub(" ", c))):
        return ""
    return _che_tipo(m["tipo"])


def nota(stato: dict, chiesto, testi: dict, oggi: datetime.date) -> str:
    """Quale numero tocca a quella nuova, detto all'AI insieme ai documenti letti."""
    if not (tipo := vuole(chiesto)):
        return ""
    stato["letti_ora"] = [str(d) for d in testi or ()]
    letti = {d: x for d, x in leggi({**dentro_i_documenti.interi(stato), **(testi or {})}).items() if x["tipo"] == tipo}
    if not letti or any(x["n"] is None for x in letti.values()) or (suoi := _le_sue(letti)) is None:
        return ""
    altre = _le_altre(stato, letti, tipo, any(x["prima"] for x in suoi.values()))
    if altre is None:   # ne ha letta una sola, e nella cartella ce ne possono essere altre venti
        return ""
    suoi = {**suoi, **altre}
    giorni = {g.year: g for m in _LA_SUA_DATA.finditer(_piano(str(chiesto)[:6000])) if (g := _giorno(m, oggi))} or {oggi.year: oggi}
    quali = [(g, p) for _a, g in sorted(giorni.items()) if (p := prossimo(suoi, g.year))]
    detto = "; ".join(f"con la data {'di oggi' if g == oggi else f'del {g.day} {_MESI[g.month - 1]} {g.year}'} tocca alla n. {p['scritto']}: {p['perche']}" for g, p in quali)
    if not quali or (stato.get("numero_prossimo") or {}).get("detto") == detto:
        return ""
    stato["numero_prossimo"] = {"tipo": tipo, "anno": quali[-1][0].year, "suoi": suoi, "detto": detto}
    return (f"\n\nIL NUMERO PER LA NUOVA ({tipo}), gia' guardato nei documenti dell'utente: {detto}." + ("" if all(p["sicuro"] for _g, p in quali) else " Nella risposta digli che sei ripartito da 1 perche' e' la prima dell'anno, cosi' se lui fa in un altro modo te lo dice.")
            + " Se ne fai piu' d'una, le altre vanno di seguito. Lo stesso numero va nel titolo, nel testo e nel nome del file.")


def fermo(stato: dict, a: dict) -> str:
    """Sta per creare quella nuova col numero di una che c'e' gia', o con l'anno sbagliato: gli si dice quello giusto. Una volta sola."""
    p = stato.get("numero_prossimo")
    if not p or not isinstance(a, dict) or p.get("fermata") or not isinstance(a.get("titolo"), str) or _che_tipo(_piano(a["titolo"][:200])) != p["tipo"]:   # un sollecito, un elenco, una nota di credito: parlano di quelle vecchie
        return ""
    righe = [a["titolo"]]
    for s in (a.get("sezioni") if isinstance(a.get("sezioni"), list) else [])[:4]:
        righe += [str(s.get("titolo") or ""), str(s.get("testo") or "")[:1500]] if isinstance(s, dict) else []
    suo = _in_cima("\n".join(righe))
    if not suo or suo["n"] is None or suo["tipo"] != p["tipo"]:
        return ""
    anno = suo["data"].year if suo["data"] else suo["anno"] or p["anno"]
    giusto, fatti = prossimo(p["suoi"], anno), stato.setdefault("numeri_fatti", {}).setdefault(anno, [])
    if not giusto or not giusto["sicuro"]:
        return ""
    gia = next((d for d, x in p["suoi"].items() if x["n"] == suo["n"] and (x["anno"] or (x["data"].year if x["data"] else None)) == (suo["anno"] or anno)), "")
    libero = giusto["n"] + len(set(fatti))
    if suo["n"] in fatti or not gia and suo["anno"] in (None, anno) and giusto["n"] <= suo["n"] <= giusto["n"] + 30:
        fatti.append(suo["n"])
        return ""
    p["fermata"] = True
    return (f"NON CREATO ANCORA: il numero non e' quello. Hai scritto la n. {suo['scritto']}" + (f", che c'e' gia' («{re.split(r'[\\/]', gia)[-1]}»)" if gia else "") + f", e con una data del {anno} tocca alla n. {_scrivi(giusto['come'], libero, anno)}: {giusto['perche']}. "
            "Rifai la stessa chiamata col numero giusto, nel titolo, nel testo e nel nome del file. Se l'utente vuole proprio questo numero, o una copia di quella che c'e', ripeti la chiamata com'era.")
