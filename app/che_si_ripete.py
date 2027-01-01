"""«Nell'estratto conto, quali abbonamenti mi stanno ancora scalando tutti i mesi, e in un anno quanto fa? L'affitto e la luce non contarli» (1/1/2027).

Provando Jack con un'AI vera: il telefono, che l'utente aveva detto di non contare, era nell'elenco e nel totale, e il conto dell'anno era sbagliato di 130 euro. Quali spese tornano ogni mese, quanto costano adesso, quali non ci
sono piu' e quanto fanno in un anno lo conta un programma, leggendo i movimenti riga per riga:
- torna ogni mese chi c'e' una volta al mese, intorno allo stesso giorno, in almeno due mesi, e anche nell'ultimo;
- «prezzo fisso» se l'importo e' sempre quello, o e' cambiato una volta e poi e' rimasto (l'aumento si dice); se cambia ogni volta (la luce, la spesa) lo si mette a parte;
- chi nell'ultimo mese non c'e' piu', o ha una disdetta, e' finito;
- quello che l'utente dice di non contare resta fuori.

- nota(stato, chiesto, testi): i conti fatti, da mettere sotto al documento letto.
- manca(stato, risposta): la risposta conta una cosa da non contare, o dice un altro totale. Una volta sola.

Solo regole, sta sul server."""
from __future__ import annotations

import re
from datetime import date

from .quale_riga import liscio

MASSIMO, VOCI = 600_000, 40
_CHIEDE = re.compile(r"\b(?:abbonament\w|ricorrent\w|(?:ogni|tutti i) mes[ei]|mensil\w|fiss[ei]|subscriptions?|recurring|every month|monthly)\b")
_CONTO = re.compile(r"\b(?:estratt\w (?:conto|della banca)|estrattoconto|movimenti|lista movimenti|conto corrente|carta di credito|bank statement|statement|banca|bank)\b")
_DATA = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?![\d/-])|(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?!\d)")
_CIFRA = re.compile(r"(?<![\w.,/+-])(?P<s>[+\-−–]\s?)?(?:€\s?|eur\s)?(?P<n>\d{1,3}(?:[.\s]\d{3}){1,3},\d{2}|\d{1,7}[.,]\d{2}|\d{1,7}(?=\s?(?:€|eur)))(?P<d>\s?[-−])?(?:\s?(?:€|eur\b|euro\b))?(?![\w/]|[.,]\d)", re.I)
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre gen feb mar apr mag giu lug ago set ott nov dic january february march april may june july august september october november december".split()
_POCO = frozenset((*_MESI, *"addebito pagamento pag pos carta sdd sepa direct debit rata quota mese del della dei di da a al il la lo le per con n nr num numero ref rif operazione op data valuta ore presso contactless online internet euro eur spa srl sas snc it com www".split()))
_FINITO = re.compile(r"\b(?:disdett\w|disdic\w+|cessat\w|cessazion\w|annullat\w|chius\w|recess\w|cancell\w+|cancell?ed|terminated|rimbors\w+|refund\w*)\b")
_NON_CONTARE = re.compile(r"(?P<prima>[^.;!?\n]{3,120}?)\b(?:non (?:(?:l[oiae]|me l[oiae]|ce l[oiae]) )?(?:cont\w+|calcol\w+|mett\w+|consider\w+|inclu\w+|guard\w+|tocc\w+)|lasci\w+ (?:fuori|stare|perdere|da parte)|esclud\w+|toglil[oiae]|don't count|leave out|ignore)"
                          r"|\b(?:non (?:cont|calcol|mett|consider|inclu|guard)\w{1,6}|lascia(?:mi)? (?:fuori|stare|perdere)|esclud\w{1,4}|esclus\w|tranne|eccetto|a parte|senza contare|senza|don't count|leave out|except|ignore)\b(?P<dopo>[^.;!?\n]{3,120})")
_COME = {"luce": "luce energia elettric enel gas", "gas": "gas energia luce", "bollett": "luce gas energia acqua elettric", "telefon": "telefon mobile telecom tim vodafone wind iliad fastweb cellular", "cellular": "telefon mobile cellular", "affitt": "affitt locazion canone casa", "mutu": "mutu", "internet": "internet fibra adsl",
         "assicur": "assicur polizz", "palestr": "palestr fitness gym", "music": "music spotify", "rent": "affitt rent", "phone": "telefon mobile phone", "stipend": "stipend", "condomin": "condomin", "acqua": "acqua idric"}
