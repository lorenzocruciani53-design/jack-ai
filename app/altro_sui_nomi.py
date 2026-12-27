"""«Rinominali con cognome e nome, separati da un trattino»: quello che la richiesta dice ANCORA dei nomi, dopo la lista dei pezzi (26/12/2026).

Riprovando nomi_da_dentro.py con altre frasi: la lista era capita e il resto no, e la chiamata pronta, con scritto «non cambiarli», dava «Neri Ada» a chi voleva «Neri-Ada» o «NERI ADA», e «Neri» a chi
aveva detto «cognome e iniziale del nome». Un nome incompleto dato per certo e' peggio di niente. Qui si guarda tutto quello che viene dopo la lista, un pezzo di frase alla volta:
- quello che si capisce si applica: maiuscolo o minuscolo, il segno in mezzo, come si scrive la data, una parola o un dato da mettere davanti o in fondo a tutti;
- quello che dipende da qualcosa: «a quelli firmati aggiungi FIRMATO» si chiede all'AI documento per documento, si' o no, due volte (nomi_da_dentro.py), e il nome lo compone il codice; vale_per() decide da solo per
  il mese, la classe e l'importo. «Se manca il nome metti solo il cognome»: i nomi completi sono gia' fatti, e per gli altri l'AI ha accanto la frase dell'utente;
- quello che parla dei nomi e non si capisce («e un numero progressivo», «senza la sezione»): nomi_da_dentro.py tace, e si va avanti come prima.
E' leggi(). prima_vederli(): «fammi prima vedere come verrebbero»: i nomi pronti si fanno leggere all'utente, e nessuno li cambia finche' non dice di si'. Solo regole. Sta sul server."""
from __future__ import annotations

import re

from . import nomi_da_esempio, tappe
from .quale_riga import liscio

_I = re.IGNORECASE
_VERBO = rf"(?:{tappe._FORTI}|{tappe._DEBOLI}){tappe._CLITICI}(?![\w-])"

# ---- il resto della richiesta, a pezzetti
_TAGLIA = re.compile(rf"[,;:()](?!\d)|\.(?=\s|\Z)|\s[–—-]\s|\s(?:ma|però|pero|but|aber|mais)\s|\s(?=(?:e |ed |and )?(?:poi|infine|then|finally)\s)|"
                     rf"\s(?:e|ed|and|und|et|y)\s(?=(?:quando|se|non|lasci\w{{0,6}}|a quell\w|a chi|ai|alle|al|agli|in fondo|davanti|alla fine|all['’]inizio|if|when|don['’]?t|to the|to those|leave|add|{_VERBO})(?![\w-]))", _I)
_RIEMPITIVI = re.compile(r"(?:\s|^)(?:e|ed|poi|infine|però|ma|anche|pure|and|then|also|mi raccomando|per favore|per piacere|per cortesia|grazie(?: mille)?|please|thanks|thank you|danke|bitte|merci|gracias|obrigad\w|se puoi|se riesci|ok|eccetera|ecc\.?)(?=\s|$)", _I)

# ---- maiuscolo e minuscolo
_INIZIALI = re.compile(r"\b(?:inizial[ei]|prim[ae] letter[ae]|first letters?|anfangsbuchstaben?|initiales?)\b.{0,30}\b(?:mai|cap|gro|maj|may)|\bmaiuscol\w\s{1,3}(?:solo\s{1,3})?(?:all['’]inizio|l['’]inizial\w|le inizial\w|la prima)", _I)
_SU = re.compile(r"\b(?:maiuscol[oaei]|stampatello|capital(?:s| letters?)|upper ?case|(?:all )?caps|großbuchstaben|majuscules?|may[uú]sculas?|mai[uú]sculas?)\b", _I)
_GIU = re.compile(r"\b(?:minuscol[oaei]|lower ?case|small letters|kleinbuchstaben|minuscules?|min[uú]sculas?)\b", _I)
_NON = re.compile(r"\b(?:non|senza|niente|nessun\w?|togli\w*|no|not|without|don['’]?t|ohne|kein\w*|sans|sin|sem)\b", _I)
_TUTTO = re.compile(r"\b(?:tutt[oiae]|nomi|file|files|all|everything|names|alles)\b", _I)

# ---- il segno in mezzo
_SEGNI = (("_", re.compile(r"\b(?:(?:lineett|trattin|tratt|stanghett|barrett)\w{1,3}\s{1,3}(?:in\s)?bass\w|underscores?|unterstrich\w*|sottolineatur\w|tirets? bas|gui[oó]n(?:es)? bajos?|sublinhad\w)\b|[«\"“'(]_[»\"”')]|(?<!\w)_(?!\w)", _I)),
          ("-", re.compile(r"\b(?:trattin[oi]|lineett[ae]|stanghett[ae]|dash(?:es)?|hyphens?|bindestrich\w*|tirets?|gui[oó]n(?:es)?|h[ií]fen\w*)\b|[«\"“'(]-[»\"”')]", _I)),
          (", ", re.compile(r"\b(?:da|con) (?:una |la )?virgol[ae]\b|\bby (?:a )?commas?\b", _I)), (" ", re.compile(r"\bda (?:uno |un )?spazi\w?\b|\bcon (?:uno|lo|gli) spazi\w?\b|\b(?:by|with) (?:a )?spaces?\b|\bmett\w{1,3} (?:uno|lo|gli) spazi\w?\b", _I)))
