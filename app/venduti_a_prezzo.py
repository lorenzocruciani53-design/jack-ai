"""«Tazza grande: consegnate 12, vendute 7, rimaste 5. Prezzo 18,00 euro l'una»: fa 126 euro, non 18 (27/12/2026).

I resoconti di quattro negozi in conto vendita, con un'AI vera: sotto a ogni documento i «numeri di ogni riga» di Jack sommavano i prezzi di un pezzo solo (18 + 22,50 + 64 = 104,50), e l'AI ha usato quelli. E di
due resoconti di dicembre, uno «annulla e sostituisce» l'altro. Qui il conto lo fa il codice:
- vendite():      le righe con quanti pezzi e quanto costa l'uno, in un elenco, in una frase o in una tabella. Se una riga non si capisce, niente: un numero falso dato per certo e' peggio;
- nota():         il conto riga per riga, sotto al documento;
- solo_prezzi():  sono prezzi di un pezzo: la loro somma non dice niente, e non si scrive;
- per_cartella(): i documenti divisi per negozio, per cliente…: quanto fa ognuno, senza quello che e' stato sostituito.
Solo regole, sul server."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from .quale_riga import liscio

_N = r"\d{1,6}(?:[.,]\d{3}){0,2}(?:[.,]\d{1,2})?"
_L_UNO = r"(?:l\s?['’]\s?un[oa]|cadaun[oa]|ciascun[oa]|cad\b\.?|al pezzo|a pezzo|each|apiece|a piece|per piece|das st[uü]ck|pro st[uü]ck|(?:la )?pi[eè]ce|chacune?|l['’]unit[eé]|cada un[oa]|la unidad)"
_PREZZO = re.compile(rf"(?<![\w.,])(?:(?:€|\$|£) ?(?P<a>{_N})|(?P<b>{_N}) ?(?:€|euro\b|eur\b|\$|£))(?: ?\([^()\n]{{0,20}}\))?,? ?{_L_UNO}", re.I)
_VENDUTI = r"(?:vendut[aeio]|sold|verkauft|vendu(?:e?s?)|vendid[oa]s?)"
_QUANTI_V = re.compile(rf"\b{_VENDUTI}\b ?[:=]? ?(?P<a>\d{{1,5}})\b(?![.,]\d)|(?<![\d.,/])(?P<b>\d{{1,5}}) {_VENDUTI}\b", re.I)
_NUMERO = re.compile(r"(?<![\w.,/-])\d{1,5}(?![\w/]|[.,]\d)")
_ALTRE_QUANTE = re.compile(r"\b(?:consegnat|portat|rimast|rest[ao]|avanza|in negozio|delivered|left|remaining|geliefert|[uü]brig|livr[eé]|entregad)", re.I)
_COL_VENDUTI = re.compile(rf"(?:pezzi |quantit[aà] |n\.? ?)?{_VENDUTI}(?: \(?pezzi\)?)?", re.I)
_COL_PREZZO = re.compile(r"(?:prezzo|costo|price|preis|prix|precio)(?: (?:unitario|unit\.?|di vendita|al pezzo|l['’]uno|cad\.?|each|unitaire)|)(?: ?\(?(?:€|euro|eur)\)?)?", re.I)
_SOSTITUISCE = re.compile(r"\b(?:sostituisce|sostituisc[ae]|replaces|supersedes|ersetzt|remplace|sustituye|reemplaza)\b(?P<che>[^\n]{0,80})", re.I)
_GIORNO = re.compile(r"\b(\d{1,2}) (gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december)\b"
                     r"|\b(\d{1,2})[/.-](\d{1,2})\b")


def _val(x) -> Decimal | None:
    c = re.sub(r"[€$£\s]|euro?\b", "", str(x or ""), flags=re.I)
    if not re.fullmatch(r"\d[\d.,]{0,14}", c):
        return None
    if "," in c and "." in c:
        c = c.replace(".", "").replace(",", ".") if c.rfind(",") > c.rfind(".") else c.replace(",", "")
    elif re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", c):
        c = re.sub(r"[.,]", "", c)
    try:
        return Decimal(c.replace(",", "."))
    except InvalidOperation:
        return None


def euro(d: Decimal) -> str:
    return f"{d:.2f}".replace(".", ",")


def _di_tabella(righe: list[str]) -> list[tuple[str, Decimal, Decimal]] | None:
    """Una tabella con una colonna «Venduti» e una «Prezzo», e nessun totale gia' scritto."""
    for i, riga in enumerate(righe):
        nomi = [c.strip() for c in riga.split("|")]
        v, p = ([j for j, n in enumerate(nomi) if come.fullmatch(n)] for come in (_COL_VENDUTI, _COL_PREZZO))
        if len(v) != 1 or len(p) != 1 or any(re.search(r"\b(?:total|importo|incass|amount|ricav)", liscio(n)) for n in nomi):
            continue
        fuori = []
        for r in righe[i + 1:]:
            celle = [c.strip() for c in r.split("|")]
            if len(celle) < 2:
                break
            if max(v[0], p[0]) >= len(celle) or re.match(r"(?:sub)?total", liscio(celle[0])):
                return None
            q, u = _val(celle[v[0]]), _val(celle[p[0]])
            if q is None or u is None:
                return None
            fuori.append((celle[0][:50], q, u))
        return fuori or None
    return None


