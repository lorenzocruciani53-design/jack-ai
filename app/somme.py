"""«Quanto ho speso in tutto a novembre?»: le somme di una tabella le fa un programma, non un'AI (24/12/2026).

Provando Jack con un'AI vera: aveva letto il file delle spese, scelto le otto righe giuste di novembre e scritto il conto per intero, «71,35 + 45,00 + … = 341,35». Faceva 396,35.
- nota(): i conti gia' fatti di un CSV o di un foglio Excel (in tutto, mese per mese, voce per voce), da mettere accanto al testo letto;
- a_mente(): quello che sta per dire e' una somma sbagliata, o un totale che non ha ne' letto ne' calcolato (fine_lavoro.py lo rimanda a rifarlo);
- corretta(): se la somma sbagliata la ridice uguale, il totale giusto lo mette il codice.
Solo regole, niente AI. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import csv
import io
import re
from collections import Counter

from . import conti_giusti, date_campo

_I = re.IGNORECASE
_VUOLE = re.compile(r"\bquant[oaie]\b|\btotal\w*|\bsomm[aei]\w{0,4}\b|\bin tutto\b|\bcomplessiv\w*|\bmedi[ao]\b|\briepilog\w*|\bresocont\w*|\bbilanci\w*|\banalizz\w*|\bstatistic\w*|\breport\b|\bhow (?:much|many)\b|\bsum(?:mar\w+)?\b|"
                    r"\baltogether\b|\baverage\b|\banaly\w+|\bwie ?viele?\b|\binsgesamt\b|\bgesamt\w*|\bsumme\b|\bdurchschnitt\w*|\bcombien\b|\bmoyenne\b|\bcu[aá]nt[oa]s?\b|\bsuma\w*|\bpromedio\b|\bquant[oa]s\b|\bm[eé]dia\b", _I)
_VALUTA = r"(?:€|eur|euro|\$|usd|£|gbp|chf)?"
_CIFRA = re.compile(rf"([(−–+-]?)[ ]?{_VALUTA}[ ]?([−–+-]?)[ ]?(\d[\d.,'’]{{0,20}}(?:[ ]\d{{3}}(?:[.,]\d{{1,2}})?){{0,3}})[ ]?(?:{_VALUTA}|kg|km|kwh|ore|h|l|pz)[ ]?([)−–-]?)", _I)
_DATA = re.compile(r"(\d{1,4})[/.-](\d{1,2})[/.-](\d{1,4})(?:[ T]\d{1,2}[:.]\d{2}[\d:.]{0,12})?")
_DATA_A_PAROLE = re.compile(r"[^\W\d]{0,12}\.?,? ?\d{1,2}(?:°|\.)?[ -][^\W\d]{3,10}\.?,?[ -](?:\d{4}|\d{2})")
_DURATA = re.compile(r"(\d{1,3}):([0-5]\d)(?::[0-5]\d)?")
_NON_SI_SOMMA = re.compile(r"(?:n|nr|num|numero|id|cod|codice|code|#|riga|row|anno|year|jahr|cap|zip|tel\w*|cell\w*|phone|fattura|invoice|rechnung|ordine|order|matricola|tessera|lotto|giorno|day|tag|mese|month|monat|p\.? ?iva|"
                           r"partita iva|sconto|discount|et[aà]|age|saldo\b.*|balance|kontostand|solde|progressiv\w*|(?:n|nr|num|numero|id|cod|codice)\b[.°º]? ?\w{0,20})[.°º]?", _I)
_QUANTITA = re.compile(r"q(?:\.|t)[\w.àa']{0,5}|quantit\w+|pezzi|pz\.?|colli|n\.? pezzi|qty|menge|cantidad|quantidade|giacenza|stock", _I)
_PREZZO = re.compile(r"(?:prezzo|costo|price|unit price|preis|prix|precio|preço|cost)\b.{0,30}|.{0,20}\bunit(?:ario|\.|à)?", _I)
_DI_TOTALE = re.compile(r"(?:sub)?tot(?:al[ei]?|\.)?\b|somma\b|gesamt|summe\b|suma\b|somme\b|sum\b|saldo (?:inizial|final)e", _I)
_ORE = re.compile(r"\bor[ae]\b|\bdurat|\btempo\b|\bhours?\b|\bduration\b|\bstunden\b|\bdauer\b|\bheures?\b|\bhoras?\b", _I)
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_RIGHE = 60_000


def vuole(chiesto) -> bool:
    return bool(_VUOLE.search(str(chiesto or "")[:4000]))


# ---- la tabella

def _da_csv(testo: str) -> tuple[list[list[str]], bool]:
    """Le righe di un CSV, con qualunque separatore; True = separato dalle virgole, e allora «1,234» sono le migliaia."""
    prime = [r for r in testo[:60_000].splitlines()[:60] if r.strip()]
    if len(prime) < 3:
        return [], False
    def quanto(segno: str) -> int:
        """Quante righe vengono con lo stesso numero di caselle (piu' d'una) dividendo li'."""
        try:
            volte = Counter(n for r in csv.reader(prime, delimiter=segno) if (n := len(r)) > 1).most_common(1)
        except csv.Error:
            return 0
        return volte[0][1] if volte else 0
    segno = max(";\t|,", key=quanto)
    if quanto(segno) < max(3, 0.6 * len(prime)):
        return [], False
    fuori = []
    try:
        for riga in csv.reader(io.StringIO(testo), delimiter=segno):
            fuori.append([" ".join(c.split()) for c in riga])
            if len(fuori) > _RIGHE:
                return [], False   # troppo lunga: meglio niente che una somma a meta'
    except csv.Error:
        return [], False
    return fuori, segno == ","


