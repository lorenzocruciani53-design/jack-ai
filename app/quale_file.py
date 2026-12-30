"""«La pratica Marchetti è finita: spostala fra quelle chiuse», e di Marchetti ce ne sono due (26/12/2026, con un'AI vera).

Jack ha spostato quella di Aldo, la prima che ha trovato, senza dire che c'era anche quella di Luisa; e l'ha messa in una cartella «Chiuse» fatta nuova nei Documenti, quando «Pratiche/Chiuse» l'aveva appena vista.
- fermo():  il file o la cartella che sta per toccare e' uno di quelli che vanno bene allo stesso modo, e l'utente parla di uno solo: la domanda la fa l'app (quale_dei_due.py);
- arrivo(): «Documenti/Chiuse», e accanto a dove stanno i file c'e' gia' una «Chiuse»: e' quella.
Se l'utente parla di tutti, se quale lo dice con altre parole («quella delle finestre») e Jack l'ha letto li' dentro, o se l'ha detto prima, si va avanti. Zitta anche quando si divide una cartella
(«le foto in Foto, quello che riguarda Nocera insieme»), quando i file sono versioni numerate e ha detto «l'ultima», e per una copia di riserva accanto all'originale: ripassando le mosse vere di 550 lavori
fermava proprio quelle (26/12/2026). Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import in_ordine, in_quale_cartella, quale_dei_due
from .del_gruppo import _MESE
from .quale_riga import liscio

AZIONI = ("sposta", "copia", "cestina", "rinomina")
_TESTA = re.compile(r"(?m)^(?:[^\n:]{1,40}: |Dentro c'e': )?(?P<x>[^\n]{1,300}?) \((?:[A-Za-z]:[\\/]|[/~\\])[^\n]{0,400}?\): \d+ cartell")
_VOCE = re.compile(r"(?m)^- (?:(?P<c>[^\n]{1,200}?)/ \([^\n]{0,60}\)|(?P<f>[^\n]{1,200}?) — [^\n]*)[ ]*$")
_UNO = frozenset("il lo la l un una uno del dello della dell al allo alla all quel quello quella questo questa sul sulla nel nella mio mia suo sua the a an my this that der die das den dem mein meine ma mon el o".split())
_TANTI = frozenset("i gli le dei degli delle ai agli alle quei quegli quelli quelle questi queste sui sulle nei nelle miei mie suoi sue tutti tutte alcuni alcune due tre quattro cinque sei these those les des mes los las unos unas as dos das".split())
_GENERICHE = frozenset("""pratica pratiche cartella cartelle documento documenti file contratto contratti fattura fatture lettera lettere finita finito finite chiusa chiusi chiuse chiuso aperta aperte aperto aperti sposta spostala spostalo spostali spostale
                       spostare metti mettila mettilo mettere copia copiala copialo cestina butta buttala buttalo rinomina desktop scrivania download archivio nuova nuovo vecchia vecchio stanno sono dentro sotto sopra adesso ora anche ancora grazie
                       favore quella quello quelle quelli questa questo fascicolo fascicoli scheda schede foto immagine immagini""".split())


def _sue(stato: dict) -> list[str]:
    """Le parole dell'utente in questa chat: le note dell'app, che ripetono i nomi dei file provati, no."""
    from .testo_interno import e_una_nota
    return [m["content"] for m in (stato.get("messages") or [])[-60:] if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str) and not m["content"].lstrip().startswith("(") and not e_una_nota(m["content"])]


def elenchi(stato: dict) -> list[tuple[str, list[str], list[str]]]:
    """[(la cartella, le sue cartelle, i suoi file)] di quello che il PC ha gia' fatto vedere, dal piu' nuovo."""
    fuori = []
    for t in reversed((stato.get("letti_pc") or [])[-30:]):
        t = str(t)[:120_000]
        teste = list(_TESTA.finditer(t))
        for n, m in enumerate(teste):
            voci = list(_VOCE.finditer(t[m.end():teste[n + 1].start() if n + 1 < len(teste) else len(t)]))
            fuori.append((m["x"].strip().replace("\\", "/").rstrip("/"), [v["c"].strip() for v in voci if v["c"]], [v["f"].strip() for v in voci if v["f"]]))
        fuori += _dalla_ricerca(t)
    return fuori


_TROVATI = re.compile(r"(?m)^(?:[^\n:]{1,40}: )?Trovat\w \d+ con «[^\n]{1,200}$")
_TROVATO = re.compile(r"(?m)^- (?P<x>[^\n]{1,300})/(?P<v>[^/\n]{1,200}?)(?P<c>/)?(?: — [^\n]*)?[ ]*$")


def _dalla_ricerca(t: str) -> list[tuple[str, list[str], list[str]]]:
    """«Trovati 3 con «Marchetti»: - Documenti/Pratiche/Aperte/Marchetti Luisa/»: anche cosi' si sa che sono due (26/12/2026)."""
    dove: dict[str, tuple[list[str], list[str]]] = {}
    for m in _TROVATI.finditer(t):
        for v in _TROVATO.finditer(t[m.end():m.end() + 20_000]):
            dove.setdefault(v["x"].strip().replace("\\", "/"), ([], []))[0 if v["c"] else 1].append(v["v"].strip())
    return [(x, c, f) for x, (c, f) in dove.items()]


