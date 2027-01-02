"""«Il foglio e i modelli lasciali come sono», e l'AI ci scriveva dentro (2/1/2027).

Provando Jack con un'AI vera: le lettere per chi non ha pagato, una mail che diceva «ho versato 30 euro», e lei provava a segnarlo nel foglio. L'utente aveva detto di non toccarlo, e nessuno la fermava.
- vietati():  di che cosa ha detto «non toccarlo», con le parole sue: il foglio, i modelli, il file delle rate, prezzi.xlsx;
- fermo():    questa chiamata cambierebbe proprio quello? La si ferma facendole rileggere le parole dell'utente. Se dopo averle lette la richiama uguale, passa: la frase parlava d'altro. Fermare per sempre era
              peggio: la prima stesura bloccava 51 scritture volute su 159 («per il resto la lettera lasciala com'e'», «il foglio non lo aggiorniamo da un anno», la copia dell'originale).
Si legge parola per parola: chi e' la cosa («il foglio delle rate»), che cosa se ne dice («non toccarlo», «lascialo com'e'»), e che cosa c'e' intorno che cambia tutto («per il resto», «tranne», «ieri ti avevo detto»).
In dubbio non si dice niente. Solo regole. Sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_FOGLI, _TESTI = (".xlsx", ".xlsm", ".xls", ".ods", ".csv", ".tsv"), (".docx", ".docm", ".doc", ".odt", ".rtf", ".txt", ".md")
_EST = r"(?:xlsx|xlsm|xls|ods|csv|tsv|docx|docm|doc|odt|rtf|txt|md|pdf|pptx|py|js|mjs|ts|css|html?|json|php|sql)"
_PAROLA = re.compile(rf"§\d+|[\w-]+\.{_EST}(?!\w|\.\w)|com'e(?:ra|rano)?\b|dov'e(?:ra)?\b|dev'essere\b|cos'altro\b|(?:dell|nell|all|dall|sull|quell|quest|un|l|c|d|n|s|m|t)'(?=[\w§])|[\w-]+|[,:()?]")
_ARTICOLI = frozenset("il lo la i gli le l' quel quell' quella quei quegli quelle questo questa questi queste quest' mio mia miei mie nostro nostra nostri nostre suo sua tutti tutte nessun nessuno quelli".split())
_MASCHILI, _FEMMINILI = frozenset("il lo quel questo nessun mio suo nostro".split()), frozenset("la quella questa mia sua nostra".split())
_TANTI_M, _TANTE_F = frozenset("i gli quei quegli questi miei nostri tutti quelli".split()), frozenset("le quelle queste mie nostre tutte".split())
_DI = frozenset("di del dei della dello delle degli dell' d'".split())
_GENERE_IN = {"o": "nel nello sul sullo al allo dal dallo del dello", "a": "nella sulla alla dalla della", "i": "nei negli sui sugli ai agli dai dagli dei degli", "e": "nelle sulle alle dalle delle"}
_IN = frozenset("in nel nella nello nei nelle negli nell' su sul sulla sui sulle sull' al alla allo ai alle all' dentro".split())
# quello che puo' venire dopo «il foglio», e non dice quale foglio e'
_FERMANO = _DI | _IN | _ARTICOLI | frozenset("che e ed o ne ma pero invece non lo la li le un una uno per a da dal dalla dai con senza oltre mi ti ci si se come com'e com'era cosi adesso ora oggi domani mai piu poi quando finche tranne solo soltanto deve devono "
                                             "dev'essere dov'e resta restano rimane rimangono va vanno grazie tu io lascialo lasciala lasciali lasciale perche quindi anche neanche nemmeno fuorche salvo eccetto intoccabile guardalo leggilo guardala leggila "
                                             "ovviamente naturalmente chiaramente vorrei ho hai ha abbiamo hanno sono siamo era erano puoi devi voglio vorrei mentre fino prima dopo basta ecco ok si no stare altrimenti senno intanto comunque tanto sotto sopra accanto intatto intatta intatti intatte in pace perdere".split())
_NON_DICONO_QUALE = frozenset("originale originali intero completo vecchio stesso attuale excel word calcolo allegato mio tuo suo li qui la gia detto dato mandato solito vero con".split())
_COSI = frozenset("stare cosi com'e com'era vuoto vuota vuoti vuote pulito pulita intatto intatta intatti intatte pace perdere".split())
_DOPO_VA_BENE = frozenset(", : ( ) ? e ed che ma pero perche mi grazie per tanto altrimenti senno intanto comunque li qui oggi adesso ora come com'e com'era stare sempre".split())
_VERBI = r"(?:tocc|cambi|modific|alter|ritocc|sovrascriv|aggiorn|corregg|riscriv|rovin|edit|manomett|sistem|sporc)"
_INF = rf"{_VERBI}[ae]r(?:e|mi|ci|gli|vi|ne|mene)"   # «non toccarmi il foglio»
_COL_LO = rf"{_VERBI}(?:ar|er)(?:me|ce)?l(?P<lo>[oaie])"
_FATTO = r"(?:toccat|cambiat|modificat|corrett|aggiornat|alterat|riscritt|manomess)[oaie]"
_RIEMPIE = r"(?:(?:pero|invece|mi raccomando|per favore|ti prego|tu|adesso|ora|assolutamente|proprio|anche|quindi|ma|e|tanto|,|:|\() ){0,4}"
_MANDATO = r"(?:me |ce |te |mi )?"
# quello che si dice di una cosa nominata PRIMA: «il foglio» … «non toccarlo»
_PRIMA = [re.compile(rf"(?<![\w']){p}(?![\w'])") for p in (
    rf"non {_MANDATO}l(?P<lo>[oaie]) (?:(?:devi|dovete|puoi|dovresti) )?(?:{_INF}|tocchi|cambi|modifichi|aggiorni|corregga|rovini|tocchiate|toccate|cambiate|modificate)",
    rf"non (?:(?:devi|dovete|puoi|voglio|stare a) )?{_COL_LO}", r"non voglio che (?:tu |mi )?(?:me )?l(?P<lo>[oaie]) (?:tocchi|cambi|modifichi|aggiorni|corregga|rovini)", rf"non (?:me )?l(?P<lo>[oaie]) (?:voglio|vorrei) {_FATTO}", rf"(?:senza|evita di|guai a) (?:mai )?{_COL_LO}",
    r"(?:lascia|lasciame|lasciate)l(?P<lo>[oaie])(?P<nudo>)", r"l(?P<lo>[oaie]) (?:lasci|lasciamo|lascerei|voglio|vorrei)(?: lasciare)?(?P<vuole_cosi>)",
    r"(?:(?:deve|devono|ha da|dovra|dovranno) )?(?:resta|restano|rimane|rimangono|restare|rimanere|restera|rimarra)(?P<vuole_cosi>)",
    rf"non (?:va|vanno|deve essere|dev'essere|devono essere|deve venire|puo essere) (?:mai )?{_FATTO}", rf"non (?:e|sono) da {_INF}", r"non si (?:tocca|toccano)", rf"non si (?:puo|possono|deve|devono) (?:piu |mai )?(?:{_INF}|toccare)", r"(?:va|vanno|deve essere|devono essere|dev'essere) lasciat(?P<lo>[oaie])(?P<vuole_cosi>)", r"(?:vorrei|voglio|preferisco|preferirei|mi piacerebbe) che (?:resti|restino|restasse|restassero|rimanga|rimangano|rimanesse|rimanessero)(?P<vuole_cosi>)",
    r"guai (?:a te |a voi |a chi )?se (?:me )?l(?P<lo>[oaie]) (?:tocchi|tocca|cambi|cambia|modifichi|modifica|rovini|rovina)",
    r"(?:guarda|leggi)l(?P<lo>[oaie]) (?:e basta|soltanto|solamente|solo)", r"e solo da (?:leggere|guardare)", r"(?:e )?intoccabil[ei]",
    r"non (?:deve|devono) cambiare(?P<nudo>)", rf"(?:va|vanno|deve essere|dev'essere|devono essere) {_FATTO}(?P<nessuno>)", r"ci penso io",
    r"l(?P<lo>[oaie]) (?:aggiorno|segno|correggo|sistemo|cambio|modifico|compilo|scrivo|tocco) (?:solo |soltanto )?io")]
# … o DOPO: «non toccare» … «il foglio»
_RINFORZI = r"(?: (?:per niente|per nessun motivo|mai|assolutamente|pero|piu))?"
_DOPO = [re.compile(rf"(?<![\w']){p}(?![\w'])") for p in (
    rf"non (?:mi |me |devi |dovete |voglio |stare a )?(?:assolutamente |proprio |mai )?{_INF}{_RINFORZI}", rf"non voglio che (?:tu |mi |ti |voi )?(?:tocchi|cambi|modifichi|aggiorni|corregga|venga (?:toccat|modificat|cambiat)[oaie])",
    rf"(?:senza|evita(?:te)? di|guai a|guai a chi|guai (?:a te )?se(?: mi)?|attento a non|attenzione a non|mi raccomando di non) (?:mai )?(?:{_INF}|tocchi|tocca|cambi|modifichi)", r"non mi (?:tocchi|rovini)")]
_NIENTE = re.compile(rf"(?<![\w'])(?:(?:non|senza) (?:mi |devi |ci )?(?:{_INF}|scrivere|aggiungere|mettere|segnare|inserire|scriverci|metterci|cancellare|togliere|eliminare) (?:mai )?(?:niente|nulla|una virgola|una riga|una parola)|non (?:mi |devi |ci )?(?:scrivere|mettere (?:le )?man[io]|metterci (?:le )?man[io]|scriverci|aggiungere righe|(?:fare|farci|farmi|apportare) (?:nessuna |alcuna )?(?:modific(?:a|he)|cambiament[oi]|correzion[ei])))(?![\w'])")
_LASCIA = re.compile(r"(?<![\w'])(?:lascia(?:mi|te|temi)?)(?![\w'])")
# intorno: un pezzo solo, un'eccezione, un altro momento, un racconto
_MA = re.compile(r"\b(?:tranne|a parte|eccetto|salvo|fuorche|oltre|solo|soltanto|ma (?!non\b|mi raccomando|intanto)|pero (?!non\b)|se non|finche|prima di|fino a|quando|se |da sol[oaie]\b|non va bene|da (?:un|una|due|tre|\d+|molt\w+|tant\w+) (?:ann|mes|settiman|giorn)|"
                 r"da (?:mesi|anni|settimane|ieri|domani|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b|a mano\b|piu di (?:cosi|tanto)|in nient'?altro|cosi (?:non|poi)\b)")
# dopo la virgola conta solo chi corregge il divieto: «, solo la data», «, ma cambia…». «, dimmi solo se va bene» e «, l'ho gia' mandata ieri» no (un revisore, 2/1/2027)
_MA_DOPO = re.compile(r"\A(?:e |ed |che )?(?:tranne|a parte|eccetto|salvo|fuorche|oltre|solo|soltanto|ma (?!non\b|mi raccomando|intanto|dimmi|dammi|fammi|guarda|leggi|scrivimi|spiegami|avvisami|controlla)|pero (?!non\b|dimmi|dammi|fammi|guarda|leggi|scrivimi)|se non\b|finche|prima di|fino a|non va bene|cosi (?:non|poi)\b|"
                      r"(?:aggiung|segn|scriv|compil|aggiorn|corregg|sistem|inser|mett|togl|cancell|cambi|modific|sostitu)\w{1,6} (?:\w+ )?(?:solo|soltanto)\b)")
_ECCEZIONE = r"(?:tranne|a parte|eccetto|salvo|fuorche|oltre|se non|all'infuori|all' infuori|escluso|esclusa|esclusi|escluse)"
_FINCHE_LO_DICO = re.compile(r"^\W*(?:finche|prima|se|quando) (?:di )?(?:non )?(?:te lo dico|te lo chiedo|ti dico|averme\w+|chieder\w+|me lo (?:chiedi|hai chiesto)|ti do|te lo scrivo|sentir\w+|fai|leggi|conti)\b")
_ALTRO_MOMENTO = re.compile(r"\b(?:(?:t|v|mi|ti|ci|vi)?\s?avevo (?:detto|chiesto|scritto)|(?<!che )ti (?:ho|avevo) (?:detto|chiesto)(?: di)? (?:non|senza)|(?<!di )ieri(?=.{0,80}\b(?:non|lasci\w*|senza|guai)\b)|(?:ho )?cambiato idea|(?:oggi|adesso|ora) (?:invece )?(?:puoi|si puo)|da domani|da lunedi|(?:mi|ci) (?:ha|hanno|aveva) detto|"
                            r"ho provato a|vorrei(?! (?:sapere|vedere|capire|che (?:rest|riman)))|cosi non (?:devo|dobbiamo)|perche non|come mai|in futuro|d'ora in poi|le prossime volte)\b")
_PER_IL_RESTO = re.compile(r"\b(?:per il resto|il resto|a parte (?:quest|quell|ci)\w*|oltre a(?: quest\w+| quell\w+| cio)?|nient'altro|nient altro|niente altro|tolt[oaie] quest\w|poi|dopo|dopodiche|alla fine)\b")
_ORDINE = re.compile(r"(?<![\w'])(?:aggiung|segn|scriv|compil|complet|aggiorn|corregg|sistem|inser|mett|riemp|ordin|riordin|togl|cancell|elimin|cambi|modific|annot|registr|sostitu|riscriv|color|evidenzi|port|riport|copi|trascriv|alz|aument|abbass|iscriv|spost|converti|rinomin|unisc|formatt)"
                     r"(?:a|i|e|ia|ici|isci|ila|ina|na|ma|are|ere|ire|ate|ete|ite)?(?:mi|ci|gli|le|ne|l[oaie]|me(?:l[oaie]|ne)|ce(?:l[oaie]|ne)|gliel[oaie])?(?![\w'])")
_SOLO_DIRE = re.compile(r"\b(?:dimmi|dammi|guarda|leggi|calcola|conta|fammi|scrivimi|elencami|riassumi\w*)(?: \w+){0,2} (?:solo|soltanto)\b|\b(?:solo|soltanto) (?:dimmi|dirmi|sapere|guardare|leggere|vedere)\b")
_NO = re.compile(r"\b(?:non|senza|mai|guai a|niente|nulla|evita di|nessuno)(?: \w+){0,2} ?\Z|\bguai a te se(?: \w+)? ?\Z")
_UN_SI = re.compile(r"(?:(?:si|ok|okay|va bene|certo|perfetto|d'accordo|fallo|falla|procedi|vai|volentieri|grazie|per favore|si grazie|esatto|assolutamente|pure|dai|benissimo|giusto|fai|cosi|bene|sicuro|si si|e|anche|tutto)[ ,.!]{0,3}){1,6}\Z")
_PROPONE = re.compile(r"\b(?:vuoi|posso|devo|procedo|faccio|preferisci|ti va)\b.{0,160}\b(?:segn|aggiorn|scriv|aggiung|corregg|cambi|modific|sistem|mett|inser|salv|tocc|registr|sostitu|togli|cancell|ordin)\w*", re.S)


def _file_di(stato: dict) -> list[str]:
    return [str(d) for d in (stato.get("documenti_letti") or {})]


def _corto(file) -> str:
    return liscio(re.split(r"[\\/]", str(file or ""))[-1]).strip()


def _parole_del_nome(nome: str) -> list[str]:
    return re.findall(r"[a-z]{3,}|\d{2,4}", nome.rpartition(".")[0] or nome)


_GENERICHE = frozenset("resto altro altra altri altre vero vera veri vere riga righe parola parole numero numeri colonna colonne pagina pagine cosa cose casella caselle testo testi dato dati nome nomi diverso diversi diversa diverse cifra cifre importo importi "
                       "somma somme totale totali normale normali data date foto cartella cartelle".split())   # «gli altri lasciali cosi'», e c'e' un file «altri lavori.xlsx»


class _Detto:
    """La richiesta, frase per frase, in parole. I nomi dei file letti, anche senza «.xlsx», valgono una parola sola: «§2»."""

    def __init__(self, chiesto, file: list[str]):
        testo = re.sub(r"[ \t\xa0]+", " ", liscio(str(chiesto or "")[:8000]).replace("’", "'").replace("§", " "))   # il segno e' nostro: «§5» scritto dall'utente faceva cadere tutto
        self.nomi = list(dict.fromkeys(_corto(f) for f in file))[:60]
        per_intero = {}
        for n, nome in enumerate(self.nomi):
            per_intero[nome] = n
            radice = nome.rpartition(".")[0]
            if " " in radice and len(radice) > 6:
                per_intero.setdefault(radice, n)
        if per_intero:
            testo = re.sub(r"(?<![\w.])(?:" + "|".join(re.escape(x) for x in sorted(per_intero, key=len, reverse=True)) + r")(?![\w]|\.\w)", lambda m: f"§{per_intero[m[0]]}", testo)
        testo = re.sub(r",? (?:va|vanno) (?:gia )?bene (?:cosi|com'e|come sono|come sta)(?=,? (?:(?:e|quindi|percio) )?(?:non|lascial)\b)", ",", testo)   # «index.html va bene cosi' non cambiarlo»
        self.dai_nomi = {p for nome in self.nomi for p in re.findall(r"[a-z]{4,}", nome.rpartition(".")[0])}
        self.frasi = [(_PAROLA.findall(f.strip()[:1500]), f.endswith("?")) for f in re.findall(r"[^;!?\n.]*(?:\.(?=\w)[^;!?\n.]*)*[;!?\n.]?", testo)[:400] if f.strip(" .;!?\n")]


def _che_tipo(p: str, d: _Detto) -> str:
    """«fogli», «testi», «file», «.pdf», il nome di un file, o le prime lettere di com'e' chiamata la cosa. "" = non e' un documento."""
    if p.startswith("§"):
        return d.nomi[int(p[1:])]
    if re.search(rf"\.{_EST}\Z", p):
        return p
    if re.fullmatch(r"fogli?[oi]?|excel", p):
        return "fogli"
    if re.fullmatch(r"word|document[oi]", p):
        return "testi"
    if re.fullmatch(r"file|files", p):
        return "file"
    if re.fullmatch(r"original[ei]", p):
        return "originale"
    if re.fullmatch(r"(?:modell|registr|listin|preventiv|contratt|verbal|calendari|scadenzari|statut|curricul|inventari|diari|bilanc|rendicont|volantin|quadern|regolament|testament)(?:[oiae]|um)|elenc(?:o|hi)|(?:letter|list|fattur|ricett|ricevut|tes|relazion|pagell|rubric|agend|regol)[aei]|csv", p):
        return "fogli" if p == "csv" else p[:6]
    return p[:6] if p in d.dai_nomi and p not in _GENERICHE else ""


