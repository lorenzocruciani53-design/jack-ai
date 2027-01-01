"""«Nell'estratto conto, quali abbonamenti mi stanno ancora scalando tutti i mesi, e in un anno quanto fa? L'affitto e la luce non contarli» (1/1/2027).

Provando Jack con un'AI vera: il telefono, che l'utente aveva detto di non contare, era nell'elenco e nel totale, e il conto dell'anno era sbagliato di 130 euro. Quali spese tornano ogni mese, quanto costano adesso, quali non ci
sono piu' e quanto fanno in un anno lo conta un programma, leggendo i movimenti riga per riga:
- torna ogni mese chi c'e' una volta al mese, intorno allo stesso giorno, almeno due volte, e fino alla fine dell'estratto: se si ferma al 5, quella del 12 non e' sparita, deve ancora passare;
- «prezzo fisso» se l'importo e' sempre quello, o e' cambiato una volta e poi e' rimasto (l'aumento si dice); se cambia ogni volta (la luce, la spesa) lo si mette a parte;
- chi nell'ultimo mese non c'e' piu', o ha una disdetta, e' finito;
- quello che l'utente dice di non contare resta fuori;
- quello che non si capisce (due addebiti dallo stesso nome, giorni che ballano, entra o esce, una riga che non si legge) si dice, e allora la risposta non la si giudica piu'.

- nota(stato, chiesto, testi): i conti fatti, da mettere sotto al documento letto.
- manca(stato, risposta): la risposta conta una cosa da non contare, o un totale che non e' la somma di nessun gruppo di queste voci. Una volta sola, e solo se qui si e' capito tutto.

Solo regole, sta sul server."""
from __future__ import annotations

import re
from collections import Counter
from datetime import date, timedelta

from . import scadenze_contate
from .quale_riga import liscio

MASSIMO, VOCI = 600_000, 40
_CHIEDE = re.compile(r"\b(?:abbonament\w|ricorrent\w|(?:ogni|tutti i) mes[ei]|mensil\w|fiss[ei]|subscriptions?|recurring|every month|monthly)\b")
_CONTO = re.compile(r"\b(?:estratt\w (?:conto|della banca)|estrattoconto|movimenti|lista movimenti|conto corrente|carta di credito|bank statement|statement|banca|bank)\b")
_DATA = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?![\d/-])|(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?!\d)")
_CIFRA = re.compile(r"(?<![\w.,/+-])(?P<s>[+\-−–]\s?)?(?:€\s?|eur\s)?(?P<n>\d{1,3}(?:[.\s]\d{3}){1,3},\d{2}|\d{1,3}(?:,\d{3}){1,3}\.\d{2}|\d{1,7}[.,]\d{2}|\d{1,7}(?=\s?(?:€|eur)))(?P<d>\s?[-−])?(?:\s?(?:€|eur\b|euro\b))?(?![\w/]|[.,]\d)", re.I)
# «-35» e «-7.9», come escono da un Excel: col segno, o da soli nella loro casella
_NUDA = re.compile(r"(?:(?<![^\s;|])(?P<s>[+\-−–]\s?)(?P<n>\d{1,7}(?:[.,]\d)?)|(?<![^;|])\s{0,3}(?P<n2>\d{1,7}(?:[.,]\d)?)(?P<d>\s?[-−])?)(?=\s{0,3}(?:[;|]|$))")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre gen feb mar apr mag giu lug ago set ott nov dic january february march april may june july august september october november december".split()
_POCO = frozenset((*_MESI, *"addebito pagamento pag pos carta sdd sepa direct debit rata quota mese del della dei di da a al il la lo le per con n nr num numero ref rif operazione op data valuta ore presso contactless online internet euro eur spa srl sas snc it com www".split()))
_FINITO = re.compile(r"\b(?:disdett\w|disdic\w+|cessat\w|cessazion\w|chius\w|recess\w|cancell\w+|cancell?ed|terminated)\b")
_TORNATI = re.compile(r"\b(?:annullat\w|rimbors\w+|refund\w*|storn\w+)\b")   # un rimborso puo' essere di una volta sola
_SALDO = re.compile(r"\W{0,6}(?:saldo(?:\W{0,3}$|\s(?:iniziale|finale|contabile|disponibile|precedente|attuale|liquido|progressivo|di|al|del|a|conto|in|e)\b)|total[ei]\b|giacenza|(?:opening|closing|current)? ?balance\b)")
_ENTRATA = re.compile(r"(?<!fondo )\b(?:stipend\w+|pensione inps|pensione|accredit\w*|emolument\w*|salary|payroll|wages|a (?:vostro|vs|tuo) favore|bonific\w ricevut\w)\b")
_FORSE_ENTRA = re.compile(r"\b(?:bonific\w+|versament\w+|giroconto|deposit\w*|transfer)\b(?!.{0,20}\b(?:a favore di|disposto|uscita|per)\b)")
_FINE_DETTA = re.compile(r"\b(?:periodo|estratto|movimenti|lista|aggiornat\w|stampat\w|scaricat\w|situazione|dal|statement|period)\b")
_DOPO_DI_LI = re.compile(r"\b(?:prossim\w|scad\w+|success\w+|validit\w|next|due)\b")
_NON_CONTARE = re.compile(r"(?P<prima>[^.;!?\n]{3,120}?)\b(?:non (?:(?:l[oiae]|me l[oiae]|ce l[oiae]) )?(?:cont\w+|calcol\w+|mett\w+|consider\w+|inclu\w+|guard\w+|tocc\w+)|lasci\w+ (?:fuori|stare|perdere|da parte)|esclud\w+|toglil[oiae]|don't count|leave out|ignore|non (?:e'|e|sono) (?:un |degli |proprio )?abbonament\w|no(?=\s{0,2}(?:[.,;:!?)]|$)))"
                          r"|\b(?:non (?:cont|calcol|mett|consider|inclu|guard)\w{1,6}|lascia(?:mi)? (?:fuori|stare|perdere)|esclud\w{1,4}|esclus\w|togli(?:mi|endo|ere)?|non mi interess\w{1,5}|nemmeno|neanche|neppure|tranne|eccetto|a parte|senza contare|senza|don't count|leave out|except|ignore)\b(?P<dopo>[^.;!?\n]{3,120})")
