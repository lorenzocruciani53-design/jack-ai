"""«Per ognuno scrivi chi è, che corso è e quando scade», dentro a una lettera: l'elenco giusto lo sa il codice (26/12/2026).

Con un'AI vera, sette attestati letti bene, e nella lettera cinque corsi invece di tre. Detto che mancava quello del 12 febbraio 2027, ha messo quella data accanto a «Marco Brini, antincendio», che non
esiste; e la seconda volta la lettera passava com'era, senza dirlo a nessuno. Le date non bastano: vanno guardate la persona e la cosa scritte accanto.
- guarda():  l'elenco che c'e' nella lettera (una riga ognuno, con una data) e quello giusto, scritto allo stesso modo. Le caselle vengono dal foglio appena fatto coi documenti, se c'e', se no dai documenti
             (una_riga_ognuno.guarda, che impara dalle righe giuste). None = non e' un elenco, o non si capisce;
- sistema(): gia' fermata una volta, e' ancora sbagliata: l'elenco lo mette a posto l'app. Se non puo' la lettera nasce, e in fondo alla risposta si dice chi manca (una_riga_ognuno.verita).
Solo codice, sul server."""
from __future__ import annotations

import collections
import datetime
import re

from . import numeri_in_ordine, tabelle_scritte, una_riga_ognuno
from .quale_riga import liscio

_I = re.IGNORECASE
_PUNTO = re.compile(r"[ \t]{0,8}(?:(?P<n>\d{1,2})(?P<e>[.)])|(?P<p>[-•*–—·▪◦]))[ \t]{1,4}(?=\S)")
_STACCO = re.compile(r"[ \t]{1,3}[–—|-][ \t]{1,3}|[ ]{0,3}[:;|\t][ ]{0,3}|,[ \t]{1,3}|[ \t]{1,3}\(|\)[ \t]{0,3}")
_COSA = re.compile(r"(?:(?:il|la|un|una|the)\s|l['’])?(?:corso|attestato|certificato|polizza|contratto|tessera|revisione|abbonamento|patente|visita|fattura|bolletta|course|certificate|policy|contract|membership|license|sig\.?(?:ra)?|signor[ae]?)\s(?:(?:di|del|della|dello|per|of|for)\s)?(?=\S)", _I)
_FRA_VIRGOLETTE = re.compile(r"([«“\"'(\[])[^«»“”\"]{1,200}([»”\"')\]])")
_ETICHETTA = frozenset("nome cognome nominativo persona corso scadenza data tipo numero oggetto chi cosa quando name who what when course date expiry expires".split())
_TITOLI = frozenset("dott dottor dottore dottoressa ssa ing geom prof professor professore professoressa avv arch rag sig sigra signor signora signore mister miss mrs".split())
_A_OGNUNO = re.compile(r"\b(?:letter[ae]|e?-?mail|messaggi\w?|comunicazion[ei]|promemoria|avvis[oi]|sollecit[oi]|letters?|messages?)\s(?:[^\W\d_]{2,14}\s){0,2}(?:a|ad|per|to|for)\s(?:ognun[oa]|ciascun[oa]?|ogni|tutti|each|every|all)\b|"
                       r"\b(?:a|ad|per|to|for)\s(?:ognun[oa]|ciascun[oa]?|ogni|each|every)\b(?:\s(?!e\b)[^\W\d_]{2,14}){0,4}\s(?:letter[ae]|e?-?mail|messaggi\w?|comunicazion[ei]|promemoria|avvis[oi]|sollecit[oi]|letters?|messages?)\b", _I)
_STATO = re.compile(r"(?:(?:è|e['’]|is)\s)?(?:(?:già|gia['’]?|ormai|already)\s)?(?:scadut[oaie]|in scadenza|da (?:rinnovare|rifare)|expired|expiring|due soon)", _I)