def _cifra(cella: str) -> tuple[int, str] | None:
    """(segno, cifre) se in quella casella c'e' un numero e basta."""
    m = _CIFRA.fullmatch(cella) if 0 < len(cella) <= 40 else None
    return (-1 if m[1] in ("(", "-", "−", "–") and m[1] or m[2] in ("-", "−", "–") and m[2] or m[4] in ("-", "−", "–") and m[4] else 1, m[3].replace(" ", "")) if m else None


def _con_la_virgola(cifre: list[str], inglese: bool, excel: bool) -> bool:
    """True = «1.234,50», False = «1,234.50». Lo dice tutta la colonna insieme."""
    for c in cifre:
        if "," in c and "." in c:
            return c.rfind(",") > c.rfind(".")
    if any("," in c for c in cifre):
        return not (inglese and all(re.fullmatch(r"\d{1,3}(?:,\d{3})+", c) for c in cifre if "," in c))
    if excel:
        return False
    punti = [c for c in cifre if "." in c]
    return not punti or not inglese and all(re.fullmatch(r"\d{1,3}(?:\.\d{3})+", c) for c in punti)


def _mesi_di(celle: list[str]) -> list[tuple[int, int] | None]:
    """(anno, mese) di ogni casella, None dove non e' una data. 03/10 e' il 3 ottobre, a meno che nella stessa colonna ci sia un 10/25."""
    lette = [m if (m := _DATA.fullmatch(c)) and len(c) <= 30 else None for c in celle]
    mese_prima = any(m and len(m[1]) < 3 and int(m[2]) > 12 for m in lette) and not any(m and len(m[1]) < 3 and int(m[1]) > 12 for m in lette)
    fuori, gia = [], {}
    for c, m in zip(celle, lette):
        quando = None
        if m:
            a, b, d = int(m[1]), int(m[2]), int(m[3])
            anno, mese = (a, b) if len(m[1]) == 4 else (d if d > 99 else 2000 + d, a if mese_prima else b)
            quando = (anno, mese) if 1 <= mese <= 12 and 1900 <= anno <= 2200 else None
        elif 6 <= len(c) <= 32 and _DATA_A_PAROLE.fullmatch(c):
            if c not in gia:
                trovate = date_campo._giorni(c, None) if re.search(r"\d{4}$|[ -]\d{2}$", c) else []
                gia[c] = next(((x[0], x[1]) for x in trovate if x[0]), None)
            quando = gia[c]
        fuori.append(quando)
    return fuori