_NEGA = re.compile(r"\b(?:non|no|senza|togli\w*|tranne|eccetto|esclu\w+|nemmeno|neanche|neppure|a parte|lasci\w+|don't|except|leave|ignore)\b")
_LUCE_GAS = r"energ\w+|edison|a2a|acea|iren|hera|eni|plenitude|sorgenia|utenz\w+|bollett\w+"
_TELEFONO = (r"telefon\w*|mobile|telecom|tim|vodafone|wind|windtre|iliad|fastweb|cellular\w*|phone", r"internet|fibra|adsl|sim")
_AFFITTO = (r"affitt\w*|locazion\w*|pigion\w*|rent|canon\w+ (?:\w{1,12} )?(?:casa|immobil\w*|appartament\w*)", r"immobil\w*|appartament\w*|casa(?! (?:editric\w|di|del\w*|vinicol\w|discografic\w)\b)|canon\w+(?! (?:\w{1,12} ){0,3}?(?:cont[oi]|cart[ae]|tv|rai|corrente)\b)")
# di chi e' il conto: (le parole con cui si e' sicuri, quelle con cui potrebbe essere). Parole intere: «gas» non e' Gaspari, «tim» non e' Timeless
_COME = {"luce": (r"luce|elettric(?:a|o|i|he|ita)|enel\w*", rf"{_LUCE_GAS}|gas"), "gas": (r"gas|metano|italgas", rf"{_LUCE_GAS}|luce|enel\w*"), "bollett": (r"bollett\w+|utenz\w+|luce|gas|metano|elettric(?:a|o|i|he|ita)|enel\w*|acqua|idric\w+|acquedott\w+", rf"{_LUCE_GAS}|{_TELEFONO[0]}|{_TELEFONO[1]}"),
         "telefon": _TELEFONO, "cellular": _TELEFONO, "phone": _TELEFONO, "affitt": _AFFITTO, "rent": _AFFITTO, "mutu": (r"mutu[oi]", r"finanziament\w+"), "internet": (r"internet|fibra|adsl|fastweb|wifi", r"tim|telecom|vodafone|wind|windtre|linkem|eolo|iliad"),
         "assicur": (r"assicur\w+|polizz\w+|insurance", r"unipol\w*|allianz|generali|axa|genertel\w*|verti|zurich"), "palestr": (r"palestr\w+|fitness|gym|\w*gym|crossfit|pilates", r"sport\w*|piscin\w+|club"), "music": (r"music\w*|spotify|deezer|tidal", r"audio|radio"),
         "stipend": (r"stipend\w+", r"bonific\w+"), "condomin": (r"condomin\w+", r"amministra\w+"), "acqua": (r"acqua|idric\w+|acquedott\w+", rf"{_LUCE_GAS}")}
_GENERICHE = frozenset("spese spesa cose cosa quello quelli quelle quella abbonamenti abbonamento resto altro altri altre tutto tutti tutte soldi volta conto conti niente nulla giorno mese mesi anno prezzi prezzo totale totali uscite entrate pagamenti addebiti movimenti fare dire sapere casa famiglia".split())
_DA_SOLE = frozenset("bonifici bonifico prelievi prelievo rata rate carta carte canone canoni assegno assegni".split())   # «i bonifici a Carla»: quali, non si sa
_INFINITO = re.compile(r"(?:are|ere|ire|rre)(?:l[aeio]|ne)?$|(?:arl|erl|irl)[aeio]$")   # «senza guardare il telefono»: guardare non e' una cosa da non contare
_PAROLE_DI_TUTTI = frozenset("diretto paypal europe sarl core creditore mandato nexi payments operazione disposizione bonifico favore canone mensile abbonamento subscription premium italia italy bill group servizi service services".split())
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
    """Le parole che dicono a chi vanno i soldi: senza numeri, mesi e «addebito SDD». «Spotify rimborso» e' sempre Spotify."""
    parole = [p for p in re.findall(r"[^\W\d_]+", liscio(t)) if len(p) > 1 and p not in _POCO]
    parole = [p for p in parole if not _FINITO.match(p) and not _TORNATI.match(p)] or parole
    return tuple(parole[:10])