# «… – scadenza 18/03/2027 (scade entro il 31/03/2027)», «… 06/11/2026 (già scaduto)»: la nota in fondo non e' un pezzo dell'elenco. Con lei la riga aveva due date, o un pezzo in piu', e l'elenco si
# fermava alla riga prima: l'app ne correggeva meta', e la lettera nasceva con dentro le righe sbagliate, o con una riga due volte (AI vera, 27/12/2026)
_NOTA_IN_FONDO = re.compile(r"[ \t]{0,3}\([^()\n]{1,90}\)[ \t]{0,2}(?P<fondo>[;,.]?)$")
# «1. Già scaduti:» … «2. In scadenza entro marzo:» …: due elenchini coi loro titoletti. Prima non si toccavano («quale vada dove non si decide qui»), e la lettera nasceva sbagliata con un avviso
# in fondo; con un'AI vera capita spesso, e dove va ogni riga si sa: quelle gia' scadute sotto il titoletto che lo dice, le altre sotto l'altro. Titoletti diversi da questi (una persona, un mese): non si tocca
_TITOLETTO = re.compile(r"(?:\d{1,2}[.)][ \t]{1,3}|[-•*–—·▪◦][ \t]{1,3})?[^\n:]{2,110}:")
_GIA_SCADUTI = re.compile(r"(?<!non )(?<!not )\b(?:scadut[oaie]|expired|overdue)\b", _I)
_IN_SCADENZA = re.compile(r"\b(?:in scadenza|scad(?:ono|e|enti|ente|ranno|rà)|entro|prossim[oaie]|da (?:rinnovare|rifare)|expir(?:ing|es?)|upcoming|due)\b", _I)


def _voce(riga: str, oggi: datetime.date) -> dict | None:
    """«1. Marco Bruni – corso primo soccorso – scade il 12/02/2027;» coi suoi pezzi e quello che li divide. None = non c'e' una data sola."""
    m = _PUNTO.match(riga[:40])
    davanti = m[0] if m else re.match(r"[ \t]{0,20}", riga)[0]
    corpo = riga[len(davanti):].rstrip().replace("**", "")
    if (nota := _NOTA_IN_FONDO.search(corpo[-120:])) and len(numeri_in_ordine._date(senza := corpo[:len(corpo) - len(nota[0])], oggi)) == 1:
        corpo = senza + nota["fondo"]
    if len(corpo) > 260 or len(lette := numeri_in_ordine._date(corpo, oggi)) != 1:
        return None
    fondo = corpo[-1] if corpo[-1] in ";,." else ""
    corpo, da = corpo[:len(corpo) - len(fondo)], lette[0][0]
    fine = next((x.end() for e in (numeri_in_ordine._UNA_DATA, numeri_in_ordine._ALL_INGLESE) for x in e.finditer(corpo) if x.start() == da), None)
    if fine is None:
        return None
    pezzi, stacchi, qui, data = [], [], 0, None
    for s in [*_STACCO.finditer(corpo), None]:
        if s and s.start() < fine and s.end() > da:   # «12 - 02 - 2027»
            continue
        pezzo = corpo[qui:s.start()] if s else corpo[qui:]
        if data is None and qui <= da < qui + len(pezzo):
            data = len(pezzi)
            tre = pezzo[:da - qui], corpo[da:fine], pezzo[fine - qui:]
        if not pezzo.strip() and stacchi and s:   # «(primo soccorso), scade…»: due stacchi di fila sono uno
            stacchi[-1] += pezzo + s[0]
        else:
            pezzi.append(pezzo)
            if s:
                stacchi.append(s[0])
        qui = s.end() if s else len(corpo)
    if data is None or len(pezzi) != len(stacchi) + 1 or len(pezzi) > 10:
        return None
    return {"punto": m, "davanti": davanti, "pezzi": pezzi, "stacchi": stacchi, "data": data, "tre": tre, "giorno": lette[0][1], "fondo": fondo, "riga": riga}


def _etichette(stato: dict, chiesto: str) -> tuple[set, set]:
    """Le parole davanti ai due punti nei documenti letti («Targa: GA118KL»), e quelle con cui l'utente ha detto che cosa vuole di ognuno («il furgone, la targa e la data»)."""
    sue = {liscio(m[1]) for t in list((stato.get("documenti_letti") or {}).values())[:40] for r in str(t or "")[:8000].split("\n")[:80] if (m := re.match(r"\W{0,4}([^\W\d_][^:\n]{1,30}):\s?\S", r[:120]))}
    return sue, set(re.findall(r"[^\W\d_]{3,}", liscio(chiesto[:6000])))


