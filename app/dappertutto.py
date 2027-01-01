"""«Me lo cambi dappertutto? L'anno scorso ne ho dimenticato uno» (31/12/2026).

Provando Jack con un'AI vera, nel sito del minigolf: il ridotto passava da 6 a 7 euro, lei ha cambiato il listino e ha risposto che era tutto a posto. Restavano la pagina principale, quella dei gruppi e il
calcolo del totale. Contare dove sta ancora il valore di prima e' un lavoro da programma: dopo ogni cambio si guardano gli altri file della stessa cartella, e quello che c'e' ancora si dice subito, con la riga.

Gira sul PC (file_pc.cambia_testo) e sul server (i file della cartella aperta in Jack Code). Solo regole: chi decide se una riga parla della stessa cosa e' l'AI, che le ha tutte davanti."""
from __future__ import annotations

import html
import re

_I = re.IGNORECASE
_DETTO = re.compile(r"\b(?:dappertutto|dovunque|ovunque|da tutte le parti|in ogni (?:file|pagina|document\w|foglio|posto|punto|parte)|tutte le volte che (?:c['’]è|compare|appare)|nelle pagine|nei file|in tutto il sito|everywhere|wherever|[üu]berall|partout|en todas partes|em todo lugar)\b|"
                    r"\b(?:in|su|da|nei|nelle|negli)\s{0,2}(?:tutt[ie]\s{1,3}(?:e\s{1,3}(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\d{1,3})\s{1,3})?(?:(?:i|gli|le|quei|quelle)\s{1,3})?)(?:file|pagin\w{1,2}|document\w|fogli|post\w|punt\w)\b|\b(?:in|per|su)\s{1,3}tutt[ao]\s{1,3}(?:la|il|lo|quella|quel)\s{1,3}(?:cartella|documento|file|foglio|sito|programma|progetto|elenco)\b|\bin all (?:the )?(?:files|pages|documents)\b", _I)
_NUMERO = re.compile(r"(?<![\w.,])\d{1,7}(?:[.,]\d{1,3}){0,3}(?![\w]|[.,]\d)")
_FILA = re.compile(r"\+?\d(?:[ ./\-]{0,2}\d){5,17}")
# quello che c'e' accanto a qualunque numero, o in qualunque richiesta: non dice di che cosa si parla
_GENERICHE = frozenset("euro euros prezzo prezzi costo costi costa costano cifra importo totale anno anni mese mesi settimana settimane giorno giorni volta volte notti posti ore minuti metri litri chili persona persone dalle alle dopo prima fino oltre sotto sopra cambia cambiare cambi cambiami passa passano "
                       "diventa sito pagina pagine file foglio documento documenti cartella testo nome tutto tutti tutte ogni quello quella questo questa solo della delle dello degli nella nelle nello price cost total year month from with that this change page".split())
SEGNO = "ANCORA DA CAMBIARE"
MASSIMO = 12


def chiesto(testo) -> bool:
    return isinstance(testo, str) and bool(_DETTO.search(testo[:6000]))


def _liscio(t) -> str:
    return " ".join(html.unescape(str(t or "")).replace("\xa0", " ").lower().split())


def _n(x: str) -> str:
    """«6,00» e «6» sono lo stesso numero, «1.200» e «1200» anche."""
    x = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", x)
    x = x.replace(",", ".")
    return x.rstrip("0").rstrip(".") if "." in x else x


def _numeri(t: str) -> list[str]:
    return [_n(m[0]) for m in _NUMERO.finditer(t)]


