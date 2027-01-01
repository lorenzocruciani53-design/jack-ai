"""«Negli appunti ho segnato da che foto a che foto va ogni casa: me le dividi e le rinomini Mameli 1, Mameli 2…?» (1/1/2027).

Provando Jack con un'AI vera: l'AI aveva letto gli appunti e diviso bene, e a fermarla e' stata l'app, che dal nome «IMG_0001.JPG» non capiva dove andasse. I numeri da-a li sa leggere il codice, anche quando la macchina
fotografica arriva a 9999 e ricomincia da 0001 («dalla 9994 alla 0004»):
- intervalli():  «via Mameli 8: foto dalla 9988 alla 9993», negli appunti o nella richiesta, e quelle da lasciare fuori («la 0008 è mossa e non la uso»);
- dividi():      ogni file nella sua cartella, nell'ordine dello scatto, col nome nuovo fatto come nell'esempio dell'utente;
- nota():        le chiamate gia' pronte, e quelle che restano dove sono.
Un numero che non si capisce, due intervalli che si toccano, un file con due numeri possibili: non fa niente, e decide l'AI. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_I = re.IGNORECASE
_N = r"(?:[A-Za-z]{{2,5}}[_-]?)?(?P<{}>\d{{1,6}})(?:\.[A-Za-z]{{3,4}})?"
_COSA = r"(?:(?:foto(?:grafi[ae])?|immagin[ei]|scatt[oi]|file|numer[oi]|pagin[ae]|scansion[ei]|n[.°]|nr\.?|photos?|pictures?|images?)\s{1,3})"
# «dalla 9988 alla 9993», «da 12 a 30», «dal numero 1 al numero 8», «9988-9993», «from 12 to 30»
_DA_A = re.compile(rf"(?<![\w'’])(?:{_COSA}?(?:d(?:a|al|alla|alle|ai|all['’])|from)\s{{0,3}}{_COSA}?{_N.format('da')}\s{{1,3}}(?:fino\s{{1,3}})?(?:a|al|alla|alle|ad|all['’]|to|until)\s{{0,3}}{_COSA}?{_N.format('a')}"
                   rf"|{_COSA}?{_N.format('da2')}\s{{0,2}}(?:-|–|—|->|→)\s{{0,2}}{_N.format('a2')})(?![\w/:€]|[.,]\d|\s?(?:euro|mq|metri|giorni|ore|anni)\b)", _I)
_NUM = re.compile(r"(?<![\w.,/-])(?:[A-Za-z]{2,5}[_-]?)?(\d{1,6})(?![\w/:]|[.,]\d)")
_FUORI_DOPO = re.compile(r"\b(?:tranne|senza|ecce[tz]*to|esclus[aeio]|salvo|meno|a parte|ma non|non|scart\w+|moss[ae]|sfocat[ae]|mosso|brutt[ae]|butt\w+|cancell\w+|togli\w*|doppi[ae]|except|without|not|blurr\w+|discard\w*|skip\w*|no)\b", _I)
_CONTRARIO = re.compile(r"\bnon\s(?:(?:la|le|è|e['’]|sono|era|erano|sembra\w*|da|tranne|togliere|scartare|buttare|cancellare)\s){0,3}(?:moss[ae]|sfocat[ae]|brutt[ae]|doppi[ae]|scart\w+|butt\w+|cancell\w+|togli\w*|tranne|elimin\w+)|\banzi\b|\bnot\s(?:blurr\w+|discard\w*|skip\w*)", _I)
_ANCHE = re.compile(r"\b(?:anche|piu|più|plus|also)\b", _I)
_RIEMPIE = re.compile(r"(?i)^(?:\d{1,2}[.)]\s+(?=[^\W\d])|(?:e|ed|al|allo|alla|ai|agli|alle|poi|ecco|sono|le|i|la|il|quelle|quelli|che|vanno|va|foto|immagini|file|scatti|numeri?|n\.|di|del|della|dello|dei|delle|per|in|nella|nel|cartella|and|then|the|are|of|photos?|pictures?)(?=\s|$)[\s,]*|['’]\s*|[-–—•*·>\s:,]+)+")
_CODA = re.compile(r"(?i)(?:[\s,:;–—-]|\b(?:le|i|la|il|foto|immagini|scatti|file|numeri?|sono|va|vanno|e|ed|con|from|photos?)(?=\s*$))+$")
_PARLA = re.compile(r"(?i)\b(?:foto|immagin[ei]|scatti|file|scansion[ei]|photos?|pictures?|files|scans?)\b")
_DIVIDE = re.compile(r"(?i)\b(?:fammi|fai|fare|farmi|crea\w{0,4}|vorrei|voglio) (?:una|due|tre|quattro|cinque|le|delle|tante) cartell[ae]\b|\bcartell[ae] (?:per|a) (?:ogni|ciascun\w*|testa)\b|\borganizz\w+|\briordin\w+|\bsistem(?:ami|amele|ale|armi|arle|are|a (?:le|i|la))\b|\bdivid\w+|\bsepar\w+|\bsmist\w+|\bmett\w+|\bspost\w+|\bsort\b|\bmove\b|\bsplit\b")
# «Non spostare niente, dimmi solo quante sono», «come le divideresti?», «prima di dividerle dimmi…», «le ho gia' divise»: adesso non vuole che si spostino
_NON_ADESSO = re.compile(r"(?i)\b(?:non|senza|come|prima di|gi[aà]|ho|hai|abbiamo|(?:chiesto|detto) di|don['’]t|not|without|how)(?:\s(?:me|te|ce|mi|ti|ci|le|li|la|lo|gi[aà]|devi|voglio|vorrei|serve|i|to|do|you))*\s{0,3}$")
_RESTANO_LI = re.compile(r"(?i)\boriginal\w*\b[^.?!\n]{0,30}\b(?:rest|lasci|rimang|tien|star|stann|dove|keep|stay)\w*|\b(?:tien|lasci|keep|leave)\w*\b[^.?!\n]{0,15}\boriginal\w*")
_SCARTO = re.compile(r"(?i)\b(?:scart\w*|moss[ae]|sfocat\w|buttar\w|buttate|cestin\w*|elimin\w+|cancell\w+|inutil\w|non serv\w+|nessun\w?|prov[ae]|doppi\w?|blurr\w+|discard\w*|trash|delete)\b")   # «scartate: 1-10» non e' una casa
_SEGNATO = re.compile(r"(?i)\bda (?:che|quale) (?:foto|numero|file|immagine|scatto|n\w*) a (?:che|quale)\b|\b(?:appunt\w+|not[ae]|segnat\w+|scritt\w+|elenc\w+|lista|notes?|list)\b")
_LASCIALE = re.compile(r"(?i)\b(?:lasci\w+|rest(?:a|ano|ino)|non (?:toccar\w*|spostar\w*|mi servono)|leave|keep)\b")
_COMANDA = re.compile(r"(?i)\b(?:divid\w+|separ\w+|smist\w+|sort\w*|move|put|spost\w+|mett\w+|sistem\w+|ordin\w+|rinomin\w+|fai|fammi|crea\w*|vorrei|voglio)\b")
_UN_GIORNO = re.compile(r"(?i)\s{0,2}(?:di\s)?(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december)\b")
_SOLO_COPIA = re.compile(r"(?i)\bcopi(?:a|ale|ali|ami|amele|ameli|arle|arli|are)\b|\bcopy\b")
_RINOMINA = re.compile(r"(?i)\brinomin\w+|\bcol nome\b|\bchiam(?:a|ale|ali|arle|arli|andole)\b|\bda(?:lle|gli) (?:il |un )?nome\b|\brenam\w+|\bnumera\w*")
_TESTI = ("txt", "docx", "doc", "md", "rtf", "odt", "pdf", "csv", "xlsx")
_FOTO = frozenset("jpg jpeg png heic heif tif tiff gif webp raw cr2 cr3 nef arw dng orf raf rw2 mp4 mov avi pdf wav mp3 m4a".split())
_TIPO_DI_VIA = r"(?:via|viale|v\.le|piazza|p\.zza|piazzale|piazzetta|corso|c\.so|largo|vicolo|strada|contrada|localit[aà]|loc\.|lungomare|salita|borgo|street|road|avenue)"


# Chi detta: «dalla uno alla venti», «dal ventuno al trentacinque». Solo li', e per quelle da lasciare fuori: «via Venti Settembre» resta com'e' (1/1/2027)
_DA_A_VOCE = re.compile(r"(?i)\b(d(?:a|al|alla)\s(?:(?:foto|numero)\s)?)([a-zù]{3,24}|\d{1,6})(\s(?:fino\s)?(?:a|al|alla)\s(?:(?:foto|numero)\s)?)([a-zù]{3,24}|\d{1,6})\b")
_UNA_A_VOCE = re.compile(r"(?i)(\b(?:la|le|il|tranne|senza|anche|e|o)\s|,\s?)([a-zù]{3,24})(?=\s?(?:[,.;)]|$)|\s(?:e|è|sono|non|era|erano|moss[ae]|sfocat[ae]|brutt[ae]|doppi[ae]|no|da)\b)")


def _valore(p: str) -> int | None:
    if p.isdigit():
        return int(p)
    from .conti_detti import _parola   # solo qui: serve di rado
    n = 1 if p.lower() in ("uno", "una") else _parola(p.lower())
    return int(n) if n is not None and n == int(n) and 0 < n <= 9999 else None


def in_cifre(testo) -> str:
    """«dalla uno alla venti, la sette è mossa» -> «dalla 1 alla 20, la 7 è mossa»."""
    t, visti = str(testo or "")[:12_000], []

    def gira(m: re.Match) -> str:
        da, a = _valore(m[2]), _valore(m[4])
        if da is None or a is None or m[2].isdigit() and m[4].isdigit():
            return m[0]
        visti.append(m[0])
        return f"{m[1]}{da}{m[3]}{a}"
    t = _DA_A_VOCE.sub(gira, t)
    return _UNA_A_VOCE.sub(lambda m: m[0] if m[2].lower() in ("uno", "una", "sei") and m[1].strip().lower() not in ("la", "il", "tranne", "senza") or (n := _valore(m[2])) is None else f"{m[1]}{n}", t) if visti else t


def vuole(chiesto) -> bool:
    """Divide delle foto (o dei file) con dei numeri da-a: detti nella richiesta, o scritti negli appunti."""
    t = in_cifre(str(chiesto or "")[:6000])
    return bool(_PARLA.search(t) and _lo_chiede(_DIVIDE, t) and (_DA_A.search(t) or _SEGNATO.search(t)))


def _lo_chiede(che: re.Pattern, t: str) -> bool:
    return any(not _NON_ADESSO.search(t[max(0, m.start() - 50):m.start()]) for m in che.finditer(t))


def _numero(f: str) -> int | None:
    """Il numero dello scatto: «IMG_0012.JPG», «DSC00012.ARW», «12.jpg». «IMG_0012 (1).JPG», «20270112_1019.jpg»: non si sa."""
    m = re.fullmatch(r"(?i)[a-z]{0,8}[\s_-]{0,3}(\d{1,6})", f.rpartition(".")[0])
    return int(m[1]) if m else None


def appunti(file: list[str]) -> list[str]:
    """I file di testo della cartella dove puo' averlo segnato."""
    quali = [f for f in file if f.rpartition(".")[2].lower() in _TESTI and _numero(f) is None]
    return quali if len(quali) <= 4 else [f for f in quali if re.search(r"(?i)appunt|not[ae]|elenco|lista|leggimi|info|giro|ordine|notes?|list", f)][:4]


