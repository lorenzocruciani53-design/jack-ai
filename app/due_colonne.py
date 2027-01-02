"""«Riempi la colonna «Dovevano esserci», e alla fine dimmi quali macchinette non tornano»: due colonne di un foglio le confronta il programma, riga per riga (26/12/2026).

Un'AI vera aveva riempito la colonna, e il confronto l'ha fatto a mente: «Cartiera 112,20 diverso da 113,30», «Stazione 138,00 diverso da 138,50», «Mercato e Municipio tornano». Cartiera e Stazione erano uguali, e il Mercato no. In piu' i
due totali erano uguali, perche' i 10 euro che mancavano da una parte avanzavano dall'altra: da li' a «tornano tutte» il passo e' breve.
- vuole():   chiede un confronto? «quali non tornano», «dove non coincidono», «chi ha versato meno della quota», «which ones don't match»;
- dopo():    il foglio e' stato riempito, da chiunque: si rilegge, e le due colonne si confrontano saltando il Totale e le caselle vuote. L'elenco va nell'esito, sotto gli occhi dell'AI;
- a_mente(): nella risposta un nome sta dalla parte sbagliata, o manca, o ha accanto un numero che nel foglio non c'e' (fine_lavoro.py la rimanda indietro una volta);
- verita():  lo ridice sbagliato: l'elenco giusto si mette in fondo.
Un confronto sbagliato dato per certo e' peggio di nessun confronto. Si parla solo quando le colonne sono proprio due, misurano la stessa cosa (soldi con soldi, pezzi con pezzi) e ogni riga ha un nome suo; in tutti gli altri casi
il confronto lo fa l'AI, come prima. Solo regole, in sei lingue. Sta sul server: vale per ogni computer, anche coi programmi gia' installati."""
from __future__ import annotations

import base64
import contextlib
import datetime
import re

from . import argini, azioni_pc, per_codice, pronti_fogli, somme, ufficio
from .quale_riga import liscio

_I = re.IGNORECASE
RIGHE, NOMI, TANTE = 1500, 400, 15   # oltre TANTE righe diverse non si pretende che le dica tutte

# ------------------------------------------------------------------ che cosa chiede (il testo e' gia' senza accenti e minuscolo)

_P = r"(?:[\w'-]{1,24}+ )"
# «Quando tornano i ragazzi», «torna a casa»: non sono conti.
_TORNA = r"torn(?:a|ano|i|ino|asse|assero|ava|avano|era|eranno|erebbe|erebbero)\b(?! (?:piu |poi |mai |tutti )?(?:a (?:casa|scuola|lavorare|prender\w*|trovar\w*)|al lavoro|in (?:ufficio|sede|classe|italia|citta|treno|pullman|autobus|aereo)|indietro|domani|stasera|dall[ae] |dal |prima|entro)\b)"
_DIVERSE = re.compile(
    rf"\bnon {_P}{{0,2}}?{_TORNA}|\bcont[oi] {_P}{{0,3}}?{_TORNA}|\b(?:se|cosa|quali|quale|dove|quanti|quante) {_P}{{0,4}}?{_TORNA}|\bche {_P}{{0,3}}?torn(?:i|ino|asse|assero)\b|\btutt[oiae] {_P}{{0,2}}?{_TORNA}|\btorna(?:no)? (?:tutt[oiae]|i conti|il conto|il totale|la cassa|le somme)\b|\bfa\w{{0,2}} tornare\b"
    rf"|\bcoincid\w+|\b(?:non|se|quali|quale|dove|chi) {_P}{{0,4}}?corrispond(?:e|ono|a|ano|esse|essero|eva|evano)\b|\bche {_P}{{0,3}}?corrispond(?:a|ano|esse|essero)\b|\bquadr(?:a|ano|ino|are|asse|assero|ava|avano)\b|\bcombaci\w+"
    rf"|\bdiscrepan\w+|\bdiscordan\w+|\bscostament\w+|\bammanc\w+|\bincongruen\w+|\bdifferenze\b|\b(?:dove|se|quale|quali|chi|che) {_P}{{0,4}}?differenza\b"
    rf"|\b(?:dove|(?<!anche )se|quale|quali|chi) {_P}{{0,6}}?(?:divers[aeio]|ugual[ei])\b|\bquell[eio] (?:che (?:sono |risultano )?)?(?:divers[aeio]|ugual[ei])\b|\bche {_P}{{0,3}}?siano (?:divers[aei]|uguali)\b"
    rf"|\b(?:do|does|did|don'?t|doesn'?t|didn'?t|not|which|whether|if|that|where) {_P}{{0,4}}?(?:match\w*|tall(?:y|ies)|adds? up|agree|reconcil\w+|line up|differs?|different|equal|the same|off)\b|\bmismatch\w*|\bdiscrepanc\w+|\bdifferences\b|\bany difference\b"
    rf"|\b(?:nicht|ob|wo|welche\w?|was|dass) {_P}{{0,4}}?(?:uberein\w*|stimm\w+|gleich|pass(?:t|en))\b|\bstimm\w+ {_P}{{0,3}}?nicht\b|\babweich\w*|\bunterschied\w*|\bdifferenzen\b"
    rf"|\b(?:ne|si|ou) {_P}{{0,3}}?(?:correspond\w*|coincid\w*|colle\w{{0,2}}|tombe\w{{0,2}} juste)\b|\becarts?\b|\bles differences\b"
    rf"|\b(?:no|si|donde|cuales) {_P}{{0,3}}?(?:coincid\w+|cuadra\w*|concuerda\w*|casan)\b|\bdescuadr\w+|\bdiferencias\b"
    rf"|\b(?:nao|se|onde|quais) {_P}{{0,3}}?(?:bate\w{{0,2}}|conferem?|coincid\w+|corresponde\w{{0,2}})\b|\bdivergenci\w+|\bdiferencas\b")
_DOVUTO = r"(?:dovut|previst|pattuit|concordat|ordinat|richiest|preventiv|contratt|quot|budget|minim|scort|attes|necessari)\w*"
_MENO = re.compile(
    rf"\bmeno (?:di quant\w*|di quell\w*|(?:del|dell[ao']|di) ?{_P}{{0,1}}?{_DOVUTO})|\b(?:pagat[oaie]|versat[oaie]|dato|consegnat[oaie]|ricevut[oaie]|incassat[oaie]|lavorat[oaie]|raccolt[oaie]|reso) (?:di )?meno\b(?= ?(?:$|[.,;:!?)]|d[ei]|rispetto|e\b))(?! di \d)|\bsotto (?:la |il |le |i |alla |al )?{_P}{{0,1}}?{_DOVUTO}"
    r"|\bnon (?:ha|hanno|abbia|abbiano) (?:ancora )?(?:pagato|versato|dato|saldato|consegnato) (?:tutt[oaie]|per intero|l'intera)\b|\b(?:deve|devono|debba|debbano) ancora (?:dar|pagar|versar|saldar|consegnar|portar)\w*|\b(?:mi|ci) (?:deve|devono) ancora\b|\bin (?:arretrato|difetto)\b"
    r"|\b(?:less|fewer) than (?!\d)|\bunder ?paid\b|\bpaid (?:too little|less)\b|\bstill owes?\b|\b(?:below|under) (?:the |their )?(?:minimum|target|quota|budget|limit|reorder)\b|\bcom(?:e|es|ing) up short\b|\bis short\b|\bare short\b"
    r"|\bweniger als (?!\d)|\bzu wenig\b|\bmoins que\b|\bpas assez\b|\bdoi(?:t|vent) encore\b|\bmenos (?:de lo|que|do que)\b|\btodavia deben?\b|\bdeben? todavia\b|\bainda dev\w+\b")
_PIU = re.compile(
    rf"\bpiu (?:di quant\w*|di quell\w*|(?:del|dell[ao']|di) ?{_P}{{0,1}}?{_DOVUTO})|\b(?:pagat[oaie]|versat[oaie]|dato|consegnat[oaie]|ricevut[oaie]|incassat[oaie]|lavorat[oaie]|speso) (?:di )?(?:piu|troppo)\b(?= ?(?:$|[.,;:!?)]|d[ei]|rispetto|e\b))(?! di \d)|\b(?:sopra|oltre|fuori) (?:la |il |le |i |alla |al |dal )?(?:{_DOVUTO}|limite\b|massim\w+|soglia\b|tetto\b)"
    r"|\bsfor(?:a|ano|ato|ata|ati|ate)\b|\bsuper(?:a|ano|ato|ata|ati|ate) (?:il|la|i|le|lo) (?:limite|budget|previsto|preventivo|massimo|tetto|soglia|quota)\b"
    r"|\bmore than (?!\d)|\bover ?paid\b|\bover (?:the |their )?(?:budget|limit|target|quota)\b|\bexceed\w*|\bmehr als (?!\d)|\bzu viel\b|\bplus que\b|\ben trop\b|\bdepass\w+|\bmas (?:de lo|que)\b|\bde mas\b|\bmais do que\b")
