"""La riga che l'utente ha chiesto: «la fattura 118», «l'ordine A-1021», «la pratica 33/2026» (24/12/2026).

Provando Jack con un'AI vera: la fattura 118 stava piu' giu' nella tabella, fuori da quello che si vedeva, e l'AI ha preso un'altra fattura dello stesso cliente, con un altro
importo, e l'ha detta come se fosse quella. Il numero detto dall'utente e' la cosa piu' sicura che ci sia: se non si vede, il PC lo cerca subito anche nelle righe nascoste
(elementi._quella_chiesta), e se non c'e' lo dice, cosi' nessuno ne prende un'altra al suo posto.
Gira sul server (codici) e sul PC (c_e)."""
from __future__ import annotations

import re
import unicodedata

_COSE = (r"fattur[ae]|ordine|ordini|pratic(?:a|he)|preventiv[oi]|boll[ae]|bollett[ae]|bollettin[oi]|ddt|ticket|commess[ae]|contratt[oi]|cod(?:ice|\.)|articol[oi]|client[ei]|matricol[ae]|polizz[ae]|"
         r"ricevut[ae]|protocoll[oi]|spedizion[ei]|prenotazion[ei]|camer[ae]|stanz[ae]|tavol[oi]|volo|lott[oi]|documento|cartell[ae]|reparto|conto|mandato|"
         r"invoices?|orders?|cases?|quotes?|bookings?|tickets?|contracts?|customers?|rooms?|tables?|flight|"
         r"rechnung(?:en)?|bestellung(?:en)?|auftrag|kunde|vertrag|angebot|zimmer|factures?|commandes?|devis|dossiers?|contrats?|chambre|facturas?|pedidos?|presupuestos?|expedientes?|contratos?|"
         r"faturas?|encomendas?|orcamento|orçamento")
_NUM = r"(?:numero|num\.?|n[.°ºr]\.?|nr\.?|no\.|#|:|number|nummer|numéro|número)"
_CODICE = r"(?:[A-Z]{1,5}[-/ ]?|[A-Za-z]{1,5}[-/])?\d[\dA-Za-z]*(?:[-/.]\d[\dA-Za-z]*)*"
_QUANTITA = (r"(?![\w%€$]|[.,]\d)(?!\s*(?i:giorn|or[ae]\b|minut|mes[ei]\b|ann[oi]\b|settiman|euro|eur\b|€|\$|%|pezz|volt|km\b|kg\b|days?\b|hours?\b|weeks?\b|months?\b|years?\b|tage?\b|"
             r"jours?\b|d[ií]as?\b))")
_DETTO = re.compile(rf"(?:\b(?i:{_COSE})\s*(?:(?i:{_NUM})\s*)?|(?<![\w.])(?i:{_NUM})\s*)(?P<codice>{_CODICE}){_QUANTITA}")
_E_ANCHE = re.compile(rf"\s*(?:,|\b(?i:ed?|o|oppure|and|or|und|oder|et|ou|y)\b)\s*(?P<codice>{_CODICE}){_QUANTITA}")   # «le fatture 118, 119 e 120»
MASSIMO = 4
_ANNO = re.compile(r"(?:19|20)\d\d")


def codici(testo) -> list[str]:
    """I numeri con cui l'utente chiama una cosa precisa. Non gli anni, le quantita', i prezzi, le date."""
    if not isinstance(testo, str):
        return []
    fuori, testo = [], testo.replace("’", "'")
    for m in _DETTO.finditer(testo):
        while m and len(fuori) < MASSIMO:
            c = " ".join(m["codice"].split()).strip(".-/ ")
            if (len(re.sub(r"\D", "", c)) >= 2 and not _ANNO.fullmatch(c) and not re.fullmatch(r"\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?", c)
                    and c.lower() not in (x.lower() for x in fuori)):
                fuori.append(c)
            m = _E_ANCHE.match(testo, m.end())
    return fuori


_SOLO = re.compile(rf"(?:(?i:(?:la|il|lo|l')\s*)?(?i:{_COSE}|riga|voce|row|zeile|ligne|fila)\s*(?:(?i:{_NUM})\s*)?|(?i:{_NUM})\s*)?(?P<codice>{_CODICE})")


def solo_codice(nome) -> str:
    """Il nome dato a una riga e' solo il numero detto dall'utente («118», «fattura 118»)? Quel numero, o ""."""
    m = _SOLO.fullmatch(" ".join(str(nome or "").replace("’", "'").split()))
    c = m["codice"].strip(".-/ ") if m else ""
    return c if len(re.sub(r"\D", "", c)) >= 2 and not _ANNO.fullmatch(c) and not re.fullmatch(r"\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?", c) else ""


# «Quanto costa il tiramisù?»: se il tiramisù non l'ha letto da nessuna parte, il prezzo non lo sa; e se nella prima pagina non c'e', sta in un'altra (24/12/2026).
_QUANTO_COSTA = re.compile(
    r"(?i)\b(?:quanto (?:costa|costano|viene|vengono)|prezz[oi] (?:di|del|dello|della|dell'|dei|degli|delle)|how much (?:is|are|does|do)|price of|cu[aá]nto (?:cuesta|cuestan|vale)|precio del?|"
    r"combien co[uû]te(?:nt)?|prix (?:de|du|des)|was koste[nt]|preis (?:von|für)|quanto custam?|pre[cç]o d[aeo]s?)\b *(?P<cosa>[^?!.,;:\n]{3,60})")