def _testata(righe: list[list[str]]) -> int:
    """Dov'e' la riga coi nomi delle colonne (gli estratti conto prima hanno qualche riga loro). -1 = non c'e'."""
    for i, r in enumerate(righe[:30]):
        piene = [c for c in r if c]
        if len(piene) >= 2 and not any(_cifra(c) or _DATA.fullmatch(c) for c in piene):
            dopo = [x for x in righe[i + 1:i + 5] if sum(map(bool, x)) >= 2]
            if dopo and any(_cifra(c) or _DATA.fullmatch(c) for x in dopo for c in x):
                return i
    return -1


# ---- i conti

def _scrivi(valore: float, decimali: int) -> str:
    t = f"{abs(valore):,.{decimali}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return ("-" if valore < 0 and t.strip("0,.") else "") + t


class _Colonna:
    def __init__(self, nome: str, valori: list[float | None], decimali: int, ore: bool = False):
        self.nome, self.valori, self.decimali, self.ore = nome, valori, decimali, ore

    def dice(self, quali) -> str:
        """La somma di quelle righe; con entrate e uscite nella stessa colonna, anche separate."""
        voci = [v for i in quali if (v := self.valori[i]) is not None]
        if self.ore:
            minuti = round(sum(voci))
            return f"{minuti // 60}:{minuti % 60:02d} ore"
        su, giu = sum(v for v in voci if v > 0), sum(v for v in voci if v < 0)
        tutto = _scrivi(su + giu, self.decimali)
        return f"{tutto} (entrate {_scrivi(su, self.decimali)}, uscite {_scrivi(-giu, self.decimali)})" if su and giu else tutto


def _numeri(nome: str, celle: list[str], inglese: bool, excel: bool) -> _Colonna | None:
    piene = [c for c in celle if c]
    if not piene or _NON_SI_SOMMA.fullmatch(nome.strip()):
        return None
    if _ORE.search(nome) and sum(bool(_DURATA.fullmatch(c)) for c in piene) >= 0.95 * len(piene):
        return _Colonna(nome, [int(m[1]) * 60 + int(m[2]) if (m := _DURATA.fullmatch(c)) else None for c in celle], 0, ore=True)
    lette = [_cifra(c) for c in celle]
    buone = [x[1] for x in lette if x]
    if len(buone) < len(piene):   # una casella che non si capisce («12 circa»): la somma sarebbe a meta'
        return None
    virgola = _con_la_virgola(buone, inglese, excel)
    def vale(x):
        c = re.sub(r"['’]", "", x[1]).rstrip(".,")
        return x[0] * float(c.replace(".", "").replace(",", ".") if virgola else c.replace(",", ""))
    try:
        valori = [vale(x) if x else None for x in lette]
    except ValueError:
        return None
    interi = [v for v in valori if v is not None]
    if all(v == int(v) for v in interi) and (sum(abs(v) >= 1e7 for v in interi) > 0.5 * len(interi) or len(interi) > 3 and all(b - a == 1 for a, b in zip(interi, interi[1:]))):
        return None   # numeri di telefono, codici, righe numerate
    segno = "," if virgola else "."
    decimali = max((len(c.rsplit(segno, 1)[1]) for c in buone if segno in c), default=0)
    return _Colonna(nome, valori, decimali if decimali <= 3 else 2)


def _gruppi(chiavi: list) -> dict:
    fuori: dict = {}
    for i, c in enumerate(chiavi):
        if c not in (None, ""):
            fuori.setdefault(c, []).append(i)
    return fuori


def _parole(testo: str) -> set[str]:
    return {p[:max(4, len(p) - 1)] for p in re.findall(r"[^\W\d_]{3,}", testo.casefold())}