_FORSE = re.compile(r"\bconfront\w*|\bparagon\w*|\bcontroll\w*|\bverific\w*|\bmanca\w*|\bin (?:piu|meno)\b|\bdi (?:troppo|piu|meno)\b|\bavanza\w*|\bdifferenza\b|\bugual[ei]\b|\bcompar\w*|\bcheck\w*|\bmissing\b|\bdifference\b|\bvergleich\w*|\bfehl\w*|\bmanqu\w*|\bfalta\w*|\bdiferenc\w*")


def _piatto(chiesto) -> str:
    return " ".join(liscio(str(chiesto or "")[:6000]).replace("«", " ").replace("»", " ").replace('"', " ").split()) if isinstance(chiesto, str) else ""


def vuole(chiesto) -> str:
    """«diverse»: quali righe non tornano. «meno», «piu»: solo quelle da una parte («chi ha versato meno della quota»). «forse»: parla di un confronto, e non si sa quale. "" = niente."""
    t = _piatto(chiesto)
    if _DIVERSE.search(t):
        return "diverse"
    meno, piu = bool(_MENO.search(t)), bool(_PIU.search(t))
    return "diverse" if meno and piu else "meno" if meno else "piu" if piu else "forse" if _FORSE.search(t) else ""


# ------------------------------------------------------------------ il foglio, coi numeri veri

def _e_un_numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _letture(v) -> tuple[float, ...]:
    """I numeri che puo' voler dire una casella: 112.2 uno; «1.250» scritto come testo due (mille e due, o uno e un quarto); () = non e' un numero."""
    if _e_un_numero(v):
        return (float(v),)
    if not isinstance(v, str) or len(v) > 24 or not re.search(r"\d", v):
        return ()
    return per_codice._letture(re.sub(r"(?i)\s?(?:€|\beuro?\b|\$|£)\s?", "", v).strip())[0]


def _scritto(v) -> str:
    """Una casella come si dice: una data «3/12/2026», un numero senza code."""
    if isinstance(v, (datetime.date, datetime.datetime)):
        return f"{v.day}/{v.month}/{v.year}"
    return str(int(v)) if isinstance(v, float) and v == int(v) else " ".join(str(v if v is not None else "").split())


def tabelle(dati: bytes) -> list[tuple[str, list[str], list[list]]]:
    """[(foglio, i nomi delle colonne, le righe)] coi valori al loro posto. Un foglio lunghissimo, o letto a meta', non c'e': il confronto sarebbe quello di un pezzo."""
    fuori, tagli = [], []
    for nome, righe in ufficio.fogli_excel(dati, colonne=60, tagliato=lambda: tagli.append(nome)):
        teste, corpo, quante, coi_numeri = [], [], 0, False
        for r in righe:   # vanno scorse tutte, prima di passare al foglio dopo
            quante += 1
            if quante > RIGHE:
                continue
            if not coi_numeri and not any(_e_un_numero(v) for v in r) and ufficio._e_una_testata(r):
                teste.append((sum(v is not None for v in r), -quante, r))
            coi_numeri = coi_numeri or any(_e_un_numero(v) for v in r)
            corpo.append((quante, r))
        if teste and quante <= RIGHE and nome not in tagli:
            _n, dove, testa = max(teste, key=lambda x: x[:2])   # sopra puo' esserci un titolo, e sotto una riga ancora senza numeri: le intestazioni sono la riga piu' piena
            fuori.append((nome, [_scritto(v) for v in testa], [[*r, *([None] * (len(testa) - len(r)))][:len(testa)] for n, r in corpo if n > -dove]))
    return fuori


# Una colonna di questi numeri non si confronta con un'altra: codici, anni, telefoni, eta', la differenza stessa.
_NON_MISURA = re.compile(r"(?:n|nr|num|numero|id|cod|codice|code|#|rig[ah]e?|row|anno|year|jahr|annee|ano|cap|zip|tel\w*|cell\w*|phone|matricola|tessera|lotto|giorno|day|tag|jour|dia|mese|month|p\.? ?iva|partita iva|et[aà]|age|progressiv\w*|posizione|camera|stanza|tavolo|interno|unita|piano|scala)\b[.°º]? ?\w{0,12}"
                         r"|.{0,20}\b(?:differen\w+|diff|scart[oi]|scostament\w+|delta|ammanc\w+|resto|saldo|unterschied|abweichung|ecart|diferen\w+)\b.{0,20}", _I)
_FATTURATO = re.compile(r"fatturat|venduto|incasso\b|incassi\b|registrator|scontrini|dichiarat|invoiced|billed")   # non dice «previsto», ma e' con quello che si confronta il resto
_ATTESO = re.compile(r"dov(?:ev|ut|reb)|previst|attes|\bda (?:pagare|incassare|versare|consegnare|ricevere|avere|fare)|ordinat|richiest|teoric|preventiv|budget|pattuit|concordat|\bquot|contratt|minim|scorta|limite|massim|expected|planned|ordered|\bdue\b|owed|target|\bsoll|erwartet|bestellt|geplant|attendu|prevu|"
                     r"command|esperad|debid|pedid|devid|encomend")
_VERO = re.compile(r"trovat|pagat|versat|incassat|arrivat|ricevut|consegnat|contat|effettiv|real[ei]?\b|fisic|spes[oa]\b|consuntiv|fatt[eoia]\b|lavorat|giacenz|rimanenz|rimast|vendut|c'er|found|paid|received|delivered|actual|counted|spent|worked|\bist\b|bezahlt|geliefert|gezahlt|erhalten|recu|paye|livre|reel|"
                   r"pagado|recibid|contad|pago|recebid|entreg")
_MISURE = (("soldi", re.compile(r"\bsold[io]\b|prezz|cost[oi]|import|euro|€|incass|spes[aeo]|pagat|versat|dovut|quot[ae]|tariff|fattur|canon|price|amount|paid|owed|budget|preis|betrag|bezahlt|prix|montant|paye|preci|pagad|importe|valor|preco")),
           ("pezzi", re.compile(r"quantit|q\.? ?ta\b|pezz|colli\b|ordinat|arrivat|consegnat|giacenz|scort|rimanenz|qty|quantity|stock|units|ordered|delivered|menge|anzahl|geliefert|bestellt|cantidad|livre|quantidade")),
           ("ore", re.compile(r"\bor[ae]\b|\bhours?\b|\bstunden\b|\bheures?\b|\bhoras?\b")), ("km", re.compile(r"\bkm\b|chilometr|\bmiles?\b|contachilometri")), ("kg", re.compile(r"\bkg\b|\bpeso\b|weight|gewicht|poids")),
           ("percento", re.compile(r"%|percent")), ("gradi", re.compile(r"temperatur|gradi\b")))


def _misura(nome: str) -> set[str]:
    t = liscio(nome)
    return {k for k, r in _MISURE if r.search(t)}