def che_cosa(cerca, nuovo) -> tuple[str, str] | None:
    """Che cosa e' cambiato davvero: ("numero", «6») o ("testo", «via roma 5»). None = non si sa, o e' troppo poco per cercarlo altrove."""
    a, b = _liscio(cerca), _liscio(nuovo)
    if not a or a == b or len(a) > 400:
        return None
    if b and _NUMERO.sub("#", a) == _NUMERO.sub("#", b):
        soli = list(dict.fromkeys(x for x, y in zip(_numeri(a), _numeri(b)) if x != y))
        if len(soli) == 1 and len(soli[0].replace(".", "")) <= 5:
            return "numero", soli[0]
    pa, pb = a.split(" "), b.split(" ") if b else []
    while pa and pb and pa[0] == pb[0]:
        pa, pb = pa[1:], pb[1:]
    while pa and pb and pa[-1] == pb[-1]:
        pa, pb = pa[:-1], pb[:-1]
    if not pa and pb:   # «Ditta Verdi» diventa «Ditta Verdi Srl»: quello di prima e' «ditta verdi», dove il resto non c'e'
        return ("testo", v) if (v := _allungato(a, b)[0]) else None
    resto = " ".join(pa).strip(" .,;:!?\"'«»()<>/")
    return ("testo", resto) if len(re.sub(r"[\W_]", "", resto)) >= 4 else None


def _allungato(a: str, b: str) -> tuple[str, str]:
    """(quello di prima, com'e' adesso) quando si e' solo aggiunto qualcosa: con le due o tre parole che ha accanto. ("", "") = troppo poco per cercarlo."""
    pa, pb, davanti = a.split(" "), b.split(" "), []
    while pa and pb and pa[0] == pb[0]:
        davanti, pa, pb = [*davanti, pa[0]], pa[1:], pb[1:]
    if davanti:
        prima, dopo = davanti[-3:], davanti[-3:] + pb[:len(pb) - len(pa)]
    else:
        n = len(pb) - len(pa)
        prima, dopo = pa[:3], pb[:n] + pa[:3]
    segni = " .,;:!?\"'«»()<>/"
    prima, dopo = " ".join(prima).strip(segni), " ".join(dopo).strip(segni)
    return (prima, dopo) if len(re.sub(r"[\W_]", "", prima)) >= 4 and prima != dopo else ("", "")


def di_che_parla(cerca, righe, sue) -> list[str]:
    """Le parole dell'utente che stanno anche accanto a quello che ha cambiato: «ridotto»."""
    li = set(re.findall(r"[^\W\d_]{4,}", _liscio(f"{cerca} {' '.join(map(str, righe))}"[:4000])))
    dette = re.findall(r"[^\W\d_]{4,}", _liscio(sue if isinstance(sue, str) else " ".join(map(str, sue or ())))[:6000])
    return list(dict.fromkeys(p for p in dette if p in li and p not in _GENERICHE))[:6]


# un valore solo, coi soldi o con un'altra misura: «10 euro», «2 giorni», «12 persone» (la disdetta passava da 2 a 5 giorni, e con lei le prenotazioni, i guasti e le chiavi, 1/1/2027)
_UN_VALORE = re.compile(r"(?:(?:almeno|entro|massimo|al massimo|circa|ogni|at least|within)\s)?(?:[€$£]\s?)?(?:\d{1,4}(?:[.,]\d{1,2})?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|quindici|venti|trenta)\s?(?:€|\$|£|euro?|eur|%|cent\w*|giorn[oi]|settiman[ae]|mes[ei]|ann[oi]|or[ae]|minut[oi]|second[oi]|km|chilometri|m|mt|metri|cm|mm|mq|l|litri|kg|"
                        r"chil[oi]|g|grammi|etti|person[ae]|post[oi]|volt[ae]|copi[ae]|pezz[oi]|punt[oi]|notti|gradi|days?|weeks?|months?|years?|hours?|minutes?|people)?"
                        r"(?:\s(?:prima|dopo|in anticipo|d['’]anticipo|di anticipo|di preavviso|al giorno|al mese|all['’]anno|a testa|a persona|a notte|l['’]un[oa]|in advance|before|after|ahead|each|per (?:person|night|day)))?", _I)   # «2 giorni prima», e con la disdetta cambiava anche la prenotazione