def intervalli(testo) -> list[dict] | None:
    """[{"in": "via Mameli 8", "da": 9988, "a": 9993, "senza": [..], "anche": [..]}]. [] = non ce ne sono; None = ce ne sono, e uno non si capisce."""
    fuori: list[dict] = []
    for riga in re.split(r"[\n;]+|(?<=[^\d\s.])\.(?=\s|$)", in_cifre(testo)):
        trovati = [m for m in _DA_A.finditer(riga) if not _UN_GIORNO.match(riga, m.end())]
        if not trovati:
            continue
        inizio = max((m.end() for m in re.finditer(r":\s", riga[:trovati[0].start()]) if _COMANDA.search(riga[:m.start()])), default=0)   # «dividi le foto: 1-10 cucina, 11-25 bagno»
        davanti = len(_nome(riga[inizio:trovati[0].start()])) >= 2   # il nome sta prima dei numeri, o dopo
        for k, m in enumerate(trovati):
            dopo = riga[m.end():trovati[k + 1].start() if k + 1 < len(trovati) else len(riga)]
            if davanti:
                nome, poi = _nome(_ultimo_pezzo(riga[trovati[k - 1].end():m.start()]) if k else riga[inizio:m.start()]), dopo[:len(dopo) - len(_ultimo_pezzo(dopo))] if k + 1 < len(trovati) else dopo
            else:
                nome, poi = _nome_dopo(dopo)
            if len(nome) < 2 or _COMANDA.search(nome) or (lette := _le_altre(poi)) is None:
                return None
            fuori.append({"in": nome, "da": int(m["da"] or m["da2"]), "a": int(m["a"] or m["a2"]), **lette})
    return fuori