def _coppia(tavola, i: int, j: int, soldi: bool = False) -> dict | None:
    """Le due colonne riga per riga: {"diverse", "uguali", "vuote", "somme", "dubbio"}. None = c'e' una riga che non si capisce."""
    _foglio, testa, righe = tavola
    # sotto alla tabella ce ne puo' essere un'altra: i suoi nomi di colonna sono parole, proprio dove qui ci sono i numeri
    for n, r in enumerate(righe):
        if all(isinstance(r[k], str) and not _letture(r[k]) and re.search(r"[^\W\d_]{2}", r[k]) for k in (i, j)):
            if any(_letture(x[i]) and _letture(x[j]) for x in righe[n + 1:]):
                return None
            righe = righe[:n]
            break
    tutte, somme_, ultime = [], [0.0, 0.0], 0
    for n, r in enumerate(righe):
        a, b = _letture(r[i]), _letture(r[j])
        if not a and not b:
            continue
        if any(isinstance(v, str) and somme._DI_TOTALE.match(liscio(v)) for k, v in enumerate(r) if k not in (i, j)):
            continue
        if len(a) > 1 or len(b) > 1 or a and b and a[0] != b[0] and any(isinstance(v, (str, float)) and re.fullmatch(r"\d{1,3}[.,]\d{3}", str(v).strip()) and abs(x * 1000 - y) < 0.01 for v, x, y in ((r[i], a[0], b[0]), (r[j], b[0], a[0]))):
            return None   # «1.250»: un chilo e un quarto, o milleduecentocinquanta
        tutte.append((r, a[0] if a else None, b[0] if b else None))
        ultime = n
    if not tutte:
        return None
    nomi = _nomi([r for r, _a, _b in tutte], testa, {i, j})
    if nomi is None:
        return None
    if (not nomi[-1] and ultime == len(righe) - 1 or _in_tutto(tutte, i, j)) and len(tutte) > 2:   # l'ultima riga, coi numeri e senza un nome: e' il totale. Come «In tutto | 62 | 60», un nome che somme.py non conosce
        tutte, nomi = tutte[:-1], nomi[:-1]
    if any(not n for n in nomi) or len({liscio(n) for n in nomi}) != len(nomi):
        return None
    interi, di_soldi = [x for _r, a, b in tutte for x in (a, b) if x is not None], soldi or "soldi" in _misura(testa[i]) | _misura(testa[j])
    vicino = 0.0051 if all(abs(x * 100 - round(x * 100)) < 1e-6 for _r, a, b in tutte for x in ((a if a is not None else 0),)) or all(abs(x * 100 - round(x * 100)) < 1e-6 for _r, a, b in tutte for x in ((b if b is not None else 0),)) else 0.0005
    # "dubbio": la coppia resta fra quelle da scegliere, ma se e' lei non si dice niente (_le_due). Due elenchi affiancati; e 1,005 kg e 1 kg: un arrotondamento, o cinque grammi in piu'? Coi soldi meno di un centesimo non esiste; col resto non si sa
    dubbio = _affiancati(tutte, testa, i, j) or not di_soldi and any(a is not None and b is not None and 0.0005 <= abs(a - b) < vicino for _r, a, b in tutte)
    fuori = {"diverse": [], "uguali": [], "vuote": [], "decimali": 2 if any(x != int(x) for x in interi) and (di_soldi or any(abs(x * 10 - round(x * 10)) > 1e-6 for x in interi)) else 0}
    for nome, (_r, a, b) in zip(nomi, tutte):
        if a is None or b is None:
            fuori["vuote"].append((nome, a, b))
            continue
        fuori["diverse" if abs(a - b) >= vicino else "uguali"].append((nome, a, b))
        somme_[0] += a
        somme_[1] += b
    return {**fuori, "somme": somme_, "dubbio": dubbio}


# «In tutto», «Complessivo», «Pezzi totali»: un totale che somme._DI_TOTALE non prende, perche' non comincia con «Totale».
_IN_TUTTO = re.compile(r"\b(?:tot|total[ei]?|totaux|tutt[oi]|complessiv[oaie]|insieme|somm[ae]|sum|summe|suma|soma|overall|altogether|gesamt\w{0,12}|insgesamt|zusammen|tout|todo)\b")


def _in_tutto(tutte: list[tuple], i: int, j: int) -> bool:
    """L'ultima riga e' il totale: lo dice il suo nome, e i suoi numeri sono la somma di quelli sopra. Il nome da solo non basta («Tutto per la casa» e' un cliente), e nemmeno i numeri: un articolo puo' valere quanto gli altri messi insieme."""
    r, *suoi = tutte[-1]
    return (any(isinstance(v, str) and _IN_TUTTO.search(liscio(v[:80])) for k, v in enumerate(r) if k not in (i, j))
            and all(x is None or abs(x - sum(t[n] for t in tutte[:-1] if t[n] is not None)) < 0.01 for n, x in enumerate(suoi, 1)))


# Il nome della seconda colonna di nomi dice se comincia un altro elenco («Articolo | Ordinati | Articolo | Arrivati», «Ordinato | Ordinati | Arrivato | Arrivati», o niente) o se racconta della stessa riga:
# «Sostituto», «Avversario», «Presentato da», «Categoria», «Urgente», «A». Senza guardarlo, sette tabelle normali su dieci non venivano piu' confrontate (27/12/2026).
_LE_COSE = re.compile(r"(?:articol|prodott|nom[ei]\b|nominativ|client|voc[ei]\b|descrizion|merc[ei]|material|oggett|ricamb|pezz[oi]\b|soci[oa]?\b|person|dipendent|macchin|codic|cod\b|item|product|name|artikel|produit|producto|produto|articul)")


_DA_UNA_PARTE = re.compile(r"(?:ordinat|arrivat|consegnat|ricevut|previst|trovat|attes[oai]|spedit|richiest|fatturat|ordered|received|delivered|bestellt|geliefert)")   # «Ordinato | … | Arrivato», coi nomi sotto a tutti e due
_SIGLA = re.compile(r"(?:codic|cod\b|sigl|matricol|sku\b|code\b)")


def _un_altro_elenco(testa: list[str], k: int, h: int, i: int, j: int) -> int:
    """0 = no. 2 = si', e lo dice il suo nome: anche coi nomi scritti in un altro modo («Dadi M8») sono due elenchi. 1 = forse: decidono i nomi."""
    una, altra = liscio(testa[k]), liscio(testa[h])
    if altra and una == altra or una != altra and _DA_UNA_PARTE.match(una) and _DA_UNA_PARTE.match(altra) or _SIGLA.match(una) and _SIGLA.match(altra) or any(len(altra) > 4 and liscio(testa[n])[:max(4, len(altra) - 2)] == altra[:max(4, len(altra) - 2)] for n in (i, j)):
        return 2
    return int(not altra or "cognome" not in una and bool(_LE_COSE.match(una) and _LE_COSE.match(altra)))   # «Arrivato» accanto ad «Arrivati»


def _affiancati(tutte: list[tuple], testa: list[str], i: int, j: int) -> bool:
    """Due elenchi uno accanto all'altro («Ordinato | Ordinati |  | Arrivato | Arrivati»): ogni numero ha accanto il suo nome, e riga per riga i nomi delle due parti non sono gli stessi (27/12/2026).
    Si vede da un nome che sta in tutte e due le colonne, o dalla colonna vuota che le separa. Cognome e nome, partenza e arrivo stanno dalla stessa parte dei numeri: quella e' una tabella sola.
    E «Presentato da», fra i due numeri, non e' un elenco: qualcuno non ce l'ha."""
    (lo, hi), righe = sorted((i, j)), [r for r, _a, _b in tutte]
    pieni = [x[1 + (i, j).index(hi)] is not None for x in tutte]   # le righe che hanno il secondo numero

    def nomi(colonne) -> dict[int, list[str]]:
        """Le prime colonne di parole fra queste, coi nomi lisci riga per riga. «12 pz» e' un numero, non un nome."""
        fuori = {}
        for k in colonne:
            if len(fuori) < 4 and any(nn := [liscio(_scritto(v)) if (v := r[k]) not in (None, "") and _SIGLA.match(liscio(testa[k])) or isinstance(v, str) and re.search(r"[^\W\d_]{2}", v) and (v[:1].isalpha() or not _letture(v)) else "" for r in righe]):
                fuori[k] = nn
        return fuori

    dentro, prima, dopo_ = nomi(range(lo + 1, hi)), nomi(range(lo - 1, -1, -1)), nomi(range(hi + 1, len(testa)))
    if any(_un_altro_elenco(testa, k, h, i, j) == 2 and any(x and y and x != y for x, y in zip(a, b)) for k, a in prima.items() for h, b in dopo_.items()):   # a specchio: «Ordinato | Ordinati | Arrivati | Arrivato»
        return True
    if not dentro:   # fra i due numeri non c'e' una colonna di nomi: e' una tabella sola
        return False
    for (k, a), (h, b) in [*((x, y) for x in prima.items() for y in dentro.items()), *((x, y) for x in dentro.items() for y in dopo_.items())]:   # nome, numero, nome, numero; o numero, nome, numero, nome
        comuni = set(a) & set(b) - {""}
        staccati = any(not testa[x] and all(r[x] in (None, "") for r in righe) for x in range(max(k, lo) + 1, min(h, hi)))
        if (quanto := _un_altro_elenco(testa, k, h, i, j)) == 2 and any(x and y and x != y for x, y in zip(a, b)):
            return True
        if quanto and all(y for y, c_e in zip(b, pieni) if c_e) and any(x != y and (x in comuni or y in comuni or x and y and (comuni or staccati)) for x, y in zip(a, b)):
            return True
    return False


def _nomi(righe: list[list], testa: list[str], esclusi: set[int]) -> list[str] | None:
    """Come si chiama ogni riga: la prima colonna di parole tutte diverse; o due insieme («Rossi 3/12/2026»); o, se di parole non ce n'e', la prima colonna. None = ce ne sono due uguali."""
    libere = [k for k in range(len(testa)) if k not in esclusi]
    di_parole = [k for k in libere if sum(isinstance(r[k], str) and bool(re.search(r"[^\W\d_]{2}", r[k])) for r in righe) >= 0.7 * len(righe)]
    diversi = lambda nn: len({liscio(n) for n in nn if n}) == sum(map(bool, nn)) and sum(map(bool, nn)) >= len(nn) - 1  # noqa: E731
    for k in di_parole:
        if diversi(nn := [_scritto(r[k])[:80] for r in righe]):
            return nn
    for k in di_parole[:2]:
        for altra in [x for x in libere if x != k][:4]:
            nn = [" ".join(x for x in (_scritto(r[k])[:60], _scritto(r[altra])[:30]) if x) for r in righe]
            if diversi(nn):
                return nn
    if not di_parole and libere and diversi(nn := [_scritto(r[libere[0]])[:60] for r in righe]):
        return nn
    return None