def _gruppo(t: list[str], i: int, d: _Detto, articolo: bool = False):
    """«il foglio delle rate» da qui: (dove finisce, tipo, le parole che dicono quale, il genere dell'articolo). None = non comincia qui."""
    inizio, genere = i, ""
    if t[i:i + 1] and t[i] in ("quello", "quella", "quelli", "quelle") and t[i + 1:i + 2] and t[i + 1] in _DI and t[i + 2:i + 3] and t[i + 2] in d.dai_nomi and t[i + 2] not in _GENERICHE:   # «quello delle presenze»
        return i + 3, "file", [t[i + 2]], {"quello": "o", "quella": "a", "quelli": "i", "quelle": "e"}[t[i]]
    if t[i:i + 1] and t[i] in ("nessuno", "nessuna", "alcuno", "alcuna") and t[i + 1:i + 2] and t[i + 1] in _DI:   # «nessuno dei file che ci sono»
        i += 2
    while i < len(t) and i - inizio < 3 and t[i] in _ARTICOLI:
        genere = "o" if t[i] in _MASCHILI else "a" if t[i] in _FEMMINILI else "i" if t[i] in _TANTI_M else "e" if t[i] in _TANTE_F else genere
        i += 1
    if not genere and inizio and i == inizio:
        genere = next((g for g, parole in _GENERE_IN.items() if t[inizio - 1] in parole.split()), "")
    if i >= len(t) or not (tipo := _che_tipo(t[i], d)) or articolo and i == inizio and "." not in tipo:
        return None
    i, quali = i + 1, []
    if tipo in ("file", "fogli") and i < len(t):
        if (di_che := _che_tipo(t[i], d)) and (t[i].startswith("§") or "." in di_che or t[i] in ("word", "excel", "csv")):
            tipo, i = di_che, i + 1
        elif t[i] == "pdf":
            tipo, i = ".pdf", i + 1
        elif t[i:i + 2] in (["di", "testo"], ["di", "calcolo"]):
            tipo, i = "testi" if t[i + 1] == "testo" else "fogli", i + 2
    if "." not in tipo:
        for _ in range(4):
            if i < len(t) and t[i] in _DI or t[i:i + 1] == ["e"] and t[i + 1:i + 2] and t[i + 1] in _DI or t[i:i + 1] == ["con"] and t[i + 1:i + 2] and t[i + 1] in _ARTICOLI:
                i += 2 if t[i] in ("e", "con") else 1
                while i < len(t) and t[i] in _ARTICOLI:
                    i += 1
                if i < len(t) and t[i] not in (",", ":", "(", ")", "?"):
                    quali.append(t[i])
                    i += 1
            elif i < len(t) and t[i] == "che" and (m := re.match(r"che (?:(?:ti|vi) (?:ho|avevo) (?:gia )?\w+|ci sono(?: gia| li| dentro)?|c' e(?: gia| li)?|trovi(?: li)?|ho \w+|hai \w+|sta li)", " ".join(t[i:i + 6]))):
                i += len(m[0].split())
            elif i < len(t) and re.fullmatch(r"[\w-]{2,}|\d+|§\d+", t[i]) and t[i] not in _FERMANO and not _ORDINE.fullmatch(t[i]):
                quali.append(t[i])
                i += 1
            else:
                break
    return i, tipo, [q for q in quali if q not in _NON_DICONO_QUALE], genere


