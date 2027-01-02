"""«Dai nomi dei file non si capisce di chi sono: rinominali con cognome e nome, e fammi un foglio coi telefoni» (25/12/2026).

Provando Jack con un'AI vera: sei curriculum, ne ha aperti due e si e' fermato li'. Gli altri quattro sono diventati «Curriculum_documento.pdf», nel foglio c'erano due righe su sei, e la lettera e'
andata a chi non poteva cominciare per primo. Quando la risposta sta scritta DENTRO ai file:
- i documenti di quella cartella li apre l'app, tutti insieme, appena Jack ne guarda l'elenco;
- un file non prende un nome che dentro non c'e' scritto (o che sta scritto in un altro);
- nel foglio ci devono essere tutti;
- «chi puo' cominciare prima di tutti»: le date trovate dentro sono gia' in ordine.
Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import alle_italiano, nomi_da_esempio, scritte_foto
from .quale_riga import liscio

QUANTI, _TESTO, _SI = 12, 6000, re.IGNORECASE
_CAMPI = (r"(?:cognom\w*|nom[ei]\b|nominativ\w*|telefon\w*|cellular\w*|numer[oi]\b|mail\b|e-mail\b|email\b|indirizz\w*|dat[ae]\b|scadenz\w*|import[oi]\b|prezz\w*|total[ei]\b|quant\w*|allergi\w*|intestatari\w*|fornitor\w*|mittent\w*|titol[oi]\b|"
          r"surnames?\b|names?\b|phones?\b|numbers?\b|address\w*|dates?\b|amounts?\b|prices?\b|totals?\b|titles?\b|suppliers?\b|nachname\w*|namen?\b|datum\b|beträge?\b|betrag\b|preise?\b|summen?\b|lieferant\w*|"
          r"noms?\b|prénoms?\b|adresses?\b|téléphone\w*|montants?\b|prix\b|titres?\b|apellid\w*|nombres?\b|teléfono\w*|direcci\w*|fechas?\b|importes?\b|precios?\b|títulos?\b|sobrenom\w*|endereç\w*|valor\w*|preços?\b)")
_COL = r"(?:con|col|coi|with|by|mit|nach|avec|par|com|por)"
_DA_DENTRO = re.compile(rf"\b(?:rinomin|dai loro nom|dagli un nome|rename|umbenenn|benenn|renomm|renombr|renome)\w*\b[^.\n]{{0,60}}\b{_COL}\b[^.\n]{{0,30}}\b{_CAMPI}", _SI)
_NON_SI_CAPISCE = re.compile(r"\bnon (?:si )?(?:capisc|ved|cap)\w* (?:di chi|che cosa|cosa|cos['’]|niente|quale|a chi)|\bnom[ei]\b[^.\n]{0,40}\bnon (?:si capisce|dic\w+|vogliono dire)|\b(?:can['’]?t|cannot) tell\b|"
                             r"\bnicht (?:zu )?(?:erkenn|seh|ersichtlich)\w*|\bon (?:ne )?(?:sait|comprend|voit) pas\b|\bno se (?:sabe|entiende|ve)\b|\bn[ãa]o (?:d[áa] para saber|se (?:sabe|entende|percebe))\b", _SI)
_LEGGERE = re.compile(r"\b(?:legg(?:i|ili|ile|ere|erli|erle|imi|iti|ete)|guarda(?:ci)? dentro|c['’](?:è|e['’]?|era) scritt\w*|scritt[oiae] (?:dentro|nei|nelle|nel|nella)|riassum\w+|riassunt\w+|confront\w+|read\b|what (?:it|they) sa(?:ys|y)|"
                      r"summari[sz]e|compare|lies\b|lesen|zusammenfass\w*|vergleich\w*|lire\b|lisez|résum\w+|comparez?|leer\b|léel\w+|resum\w+|compara\w*|ler\b|leia)", _SI)
_TABELLA = re.compile(rf"\b(?:foglio|tabell\w*|elenco|lista|riepilog\w*|schema|spreadsheet|table|list|sheet|summary|tabelle|liste|übersicht|tableau|récapitulatif|hoja|tabla|lista|resumen|planilha|tabela)\b[^.\n]{{0,50}}\b{_COL}\b[^.\n]{{0,60}}\b{_CAMPI}", _SI)
_QUANTO = re.compile(r"\b(?:quanto|quanti|quante|totale|somma\w*|how much|how many|total|sum|wie ?viel\w*|summe|combien|somme|cu[áa]nt\w*|suma|soma)\b", _SI)
_CARTE = re.compile(r"\b(?:bollett\w*|fattur\w*|ricevut\w*|scontrin\w*|bust[ae] paga|preventiv\w*|boll[ae]\b|contratt\w*|modul[oi]\b|curricul\w*|cv\b|receipts?|invoices?|bills?|contracts?|forms?|rechnung\w*|quittung\w*|verträge?|factur\w*|reçus?|contrats?|"
                    r"recib\w*|contrat\w*|fatur\w*)", _SI)
_TUTTI = re.compile(r"\b(?:tutt[iae]|ognun[oa]|ogni|ciascun\w*|all|each|every(?:one)?|alle[nr]?|jede[nrms]?|tous|toutes|chaque|chacun\w*|todos|todas|cada)\b", _SI)
_CIFRE = dict(zip("due tre quattro cinque sei sette otto nove dieci undici dodici".split(), range(2, 13))) | dict(zip("two three four five six seven eight nine ten eleven twelve".split(), range(2, 13))) | dict(
    zip("zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split(), range(2, 13))) | dict(zip("deux trois quatre cinq six sept huit neuf dix onze douze".split(), range(2, 13))) | dict(
    zip("dos tres cuatro cinco seis siete ocho nueve diez once doce".split(), range(2, 13)))
_PRIMA_O_DOPO = re.compile(r"\b(?:prima di tutt[iae]|per prim[oaie]|prima possibile|al pi[uù] presto|pi[uù] (?:vicin|vecchi|recent|nuov|antic|lontan)\w*|scad\w+ (?:per )?prim[ao]|(?:l['’])?ultim[oaie]|soonest|earliest|latest|oldest|newest|most recent|first|"
                           r"(?:am )?frühest\w*|spätest\w*|neuest\w*|ältest\w*|zuerst|l[ea] plus (?:tôt|récente?|ancienne?|proche)|en premier|cuanto antes|m[áa]s (?:reciente|antigu\w*|pronto|cercan\w*)|primero|mais (?:cedo|recente|antig\w*|próxim\w*)|primeiro)\b", _SI)
_SUBITO = re.compile(r"\b(?:subito|immediata(?:mente)?|immediately|right away|sofort|immédiat\w*|tout de suite|inmediat\w*|imediat\w*)\b", _SI)
_LEGGIBILI = ("txt", "md", "rtf", "doc", "docx", "docm", "odt", "pdf", "csv", "xls", "xlsx", "xlsm", "ods", "html", "htm", "eml", "xml")
_UN_LETTO = re.compile(r"^«([^»\n]{1,300}\.\w{1,5})»(?: \[[^\n]{0,300}\])?\n", re.MULTILINE)
_CODE = re.compile(r"\n\n(?:\(Testo scritto da altri|NON letti \d|\(Dall'app)")   # sotto al testo ci sono le note di Jack: ripetono le righe private, e non le ha scritte l'utente


def serve(chiesto) -> bool:
    """La risposta sta scritta dentro ai file: dai nomi non si puo' sapere."""
    c = str(chiesto or "")[:6000]
    return bool(rinomina_da_dentro(c) or _NON_SI_CAPISCE.search(c) or _LEGGERE.search(c) or _TABELLA.search(c) or _QUANTO.search(c) and _CARTE.search(c))


