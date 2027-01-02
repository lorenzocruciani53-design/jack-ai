"""«Quanto ho speso in tutto a novembre?»: le somme di una tabella le fa un programma, non un'AI (24/12/2026).

Provando Jack con un'AI vera: aveva letto il file delle spese, scelto le otto righe giuste di novembre e scritto il conto per intero, «71,35 + 45,00 + … = 341,35». Faceva 396,35.
- nota(): i conti gia' fatti di un CSV o di un foglio Excel (in tutto, mese per mese, voce per voce), da mettere accanto al testo letto;
- a_mente(): quello che sta per dire e' una somma sbagliata, o un totale che non ha ne' letto ne' calcolato (fine_lavoro.py lo rimanda a rifarlo);
- corretta(): se la somma sbagliata la ridice uguale, il totale giusto lo mette il codice.
Solo regole, niente AI. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import csv
import functools
import io
import itertools
import re
from collections import Counter

from . import conta_righe, conti_giusti, date_campo, quale_media, quante_caselle, stesso_nome, venduti_a_prezzo

_I = re.IGNORECASE
_VUOLE = re.compile(r"\bquant[oaie]\b|\btotal\w*|\bsomm[aei]\w{0,4}\b|\bin tutto\b|\bcomplessiv\w*|\bmedi[ao]\b|\briepilog\w*|\bresocont\w*|\bbilanci\w*|\banalizz\w*|\bstatistic\w*|\breport\b|\bhow (?:much|many)\b|\bsum(?:mar\w+)?\b|"
                    r"\baltogether\b|\baverage\b|\banaly\w+|\bwie ?viele?\b|\binsgesamt\b|\bgesamt\w*|\bsumme\b|\bdurchschnitt\w*|\bcombien\b|\bmoyenne\b|\bcu[aá]nt[oa]s?\b|\bsuma\w*|\bpromedio\b|\bquant[oa]s\b|\bm[eé]dia\b", _I)
_VALUTA = r"(?:€|eur|euro|\$|usd|£|gbp|chf)?"
_CIFRA = re.compile(rf"([(−–+-]?)[ ]?{_VALUTA}[ ]?([−–+-]?)[ ]?(\d[\d.,'’]{{0,20}}(?:[ ]\d{{3}}(?:[.,]\d{{1,2}})?){{0,3}})[ ]?(?:{_VALUTA}|kg|km|kwh|ore|h|l|pz)[ ]?([)−–-]?)", _I)
_DATA = re.compile(r"(\d{1,4})[/.-](\d{1,2})[/.-](\d{1,4})(?:[ T]\d{1,2}[:.]\d{2}[\d:.]{0,12})?")
_DATA_A_PAROLE = re.compile(r"[^\W\d]{0,12}\.?,? ?\d{1,2}(?:°|\.)?[ -][^\W\d]{3,10}\.?,?[ -](?:\d{4}|\d{2})")
_DURATA = re.compile(r"(\d{1,3}):([0-5]\d)(?::[0-5]\d)?")
_NON_SI_SOMMA = re.compile(r"(?:n|nr|num|numero|id|cod|codice|code|#|riga|row|anno|year|jahr|cap|zip|tel\w*|cell\w*|phone|fattura|invoice|rechnung|ordine|order|matricola|tessera|lotto|giorno|day|tag|mese|month|monat|p\.? ?iva|"
                           r"partita iva|sconto|discount|et[aà]|age|saldo\b.*|balance|kontostand|solde|progressiv\w*|ora|orario|ora (?:di )?(?:inizio|fine|entrata|uscita|arrivo|partenza)|time|uhrzeit|heure|hora|(?:n|nr|num|numero|id|cod|codice)\b[.°º]? ?\w{0,20})[.°º]?", _I)
_QUANTI_SONO = re.compile(r"(?:n|nr|num|numero|number|no|anzahl|nombre)\b[.°º]? ?(?:di |de |of )?(?:passi|pagine|clienti|persone|ospiti|presenze|assenze|ore|km|chilometri|pezzi|visite|coperti|allievi|alunni|bambini|partecipanti|iscritti|steps|pages|customers|people|guests|visitors)", _I)   # «Numero passi» non e' il numero di una fattura
_QUANTITA = re.compile(r"q(?:\.|t)[\w.àa']{0,5}|quantit\w+|pezzi|pz\.?|colli|n\.? pezzi|qty|menge|cantidad|quantidade|giacenza|stock", _I)
_PREZZO = re.compile(r"(?:prezzo|costo|price|unit price|preis|prix|precio|preço|cost)\b.{0,30}|.{0,20}\bunit(?:ario|\.|à)?", _I)
# «Totale», «Total amount», «Summe:»; non «Total Erg» e «Somma Vesuviana», che sono un distributore e un paese (26/12/2026)
_DOPO_TOTALE = r"(?=\s{0,3}(?:$|[^\w\s]|\d|(?:general\w{0,2}|geral|amount|due|for|of|the|de|du|des|der|die|da|del|della|delle|dei|di|dos|das|per|in|by|price|costs?|expenses|spent|sales|hours|month|year|ttc|ht|complessiv[oa]|parziale|mese|anno|euro|eur|usd|sum|net|gross|vat|iva|spese|entrate|uscite|fattura|ordine|totale?|betrag|ore|km)\b))"
_DI_TOTALE = re.compile(rf"(?:sub[ -]?)?total[ei]\b|(?:sub[ -]?|grand )?(?:total|tot)\b{_DOPO_TOTALE}|(?:somma|summe|suma|somme|sum)\b{_DOPO_TOTALE}|gesamt(?:\w{{1,12}}\b|{_DOPO_TOTALE})|saldo (?:inizial|final)e", _I)
_MAI_SOMMATE = re.compile(r"temperatur|gradi\b|febbre\b|massim[ae]\b|minim[ae]\b|pression|sistolic|diastolic|battiti\b|glicemi|umidit|altezz|statur|saturazion|blood pressure|systol|diastol|temperature|humidity|heart rate|blutdruck|temperatur", _I)   # la somma delle temperature non dice niente (26/12/2026)
_ORE = re.compile(r"\bor[ae]\b|\bdurat|\btempo\b|\bhours?\b|\bduration\b|\bstunden\b|\bdauer\b|\bheures?\b|\bhoras?\b", _I)
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_RIGHE = 60_000


# «Quale prodotto ha incassato di più?», «in che giorno ho speso di meno?»: senza «quanto» ne' «totale», ma sono somme lo stesso.
_CLASSIFICA = re.compile(r"\b(?:qual[ei]?|chi|che|which|who|what|welche[rs]?|wer|quel(?:le)?|cu[aá]l|qui[eé]n|quem)\b[^?\n]{0,90}\b(?:più|piu|meno|maggior\w{0,4}|minor\w{0,2}|most|least|highest|lowest|meisten|wenigsten|plus|moins|más|menos|mais)\b", _I)
_SI_SOMMANO = re.compile(r"\b(?:incass|vend|spes|spend|guadagn|fattur|lavorat|consum|percors|pagat|ricav|usc(?:it|ite)|entrat|vendit|pezzi|sold|sell|sales|spent|earn|revenue|income|verkauf|umsatz|ausgeb|vendu|dépens|gagn|vendid|vendas|gast)\w{0,6}\b", _I)
_PER_GIORNO = re.compile(r"\bgiorn[oi]\b|\bdays?\b|\btage?n?\b|\bjours?\b|\bd[ií]as?\b", _I)


def vuole(chiesto) -> bool:
    return bool(_VUOLE.search(str(chiesto or "")[:4000]))


_CHIEDE_QUANTO = re.compile(r"(?i)\bquant[oaie]\b|\b(?:dimmi|dammi|fammi sapere|mi dici|calcola\w*|tell me|how much)\b[^.!?\n]{0,40}\b(?:total\w*|somma|media|saldo)\b|\bin tutto\b")


def chiede_quanto(chiesto) -> bool:
    """Vuole sentirselo dire: «metti il totale in fondo» no, «dimmi quanto viene» sì."""
    return bool(_CHIEDE_QUANTO.search(str(chiesto or "")[:4000]))


def classifica(chiesto) -> bool:
    c = str(chiesto or "")[:4000]
    return bool(_CLASSIFICA.search(c) and _SI_SOMMANO.search(c))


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
    fuori: list[list[str]] = []
    try:
        for riga in csv.reader(io.StringIO(testo), delimiter=segno):
            fuori.append([" ".join(c.split()) for c in riga])
            if len(fuori) > _RIGHE:
                return [], False   # troppo lunga: meglio niente che una somma a meta'
    except csv.Error:
        return [], False
    return (_coi_decimali(fuori) if segno == "," else fuori), segno == ","


def _coi_decimali(righe: list[list[str]]) -> list[list[str]]:
    """«01/12/2026,72,4»: la virgola dei decimali e quella fra le colonne sono la stessa, e 72,4 diventava 72. Si rimette insieme quando si puo' in un modo solo; se no niente conti (26/12/2026)."""
    inizio = _testata(righe)
    if inizio < 0:
        return righe
    larga, fuori = len(righe[inizio]), righe[:inizio + 1]
    dritte = [r for r in righe[inizio + 1:] if len(r) == larga and any(r)]
    in_fondo_parole = bool(dritte) and not any(_cifra(r[-1]) for r in dritte if r[-1])
    for r in righe[inizio + 1:]:
        while len(r) > larga and not r[-1]:
            r = r[:-1]
        if len(r) <= larga:
            fuori.append(r)
            continue
        di_troppo = len(r) - larga
        coppie = [j for j in range(len(r) - 1) if re.fullmatch(r"[−–-]?\d{1,7}", r[j]) and re.fullmatch(r"\d{1,2}", r[j + 1])]
        modi = [x for x in itertools.combinations(coppie, di_troppo) if all(b - a > 1 for a, b in zip(x, x[1:]))] if len(coppie) <= 12 else []
        if len(modi) == 1:
            intera, j = [], 0
            while j < len(r):
                intera.append(f"{r[j]},{r[j + 1]}" if j in modi[0] else r[j])
                j += 2 if j in modi[0] else 1
            fuori.append(intera)
        elif not modi and in_fondo_parole:   # la virgola in piu' e' nelle note
            fuori.append([*r[:larga - 1], ", ".join(r[larga - 1:])])
        else:
            return []
    return fuori