def _numero(n: str) -> float:
    n = re.sub(r"\s", "", n)
    if "," in n and not re.search(r",\d{3}\.\d{2}$", n):
        return float(n.replace(".", "").replace(",", "."))
    return float(n.replace(",", ""))


def _quali(resto: str) -> list[tuple[int, int, str, float]]:
    """Le cifre di soldi di una riga senza le date: (da dove, a dove, «+», «-» o "", quanto)."""
    fuori = [(m.start(), m.end(), "-" if m["d"] or (m["s"] or "").strip() in ("-", "−", "–") else "+" if m["s"] else "", _numero(m["n"])) for m in _CIFRA.finditer(resto)]
    nude = [(m.start(), m.end(), "+" if (m["s"] or "").strip() == "+" else "-" if m["s"] or m["d"] else "", _numero(m["n"] or m["n2"])) for m in _NUDA.finditer(resto) if not any(a < m.end() and m.start() < b for a, b, _s, _n in fuori)]
    return fuori + [x for x in nude if x[2]] or nude


def _leggi(testo) -> dict:
    """{"mosse": [{quando, quanto (meno = esce), n, chi, come}], "saltate": le righe coi soldi che non si leggono, "fine": fin dove dice di arrivare}."""
    fuori, saltate, dette, piu_d_una = [], [], [], 0
    niente = {"mosse": [], "saltate": [], "fine": None}
    for riga in str(testo or "")[:MASSIMO].splitlines()[:20_000]:
        riga = riga[:400].replace("\t", " | ")
        date_ = list(_DATA.finditer(riga))
        if not date_:
            continue
        if any(m[3] and int(m[2]) > 12 >= int(m[1]) for m in date_):   # 09/28/2026: all'americana, e allora 09/05 e' maggio o settembre
            return niente
        if not (quando := _giorno(date_[0])):
            continue
        resto = _DATA.sub(lambda m: " " * len(m[0]), riga)
        cifre = _quali(resto)
        if not cifre:
            if date_[0].start() <= 6 and re.search(r"\d", resto) and _chi(resto):
                saltate.append(" ".join(riga.split())[:80])
            elif _FINE_DETTA.search(piana := liscio(riga)) and not _DOPO_DI_LI.search(piana):
                dette += [d for m in date_ if (d := _giorno(m))]
            continue
        col_segno = [c for c in cifre if c[2]]
        if len(cifre) > 1 and len(col_segno) != 1:   # dare, avere, saldo: quale sia non si sa
            piu_d_una += 1
            saltate.append(" ".join(riga.split())[:80])
            continue
        a, b, segno, n = (col_segno or cifre)[0]
        come = " ".join(re.sub(r"[|;\t]+", " ", resto[:a] + " " + resto[b:]).split()).strip(" -–—€")
        if (chi := _chi(come)) and not _SALDO.match(liscio(come)):
            fuori.append({"quando": quando, "quanto": -n if segno == "-" else n if segno else None, "n": n, "chi": chi, "come": come[:80]})
    if piu_d_una > len(fuori) / 5:
        return niente
    if fuori and all(m["quanto"] is None for m in fuori):   # senza segni: e' una carta, sono tutte uscite; o un conto con dare e avere, e allora lo stipendio entra
        fuori = [{**m, "quanto": m["n"] if _ENTRATA.search(p := liscio(m["come"])) else -m["n"], "forse": bool(_FORSE_ENTRA.search(p))} for m in fuori]
    elif any(m["quanto"] is None for m in fuori):   # «+» le entrate, e le uscite senza niente; o il contrario
        meno = any(m["quanto"] is not None and m["quanto"] < 0 for m in fuori)
        fuori = [{**m, "quanto": m["quanto"] if m["quanto"] is not None else m["n"] if meno else -m["n"]} for m in fuori]
    return {"mosse": fuori, "saltate": saltate, "fine": max(dette, default=None)}


def movimenti(testo) -> list[dict]:
    """[{quando, quanto (meno = esce), chi, come}]. [] = non si capisce come sono fatti."""
    return _leggi(testo)["mosse"]


def _stesso(a: tuple, b: tuple) -> bool:
    """«LA VOCE DELLA VALLE DIGITALE» e «LA VOCE DELLA VALLE DISDETTA CONFERMATA»: le prime parole uguali."""
    return a == b or a[:2] == b[:2] and len(set(a) & set(b)) >= min(len(a), len(b), 3)


