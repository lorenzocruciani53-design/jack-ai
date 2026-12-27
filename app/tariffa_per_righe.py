"""«Mi danno 0,42 euro a chilometro, ma solo per i viaggi di lavoro, la roba mia ovviamente no» (26/12/2026).

Una tariffa sola, detta dall'utente, per la somma di certe righe di un documento. Provando Jack con un'AI vera la somma era sbagliata quattro volte su quattro: 522, 367 e 499 chilometri invece di 404. Qui la fa il codice,
e all'AI si chiede soltanto, riga per riga, se quella riga conta:
- tariffa():  quanto, e per che cosa, dalle parole dell'utente. Una sola, e nessun'altra cifra che c'entri coi soldi;
- righe():    le righe del documento con quella quantita'. Ogni numero deve essere stato capito: «circa», «a tratta», «idem», due numeri che non si sa come stanno insieme, e quella riga non si da' per buona;
- nota():     la domanda chiusa, due volte con le righe girate (se le due risposte non sono uguali, e le parole della riga non bastano, quella riga non e' chiara), e il conto sotto al documento letto: le righe contate, quelle no, e quelle che non sono chiare;
- a_mente():  la risposta non dice quella cifra; dillo(): la mette in fondo, con le righe che non si sono contate.
Sta zitto su scaglioni, sconti, IVA, due tariffe, acconti e pedaggi, da un giorno a un altro, prezzi all'ora (le ore le conta ore_contate.py). Sta sul server: vale per ogni computer."""
from __future__ import annotations

import asyncio
import re
from decimal import ROUND_HALF_UP, Decimal

from . import per_codice, pezzi_per_prezzo as conti, somme   # numeri, date e tabelle si leggono come li'
from .quale_riga import liscio

MASSIMO = 40   # righe da far scegliere
_N = r"(\d{1,6}(?:[.,]\d{1,3}){0,2})"
_KM = r"(?:km|chilometr[oi]|kilomet\w{2,4})"
_TARIFFE = (re.compile(rf"(?<![\d.,]){_N}\s?(€|euro|eur|centesimi|cent)\s?(?:/\s?|(?:a|al|allo|per ogni|per|ogni|each|every|pro|par|por)\s|all['’])(?:singol[oa]\s)?([^\W\d_]{{2,20}})"),
            re.compile(rf"(€)\s?{_N}\s?(?:/\s?|(?:a|al|allo|per ogni|per|ogni|each|every|pro|par|por)\s|all['’])(?:singol[oa]\s)?([^\W\d_]{{2,20}})"),
            re.compile(rf"(?<![\d.,])(\d{{1,3}}[.,]\d{{2}})()\s?(?:/\s?|(?:a|al|per ogni|per|ogni)\s)({_KM})\b"))
