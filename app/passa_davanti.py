"""«Se pero' nel nome c'e' scritto vecchio va in Vecchi, di qualunque materia sia»: una regola che passa davanti alle altre (26/12/2026).

Provando con un'AI vera: un file per ogni materia, e quelli vecchi per conto loro. L'app riconosceva l'eccezione solo se era detta con «che siano… non importa» o «anche se sono…», e con la parola fra virgolette: due file
vecchi sono finiti nella cartella della materia. Un'altra volta le scarpine da neonato insieme alle altre foto. La gente lo dice in cento modi: «vanno pero' tutti in…», «hanno la precedenza», «a prescindere dal cliente».
- eccezioni(): quali regole passano davanti, e come si riconoscono i loro file: la parola nel nome, l'elenco detto con «cioe'», il tipo, o le parole della frase;
- davanti():   {file: cartella}, solo quelli che si riconoscono di sicuro dal nome;
- forse():     quelli che potrebbero essere dei loro, e dal nome non si vede: non li sposta l'app da sola;
- oscura():    c'e' un'eccezione, e dal nome non si vede quali file riguarda. Allora due letture uguali dell'AI non bastano: di solito la dimenticano tutte e due le volte.
«Anche se sono tante», «anche quelle del dentista» non sono un'eccezione, se non parlano di un'altra regola. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import functools
import re
import unicodedata

from . import in_ordine

_FINE = re.compile(r"[;!?\n]|\.(?=\s|$)")
_S = r"\s{1,3}"
# Fino alla virgola, o fino a dove comincia un'altra cosa: «… e vanno in ¤», «… e le ricevute». ¤ e' il nome di una cartella
_FIN_LI = (r"(?:(?!\b(?:in|nel|nell[ao']?|dentro|into|to|dans|en|em|na|no|nach|a)\s{1,3}(?:(?:una|un|la|le|the|une|eine[nr]?|uma|cartella|sottocartella|folder|ordner|dossier|carpeta|pasta)\s{1,3}){0,3}[«\"“„]?¤|"
           r"\b(?:e|ed|and|und|et|y)\s{1,3}(?:il|lo|la|i|gli|le|quell\w{1,2}|tutt\w|the|die|der|das|les|los|las|os|as)\b)[^,.;:!?\n¤])")


def _con_spazi(cerca: str) -> re.Pattern:
    return re.compile(cerca.replace(" ", _S))


def _piatto(t: str) -> str:
    """Minuscolo e senza accenti, ma lungo uguale: le posizioni sono quelle del testo vero."""
    return t.lower() if t.isascii() else "".join((unicodedata.normalize("NFD", c)[:1] or c).lower()[:1] or c for c in t.replace("’", "'"))


# Quelli che parlano di un'altra regola: «anche se sono da neonato», «anche quelli di storia», «foto comprese». Contano solo se l'altra regola c'e'
_ANCHE = (rf"anche (?:se|quando) (?:sono|e'?|fossero|si tratta|riguard\w+|parl\w+)\b{_FIN_LI}{{0,60}}|anche (?:d[ai] |in |con |per )?(?:quell[ie]|le|i|gli)\b{_FIN_LI}{{1,60}}|compres[eio] (?:quell[ie]|le|i|gli)\b{_FIN_LI}{{1,60}}|\w{{3,16}} compres[eio]\b|"
          rf"even (?:if|when) (?:they|it|the|those|these)\b{_FIN_LI}{{0,60}}|even (?:the|those)\b{_FIN_LI}{{1,60}}|auch wenn\b{_FIN_LI}{{0,60}}|meme (?:si|s'ils?|s'elles?|s'il)\b{_FIN_LI}{{0,60}}|aunque (?:sean?|fueran?)\b{_FIN_LI}{{0,60}}|mesmo (?:que|se) (?:sejam?|for(?:em)?)\b{_FIN_LI}{{0,60}}")
_DAL = r"d(?:a|al|alla|all'|ai|agli|alle|i|el|e|o|er|en|em)"
_SEMPRE = (r"(?:d[ia]|in|con|per|a) (?:qualunque|qualsiasi) (?:\w{3,16} ){1,2}(?:sia|siano|fosse|fossero)\b|(?:qualunque|qualsiasi|quale che|quali che) (?:cosa |\w{3,16} )?(?:sia|siano)\b(?: (?:il|la|lo|l') ?\w{3,16})?|comunque siano\b|di (?:qualunque|qualsiasi) (?:tipo|genere|formato|natura|specie)\b|"
           r"che sia(?:no)? (?:\w{2,16}[\s,]{1,3}){1,6}?(?:o|od|oppure) \w{2,16}(?: \w{3,16})?|(?:(?<=[,:(]\s)(?:\w{3,16},\s){1,3})?\w{3,16} (?:o|od|oppure) \w{2,16} (?:che siano|non (?:importa|conta|cambia)|fa lo stesso|e' lo stesso|poco importa)\b|"
           rf"(?:il|la|lo|l') ?\w{{3,16}} non (?:importa|conta|c'entra)\b|(?:non|poco) importa (?:se|che|qual[ei]|di che|il|la|lo|l'|cosa)\b{_FIN_LI}{{0,40}}|"
           rf"(?:a prescindere|indipendentemente)\b(?: {_DAL} ?\w{{3,16}}(?: d\w{{1,4}} \w{{3,16}})?)?|(?:hanno|ha|abbiano|abbia|avranno|avra|con) (?:sempre |comunque |pero'? )?(?:la )?(?:precedenza|priorita)\b(?: (?:su|sul|sulla|sui|sugli|sulle|rispetto)\b{_FIN_LI}{{0,40}})?|"
           r"(?:vengono|viene) prima (?:di|del|degli|delle) (?:tutt\w+|altr\w+)|passano? davanti\b(?: a\w{0,3} \w{3,16})?|"
           rf"no matter (?:what|which|who|whose|if)\b{_FIN_LI}{{0,40}}|regardless\b(?: of (?:the |their |its )?\w{{2,16}})?|whichever (?:\w{{3,16}} )?(?:it|they|one)(?: (?:it|they))?(?: (?:is|are)\b)?|whatever (?:(?:the|their|its) \w{{3,16}}|they|it|type|kind)(?: (?:is|are|may be)\b)?|(?:take|takes|have|has|get|gets) (?:precedence|priority)\b|"
           rf"(?:ganz )?egal (?:ob|was|welche\w*|wie|von)\b{_FIN_LI}{{0,40}}|unabhangig\b(?: von \w{{3,16}}(?: \w{{3,16}})?)?|(?:haben|hat) (?:immer )?vorrang\b|"
           rf"peu importe\b{_FIN_LI}{{0,40}}|quel(?:le)?s? que soi(?:t|ent)\b{_FIN_LI}{{0,40}}|independamment\b(?: {_DAL} ?\w{{3,16}})?|(?:ont|a) (?:toujours )?(?:la )?priorite\b|"
           rf"(?:no|nao) importa\b{_FIN_LI}{{0,40}}|sean? cual(?:es)? sean?\b{_FIN_LI}{{0,40}}|sejam? qual(?:is)? for(?:em)?\b{_FIN_LI}{{0,40}}|independ(?:ientemente|entemente)\b(?: {_DAL} ?\w{{3,16}})?|t(?:ienen?|em) (?:prioridade?|preferencia)\b")
_SEGNI = _con_spazi(rf"\b(?:(?P<anche>{_ANCHE})|(?P<sempre>{_SEMPRE}))")
# Questi stanno proprio davanti alla cartella: «vanno pero' tutti in…», «vanno comunque in…», «le voglio invece tutte insieme in…»
_SUBITO_PRIMA = _con_spazi(r"\b(?:(?:vann?o|va|vadano|andranno|andrebbero|andare|mett\w+|spost\w+|port\w+|finisc\w+|voglio|vorrei) (?:\w{1,8} ){0,2}?(?:comunque|in ogni caso|lo stesso|ugualmente|a prescindere) (?:tutt[eiao] (?:quant[ie] |insieme )?)?|"
                           r"(?:pero'?|invece),? (?:\w{1,12},? ){0,4}?tutt[eiao] (?:quant[ie] |insieme )?|tutt[eiao] (?:quant[ie] )?(?:pero'?|invece) (?:\w{1,8} ){0,2}?)(?=(?:in|nell?|nell[ao']|dentro)\b)|"
                           r"\b(?:but|though|however|aber|mais|pero|mas) (?:\w{1,12} ){0,5}?(?:all|alle|tous|toutes|todos|todas) (?:(?:go|should go|kommen|gehen|vont|van|vao) )?(?=(?:in|into|to|inside|nach|dans|en|a|em|na|no|para)\b)")
_COMUNQUE = _con_spazi(r"\b(?:comunque|in ogni caso|lo stesso|ugualmente|a prescindere|pero'?|invece|tutt[eiao]|quant[ie])(?![\w'])")
_NEGATA = re.compile(r"\b(?:non|senza|not|without|nicht|ohne|pas|sans|no|sin|nao|sem|mai|never|tranne|eccetto|salvo|except)\b")
_STACCA = re.compile(r"[,:()]|\b(?:e|ed|ma|mentre|invece|and|but|while|und|aber|et|mais|y|pero|mas)\b")

# ---- come si riconoscono i suoi file

_LA_PAROLA = r"(?:la parola|la scritta|la dicitura|la sigla|le lettere|il termine|the words?|das wort|dem wort|le mots?|la palabra|a palavra)"
_IL_NOME = r"(?:nome|titolo|name|names|title|filename|file name|nombre|titulo|nom|titre|namen|dateinamen|titel)"
# «se nel nome c'e' scritto X», «con scritto nel titolo X»
_NEL_NOME = _con_spazi(rf"(?:\bnel(?:l'intestazione|l'oggetto| {_IL_NOME})(?: del(?: file| documento)?)? (?:c'e'?|ce|hanno|ha|abbiano|abbia|compare|compaiono|appare|si legge|sta|port\w+|contien\w+|conteng\w+)(?: (?:gia|anche|proprio|scritt[oaie]|{_LA_PAROLA}))* |"
                       rf"\bscritt[oaie] nel {_IL_NOME} (?:{_LA_PAROLA} )?|\bwhose (?:file)?names? (?:contains?|has|have|says?) (?:{_LA_PAROLA} )?|\bin deren {_IL_NOME} (?:{_LA_PAROLA} )?)")
# «con X nel nome»: finisce prima di «nel nome»
_CON_X = _con_spazi(rf"\b(?:con|c'e'?|hanno|ha|abbiano|abbia|contengono|contiene|compare|appare|port\w+|with|having|has|have|says?|contain\w*|mit|avec|ont|contenant|tienen|tengan|llevan|lleven|com|tem|tenham|tiverem) (?:scritt[oaie] |{_LA_PAROLA} )?"
                    rf"[«\"“„]?(?P<x>[^\s«»\"“”,;:.()][^«»\"“”,;:.()\n]{{0,30}}?)[»\"”“]? (?:scritt[oaie] )?(?:nell?|nell'|in the|in their|im|dans le|dans leur|en el|en su|no|na) {_IL_NOME}\b")
# «che contengono la parola X», «dove c'e' scritto X», «che finiscono con X»
_DICE_X = _con_spazi(rf"\b(?:(?P<come>finisc\w*|termin\w*|cominci\w*|inizi\w*|end(?:s|ing|en|et)?|start(?:s|ing|en|et)?|begin(?:s|ning|nen|nt)?|finiss\w*|commenc\w*|empiez\w*|acab\w*|comec\w*) (?:con|per|in|with|mit|auf|par|por|com|em|a) (?:{_LA_PAROLA} )?|"
                     rf"(?:c'e'?|hanno|ha|abbiano|abbia|con|port\w+) (?:sopra |su )?scritt[oaie] (?:sopra |su |anche )?(?:{_LA_PAROLA} )?|(?:con|c'e'?|hanno|ha|contengono|contiene|contengano|port\w+|with|having|contain\w*|say\w*|mit|enthalt\w*|avec|contien\w*|com|cont[eê]m) {_LA_PAROLA} )")
_FRA_VIRGOLETTE = re.compile(r"\s{0,3}[«\"“„]\s{0,3}([^«»\"“”„\n]{2,40}?)\s{0,3}[»\"”“]")
# Dopo la parola: «vecchio il file va…», «bozza mettilo…», «unpaid go…»
_BASTA = re.compile(r"(?:il|lo|la|i|gli|le|un|una|quell[aoie]|in|nel|nell[ao]?|dentro|e|ed|o|oppure|ma|anche|che|pero|allora|quindi|poi|di|da|va|vanno|vai|devono|deve|finisc\w+|fini\w+|mett\w+|spost\w+|port\w+|infil\w+|lasci\w+|sono|stanno|sta|voglio|vorrei|li|perche|quando|se|sempre|comunque|tutt\w+|"
                    r"the|into|to|go|goes|should|must|put|move|and|or|but|then|it|they|is|are|kommen?|gehen?|geht|soll\w*|steht|leg\w*|und|oder|der|die|das|vont|va|doi\w+|mets|dans|et|ou|le|les|van|va|deben?|pon\w*|en|y|el|los|las|vao|vai|deve\w*|coloca|em|os|as)\b|[^\w\s]")
_SI_LEGA = frozenset("da non in per di a con senza gia to not un zu a par por para sin sem".split())

# «Cioe' A, B e C», «(A, B e C)»: sono tutti. «Tipo A e B», «come A e B»: ce ne possono essere altri
_ELENCO = _con_spazi(r"\b(?:cioe'?|ossia|ovvero|vale a dire|that is|i\.e\.|meaning|namely|d\. ?h\.|das heis{1,2}t|c'est[- ]a[- ]dire|es decir|o sea|ou seja|isto e'?)[\s,]|(?P<parentesi>\()|(?P<esempi>,? (?:tipo|come|ad esempio|per esempio|such as|like|for example|zum beispiel|z\. ?b\.|wie|par exemple|comme|por ejemplo|por exemplo|como) )")
_UN_VERBO = re.compile(r"\b(?:vogli\w*|vorre\w*|mett\w*|spost\w*|port\w*|tien\w*|tener\w*|dev\w*|sono|vann?o?|perch\w*|che|quell\w*|quest\w*|want|put|move|keep|should|because|will|soll\w*|leg\w*|weil|veux|mets|parce|quiero|pon\w*|porque|quero)\b")
_PER_OGNI = _con_spazi(r"\b(?:per ogni|per ciascun\w?|ogni|ciascun\w|for each|for every|each|every|fur jede\w*|pro|pour chaque|chaque|para cada|cada|per|by|nach|par|por) (?P<x>\w{3,16})")


def _detta(piatto: str, da: int) -> str:
    """La parola detta da li' in poi, anche senza virgolette: «vecchio il file va in…» e' «vecchio». "" = non si vede dove finisce."""
    pezzi = [m[0] for m in re.finditer(r"[\w&'-]{1,40}|[^\w\s]", piatto[da:da + 120])][:4]
    if not pezzi or _BASTA.fullmatch(pezzi[0]) and pezzi[0] not in _SI_LEGA:
        return ""
    quanti = 2 if pezzi[0] in _SI_LEGA else 1
    if len(pezzi) < quanti or quanti == 2 and _BASTA.fullmatch(pezzi[1]) or len(pezzi) > quanti and not _BASTA.fullmatch(pezzi[quanti]):
        return ""
    return " ".join(pezzi[:quanti])


_O_ANCHE = re.compile(r"\s{1,3}(?:o|od|oppure|or|oder|ou)\s{1,3}")


def _dette(piatto: str, da: int) -> list[tuple[str, bool]]:
    """Le parole dette da li' in poi: «2023 o 2024 vanno…» sono due. [(parola, fra virgolette)]"""
    fuori = []
    for _volta in range(6):
        if q := _FRA_VIRGOLETTE.match(piatto, da):
            fuori.append((" ".join(q[1].split()), True))
            da = q.end()
        else:
            x = _detta(piatto, da)
            fuori.append((x, False))
            if not x:
                break
            da = re.match(r"[^\w]*" + r"\s+".join(map(re.escape, x.split())), piatto[da:da + 200]).end() + da
        if not (o := _O_ANCHE.match(piatto, da)):
            break
        da = o.end()
    return fuori


