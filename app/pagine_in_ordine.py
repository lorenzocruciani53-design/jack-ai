"""«Ho scannerizzato il contratto un foglio alla volta, me ne fai uno solo con le pagine in ordine? Guarda che ci sia tutto» (1/1/2027).

Provando Jack con un'AI vera: ha unito i nove PDF nell'ordine dei nomi, e ha scritto «tutte e 9 le pagine nell'ordine esatto». Due fogli erano scambiati, uno c'era due volte, uno era bianco, uno era di un'altra carta, e una pagina
mancava. Il numero stampato su ogni foglio lo diceva, ma non li aveva aperti.
sistema(): prima di unire tre o piu' PDF (o foto) l'app li legge da se', per la strada di «leggi», e guarda il numero stampato in cima o in fondo («Pagina 2 di 7», «- 2 -», «2/7»). Quando i numeri sono certi li mette in ordine e
toglie i doppi e i bianchi; quando c'e' un foglio che forse non c'entra, o due carte diverse, si ferma una volta e fa decidere all'AI, con davanti come comincia. Quello che manca lo dice sempre.
Dove sbagliava lei (1/1/2027): i moduli di tre ragazzi, uguali tranne il nome, presi per doppioni; «nell'ordine 3, 1, 2» rimesso in 1, 2, 3; la firma fatta di linee buttata come foglio bianco; i voti dei temi presi per pagine.
manca() e dillo(): la pagina che manca l'utente la deve sapere.
I file dell'utente non si toccano. Nel dubbio resta tutto com'era. Solo regole, niente AI. Sta sul server: vale con ogni programma del computer."""
from __future__ import annotations

import base64
import io
import json
import re
import time

from . import estranei, fatto_lingue
from .quale_riga import liscio