# ------------------------------------------------------------------ quali due colonne

def _radici(x) -> set[str]:
    return pronti_fogli._radici(x)


def _quale(nome, testa: list[str]) -> int | None:
    """La colonna detta in una chiamata: col suo nome, con la sua lettera, o con un pezzo di nome che ha solo lei."""
    n = liscio(str(nome)).strip(" :")
    if not n:
        return None
    lisce = [liscio(t).strip(" :") for t in testa]
    if n in lisce:
        return lisce.index(n)
    if re.fullmatch(r"[A-Za-z]{1,2}", str(nome).strip()):
        k = ufficio._colonna(str(nome).strip().upper()) - 1
        return k if 0 <= k < len(testa) else None
    simili = [k for k, t in enumerate(lisce) if t and len(n) >= 4 and (n in t or len(t) >= 4 and t in n)]
    return simili[0] if len(simili) == 1 else None


def _scritte(a: dict, detto: str, testa: list[str]) -> list[int]:
    """Le colonne che la chiamata ha toccato: quelle che nomina, e quelle che racconta il PC («- riga 3, Dovevano esserci: «213»»)."""
    nomi = re.findall(r"(?m)^- riga \d{1,7}, ([^\n:«]{1,80}): ", str(detto or "")[:20_000])
    nomi = nomi or [a[k] for k in ("colonna", "nome_colonna") if isinstance(a.get(k), str)] or [k for r in (a.get("righe") if isinstance(a.get("righe"), list) else [])[:200] if isinstance(r, dict) for k in r]
    return list(dict.fromkeys(k for n in dict.fromkeys(map(str, nomi)) if (k := _quale(n, testa)) is not None))


def _stessa_misura(tavola, i: int, j: int, c: dict, dette: set[int]) -> int:
    """Quanto si e' sicuri che le due colonne vadano confrontate: 0 per niente, 1 si', 2 di certo («Ordinati» e «Arrivati», o quasi tutte le righe uguali)."""
    testa, tutte = tavola[1], c["diverse"] + c["uguali"]
    mi, mj, ti, tj = _misura(testa[i]), _misura(testa[j]), liscio(testa[i]), liscio(testa[j])
    if mi and mj and not mi & mj:   # il prezzo e la quantita'
        return 0
    opposte = bool(_ATTESO.search(ti)) and bool(_VERO.search(tj)) and not _ATTESO.search(tj) or bool(_ATTESO.search(tj)) and bool(_VERO.search(ti)) and not _ATTESO.search(ti)
    uguali = len(c["uguali"]) / len(tutte)
    vicine = sum(a == b or a * b > 0 and 0.5 <= a / b <= 2 for _n, a, b in tutte) / len(tutte)
    if len(tutte) >= 2 and (opposte and (uguali or vicine >= 0.5) or uguali >= 0.5):
        return 2
    return 1 if opposte or len(tutte) >= 3 and uguali >= 0.3 or len(tutte) >= 2 and vicine >= 0.8 and {i, j} <= dette else 0


def _le_due(tavola, scritte: list[int], chiesto: str) -> dict | None:
    """Il confronto fra le due colonne giuste, o None se non si sa quali sono."""
    _foglio, testa, righe = tavola
    numeriche = []
    for k, t in enumerate(testa):
        if not t or _NON_MISURA.fullmatch(liscio(t).strip(" :.")):
            continue
        piene = [r[k] for r in righe if r[k] is not None and r[k] != ""]
        in_fila = len(piene) >= 3 and all(_e_un_numero(v) for v in piene) and all(b - a == 1 for a, b in zip(piene, piene[1:]))   # 1, 2, 3, 4: il numero della riga
        if sum(bool(_letture(v)) for v in piene) >= max(1, 0.6 * len(piene)) and (k in scritte or not in_fila):
            numeriche.append(k)
    toccate, sue = [k for k in scritte if k in numeriche], _radici(chiesto)
    if len(numeriche) < 2 or scritte and not toccate or any(k in scritte and re.search(r"differen|diff\b|scart|delta", liscio(testa[k])) for k in range(len(testa))):
        return None
    dette = {k for k in numeriche if (r := _radici(testa[k])) and r <= sue}
    if len(toccate) == 2:
        coppie = [tuple(toccate)]
    elif len(toccate) == 1:
        altre = [k for k in numeriche if k != toccate[0]]
        nominate = [k for k in altre if k in dette]
        coppie = [(toccate[0], k) for k in (nominate if len(nominate) == 1 else altre)]
        dette = dette | {toccate[0]}
    else:
        coppie = [tuple(sorted(dette))] if len(dette) == 2 else [(i, j) for n, i in enumerate(numeriche) for j in numeriche[n + 1:]] if len(numeriche) <= 5 else []
    buone = []
    for i, j in coppie:
        if (c := _coppia(tavola, i, j, "soldi" in _misura(chiesto))) and c["diverse"] + c["uguali"] and (sicuro := _stessa_misura(tavola, i, j, c, dette)):
            buone.append((sicuro, i, j, c))
    if len(buone) > 1:   # «Ordinati», «Prezzo», «Arrivati»: quella che va con lei e' una sola, e con le altre non c'entra
        pari = lambda c: len(c["uguali"]) / len(c["uguali"] + c["diverse"])  # noqa: E731
        certe = [x for x in buone if x[0] == 2]
        buone = certe if len(certe) == 1 and all(pari(x[3]) <= 0.2 for x in buone if x is not certe[0]) else []
    if len(buone) != 1:
        return None
    sicuro, i, j, c = buone[0]
    if c.pop("dubbio"):   # la coppia e' questa, ma riga per riga non si sa leggere: meglio niente
        return None
    ai, aj = ((2 if _ATTESO.search(t) else 1 if _FATTURATO.search(t) else -1 if _VERO.search(t) else 0) for t in (liscio(testa[i]), liscio(testa[j])))
    if ai > aj or ai == aj and i > j:   # prima quello che c'e', poi quello che doveva esserci; se non si sa, come stanno nel foglio
        i, j = j, i
        c = {**c, **{k: [(n, b, a) for n, a, b in c[k]] for k in ("diverse", "uguali", "vuote")}, "somme": c["somme"][::-1]}
    return {**c, "foglio": tavola[0], "a": testa[i], "b": testa[j], "sicuro": sicuro, "verso": 2 in (ai, aj) and ai != aj}


# ------------------------------------------------------------------ l'elenco

def _bello(n: float, decimali: int = 0) -> str:
    n = round(n, 4)
    if n == int(n):
        return str(int(n))
    return f"{n:.{decimali}f}".replace(".", ",") if decimali and abs(n * 10 ** decimali - round(n * 10 ** decimali)) < 1e-6 else f"{n:.4f}".rstrip("0").replace(".", ",")


def _quanto(c: dict, a: float, b: float) -> str:
    return f"{_bello(abs(a - b), c['decimali'])} in {'meno' if a < b else 'piu' + chr(39)}"


def _elenco(c: dict) -> str:
    """Per l'AI: chi non torna e di quanto, e chi torna."""
    d, k = c["decimali"], len(c["uguali"])
    righe = [f"{n} ({_bello(a, d)} e {_bello(b, d)}: {_quanto(c, a, b)})" for n, a, b in c["diverse"][:40]]
    fuori = f"«{c['a']}» e «{c['b']}», riga per riga: " + (f"NON sono uguali {len(c['diverse'])}: " + "; ".join(righe) + (f"; e altre {len(c['diverse']) - 40}" if len(c["diverse"]) > 40 else "") + "." if c["diverse"] else "sono uguali tutte.")
    if c["diverse"] and k:
        fuori += (f" Uguali le altre {k}" if k > 1 else " Uguale l'altra") + (": " + ", ".join(n for n, _a, _b in c["uguali"]) if k <= 20 else "") + "."
    if c["vuote"]:
        fuori += " Senza un numero in una delle due, e quindi non confrontate: " + ", ".join(n for n, _a, _b in c["vuote"][:20]) + "."
    if c["diverse"] and k and abs(c["somme"][0] - c["somme"][1]) < 0.01:
        fuori += f" (I due totali sono uguali, {_bello(c['somme'][0], d)}, solo perche' le differenze si compensano: non vuol dire che tornano tutte.)"
    return fuori


def _corto(dove) -> str:
    return re.split(r"[\\/]", str(dove or ""))[-1].strip().lower()