_FINO_A = re.compile(r"(?i) (?:al|allo|alla|ai|agli|alle|all'|da|dal|dallo|dalla|dai|dalle|su|sul|sulla|nel|nello|nella|in|per|con|e|at|on|from|for|with|and|cost|costs|en|chez|pour|bei|im|für|und|y|no|na)\b.*$")
# «Quanto costa il volo?»: sulla pagina c'e' scritto «Londra 59 €», e la parola «volo» magari no. Se ha detto solo una di queste non si puo' controllare niente.
_CHE_COSA_E = re.compile(r"(?:vol[oi]|bigliett|tren[oi]|traghett|hotel|alberg|camer|stanz|nott[ei]|abboname|pian[oi]\b|cors[oi]\b|lezion|visit|ingress|entrat|cen[ae]\b|pranz|men[uù]|spedizion|consegn|nolegg|macchin|"
                         r"auto\b|prodott|articol|serviz|modell|version|confezion|pacch|offert|tutt|cos[ae]\b|rob[ae]\b|sit[oi]\b|flight|ticket|train|room|night|plan\b|subscri|shipping|product|item|service)", re.I)
_VUOTE = frozenset("questo questa questi queste quello quella quelli quelle ogni tutto tutta tutti tutte circa this that these those eine einen unos unas esta este cette".split())


def liscio(testo) -> str:
    """Minuscolo e senza accenti: «Tiramisù» e «tiramisu» sono la stessa parola."""
    if (t := str(testo or "")).isascii():   # quasi tutte le caselle di una tabella: qui non c'e' niente da togliere
        return t.lower()
    return "".join(c for c in unicodedata.normalize("NFD", str(testo or "").replace("’", "'").lower()) if not unicodedata.combining(c))


def prezzo_di(testo) -> list[str]:
    """Le parole della cosa di cui vuole il prezzo: «quanto costa il tiramisù alla Trattoria Verdolini?» → tiramisù."""
    m = _QUANTO_COSTA.search(testo.replace("’", "'")[:2000]) if isinstance(testo, str) else None
    parole = [p for p in re.findall(r"[^\W\d_]{4,30}", _FINO_A.sub("", " " + m["cosa"]).lower()) if p not in _VUOTE][:4] if m else []
    return [] if all(_CHE_COSA_E.match(p) for p in parole) else parole


def parola_c_e(parola: str, testo_liscio: str) -> bool:
    """«tiramisù» in «Tiramisu' della casa», «pizza» in «le pizze»."""
    p = liscio(parola)
    return bool(re.search(rf"\b{re.escape(p[:max(4, len(p) - 1)])}", testo_liscio))


# «le scarpe piu' economiche nel 43»: la taglia non e' un numero come gli altri, sta dentro la pagina dell'articolo.
_TAGLIA = re.compile(r"(?i)\b(?:tagli[ae]|misur[ae]|tg\.?|size|gr[oö](?:ß|ss)e|taille|pointure|talla|tamanho)\s*(?:(?:numero|n\.?|la|il|eu|it)\s+)?(?P<t>\d{2}(?:[.,]5)?|x{0,4}[sl]|m)(?![\w%€])")
_NEL = re.compile(r"(?i)\b(?:nel|del|il|col|in|en|em|im|a)\s+(?P<t>(?:1[5-9]|[2-5]\d)(?:[.,]5)?)(?![\w%€]|[.,]\d)(?!\s*(?:euro|eur\b|min|or[ae]\b|giorn|cm\b|mm\b|kg\b|anni|per\s*cento|"
                  r"gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))")
_SI_INDOSSA = re.compile(r"(?i)\b(?:scarp|sneaker|stival|sandal|ciabatt|pantalon|jeans|camici|gonn|vestit|giacc|giubb|cappott|shoe|boot|trouser|jacket|zapat|chauss|schuh|stiefel|sapat)")


def taglie(testo) -> list[str]:
    """La taglia chiesta («taglia M», «scarpe nel 43»)."""
    if not isinstance(testo, str):
        return []
    trovate = [m["t"] for m in _TAGLIA.finditer(testo)] + ([m["t"] for m in _NEL.finditer(testo)] if _SI_INDOSSA.search(testo) else [])
    return list(dict.fromkeys(t.upper().replace(",", ".") for t in trovate))[:MASSIMO]


def taglia_c_e(taglia: str, testo) -> bool:
    detta = re.escape(taglia).replace(r"\.", "[.,]")
    return re.search(rf"(?<![\w.,]){detta}(?![\w€%]|[.,]\d|\s*€)", str(testo or "")) is not None


def _pezzo(codice: str) -> str:
    """«2026/118» puo' essere scritto «118/2026» o «FT118»: quello che conta e' il numero che non e' un anno."""
    numeri = [n for n in re.findall(r"\d+", codice) if not _ANNO.fullmatch(n)]
    return max(numeri, key=len, default="") if numeri else codice


def c_e(codice: str, testo) -> bool:
    """Quel numero, intero, in quello che si legge? «118» non e' in «1118», «118,50» o «0118»; e' in «2026/118» e «FT-118»."""
    n = _pezzo(codice)
    return bool(n) and re.search(rf"(?<!\d)(?<!\d[.,]){re.escape(n)}(?!\d)(?![.,]\d)", str(testo or "")) is not None


def da_cercare(codice: str) -> str:
    """La parola da chiedere al programma."""
    return _pezzo(codice)