_I = re.IGNORECASE
POCHI, TANTI, INSIEME, TEMPO, SENZA_FIGURE = 3, 40, 12, 60.0, 4 * 1024   # sotto i 4 KB, in un PDF senza parole non c'e' nemmeno la foto di un foglio: una firma fatta di linee si'
VUOTO = 500   # byte: un PDF con una pagina sola e niente dentro ne pesa 430, con una linea sola passa i 520. Piu' su, dal peso, una firma e un foglio bianco non si distinguono
_TIPI = (".pdf", ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff", ".bmp")

_TESTATA = re.compile(r"(?m)^\[Pagina \d+(?:, letta dall'immagine)?\][ \t]*\n?")
_RESTO = re.compile(r"\n?\[Lette le prime \d+ pagine su (\d+)\]\s*\Z")
_DI = r"(?:/|\||\b(?:di|of|von|de|sur|da|su|out of)\b)"
_PAROLA = r"(?:pagin[ae]|pages?|seiten?|página|pagina|págs?|pagg?|blatt|sheet|folio|foglio|feuillet|hoja|folha)"
_COL_TOTALE = re.compile(rf"(?<![\w/]){_PAROLA}\b\.?\s{{0,3}}(?:n\.?|nr\.?|no\.?|n°|#)?\s{{0,3}}(\d{{1,3}})\s{{0,3}}{_DI}\s{{0,3}}(\d{{1,3}})(?![\d/])", _I)
_SENZA_TOTALE = re.compile(rf"(?<![\w/]){_PAROLA}\b\.?\s{{0,3}}(?:n\.?|nr\.?|no\.?|n°|#)?\s{{0,3}}(\d{{1,3}})(?=\W{{0,4}}\Z)|\A\W{{0,4}}{_PAROLA}\b\.?\s{{0,3}}(\d{{1,3}})(?=\s{{0,3}}(?:[-–—|•·]|\Z))", _I)
_SOLO_COL_TOTALE = re.compile(rf"\A[\W_]{{0,4}}(?:[sp]\.\s?)?(\d{{1,3}})\s{{0,3}}{_DI}\s{{0,3}}(\d{{1,3}})[\W_]{{0,4}}\Z", _I)
_SOLO = re.compile(r"\A[\W_]{0,4}(?:[sp]\.\s?)?(\d{1,3})[\W_]{0,4}\Z")
_RIMANDA = re.compile(r"\b(?:vedi|vedere|cfr|a|alla|see|on|to|siehe|auf|voir|à|ver|véase|en|na|em)\s{1,3}\Z", _I)   # «vedi pagina 3»
_ESTREMI = 4   # righe in cima e in fondo dove un numero di pagina sta di solito

# «Guarda che ci sia tutto», «in ordine», «li ho scannerizzati»: l'ordine e quello che manca gli importano
_GUARDA = re.compile(r"\b(?:ordin\w{1,5}|sequenza|di fila|manch\w{1,3}|manca(?:no|sse|ssero)?|complet\w{1,5}|doppi\w?|bianc\w{1,3}|tutt[ei] (?:le pagine|i fogli)|sia tutto|siano tutt[ei]|scan\w{0,14}|digitali\w+|passat[ie] (?:allo|nello) scanner"
                     r"|order\w{0,3}|sequence|missing|complete|all (?:the )?(?:pages|sheets)|reihenfolge|alle seiten|fehl\w{1,4}|vollst\w+|eingescann\w*|ordre|manqu\w{1,4}|toutes les pages|numeris\w+|orden|falt\w{1,4}|todas las paginas|escane\w+|ordem|todas as paginas)\b")
_UNO_SOLO = re.compile(r"\b(?:un[oa]? (?:solo|sola|unic[oa])|(?:unico|solo) (?:pdf|file|documento)|un pdf|insieme|single|one (?:pdf|file|document)|together|merge\w?|unisci\w{0,3}|unir\w{1,4}|einzig\w{0,2}|ein(?:e|em|er)? (?:pdf|datei|dokument)|zusammen\w{0,8}|un seul|ensemble|fusionn\w+|junt\w{1,3}|um so)\b")
_QUALI = r"(?:(?:l[ae]|i|gli|the|die|der|les|la|las|os|as) )?"
_ALCUNE = re.compile(rf"\b(?:sol[oaei]|soltanto|tranne|eccetto|senza|salta\w*|only|just|except|without|nur|ohne|ausser|seulement|sauf|sans|excepto|menos|exceto|sem) {_QUALI}(?:(?:pagin\w|fogli\w?|pages?|sheets?|seiten?|blatt|hojas?|folhas?) )?(?:\d|prim\w|ultim\w|first|last|ersten|letzten|premier\w*|dernier\w*)"
                     r"|\b(?:prim[ei]|ultim[ei]|first|last|ersten|letzten|premieres?|dernieres?|primer[oa]s|ultim[oa]s) (?:\w{1,10} ){0,2}(?:pagin|fogli|pages?\b|seiten?\b)|\b(?:pagin\w|pages?|seiten?|fogli) (?:dalla|da|from|von|de|du) \d")
_ORDINE_SUO = re.compile(r"\b(?:in |nell')?(?:quest'ordine|(?:in|con) questo ordine|seguente ordine|ordine seguente|ordine che (?:ti|dico|ho)|following order|folgende[rn]? reihenfolge|ordre suivant|siguiente orden|seguinte ordem|ordine in cui|this order|order i |dieser reihenfolge|cet ordre|este orden|esta ordem)\b|\bal contrario\b|\bordine inverso\b|\bper (?:data|nome)\b|\bordine (?:alfabetico|cronologico|di data|di nome|dei nomi)\b"
                         r"|\b(?:non (?:cambiare|toccare|modificare)|lascia|mantieni) l'ordine\b(?! (?:dei numeri|delle pagine|di pagina|giusto))|\b(?:keep|don't change) the order\b")
_PRIMA_E_POI = re.compile(r"\bprima\b[^.!?\n]{2,80}\b(?:poi|dopo|quindi|infine)\b|\bfirst\b[^.!?\n]{2,80}\bthen\b|\berst\b[^.!?\n]{2,80}\bdann\b|\bd'abord\b[^.!?\n]{2,80}\b(?:puis|ensuite)\b|\bprimero\b[^.!?\n]{2,80}\bluego\b|\bprimeiro\b[^.!?\n]{2,80}\bdepois\b")
_A_RITROSO = re.compile(r"\b(?:partendo|parti|partire|iniziando|inizia|iniziare|cominciando|comincia|cominciare) (?:dall'ultim[aoie]|dal fondo|dalla fine|con l'ultim[ao])\b|\bdall'ultim[ao] (?:\w{1,10} ){0,2}all[ae]? prim[ao]\b|\ba ritroso\b|(?<!quelli )(?<!quelle )\bal rovescio\b|\ball'indietro\b|\bordine decrescente\b|\bdescending order\b"
                        r"|\bstart(?:ing)? (?:from|with|at) the (?:last|end|back)\b|\b(?:in reverse|reversed?(?: page)? order|backwards)\b|\bfrom (?:the )?last (?:\w{1,10} )?to (?:the )?first\b|\bvon hinten\b|\bruckwarts\b|\bumgekehrt\w{0,2}\b|\ba l'envers\b|\bordre inverse\b"
                        r"|\ben commencant par la (?:derniere|fin)\b|\bal reves\b|\borden inverso\b|\bempezando por (?:la ultima|el final)\b|\bao contrario\b|\bordem inversa\b|\bcomecando pel[ao] (?:ultim[ao]|fim)\b")
_UN_FOGLIO = r"(?:(?:la|il|lo|the|die|das|der|dem|le|el|a|o) )?(?:(?:pagina|pag|foglio|page|sheet|seite|blatt|feuille|hoja|folha|scansione|scan) )?(?:numero )?(\d{1,3})\b"
_DOPO_L_ALTRO = tuple((re.compile(x), verso) for x, verso in (   # verso: 1 = vale se il primo numero e' piu' alto del secondo, -1 se e' piu' basso, 0 = solo se l'AI li ha gia' scambiati
    (rf"\b(?:prima|first|erst|zuerst|d'abord|primero|primeiro) {_UN_FOGLIO}[^.!?\n\d]{{1,40}}\b(?:poi|dopo|quindi|then|dann|puis|ensuite|luego|depois)\b {_UN_FOGLIO}", 1),
    (rf"\b(?:ordine|order|ordre|orden|ordem|reihenfolge)\W{{1,3}}(\d{{1,3}})\b\W{{1,3}}(?:e )?{_UN_FOGLIO}", 1),
    (rf"\b(\d{{1,3}}) (?:va |vada )?(?:prima (?:della|dello|del|di)|before|vor|avant|antes de) {_UN_FOGLIO}", 1),
    (rf"\b(\d{{1,3}}) (?:va |vada )?(?:dopo|after|nach|apres|despues de|depois de) {_UN_FOGLIO}", -1),
    (rf"\b(?:scambia(?:mi|re)?|inverti(?:mi|re)?|swap|switch) {_UN_FOGLIO} (?:e|con|and|with) {_UN_FOGLIO}", 0)))
_TRA_I_NUMERI = frozenset("e ed poi dopo quindi infine prima la il lo l' pagina pag foglio scan scansione numero and then first next finally last the page sheet number und dann zuerst erst seite blatt nummer et puis ensuite d'abord enfin feuille "
                          "y luego despues primero hoja depois primeiro folha , ; : - > – —".split())
_NON_E_UN_ORDINE = re.compile(r"\b(?:manc\w{1,5}|tranne|eccetto|senza|togli\w{0,4}|dopp\w{1,3}|salta\w{0,3}|missing|without|except|remove|skip|fehl\w{1,4}|ohne|sans|faltan?|sin|sem)\b(?:(?!ordin|order)[^.!?\n]){0,25}\Z")
_COM_E_ADESSO = re.compile(r"\b(?:scan\w{0,10}(?:at[oaie]|ned)|digitalizzat[oaie]|passat[oaie]|fatt[oaie]|uscit[oaie]|venut[oaie]|fotografat[oaie]|mess[oaie]|mescolat[oaie]|mischiat[oaie]|sbagliat[oaie]|sono|erano|came out|are|were|mixed|gescannt|sind|scannee?s?|sont|escanead[oa]s?|estan)\b")
_COMANDA = re.compile(r"[.,;!?\n]|\b(?:unisci\w{0,3}|unir\w{1,4}|mett\w{1,5}|fammi|fai|fare|crea\w{0,3}|voglio|vorrei|vanno|stamp\w{1,5}|merge|put|make|combine|join|want)\b")
_A_LIBRETTO = re.compile(r"\ba (?:libretto|opuscolo|quaderno)\b|\b(?:as|for|into) a booklet\b|\bbooklet (?:order|print\w{0,3})\b|\bals broschure\b|\ben (?:livret|folleto)\b")
_DAVANTI = re.compile(r"\b(?:davanti|(?:inizia|comincia|parti|inizi|cominci) (?:con|dal|dalla|dall')|(?:start|begin|starting|beginning) with|in cima|in testa|all'inizio|per prim[ao]|come prim[ao]|prima (?:la|il|lo|le|i|gli|l')|(?:at|to) the (?:front|beginning|start|top)|up front|first|nach vorne|ganz vorne|am anfang|zuerst|au debut|en premier|al principio|al inicio|primero|no inicio|primeiro)\b")
_IN_FONDO = re.compile(r"\b(?:in fondo|alla fine|in coda|per ultim[ao]|come ultim[ao]|(?:at|to) the (?:end|back|bottom)|last|ans ende|am ende|ganz hinten|zuletzt|a la fin|en dernier|al final|no fim|no final|por ultim[ao])\b")
_NON_E_UNA_COSA = frozenset("metti mettimi mettila mettilo mettere mettici resto altri altre tutto tutti tutte fogli foglio pagine pagina davanti cima testa inizio fondo fine coda dopo ultima ultimo prima primo quello quella quelli quelle documento documenti unisci uniscimi unire fammi solo "
                            "della delle dello degli dalla dalle nella nelle nello sulla sulle alla alle allo agli come dove quando perche deve devono poi "
                            "sola scansioni scansione vorrei voglio pero invece anche insieme sono sheet sheets page pages first last front then rest merge them with that this into place beginning start back bottom".split())
_CHIEDE_LE_PAGINE = re.compile(r"\b(?:pagin\w{1,3}|pages?|seiten?|hojas?|folhas?|numerat[ei]|numerazione|sequenza|di fila|(?:in |nell'|l'|all'|giusto )ordine(?! (?:del giorno|d'acquisto|di acquisto))|(?:ri)?ordina(?:l[ie]|mel[ie]|re|te)?|in order|sort(?:ed)?|reihenfolge|ordre|orden|ordem)\b")
_BIANCA = re.compile(r"\b(?:pagin\w|fogli\w?|facciat\w|quell\w|l[ae]|il|i|una?|the|page|pages|seiten?|blatt|blatter|feuilles?|hojas?|folhas?)(?: [a-z]{1,12}){0,2} (?:bianc(?:a|o|he|hi)|in bianco|vuot[aoei]|blank|blanches?|en blanco|blancas?|em branco)\b(?! e nero)|\bblank (?:pages?|sheets?|ones?)\b|\bleeren? (?:seiten?|blatt|blatter)\b")
_TOGLIERLE = re.compile(r"\b(?P<non>(?:non|senza|don't|not|without|nicht|ne|no) (?:mi |ci |le |li |la |lo )?)?(?:(?P<togli>togli\w{0,5}|tolt[aoei]|elimin\w{1,6}|lev(?:a|ali|ale|are)|scart\w{1,5}|butt\w{1,5}|salta\w{0,3}|esclud\w{1,5}|cancell\w{1,5}|ignor\w{1,5}|senza|fuori|via|dopp\w{1,3}|remov\w{1,3}|delet\w{1,3}|skip\w{0,4}|drop|without|no|exclude|discard|out|duplicat\w{1,3}|ohne|entfern\w{0,2}|weg"
                        r"|sans|enlev\w{1,3}|supprim\w{1,3}|sin|quita\w{0,3}|sem|tira\w{0,2}|remova)|(?P<tieni>ci sian?o|siano|sia|lasci\w{1,5}|tien\w{1,4}|tenere|tenga|teng\w|mant\w{3,6}|conserv\w{1,4}|mett\w{1,5}|aggiung\w{1,4}|inseri\w{1,4}|serv\w{1,4}|vogli\w{1,3}|vorrei|rest\w{1,4}|riman\w{1,4}|con|keep|leave|need|want|insert|add|put|with|behalt\w{0,2}|lass\w{0,2}|brauch\w{0,2}|mit"
                        r"|gard\w{1,3}|laiss\w{1,3}|avec|dej\w{1,3}|necesit\w{1,3}|deix\w{1,3}|precis\w|com))\b")

_LASCIALA = re.compile(rf"(?:{_BIANCA.pattern})[^.!?\n]{{0,40}}[,;:] ?(?:e |ma |che |pero' )?(?:lascial[aeoi]|tienil[aeoi]|mi serv\w{{1,3}})\b")   # «il retro e' una pagina bianca, lasciala»


def _corto(x) -> str:
    return re.split(r"[\\/]+", str(x or "").strip().rstrip("\\/"))[-1]


def _fila(x) -> list[str]:
    if isinstance(x, str) and re.match(r"\s*\[", x):
        try:
            x = json.loads(x)
        except (ValueError, RecursionError):
            pass
    return [str(v) for v in x if str(v).strip()] if isinstance(x, (list, tuple)) else [v.strip() for v in re.split(r"[;\n]", str(x or "")) if v.strip()]


# ------------------------------------------------------------------ il numero stampato su un foglio

def numero(testo) -> tuple[int, int, str, bool] | None:
    """(pagina, di quante o 0, le altre parole di quella riga, e' solo un numero nudo?). None = su quel foglio il numero non c'e', o non si capisce."""
    righe = [" ".join(r.split()) for r in str(testo or "").splitlines() if r.strip()]
    bordi = [*righe[:-_ESTREMI - 1:-1], *righe[:_ESTREMI]]   # prima in fondo, dove sta quasi sempre
    for riga in bordi:
        if len(riga) <= 200 and (m := _COL_TOTALE.search(riga) or _SOLO_COL_TOTALE.match(riga)) and 1 <= int(m[1]) <= int(m[2]) and not _RIMANDA.search(riga[:m.start()]):
            return int(m[1]), int(m[2]), _titolo(riga[:m.start()] + " " + riga[m.end():]), m.re is _SOLO_COL_TOTALE and bool(re.search(r"[/|]", m[0]))   # «3/12» da solo puo' essere una data
    detti = {(int(m[1]), int(m[2])) for m in _COL_TOTALE.finditer("\n".join(righe)[:60_000]) if 1 <= int(m[1]) <= int(m[2])}
    if len(detti) == 1:   # certi PDF danno le righe in un altro ordine
        return *next(iter(detti)), "", False
    for riga in bordi:
        if len(riga) <= 160 and (m := _SENZA_TOTALE.search(riga)) and not _RIMANDA.search(riga[:m.start()]) and int(m[1] or m[2]):
            return int(m[1] or m[2]), 0, _titolo(riga[:m.start()] + " " + riga[m.end():]), False
    for riga in (*righe[:-3:-1], *righe[:1]):
        if (m := _SOLO.match(riga)) and int(m[1]):
            return int(m[1]), 0, "", True
    return None


def _titolo(t: str) -> str:
    """«Contratto di affitto - pagina 2 di 7»: quello che resta e' il nome della carta, uguale su tutti i suoi fogli."""
    return " ".join(re.sub(r"[^a-z ]", " ", liscio(t)).split())[:80]


def _pagine(testo) -> list[str]:
    t = _RESTO.sub("", str(testo or ""))
    pezzi = _TESTATA.split(t)
    return pezzi[1:] if len(pezzi) > 1 and not pezzi[0].strip() else [_TESTATA.sub("", t)]


def _foglio(nome: str, dove: str, testo: str, da_foto: bool) -> dict:
    """Un file letto: da che pagina a che pagina va, secondo i numeri che ci sono stampati."""
    pagine = _pagine(testo)
    m = _RESTO.search(str(testo or ""))
    f = {"nome": nome, "dove": dove, "testo": " ".join(_TESTATA.sub("", str(testo or "")).split()), "da_foto": da_foto, "muto": False, "bianco": False, "n": 0, "fine": 0, "di": 0, "titolo": "", "nudo": False, "testa": _titolo(next((r for r in _TESTATA.sub("", str(testo or "")).splitlines() if r.strip()), ""))}
    numeri = [(i, *x) for i, p in enumerate(pagine) if (x := numero(p))]
    inizi = {n - i for i, n, _d, _t, _s in numeri}
    if len(inizi) == 1 and (inizio := next(iter(inizi))) >= 1 and len({d for _i, _n, d, _t, _s in numeri if d}) <= 1 and (len(pagine) == 1 or len(numeri) * 2 >= len(pagine)):
        di = max(d for _i, _n, d, _t, _s in numeri)
        f.update(n=inizio, fine=inizio + max(len(pagine), int(m[1]) if m else 0) - 1, di=di, titolo=next((t for _i, _n, _d, t, _s in numeri if t), ""), nudo=all(s for *_x, s in numeri))
        f["fine"] = max(inizio, min(f["fine"], di)) if di else f["fine"]
    return f


def _tutto_suo(f: dict) -> bool:
    """«Pagina 1 di 1», o un PDF con dentro tutte le sue pagine: e' una carta intera, non un foglio di un'altra."""
    return bool(f["n"] == 1 and f["di"] and f["fine"] >= f["di"])


# ------------------------------------------------------------------ quali fogli vanno insieme

_PEZZI = re.compile(r"[^\W_]+|[☐☑☒✓✔✕✖✗✘■□●○]")   # anche le crocette: «si'» e «no» dello stesso modulo cambiano solo per quelle
_SIMILI = frozenset(x for c in "0o 1i 1l 5s 8b ce co il it lt ij nu bh ft".split() for x in (c, c[::-1]))   # le lettere che chi legge una foto scambia


def _letta_male(p: str, q: str) -> bool:
    """La stessa parola con una lettera vista male: «can0ne», «cannone». «Mario» e «Maria», «con» e «senza», «mese» e «mesi» sono parole diverse: se c'e' una maiuscola, se cambia la prima o l'ultima lettera, o se e' corta, non si indovina."""
    a, b = sorted((liscio(p), liscio(q)), key=len)
    if len(a) < 5 or a.isdigit() or b.isdigit():
        return False
    i, minuscole = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), len(a)), p.islower() and q.islower()
    if len(a) == len(b) and a[i + 1:] == b[i + 1:] and a[i] + b[i] in _SIMILI:
        return (a[:i] + a[i + 1:]).isalpha() if a[i].isdigit() or b[i].isdigit() else minuscole and 0 < i < len(a) - 1
    return minuscole and (len(b) == len(a) + 1 and 0 < i < len(a) and b[i] == b[i - 1] and b[:i] + b[i + 1:] == a or a.replace("rn", "m") == b.replace("rn", "m"))