def _del_file(a: dict) -> str:
    f = a.get("file")
    return _corto(f if isinstance(f, str) else f[0] if isinstance(f, (list, tuple)) and f else "")


def confronta(stato: dict, dove: str, tavole: list, a: dict, detto: str, chiesto: str) -> str:
    """Il confronto sulle tabelle appena rilette, da mettere sotto all'esito. "" = non serve, o non si sa quali sono le due colonne."""
    fatti = stato.setdefault("due_colonne", {})
    fatti.pop(dove, None)
    come, nominato = vuole(chiesto), (m[1] if (m := re.search(r"\bfoglio «([^«»\n]{1,60})»", str(detto or "")[:600])) else str(a.get("foglio") or ""))
    if not come:
        return ""
    if len(tavole) > 1:
        tavole = [t for t in tavole if liscio(t[0]) == liscio(nominato)]
    trovati = [c for t in tavole[:1] if (c := _le_due(t, _scritte(a, detto, t[1]), str(chiesto)[:6000]))]
    if not trovati or come == "forse" and trovati[0]["sicuro"] < 2 or len(trovati[0]["vuote"]) > len(trovati[0]["diverse"] + trovati[0]["uguali"]):   # o si sta ancora riempiendo
        return ""
    c = trovati[0]
    tutte = len(c["diverse"]) + len(c["uguali"])
    if tutte >= 3 and not c["uguali"] and come in ("diverse", "forse"):   # nemmeno una uguale: puo' essere vero, ma e' piu' facile che i numeri appena messi siano sbagliati
        return f"\n\nCONFRONTO, fatto da Jack sul foglio riletto adesso: {_elenco(c)} Nessuna riga e' uguale: prima di dirlo all'utente ricontrolla i numeri che hai scritto."
    fatti[dove] = {**c, "come": come}
    return f"\n\nCONFRONTO, gia' fatto da Jack sul foglio riletto adesso: {_elenco(c)} Nella risposta usa questi nomi e questi numeri, senza rifarli a mente."


def serve(stato: dict, azione: str, a: dict, chiesto) -> bool:
    """Il foglio e' appena cambiato: va riletto? Quando torna com'era, o cambia in un altro modo, il confronto di prima non vale piu'."""
    if azione == "annulla":
        stato.pop("due_colonne", None)
    elif azione in ("cambia_testo", "scrivi", "sposta_righe", "cestina") and stato.get("due_colonne"):
        stato["due_colonne"].pop(_del_file(a), None)
    return azione == "foglio" and a.get("che") not in ("guarda", None) and _del_file(a).endswith(pronti_fogli.TIPI) and bool(vuole(chiesto))


async def dopo(stato: dict, a: dict, fatto: dict, chiesto, chiedi) -> str:
    """Il foglio riletto dal PC (chiedi), e il confronto. fatto: l'esito della scrittura. "" = non si legge, non serve, o non si sa."""
    dove, detto = _corto(fatto.get("dove")) or _del_file(a), str(fatto.get("testo") or "")
    stato.setdefault("due_colonne", {}).pop(dove, None)
    with contextlib.suppress(Exception):   # e' un aiuto in piu': se il foglio non si rilegge, l'esito resta quello che era
        esito = await chiedi({"azione": "leggi", **{k: a[k] for k in ("file", "cartella") if a.get(k)}})
        if esito.get("ok") and esito.get("dati"):
            return confronta(stato, dove, await argini.in_corsia("documenti", tabelle, base64.b64decode(str(esito["dati"]))), a, detto, str(chiesto or ""))
    return ""


# ------------------------------------------------------------------ che cosa dice la risposta

# Nella risposta ogni riga del foglio diventa un segno solo: cosi' «Taglio + piega» e «Camera 12» non portano ne' numeri ne' parole.
_PRIMO = 0xE000
_NOME = "[\ue000-\uf8ff]"
_NIENTE_DIFFERENZE = re.compile(r"\b(?:nessun[ao]?|senza|zero|0|niente|no|without|keine?|aucune?|sans|sin|ninguna?|sem|nenhuma?) (?:altr[ae] |other |weitere |autre |otra |outra )?(?:differen\w+|discrepan\w+|ammanc\w+|scart[oi]|mismatch\w*|unterschied\w*|abweichung\w*|ecarts?|diferen\w+)|\bdifferen(?:za|ce):? ?(?:di |of )?(?:0(?:[.,]0+)?(?![\d.,])|zero|nessuna|none)"
                                r"|\bnon (?:ne )?(?:manca\w*|avanza\w*)(?: (?:niente|nulla))?|\bnothing (?:is )?(?:missing|off)\b|\b(?:non sono|not|nicht|pas|no son|nao sao) (?:divers\w+|different\w*|unterschiedlich|diferent\w+)")
# «10 caffe' in piu' li hai fatti tu»: non sono soldi che avanzano. «10 euro in piu'», «5 pezzi in meno» si'.
_COSE_IN_PIU = re.compile(r"\b\d{1,5} (?!(?:euro?|cent\w*|pezz[io]|pz|coll[io]|unit\w*|or[ae]|minut\w*|kg|chil\w*|litr[io]|l|km|gramm\w*|g|punt[io]|giorn[io]|units?|hours?|pieces?|pcs|stuck|stunden|di|in|of|de|e|ed|invece|contro|rispetto|trovat\w|al|allo|alla)\b)[a-z]{2,20} (?:in|di) (?:piu|meno|troppo)\b")
_SEGNI = re.compile(
    r"(?P<no>\bnon (?:[\w'-]{1,20} ){0,3}?(?:torn|coincid|corrispond|quadr|combaci|ugual|stess|identic|giust|in regola|a posto|regolar|pari\b)\w*|\bdivers[aeio]\b|\bdifferisc\w*|\bdifferenz\w*|\bdiscord\w*|\bdiscrepan\w*|\bin piu\b|\bin meno\b|\bdi (?:troppo|piu|meno)\b|\b(?:piu|meno) de(?:l|ll[ao']) ?\w*"
    r"|\bmanc(?:a|ano|ava|avano|ano|anti?)\b|\bavanz(?:a|ano|ava|avano)\b|\bammanco\b|\beccede\w*|\bin eccesso\b|\bin difetto\b|\bsbagliat\w*|\berrat[aeio]\b|\b(?:sotto|sopra) di\b|\b(?:superior|inferior|maggior|minor)[ei]\b"
    r"|\b(?:do|does|did|is|are|was|were|ca)(?:n't|nt| not) (?:[\w'-]{1,20} ){0,2}?(?:match|tally|add up|agree|balance|correspond|equal|the same|correct|right|ok|line up)\w*|\bnot (?:match\w*|equal|the same|correct|right|ok)\b|\bmismatch\w*|\bmissing\b|\bshort\b|\bextra\b|\btoo (?:much|many|little|few)\b|\b(?:over|under)(?:paid)?\b(?! \d+ (?:rows|items))|\bless\b|\bmore\b(?! (?:details|info))|\bfewer\b|\boff by\b|\bis off\b|\bare off\b|\bwrong\b|\bhigher\b|\blower\b|\bdiffers?\b|\bdifferent\b|\bdifferences?\b"
    r"|\bstimm\w* (?:[\w'-]{1,20} ){0,3}?nicht\b|\bnicht (?:[\w'-]{1,20} ){0,2}?(?:uberein\w*|gleich|richtig|stimm\w*)|\babweich\w*|\bunterschied\w*|\bfehl(?:t|en)\b|\bzu (?:viel|wenig)\b|\bweniger\b|\bmehr\b"
    r"|\bne (?:[\w'-]{1,20} ){0,2}?(?:correspond\w*|coincid\w*|coll\w*|tomb\w*)|\bpas (?:egal\w*|le meme|bon\w*)\b|\becarts?\b|\bmanque\w*|\ben (?:trop|moins|plus)\b"
    r"|\bno (?:[\w'-]{1,20} ){0,2}?(?:coincid\w*|cuadra\w*|son iguales|correspond\w*)|\bfalta\w*|\bsobra\w*|\bde (?:mas|menos)\b|\bnao (?:[\w'-]{1,20} ){0,2}?(?:bat\w{1,3}\b|confer\w*|coincid\w*|correspond\w*)|\ba (?:mais|menos)\b"
    r"|\bno\b(?! (?:problem|issue))|[❌✗✘✖⚠≠])"
    r"|(?P<si>\b(?:torna(?:no|ndo|va|vano)?|coincid\w+|corrispond\w+|quadr(?:a|ano|ava|avano)|combaci\w+|ugual[ei]|identic\w+|giust[aeio]|regolar[ei])\b|\ba posto\b|\bin regola\b|\bin pari\b|\bok(?:ay)?\b|\bmatch(?:es)?\b|\btall(?:y|ies)\b|\badds? up\b|\bagrees?\b|\bequal\b|\bthe same\b|\bcorrect\b|\bfine\b|\bbalances?\b"
    r"|\bstimm(?:t|en)\b|\bpass(?:t|en)\b|\bgleich\b|\bcorrespond\w*|\begal\w*|\bcuadra\w*|\biguales\b|\bcoincid\w+|\bbat(?:e|em)\b|\bconferem?\b|[✅✓✔])")
