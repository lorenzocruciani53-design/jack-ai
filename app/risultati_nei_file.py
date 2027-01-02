"""Il risultato di un conto scritto dentro a una pagina web, a un .csv, o sopra ai dati dell'utente (2/1/2027).

pagina(): in un .html la tabella usciva con le barrette; qui diventano righe, celle o voci, secondo dove sta {{nome}}. sotto_la_testata(): «Nome;Punti» scritto dall'AI, e sotto di nuovo «Nome;Punti».
sopra(): l'utente ha chiesto davvero di cambiare quello che c'e' gia' scritto nel suo foglio? «Quanto deve ancora ciascuno dopo la modifica di ieri?» e' una domanda, e la quota vera diventava il resto da pagare. Nel dubbio no. Solo regole, sul server."""
from __future__ import annotations

import html
import json
import re

from .quale_riga import liscio

_SEGNO = re.compile(r"<(/?)(table|thead|tbody|tr|td|th|ul|ol|li|select|option|script|style|textarea|title|h1|h2|h3|button|label)\b[^<>]{0,400}>", re.I)


def _dentro(prima: str) -> str:
    """L'ultimo pezzo di pagina aperto e non ancora chiuso."""
    aperti: list[str] = []
    for m in _SEGNO.finditer(prima[-60_000:]):
        nome = m[2].lower()
        if not m[1]:
            aperti.append(nome)
        elif nome in aperti:
            while aperti.pop() != nome:
                pass
    return aperti[-1] if aperti else ""


_PEZZO_JS = re.compile(r"""//[^\n]*+|/\*(?:[^*]++|\*(?!/))*+(?:\*/)?|(?P<q>')(?:[^'\\\n]++|\\[\s\S])*+(?P<f>'?)|(?P<d>")(?:[^"\\\n]++|\\[\s\S])*+(?P<g>"?)|(?P<b>`)(?:[^`\\]++|\\[\s\S])*+(?P<h>`?)|(?<=[=(,:\[!&|?{};])[ \t]{0,4}/(?![/*])(?:[^/\\\[\n]++|\\.|\[(?:[^\]\\\n]|\\.){0,120}+\]){1,300}+/""")


def _virgolette(prima: str) -> str:
    """Le virgolette dentro cui si scrive, in uno script: "" se non ce ne sono. Conta solo lo script, e salta «\\'» e i commenti: «<h1>L'elenco</h1><script>const dati = {{punti}}», e l'apostrofo del titolo rompeva la pagina (2/1/2027)."""
    da = max(prima.lower().rfind("<script"), 0)
    js = prima[prima.find(">", da) + 1:][-400_000:]
    fine = None
    for m in _PEZZO_JS.finditer(js):
        fine = m
    if not fine or fine.end() != len(js) or not (quale := fine["q"] or fine["d"] or fine["b"]) or fine["f"] or fine["g"] or fine["h"]:
        return ""
    return "" if quale == "`" and (dopo := fine[0].rpartition("${"))[1] and "}" not in dopo[2] else quale


