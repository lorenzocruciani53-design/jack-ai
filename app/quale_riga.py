"""La riga che l'utente ha chiesto: «la fattura 118», «l'ordine A-1021», «la pratica 33/2026» (24/12/2026).

Provando Jack con un'AI vera: la fattura 118 stava piu' giu' nella tabella, fuori da quello che si vedeva, e l'AI ha preso un'altra fattura dello stesso cliente, con un altro
importo, e l'ha detta come se fosse quella. Il numero detto dall'utente e' la cosa piu' sicura che ci sia: se non si vede, il PC lo cerca subito anche nelle righe nascoste
(elementi._quella_chiesta), e se non c'e' lo dice, cosi' nessuno ne prende un'altra al suo posto.
Gira sul server (codici) e sul PC (c_e)."""
from __future__ import annotations

import re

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