_EURO = lambda v: f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")  # noqa: E731


def _giorno(m: re.Match) -> date | None:
    try:
        if m[4]:
            return date(int(m[4]), int(m[5]), int(m[6]))
        a = int(m[3])
        return date(a + 2000 if a < 100 else a, int(m[2]), int(m[1]))
    except ValueError:
        return None


def _chi(t: str) -> tuple[str, ...]:
    """Le parole che dicono a chi vanno i soldi: senza numeri, mesi e «addebito SDD»."""
    parole = [p for p in re.findall(r"[^\W\d_]+", liscio(t)) if len(p) > 1 and p not in _POCO]
    return tuple(parole[:6])


def movimenti(testo) -> list[dict]:
    """[{quando, quanto (meno = esce), chi, come}]. [] = non si capisce come sono fatti."""
    fuori, piu_d_una = [], 0
    for riga in str(testo or "")[:MASSIMO].splitlines()[:20_000]:
        riga = riga[:400]
        date_ = list(_DATA.finditer(riga))
        if not date_ or not (quando := _giorno(date_[0])):
            continue
        resto = _DATA.sub(lambda m: " " * len(m[0]), riga)
        cifre = list(_CIFRA.finditer(resto))
        if not cifre:
            continue
        col_segno = [c for c in cifre if c["s"] or c["d"]]
        if len(cifre) > 1 and len(col_segno) != 1:   # dare, avere, saldo: quale sia non si sa
            piu_d_una += 1
            continue
        c = (col_segno or cifre)[0]
        n = c["n"].replace(" ", "")
        n = float(n.replace(".", "").replace(",", ".")) if "," in n else float(n)
        come = " ".join(re.sub(r"[|;\t]+", " ", resto[:c.start()] + " " + resto[c.end():]).split()).strip(" -–—€")
        if chi := _chi(come):
            fuori.append({"quando": quando, "quanto": -n if (c["s"] or "").strip() in ("-", "−", "–") or c["d"] else n if c["s"] else None, "n": n, "chi": chi, "come": come[:80]})
    if piu_d_una > len(fuori) / 5:
        return []
    if fuori and all(m["quanto"] is None for m in fuori):   # senza segni: e' una carta, sono tutte uscite
        fuori = [{**m, "quanto": -m["n"]} for m in fuori]
    elif any(m["quanto"] is None for m in fuori):   # «+» le entrate, e le uscite senza niente; o il contrario
        meno = any(m["quanto"] is not None and m["quanto"] < 0 for m in fuori)
        fuori = [{**m, "quanto": m["quanto"] if m["quanto"] is not None else m["n"] if meno else -m["n"]} for m in fuori]
    return fuori


def _stesso(a: tuple, b: tuple) -> bool:
    """«LA VOCE DELLA VALLE DIGITALE» e «LA VOCE DELLA VALLE DISDETTA CONFERMATA»: le prime parole uguali."""
    return a == b or a[:2] == b[:2] and len(set(a) & set(b)) >= min(len(a), len(b), 3)


_ARTICOLI, _LEGA = frozenset("il lo la i gli le l un una quello quella quelli quelle del della dei delle the".split()), frozenset(("e", "ed", "o", "ne", "and", "or"))
_ALTRO = frozenset("dimmi dammi fammi mostrami metti guarda vedi poi quanto quali quale che se anche invece tell show".split())


def _indietro(parole: list[str], una: bool) -> list[str]:
    """«…ai prezzi di adesso, l'affitto, la luce e il telefono»: telefono, luce, affitto. «La palestra e la musica, l'affitto e la luce»: solo gli ultimi due."""
    prese, dalla_virgola, lega = [], None, False
    for i in range(len(parole) - 1, -1, -1):
        p = parole[i]
        if p == ",":
            dalla_virgola = len(prese)
        elif p in _LEGA:
            if dalla_virgola is not None and lega:
                return prese[:dalla_virgola]
            lega = True
        elif p not in _ARTICOLI:
            if i and parole[i - 1] not in _ARTICOLI | _LEGA | {","} or p in _ALTRO:
                break
            prese.append(p)
            if una:
                break
    return prese