def _nel_nome(che: str) -> tuple[list[tuple], int]:
    """([(come, la parola, detta fra virgolette, parla proprio del nome)], da dove comincia a dirlo). La parola "" = lo dice, ma non si capisce qual e'. «Se c'e' scritto scaduto» puo' anche voler dire dentro al documento."""
    fuori, da = [], len(che)
    for cerca in (_NEL_NOME, _CON_X, _DICE_X):
        for m in cerca.finditer(che):
            if any(m.start() < a and b < m.end() for b, a, *_v in fuori):   # gia' presa da quella di prima
                continue
            come = (m.groupdict().get("come") or "")[:3]
            if "x" in m.groupdict():
                dette = [(" ".join(x.split()).strip("«»\"“”„ "), any(c in m[0] for c in "«\"“„")) for x in _O_ANCHE.split(m["x"])]
            else:
                dette = _dette(che, m.end())
            fuori += [(m.start(), m.end(), "fine" if come in ("fin", "ter", "end", "aca") else "inizio" if come else "dentro", x, esatta, cerca is not _DICE_X or bool(come) or esatta) for x, esatta in dette]
            da = min(da, m.start())
    return [(come, x, esatta, proprio) for _a, _b, come, x, esatta, proprio in fuori], da


# «Dateien mit alt im Namen», «ceux avec…», «los que tienen…»: vuol dire «quelli», non e' una parola da cercare
_QUELLI = re.compile(r"(?:datei|dateien|sachen|dinge|alles?|jene|diejenigen|welche|fichiers?|ceux|celles|choses|tout\w*|archivos?|cosas|aquell\w+|tod[oa]s?|quando|dove|qualora|caso|volta|qualcuno|qualcosa|vedi|trovi|leggi|risulta\w*|cioe|ossia|ovvero|allora|adesso|ora|dopo|prima|when\w*|where|wenn|falls|quand|lorsque|cuando|donde|onde|tranne|eccetto|salvo|except|but|though|however|while|aber|mais|pero|mas|arquivos?|ficheiros?|coisas|aquel\w+|tudo|things?|stuff|items?|ones|those|anything|everything|whatever|"
                     r"documentos?|documents?|dokumente?|tienen|tengan|tem|tenham|ont|altr\w+|esser\w*|cos[ie]|nostr\w+)")