# «Tutti i 10 euro diventano 12», «tutto quello che costa 10 euro»: le vuole tutte, qualunque cosa ci sia scritto accanto
_TUTTI_QUELLI = re.compile(r"\btutt[aeio]\s{1,3}(?:(?:i|gli|le|quanti|da)\s{1,3})?(?:\d|prezz\w|import\w|cost\w|quell\w|cio|tariff\w)|\btutt[oi]\s{1,3}(?:a|da|passa\w{0,2}|divent\w{1,4}|va|vanno|sale|salgono|scend\w{1,4})\s|\bogni\s{1,3}(?:\d|prezzo|importo|cosa|tariffa)|\bqualunque\b|\b(?:all|every)\s{1,3}(?:the\s{1,3})?(?:\d|[€$£]|price|amount)", _I)
# «Tutti i prezzi restano uguali», «la tessera lasciala stare»: di quelle righe parla per dire che non si toccano
_RESTANO = re.compile(r"\b(?:rest(?:a|ano|i|ino|are|er[àa]|eranno)|riman\w{2,8}|lasci\w{1,8}|uguali?|invariat\w|fermi|com['’]è|com['’]e['’]?|come (?:sono|stanno|era|erano)|stess[ieao]|non (?:\w{1,4} )?(?:cambi\w*|tocc\w*|modific\w*|aument\w*|si tocc\w*|si cambi\w*|vann?o)|stays?|same|unchanged|keep|leave)\b|\bno$|^(?:e )?non (?:per |su |nel |nella )?(?:(?:il|lo|la|le|i|gli) |l['’]|quell)", _I)
_TRANNE = re.compile(r"\b(?:tranne|eccetto|salvo|a parte|escluso|esclusa|esclusi|escluse|meno che|fuorch[eé]|except|but not)\b", _I)
# «nel foglio delle iscrizioni», «nel file iscrizione»: e' il nome del file, non quello che costa
_IL_FILE_DI = re.compile(r"\b(?:file|foglio|documento|cartella|elenco|modulo|tabella|listino|volantino|regolamento|sito|programma)\s{1,3}(?:(?:d(?:i|el|ello|ella|ei|egli|elle)|per|su|chiamat\w|excel|word)\s{1,3}|dell['’]){0,2}(?P<nome>[\w.-]{2,40})", _I)
_FRASI = re.compile(r"[.;:!?\n]\s|,\s|\b(?:ma|per[òo]|invece|mentre|solo|soltanto|only|but)\b|(?=\b(?:tranne|eccetto|salvo|a parte|esclus[aoei]|fuorch[eé]|except)\b)", _I)


# «Tranne la barba tutto passa a 18», detto senza virgola: l'eccezione finisce dove ricomincia l'ordine (il quarto ricontrollo, 1/1/2027: cambiava solo la barba)
_FINE_ECCEZIONE = re.compile(r"(\b(?:tranne|eccetto|salvo|a parte|esclus[aoei]|fuorch[eé]|except)\b[^.,;:!?\n]{2,60}?)(?<!\bche)\s(?=(?:tutt[oaie]|il resto|l['’]altr[oa]|gli altri|le altre|mett\w{1,4}|porta\w{0,4}|cambia\w{0,4}|pass(?:a|ano|are)|aument\w{1,5}|alza\w{0,3}|diventano|i \d|dove|ogni|everything|all)\b)", _I)
_TUTTO_MENO = re.compile(r"(\btutt[oaie]\b[^.,;:!?\n]{0,40}?)\smeno\s(?=(?:il|lo|la|le|i|gli)\s|l['’])", _I)
# «anche la barba», «barba compresa»: si aggiunge alle altre, non e' la sola
_COMPRESA = re.compile(r"\b(?:anche|pure|compres[oaie]|inclus[oaie]|including|also)\s(?:(?:il|lo|la|le|i|gli|quell\w|the)\s|l['’])?[^\W\d_]{3,}(?:\s(?:e|and)\s(?:(?:il|lo|la|le|i|gli|the)\s|l['’])?[^\W\d_]{3,})?|(?:(?:il|lo|la|le|i|gli)\s)?[^\W\d_]{3,}\s(?:compres|inclus)[oaie]\b(?!\s(?:il|lo|la|le|i|gli|the|quell\w)\b|\sl['’])", _I)
# «nel listino barba e capelli i 15 euro diventano 18»: fin li' e' il nome del foglio
_I_TANTI = re.compile(r"\b(?:i|gli)\s\d[\d.,]{0,8}\s?(?:€|euro)?\s(?:diventano|passano|vanno|salgono|scendono|devono)\b", _I)
_NEL_FOGLIO = re.compile(r"\b(?:nel|nello|nella|sul|sulla|del|della)\s(?:file|foglio|documento|cartella|elenco|modulo|tabella|listino|volantino|regolamento|menu|menù|sito)\b.*$", _I)