def rinomina_da_dentro(chiesto) -> bool:
    from . import nomi_da_dentro   # solo qui: si appoggia a questo
    c = str(chiesto or "")[:6000]
    return (bool(_DA_DENTRO.search(c)) or bool(nomi_da_dentro.forma(c))) and not nomi_da_esempio.esempio(c)


# «aggiungi bis in fondo», «scrivi OLD davanti», «quello chiamalo Rossi recupero», «la parola saldo»: parole che l'utente vuole nei nomi (26/12/2026: «… bis» non passava, perche' nel tema non c'e' scritto)
_NEI_NOMI = re.compile(r"(?<!cartella )(?<!cartelle )(?<!folder )(?<!file )[«\"“](?P<a>[^«»\"“”\n]{1,60})[»\"”]|\b(?:la|una|le|the|das|la)\s{1,3}(?:parol[ae]|scritt[ae]|sigl[ae]|word|wort|mot|palabra|palavra)\s{1,3}(?P<b>[^\s,.;:!?«»\"“”]{1,30})|"
                       r"\b(?:aggiung\w{1,8}|mett\w{1,8}|scriv\w{1,8}|ci (?:va|metti|vuole|voglio)|add|append|put|füge|ajoute\w{0,2}|a[nñ]ad\w{1,4}|agrega\w{0,2}|adicion\w{1,4})\s{1,3}(?:(?:in fondo|alla fine|davanti|dopo|in coda|all['’]inizio|anche|solo|un|uno|una)\s{1,3}){0,3}"
                       r"(?!(?:i|il|lo|la|gli|le|l['’]|un|una|tutt\w|quell\w|quest\w|ogni|al|alla|allo|in|nel\w{0,2}|su\w{0,2}|con|col|per|a|the|all|every|to|prima|dopo|cognome|nome)\b)(?P<c>[^\s,.;:!?«»\"“”]{1,20}(?: [^\s,.;:!?«»\"“”]{1,20})?)(?=\s{1,3}(?:in fondo|alla fine|davanti|dopo|in coda|at the|al nome)|\s{0,3}(?:[,.;:!?)\n]|$))|"
                       r"\b(?:chiamal[aoei]|chiamarl[aoei]|(?:la|lo|le|li) chiam[ia]|(?:deve|devono|dovrebbe) (?:chiamarsi|diventare)|rinominal[aoei] in|call (?:it|them)|name (?:it|them))\s{1,3}(?:invece\s{1,3})?(?!(?:con|col|coi|come|così|cosi|per|in|usando|mettendo|secondo|tutt\w|with|by|as|using)\b)(?P<d>(?:(?!\.\s)[^\n,;:!?«»\"“”]){1,60})", _SI)
