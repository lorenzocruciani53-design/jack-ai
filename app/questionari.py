"""«Mi conti le risposte dei questionari? Per ogni domanda quanti hanno messo una cosa e quanti un'altra» (1/1/2027).

Provando Jack con un'AI vera: dieci questionari con le crocette, letti bene tutti, e su tre domande ne ha contate giuste una, a occhio. Le crocette le conta il codice, casella per casella:
- letto():  le domande, le risposte possibili e quelle segnate, da «[X] sempre   [ ] qualche volta», «☒ sì ☐ no», una per riga o tutte in fila, col segno prima o dopo;
- conta():  quanti per ognuna; fuori la copia salvata due volte e il foglio vuoto; da parte chi ha messo due crocette dove ne voleva una, e chi non ha risposto;
- nota():   i numeri per l'AI, e quello che hanno scritto a mano; manca(), passa(): nella risposta o nel documento ce n'e' un altro.
Se i fogli non sono lo stesso questionario, tace. Sta sul server."""
from __future__ import annotations

import re
from collections import Counter

from .quale_riga import liscio

_SI = r"\[\s{0,2}[xX✓✔✗✘*]\s{0,2}\]|\(\s{0,2}[xX✓✔✗✘]\s{0,2}\)|[☒☑✅🗹◉⦿]"
_NO = r"\[[\s_]{0,4}\]|\([ _]{1,4}\)|[☐◯○◻⬜□]"
_SEGNO = re.compile(f"(?P<si>{_SI})|(?P<no>{_NO})")
_CONTA = re.compile(r"\bcont(?:a|ami|ate|are|armi|arl[aei]|al[aei]|amel[aei]|eggi\w*|ando|i)\b|\bquant[iaeo]\b|\brisultat\w*|\briepilog\w*|\briassu\w*|\bspoglio\b|\bpercentual\w*|\bsomm\w+|\bstatistic\w*|\bgrafic\w*|\btabell\w*|\bexcel\b|\bcom'?e'? andat\w|\bche cosa (?:hanno|e' venuto)|"
                    r"\b(?:count|how many|results?|summar\w+|tally|totals?|percentages?)\b")
_UNA_SOLA = re.compile(r"\b(?:una|un) (?:sola |solo |sol )?(?:crocett\w|croce|rispost\w|scelta|casell\w|segno|x)\b(?! o piu)|\buna sola\b|\bsolo una\b|\b(?:only|just) one\b|\bone answer\b")
_PIU_D_UNA = re.compile(r"\b(?:piu (?:di una |d'una )?(?:rispost\w|crocett\w|scelt\w)|anche piu di una|una o piu|tutte quelle che|more than one|all that apply)\b")
# Parla di chi ha messo due crocette (non delle «due risposte piu' date»), e di che cosa farne
_DUE = re.compile(r"\b(?:due|doppi\w|tutte e due le|entrambe le|two|double) (?:\w{1,12} )?(?:crocett\w|croci|casell\w|segni|crosses|boxes|ticks)\b|\bpiu (?:crocett\w|croci|segni)\b|\b(?:piu (?:di una|d'una)|more than one)\b|\b(?:mess|dat|segnat|barrat|crociat|scelt)\w{1,2} (?:due|piu|entrambe le|tutte e due le) (?:rispost\w|casell\w|opzion\w)\b|\brispost\w doppi\w\b")
_VALGONO = re.compile(r"\b(?:cont\w{1,7}|valgono|vale|vanno bene|va bene|tien\w{1,5}|consider\w{1,6}|mett\w{1,6}|count)\s(?:\w{1,9}\s){0,2}(?:tutte|entrambe|lo stesso|tutt'e due|both|ugualmente|comunque)\b|(?<!non )\b(?:valgono|vanno bene)\b")
_NON_VALE = re.compile(r"\bnon (?:val\w+|cont\w+|conteggi\w+|la cont\w+|le cont\w+|metter\w+|consider\w+)|\bnull\w|\bannull\w+|\bscart\w+|\besclu\w+|\b(?:lascia\w*|tien\w+) fuori\b|\bsalta\w*|\bignor\w+|\b(?:invalid|void|exclude|skip|don't count|do not count)\b")
# «scarta chi ha messo», «non contare le risposte con»: subito prima. «Non scartare chi ha messo» e' il contrario
_SCARTA = re.compile(r"(?P<no>\b(?:non|senza|don't|do not) )?\b(?P<v>cont\w{1,8}|consider\w{1,6}|conteggi\w{1,5}|count|scart\w{1,6}|esclud\w{1,5}|escludi|salta\w{0,4}|ignor\w{1,5}|togli\w{0,4}|annull\w{1,6}|lascia\w{0,4} fuori|skip|exclude|ignore|discard) "
                     r"(?:(?:le|i|gli|la|il|quell[aei]|chi|rispost[ae]|fogli|schede|questionari|domande|di|the|ones|answers|con|dove|in|cui|che|ci|sono|ha|hanno|abbia|abbiano|messo|segnato|barrato|dato|fatto|scelto|e|e'|anche|with|who|has|have|put) ){0,9}$")