def _cifra(cella: str) -> tuple[int, str] | None:
    """(segno, cifre) se in quella casella c'e' un numero e basta. «6-» e' un voto, non meno sei; «45,30-» un importo in uscita."""
    m = _CIFRA.fullmatch(cella) if 0 < len(cella) <= 40 else None
    if m and m[4] in ("-", "−", "–") and m[4] and not re.search(r"[.,]\d{2}$", m[3]):
        return None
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


def di_anni(r: list[str], dopo: list[list[str]]) -> bool:
    """«Mese | 2025 | 2026», «Alunno | 1 | 2 | 3»: sono i nomi delle colonne, non una riga di numeri."""
    r = ["" if c == "(vuota)" else c for c in r]
    numeri = [c for c in r[1:] if c.isdigit()]
    if len(numeri) < 2 or not r[0] or _cifra(r[0]) or any(c and not c.isdigit() and _cifra(c) for c in r[1:]):
        return False
    n = [int(c) for c in numeri]
    di_fila = all(abs(b - a) == 1 for a, b in zip(n, n[1:])) and len({b - a for a, b in zip(n, n[1:])}) == 1
    anni = all(1990 <= x <= 2100 for x in n)
    return di_fila and (anni or n[0] == 1) and len([x for x in dopo if x and x[0] and not _cifra(x[0])]) >= 2 and (anni or not all(re.fullmatch(r"\d", c) for x in dopo[:2] for c in x[1:] if c))


