"""«Un piano di otto settimane, e l'ottava finisce col giorno della gara: mi fai un Excel con le date vere?» (1/1/2027).

Provando Jack con un'AI vera: le ventiquattro righe le ha scritte a memoria, partendo dalla settimana dopo invece che contando all'indietro dalla gara, e ha detto che tornava tutto. Qui il calendario lo fa un programma:
- leggi():  «SETTIMANA 1 / Martedì: corsa facile / Venerdì: ripetute…», o una tabella con una colonna per giorno;
- conta():  da quando parte o quando finisce (l'ha detto l'utente), i giorni spostati sempre («quelli del venerdì al giovedì») e quella volta sola («domenica 14 febbraio ho un battesimo, corro il sabato»);
- nota():   le righe pronte, sotto al documento appena letto;
- metti():  nella tabella che sta per scrivere le date e i giorni diventano quelli, e in fila. fermo(): se ne manca qualcuna, una volta sola. manca(): nella risposta un giorno che viene prima dell'inizio.
Se non si capisce da quando si parte, le date non si dicono. Uno spostamento che non vale sempre («da febbraio», «nella settimana 2», «se piove»), una settimana di ferie, «slitta tutto», «una sì e una no»: lo si dice all'AI, e la sua tabella non si tocca. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from .quale_riga import liscio

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_QUALE = {n: k for k, g in enumerate(("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")) for n in (g, g[:3])}
_G = r"(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)"
_NUMERI = {n: k for k, n in enumerate("prima seconda terza quarta quinta sesta settima ottava nona decima undicesima dodicesima".split(), 1)}
_SETTIMANA = re.compile(rf"^\W{{0,6}}(?:(?:settimana|sett\.?|week)\s(?:n\.?\s?|numero\s)?(?P<n>\d{{1,2}})|(?P<n2>\d{{1,2}})\s?(?:°|ª|a|\^)?\s(?:settimana|week)|(?P<p>{'|'.join(_NUMERI)})\ssettimana)(?!\w)\W{{0,4}}(?P<resto>.{{0,80}})$")
_RIGA = re.compile(r"^\W{0,6}(?P<g>lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|lun|mar|mer|gio|ven|sab|dom)(?:\.|\b)\s{0,3}(?P<s>[:;,–—|-])?\s{0,3}(?P<che>\S.{0,300})$")
_DATA = re.compile(rf"(?<![\w/.,-])(?:(?P<s>{_G})\s)?(?:(?P<g>\d{{1,2}})(?:°|º)?\s(?P<m>{'|'.join(_MESI)})(?:\s(?:del\s)?(?P<a>20\d\d))?|(?P<g2>\d{{1,2}})/(?P<m2>\d{{1,2}})(?:/(?P<a2>20\d\d|\d\d))?)(?![\w/]|[.,]\d)")
_PARTE = re.compile(r"\b(?:cominci\w*|inizi\w*|part(?:o|e|i|iamo|ire|endo|enza)|si parte|prima settimana|settimana (?:1|uno)|dal|da)\W{1,3}(?:\w{1,12}\W{1,2}){0,4}$")
_FINISCE = re.compile(r"\b(?:finisc\w+|finir\w*|termin\w+|ultim[oa]|si chiude|chiude|arriv\w+|all'indietro|a ritroso|fino a\w*)\b")
_EVENTO = re.compile(r"\b(?:gara|maratona|maratonina|corsa|competizione|torneo|esame|esami|concorso|prova|test|saggio|spettacolo|concerto|partenza|viaggio|matrimonio|evento|inaugurazione|consegna)\b")
# «SETTIMANA 4 … Domenica: GARA», e «la gara è domenica 7 marzo»: e' la stessa cosa
_STESSI = [re.compile(rf"\b(?:{x})\b") for x in ("gara|(?:mezza )?maratona|maratonina|competizione|torneo", "esame|esami|concorso", "saggio|spettacolo|concerto|recita", "partenza|viaggio", "matrimonio|nozze", "consegna", "inaugurazione")]
_LUNEDI = re.compile(r"(?<!settimana )(?<!settimane )\b(?P<v>(?:cominci|inizi)(?:o|amo|are|a)|part(?:o|iamo|ire|e))\s(?:da\s)?(?:lunedi(?: (?:prossimo|che viene))?|(?:il )?prossimo lunedi)\b(?!\s(?:\d|e\b|o\b))")
_IMPEGNO = re.compile(r"\b(?:non posso|non riesco|non ci sono|sono via|ho (?:un|una|il|la|l')\s?\w+|c'e (?:un|una|il|la|l')\s?\w+|quella volta|quel giorno|quella domenica|salt\w*|impegn\w+)\b")
_QUI_SI_SPOSTA = re.compile(rf"\b(?:quella volta|quel giorno|allora|lo|la|li|il lungo|l'allenamento|corro|faccio|mett\w*|spost\w*|anticip\w*|posticip\w*|pass\w*|fa\w*)\b[^.;!?\n]{{0,40}}?\b(?:il|al|a|di|per il|nel|sul)?\s?(?:(?P<g>{_G})|giorno (?P<dopo>prima|dopo))\b")
_SALTA = re.compile(r"\b(?:quella volta |quel giorno )?(?:salt(?:alo|ala|o|iamo|a)|niente|non corro|non si fa|toglil[oa]|lo tolgo|nessun\w*)\b")
_SPOSTA = re.compile(rf"\b(?P<da>{_G})\b(?!\s\d)[^.;!?\n]{{0,90}}?\b(?:spost\w*|mett\w*|anticip\w*|posticip\w*|pass\w*|port\w*|fa(?:i|mm\w*|cci\w*|re)|diventa\w*|va(?:nno)?)\b[^.;!?\n]{{0,40}}?\b(?:al|il|a|di|nel)\s(?P<a>{_G})\b(?!\s\d)")
_SPOSTA_PRIMA = re.compile(rf"\b(?:spost\w*|mett\w*|anticip\w*|posticip\w*|pass\w*|port\w*)\b[^.;!?\n]{{0,40}}?\b(?P<da>{_G})\s(?:al|a|di)\s(?P<a>{_G})\b(?!\s\d)|\b(?:al posto|invece) del(?:la)?\s(?P<da2>{_G})[^.;!?\n]{{0,30}}?\b(?:il|al|di)\s(?P<a2>{_G})\b(?!\s\d)")
_MESE = "(?:" + "|".join(_MESI) + ")"
# «il martedì non spostarlo al mercoledì»
_NON_SPOSTARE = re.compile(r"\b(?:non|senza|evita di|mai)\s(?:(?:me|te|ce|lo|la|li|le|mi|ci|devi|dovete|voglio|vorrei|va|vanno|che|tu|serve|bisogna|importa)\s){0,3}(?:spost|mett|anticip|posticip|pass[aie]|port[aie]|fa(?:re|rl|i\b)|cambi|scambi)\w*")
# uno spostamento che vale solo per qualche settimana, o solo se
_NON_SEMPRE = re.compile(rf"\b(?:settiman[ae] (?:n\W{{0,2}})?\d{{1,2}}(?! (?:part|cominci|inizi|va\b|e'))|(?:{'|'.join(_NUMERI)}|ultim[ae]|prossim[ae]|quest[ae]|quell[ae]|qualche|alcune|altr[ae]|stess[ae]|nell[ae]|all[ae]|dall[ae]) (?:\w{{1,9}} )?settiman[ae](?! (?:part|cominci|inizi|va\b|e'))"
                         rf"|sol[oai]|soltanto|almeno|(?:una|qualche|quella|questa|la prima|ogni) volta|a volte|volendo|magari|forse|eventualmente|da {_MESE}|(?:a|in|per|fino a|entro) {_MESE}|di {_MESE}|in poi|fino a\w*|dopo|se|quando|qualora|in caso|ogni (?:tanto|due|tre|\d)|altern\w+|pari|dispari|tranne|eccetto|salvo|a parte|meta|prim[ei]|ultim[ie])\b")
_PER_FAVORE = re.compile(r"\bse (?:puoi|riesci|si puo|e' possibile|possibile|ce la fai|non ti (?:dispiace|scoccia)|ti va|vuoi)\b")
# tutto si sposta in avanti, o una settimana non si fa: qui non si conta
_SLITTA = re.compile(rf"\b(?:slitt\w+|rimand\w+|rinvi\w+|pausa|ferie|vacanz\w+|malatti\w+|all'estero|una (?:settimana )?si e una (?:settimana )?no|settimane? altern\w+|(?:ogni|una ogni) (?:due|tre|2|3) settimane|(?:una|due|tre|\d) settiman[ae] (?:di (?!gennaio|febbraio|marzo)|in piu|in meno|dopo|prima|libera|vuota|ferm\w)|"
                     rf"(?:salt|ferm|ripet|aggiung|togli|lasci|allung|accorci|stacc|ripos)\w* (?:(?:una|un|un'|altra|la|le|l'|quella|questa|due|tre|\d{{1,2}}|intera|mezza|di|per|{'|'.join(_NUMERI)}|ultima)\s?){{0,3}}settiman[ae]|settiman[ae] (?:\w{{1,9}} ){{0,4}}(?:salt|ferm|ripos|non (?:posso|riesco|ci sono|corro|mi alleno|lo faccio))\w*|(?<!comincio )(?<!comincia )(?<!inizio )(?<!inizia )(?<!parto )(?<!parte )(?:la|nella|quella) settimana (?:del|dal|di {_MESE}|di natale|di pasqua|di carnevale|santa))\b")
_CAMBIA = re.compile(rf"\b(?:scambi\w*|invert\w*|cambi\w*|salt\w*|togli\w*|elimin\w*|aggiung\w*|alterna\w*|raddoppi\w*|dimezz\w*|unisc\w*|accorp\w*|spost\w*|anticip\w*|posticip\w*)\b")
_UN_GIORNO = re.compile(rf"\b{_G}\b(?!\s\d)")
_LE_DATE = re.compile(r"\b(?:dat[ae]|calendario|agenda|che giorn\w+|quali giorni|giorno per giorno|quando)\b")
_RIPOSO = re.compile(r"(?:riposo|rest|niente|-|—|–|/)\W*$")
_PAGINA = re.compile(r"^\W{0,3}(?:pagina|page|foglio:?)\s.{0,40}$")
MASSIMO = 40


def _piano(x) -> str:
    return liscio(re.sub(r"[*_`]", "", str(x if x is not None else "")))


def _bella(d: datetime.date) -> str:
    return f"{GIORNI[d.weekday()]} {d.day} {_MESI[d.month - 1]} {d.year}"


def _in_tabella(righe: list[str]) -> dict[int, list[tuple[int, str]]]:
    """«Settimana | Martedì | Venerdì», e sotto una riga per settimana."""
    fuori, testata = {}, {}
    for r in righe:
        celle = [c.strip() for c in re.split(r"\s?[|\t]\s?", r.strip().strip("|"))]
        if len(celle) < 3:
            continue
        giorni = {k: _QUALE[g] for k, c in enumerate(celle) if (g := _piano(c).strip(" .:")) in _QUALE}
        if len(giorni) >= 2 and 0 not in giorni:
            testata = giorni
        elif testata and (m := re.match(r"\D{0,14}(\d{1,2})\D{0,4}$", celle[0])):
            fuori.setdefault(int(m[1]), []).extend((g, celle[k]) for k, g in testata.items() if k < len(celle) and celle[k] and not _RIPOSO.fullmatch(_piano(celle[k])))
    return fuori


def leggi(testo) -> list[list[tuple[int, str]]]:
    """Per ogni settimana, in fila, [(che giorno della settimana, che cosa)]. [] = non e' un piano cosi', o non si legge tutto."""
    righe, sett, adesso, continua = str(testo or "")[:200_000].splitlines()[:3000], {}, 0, False
    for grezza in righe:
        nuda = " ".join(re.sub(r"[*_`]", "", grezza).split())
        piana = liscio(nuda)
        if not piana or _PAGINA.match(piana):
            continue
        if m := _SETTIMANA.match(piana):
            adesso = int(m["n"] or m["n2"] or 0) or _NUMERI[m["p"]]
            if adesso in sett:
                return []   # due piani nello stesso documento
            sett[adesso], continua = [], False
            continue
        if not adesso:
            continue
        m = _RIGA.match(piana)
        if m and (m["s"] or len(m["g"]) > 3):
            che = nuda[len(nuda) - len(m["che"]):] if len(nuda) == len(piana) else m["che"]
            continua = not _RIPOSO.fullmatch(liscio(che))
            if continua:
                sett[adesso].append((_QUALE[m["g"]], che.strip()))
        elif continua and sett[adesso] and re.match(r"[a-z(]", nuda):   # la riga e' andata a capo
            g, che = sett[adesso][-1]
            sett[adesso][-1] = (g, f"{che} {nuda}"[:300])
        else:
            continua = False
    if not any(sett.values()):
        sett = _in_tabella(righe)
    if not 2 <= len(sett) <= MASSIMO or sorted(sett) != list(range(1, len(sett) + 1)) or not all(sett.values()):
        return []
    return [sorted(sett[n], key=lambda x: x[0]) for n in sorted(sett)]


def _le_date(detto: str, oggi: datetime.date) -> list[dict]:
    """Le date dette dall'utente, con la loro frase. Senza l'anno: la prima che viene (nel giorno della settimana giusto, se l'ha detto)."""
    fuori, prima_di = [], 0
    for m in _DATA.finditer(detto):
        mese, a = _MESI.index(m["m"]) + 1 if m["m"] else int(m["m2"]), m["a"] or m["a2"]
        for anno in [int(a) + (2000 if len(a) == 2 else 0)] if a else [oggi.year, oggi.year + 1]:
            try:
                d = datetime.date(anno, mese, int(m["g"] or m["g2"]))
            except ValueError:
                continue
            if (a or d >= oggi - datetime.timedelta(60)) and (not m["s"] or _QUALE[m["s"]] == d.weekday()):
                inizio = max(detto.rfind(c, 0, m.start()) for c in ".;!?\n") + 1
                sua = inizio if re.fullmatch(r"[\s,/]{0,3}(?:(?:o|oppure|e|ed|e poi)\s)?(?:(?:il|di|del)\s)?", detto[prima_di:m.start()]) else max(inizio, prima_di)   # «la gara è il 7 marzo, ma il 21 febbraio ho un battesimo»: ognuna le sue parole
                prima_di = m.end()
                fine = min((x for c in ".;!?\n" if (x := detto.find(c, m.end())) >= 0), default=len(detto))
                fuori.append({"d": d, "prima": detto[sua:m.start()], "dopo": detto[m.end():min([fine, *(x.start() for x in [_DATA.search(detto, m.end())] if x)])], "frase": detto[inizio:fine].strip()})
                break
        else:
            return []   # «domenica 20 marzo», e il 20 e' sabato: quale dei due, non si sa
    return fuori


def conta(piano: list[list[tuple[int, str]]], chiesto, oggi: datetime.date) -> dict | None:
    """{"righe": [(giorno, che cosa, la settimana, com'era)], "prima": il lunedi' della settimana 1, "da_fare": [le frasi che non ho capito]}. None = non si sa da quando si parte."""
    detto = " ".join(_piano(str(chiesto or "")[:8000].replace("\n", " . ")).split())
    if oggi.weekday() != 6:   # di domenica, «lunedì prossimo» puo' essere domani o fra otto giorni
        luned = oggi + datetime.timedelta(7 - oggi.weekday())
        detto = _LUNEDI.sub(lambda m: f"{m['v']} lunedi {luned.day} {_MESI[luned.month - 1]} {luned.year}", detto)
    date = _le_date(detto, oggi)
    if not piano or not date:
        return None
    quale = next((r for r in _STESSI if r.search(_piano(piano[-1][-1][1]))), None)
    la_fine = [x for x in date if quale and (quale.search(x["prima"]) or re.match(rf"\W{{0,3}}(?:ho|abbiamo|c'e|e'|faccio|corro)\s(?:il |la |l'|un |una |un')?(?:{quale.pattern})", x["dopo"])) and not _PARTE.search(x["prima"])]
    impegni = [x for x in date if x not in la_fine and _IMPEGNO.search(_EVENTO.sub("gara", x["dopo"])) and not _EVENTO.search(x["prima"]) and not _PARTE.search(x["prima"])]
    altre = [x for x in date if x not in impegni]
    inizi = [x for x in altre if _PARTE.search(x["prima"][-60:])]
    if len({x["d"] for x in inizi}) == 1:
        d = inizi[0]["d"]
        if min(g for g, _c in piano[0]) < d.weekday():
            return None   # parte di mercoledi', e il primo e' di martedi'
        prima = d - datetime.timedelta(d.weekday())
    elif not inizi and (la_fine or _FINISCE.search(detto)):
        fini = la_fine or [x for x in altre if _EVENTO.search(x["prima"]) or _FINISCE.search(x["prima"])] or altre
        if len({x["d"] for x in fini}) != 1 or fini[0]["d"].weekday() != piano[-1][-1][0]:
            return None   # la gara e' di sabato, e il piano finisce di domenica: non si sa com'e' spostato
        d = fini[0]["d"]
        prima = d - datetime.timedelta(d.weekday() + 7 * (len(piano) - 1))
    else:
        return None
    da_fare, sempre, una_volta, capite = [], {}, {}, set()
    frasi = [(m.start(), m.end(), " ".join(m[0].split())) for m in re.finditer(r"[^.;!?\n]+", detto)]
    frase = lambda k: next(x for x in frasi if x[0] <= k < x[1])  # noqa: E731
    for m in [*_SPOSTA.finditer(detto), *_SPOSTA_PRIMA.finditer(detto)]:
        g, (inizio, _f, intera) = m.groupdict(), frase(m.start())
        capite.add(inizio)
        if _NON_SPOSTARE.search(detto[max(inizio, m.start() - 40):m.end()]):
            senza = _NON_SPOSTARE.sub(" ", intera)
            if re.search(r"\b(?:ma|bensi|invece|piuttosto|pero)\b", intera) or _SPOSTA.search(senza) or _SPOSTA_PRIMA.search(senza):   # «non spostarlo al mercoledì ma al giovedì», «il venerdì non lo metto, va al giovedì»
                da_fare.append(intera[:160])
            continue
        if _NON_SEMPRE.search(_PER_FAVORE.sub(" ", intera)) or _SLITTA.search(intera):
            da_fare.append(intera[:160])
            continue
        x, y = _QUALE[g.get("da") or g["da2"]], _QUALE[g.get("a") or g["a2"]]
        if x != y and sempre.setdefault(x, y) != y:
            da_fare.append(m[0])
    fissi = {g for s in piano for g, _c in s}
    for m in re.finditer(rf"\b(?:il|di|ogni|i|le|la|del|della)\s(?P<g>{_G})\b(?!\s\d)[^.;!?\n]{{0,60}}", detto):   # «il venerdi' non posso», e non dice dove metterlo
        if (g := _QUALE[m["g"]]) in fissi and g not in sempre and g not in sempre.values() and re.search(r"\b(?:non posso|non riesco|non ci sono|lavoro|tardi|impegn\w+|salt\w+)\b", m[0]):
            da_fare.append(m[0].strip())
    for x in impegni:
        m = _QUI_SI_SPOSTA.search(x["dopo"])
        if m and m["g"]:
            passi = (_QUALE[m["g"]] - x["d"].weekday()) % 7
            una_volta[x["d"]] = x["d"] + datetime.timedelta(passi if passi <= 3 else passi - 7)
        elif m:
            una_volta[x["d"]] = x["d"] + datetime.timedelta(-1 if m["dopo"] == "prima" else 1)
        elif _SALTA.search(x["dopo"]):
            una_volta[x["d"]] = None
        else:
            da_fare.append(x["frase"][:160])
    for inizio, fine, intera in frasi:
        suoi = [x for x in impegni if x["frase"] and x["frase"] in detto[inizio:fine]]
        if _SLITTA.search(intera) and (not suoi or re.search(r"\bslitt|\bpausa|settiman", intera)) or inizio not in capite and not suoi and _CAMBIA.search(intera) and _UN_GIORNO.search(intera) and not _NON_SPOSTARE.search(intera):
            da_fare.append(intera[:160])
    righe = []
    for n, s in enumerate(piano):
        for g, che in s:
            vero = prima + datetime.timedelta(7 * n + g)
            d = prima + datetime.timedelta(7 * n + sempre.get(g, g))
            d = una_volta.get(d, una_volta.get(vero, d)) if g not in sempre else una_volta.get(d, d)
            if d:
                righe.append((d, che, n + 1, vero))
    usati = {prima + datetime.timedelta(7 * n + g) for n, s in enumerate(piano) for g, _c in s} | {r[0] for r in righe}
    da_fare += [x["frase"][:160] for x in impegni if x["d"] not in usati and prima <= x["d"] <= prima + datetime.timedelta(7 * len(piano)) and una_volta.get(x["d"], 0) == 0]
    return {"righe": sorted(righe, key=lambda r: r[0]), "prima": prima, "settimane": len(piano), "da_fare": list(dict.fromkeys(da_fare)), "sempre": sempre, "una_volta": una_volta}


def nota(stato: dict, chiesto, testi: dict, oggi: datetime.date | None = None) -> str:
    """Sotto al documento. "" = non e' un piano a settimane, o non si sa da quando si parte."""
    if stato.get("piano_datato") or not _LE_DATE.search(_piano(str(chiesto or "")[:8000])):
        return ""
    for dove, testo in testi.items():
        if not (piano := leggi(testo)) or not (c := conta(piano, chiesto, oggi or datetime.date.today())):
            continue
        stato["piano_datato"] = c
        fine = c["prima"] + datetime.timedelta(7 * c["settimane"] - 1)
        mosse = [f"quelli di {GIORNI[x]} sono spostati a {GIORNI[y]}" for x, y in c["sempre"].items()] + [f"quello di {_bella(x)} " + (f"e' spostato a {_bella(y)}" if y else "e' saltato") for x, y in c["una_volta"].items()]
        fuori = (f"\n\nCALENDARIO GIA' CONTATO da un programma, da «{re.split(r'[\\/]', str(dove))[-1]}»: la settimana 1 va da {_bella(c['prima'])}, la {c['settimane']} finisce {_bella(fine)}." + (f" Gia' fatto: {'; '.join(mosse)}." if mosse else "")
                 + "\n" + "\n".join(f"- {_bella(d)}: {che} (settimana {n})" for d, che, n, _v in c["righe"])
                 + f"\nSono {len(c['righe'])} righe: usale tutte (se non ne vuole solo una parte), in quest'ordine, con queste date, e non rifare il conto a mente."
                 + (f" Questo invece non l'ho applicato, guardalo tu: {'; '.join(f'«{x}»' for x in c['da_fare'])}. Le righe che cambia spostale tu, e le altre restano cosi'." if c["da_fare"] else ""))
        stato.setdefault("letti_pc", []).append(fuori)
        return fuori
    return ""


# ------------------------------------------------------------------ nella tabella che sta per scrivere
def _chiave(x) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", _piano(x)))


def _tabelle(a: dict) -> list[list]:
    lista = lambda x: x if isinstance(x, list) else []  # noqa: E731
    tt = [f.get("righe") for f in lista(a.get("fogli")) if isinstance(f, dict)] + [a.get("tabella"), a.get("righe")] + [s.get("tabella") for s in lista(a.get("sezioni")) if isinstance(s, dict)]
    return [t for t in tt if isinstance(t, list) and len(t) > 2 and all(isinstance(r, list) for r in t)]


_COL_DATA = re.compile(r"^\s{0,2}(?:(?:lun|mar|mer|gio|ven|sab|dom)[a-z]{0,8}\.?,?\s)?(?:\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?|20\d\d-\d\d-\d\d|\d{1,2}\s[a-z]{3,9}\.?(?:\s20\d\d)?)(?:\s00:00(?::00)?)?\s{0,2}$")


def _come(d: datetime.date, scritta: str) -> str:
    """La data scritta come l'aveva scritta lei: «5/1/2027», «5 gennaio», «martedì 5 gennaio 2027»."""
    piana = _piano(scritta).strip()
    davanti = f"{GIORNI[d.weekday()]} " if re.match(r"[a-z]{3,9}\.?,?\s\d", piana) else ""
    if re.match(r"20\d\d-", piana):
        return d.isoformat()
    if re.search(r"[a-z]{3,9}\.?(?:\s20\d\d)?$", piana):
        return f"{davanti}{d.day} {_MESI[d.month - 1]}" + (f" {d.year}" if re.search(r"20\d\d$", piana) else "")
    return f"{davanti}{d:%d/%m}" + (f"/{d.year}" if re.search(r"\d[/.-]\d{1,2}[/.-]\d{2,4}$", piana) else "")


def _simile(cella, che: str) -> bool:
    """«Ripetute 4x400 m» e «Ripetute, 4 volte 400 metri», «Lungo, 12 km (era il 14)» e «Lungo, 12 km»."""
    a, b = _chiave(cella), _chiave(che)
    na, nb = re.findall(r"\d+", _piano(cella)), re.findall(r"\d+", _piano(che))
    if not nb:   # «Spalle», «Petto»: qui le parole sono tutto
        return bool(a and b) and (f" {b} " in f" {a} " or len(a) > 3 and f" {a} " in f" {b} ")
    return bool(a) and (a == b or na[:len(nb)] == nb and bool({x for x in a.split() if len(x) > 3 and x.isalpha()} & {x for x in b.split() if len(x) > 3}))


def _quando(v) -> datetime.date | None:
    piana = _piano(v)
    try:
        if m := re.match(r"\s?(20\d\d)-(\d\d)-(\d\d)", piana):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := _DATA.search(re.sub(r"(?<=\d)[.-](?=\d)", "/", piana)):
            a = m["a"] or m["a2"]
            return datetime.date(int(a) % 100 + 2000 if a else 2000, _MESI.index(m["m"]) + 1 if m["m"] else int(m["m2"]), int(m["g"] or m["g2"]))
    except ValueError:
        pass
    return None


def _le_colonne(t: list, c: dict) -> tuple[int, int, int | None] | None:
    """(la colonna di che cosa c'e' da fare, quella della data, quella del giorno della settimana)."""
    vere, larga = list({r[1] for r in c["righe"]}), max(map(len, t))
    di = lambda k, righe: [r[k] if k < len(r) else None for r in righe]  # noqa: E731
    quante = [sum(any(_simile(x, v) for v in vere) for x in di(k, t)) for k in range(larga)]
    che = max(range(larga), key=lambda k: quante[k])
    date = [k for k in range(larga) if k != che and sum(bool(_COL_DATA.match(_piano(x))) for x in di(k, t)) >= max(2, quante[che] * 0.8)]
    if quante[che] < 2 or len(date) != 1:
        return None
    corpo = [r for r in t if date[0] < len(r) and _COL_DATA.match(_piano(r[date[0]]))]
    if sum(any(_simile(x, v) for v in vere) for x in di(che, corpo)) < len(corpo) * 0.7:
        return None
    giorno = [k for k in range(larga) if k not in (che, date[0]) and sum(_piano(x).strip(" .") in _QUALE for x in di(k, corpo)) >= len(corpo) * 0.8]
    return che, date[0], giorno[0] if len(giorno) == 1 else None


def _in_fila(righe: list[list], che: int, data: int, c: dict) -> list[tuple[list, tuple]]:
    """Ogni riga con la sua del calendario: la prima con la prima, com'erano nel piano. [] = non tornano. La gara, in fondo, puo' mancare."""
    vere = c["righe"]
    if len(righe) not in (len(vere), len(vere) - 1) or len(righe) < 2:
        return []
    date = [_quando(r[data]) for r in righe]
    modi = [righe] + ([[r for _d, _k, r in sorted((d, k, r) for k, (d, r) in enumerate(zip(date, righe)))]] if all(date) else [])
    for sue in modi:
        for loro in (vere, sorted(vere, key=lambda r: r[3])):   # le mette dov'erano prima di spostarle
            storte = sum(not _simile(r[che] if che < len(r) else "", v[1]) for r, v in zip(sue, loro))
            if not storte or storte == 1 and len(sue) == len(vere) >= 6:   # una detta con altre parole: «Mezza maratona!»
                return list(zip(sue, loro))
    return []


def metti(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, che cosa dire all'AI, il rifiuto): le righe ci sono tutte, e le date sono quelle del programma."""
    c = stato.get("piano_datato")
    if not c or c["da_fare"] or not isinstance(a, dict):
        return a, "", ""
    for t in _tabelle(a):
        if not (q := _le_colonne(t, c)):
            continue
        che, data, giorno = q
        dove = [k for k, r in enumerate(t) if data < len(r) and _COL_DATA.match(_piano(r[data]))]
        nuove = []
        for r, v in _in_fila([t[k] for k in dove], che, data, c):
            d, r = v[0], list(r)
            if (g := _quando(r[data])) is None or (g.month, g.day) != (d.month, d.day) or g.year not in (2000, d.year):
                r[data] = _come(d, str(r[data]))
            if giorno is not None and giorno < len(r) and _QUALE.get(_piano(r[giorno]).strip(" .")) != d.weekday():
                nome = GIORNI[d.weekday()]
                r[giorno] = nome.capitalize() if str(r[giorno]).strip()[:1].isupper() else nome
            nuove.append((d, r))
        if not nuove:
            continue
        if dove[-1] - dove[0] == len(dove) - 1:   # senza titoli in mezzo: in ordine di data
            nuove.sort(key=lambda x: x[0])
        elif [r[che] for _d, r in nuove] != [t[k][che] for k in dove]:
            continue   # coi titoli in mezzo, e in un altro ordine: non si sa dove vanno
        if [r for _d, r in nuove] != [t[k] for k in dove]:
            for k, (_d, r) in zip(dove, nuove):
                t[k] = r
            return a, f" Le date e i giorni li ho messi io, contati dal programma: la prima riga e' {_bella(nuove[0][0])}, l'ultima {_bella(nuove[-1][0])}. Nella risposta usa queste, non quelle che avevi scritto.", ""
    return a, "", ""


def fermo(stato: dict, a) -> str:
    """Nella tabella manca qualche riga del piano. Una volta sola: se la rimanda uguale, parte."""
    c = stato.get("piano_datato")
    if not c or c["da_fare"] or stato.get("piano_detto") or not isinstance(a, dict):
        return ""
    for t in _tabelle(a):
        if not (q := _le_colonne(t, c)):
            continue
        che, data, _giorno = q
        sue = [r for r in t if data < len(r) and _COL_DATA.match(_piano(r[data]))]
        if len(sue) >= len(c["righe"]) or _in_fila(sue, che, data, c):
            continue
        mancano, k = [], 0
        for v in c["righe"]:
            if k < len(sue) and _simile(sue[k][che] if che < len(sue[k]) else "", v[1]):
                k += 1
            else:
                mancano.append(v)
        if k == len(sue):
            stato["piano_detto"] = True
            return f"NON CREATO: nella tabella mancano {len(mancano)} righe del piano su {len(c['righe'])}. Rifai la stessa chiamata con tutte le righe del calendario contato dal programma, con quelle date. Se l'utente ne voleva solo una parte, rimandala uguale."
    return ""


# «parte da martedì 5 gennaio», «la prima uscita è il 12»; non «prima del 5 gennaio», e nemmeno «dieci minuti prima: 3/4 della corsa»
_DA_LI = re.compile(r"\b(?:part(?:e|ono|i|iamo|irai|ira|iranno|endo|enza)|cominci\w*|inizi\w*|(?<!minuti )(?<!ore )(?<!giorni )(?<!ora )prim[oa](?!\W{0,3}(?:(?:di|del|dello|dell|della|dei|degli|delle|che|d|possibile|o poi)\b|[:;,(]))|settimana 1)\b(?P<poi>[^.;:!?\n]{0,40})$")
_NON_DEL_PIANO = re.compile(r"\b(?:visit\w+|certificat\w+|iscri\w+|prenot\w+|pag\w+|entro|ricord\w+|appuntament\w+|prima (?:di|del\w*|dei|che)|riscaldament\w+|compr\w+|vacanz\w+|ferie|scuola|lavoro|saldi)\b")


def manca(stato: dict, risposta) -> str:
    """«Le date partono da martedì 5 gennaio», e il piano comincia il 26. Una volta sola."""
    c = stato.get("piano_datato")
    if not c or c["da_fare"] or stato.get("piano_risposto") or not isinstance(risposta, str):
        return ""
    piana, prima = _piano(risposta[:20_000]), c["righe"][0][0]
    buone = {(x.month, x.day) for x in (c["prima"], *(r[0] for r in c["righe"]), *(r[3] for r in c["righe"]))}
    for m in _DATA.finditer(piana):
        mese = _MESI.index(m["m"]) + 1 if m["m"] else int(m["m2"])
        da = max(piana.rfind(x, max(0, m.start() - 160), m.start()) for x in ".;!?\n") + 1 or max(0, m.start() - 160)
        davanti = piana[da:m.start()]
        if not 1 <= mese <= 12 or not (li := _DA_LI.search(davanti[-80:])) or _DATA.search(li["poi"]) or _NON_DEL_PIANO.search(davanti) or m["g2"] and not m["a2"] and re.match(r"\s(?:d[ie]l?\w{0,3}|minut\w|or[ae]|km|serie|volte)\b", piana[m.end():m.end() + 12]):
            continue
        if (mese, int(m["g"] or m["g2"])) not in buone:
            stato["piano_risposto"] = True
            return f"dici che comincia «{m[0]}», ma il piano contato dal programma comincia {_bella(prima)} e finisce {_bella(c['righe'][-1][0])}. Controlla che nel file le date siano quelle del calendario contato, e ridai la risposta per intero con le date giuste"
    return ""