def _gruppi(t: list[str], i: int, d: _Detto, articolo: bool = False) -> tuple[int, list[tuple[str, list[str], str]]]:
    """«il foglio, le regole e il modello»: (dove finisce, le cose)."""
    fuori = []
    if t[i:i + 1] == ["ne"]:
        i += 1
    while len(fuori) < 6 and (g := _gruppo(t, i, d, articolo)):
        i = g[0]
        fuori.append(g[1:])
        j = i
        while j < len(t) and t[j] in (",", "e", "ed", "o", "ne") and j - i < 2:
            j += 1
        if j == i or not _gruppo(t, j, d, True) and not (t[j - 1] in ("e", "ed", "o") and _gruppo(t, j, d)):
            break
        i = j
    return i, fuori


def _va_d_accordo(genere: str, lo: str) -> bool:
    return not genere or not lo or genere == lo


def _ordini(d: _Detto) -> list[tuple[str, list[str]]]:
    """Dove vuole che si scriva: «segnalo nelle rate», «scrivili in presenze.xlsx», «correggi la lettera»."""
    fuori = []
    for t, _domanda in d.frasi:
        s, posti = _in_riga(t)
        for m in list(_ORDINE.finditer(s))[:14]:
            if _NO.search(s[:m.start()]) or re.search(r"(?:\b(?:ho|hai|ha|l') ?|\bche (?:ti |mi )?)\Z", s[:m.start()]):
                continue
            k = posti.index(m.start()) + 1 if m.start() in posti else len(t)
            if k > 2 and (prima := next((g for a in range(max(1, k - 8), k - 1) if t[a - 1] in _IN and (g := _gruppo(t, a, d)) and g[0] + (t[g[0]:g[0] + 1] == [","]) == k - 1), None)):   # «Nel foglio aggiungi Ada»
                fuori.append(prima[1:3])
            for j in range(k, min(len(t), k + 14)):
                if t[j] in ("non", "senza", "lascialo", "lasciala", "lasciali", "lasciale", "lascia") or j > k and _ORDINE.fullmatch(t[j]):
                    break
                if (t[j] in _IN or j == k or t[j] in _ARTICOLI and t[j - 1] not in _DI) and (g := _gruppo(t, j + 1 if t[j] in _IN else j, d)) and (t[j] in _IN and t[g[0]:g[0] + 1] == ["e"] or not _e_un_oggetto_a_parte(t, j, g, d)):
                    if not any(x in ("nuovo", "nuova", "altro", "altra") for x in t[max(0, j - 1):g[0] + 1]):
                        fuori.append((g[1], g[2]))
                        if t[g[0]:g[0] + 1] == ["e"] and (altro := _gruppo(t, g[0] + 1, d, True)):
                            fuori.append(altro[1:3])
    return fuori