def _radice(p: str) -> str:
    """«taglio» e «tagli», «pizza» e «pizze» sono la stessa parola."""
    corta = re.sub(r"[aeiouàèéìòù]$", "", p)
    return corta[:-1] if len(corta) > 4 and corta.endswith("i") else corta


def _parole(testo: str) -> set[str]:
    return {_radice(p) for p in re.findall(r"[^\W\d_]{4,}", testo) if p not in _GENERICHE}


def di_altro(cerca, righe, sue, nomi=None) -> tuple[list[int], list[int]]:
    """«6,00 euro» sta nella riga del ridotto e in quella della mazza rotta, e l'utente ha detto «ridotto»: (le righe che ne parlano, quelle che dicono altro). ([], []) = parlano tutte della stessa cosa, o non si sa (31/12/2026).
    sue: la frase dell'utente, o le sue parole; nomi: come si chiamano i file che si cambiano («nel file iscrizione»: li' e' il file, non quello che costa)."""
    detto = (sue if isinstance(sue, str) else " ".join(map(str, sue or ())))[:6000]
    if not _UN_VALORE.fullmatch(_liscio(cerca)) or len(righe) < 2:
        return [], []
    nelle = [_parole(_liscio(re.sub(r"<[^<>]{0,300}>", " ", str(r)))) for r in righe]
    qualcuna = {p for n in nelle for p in n if sum(p in x for x in nelle) < sum(map(bool, nelle))}   # le parole che distinguono una riga dall'altra
    dei_file = _parole(_liscio(re.sub(r"[\W_]+", " ", " ".join(map(str, nomi))))) if nomi is not None else None
    senza_file = lambda t: _IL_FILE_DI.sub(lambda m: " " if dei_file is None or _parole(_liscio(re.sub(r"\.\w{1,5}$", "", m["nome"]))) & dei_file else m[0], t)  # noqa: E731
    si, no, tutte, ferma = set(), set(), False, False
    detto = _FINE_ECCEZIONE.sub(r"\1, ", _TUTTO_MENO.sub(r"\1 tranne ", detto))
    for frase in _FRASI.split(detto + " "):
        f = _liscio(frase or "")
        if not f:
            continue
        if _TRANNE.match(f):   # «tutti a 12 tranne la tessera»: la tessera no; «tutti uguali tranne la tessera»: la tessera si'
            ferma = bool(_RESTANO.search(f)) or not ferma and not re.search(r"\d", f)
        else:
            ferma = bool(_RESTANO.search(f))
        if not ferma and (m := _I_TANTI.search(f)):
            f = _NEL_FOGLIO.sub(" ", f[:m.start()]) + f[m.start():]
        vuole_tutte = bool(_TUTTI_QUELLI.search(f))
        sono = _parole(senza_file(_COMPRESA.sub(" ", f) if vuole_tutte and not ferma else f)) & qualcuna
        if ferma:
            no |= sono
        else:
            si |= sono
            tutte = tutte or vuole_tutte and not sono
    no -= si
    if tutte:
        si = set()
    if not si and not no:
        return [], []
    ne_parlano = [i for i, n in enumerate(nelle) if n and (n & si if si else not n & no)]
    altro = [i for i, n in enumerate(nelle) if n and i not in ne_parlano]   # una riga col solo numero non dice di che cosa parla
    return (ne_parlano, altro) if ne_parlano and altro else ([], [])


def _nella_riga(riga: str, che: str, vecchio: str, parole: list[str]) -> bool:
    r = _liscio(riga[:4000])
    if che == "testo":
        cifre = re.sub(r"\D", "", vecchio)
        if len(cifre) >= 6 and len(cifre) * 2 >= len(re.sub(r"[\W_]", "", vecchio)):   # un telefono: «0773 555061», «0773-555061», «+39 0773555061»
            return any(re.sub(r"\D", "", m[0]).endswith(cifre) for m in _FILA.finditer(r))
        return bool(re.search(rf"(?<!\w){re.escape(vecchio)}(?!\w)", r))
    return any(_n(m[0]) == vecchio and any(p in r[max(0, m.start() - 80):m.end() + 80] for p in parole) for m in _NUMERO.finditer(r))