_AL_POSTO = re.compile(r"\b(?:al posto|invece|anzich[eé]|instead|in place)\b\s{0,3}(?:d(?:i|el|ella|ello|ei|elle|egli|ell['’])\s{0,3}|of\s{1,3}(?:the\s{1,3})?)?[^\s,;]{1,20}(?:\s{1,3}(?:in\s)?bass\w)?", _I)   # quello che va via
_SEPARA = re.compile(r"\b(?:separa\w{2,5}|divis\w da|stacca\w{2,4} da|separated|divided|getrennt|séparés?)\b", _I)
_GLI_SPAZI = re.compile(r"\b(?:al posto|invece|instead) (?:degli|dello|of(?: the)?) spa\w+", _I)

# ---- come si scrive la data
_IN_MEZZO = r"\s?(?P<s>[-_./])\s?|\s{1,2}"
_ISO = re.compile(rf"\b(?:a{{4}}|y{{4}}|anno|year)(?:{_IN_MEZZO})(?:mm|mese|month)(?:\s?[-_./]\s?|\s{{1,2}})(?:gg|dd|giorno|day)\b", _I)
_GIORNO = re.compile(rf"\b(?:gg|dd|giorno|day)(?:{_IN_MEZZO})(?:mm|mese|month)(?:\s?[-_./]\s?|\s{{1,2}})(?P<a>a{{4}}|y{{4}}|aa|yy|anno|year)\b", _I)
_ROVESCIA = re.compile(r"\b(?:al contrario|rovesciat\w|all['’]inglese|prima l['’]anno|(?:con )?l['’]anno (?:davanti|prima|all['’]inizio)|year first)\b", _I)
_A_PAROLE = re.compile(r"\b(?:per esteso|a parole|in lettere|(?:col|con il) mese (?:in lettere|scritto|a parole)|in full|spelled out)\b", _I)
_DELLA_DATA = re.compile(r"\b(?:dat[ae]|giorn[oi]|format\w?|dates?|scritt\w|scrivi\w*|scrivere|come|cos[iì])\b", _I)

# ---- una parola, o un dato, in piu'
_POSTO = (r"(?:(?:in fondo|alla fine|in coda|dopo il nome|davanti|all['’]inizio|in testa|prima del nome|at the (?:very )?(?:end|start|beginning|front)|in front|am ende|am anfang|vorne|hinten|à la fin|au début|devant|al final|al principio|delante|no final|no início|na frente)"
          r"(?:\s{1,3}(?:a|al|ai|del|dei|di|of|a tutt[oi]|to)\s{1,3}(?:the\s{1,3})?(?:nom[ei]|file|names?|ogni nome|tutt\w|loro))?(?!\s{1,3}(?:d(?:el|ella|ello|ei|elle|egli|i|ell['’])|of|a(?:l|lla|llo|i|lle|gli|ll['’])|nel|nella|sul|sulla)\b))")   # «in fondo al foglio» non e' in fondo al nome
_E_DAVANTI = re.compile(r"davanti|inizio|in testa|prima|start|beginning|front|anfang|vorne|début|devant|principio|delante|início|frente", _I)
_AGGIUNGI = re.compile(rf"(?:(?P<p0>{_POSTO})\s{{1,3}})?\b(?:aggiung(?:i|ere|endo|iamo|ete)(?:ci|gli|vi)?|mett(?:i|ere|endo|iamo|ete|er)(?:ci|gli|vi)?|scriv(?:i|ere|endo|er)(?:ci|gli|vi)?|ci (?:va|vanno|metti|vuole|voglio|vorrei)|vorrei|voglio|"
                       rf"add|append|put|write|füge|ajoute[rz]?|mets|a[nñ]ade|agrega|pon|adicione?|coloque)\s{{1,3}}(?:(?P<p1>{_POSTO})\s{{1,3}}|(?:anche|pure|also|poi|sempre)\s{{1,3}}){{0,3}}", _I)