def _e_un_oggetto_a_parte(t: list[str], j: int, g: tuple, d: _Detto) -> bool:
    """«…segnalo, il foglio non toccarlo»: il foglio e' gia' un'altra frase."""
    return any(r.match(" ".join(t[g[0]:g[0] + 9])) for r in _PRIMA) or bool(re.match(rf"(?:{_RIEMPIE})(?:non|lascial|resta|restano|deve|guai)\b", " ".join(t[g[0]:g[0] + 9])))


def _in_riga(t: list[str]) -> tuple[str, list[int]]:
    """Le parole in fila con uno spazio, e dove comincia ognuna."""
    posti, dove = [], 0
    for p in t:
        posti.append(dove)
        dove += len(p) + 1
    return " ".join(t), posti


_SE = re.compile(r"(?:\A|[,:(] |\b(?:e|ma|che|perche|cioe|attento|attenta|invece|poi) )(?:anche )?(?:se|qualora|nel caso|in caso|casomai)\b(?! (?:puoi|possibile|riesci|vuoi|ti va|non ti dispiace|ce la fai|per te))")
_E_POI_BASTA = re.compile(r" : |\b(?:ma|pero|invece|comunque|intanto|dimmelo|dillo|avvisami|avvertimi|segnalamelo|segnalalo|scrivimelo|chiedimi|chiedimelo|fammelo sapere|fammi sapere)\b")