_NON_UNITA = re.compile(r"(?:or[ae]|hours?|h|stunde|heure|hora|giorn[oi]|day|notte|nott[ei]|mes[ei]|month|ann[oi]|settiman[ae]|week|person[ae]|testa|kg|chil[oi]|litr[oi]|uno|una|cadauno|ciascuno|pezz[oi]|volta|the|il|la|lo|un|ogni|me|te|lui|lei)\Z")
_VUOLE = re.compile(r"\bquant[oi]\b|\bcalcol\w{1,6}|\bi?l?\s?cont[oi]\b|\brimbors\w{1,6}|\bimporto\b|\btotale\b|\bhow much\b|\bwie ?viel\b|\bcombien\b|\bcuanto\b")
_ALTRO_CONTO = re.compile(r"\b(?:andata|ritorno|raddoppi\w*|moltiplic\w*|(?:due|2) volte|per due|arroton\w*|divid\w*|divis[oaie]|settiman\w*|(?:mese|anno) (?:scorso|passato)|(?:scorso|ultim[oa]) (?:mese|anno)|trimestr\w*|semestr\w*|ieri|ultim[ieoa]|gia (?:chiest|incassat|avut|fatturat)\w*|(?:tranne|esclus[oaie]|eccetto|salvo|senza|a parte) (?:\w{1,8} ){0,3}(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|(?:da|dal|from) (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|piu|meno|anticip\w*|gia (?:dat|pagat|avut|pres)\w*|pedagg\w*|parchegg\w*|doppi[oa]|meta|franchigi\w*|prim[ie]|succes+iv\w*|plus|minus|(?:dal|entro il|prima del|dopo il|tra il|fra il|fino al|from)\s\d)\b|\b(?:dall|dell)['’]\s?\d")
# In una riga: la quantita' scritta non e' quella da contare, o non si sa.
_INCERTA = re.compile(r"\?|(?:\+|\bpiu|\be anche|\bpoi)\s?(?:il\s)?ritorno\b|\b(?:altrettant\w*|sol[oa] andata|disdett\w*|rimborsat\w*|pagat\w*|res[eio]|rott[eaio]|restituit\w*|omaggi\w*|regalat\w*|gratis|due|tre|quattro|cinque|sei|dieci|venti)\b|[x×]\s?\d|\b(?:a tratta|per tratta|a viaggio|l['’]un[oa]|ciascun\w*|cadaun\w*|volte|idem|uguale|come sopra|stess[oaie]|circa|forse|pressappoco|annullat\w*|saltat\w*|rimandat\w*|rinviat\w*|non|dovev\w*|"
                      r"invece|anziche|di cui|meta|ogni|con un litro|da pagare|gia|contachilometri|each way|cancel\w*|about|not|maybe)\b")
# Una riga senza quantita' che pero' cambia il conto.
_VALE_PER_ALTRE = re.compile(r"\d|\b(?:non|tranne|eccetto|esclus\w*|togli\w*|tolt\w*|aggiun\w*|meno|piu|compres\w*|doppi\w*|idem|uguale|tutt[ieoa]|ogni|circa|gia|not|except|all|every)\b")
_DAVANTI = re.compile(r"\A\W{0,4}(?:(?:lun(?:edi)?|mar(?:tedi)?|mer(?:coledi)?|gio(?:vedi)?|ven(?:erdi)?|sab(?:ato)?|dom(?:enica)?|mon(?:day)?|tues?(?:day)?|wed(?:nesday)?|thu(?:rs)?(?:day)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)\.?\s{1,2}\d{1,2}\b|\d{1,2}\s?[-–:)](?=\s))")   # «lun 7 Latina», «3) Latina»
_MESI = {m: n for n, mm in enumerate(("gen gennaio january", "feb febbraio february", "mar marzo march", "apr aprile april", "mag maggio may", "giu giugno june", "lug luglio july", "ago agosto august", "set sett settembre september",
                                      "ott ottobre october", "nov novembre november", "dic dicembre december"), 1) for m in mm.split()}
_MESE_DETTO = re.compile(r"\b(" + "|".join(m for m in _MESI if len(m) > 4 or m in ("april", "june", "july", "march")) + r")\b")


def tariffa(chiesto) -> tuple[Decimal, str] | None:
    """(0.42, "km") da «0,42 euro a chilometro». None = non ce n'e', ce n'e' piu' d'una, o c'e' un'altra cifra che cambia il conto."""
    t = re.sub(r"[\w .'’()-]{1,80}\.(?:txt|xlsx?|csv|docx?|pdf|odt|ods)\b", " ", liscio(chiesto[:4000])) if isinstance(chiesto, str) else ""
    if not _VUOLE.search(t) or conti._NON_PER_ME.search(t) or _ALTRO_CONTO.search(t):
        return None
    trovate = {}
    for n, cerca in enumerate(_TARIFFE):
        for m in cerca.finditer(t):
            quanto, soldi = (m[2], m[1]) if n == 1 else (m[1], m[2])
            if not _NON_UNITA.match(m[3]):
                trovate.setdefault(m.start(2 if n == 1 else 1), (quanto, soldi, m[3], m.span()))
    if len(trovate) != 1:
        return None
    quanto, soldi, unita, (da, a) = next(iter(trovate.values()))
    che, v = conti._numero(quanto, False)
    resto = conti._DATE.sub(" ", t[:da] + " ; " + t[a:])
    if che == "?" or not v or any(k == "s" for k, *_ in conti._taglia(resto)) or re.search(rf"\d\s?{_cerca(unita)}\b", resto):
        return None
    return (v / 100 if soldi.startswith("cent") else v), "km" if re.fullmatch(_KM, unita) else unita


