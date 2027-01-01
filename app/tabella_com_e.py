"""«Fammi diventare un Excel questo CSV»: le righe le copia l'app, tutte e come sono (31/12/2026).

Prima l'AI le ribatteva una per una: i numeri «007» diventavano 7, oltre le 2.000 righe il foglio finiva li' senza dirlo, e di un file lungo vedeva solo l'inizio.
- tieni():     la tabella appena aperta sul computer, coi suoi byte;
- da_sola():   ha chiesto solo di cambiare formato: le righe intere, pronte;
- foglio(), csv_da(): il file nuovo, con numeri e date veri. Un codice resta un codice, e una casella che comincia con «=» resta un testo;
- con_gli_zeri(): il foglio lo scrive l'AI (ha chiesto anche altro), e i numeri con gli zeri davanti tornano com'erano.

Solo regole. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import base64
import csv
import datetime
import io
import re
from collections import Counter

from . import documenti, somme

TABELLE = (".csv", ".tsv", ".xlsx", ".xlsm")
PESO = 6_000_000
CASELLE = 400_000

_I = re.IGNORECASE
_VERBO = re.compile(r"\b(?:convert\w*|trasform\w*|diventa\w*|pass(?:a|ami|alo|amelo)|port(?:a|ami|alo|amelo)|mett(?:i|imi|ilo|imelo)|salv(?:a|ami|alo|amelo)|esport\w*|fa(?:mmi|mmelo|llo|i)|far[ei]|crea(?:mi|melo|lo)?|"
                    r"vo(?:glio|rrei)|serv(?:e|irebbe)|turn|make|save|export|umwandel\w*|wandl\w*|mach\w*|enregistr\w*|transform\w*|fais|haz\w*|exporta\w*)\b", _I)
# Ha chiesto anche altro: allora le righe non sono piu' quelle, e il foglio lo fa l'AI.
_ALTRO = re.compile(r"\b(?:aggiun\w*|togli\w*|tolt\w*|toglier\w*|elimin\w*|cancell\w*|sol[oaie]\b|soltanto|senza|tranne|escl\w*|ordina(?:mi|lo|li|t[oaie]|re|melo)?\b|in ordine|somm\w*|total\w*|medi[ae]\b|riassum\w*|riassunt\w*|"
                    r"riepilog\w*|raggrupp\w*|filtr\w*|divid\w*|divis\w*|unisc\w*|unir\w*|unit[oaie]\b|insieme|per ogni|per ciascun\w*|doppion\w*|duplicat\w*|ripetut\w*|grafic\w*|tradu\w*|corregg\w*|sistem\w*|pulisc\w*|cambi\w*\b(?! (?:il |di )?formato)|"
                    r"sostitu\w*|rinomin\w*|calcol\w*|cont(?:a|ami|eggi\w*)\b|evidenzi\w*|color\w*|confront\w*|scegli\w*|prend\w* (?:sol[oaie]|i|le|gli)\b|estra\w*|colonna\b|raddoppi\w*|aument\w*|scont\w*|iva\b|only|just|without|sort\w*|sum\b|add\b|"
                    r"remove|delete|average|filter\w*|group\w*|merge|split|chart|translate|nur|ohne|sortier\w*|summe|gruppier\w*|seulement|sans|trie\w*|somme|sólo|sin|orden\w*|suma\w*)", _I)
# «con i clienti di Milano», «quelli che non hanno pagato», «con nome e telefono»: un elenco di parole vietate non finisce mai. Si contano quelle che dicono solo «cambiami il formato»:
# se ce n'e' una in piu' non e' una copia, e il foglio dell'AI non si tocca (31/12/2026, controllo del codice).
_E_BASTA = frozenset((
    "jack ciao buongiorno buonasera senti ehi scusa scusami allora ok per favore piacere cortesia grazie mille puoi potresti riesci sai mi me ti te ci ce si se lo la li le gli ne il i l un uno una d all dell nell sull dall quell del dello della dei degli delle di da dal dallo dalla dai dagli dalle a al "
    "allo alla ai agli alle in nel nello nella nei negli nelle dentro su sul sullo sulla sui sugli sulle con e ed o ma che è c cosi così poi adesso ora subito qui qua lì là pure anche ancora già sono sta stanno era erano ho hai ha abbiamo trovi trova trovo questo questa questi queste quello quella stesso stessa stessi stesse mio mia miei mie suo sua "
    "nostro nostra file files foglio fogli documento documenti tabella elenco lista dati riga righe colonne casella caselle excel xlsx xls csv tsv formato formati estensione cartella cartelle download downloads scaricati desktop scrivania computer pc tutto tutta tutti tutte intero intera uguale uguali identico com come cioè nuovo nuova versione vero vera "
    "chiama chiamato bisogno possibile normale invece dovrei devo dovresti lascia lascialo lascialo lasciala lasciamelo lasciami originale "
    "please can could you the this that my an to into as from of it its is for need want id like would sheet spreadsheet workbook folder table bitte kannst du diese dieser dieses diesen die der das den dem eine einen einem ein aus um nach als datei tabelle mir ich brauche möchte ordner dokumente es "
    "s te plaît plait peux tu cet cette fichier les une des dans mon ma mes tableau j ai besoin veux dossier téléchargements moi por puedes este esta archivo el los las lo hoja tabla carpeta descargas necesito quiero favor").split())
_CAMBIARE = re.compile(r"(?:prend(?:i|er|$)|convert|trasform|transform|diventa|esport|export|umwand|wand[el]|mach|enregistr|turn|save|make|haz|fais|convier|pass(?:a|i|ar|am)|port(?:a|i|ar)|mett(?:i|er)|salv(?:a|i|ar)|crea(?:$|m|l|re|rm|rl|to)|fa(?:i|m|r|t|ll|$|cc)|apr(?:i|ir|o)|serv(?:e|ireb|on)|vo(?:gli|rre)|cambi)\w{0,8}", _I)
# Il perche' non cambia le righe: «lo devo mandare al commercialista», «cosi' si apre bene», «che si vede tutto in una riga».
_IL_PERCHE = re.compile(r"[,;:]?\s(?:perch[eé]|siccome|visto che|dato che|cos[iì] (?:poi |almeno )?(?:lo|la|li|le|posso|mi|si|il|riesco)\b|(?:che )?(?:poi )?(?:lo |la |li )?(?:devo|dovrei) (?:mandar|dar|inviar|consegnar|girar|stampar|portar)|che (?:poi )?(?:si ved|non si ved|si apr|non si apr|non riesco|cos[iì])|"
                        r"(?:mi |ci )?serv(?:e|ono) (?:al|alla|allo|all['’]|ai|per (?:il|la|lo|l['’]|un|una))|(?:[eè]['’]?|sono) per (?:il|la|lo|l['’]|un|una)\b|non (?:riesco|si apr|si ved|si legg))[^.,;!?\n]{0,160}", _I)
_FORMATO = {"excel": re.compile(r"\b(?:excel|xlsx?)\b", _I), "csv": re.compile(r"\bcsv\b", _I)}
_NOME_FILE = re.compile(r"[^\s«»\"]{1,80}\.(?:csv|tsv|xlsx?|xlsm)\b", _I)
_CODICE = re.compile(r"0\d{1,40}")
_CIFRE = re.compile(r"[-+]?\d[\d.,’' ]{0,30}")


def cambia_formato(chiesto, nomi=()) -> set[str]:
    """I formati di cui parla («excel», «csv»), se ha chiesto solo di farne un altro file; vuoto se non l'ha chiesto, o se vuole anche altro. nomi: i file aperti, che non sono parole della richiesta."""
    t = " ".join(str(chiesto or "")[:3000].replace("\u2019", "'").split())
    for n in sorted((n for n in nomi if n), key=len, reverse=True):
        t = re.sub(re.escape(n) + r"(?!\w)", " FILE ", t, flags=_I)
    t = _NOME_FILE.sub(" FILE ", t)
    if not _VERBO.search(t) or _ALTRO.search(t):
        return set()
    detti = {che for che, r in _FORMATO.items() if r.search(t)}
    t = _IL_PERCHE.sub(lambda m: m[0] if re.search(r"\b(?:quell[ie]|non hanno|con|chi)\b", m[0], _I) and not re.search(r"non (?:riesco|si)\b", m[0], _I) else " ", t)
    detto = " ".join(re.findall(r"[^\W_]+", t.lower()))
    suoi = set()
    for n in (n for n in nomi if n):   # «l'elenco dei soci»: il file si chiama soci palestra.csv. Tutto il nome, o la prima parola
        parole = [p for p in re.findall(r"[^\W_]+", str(n).lower()) if p not in ("csv", "tsv", "xlsx", "xlsm")]
        suoi |= set(parole) if parole and " ".join(parole) in detto else set(parole[:1])
    return detti if all(p in _E_BASTA or p == "file" or p in suoi or _CAMBIARE.fullmatch(p) for p in detto.split()) else set()