_ARTICOLI, _LEGA = frozenset("il lo la i gli le l un una quello quella quelli quelle del dell dello della dei degli delle the my mio mia miei mie nostro nostra".split()), frozenset(("e", "ed", "o", "ne", "nemmeno", "neanche", "neppure", "and", "or"))
_DI = frozenset("di del dell dello della dei degli delle of".split())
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


def _da_non_contare(chiesto) -> tuple[list[str], list[list[str]], list[str]]:
    """(le radici che si conoscono: «affitt», le altre cose con le loro parole: [«rata», «auto»], quello di cui parla e non si e' capito)."""
    t, radici, altre, dubbi = re.sub(r"['’]", " ", liscio(str(chiesto or "")[:6000]).replace("don't", "don§t")).replace("don§t", "don't"), [], [], []
    for m in _NON_CONTARE.finditer(t):
        parole = re.findall(r"[^\W\d_]+|,", m["dopo"] or m["prima"])
        sola = bool(re.search(r"(?:l[oa]|it)\b(?: (?:fuori|stare|perdere|da parte))?$", m[0]))
        prese = _avanti(parole[:24]) if m["dopo"] else _indietro(parole[-16:], sola)
        for p in sorted(prese, key=parole.index):
            k = parole.index(p)
            di_chi = parole[k - 2] if k > 1 and parole[k - 1] in _DI and parole[k - 2] in prese else ""   # «la rata dell'auto», «l'assicurazione della macchina»: una cosa sola
            insieme = bool(altre) and di_chi in altre[-1]
            if di_chi and _radice(di_chi):
                continue
            if r := _radice(p):
                radici += [r] * (r not in radici)
            elif p in _GENERICHE:
                dubbi.append(p)
            elif len(p) > 2 and p not in _MESI:
                if insieme:
                    altre[-1].append(p)
                elif [p] not in altre:
                    altre.append([p])
    for frase in re.split(r"[.;!?\n]", t):   # «la luce contala, il telefono no»: di una che nomina e non si e' presa, non si sa
        if _NEGA.search(frase):
            dubbi += [p for p in re.findall(r"[^\W\d_]+", frase) if (r := _radice(p)) and r not in radici]
    dubbi += [a[0] for a in altre if len(a) == 1 and a[0] in _DA_SOLE]
    return radici, [a for a in altre if len(a) > 1 or a[0] not in _DA_SOLE], list(dict.fromkeys(dubbi))


def _radice(p: str) -> str:
    """«bollette» → bollett. «gas», «luce» e «acqua» solo intere: l'acquagym non e' l'acqua."""
    return next((r for r in _COME if p == r or r not in ("luce", "gas", "acqua", "rent", "phone") and p.startswith(r)), "")


def _esclusi(chiesto) -> list[str]:
    """Le radici delle cose da non contare: «l'affitto la luce e il telefono non contarli»."""
    return _da_non_contare(chiesto)[0]


def _da_lasciare(mosse: list[dict], radici: list[str], altre: list[list[str]]) -> tuple[set[str], dict[str, str], list[str]]:
    """(i nomi da lasciare fuori, quelli che forse: {nome: perche'}, le cose che qui non si trovano)."""
    nomi, fuori, forse, niente = {m["come"]: liscio(m["come"]) for m in mosse if m["quanto"] < 0}, set(), {}, []
    for r in radici:
        sicure, deboli = (re.compile(rf"\b(?:{x})\b") for x in _COME[r])
        if sue := {n for n, p in nomi.items() if sicure.search(p)}:
            fuori |= sue
        elif sue := {n for n, p in nomi.items() if deboli.search(p)}:
            forse |= {n: "potrebbe essere una di quelle che l'utente ha detto di non contare" for n in sue}
        else:
            niente.append(r + "…")
    for parole in altre:
        cerca = [re.compile(r"\bauto\b" if x in ("macchina", "auto") else rf"\b{x[:-1]}\w?\b" if len(x) > 4 else rf"\b{x}\b") for x in parole]
        quante = {n: sum(bool(x.search(p)) for x in cerca) for n, p in nomi.items()}
        if sue := {n for n, k in quante.items() if k == len(parole)}:
            fuori |= sue
        elif sue := {n for n, k in quante.items() if k}:
            forse |= {n: "potrebbe essere una di quelle che l'utente ha detto di non contare" for n in sue}
        elif not all(_INFINITO.search(x) for x in parole):
            niente.append(" ".join(parole))
    return fuori, {n: p for n, p in forse.items() if n not in fuori}, niente


def _ogni_mese(mosse: list[dict]) -> tuple[date, date] | None:
    """Fra quali giorni arriva la prossima. None = non e' una al mese intorno allo stesso giorno. Dal primo del mese al 31 di quello prima e' un giorno, non un altro mese."""
    giorni = [m["quando"] for m in mosse]
    if not 2 <= len(giorni) <= 400:
        return None
    scarti = [(g - scadenze_contate.piu(giorni[0], k, "mesi")).days for k, g in enumerate(giorni)]
    if max(scarti) - min(scarti) > 6:
        return None
    prossima = scadenze_contate.piu(giorni[0], len(giorni), "mesi")
    return prossima + timedelta(min(scarti)), prossima + timedelta(max(scarti))