def _ultimo_pezzo(t: str) -> str:
    """«, tranne la 7, viale Europa 31, attico: » fra due intervalli: il nome del secondo e' «viale Europa 31, attico»."""
    pezzi = re.split(r"(?<=,)|(?= e (?!la \d|le \d|anche|non|il \d))|(?= poi )", t)
    i = len(pezzi) - 1
    while i > 0 and not re.search(rf"(?i)[^\W\d_]{{2,}}\s+(?:[^,]*\s)?\d|^\W*(?:e |poi )", pezzi[i]) and re.search(rf"(?i)^\s*{_TIPO_DI_VIA}\b", pezzi[i - 1]):
        i -= 1
    return "".join(pezzi[i:])


def _le_altre(poi: str) -> dict | None:
    """Le foto nominate dopo l'intervallo: da lasciare fuori, o in piu'. None = ce n'e' una che non si sa perche' la nomina."""
    senza, anche, forse, prima, modo = [], [], [], [], None
    if _CONTRARIO.search(poi):   # «la 7 non è mossa», «anzi la 7 tienila»
        return None
    for pezzo in re.split(r"[,()]|\bma\b|(?=\be (?:la|le|il|i|non|anche|senza)\b)", poi):
        numeri = [int(x) for x in _NUM.findall(pezzo)]
        no, si = _FUORI_DOPO.search(pezzo), _ANCHE.search(pezzo)
        if not numeri:
            if prima and no and not si:   # «la 0008 è mossa, e non la uso»
                senza, forse, prima = senza + [n for n in prima if n not in senza], [n for n in forse if n not in prima], []
            modo = None
            continue
        modo = senza if no else anche if si else modo if modo is not None and re.fullmatch(r"(?i)\W*(?:e\s+)?(?:la|le|il|i)?[\s\d_a-z.-]{1,14}\W*", pezzo) else forse
        if modo is not forse and prima and re.match(r"(?i)\s*e\b", pezzo) and set(prima) <= set(forse):   # «la 45 e la 46 sono doppie»
            forse, numeri = [n for n in forse if n not in prima], prima + numeri
        modo.extend(n for n in numeri if n not in modo)
        prima = numeri
    return None if forse else {"senza": senza, "anche": anche}