_SENZA_VERBO = re.compile(rf"\s{{0,3}}(?:(?:con|col|coi|with|mit|avec)\s{{1,3}})?(?:(?P<p0>{_POSTO})\s{{1,3}})?", _I)
_DOPO_POSTO = re.compile(rf"\s{{1,3}}(?P<p2>{_POSTO})", _I)
_E_FINITA = re.compile(r"\s{0,3}(?:\Z|a (?:tutt|ogni|quell|chi)|ai? nom|al nome|ne[il] nom|to (?:all|each|every|the)|for (?:all|each|every|the)|se |quando |dove |if |when )", _I)
_UNA_PAROLA = re.compile(r"(?P<w>[^\s,.;:!?«»\"“”()]{1,20})")
# «aggiungi 2027 in fondo a tutti i nomi»: vale per tutti; con una parola in piu' («a quelli firmati») dipende
_PER_TUTTI = frozenset("a ad in di del dei al ai i il la le lo gli tutti tutte tutto ogni ognuno ciascuno uno file files nome nomi sempre anche loro the to of each every all name names them it per ci mi e con".split())
_CONDIZIONE = re.compile(r"\b(?:se|quando|dove|qualora|nel caso|per (?:quell\w|chi|il|la|i|le|gli|ogni)|a (?:quell\w|chi)|ai|alle|agli|al|alla|all['’]|nei|nelle|solo|soltanto|if|when|where|for (?:the|those)|only)(?!\w)", _I)
_SE_MANCA = re.compile(r"\b(?:se|quando|dove|if|when|where|wenn|falls)\b.{0,60}?(?:\bmanca\w*|\bnon (?:c['’]\S{1,2}|ci sono|si (?:trov|legg|cap|ved)\w*|trov\w+|lo (?:trovi|sai)|(?:è|e['’]|sono|hann?o?) (?:scritt|mess|indicat)\w*|hann?o?\b)|\bmissing|\bnot (?:there|found|written)|\bis no\b|\bisn['’]t|\bfehlt)", _I)

# ---- quello che non c'entra coi nomi, e quello che c'entra e non si capisce
_ALTRO_LAVORO = re.compile(r"\b(?:(?:sotto)?cartell[ae]|fogl\w+|tabell\w|elenc\w+|list[ae]|rig[ah]\w?|colonn\w|mail|e-?mail|messaggi\w?|whatsapp|excel|word|riassunt\w|calendari\w|agenda|promemoria|stampant\w|zip|lettera (?:a|per|al|alla|ai)|folders?|sheets?|tables?|lists?|rows?|columns?|spreadsheet)\b|"
                           r"\b(?:quando|appena|una volta che|when|once)\b.{0,20}\b(?:finit\w|finisci|done|finished|ready)\b|\b\w{2,10}(?:me|te|ce|glie|ve)(?:l[oaie]|ne)\b|\bfammi (?:vedere|sapere|un|una|la|il)\b|\b(?:mostrami|dimmi|chiedimi|avvisami|elencami|scrivimi)\b|\b(?:show|tell|ask) me\b|\blet me\b", _I)
_COSA_NUOVA = re.compile(r"\b(?:fogl\w+|tabell\w|elenc\w+|list[ae]|mail|e-?mail|messaggi\w?|excel|word|lettera|riassunt\w|document\w|sheets?|tables?|lists?|spreadsheet)\b", _I)   # «poi fammi un foglio, e in fondo metti la media»: in fondo al foglio
_SCRITTE = re.compile(r"[«\"“][^«»\"“”\n]{1,60}[»\"”]|(?<!\w)(?-i:[A-ZÀ-Ý]{2,20})(?!\w)")
_NEL_TESTO = re.compile(r"\b(?:al|nel|sul|in ogni|a ogni|dentro al?|to the|in the|in each)\s(?:document\w|tema|testo|pagina|foglio|document|page|text)\b", _I)
# «togli srl e spa» e' dei nomi, «togli i doppioni» e «toglili dal Desktop» no
_TOGLIE = re.compile(r"\s{0,3}(?:togli(?:ere|endo|amo)?|leva(?:re|ndo)?|elimina(?:re|ndo)?|rimuov(?:i|ere|endo)|cancella(?:re|ndo)?|remove|drop|delete|strip)\s{1,3}(?!(?:(?:i|il|le|la|gli|tutti|the|all|any)\s{1,3}){0,2}(?:doppi|duplic|file|document|copi|vecchi|original|cartell|quell|temi|fattur|old|those))", _I)
_COMANDO = re.compile(rf"\s{{0,3}}(?!aprile\b)(?:{_VERBO}|(?:{tappe._ALTRE})(?![\w-]))", _I)
_NON_COMANDA = re.compile(r"\s{0,3}(?:mett|scriv|aggiung|usa|lasci|tieni|fai in modo|numer|abbrevi|accorci|punta|togli|leva|rimuov|cambia|sostitu|add|append|put|write|use|keep|make sure|number|shorten|abbreviat|remove|drop|replace)", _I)
_DA_DOVE = re.compile(r"\b(?:scritt\w|dentro|trov\w+|legg\w+|all['’]inizio|in cima|in alto|prim[ae] (?:rig[ah]\w?|pagin[ae])|intestazion\w|contenut\w|stann?o|c['’](?:è|e)|ci sono|pres[aoie]|ricav\w+|guard\w+|found|written|inside|top|first (?:line|page)|steht|oben|écrit\w*|escrit\w+)\b|"
                      r"\bh(?:a|anno)\s{1,3}(?:messo|firmato|indicato)\b|\b(?:attent[oaie]|occhio|careful|watch out|mind)\b|"
                      r"\b(?:cont[ai]|vale|valgono)\b.{0,30}\b(?:mese|periodo|bust[ae])\b|\bnon\b.{0,30}\bpaga(?:t\w|mento)\b", _I)