_ALTRI_FOGLI = re.compile(r"\b(?:vuot\w|bianc\w|blank|empty|copi[ae]|non compilat\w)\b")
_COPIA = re.compile(r"(?i)^(?:copia|copy) (?:di|of)\s+|\s*(?:-\s*)?\b(?:copia|copy|kopie)\b(?:\s*\(?\d{1,2}\)?)?")
_NUMERATO = re.compile(r"\s*\(\d{1,3}\)\s*$")
_ISTRUZIONI = re.compile(r"(?i)[^\w(]*+(?:\(.*\)[^\w)]*+|\W*+(?:metti|mettere|segna|segnare|barra|barrare|scegli|scegliere|indica|indicare|una sola|massimo|max|puoi|anche pi[uù]|solo una|choose|tick|select)\b.{0,80}\W*+)")
_ALTRO = re.compile(r"(altr[oaie]|other)\b.*", re.S)
_QUANTI = {p: n for n, p in enumerate("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split())} | {"una": 1, "nessuno": 0, "nessuna": 0, "un": 1}
MASSIMO = 400


def _nudo(t: str) -> str:
    """La domanda senza il suo numero, per riconoscerla da un foglio all'altro."""
    return " ".join(re.sub(r"^\W*(?:\d{1,3}|[a-z])\s*[.)°-]\s*", "", liscio(t)).replace("’", "'").strip(" *_:.?").split())


def _pulita(t: str) -> str:
    return " ".join(re.sub(r"[*_]{2,}", " ", t).split()).strip(" -–•·:;,|")


def _in_riga(riga: str) -> tuple[str, list[tuple[str, bool]]] | None:
    """(quello che c'e' prima, [(risposta, segnata)]) di una riga con le caselle."""
    segni = list(_SEGNO.finditer(riga))
    if not segni:
        return None
    pezzi = [riga[:segni[0].start()], *(riga[m.end():(segni[k + 1].start() if k + 1 < len(segni) else len(riga))] for k, m in enumerate(segni))]
    if (not _pulita(pezzi[-1]) or len(pezzi) > 2 and re.fullmatch(r"\s*\([^()]{0,80}\)\s*", pezzi[-1])) and _pulita(pezzi[0]):   # «sempre ☐  qualche volta ☒»: il segno viene dopo
        testa, prima = "", _pulita(pezzi[0])
        if m := re.match(r"(.*[?:])\s*(\S.*)$", prima):   # «Vi piace? sì ☐ no ☒»
            testa, prima = m[1], m[2]
        return testa, [(_pulita(p), bool(s["si"])) for p, s in zip([prima, *pezzi[1:-1]], segni)]
    return pezzi[0].strip(), [(_pulita(p), bool(s["si"])) for p, s in zip(pezzi[1:], segni)]


def letto(testo) -> list[dict]:
    """[{"domanda", "voci": [(risposta, segnata)]}] di un foglio, in ordine."""
    fuori: list[dict] = []
    titolo, aperta, capo = "", None, []
    for riga in str(testo or "")[:60_000].split("\n"):
        r = _in_riga(riga) if len(riga) < 2000 else None
        celle = [x.strip() for x in riga.split("|")] if len(riga) < 2000 and "|" in riga else []
        if r is None and celle:
            capo = celle
        elif celle and len(celle) == len(capo) and len(quali := [i for i, x in enumerate(celle) if _SEGNO.fullmatch(x)]) > 1 and all(_pulita(capo[i]) for i in quali) and (domanda := _pulita(" ".join(x for i, x in enumerate(celle) if i not in quali))):
            fuori.append({"domanda": domanda, "voci": [(_pulita(capo[i]), bool(_SEGNO.fullmatch(celle[i])["si"])) for i in quali]})   # la tabella con «Poco | Abbastanza | Molto» in cima
            aperta = None
            continue
        if r is None:
            if _pulita(riga):
                if not (titolo and aperta is None and _ISTRUZIONI.fullmatch(riga.strip()[:300])):   # «Ti piace?», e sotto «(una sola risposta)»: la domanda e' la prima
                    titolo = _pulita(riga)
                aperta = None
            continue
        testa, voci = r
        if any(not v for v, _ in voci):   # una casella senza niente accanto: non si sa che cosa vuol dire
            aperta = None
            continue
        if _pulita(testa) or aperta is None or {_voce(v) for v, _ in voci} & {_voce(v) for v, _ in aperta["voci"]}:
            aperta = {"domanda": _pulita(testa) or titolo, "voci": []}
            fuori.append(aperta)
        aperta["voci"] += voci   # una risposta per riga, o su piu' righe: e' sempre quella domanda
    return [q for q in fuori if len(q["voci"]) >= 2 and q["domanda"] and len({_voce(v) for v, _ in q["voci"]}) == len(q["voci"])]


def _voce(v: str) -> str:
    """La risposta com'e' su tutti i fogli: «altro: volantino» e «altro: ____» sono la stessa."""
    return _ALTRO.sub(r"\1", liscio(v).strip())


def _chiave(q: dict) -> tuple:
    return _nudo(q["domanda"]), tuple(_voce(v) for v, _ in q["voci"])


def _per_domanda(q: list[dict]) -> dict[tuple, dict]:
    """{chiave: domanda}. Due domande scritte uguali nello stesso foglio restano due."""
    viste, fuori = Counter(), {}
    for x in q:
        k = _chiave(x)
        fuori[(*k, viste[k])] = x
        viste[k] += 1
    return fuori


def _etichetta(riga: str) -> str:
    """«Classe: 1A» -> «Classe»."""
    m = re.match(r"([^\W\d_][^:\n]{1,30}):", riga)
    return m[1] if m else ""


def _corto(f: str) -> str:
    return re.split(r"[\\/]", str(f))[-1]


def _base(f: str) -> str:
    return _COPIA.sub("", _corto(f).rpartition(".")[0] or _corto(f)).strip().lower()


def _due_copie(f: str, g: str, quanti: Counter, scritto: bool) -> bool:
    """«questionario 06 - Copia», «questionario 06 (1)». Ma «questionario (1)», «(2)», «(3)»… sono persone diverse, che possono aver risposto uguale: li' serve che ci sia scritto lo stesso anche a mano."""
    uno, due = _base(f), _base(g)
    return uno == due and uno != (_corto(f).rpartition(".")[0] or _corto(f)).strip().lower() or (n := _NUMERATO.sub("", uno)) == _NUMERATO.sub("", due) and (quanti[n] <= 2 or scritto)


def _vale_una_sola(t: str, modello: str) -> bool:
    """Chi ha messo due crocette dove ne voleva una resta da parte: lo dice l'utente; se no, il foglio."""
    for m in _DUE.finditer(t):
        prima, dopo = t[max(0, m.start() - 110):m.start()], _ALTRI_FOGLI.split(re.split(r"[?!\n]|\.\s", t[m.start():m.start() + 160])[0])[0]
        if _VALGONO.search(dopo):
            return False
        if x := _SCARTA.search(prima):
            return bool(x["no"]) == bool(re.match(r"cont|consider|conteggi|count", x["v"]))
        if _NON_VALE.search(dopo):
            return True
    return bool(_UNA_SOLA.search(modello)) and not _PIU_D_UNA.search(modello)


def conta(testi: dict[str, str], chiesto="") -> dict | None:
    """I fogli dello stesso questionario, contati. None = non sono dei questionari, o non sono uguali fra loro."""
    fogli = {f: q for f, t in list(testi.items())[:MASSIMO] if (q := letto(t))}
    if len(fogli) < 3:
        return None
    fogli = {f: _per_domanda(q) for f, q in fogli.items()}
    quante = Counter(k for q in fogli.values() for k in q)
    sue = [k for k, n in quante.items() if n >= max(3, len(fogli) * .6)]
    somigliano = [f for f, q in fogli.items() if sue and any(k in q for k in sue)]
    altre = list(dict.fromkeys(next(q[k]["domanda"] for q in fogli.values() if k in q) for k, n in quante.items() if 2 <= n < max(3, len(fogli) * .6) and k[0] not in {y[0] for y in sue}))
    fogli = {f: q for f, q in fogli.items() if sue and sum(k in q for k in sue) >= len(sue) * .6}
    if len(fogli) < 3:
        return None
    ordine = sorted(sue, key=lambda k: min(list(q).index(k) for q in fogli.values() if k in q))
    righe = {f: [" ".join(r.split()) for r in str(testi[f]).split("\n") if r.strip() and not _SEGNO.search(r)] for f in fogli}
    comuni = {r for r, n in Counter(r for rr in righe.values() for r in set(rr)).items() if n > len(fogli) * .5}
    etichette = {e for e, n in Counter(_etichetta(r) for rr in righe.values() for r in set(rr)).items() if e and n >= len(fogli) * .6}
    a_mano: dict[str, list[tuple[str, str]]] = {}
    campi: dict[str, dict[str, str]] = {}
    for f, rr in righe.items():
        sopra = ""
        for r in rr:
            e = _etichetta(r)
            if e in etichette:
                sopra, resto = e, r[len(e) + 1:].strip(" _.…-")
                if resto:
                    campi.setdefault(f, {})[e] = resto
            elif r in comuni or re.fullmatch(r"[\W_]*", r):
                sopra = _pulita(r) if r in comuni and not re.match(r"\W*\(", r) else sopra
            elif not re.match(r"\((?:In (?:cima|fondo) a|Testo )", r):
                a_mano.setdefault(sopra, []).append((f, _pulita(r)))
    for f, q in fogli.items():
        for k, x in q.items():
            for v, _s in x["voci"]:
                if _ALTRO.fullmatch(liscio(v).strip()) and re.search(r"\w", resto := re.sub(r"(?i)^\W*(?:altr[oaie]|other)\b(?:\s*\([^()]*\))?[\s:_.…-]*", "", v)) and sum(v in (y for y, _ in g[k]["voci"]) for g in fogli.values() if k in g) <= len(fogli) * .5:
                    a_mano.setdefault(x["domanda"], []).append((f, f"altro: {_pulita(resto)}"))
    scritto = {f for v in a_mano.values() for f, _ in v}
    vuoti = [f for f, q in fogli.items() if not any(s for x in q.values() for _, s in x["voci"]) and f not in scritto]
    doppi: dict[str, str] = {}
    quanti = Counter(_NUMERATO.sub("", _base(f)) for f in fogli)
    for f in fogli:
        uguale = next((g for g in fogli if g != f and g not in doppi and _due_copie(f, g, quanti, f in scritto) and len(_corto(g)) <= len(_corto(f)) and righe[g] == righe[f] and fogli[g] == fogli[f]), None)
        if uguale and f not in vuoti:
            doppi[f] = uguale
    buoni = [f for f in fogli if f not in vuoti and f not in doppi]
    if len(buoni) < 2:
        return None
    t, modello = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split()), liscio(" ".join(comuni)).replace("’", "'")
    una = _vale_una_sola(t, modello)
    illeggibili = [f for f, testo in testi.items() if f not in fogli and (f in somigliano or len(comuni) > 1 and len(comuni & {" ".join(r.split()) for r in str(testo)[:60_000].split("\n")}) >= len(comuni) * .6)]
    domande = []
    for k in ordine:
        primo = next(q[k] for q in fogli.values() if k in q)
        n, tante, niente, strani = Counter(), {}, [], []
        for f in buoni:
            if k not in fogli[f]:   # «X sempre» al posto della casella: ha risposto, ma qui non si legge
                strani.append(f)
                continue
            messe = [i for i, (_, s) in enumerate(fogli[f][k]["voci"]) if s]
            if not messe:
                niente.append(f)
            elif len(messe) > 1 and una:
                tante[f] = messe
            else:
                n.update(messe)
                if len(messe) > 1:
                    tante[f] = messe
        voci = [_pulita(_ALTRO.sub(r"\1", v)) if _ALTRO.fullmatch(liscio(v)) else v for v, _ in primo["voci"]]
        domande.append({"domanda": primo["domanda"], "voci": voci, "n": [n[i] for i in range(len(voci))], "tante": {f: [voci[i] for i in m] for f, m in tante.items()}, "niente": niente, "strani": strani})
    per = next((e for e in sorted(etichette, key=len, reverse=True) if re.search(rf"\b(?:per|divis\w+ per|di ogni|ogni|by) (?:ogni )?{re.escape(liscio(e))}\b", t) and len({liscio(campi.get(f, {}).get(e, "")) for f in buoni}) > 1), "")
    gruppi = {}
    for g in sorted({campi.get(f, {}).get(per, "(non scritto)") for f in buoni}) if per else []:
        suoi = [f for f in buoni if campi.get(f, {}).get(per, "(non scritto)") == g]
        gruppi[g] = [[sum(k in fogli[f] and fogli[f][k]["voci"][i][1] and not (una and f in d["tante"]) for f in suoi) for i in range(len(d["voci"]))] for k, d in zip(ordine, domande)]
    return {"domande": domande, "buoni": buoni, "vuoti": vuoti, "doppi": doppi, "una": una, "a_mano": {s: [(f, x) for f, x in v if f in buoni] for s, v in a_mano.items()}, "per": per, "gruppi": gruppi, "illeggibili": illeggibili, "altre": altre}


def _conti(voci: list[str], n: list[int]) -> str:
    return ", ".join(f"«{v}»: {x}" if re.search(r"\d", v) else f"{v} {x}" for v, x in zip(voci, n))   # «5 3» non si capisce: il voto 5, tre persone


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto ai questionari letti. "" = non li ha fatti contare, o non sono questionari con le caselle."""
    if not _CONTA.search(liscio(str(chiesto or "")[:6000]).replace("’", "'")) or not any(_SEGNO.search(str(t)) for t in testi.values()):
        return ""
    tutti = {**{str(f): str(t) for f, t in (stato.get("documenti_letti") or {}).items()}, **{str(f): str(t) for f, t in testi.items()}}
    if not (c := conta(tutti, chiesto)):
        return ""
    stato["questionari"] = c
    fuori = [f"\n\n(Dall'app, non dall'utente) LE RISPOSTE DEI QUESTIONARI, contate da un programma casella per casella. Compilati: {len(c['buoni'])}."]
    for d in c["domande"]:
        fuori.append(f"- {d['domanda']}: {_conti(d['voci'], d['n'])}."
                     + (f" {'Da parte, con piu' + chr(39) + ' di una crocetta: ' if c['una'] else 'Hanno messo piu' + chr(39) + ' di una risposta, contate tutte: '}{'; '.join(f'«{_corto(f)}» ({' e '.join(v)})' for f, v in d['tante'].items())}." if d["tante"] else "")
                     + (f" Non ha risposto: {', '.join(f'«{_corto(f)}»' for f in d['niente'])}." if d["niente"] else "")
                     + (f" Qui il segno non si legge (la casella l'hanno tolta o cambiata): guardali tu e aggiungili al conto: {', '.join(f'«{_corto(f)}»' for f in d['strani'])}." if d["strani"] else ""))
    if c["gruppi"]:
        fuori.append(f"Divisi per {c['per']}: " + "; ".join(f"{g}: " + " / ".join(_conti(d["voci"], n) for d, n in zip(c["domande"], nn)) for g, nn in c["gruppi"].items()) + ".")
    for s, v in c["a_mano"].items():
        if v:
            fuori.append(f"Scritto a mano{f' sotto «{s}»' if s else ''}: " + "; ".join(f"«{x}» ({_corto(f)})" for f, x in v[:60]) + ".")
    if c["doppi"]:
        fuori.append("Salvati due volte, contati una volta sola: " + "; ".join(f"«{_corto(f)}» e' uguale a «{_corto(g)}»" for f, g in c["doppi"].items()) + ".")
    if c["illeggibili"]:
        fuori.append("FUORI dal conto perche' le caselle non sono come negli altri: guardali tu, e aggiungi le loro risposte o dillo: " + ", ".join(f"«{_corto(f)}»" for f in c["illeggibili"][:20]) + ".")
    if c["altre"]:
        fuori.append("Domande non contate, perche' scritte in modo diverso da un foglio all'altro: " + "; ".join(f"«{d}»" for d in c["altre"][:10]) + ".")
    if c["vuoti"]:
        fuori.append("Non compilati, fuori dal conto: " + ", ".join(f"«{_corto(f)}»" for f in c["vuoti"]) + ".")
    return "\n".join(fuori) + "\nUsa questi numeri, non ricontarli. All'utente di' anche quanti erano, chi e' rimasto fuori dal conto e perche'."


def _detti(testo: str, voci: list[str]) -> list[list[int]]:
    """I numeri accanto a ogni risposta, nei modi in cui si scrivono: «sempre: 3», «3 sempre», o una riga di nomi e sotto i numeri."""
    t = re.sub(r"(?m)^\s*(?:#+\s*)?\d{1,3}[.)]\s+", "", re.sub(r"[*_`]", "", liscio(testo)))
    t = re.sub(r"\d+(?:[.,]\d+)?\s*(?:%|per cento)|\b(?:su|dei|di|tra|fra)\s+(?:i\s+)?\d+", " ", t)
    t = re.sub(rf"\b({'|'.join(_QUANTI)})\b(?=\s+(?:person|genitor|famigli|hanno|ha|questionar|volt|rispost|vot|dicono|dice)|\s*(?:[,;.\n|)]|$))", lambda m: str(_QUANTI[m[1]]), t)
    if not all(re.search(r"[^\W\d_]", v) for v in voci):   # i voti da 1 a 5: non si sa quale numero e' il voto e quale la conta
        return []
    nomi = [rf"(?<!\w){re.escape(liscio(v))}(?!\w)" for v in voci]
    dopo, prima = [[] for _ in voci], [[] for _ in voci]
    righe = t.split("\n")
    for k, r in enumerate(righe):
        tutti = sorted((m.start(), m.end(), i) for i, n in enumerate(nomi) for m in re.finditer(n, r[:4000]))[:400]
        posti = [(a, b, i) for a, b, i in tutti if not any(x <= a and b <= y and (x, y) != (a, b) for x, y, _ in tutti)]   # «utile» dentro a «molto utile»
        for j, (a, b, i) in enumerate(posti):
            if m := re.match(r"[^\d\n]{0,40}?(?<![\d.,])(\d{1,4})(?![\d.,]\d)", r[b:posti[j + 1][0] if j + 1 < len(posti) else len(r)]):
                dopo[i].append(int(m[1]))
            if m := re.search(r"(?<![\d.,])(\d{1,4})(?![\d.,]\d)[^\d\n]{0,25}$", r[posti[j - 1][1] if j else 0:a]):
                prima[i].append(int(m[1]))
        if len({i for *_, i in posti}) == len(voci) and r.count("|") >= len(voci) - 1:   # la tabella con le risposte in cima
            capo, fila = [x.strip() for x in r.strip().strip("|").split("|")], []
            for sotto in righe[k + 1:k + 30]:
                celle = [x.strip() for x in sotto.strip().strip("|").split("|")]
                if len(celle) != len(capo):
                    break
                if re.search(r"\d", sotto):
                    fila.append([int(re.search(r"\d+", x)[0]) if re.search(r"\d", x) else 0 for v in voci for c, x in zip(capo, celle) if liscio(v) == c])
            return fila if len(fila) == 1 and len(fila[0]) == len(voci) else []   # una riga per classe: sono altri conti
    if any(len(set(x)) > 1 for x in (*dopo, *prima)):   # «prime: sì 1, no 2; seconde: sì 2, no 1»: nella stessa domanda piu' conti, e non si sa quale e' il totale
        return [[x[0] for x in y] for y in (dopo, prima) if all(len(set(x)) == 1 for x in y)]
    return [[x[0] for x in y] for y in (dopo, prima) if all(y)]


def _storte(c: dict, testo: str) -> list[dict]:
    """Le domande dette con altri numeri. Una risposta che sta anche in un'altra domanda («sì», «no») non si sa di quale parla: si guarda solo il suo pezzo, se c'e'."""
    piano, fuori = liscio(testo), []
    posti = [piano.find(_nudo(d["domanda"])[:60]) for d in c["domande"]]
    for k, d in enumerate(c["domande"]):
        comuni = any({liscio(v) for v in d["voci"]} & {liscio(v) for v in x["voci"]} for x in c["domande"] if x is not d)
        if posti[k] >= 0 and len(piano) == len(testo):
            pezzo = testo[posti[k] + len(_nudo(d["domanda"])[:60]):min([p for p in posti if p > posti[k]], default=len(testo))]
        elif comuni:
            continue
        else:
            pezzo = testo
        detti = _detti(pezzo, d["voci"])
        con_tutte = [n + sum(v in voci for voci in d["tante"].values()) for v, n in zip(d["voci"], d["n"])] if c["una"] else d["n"]
        if detti and d["n"] not in detti and con_tutte not in detti and not (c["gruppi"] and any(g[k] in detti for g in c["gruppi"].values())):
            fuori.append(d)
    return fuori


def _giusti(storte: list[dict]) -> str:
    return "; ".join(f"«{d['domanda']}»: " + _conti(d["voci"], d["n"]) for d in storte)


def manca(stato: dict, risposta) -> str:
    """Nella risposta c'e' un conto diverso da quello del programma. Una volta sola."""
    c = stato.get("questionari")
    if not c or stato.get("questionari_detto") or not isinstance(risposta, str) or not (storte := _storte(c, risposta[:20_000])):
        return ""
    stato["questionari_detto"] = True
    return f"i numeri di queste domande non sono quelli contati dal programma, casella per casella. Quelli giusti: {_giusti(storte)}. Ridai la risposta per intero, con questi numeri"


def passa(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Prima di fare il documento: (com'e', "", il motivo per non farlo ancora)."""
    from . import modulo_com_e   # solo qui: e' lui che sa leggere quello che l'AI vuole scrivere
    c = stato.get("questionari")
    if not c or stato.get("questionari_nel_file") or not (storte := _storte(c, str(modulo_com_e.testo_di(a) or "")[:30_000])):
        return a, "", ""
    stato["questionari_nel_file"] = True
    return a, "", f"NON CREATO ANCORA: le risposte dei questionari le ha contate un programma, e qui ci sono altri numeri. Quelli giusti: {_giusti(storte)}. Rifai la stessa chiamata con questi."