def pagina(v, prima: str, righe: list[list[str]], testata: bool, in_fila: str) -> str:
    """v scritto in quel punto della pagina. righe: il risultato come tabella di parole; testata: la prima riga sono i nomi delle colonne; in_fila: su una riga sola."""
    dove = _dentro(prima)
    if dove == "script":
        if fra := _virgolette(prima):   # const v = "{{chi}}": le virgolette le ha gia' messe lui
            return json.dumps(json.dumps(v, ensure_ascii=False, default=str) if isinstance(v, (list, dict)) else in_fila, ensure_ascii=False)[1:-1].replace("</", "<\\/").replace("'" if fra != '"' else "\0", "\\'").replace("`" if fra == "`" else "\0", "\\`")
        return json.dumps(v, ensure_ascii=False, default=str).replace("</", "<\\/")
    if prima.rfind("<") > prima.rfind(">"):   # <input value="{{chi}}">
        return html.escape(in_fila, quote=True)
    if not isinstance(v, (list, dict)) or dove in ("td", "th", "li", "style", "textarea", "title", "option", "h1", "h2", "h3", "button", "label"):
        return html.escape(in_fila, quote=False)
    if not v:
        return "<li>nessuno</li>" if dove in ("ul", "ol") else f"<tr><td>{'nessuno'}</td></tr>" if dove in ("table", "thead", "tbody") else "nessuno"
    scritte = [[html.escape(x, quote=False) for x in r] for r in righe]
    if dove == "tr" and (testata or len(scritte) > 1) and re.search(r"<tr\b[^<>]{0,400}>\s*\Z", prima, re.I):   # <tr>{{righe}}</tr>: una riga per ognuno, e la prima e' gia' aperta
        gia = bool(re.search(r"<th[\s>]", prima[max(0, prima.lower().rfind("<table")):], re.I))
        mette = ([] if not testata or gia else ["".join(f"<th>{x}</th>" for x in scritte[0])]) + ["".join(f"<td>{x}</td>" for x in r) for r in scritte[1 if testata else 0:]]
        return "</tr>\n<tr>".join(mette)
    if dove == "tr":
        return "".join(f"<td>{x}</td>" for r in scritte for x in r)
    if dove in ("ul", "ol"):
        return "\n".join(f"<li>{' - '.join(r)}</li>" for r in scritte[1 if testata else 0:])
    if dove == "select":
        return "\n".join(f"<option>{r[0]}</option>" for r in scritte[1 if testata else 0:])
    una = lambda r, che="td": "<tr>" + "".join(f"<{che}>{x}</{che}>" for x in r) + "</tr>"  # noqa: E731
    if dove in ("table", "thead", "tbody"):
        della_tabella = prima[max(0, prima.lower().rfind("<table")):]
        sue = [re.sub(r"<[^<>]{0,400}>", " ", x) for x in re.findall(r"(?is)<th(?:\s[^<>]{0,400})?>([^<>]{0,200}(?:<(?!/?t[hr])[^<>]{0,100}>[^<>]{0,200}){0,4})</th>", della_tabella[-20_000:])[-60:]]
        come = _ordine([html.unescape(x) for x in sue], righe) if testata and sue else None   # la testata l'ha gia' scritta l'AI, magari in un altro ordine
        return "\n".join(([] if not testata or come else [una(scritte[0], "th")]) + [una([r[i] for i in come] if come else r) for r in scritte[1 if testata else 0:]])
    if isinstance(v, list) and not testata and all(len(r) == 1 for r in scritte):
        riga = prima.rpartition("\n")[2]
        return "<ul>\n" + "\n".join(f"<li>{r[0]}</li>" for r in scritte) + "\n</ul>" if not re.sub(r"<[^<>]{0,400}>", "", riga).strip() and not re.search(r"<(?:p|span|h[1-6]|b|strong|em|a)\b[^<>]{0,400}>\s*\Z", riga, re.I) else html.escape(in_fila, quote=False)
    return "<table>\n" + "\n".join(([una(scritte[0], "th")] if testata else []) + [una(r) for r in scritte[1 if testata else 0:]]) + "\n</table>"


# come si chiama di solito una colonna: «Chi;Quanto» al posto di «Nome;Punti» e' una testata, «Gara;dei sacchi» no
_COLONNA = re.compile(r"(?:chi|cosa|che cosa|quando|dove|quant[oaie]|nom[ei]|cognome|data|giorn[oi]|mes[ei]|ann[oi]|or[ae]|punt[io]|punteggio|total[ei]|euro|import[oi]|prezz[oi]|cost[oi]|spes[ae]|person[ae]|categori[ae]|voc[ei]|squadr[ae]|class[ei]|quantita|numer[oi]|n|posto|posizione|codic[ei]|tipo|stato|rest[oi]|quot[ae]|"
                      r"bambin[oi]|alunn[oi]|prodott[oi]|articol[oi]|descrizione|motivo|perche|note|telefono|indirizzo|eta|vot[oi]|media|tempo|resta|mancano|email|deve|versato|pagato|saldo)\b")


_DI_NUMERI = re.compile(r"(?:quant[oaie]|quantita|ann[oi]|or[ae]|punt[io]|punteggio|total[ei]|euro|import[oi]|prezz[oi]|cost[oi]|spes[ae]|numer[oi]|n|posto|posizione|rest[oi]|resta|quot[ae]|eta|vot[oi]|media|deve|versato|pagato|saldo|tempo|mancano)\b")
_DI_PAROLE = re.compile(r"(?:chi|cosa|che cosa|dove|nom[ei]|cognome|person[ae]|categori[ae]|voc[ei]|squadr[ae]|tipo|stato|bambin[oi]|alunn[oi]|prodott[oi]|articol[oi]|descrizione|motivo|perche|note|indirizzo|email)\b")