def _uguali(a: dict, b: dict) -> bool:
    """Lo stesso foglio due volte. Con le parole vere, uguali e basta: «10 euro» e «12 euro» sono due versioni. Lette da una foto qualche lettera cambia, una parola intera no: tre moduli d'iscrizione uguali tranne il nome sono di tre ragazzi."""
    x, y = liscio(a["testo"]), liscio(b["testo"])
    if x == y:
        return bool(x)
    if not (a["da_foto"] or b["da_foto"]) or not 40 <= min(len(x), len(y)) <= max(len(x), len(y)) <= 60_000:
        return False
    p, q = _PEZZI.findall(a["testo"]), _PEZZI.findall(b["testo"])
    i = j = male = 0
    while i < len(p) and j < len(q):   # parola per parola, e alla prima che cambia davvero si smette
        if liscio(p[i]) != liscio(q[j]):
            di_la, di_qua = "".join(q[j:j + 2]), "".join(p[i:i + 2])
            if di_la.isalpha() and liscio(di_la) == liscio(p[i]) or di_qua.isalpha() and liscio(di_qua) == liscio(q[j]):   # «delmese» e «del mese»
                i, j = (i + 1, j + 2) if liscio(di_la) == liscio(p[i]) else (i + 2, j + 1)
                continue
            if not _letta_male(p[i], q[j]):
                return False
            male += 1
        i, j = i + 1, j + 1
    return i == len(p) and j == len(q) and male <= 1 + len(p) // 10