def _sta_in(file: str, cartella: str) -> str:
    """La cartella di quel file: «Documenti/Pratiche/Aperte/Marchetti Aldo» con «cartella»: «Documenti/Pratiche» sta in Aperte."""
    suo, da = _pari(file.replace("\\", "/").strip().rstrip("/").rpartition("/")[0]), _pari(cartella)
    return suo if suo and (not da or suo == da or suo.startswith(da + "/")) else "/".join(x for x in (da, suo) if x)


def _pari(p: str) -> str:
    return "/".join(x for x in liscio(str(p).replace("\\", "/")).split("/") if x not in ("", "."))


def arrivo(stato: dict, azione: str, a: dict) -> dict:
    """La cartella dove metterli, corretta: quella che c'e' gia' accanto ai file, invece di una nuova con lo stesso nome piu' in su."""
    dove = str(a.get("in") or "").strip().replace("\\", "/").rstrip("/")
    if azione not in ("sposta", "copia") or "/" not in dove:
        return a
    sopra, _b, ultima = dove.rpartition("/")
    visti = elenchi(stato)
    if any(_pari(x) == _pari(sopra) and any(liscio(c) == liscio(ultima) for c in cc) for x, cc, _f in visti):
        return a   # c'e' proprio dove dice
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(f) for f in a.get("file") or []]
    da = {_pari(str(a.get("cartella") or ""))} if a.get("cartella") else {_pari(re.split(r"[\\/](?=[^\\/]*$)", f)[0]) for f in file if re.search(r"[\\/]", f)}
    if len(da) != 1 or not (origine := da.pop()):
        return a
    accanto = {origine, origine.rpartition("/")[0]}
    trovate = {f"{x}/{c}" for x, cc, _f in visti for c in cc if liscio(c) == liscio(ultima) and _pari(x) in accanto and _pari(x).startswith(_pari(sopra) + "/")}
    return {**a, "in": trovate.pop()} if len(trovate) == 1 else a


_QUALE_VERSIONE = re.compile(r"\b(?:ultim\w+|penultim\w+|prim[aoie]|recent\w*|vecchi\w*|nuov\w+|version\w*|bozz\w+|last|latest|first|newest|oldest|old|new|draft\w*|letzte\w*|neueste\w*|erste\w*|alte\w*|fassung\w*|"
                             r"dernier\w*|premier\w*|ancien\w*|nouve\w*|brouillon\w*|primer\w*|antigu\w*|nuev\w*|borrador\w*|antig\w*|nov\w*|rascunho\w*)\b")


def _di_riserva(azione: str, a: dict, dentro: str) -> bool:
    """«Creo una copia di riserva di discorso 4.txt», li' accanto: non sposta e non perde niente."""
    dove = _pari(str(a.get("in") or ""))
    return azione == "copia" and bool(dove) and bool(dentro) and (dove == dentro or dove.rpartition("/")[0] == dentro and bool(re.search(r"\.[a-z0-9]{1,5}$", dove)))