def _genere(valori: list[str]) -> str:
    """Di che cosa e' piena una colonna: «n» numeri, «p» parole, "" = non si sa."""
    pieni = [x for x in valori[:400] if x.strip()]
    numeri = sum(bool(re.fullmatch(r"\s*[-−–]?(?:€ ?)?\d[\d.,:]*+ ?(?:€|euro|%|ore|h|punti)?\s*", x)) for x in pieni)
    return "" if not pieni else "n" if numeri * 10 >= 9 * len(pieni) else "p" if numeri == 0 else ""


def _ordine(scritte: list[str], righe: list[list[str]]) -> list[int] | None:
    """Le colonne che ha scritto l'AI nella testata, e quali sono delle nostre: [1, 0] = al contrario. None = non e' la nostra testata, o ne ha di piu': ci va anche la nostra."""
    nostre, sue = [_PIANO(x) for x in righe[0]], [_PIANO(x) for x in scritte]
    if len(sue) != len(nostre) or not all(sue) or len({*nostre}) < len(nostre) or len({*sue}) < len(sue):
        return None
    if sue == nostre:
        return [*range(len(nostre))]
    if {*sue} == {*nostre}:
        return [nostre.index(x) for x in sue]
    dentro = {_PIANO(x) for r in righe[1:400] for x in r}
    if len(sue) < 2 or any(x in dentro or re.search(r"\d", x) for x in sue) or not all(x in nostre or _COLONNA.match(x) for x in sue):
        return None
    # «Quanti;Chi» al posto di «Nome;Punti»: quale va sotto quale lo dice quello che c'e' dentro, non il posto (il revisore, 2/1/2027)
    libere, fuori = [i for i, x in enumerate(nostre) if x not in sue], []
    di = {i: _genere([r[i] for r in righe[1:] if i < len(r)]) for i in libere}
    for j, x in enumerate(sue):
        if x in nostre:
            fuori.append(nostre.index(x))
            continue
        vuole = "n" if _DI_NUMERI.match(x) else "p" if _DI_PAROLE.match(x) else ""
        forse = [i for i in libere if not vuole or not di[i] or di[i] == vuole]
        if not forse or len(forse) > 1 and j not in forse:
            return None
        fuori.append(forse[0] if len(forse) == 1 else j)
        libere.remove(fuori[-1])
    return fuori


_PIANO = lambda x: " ".join(re.findall(r"[^\W_]+", liscio(str(x))))  # noqa: E731


def sotto_la_testata(prima: str, righe: list[list[str]], segno: str = ";") -> list[list[str]] | None:
    """La riga subito sopra a {{nome}} e' gia' quella coi nomi delle colonne? Allora le nostre righe senza la testata, e nell'ordine che ha scelto l'AI. None = no."""
    if not prima.endswith("\n") or not righe:
        return None
    sopra = [r for r in prima.split("\n") if r.strip()]
    if segno == "|" and sopra and re.fullmatch(r"[\s|:-]{3,}", sopra[-1]) and "-" in sopra[-1]:
        sopra = sopra[:-1]
    if not sopra:
        return None
    come = _ordine([x.strip(' "') for x in (sopra[-1].strip().strip("|") if segno == "|" else sopra[-1]).split(segno)], righe)
    return None if come is None else [[r[i] for i in come] for r in righe[1:]]


def riga_csv(r: list[str], segno: str = ";") -> str:
    return segno.join(f'"{x}"'.replace('"', '""')[1:-1] if re.search(rf'[{segno}"\n]', x) else x for x in r)