_PRETESE = re.compile(r"\b(?:inizial\w|letter[ae]|caratter\w+|cifr[ae]|zer[oi]|progressiv\w+|numerat\w+|numerand\w+|abbrevia\w*|accorcia\w*|puntat\w|format\w|accent\w+|apostrof\w+|spazi\w?|attaccat\w|sezion\w|sigl\w|estension\w|roman[oi]|cort[oaie]|lung(?:o|a|hi|he|hezza)|massimo|contrario|invertit\w|"
                      r"scolastic\w|completi?|(?:il|del) resto|contator\w|senza|solo|soltanto|initials?|letters?|characters?|digits?|short\w*|abbreviat\w+|spaces?|format|suffix|prefix|progressive|counter|initial|only|without)\b", _I)
# «con cognome e nome, soltanto i temi», «surname and first initial», «first name, lowercase»: quella parola non e' un pezzo del nome
NON_PEZZO = re.compile(r"(?i)(?:maiuscol\w|minuscol\w|stampatello|lowercase|uppercase|capitals?|initials?|counters?|contator\w|inizial\w|progressiv\w|iniziand\w|numerat\w|abbreviat\w|puntat\w|cors\w iv\w|underscores?|trattin\w|lineett\w)\Z")
SOLO_QUESTI = re.compile(r"\b(?:solo|soltanto|only)\b", _I)
_DEI_NOMI = re.compile(r"\b(?:aggiung|mett|scriv|add|put)\w{0,6}\s.{0,40}?\b(?:in fondo|davanti|in front)\b|\b(?:in fondo|davanti|alla fine (?:del|dei|di ogni) nom\w)\b.{0,30}?\b(?:aggiung|mett|scriv)|\ba quell\w\b.{0,40}?\b(?:aggiung|mett|scriv)", _I)
_FORMATO = re.compile(r"\b(?:maiuscol|minuscol|stampatello|trattin|lineett|underscore|capital letters|upper ?case|lower ?case|hyphen)|\b(?:aggiung|mett|scriv|add|put)\w*\s.{0,40}\b(?:ne[il] nom[ei]|a[il] nom[ei]|in the (?:file ?)?names?)\b", _I)


# «mi raccomando, prima il cognome», «non viceversa»: la lista e' gia' in quell'ordine
_L_ORDINE = re.compile(r"\b(?:prima|per prim[oa]|davanti)\s{1,3}(?:(?:il|lo|la|i|le|gli|ci va|ci vuole|metti|ci metti)\s{1,3}|l['’]){0,3}(?P<a>[^\W\d_]{3,20})|(?P<b>[^\W\d_]{3,20})\s{1,3}(?:(?:va|sta|lo|la|voglio|vorrei|mettilo|mettila)\s{1,3}){0,2}(?:prima|per prim[oa]|davanti|first)\b", _I)
_NON_AL_CONTRARIO = re.compile(r"\b(?:non|not|mica)\s{1,3}(?:il contrario|al contrario|viceversa|nome e cognome|name and surname|the other way (?:a?round))\b", _I)


_MOSTRA = r"(?:fammi\s{1,3}(?:vedere|sapere)|fammel[aeio]\s{1,3}vedere|mostra(?:mi|mel[aeio])|chiedi(?:mi|mel[aeio])?|elenca(?:mi|mel[aeio])|scrivi(?:mi|mel[aeio])|avvisami|dimmi\s{1,3}(?:come|che|i|quali)|show\s{1,3}me|tell\s{1,3}me|ask\s{1,3}me|check\s{1,3}with\s{1,3}me)"
_FARLO = r"(?:prima\s{1,3}di\s{1,3}(?:farlo|fare|rinominar\w{0,2}|cambiar\w{0,2}|procedere|toccar\w{0,2}|modificar\w{0,2}|dargli|dare)|before\s{1,3}(?:you\s{1,3})?(?:do|doing|renam\w{1,3}|chang\w{1,3}|touch\w{0,3}))\b"
_PRIMA_VEDERLI = re.compile(rf"\b{_FARLO}[^.!?\n]{{0,60}}?\b{_MOSTRA}\b|\b{_MOSTRA}\b[^.!?\n]{{0,60}}?\b{_FARLO}|\bprima\s{{1,3}}{_MOSTRA}\b|\bfammi\s{{1,3}}prima\s{{1,3}}vedere\b|\b(?:fammi|fammel[aeio])\s{{1,3}}vedere\s{{1,3}}prima\b|\bmostra(?:mi|mel[aeio])\s{{1,3}}prima\b|"
                            r"\bnon\s{1,3}(?:farlo|rinominar\w{2}|cambiar\w{2}|toccar\w{2})\s{1,3}(?:ancora|subito|finch[eé])\b|\baspetta\s{1,3}(?:il mio|la mia|che ti|un mio)\b|\bfirst\s{1,3}(?:show|tell|ask)\s{1,3}me\b|\b(?:show|tell|ask)\s{1,3}me\b[^.!?\n]{0,40}?\bfirst\b|\bdon['’]?t\s{1,3}(?:do|rename|change)\s{1,3}(?:it|them|anything)\s{1,3}(?:yet|until)\b", _I)