def _testata(righe: list[list[str]]) -> int:
    """Dov'e' la riga coi nomi delle colonne (gli estratti conto prima hanno qualche riga loro). -1 = non c'e'."""
    for i, r in enumerate(righe[:30]):
        piene = [c for c in r if c]
        if di_anni(r, righe[i + 1:i + 5]):
            return i
        if len(piene) >= 2 and not any(_cifra(c) or _DATA.fullmatch(c) for c in piene):
            dopo = [x for x in righe[i + 1:i + 5] if sum(map(bool, x)) >= 2]
            if dopo and any(_cifra(c) or _DATA.fullmatch(c) for x in dopo for c in x):
                return i
    return -1


def testata(righe: list[list[str]]) -> int:
    """Come _testata, anche per una tabella di sole parole («nome;gruppo»): li' i nomi sono la prima riga, se sotto non si ripete nessuno di loro. Senza, «gruppo = 1» finiva fra i gruppi."""
    if (i := _testata(righe)) >= 0 or not righe:
        return i
    prima = righe[0]
    sotto = [r for r in righe[1:] if any(r)]
    parole = len(prima) >= 2 and all(prima) and len({c.lower() for c in prima}) == len(prima) and not any(_cifra(c) or _DATA.fullmatch(c) or len(c) > 40 for c in prima)
    return 0 if parole and len(sotto) >= 2 and not any(j < len(r) and r[j].lower() == c.lower() for r in sotto for j, c in enumerate(prima)) and any(
        len({r[j].lower() for r in sotto if j < len(r)}) < 0.8 * len(sotto) for j in range(len(prima))) else -1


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
    if not piene or _NON_SI_SOMMA.fullmatch(nome.strip()) and not _QUANTI_SONO.fullmatch(nome.strip()):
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
    if all(v == int(v) for v in interi) and (sum(abs(v) >= 1e7 for v in interi) > 0.5 * len(interi) or len(interi) > 3 and all(b - a == 1 for a, b in zip(interi, interi[1:])) and not quale_media.natura(nome)):
        return None   # numeri di telefono, codici, righe numerate; non i chilometri di quattro giorni: 5, 6, 7, 8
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
    inizio = testata(righe)
    corpo = [r for r in righe[inizio + 1:] if any(r)]
    larga = max((len(r) for r in corpo), default=0)
    if len(corpo) < 2 or larga < 2:
        return []
    totali = [r for r in corpo if any(_DI_TOTALE.match(c) for c in r if c)]
    corpo = [[*r, *[""] * (larga - len(r))] for r in corpo if r not in totali]
    if len(corpo) < 2:
        return []
    nomi = [(righe[inizio][j] if inizio >= 0 and j < len(righe[inizio]) else "") or f"colonna {j + 1}" for j in range(larga)]
    date, giorni, somme, voci = None, [], [], []
    for j, nome in enumerate(nomi):
        celle = [r[j] for r in corpo]
        piene = [c for c in celle if c]
        if not piene:
            continue
        mesi = _mesi_di(celle)
        if sum(m is not None for m in mesi) >= 0.9 * len(piene):
            date, giorni = date or mesi, giorni or celle
        elif colonna := _numeri(nome, celle, inglese, excel):
            somme.append(colonna)
        elif not all(_cifra(c) for c in piene):
            voci.append((nome, stesso_nome.in_colonna(celle)))
    somme = [c for c in somme if not _MAI_SOMMATE.match(c.nome.strip())]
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
    dove, nominata = conta_righe.condizioni(nomi, corpo, chiesto)
    c_entra = {nomi[j] for j in dove} | ({nomi[nominata]} if nominata is not None else set())
    per_voce.sort(key=lambda x: x[0] not in c_entra)   # «quanti ordini annullati?»: per prima la colonna di cui parla, che poteva essere la terza e non si vedeva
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
            per_giorno = _gruppi([g[:10] for g in giorni]) if colonna and _PER_GIORNO.search(chiesto) else {}
            if 1 < len(per_giorno) <= 800:
                in_fila = sorted(per_giorno, key=lambda g: -sum(colonna.valori[i] or 0 for i in per_giorno[g]))
                dette_cosi = [f"{g} = {colonna.dice(per_giorno[g])}" for g in in_fila]
                fuori.append(f"{nome} per giorno, dal più alto: " + "; ".join(dette_cosi if len(dette_cosi) <= 12 else [*dette_cosi[:5], "…", *dette_cosi[-3:]]))
            if len(per_mese) > 1 and colonna and not colonna.ore and quale_media.natura(colonna.nome) != "misura" and re.search(r"(?i)\bmedi[ao]\b|average|durchschnitt|moyenne|promedio|m[eé]dia", chiesto):
                fuori.append(f"{nome} in media al mese = {_scrivi(sum(v or 0 for v in colonna.valori) / len(per_mese), max(colonna.decimali, 2))} (su {len(per_mese)} mesi)")
        for titolo, gruppi in per_voce[:2]:
            fuori.append(f"{nome} per «{titolo}»: {dette(colonna, gruppi, titolo)}")
            for voce, quali in gruppi.items():   # «quanto di benzina a novembre?»
                if per_mese and len(per_mese) > 1 and _parole(voce) and _parole(voce) <= cercate:
                    loro = set(quali)
                    fuori.append(f"{nome} solo «{voce[:40]}», per mese: {dette(colonna, _gruppi([m if i in loro else None for i, m in enumerate(date)]), 'mese')}")
    if not somme:
        fuori += conta_righe.di_tabella(nomi, corpo, chiesto)
    elif len(dove) > 1:   # «quanto ho speso di benzina a Roma?»
        sue = conta_righe.quelle(corpo, dove)
        fuori.insert(1, f"solo le righe con {' e '.join(f'{nomi[j]} = «{d[:40]}»' for j, (_v, d) in dove.items())}: {len(sue)}" + ("; " + "; ".join(f"«{c.nome}» = {c.dice(sue)}" for c in somme[:3]) if sue else ""))
    return fuori


