"""I documenti di cui parla l'utente si leggono subito, senza aspettare che ci pensi l'AI (26/12/2026).

«Rita mi ha lasciato nei Documenti il foglio con le guide, si chiama guide gennaio.docx. Inseriscile nel programma…»: l'app metteva davanti il programma, e il foglio l'AI provava ad aprirlo con Word, che su quel
computer non c'era. Undici minuti persi, e alla fine s'e' inventata un documento. E «Quello dal notaio, il 21», in risposta a «quale Marini?»: dell'agenda letta un minuto prima non restava niente, e Jack ha
scritto «ho spostato l'appuntamento» senza averla toccata. Qui:
- nominati():  i documenti detti per nome, quando serve quello che c'e' scritto dentro (non per spostarli, stamparli o mandarli);
- ricorda():   a risposta finita, quali documenti sono stati letti in quella chat (solo il nome e le parole, in memoria, per due ore);
- ripresi():   risponde a una domanda di Jack, o parla ancora di quello che c'e' in uno di quelli: si rilegge, perche' intanto puo' essere cambiato;
- subito():    la chiamata che li apre. La fa l'app, prima di tutto il resto;
- col_nome_vero(): «In giro di dicembre.txt c'e'…»: il nome puo' cominciare prima, e quale c'e' davvero lo sa il computer. Se ci sono «dicembre.txt» e «giro di dicembre.txt» vince quello scritto per intero nella
  richiesta. Solo per leggere, o per cambiare qualcosa dentro a quel file: per cestinare, spostare o scrivere sopra un nome incerto non si usa mai.
Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re
import time

from . import cambia_discorso, da_un_file, documenti_nominati, documenti_suoi, dopo_la_domanda, estranei, fatto_lingue, il_documento_c_e, in_italiano, lavoro_pc, nella_cartella, stesse_cartelle, un_file_per_riga, vuole_fare
from .quale_riga import liscio

MASSIMO = 4
DURA = 2 * 3600.0      # quanto ci si ricorda di che cosa si e' letto in una chat
CHAT = 400             # quante chat insieme
_LETTI: dict[tuple[str, str], tuple[float, dict[str, frozenset]]] = {}
_SI_LEGGONO = ("docx", "doc", "odt", "rtf", "txt", "md", "csv", "tsv", "pdf", "eml", "xlsx", "xlsm", "xls", "ods", "pages")
# Con il file tutto intero: di che cosa c'e' scritto dentro non c'e' bisogno. Le parole sono quelle di vuole_fare: minuscole, senza accenti e senza doppie.
_TUTTO_INTERO = re.compile(r"^(?:ri)?(?:spost|rinomin|chiam|nomin|comprim|zip|cancel|elimin|cestin|but|copi|duplic|stamp|mand|invi|inoltr|sped|aleg|condivid|caric|convert|trasform|unisc|unir|fond|divid|chiud|apr|mostr|port|tir|archivi|salv|scaric|ripristin|recuper|conserv|lasc|creal|crearl)")
# «Sposta il capitolo sulle interviste», «sposta Marini alle 17», «unisci i due fogli»: un pezzo di quello che c'e' dentro, non il file.
_UN_PEZZO = re.compile(r"\b(?:spost|tog|taglia|copi|duplic|cancel|elimin|unisc|divid|port)\w*(?: \w+'?){0,3}? (?:capitol\w|paragraf\w|rig\w{1,2}|apuntament\w|colon\w|sezion\w|tabel\w|figur\w|titol\w|vers\w|strof\w|lezion\w|turn\w|dat[ae]|parol\w|fras\w|punt\w|domand\w|visit\w|riunion\w|fogli?o?)\b"
                       r"|\bspost\w* (?:\w+ ){1,4}?(?:ale|al|a|per le|dale) (?:\d{1,2}\b|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|domani|mezogiorno)")
_APRE_E_BASTA = re.compile(r"^\W*(?:(?:per favore|jack|ciao|mi|puoi|potresti|please|can you|could you)\W+){0,3}(?:apri(?:mi)?|aprire|open|show(?: me)?|mostra(?:mi)?|fam+i vedere|chiudi|ofne|ouvre|abre)\b(?!.{0,200}\b(?:dim+i|leg+\w*|che cosa|cosa|chi|quant\w|quand\w|cambi\w*|corregg\w*|ag+iun\w*|scriv\w*|met+\w*|togli\w*|tell|read|what|who|how|add|change|and)\b)", re.S)
_NUOVO = re.compile(r"(?i)\b(?:(?:chiam|nomin|intitol|battezz)(?:al|arl|andol|iamol|atel)[oaie]|(?:l[oaie]|che|si) (?:chiami|chiamo|chiamiamo|chiamerà|nomini)|(?:deve|dovrà|dovrebbe) chiamarsi|con(?: il)? nome|in un (?:file|documento|foglio) nuovo[^.;:!?\n]{0,40}|"
                    r"\b(?:scriv|mett|salv|cre|segn|annot|elenc|prepar|fai|fam|fat|fare|raccogl|copi|riport|not|write|save|put|make|create|list|schreib|speicher|[eé]cri|enregistr|escrib|guard|escrev)\w*\b[^.;!?\n]{0,90}\b(?:in|un|a|into?|einer?|dans|en|num|una?) (?:nuov[oa] |new |neuen? |nouveau |nuevo |novo )?(?:file|documento|foglio|testo|document|text file|datei|fichier|archivo|ficheiro|arquivo)(?: di testo| word| excel| pdf)?|"
                    r"(?:call|name) (?:it|them)|nenn\w* (?:es|sie|ihn)|appelle[zs]?-l[ea]s?|ll[aá]mal[oa]s?|chame-[oa]s?)\s*(?:pure |poi |come |as |:\s*)?[«\"“„]?$")
_COL_FILE_IN_MANO = re.compile(r"(?i)\b(?:mett(?:i|imi|ere|iamo|ete)|infil(?:a|ami|are)|ficc(?:a|are)|put|leg|lege|mets|pon|coloca)\s+(?:(?:il|lo|la|i|gli|le|l['’]|quel|quello|the|my|mio|mia|file|documento|foglio|di|e|anche|pure)\s+){0,4}(?:[^\s«»]+\.\w{2,4}[»\"”]?(?:\s+e|\s*,)\s+){0,3}[«\"“„]?$")
_DOV_E = re.compile(r"^(?:\w+ ){0,4}?(?:dov(?:e\b|'e')|in che cartela\b|quando (?:ho|e' stato|hai)\b|quanto pesa\b|(?<!\bchi )(?<!\bcosa )c'e' (?!scrit|qualcun|nes+un[oa]? (?:che|in|nel)|qualcosa (?:in|nel|che))|esiste\b|where(?:'s| is)\b)")

_C_E = re.compile(r"^(?:\w+ ){0,4}?c'e'")


# «Nei Documenti c'è turni.txt: chi c'è martedì?», «sul desktop c'è spese.csv, quanto ho speso?»: dopo il nome comincia la domanda vera. «C'è turni.txt nei Documenti?», «c'è spese.csv, vero?» no (1/1/2027: non lo apriva nessuno).
_POI_CHIEDE = re.compile(r"^[»\"”)]{0,2}(?:\s+[^\s:;,.!?]+){0,6}\s*[:;,.!\n]\s*(?!(?:vero|giusto|no|per favore|grazie|o no|o sbaglio|right)\b)[^\s?]+\s+\S")


# (qui le doppie non ci sono: «meti») «al posto di Ada metti Lia in turni.xlsx»: si cambia quello che c'e' scritto. «metti foto2.jpg al posto di foto1.jpg»: quello e' un file
_AL_POSTO_DI = re.compile(r"\b(?:al posto|invece) d(?:i|el+[aeo]?|ei|egli|el+') (?:\w+ ){1,4}(?:met+i(?:ci)?|scrivi|scrivici|inserisci|ci va|segna)\b(?! (?:(?!(?:in|nel|su|sul)\b)\w+ ){0,3}[\w-]+\.(?:jpe?g|png|docx?|xlsx?|pdf|txt)\b)|\b(?:met+i|scrivi|inserisci|segna) (?:\w+ ){1,4}al posto d(?:i|el+[aeo]?|ei|egli|el+') (?![\w ]{1,40}\.\w{3,4}\b(?! nei| nel| in))")


def _serve_dentro(chiesto: str, inizio: int, fine: int) -> bool:
    """C'e' da sapere che cosa c'e' scritto? «Stampa contratto.pdf», «mettilo in Scuola» no; «le ore stanno in ore.xlsx, fammi la relazione» si'."""
    if _COL_FILE_IN_MANO.search(chiesto[:inizio]) and re.match(r"[»\"”]?(?:\s+e\s+[^\s]+\.\w{2,4}[»\"”]?)?\s+(?:in|nella?|nei|dentro|su|sul|sulla|into|to|on|dans|en|em)\b", chiesto[fine:]):
        altro = chiesto[:inizio] + " · " + chiesto[fine:]
        return any(v and not _TUTTO_INTERO.match(v) and not v.startswith("met") for v in map(vuole_fare._quale, vuole_fare._frasi(altro)))
    t = chiesto if fatto_lingue.lingua(chiesto) in ("", "it") else in_italiano.traduci(chiesto)
    verbi, piano = [v for v in map(vuole_fare._quale, vuole_fare._frasi(t)) if v], vuole_fare._piatta(t)
    if not verbi:
        return (not _DOV_E.search(piano) or bool(_C_E.search(piano) and _POI_CHIEDE.search(chiesto[fine:fine + 400]))) and not _APRE_E_BASTA.search(liscio(t))
    if _UN_PEZZO.search(piano) or _AL_POSTO_DI.search(piano) or re.search(r"\bdivid\w*(?: \w+){0,3} (?:spes[ae]|cost[oi]|cont[oi]|quot[ae]|soldi|ore|turni|import[oi]|total[ei]|bollett[ae]|afit+o|incas+\w|regal[oi]|compiti|post[oi])\b(?![. ](?:xls|csv|txt|doc|ods|pdf))", piano):   # «dividi le spese di spese.xlsx»: non il file
        return True
    return any(not _TUTTO_INTERO.match(vuole_fare._s(v)) for v in verbi) or bool(re.search(r"\b(?:e|poi|così) (?:mi )?(?:dimmi|dici|leggi|leggimi|spiegami|riassumi)", t))