_CODA = re.compile(r"(?:vann?o|va|vadano|and\w+|dev\w+|dovr\w+|l[aeio]|ci|mett\w+|voglio|vorrei|vogliamo|spost\w+|port\w+|finisc\w+|fini\w+|tutt\w+|quant[ie]|insieme|sempre|anche|poi|go|goes|should|must|all|always|kommen|kommt|gehen|geht|sollen|alle|tous|toutes|vont|doivent|van|deben|vao|devem|todos|todas)")


_COMINCIA_LI = re.compile(r"\s*(?:(?:e|ed|ma|pero|mentre|invece|poi|and|but|while|und|aber|et|mais|y|pero|mas)\b|(?:il|lo|la|i|gli|le|l'|quell\w+|tutt\w+|ogni|the|all|every\w*|any\w*|die|der|das|alle\w*|les|ceux|celles|tous|toutes|los|las|todos|todas|os|as)(?!\w))")


def _parole_di(pezzo: str) -> tuple[list[str], set[str]]:
    parole = in_ordine._parole(_COMUNQUE.sub(" ", pezzo))
    return [in_ordine._radice(p) for p in parole if not in_ordine._di_un_tipo(p) and not _QUELLI.fullmatch(p)], in_ordine._tipo(parole)


_VERBO = re.compile(rf"\b{in_ordine._METTERE}\b")
_LE_COSE = re.compile(r"(?:il|lo|la|i|gli|le|l'|quell\w+|tutt\w+|the|all|every\w*|any\w*|die|der|das|alle\w*|les|ceux|celles|los|las|os|as)(?!\w)")