def tieni(stato: dict, d: dict) -> None:
    """Una tabella aperta sul computer: i byte restano da parte finche' dura la risposta."""
    nome = str(d.get("dove") or d.get("nome") or "")
    if not nome.lower().endswith(TABELLE) or not isinstance(d.get("dati"), str) or len(d["dati"]) > PESO * 4 // 3:
        return
    try:
        dati = base64.b64decode(d["dati"])
    except ValueError:
        return
    if isinstance(d.get("peso"), int) and d["peso"] > len(dati):   # ne e' arrivato un pezzo
        return
    tenute = stato.setdefault("tabelle_aperte", {})
    tenute.pop(nome, None)
    tenute[nome] = dati
    while len(tenute) > 6:
        tenute.pop(next(iter(tenute)))


# ---- le righe com'erano

def righe_csv(dati: bytes) -> tuple[list[list[str]], str]:
    """(le righe, il separatore). [] se non si capisce com'e' diviso."""
    from . import attachments
    testo = attachments.decodifica_testo(dati).replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    if m := re.match(r"sep=(.)\n", testo[:20], _I):   # lo scrive Excel
        segno, testo = m[1], testo[m.end():]
    else:
        prime = [r for r in testo[:200_000].split("\n")[:200] if r.strip()]
        if not prime:
            return [], ""

        spaiate = testo.count('"') % 2

        def quanto(s: str) -> tuple[int, int]:
            try:
                larghe = [len(r) for r in csv.reader(prime, delimiter=s, quoting=csv.QUOTE_NONE if spaiate else csv.QUOTE_MINIMAL)]
            except csv.Error:
                return 0, 0
            piu = max(set(larghe), key=larghe.count) if larghe else 0
            return (larghe.count(piu), piu) if piu > 1 else (0, 0)
        voti = {s: quanto(s) for s in ";\t|,^~"}
        segno = max(voti, key=lambda s: voti[s][0])
        if voti[segno][0] < max(1, 0.6 * len(prime)):
            if any(voti[s][0] > 1 for s in voti):   # un po' si divide e un po' no: non si indovina
                return [], ""
            segno = ";"   # una colonna sola
    try:
        righe = [[c.strip() for c in r] for r in csv.reader(io.StringIO(testo, newline=""), delimiter=segno)]
        if testo.count('"') % 2 and any(c.count("\n") > 1 for r in righe for c in r):   # una virgoletta aperta e mai chiusa: da li' in poi era una casella sola
            righe = [[c.strip() for c in r] for r in csv.reader(io.StringIO(testo, newline=""), delimiter=segno, quoting=csv.QUOTE_NONE)]
            if any(c[:1] == '"' == c[-1:] and len(c) > 1 for r in righe for c in r) or len({len(r) for r in righe if any(r)}) > 1:
                return [], ""
    except csv.Error:
        return [], ""
    while righe and not any(righe[-1]):
        righe.pop()
    if segno == ",":
        righe = somme._coi_decimali(righe)
        if righe and any(len([c for c in r if c]) > len(righe[0]) for r in righe[1:]) and len(righe[0]) > 1:   # «72,4» fra le virgole: due caselle o una?
            return [], ""
    return righe, segno