def _di_tabella(righe: list[list[str]], inglese: bool, excel: bool, chiesto: str) -> list[str]:
    inizio = _testata(righe)
    corpo = [r for r in righe[inizio + 1:] if any(r)]
    larga = max((len(r) for r in corpo), default=0)
    if len(corpo) < 2 or larga < 2:
        return []
    totali = [r for r in corpo if any(_DI_TOTALE.match(c) for c in r if c)]
    corpo = [[*r, *[""] * (larga - len(r))] for r in corpo if r not in totali]
    if len(corpo) < 2:
        return []
    nomi = [(righe[inizio][j] if inizio >= 0 and j < len(righe[inizio]) else "") or f"colonna {j + 1}" for j in range(larga)]
    date, somme, voci = None, [], []
    for j, nome in enumerate(nomi):
        celle = [r[j] for r in corpo]
        piene = [c for c in celle if c]
        if not piene:
            continue
        mesi = _mesi_di(celle)
        if sum(m is not None for m in mesi) >= 0.9 * len(piene):
            date = date or mesi
        elif colonna := _numeri(nome, celle, inglese, excel):
            somme.append(colonna)
        elif not all(_cifra(c) for c in piene):
            voci.append((nome, celle))
    quanti = next((c for c in somme if _QUANTITA.fullmatch(c.nome.strip()) and not c.ore), None)
    prezzo = next((c for c in somme if _PREZZO.fullmatch(c.nome.strip()) and not c.ore), None)
    if quanti and prezzo:   # la somma dei prezzi di un pezzo solo non dice niente
        somme.remove(prezzo)
        if len(somme) == 1:
            somme.insert(0, _Colonna(f"{quanti.nome} × {prezzo.nome}", [a * b if a is not None and b is not None else None for a, b in zip(quanti.valori, prezzo.valori)], max(prezzo.decimali, 2)))
    tutte, fuori, cercate = range(len(corpo)), [], _parole(chiesto)
    fuori.append(f"righe: {len(corpo)}" + (f" (piu' {len(totali)} di totale, non contate)" if totali else ""))
    per_mese = _gruppi(date) if date else {}
    per_voce = [(nome, g) for nome, celle in voci if len(g := _gruppi(celle)) < 0.8 * len(corpo) and len(g) <= 60]
    def dette(colonna, gruppi, titolo) -> str:
        chiavi = sorted(gruppi)[-24:] if titolo == "mese" else sorted(gruppi, key=lambda k: -abs(sum(colonna.valori[i] or 0 for i in gruppi[k]) if colonna else len(gruppi[k])))[:20]
        come = (lambda k: f"{_MESI[k[1] - 1]} {k[0]}") if titolo == "mese" else (lambda k: k[:40])
        quante = lambda n: "1 riga" if n == 1 else f"{n} righe"  # noqa: E731
        una = lambda k: f"{come(k)} = {colonna.dice(gruppi[k])} ({quante(len(gruppi[k]))})" if colonna else f"{come(k)} = {len(gruppi[k])}"  # noqa: E731
        return "; ".join(map(una, chiavi)) + (f"; e altri {len(gruppi) - len(chiavi)}" if len(gruppi) > len(chiavi) else "")
    for colonna in somme[:3] or [None]:
        nome = f"«{colonna.nome}»" if colonna else "quante righe"
        if colonna:
            fuori.append(f"{nome} in tutto = {colonna.dice(tutte)}")
        if per_mese:
            fuori.append(f"{nome} per mese: {dette(colonna, per_mese, 'mese')}")
            if len(per_mese) > 1 and colonna and not colonna.ore and re.search(r"(?i)\bmedi[ao]\b|average|durchschnitt|moyenne|promedio|m[eé]dia", chiesto):
                fuori.append(f"{nome} in media al mese = {_scrivi(sum(v or 0 for v in colonna.valori) / len(per_mese), max(colonna.decimali, 2))} (su {len(per_mese)} mesi)")
        for titolo, gruppi in per_voce[:2]:
            fuori.append(f"{nome} per «{titolo}»: {dette(colonna, gruppi, titolo)}")
            for voce, quali in gruppi.items():   # «quanto di benzina a novembre?»
                if per_mese and len(per_mese) > 1 and _parole(voce) and _parole(voce) <= cercate:
                    fuori.append(f"{nome} solo «{voce[:40]}», per mese: {dette(colonna, _gruppi([m if i in set(quali) else None for i, m in enumerate(date)]), 'mese')}")
    return fuori