def _e_una_tabella(righe: list[list[str]]) -> bool:
    """Un file di testo e' una tabella se quasi tutte le righe hanno le stesse colonne. In una lettera le virgole non lo sono: «quante righe per colonna 1: Gentile cliente = 1» (26/12/2026)."""
    larghe = [len(r) for r in righe if any(r)]
    quante = max(larghe.count(n) for n in {*larghe}) if larghe else 0
    return bool(larghe) and quante >= 0.85 * len(larghe) and max({*larghe}, key=larghe.count) >= 2


def nota(testo: str, dati: bytes, nome: str, chiesto: str) -> str:
    """I conti gia' fatti di quel file, se e' una tabella e l'utente vuole sapere quanto. "" = niente da dire."""
    if not (vuole(chiesto) or classifica(chiesto)):
        return ""
    fine, pezzi = (nome if isinstance(nome, str) else "").rsplit(".", 1)[-1].lower(), []
    try:
        if fine in ("xlsx", "xlsm", "xltx"):
            from . import ufficio
            tagli: list = []
            tutti: list = []
            for foglio, righe in ufficio.fogli_excel(dati, tagliato=lambda: tagli.append(1)):
                lette = [["" if v is None else " ".join(str(v).split()) for v in r] for r in righe]
                if tagli or len(lette) > _RIGHE:
                    tutti.clear()   # uno schema letto a meta' non si conta
                    break
                tutti.append((foglio, lette))
                if len(pezzi) < 3 and (conti := _di_tabella(lette, False, True, chiesto)):
                    pezzi.append((foglio, conti))
            if contate := quante_caselle.conti(tutti, chiesto):
                pezzi = [("", contate), *((f, x) for f, x in pezzi if not quante_caselle.schema(dict(tutti).get(f) or []))]
        elif fine in ("csv", "tsv", "txt"):
            righe, inglese = _da_csv(testo)
            if fine == "txt" and not (righe and len({len(r) for r in righe}) == 1) and (elenco := riga_per_riga(testo)):   # le virgole di «Roma, fiera, 126 km» non sono colonne
                return elenco
            if (fine != "txt" or _e_una_tabella(righe)) and (conti := _di_tabella(righe, inglese, False, chiesto)):
                pezzi.append(("", conti))
    except Exception:  # noqa: BLE001 - i conti in piu' sono un aiuto: il testo del file si legge lo stesso
        return ""
    a_pezzi = venduti_a_prezzo.nota(testo)   # quanti venduti per il prezzo di uno
    if not pezzi:
        return a_pezzi or riga_per_riga(testo)
    return a_pezzi + ("\n\nCONTI GIA' FATTI da Jack su tutto il file, esatti (per un totale usa questi, senza rifarlo a mente; rispondi con una frase normale, solo col numero che ha chiesto):\n"
            + "\n".join(f"- {f'[{foglio}] ' if foglio else ''}{c}" for foglio, conti in pezzi for c in conti)[:3500])


# ---- un elenco di righe, ognuna col suo numero: «4 dic - Roma, fiera con il capo, 126 km»

_MISURE = {"km": "km", "chilometr": "km", "€": "€", "eur": "€", "or": "ore", "h": "ore", "kg": "kg", "chil": "kg", "l": "litri", "lt": "litri", "litr": "litri", "pz": "pezzi", "pezz": "pezzi", "min": "minuti", "minut": "minuti",
           "kwh": "kWh", "mc": "metri cubi", "metri cub": "metri cubi", "mil": "miles", "mile": "miles", "hour": "ore", "stund": "ore", "heur": "ore", "hor": "ore", "$": "$", "£": "£", "pagin": "pagine", "page": "pagine"}