def righe_excel(dati: bytes) -> list[list]:
    """Il solo foglio scritto di un Excel, coi valori. [] se i fogli sono di piu', o se di una formula non c'e' il risultato."""
    from openpyxl import load_workbook
    try:
        valori, formule = load_workbook(io.BytesIO(dati), data_only=True), load_workbook(io.BytesIO(dati))
    except Exception:  # noqa: BLE001 - un file rovinato o con la password: lo dice chi lo legge
        return []
    pieni = [f for f in valori.worksheets if any(c is not None for r in f.iter_rows(values_only=True) for c in r)]
    if len(pieni) != 1 or pieni[0].max_row * pieni[0].max_column > CASELLE:
        return []
    fuori = []
    for r, scritte in zip(pieni[0].iter_rows(), formule[pieni[0].title].iter_rows()):
        if any(c.value is None and s.value is not None for c, s in zip(r, scritte)):
            return []
        fuori.append([_come_si_vede(c.value, str(c.number_format or "")) for c in r])
    while fuori and not any(fuori[-1]):
        fuori.pop()
    larga = max((i + 1 for r in fuori for i, c in enumerate(r) if c != ""), default=0)
    return [r[:larga] for r in fuori]


def _come_si_vede(v, formato: str) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "VERO" if v else "FALSO"
    if isinstance(v, datetime.timedelta):   # [h]:mm, le ore del mese: 27:30, non «1 day, 3:30:00»
        secondi = round(abs(v.total_seconds()))
        return ("-" if v.total_seconds() < 0 else "") + f"{secondi // 3600}:{secondi % 3600 // 60:02d}" + (f":{secondi % 60:02d}" if secondi % 60 else "")
    if isinstance(v, datetime.datetime):
        return v.strftime("%d/%m/%Y" if v.time() == datetime.time() else "%d/%m/%Y %H:%M:%S" if v.second else "%d/%m/%Y %H:%M")
    if isinstance(v, datetime.date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, datetime.time):
        return v.strftime("%H:%M:%S" if v.second else "%H:%M")
    if isinstance(v, (int, float)):
        if re.fullmatch(r"0{2,20}", formato) and float(v).is_integer() and v >= 0:   # 7 scritto «007»
            return str(int(v)).zfill(len(formato))
        if re.fullmatch(r"0(?:\.0+)?%", formato):
            return f"{round(v * 100, 6):.10g}".replace(".", ",") + "%"
        return str(int(v)) if float(v).is_integer() and abs(v) < 1e15 else repr(round(v, 10)).replace(".", ",")
    return str(v)