def _avanti(parole: list[str]) -> list[str]:
    prese = []
    for i, p in enumerate(parole):
        if p in _ALTRO or p not in _ARTICOLI | _LEGA | {","} and i and parole[i - 1] not in _ARTICOLI | _LEGA | {","}:
            break
        if p not in _ARTICOLI | _LEGA | {","}:
            prese.append(p)
    return prese


def _esclusi(chiesto) -> list[str]:
    """Le radici delle cose da non contare: «l'affitto la luce e il telefono non contarli»."""
    t, fuori = re.sub(r"['’]", " ", liscio(str(chiesto or "")[:6000])), []
    for m in _NON_CONTARE.finditer(t):
        parole = re.findall(r"[^\W\d_]+|,", m["dopo"] or m["prima"])
        sola = bool(re.search(r"(?:l[oa]|it)\b(?: (?:fuori|stare|perdere|da parte))?$", m[0]))
        for p in _avanti(parole[:14]) if m["dopo"] else _indietro(parole[-16:], sola):
            if (r := next((r for r in _COME if p.startswith(r)), "")) and r not in fuori:
                fuori.append(r)
    return fuori


def _da_lasciare(chi: tuple, esclusi: list[str]) -> str:
    return next((r for r in esclusi if any(p.startswith(s) for p in chi for s in _COME[r].split())), "")


def conta(mosse: list[dict], esclusi: list[str] = ()) -> dict | None:
    """{"fisse": [{come, prezzo, era, da}], "cambiano": [...], "finite": [...], "fuori": [...], "mese", "anno"}. None = meno di due mesi, o niente che si ripete."""
    mesi = sorted({(m["quando"].year, m["quando"].month) for m in mosse})
    if len(mesi) < 2:
        return None
    gruppi: list[list[dict]] = []
    for m in sorted(mosse, key=lambda x: x["quando"]):
        if g := next((g for g in gruppi if _stesso(g[0]["chi"], m["chi"])), None):
            g.append(m)
        else:
            gruppi.append([m])
    c = {"fisse": [], "cambiano": [], "finite": [], "fuori": [], "ultimo": mesi[-1], "mesi": mesi}
    for g in gruppi:
        uscite = [m for m in g if m["quanto"] < 0]
        suoi = sorted({(m["quando"].year, m["quando"].month) for m in uscite})
        if not uscite:
            continue
        finita = any(m["quando"] >= uscite[-1]["quando"] and _FINITO.search(liscio(m["come"])) for m in g)
        prezzi = [round(-m["quanto"], 2) for m in uscite]
        una_al_mese = len(uscite) == len(suoi) and max(abs(a["quando"].day - b["quando"].day) for a in uscite for b in uscite) <= 6
        quanti_prezzi = 1 + sum(a != b for a, b in zip(prezzi, prezzi[1:]))
        fila = suoi == mesi[mesi.index(suoi[0]):mesi.index(suoi[0]) + len(suoi)]
        if len(suoi) < 2 or not una_al_mese or not fila:
            if finita and len(suoi) >= 1 and una_al_mese:
                c["finite"].append({"come": uscite[0]["come"], "prezzo": prezzi[-1], "ultimo": uscite[-1]["quando"]})
            continue
        v = {"come": uscite[-1]["come"], "chi": uscite[-1]["chi"], "prezzo": prezzi[-1], "era": next((p for p in reversed(prezzi) if p != prezzi[-1]), None), "da": suoi[0], "ultimo": uscite[-1]["quando"]}
        if finita or suoi[-1] != mesi[-1]:
            c["finite"].append(v)
        elif _da_lasciare(v["chi"], esclusi):
            c["fuori"].append(v)
        elif quanti_prezzi == 1 or quanti_prezzi == 2 and (len(prezzi) > 2 or abs(prezzi[0] - prezzi[1]) <= 0.35 * max(prezzi)):
            c["fisse"].append(v)
        else:
            c["cambiano"].append(v)
    if not c["fisse"] or len(c["fisse"]) > VOCI:
        return None
    c["mese"] = round(sum(v["prezzo"] for v in c["fisse"]), 2)
    c["anno"] = round(c["mese"] * 12, 2)
    return c