def _e_un_etichetta(pezzo: str, sue: set, dette: set) -> bool:
    """«Nome», «Corso», «Data di scadenza» sì, «Denis Galli» no: in un elenco di due corsi suoi sta davanti a tutti e due."""
    parole = re.findall(r"[^\W\d_]{3,}", pezzo)
    note = {p for e in sue for p in e.split()} | _ETICHETTA
    return bool(parole) and all(liscio(p) in note or liscio(p) in dette and sum(x[0].isupper() for x in parole) < 2 for p in parole)


def _elenco(testo: str, scadenze: set, oggi: datetime.date, etichette: tuple[set, set] = (frozenset(), frozenset())) -> dict | None:
    """Le righe di fila fatte allo stesso modo, con dentro quelle scadenze. None = non e' un elenco con una riga ognuno."""
    righe = testo.split("\n")
    voci = {i: v for i, r in enumerate(righe[:400]) if r.strip() and re.search(r"\d", r) and (v := _voce(r[:400], oggi))}
    forma = lambda i: (bool(voci[i]["punto"]), len(voci[i]["pezzi"]), voci[i]["data"]) if i in voci else None  # noqa: E731
    mie = [i for i, v in voci.items() if v["giorno"] in scadenze and len(v["pezzi"]) > 1]
    if not mie:
        return None
    quale = collections.Counter(map(forma, mie)).most_common(1)[0][0]
    mie = [i for i in mie if forma(i) == quale]
    da, a = mie[0], mie[-1]
    while forma(da - 1) == quale:
        da -= 1
    while forma(a + 1) == quale:
        a += 1
    in_mezzo, gruppi = [i for i in range(da, a + 1) if righe[i].strip() and forma(i) != quale], None
    if in_mezzo:   # altro in mezzo che non sia il titoletto del secondo elenchino, e non e' un elenco con una riga ognuno
        titoletto = lambda i: i is not None and forma(i) != quale and (i not in voci or voci[i]["giorno"] not in scadenze) and bool(_TITOLETTO.fullmatch(righe[i].strip()))  # noqa: E731
        titoli = [next((i for i in range(da - 1, max(-1, da - 4), -1) if righe[i].strip()), None), *in_mezzo]
        che = [("scaduti" if _GIA_SCADUTI.search(righe[i]) else "altri" if _IN_SCADENZA.search(righe[i]) else "") if titoletto(i) else "" for i in titoli]
        if len(titoli) != 2 or sorted(che) != ["altri", "scaduti"]:
            return None
        gruppi = list(zip(titoli, che))
    mie = [voci[i] for i in range(da, a + 1) if i in voci and forma(i) == quale]
    fisse = {i for i, s in enumerate(mie[0]["stacchi"]) if ":" in s and len({liscio(v["pezzi"][i]) for v in mie}) == 1 and i != quale[2] and _e_un_etichetta(mie[0]["pezzi"][i], *etichette)}   # «Corso: », «Scadenza: »
    celle = [i for i in range(quale[1]) if i != quale[2] and i not in fisse and not all(not (p := v["pezzi"][i].strip()) or _STATO.fullmatch(p) for v in mie)]
    if not celle:
        return None
    davanti = {i: p.pop() for i in celle if len(p := {liscio(m[1]) if (m := re.match(r"([^\W\d_]{2,20})\s(?=\S)", v["pezzi"][i])) else "" for v in mie}) == 1 and p <= etichette[0]}   # «targa GA118KL»: nel documento c'e' «Targa: GA118KL»
    for v in mie:
        v["prefissi"] = [v["pezzi"][i][:len(davanti[i]) + 1] if i in davanti else m[0] if (m := _COSA.match(v["pezzi"][i])) else "" for i in celle]
        v["celle"] = [v["pezzi"][i][len(p):].strip() for i, p in zip(celle, v["prefissi"])]
    larghe = any(not righe[i].strip() and forma(i - 1) == quale and forma(i + 1) == quale for i in range(da + 1, a)) if in_mezzo else any(not righe[i].strip() for i in range(da, a))
    return {"righe": righe, "da": da, "a": a, "voci": mie, "quali": celle, "larghe": larghe, "gruppi": gruppi}


def _come(cella: str, valore: str) -> bool:
    x, y = una_riga_ognuno._parole(cella), una_riga_ognuno._parole(valore)
    return bool(x) and (x == y or 2 <= len(x) <= 4 and sorted(x) == sorted(y))


