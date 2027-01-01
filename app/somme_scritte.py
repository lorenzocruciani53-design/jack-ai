"""«Totale tavolo 1: 7 adulti, 4 bambini», e i bambini sopra sono tre (1/1/2027).

Provando Jack con un'AI vera: il foglio per il ristorante scritto bene riga per riga, e i totali sommati a mente. Qui i totali scritti si rifanno con i numeri che hanno sopra:
- in un elenco: ogni riga dice «2 adulti, 1 bambino», e la riga «Totale» deve fare la somma di quelle del suo pezzo; il totale generale, la somma dei totali;
- in una tabella (anche nella risposta): la riga «Totale» deve fare la somma della colonna.
sbagliate(testo): [(che riga e', che cosa, scritto, giusto)]. Percentuali, prezzi di uno solo, medie, saldi, sconti o IVA in mezzo, righe che non si capiscono: niente. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_TOTALE = re.compile(r"^(?:il |la |in )?(?:total[ei]|totale\b.{0,40}|tutto|somma|in tutto|sum|summe|gesamt|total)\b")
_GENERALE = re.compile(r"\b(?:general\w*|complessiv\w*|in tutto|finale|overall|grand|insgesamt)\b")
# con queste in mezzo la somma delle righe non e' il totale
_NON_SOLO_SOMMA = re.compile(r"\b(?:iva|sconto|scont[oi]|acconto|caparra|anticip\w+|subtotale|sub-totale|parzial[ei]|riporto|netto|lordo|imponibile|di cui|meno|gia pagat\w|resta\w*|detra\w+|vat|tax|discount|deposit|subtotal|rabatt|mwst|massimo|minimo|media|medio|average|a testa|ciascun\w|ognun\w|l'un\w|each)\b")
_COLONNA_NO = re.compile(r"\b(?:prezz\w* unit\w*|unitari\w|al (?:kg|chilo|litro|metro|pezzo|giorno)|l'ora|all'ora|tariff\w*|percent\w*|media|medio|saldo|anno|n\.?|num\w*|codice|tavolo|posto|telefono|cap|eta|data|ora|entrata|uscita|dalle|alle|temperatur\w*|progressiv\w*|rate|price|unit|%|id)\b|%")
_MISURE = re.compile(r"^(?:euro|eur|€|cm|mm|m|km|kg|g|gr|gradi|anni|mesi|giorni|ore|minuti|secondi|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december|"
                     r"piano|interno|scala|sera|mattina|volt[ae]|year|years|days|hours|hour|o|e|a|di|del|per|su|il|la|lo|le|x|alle|al|all|da|con)$")
_QUANTI = re.compile(r"(?<![\w.,:/-])(\d{1,5})\s([^\W\d_]{3,20})(?![\w'’-])")
_CELLA = re.compile(r"^\W{0,4}(-?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|-?\d{1,9}(?:[.,]\d{1,3})?)\s?(?:€|euro|eur|h|ore|kg|pz|pezzi)?\W{0,3}$", re.I)
MASSIMO = 120_000


def _radice(p: str) -> str:
    """adulti, adulto, adulta: la stessa cosa."""
    return re.sub(r"(?:i|e|o|a|s|es|en|er)$", "", liscio(p)) if len(p) > 3 else liscio(p)


def _numero(cella) -> float | None:
    if isinstance(cella, bool):
        return None
    if isinstance(cella, (int, float)):
        return float(cella)
    m = _CELLA.match(re.sub(r"[*_`]", "", str(cella or "")).strip())
    if not m:
        return None
    t = m[1]
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", t):
        t = t.replace(".", "").replace(",", ".")
    return float(t.replace(",", "."))


def _bello(x: float) -> str:
    return str(int(x)) if x == int(x) else f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _nelle_righe(righe: list[str]) -> list[tuple[str, str, str, str]]:
    """Gli elenchi: «Nonni: 2 adulti», «Totale tavolo 1: 7 adulti, 4 bambini»."""
    fuori, pezzo, totali = [], [], []   # pezzo: le righe dall'ultimo titolo o totale; totali: quelli gia' trovati
    for riga in righe:
        nuda = re.sub(r"[*_`#>|]", " ", riga).strip(" -•\t")
        piana = " ".join(liscio(nuda).split())
        if not piana:
            continue
        quanti = [(int(n), p) for n, p in _QUANTI.findall(re.sub(r"\([^()]{0,200}\)", " ", nuda)) if not _MISURE.match(liscio(p))]
        if _TOTALE.match(piana):
            generale = bool(_GENERALE.search(piana)) or not pezzo and len(totali) >= 2
            sopra = totali if generale and len(totali) >= 2 else pezzo
            if not _NON_SOLO_SOMMA.search(piana) and sopra is not pezzo or sopra is pezzo and len(pezzo) >= 2 and not any(_NON_SOLO_SOMMA.search(p) for p, _q in pezzo) and not _NON_SOLO_SOMMA.search(piana):
                visti: set[str] = set()
                for n, parola in quanti:
                    if (r := _radice(parola)) in visti:   # «7 foto, piu' 2 foto doppie»: il totale e' il primo
                        continue
                    visti.add(r)
                    voci = [sum(k for k, p in q if _radice(p) == r) for _p, q in sopra if any(_radice(p) == r for _k, p in q)]
                    if len(voci) >= 2 and sum(voci) != n and not any([p for _k, p in q].count(parola) > 1 for _p, q in sopra):
                        fuori.append((nuda[:60], parola, str(n), _bello(sum(voci))))
            if not generale:
                totali.append((piana, [(next((int(g) for _r, c, s, g in fuori if c == p and s == str(n) and _r == nuda[:60]), n), p) for n, p in quanti]))
            pezzo = []
        elif not quanti and (riga.lstrip().startswith("#") or len(piana) < 50 and not re.search(r"[:,;]\s?\w", piana)):   # un titolo: comincia un altro pezzo
            pezzo = []
        else:
            pezzo.append((piana, quanti))
    return fuori


def _nella_tabella(righe: list[list]) -> list[tuple[str, str, str, str]]:
    """La riga «Totale» contro la somma della sua colonna."""
    if len(righe) < 4 or len(righe) > 2000:
        return []
    testa, fuori, da = [liscio(re.sub(r"[*_`]", "", str(c if c is not None else ""))).strip() for c in righe[0]], [], 1
    if any(_numero(c) is not None for c in righe[0][1:]):
        return []
    for i, r in enumerate(righe[1:], 1):
        nome = liscio(re.sub(r"[*_`]", "", next((str(c) for c in r if str(c if c is not None else "").strip()), ""))).strip()
        if not _TOTALE.match(nome):
            continue
        sopra = righe[da:i]
        da = i + 1
        if len(sopra) < 2 or any(_NON_SOLO_SOMMA.search(liscio(" ".join(str(c if c is not None else "") for c in s))) for s in sopra) or _NON_SOLO_SOMMA.search(nome):
            continue
        for k in range(1, len(r)):
            scritto = _numero(r[k])
            if scritto is None or k < len(testa) and _COLONNA_NO.search(testa[k]) or k >= len(testa):
                continue
            celle = [s[k] if k < len(s) else "" for s in sopra]
            numeri = [_numero(c) for c in celle]
            pieni = [n for n in numeri if n is not None]
            if len(pieni) < 2 or any(n is None and re.search(r"\d", str(c if c is not None else "")) for n, c in zip(numeri, celle)):   # «2 o 3», «circa 10»: non si sa
                continue
            giusto = round(sum(pieni), 2)
            if abs(giusto - scritto) > 0.011 + 0.005 * len(pieni) * (any(n != int(n) for n in pieni)):
                fuori.append((" ".join(str(r[0] or "Totale").replace("*", "").split())[:40] or "Totale", testa[k] or f"colonna {k + 1}", _bello(scritto), _bello(giusto)))
    return fuori


def _tabelle(testo: str) -> tuple[list[list[list[str]]], list[str]]:
    """(le tabelle scritte coi «|», le altre righe)."""
    tabelle, altre, aperta = [], [], []
    for r in [*testo.split("\n"), ""]:
        if r.count("|") >= 2:
            celle = [c.strip() for c in r.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in celle):
                aperta.append(celle)
            continue
        if aperta:
            tabelle.append(aperta)
            aperta = []
        altre.append(r)
    return tabelle, altre


def sbagliate(testo) -> list[tuple[str, str, str, str]]:
    """I totali scritti che non tornano con quello che hanno sopra."""
    if not isinstance(testo, str) or len(testo) > MASSIMO or not re.search(r"(?i)\b(?:total|tutto|somma|summe|gesamt|sum)", testo):
        return []
    tabelle, righe = _tabelle(re.sub(r"(?s)```.*?```", " ", testo))
    return [*(x for t in tabelle for x in _nella_tabella(t)), *_nelle_righe(righe)][:12]


def _testi(x, quanto: int = 0) -> list:
    """I testi e le tabelle dentro agli argomenti di crea_file, comunque annidati."""
    if quanto > 6:
        return []
    if isinstance(x, str):
        if x[:1] in "[{":
            try:
                return _testi(json.loads(x), quanto + 1)
            except (ValueError, RecursionError):
                pass
        return [x]
    if isinstance(x, dict):
        if isinstance(x.get("righe"), list) and isinstance(x.get("intestazioni") or x.get("colonne"), list):
            return [[x.get("intestazioni") or x.get("colonne"), *x["righe"]]]
        titolo, corpo = x.get("titolo"), [v for k, v in x.items() if k not in ("titolo", "formato", "nome")]
        return [*([f"# {titolo}"] if isinstance(titolo, str) and titolo else []), *(t for v in corpo for t in _testi(v, quanto + 1))]
    if isinstance(x, list):
        if x and all(isinstance(r, list) for r in x) and any(len(r) > 1 for r in x):
            return [x]
        if x and all(isinstance(r, (str, int, float)) for r in x):
            return ["\n".join(map(str, x))]
        return [t for v in x for t in _testi(v, quanto + 1)]
    return []


def nel_documento(a) -> list[tuple[str, str, str, str]]:
    """Lo stesso per quello che sta per scrivere in un file: {"sezioni": [{"titolo", "testo"}…]}, {"fogli": [{"righe": [[…]]}]}, {"testo": "…"}."""
    if not isinstance(a, dict):
        return []
    fuori, righe = [], []
    for t in _testi({k: a[k] for k in ("testo", "sezioni", "tabella", "tabelle", "fogli", "righe", "punti", "contenuto") if a.get(k)}):
        if isinstance(t, str):
            righe.append(t)
        elif all(isinstance(r, list) for r in t):
            fuori += _nella_tabella(t)
    return [*fuori, *sbagliate("\n".join(righe))][:12]


def dette(quali: list) -> str:
    return "; ".join(f"«{riga}»: {cosa} {giusto}, non {scritto}" for riga, cosa, scritto, giusto in quali[:8])


def fermo(stato: dict, a) -> str:
    """Sta per scrivere un documento con un totale sommato male. "" = torna, o non si sa. Due volte al massimo."""
    if stato.get("somme_dette", 0) >= 2 or not (no := nel_documento(a)):
        return ""
    stato["somme_dette"] = stato.get("somme_dette", 0) + 1
    return (f"NON FATTO: i totali non tornano con le righe che hanno sopra. Rifatti dal programma: {dette(no)}. Ricontrolla prima le righe una per una (chi c'e', chi non viene, chi va tolto), perche' una di troppo o una in meno cambia la somma; poi rifai questa stessa chiamata coi "
            "totali giusti. Se un totale comprende qualcosa che nelle righe non c'e', scrivi anche quello.")


def manca(stato: dict, risposta) -> str:
    """La risposta ha un totale che non torna con le sue righe."""
    if stato.get("somme_risposta") or not (no := sbagliate(risposta)):
        return ""
    stato["somme_risposta"] = True
    return (f"Nella risposta i totali non tornano con le righe che hanno sopra. Rifatti dal programma: {dette(no)}. Controlla le righe una per una, correggi i totali (e tutto quello che viene da li'), e ridai la risposta intera. Se hai scritto gli stessi numeri in un file, correggi anche quello.")