def _quanti_prezzi(mosse: list[dict]) -> int:
    return 1 + sum(a["n"] != b["n"] for a, b in zip(mosse, mosse[1:]))


_A_RATE = re.compile(r"\brat[ae]\W{0,3}(?:n\W{0,3})?\d{1,3}\s?(?:di|/|su)\s?\d{1,3}\b")
_FINISCE, _DUE_DALLO_STESSO, _GIORNI, _A_META, _ENTRA = "sono rate contate, e prima di un anno possono finire", "dallo stesso nome arrivano addebiti diversi", "arriva a giorni irregolari", "non si vede se c'e' ancora", "non si capisce se sono soldi che entrano o che escono"


def _divise(uscite: list[dict]) -> list[tuple[list[dict], str]]:
    """Un nome, e dentro ci possono essere due abbonamenti (PayPal Netflix e PayPal Spotify, Apple da 0,99 e da 10,99): [(i movimenti di uno, perche' non si e' sicuri)]."""
    if _ogni_mese(uscite):
        return [(uscite, "")]
    per_nome, fuori = {}, []
    for m in uscite:
        per_nome.setdefault(m["chi"], []).append(m)
    for suoi in per_nome.values():
        if _ogni_mese(suoi):
            fuori.append((suoi, ""))
            continue
        per_cifra = {}
        for m in suoi:
            per_cifra.setdefault(m["n"], []).append(m)
        quelle = [x for x in per_cifra.values() if _ogni_mese(x)]
        tutte = sum(map(len, quelle)) == len(suoi)
        if quelle := [x for x in quelle if tutte or len(x) > 2]:
            fuori += [(x, "" if tutte and all(len(y) > 2 for y in quelle) else _DUE_DALLO_STESSO) for x in quelle]
        elif len(suoi) > 2 and _quanti_prezzi(suoi) < 3 and all(18 <= (b["quando"] - a["quando"]).days <= 45 for a, b in zip(suoi, suoi[1:])):
            fuori.append((suoi, _GIORNI))
    return fuori