def _soggetto(pezzo: str) -> str:
    """«Metti le scarpine e i bavaglini», «le scarpine e i bavaglini le voglio per conto loro»: «le scarpine e i bavaglini»."""
    fra = []
    for t in _VERBO.split(_COMUNQUE.sub(" ", pezzo)):
        parole = t.split()
        while parole and _CODA.fullmatch(parole[-1]):
            parole.pop()
        quelle = next((i for i in reversed(range(1, len(parole))) if re.fullmatch(r"quell[aeio]|those|ceux|celles", parole[i])), 0)   # detto senza virgole: «… per ogni paese quelle dei gatti»
        if in_ordine._parole(t := " ".join(parole[quelle:])):
            fra.append(t)
    return next((t for t in reversed(fra) if _LE_COSE.match(t)), fra[0] if fra else "")


def _come_si_riconoscono(vero: str, che: str, nome: str, dopo: str) -> dict | None:
    """Le voci di una regola, da quello che dice prima della cartella. {"voci": [...], "chiara": dal nome si vedono tutti}. None = non e' un'eccezione da guardare: «tutto quello di Nocera» ha gia' la sua regola, il resto non passa davanti."""
    r = in_ordine._regola(nome, vero, vero, dopo) if vero.strip() else None
    if r and (r["tutto"] or r["resto"]):
        return None
    dette, inizio = _nel_nome(che)
    if dette:
        soggetto, tipo = _parole_di(_soggetto(re.split(r"[,:]", che[:inizio])[-1]))   # «i preventivi con scritto scaduto»: un contratto scaduto no
        if any(not x for _c, x, *_e in dette) or re.search(r"\b(?:non|not|nicht|ne|no|nao|never|mai)\s*\Z", che[:inizio]):
            return {"voci": [], "chiara": False, "tipo": False}
        return {"voci": [{"nel_nome": d[:3], "parole": soggetto[:3], "tipo": tipo} for d in dette], "chiara": all(d[3] for d in dette), "tipo": False}
    voci, chiara = [], False
    if m := _ELENCO.search(che):
        elenco = che[m.end():].partition(")")[0] if m["parentesi"] else che[m.end():]
        for pezzo in re.split(r"[,:]|\b(?:e|ed|o|and|or|und|oder|et|ou|y)\b", elenco):
            if _UN_VERBO.search(pezzo):   # «…, le voglio per conto loro»: l'elenco e' finito
                break
            sue, tipo = _parole_di(pezzo)
            voci += [{"parole": sue, "tipo": tipo}] if sue or tipo else [{"nel_nome": ("dentro", n, False), "parole": [], "tipo": set()} for n in re.findall(r"(?<!\d)\d{2,4}(?!\d)", pezzo)[:4]]
        chiara = bool(voci) and not m["esempi"]
        che = che[:m.start()]
    pezzi = [p for p in re.split(r"[,:]", che) if in_ordine._parole(_soggetto(p))]
    ultimo = next((p for p in reversed(pezzi) if _COMINCIA_LI.match(p)), pezzi[0] if pezzi else "")   # «le bollette della casa al mare, luce gas o acqua, vanno…»: «acqua» da sola e' anche quella dell'altra casa
    if not chiara and not _NEGATA.search(ultimo):
        for pezzo in re.split(r"\b(?:e|ed|o|and|or|und|oder|et|ou|y)\b", _soggetto(ultimo)):
            sue, tipo = _parole_di(pezzo)
            voci += [{"parole": sue, "tipo": tipo}] if sue or tipo else []
        if not voci and r and r["tipo"] and not r["stringe"]:   # «i documenti in Carte»
            voci = [{"parole": [], "tipo": r["tipo"]}]
    di_tipo = bool(voci) and all(not v["parole"] for v in voci)
    return {"voci": voci, "chiara": chiara or di_tipo, "tipo": di_tipo}