def _cerca(unita: str) -> str:
    """Come puo' essere scritta nelle righe: «cassetta» e «cassette»."""
    return _KM if re.fullmatch(_KM, unita) else rf"{re.escape(unita[:-1] if len(unita) > 3 else unita)}\w{{0,3}}"


def _con_l_unita(t: str, unita: str) -> list[tuple[Decimal, tuple[int, int]]] | None:
    """Le quantita' di una riga: «48 km», «Km: 48», «37 km all'andata e 37 al ritorno». None = c'e' un numero che non si capisce."""
    u, fuori = _cerca(unita), []
    for m in re.finditer(rf"(?<![\d.,/]){_N}\s?({u})\b|\b({u})\s?[:=]?\s?{_N}(?![\d.,/]*\d)", t):
        che, v = conti._numero(m[1] or m[4], False)
        if che == "?" or unita != "km" and not conti._stessa(m[2] or m[3], unita):
            return None
        fuori.append((v, m.span()))
    if len(fuori) == 1 and "andata" in t and (m := re.search(rf"\s(?:e|\+|piu)\s{_N}\s(?:(?:al|per il|di|il|nel)\s)?ritorno\b", t[fuori[0][1][1]:])):
        che, v = conti._numero(m[1], False)
        if che == "?":
            return None
        fuori.append((v, (fuori[0][1][1] + m.start(), fuori[0][1][1] + m.end())))
    return fuori


def _il_mese(data: str) -> int:
    if m := re.search(r"[^\W\d_]{3,}", data):
        return _MESI.get(m[0], 0)
    m = re.match(r"\d{1,2}[/.-](\d{1,2})", data)
    return int(m[1]) if m and 1 <= int(m[1]) <= 12 else 0


def _una(riga: str, unita: str) -> dict | None:
    """{"nome", "quando", "mese", "quanti": [48], "incerta"}, "quanti" vuoto se non c'e' quella quantita'. None = c'e', ma non si legge."""
    t = liscio(riga)
    nudo = riga if len(t) == len(riga) else t
    data = conti._DATE.search(t)
    senza = conti._DATE.sub(lambda m: m[0] if re.match(rf"\s?{_cerca(unita)}\b", t[m.end():m.end() + 40]) and re.fullmatch(r"\d{4}", m[0]) else " " * len(m[0]), t)
    senza = _DAVANTI.sub(lambda m: " " * len(m[0]), senza)
    if (trovate := _con_l_unita(senza, unita)) is None:
        return None
    resto = list(senza)
    for _v, (da, a) in trovate:
        resto[da:a] = " " * (a - da)
    resto = "".join(resto)
    nome = " ".join("".join(c if resto[i] != " " or c == " " else " " for i, c in enumerate(nudo)).split()).strip(" ,;:-–|.()")
    if in_due := len(trovate) == 2 and "andata" in t and "ritorno" in t:
        nome = re.sub(r"(?i),?\s?\b(?:all['’])?andata\b", "", nome).strip(" ,;")
    return {"nome": re.sub(r"[\s:;,]+(?=[,;.](?:\s|$))", "", nome)[:120], "quando": data[0] if data else "", "mese": _il_mese(data[0]) if data else 0, "quanti": [v for v, _s in trovate], "resto": resto,
            "incerta": bool(re.search(r"\d", resto) or _INCERTA.search(resto) or len(trovate) > 1 and not in_due)}