_NON_SONO_PAROLE_SUE = frozenset("""il lo la i gli le un uno una di del della dei delle degli e ed o a al alla con col per in nel nella da dal prima dopo poi anche solo invece davanti fondo fine inizio nome nomi cognome cognomi classe data date anno mese numero
importo titolo file cartella documento documenti parola ordine posto quello quella quelli quelle questo questa tutti tutte ogni the a an of to in with file files folder name names first last date number""".split())


def parole_dette(chiesto) -> set[str]:
    """Le parole che l'utente ha detto di mettere nei nomi, senza quelle dell'esempio: «per esempio Rossi Anna 2B» non e' il nome di nessuno."""
    from . import nomi_inventati
    c = nomi_inventati._ESEMPIO.sub(" ", str(chiesto or "")[:6000])
    detto = " ".join(m[m.lastgroup] for m in _NEI_NOMI.finditer(c))
    return {str(int(p)) if p.isdigit() and len(p) < 5 else p for p in re.findall(r"[^\W_]+", liscio(detto).replace("'", " "))} - _NON_SONO_PAROLE_SUE


def quali(chiesto, cartella: str, file: list[str], di_tutti: bool, foto: bool = False) -> list[str]:
    """I documenti da aprire. Sul Desktop o nei Download, dove c'e' di tutto, solo quelli che si chiamano come una parola della richiesta («le quattro bolle»).
    foto: quel PC sa leggere le parole dentro alle foto. Lo scontrino fotografato vale come gli altri; quaranta foto delle vacanze no."""
    doc = [f for f in file if leggibile(f, foto)]
    if di_tutti:
        radici = {p[:5] if len(p) > 5 else p[:4] for p in re.findall(r"[^\W\d_]{4,}", liscio(str(chiesto or "")[:6000]))} - {"file", "deskt", "downl", "docum", "carte", "excel", "word", "fogli", "compu"}
        doc = [f for f in doc if any(p.startswith(r) for p in re.findall(r"[^\W\d_]{4,}", liscio(f)) for r in radici)]
    if len(doc) > QUANTI or sum(map(scritte_foto.e_foto, doc)) > scritte_foto.FOTO_INSIEME:
        doc = [f for f in doc if not scritte_foto.e_foto(f)]
    return doc if 2 <= len(doc) <= QUANTI else []


def leggibile(nome: str, foto=False) -> bool:
    return nome.rpartition(".")[2].lower() in _LEGGIBILI or bool(foto) and scritte_foto.e_foto(nome)