def col_nome(che: str) -> dict:
    """«I preventivi con scritto bozza nel nome»: le stesse cose per una regola qualunque di in_ordine.py. {} = non parla del nome dei file, o non si capisce che parola e'."""
    piatto = _piatto(che)
    dette, inizio = _nel_nome(piatto)
    prima = re.split(r"[,:]", piatto[:inizio])[-1]
    if not dette or any(not x for _c, x, *_e in dette) or re.search(r"\b(?:non|not|nicht|ne|no|nao|never|mai)\s*\Z", prima):
        return {}
    soggetto, tipo = _parole_di(_soggetto(prima))
    return {"nel_nome": [d[:3] for d in dette], "proprio": all(d[3] for d in dette), "parole": [in_ordine._radice(p) for d in dette for p in in_ordine._parole(d[1])], "stringe": soggetto[:3], "tipo": tipo}


def _di_chi(piatto: str, segno: re.Match, nomi: list, frase: tuple[int, int]) -> int | None:
    """Di quale cartella parla quel «di qualunque tipo siano»: quella detta prima, o quella che sta per dire. Il numero in nomi, None = non si sa."""
    qui = [i for i, n in enumerate(nomi) if frase[0] <= n[0] < frase[1]]
    prima = next((i for i in reversed(qui) if nomi[i][1] <= segno.start()), None)
    dopo = next((i for i in qui if nomi[i][0] >= segno.end()), None)
    if dopo is None and prima is None:   # «… in Vecchi. Di qualunque materia siano.»
        ultima = next((i for i in reversed(range(len(nomi))) if nomi[i][1] <= frase[0]), None)
        return ultima if ultima is not None and not in_ordine._parole(piatto[frase[0]:segno.start()]) and not in_ordine._parole(piatto[segno.end():frase[1]]) else None
    if dopo is None or prima is None:
        return prima if dopo is None else dopo
    pezzi = _STACCA.split(piatto[segno.end():nomi[dopo][0]])
    altro = len(pezzi) > 1 and bool(in_ordine._parole(in_ordine._VERBI.sub(" ", _COMUNQUE.sub(" ", pezzi[-1]))))   # «…, di qualunque anno siano, e le scarpine in Neonato»: li' ne comincia un'altra
    attaccato = not in_ordine._parole(in_ordine._VERBI.sub(" ", piatto[nomi[prima][1]:segno.start()]))
    return prima if altro or attaccato else dopo