def _dice_altro(v: dict, testo) -> bool:
    """«Marco Brini, antincendio», e in quel documento non c'e' ne' Brini ne' l'antincendio. «M. Bruni», «dott. Bruni» e «carrellisti» per «uso del carrello elevatore» vanno bene."""
    sue = set(re.findall(r"[^\W_]+", liscio(str(testo or "")[:20_000])))
    for p in (x for c in v["celle"] for x in re.findall(r"[^\W_]+", c[:300])):
        q = liscio(p)
        if len(q) > 2 and q not in sue and q not in una_riga_ognuno._LEGANO and q not in _TITOLI and not (p.islower() and len(q) > 5 and any(s.startswith(q[:5]) for s in sue)):
            return True
    return False


def _dal_foglio(sapute: dict, e: dict, dentro: list, testi: dict) -> dict | None:
    """L'elenco giusto con le righe del foglio appena fatto (una_riga_ognuno). sapute: {documento: (le sue caselle, quando scade)}; testi: {documento: che cosa c'e' scritto}."""
    if not dentro or any(d not in sapute for d, _g in dentro):
        return None
    di_chi = []
    for v in e["voci"]:
        punti = {d: sum(any(_come(c, x) for x in caselle) for c in v["celle"]) for d, (caselle, g) in sapute.items() if g == v["giorno"]}
        primi = [d for d, p in punti.items() if p == max(punti.values())]
        di_chi.append(primi[0] if len(primi) == 1 else None)
    colonne = []
    for j in range(len(e["quali"])):
        voti = collections.Counter(c for v, d in zip(e["voci"], di_chi) if d for c, x in enumerate(sapute[d][0]) if _come(v["celle"][j], x))
        if not voti:   # tre date giuste accanto a tre persone sbagliate: di che colonna e' lo dice il foglio intero, dove quel nome c'e' (AI vera, 27/12/2026: la lettera chiedeva i corsi di un altro)
            voti = collections.Counter(c for v in e["voci"] for c in {c for caselle, _g in sapute.values() for c, x in enumerate(caselle) if _come(v["celle"][j], x)})
        if not voti or len(voti) > 1 and voti.most_common(2)[0][1] == voti.most_common(2)[1][1] or (c := voti.most_common(1)[0][0]) in colonne:
            return None   # non si capisce che cosa c'e' in quel posto
        colonne.append(c)
    giuste = {d: ([sapute[d][0][c] for c in colonne], g) for d, g in dentro}
    storte = [(d, " – ".join(v["celle"])) for v, d in zip(e["voci"], di_chi) if d in giuste and _dice_altro(v, testi.get(d))]
    buone = {}
    for v, d in zip(e["voci"], di_chi):
        if d in giuste and not _dice_altro(v, testi.get(d)):
            buone.setdefault(d, v)
    return {"giuste": giuste, "storte": storte, "buone": buone}


def _dai_documenti(stato: dict, chiesto: str, e: dict, oggi: datetime.date) -> dict:
    """Senza un foglio: si impara dalle righe giuste della lettera dove sta scritta ogni cosa, come per un foglio. {documento: (le sue caselle, quando scade)}"""
    righe = [[""] * (len(e["quali"]) + 1), *map(list, dict.fromkeys((*v["celle"], v["tre"][1]) for v in e["voci"]))]
    lette, quando = una_riga_ognuno.guarda(stato, chiesto, righe, 0, len(righe), oggi, "lettera") or {}, stato.get("scadenze_lette") or {}
    return {d: (caselle[:-1], quando[d]) for d, caselle in lette.items() if d in quando and una_riga_ognuno._casella(caselle[-1]) == ("giorno", quando[d])}