# ---- ha chiesto solo di cambiare formato

def _nudo(testo) -> str:
    return re.sub(r"[\W_]+", " ", str(testo or "").lower()).strip()


def _quale(stato: dict, argomenti: dict, chiesto: str, fini: tuple) -> str:
    """Di quale tabella parla questa chiamata. "" se non e' chiaro."""
    li = [d for d in stato.get("tabelle_aperte") or {} if d.lower().endswith(fini)]
    if len(li) < 2:
        return li[0] if li else ""
    di = {d: _nudo(re.sub(r"\.\w+$", "", re.split(r"[\\/]", d)[-1])) for d in li}
    titolo = _nudo(re.sub(r"\.\w+$", "", re.split(r"[\\/]", str(argomenti.get("titolo") or ""))[-1]))
    for uguali in ([d for d, n in di.items() if n and n == titolo], [d for d, n in di.items() if n and f" {n} " in f" {_nudo(chiesto)} "]):
        if len(uguali) == 1:
            return uguali[0]
    return ""


def _altre_colonne(argomenti: dict, testa: list) -> bool:
    """L'AI sta scrivendo tutt'altro foglio: non e' la copia di questa tabella."""
    fogli = argomenti.get("fogli")
    sue = next((f.get("righe") for f in fogli if isinstance(f, dict) and f.get("righe")), None) if isinstance(fogli, list) else argomenti.get("tabella")
    prima = sue[0] if isinstance(sue, list) and sue else None
    nomi = {_nudo(c) for c in (prima if isinstance(prima, (list, dict)) else [])} - {""}
    return bool(nomi) and 2 * len(nomi & {_nudo(c) for c in testa}) < len(nomi)


def da_sola(stato: dict, chiesto, argomenti: dict) -> dict | None:
    """{"da", "che", "righe", "segno"} quando il file nuovo e' quella tabella e basta; None = lo scrive l'AI, come sempre."""
    if not (tenute := stato.get("tabelle_aperte")) or not isinstance(argomenti, dict):
        return None
    corti = [re.split(r"[\\/]", d)[-1] for d in tenute]
    if not (formati := cambia_formato(chiesto, [*corti, *(c.rpartition(".")[0] for c in corti if len(c) > 7)])):
        return None
    detto = str(argomenti.get("formato") or "").strip().lower().lstrip(".")
    if documenti.SINONIMI.get(detto, detto) not in ("excel", "csv"):
        return None
    fini = [(che, fine) for che, fine in (("excel", (".csv", ".tsv")), ("csv", (".xlsx", ".xlsm"))) if che in formati and any(d.lower().endswith(fine) for d in tenute)]
    if len(fini) != 1 or not (da := _quale(stato, argomenti, str(chiesto), fini[0][1])):   # da che cosa parte lo dice il file aperto, non l'ordine delle parole
        return None
    che = fini[0][0]
    righe, segno = righe_csv(stato["tabelle_aperte"][da]) if che == "excel" else (righe_excel(stato["tabelle_aperte"][da]), ";")
    if not righe or sum(map(len, righe)) > CASELLE or max(map(len, righe)) > 400 or _altre_colonne(argomenti, righe[0]):
        return None
    return {"da": da, "che": che, "righe": righe, "segno": segno}