def _nome(pezzo: str) -> str:
    """«e poi via Mameli 8, trilocale: foto» -> «via Mameli 8»."""
    t = _CODA.sub("", _RIEMPIE.sub("", pezzo.strip()[-200:]))
    return re.split(r"\s*[,:(]|\s[-–—]\s", t)[0].strip(" .\"'«»“”*") if not re.fullmatch(r"\W*", t) else ""


def _nome_dopo(pezzo: str) -> tuple[str, str]:
    t = re.sub(r"(?i)^[\s,:=→>-]*(?:(?:sono|è|e'|vanno|va|are|is|go|mettil[eaio]|spostal[eaio])\s+)?", "", pezzo[:200])
    testa = re.split(r"\s*[,(:]|\s[-–—]\s|\s+e\s*$|\s+(?:e|ma|tranne|senza|poi)\s", t)[0]
    return _nome(testa), t[len(testa):]


def dividi(righe: list[dict], file: list[str]) -> dict | None:
    """{"piano": {cartella: [file, in ordine di scatto]}, "restano": [foto che non sono di nessuno]}. None = non torna qualcosa."""
    numeri: dict[int, str] = {}
    foto = [f for f in file if f.rpartition(".")[2].lower() in _FOTO]
    for f in foto:
        n = _numero(f)
        if n is None:
            continue
        if n in numeri:   # «IMG_0012.JPG» e «DSC_0012.JPG», o la stessa in due formati: quale vuole?
            return None
        numeri[n] = f
    if len(righe) < 2 or not numeri:
        return None
    piano, presi = {}, set()
    dentro = lambda n, r: r["da"] <= n <= r["a"] if r["da"] <= r["a"] else n >= r["da"] or n <= r["a"]  # noqa: E731
    altrove = {n for r in righe for n in r["senza"] if not dentro(n, r)}   # «…e via Roma dalla 21 alla 35, la 7 è mossa»: la 7 e' di via Mameli (1/1/2027)
    for r in righe:
        da, a = r["da"], r["a"]
        suoi = sorted(n for n in numeri if da <= n <= a) if da <= a else sorted(n for n in numeri if n >= da) + sorted(n for n in numeri if n <= a)
        if da > a and not (max(numeri) >= da and da - a > 100):   # «dalla 30 alla 12»: detto al contrario, non e' la macchina che ricomincia
            return None
        if da not in suoi or a not in suoi:   # gli estremi ci devono essere, se no i numeri sono di un'altra cosa
            return None
        suoi = [n for n in suoi if n not in r["senza"] and n not in altrove] + [n for n in r["anche"] if n in numeri and n not in suoi]
        if any(n not in numeri for n in r["anche"]) or presi & set(suoi) or not suoi or any(liscio(c) == liscio(r["in"]) for c in piano):
            return None
        presi |= set(suoi)
        nome = re.sub(r'[\\/:*?"<>|]+', " ", r["in"]).strip(" .")
        piano[nome[:1].upper() + nome[1:] if nome.islower() else nome] = [numeri[n] for n in suoi]   # dettato a voce: «mare dalla 1 alla 20»
    messi = {f for ff in piano.values() for f in ff}
    return {"piano": piano, "restano": [f for f in foto if f not in messi]}