def _righe_giuste(e: dict, giuste: dict, gia: dict, oggi: datetime.date) -> list[tuple[str, datetime.date]]:
    """Le voci dell'elenco come vanno scritte, ognuna col suo giorno: quelle gia' giuste (gia) restano com'erano, le altre si scrivono sul loro modello."""
    voci, buone = e["voci"], [v for v in e["voci"] if any(v is x for x in gia.values())] or e["voci"]
    fila, date = list(giuste), [v["giorno"] for v in buone]
    if date == sorted(date) or len(buone) < 2:
        fila.sort(key=lambda d: giuste[d][1])
    else:   # un ordine suo, per esempio per persona: quelle nuove vanno in fondo
        fila.sort(key=lambda d: next((i for i, v in enumerate(voci) if v is gia.get(d)), len(voci)))
    finali = [v["fondo"] for v in voci]
    in_mezzo, ultima = collections.Counter(finali[:-1] or finali).most_common(1)[0][0], finali[-1]
    prefissi = [collections.Counter(v["prefissi"][j] for v in buone).most_common(1)[0][0] for j in range(len(e["quali"]))]
    segni = [s.pop() if len(s := {m.groups() if (m := _FRA_VIRGOLETTE.fullmatch(v["celle"][j])) else ("", "") for v in buone}) == 1 else ("", "") for j in range(len(e["quali"]))]   # «Il mare di notte» fra virgolette, e cosi' gli altri titoli
    fuori = []
    for n, d in enumerate(fila, 1):
        (celle, g), v = giuste[d], gia.get(d)
        passata = g < oggi
        if v is None:
            m = next((x for x in buone if (x["giorno"] < oggi) == passata), buone[0])
            pezzi = list(m["pezzi"])
            for i, c, p, (apre, chiude) in zip(e["quali"], celle, prefissi, segni):
                pezzi[i] = p + (c if apre and c.startswith(apre) else apre + c + chiude)
            prima, scritta, dopo = m["tre"]
            pezzi[m["data"]] = prima + una_riga_ognuno._giorno_come(g, [scritta]) + dopo
            if m["giorno"] < oggi <= g:   # «scaduto il 06/11/2026» e' il modello, e questa deve ancora scadere
                pezzi = [p if i in e["quali"] else _non_ancora(p) for i, p in enumerate(pezzi)]
            corpo, davanti = pezzi[0] + "".join(s + p for s, p in zip(m["stacchi"], pezzi[1:])), m["davanti"]
        else:
            davanti = v["davanti"]
            corpo = v["riga"][len(davanti):].rstrip()
            corpo = corpo[:len(corpo) - len(v["fondo"])]
        if e["voci"][0]["punto"] and e["voci"][0]["punto"]["n"]:
            davanti = re.sub(r"\d{1,2}", str(n), davanti, count=1)
        fuori.append((davanti + corpo + (ultima if n == len(fila) else in_mezzo), g))
    return fuori


def _non_ancora(t: str) -> str:
    for prima, dopo in ((r"\b(?:è\s)?(?:già\s|gia['’]?\s)?scadut[oa]\s(il|l['’]|in data)", r"scade \1"), (r"\b(?:già\s|gia['’]?\s)?scadut[oaie]\b", "in scadenza"), (r"\bexpired\s(on|in)\b", r"expires \1"), (r"\b(?:already\s)?expired\b", "expiring")):
        t = re.sub(prima, dopo, t, flags=_I)
    return t


def _testi(argomenti: dict):
    """[(un testo della lettera, come si rimette al suo posto)]"""
    if isinstance(argomenti.get("testo"), str) and argomenti["testo"].strip():
        yield argomenti["testo"][:60_000], lambda t: argomenti.__setitem__("testo", t)
    parti = tabelle_scritte.parti(argomenti.get("sezioni"))[:60]
    for i, p in enumerate(parti):
        yield p["testo"][:60_000], lambda t, i=i: argomenti.__setitem__("sezioni", [{**x, "testo": t} if n == i else x for n, x in enumerate(parti)])


def _posti_nella_frase(riga: str, celle: list[str], scritta: str) -> list[tuple[int, int, int]] | None:
    """Dove stanno, in «1. Corso di primo soccorso per Michela Bruni - Scadenza: 18/03/2027», le caselle di quel documento: [(da, a, quale)]; quale = -1 e' la data. None = non ci sono tutte, una volta sola."""
    posti = []
    for k, c in [*enumerate(celle), (-1, scritta)]:
        modi = dict.fromkeys([c, " ".join(reversed(c.split()))] if len(c.split()) == 2 and c.istitle() else [c])
        trovati = [m.span() for x in modi for m in re.finditer(rf"(?<![^\W_]){re.escape(x)}(?![^\W_])", riga, _I)] if len(c) > 2 else []
        if len(trovati) != 1:
            return None
        posti.append((*trovati[0], k))
    posti.sort()
    return posti if all(x[1] <= y[0] for x, y in zip(posti, posti[1:])) else None