def nota(stato: dict, chiesto, testi: dict) -> str:
    """Sotto all'estratto conto. "" = non lo chiede, o i movimenti non si capiscono."""
    t = liscio(str(chiesto or "")[:20_000])
    if not _CHIEDE.search(t):
        return ""
    quali = [d for d, x in testi.items() if _CONTO.search(t) or _CONTO.search(liscio(f"{d} {str(x)[:600]}"))]
    mosse = [m for d in quali for m in movimenti(testi[d])]
    if len(mosse) < 5 or not (c := conta(mosse, _esclusi(t))):
        return ""
    stato["si_ripete"] = c
    nome = lambda v: v["come"]  # noqa: E731
    righe = [f"- {nome(v)}: {_EURO(v['prezzo'])} euro al mese" + (f" (prima erano {_EURO(v['era'])})" if v["era"] is not None else "") + (f", c'e' da {v['da'][1]:02d}/{v['da'][0]}" if v["da"] != c["mesi"][0] else "") for v in c["fisse"]]
    return ("\n\n(Dall'app, non dall'utente) CHE COSA SI RIPETE OGNI MESE, contato da un programma riga per riga. A prezzo fisso, e c'e' anche nell'ultimo mese:\n" + "\n".join(righe)
            + f"\nInsieme: {_EURO(c['mese'])} euro al mese, {_EURO(c['anno'])} euro in un anno ai prezzi di adesso."
            + (f"\nNon ci sono piu', e non vanno contate: {'; '.join(nome(v) for v in c['finite'])}." if c["finite"] else "")
            + (f"\nFuori perche' l'ha detto l'utente (nemmeno nell'elenco o nel totale): {'; '.join(nome(v) for v in c['fuori'])}." if c["fuori"] else "")
            + (f"\nTornano ogni mese, ma l'importo cambia: {'; '.join(nome(v) for v in c['cambiano'])}." if c["cambiano"] else "")
            + "\nUsa questi nomi e questi numeri, senza rifare i conti. Se una di queste per lui non e' un abbonamento (un affitto, una rata) toglila, e togli lo stesso importo dai due totali. Quello che si paga una volta l'anno qui non si vede.")


def _cifre(t: str) -> set[float]:
    return {round(float(m["n"].replace(" ", "").replace(".", "").replace(",", ".") if "," in m["n"] else m["n"]), 2) for m in _CIFRA.finditer(t)}


def manca(stato: dict, risposta) -> str:
    """Nell'elenco c'e' una cosa da non contare, o il totale dell'anno e' un altro."""
    c = stato.get("si_ripete")
    if not c or stato.get("si_ripete_detto") or not isinstance(risposta, str) or not risposta.strip():
        return ""
    pulita = re.sub(r"[*_`]", "", risposta[:20_000])
    righe = [r for r in pulita.splitlines() if re.match(r"\s*(?:\||[-•]|\d{1,2}[.)])", r)]
    dentro = [v for v in c["fuori"] if any(set(v["chi"][:2]) <= set(_chi(r)) and round(v["prezzo"], 2) in _cifre(r) for r in righe)]
    cifre = _cifre(pulita) | {float(m[1].replace(".", "")) for m in re.finditer(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})*|\d+)(?=\s?(?:€|euro))(?![.,]\d)", pulita)}
    # se ne puo' aver tolta una che per lui non e' un abbonamento: il totale di quelle che restano va bene
    buoni = {c["anno"], float(round(c["anno"]))} | {x for v in c["fisse"] for x in (round(c["anno"] - 12 * v["prezzo"], 2), float(round(c["anno"] - 12 * v["prezzo"])))}
    parla = re.search(r"\b(?:all'anno|l'anno|in un anno|annu\w+|a year|per year|yearly)\b", liscio(pulita).replace("’", "'"))
    storto = bool(parla) and not cifre & buoni
    if not dentro and not storto:
        return ""
    stato["si_ripete_detto"] = True
    return ((f"hai contato {'; '.join(v['come'] for v in dentro)}, e l'utente ha detto di non contarle. " if dentro else "") + f"I conti giusti li ha fatti un programma: {'; '.join(v['come'] + ' ' + _EURO(v['prezzo']) for v in c['fisse'])}; insieme {_EURO(c['mese'])} euro al mese e "
            f"{_EURO(c['anno'])} euro in un anno. Ridai la risposta per intero con questi nomi e questi numeri")