def conta(mosse: list[dict], radici: list[str] = (), altre: list[list[str]] = (), detta: date | None = None) -> dict | None:
    """{"fisse": [{come, prezzo, era, da}], "cambiano": [...], "finite": [...], "fuori": [...], "incerte": [{..., perche}], "mese", "anno"}. None = meno di due mesi, o niente che si ripete."""
    mesi = sorted({(m["quando"].year, m["quando"].month) for m in mosse})
    if len(mesi) < 2:
        return None
    fine, gruppi, uguali = max(m["quando"] for m in mosse), {}, {}
    detta = detta if detta and fine < detta <= fine + timedelta(45) else fine
    for m in sorted(mosse, key=lambda x: x["quando"]):
        vicini = gruppi.setdefault(m["chi"][:2], [])
        if (g := uguali.get(m["chi"])) is None and (g := next((g for g in vicini[:60] if _stesso(g[0]["chi"], m["chi"])), None)) is None:
            vicini.append(g := [])
        uguali[m["chi"]] = g
        g.append(m)
    via, forse, niente = _da_lasciare(mosse, radici, altre)
    c = {"fisse": [], "cambiano": [], "finite": [], "fuori": [], "incerte": [], "aspettate": [], "non_trovate": niente, "ultimo": mesi[-1], "mesi": mesi, "fine": fine}
    tutti = [g for vicini in gruppi.values() for g in vicini]
    escono, per_parola = [g for g in tutti if any(m["quanto"] < 0 for m in g)], {}
    for g in escono:
        per_parola.setdefault(g[0]["chi"][0], []).append(g)
    for g in tutti:   # «Spotify disdetta confermata» e' di «Spotify»: del nome piu' lungo che ci sta dentro
        if not any(m["quanto"] < 0 for m in g) and (p := liscio(g[0]["come"])) and (_FINITO.search(p) or _TORNATI.search(p)) and (sue := [x for p in dict.fromkeys(g[0]["chi"]) for x in per_parola.get(p, [])[:200] if set(x[0]["chi"]) <= set(g[0]["chi"])]):
            max(sue, key=lambda x: len(x[0]["chi"])).extend(g)
    for g in escono:
        uscite = [m for m in g if m["quanto"] < 0]
        # «disdici quando vuoi» in ogni addebito fa parte del nome; una volta sola, e dall'ultimo addebito in poi, vuol dire che e' finito
        avvisi = {che: [m for m in g if m["quando"] >= uscite[-1]["quando"] and (x := come.search(liscio(m["come"]))) and sum(x[0] in liscio(u["come"]) for u in uscite) < 2] for che, come in (("finita", _FINITO), ("tornati", _TORNATI))}
        parti = _divise(uscite)
        if not parti and len(uscite) == 1 and avvisi["finita"]:
            c["finite"].append({"come": uscite[0]["come"], "chi": uscite[0]["chi"], "prezzo": uscite[0]["n"], "ultimo": uscite[0]["quando"]})
        pronte = []
        for suoi, perche in parti:
            prezzi = [round(m["n"], 2) for m in suoi]
            v = {"come": suoi[-1]["come"], "chi": suoi[-1]["chi"], "prezzo": prezzi[-1], "era": next((p for p in reversed(prezzi) if p != prezzi[-1]), None), "da": (suoi[0]["quando"].year, suoi[0]["quando"].month), "ultimo": suoi[-1]["quando"]}
            da, a = _ogni_mese(suoi) or (suoi[-1]["quando"] + timedelta(22), suoi[-1]["quando"] + timedelta(45))
            stati = {"c'e'" if f < da else "finita" if f > a + timedelta(5) else "forse" for f in (fine, detta)}   # cinque giorni: una festa, un fine settimana
            stato = stati.pop() if len(stati) == 1 else "forse"
            if avvisi["finita"] or avvisi["tornati"]:
                if len(parti) > 1:
                    perche = perche or _DUE_DALLO_STESSO
                elif avvisi["finita"]:
                    stato = "finita"
                elif stato == "c'e'":
                    stato = "forse"
            pronte.append((v, stato, perche, suoi))
        if len({p[0]["chi"] for p in pronte}) < len(pronte) and len({p[1] for p in pronte}) > 1:   # Apple 9,99 finito e Apple 10,99 nuovo: e' lo stesso che e' aumentato, o due
            pronte = [(v, st, pq or _DUE_DALLO_STESSO, suoi) for v, st, pq, suoi in pronte]
        for v, stato, perche, suoi in pronte:
            quanti = _quanti_prezzi(suoi)
            perche = perche or (_A_META if stato == "forse" else "") or next((forse[m["come"]] for m in suoi if m["come"] in forse), "") or (_ENTRA if any(m.get("forse") for m in suoi) else "") or (_FINISCE if _A_RATE.search(liscio(v["come"])) else "")
            if stato == "finita" and perche != _DUE_DALLO_STESSO:
                c["finite"].append(v)
            elif any(m["come"] in via for m in suoi):
                c["fuori"].append(v)
            elif perche:
                c["incerte"].append({**v, "perche": perche})
            elif quanti == 1 or quanti == 2 and (len(suoi) > 2 or abs(suoi[0]["n"] - suoi[-1]["n"]) <= 0.35 * max(m["n"] for m in suoi)):
                c["fisse"].append(v)
                c["aspettate"] += [v] * ((v["ultimo"].year, v["ultimo"].month) != (fine.year, fine.month))
            else:
                c["cambiano"].append(v)
    if not c["fisse"] or len(c["fisse"]) > VOCI:
        return None
    prima = {m["chi"]: -k for k, m in enumerate(reversed(mosse))}   # nell'ordine in cui compaiono nell'estratto
    for quali in ("fisse", "cambiano", "finite", "fuori", "incerte"):
        c[quali].sort(key=lambda v: prima[v["chi"]])
    c["mese"] = round(sum(v["prezzo"] for v in c["fisse"]), 2)
    c["anno"] = round(c["mese"] * 12, 2)
    return c