_TRANNE = r"(?:tranne|eccetto|salvo|fuorche|a parte|esclus[aei]|ad eccezione|except|apart from|other than|besides|but for|ausser|bis auf|sauf|excepte|a part|excepto|menos (?=el |la |los |las )|exceto)\b"
_LE_ALTRE = r"\b(?:nelle |alle |negli |le |gli |tutt[ei] (?:le |gli )|the |all (?:the )?|die |alle |les |tou(?:te)?s les |las |los |tod[oa]s (?:las|los) |as |os )?(?:altr[ei]|restanti|rimanenti|others?|rest|remaining|anderen|ubrigen|autres|demas|otr[oa]s|outr[oa]s|restantes)\b|\bil resto\b"
_TAGLIO = re.compile(rf"\b(?:mentre|invece(?! d)|pero|ma|tuttavia|while|whereas|but|however|instead(?! of)|aber|wahrend|dagegen|mais|tandis que|alors que|sino|mientras|mas|enquanto)\b|:(?= ?(?:solo|soltanto|solamente|only)\b)|(?={_LE_ALTRE})|(?=\b{_TRANNE})")
_INVECE = re.compile(r",? ?\b(?:invece(?! d)|pero|instead(?! of)|however|dagegen|hingegen|en revanche|par contre|en cambio|em vez disso|ja)\b,?")   # «non tornano invece il Mercato e l'Ospedale»: qui non comincia un altro pezzo
# «le Viti tornano, i Dadi invece no», «i Dadi, invece, non tornano»: quello che segue e' dei Dadi, e il pezzo nuovo comincia alla virgola prima di loro (27/12/2026)
_E_INVECE = r"(?:invece(?! d)|pero|tuttavia|however|instead(?! of)|dagegen|aber)\b"
_DOPO_IL_NOME = rf"(?: {{1,3}}{_E_INVECE}| {{0,3}}, {{0,2}}{_E_INVECE} {{0,2}},)(?![^.;:\n]{{0,12}}{_NOME})"
_SUO_INVECE = re.compile(rf"(?<={_NOME}){_DOPO_IL_NOME}")
_ART = r"(?:(?:il|lo|la|i|gli|le|l'|the|der|die|das|les|el|los|las|os|as)\s{0,3})?"
_PRIMA_DI_LUI = re.compile(rf"(?P<nome>{_NOME})?(?P<sep>\s{{0,3}},\s{{0,3}}(?:(?P<e>e|ed|and|und|et|y)\s{{1,3}})?|\s{{1,3}}(?P<e2>e|ed|and|und|et|y)\s{{1,3}})?(?P<art>{_ART}){_NOME}$")


def _coi_loro_invece(t: str) -> str:
    """Davanti ai nomi di cui parla quell'«invece» comincia un altro pezzo: « ma ». L'elenco va preso tutto: in «Mercato, Ospedale e Tribunale invece non tornano» la virgola sta fra i nomi, e tagliando li' Mercato
    restava senza il suo «non tornano». In «tornano le Viti e i Tasselli, i Dadi invece no» l'elenco di prima l'ha gia' chiuso la «e»."""
    while m := _SUO_INVECE.search(t):
        fine, dove, taglio = m.start(), m.start(), -1
        for _giro in range(60):
            x = _PRIMA_DI_LUI.search(t, max(0, dove - 40), dove)
            if not x or not x["sep"]:
                break
            virgola = x["sep"].lstrip()[:1] == ","
            prima = _PRIMA_DI_LUI.search(t, max(0, x.start("sep") - 40), x.start("sep")) if x["nome"] else None
            if not x["nome"] or virgola and not x["e"] and prima and (prima["nome"] and (prima["e"] or prima["e2"]) or bool(prima["art"]) != bool(x["art"])):   # li' finisce un altro elenco, o non c'e' un nome
                taglio = x.start("sep")
                break
            dove = x.start("sep")
        t = t[:taglio] + " ma " + re.sub(r"\A\s{0,3},?\s{0,3}(?:(?:e|ed|and|und|et|y)\s)?", "", t[taglio:fine]) + " " + t[m.end():] if taglio >= 0 else t[:fine] + " " + t[m.end():]
    return t
_FRASE = re.compile(rf"(?<=[a-z0-9)»\"'€%✅✓✔❌✗✘✖\ue000-\uf8ff ])[.;!?](?=\s|$)")
_CIFRA = r"\d{1,3}(?:\.\d{3})+(?:,\d{1,3})?|\d{1,7}(?:[.,]\d{1,3})?"


def _numeri(t: str) -> list[float]:
    return [v[0] for x in re.findall(rf"(?<![\d.,/:])(?:{_CIFRA})(?![\d/:]|[.,]\d)", t) if (v := per_codice._letture(x)[0])]


def _coi_segni(risposta: str, c: dict) -> tuple[str, dict[str, tuple]]:
    """(la risposta con un segno al posto di ogni nome, {segno: (nome, il primo numero, il secondo)}). Il nome si riconosce intero, girato («Rossi Mario»), o da una parola che ha solo lui."""
    righe = (c["diverse"] + c["uguali"] + c["vuote"])[:NOMI]
    t = re.sub(r"[ \t]+", " ", liscio(risposta[:12_000]).replace("**", "").replace("`", ""))
    parole = {k: re.findall(r"\w+", liscio(n)) for k, (n, _a, _b) in enumerate(righe)}
    radice = lambda p: p[:-1] if len(p) >= 4 and p.isalpha() and p[-1] in "aeiou" else p  # noqa: E731 - «Dadi» e «il dado»
    quante: dict[str, int] = {}
    for pp in parole.values():
        for p in {radice(p) for p in pp}:
            quante[p] = quante.get(p, 0) + 1
    comuni = _radici(c["a"]) | _radici(c["b"])
    com_e = lambda p: re.escape(radice(p)) + "[aeiou]" if radice(p) != p and quante[radice(p)] == 1 else re.escape(p)  # noqa: E731
    forme: list[tuple[int, str, int]] = []
    for k, pp in parole.items():
        sole = [p for p in pp if len(p) >= 4 and p.isalpha() and quante[radice(p)] == 1 and p[:5] not in comuni]
        if not any(len(p) >= 3 and p.isalpha() for p in pp) or not sole and any(p.isdigit() for p in pp):   # «te'», «101», «4/12/2026», «Ricci 9/12/2026»: scritti in una frase non si riconoscono
            continue
        intero = r"\W{1,3}".join(map(com_e, pp[:8]))
        forme.append((len(intero) + 1000, intero, k))
        if len(pp) == 2:
            forme.append((len(intero) + 999, r"\W{1,3}".join(map(com_e, pp[::-1])), k))
        if len(pp) > 1:
            forme += [(len(p), com_e(p), k) for p in sole]
    di_chi = {}
    for _l, f, k in sorted(forme, reverse=True):
        di_chi.setdefault(f, k)
    if di_chi:
        gruppi = list(di_chi)
        trova = re.compile(r"(?<!\w)(?:" + "|".join(f"({f})" for f in gruppi) + r")(?!\w)")
        t = trova.sub(lambda m: f" {chr(_PRIMO + di_chi[gruppi[m.lastindex - 1]])} ", t)
    return t, {chr(_PRIMO + k): righe[k] for k in sorted(set(di_chi.values()))}


def _dai_numeri(riga: tuple, dopo: str) -> str:
    """«Ospedale 213 e 203» dice gia' che non torna; «Ospedale: -10 euro» anche; «Stazione: trovati 138, attesi 138» dice che torna."""
    _nome, a, b = riga
    q = _numeri(dopo)
    if a is not None and b is not None:
        if a != b and any(abs(x - a) < 0.005 for x in q) and any(abs(x - b) < 0.005 for x in q):
            return "no"
        if a == b and sum(abs(x - a) < 0.005 for x in q) > 1:
            return "si"
        if (m := re.match(rf"\W{{0,3}}({_CIFRA}) ?/ ?({_CIFRA})(?![\d/])", dopo)) and {round(x, 2) for x in _numeri(f"{m[1]} {m[2]}")} == {round(a, 2), round(b, 2)}:
            return "si" if a == b else "no"
    if s := re.match(rf"[^\w+−–-]*([+−–-]) ?({_CIFRA})(?! ?\d)", dopo):
        return "no" if (_numeri(s[2]) or [0])[0] else "si"
    return ("si" if q[0] == q[1] else "no") if len(q) == 2 and re.match(r"\W{0,4}(?:\d|(?:doveva|trovat|c'er|ce n'er|ce ne|attes|previst|ordinat|arrivat|versat|pagat|incass|found|expected|paid|owed|ordered|received))", dopo) else ""