# ---- sopra ai dati dell'utente. La frase deve COMINCIARE con l'ordine («Lia aggiorna il foglio ogni mese» no), e la cosa da cambiare venire subito dopo («riscrivi la mail con la quota di ognuno» no)
_GARBO = r"(?:(?:e|ed|ok|okay|bene|jack|ecco|poi|dopo|quindi|infine|allora|adesso|ora|subito|intanto|anche|pure|tu|a questo punto|gia' che ci sei|una volta fatto|alla fine|se riesci|se puoi),? ){0,4}"
_RADICI = {"aggiorna": ("aggiorna", "aggiorni", "aggiornare", "aggiornassi", "aggiornat"), "sistema": ("sistema", "sistemi", "sistemare", "sistemassi", "sistemat"), "compila": ("compila", "compili", "compilare", "compilassi", "compilat"), "modifica": ("modifica", "modifichi", "modificare", "modificassi", "modificat"),
           "correggi": ("correggi", "correggi", "correggere", "correggessi", "corrett"), "riempi": ("riempi", "riempi", "riempire", "riempissi", "riempit"), "sostituisci": ("sostituisci", "sostituisci", "sostituire", "sostituissi", "sostituit"), "riscrivi": ("riscrivi", "riscrivi", "riscrivere", "riscrivessi", "riscritt"),
           "cambia": ("cambia", "cambi", "cambiare", "cambiassi", "cambiat"), "rifai": ("rifai", "rifai", "rifare", "rifacessi", "rifatt"), "alza": ("alza", "alzi", "alzare", "alzassi", "alzat"), "aumenta": ("aumenta", "aumenti", "aumentare", "aumentassi", "aumentat"), "abbassa": ("abbassa", "abbassi", "abbassare", "abbassassi", "abbassat"),
           "riduci": ("riduci", "riduci", "ridurre", "riducessi", "ridott"), "sovrascrivi": ("sovrascrivi", "sovrascrivi", "sovrascrivere", "sovrascrivessi", "sovrascritt"), "aggiusta": ("aggiusta", "aggiusti", "aggiustare", "aggiustassi", "aggiustat"), "raddoppia": ("raddoppia", "raddoppi", "raddoppiare", "raddoppiassi", "raddoppiat"), "azzera": ("azzera", "azzeri", "azzerare", "azzerassi", "azzerat"), "arrotonda": ("arrotonda", "arrotondi", "arrotondare", "arrotondassi", "arrotondat"),
           "ricalcola": ("ricalcola", "ricalcoli", "ricalcolare", "ricalcolassi", "ricalcolat"), "porta": ("porta", "porti", "portare", "portassi", "portat")}
_IMPERATIVO, _MI_FAI, _INFINITO, _CHE_TU, _FATTO = ("|".join(sorted({r[n] for r in _RADICI.values()}, key=len, reverse=True)) for n in range(5))
_INFINITO = "|".join(x[:-1] for x in _INFINITO.split("|"))   # «aggiornar», per «aggiornarmi» e «aggiornarle»
_LO = r"(?P<lo>(?:m[ei]|ce|ve|te|glie)?(?:l[oaie]|ne))"
_COMINCIA = re.compile(rf"{_GARBO}(?:(?:{_IMPERATIVO})(?:mi|ci|{_LO})?|(?:(?:mi |ci )?(?:puoi|potresti|riesci a|riusciresti a|devi|dovresti|bisogna|bisognerebbe|c'e'? da|ci sarebbe da|ti chiedo di|voglio|vorrei|vogliamo|dobbiamo|devo|dovrei)) (?:{_INFINITO})(?:e|mi|ci|{_LO.replace('<lo>', '<lo2>')})"
                       rf"|(?:voglio|vorrei) che (?:tu )?(?:mi )?(?:{_CHE_TU})|(?:mi|ci) (?:{_MI_FAI})|(?:me|ce) (?P<lo3>l[oaie]) (?:{_MI_FAI}))\b(?P<dopo>.*)", re.S)