def _uno_solo(testo: str, parole: set[str]) -> bool:
    """«La pratica Marchetti», «spostami Marchetti»: uno. «Le pratiche Marchetti», «i file di Marchetti»: tutti quelli che ci sono."""
    detti, piano = 0, liscio(testo)
    uno, tanti = set(_UNO), set(_TANTI)
    if re.search(r"\b(?:dossiers?|fichiers?|factures?|deplace\w*|mets|dans|est|sont)\b", piano) and not re.search(r"\b(?:e'|sono|il|spost\w+|mett\w+)\b", piano):   # in francese «le» e' uno
        uno, tanti = uno | {"le"}, tanti - {"le"}
    if re.search(r"\bthe\b", piano):   # «I paid the Marchetti invoice»
        tanti -= {"i"}
    for frase in re.split(r"[.;!?\n]", testo):
        pp = re.findall(r"[^\W_]+", liscio(frase.replace("’", "'")))
        for n, p in enumerate(pp):
            if p not in parole:
                continue
            primo = next((q for q in pp[max(0, n - 4):n] if q in uno or q in tanti), "")
            if primo in tanti and primo not in uno:
                return False
            detti += 1
    return bool(detti)


_UNA_COSA = (r"pratica|cartella|documento|file|contratto|fattura|lettera|fascicolo|scheda|foto|immagine|preventivo|ricevuta|bolletta|relazione|referto|modulo|verbale|cartellina|perizia|ordine|scontrino|certificato|attestato|"
             r"folder|document|contract|invoice|letter|record|form|receipt|photo|picture|quote|akte|ordner|datei|vertrag|rechnung|brief|dossier|fichier|facture|lettre|contrat|carpeta|archivo|factura|carta|pasta|arquivo|fatura|contrato")


def _proprio_una(testo: str, parole: set[str]) -> bool:
    """«La pratica Marchetti»: una, contata. «Il materiale di Marchetti» possono essere anche dieci file."""
    piano = liscio(testo.replace("’", "'"))
    uno = "|".join(sorted(_UNO | {"le"}, key=len, reverse=True))
    return any(re.search(rf"(?<!\w)(?:{uno})(?:'\s?|\s)(?:\w{{2,12}} )?(?:{_UNA_COSA}) (?:(?:d[aei]l?|della|dei|signor\w?|sig\.?r?a?|of|for|von|der|de|do|du) ){{0,2}}{re.escape(p)}(?!\w)|"
                         rf"(?<!\w)the {re.escape(p)} (?:{_UNA_COSA})(?!\w)", piano) for p in parole)


def _di_questo(stato: dict, voce: str, resto: set[str]) -> set[str]:
    """Le parole dell'utente che stanno scritte nei documenti letti dentro a quella cartella, o in quel file."""
    fuori = set()
    for d, t in (stato.get("documenti_letti") or {}).items():
        if liscio(voce) in [liscio(p) for p in re.split(r"[\\/]", str(d))]:
            fuori |= resto & {quale_dei_due._radice(p) for p in quale_dei_due._parole(str(t)[:20_000])}
    return fuori


_IL_MESE = re.compile(r"(?<!\d)20\d\d[-_. ]?(0[1-9]|1[0-2])(?!\d{3})|(?<!\d)\d{1,2}[-_.](0?[1-9]|1[0-2])[-_.](?:20)?\d\d(?!\d)")


def _mesi(voce: str) -> set[str]:
    """«Verbale 2026-01-12»: «gennaio», in tutte le lingue."""
    return {p for m in _IL_MESE.finditer(voce) for p, n in _MESE.items() if n == int(m[1] or m[2])}


def _quasi_dette(parole: set[str], dette: set[str]) -> set[str]:
    """«firmato», e l'utente ha detto «quello con la firma»."""
    return {p for p in parole if any(len(d) >= 5 and d not in _GENERICHE and p != d and p.startswith(d[:-1]) for d in dette)}