def nota(stato: dict, chiesto, testi: dict) -> str:
    """Sotto all'estratto conto. "" = non lo chiede, o i movimenti non si capiscono."""
    t = liscio(str(chiesto or "")[:20_000])
    if not _CHIEDE.search(t):
        return ""
    quali = [d for d, x in testi.items() if _CONTO.search(t) or _CONTO.search(liscio(f"{d} {str(x)[:600]}"))]
    mosse, saltate, dette = [], [], []
    for d in quali:
        letto, prima = _leggi(testi[d]), Counter((m["quando"], m["quanto"], m["chi"]) for m in mosse)
        for m in letto["mosse"]:   # due estratti che si accavallano: lo stesso movimento si conta una volta
            if prima[chiave := (m["quando"], m["quanto"], m["chi"])] > 0:
                prima[chiave] -= 1
            else:
                mosse.append(m)
        saltate += letto["saltate"]
        dette += [letto["fine"]] * bool(letto["fine"])
    radici, altre, dubbi = _da_non_contare(chiesto)
    if len(mosse) < 5 or not (c := conta(mosse, radici, altre, max(dette, default=None))):
        return ""
    c["saltate"], c["dubbi"] = saltate[:5], list(dict.fromkeys([*dubbi, *c["non_trovate"]]))
    stato["si_ripete"] = c
    nome = lambda v: v["come"]  # noqa: E731
    righe = [f"- {nome(v)}: {_EURO(v['prezzo'])} euro al mese" + (f" (prima erano {_EURO(v['era'])})" if v["era"] is not None else "") + (f", c'e' da {v['da'][1]:02d}/{v['da'][0]}" if v["da"] != c["mesi"][0] else "") for v in c["fisse"]]
    return ("\n\n(Dall'app, non dall'utente) CHE COSA SI RIPETE OGNI MESE, contato da un programma riga per riga. A prezzo fisso, e ci sono ancora:\n" + "\n".join(righe)
            + f"\nInsieme: {_EURO(c['mese'])} euro al mese, {_EURO(c['anno'])} euro in un anno ai prezzi di adesso."
            + (f"\nL'estratto si ferma al {c['fine']:%d/%m/%Y}: queste nell'ultimo mese devono ancora passare, e le ho contate: {'; '.join(nome(v) for v in c['aspettate'])}." if c["aspettate"] else "")
            + (f"\nQueste non le so contare, e nei totali qui sopra non ci sono. Guardale tu nei movimenti, e se vanno contate aggiungile: {'; '.join(f"{nome(v)}, {_EURO(v['prezzo'])} euro ({v['perche']})" for v in c['incerte'])}." if c["incerte"] else "")
            + (f"\nRighe che non so leggere, guardale tu: {'; '.join(f'«{r}»' for r in c['saltate'])}." if c["saltate"] else "")
            + (f"\nNella richiesta c'e' una cosa da non contare che qui non riconosco ({', '.join(c['dubbi'])[:200]}): controlla tu che nell'elenco non ci sia." if c["dubbi"] else "")
            + (f"\nNon ci sono piu', e non vanno contate: {'; '.join(nome(v) for v in c['finite'])}." if c["finite"] else "")
            + (f"\nFuori perche' l'ha detto l'utente (nemmeno nell'elenco o nel totale): {'; '.join(nome(v) for v in c['fuori'])}." if c["fuori"] else "")
            + (f"\nTornano ogni mese, ma l'importo cambia: {'; '.join(nome(v) for v in c['cambiano'])}." if c["cambiano"] else "")
            + "\nUsa questi nomi e questi numeri, senza rifare i conti. Se una di queste per lui non e' un abbonamento (un affitto, una rata) toglila, e togli lo stesso importo dai due totali. Quello che si paga una volta l'anno, ogni due o tre mesi, o che e' comparso una volta sola, qui non si vede.")


def _cifre(t: str) -> set[float]:
    return {round(_numero(m["n"]), 2) for m in _CIFRA.finditer(t)} | {float(m[1].replace(".", "")) for m in re.finditer(r"(?<![\d.,])(\d{1,3}(?:\.\d{3}){1,2}|\d{1,7})(?=\s?(?:€|euro))(?![.,]\d)", t)}


_ANNO = re.compile(r"\b(?:all'anno|l'anno|in un anno|ogni anno|per un anno|annu\w+|in (?:12|dodici) mesi|a year|per year|yearly)\b(?! (?:scors|prossim|passat|dopo|nuov|prima))")
# la frase parla d'altro che della somma di adesso: quello speso finora, un risparmio, un prezzo che cambiera', una cosa in piu'
_NUMERO_ANNO = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3}){1,2}|\d{2,6})(,\d{1,2})?\s?(?:€|euro|eur)?\s?(?:all'anno|l'anno|in un anno|ogni anno|a year|per year)\b")   # «piu' di 700 l'anno»
_AL_MESE = re.compile(r"\s?(?:€|euro|eur)?\s?(?:al mese|ogni mese|tutti i mesi|mensil|a month|per month|/ ?mese)")
_ALTRO_CONTO = re.compile(r"\b(?:(?:hai|avete|ho|abbiamo) (?:gia )?(?:speso|pagato)|spendevi|pagavi|quest'anno|nel 20\d\d|risparm\w+|se|da (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|prima|passa(?:no)? a|aument\w+|con (?:l'|il |la |lo |un[ao']?)(?!prezz|cost|tariff)|compres\w|aggiung\w+|oltre|(?:piano|abbonamento) annuale|scont\w+|sav\w+|if)\b")
_CIRCA = re.compile(r"(?:\b(?:circa|quasi|piu o meno|piu di|poco (?:piu|meno) di|meno di|intorno a\w*|sui|all'incirca|oltre|about|around|almost|roughly)|~|≈)\W{0,4}$")
_RIGA_SOMMA = re.compile(r"\W{0,8}(?:(?:il |la )?(?:total\w*|somma|spesa|costo)|in (?:tutto|un anno|totale)|insieme|al mese|all'anno|ogni (?:mese|anno)|per (?:mese|anno)|mensil\w*|annu\w*|quanto)\b")
_LASCIATE = re.compile(r"\b(?:non (?:l[oiae] |l'|ce l[oiae] )?(?:ho |sono )?(?:cont\w+|compres\w|inclus\w|consider\w+|mess\w)|esclus\w|fuori|a parte|lasciat\w|tolt\w|senza|not (?:counted|included)|excluded|left out)\b")