def _a_frasi(stato: dict, argomenti: dict, dentro: list, oggi: datetime.date) -> dict | None:
    """L'elenco a frasi intere, coi dati del foglio appena fatto: una riga che dice le cose di un documento solo fa da modello alle altre. Due corsi sbagliati su tre erano rimasti nella lettera (AI vera, 27/12/2026)."""
    sapute = {d: ([str(c) for c in caselle if una_riga_ognuno._casella(c)[0] == "testo"], g) for d, (caselle, g) in (stato.get("righe_dei_documenti") or {}).items()}
    if not dentro or any(d not in sapute or not sapute[d][0] for d, _g in dentro) or len({len(c) for c, _g in sapute.values()}) != 1:
        return None
    scadenze, trovati = {g for _c, g in sapute.values()}, []
    for testo, metti in _testi(argomenti):
        righe = testo.split("\n")
        mie = [i for i, r in enumerate(righe[:400]) if _PUNTO.match(r[:40]) and len(r) <= 300 and len(lette := numeri_in_ordine._date(r, oggi)) == 1 and lette[0][1] in scadenze]
        if mie:
            trovati.append((righe, mie, metti))
    if len(trovati) != 1:
        return None
    righe, mie, metti = trovati[0]
    if any(righe[i].strip() and i not in mie for i in range(mie[0], mie[-1] + 1)) or any(0 <= i < len(righe) and _PUNTO.match(righe[i][:40]) for i in (mie[0] - 1, mie[-1] + 1)):
        return None
    di_chi, modelli = {}, []
    for i in mie:
        da, g, *_r = numeri_in_ordine._date(righe[i], oggi)[0]
        scritta = next((x[0] for e in (numeri_in_ordine._UNA_DATA, numeri_in_ordine._ALL_INGLESE) for x in e.finditer(righe[i]) if x.start() == da), "")
        for d in [d for d, (_c, x) in sapute.items() if x == g]:
            if scritta and d not in di_chi and (posti := _posti_nella_frase(righe[i], sapute[d][0], scritta)):
                di_chi[d] = i
                modelli.append((i, posti, scritta, g))
                break
    if not modelli:
        return None
    giuste, storte = [], [(d, righe[i].strip()) for i in mie if i not in di_chi.values() for d, g in dentro if g == numeri_in_ordine._date(righe[i], oggi)[0][1]]
    for n, (d, g) in enumerate(sorted(dentro, key=lambda x: x[1]), 1):
        if d in di_chi:
            r = righe[di_chi[d]]
        else:
            i, posti, scritta, _g = next((m for m in modelli if (m[3] < oggi) == (g < oggi)), modelli[0])
            m, r, qui = righe[i], "", 0
            for da, a, k in posti:
                nuovo = una_riga_ognuno._giorno_come(g, [scritta]) if k < 0 else sapute[d][0][k]
                r, qui = r + m[qui:da] + (nuovo[:1].upper() + nuovo[1:] if k >= 0 and m[da].isupper() else nuovo), a
            coda = _NOTA_IN_FONDO.sub(lambda x: x["fondo"], m[qui:])   # «(da valutare in base a marzo)» era di quell'altro
            r += coda
            if _g < oggi <= g:
                r = _non_ancora(r)
        giuste.append(re.sub(r"\d{1,2}", str(n), r, count=1) if _PUNTO.match(r[:40])["n"] else r)
    larghe = any(not righe[i].strip() for i in range(mie[0], mie[-1]))
    testo = "\n".join([*righe[:mie[0]], ("\n\n" if larghe else "\n").join(giuste), *righe[mie[-1] + 1:]])
    return {"righe": giuste, "storte": storte, "mancano": [], "metti": lambda: metti(testo), "chi": {d: " – ".join(sapute[d][0]) for d, _g in dentro}}