def righe(testo: str, unita: str, quanto: Decimal, excel: bool = False) -> list[dict] | None:
    """Le righe con quella quantita'. None = non ce ne sono almeno due, o il documento non si capisce tutto."""
    vive = [r.strip() for r in str(testo).splitlines()[:400] if re.search(r"\w", r) and not r.startswith("[Foglio: ")]
    fuori, scritto = _da_tabella(vive, unita, excel) or ([], None)
    if not fuori:
        for r in vive:
            if (x := _una(r, unita)) is None:
                return None
            if somme._DI_TOTALE.match(liscio(r)) and len(x["quanti"]) == 1:
                scritto = x["quanti"][0]
            elif x["quanti"]:
                fuori.append(x)
            elif re.search(rf"\b(?:un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici|venti|mezz[oa]) {_cerca(unita)}\b|\b(?:ventina|decina|trentina|quarantina|cinquantina)\b", liscio(r)):
                return None
            elif _VALE_PER_ALTRE.search(x["resto"]) and [v for k, v, *_ in conti._taglia(x["resto"]) if k in "qs"] != [quanto]:   # la tariffa, scritta anche li', va bene
                return None
    if len(fuori) > MASSIMO or sum(not x["incerta"] for x in fuori) < 2 or scritto is not None and scritto != sum(sum(x["quanti"]) for x in fuori):
        return None
    return fuori


def _da_tabella(vive: list[str], unita: str, excel: bool) -> tuple[list[dict], Decimal | None] | None:
    """«Data | Dove | Km»: una colonna sola con quella quantita', e nessun'altra coi soldi."""
    celle = [per_codice._celle(r) if re.search(r"[|\t;]", r) else [] for r in vive]
    testa = next((n for n, cc in enumerate(celle[:8]) if len(cc) > 1 and any(re.search(rf"\b{_cerca(unita)}\b", liscio(c)) for c in cc) and not any(re.search(r"\d", c) for c in cc)), None)
    if testa is None:
        return None
    col = [n for n, c in enumerate(celle[testa]) if re.search(rf"\b{_cerca(unita)}\b", liscio(c))]
    if len(col) != 1 or any(re.search(r"[€$£]|\b(?:euro|import\w|pedagg\w*|parchegg\w*|spes[ae]|cost[oi]|iva)\b", liscio(c)) and any(len(cc) > n and cc[n] not in conti._VUOTA for cc in celle[testa + 1:]) for n, c in enumerate(celle[testa])):
        return None
    fuori, scritto = [], None
    if any(re.search(r"\b(?:andata|ritorno|a/r|pagat\w*|rimborsat\w*|stato)\b", liscio(c)) for c in celle[testa]):
        return None
    for cc in celle[testa + 1:]:
        cc = [*cc, *[""] * (len(celle[testa]) - len(cc))] if 1 < len(cc) else cc
        if len(cc) != len(celle[testa]) or cc[col[0]] in conti._VUOTA:
            continue
        altre = [c for n, c in enumerate(cc) if n != col[0] and c not in conti._VUOTA]
        v = conti._valore(cc[col[0]])
        if v is None or v < 0:
            return None
        if altre and somme._DI_TOTALE.match(liscio(altre[0])):
            scritto = v
            continue
        data = conti._DATE.search(" ".join(map(liscio, altre)))
        scritte = ", ".join(c for c in altre if not conti._DATE.fullmatch(liscio(c)))
        fuori.append({"nome": scritte[:120], "quando": data[0] if data else "", "mese": _il_mese(data[0]) if data else 0, "quanti": [v], "incerta": bool(_INCERTA.search(liscio(scritte)))})
    return fuori, scritto


# ------------------------------------------------------------------ quali contano: una domanda chiusa