_ARTICOLI = r"(?:\s?(?:il|lo|la|i|gli|le|l'|un po'|tutt[oaie]|quest[oaie]|quell[oaie]|quel|quei|mi[oa]|miei|mie|nostr[oaie]|tu[oa]|suo|sua|anche|pure|solo|subito|bene|per bene|direttamente|a tutti|di \d+ euro|stess[oaie]))*"
_COSE = r"(?:fogli[oa]?|file|excel|tabell[ae]|colonn[ae]|casell[ae]|cell[ae]|elenco|elenchi|list[ae]|registro|prospetto|valor[ei]|numeri|dati|cifre|righ[ae])"
_ALTRA_COSA = re.compile(r"\b(?:letter[ae]|mail|email|messaggi\w*|presentazion[ei]|diapositiv[ae]|volantin\w|riassunt\w|tem[ai]|word|pdf|chat|rispost[ae]|test[oi]|titol[oi]|discors\w|modul[oi]|nuov[oa] (?:fogli|file|excel|tabell)\w*|(?:fogli|file|excel|tabell)\w* nuov[oa]|cre[ai]\w*|fammi|preparami|prepara)\b")
_DI_SE = re.compile(rf"{_GARBO}(?:devo|dobbiamo|dovrei|dovremmo|vorrei|vorremmo|voglio|vogliamo) (?!che )")   # «devo aggiornare le quote io stasera»: lo fa lui
_IO_E_POI = re.compile(r"\b(?:ma|pero|prima|io|a mano|non so|poi|domani|stasera|piu tardi|prossim\w+|intanto|di persona)\b")
_POI_LO_DICE = re.compile(r",? (?:(?:e|ed|poi|cosi) ){0,2}(?:(?:dimmel|dammel|dim+el|mandamel|elencamel|mostramel|leggimel)[oaie]\b|scrivi(?:l[oaie]|mel[oaie])? qui\b|qui (?:sotto|sopra|in chat)\b)")
_E_QUANTO_VIENE = re.compile(r"[,;:]? (?:(?:e|ed|poi|cosi) ){0,2}(?:dimmi|quant[oaie]|che cosa succede|come viene)\b")
_SE_FOSSE = re.compile(rf"{_GARBO}(?:mi |ci )?(?:cambi|arrotond|alz|aument|abbass|riduc|raddoppi|azzer|ridott)")
_IN_ALTRO_MODO = re.compile(r" in (?:dollar|euro|sterlin|franch|yen|lir[ae]|percentual|letter|parole|ingles|frances|spagnol|tedesc|ore\b|minut|litr|chil|metr|ordine\b|maiuscol|minuscol)")
_GENERICA = re.compile(r"(?:tabell[ae]|elenco|elenchi|list[ae]|valor[ei]|numeri|dati|cifre|righ[ae]|registro|prospetto)")
_SPESSO = re.compile(r"\b(?:ogni (?:mese|giorno|sera|settimana|anno|volta|mattina|lunedi|venerdi)|sempre|di solito|tutti i (?:mesi|giorni)|tutte le (?:sere|settimane|mattine)|la (?:sera|domenica|mattina)\Z|da sol[oa])\b")
_SOLO_VEDERE = re.compile(r"\b(?:(?:solo|soltanto|solamente|giusto) (?:di |per )?(?:veder|saper|guardar|dir|legger)\w*|(?:qui |solo )in chat|qui nella risposta|a voce|senza (?:salvar|cambiar|toccar|modificar|scriver|aggiornar)\w*)\b")
_NON_SI_TOCCA = re.compile(rf"\bnon (?:\w{{2,3}} )?(?:tocc|modific|cambi|aggiorn|sovrascriv|scriver\w* su|salv|corregg|sistem)\w*{_ARTICOLI}\s?(?P<che>[\w.]+(?: altro)?)?")


def _la_sua(c: str) -> str:
    """Il nome di una sua colonna, al singolare e al plurale: «Quota» e «le quote»."""
    return re.escape(c[:-1]) + ("h?" if c[-2] in "cg" else "") + "[aeio]" if re.fullmatch(r"[a-z]{3,}[aeio]", c) else re.escape(c)


_SCRIVILO_LI = re.compile(r"(?:\A|[.;:!?,\n] ?|\b(?:e|poi) )(?:(?:per favore|jack|poi|puoi|potresti|me|mi),? )?(?:scriv|segn|mett|riport|inseri|aggiung)(?!\w*(?:vo|vano|to|ta|ti|te)\b(?! nel))\w{0,9}\b(?P<cosa>[^.;:!?\n]{0,80}?)\b(?:(?:nel|nello|nella|sul|dentro al|dentro alla) (?P<dove>foglio|file|excel|tabella)|(?:in|su|dentro) (?=[\w .-]{2,60}?\.xls[xm]\b))(?P<file>(?: ?[\w-]{1,30}){1,5}?\.xls[xm]\b)?(?! (?:nuov|bianc|a parte))")