def _corto(nome: str) -> str:
    """«via dei Salici 2» -> «Salici»: senza il tipo di strada e senza il numero civico."""
    t = re.sub(rf"(?i)^{_TIPO_DI_VIA}\s+(?:(?:di|de|del|dello|della|dei|degli|delle|d)\s+|(?:dell|d)['’]\s?)?", "", nome.strip())
    return re.sub(r"[\s,]+(?:n\.?\s*)?\d{1,4}(?:[/ ]?[a-zA-Z])?$", "", t).strip() or nome


def esempio(chiesto, nomi: list[str]) -> tuple[str, str, int, bool] | None:
    """Com'e' fatto il nome che vuole: (che cosa prende del nome: «corto», «intero» o «ultima», che cosa c'e' in mezzo, quante cifre, minuscolo). «tipo Mameli 1, Mameli 2»."""
    t = str(chiesto or "")[:6000]
    for nome in nomi:
        for come, pezzo in (("intero", nome), ("corto", _corto(nome)), ("ultima", _corto(nome).split()[-1])):
            for m in re.finditer(rf"(?i)(?<![\w]){re.escape(pezzo)}(?P<s>\s?[-_.–]\s?|\s)(?P<n>0{{0,3}}1)(?!\w)", t):
                if come == "intero" or liscio(t[max(0, m.start() - 12):m.start()]).split()[-1:] != liscio(nome).split()[:1]:
                    return come, m["s"], len(m["n"]), m[0][:len(pezzo)].islower() and not pezzo.islower()
    return None


