"""«L'elenco dei libri è nel PDF, quelli che le passa la cugina sono nel Word: mi fai la lista di quelli che restano da comprare? Guarda il codice» (1/1/2027).

Provando Jack con un'AI vera: tre libri li aveva visti in tutti e due gli elenchi, l'aveva anche scritto, e li ha lasciati nel foglio per la libreria e nel totale. Due elenchi in documenti diversi, con codici scritti
«5550-2127» e «5550 2127»: se un codice c'e' anche di la' lo dice il computer.
- nota():   sotto ai documenti letti: quali codici stanno in tutti e due, quali in uno solo, e dove il titolo e' quasi uguale e il codice no (un'altra edizione, un altro modello);
- fermo():  nel foglio «quelli che restano» ce n'e' uno che sta in tutti e due: una volta glielo si dice.
Due fogli Excel fra loro li confrontano gia' altri (confronta, due elenchi)."""
from __future__ import annotations

import itertools
import json
import re

from . import estranei
from .quale_riga import liscio

_CODICE = re.compile(r"(?<![\w.,/€$-])(?:[A-Z]{1,4}[ .-]?)?\d[\d]*(?:[ .-]\d+){0,5}(?:[ .-]?[A-Z]{1,2})?(?![\w/]|[.,]\d)")
_NON_UN_CODICE = re.compile(r"(?:19|20)\d\d-\d\d-\d\d|\d{1,2}[.-]\d{1,2}[.-](?:19|20)\d\d|(?:19|20)\d\d|\d{1,3}(?:\.\d{3})+|\+?39[ .]?3\d\d.*|3\d\d[ .-]?\d{6,7}|3\d\d(?:[ .-]\d{2,4}){2,3}|\d{1,2}[.]\d\d")
_PARLA_DI_CODICI = re.compile(r"\b(?:codic[ei]|isbn|ean|sku|matricol[ae]|numer[oi] di serie|seriali?|codes?|barcodes?|part numbers?)\b", _I := re.IGNORECASE)
_RESTANO = re.compile(r"\b(?:rest(?:a|ano|erebbero)|manc(?:a|ano)|da (?:comprare|ordinare|prendere|acquistare|comperare)|che non (?:ho|abbiamo|ha|hanno|c['’]?(?:è|e'|sono))|non ce l['’]?(?:ho|ha|abbiamo)|left|missing|still need|to buy)\b", _I)
_A_CONFRONTO = re.compile(r"\b(?:confront\w*|in comune|tutt[ie] e due|entramb[ie]|combaci\w*|corrispond\w*|coincid\w*|divers[ie]|differen\w*|doppi\w*|uguali|stess[ie]|(?:ho|abbiamo|ha|hanno) gi[aà]|gi[aà] (?:ho|abbiamo|ha|hanno|pres[ie]|comprat[ie]|ordinat[ie])|(?:mi|ci|le|gli) (?:pass|prest|regal|d[aà])\w*|toglien\w*|tranne|esclus\w*|compare|both|already|in common|match\w*)\b", _I)
_FOGLI = (".xlsx", ".xlsm", ".xls", ".csv", ".ods", ".tsv")
_DI_CONTORNO = re.compile(r"\b(?:codic[ei]|cod|isbn|ean|art|articolo|euro|eur|prezzo|n|nr|num|numero)\b\.?|[€$:;|·•—–-]|\d[\d.,]*", _I)


# «Codice» detto nella richiesta o scritto nei documenti: senza, un numero uguale e' un CAP, un prezzo o un telefono («41121 Modena»: Ugo non aveva pagato, e spariva perche' abita dove abita Ada, 1/1/2027)
_CODICE_SCRITTO = re.compile(r"\b(?:codic[ei](?! (?:fiscal|postal|civil|penal|dell|del |di avviamento|sdi|univoc))|cod\.|isbn|ean|sku|matricol[ae]|articolo n|art\. ?\d|serial[ei]?|part number|barcode)", _I)
_QUANTO = re.compile(r"\s{0,2}(?:(?:€|\$|£|euro\b|eur\b)(?!\s{0,2}\d)|kg\b|gr?\b|km\b|m[qc]\b|cm\b|mm\b|ml\b|lt?\b|pz\b|pezzi\b|anni\b|ore\b|copie\b|pagine\b|%)", _I)
_DAVANTI = re.compile(r"(?:€|\$|£|euro|tel(?:efono)?\.?|cell(?:ulare)?\.?|fax|whatsapp|cap|p\.? ?iva|partita iva|iban|n° civico|via [^,;|]{2,40},?|viale [^,;|]{2,40},?|corso [^,;|]{2,40},?|piazza [^,;|]{2,40},?)\s{0,2}:?\s{0,2}$", _I)
_INDIRIZZO = re.compile(r"\b(?:via|viale|vicolo|piazza|piazzale|corso|largo|strada|contrada|localit[aà]|frazione)\s", _I)
_FISSO = re.compile(r"\+?(?:39)?\s?0\d{1,3}[ ./-]\d{5,8}")