# ---- il file nuovo

_SOLDI = re.compile(r"\b(?:import\w*|prezz\w*|cost[oi]|total\w*|euro?|spes[ae]|stipendi\w*|sald\w*|budget|entrate|uscite|incass\w*|fatturat\w*|ricav\w*|affitt\w*|abitanti|pezzi|quantit\w*|q\.?t[aà]|copie|visite|passi|calorie|metri|mq)\b|€", _I)
_DI_VOCE = re.compile(r"\b(?:voc[ei]|codic[ei]|version\w*|articol[oi]|capitol\w*|paragraf\w*|rif\w*|numero|n\.?|nr\.?|n°|id|punto)(?!\w)", _I)
_DI_ORE = re.compile(r"\b(?:entrata|uscita|or[ae]|orari\w*|inizio|fine|dalle|alle|apertura|chiusura|arrivo|partenza|turno|time|start|end)\b", _I)


def _sono_voci(piene: list[str], nome: str) -> bool:
    """«1.1, 1.2, 1.10» sono le voci di un computo, «8.30» e' un'ora: diventati numeri perdono lo zero in fondo."""
    col_punto = [c for c in piene if re.fullmatch(r"\d{1,4}\.\d{1,4}", c)]
    if not col_punto or len(col_punto) < 0.6 * len(piene):
        return False
    if _DI_ORE.search(nome) and all(re.fullmatch(r"(?:[01]?\d|2[0-4])\.[0-5]\d", c) for c in col_punto):
        return True
    quanti: dict[float, set[str]] = {}
    for c in col_punto:
        quanti.setdefault(float(c), set()).add(c)
    return bool(_DI_VOCE.search(nome)) or any(len(x) > 1 for x in quanti.values()) and not _SOLDI.search(nome)


def _all_italiana(tutte: list[list[str]]) -> bool | None:
    """Nel resto della tabella i decimali hanno la virgola? None = non si vede."""
    prove = [c for r in tutte[1:2000] for c in r if len(c) <= 20]
    si, no = any(re.fullmatch(r"(?:€\s?)?-?[\d.]*\d,\d{1,2}(?:\s?€)?", c) for c in prove), any(re.fullmatch(r"(?:[$£€]\s?)?-?[\d,]*\d\.\d{1,2}", c) for c in prove)
    return None if si == no else si