def scrivilo_li(chiesto, doc: str) -> bool:
    """«Scrivi nel foglio quanto deve ognuno»: le caselle vuote di quel foglio si riempiono."""
    nome = re.split(r"[\\/]", liscio(doc))[-1]
    return any((not m["file"] or m["file"].strip() == nome) and not re.search(r"\bnon\b", m["cosa"]) for m in _SCRIVILO_LI.finditer(" ".join(liscio(str(chiesto or "")[:6000]).split())))


# «sistema le quote dalla più alta alla più bassa», «correggi la quota di Ada se è sbagliata», «modifica le quote per vedere quanto deve», «aggiorna le quote solo a mente»: non e' un ordine di riscriverle (2/1/2027: le riscriveva, e senza chiedere)
_NON_DAVVERO = re.compile(r"\bdal(?:la|le)? (?:piu|meno|prim\w|a)\b|\bin ordine\b|\balfabetic|\bper (?:vedere|capire|sapere|prova|finta|ipotesi)\b|\ba mente\b|\bse (?:e'?|sono|serve|servono|necessari|c'e'|ci sono|vedi|trovi|noti|non|sbagliat|qualcos|ti sembra|pensi)|\b(?:eventual|ipotizz|simul|facciamo finta|proviamo)\w*")
_POI_SI_VEDE = re.compile(r"[ ,;:.]{0,3}(?:(?:e|poi|cosi'?) ){0,2}(?:vediamo|guardiamo|vedi un po|si vede|vedo|(?:cosi'? )?per (?:vedere|capire|sapere|prova))\b")