def _coi_suoi_numeri(pezzo: str, righe: dict[str, tuple]) -> bool:
    """Dopo un nome ci sono i suoi due numeri, diversi, o la sua differenza: «i X, che sono 10 in meno», «i X (40 su 50)»."""
    dove = list(re.finditer(_NOME, pezzo))[:60]
    for k, m in enumerate(dove):
        _nome, a, b = righe.get(m[0], ("", None, None))
        if a is not None and b is not None and a != b:
            suo = pezzo[m.end():dove[k + 1].start() if k + 1 < len(dove) else len(pezzo)][:400]
            if all(any(abs(x - v) < 0.005 for x in _numeri(suo)) for v in (a, b)) or any(abs(x - abs(a - b)) < 0.005 for x in _numeri(" ".join(d["a"] or d["b"] or d["c"] for d in _DI_QUANTO.finditer(suo)))):
                return True
    return False


def _da_che_parte(t: str, righe: dict[str, tuple]) -> tuple[dict[str, set[str]], set[str]]:
    """({segno: {"no"} o {"si"}}, quelli nominati e basta): che cosa dice la risposta di ogni riga del foglio."""
    detti, soli, sopra = {}, set(), ""

    def segni(x: str) -> list[tuple[int, str]]:
        return [(s.start(), "no" if s["no"] else "si") for s in _SEGNI.finditer(x)]

    def leggi(pezzo: str, voce: bool) -> str:
        """Un pezzo di frase senza «ma» e senza «le altre»: a ogni nome il suo si' o no. Torna l'ultimo detto."""
        dove, fatti = [(x.start(), x[0]) for x in re.finditer(_NOME, pezzo)], set()
        for k, (p, m) in enumerate(dove):
            if m in righe and (d := _dai_numeri(righe[m], pezzo[p + 1:dove[k + 1][0] if k + 1 < len(dove) else len(pezzo)])):
                detti.setdefault(m, set()).add(d)
                fatti.add(p)
        aspettano, ultimo, qui_comincia = [], "", 0
        for w in re.split(r"(,(?!\d))", pezzo):
            qui, s = [(x.start(), x[0]) for x in re.finditer(_NOME, w) if qui_comincia + x.start() not in fatti], segni(w)
            qui_comincia += len(w)
            if not s:
                aspettano += [m for _p, m in qui]
                continue
            for m in aspettano:
                detti.setdefault(m, set()).add(s[0][1])
            for p, m in qui:   # «l'ospedale non torna e il mercato si'»: vale il segno dalla parte giusta
                prima, dopo_ = [v for x, v in s if x < p], [v for x, v in s if x > p]
                detti.setdefault(m, set()).add(prima[-1] if prima and (s[0][0] < qui[0][0] or not dopo_) else dopo_[0])
            aspettano, ultimo = [], s[-1][1]
        for m in aspettano:
            if ultimo or voce and sopra:
                detti.setdefault(m, set()).add(ultimo or sopra)
            else:
                soli.add(m)
        return ultimo

    t = _COSE_IN_PIU.sub(" ", _NIENTE_DIFFERENZE.sub(" ok ", re.sub(r"\bsi'(?!\w)", " ok ", t)))
    for s in reversed(list(_SEGNI.finditer(t))):
        if (x := _INVECE.match(t, s.end())) and re.match(rf"[^.;:\n]{{0,40}}{_NOME}", t[x.end():]):
            t = t[:s.end()] + " " + t[x.end():]
    t = _coi_loro_invece(t)
    for riga in t.splitlines()[:400]:
        p = re.sub(r"[*_#>]", " ", re.sub(r"^\s*\d{1,3}[.)]\s+", "- ", riga)).strip()
        if not p:
            continue
        voce = bool(re.match(r"[-•–—▪◦]\s", p) or re.match(rf"[^a-z]*{_NOME}", p))
        if p.count("|") > 1:   # una riga di tabella vale per conto suo
            for m in list(re.finditer(_NOME, p))[:20]:
                dopo_ = re.split(_NOME, p[m.end():m.end() + 400])[0]
                if m[0] in righe and (d := s[-1][1] if (s := segni(dopo_)) else _dai_numeri(righe[m[0]], dopo_) or sopra):
                    detti.setdefault(m[0], set()).add(d)
                elif m[0] in righe:   # «| Ospedale | 213,00 |»: e' il conto che ha fatto, non dice se torna
                    soli.add(m[0])
            continue
        for frase in _FRASE.split(p):
            verso, pezzi = "", [x.strip() for x in _TAGLIO.split(frase) if x and x.strip()]
            for k, pezzo in enumerate(pezzi):
                if re.match(_TRANNE, pezzo):
                    base = verso or next((s[0][1] for s in map(segni, pezzi[k:]) if s), "")
                    if not verso and _coi_suoi_numeri(pezzo, righe):   # «tutto arrivato tranne i X, che sono 10 in meno»: quel «in meno» e' dei X, e gli altri tornano
                        base = "si"
                    for m in re.findall(_NOME, pezzo):
                        detti.setdefault(m, set()).add({"si": "no", "no": "si"}[base]) if base else soli.add(m)
                else:
                    verso = leggi(pezzo, voce) or verso
        if not voce:   # un titoletto («Non tornano:») vale per l'elenco che viene sotto
            sopra = segni(p)[-1][1] if segni(p) and not re.search(_NOME, p) and (p.endswith(":") or len(p.split()) < 9) else ""
    return detti, {m for m in soli if m not in detti}


# «mancano 12 euro», «5 in piu'», «+3»: di quanto, detto accanto a un nome.
_MANCA = r"\b(?:manc\w+|avanz\w+|ammanco di|(?:sotto|sopra) di|short (?:by )?|off by|over by|under by|fehl\w+|manqu\w+|falta\w*|sobra\w*) (?:solo |circa |only )?(?:€ ?)?"
_DI_QUANTO = re.compile(rf"{_MANCA}(?P<a>{_CIFRA})(?![\d/:]|[.,]\d)(?! ?(?:rig|macchin|vo[lc]))"
                        rf"|(?<![\d.,/:])(?P<b>{_CIFRA}) ?(?:€|euro|pezzi|pz|ore|kg)? (?:in|di|en|de|a) (?:piu|meno|troppo|trop|moins|plus|mas|menos|mais)\b|(?:^|[(:,] ?)(?:[+−–-]) ?(?P<c>{_CIFRA})(?![\d/:]|[.,]\d)")
_CONTO = re.compile(r"\d ?[x×*÷=+] ?\d| per \d|\d ?%")
_DOPO = r"(?![\d/:]|[.,]\d)(?= ?(?:€|euro?\b|pezz[io]\b|pz\b|kg\b|ore\b|$|[^\w\s]|(?:e|ed|ma|contro|invece|anziche|rispetto|su|vs|against|instead|but|and|statt|gegen|contre|au lieu|en vez|em vez|trovat\w|attes\w|previst\w|dovev\w+|ordinat\w|arrivat\w|versat\w|pagat\w|expected|found|paid|owed|ordered|received)\b))"
_RUOLO = re.compile(rf"\b(?:trovat\w|dovev\w+(?: esser\w+| avere)?|dovut\w|attes\w|previst\w|c'er\w+|ce n'er\w+|invece d\w+|contro|anziche|rispetto a|divers\w d\w+|ordinat\w|arrivat\w|consegnat\w|versat\w|pagat\w|incassat\w|expected|found|instead of|rather than|should (?:be|have been)|vs\.?|versus|against|"
                    rf"ordered|received|paid|owed|statt|gegen|contre|au lieu de|en vez de|em vez de) (?:solo |circa |only |i |gli |le |€ ?)?(?P<n>{_CIFRA}){_DOPO}")
_COI_SOLDI = re.compile(rf"(?<![\d.,/:+−–-])(?P<n>{_CIFRA}){_DOPO}")
# «mancano 10 X e avanzano 5 Y», «mancano 10 pezzi di X», «mancano 10 euro all'X»: il numero sta subito prima di un nome, ed e' suo
_MANCA_PRIMA = re.compile(rf"{_MANCA}(?P<a>{_CIFRA})(?: ?(?:€|euro|pezzi|pz|kg|ore))?(?: (?:d[ie]|de[il]|dello|dell[ae']|degli|a[il]?|allo|all[ae']|agli|ne[il]|nello|nell[ae']|negli|per|of|for|in|at))?(?: (?:il|lo|la|i|gli|le|l'|the))?\s{{0,3}}$")
_E_POI = re.compile(r"\s{0,3},?\s{0,3}(?:(?:e|ed|and|und|et|y)\s{1,3})?(?:(?:il|lo|la|i|gli|le|l'|the|der|die|das|les|el|los|las|os|as)\s{0,3})?")   # fra due nomi detti insieme: «X e Y», «X, le Y»