_UNITA = r"(?:chilometr[io]|km|metri cubi|mc|kwh|kg|chili|litri|lt|l|pezzi|pz|minuti|min|ore|ora|h|hours?|stunden?|heures?|horas?|miles?|pagin[ae]|pages?|€|euro|eur|\$|£)"
_CON_MISURA = re.compile(rf"(?<![\w.,/:-])(?:(?P<p>[€$£]) ?(?P<q>\d{{1,7}}(?:[.,]\d{{1,3}}){{0,2}})|(?P<n>\d{{1,7}}(?:[.,]\d{{1,3}}){{0,2}}) ?(?P<u>{_UNITA}))(?![\w/])", _I)
_ALTRO_GIRO = re.compile(r"[^\d\n;|=]{0,40}?(?:\b(?:e|ed|più|piu'|and|plus|und|y|et)|\+) (?P<b>\d{1,6}(?:[.,]\d{1,3})?)(?= ?(?:al |di |il |per il |on the |way )?(?:ritorno|tornare|tornando|back|return|zurück|retour|vuelta|volta)\b|\s*(?:[.;)]|$))", _I)
_ANDATA = re.compile(r"\b(?:andata|ritorno|there|back|return|hin|zurück|aller|retour|ida|vuelta|volta)\b", _I)


def _misura(detta: str) -> str:
    d = detta.lower()
    return _MISURE.get(d) or next((v for k, v in sorted(_MISURE.items(), key=lambda x: -len(x[0])) if len(k) > 1 and d.startswith(k)), d)


def _righe_con_misura(testo) -> tuple[str, list[tuple[str, list]]] | None:
    """(la misura, [(la riga, i suoi numeri)]) di un elenco dove ogni riga ha la sua quantita'. None = non e' un elenco cosi', o in una riga i numeri sono di piu' e non si capisce quali contano."""
    per, dubbie = {}, set()
    for riga in str(testo or "")[:60_000].splitlines()[:400]:
        r = " ".join(riga.split())
        if not r or len(r) > 300 or _DI_TOTALE.match(r.lstrip("-•* ")):
            continue
        trovati = [(m, _misura(m["p"] or m["u"])) for m in _CON_MISURA.finditer(r)]
        for misura in {u for _m, u in trovati}:
            suoi = [m for m, u in trovati if u == misura]
            try:
                numeri = [conti_giusti.numero((m["q"] or m["n"]).rstrip(".,")) for m in suoi]
                if len(suoi) == 1 and (altro := _ALTRO_GIRO.match(r, suoi[0].end())):
                    numeri.append(conti_giusti.numero(altro["b"]))
            except (ValueError, ArithmeticError):
                continue
            if len(suoi) > 1 and not _ANDATA.search(r):
                dubbie.add(misura)
            per.setdefault(misura, []).append((r, numeri))
    buone = [(u, v) for u, v in per.items() if len(v) >= 3 and u not in dubbie]
    return max(buone, key=lambda x: len(x[1])) if buone else None


def _tondo(n) -> str:
    return f"{n:f}".rstrip("0").rstrip(".").replace(".", ",") if "." in f"{n:f}" else f"{n:f}"


def _dette(misura: str, righe: list) -> str:
    return "\n".join(f"{i}) {r[:90]}: " + (f"{' + '.join(map(_tondo, nn))} = {_tondo(sum(nn))} {misura}" if len(nn) > 1 else f"{_tondo(nn[0])} {misura}") for i, (r, nn) in enumerate(righe[:40], 1))


_E_IL_TUTTO = re.compile(r"(?i)\b(?:prezzo|total\w|importo|costo|valore|complessiv\w+|in tutto|preventivo|corrispettivo|compenso)\b")
_E_UN_PEZZO = re.compile(r"(?i)\b(?:accont[oi]|saldo|rat[ae]|anticip[oi]|caparra|cauzione|rest(?:o|ante|anti)|rimanen\w+|versat\w|prim[oa] (?:parte|versamento)|second[oa] (?:parte|versamento)|imponibile|iva)\b")


def _in_tutto(misura: str, righe: list) -> str:
    """«Tutte insieme fanno 74 km». Prezzo 6.400, acconto 1.920, saldo 4.480: la prima e' gia' le altre due, e sommarle tutte dava 12.800 euro che non esistono (2/1/2027).
    Lo devono dire le parole: pane 10, verdura 20 e carne 30 fanno 60."""
    somme_ = [sum(nn) for _r, nn in righe]
    i = somme_.index(di_piu := max(somme_))
    if di_piu * 2 == sum(somme_) and _E_IL_TUTTO.search(righe[i][0]) and not _E_UN_PEZZO.search(righe[i][0]) and all(_E_UN_PEZZO.search(r) for k, (r, _nn) in enumerate(righe) if k != i):
        return f"La riga {i + 1}) e' gia' la somma delle altre: in tutto fanno {_tondo(di_piu)} {misura}"
    return f"Tutte insieme fanno {_tondo(sum(somme_))} {misura}"


def riga_per_riga(testo) -> str:
    """I numeri di un elenco, gia' letti riga per riga: «37 km all'andata e 37 al ritorno» sono 74, e un'AI ne contava uno, o inventava il totale (25/12/2026)."""
    if not (trovate := _righe_con_misura(testo)) or len(trovate[1]) > 40:
        return ""
    misura, righe = trovate
    if misura in ("€", "$", "£") and venduti_a_prezzo.solo_prezzi(r for r, _nn in righe):   # «a 38,00 euro l'uno»: la somma dei prezzi di un pezzo solo non dice niente
        return ""
    return (f"\n\nI NUMERI DI OGNI RIGA, gia' letti da Jack:\n{_dette(misura, righe)}\n{_in_tutto(misura, righe)}. Se all'utente ne servono solo alcune, scegli quali e somma "
            "quelle con calcola, scrivendole una per una; se c'e' un prezzo, moltiplica li'. Non farlo a mente.")