_COMPITO = ("Qualcuno vuole un conto, e nel conto vanno solo certe righe di un elenco. Il tuo compito e' uno solo: dire, riga per riga, se va nel conto, da quello che ha chiesto. "
            "Ricopia ogni riga col suo numero, e in fondo alla riga metti -> SI, -> NO, oppure -> ? se non si capisce. Niente altro: ne' spiegazioni, ne' conti.")   # solo coi numeri ne sbagliava una: ricopiando le guarda tutte
_RISPOSTA = re.compile(r"\W{0,3}(\d{1,3})\W{0,4}(?:[^\n]{0,260}?(?:->|=>|→|[:=–—-])\s{0,3})?\W{0,2}(si|no|yes|\?)\W{0,3}")


def _domanda(chiesto: str, rr: list[dict]) -> list[dict]:
    return [{"role": "system", "content": _COMPITO}, {"role": "user", "content": f"HA CHIESTO: {' '.join(chiesto.split())[:700]}\n\nELENCO:\n" + "\n".join(f"{n}. {x['nome'] or '(non c’è scritto altro)'}" for n, x in enumerate(rr, 1))}]


def _capita(detto, quante: int) -> list[str] | None:
    """["si", "no", …], una per riga. None = ne manca una, o ha risposto un'altra cosa."""
    fuori: dict[int, str] = {}
    for r in liscio(str(detto or "")[:12_000]).splitlines():
        if not re.search(r"\w|\?", r):
            continue
        if not (m := _RISPOSTA.fullmatch(r)) or int(m[1]) in fuori:
            return None
        fuori[int(m[1])] = {"no": "no", "?": "?"}.get(m[2], "si")
    return [fuori[n] for n in range(1, quante + 1)] if sorted(fuori) == list(range(1, quante + 1)) else None


# «Di lavoro» lo dicono anche le parole della riga. Non decidono da sole: l'AI vera scartava «Fondi dal cliente nuovo» con le righe in un ordine, e la teneva nell'altro (26/12/2026).
_LAVORO = re.compile(r"\b(?:lavor\w*|aziend\w*|ditt[ae]|work|business|job)\b")
_NON_LAVORO = re.compile(r"\b(?:non|tranne|senza|eccetto|esclus\w{1,3}|not|except)\s(?:\w{1,12}\s){0,3}(?:lavor|aziend|ditt|work|business|job)")
_DI_LAVORO = re.compile(r"\b(?:client\w*|customers?|riunion\w*|meetings?|sede|consegn\w*|deliver\w*|fier[ae]|trade fair|capo|boss|sopralluog\w*|cantier\w*|fornitor\w*|suppliers?|colleg[ah]\w*|colleagues?|convegn\w*|congress\w*|"
                        r"trasfert\w*|lavor\w*|work|collaud\w*|manutenzion\w*|installazion\w*)\b")
_DI_CASA = re.compile(r"\b(?:madre|mamma|padre|papa|genitori|nonn[oaie]|figli[oae]?|moglie|marito|sorell[ae]|fratell[oi]|suocer[aoi]|zi[oa]|cugin\w*|amic\w*|fidanzat\w*|famiglia|bambin\w*|asilo|scuola|compleann\w*|matrimoni\w*|spesa|"
                      r"supermercat\w*|centro commerciale|palestra|piscina|farmacia|dentista|medico|dottore|parrucchier\w*|veterinari\w*|gita|vacanz\w*|cinema|cena|pizzeria|stadio|partita|messa|cimitero|personal[ei]|privat\w*|"
                      r"mi[oae]|miei|mother|father|parents|gym|groceries|shopping|doctor|dentist|holidays?|friends?|birthday)\b")


def _dalle_parole(nome: str) -> str:
    """«si» per «riunione in sede», «no» per «da mia madre», "" per «Latina» e per «cena col cliente»."""
    n = liscio(nome)
    si, no = bool(_DI_LAVORO.search(n)), bool(_DI_CASA.search(n))
    return "" if si == no else "si" if si else "no"