_SE_MAI = re.compile(r"\b(?:se|nel dubbio|in caso|qualora|quando|if|in doubt|when)\b", _I)


def prima_vederli(chiesto) -> str:
    """«Fammi prima vedere come verrebbero»: la frase. «Se non ti torna qualcosa chiedimi prima» no."""
    for frase in re.split(r"(?<=[.!?;])\s{1,3}|\n", str(chiesto or "")[:6000]):
        if (m := _PRIMA_VEDERLI.search(frase)) and not _SE_MAI.search(frase[:m.start()][-60:]):
            return " ".join(m[0].split())
    return ""


def _stile(esempio: str) -> tuple | None:
    d = nomi_da_esempio._data(esempio)
    return due_cifre(d[3]) if d and d[2][2] else None


def due_cifre(stile: tuple) -> tuple:
    """«14-03-2026»: il giorno ha due cifre come il mese, e il 5 marzo diventa «05-03-2026»."""
    come, d = stile
    if come == "giorno" and len(str(d.get("g") or "")) == 2 and len(str(d.get("m") or "")) == 2:
        return come, {**d, "g": "0" + d["g"][-1], "m": "0" + d["m"][-1]}
    return stile


def _la_data(t: str) -> tuple | None:
    """Come vuole scritta la data: «giorno-mese-anno», «al contrario», «come 14-03-2026». None = qui non si parla di questo."""
    if m := _ISO.search(t):
        s = (m["s"] or "-").replace("/", "-")
        return _stile(f"2026{s}01{s}02") or ()
    if m := _GIORNO.search(t):
        s, a = (m["s"] or "-").replace("/", "-"), "26" if m["a"].lower() in ("aa", "yy") else "2026"
        return _stile(f"01{s}02{s}{a}") or ()
    if _A_PAROLE.search(t):
        return _stile("1 marzo 2026")
    if _DELLA_DATA.search(t) and (s := _stile(t)):
        return s
    return _stile("2026-01-02") if _ROVESCIA.search(t) else None


def _cosa(t: str, p: int, posto: bool) -> tuple[list[dict], int] | None:
    """(i pezzi da aggiungere che cominciano li', dove finiscono): «la data e il numero», «la parola saldo», «FIRMATO»."""
    from . import nomi_da_dentro as N
    if (m := _UNA_PAROLA.match(t, p)) and len(m["w"]) > 1 and m["w"].isupper() and N._CAMPO.match(t, p):   # «ci metti PRATICA»: quella parola, o il numero di pratica?
        return None
    q = p if N._LA_PAROLA.match(t, p) else N._ARTICOLI.match(t, p).end()
    pezzi, _segni, fini = N._lista(t, q)
    if pezzi:
        return N._insieme(pezzi, _segni)[0], fini[-1]
    if q > p and (m := _UNA_PAROLA.match(t, q)) and m["w"].isupper():   # «metti davanti la M»
        return [{"che": "fisso", "testo": m["w"], "di": [], "detto": m["w"]}], m.end()
    if (m := _UNA_PAROLA.match(t, p)) and not N._NON_E_LA_SCRITTA.match(m["w"]) and not re.match(r"(?i)(?:ci|gli|mi|vi|qualcosa|niente|nulla|altro|something|nothing)\Z", m["w"]) and (_DOPO_POSTO.match(t, m.end()) or len(m["w"]) > 1 and m["w"].isupper() or posto and _E_FINITA.match(t, m.end())) and not _COMANDO.match(m["w"]):
        return [{"che": "fisso", "testo": m["w"], "di": [], "detto": m["w"]}], m.end()
    return None