def sopra(chiesto, colonne=(), documento: str = "") -> bool:
    """Ha chiesto di cambiare quello che nel suo foglio c'e' gia'? Ci vuole un ordine, e che la cosa da cambiare sia il foglio, una sua colonna o quel documento. Nel dubbio no: la scrittura pronta l'AI ce l'ha lo stesso, e decide lei (2/1/2027, rifatto dopo tre revisioni)."""
    t = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").replace("\n", " ; ").split())
    t = re.sub(r",? ?\b(?:per (?:favore|piacere|cortesia)|grazie|please)\b ?,?(?: |(?=[.;!?]|\Z))", " ", t)
    sue = [_la_sua(c) for c in (" ".join(liscio(str(x)).split()) for x in colonne) if len(c) >= 3]
    nome = re.sub(r"\.\w{2,5}\Z", "", re.split(r"[\\/]", liscio(str(documento or "")))[-1]).strip()
    file = rf"{re.escape(nome)}(?:\.\w{{2,5}})?" if len(nome) >= 3 else r"(?!)"
    il_file = rf"(?:{file}|(?:fogli[oa]?|file|excel|tabella|documento|elenco|registro)\b(?: (?:excel|dei|delle|degli|di))?(?: {file})?)"
    cosa = rf"(?:{file}|{'|'.join(sue)})" if sue else file
    quella = re.compile(rf"{_ARTICOLI}\s?(?:(?P<cosa>{_COSE})|(?P<sua>{cosa})|(?P<tutto>\btutto))(?!\w)(?P<resto>.*)", re.S)
    if _SOLO_VEDERE.search(t) or any((che := m["che"] or "") and not che.endswith(" altro") and (re.fullmatch(rf"(?:niente|nulla|originale|{_COSE}|documento)", che) and che not in ("colonna", "colonne", "casella", "caselle", "riga", "righe") or nome and che.startswith(nome)) for m in _NON_SI_TOCCA.finditer(t)):
        return False
    un_altro = re.compile(rf"{_GARBO}(?:mi |ci |(?:puoi|potresti|devi) )?\w+{_ARTICOLI} ?(?:foglio |file |excel )?((?:[\w-]{{1,30}}+ ?){{1,4}})\.(?:xls[xm]?|ods|csv)\b")
    file_vero = rf"(?:{re.escape(nome)}\.\w{{2,5}}|(?:fogli[oa]?|file|excel|documento|tabella)(?: (?:excel|di|dei|delle|degli|della|del))? {re.escape(nome)})" if len(nome) >= 3 else r"(?!)"
    prima, era_altro = "", False   # quello che ha detto fin li': «apri soci.xlsx e aggiornalo»
    for frase in re.findall(r"[^.;!?]*(?:\.(?=\w)[^.;!?]*)*(?:[.;!?]|\Z)", t):
        domanda = frase.endswith("?")
        for pezzo in re.split(rf", |: | (?:e|ed|ma|poi) (?={_GARBO}(?:{_IMPERATIVO}|scriv|mett|salv|riport|insert|inserisc|dimm|fammi|mi |me |puoi |nell))", frase.rstrip(".;!? ").strip()):
            pezzo = pezzo.strip()
            lontano = _SPESSO.search(pezzo) or _ALTRA_COSA.search(pezzo) or (un := un_altro.match(pezzo)) and not un[1].strip().endswith(nome or "?") or re.search(r" (?:li|la|quella|la copia)\Z", pezzo) and re.search(r"\b(?:copi|duplic|salv|mett|scriv|riport)\w* .{0,60}?\.(?:xls|ods|csv)", prima)   # «aggiorna il foglio cassa.xlsx con quanto manca da soci.xlsx»
            col_file = re.search(rf"\b(?:{file_vero}|(?:nel|nello|nella|sul|il|lo|del|questo|quel|mio) (?:mio |suo )?(?:foglio|file|excel))(?!\w)", pezzo)
            pezzo = re.sub(rf"\A({_GARBO})(?:in {file_vero}|nel (?:mio )?(?:foglio|file|excel)(?: {re.escape(nome)})?),? (?=(?:{_IMPERATIVO})\b)", r"\1", pezzo) if col_file else pezzo   # «in soci.xlsx cambia le quote»
            dopo_di_lui = t[t.find(pezzo) + len(pezzo):]
            if _DI_SE.match(pezzo) and _IO_E_POI.search(pezzo + dopo_di_lui[:40]) or not col_file and (_IN_ALTRO_MODO.search(pezzo) or _POI_LO_DICE.search(pezzo) or _POI_LO_DICE.match(dopo_di_lui) or _SE_FOSSE.match(pezzo) and "colonna" not in pezzo and _E_QUANTO_VIENE.match(dopo_di_lui)):
                lontano = True
            lontano = lontano or _NON_DAVVERO.search(pezzo) or _POI_SI_VEDE.match(dopo_di_lui) or re.search(r" (?:e|poi|cosi'?) (?:vediamo|guardiamo|si vede)\b", pezzo)
            if not domanda and not lontano and (
                    not re.search(r"\b(?:dimm\w+|quant[oaie]|dire|sapere)\b", dopo_di_lui) and re.match(rf"{_GARBO}(?:in {file_vero} |nel (?:mio )?(?:foglio|file|excel) )(?:togli|leva|sottrai|aggiungi)\w* (?:[^;]{{0,60}} )?d?(?:al|alla|alle|ai|agli|il|la|le)\w* ?{cosa}(?!\w)", pezzo)
                    or re.match(rf"{_GARBO}(?:la |le |il |i )(?:colonna )?{cosa} l[aeio] (?:voglio|vorrei) (?:{_FATTO})[oaie]\b", pezzo) and col_file
                    or col_file and re.match(rf"{_GARBO}(?:salva|scrivi|metti)(?:l[oaie])? (?:tutto )?(?:nel|sul|nello|in) ", pezzo) and re.search(rf"(?:\A|[.;:!?,] ?| e |  ?){_GARBO}(?:togli|leva|sottrai|aggiungi|somma|dividi|moltiplica)\w* (?:[^.;:!?]{{0,60}} )?d?(?:al|alla|alle|ai|agli|il|la|le)\w* ?{cosa}(?!\w)[^.;:!?]{{0,60}}\Z", prima.strip())):
                return True   # «togli dalla quota quello che hanno versato e salva nel foglio»
            if (m := _COMINCIA.match(pezzo)) and not lontano:
                chiede = re.match(rf"{_GARBO}(?:mi |ci |me |ce |puoi|potresti|riesci|riusciresti)", pezzo)
                if not domanda or chiede:
                    dopo, lo = m["dopo"], m["lo"] or m["lo2"] or m["lo3"]
                    conto = re.match(rf"{_GARBO}(?:mi |ci |(?:puoi|potresti|devi|vorrei|voglio) )?(?:ricalcol|port)", pezzo)
                    if lo and not conto:   # «aggiornalo»: che cosa, l'ha detto prima
                        if not re.match(r" (?:se|quando|come)\b", dopo) and not era_altro and re.search(rf"\b{il_file}(?!\w)|\b{cosa}(?!\w)|\b{_COSE}\b", prima + " " + t[t.find(pezzo) + len(pezzo):][:30]):
                            return True
                    elif q := quella.match(dopo):
                        resto = q["resto"] or ""
                        di_altro = re.match(r" (?:del |della |dell')(?!\d)(\w+)", resto)
                        if q["cosa"] and _GENERICA.fullmatch(q["cosa"]) and not col_file and not re.search(rf"\b{file_vero}(?!\w)", resto) and not (not resto.strip() and re.match(rf"{_GARBO}(?:mi |ci |(?:puoi|potresti|devi) )?(?:compil|riemp)", pezzo)):   # «modifica la tabella che mi hai fatto prima», «correggi i valori se vedi errori»
                            pass
                        elif (di_altro and not re.match(rf"(?:{_COSE}|{file}|soc\w+|document\w+)\Z", di_altro[1])) or re.match(r" (?:se|quando)\b", resto) and re.match(rf"{_GARBO}cambia", pezzo):
                            pass
                        elif conto:   # «ricalcola le quote» da solo vuol dire «dimmele»: serve che dica dove, o «e salva»
                            dopo_ancora = t[t.find(pezzo) + len(pezzo):]
                            if not q["tutto"] and (re.search(rf"\b(?:nel|nello|nella|sul|sullo|sulla|in) {il_file}", resto) or re.match(r" e (?:salva(?:l[oaie])?|aggiorna(?:l[oaie])?)\b(?! (?:tutto )?in un)", dopo_ancora) or "port" in conto[0] and q["sua"] and re.match(r" a (?:tutti )?\d", resto)):
                                return True
                        elif re.match(r"(?: [\w.]+){0,4} in (?:una?|qualche) ", resto):   # «sistemami i dati in una tabella qui»
                            pass
                        elif not q["tutto"] or not resto.strip() and re.search(rf"\b{il_file}(?!\w)", prima):
                            return True
            if not domanda and not lontano:
                if re.match(rf"{_GARBO}(?:in {file} |(?:nel|nello|nella|sul) {il_file} )?{_ARTICOLI}\s?(?:{_COSE} )?(?:{cosa}|{_COSE})(?: [\w.]+){{0,3}} (?:(?:va|vanno) (?:{_FATTO})[oaie]|(?:e'? da|sono da|sarebbe da|sarebbero da) (?:{_INFINITO})e)\b(?! o\b)", pezzo) and " non " not in f" {pezzo} ":
                    return True   # «la colonna Quota va aggiornata»
                if re.match(rf"{_GARBO}(?:metti|rimetti)(?:mi)?{_ARTICOLI}\s?(?:a posto)?{_ARTICOLI}\s?(?:{cosa}|{_COSE})\b.{{0,40}}", pezzo) and " a posto" in pezzo:
                    return True
                scrive = re.match(rf"{_GARBO}(?:(?:nella|sulla) colonna (?:{cosa})\s(?:mi |ci )?)?(?:scriv|mett|inserisc|riport|salv|segn)(?:i|a)(?:mi|ci|{_LO})?\b", pezzo)
                if scrive and (re.match(rf"{_GARBO}(?:nella|sulla) colonna", pezzo) or re.search(rf"\b(?:nella|sulla) colonna (?:{cosa})(?!\w)|\bal posto d(?:i|el|ella|elle|ei)\b", pezzo) or scrive["lo"] and not era_altro and re.search(rf"\b(?:nel|nello|nella|sul|sullo|sulla|in) (?:stess[oa] )?{il_file}", pezzo) and re.search(rf"\b{cosa}(?!\w)", prima)):
                    return True   # «nella colonna Quota scrivi…», «ricalcola le quote e scrivile nel foglio»
            if _ALTRA_COSA.search(pezzo):
                era_altro = True
            elif re.search(rf"\b(?:{il_file}|{cosa})(?!\w)", pezzo):
                era_altro = False
            prima += " " + pezzo
    return False