# ---- quello che c'e' scritto dentro, tenuto a mente

def segna(stato: dict, risultato, interi: dict | None = None, a_meta=()) -> None:
    """Ogni documento letto, col suo testo: «Desktop/Curriculum/io.txt» -> che cosa c'era scritto. interi: tutto il testo, quando all'AI ne arriva solo l'inizio (dodici bolle in un colpo):
    i conti dell'app si fanno su quello. a_meta: quelli di cui neanche l'app ha letto tutto."""
    if not isinstance(risultato, str) or "»" not in risultato[:60_000]:
        return
    trovati = list(_UN_LETTO.finditer(risultato[:400_000]))
    letti, meta = stato.setdefault("documenti_letti", {}), stato.setdefault("letti_a_meta", set())
    for n, m in enumerate(trovati):
        testo = risultato[m.end():trovati[n + 1].start() if n + 1 < len(trovati) else len(risultato)]
        suo, tutto = _CODE.split(testo)[0].strip(), str((interi or {}).get(m[1]) or "").strip()
        letti[m[1]] = (tutto if tutto.startswith(suo.partition("\n")[0]) else suo)[:_TESTO]   # della «parte 2» di un documento lungo resta la parte 2
        (meta.add if m[1] in a_meta else meta.discard)(m[1])
        lunghi = stato.setdefault("letti_interi", {})
        lunghi.pop(m[1], None)
        if len(tutto or suo) > _TESTO:
            lunghi[m[1]] = (tutto or suo)[:_INTERO]
    while len(letti) > 60:
        letti.pop(next(iter(letti)))


_INTERO = 600_000


def interi(stato: dict) -> dict[str, str]:
    """Gli stessi documenti, con tutto il loro testo: chi conta non puo' usare l'inizio. Quattro capitoli diversi erano tutti di «5.979 battute» (2/1/2027)."""
    lunghi = stato.get("letti_interi") or {}
    return {str(d): str(lunghi.get(d) or t) for d, t in (stato.get("documenti_letti") or {}).items()}


def rinominati(stato: dict, azione: str, esito) -> None:
    """«io.txt» adesso si chiama «Rossi Carla.txt»: e' lo stesso documento, non uno in piu'."""
    letti = stato.get("documenti_letti")
    if not letti or azione != "rinomina" or not isinstance(esito, dict) or not int(esito.get("quanti") or 0):
        return
    for prima, dopo in re.findall(r"«([^»\n]{1,200})» → «([^»\n]{1,200})»", str(esito.get("testo") or "")[:20_000]):
        for dove in [d for d in letti if re.split(r"[\\/]", d)[-1] == prima]:
            nuovo = dove[:len(dove) - len(prima)] + dopo
            letti[nuovo] = letti.pop(dove)
            if dove in (stato.get("letti_interi") or {}):
                stato["letti_interi"][nuovo] = stato["letti_interi"].pop(dove)
            if dove in (meta := stato.get("letti_a_meta") or set()):
                meta.discard(dove)
                meta.add(nuovo)


def letto(stato: dict, nome: str) -> bool:
    return _di(stato, nome) is not None


def di_questi(stato: dict, dove: list[str]) -> dict[str, str]:
    return {d: t for d, t in (stato.get("documenti_letti") or {}).items() if d in dove}


def E_UN_FOGLIO(nome: str, a: dict) -> bool:
    """La chiamata che scrive un foglio, o un elenco in un file: non la lettera."""
    return nome == "crea_file" and str(a.get("formato") or "").lower() in ("excel", "xlsx", "csv", "foglio") or nome == "pc_foglio" and a.get("che") in ("aggiungi", "compila", "foglio") or nome == "pc_file_cambia" and bool(re.search(r"\.(?:csv|xlsx?|txt)\b", str(a.get("file") or ""), _SI))


def _di(stato: dict, nome: str) -> str | None:
    corto = re.split(r"[\\/]", str(nome))[-1].strip().lower()
    return next((t for d, t in reversed((stato.get("documenti_letti") or {}).items()) if re.split(r"[\\/]", d)[-1].strip().lower() == corto), None)