def _aggiunta(t: str) -> dict | None:
    """{"pezzi", "davanti", "tutti", "altre"}: «aggiungi TEMA in fondo», «con la data davanti». tutti = non dipende da niente; altre = le parole che dicono da che cosa."""
    for m in (*_AGGIUNGI.finditer(t), *((s,) if (s := _SENZA_VERBO.match(t)) else ())):
        posto = next((m[k] for k in ("p0", "p1") if m.groupdict().get(k)), "")
        if re.search(r"(?i)\b(?:non|senza|mai|don['’]?t|never|without)\s{1,3}\Z", t[:m.start()][-10:]):   # «non aggiungere altro»
            continue
        if not (cosa := _cosa(t, m.end(), bool(posto))):
            if m.re is _AGGIUNGI and (posto := posto or (x[0] if (x := re.search(_POSTO, t[m.end():], _I)) else "")):   # «ci metti PRATICA davanti»: che cosa, lo vede l'AI
                return {"pezzi": [], "scritta": bool(re.match(r"\s{0,3}[A-ZÀ-Ý]{2,20}(?![^\W_])", t[m.end():]))}
            continue
        pezzi, fine = cosa
        if d := _DOPO_POSTO.match(t, fine):
            posto, fine = posto or d["p2"], d.end()
        if not posto and m.re is _SENZA_VERBO:
            continue
        altre = [p for p in re.findall(r"[^\W_]+", liscio(t[:m.start()] + " " + t[fine:])) if p not in _PER_TUTTI]
        return {"pezzi": pezzi, "davanti": bool(_E_DAVANTI.search(posto)), "tutti": not altre, "altre": altre}
    return None


def _segno(t: str) -> tuple[str, bool] | None:
    """(il segno in mezzo, vale anche dentro ai pezzi). «gli spazi al posto dei trattini» sono gli spazi. ("", …) = non lo si e' capito; None = non parla di questo."""
    resta = _AL_POSTO.sub(" ", t)
    if not any(come.search(t) for _s, come in _SEGNI) and not _SEPARA.search(t):
        return None
    segno = next((s for s, come in _SEGNI if come.search(resta)), "")
    return (" " if segno and _NON.search(resta) else segno), bool(segno) and bool(_GLI_SPAZI.search(t))   # «senza trattini»: gli spazi, come sempre


def _lettere(t: str, pezzi: list[dict]) -> dict | None:
    """{"tutto": "su" | "giu"} o {"cognome": "su"}. None = non si capisce di che cosa parla."""
    from . import nomi_da_dentro as N
    fuori = {}
    for parte in re.split(r"\s(?:e|ed|and)\s", t):
        su, giu = _SU.search(parte), _GIU.search(parte)
        if bool(su) == bool(giu) or _NON.search(parte):
            return None
        di = {m.lastgroup for m in N._CAMPO.finditer(parte)}
        if not di or di == {"nome"} and _TUTTO.search(parte):
            fuori["tutto"] = "su" if su else "giu"
        elif di == {"cognome"} and any(x["che"] == "cognome" for x in pezzi):
            fuori["cognome"] = "su" if su else "giu"
        else:
            return None
    return fuori


_FINO_AL_CAMPO = re.compile(r"\s{0,3}(?:(?:prim|second|ultim|ver|su|inizial)[oaie]\s{1,3}|(?:first|last|second)\s{1,3})?", _I)   # «solo il primo cognome»


def _gia_cosi(t: str, pezzi: list[dict]) -> bool:
    """Dice di nuovo quello che nella lista c'e' gia': «prima il cognome», «solo quelli della 2B», «il cognome e' Khalil»."""
    from . import nomi_da_dentro as N
    if N._IL_COGNOME_E.search(t) or _NON_AL_CONTRARIO.search(t):
        return True
    if (m := N._SOLO.search(t)) and not ((c := N._CAMPO.search(t, m.end())) and _FINO_AL_CAMPO.fullmatch(t[m.end():c.start()])):   # quali file, e non come scriverli
        return True
    primo = next((c for m in _L_ORDINE.finditer(t) if (c := N._CAMPO.fullmatch(m["a"] or m["b"]))), None)
    return bool(primo) and bool(pezzi) and (pezzi[0]["di"][:1] == [liscio(primo[0])] if primo.lastgroup == "voce" else pezzi[0]["che"] == primo.lastgroup)


def _pezzetti(testo: str) -> list[tuple[str, int]]:
    fuori, da = [], 0
    for m in _TAGLIA.finditer(testo):
        fuori.append((testo[da:m.start()], da))
        da = m.end()
    return [(t, p) for t, p in [*fuori, (testo[da:], da)] if t.strip()][:40]


def _senza_esempi(testo: str, subito: bool) -> str:
    """«…, per esempio Rossi Anna 2B, tutto in maiuscolo» -> «…, , tutto in maiuscolo»."""
    from . import nomi_da_dentro as N
    for m in reversed([*((s,) if subito and (s := N._SUBITO_DOPO.match(testo)) else ()), *N._DOPO_ESEMPIO.finditer(testo)]):
        testo = testo[:m.start()] + " , " + testo[m.start("x") + len(N._fin_dove(m["x"])):]
    return testo


# «I nomi li voglio in maiuscolo. Rinominali con cognome e nome» si'; «adesso sono tutti in maiuscolo» no
_COM_E_ADESSO = re.compile(r"\b(?:hanno|ha|sono|erano|è|c['’]è|si chiamano|chiamat\w|chi|have|has|are|were|is)\b", _I)
_LO_VUOLE = re.compile(r"\b(?:vogli\w|vorrei|vuole|dev\w{1,4}|dovr\w{2,5}|usa(?:re|ndo|mi|te)?|mett\w{1,4}|scriv\w{1,4}|mi serv\w{1,3}|mi piac\w{1,5}|preferi\w{2,5}|want|should|must|need|use|put|prefer|please)\b", _I)