def _come(colonna: list[str], nome: str, segno: str, tutte: list[list[str]] = ()) -> dict:
    """Come si leggono i numeri e le date di una colonna: si guarda tutta, non una casella per volta."""
    piene = [c for c in colonna if c][:20_000]
    numeri = [re.sub(r"[€$£%\s]|(?i:\beuro?\b)", "", c) for c in piene if len(c) <= 40 and re.search(r"\d", c)]
    punto = any(re.fullmatch(r"[-+]?\d+\.(?:\d{1,2}|\d{4,20})|[-+]?(?:0|\d{4,20})\.\d+|[-+]?\d{1,3}(?:,\d{3})+\.\d+", n) for n in numeri)
    virgola = any(re.fullmatch(r"[-+]?\d+,(?:\d{1,2}|\d{4,20})|[-+]?(?:0|\d{4,20}),\d+|[-+]?\d{1,3}(?:\.\d{3})+,\d+", n) for n in numeri)
    date = [m for c in piene if (m := re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-]\d{4}(?: .{1,12})?", c))]
    dubbi = [n for n in numeri if re.fullmatch(r"[-+]?\d{1,3}\.\d{3}", n)] if segno == "," and not punto and not virgola else []
    mille = None   # «1.200» in un CSV con la virgola: milleduecento, o un chilo e due etti? (31/12/2026)
    if dubbi:
        qui = _all_italiana(list(tutte))
        mille = True if qui or qui is None and (_SOLDI.search(nome) or len(dubbi) < len(numeri)) else False if qui is False else None
    return {"codice": any(_CODICE.fullmatch(c) for c in piene) or bool(documenti._SENZA_CONTI.search(nome)) or _sono_voci(piene, nome) or bool(dubbi) and mille is None,
            "decimali": "," if mille else "." if punto and not virgola or not punto and not virgola and segno == "," else "" if punto and virgola else ",",
            "americane": any(int(m[2]) > 12 for m in date) and all(int(m[1]) <= 12 for m in date)}


def _valore(c: str, come: dict):
    """(il valore, il formato di Excel): un numero o una data veri, se no il testo com'e'."""
    if not c or len(c) > 40 or not re.search(r"\d", c) or come["codice"]:
        return c, "@" if c.isdigit() else ""
    if m := re.fullmatch(r"(\d{1,2})([/.-])(\d{1,2})\2(\d{4})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?|(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?", c):
        try:
            if m[4]:
                g, me = (m[3], m[1]) if come["americane"] else (m[1], m[3])
                pezzi, ora = (int(m[4]), int(me), int(g)), m.group(5, 6, 7)
            else:
                pezzi, ora = (int(m[8]), int(m[9]), int(m[10])), m.group(11, 12, 13)
            if pezzi[0] < 1900:
                return c, ""
            if ora[0]:
                return datetime.datetime(*pezzi, *(int(x or 0) for x in ora)), "dd/mm/yyyy hh:mm"
            return datetime.date(*pezzi), "dd/mm/yyyy"
        except ValueError:
            return c, ""
    if re.fullmatch(r"(?:[01]?\d|2[0-3]):[0-5]\d", c):
        return datetime.time(*map(int, c.split(":"))), "hh:mm"
    m = re.fullmatch(r"(?i)(€|\$|£|eur|usd|gbp|chf)?\s?([-+]?\d[\d.,’']{0,30})\s?(€|\$|£|euro|eur|usd|gbp|chf|%)?", c)
    if not m or m[1] and m[3]:
        return c, ""
    n, dec = re.sub(r"[’']", "", m[2]), come["decimali"]
    if dec == "":   # nella stessa colonna «1.5» e «1,5»: solo quelli chiari
        dec = "." if re.fullmatch(r"[-+]?\d+\.(?:\d{1,2}|\d{4,})|[-+]?\d{1,3}(?:,\d{3})+\.\d+", n) else ","
    mille = "," if dec == "." else "."
    if not re.fullmatch(rf"[-+]?(?:\d{{1,3}}(?:{re.escape(mille)}\d{{3}})+|\d+)(?:{re.escape(dec)}\d+)?", n) or n.startswith("+"):
        return c, ""
    pulito = n.replace(mille, "").replace(dec, ".")
    if len(re.sub(r"\D", "", pulito)) > 15:   # Excel ne tiene quindici: gli altri diventerebbero zeri
        return c, "@" if c.isdigit() else ""
    v = float(pulito) if "." in pulito else int(pulito)
    segno = (m[1] or m[3] or "").lower()
    if segno == "%":
        cifre = len(pulito.partition(".")[2])
        return round(v / 100, 10), "0" + ("." + "0" * cifre if cifre else "") + "%"
    dopo_la_virgola = pulito.partition(".")[2]
    return v, documenti._SEGNI[segno] if segno else ("#,##0." if mille in n else "0.") + "0" * len(dopo_la_virgola) if dopo_la_virgola.endswith("0") and len(dopo_la_virgola) < 7 else ""   # «2,50» si vede ancora 2,50


def foglio(righe: list[list[str]], segno: str, nome: str = "") -> bytes:
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    larga = max(map(len, righe))
    testata = len(righe) > 1 and len([c for c in righe[0] if c]) > 1 and not any(_CIFRE.fullmatch(c) for c in righe[0] if c)
    come = [_come([r[j] for r in righe[testata:] if j < len(r)], righe[0][j] if testata and j < len(righe[0]) else "", segno, righe) for j in range(larga)]
    wb = Workbook(write_only=True)
    ws = wb.create_sheet(re.sub(r"[\[\]:*?/\\]", " ", nome).strip().strip("'")[:31] or "Foglio 1")
    for j in range(larga):
        ws.column_dimensions[get_column_letter(j + 1)].width = min(max(10, max((len(r[j]) for r in righe[:200] if j < len(r)), default=0) + 2), 60)
    if testata:
        ws.freeze_panes = "A2"
    for i, r in enumerate(righe):
        celle = []
        for j, c in enumerate(r):
            v, formato = (c, "") if testata and not i else _valore(c, come[j])
            if v == "":
                celle.append(None)
                continue
            if isinstance(v, str):
                v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v)[:32_000]
            cella = WriteOnlyCell(ws, v)
            if isinstance(v, str):
                cella.data_type = "s"   # «=…» scritto da altri: mai una formula
                if v[:1] == "=":
                    cella.quotePrefix = True
            if formato:
                cella.number_format = formato
            if testata and not i:
                cella.font, cella.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="2563EB")
            celle.append(cella)
        ws.append(celle)
    fuori = io.BytesIO()
    wb.save(fuori)
    return fuori.getvalue()