def _annui(righe: list[str]) -> list[tuple[float, bool]]:
    """I soldi che la risposta dice all'anno, uno per frase (il piu' grande): (quanto, «circa»)."""
    fuori, colonna, era_tabella = [], None, False
    for r in righe:
        piana = re.sub(r"\bse non (?:\w+ ?){1,3}", " ", liscio(r))
        if r.count("|") >= 2:
            celle = [x.strip() for x in piana.strip().strip("|").split("|")]
            if not era_tabella:
                colonna = next((k for k, x in enumerate(celle) if _ANNO.search(x)), None)
            elif colonna is not None and colonna < len(celle) and (q := _cifre(celle[colonna])):
                fuori.append((max(q), False))
            era_tabella = True
            if colonna is not None or not _ANNO.search(piana):
                continue
        else:
            era_tabella = False
        for frase in re.split(r"(?<=[.!?;])\s", piana):
            if not _ANNO.search(frase) or _ALTRO_CONTO.search(frase):
                continue
            detti = [(round(_numero(m["n"]), 2), m.start()) for m in _CIFRA.finditer(frase) if not _AL_MESE.match(frase, m.end())] + [(_numero(m[1] + (m[2] or ",00")), m.start()) for m in _NUMERO_ANNO.finditer(frase)]
            if detti:
                n, dove = max(detti)
                fuori.append((n, bool(_CIRCA.search(frase[max(0, dove - 24):dove]))))
    return fuori


def _somme(prezzi: list[float]) -> set[int]:
    """Quanto fa, in centesimi, ogni gruppo che si puo' fare con queste voci: quali siano abbonamenti e quali no lo decide la risposta."""
    fuori = {0}
    for p in prezzi:
        fuori |= {x + round(p * 100) for x in fuori}
    return fuori - {0}


def manca(stato: dict, risposta) -> str:
    """Nell'elenco c'e' una cosa da non contare, o il totale dell'anno non e' la somma di nessun gruppo di voci. Se qui qualcosa non si e' capito, non si dice niente."""
    c = stato.get("si_ripete")
    if not c or stato.get("si_ripete_detto") or c["incerte"] or c.get("saltate") or c.get("dubbi") or not isinstance(risposta, str) or not risposta.strip():
        return ""
    pulita = re.sub(r"[*_`]", "", risposta[:20_000])
    tutte, righe, altrove = pulita.splitlines(), [], False
    for r in tutte:
        piana = liscio(r)
        if re.match(r"\s*(?:\||[-•–]|\d{1,2}[.)])", r):
            if not altrove and not _LASCIATE.search(piana):   # «Non ho contato: - Affitto 550 euro»
                righe.append(r)
        elif piana.strip():
            altrove = bool(_LASCIATE.search(piana))
    dentro = [v for v in c["fuori"] if any(set(v["chi"][:2]) <= set(_chi(r)) and round(v["prezzo"], 2) in _cifre(r) for r in righe)]
    parla_di = lambda r, v: bool((set(v["chi"]) - _PAROLE_DI_TUTTI or set(v["chi"])) & set(_chi(r)))  # noqa: E731
    # una voce che qui non c'e' (una volta l'anno, una nuova) o che cambia ogni mese: il suo totale non si puo' controllare
    sue = any(_cifre(r) and not _RIGA_SOMMA.match(liscio(r)) and _chi(r) and not any(parla_di(r, v) for v in (*c["fisse"], *c["finite"], *c["fuori"])) for r in righe) or any(parla_di(r, v) for r in righe for v in c["cambiano"])
    prezzi = [v["prezzo"] for v in c["fisse"]]
    interi = {c["anno"], *(round(c["anno"] - 12 * p, 2) for p in prezzi), round(12 * sum(v["prezzo"] for v in c["fisse"] if any(parla_di(r, v) for r in righe)), 2)} - {0.0}
    buoni = {12 * x for x in _somme(prezzi)} | _somme(prezzi) if len(prezzi) <= 12 else {round(x * 100) for x in (*interi, *(12 * p for p in prezzi), *prezzi, c["mese"])}
    vicino = lambda x, circa: round(x * 100) in buoni or x == int(x) and any(abs(x - b) <= (max(5, b * 0.03) if circa else max(5, b * 0.015) if x % 10 == 0 else 1) for b in interi)  # noqa: E731
    annui = _annui(tutte)
    storto = bool(annui) and not sue and c["anno"] not in _cifre(pulita) and not vicino(*max(annui))
    if not dentro and not storto:
        return ""
    stato["si_ripete_detto"] = True
    return ((f"hai contato {'; '.join(v['come'] for v in dentro)}, e l'utente ha detto di non contarle. " if dentro else "") + f"I conti giusti li ha fatti un programma: {'; '.join(v['come'] + ' ' + _EURO(v['prezzo']) for v in c['fisse'])}; insieme {_EURO(c['mese'])} euro al mese e "
            f"{_EURO(c['anno'])} euro in un anno. Ridai la risposta per intero con questi nomi e questi numeri, e se una di queste voci per lui non e' un abbonamento toglila anche dai totali")