def eccezioni(chiesto) -> tuple[dict, ...]:
    """[{"in": cartella o "" se non si capisce quale, "voci", "chiara", "quanto"}]: quanto = 3 «hanno la precedenza su tutto», 2 «anche se sono da neonato», 1 le altre."""
    return _eccezioni(str(chiesto or "")[:6000])


@functools.lru_cache(maxsize=32)
def _eccezioni(testo: str) -> tuple[dict, ...]:
    segni, piatto, nomi = _segni(testo)
    if not segni:
        return ()
    fini = [0, *(m.end() for m in _FINE.finditer(piatto)), len(piatto) + 1]
    frasi = list(zip(fini, fini[1:]))
    regole, trovate = in_ordine.regole(testo), {}
    for m, come in segni[:60]:
        frase = next(f for f in frasi if f[0] <= m.start() < f[1])
        if m[0].startswith("che sia") and _VUOLE_CHE.search(piatto, max(0, m.start() - 24), m.start()):   # «voglio che sia ordinata per anno o per autore»
            continue
        if come == "prima":
            chi = next((i for i, n in enumerate(nomi) if n[0] == m.end()), None)
            if chi is None:   # «mettile comunque in ordine»
                continue
        else:
            chi = _di_chi(piatto, m, nomi, frase)
            if chi is None and in_ordine._TENERE.search(testo[frase[0]:frase[1]]):   # «se non sai dove va lascialo li', anche se e' uno schema strano»
                continue
        nome = nomi[chi][2] if chi is not None else ""
        if come == "anche" and not _parla_di_un_altra(m[0], nome, regole, piatto):
            continue
        if not nome:
            trovate[("", m.start())] = {"in": "", "voci": [], "chiara": False, "quanto": 1}
            continue
        inizio = max(nomi[chi - 1][1] if chi else 0, next(f[0] for f in frasi if f[0] <= nomi[chi][0] < f[1]))
        da, a = inizio, nomi[chi][0]
        if not in_ordine._parole(in_ordine._VERBI.sub(" ", _COMUNQUE.sub(" ", piatto[da:a]))) and not in_ordine._DOCUMENTI.search(piatto[da:a]) and not _nel_nome(piatto[da:a])[0]:   # «in Vecchi quelli con scritto vecchio»: che cosa ci va lo dice dopo
            da, a = nomi[chi][1], min(nomi[chi + 1][0] if chi + 1 < len(nomi) else len(testo), next(f[1] for f in frasi if f[0] <= nomi[chi][0] < f[1]))
        r = _come_si_riconoscono(_senza(testo, segni, da, a), _senza(piatto, segni, da, a), nome, testo[da:a + 90])
        if r is None or r["tipo"] and come == "sempre" and not _lo_divide_cosi(m[0], piatto):   # «le foto di qualsiasi formato in Foto»
            continue
        if come != "anche" and _DI_OGNI_TIPO.search(m[0]):
            for v in r["voci"]:
                v["tipo"] = set() if v["parole"] else v["tipo"]
        quanto = 3 if re.search(r"(?:su|di|over|uber) tutt|prima di tutt|over every", m[0]) else 2 if come == "anche" else 1
        if (vecchia := trovate.get((nome, da))) is None or quanto > vecchia["quanto"]:
            trovate[(nome, da)] = {"in": nome, "voci": r["voci"], "chiara": r["chiara"], "quanto": quanto}
    return tuple(trovate.values())