def nominati(chiesto) -> list[str]:
    """Come si scrivono nella chiamata: «Documenti/*gennaio.docx»; con l'asterisco se il nome puo' cominciare prima. [] = non ne nomina, o di quello che c'e' dentro non ha bisogno."""
    if not isinstance(chiesto, str) or "." not in chiesto:
        return []
    c = chiesto[:6000]
    nuovo, fuori, meglio_di_no = lavoro_pc.salva_come(c).lower(), [], set()
    for nome, sicuro, inizio, fine in da_un_file.nomi(c)[:12]:
        solo = re.split(r"[\\/]", nome)[-1]
        if solo.rpartition(".")[2].lower() not in _SI_LEGGONO or solo.lower() == nuovo or da_un_file._E_LA_META.search(c[max(0, inizio - 140):inizio]) and not _AL_POSTO_DI.search(vuole_fare._piatta(c[max(0, inizio - 140):fine + 20])) or da_un_file._COL_NOME.search(c[max(0, inizio - 40):inizio]) or _NUOVO.search(c[max(0, inizio - 80):inizio]) or _LO_FA.search(c[max(0, inizio - 80):inizio]):
            continue
        if not _serve_dentro(c, inizio, fine) or documenti_nominati.vietato(c, inizio, fine):   # «ma lascia stare vecchie.txt»
            continue
        dove = "" if re.search(r"[\\/]", nome) else da_un_file._dove_sta(c, inizio, fine)
        fuori.append(f"{dove}/{'' if sicuro else '*'}{nome}" if dove else nome if sicuro else f"*{nome}")
        if documenti_nominati._da_lasciare(c, inizio, fine):   # «contratto.pdf è privato: quante ore in ore.txt?»
            meglio_di_no.add(fuori[-1])
    return list(dict.fromkeys([f for f in fuori if f not in meglio_di_no] or fuori))[:MASSIMO + 1]