async def _quali(chiesto: str, rr: list[dict], chiedi) -> list[str]:
    """«si», «no» o «?» per ogni riga. Due risposte uguali, con le righe girate, e le parole della riga non devono dire il contrario; se l'AI dice una volta si' e una no decidono quelle, o resta «?»."""
    giri = [list(range(len(rr))), list(range(len(rr)))[::-1], [*range(len(rr) // 2, len(rr)), *range(len(rr) // 2)]]

    async def una(giro: list[int]) -> dict[int, str]:
        try:
            detto = _capita(await chiedi(_domanda(chiesto, [rr[i] for i in giro]), 100 + 40 * len(rr)), len(rr))
        except Exception as exc:  # noqa: BLE001 - senza risposta quelle righe restano non chiare, e si dice
            print(f"[tariffa per righe] la domanda sulle righe: {type(exc).__name__}")
            detto = None
        return dict(zip(giro, detto)) if detto else {}
    voti = [v for v in await asyncio.gather(una(giri[0]), una(giri[1])) if v]
    if len(voti) == 1 and (terza := await una(giri[2])):   # una delle due non si e' capita: si richiede
        voti.append(terza)
    if len(voti) < 2:
        return ["?"] * len(rr)
    t, fuori = liscio(chiesto), []
    lavoro = bool(_LAVORO.search(t)) and not _NON_LAVORO.search(t)
    for i, x in enumerate(rr):
        a, b, parole = voti[0][i], voti[1][i], _dalle_parole(x["nome"]) if lavoro else ""
        fuori.append(a if a == b and parole in ("", a) else parole if a != b and parole in (a, b) else "?")
    return fuori


# ------------------------------------------------------------------ il conto

def _scritta(x: dict, unita: str) -> str:
    """«1 dic, Latina, consegna campioni, 48 km»."""
    return ", ".join(filter(None, (x["quando"], x["nome"], f"{_bello(sum(x['quanti']))} {unita}")))


def _bello(d: Decimal) -> str:
    return f"{d.normalize():f}".replace(".", ",")


def _soldi(d: Decimal) -> Decimal:
    return d.quantize(Decimal("0.01"), ROUND_HALF_UP)


async def nota(stato: dict, chiesto, chiedi) -> str:
    """Il conto gia' fatto, sotto al documento appena letto. "" = non e' un lavoro cosi', o non si capisce."""
    chiesto = str(chiesto or "")[:4000]
    if stato.get("tariffa_per_righe") or conti._la_colonna(chiesto) or not (t := tariffa(chiesto)):
        return ""
    quanto, unita = t
    trovati = [(d, rr) for d, testo in list((stato.get("documenti_letti") or {}).items())[-20:] if d not in (stato.get("letti_a_meta") or ()) and isinstance(testo, str) and len(testo) < per_codice._TAGLIATO
               and (rr := righe(testo, unita, quanto, d.lower().endswith(per_codice._FOGLI)))]
    if len(trovati) != 1:
        return ""
    dove, rr = trovati[0]
    detti = {_MESI[m] for m in _MESE_DETTO.findall(liscio(chiesto))}
    mesi = {x["mese"] for x in rr}
    altri = {_MESI[m] for m in _MESE_DETTO.findall(liscio(str((stato.get("documenti_letti") or {}).get(dove) or "")))} - detti
    anni = {a for x in rr for a in re.findall(r"\b20\d\d\b", x["quando"])}
    if detti and (mesi == {0} and altri or 0 not in mesi and not mesi & detti or len(anni) > 1):
        return ""
    if detti and len(mesi) > 1:   # «di dicembre», e nel documento c'e' tutto l'anno
        if 0 in mesi:
            return ""
        rr = [x for x in rr if x["mese"] in detti]
        if len(rr) < 2:
            return ""
    if await conti.un_altro_modo(stato, chiesto, [unita, *(stato.get("documenti_letti") or {})], "quantità per tariffa, solo per le righe che dice lui", chiedi):
        return ""
    come = await _quali(chiesto, rr, chiedi)
    si, no, boh = [x for x, c in zip(rr, come) if c == "si" and not x["incerta"]], [x for x, c in zip(rr, come) if c == "no"], [x for x, c in zip(rr, come) if c == "?" or c == "si" and x["incerta"]]
    if not si or len(boh) * 2 > len(rr):   # non si e' capito quasi niente
        return ""
    quanti = [sum(x["quanti"]) for x in si]
    fa = _soldi(sum(quanti) * quanto)
    conto = f"{' + '.join(map(_bello, quanti))} = {_bello(sum(quanti))} {unita}, per {conti._euro(quanto)} fa {conti._euro(fa)}"
    stato["tariffa_per_righe"] = {"documento": dove, "fa": fa, "conto": conto, "no": [_scritta(x, unita) for x in no], "non_chiare": [_scritta(x, unita) for x in boh],
                                  "vanno_bene": {fa, *(_soldi(fa + sum(x["quanti"]) * quanto) for x in boh), _soldi(fa + sum(sum(x["quanti"]) for x in boh) * quanto)}}
    return (f"\n\nCONTO GIA' FATTO da Jack su «{conti._corto(dove)}», riga per riga: e' esatto, usa questo e non rifarlo a mente.\nContano: " + "; ".join(_scritta(x, unita) for x in si) + f".\nQuindi {conto} euro."
            + (f"\nNon contano, da quello che ha chiesto: {'; '.join(_scritta(x, unita) for x in no)}." if no else "")
            + (f"\nNON E' CHIARO se contano: {'; '.join(_scritta(x, unita) for x in boh)}. Non sono nel conto: dillo all'utente." if boh else ""))


def _la_dice(z: dict, risposta: str) -> bool:
    cifre = {v for r in risposta[:12_000].splitlines() for k, v, *_ in conti._taglia(liscio(r)) if k in "qs"}
    return bool(cifre & z["vanno_bene"])


def a_mente(stato: dict, risposta) -> str:
    """Sta per rispondere, e quella cifra non c'e'. "" = c'e'."""
    z = stato.get("tariffa_per_righe")
    return "" if not z or not isinstance(risposta, str) or _la_dice(z, risposta) else f"La cifra giusta nella risposta non c'e'. Il conto, riga per riga: {z['conto']} euro. Rispondi con questa, e non cambiare il documento."


def _nominata(riga: str, risposta: str) -> bool:
    """Di quella riga la risposta parla gia': c'e' una delle sue parole lunghe."""
    t = liscio(risposta[:12_000])
    return any(re.search(rf"\b{re.escape(p[:max(4, len(p) - 1)])}", t) for p in re.findall(r"[^\W\d_]{4,}", liscio(riga)))


def dillo(stato: dict, risposta: str) -> str:
    """In fondo: la cifra giusta, se non l'ha detta, e le righe che non si sa se contano."""
    z = stato.get("tariffa_per_righe")
    if not z or not isinstance(risposta, str) or not risposta.strip():
        return risposta
    fuori = [] if _la_dice(z, risposta) else [f"Ho rifatto il conto riga per riga: {z['conto']} euro. Vale questa cifra."]
    if z["no"] and not any(_nominata(x, risposta) for x in z["no"]):   # quali contano l'ha scelto un'AI: chi legge deve poterlo vedere
        fuori.append(f"Non ho contato: {'; '.join(z['no'][:15])}" + (f"; e altre {len(z['no']) - 15}." if len(z["no"]) > 15 else "."))
    if z["non_chiare"] and not all(_nominata(x, risposta) for x in z["non_chiare"]):
        fuori.append(f"Attenzione: non so se nel conto va anche «{'; '.join(z['non_chiare'])[:400]}».")
    return "\n\n".join([risposta.rstrip(), *fuori]) if fuori else risposta