def _segni(testo: str) -> tuple[list, str, list]:
    """(i segni di un'eccezione con di che genere sono, il testo piatto, [(da, a, nome della cartella o "")])."""
    piatto = _piatto(testo)
    if not (_SEGNI.search(piatto) or _SUBITO_PRIMA.search(piatto)):
        return [], piatto, []
    senza, nomi, coperto = in_ordine._GIA_C_E.sub(lambda m: " " * len(m[0]), testo), [], piatto
    for m in in_ordine._DOVE.finditer(senza):
        nome = " ".join((m["a"] or m["b"] or "").split()).strip(" .,'’")
        if nome and not in_ordine._NON_CARTELLE.match(nome):
            lungo = bool(m["b"] and (x := in_ordine._CONTINUA.match(senza, m.end())) and x[1].lower() not in in_ordine._DOPO_IL_NOME)   # «in Anno nuovo»: il nome e' piu' lungo, e non si sa quanto
            nomi.append((m.start(), m.end(), "" if lungo else nome))
            da, a = m.span("a" if m["a"] else "b")
            coperto = coperto[:da] + "¤" * (a - da) + coperto[a:]   # «in Nonno, foto o lettere che siano»: «Nonno» non fa parte dell'elenco
    return [(m, "anche" if m["anche"] else "sempre") for m in _SEGNI.finditer(coperto)] + [(m, "prima") for m in _SUBITO_PRIMA.finditer(coperto)], piatto, nomi


def _senza(t: str, segni: list, da: int, a: int) -> str:
    """Quel pezzo di testo senza i segni: «a prescindere dal cliente» non dice che cosa va in quella cartella."""
    fuori, qui = [], da
    for m, _come in sorted((x for x in segni if x[1] != "prima"), key=lambda x: x[0].start()):
        if m.start() >= qui and m.end() <= a:
            fuori += [t[qui:m.start()], " " * (m.end() - m.start())]
            qui = m.end()
    return "".join([*fuori, t[qui:a]])


_DI_OGNI_TIPO = _con_spazi(r"\b(?:tipo|genere|formato|natura|specie|type|kind|art|typ|tipus|cosa)\b|\b(?:o|od|oppure) \w{3,16}(?: che siano| non| fa| e')?|\bwhat(?:ever)? (?:it|they)\b")


def _parla_di_un_altra(segno: str, nome: str, regole: list[dict], piatto: str) -> bool:
    """«Anche se sono da neonato», e una regola per il neonato c'e'. «Anche se sono tante»: no."""
    parole = in_ordine._parole(segno)
    radici, tipi = {in_ordine._radice(p) for p in parole}, in_ordine._tipo(parole)
    for r in regole:
        if in_ordine.liscio(r["in"]) != in_ordine.liscio(nome) and (radici & {*r["parole"], *r["nome"], *map(in_ordine._radice, in_ordine._parole(r["in"]))} or tipi & r["tipo"]):
            return True
    return bool(radici) and any(in_ordine._radice(m["x"]) in radici for m in _PER_OGNI.finditer(piatto))


_VUOLE_CHE = re.compile(r"\b(?:voglio|vorrei|vorremmo|vogliamo|modo|bisogna|serve|spero|preferi\w+|controlla|basta|deve|importante|meglio)\s{1,3}\Z")


def _lo_divide_cosi(segno: str, piatto: str) -> bool:
    """«Le foto in Foto, di qualunque cliente siano», e gli altri li divide per cliente."""
    radici = {in_ordine._radice(p) for p in in_ordine._parole(segno)}
    return any(in_ordine._radice(m["x"]) in radici for m in _PER_OGNI.finditer(piatto))