def vendite(testo) -> list[tuple[str, Decimal, Decimal]]:
    """[(che cosa, quanti, prezzo di uno)]. [] = non ce ne sono, o qualcuna non si capisce."""
    righe = [" ".join(r.split()) for r in str(testo or "")[:40_000].splitlines()[:400]]
    if tabella := _di_tabella(righe):
        return tabella
    fuori = []
    for riga in righe:
        da = 0
        for m in _PREZZO.finditer(riga[:600]):
            pezzo, da = riga[da:m.start()], m.end()
            suoi = list(_QUANTI_V.finditer(pezzo))
            soli = list(_NUMERO.finditer(pezzo))
            if len(suoi) == 1:
                q, nome = suoi[0]["a"] or suoi[0]["b"], pezzo.split(":")[0] if ":" in pezzo else re.split(r"[,;.(]", pezzo[suoi[0].end():])[0] or pezzo
            elif not suoi and len(soli) == 1 and not _ALTRE_QUANTE.search(pezzo):
                q, nome = soli[0][0], re.split(r"[,;.(]", pezzo[soli[0].end():])[0] or pezzo
            else:
                return []
            prezzo = _val(m["a"] or m["b"])
            if prezzo is None:
                return []
            fuori.append((nome.strip(" -•*,:;.")[:50] or "senza nome", Decimal(q), prezzo))
    return fuori


def solo_prezzi(righe) -> bool:
    """Quasi tutte le righe dicono quanto costa un pezzo solo."""
    righe = [str(r)[:600] for r in righe]
    return bool(righe) and sum(bool(_PREZZO.search(r)) for r in righe) * 2 > len(righe)


def _conti(tutte) -> tuple[str, Decimal]:
    return "\n".join(f"{i}) {nome}: {q:f} × {euro(p)} = {euro(q * p)} €" for i, (nome, q, p) in enumerate(tutte[:40], 1)), sum((q * p for _n, q, p in tutte), Decimal(0))


def nota(testo) -> str:
    tutte = vendite(testo)
    if not tutte or len(tutte) > 40:
        return ""
    righe, totale = _conti(tutte)
    return f"\n\nCONTI GIA' FATTI da Jack, quanti pezzi per il prezzo di uno, esatti (usa questi, senza rifarli a mente):\n{righe}\nIn tutto: {euro(totale)} €."