def _non_e_un_codice(riga: str, m: re.Match) -> bool:
    c = m[0].strip()
    return bool(_NON_UN_CODICE.fullmatch(c) or _FISSO.fullmatch(c) or _QUANTO.match(riga, m.end()) or _DAVANTI.search(riga[max(0, m.start() - 48):m.start()])
                or re.fullmatch(r"\d{5}", c) and (_INDIRIZZO.search(riga) or re.match(r"\s[A-ZÀ-Ý][a-zà-ÿ]+\s*(?:\([A-Z]{2}\)|$|[,;|])", riga[m.end():])))


def _nudo(c: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", c.upper())


def _solo(dove) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


def codici(testo) -> dict[str, tuple[str, str]]:
    """{codice senza trattini: (com'e' scritto, la riga col suo nome)}. Il nome puo' stare nella riga prima."""
    fuori, prima, doppi = {}, "", set()
    for riga in str(testo or "")[:400_000].split("\n"):
        netta = " ".join(riga.split())
        if not netta:
            continue
        corta = netta[:2000]
        trovati = [m[0] for m in _CODICE.finditer(corta) if 4 <= len(_nudo(m[0])) <= 18 and sum(x.isdigit() for x in m[0]) >= 3 and not _non_e_un_codice(corta, m)]
        nome = _DI_CONTORNO.sub(" ", _CODICE.sub(" ", netta))
        da_solo = len(re.findall(r"[^\W\d_]{3,}", nome)) < 2 or re.match(r"\W*(?:codice|cod\.?|isbn|ean)\b", netta, _I)
        for c in dict.fromkeys(trovati):
            n, riga_sua = _nudo(c), (f"{prima} / {netta}" if da_solo and prima else netta)[:150]
            if n in fuori and _nome(fuori[n][1], fuori[n][0]) != _nome(riga_sua, c):   # lo stesso numero su due cose diverse: non e' il codice di nessuna
                doppi.add(n)
            fuori.setdefault(n, (c.strip(), riga_sua))
        if not trovati:
            prima = netta[:100]
    return {c: v for c, v in fuori.items() if c not in doppi}


def _nome(riga: str, codice: str) -> set[str]:
    return set(re.findall(r"[a-z]{3,}", liscio(_DI_CONTORNO.sub(" ", riga.replace(codice, " "))))) - {"comprare", "presta", "scuola", "lo", "da"}


def confronta(a: str, b: str) -> dict | None:
    """{"tutti": {codice: (com'e' in a, riga in a, riga in b)}, "solo_a", "solo_b", "quasi": {codice di a: codice di b}}. None = non sono due elenchi con gli stessi codici."""
    ca, cb = codici(a), codici(b)
    lunghi = [n for n in {len(c) for c in ca} & {len(c) for c in cb}]
    if not lunghi:
        return None
    quanto = max(lunghi, key=lambda n: (len({c for c in ca if len(c) == n} & set(cb)), min(sum(len(c) == n for c in ca), sum(len(c) == n for c in cb))))
    ca, cb = ({c: v for c, v in x.items() if len(c) == quanto} for x in (ca, cb))
    tutti = [c for c in ca if c in cb]
    if min(len(ca), len(cb)) < 2 or not tutti or max(len(ca), len(cb)) > 3000:
        return None
    solo_a, solo_b, quasi = {c: v for c, v in ca.items() if c not in cb}, {c: v for c, v in cb.items() if c not in ca}, {}
    if len(solo_a) * len(solo_b) <= 250_000:
        nomi_b = {c: _nome(v[1], v[0]) for c, v in solo_b.items()}
        for c, v in solo_a.items():
            suo = _nome(v[1], v[0])
            vicini = [(len(suo & n) / max(1, min(len(suo), len(n))), d) for d, n in nomi_b.items() if len(suo & n) >= 2]
            if vicini and max(vicini)[0] >= 0.75:
                quasi[c] = max(vicini)[1]
    return {"tutti": {c: (ca[c][0], ca[c][1], cb[c][1]) for c in tutti}, "solo_a": solo_a, "solo_b": solo_b, "quasi": quasi}


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto ai documenti letti. «testi»: quelli di adesso; gli altri letti prima stanno in «testi_per_il_file»."""
    detto = str(chiesto or "")[:6000]
    if not (_RESTANO.search(detto) or _A_CONFRONTO.search(detto)):   # «per ogni codice dimmi quanti pezzi»: dodici bolle con gli stessi codici, e non c'e' niente da confrontare
        return ""
    letti = {**(stato.get("testi_per_il_file") or {}), **testi}
    if len([t for t in letti.values() if len(codici(t)) >= 2]) > 4:   # un mucchio di bolle, non due elenchi
        return ""
    fuori = ""
    for a, b in itertools.combinations(list(letti)[:8], 2):
        if not (_PARLA_DI_CODICI.search(detto) or _CODICE_SCRITTO.search(letti[a][:100_000]) or _CODICE_SCRITTO.search(letti[b][:100_000])):
            continue
        if (a not in testi and b not in testi) or a.lower().endswith(_FOGLI) and b.lower().endswith(_FOGLI) or {a, b} in stato.setdefault("codici_guardati", []):
            continue
        stato["codici_guardati"].append({a, b})
        if not (x := confronta(letti[a], letti[b])):
            continue
        stato["codici_in_comune"] = {"a": a, "b": b, **x}
        riga = lambda c, v: f"{v[1]}"  # noqa: E731
        quasi = lambda c: f" [di la' c'e' quasi lo stesso nome con un altro codice, {x['solo_b'][x['quasi'][c]][0]}: «{x['solo_b'][x['quasi'][c]][1]}». Non e' lo stesso]" if c in x["quasi"] else ""  # noqa: E731
        fuori += (f"\n\nCODICI CONFRONTATI dal computer fra «{_solo(a)}» e «{_solo(b)}» (trattini e spazi non contano):\n- Stanno in tutti e due ({len(x['tutti'])}): " + "; ".join(f"{v[0]} ({v[1]})" for v in list(x["tutti"].values())[:60]) + "."
                  + f"\n- Solo in «{_solo(a)}» ({len(x['solo_a'])}): " + ("; ".join(riga(c, v) + quasi(c) for c, v in list(x["solo_a"].items())[:60]) or "nessuno") + "."
                  + f"\n- Solo in «{_solo(b)}» ({len(x['solo_b'])}): " + ("; ".join(riga(c, v) for c, v in list(x["solo_b"].items())[:60]) or "nessuno") + "."
                  + "\nSe l'utente vuole quelli che restano o che mancano, quelli in tutti e due non ci vanno, ne' nell'elenco ne' nel totale. Le altre cose scritte accanto (chi lo mette, annullato) contano anche loro.")
    return fuori


def fermo(stato: dict, a: dict) -> str:
    """Nell'elenco di quelli che restano ce n'e' uno che sta in tutti e due. "" = va bene, o l'ha gia' sentito."""
    x = stato.get("codici_in_comune")
    if not x or stato.get("codici_detti") or not isinstance(a, dict) or not _RESTANO.search(str(estranei.intera(stato) or "")[:6000]):
        return ""
    dentro = {k: a[k] for k in ("righe", "testo", "sezioni", "fogli", "tabella", "contenuto", "valori", "dati") if k in a}
    scritti = codici(json.dumps(dentro, ensure_ascii=False).replace('", "', "\n").replace('"', " ").replace("\\n", "\n").replace("[", "\n").replace("]", "\n").replace("{", "\n").replace("}", "\n").replace(";", "\n"))
    comuni, restano = [c for c in x["tutti"] if c in scritti], [c for c in x["solo_a"] if c in scritti]
    if not comuni or not restano and len(comuni) == len(x["tutti"]):   # e' l'elenco di quelli che ha gia'
        return ""
    stato["codici_detti"] = True
    return (f"NON CREATO ANCORA: fra quelli da scrivere ci sono {len(comuni)} codici che stanno sia in «{_solo(x['a'])}» sia in «{_solo(x['b'])}»: " + "; ".join(f"{x['tutti'][c][0]} ({x['tutti'][c][1]})" for c in comuni[:20])
            + ". Se l'utente vuole quelli che restano, toglili dall'elenco e dal totale e rifai la somma con calcola. Se li hai messi apposta in una parte separata, ripeti la stessa chiamata.")