def csv_da(righe: list[list[str]], segno: str = ";") -> bytes:
    fuori = io.StringIO()
    csv.writer(fuori, delimiter=segno, lineterminator="\r\n").writerows(righe)
    return fuori.getvalue().encode("utf-8-sig")


def fatto(suo: dict) -> tuple[str, bytes, str]:
    """(tipo, dati, che cosa dire all'AI)."""
    nome = re.split(r"[\\/]", suo["da"])[-1]
    righe, colonne = len(suo["righe"]), max(map(len, suo["righe"]))
    tipo, _descrizione = documenti.TIPI[suo["che"]]
    dati = foglio(suo["righe"], suo["segno"], nome.rpartition(".")[0]) if suo["che"] == "excel" else csv_da(suo["righe"])
    return tipo, dati, (f"{'Foglio Excel' if suo['che'] == 'excel' else 'File CSV'} creato: le righe di «{nome}» le ha copiate l'app, tutte e com'erano ({righe} con quella dei nomi, {colonne} colonne; i codici con gli zeri davanti sono rimasti interi). "
                        "Il pulsante per scaricarlo compare sotto la tua risposta. Non scrivere link e non rifarlo.")


def di_quante(stato: dict, argomenti: dict) -> str:
    """«Fammi un excel coi clienti di Milano»: il foglio e' dell'AI, e quante righe ci ha messo lo dice l'app. "" = tutte, o non e' quella tabella."""
    li = [(d, b) for d, b in (stato.get("tabelle_aperte") or {}).items() if d.lower().endswith((".csv", ".tsv"))]
    fogli = argomenti.get("fogli") if isinstance(argomenti, dict) else None
    fogli = [f["righe"] for f in fogli if isinstance(f, dict) and isinstance(f.get("righe"), list)] if isinstance(fogli, list) else [argomenti["tabella"]] if isinstance(argomenti, dict) and isinstance(argomenti.get("tabella"), list) else []
    if len(li) != 1 or len(fogli) != 1 or len(fogli[0]) < 2 or len(li[0][1]) > PESO:
        return ""
    righe, _segno = righe_csv(li[0][1])
    prima = fogli[0][0]
    sue = {_nudo(c) for c in (prima if isinstance(prima, (list, dict)) else [])} - {""}
    if len(righe) < 3 or not sue or not sue <= {_nudo(c) for c in righe[0]}:
        return ""
    quante, di = len(fogli[0]) - isinstance(prima, list), len([r for r in righe[1:] if any(r)])
    nome = re.split(r"[\\/]", li[0][0])[-1]
    return f"\n(Nel foglio ci sono {quante} righe delle {di} di «{nome}»: dillo nella risposta, e di' quali sono.)" if quante < di else ""


# ---- il foglio lo scrive l'AI, ma gli zeri davanti sono i suoi

_VUOLE_ALTRI_SEGNI = re.compile(r"\b(?:virgol|punteggiatur|puli(?:sc|t|zi)|apostrof|parentesi|trattin|segni\b|simbol|caratteri|senza (?:i |le |gli )?(?:punt|spaz)|norm[ae]l?i[sz]z|uniform|togli\w*|leva\w*|rimuov\w*|leggibil|scritt\w bene|all['’]italiana|nome e cognome|remove|readable|sistem\w{1,4} (?:i |le |gli )?(?:nom|voc|scritt)|accorci|abbrevi|clean|punctuation)", _I)