def nota(testo: str, dati: bytes, nome: str, chiesto: str) -> str:
    """I conti gia' fatti di quel file, se e' una tabella e l'utente vuole sapere quanto. "" = niente da dire."""
    if not vuole(chiesto):
        return ""
    fine, pezzi = nome.rsplit(".", 1)[-1].lower(), []
    try:
        if fine in ("xlsx", "xlsm", "xltx"):
            from . import ufficio
            tagli: list = []
            for foglio, righe in ufficio.fogli_excel(dati, tagliato=lambda: tagli.append(1)):
                lette = [["" if v is None else " ".join(str(v).split()) for v in r] for r in righe]
                if tagli or len(lette) > _RIGHE:
                    break
                if len(pezzi) < 3 and (conti := _di_tabella(lette, False, True, chiesto)):
                    pezzi.append((foglio, conti))
        elif fine in ("csv", "tsv", "txt"):
            righe, inglese = _da_csv(testo)
            if conti := _di_tabella(righe, inglese, False, chiesto):
                pezzi.append(("", conti))
    except Exception:  # noqa: BLE001 - i conti in piu' sono un aiuto: il testo del file si legge lo stesso
        return ""
    if not pezzi:
        return ""
    return ("\n\nCONTI GIA' FATTI da Jack su tutto il file, esatti (per un totale usa questi, senza rifarlo a mente; rispondi con una frase normale, solo col numero che ha chiesto):\n"
            + "\n".join(f"- {f'[{foglio}] ' if foglio else ''}{c}" for foglio, conti in pezzi for c in conti)[:3500])


# ---- quando sta per rispondere

_SOLDI = re.compile(r"(?<![\w.,/:])(?:(?:€|\$|£) ?(\d[\d.,]{0,14}\d|\d)|(\d[\d.,]{0,14}\d|\d) ?(?:€|euro\b|eur\b|\$|usd\b|£|chf\b))|(?<![\w.,/:-])(\d{1,3}(?:\.\d{3}){0,3},\d{2}|\d{1,7}[.,]\d{2})(?![\d%:/]|[.,]\d| ?(?:%|kg|km|cm|gb|mb|uhr))", _I)


def _somma_sbagliata(risposta: str):
    """La prima somma scritta per intero che non torna (non di un centesimo: a quello pensa conti_giusti). «6 x 1,5 = 2,40 €» e' un'offerta, non un conto."""
    return next((s for s in conti_giusti.sbagliati(risposta) if not s.poco and "+" in s.conto), None)


def _c_era(cifre: str, testi: list[str]) -> bool:
    """Quel numero, scritto in un modo o nell'altro, sta in quei testi."""
    v = conti_giusti.numero(cifre)
    tondo = f"{v:.2f}"
    intero, dopo = tondo.split(".")
    migliaia = f"{int(intero):,}"
    modi = {f"{i}{s}{d}" for i, s in ((intero, ","), (intero, "."), (migliaia, "."), (migliaia.replace(",", "."), ","), (migliaia.replace(",", " "), ",")) for d in {dopo, dopo.rstrip("0")} if d}
    if dopo == "00":
        modi |= {intero, migliaia, migliaia.replace(",", "."), migliaia.replace(",", " ")}
    cerca = re.compile(r"(?<![\d.,])(?:" + "|".join(re.escape(m) for m in sorted(modi, key=len, reverse=True)) + r")(?!\d|[.,]\d)")
    return any(cerca.search(t) for t in testi)


_ADDENDI = re.compile(r"(?<![\d.,])\d[\d.,]{0,14}(?: ?[a-z€]{0,5} ?\+ ?\d[\d.,]{0,14}){2,60}", _I)
_DUE_NUMERI = re.compile(r"(?<![\d.,/:])(?P<a>\d{1,6}(?:[.,]\d{1,3})?) ?(?P<u>km|kg|€|euro|ore|h|l|litri|pz|pezzi|miles?|hours?|stunden|heures?|horas?)?\b(?P<t>[^\d\n;|]{0,40}?)(?:\b(?:e|più|piu'|and|plus|und|y|et)|\+)"
                         r" (?P<b>\d{1,6}(?:[.,]\d{1,3})?)(?! ?[%°/:]|[.,]?\d) ?(?P<v>km|kg|€|euro|ore|h|l|litri|pz|pezzi|miles?|hours?|stunden|heures?|horas?)?\b", _I)