def _solo_se(davanti: str) -> bool:
    """«Se un messaggio non torna lascia il turno com'e'»: vale solo in quel caso. «Dimmi se torna, ma non toccarlo» e «se non torna dimmelo, non toccarlo» invece valgono sempre."""
    ultimo = None
    for ultimo in _SE.finditer(davanti):
        pass
    return bool(ultimo) and not _E_POI_BASTA.search(davanti[ultimo.end():])


def _dopo_cosi(resto: list[str]) -> bool:
    """«… com'e'», «… cosi'», «… stare» da qui, e non «cosi' ordinato», «cosi' poi lo stampo»."""
    if resto[:1] and resto[0] in ("come",) and resto[1:2] and resto[1] in ("e", "sono", "sta", "stanno", "era", "erano"):
        return True
    if resto[:2] == ["in", "pace"]:
        return True
    return bool(resto[:1]) and resto[0] in _COSI and (resto[0] in ("com'e", "com'era") or not resto[1:2] or resto[1] in _DOPO_VA_BENE)


def _corretto_dopo(coda: str) -> bool:
    """«Non toccare la lettera tranne la data», «…, solo la data»: quello che viene dopo cambia il divieto."""
    primo, *altri = coda.split(" , ") if not coda.startswith(", ") else ["", *coda[2:].split(" , ")]
    if (x := _MA.search(primo)) and not _FINCHE_LO_DICO.search(primo[x.start():]):
        return True
    return any((x := _MA_DOPO.match(p)) and not _FINCHE_LO_DICO.search(p) for p in altri)