def _senza_doppie(fogli: list[dict]) -> tuple[list[dict], list[tuple[dict, dict]], list[tuple[dict, dict]]]:
    """(i fogli una volta sola, [(la doppia, uguale a quale)], [due fogli con lo stesso numero che non dicono la stessa cosa])."""
    tenuti, doppie, litigano = [], [], []
    for f in fogli:
        pari = [t for t in tenuti if t["n"] <= f["fine"] and f["n"] <= t["fine"]]
        if uguale := next((t for t in pari if (t["n"], t["fine"]) == (f["n"], f["fine"]) and _uguali(t, f)), None):
            doppie.append((f, uguale))
            continue
        litigano += [(t, f) for t in pari]
        tenuti.append(f)
    return tenuti, doppie, litigano


def _carte(numerati: list[dict]) -> list[list[dict]]:
    """I fogli divisi per carta: dal totale («di 3», «di 7»), dal nome che accompagna il numero, o dalla prima riga quando due fogli diversi hanno lo stesso numero."""
    totali = list(dict.fromkeys(f["di"] for f in numerati if f["di"]))
    gruppi, fuori = {}, []
    for f in numerati:
        gruppi.setdefault(f["di"] or (totali[0] if len(totali) == 1 else 0), []).append(f)
    for g in gruppi.values():
        litigano = bool(_senza_doppie(g)[2])
        for quale in ("titolo", "testa") if litigano else ("titolo",):
            pezzi = {}
            for f in g:
                pezzi.setdefault(f[quale], []).append(f)
            # letto da una foto lo stesso nome puo' venire con una lettera diversa: da solo non basta a dividere
            if len(pezzi) > 1 and all(len(k) >= 4 and len(v) > 1 for k, v in pezzi.items()) and (not litigano or not any(_senza_doppie(v)[2] for v in pezzi.values())):
                fuori += pezzi.values()
                break
        else:
            fuori.append(g)
    return fuori


def capisci(fogli: list[dict], chiede: bool = True) -> dict:
    """Che cosa dicono i numeri: le carte coi loro fogli in ordine, quello che manca, i doppi, i bianchi, e quelli senza numero. chiede: l'utente ha parlato di pagine o di ordine."""
    numerati = [f for f in fogli if f["n"] and not _tutto_suo(f) and not f["bianco"]]
    if any(not f["nudo"] for f in numerati):   # «12» da solo in fondo a uno scontrino non e' una pagina, se gli altri fogli dicono «Pagina 3 di 7»
        numerati = [f for f in numerati if not f["nudo"]]
    carte, doppie, litigano = [], [], []
    for g in _carte(numerati):
        tenuti, d, no = _senza_doppie(g)
        nudi, n, di = all(f["nudo"] for f in tenuti), [f["n"] for f in tenuti], max(f["di"] for f in tenuti)
        if nudi and (len(tenuti) < POCHI or no or max(n) - min(n) >= 2 * len(n) or di > 2 * len(n)):   # numeri buttati li': un totale, un interno, una data
            continue
        ci_sono = {x for f in tenuti for x in range(f["n"], f["fine"] + 1)}
        if nudi and not chiede and max(ci_sono) != len(ci_sono):   # 8, 6 e 7 in fondo a tre temi sono i voti: un numero da solo e' una pagina se la serie e' 1, 2, 3…
            continue
        mancano = [x for x in (range(1, di + 1) if di else range(min(ci_sono), max(ci_sono))) if x not in ci_sono]
        carte.append({"fogli": sorted(tenuti, key=lambda f: f["n"]), "di": di, "mancano": mancano})
        doppie, litigano = doppie + d, litigano + no
    sole = [c for c in carte if len(c["fogli"]) == 1]
    carte = [c for c in carte if len(c["fogli"]) > 1]
    dentro = {id(f) for c in carte for f in c["fogli"]} | {id(f) for f, _u in doppie}
    return {"carte": carte, "doppie": [(f, u) for f, u in doppie if any(u is x for c in carte for x in c["fogli"])], "litigano": litigano if carte else [], "bianchi": [f for f in fogli if f["bianco"]],
            "muti": [f for f in fogli if f["muto"] and not f["bianco"]], "altri": [f for f in fogli if id(f) not in dentro and not f["muto"] and not f["bianco"]], "sole": sole}


# ------------------------------------------------------------------ la lettura, dal computer

_MUTO = re.compile(r"di parole scritte non ce ne trovo|non riesco a leggerlo")


async def _letti(stato: dict, a: dict, chiedi, parole) -> tuple[list[dict], bool]:
    """(i fogli nell'ordine in cui li ha detti l'AI, li ha visti tutti?)."""
    visti, entro = stato.setdefault("pagine_viste", {}), time.monotonic() + TEMPO
    base = {k: a[k] for k in ("cartella", "parole_sue") if a.get(k)}
    nomi = _fila(a.get("file"))
    if not nomi or any(c in n for n in nomi for c in "*?"):   # un gruppo: quali sono lo dice il computer
        r = await chiedi({**base, "azione": "leggi", **({"file": nomi} if nomi else {})})
        if r.get("ok") is False or not r.get("documenti"):
            nomi = [n for n in re.findall(r"«([^«»\n]{1,200}\.\w{2,5})»", str(r.get("errore") or "")) if n.lower().endswith(_TIPI)]
            if not nomi or "e altri" in str(r.get("errore")):
                return [], False
        elif any("Ci sono anche" in str(x) for x in r.get("non_letti") or []):   # foto che non ha guardato: l'elenco non e' intero
            return [], False
        else:
            await _tieni(r, visti, parole)
            fuori = [n for x in r.get("non_letti") or [] for n in re.findall(r"([^«»\\/\n]{1,160}\.(?:pdf|jpe?g|png))\b", str(x)[:400], _I)[:1]]
            nomi = sorted({_corto(d.get("dove") or d.get("nome")) for d in r["documenti"]} | set(fuori), key=str.lower)
    if not POCHI <= len(nomi) <= TANTI or not all(_corto(n).lower().endswith(_TIPI) for n in nomi):
        return [], False
    da_leggere = [n for n in nomi if _quale(n, visti) is None]
    while da_leggere and time.monotonic() < entro:
        ora = da_leggere[:INSIEME]
        r = await chiedi({**base, "azione": "leggi", "file": ora})
        if r.get("dati"):
            r = {"ok": True, "documenti": [r]}
        await _tieni(r, visti, parole)
        for n in ora:   # «e' una scansione, e di parole scritte non ce ne trovo», o qui non c'e' niente che le legga
            if _quale(n, visti) is None and any(_corto(n).lower() in str(m).lower() and _MUTO.search(str(m)) for m in (*(r.get("non_letti") or ()), r.get("errore") or "")):
                visti[n] = {**_foglio(_corto(n), n, "", False), "muto": True}
        restano = [n for n in da_leggere if _quale(n, visti) is None]
        if len(restano) == len(da_leggere):
            break
        da_leggere = restano
    fogli = [f for n in nomi if (f := _quale(n, visti))]
    if any(f["muto"] and not f["bianco"] and f["nome"].lower().endswith(".pdf") for f in fogli):
        await _bianchi(fogli, a, chiedi)
    return list({id(f): f for f in fogli}.values()), len(fogli) == len(nomi)