def _detto_prima(testi: list[str], pezzi: list[dict], r: dict) -> bool:
    """Maiuscolo e segni scritti prima della lista. False = ne parla, e non si capisce."""
    for testo in testi:
        if _COM_E_ADESSO.search(testo) and not _LO_VUOLE.search(testo):   # «si chiamano TEMA_1, TEMA_2, tutti in maiuscolo»
            continue
        for t, _da in _pezzetti(testo[-1500:]):
            pulito = _RIEMPITIVI.sub(" ", t).strip()
            come, s = bool(_SU.search(pulito) or _GIU.search(pulito)), _segno(pulito)
            if not come and s is None or _INIZIALI.search(pulito) or _COM_E_ADESSO.search(pulito) and not _LO_VUOLE.search(pulito):
                continue
            if come and (l := _lettere(pulito, pezzi)) is not None:
                r["lettere"] |= l
            elif come or not s[0]:
                return False
            else:
                r["segno"], r["ovunque"] = s
    return True


def leggi(chiesto: str, frase: str, dopo: str, pezzi: list[dict], testa: str = "") -> dict | None:
    """{"lettere": {…}, "segno", "ovunque", "data", "davanti": […], "fondo": […], "da_vedere": [{"frase", "pezzi", "davanti", "altre"}], "se_manca": frase}. None = parla dei nomi, e non si capisce."""
    from . import nomi_da_dentro as N
    r = {"lettere": {}, "segno": "", "ovunque": False, "data": None, "davanti": [], "fondo": [], "da_vedere": [], "se_manca": ""}
    tutte = N._frasi(chiesto)
    qui = tutte.index(frase) if frase in tutte else len(tutte)
    seguono = tutte[qui + 1:][:12]
    if not _detto_prima([*tutte[max(0, qui - 12):qui], testa], pezzi, r):
        return None
    attaccata = bool(re.match(r"\s{0,3}(?:,\s{0,3})?(?:e|ed|and|und|et|y|con|più|plus|with)\s", dopo, _I))
    for n, testo in enumerate([dopo, *seguono]):
        testo = _senza_esempi(testo[:1500], not n)
        if n and (N._ECCEZIONE.search(testo) or N._dei_doppi(testo)):
            continue
        sospesa, spiega, da_solo = "", False, attaccata and not n   # da_solo: comincia con «e», ed e' ancora la lista
        for t, da in _pezzetti(testo):
            pulito = _RIEMPITIVI.sub(" ", t).strip()
            if not re.search(r"\w", pulito):
                continue
            prima, spiegava, spiega, subito, da_solo = sospesa, spiega, False, da_solo, False
            sospesa = f"{prima}, {pulito}" if prima else pulito if _CONDIZIONE.match(pulito) else ""
            if _INIZIALI.search(pulito):
                continue
            if _SE_MANCA.search(pulito):
                r["se_manca"] = " ".join(testo[da:].split())[:200].strip(" .,;:")
                break
            if _SU.search(pulito) or _GIU.search(pulito):
                if (l := _lettere(pulito, pezzi)) is None:
                    return None
                r["lettere"] |= l
                continue
            if (d := _la_data(pulito)) is not None:
                if not d or not any(x["che"] == "data" for x in pezzi):
                    return None
                r["data"] = d
                continue
            if N._LASCIA.search(pulito) or N._DOPPI.search(pulito) and not _PRETESE.search(pulito) or N._dei_doppi(pulito) or N._ECCEZIONE.search(pulito):
                continue
            if (s := _segno(pulito)) is not None:
                fra = {m.lastgroup for m in N._CAMPO.finditer(pulito)}
                if not s[0] or fra and len(fra) < len(pezzi):   # «un trattino fra il cognome e il nome», e c'e' anche la classe
                    return None
                r["segno"], r["ovunque"] = s
                continue
            nudo = _SCRITTE.sub(" ", pulito)   # «aggiungi «lista» in fondo» non chiede una lista
            altro = bool(_ALTRO_LAVORO.search(nudo) or _NEL_TESTO.search(nudo) or _COMANDO.match(pulito) and not _NON_COMANDA.match(pulito))
            if not altro and (x := _aggiunta(pulito)):
                if not x["pezzi"]:   # «alla fine metti il voto»: nel nome, o dopo aver finito? «davanti ci metti PRATICA»: quella parola, o il suo numero? Questo lo vede l'AI
                    if not x["scritta"]:
                        return None
                    r["da_vedere"].append({"frase": f"{prima}, {pulito}" if prima else pulito, "pezzi": [], "davanti": False, "altre": []})
                    continue
                if x["tutti"] and not prima:
                    r["davanti" if x["davanti"] else "fondo"] += x["pezzi"]
                else:
                    r["da_vedere"].append({"frase": f"{prima}, {pulito}" if prima else pulito, "pezzi": x["pezzi"], "davanti": x["davanti"], "altre": re.findall(r"[^\W_]+", liscio(prima)) + x["altre"]})
                continue
            if _TOGLIE.match(pulito):
                return None
            if altro:   # da qui in poi e' un altro lavoro
                ancora = testo[da:] + "\n" + "\n".join(seguono[n:])
                return None if _FORMATO.search(ancora) or not _COSA_NUOVA.search(ancora) and _DEI_NOMI.search(ancora) else r
            if subito and N._CAMPO.match(pulito, N._ARTICOLI.match(pulito).end()):   # «cognome e nome scritto per intero»
                return None
            if _gia_cosi(pulito, pezzi) or not _PRETESE.search(pulito) and (_DA_DOVE.search(pulito) or spiegava and N._CAMPO.fullmatch(pulito, N._ARTICOLI.match(pulito).end())):   # «… ha messo prima il nome e poi il cognome»
                spiega = True
                continue
            if _PRETESE.search(pulito) or N._CAMPO.search(pulito) or subito:
                return None
    return r