def vietati(chiesto, file=()) -> list[tuple[str, str, str]]:
    """[(che tipo di cosa, le parole che dicono quale, la frase)]. file: i nomi dei documenti che ci sono."""
    d, fuori, prima = _Detto(chiesto, list(file)), [], []   # prima: le cose nominate nella frase di prima, per «Non toccarlo.» da solo
    ordini = _ordini(d)

    def mette(cose, frase):
        for tipo, quali, _genere in cose:
            if not any(_stessa_cosa(tipo, quali, t2, q2) for t2, q2 in ordini):
                fuori.append((tipo, " ".join(quali), frase[:160]))
    for t, domanda in d.frasi:
        s, posti = _in_riga(t)
        inizio_di = {x: k for k, x in enumerate(posti)}
        mostra = re.sub(r"§(\d+)", lambda m: d.nomi[int(m[1])], s)
        nominate = []
        for j in range(len(t)):   # «la lettera ai soci» e' una cosa sola, anche se c'e' un file dei soci
            if (j == 0 or t[j - 1] not in _ARTICOLI and not (t[j - 1] in _DI | _IN and nominate and nominate[-1][1][0] in (j - 1, j - 2))) and (not nominate or j >= nominate[-1][1][0]) and (g := _gruppo(t, j, d)) is not None:
                nominate.append((j, g))
        fuori_luogo = bool(_ALTRO_MOMENTO.search(s)) or s.startswith("se non ") and not _E_POI_BASTA.search(s) or domanda and bool(re.match(r"(?:e |ma )?(?:perche|come mai|posso|devo|chi|cosa|che|quando|dove|conviene)\b", s))
        for r in _PRIMA if not fuori_luogo else ():
            for m in list(r.finditer(s))[:5]:
                lo, k, fine = m.groupdict().get("lo") or "", inizio_di.get(m.start(), 0), sum(1 for x in posti if x < m.end())
                resto = t[fine:]
                if "vuole_cosi" in m.groupdict() and not _dopo_cosi(resto) or "nudo" in m.groupdict() and not (not resto or _dopo_cosi(resto) or resto[0] in _DOPO_VA_BENE - {"per", "come"}):
                    continue
                if _solo_se(s[:m.start()]):
                    continue
                if m[0].endswith(" io") and re.search(r"\bnon \Z", s[:m.start()]) or not m[0].startswith("non") and re.search(r"\bnon (?:\w+ )?\Z", s[:m.start()]):
                    continue
                coda = _SOLO_DIRE.sub("", s[m.end():m.end() + 70]).split(" , " if "lasci" in m[0] else "\x00")[0]
                if _corretto_dopo(coda):
                    continue
                # la cosa, subito prima
                j = k
                while j and re.fullmatch(r"(?:pero|invece|tu|adesso|ora|assolutamente|proprio|anche|quindi|,|:|\(|raccomando|mi|favore|per|e|ma|tanto|ovviamente|naturalmente|chiaramente|cosi|com'e|come|sono|sempre)", t[j - 1]):
                    j -= 1
                trovato = None
                for a in range(max(0, j - 24), j):
                    fine_g, cose = _gruppi(t, a, d)
                    if cose and j <= fine_g <= k and (a == 0 or m[0] == "ci penso io" and t[a - 1] in _IN or t[a - 1] in (",", ":", "(", ")", "e", "ed", "ma", "pero", "invece", "raccomando", "che", "ne", "euro") or t[a] in _ARTICOLI and t[a - 1] not in _DI | _IN | {"con", "per", "altri", "altre"} and not _ORDINE.fullmatch(t[a - 1])):
                        trovato = (a, cose)
                        break
                if trovato:
                    a, cose = trovato
                    if "vuole_cosi" in m.groupdict() and resto[:1] and resto[0][:4] in ("vuot", "puli") and cose[0][0] != "modell":   # «il modello resta vuoto» si'; «l'elenco resta vuoto» racconta che cosa succede
                        continue
                    if t[a - 1:a] == ["senza"] and not m[0].startswith(("senza", "lasc")):   # «senza quella regola non si tocca niente»
                        continue
                    if {"ma", "e"} & set(t[j:k]):   # «Dimmi se la tesi fila, ma non modificarla»
                        cose = [(x[0], [q for q in x[1] if q in d.dai_nomi or q.isdigit()], x[2]) for x in cose]
                    if not ("nessuno" in m.groupdict() and t[a] not in ("nessun", "nessuno")) and not (len(cose) == 1 and not _va_d_accordo(cose[0][2], lo)) and not _PER_IL_RESTO.search(s[max(0, posti[a] - 40):m.start()]) and not (re.search(r"\bbasta\b", s[:posti[a]]) and ordini_qui(s[:posti[a]])):
                        mette(cose, mostra)
                        q = fine + next((n for n in range(5) if t[fine + n:fine + n + 1] == ["anche"]), 9) + 1   # «…lascialo com'e', anche il foglio»
                        if g := _gruppo(t, q, d, True) if q < len(t) else None:
                            mette([g[1:]], mostra)
                    continue
                if "nessuno" in m.groupdict() or m[0] == "ci penso io":
                    continue
                if re.match(r"non (?:si|va|vanno|deve|devono|dev'essere|puo) ", m[0]) and len(nominate) == 1 and nominate[0][0] == 0 and bool(re.match(r"non (?:vanno|devono|si possono|si toccano)", m[0])) == (nominate[0][1][3] in ("i", "e")):   # «Il verbale e' firmato, non si puo' cambiare»
                    mette([nominate[0][1][1:]], mostra)
                    continue
                if m[0].endswith(" io") and t[:1] and t[0] in _IN and (g := _gruppo(t, 1, d)) and k - g[0] <= 6 and not re.search(r"\b(?:crea|fai|fammi|duplica|prepara)\b", " ".join(t[g[0]:k])) and not ordini_qui(" ".join(t[g[0]:k])):   # «Nel foglio i pagamenti li segno io»
                    mette([g[1:]], mostra)
                    continue
                if re.search(r"corregger", m[0]) and "errori" in t[:k] and nominate and not ordini:   # «Dimmi che errori ci sono nella lettera senza correggerli»
                    mette([nominate[0][1][1:]], mostra)
                    continue
                if k and t[k - 1] not in (",", ":", "(", "e", "ma", "pero", "invece", "raccomando", "favore", "quindi", "perche", "tu", "adesso", "ora", "tanto", "che", "mi", "lui", "lei", "pulito", "pulita", "giusto", "giusta", "giusti", "giuste", "buono", "buona", "vuoto", "vuota", "definitivo", "definitiva", "pronto", "pronta", "bene", "cosi"):   # «le altre righe lasciale»: il «le» sono le righe
                    continue
                # «Guarda rate.xlsx e dimmi chi deve pagare. Non modificarlo.»: una cosa sola di cui puo' parlare, e nessun ordine di scriverci
                if lo and not _PER_IL_RESTO.search(s) and not ordini and not m[0].endswith(" io"):
                    possibili = [g[1:] for q, g in nominate if q < k and _va_d_accordo(g[3], lo)] or ([g for g in prima if _va_d_accordo(g[2], lo)] if not re.search(r"\w", re.sub(_RIEMPIE, "", s[:m.start()])) else [])
                    possibili = [(x[0], [q for q in x[1] if q in d.dai_nomi or q.isdigit()], x[2]) for x in possibili]   # «la tesi fila»: «fila» non dice quale
                    if len({(x[0], " ".join(x[1])) for x in possibili}) == 1 or possibili and all(x[0] in ("file", "fogli", "testi") or "." in x[0] for x in possibili) and len({x[0] for x in possibili if "." in x[0]}) == 1:
                        mette([next((x for x in possibili if "." in x[0]), possibili[-1])], mostra)
        for r in (*_DOPO, _NIENTE, _LASCIA) if not fuori_luogo else ():
            for m in list(r.finditer(s))[:5]:
                if _solo_se(s[:m.start()]):
                    continue
                fine = sum(1 for x in posti if x < m.end())
                if r is _LASCIA:
                    stare = t[fine:fine + 1] in (["stare"], ["intatto"], ["perdere"]) or t[fine:fine + 2] in (["in", "pace"], ["cosi", "com'e"], ["tutto", "com'e"])
                    a = fine + (2 if t[fine:fine + 2] in (["in", "pace"], ["cosi", "com'e"], ["tutto", "com'e"]) else 1) if stare else fine
                    a += stare and t[a:a + 1] != [] and t[a] in _IN
                    fine_g, cose = _gruppi(t, a, d, not stare)
                    if not cose or not stare and not _dopo_cosi(t[fine_g:]) or re.search(r"\bnon \Z", s[:m.start()]):
                        continue
                else:
                    a = fine
                    if r is _NIENTE:
                        if re.match(rf"(?:altro )?{_ECCEZIONE}\b", " ".join(t[a:a + 4])) or re.search(rf"\b{_ECCEZIONE} (?:{'|'.join(sorted(_ARTICOLI))}|ne[li]|che|dove|§\d)", s[:m.start()]):   # «non toccare niente tranne la data della lettera»
                            continue
                        if (not t[a:] or t[a] in ("sopra", "dentro", ",") and (not t[a + 1:] or t[a] == ",")) and not ordini and re.match(r"non (?:ci |devi )?(?:scrivere|scriverci|mett\w+ (?:le )?man[io])\Z", m[0]) and len({g[1] for _q, g in nominate}) == 1:   # «le presenze guardale e basta, non ci scrivere sopra»
                            mette([nominate[0][1][1:]], mostra)
                            continue
                        if t[a:a + 1] and t[a] in _IN | _DI | {"dal", "dalla", "dallo", "dagli", "dai", "dalle", "dall'"}:
                            a += 1 + (t[a] == "dentro" and t[a + 1:a + 2] != [] and t[a + 1] in _IN)
                        elif re.search(r"\b(?:niente|nulla)\Z", m[0]) and not nominate and not t[a:] and not any(ordini_qui(" ".join(x)) for x, _q in d.frasi) and not (re.search(r"scriv|aggiung|mett|segn|inser", m[0]) and re.search(r"\w", re.sub(_RIEMPIE, "", re.split(r" [,:(] ", s[:m.start()])[-1]))):   # «al posto dei finocchi non mettere niente»; «Dimmi chi deve pagare. Non toccare nulla.»
                            mette([("file", [], "")], mostra)
                            continue
                        elif re.search(r"\b(?:niente|nulla|una \w+)\Z", m[0]) and not ordini and t[a:a + 1] != ["altro"] and len({g[1] for _q, g in nominate}) == 1:   # «Apri il foglio, non cambiare niente, e dimmi…»
                            mette([nominate[0][1][1:]], mostra)
                            continue
                        elif g := next((g for q in range(1, inizio_di.get(m.start(), 0)) if t[q - 1] in _IN and (g := _gruppo(t, q, d)) and not re.search(r"\w", re.sub(_RIEMPIE, "", " ".join(t[g[0]:inizio_di.get(m.start(), 0)]) + " "))), None):   # «Nel foglio non scrivere niente»
                            mette([g[1:]], mostra)
                            continue
                        else:
                            continue
                    fine_g, cose = _gruppi(t, a, d, r is not _NIENTE)
                    if not cose:
                        continue
                coda = _SOLO_DIRE.sub("", s[posti[fine_g] if fine_g < len(t) else len(s):][:70])
                if _corretto_dopo(coda) or t[fine_g:fine_g + 1] and t[fine_g] in _IN | {"di", "a", "da"} and not re.match(r"in (?:nessun|alcun)", coda) and r is not _LASCIA:
                    continue
                davanti = s[:m.start()]
                if r is _LASCIA and not ordini and re.search(r"\be \Z", davanti) and ordini_qui(davanti):   # «Sostituisci Verdi con Neri e lascia la lettera com'e'»: il resto
                    continue
                if _PER_IL_RESTO.search(davanti[-60:]) or re.search(r"\b(?:basta|solo quell[oa]|solo questo)\b", davanti) and ordini_qui(davanti) or re.search(r"\A(?:ma |e )?senza ", m[0] + " ") and not davanti.strip() and re.search(r"\bnon (?:posso|riesco|si|vado|so)\b", coda):
                    continue
                mette(cose, mostra)
        prima = [g[1:] for _q, g in nominate]
    return list(dict.fromkeys(fuori))[:10]