_UNA_CARTELLA = r"pratica|cartella|fascicolo|cartellina|faldone|folder|record|akte|ordner|dossier|carpeta|expediente|pasta|processo"
_LI_DENTRO = re.compile(r"\b(?:file|files|foto|pdf|word|excel|document[oi]s?|immagin[ei]|quell[ie] (?:che|con|dentro)|tutt[ie]|dentro|photos?|pictures?|all|inside|solo|soltanto|only|dateien|bilder|fichiers|archivos|arquivos)\b")


def tutta_intera(stato: dict, azione: str, a: dict, tutto) -> dict:
    """«La pratica Marchetti è finita: spostala», e l'AI stava per spostare solo «Marchetti Aldo/relazione.docx»: la pratica e' la cartella, tutta (AI vera, 27/12/2026: gli altri due fogli erano rimasti la').
    E se di Marchetti ce ne sono due, adesso fermo() lo vede. Se ha parlato dei file, o di quel file, si fa quello che dice."""
    if azione not in ("sposta", "copia") or not isinstance(tutto, str):
        return a
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(f) for f in a.get("file") or []]
    dove = {_sta_in(f, str(a.get("cartella") or "")) for f in file}
    if not file or len(file) > 12 or any("*" in f for f in file) or len(dove) != 1 or "/" not in (li := dove.pop()):
        return a
    sopra, _b, ultima = li.rpartition("/")
    suoi, vista = set(), None
    for x, cartelle, i_file in elenchi(stato):
        if _pari(x) == sopra or _pari(x).endswith("/" + sopra):
            vista = vista or next((f"{x}/{c}" for c in cartelle if liscio(c) == ultima), None)
        if _pari(x) == li or _pari(x).endswith("/" + li):
            suoi |= {liscio(f) for f in i_file}
    nomi = {liscio(re.split(r"[\\/]", f.strip().rstrip("/\\"))[-1]) for f in file}
    piano = re.sub(r"\b(?:nei|in|dans|en|nos) (?:miei |my |mes |mis )?document[ios]\w{0,2}\b", " ", liscio(tutto[:4000].replace("’", "'")))
    dette = {p for p in quale_dei_due._in_fila(tutto) if p not in quale_dei_due._COMUNI and len(p) >= 3}
    comuni = {p for p in quale_dei_due._in_fila(ultima) if p in dette and p not in _GENERICHE and not p.isdigit()}
    if not vista or not nomi <= suoi or not comuni or any(quale_dei_due._in_fila(re.sub(r"\.[a-z0-9]{1,5}$", "", n)) and dette & set(quale_dei_due._in_fila(re.sub(r"\.[a-z0-9]{1,5}$", "", n))) for n in nomi):
        return a
    una = any(re.search(rf"(?<!\w)(?:il|lo|la|the|le|el|o|a|die|der|den|das|quella|questa|quel|questo)\s(?:{_UNA_CARTELLA}) (?:(?:d[aei]l?|della|dei|signor\w?|sig\.?r?a?|of|von|der|de|do) ){{0,2}}(?:\w{{2,20}} )?{re.escape(p)}(?!\w)|(?<!\w)the {re.escape(p)} (?:{_UNA_CARTELLA}|file)(?!\w)", piano) for p in comuni)
    if not una or _LI_DENTRO.search(re.sub(r"\bthe \w+ file\b", " ", piano)):
        return a
    return {**a, "file": [vista.rpartition("/")[2]], "cartella": vista.rpartition("/")[0]}


def da_cercare(azione: str, a: dict, errore, chiesto) -> dict | None:
    """«sposta «Marchetti»», che non esiste: c'e' «Marchetti Luisa», e forse un altro. La ricerca la fa subito l'app (AI vera, 27/12/2026: otto domande a vuoto, una cartella dopo l'altra). None = non serve."""
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(f) for f in a["file"]] if isinstance(a.get("file"), list) else []
    if azione not in AZIONI or len({f.replace("\\", "/").rstrip("/").rpartition("/")[2].lower() for f in file}) != 1 or "*" in file[0] or not isinstance(chiesto, str) or quale_dei_due._TUTTI.search(chiesto[:4000]) \
            or not re.search(r"non c'e'|[Nn]on trovo|non esiste", str(errore or "")):
        return None
    nome = file[0].replace("\\", "/").strip().rstrip("/").rpartition("/")[2]
    sopra = str(a.get("cartella") or "").replace("\\", "/").strip("/ ") or file[0].replace("\\", "/").strip("/ ").rpartition("/")[0]
    if not nome or not sopra or not {p for p in quale_dei_due._in_fila(nome) if p not in _GENERICHE and p not in quale_dei_due._COMUNI} & set(quale_dei_due._in_fila(chiesto)):
        return None
    return {"azione": "cerca", "cartella": sopra, "cerca": nome}