# ---- «a quelle di marzo», «a quelli della 2B», «a quelli sopra i 100 euro»: lo vede il codice
_DEL_MESE = re.compile(r"\b(?:(?:d(?:i|el|ella)|of|from)\s{1,3}|dell['’]\s{0,2})(?:(?:mese|classe|anno|month|class|year)\s{1,3}(?:di\s{1,3})?)?(?P<x>[^\W_]{1,20})(?:\s{1,3}(?P<anno>(?:19|20)\d\d))?(?![^\W_])", _I)
_SCADE = re.compile(r"\b(?:scad\w{2,6}|expir\w{1,4})\s{1,3}(?:ad?|in|nel|di|del)\s{1,3}(?:(?:mese|anno)\s{1,3}(?:di\s{1,3})?)?(?P<x>[^\W_]{1,20})(?:\s{1,3}(?P<anno>(?:19|20)\d\d))?(?![^\W_])", _I)
_COSE = re.compile(r"(?:document|tem|compit|verific|polizz|pratic|fattur|ricevut|scontrin|bollett|contratt|preventiv|verbal|curricul|referto|refert|cedolin|bust|invoic|receipt|contract|quote|polic|essay)[^\W\d_]{0,5}|files?", _I)
_SOGLIA = re.compile(r"\b(?:(?P<su>sopra|oltre|pi[uù] di|superior\w a|maggior\w di|over|above|more than)|(?P<giu>sotto|meno di|inferior\w a|minor\w di|under|below|less than))\s{1,3}(?:(?:i|gli|ai|the)\s{1,3})?(?:€\s?|euro\s)?(?P<n>\d[\d.,]{0,9}\d|\d)\s{0,3}(?:€|euro?\b)", _I)
_CHI_SONO = frozenset("alla alle allo agli quelli quelle quello quella se e è sono the those ones del della dello dei delle dell di mese classe anno euro eur totale importo of from class month year che hanno ha".split()) | _PER_TUTTI


def vale_per(d: dict, testo: str) -> bool | None:
    """Quell'aggiunta va in questo documento? None = bisogna leggerlo: lo si chiede."""
    from . import nomi_da_dentro as N, numeri_in_ordine
    testa = liscio(testo[:800])
    # «alle fatture di marzo»: la parola «fatture» non toglie niente se il documento dice di essere una fattura
    resto = lambda m: [p for p in d["altre"] if p not in _CHI_SONO and p not in re.findall(r"[^\W_]+", liscio(m[0])) and not (_COSE.fullmatch(p) and (p[:-1] in testa or p[:4] in ("file", "docu")))]  # noqa: E731
    if (m := _SOGLIA.search(d["frase"])) and not resto(m):
        quanto = numeri_in_ordine.importo_di(testo)[0]
        return None if quanto is None else quanto > numeri_in_ordine._valore(m["n"]) if m["su"] else quanto < numeri_in_ordine._valore(m["n"])
    for m in (*_SCADE.finditer(d["frase"]), *_DEL_MESE.finditer(d["frase"])):
        x = liscio(m["x"])
        if resto(m):
            continue
        if x in N._MESI or re.fullmatch(r"(?:19|20)\d\d", x):
            quando = N.date_di(testo, ["scadenza"] if m.re is _SCADE else [])[0]
            return None if not quando else (x not in N._MESI or quando.month == N._MESI.index(x) + 1) and str(quando.year) == (m["anno"] or (x if x.isdigit() else str(quando.year)))
        if N._CLASSE.fullmatch(m["x"]):
            sue = N._classe_di(N._righe(testo))
            return None if len(sue) != 1 else liscio(N._bella_classe(sue[0])) == liscio(N._bella_classe(m["x"]))
    return None