def _giorni(testo: str) -> set[tuple[int, str]]:
    mesi = {m: str(i) for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)} | {
        m: str(i) for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
    return {(int(m[1] or m[3]), mesi.get(m[2] or "", (m[4] or "").lstrip("0"))) for m in _GIORNO.finditer(liscio(testo[:20_000]))}


def sostituiti(testi: dict) -> dict[str, str] | None:
    """{il documento che non vale piu': quello che lo sostituisce}. None = uno ne sostituisce un altro, e non si capisce quale."""
    fuori = {}
    for f, t in testi.items():
        if not (m := _SOSTITUISCE.search(str(t or ""))):
            continue
        giorni = _giorni(m["che"])
        quali = [g for g, altro in testi.items() if g != f and giorni & _giorni(str(altro or "")) and not _SOSTITUISCE.search(str(altro or ""))]
        if len(giorni) != 1 or len(quali) != 1:
            return None
        fuori[quali[0]] = f
    return fuori


_SI_TIENE = re.compile(r"\b(?:si |ne |mi )?(?:tien[ei]|tengono|trattien[ei]|trattengono|prende|prendono|keeps?|takes?) (?:per (?:se|loro) )?(?:il |the )?(\d{1,2}(?:[.,]\d)?)(?: ?(%|per ?cento|percent))?(?![\d.,]*\d)")
_IL_RESTO = re.compile(r"\b(?:il resto|the rest)\b.{0,20}\b(?:mi[oa]|me|mine|nostr[oa]|noi|ours|us)\b")


def quota(chiesto, cartella: str, tutte) -> Decimal | None:
    """«Loro si tengono il 30 per cento e il resto è mio. L'Emporio Tufo si tiene il 40»: quanto si tiene questo. None = non l'ha detto, o non e' chiaro."""
    detto = liscio(str(chiesto or "")[:6000])
    if not _IL_RESTO.search(detto):
        return None
    parole = lambda c: {p for p in re.findall(r"[^\W\d_]{4,}", liscio(c))}  # noqa: E731
    comuni = {p for p in parole(cartella) if sum(p in parole(c) for c in tutte) > 1}
    di_tutti, suoi = set(), set()
    trovate = [(f, m) for f in re.split(r"[.;!?\n]", detto) for m in _SI_TIENE.finditer(f)]
    if not any(m[2] for _f, m in trovate):
        return None
    for f, m in trovate:
        prima = set(re.findall(r"[^\W\d_]{4,}", f[:m.start()]))
        di_chi = [c for c in tutte if parole(c) - comuni and parole(c) & prima]
        (suoi if str(cartella) in map(str, di_chi) else di_tutti if not di_chi else set()).add(Decimal(m[1].replace(",", ".")))
    quale = suoi or di_tutti
    return next(iter(quale)) if len(quale) == 1 else None


def per_cartella(piano: dict[str, list[str]], testi: dict, chiesto="") -> str:
    """Divisi per negozio, quanto fa ognuno. "" = in nessuno ci sono pezzi e prezzi."""
    fatte = []
    for cartella, file in list(piano.items())[:40]:
        suoi = {f: testi.get(f) for f in file}
        via = sostituiti(suoi) if all(suoi.values()) and max(map(len, suoi.values())) < 1900 else None   # di ognuno si leggono le prime 2.000 lettere: di uno piu' lungo mancherebbe un pezzo
        if via is None:
            continue
        conti = {f: vendite(t) for f, t in suoi.items() if f not in via}
        if not conti or not all(conti.values()):
            continue
        somme = {f: _conti(v)[1] for f, v in conti.items()}
        tutto, si_tiene = sum(somme.values()), quota(chiesto, cartella, list(piano))
        fatte.append(f"- {str(cartella).replace(chr(92), '/').rsplit('/', 1)[-1]}: " + (" + ".join(f"{euro(s)} («{f}»)" for f, s in somme.items()) + " = " if len(somme) > 1 else "") + f"{euro(tutto)} €"
                     + (f"; se ne tiene il {si_tiene:f}%, all'utente resta {euro(tutto * (100 - si_tiene) / 100)} €" if si_tiene is not None else "")
                     + "".join(f"; «{v}» non e' contato, perche' «{n}» lo annulla e lo sostituisce" for v, n in via.items()))
    return "\n\nCONTI GIA' FATTI da Jack, quanti pezzi per il prezzo di uno, cartella per cartella. Sono esatti: usa questi, e le percentuali falle con calcola:\n" + "\n".join(fatte) if fatte else ""