def ordini_qui(s: str) -> bool:
    return any(not _NO.search(s[:m.start()]) for m in _ORDINE.finditer(s))


def _stessa_cosa(tipo: str, quali: list[str], tipo2: str, quali2: list[str]) -> bool:
    """Le due frasi parlano della stessa cosa? «il foglio» e «il foglio delle rate» si'; «il foglio di Ada» e «ore Ugo.xlsx» no."""
    if "." in tipo and "." in tipo2:
        return tipo == tipo2
    if "." in tipo or "." in tipo2:
        nome, t, q = (tipo, tipo2, quali2) if "." in tipo else (tipo2, tipo, quali)
        return False if t == "file" and not q else _e_lui(nome, t, " ".join(q)) and bool(q or t not in ("fogli", "testi"))
    return (tipo == tipo2 or "file" in (tipo, tipo2) and {tipo, tipo2} & {"fogli", "testi"}) and (not quali or not quali2 or bool({q[:5] for q in quali} & {q[:5] for q in quali2}))


def _e_lui(file: str, tipo: str, di: str) -> bool:
    nome = _corto(file)
    come = "." + nome.rpartition(".")[2] if "." in nome else ""
    if tipo.startswith("."):
        return come == tipo
    if "." in tipo:
        return nome == tipo or nome.endswith((" " + tipo, "_" + tipo, "-" + tipo))
    sue = _parole_del_nome(nome)
    if tipo == "originale" or tipo == "file" or tipo == "fogli" and come in _FOGLI or tipo == "testi" and come in _TESTI:
        giusto = True
    else:
        giusto = tipo not in ("fogli", "testi") and any(p[:max(4, min(6, len(tipo)) - 1)] == tipo[:max(4, min(6, len(tipo)) - 1)] for p in sue)
    parole = [p for p in re.findall(r"[a-z]{3,}|\d{2,4}", di)]
    return giusto and (not parole or any(p == q or len(p) > 3 and len(q) > 3 and p[:max(4, min(len(p), len(q)) - 1)] == q[:max(4, min(len(p), len(q)) - 1)] for p in parole for q in sue))


_CAMBIA = frozenset(("cambia_testo", "correggi", "riscrivi", "traduci", "sposta_righe", "scrivi", "rinomina", "cestina", "sposta", "scrivi_file", "modifica_file"))


def _valgono(stato: dict, intera) -> str:
    """Le parole che contano adesso: dopo «Vuoi che lo segni?» e «si', grazie», il divieto di prima non vale piu'."""
    from . import estranei
    ora = str(estranei._richiesta(stato) or "") if stato.get("messages") else ""
    if not ora or not _UN_SI.fullmatch(liscio(ora).strip()[:120]):
        return str(intera or "")
    detto = next((str(m.get("content") or "") for m in reversed(stato["messages"]) if m.get("role") == "assistant" and not m.get("tool_calls") and str(m.get("content") or "").strip()), "")
    return ora if "?" in detto[-600:] and _PROPONE.search(liscio(detto[-900:])) else str(intera or "")


def _per_sempre(stato: dict, file: list[str]) -> list[tuple[str, str, str]]:
    """«Il foglio delle rate non toccarlo mai», detto tre messaggi fa."""
    da_lui = [str(m.get("content") or "") for m in (stato.get("messages") or [])[-40:] if m.get("role") == "user" and isinstance(m.get("content"), str) and not str(m["content"]).startswith("(Controllo")]
    return [x for t in da_lui[:-1][-12:] if re.search(r"(?i)\bmai\b|nessun motivo|nessun caso", t[:4000]) for x in vietati(t, file) if re.search(r"\bmai\b|nessun motivo|nessun caso", x[2])]


_CON_CARTELLA = re.compile(rf"(?<![\w/\\.:-])((?:[\w.-]{{1,60}}[/\\]){{1,8}})(?=[\w-]{{1,80}}\.{_EST}(?!\w))")
_NEL_COMANDO = re.compile(rf"\"([^\"\n]{{1,300}}\.{_EST})\"|'([^'\n]{{1,300}}\.{_EST})'|(?<![^\s=>(,;|&])([^\s\"'|;&<>()=]{{1,300}}\.{_EST})(?![\w.])")
_LO_RISCRIVE = re.compile(r">>?\s*\Z|\b(?:set-content|add-content|out-file|del|rm|remove-item|move-item|mv|ren|rename-item|clear-content|truncate|tee)\b[^|;&>\n]{0,300}\Z")
_CI_COPIA = re.compile(r"\b(?:cp|copy|copy-item|xcopy)\b[^|;&>\n]{1,300}\Z")


def _strada(p: str) -> str:
    return re.sub(r"\A(?:\./)+", "", liscio(str(p or "")).replace("\\", "/").strip())


def _tocca(comando: str) -> dict[str, bool]:
    """{file che questo comando riscrive o toglie: se c'e' gia' di sicuro}."""
    c, fuori = liscio(comando[:4000]), {}
    for m in list(_NEL_COMANDO.finditer(c))[:40]:
        davanti, dopo = c[max(0, m.start() - 320):m.start()], c[m.end():m.end() + 40]
        if _LO_RISCRIVE.search(davanti) or _CI_COPIA.search(davanti) and re.match(r"[\"']?\s*(?:-\w+\s*){0,3}(?:\Z|[|;&\n])", dopo):   # «cp nuovo.csv prezzi.csv»: riscrive l'ultimo
            strada = _strada(m[1] or m[2] or m[3])
            fuori[strada] = fuori.get(strada, False) or bool(re.search(r"\b(?:del|rm|remove-item|move-item|mv|ren|rename-item|clear-content|truncate)\b[^|;&>\n]{0,300}\Z", davanti))
    return fuori