# «scrivi un promemoria ritiro.txt», «crea una nota spesa.txt»: lo deve ancora fare, e prima lo cercava (1/1/2027: «in Documenti non c'e' niente come ritiro.txt»)
_LO_FA = re.compile(r"(?i)\b(?:scriv(?:i|imi|ere)|crea(?:mi|re)?|prepar(?:a|ami|are)|fai|fammi|fare|gener(?:a|ami|are)|create|write|make)\s{1,3}(?:una?o?|an?)\s{1,3}(?:(?:nuov[oa]|breve|new)\s{1,3})?(?!(?:copia|versione|riassunto|sintesi|traduzione|correzione|controllo|backup|stampa|summary|copy)\b)[^\W\d_]{3,20}\s{1,3}[«\"“']?$")
COL_NOME_VERO = ("leggi", "foglio", "cambia_testo", "sposta_righe", "traduci", "correggi", "riscrivi")
_INCERTO = re.compile(r"(?:(?P<dove>[^*?\n]{1,200})[\\/])?\*(?P<nome>[^*?\\/\n]{1,120}\.\w{2,5})")


def _pezzo(percorso: str, n: int = -1) -> str:
    """L'ultimo pezzo di un percorso, o quello prima, senza accenti e maiuscole."""
    pezzi = re.split(r"[\\/]", percorso)
    return " ".join(liscio(pezzi[n]).split()) if len(pezzi) >= -n else ""