def dove_cercarlo(cartella: str) -> list[str]:
    """Li', e poi nella cartella sopra: mai in tutto «Documenti»."""
    sopra = cartella.rpartition("/")[0]
    return [cartella, *([sopra] if "/" in sopra else [])]


def tra_questi(stato: dict, a: dict, trovati, chiesto, tutto) -> str:
    """Quello che c'e' con quel nome: due pratiche, e l'utente ha detto una = la domanda, gia' pronta; una sola = il suo nome intero. "" = non si sa."""
    cerco = da_cercare("sposta", a, "non esiste", tutto)
    if not cerco or not isinstance(chiesto, str) or not quale_dei_due._vuole_cambiare(chiesto):
        return ""
    parole = lambda v: set(quale_dei_due._in_fila(re.sub(r"\.[A-Za-z0-9]{1,5}$", "", v)))  # noqa: E731
    sue, arriva = parole(cerco["cerca"]), _pari(str(a.get("in") or ""))
    dove = [(x, c, f) for x, c, f in _dalla_ricerca(str(trovati or "")[:120_000]) if not arriva or _pari(x) != arriva and not _pari(x).endswith("/" + arriva)]
    cartelle = [(x, v) for x, cc, _f in dove for v in cc if sue <= parole(v)]
    voci = cartelle or [(x, v) for x, _c, ff in dove for v in ff if sue <= parole(v)]
    if not voci or len({_pari(x) for x, _v in voci}) != 1 or len(voci) >= quale_dei_due.MASSIMO:
        return ""
    prima = " ".join(t[:2000] for t in _sue(stato))
    dette = set(quale_dei_due._in_fila(tutto[:4000] + " " + prima))
    if len(voci) > 1 and len(suoi := [(x, v) for x, v in voci if (parole(v) - sue) & dette - set().union(*(parole(w) for _x, w in voci if w != v))]) == 1:
        voci = suoi   # «quella di Luisa»
    chiama = lambda x, v: f"«file»: [\"{v}\"], «cartella»: \"{x}\""  # noqa: E731
    if len(voci) == 1:
        dove_sta = f"«{voci[0][1]}» non sta li', sta in {voci[0][0]}" if liscio(voci[0][1]) == liscio(cerco["cerca"]) else f"«{cerco['cerca']}» da solo non c'e', c'e' «{voci[0][1]}»"
        return f"NON FATTO: {dove_sta}. Rifai la stessa chiamata con {chiama(*voci[0])}."
    comuni = sue & dette - _GENERICHE
    if not comuni or not _uno_solo(tutto, comuni):
        return ""
    belle = sorted(v for _x, v in voci)
    if {p for p in dette - sue if len(p) >= 5 and p not in _GENERICHE and p not in quale_dei_due._COMUNI and p not in parole(voci[0][0].replace("/", " ")) and not re.match(r"(?:spost|mett|chius|finit|document)", p)}:
        return f"NON FATTO: con quel nome ce ne sono {len(belle)}, in {voci[0][0]}: {'; '.join(f'«{b}»' for b in belle)}. Se da quello che ha detto l'utente si capisce quale (guarda che cosa c'e' dentro, con pc_file_leggi), usa il nome intero; se no chiediglielo."
    return quale_dei_due._chiedi(stato, tutto, comuni, belle, ("file", *belle))