def nel_progetto(stato: dict, nome: str, percorso: str, a: dict, intera) -> str:
    """In Jack Code: «prezzi.csv non toccarlo». Solo se il file l'ha chiamato per nome, ed esiste gia'."""
    if nome not in ("scrivi_file", "modifica_file", "elimina_file", "esegui_comando"):
        return ""
    chiesto = _valgono(stato, intera)
    if "." not in chiesto or not (toccati := _tocca(str(a.get("comando") or "")) if nome == "esegui_comando" else {_strada(percorso): nome != "scrivi_file"}):
        return ""
    cartelle = {_corto(_strada(m[1]) + re.match(r"[\w-]+\.\w+", liscio(chiesto)[m.end():])[0]): _strada(m[1]) for m in list(_CON_CARTELLA.finditer(liscio(chiesto)[:8000]))[:40]}   # «dati/prezzi.csv»
    no = [x for x in vietati(_CON_CARTELLA.sub("", liscio(chiesto)[:8000]), [x for x in toccati if re.search(rf"\.{_EST}\Z", x)]) if "." in x[0] and not x[0].startswith(".")]
    if not no:
        return ""
    nuovi = {_corto(x) for x in stato.get("programmi_nuovi") or ()}
    for tipo, _di, frase in no:
        for strada in toccati:
            corto, dove = _corto(strada), strada.rpartition("/")[0]
            if corto != tipo or corto in nuovi:
                continue
            if tipo in cartelle and dove and not f"{strada}".endswith(cartelle[tipo] + tipo):   # parlava di quello in un'altra cartella
                continue
            if dove and tipo not in cartelle and not toccati[strada] and not _gia_visto(stato, strada):   # «uscita/prezzi.csv», che nasce adesso
                continue
            firma, detti = json.dumps([nome, percorso, a], sort_keys=True, default=str, ensure_ascii=False), stato.setdefault("non_toccarlo_detti", {})
            if not detti.get(firma) and len(detti) < 6:
                detti[firma] = True
                return (f"NON FATTO: l'utente ha scritto «{frase}». «{tipo}» resta com'e': quello che serve cambialo negli altri file, e se cosi' non si puo' fare diglielo nella risposta. "
                        "Solo se sei sicuro che parla d'altro, richiamala uguale e si fa.")
    return ""


def _gia_visto(stato: dict, strada: str) -> bool:
    """Quel file c'e' gia': l'ha letto, o la cartella guardata lo nomina."""
    from . import file_di_code
    corto = strada.rpartition("/")[2]
    for n, a, esito in file_di_code._passi(stato)[-60:]:
        p = _strada(a.get("percorso"))
        if n.startswith(("leggi_file", "modifica_file")) and p and (p == strada or p.endswith("/" + strada) or strada.endswith("/" + p)) and not esito.startswith("Errore"):
            return True
        if n.startswith(("elenca_", "cerca_")) and (strada in _strada(esito[:60_000]) or corto in _strada(esito[:60_000]) and p and strada.rpartition("/")[0].endswith(p)):
            return True
    return False


def fermo(stato: dict, azione: str, a: dict, intera) -> str:
    """Il rifiuto. "" = puo'."""
    if azione not in _CAMBIA and not (azione == "foglio" and a.get("che") not in (None, "", "guarda")) or a.get("nuovo_nome") and azione != "rinomina":
        return ""
    if azione == "sposta" and any(n == "pc_file_cambia" and all(x.get(k) == a.get(k) for k in ("azione", "file", "in")) for n, x in stato.get("fatte_dall_app") or ()):   # l'AI l'ha spostato lo stesso, e l'app lo rimette dov'era
        return ""
    file = _file_di(stato)
    valgono = _valgono(stato, intera)
    no = vietati(valgono, file)
    if "mai" in str(stato.get("messages") or "")[:400_000] and (sempre := _per_sempre(stato, file)):
        vuole = _ordini(_Detto(valgono, file))
        no += [x for x in sempre if not any(_stessa_cosa(x[0], x[1].split(), t, q) for t, q in vuole)]
    if not no:
        return ""
    nuovi = {_corto(x.get("file")) for x in stato.get("scritti_davvero") or () if isinstance(x, dict) and x.get("nuovo")} | {_corto(x) for chi in ("copie_fatte", "versioni_nuove") for x in (stato.get(chi) or {}).values()}
    nomi = {}
    for f in file:
        nomi[_corto(f)] = nomi[_corto(f).rpartition(".")[0]] = f
    vuole, quanti_fogli = _ordini(_Detto(valgono, file)), sum(1 for f in {_corto(f) for f in file} if f.endswith(_FOGLI))
    for uno in (a.get("file") if isinstance(a.get("file"), list) else [a.get("file") or a.get("percorso")])[:40]:
        corto = _corto(uno)
        vero = _corto(nomi.get(corto, uno))
        if not corto or vero in nuovi or corto in nuovi or azione in ("scrivi", "scrivi_file") and vero not in {_corto(f) for f in file} or "(versione nuova)" in vero:
            continue
        if any(("." in t and t == vero) or q and _e_lui(vero, t, " ".join(q)) for t, q in vuole):   # «…e scrivili in presenze.xlsx»: li' l'ha chiesto lui
            continue
        for tipo, di, frase in no:
            if not _e_lui(vero, tipo, di) or tipo == "fogli" and not di and quanti_fogli < 2 and re.search(r"\b(?:i|nei|dei|quei|questi) fogli\b", frase):   # «i fogli che ci sono gia'», con un Excel solo: sono le sue linguette
                continue
            firma, detti = json.dumps([azione, a], sort_keys=True, default=str, ensure_ascii=False), stato.setdefault("non_toccarlo_detti", {})
            if detti.get(firma) or len(detti) >= 6:
                break
            detti[firma] = True
            return (f"NON FATTO: l'utente ha scritto «{frase}». Se parla di «{re.split(r'[\\/]', str(uno))[-1]}», li' non si cambia niente: fai lo stesso il resto del lavoro, e se li' dentro c'e' qualcosa di non aggiornato "
                    "diglielo nella risposta, lo sistema lui. Solo se sei sicuro che parla d'altro (un altro file, un pezzo solo) e che questa modifica l'ha chiesta lui, richiamala uguale e si fa.")
    return ""