def _scritto_intero(percorso: str, chiesto: str, n: int = -1) -> bool:
    """Quel nome, dal principio alla fine, sta scritto nella richiesta?"""
    nome = _pezzo(percorso, n)
    return bool(nome) and re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", " ".join(liscio(chiesto).split())) is not None


def _di_questi(trovati: list[str], chiesto: str) -> list[str]:
    """Fra quelli che finiscono cosi': quello col nome scritto per intero nella richiesta (il piu' lungo), poi quello nella cartella che ha nominato. Se ne restano due non si sa qual e'."""
    interi = [p for p in trovati if _scritto_intero(p, chiesto)]
    piu = max((len(_pezzo(p)) for p in interi), default=0)
    restano = [p for p in interi if len(_pezzo(p)) == piu] or trovati
    return [p for p in restano if len(re.split(r"[\\/]", p)) > 2 and _scritto_intero(p, chiesto, -2)] or restano if len(restano) > 1 else restano


async def veri(file: str, chiesto, chiedi) -> list[str]:
    """«Documenti/*dicembre.txt» -> [«Documenti/Macchinette/giro di dicembre.txt»]: uno, se si sa qual e'. [] = non c'e', o non e' un nome detto a meta'."""
    if not (m := _INCERTO.fullmatch(str(file))):
        return []
    for dove in dict.fromkeys((m["dove"] or "", "")):
        esito = await chiedi({"azione": "cerca", "cerca": f"*{m['nome']}", "tempo": 3, **({"cartella": dove} if dove else {})})
        if trovati := [p for p in re.findall(r"(?m)^- ([^\n]{1,400}?) — ", str(esito.get("testo") or "")[:60_000]) if p.lower().endswith(m["nome"].lower())]:
            return _di_questi(list(dict.fromkeys(trovati)), str(chiesto or "")[:6000])
    return []