def _non_viene_da_li(stato: dict, chiesto: str, risposta: str) -> str:
    """«522 km in tutto, 456 di lavoro», e da quelle righe non puo' venire ne' l'uno ne' l'altro (25/12/2026). "" = le somme che dice si possono fare, o non c'e' un elenco cosi'."""
    for testo in list(stato.get("letti_pc") or [])[-20:]:
        if not (trovate := _righe_con_misura(testo)) or len(trovate[1]) > 30:
            continue
        misura, righe = trovate
        somme_, singoli = [sum(nn) for _r, nn in righe], {n for _r, nn in righe for n in nn}
        raggiunte = {0}
        for s in somme_:
            raggiunte |= {x + s for x in raggiunte}
            if len(raggiunte) > 200_000:
                return ""
        for m in list(_CON_MISURA.finditer(risposta[:6000]))[:30]:
            if _misura(m["p"] or m["u"]) != misura or re.search(r"(?i)\b(?:circa|quasi|about|around|approx\w*|ungef[aä]hr|environ|aproximad\w+)\W{1,4}$", risposta[max(0, m.start() - 16):m.start()]):
                continue
            detto = (m["q"] or m["n"]).rstrip(".,")
            try:
                n = conti_giusti.numero(detto)
                if n in raggiunte or n in singoli or _c_era(detto, [chiesto, *(t for t in stato.get("letti_pc") or [] if t is not testo)]):
                    continue
            except (ValueError, ArithmeticError):
                continue
            return (f"«{detto} {misura}» non viene da nessuna somma delle righe che hai letto. I numeri veri, riga per riga:\n{_dette(misura, righe)}\n{_in_tutto(misura, righe)}. Scegli le righe che servono a "
                    "quello che ha chiesto l'utente, sommale con calcola scrivendole una per una (e moltiplica li', se c'e' un prezzo), poi rispondi solo col risultato giusto.")
    return ""


# ---- quando sta per rispondere

_SOLDI = re.compile(r"(?<![\w.,/:])(?:(?:€|\$|£) ?(\d[\d.,]{0,14}\d|\d)|(\d[\d.,]{0,14}\d|\d) ?(?:€|euro\b|eur\b|\$|usd\b|£|chf\b))|(?<![\w.,/:-])(\d{1,3}(?:\.\d{3}){0,3},\d{2}|\d{1,7}[.,]\d{2})(?![\d%:/]|[.,]\d| ?(?:%|kg|km|cm|gb|mb|uhr))", _I)


def _somma_sbagliata(risposta: str):
    """La prima somma scritta per intero che non torna (non di un centesimo: a quello pensa conti_giusti). «6 x 1,5 = 2,40 €» e' un'offerta, non un conto."""
    return next((s for s in conti_giusti.sbagliati(risposta) if not s.poco and "+" in s.conto), None)


def coi_centesimi_a_parte(intero: int, centesimi: str) -> re.Pattern:
    """Nei negozi i centesimi sono scritti in piccolo: «€239» e sotto «90», «7 ,90», «€ 1.299» e «00», «12 euro e 50», o tutto attaccato («€23990»)."""
    i = r"[.,'’ \u00a0\u202f]?".join(f"{intero:,}".split(","))
    a_capo, vicino, fine = r"(?:\n[ \t]{0,3}(?:· ?)?)?", r"[ \t]{0,3}", rf"{centesimi}(?!\d|[.,:/]\d)"
    # Con un punto o la valuta in mezzo sulla stessa riga; se vanno a capo, la valuta deve esserci: «19» e sotto «30 posti» non e' un prezzo.
    return re.compile(rf"(?<!\d)(?<!\d[.,])(?:{i}(?:{vicino}{a_capo}(?:[,.]|€{vicino}[,.]?)|{vicino}€{vicino}{a_capo}[,.]?|{vicino}euro e ){fine}|"
                      rf"[€$£]\s?{i}{vicino}{a_capo}(?:[,.]{a_capo})?{fine}|{i}{vicino}{a_capo}{centesimi}\s?[€$£])", _I)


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
    if any(cerca.search(t) for t in testi):
        return True
    if dopo == "00" or v < 1:
        return False
    a_parte = coi_centesimi_a_parte(int(intero), dopo)
    return any(a_parte.search(t) for t in testi)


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
    if (s := _somma_sbagliata(risposta)) and s.voci:   # «Cartiera: 112,20 € (caffè 140 × 0,50 + …)» (26/12/2026): il totale era quello giusto, e i caffe' quelli della Stazione. Quale dei due correggere non si indovina
        non_tornano = "; ".join(f"«{x.conto[:200]}» fa {x.giusto}, non {x.detto}" for x in [x for x in conti_giusti.sbagliati(risposta) if x.voci and not x.poco][:8])
        return (f"Questi conti non tornano: {non_tornano}. In ognuno e' sbagliato o il totale o quello che hai messo nel conto: riguarda nel documento i numeri e i prezzi proprio di quella voce, note comprese, e rifalli"
                + (" con calcola" if "calcola" in str(stato.get("nomi_attivi") or "") else "") + ". Poi riscrivi la risposta coi numeri giusti dappertutto, e se quelli sbagliati li hai gia' scritti in un file correggi anche il file.")
    if s:
        return (f"Il conto «{s.conto[:300]} = {s.detto}» e' sbagliato: fa {s.giusto}. Riscrivi la risposta col numero giusto dappertutto, anche dove il totale e' detto da solo e nei numeri che "
                "ne vengono fuori.")
    if vuole(chiesto) and (no := _non_viene_da_li(stato, chiesto, risposta)):
        return no
    if not vuole(chiesto) or "calcola" not in str(stato.get("nomi_attivi") or "") or stato.get("prezzi_rimandati"):   # il prezzo mai letto gliel'ha gia' fatto rifare prezzi_letti, che se resta lo dice in fondo: una seconda volta e' solo attesa (30/12/2026)
        return ""
    return next((no for m in list(_SOLDI.finditer(risposta[:8000]))[:8] if (no := _inventato(stato, chiesto, risposta, m))), "")