def _quale(nome: str, visti: dict) -> dict | None:
    if nome in visti:
        return visti[nome]
    chi = [f for f in visti.values() if f["nome"].lower() == _corto(nome).lower()]
    dove = re.split(r"[\\/]+", nome)[-2:-1]
    return chi[0] if len(chi) == 1 and (not dove or dove[0].lower() in chi[0]["dove"].lower()) else None


async def _tieni(r: dict, visti: dict, parole) -> None:
    for d in r.get("documenti") or []:
        if not isinstance(d, dict) or not d.get("dati"):
            continue
        dove, nome = str(d.get("dove") or d.get("nome") or ""), str(d.get("nome") or _corto(d.get("dove")))
        try:
            testo = (await parole(d))[0]
        except Exception:  # noqa: BLE001 - un PDF senza parole (qui non l'ha letto nessuno), rovinato, o protetto: resta muto
            testo = ""
        visti[dove] = _foglio(nome, dove, testo, bool(d.get("scritte")))
        if not visti[dove]["testo"]:
            piccolo = nome.lower().endswith(".pdf") and 0 < int(d.get("peso") or 0) <= SENZA_FIGURE
            bianco = piccolo and _niente_dentro(d["dati"])
            visti[dove].update(muto=True, bianco=bianco, leggero=piccolo and not bianco, guardato=True)


_SEGNO = re.compile(rb"(?<![^\s\])>])(?:[SsFfBb]\*?|sh|Do|BI|Tj|TJ|['\"])(?![^\s\[(</%])")   # i comandi di un PDF che lasciano un segno: linee, campiture, figure, parole


def _niente_dentro(dati) -> bool:
    """Il PDF e' arrivato: nelle sue pagine non c'e' nemmeno una linea, ne' una nota? Se non si apre (rovinato, con la password) non e' bianco: non si sa."""
    from pypdf import PdfReader
    try:
        pagine = PdfReader(io.BytesIO(base64.b64decode(str(dati)))).pages
        return 0 < len(pagine) <= TANTI and not any(p.get("/Annots") or (c := p.get_contents()) is not None and _SEGNO.search(c.get_data()) for p in pagine)
    except Exception:  # noqa: BLE001 - un PDF fatto male si rompe in mille modi
        return False


async def _bianchi(fogli: list[dict], a: dict, chiedi) -> None:
    """Un PDF senza parole dal computer non arriva: se ne sa il nome e quanto pesa. Bianco solo quando pesa come una pagina senza niente dentro; un po' di piu' puo' essere una firma fatta di linee, e resta."""
    muti = [f for f in fogli if f["muto"] and not f.get("guardato")]
    for cartella in list(dict.fromkeys(re.sub(r"[\\/][^\\/]*\Z", "", f["dove"]) if re.search(r"[\\/]", f["dove"]) else str(a.get("cartella") or "") for f in muti))[:3]:
        r = await chiedi({"azione": "elenca", "cartella": cartella}) if cartella else {}
        for m in re.finditer(r"(?m)^- (.{1,200}?) — ([\d,]+) (byte|KB),", str(r.get("testo") or "")):
            if (peso := float(m[2].replace(",", ".")) * (1024 if m[3] == "KB" else 1)) and peso <= SENZA_FIGURE:
                for f in muti:
                    if f["nome"].lower() == m[1].lower() and f["nome"].lower().endswith(".pdf"):
                        f["bianco" if peso <= VUOTO else "leggero"] = True


# ------------------------------------------------------------------ che cosa se ne fa

def _nominato(f: dict, chiesto: str) -> bool:
    """«Unisci il contratto e la carta d'identita'»: quel foglio l'ha detto lui."""
    parole = {p for p in re.findall(r"[a-z]{4,}", liscio(f["nome"].rsplit(".", 1)[0])) if p not in ("scan", "scansione", "pagina", "foglio", "image", "foto", "documento", "page")}
    return bool(parole) and all(re.search(rf"\b{re.escape(p[:-1])}", chiesto) for p in parole)