def _suoi(pezzo: str, dove: list, k: int) -> tuple[str, str]:
    """(quello che c'e' scritto dopo un nome, fino al nome seguente; di quanto non torna, se e' detto subito prima di lui). «Mancano 10 X e avanzano 5 Y»: il 5 e' di Y, e non di X (27/12/2026).
    «Mancano 15 pezzi di X e Y»: quel numero puo' essere di tutti e due insieme, e non si guarda."""
    m, fine = dove[k], dove[k + 1].start() if k + 1 < len(dove) else len(pezzo)
    insieme = k + 1 < len(dove) and fine - m.end() <= 12 and _E_POI.fullmatch(pezzo, m.end(), fine)
    if k + 1 < len(dove) and (x := _MANCA_PRIMA.search(pezzo, max(m.end(), fine - 60), fine)):
        fine = x.start()
    prima = None if insieme else _MANCA_PRIMA.search(pezzo, max(dove[k - 1].end() if k else 0, m.start() - 60), m.start())
    return pezzo[m.end():fine][:400], prima["a"] if prima else ""


def _numeri_sbagliati(t: str, righe: dict[str, tuple], c: dict) -> list[str]:
    """Accanto a un nome c'e' un numero che nel foglio, per quella riga, non c'e': «dovevano esserci 231», «mancano 12 euro». I pezzi di un conto («caffe' 105 €, te' 15 €») e «210 caffe'» no."""
    fuori = []
    valori = lambda trovati: [v[0] for x in trovati if x and (v := per_codice._letture(x)[0])]  # noqa: E731
    for riga in t.splitlines()[:400]:
        for pezzo in [riga] if riga.count("|") > 1 else _FRASE.split(riga):
            dove = list(re.finditer(_NOME, pezzo))[:60]
            for k, m in enumerate(dove):
                if m[0] not in righe:
                    continue
                nome, a, b = righe[m[0]]
                suo, prima = _suoi(pezzo, dove, k)
                if not re.search(r"\d", suo) or _CONTO.search(suo) or len(dove) > 1 and re.match(r"\s?(?:,|e\b|ed\b|and\b|und\b|et\b|y\b)", suo):
                    suo = ""
                if a is None or b is None or not suo and not prima:
                    continue
                insieme, j = [a, b, abs(a - b), *c["somme"]], k
                while j and suo.lstrip()[:1] != "(" and dove[j - 1].end() + 12 >= dove[j].start() and _E_POI.fullmatch(pezzo, dove[j - 1].end(), dove[j].start()) and None not in (r := righe.get(dove[j - 1][0], (None,))):   # «X e Y: dei primi ne mancano 10, dei secondi 5 di troppo»; «X e Y (mancano 12)» resta di Y
                    insieme, j = [*insieme, r[1], r[2], abs(r[1] - r[2])], j - 1
                c_e = lambda x: any(abs(x - v) < 0.0051 for v in insieme)  # noqa: B023, E731
                quanto, ruolo, soldi = valori([prima, *(d["a"] or d["b"] or d["c"] for d in _DI_QUANTO.finditer(suo))]), valori(d["n"] for d in _RUOLO.finditer(suo)), valori(d["n"] for d in _COI_SOLDI.finditer(suo))
                no = [x for x in (*quanto, *ruolo) if x and not c_e(x)]
                if not no and len(soldi) <= 2 and not any(map(c_e, soldi)):
                    no = [x for x in soldi if any(v and 0.5 <= x / v <= 2 for v in (a, b))]
                if no:
                    d = c["decimali"]
                    fuori.append(f"accanto a «{nome}» hai scritto {_bello(no[0], d)}, e nel foglio ci sono {_bello(a, d)} e {_bello(b, d)}")
    return list(dict.fromkeys(fuori))


def _errori(c: dict, risposta: str, chiede: bool) -> list[str]:
    """Che cosa non va in quello che dice la risposta. chiede: l'utente lo vuole sapere adesso, e quindi chi non torna va detto."""
    t, righe = _coi_segni(risposta, c)
    detti, soli = _da_che_parte(t, righe)
    certi = _da_che_parte("".join(x for x in re.split(r"(?<=[.;:!?\n])", t) if not x.endswith("?")), righe)[0] if "?" in t else detti   # «i caffe' della Cartiera li conto o no?» non dice niente della Cartiera
    d = c["decimali"]
    diverse, uguali = ({m for m, r in righe.items() if r in c[k]} for k in ("diverse", "uguali"))
    no = {m for m, v in detti.items() if "no" in v}
    detti_no = no or (soli if chiede else set())   # «Ospedale e Mercato.»: nominati e basta, sono la risposta
    if not no and chiede and diverse and uguali <= soli and len(uguali) > 1:   # li nomina tutti: e' l'elenco di quello che ha fatto, non la risposta
        return ["l'utente ha chiesto quali non tornano, e non lo dici"]
    fuori = [f"di «{righe[m][0]}» dici che non torna, e nel foglio i due numeri sono uguali ({_bello(righe[m][1], d)})" for m in sorted(({m for m, v in certi.items() if "no" in v} if detti else detti_no) & uguali)]
    fuori += [f"di «{righe[m][0]}» dici che torna, e nel foglio ci sono {_bello(righe[m][1], d)} e {_bello(righe[m][2], d)}" for m in sorted(diverse) if certi.get(m) == {"si"}]
    if chiede and len(diverse) <= TANTE:
        sotto = {m for m in diverse if righe[m][1] < righe[m][2]}
        bastano = [diverse]
        if c["come"] in ("meno", "piu"):   # «chi ha versato meno»: chi ha versato di piu' puo' non dirlo
            bastano = [sotto if c["come"] == "meno" else diverse - sotto] if c["verso"] else [sotto or diverse, diverse - sotto or diverse]
        mancano = min((x - detti_no - {m for m in diverse if detti.get(m) == {"si"}} for x in bastano), key=len)
        if c["come"] not in ("meno", "piu") or c["verso"] or not detti_no & diverse:
            fuori += [f"«{righe[m][0]}» non torna ({_bello(righe[m][1], d)} e {_bello(righe[m][2], d)}), e non lo dici" for m in sorted(mancano)]
        if not diverse and not detti and not _SEGNI.search(_NIENTE_DIFFERENZE.sub(" ok ", re.sub(_NOME, " ", t))):
            fuori.append("l'utente ha chiesto quali non tornano, e non gli dici che tornano tutte")
    return fuori + _numeri_sbagliati(t, righe, c)


def _del_confronto(stato: dict) -> dict | None:
    """Il confronto di cui parla la risposta. Con due fogli che hanno le stesse righe non si sa di quale parla, e si tace."""
    tutti = [c for c in (stato.get("due_colonne") or {}).values() if c["come"] != "forse"]
    return tutti[0] if len(tutti) == 1 else None


def a_mente(stato: dict, chiesto, risposta, adesso=None) -> str:
    """Il confronto che sta per dire non e' quello del foglio. chiesto: tutta la richiesta; adesso: la tappa in corso, che puo' essere un'altra cosa. "" = va bene."""
    if not isinstance(risposta, str) or not (c := _del_confronto(stato)) or not vuole(chiesto):
        return ""
    chiede = vuole(chiesto if adesso is None else adesso) not in ("", "forse") and not azioni_pc.domanda_vera(risposta)
    if not (no := _errori(c, risposta, chiede)):
        return ""
    return "Il confronto non e' quello del foglio: " + "; ".join(no[:6]) + f". Jack l'ha riletto: {_elenco(c)} Riscrivi la risposta con questi nomi e questi numeri, senza rifarli a mente."


def verita(stato: dict, chiesto, risposta, adesso=None) -> str:
    """Lo ridice sbagliato: chi non torna lo dice il codice, in fondo."""
    if not a_mente(stato, chiesto, risposta, adesso):
        return ""
    c = _del_confronto(stato)
    d, fra = c["decimali"], f"nel foglio, fra «{c['a']}» e «{c['b']}»"
    quali = lambda rr: ", ".join(f"«{n}: {_bello(a, d)} e {_bello(b, d)}»" for n, a, b in rr[:TANTE])  # noqa: E731
    if len(c["diverse"]) > TANTE:
        return f"Attenzione: {fra}, non tornano tante righe. Le prime sono: {quali(c['diverse'])}."
    if c["diverse"]:
        return f"Attenzione: {fra}, non tornano queste righe: {quali(c['diverse'])}." + (" Le altre tornano." if c["uguali"] and not c["vuote"] else "")
    return f"Attenzione: {fra}, tornano tutte le righe" + (" che hanno tutti e due i numeri." if c["vuote"] else ".")