def in_ordine_di_data(chiesto, testi: dict[str, str]) -> str:
    """«Chi puo' cominciare prima di tutti», «quella che scade prima»: le date trovate, dalla prima all'ultima, con la loro riga."""
    if len(testi) < 2 or not _PRIMA_O_DOPO.search(str(chiesto or "")[:6000]):
        return ""
    trovate = []
    for dove, testo in list(testi.items())[:QUANTI]:
        nome = re.split(r"[\\/]", dove)[-1]
        for riga in [r.strip() for r in testo.splitlines() if 0 < len(r.strip()) <= 200][:120]:
            if data := nomi_da_esempio._data(riga):
                if 1 <= data[2][1] <= 12 and data[2][2]:
                    trovate.append((data[2], nome, riga))
            elif _SUBITO.search(riga):
                trovate.append(((0, 0, 0), nome, riga))
    if len({n for _d, n, _r in trovate}) < 2 or len(trovate) > 40:
        return ""
    return "\nLe date scritte li' dentro, dalla prima all'ultima (guarda quale riguarda la domanda):" + "".join(
        f"\n- {'subito' if not a else f'{g:02d}/{m:02d}/{a}'}: «{nome}», «{riga[:110]}»" for (a, m, g), nome, riga in sorted(trovate))


# ---- il nome nuovo sta scritto dentro

def _parole(nome: str) -> list[str]:
    corto = re.split(r"[\\/]", str(nome))[-1]
    return [p for p in re.findall(r"[^\W\d_]{3,}", liscio(re.sub(r"\.\w{1,5}$", "", corto))) if p not in ("curriculum", "vitae", "del", "della", "con", "the", "and")]


_LE_FOTO = re.compile(r"(?i)\b(?:foto\w*|immagin\w*|photos?|pictures?|images?|bilder|fotos?|im[áa]genes|imagens)\b")
_SCRITTO_SOPRA = re.compile(r"(?i)\b(?:scritt[oaei]\w*|scriv\w+|legg\w+|parole|testo|targ[ah]e?|cartell[oi]|written|text|says|reads?|geschrieben|écrit\w*|escrit\w*)\b")


def le_foto(stato: dict, chiesto, file: list[str]) -> bool:
    """Quelle foto si leggono: poche, e carte. «Numera le foto del mare in ordine di data»: la data ce l'ha il file, dentro non c'e' scritto niente (26/12/2026)."""
    foto, c = [f for f in file if scritte_foto.e_foto(f)], str(chiesto or "")[:6000]
    return bool(stato.get("legge_foto") and foto and len(foto) <= scritte_foto.FOTO_INSIEME and (len(foto) < len(file) or _CARTE.search(c) or _SCRITTO_SOPRA.search(c) or not _LE_FOTO.search(c)))