def guarda(stato: dict, chiesto: str, argomenti: dict, dentro: list, quali: dict, oggi: datetime.date) -> dict | None:
    """dentro: [(documento, quando scade)] che ci vanno. {"righe": l'elenco giusto, "storte": [(documento, che cosa c'era scritto)], "mancano": [(documento, quando scade)] che le date non dicono, "metti": lo rimette nella lettera, "chi": {documento: «Marco Bruni – primo soccorso»}}."""
    etichette = _etichette(stato, chiesto)
    trovati = [(e, metti) for t, metti in _testi(argomenti) if (e := _elenco(t, {*(stato.get("scadenze_lette") or {}).values()}, oggi, etichette))]
    if len(trovati) != 1:   # due elenchi, «gia' scaduti» e «in scadenza»: quale vada dove non si decide qui
        return None
    e, metti = trovati[0]
    if not quali["scaduti"] and any(v["giorno"] < oggi for v in e["voci"]):   # «quelli che scadono entro marzo»: e quelli gia' scaduti? Non l'ha detto
        return None
    testi = stato.get("documenti_letti") or {}
    g = _dal_foglio(stato.get("righe_dei_documenti") or {}, e, dentro, testi) or _dal_foglio(_dai_documenti(stato, chiesto, e, oggi), e, dentro, testi)
    if not g:
        return _a_frasi(stato, argomenti, dentro, oggi)
    quante = collections.Counter(v["giorno"] for v in e["voci"])   # due corsi con la stessa scadenza, e uno solo nell'elenco: dalle date non si vede
    mancano = [(d, x) for d, x in dentro if d not in g["buone"] and 0 < quante[x] < sum(y == x for _d, y in dentro)]
    coppie = _righe_giuste(e, g["giuste"], g["buone"], oggi)
    righe = [r for r, _g in coppie]
    testo = _a_gruppi(e, coppie, oggi) if e.get("gruppi") else "\n".join([*e["righe"][:e["da"]], ("\n\n" if e["larghe"] else "\n").join(righe), *e["righe"][e["a"] + 1:]])
    return {"righe": righe, "storte": g["storte"], "mancano": mancano, "metti": lambda: metti(testo), "chi": {d: " – ".join(celle) for d, (celle, _g) in g["giuste"].items()}}


def _a_gruppi(e: dict, coppie: list, oggi: datetime.date) -> str:
    """Ogni riga sotto il suo titoletto: quelle gia' scadute sotto quello che lo dice, le altre sotto l'altro. Un titoletto rimasto senza righe se ne va."""
    sotto, numerate = {"scaduti": [], "altri": []}, bool(e["voci"][0]["punto"] and e["voci"][0]["punto"]["n"])
    for r, g in coppie:
        sotto["scaduti" if g < oggi else "altri"].append(r)
    blocchi = []
    for t, che in e["gruppi"]:
        sue = [re.sub(r"\d{1,2}", str(n), r, count=1) if numerate else r for n, r in enumerate(sotto[che], 1)]
        if sue:
            blocchi.append("\n".join([e["righe"][t], ("\n\n" if e["larghe"] else "\n").join(sue)]))
    return "\n".join([*e["righe"][:e["gruppi"][0][0]], "\n\n".join(blocchi), *e["righe"][e["a"] + 1:]])


def a_ognuno(chiesto: str) -> bool:
    """«Una lettera a ognuno»: in quella di Marco ci va solo il suo, e l'elenco di tutti non c'entra."""
    return bool(_A_OGNUNO.search(chiesto[:6000]))


def chi_e(stato: dict, dove: str) -> str:
    """«Marco Bruni – primo soccorso», se il foglio appena fatto lo dice. "" = non si sa."""
    caselle, quando = (stato.get("righe_dei_documenti") or {}).get(dove) or ([], None)
    return " – ".join(c for c in caselle if c and una_riga_ognuno._casella(c) != ("giorno", quando))[:160]


def sistema(stato: dict, titolo: str, g: dict | None, manca: list, troppe: list) -> None:
    """La seconda volta. manca, troppe: [(documento, quando scade)]."""
    fuori, in_piu, corto = stato.setdefault("righe_senza_posto", {}), stato.setdefault("righe_di_troppo", {}), lambda d: re.split(r"[\\/]", d)[-1]
    fuori.pop(titolo, None), in_piu.pop(titolo, None)
    stato.setdefault("lettere_sbagliate", set()).add(titolo)
    if g:
        g["metti"]()
        stato["nota_della_lettera"] = f" ATTENZIONE, l'elenco che hai mandato era sbagliato. L'ho corretto io, e nella lettera adesso c'e' questo: {' / '.join(r.strip() for r in g['righe'])[:3000]}. Quando ne parli all'utente parla di questi."
        return
    riga = lambda d, x: (corto(d), " | ".join(y for y in (chi_e(stato, d), f"{x:%d/%m/%Y}") if y))  # noqa: E731
    if manca:
        fuori[titolo] = [riga(*x) for x in manca]
    if troppe:
        in_piu[titolo] = [riga(*x) for x in troppe]