def _col_nome(f: dict, chiesto: str) -> bool:
    """Ha scritto proprio il nome di quel file."""
    return len(n := liscio(f["nome"].rsplit(".", 1)[0])) >= 2 and bool(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", chiesto))


def _coi_nomi(fogli: list[dict]) -> bool:
    """La fila e' quella dei nomi («foglio_2» prima o dopo «foglio_10»), o quella rovescia, dall'ultimo arrivato: l'AI non ha scelto niente."""
    nomi = [f["nome"].lower() for f in fogli]
    file = sorted(nomi), sorted(nomi, key=lambda n: [int(x) if x.isdecimal() else x for x in re.split(r"([0-9]+)", n)])
    return any(nomi in (x, x[::-1]) for x in file)


def _numeri_in_fila(chiesto: str, suoi: set[int]) -> list[int]:
    """Dove comincia «3, 1, 2», o «la 3, poi la 1, poi la 2»: numeri di questi fogli, uno dietro l'altro e non in salita."""
    dove, fila, inizio, in_mezzo = [], [], 0, 0
    for m in re.finditer(r"\d+|[a-z']+|[^\sa-z\d]|\Z", chiesto):
        if m[0].isdecimal() and len(m[0]) <= 3 and int(m[0]) in suoi:
            inizio = inizio if fila else m.start()
            fila.append(int(m[0]))
            in_mezzo = 0
        elif fila and m[0] in _TRA_I_NUMERI and in_mezzo < 5:
            in_mezzo += 1
        else:
            if len(fila) >= 3 and len(set(fila)) == len(fila) and fila != sorted(fila):
                dove.append(inizio)
            fila = []
    return dove


def _ordine_a_parole(chiesto: str, fogli: list[dict]) -> bool:
    """«Nell'ordine 3, 1, 2», «partendo dall'ultima pagina», «la 3 prima della 1». «Le ho scannerizzate partendo dall'ultima» invece dice com'e' adesso: se l'AI ha messo la fila dei nomi, c'e' da rimetterle a posto."""
    suoi = {x for f in fogli if f["n"] for x in range(f["n"], f["fine"] + 1)} | {int(x) for f in fogli for x in re.findall(r"(?<![0-9])[0-9]{1,3}(?![0-9])", f["nome"])} | set(range(1, len(fogli) + 1))
    dove = [m.start() for m in _A_RITROSO.finditer(chiesto)] + [i for i in _numeri_in_fila(chiesto, suoi) if not _NON_E_UN_ORDINE.search(chiesto[max(0, i - 60):i])]
    for frase, verso in _DOPO_L_ALTRO:
        dove += [m.start() for m in frase.finditer(chiesto) if {int(m[1]), int(m[2])} <= suoi and ((int(m[1]) - int(m[2])) * verso > 0 or not verso and not _coi_nomi(fogli))]
    prima = [_COMANDA.split(chiesto[max(0, i - 90):i])[-1] for i in dove]
    return bool(dove) and not (_coi_nomi(fogli) and all(_COM_E_ADESSO.search(x) for x in prima))


def _detta_lui(chiesto: str, fogli: list[dict]) -> bool:
    """L'ordine, o quali fogli, l'ha detto l'utente: allora comanda lui."""
    if _ALCUNE.search(chiesto) or _ORDINE_SUO.search(chiesto) or _PRIMA_E_POI.search(chiesto) and any(_nominato(f, chiesto) for f in fogli):
        return True
    return sum(_col_nome(f, chiesto) for f in fogli) >= 2 or _ordine_a_parole(chiesto, fogli) or bool(_A_LIBRETTO.search(chiesto)) and not _coi_nomi(fogli)


def _al_posto_detto(fila: list[dict], fogli: list[dict], chiesto: str) -> tuple[list[dict], list[dict]]:
    """«Metti la firma davanti e poi il resto»: (la fila col foglio che l'AI ha messo li' apposta, quel foglio). Gli altri vanno coi numeri. Apposta = l'AI non ha messo la fila dei nomi, o quel foglio parla della cosa che ha detto l'utente."""
    fermi = []
    for dove, quale in ((_DAVANTI, 0), (_IN_FONDO, -1)):
        f = fogli[quale]
        if not f["n"] or not any(f is x for x in fila) or fila[quale] is f or not (m := dove.search(chiesto)):
            continue
        frase = re.split(r"[.,;:!?\n]", chiesto[max(0, m.start() - 80):m.start()])[-1] + " " + re.split(r"[.,;:!?\n]", chiesto[m.start():m.end() + 80])[0]
        cose = {p[:-1] for p in re.findall(r"[a-z]{4,}", frase) if p not in _NON_E_UNA_COSA}
        ne_parla = [any(re.search(rf"\b{p}", liscio(x["nome"] + " " + x["testo"])) for p in cose) for x in (f, fila[quale])]
        if ne_parla == [True, False] or not _coi_nomi(fogli):
            resto = [x for x in fila if x is not f]
            fila = [*resto, f] if quale else [f, *resto]
            fermi.append(f)
    return fila, fermi


def _bianche(chiesto: str) -> bool | None:
    """«Lascia la pagina bianca dopo la 2»: True, si tengono. «Togli quelle bianche»: False. None = non ne ha parlato, o non ha detto che farne."""
    for frase in re.split(r"[.,;:!?\n]|\b(?:ma|pero'?|but|aber|mais|pero)\b", chiesto):
        for b in _BIANCA.finditer(frase):
            verbi = [(max(b.start() - v.end(), v.start() - b.end()), bool(v["togli"]) is not bool(v["non"]), v[0]) for v in _TOGLIERLE.finditer(frase, max(0, b.start() - 80), b.end() + 80) if v.end() <= b.start() or v.start() >= b.end()]
            if any(togli and x.split()[-1] in ("fuori", "via", "out", "weg") for _d, togli, x in verbi):
                return False
            if verbi:
                return not min(verbi)[1]
    return True if _LASCIALA.search(chiesto) else None


def _da_tenere(f: dict, chiesto: str) -> bool:
    """Un foglio bianco che l'utente vuole: l'ha detto, o l'ha chiamato per nome."""
    vuole = _bianche(chiesto)
    return bool(vuole) or vuole is None and (_nominato(f, chiesto) or _col_nome(f, chiesto))


def _a_giri(fogli: list[dict], c: dict, chiesto: str) -> list[list[dict]]:
    """Le pagine 1-2, 1-2, 1-2 in quest'ordine: i moduli di tre persone, uno dopo l'altro e interi. Va bene com'e', anche se la pagina 2 e' uguale per tutti. [] = non e' cosi'."""
    di_chi = {id(f): i for i, k in enumerate(c["carte"]) for f in k["fogli"]}
    di_chi.update({id(f): di_chi[id(u)] for f, u in c["doppie"] if id(u) in di_chi})
    giri = []
    for f in (f for f in fogli if id(f) in di_chi):
        if giri and f["n"] == giri[-1][-1]["fine"] + 1 and di_chi[id(f)] == di_chi[id(giri[-1][-1])]:
            giri[-1].append(f)
        elif f["n"] == 1:
            giri.append([f])
        else:
            return []
    gia_visti = {id(f) for f, _u in c["doppie"]}
    if any(all(id(f) in gia_visti for f in g) for g in giri):   # quella carta c'e' gia' tutta: e' stata passata due volte
        return []
    senza_totale = [g for g in giri if not any(f["di"] for f in g)]
    if len(giri) < 2 or any(g[-1]["fine"] < max(f["di"] for f in g) for g in giri) or len({g[-1]["fine"] for g in senza_totale}) > 1 and any(len(g) > 1 for g in senza_totale):
        return []
    if len(c["carte"]) > 1:   # due contratti diversi, e lui ne ha detto uno solo
        parole = [{p for f in k["fogli"] for p in re.findall(r"[a-z]{4,}", f["titolo"] + " " + f["testa"])} for k in c["carte"]]
        detti = [any(re.search(rf"\b{p[:-1]}", chiesto) for p in mie if not any(p in x for j, x in enumerate(parole) if j != i)) for i, mie in enumerate(parole)]
        if any(detti) and not all(detti):
            return []
    return giri


def _che_manca(c: dict) -> str:
    quali = c["mancano"]
    dette = ", ".join(map(str, quali[:12])) + ("…" if len(quali) > 12 else "")
    return "" if not quali else f"{'MANCA la pagina' if len(quali) == 1 else 'MANCANO le pagine'} {dette}{' di ' + str(c['di']) if c['di'] else ''}"


def _nomi(fogli) -> str:
    return ", ".join(f"«{f['nome']}»" for f in fogli)


def _inizio(f: dict) -> str:
    return f["testo"][:90].strip() + ("…" if len(f["testo"]) > 90 else "")


def _rifai(a: dict, fogli: list[dict]) -> str:
    return json.dumps({**{k: v for k, v in a.items() if k in ("azione", "in", "nomi")}, "file": [f["dove"] for f in fogli]}, ensure_ascii=False)


def _nuova_fila(fogli: list[dict], c: dict, tutti: dict) -> list[dict]:
    """I fogli di ogni carta nell'ordine dei numeri; gli altri restano al posto dove li ha messi l'AI."""
    via = {id(f) for f, _u in c["doppie"]} | {id(f) for f in c["bianchi"]}
    for k in c["carte"]:   # la pagina che manca l'ha letta prima, e questa volta l'ha lasciata fuori
        for f in tutti.values():
            if k["di"] and f["di"] == k["di"] and f["n"] in k["mancano"] and f["titolo"] in {x["titolo"] for x in k["fogli"]} and not any(f is x for x in fogli):
                k["fogli"] = sorted([*k["fogli"], f], key=lambda x: x["n"])
                k["mancano"] = [x for x in k["mancano"] if not f["n"] <= x <= f["fine"]]
    fila = [f for k in c["carte"] for f in k["fogli"]]
    suoi = {id(f) for f in fila}
    if len(c["carte"]) > 1:
        return fila + [f for f in fogli if id(f) not in suoi | via]
    resto, coda = [f for f in fogli if id(f) not in via], iter(fila)
    fuori = [next(coda) if id(f) in suoi else f for f in resto]
    return fuori + list(coda)


async def sistema(stato: dict, a: dict, chiesto, chiedi, parole) -> tuple[dict, str, str]:
    """(la chiamata coi fogli al loro posto, che cosa deve sapere l'AI, il rifiuto). Il rifiuto arriva una volta sola, e dice come rimandarla."""
    stato.pop("pagine_mancano", None)
    nomi, piano = _fila(a.get("file")), liscio(chiesto)[:6000]
    if nomi and not any(c in n for n in nomi for c in "*?") and not POCHI <= len(nomi) <= TANTI or a.get("come_prova"):
        return a, "", ""
    try:
        fogli, tutti_visti = await _letti(stato, a, chiedi, parole)
    except (ValueError, TypeError, KeyError, AttributeError):   # una risposta del computer fatta in un altro modo: si unisce com'e'
        return a, "", ""
    if not fogli:
        return a, "", ""
    guarda, lui = bool(_GUARDA.search(piano)), _detta_lui(piano, fogli)
    vuole = guarda or bool(_UNO_SOLO.search(piano))
    fogli = [{**f, "bianco": False, "voluto": True} if f["bianco"] and _da_tenere(f, piano) else f for f in fogli]
    c = capisci(fogli, bool(_CHIEDE_LE_PAGINE.search(piano)))
    if not tutti_visti or not c["carte"]:
        ciechi = [f for f in fogli if f["muto"] and not f["bianco"]]
        if lui or not guarda:
            return a, "", ""
        if not tutti_visti or len(ciechi) * 2 > len(fogli):
            return a, (" (Dall'app: su quei fogli non ho potuto leggere i numeri di pagina, e ho tenuto l'ordine che avevi messo, quello dei nomi. Dillo all'utente: l'ordine, e se ci sono tutti, lo deve guardare lui."
                       " Non scrivere che e' tutto in ordine.)"), ""
        return a, _senza_numeri(fogli, c), ""
    if lui:   # comanda lui: gli si dice solo che cosa manca
        if _ALCUNE.search(piano) or len(c["carte"]) != 1:
            return a, "", ""
        return a, _racconta(stato, c, fogli, fogli) if c["carte"][0]["mancano"] else "", ""
    gia, fermi = stato.setdefault("pagine_dette", []), []
    if giri := _a_giri(fogli, c, piano) if c["litigano"] or len(c["carte"]) > 1 else []:   # i moduli di tre persone, uno dopo l'altro: e' gia' l'ordine giusto
        c = {**c, "carte": [{"fogli": g, "di": max(f["di"] for f in g), "mancano": []} for g in giri], "doppie": [], "litigano": [], "giri": True}
    if c["litigano"] and gia:   # glielo ha gia' chiesto, e l'ordine l'ha deciso lei
        return a, _racconta(stato, c, fogli, fogli), ""
    if giri:
        fila = [f for f in fogli if not f["bianco"]]
    elif c["litigano"]:   # di chi sia ogni foglio dai numeri non si sa: una fila non si propone
        fila = fogli
    else:
        fila = _nuova_fila(fogli, c, stato.get("pagine_viste") or {})
        if len(c["carte"]) == 1:
            fila, fermi = _al_posto_detto(fila, fogli, piano)
    estranei_ = [f for f in c["altri"] if not _nominato(f, piano)]
    cambia = [id(f) for f in fila] != [id(f) for f in fogli]
    if (estranei_ or len(c["carte"]) > 1 and not giri or c["litigano"] or cambia and not vuole) and not gia:
        gia.append(True)
        return a, "", _domanda(a, c, fila, estranei_)
    return ({**a, "file": [f["dove"] for f in fila]} if cambia else a), _racconta(stato, c, fogli, fila, fermi), ""


def _senza_numeri(fogli: list[dict], c: dict) -> str:
    """Nessun numero stampato: l'app non sa l'ordine, ma l'AI puo' vedere come comincia ognuno."""
    scritti = [f for f in fogli if not f["muto"]]
    if all(_tutto_suo(f) for f in scritti):   # le bollette di tre mesi: carte intere, l'ordine dei nomi va bene
        return ""
    pari = [(x, y) for i, x in enumerate(scritti) for y in scritti[i + 1:] if _uguali(x, y)][:6]
    return (" (Dall'app: i fogli li ho letti, e il numero di pagina sopra non c'e': sono nell'ordine che hai messo tu. Cominciano cosi': " + "; ".join(f"«{f['nome']}»: {_inizio(f)}" for f in scritti[:20])
            + (". Dicono la stessa cosa: " + "; ".join(f"«{x['nome']}» e «{y['nome']}»" for x, y in pari) if pari else "") + (f". Senza niente scritto: {_nomi(c['bianchi'])}" if c["bianchi"] else "")
            + ". Se l'ordine non torna, annulla e uniscili in quello giusto; all'utente di' che i numeri di pagina non ci sono.)" + estranei.RICORDA)


def _dove_cambia(x: dict, y: dict) -> tuple[str, str]:
    """Come cominciano due fogli che si somigliano; se per un pezzo dicono la stessa cosa, da dove non la dicono piu'."""
    a, b = x["testo"].split(), y["testo"].split()
    i = next((i for i, (p, q) in enumerate(zip(a, b)) if liscio(p) != liscio(q)), 0)
    return (_inizio(x), _inizio(y)) if len(" ".join(a[:i + 2])) <= 80 else tuple("… " + " ".join(t[max(0, i - 4):i + 8])[:90] + " …" for t in (a, b))


def _domanda(a: dict, c: dict, fila: list[dict], altri: list[dict]) -> str:
    pezzi = ["Il numero di pagina che c'e' stampato, nell'ordine in cui li hai messi: " + ", ".join(f"{f['n']}{'-' + str(f['fine']) if f['fine'] > f['n'] else ''} «{f['nome']}»" for f in fila if f["n"])] if c["litigano"] else []
    for k in c["carte"] if not c["litigano"] else ():
        pezzi.append(f"{'Una carta' if len(c['carte']) > 1 else 'I fogli col numero di pagina'}{' di ' + str(k['di']) + ' pagine' if k['di'] else ''}{' («' + k['fogli'][0]['titolo'] + '»)' if k['fogli'][0]['titolo'] else ''}, in ordine: "
                     + ", ".join(f"{f['n']}{'-' + str(f['fine']) if f['fine'] > f['n'] else ''} «{f['nome']}»" for f in k["fogli"]) + (f". {_che_manca(k)}" if k["mancano"] else ""))
    pezzi += [f"«{f['nome']}» e' uguale a «{u['nome']}» (pagina {f['n']}): " + ("se non sono di persone diverse, ne basta una" if c["litigano"] else "ne basta una") for f, u in c["doppie"]]
    pezzi += [f"«{x['nome']}» e «{y['nome']}» hanno tutti e due il numero {y['n']}, ma non dicono la stessa cosa. Il primo: {uno} Il secondo: {altro}" for x, y in c["litigano"][:6] for uno, altro in [_dove_cambia(x, y)]]
    pezzi += [f"«{f['nome']}» e' un foglio bianco" for f in c["bianchi"]]
    pezzi += [f"«{f['nome']}» non ha un numero di pagina di quella carta, e comincia cosi': {_inizio(f)}" for f in altri[:12]]
    scelte = ""
    if altri:
        senza, uno = [f for f in fila if not any(f is x for x in altri)], len(altri) == 1
        scelte = (f"Se {'quello senza numero non c-entra' if uno else 'quelli senza numero non c-entrano'} con quello che vuole l'utente, chiama adesso pc_file_cambia con ".replace("c-entra", "c'entra") + _rifai(a, senza)
                  + f". Se invece {'serve' if uno else 'servono'}, rifai questa stessa chiamata: " + ("i fogli restano nell'ordine in cui li mandi." if c["litigano"] else "gli altri li metto in ordine io."))
    elif len(c["carte"]) > 1 and not c.get("giri"):
        scelte = f"Se le vuole tutte, rifai questa stessa chiamata: le metto una dopo l'altra, ognuna in ordine. Se ne vuole una sola, chiama pc_file_cambia coi suoi fogli: {_rifai(a, c['carte'][0]['fogli'])}."
    elif not c["litigano"]:
        scelte = f"Chiama adesso pc_file_cambia con {_rifai(a, fila)}. Se va bene com'era, rifai questa stessa chiamata."
    if c["litigano"]:
        scelte = ("Possono essere i fogli di due persone, due versioni, o lo stesso foglio passato due volte: guarda che cosa cambia. L'ordine qui lo decidi tu: se c'e' da cambiarlo, chiama pc_file_cambia coi fogli di ogni carta uno dopo l'altro, nell'ordine dei loro numeri, "
                  "e non lasciarne fuori nessuno senza dirlo all'utente. Se vanno gia' bene cosi', rifai questa stessa chiamata: passa com'e'. " + scelte).strip()
    return ("NON FATTO: ho letto il numero di pagina stampato su ogni foglio, e l'ordine dei nomi non basta.\n- " + "\n- ".join(pezzi) + f"\n{scelte} Gli originali non si toccano. Alla fine di' all'utente che cosa hai lasciato fuori"
            + (", e che cosa manca." if any(k["mancano"] for k in c["carte"]) else ".") + estranei.RICORDA)


def _racconta(stato: dict, c: dict, prima: list[dict], dopo: list[dict], fermi=()) -> str:
    """Che cosa ha fatto l'app coi fogli, e che cosa va detto all'utente. fermi: quelli rimasti dove li voleva lui."""
    dentro, pezzi = {id(f) for f in dopo}, []
    spostati = [id(f) for f in prima if id(f) in dentro] != [id(f) for f in dopo]
    righe = ["; ".join(f"{f['n']}{'-' + str(f['fine']) if f['fine'] > f['n'] else ''} = «{f['nome']}»" for f in k["fogli"]) for k in c["carte"]]
    if spostati:
        pezzi.append(f"i nomi non erano nell'ordine giusto: ho messo i fogli secondo il numero di pagina che c'e' stampato ({' / '.join(righe)})" + (f", e {_nomi(fermi)} l'ho lasciato dove lo vuole l'utente" if fermi else ""))
    pezzi += [f"«{f['nome']}» l'ho lasciato fuori: e' la pagina {f['n']} un'altra volta, uguale a «{u['nome']}»" for f, u in c["doppie"] if id(f) not in dentro]
    pezzi += [f"«{f['nome']}» l'ho lasciato fuori: e' un foglio bianco" for f in c["bianchi"] if id(f) not in dentro]
    pezzi += [f"«{x['nome']}» e «{y['nome']}» hanno tutti e due il numero {y['n']} e non sono uguali: ci sono tutti e due" for x, y in c["litigano"][:6]]
    pezzi += [f"«{f['nome']}» " + ("e' un foglio bianco, e l'utente lo vuole: l'ho lasciato dov'era" if f.get("voluto") else "non ha parole che si leggono " + ("e pesa pochissimo (una firma fatta di linee, o un foglio vuoto): l'ho lasciato dov'era, e se l'utente non vuole fogli bianchi aprilo e guardalo" if f.get("leggero") else "(una figura, o un foglio vuoto): l'ho lasciato dov'era"))
              for f in c["muti"] if id(f) in dentro]
    forse = [f for f in dopo if not f.get("voluto") and not any(f is x for k in c["carte"] for x in k["fogli"])]
    for k in c["carte"]:
        if k["mancano"]:
            pezzi.append(f"{_che_manca(k)}: fra quei file non c'e'" + (f", a meno che non sia {_nomi(forse[:3])}, che non ha il numero" if forse else "") + ". All'utente dillo chiaro: senza, il documento non e' completo")
    mancano = [(n, k["di"]) for k in c["carte"] for n in k["mancano"]]
    if len(mancano) > sum(not f["muto"] for f in forse):   # un foglio scritto senza numero puo' essere proprio quello; uno senza parole quasi mai
        stato["pagine_mancano"] = {"quali": [n for n, _d in mancano][:60], "di": c["carte"][0]["di"] if len(c["carte"]) == 1 else 0}
    if c.get("giri"):
        uno_a_uno = f"i numeri di pagina ricominciano da 1: sono {len(c['carte'])} carte una dopo l'altra, ognuna gia' in ordine, e le ho lasciate cosi'. Se l'utente ne voleva una sola, annulla e unisci solo i suoi fogli"
        if not pezzi:
            return f" (Dall'app, che ha letto i fogli uno per uno: {uno_a_uno}.)"
        pezzi.append(uno_a_uno)
    if fermi and not pezzi:   # sono dove li voleva lui: «in ordine» non si puo' dire
        return ""
    return " (Dall'app, che ha letto i fogli uno per uno: " + "; ".join(pezzi) + ". Racconta all'utente quello che e' cambiato, con parole sue, e non scrivere «tutte le pagine» se non e' vero.)" if pezzi else \
        (" (Dall'app, che ha letto i fogli uno per uno: dal numero stampato sono in ordine, e " + ("ci sono tutti.)" if all(k["di"] for k in c["carte"]) else "in mezzo non ne manca nessuno.)"))


# ------------------------------------------------------------------ la pagina che manca l'utente la deve sapere

_DICE_CHE_MANCA = re.compile(r"(?i)\b(?:manc(?:a|ano|ante|anti|ava|avano|herebbe)|non (?:c['’]è|ci sono|l['’]ho trovat\w|trovo|le ho trovate|risulta)|assent[ei]|incomplet\w|missing|not there|isn['’]t there|without|fehl\w{1,4}|manqu\w{1,5}|falt\w{1,4}|ausente\w?)\b")
_NON_MANCA = re.compile(r"(?i)\bnon (?:ne )?manc\w+|\bnessun\w* (?:\w+ )?manc\w+|\bnothing(?:['’]s| is)? missing|\bno (?:pages? )?missing|\bnichts fehlt|\bfehlt nichts|\bne manque\b|\b(?:no|não|nao) falta\w*")
_A_PAROLE = ("", "prim", "second", "terz", "quart", "quint", "sest", "settim", "ottav", "non", "decim")
_DICE = {"it": ("Attenzione: tra quei fogli manca la pagina {}.", "Attenzione: tra quei fogli mancano le pagine {}."), "en": ("Please note: page {} is missing from those sheets.", "Please note: pages {} are missing from those sheets."),
         "de": ("Achtung: Unter diesen Blättern fehlt die Seite {}.", "Achtung: Unter diesen Blättern fehlen die Seiten {}."), "fr": ("Attention : parmi ces feuilles, il manque la page {}.", "Attention : parmi ces feuilles, il manque les pages {}."),
         "es": ("Atención: entre esas hojas falta la página {}.", "Atención: entre esas hojas faltan las páginas {}."), "pt": ("Atenção: entre essas folhas falta a página {}.", "Atenção: entre essas folhas faltam as páginas {}.")}
_SU_QUANTE = {"it": " su {}", "en": " of {}", "de": " von {}", "fr": " sur {}", "es": " de {}", "pt": " de {}"}


def _non_detta(stato: dict, risposta) -> dict | None:
    """Le pagine che mancano nel PDF appena unito, quando nella risposta non c'e' scritto."""
    d = stato.get("pagine_mancano")
    if not d or not stato.get("convertite") or not isinstance(risposta, str) or stato.get("detto_no"):
        return None
    for frase in re.split(r"(?<=[.!?;])\s+|\n", risposta[:20_000]):
        if _DICE_CHE_MANCA.search(_NON_MANCA.sub(" ", frase)) and (len(d["quali"]) > 3 or any(re.search(rf"(?<!\d){n}(?!\d)", frase) or n < len(_A_PAROLE) and re.search(rf"(?i)\b{_A_PAROLE[n]}a\b", frase) for n in d["quali"])):
            return None
    return d


def manca(stato: dict, risposta) -> str:
    """Sta per rispondere, e non dice che una pagina non c'e'."""
    if not (d := _non_detta(stato, risposta)):
        return ""
    uno, quali = len(d["quali"]) == 1, ", ".join(map(str, d["quali"][:12]))
    return (f"Nel PDF che hai unito {'manca la pagina' if uno else 'mancano le pagine'} {quali}{' di ' + str(d['di']) if d['di'] else ''}: fra i fogli dell'utente non c'e', e nella risposta non gliel'hai detto. "
            "Riscrivila dicendoglielo chiaro, cosi' la scannerizza prima di usare il documento, e non scrivere che ci sono tutte.")


def dillo(stato: dict, risposta):
    """Ha insistito: lo aggiunge l'app, prima delle scelte a pulsanti."""
    if not (d := _non_detta(stato, risposta)) or not risposta.strip():
        return risposta
    lingua = fatto_lingue.lingua(estranei.intera(stato))
    lingua = lingua if lingua in _DICE else "it"
    vero = _DICE[lingua][len(d["quali"]) > 1].format(", ".join(map(str, d["quali"][:12])) + (_SU_QUANTE[lingua].format(d["di"]) if d["di"] else ""))
    pulsanti = re.search(r"\n\s*```(?:scelta|suggerimenti|proposte)\b[\s\S]*\Z", risposta)
    prima, dopo = (risposta[:pulsanti.start()], pulsanti[0]) if pulsanti else (risposta, "")
    return prima.rstrip() + "\n\n" + vero + ("\n\n" + dopo.strip() if dopo else "")