def _uno_di_due(stato: dict, chiesto: str, risposta: str) -> str:
    """«Fondi, 37 km all'andata e 37 al ritorno», e nel conto di 37 ce n'e' uno solo (25/12/2026). "" = i numeri di ogni riga ci sono tutti."""
    if not vuole(chiesto):
        return ""
    conti = [m[0] for m in _ADDENDI.finditer(risposta)] + [m[0] for x in (stato.get("messages") or [])[-60:] if isinstance(x, dict) for c in x.get("tool_calls") or ()
                                                          if (c.get("function") or {}).get("name") == "calcola" for m in _ADDENDI.finditer(str(c["function"].get("arguments") or ""))]
    for conto in conti[:6]:
        messi = Counter(conti_giusti.numero(n.rstrip(".,")) for n in re.findall(r"\d[\d.,]*", conto))
        for riga in dict.fromkeys(r.strip() for t in stato.get("letti_pc") or [] for r in str(t)[:40_000].splitlines() if len(r) < 400):
            if not (m := _DUE_NUMERI.search(riga)) or not (m["u"] or m["v"]) or m["u"] and m["v"] and m["u"].lower() != m["v"].lower():
                continue
            a, b = conti_giusti.numero(m["a"]), conti_giusti.numero(m["b"])
            if messi[a] == 1 if a == b else bool(messi[a]) != bool(messi[b]):
                return (f"Nella riga «{riga[:160]}» i numeri sono due, {m['a']} e {m['b']}, e nel conto ne hai messo uno solo. Se servono tutti e due per quello che ha chiesto l'utente, sommali tutti e due: ripassa le righe una per "
                        "una, rifai il conto con calcola scrivendo ogni numero, e rispondi col risultato giusto.")
    return ""


def a_mente(stato: dict, chiesto: str, risposta: str) -> str:
    """Quello che non va nel totale che sta per dire, detto a Jack. "" = va bene."""
    if meta := _uno_di_due(stato, chiesto, risposta):
        return meta
    if s := _somma_sbagliata(risposta):
        return (f"Il conto «{s.conto[:300]} = {s.detto}» e' sbagliato: fa {s.giusto}. Riscrivi la risposta col numero giusto dappertutto, anche dove il totale e' detto da solo e nei numeri che "
                "ne vengono fuori.")
    if not vuole(chiesto) or "calcola" not in str(stato.get("nomi_attivi") or ""):
        return ""
    m = _SOLDI.search(risposta)
    detto = (m[1] or m[2] or m[3]) if m else ""
    if not detto or re.search(r"(?i)\b(?:circa|quasi|about|around|approx\w*|ungef[aä]hr|environ|aproximad\w+)\W{1,4}$", risposta[max(0, m.start() - 16):m.start()]):
        return ""
    if any(conti_giusti.numero(c["risultato"]) == conti_giusti.numero(detto) for c in conti_giusti._UGUALE.finditer(risposta)):   # il conto e' scritto li', e torna
        return ""
    try:
        if _c_era(detto, [chiesto, *(stato.get("letti_pc") or []), *(str(t) for _chi, t in stato.get("detti_prima") or [])]):
            return ""
    except ValueError:
        return ""
    return (f"«{detto}» non c'e' in quello che hai letto e non l'hai calcolato con uno strumento: a mente i conti vengono sbagliati. Rifallo con calcola, scrivendo tutti i numeri uno per uno "
            "(«71.35 + 45 + 38.5»), poi rispondi con quel risultato.")


def corretta(stato: dict, risposta: str) -> str:
    """La somma sbagliata, detta e ridetta: se i numeri sommati li ha letti davvero, a essere sbagliato e' il totale, e lo si cambia dappertutto."""
    for _ in range(4):
        s = _somma_sbagliata(risposta)
        if not s or re.search(r"[×x*·÷/:]", s.conto):
            break
        letti = stato.get("letti_pc") or []
        if not all(_c_era(n, letti) for n in conti_giusti._NUMERO.findall(s.conto)) or _c_era(s.detto, letti):
            break
        risposta = re.sub(rf"(?<![\w.,]){re.escape(s.detto)}(?!\d|[.,]\d)", s.giusto, risposta)
    return risposta