_A_PAROLE = {"due": "2", "tre": "3", "quattro": "4", "cinque": "5", "sei": "6", "sette": "7", "otto": "8", "nove": "9", "dieci": "10", "undici": "11", "dodici": "12", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10"}
_UNA_PAROLA = re.compile(r"\b(?:" + "|".join(_A_PAROLE) + r")\b", _I)
_PERCENTO = re.compile(r"(?<![\d.,])(\d{1,2}(?:[.,]\d{1,2})?)\s?(?:%|per\s?cento\b|percent\b|prozent\b)", _I)
_QUANTI = re.compile(r"(?<![\d.,/:€-])(\d{1,2})\s(?:x\s|per\s)?(?!(?:euro|eur|€|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|anni)\b)[^\W\d_]{3,}", _I)


def _torna_a_parole(risposta: str, m: re.Match, detto: str, fonti: list) -> bool:
    """«9 giorni a 8,50 € fanno 76,50 €»: il conto e' scritto li' accanto, a parole o in una riga di tabella, coi prezzi che ha letto, e torna. Rifarlo con uno strumento e' solo un'altra attesa."""
    prima = [x.end() for x in re.finditer(r"[.!?;](?=\s)|\n", risposta[max(0, m.start() - 400):m.start()])]
    inizio = max(0, m.start() - 400) + (prima[-1] if prima else 0)
    dopo = re.search(r"[.!?;](?=\s|$)|\n", risposta[m.end():m.end() + 200])
    frase = _UNA_PAROLA.sub(lambda x: _A_PAROLE[x[0].lower()], risposta[inizio:m.end() + (dopo.start() if dopo else 200)])   # «24 euro in tutto: due interi da 12 €» (29/12/2026)
    voluto, altri = conti_giusti.numero(detto), []
    for n in {int(x[1]) for x in _QUANTI.finditer(frase)} - {0, 1}:   # «per 2 persone spendete 24 euro», e a testa ne ha letti 12
        if voluto > 0 and (uno := round(float(voluto) / n, 2)) and abs(uno * n - float(voluto)) < 0.006 and any(re.search(rf"(?<![\d.,])(?:€ ?)?{re.escape(s)}(?![\d]|[.,]\d) ?(?:€|euro\b|eur\b)|€ ?{re.escape(s)}(?![\d]|[.,]\d)", t, _I)
                                                                                                                             for s in {f"{uno:.2f}", f"{uno:.2f}".replace(".", ","), *((str(int(uno)),) if uno == int(uno) else ())} for t in fonti):
            return True
    for x in conti_giusti._NUMERO.findall(frase)[:20]:
        v = conti_giusti.numero(x)
        if v != voluto and v > 0 and (v == int(v) and v <= 100 or _c_era(x, fonti)):
            altri.append(v)
    if not 2 <= len(altri) <= 8:
        return False
    cento = [conti_giusti.numero(x) / 100 for x in dict.fromkeys(_PERCENTO.findall(frase))][:3]   # «tre mensilità da 650 euro più la mora del 5 per cento: 2.047,50» (1/1/2027: passava per inventato)
    uguale = lambda v: abs(v - voluto) < 0.006 or any(abs(v * q - voluto) < 0.0061 for p in cento for q in (1 + p, 1 - p, p))  # noqa: E731
    due = [(a * b, {i, j}) for i, a in enumerate(altri) for j, b in enumerate(altri) if i < j]
    tre = [(p * c, usati | {k}) for p, usati in due for k, c in enumerate(altri) if k not in usati]
    if any(uguale(abs(a - b)) for i, a in enumerate(altri) for b in altri[i + 1:]):   # incasso, quota del negozio, quota sua: nella stessa riga di tabella, e la differenza torna (27/12/2026)
        return True
    if any(uguale(v) for v, _u in (*due, *tre)) or cento and any(uguale(v) for v in altri):
        return True
    if any(uguale(p + c) or uguale(p - c) for p, usati in due for k, c in enumerate(altri) if k not in usati) or any(uguale(p + q) for p, u in (*due, *tre) for q, w in (*due, *tre) if not u & w):
        return True
    return any(uguale(sum(v for i, v in enumerate(altri) if quali >> i & 1)) for quali in range(3, 1 << len(altri)) if quali & (quali - 1))


# «Quanto viene al mese», «a testa», «metà per uno»: la cifra giusta e' una di quelle lette divisa (o moltiplicata) per quanti sono, e non sta scritta da nessuna parte (1/1/2027: «42,10 al mese», da una bolletta di due mesi, passava per inventata).
_A_PARTI = re.compile(r"\b(?:al|ogni|per|a|in un) (?:mes[ei]|giorn[oi]|settiman\w|ann[oi]|trimestr\w|bimestr\w|test[ae]|persona|uno|ciascun\w|ognun\w)\b|\ball[ao]? ?['’]?(?:settimana|anno|ora)\b|\b(?:mensil\w*|settimanal\w*|giornalier\w*|annual\w*|annu[oaie]|ciascun\w|ognun\w|met[aà]|divid\w*|divis\w*|ripart\w*|"
                      r"spartit\w*|spett\w*|quota|quote|rat[ae]|doppi\w|raddoppi\w*|per (?:month|week|day|year|person|head)|each|monthly|weekly|yearly|split|half|twice|double)\b", _I)
_PERIODI = ((re.compile(r"\bbim(?:estr\w*|ensil\w*)\b", _I), 2), (re.compile(r"\b(?:trimestr\w*|quarter\w*)\b", _I), 3), (re.compile(r"\bquadrimestr\w*\b", _I), 4), (re.compile(r"\bsemestr\w*\b", _I), 6), (re.compile(r"\b(?:settiman\w*|weekly|week)\b", _I), 7),
            (re.compile(r"\b(?:ann[oi]|annu\w+|year\w*|mes[ei]|mensil\w*|month\w*)\b", _I), 12), (re.compile(r"\b(?:met[aà]|doppi\w|raddoppi\w*|half|twice|double|coppia)\b", _I), 2))


@functools.lru_cache(maxsize=4)
def _quanti_e_letti(chiesto: str, risposta: str, fonti: tuple) -> tuple[frozenset, frozenset]:
    """Una volta per risposta: con quaranta cifre «al mese» e quattro documenti grandi si rileggeva tutto quaranta volte, quattro secondi (1/1/2027)."""
    dove = " \n ".join([chiesto, risposta, *fonti])
    quanti = {int(x[1]) for x in _QUANTI.finditer(_UNA_PAROLA.sub(lambda x: _A_PAROLE[x[0].lower()], dove))} | {n for r, n in _PERIODI if r.search(dove)}
    return frozenset(quanti - {0, 1}), frozenset(v for t in fonti for x in list(_SOLDI.finditer(t))[:400] if (v := float(conti_giusti.numero(x[1] or x[2] or x[3]))) > 0)


def _la_sua_parte(chiesto: str, risposta: str, detto: str, fonti: list) -> bool:
    """La cifra detta e' una di quelle lette, divisa o moltiplicata per un numero che sta scritto nella richiesta, nella risposta o in quello che ha letto."""
    if not _A_PARTI.search(chiesto[:4000]):
        return False
    quanti, letti = _quanti_e_letti(chiesto[:4000], risposta[:8000], tuple(str(t)[:20_000] for t in fonti[:12]))
    voluto = float(conti_giusti.numero(detto))
    return any(abs(v / n - voluto) < 0.0051 or abs(v * n - voluto) < 0.0051 for n in quanti for v in letti)


def _inventato(stato: dict, chiesto: str, risposta: str, m: re.Match) -> str:
    """Quella cifra non l'ha letta, non l'ha detta l'utente, e non e' il risultato di un conto. Prima si guardava solo la prima, e in «0,42 € al km fa 191,52 €» la prima l'aveva detta lui (25/12/2026)."""
    detto = m[1] or m[2] or m[3]
    if not detto or re.search(r"(?i)\b(?:circa|quasi|about|around|approx\w*|ungef[aä]hr|environ|aproximad\w+)\W{1,4}$", risposta[max(0, m.start() - 16):m.start()]):
        return ""
    if any(conti_giusti.numero(c["risultato"]) == conti_giusti.numero(detto) for c in conti_giusti._UGUALE.finditer(risposta)):   # il conto e' scritto li', e torna
        return ""
    try:
        fonti = [chiesto, *(stato.get("letti_pc") or []), *(str(t) for _chi, t in stato.get("detti_prima") or [])]
        if _c_era(detto, fonti) or _torna_a_parole(risposta, m, detto, fonti) or _la_sua_parte(chiesto, risposta, detto, fonti):
            return ""
    except ValueError:
        return ""
    from . import soldi_letti   # solo qui: si appoggia a questo
    veri = soldi_letti.quali(stato)
    return (f"«{detto}» non c'e' in quello che hai letto e non l'hai calcolato con uno strumento: a mente i conti vengono sbagliati." + (f" {veri}" if veri else "")
            + " Se e' un totale rifallo con calcola, scrivendo uno per uno i numeri veri; se e' il prezzo di una cosa sola rileggilo. Poi rispondi con quelli giusti, dappertutto.")


def corretta(stato: dict, risposta: str) -> str:
    """La somma sbagliata, detta e ridetta: se i numeri sommati li ha letti davvero, a essere sbagliato e' il totale, e lo si cambia dappertutto."""
    for _ in range(4):
        s = next((s for s in conti_giusti.sbagliati(risposta) if not s.poco and not s.voci and "+" in s.conto), None)
        if not s or re.search(r"[×x*·÷/:]", s.conto):
            break
        letti = stato.get("letti_pc") or []
        if not all(_c_era(n, letti) for n in conti_giusti._NUMERO.findall(s.conto)) or _c_era(s.detto, letti):
            break
        risposta = re.sub(rf"(?<![\w.,]){re.escape(s.detto)}(?!\d|[.,]\d)", s.giusto, risposta)
    return risposta