def nomi_nuovi(chiesto, piano: dict[str, list[str]]) -> dict[str, str]:
    """{file: nome nuovo}, {} = non vuole cambiare i nomi, o non si capisce come."""
    if not _lo_chiede(_RINOMINA, str(chiesto or "")[:6000]) or not re.search(r"(?i)\bnumer\w*|\bnumber\w*|(?<!\d)0{0,3}1(?!\d)", str(chiesto)[:6000]):
        return {}
    e = esempio(chiesto, list(piano))
    come, mezzo, cifre, basso = e or ("corto", " ", 1, False)
    pezzi = {c: {"intero": c, "corto": _corto(c), "ultima": _corto(c).split()[-1]}[come] for c in piano}
    if len({liscio(p) for p in pezzi.values()}) < len(pezzi):   # «via Roma 3» e «via Roma 12»: col nome corto non si distinguono
        pezzi, mezzo = {c: c for c in piano}, mezzo if e and come == "intero" else " - "
    return {f: (p.lower() if basso else p) + mezzo + str(i).zfill(cifre) for c, ff in piano.items() for p in [pezzi[c]] for i, f in enumerate(ff, 1)}


def nota(stato: dict, chiesto, testo: str, cartella: str, file: list[str], testi: dict[str, str]) -> str:
    """Sotto l'elenco della cartella: le chiamate pronte, una per ogni gruppo, coi nomi nuovi. "" = non e' il caso."""
    from . import in_ordine   # solo qui: e' lei che tiene il conto dei file gia' spostati
    prima = stato.get("in_ordine") or {}
    if "\n… altri " in str(testo) or _RESTANO_LI.search(str(chiesto or "")[:6000]) or _SOLO_COPIA.search(str(chiesto or "")[:6000]) and not re.search(r"(?i)\bspost|\bmove\b", str(chiesto)[:6000]) or prima.get("cartella") == cartella and prima.get("dove") or not (d := trova(chiesto, file, testi)):
        return ""
    stato["in_ordine"] = {"cartella": cartella, "chiesto": str(chiesto or ""), "file": file, "va_in": {f: c for c, ff in d["piano"].items() for f in ff}, "fermi": d["restano"], "restano": [], "dove": {}, "con_regole": True, "decisa": True, "dubbi": {},
                          "sicuri": [f for ff in d["piano"].values() for f in ff], "provati": [], "nomi": d["nomi"]}
    return (f"\n\nDIVISI DALL'APP, coi numeri da-a letti in {'«' + d['da'] + '»' if d['da'] in testi else d['da']}" + (", nell'ordine in cui sono state scattate e col nome nuovo gia' fatto" if d["nomi"] else "") + ". Falle tutte insieme, cosi' come sono:\n"
            + "\n".join(in_ordine._chiamata(chiesto, cartella, c, ff, d["nomi"]) for c, ff in d["piano"].items())
            + (f"\nRestano dove sono, perche' scartate o di nessuno: {in_ordine._virgolette(d['restano'])}. Nella risposta di' quali sono." if d["restano"] else ""))


def trova(chiesto, file: list[str], testi: dict[str, str]) -> dict | None:
    """{"piano", "restano", "nomi", "da": dove l'ha letto}. None = non e' il caso."""
    for da, t in [("la richiesta", str(chiesto or "")[:6000]), *testi.items()]:
        righe = intervalli(t) or []
        if any(_SCARTO.search(r["in"]) for r in righe):   # le scartate restano dove sono, se l'ha detto; se no lo decide l'AI
            if not _LASCIALE.search(str(chiesto or "")[:6000]):
                continue
            righe = [r for r in righe if not _SCARTO.search(r["in"])]
        if righe and (d := dividi(righe, file)):
            return {**d, "nomi": nomi_nuovi(chiesto, d["piano"]), "da": da}
    return None