def da_aprire_prima(stato: dict, azione: str, a: dict, chiesto) -> list[str]:
    """I file a cui sta per dare un nome che sta scritto dentro, e che non ha ancora letto."""
    if azione != "rinomina" or not isinstance(a.get("nomi"), list) or not rinomina_da_dentro(chiesto):
        return []
    file = [str(f) for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    foto = le_foto(stato, chiesto, file)
    return [f for f in file if leggibile(f, foto) and _di(stato, f) is None][:QUANTI]


def nomi_non_suoi(stato: dict, azione: str, a: dict, chiesto) -> str:
    """«io.txt» -> «Rossi Carla.txt», e dentro a io.txt Carla Rossi non c'e'. Rifatto uguale passa, se almeno una parola viene dal documento o dall'utente: «Elenco temi» no (26/12/2026)."""
    if azione != "rinomina" or not isinstance(a.get("nomi"), list) or not rinomina_da_dentro(chiesto):
        return ""
    file = [str(f) for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    if len(file) != len(a["nomi"]):
        return ""
    storti, dette = [], parole_dette(chiesto)   # «a quello piu' recente aggiungi bis»: «bis» l'ha detto lui
    for f, nuovo in zip(file, a["nomi"]):
        testo, parole = _di(stato, f), [p for p in _parole(str(nuovo)) if p not in _parole(f) and p not in dette]
        if not testo or not parole and _parole(f):
            if testo and liscio(re.split(r"[\\/]", f)[-1]) != liscio(str(nuovo)) and _parole(str(nuovo)) and not any(p in liscio(testo) or p in dette for p in _parole(str(nuovo))):
                storti.append((f, str(nuovo), testo))
            continue
        dentro = liscio(testo)
        if parole and sum(p in dentro for p in parole) * 2 <= len(parole) - (len(parole) == 1):
            storti.append((f, str(nuovo), testo))
    chiave = json.dumps([[f, n] for f, n, _t in storti], ensure_ascii=False)
    if chiave in stato.setdefault("nomi_ripensati", set()):
        storti = [x for x in storti if not _viene_da_li(x[1], x[2], dette, chiesto)]
    if not storti:
        return ""
    stato["nomi_ripensati"].add(chiave)
    return ("NON RINOMINATO: il nome nuovo sta scritto dentro al file, e questi li' dentro non ci sono.\n"
            + "\n".join(f"- «{re.split(r'[\\/]', f)[-1]}» → «{n}»? Dentro c'e' scritto: «{' / '.join([r.strip() for r in t.splitlines() if r.strip()][:4])[:260]}»" for f, n, t in storti[:QUANTI])
            + "\nRifai «rinomina» con i nomi giusti, uno per ogni file, nello stesso ordine. Un file che non c'entra resta col suo nome: non metterlo nella chiamata.")


def _viene_da_li(nuovo: str, testo: str, dette: set[str], chiesto) -> bool:
    """Tradotto, abbreviato, con la data: basta una parola (o un numero) che sta nel documento, o che ha detto l'utente per i nomi. O sono tutte parole della richiesta."""
    from . import nomi_inventati
    parole, sue = re.findall(r"[^\W\d_]{3,}", liscio(re.sub(r"\.\w{1,5}$", "", nuovo))), set(re.findall(r"[^\W_]+", liscio(testo)))
    richiesta = set(re.findall(r"[^\W_]+", liscio(nomi_inventati._ESEMPIO.sub(" ", str(chiesto or "")[:6000]))))   # senza l'esempio: «Rossi Anna» non e' nessuno
    return any(p in sue or p in dette for p in parole) or any(n in sue for n in re.findall(r"\d{2,}", nuovo)) or all(p in richiesta for p in parole) and any(p not in _NON_SONO_PAROLE_SUE for p in parole)


# ---- nel foglio ci sono tutti?

def _segni(testo: str, altri: list[str]) -> tuple[set[str], set[str]]:
    """Quello che ha solo lui: i numeri lunghi (telefono, codice) e i nomi propri che negli altri non ci sono."""
    numeri = {re.sub(r"\D", "", n) for n in re.findall(r"\d[\d ./-]{5,18}\d", testo)}
    nomi = {liscio(p) for p in re.findall(r"\b[A-ZÀ-Ý][\wà-ÿ'’]{2,}\b", testo)}
    tutti = " ".join(altri)
    cifre = re.sub(r"\D", "", tutti)
    return {n for n in numeri if len(n) >= 7 and n not in cifre}, {n for n in nomi if not re.search(rf"(?<!\w){re.escape(n)}(?!\w)", liscio(tutti))}


_ETICHETTA = re.compile(r"(?m)^[ \t]{0,8}[^\W\d_][^:\n|]{1,50}:")


def _senza_riassunti(insieme: list) -> list:
    """L'elenco che nomina gia' tutti gli altri non e' uno di loro («elenco gita.xlsx» in mezzo ai moduli)."""
    # tre moduli in mezzo a sei messaggi: «Concorso dei presepi», «Larghezza:», «Telefono:» non sono nomi, e nessuno dei tre e' il riassunto degli altri (26/12/2026: uno restava fuori dall'elenco, e Jack non se ne accorgeva)
    righe = {d: [" ".join(r.split()) for r in t.splitlines() if r.strip()][:5] for d, t in insieme}
    uguali = {r for rr in righe.values() for r in set(rr) if sum(r in altre for altre in righe.values()) > 2}
    nomi = {d: {liscio(p) for p in re.findall(r"\b[A-ZÀ-Ý][\wà-ÿ'’]{2,}\b", "\n".join(_ETICHETTA.sub("", r) for r in rr if r not in uguali))} for d, rr in righe.items()}
    piatti = {d: liscio(t) for d, t in insieme}
    comuni = {n for ns in nomi.values() for n in ns if sum(n in altri for altri in nomi.values()) > max(2, len(insieme) // 2)}   # «Alunno», «Telefono»: ci sono in tutti
    nomi = {d: ns - comuni for d, ns in nomi.items()}
    return [(d, t) for d, t in insieme if sum(d != e and len(nomi[e]) >= 2 and sum(n in piatti[d] for n in nomi[e]) >= max(2, len(nomi[e]) * 0.6) for e in nomi) < 2]


def mancano(stato: dict, chiesto, scritto: str) -> str:
    """Letti sei documenti, «fammi un foglio con tutti», e nel foglio ce ne sono due. "" = ci sono, o non si puo' sapere."""
    letti = {}
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        letti.setdefault(re.split(r"[\\/]", dove)[-1].lower(), (dove, testo))
    per_cartella: dict[str, list] = {}
    for dove, testo in letti.values():
        if testo and dove not in (stato.get("non_c_entrano") or ()):   # il calendario in mezzo agli attestati: una riga sua non ci va (una_riga_ognuno.py)
            per_cartella.setdefault(re.sub(r"[\\/][^\\/]*$", "", dove), []).append((dove, testo))
    c = str(chiesto or "")[:6000]
    insieme = _senza_riassunti(list({t: (d, t) for d, t in max(per_cartella.values(), key=len, default=[])}.values()))   # lo stesso documento letto due volte conta una volta
    if not 3 <= len(insieme) <= QUANTI or not isinstance(scritto, str) or len(scritto) < 20 or not _TABELLA.search(c):
        return ""
    if not _TUTTI.search(alle_italiano.senza(c)) and not any(_CIFRE.get(p) == len(insieme) or p == str(len(insieme)) for p in re.findall(r"\w+", c.lower())):
        return ""
    # nel foglio «2030-10-09», nel documento «09/10/2030»: diceva che due attestati mancavano, e c'erano. Il foglio finito e' stato rifatto cinque volte (27/12/2026)
    girate = " ".join(f"{m[3]}/{m[2]}/{m[1]}" for m in re.finditer(r"(?<!\d)((?:19|20)\d\d)-(\d\d)-(\d\d)(?!\d)", scritto[:200_000])) + " " + " ".join(
        f"{m[3]}-{m[2]:0>2}-{m[1]:0>2}" for m in re.finditer(r"(?<!\d)(\d{1,2})[/.](\d{1,2})[/.]((?:19|20)\d\d)(?!\d)", scritto[:200_000]))
    piatto, cifre, fuori, visti = liscio(scritto), re.sub(r"[^\d;]", "", scritto + ";" + girate), [], 0
    teste = {d: liscio(re.split(r"\s[-–—|:]\s", next((r.strip() for r in t.splitlines() if r.strip()), "")[:200])[0]).strip() for d, t in insieme}
    for dove, testo in insieme:
        # tre resoconti dello stesso negozio, e nel foglio una riga per negozio, coi totali giusti: glielo faceva rifare una riga per documento (AI vera, 27/12/2026)
        if len(testa := teste[dove].split()) >= 2 and 1 < sum(t == teste[dove] for t in teste.values()) < len(insieme) and re.search(rf"(?<!\w){re.escape(teste[dove])}(?!\w)", piatto):
            visti += 1
            continue
        numeri, nomi = _segni(testo, [t for d, t in insieme if d != dove])
        if not numeri and not nomi:
            continue
        in_testa = liscio("\n".join([r for r in testo.splitlines() if r.strip()][:5]))
        trovati = [n for n in sorted(nomi)[:80] if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", piatto)]
        if any(n in cifre for n in numeri) or len(trovati) >= 2 or any(n in in_testa for n in trovati):
            visti += 1
        else:
            fuori.append((dove, testo))
    if not fuori or not visti:   # se non ce n'e' nessuno, il foglio parla d'altro
        return ""
    return (f"In quello che hai scritto {'mancano' if len(fuori) > 1 else 'manca'} {', '.join(f'«{re.split(chr(91) + chr(92) * 2 + chr(47) + chr(93), d)[-1]}»' for d, _t in fuori)}: i documenti letti sono {len(insieme)}, e ci vogliono tutti. "
            "Rifai il foglio con una riga per ognuno. Dentro a quelli che mancano c'e' scritto:\n"
            + "\n".join(f"- «{re.split(r'[\\/]', d)[-1]}»: {' / '.join([r.strip() for r in t.splitlines() if r.strip()][:7])[:420]}" for d, t in fuori[:8]) + "\nPoi rispondi.")