def restano(file, cerca, nuovo, righe=(), sue="") -> list[tuple[str, int, str]]:
    """(il file, la riga, che cosa c'e' scritto) di ogni posto dove c'e' ancora quello di prima. file: [(nome, le sue righe)]; righe: quelle appena cambiate; sue: le parole dell'utente."""
    if not (cosa := che_cosa(cerca, nuovo)):
        return []
    parole = di_che_parla(cerca, righe, sue) if cosa[0] == "numero" else []
    if cosa[0] == "numero" and not parole:
        return []
    gia = _allungato(_liscio(cerca), _liscio(nuovo))[1] if cosa[0] == "testo" and cosa[1] in _liscio(nuovo) else ""   # «Ditta Verdi Srl» contiene «Ditta Verdi»: li' e' gia' a posto
    fuori = []
    for nome, testo in file:
        for n, riga in enumerate(testo, 1):
            n, riga = riga if isinstance(riga, tuple) else (n, riga)
            if riga and _nella_riga(_liscio(riga[:4000]).replace(gia, " ") if gia else riga, *cosa, parole):
                fuori.append((nome, n, " ".join(riga.split())[:200]))
                if len(fuori) >= MASSIMO:
                    return fuori
    return fuori


def nota(rimaste: list[tuple[str, int, str]]) -> str:
    if not rimaste:
        return ""
    return (f"\n{SEGNO}: l'utente ha detto dappertutto, e qui c'e' ancora quello di prima:\n" + "\n".join(f"- {f}, riga {n}: {r}" for f, n, r in rimaste)
            + "\nCambia ADESSO tutte quelle che parlano della stessa cosa, ognuna con le parole che ha accanto li'; quelle che parlano d'altro lasciale come sono.")


async def nella_cartella(testo, cerca, nuovo, cerca_testo) -> str:
    """Lo stesso, per la cartella aperta in Jack Code. cerca_testo(parola): le righe «file:numero: testo» dove c'e'."""
    cosa = che_cosa(cerca, nuovo) if chiesto(testo) else None
    if not cosa:
        return ""
    trovate: dict[str, dict[int, str]] = {}
    for parola in di_che_parla(cerca, [nuovo], testo)[:3] if cosa[0] == "numero" else [str(cerca).strip().splitlines()[0][:200] if len(str(cerca)) < 60 else cosa[1]]:
        for riga in str(await cerca_testo(parola) or "").splitlines()[:150]:
            if m := re.match(r"(.{1,300}?):(\d{1,6}): (.*)", riga):
                trovate.setdefault(m[1], {})[int(m[2])] = m[3]
    return nota(restano([(f, sorted(rr.items())) for f, rr in trovate.items()], cerca, nuovo, [nuovo], testo))


def segna(stato: dict, nome: str, argomenti, esito) -> None:
    """L'ultimo cambio dice che cosa resta: quando non resta niente, e' finito."""
    if nome not in ("modifica_file", "scrivi_file") and not (nome == "pc_file_cambia" and isinstance(argomenti, dict) and argomenti.get("azione") in ("cambia_testo", "scrivi")):
        return
    if isinstance(esito, str) and not re.match(r"\s*(?:Errore|NON |FERMATO|PAUSA|L'utente NON)", esito):
        stato["ancora_da_cambiare"] = esito.partition(SEGNO)[2][:2500]


def manca(stato: dict) -> str:
    """Sta per rispondere, e l'elenco non e' vuoto. Lo stesso elenco si ripete una volta sola: se non l'ha toccato, quelle righe parlano d'altro."""
    resta = stato.get("ancora_da_cambiare") or ""
    if not resta or resta == stato.get("ancora_detto"):
        return ""
    stato["ancora_detto"] = resta
    return "(Controllo automatico di Jack, non dell'utente) " + SEGNO + resta + " Se restano fuori apposta, dillo nella risposta."