def _osso(t: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", t))


def coi_suoi_segni(stato: dict, argomenti: dict, chiesto="") -> dict:
    """Nel file c'era «Set regalo; tre pezzi», e nel foglio l'AI ha scritto «Set regalo tre pezzi»: stesse parole, in fila, e i segni tornano com'erano (1/1/2027)."""
    if not isinstance(argomenti, dict) or not stato.get("tabelle_aperte") or _VUOLE_ALTRI_SEGNI.search(str(chiesto or "")[:6000]):
        return argomenti
    di: dict[str, set[str]] = {}
    for dove, dati in stato["tabelle_aperte"].items():
        if len(dati) > 1_000_000:
            continue
        for r in (righe_csv(dati)[0] if dove.lower().endswith((".csv", ".tsv")) else righe_excel(dati))[:20_000]:
            for c in r:
                if isinstance(c, str) and 3 < len(c) < 300 and re.search(r"[^\W\d_]{3}", c) and " " in (o := _osso(c)):
                    di.setdefault(o, set()).add(" ".join(c.split()))
    if not any(len(v) == 1 and next(iter(v)) != o for o, v in di.items()):
        return argomenti

    def suo(v):
        if not isinstance(v, str) or len(v) > 300 or len(com_era := di.get(_osso(v)) or ()) != 1 or v.lstrip()[:1] == "=":
            return v
        giusto = next(iter(com_era))
        # solo una virgola o un punto e virgola persi in mezzo: «EUR 12,50» scritto da «EUR 12.50», «Ada Conti» da «ada_conti», un telefono rimesso bene li ha voluti cosi' chi ha chiesto il foglio (il sesto ricontrollo, 1/1/2027)
        persi, messi = Counter(re.sub(r"\s", "", giusto)) - Counter(v), Counter(re.sub(r"\s", "", v)) - Counter(giusto)
        return giusto if persi and not messi and set(persi) <= {",", ";"} and len(re.findall(r"[,;]\s", giusto)) >= sum(persi.values()) else v

    def tabella(righe):
        return [{k: suo(v) for k, v in r.items()} if isinstance(r, dict) else [suo(v) for v in r] if i and isinstance(r, list) else r for i, r in enumerate(righe)] if isinstance(righe, list) else righe
    nuovi = dict(argomenti)
    if isinstance(nuovi.get("fogli"), list):
        nuovi["fogli"] = [{**f, "righe": tabella(f.get("righe"))} if isinstance(f, dict) and f.get("righe") else f for f in nuovi["fogli"]]
    if nuovi.get("tabella"):
        nuovi["tabella"] = tabella(nuovi["tabella"])
    return nuovi


def con_gli_zeri(stato: dict, argomenti: dict) -> dict:
    """La colonna «Arnia» di arnie.csv dice 007 e l'AI scrive 7: torna «007». Solo nella colonna con lo stesso nome, e solo se quel numero era scritto in un modo solo."""
    if not isinstance(argomenti, dict) or not (tenute := {d: b for d, b in (stato.get("tabelle_aperte") or {}).items() if d.lower().endswith((".csv", ".tsv")) and len(b) < 1_000_000}):
        return argomenti
    di: dict[str, dict[str, set[str]]] = {}
    for dati in tenute.values():
        righe, _segno = righe_csv(dati)
        for j, nome in enumerate(righe[0] if righe else []):
            for r in righe[1:20_000]:
                if j < len(r) and r[j].isdigit():
                    di.setdefault(_nudo(nome), {}).setdefault(r[j].lstrip("0") or "0", set()).add(r[j])
    di = {n: v for n, v in di.items() if n and any(_CODICE.fullmatch(x) for xx in v.values() for x in xx)}
    if not di:
        return argomenti

    def suo(nome, v):
        if isinstance(v, bool) or not isinstance(v, (int, str)) or not str(v).strip().isdigit():
            return v
        com_era = di.get(_nudo(nome), {}).get(str(v).strip().lstrip("0") or "0") or ()
        return next(iter(com_era)) if len(com_era) == 1 else v

    def tabella(righe):
        if not isinstance(righe, list) or not righe:
            return righe
        testa = righe[0] if isinstance(righe[0], list) else []
        return [{k: suo(k, v) for k, v in r.items()} if isinstance(r, dict) else [suo(testa[j], v) if j < len(testa) else v for j, v in enumerate(r)] if i and isinstance(r, list) else r for i, r in enumerate(righe)]
    nuovi = dict(argomenti)
    if isinstance(nuovi.get("fogli"), list):
        nuovi["fogli"] = [{**f, "righe": tabella(f.get("righe"))} if isinstance(f, dict) and f.get("righe") else f for f in nuovi["fogli"]]
    if nuovi.get("tabella"):
        nuovi["tabella"] = tabella(nuovi["tabella"])
    return nuovi