async def col_nome_vero(stato: dict, azione: str, a: dict, chiedi) -> str:
    """Mette in «file» il nome vero dei file detti a parole. Torna perche' non si puo' fare: da leggere se ne leggono anche due, ma per cambiarci qualcosa dentro deve essere uno."""
    file = [str(f) for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    if azione not in COL_NOME_VERO or a.get("cartella") or not any("*" in f for f in file):
        return ""
    chiesto, nuovi = estranei.intera(stato), []
    incerti = _incerti(chiesto)
    for f in file:
        m = _INCERTO.fullmatch(f)
        quali = await veri(f, chiesto, chiedi) if m and m["nome"].lower() in incerti and len(file) <= MASSIMO else []   # «*.pdf» e «*fattura*» dell'AI sono gruppi, e restano com'erano
        if len(quali) != 1 and m and m["nome"].lower() in incerti and azione not in ("leggi", "foglio"):
            return (f"NON FATTO: di file che finiscono per «{m['nome']}» ce ne sono {len(quali)}: {', '.join(quali[:6])}. Se non sai quale, chiedilo all'utente; se lo sai, rifai la chiamata col percorso intero." if quali else
                    f"NON FATTO: «{m['nome']}» non lo trovo. Cercalo con pc_file_leggi {json.dumps({'azione': 'cerca', 'cerca': m['nome'].rpartition('.')[0]}, ensure_ascii=False)}, e rifai la chiamata col percorso intero.")
        if len(quali) == 1 and azione in ("traduci", "correggi", "riscrivi") and lavoro_pc._SOSTITUISCI.search(chiesto) and not _scritto_intero(quali[0], chiesto):   # al posto dell'originale: il nome dev'essere proprio quello
            return f"NON FATTO: l'utente lo vuole al posto dell'originale, e il file che c'e' si chiama «{quali[0]}», non come l'ha scritto lui. Chiedigli se e' quello; se dice di si', rifai la chiamata col percorso intero."
        nuovi += quali if len(quali) == 1 or azione == "leggi" and 1 < len(quali) <= 3 else [f]
    a["file"] = list(dict.fromkeys(nuovi))
    return ""


def _incerti(chiesto) -> set[str]:
    return {re.split(r"[\\/]", n)[-1].lower() for n, sicuro, *_x in da_un_file.nomi(chiesto) if not sicuro}


def _le_parole(nome: str) -> tuple[list[str], str]:
    senza, _p, tipo = nome.rpartition(".") if re.search(r"\.\w{2,5}$", nome) else (nome, "", "")
    return sorted(p for p in re.findall(r"[^\W_]+", liscio(senza)) if p not in _NON_NEL_NOME), tipo.lower()


async def _girato(nome: str, stato: dict, chiedi) -> list[str]:
    """«Irina ore dicembre.xlsx», e si chiama «ore Irina dicembre.xlsx»: le stesse parole, in un altro ordine (1/1/2027)."""
    parole, tipo = _le_parole(nome)
    if len(parole) < 2:
        return []
    esito = await chiedi({"azione": "cerca", "cerca": f"*{max(parole, key=len)}*", "tempo": 3})
    trovati = dict.fromkeys(re.findall(r"(?m)^- ([^\n]{1,400}?) — ", str(esito.get("testo") or "")[:60_000]))
    quali = [q for q in trovati if (p := _le_parole(re.split(r"[\\/]", q)[-1]))[0] == parole and (not tipo or p[1] == tipo)]
    return quali if len(quali) == 1 else []


async def tagliato(stato: dict, a: dict, chiedi) -> list[str]:
    """L'AI ha scritto «dicembre.txt», che non c'e': l'utente aveva detto «giro di dicembre.txt». Il percorso vero, se e' uno solo."""
    file = [a["file"]] if isinstance(a.get("file"), str) else list(a.get("file") or [])
    nome = re.split(r"[\\/]", str(file[0]))[-1] if len(file) == 1 else ""
    if not nome or "*" in nome:
        return []
    if nome.lower() not in _incerti(estranei.intera(stato)):
        return await _girato(nome, stato, chiedi)
    return quali if len(quali := await veri(f"*{nome}", estranei.intera(stato), chiedi)) == 1 else []


# «Nell'agenda di gennaio, quella nei Documenti, sposta Marini alle 17»: il nome non e' scritto come un file, ma si capisce. L'AI ha spostato due volte il file, invece della riga (26/12/2026).
_A_PAROLE = re.compile(r"(?i)\b(?:nell['’]\s?|nel(?:la)?\s|sull['’]\s?|sul(?:la)?\s|dell['’]\s?|del(?:la)?\s|l['’]\s?|il\s|la\s)(?:mi[oa]\s|nostr[oa]\s)?(?P<che>agenda|calendario|programma|orario|registro|scaletta|planning|promemoria|elenco|lista|foglio|file|documento|tabella)"
                       r"(?P<di>(?:\s(?:di|del|dei|della|delle|degli|per|con)(?:\s(?:il|la|i|le|gli))?\s[^\W\d_]{3,20}|\s(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|20\d\d)){0,3})(?!\.\w)")
_NON_NEL_NOME = frozenset("di del dei della delle degli per con il la i le gli mio mia nostro nostra".split())


def _a_parole(chiesto) -> list[str]:
    """Il documento detto a parole, col posto dove sta: «Documenti/agenda gennaio». Solo quando c'e' da spostare l'ora di una cosa scritta li' dentro."""
    from . import ora_nella_riga   # solo qui: serve soltanto per questo
    if not isinstance(chiesto, str) or not ora_nella_riga.voluta(chiesto):
        return []
    fuori = []
    for m in _A_PAROLE.finditer(chiesto[:3000]):
        if dove := da_un_file._dove_sta(chiesto[:3000], m.start(), m.end()):
            fuori.append(f"{dove}/{' '.join([m['che'], *(p for p in m['di'].split() if p.lower() not in _NON_NEL_NOME)])}")
    return list(dict.fromkeys(fuori))[:1]


# ---- quello che si e' letto in questa chat

def _radici(t) -> frozenset:
    return frozenset(p[:6] for p in re.findall(r"[^\W\d_]{4,}", liscio(str(t or "")[:60_000])))


def _chiave(stato: dict) -> tuple[str, str]:
    return str(stato.get("username") or ""), str(stato.get("conv_id") or "")


def ricorda(stato: dict) -> None:
    """A risposta finita. Un documento cestinato o spostato non si riapre: di quelli il percorso non vale piu', e la lettura non riesce."""
    letti = {str(d): _radici(f"{d} {t}") for d, t in [*(stato.get("documenti_letti") or {}).items(), *(stato.get("fogli_visti") or {}).items()][-MASSIMO * 2:] if d}
    adesso, chiave = time.monotonic(), _chiave(stato)
    for k in [k for k, (quando, _d) in _LETTI.items() if adesso - quando > DURA]:
        _LETTI.pop(k, None)
    if not chiave[1] or not letti:
        return
    prima = _LETTI.pop(chiave, (0.0, {}))[1]
    _LETTI[chiave] = (adesso, dict([*((d, r) for d, r in prima.items() if d not in letti), *letti.items()][-MASSIMO * 2:]))
    while len(_LETTI) > CHAT:
        _LETTI.pop(next(iter(_LETTI)))


def _di_prima(stato: dict) -> dict[str, frozenset]:
    quando, letti = _LETTI.get(_chiave(stato), (0.0, {}))
    return letti if letti and time.monotonic() - quando <= DURA else {}


_COMUNI = frozenset("sposta metti cambia aggiun anche adesso quello quella quelli quelle stesso stessa sempre ancora allora grazie favore invece giorno mattin pomeri sera notte alle fare fatto documen docume foglio file testo riga"
                    " cartel deskto downlo scriva chiama rinomi nomina crea creami copia copiam cancel elimin cestin butta apri april salva salval stampa manda mandal invece anzi"   # «anzi chiamala Vacanze», di una cartella: nel verbale letto prima c'era «Ugo chiama la ditta», e lo riapriva (1/1/2027)
                    " lunedi marted mercol gioved venerd sabato domeni gennai febbra marzo aprile maggio giugno luglio agosto settem ottobr novemb dicemb".split())


_MESI = ("gennai", "febbra", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settem", "ottobr", "novemb", "dicemb")


def _altro_periodo(nome: str, detto: str) -> bool:
    """«In ore Rita febbraio», e si era letto «ore Rita gennaio»: e' un altro foglio, e coi numeri dell'altro mese si risponde il falso (1/1/2027)."""
    nome, detto = liscio(re.split(r"[\\/]", nome)[-1]), liscio(detto)
    for trova in (lambda t: {m for m in _MESI if re.search(rf"\b{m}", t)}, lambda t: set(re.findall(r"(?<!\d)20\d\d(?!\d)", t))):
        suoi, detti = trova(nome), trova(detto)
        if suoi and detti and not suoi & detti:
            return True
    return False


_POSTI = {"documenti": "document", "desktop": "desktop|scrivania", "download": "download|scaricati", "immagini": "immagini|pictures"}


_CHE_DOCUMENTO = re.compile(r"\b(?:verbale|curriculum|contratto|menu|diario|listino|preventivo|fattura|bolletta|statuto|regolamento|inventario|bilancio|rubrica|ricetta|tesina|testamento|ricevuta)\b")


_LI_DUE_PUNTI = re.compile(r"(?i)\b(?:in|ne[il]|nell[ao]|su[li]?|sull[ao]|nell'|sull')\s{1,3}((?:\w{2,20}\s{1,3}){1,4}\w{2,20})\s?:")   # «in medicine nonna: aggiungi…»


def _un_altro_ancora(nome: str, parole, detto: str) -> bool:
    """«Traduci in inglese il verbale»: nel curriculum letto prima c'e' «Inglese di base», ma non e' un verbale, e non lo dice da nessuna parte (1/1/2027)."""
    nominato, sue = {x[:6] for x in _CHE_DOCUMENTO.findall(liscio(detto))}, set(parole) | _radici(re.split(r"[\\/]", nome)[-1])
    li = _radici(m[1]) - {p[:6] for p in _COMUNI} if (m := _LI_DUE_PUNTI.search(detto[:400])) else set()
    return bool(nominato) and not nominato & sue or len(li) > 1 and not li & sue


def _altrove(nome: str, detto: str) -> bool:
    """«Butta la foto del lago che sta nei download»: il curriculum con dentro la Trattoria del Lago sta nei Documenti (1/1/2027)."""
    nome, detto = liscio(re.split(r"[\\/]", nome)[0]), liscio(detto)
    detti = [k for k, r in _POSTI.items() if re.search(rf"\b(?:ne[il]|nella|su[li]|sulla|dal|dai|dalla|in) (?:mi[oe]i? )?(?:{r})", detto)]
    return bool(detti) and any(re.match(r, nome) for r in _POSTI.values()) and not any(re.match(_POSTI[k], nome) for k in detti)


def ripresi(stato: dict) -> list[str]:
    """Quelli da rileggere: «Quello dal notaio, il 21» dopo «quale Marini?»; «e il dentista mettilo a mercoledì»."""
    letti = _di_prima(stato)
    if not letti or stato.get("richiesta_intera"):
        return []
    detto = estranei._richiesta(stato)
    if da_un_file.nomi(detto) or cambia_discorso.si_capisce(detto) == "testo" or cambia_discorso.nuovo(detto, stato.get("detti_prima") or []):   # parla di un altro; «metti al presente: sono partito e ho scritto a Ugo» ce l'ha scritto li'
        return []
    prima = dopo_la_domanda.lavoro(stato)
    sue = (_radici(detto) | _radici(prima)) - {p[:6] for p in _COMUNI}
    letti = {d: p for d, p in letti.items() if not _altro_periodo(d, detto) and not _altrove(d, detto) and not _un_altro_ancora(d, p, detto)}
    lunga = len(re.findall(r"\w+", detto)) > 11   # «il dottore ha cambiato le medicine della nonna: …»: in tante parole una in comune col verbale di prima c'e' per caso
    buoni = [d for d, parole in letti.items() if sue & parole and (not lunga or prima or len(sue & parole) >= 3 or sue & _radici(re.split(r"[\\/]", d)[-1]))]
    if not prima and not vuole_fare.fare(detto):
        return []
    chiedeva = "?" in next((str(c) for r, c in reversed(stato.get("detti_prima") or []) if r == "assistant"), "")
    return (buoni or (list(letti) if prima and chiedeva else []))[-MASSIMO:]   # senza una parola in comune, solo se risponde a una domanda di Jack


def parole_sue(stato: dict) -> str:
    """Quello che ha detto lui, senza i racconti di Jack: la risposta («quello dal notaio, il 21») e la richiesta che aspettava."""
    return "\n".join(dict.fromkeys(x for x in (estranei.chiesto_da_lui(stato), dopo_la_domanda.lavoro(stato)) if x))


def _detti_per_nome(chiesto: str, visti: set[str]) -> list[str]:
    """«Si chiama delega ritiro, è un word», a voce: senza «.docx» (1/1/2027). Solo se di quello che c'e' dentro ha bisogno, e non l'ha gia' visto."""
    fuori = []
    for f in dict.fromkeys([*documenti_nominati.detti(chiesto), *il_documento_c_e.nominato(chiesto)]):
        nome = f.partition("/")[2]
        i = chiesto.find(nome)
        if i >= 0 and (documenti_nominati.vietato(chiesto, i, i + len(nome)) or documenti_nominati.sara_nuovo(chiesto, i)):
            continue
        if i >= 0 and _serve_dentro(chiesto[:6000], i, i + len(nome)) and not any(v.rpartition(".")[0] == nome.lower() or v == nome.lower() for v in visti):
            fuori.append(f)
    return fuori


def subito(stato: dict) -> tuple[str, dict] | None:
    """La lettura da fare per prima. None = non c'e' niente da leggere."""
    if not stato.get("sul_pc") or stato.get("modo") == "piano" or "pc_file_leggi" not in str(stato.get("nomi_attivi") or "") or not da_un_file.sul_computer(stato):
        return None
    chiesto = estranei.chiesto_da_lui(stato)
    visti = {re.split(r"[\\/]", str(d))[-1].lower() for d in stato.get("fogli_visti") or ()}
    if documenti_suoi._FANNE.search(chiesto) or nella_cartella.da_creare(chiesto) or un_file_per_riga.vuole(chiesto):   # «fammi il volantino» col programma che sta in aquiloni.xlsx: com'e' fatto il foglio non basta, servono le righe (26/12/2026: orari inventati)
        visti = set()
    if da_un_file.rifatto(chiesto):   # «traduci welcome.txt»: quello si fa in una chiamata sola, senza leggerlo prima
        return None
    file = [f for f in nominati(chiesto) if re.split(r"[\\/]", f)[-1].lstrip("*").lower() not in visti and not any(v.endswith(re.split(r"[\\/]", f)[-1].lstrip("*").lower()) for v in visti)]
    if len(file) < MASSIMO:   # tutti quelli nominati insieme, e la cartella con loro: uno alla volta erano quattro giri, e si cominciava a contare con meta' dei fogli (2/1/2027)
        file = [*file, *(f for f in _detti_per_nome(chiesto, visti) if f not in file)][:MASSIMO]
        if file and len(file) < MASSIMO and (li := nella_cartella.da_guardare(chiesto)) and re.match(r"(?:Documenti|Download|Desktop)/", li) and li not in file and not any(f.startswith(li + "/") for f in file) and not stesse_cartelle.chiamata(chiesto):
            file.append(li)
    file = file or ripresi(stato) or _a_parole(estranei._richiesta(stato))
    if stato.get("luogo_pc"):   # Jack Code: «vendite.csv» sta nella cartella del progetto, e quella la legge l'AI. Qui solo «nei Documenti», «sul desktop»
        file = [f for f in file if re.match(r"(?i)(?:documenti|documents|desktop|scrivania|downloads?|scaricati)[\\/]", f)]
    if not file and not stesse_cartelle.chiamata(chiesto) and (li := nella_cartella.da_guardare(chiesto)):   # «nella cartella Rimborsi, nei Documenti, ci sono i foglietti…»: il primo passo di chiunque e' guardarci dentro (31/12/2026)
        return "pc_file_leggi", {"azione": "elenca", "cartella": li}
    if 1 <= len(file) <= MASSIMO:
        stato["aperti_subito"] = list(file)
    return ("pc_file_leggi", {"azione": "leggi", "file": file}) if 1 <= len(file) <= MASSIMO else None