def fermo(stato: dict, azione: str, a: dict, chiesto, tutto) -> str:
    """Il rifiuto, con la domanda gia' pronta per l'utente. "" = si puo' fare."""
    if azione not in AZIONI or not isinstance(tutto, str) or not isinstance(chiesto, str) or quale_dei_due._TUTTI.search(tutto[:4000]) or not quale_dei_due._vuole_cambiare(chiesto):
        return ""
    file = [a["file"]] if isinstance(a.get("file"), str) else [str(f) for f in a.get("file") or []]
    if not file or len(file) > 6 or any("*" in f for f in file) or (stato.get("in_ordine") or {}).get("piano"):
        return ""
    if in_ordine.vuole(tutto) or in_quale_cartella.vuole(tutto):   # «le foto in Foto»: li sceglie dal tipo, non dal nome
        return ""
    toccati = {liscio(re.split(r"[\\/]", f.strip().rstrip("/\\"))[-1]) for f in file}
    dette = {p for p in quale_dei_due._in_fila(tutto) if p not in quale_dei_due._COMUNI and (len(p) >= 3 or p.isdigit())}
    grandi = {liscio(p) for p in re.findall(r"(?<=[^.!?\n] )[A-ZÀ-Ý][\w'’]{2,}", tutto)}
    parole = lambda voce: {p for p in quale_dei_due._in_fila(re.sub(r"\.[A-Za-z0-9]{1,5}$", "", voce)) if p not in quale_dei_due._COMUNI} | (_mesi(voce) & dette)  # noqa: E731
    for f in file:
        nome = re.split(r"[\\/]", f.strip().strip("\"'«»").rstrip("/\\"))[-1]
        if len(file) > 1 and any(not (parole(re.split(r"[\\/]", g.strip().strip("\"'«»").rstrip("/\\"))[-1]) & dette - _GENERICHE) for g in file):
            break   # sei foto, e una si chiama «nocera facciata»: non le ha scelte per nome
        dentro = _sta_in(f, str(a.get("cartella") or ""))
        for x, cartelle, i_file in elenchi(stato):
            suoi = cartelle if nome in cartelle else i_file if nome in i_file else []
            if not suoi or dentro and _pari(x) != dentro and not _pari(x).endswith("/" + dentro):
                continue
            mie = parole(nome)
            comuni = mie & dette
            if not any(p in grandi or p.isalpha() and p not in _GENERICHE and re.search(rf"(?<!\w){re.escape(p.capitalize())}(?!\w)", nome) and len(mie) >= 2 for p in comuni if not p.isdigit() and p not in _GENERICHE):
                break
            altri = [v for v in suoi if v != nome and comuni <= (pp := parole(v)) and pp & dette == comuni]
            insieme = any(liscio(v) in toccati for v in altri)
            if insieme and not _proprio_una(tutto, comuni - _GENERICHE):
                break   # li sta spostando insieme: non ne ha scelto uno. «La pratica Marchetti» pero' e' una: le ha spostate tutte e due senza chiedere (26/12/2026)
            if not altri or len(altri) >= quale_dei_due.MASSIMO or not (mie - comuni) or not _uno_solo(tutto, comuni - _GENERICHE):
                break
            if not insieme and _quasi_dette(mie - comuni, dette) and not any(_quasi_dette(parole(v) - comuni, dette) for v in altri):
                break
            if _di_riserva(azione, a, dentro or _pari(x)) or all(p.isdigit() for p in mie - comuni) and _QUALE_VERSIONE.search(liscio(tutto)):
                break
            resto = {quale_dei_due._radice(p) for p in dette - comuni if len(p) >= 5 and p not in _GENERICHE and p not in quale_dei_due._parole(dentro)}
            if not insieme and resto and (mio := _di_questo(stato, nome, resto)) and not any(mio <= _di_questo(stato, v, resto) for v in altri):
                break   # «quella delle finestre», e l'ha letto li' dentro
            prima = _sue(stato)
            if not insieme and any(comuni <= (pp := quale_dei_due._parole(t)) and pp & (mie - comuni) and not any(pp & (parole(v) - comuni) for v in altri) for t in prima):
                break
            belle = [nome, *altri] if nome < min(altri) else sorted([nome, *altri])
            return quale_dei_due._chiedi(stato, tutto, comuni - _GENERICHE, belle, ("file", *belle))
    return ""