# ---- i file

def _c_e(pezzi: list[str], intero: str, radice: str) -> bool:
    """Quella parola intera, anche al plurale: «vecchio» e «vecchia», non «vecchiaia»."""
    return any(p.startswith(radice) and (len(p) - len(radice) <= (3 if len(radice) >= 5 else 2 if len(radice) == 4 else 1) or in_ordine._radice(p).rstrip("h") == radice.rstrip("h")) for p in pezzi) or any(len(x) >= 3 and radice.startswith(x) for x in re.findall(r"(?<!\w)([^\W\d_]{3,6})\.(?=\s)", intero))


def nome_con(d: tuple, intero: str, pezzi: list[str]) -> bool:
    come, x, esatta = d
    if come == "dentro":
        if esatta or " " in x or not x.isalpha():
            return x in intero if esatta else re.search(rf"(?<!\w){re.escape(x)}(?!\w)", re.sub(r"[_-]", " ", intero)) is not None
        return _c_e(pezzi, intero, in_ordine._radice(x))
    if esatta:
        return intero.endswith(x) if come == "fine" else intero.startswith(x)
    pulito, x = (re.sub(r"[_\s()\[\]-]+", " ", t).strip() for t in (intero, x))
    return pulito == x or (pulito.endswith(" " + x) if come == "fine" else pulito.startswith(x + " "))


def _suo(voce: dict, nome: str, regole: list[dict]) -> int:
    """2 = e' di quella regola, 1 = potrebbe, 0 = no."""
    gambo, _p, est = nome.rpartition(".")
    intero = in_ordine.liscio(gambo or nome)
    pezzi = re.findall(r"[^\W\d_]+", intero)
    tipo_giusto = not voce["tipo"] or est.lower() in voce["tipo"]
    if "nel_nome" in voce:
        if not nome_con(voce["nel_nome"], intero, pezzi):
            return 0
        spiegate = {e for r in regole if set(voce["parole"]) & {*r["parole"], *r["nome"], *map(in_ordine._radice, in_ordine._parole(r["in"]))} for e in r["tipo"]}   # «gli schemi, cioe' i PDF»
        return 2 if tipo_giusto and (not voce["parole"] or any(_c_e(pezzi, intero, p) for p in voce["parole"]) or est.lower() in spiegate) else 1
    return 2 if tipo_giusto and all(_c_e(pezzi, intero, p) for p in voce["parole"]) else 0


def _di_quali(chiesto, file: list[str]) -> dict[str, dict[str, tuple[int, int]]]:
    """{file: {cartella: (quanto e' suo, quanto passa davanti)}}"""
    tutte = [e for e in eccezioni(chiesto) if e["in"] and e["voci"]]
    regole, fuori = in_ordine.regole(chiesto) if tutte else [], {}
    for f in file if tutte else ():
        for e in tutte:
            if suo := max(_suo(v, f, regole) for v in e["voci"]):
                fuori.setdefault(f, {})[e["in"]] = max(fuori.get(f, {}).get(e["in"], (0, 0)), (suo, e["quanto"]))
    return fuori


def davanti(chiesto, file: list[str]) -> dict[str, str]:
    """{file: cartella} per quelli di una regola che passa davanti alle altre, riconosciuti dal nome. Se due regole passano davanti tutte e due allo stesso modo non si sceglie."""
    fuori = {}
    for f, sue in _di_quali(chiesto, file).items():
        certe = {c: quanto for c, (suo, quanto) in sue.items() if suo == 2}
        prime = [c for c, q in certe.items() if q == max(certe.values())]
        if len(prime) == 1 and not any(suo == 1 and quanto >= certe[prime[0]] for suo, quanto in sue.values()):
            fuori[f] = prime[0]
    return fuori


def forse(chiesto, file: list[str]) -> set[str]:
    """Quelli che una regola che passa davanti potrebbe prendersi, e dal nome non si vede. O che ne prendono due."""
    certi = davanti(chiesto, file)
    return {f for f in _di_quali(chiesto, file) if f not in certi}


def oscura(chiesto) -> bool:
    return any(not e["chiara"] for e in eccezioni(chiesto))


def tolti(testo: str) -> tuple[str, list[tuple[int, str]]]:
    """(il testo senza «di qualunque anno siano», «comprese quelle del dentista», quello che si e' tolto e dove). Non dicono che cosa va in una cartella: «le foto in Foto» dopo «comprese quelle…» cercava la parola «comprese» nei nomi."""
    segni = _segni(testo)[0]
    return _senza(testo, segni, 0, len(testo)), [(m.start(), testo[m.start():m.end()]) for m, come in segni if come != "prima"]
