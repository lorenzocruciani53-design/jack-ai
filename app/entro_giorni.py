"""«Entro che giorno li devo avvisare?», e nella polizza c'è scritto «entro 5 giorni da quando è successo, il giorno stesso non si conta» (1/1/2027, con un'AI vera).

Il tubo si è rotto martedì 29 dicembre: la risposta diceva «entro lunedì 4 gennaio, 5 giorni contando da mercoledì 30». È domenica 3. Chi si fida perde i soldi. Qui il conto lo fa un programma:
- nota():  sotto al documento letto, ogni «entro N giorni» contato da ogni giorno detto dall'utente;
- manca(): la risposta dice «entro il…», e il giorno non è uno di quelli contati.
Si conta come si fa per legge: il giorno del fatto no, l'ultimo sì. I giorni lavorativi saltano sabati, domeniche e feste.
In una frase i termini possono essere due («entro 3 giorni in caso di furto ed entro 5 negli altri casi»): si contano tutti, e quale vale lo sceglie l'AI. Una risposta torna indietro solo quando la sua data non viene da nessun termine, non è scritta nel documento e non è un consiglio. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from .programmino import festivo
from .quale_riga import liscio

_CHIEDE = re.compile(r"\b(?:entro (?:quando|che|quale|quanti|quanto)|fino a (?:quando|che giorno)|per quando|(?:quanto|che) tempo (?:ho|abbiamo|mi resta|ci resta|c'e')|(?:sono|siamo|faccio|facciamo|arrivo) (?:ancora )?in tempo|quando scad\w+|che giorno scad\w+|quanti giorni (?:ho|abbiamo|mi restano|ci sono)|ultimo giorno|(?:che|quali) (?:sono le )?(?:scadenz\w|termini)|scadenze (?:\w+ ){0,2}?(?:del|dell[ao']|dei|degli|delle|dal|dall[ao']|dai|dalle|in|nel|nella|scritt\w)\b|(?:giorn[oi]|dat[ae]|termin[ei]) entro (?:cui|il quale|i quali|le quali|la quale)|termini (?:scritt\w|di (?:consegna|presentazione|pagamento|legge)|per|che (?:trovi|ci sono|dice))|by when|deadline|how (?:long|many days) do i have)\b")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_SETTIMANA = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_DATA = re.compile(rf"(?:\b({'|'.join(_SETTIMANA)})\s)?(?<![\d/.,:])(\d{{1,2}})[°º]?(?:\s({'|'.join(_MESI)})(?:\s(?:del\s)?((?:19|20)\d\d))?|[/.-](\d{{1,2}})(?:[/.-]((?:19|20)?\d\d))?)(?![\d])")
_IERI = ((re.compile(r"\b(?:l'altro ieri|ieri l'altro|avantieri|altroieri)\b"), 2), (re.compile(r"(?<!altro )(?<!avant)\bieri\b(?! l'altro)"), 1), (re.compile(r"\b(?:stamattina|stamani|stanotte|poco fa|oggi (?:pomeriggio|mattina))\b"), 0))
# «entro 5 giorni da quando», «entro e non oltre 30 giorni dal ricevimento», «nei 10 giorni successivi», «hai 14 giorni di tempo», «entro quattordici (14) giorni»; «almeno» solo all'indietro: «almeno 90 giorni prima della scadenza»
_QUANTI, _UNITA = r"(\d{1,3})(?:\s?\(\s?\d{1,3}\s?\))?", r"(giorn[oi]|gg|settiman[ae]|mes[ei]|days?|weeks?|months?|or[ae]|hours?)\b"
_REGOLA = re.compile(rf"\b(entro(?: e non oltre)?|non oltre|nei|nelle|per|hai|ha|avete|avra'|massimo|al massimo|within|dopo|almeno|non meno di)\s(?:(?:il termine|un termine|massimo|altr[ie]|i|le|gli|di|primi|prime)\s){{0,3}}{_QUANTI}\s{_UNITA}")
# Gli altri termini della stessa frase: «ed entro 5 negli altri casi», «40 per i conguagli», «5 giorni per gli altri danni», «al Prefetto entro 60»; non «(commi 2, 3 e 4)»
_ALTRO = re.compile(rf"(?:\b(?:entro|ed?|o|oppure|mentre|invece)|,|:)\s{_QUANTI}(?:\s{_UNITA}|(?=\s(?:per|negli|nei|nelle|in caso|in tutti|se|quando)\b)|(?<=entro \d)(?=\s?[,)]|\s?$)|(?<=entro \d\d)(?=\s?[,)]|\s?$))")
_OGNI = re.compile(rf"(?<![\d.,/]){_QUANTI}\s{_UNITA}")
_LAVORATIVI = re.compile(r"\b(?:lavorativ[oi]|feriali|working|business)\b")
_DA = re.compile(r"\b(?:da(?:l|lla|ll'|i|gli|lle|llo)?\b|dopo|successiv\w+|seguent\w+|di tempo|from|of|after|in caso|ne[li] cas[oi]|altri casi|data fattura|fine mese)")
_INDIETRO = re.compile(r"^\s(?:(?:lavorativi|feriali|consecutivi|di calendario|interi|liberi)\s)?(?:prima\b(?! o\b)|di (?:preavviso|anticipo)\b)")
_FINE_MESE = re.compile(r"\bfine mese\b")
_FINE_MESE_E_POI = re.compile(r"\bfine mese\W{0,3}(?:\+|piu'|e \d|del mese|del \w+ mese|\d)|\bprima o dopo\b|\bdel mese successivo\b")
_DA_CHE_SCADE = re.compile(r"\b(?:dalla|dal) (?:\w+ )?(?:scadenza|termine|fine|cessazione)\b")
_IL_GIORNO_DEL = r"(?:stesso|in cui|del(?:l[ao'])?\s?(?:fatto|sinistro|evento|incidente|consegna|ricevimento|notifica|acquisto|firma|partenza|arrivo)\b)"
_CONTA_LO_STESSO = re.compile(rf"\b(?:compreso|incluso|contando) (?:anche )?(?:il giorno|quello) {_IL_GIORNO_DEL}|\bil giorno {_IL_GIORNO_DEL}[^.\n]{{0,40}}\b(?:si conta|conta|compreso|incluso)\b(?! (?:nel|nei|in|per)\b)")
_FORSE_LO_STESSO = re.compile(r"\b(?:compreso|incluso) (?:il giorno|quello)\b|\bil giorno (?:stesso|in cui)\b[^.\n]{0,40}\b(?:si conta|conta|compreso|incluso)\b")
_NON_LO_STESSO = re.compile(r"\bnon (?:si |va |viene )?cont\w+|\besclus[oa]\b")
# «Me ne sono accorto il giorno dopo», «lunedì scorso»: un giorno detto cosi' non si legge, e potrebbe essere quello da cui si parte
_ALTRA_PARTENZA = re.compile(rf"\b(?:il giorno (?:dopo|seguente|successivo)|l'indomani|\d{{1,2}} (?:giorn[oi]|settiman[ae]) (?:dopo|prima|fa)|(?:una|la) settimana (?:fa|scorsa|dopo)|(?:{'|'.join(_SETTIMANA)})(?! \d))\b")
_NON_E_UN_GIORNO = re.compile(r"(?:\b(?:alle|ore|dalle|le|euro)|€)\s?$")
_NON_E_UN_GIORNO_DOPO = re.compile(r"\s?(?:€|%|(?:euro|kg|km|metri|mq|ore|litri)\b)")
MASSIMO = 60


def chiede(chiesto) -> bool:
    return bool(_CHIEDE.search(_piano(chiesto)))


def _piano(t) -> str:
    from .mai_detto import _in_cifre
    return re.sub(" {2,}", " ", liscio(_in_cifre(str(t or "")[:60_000])).replace("’", "'"))


def _quale(m: re.Match, oggi: datetime.date) -> datetime.date | None:
    """Il giorno trovato da _DATA: senza l'anno, quello piu' vicino a oggi."""
    mese, anno, scelte = _MESI.index(m[3]) + 1 if m[3] else int(m[5]), m[4] or m[6], []
    for a in [int(anno) + (2000 if len(anno) == 2 else 0)] if anno else [oggi.year, oggi.year - 1, oggi.year + 1]:
        try:
            scelte.append(datetime.date(a, mese, int(m[2])))
        except ValueError:
            continue
    giuste = [d for d in scelte if not m[1] or d.weekday() == _SETTIMANA.index(m[1])] or scelte
    return min(giuste, key=lambda d: abs((d - oggi).days)) if giuste else None


def date_dette(chiesto, oggi: datetime.date) -> list[datetime.date]:
    """I giorni detti dall'utente. Senza l'anno e' quello piu' vicino: «il 29 dicembre», detto il primo gennaio, era tre giorni fa."""
    fuori, piano = [], _piano(chiesto)
    for m in _DATA.finditer(piano):
        if "." in m[0] and not m[6] and (_NON_E_UN_GIORNO.search(piano[max(0, m.start() - 8):m.start()]) or _NON_E_UN_GIORNO_DOPO.match(piano, m.end())):
            continue   # «alle 8.10», «10.5 euro»
        if d := _quale(m, oggi):
            fuori.append(d)
    fuori += [oggi - datetime.timedelta(k) for r, k in _IERI if r.search(piano)]
    return list(dict.fromkeys(d for d in fuori if abs((d - oggi).days) <= 800))[:4]


def _che(unita: str) -> str:
    return {"g": "giorni", "d": "giorni", "s": "settimane", "w": "settimane", "m": "mesi", "o": "ore", "h": "ore"}[unita[0]]


def _frasi(testo) -> list[tuple[str, str]]:
    """[(la frase com'e' scritta, la stessa coi numeri in cifre)], solo quelle che parlano di giorni, settimane, mesi o ore."""
    fuori = []
    for riga in re.split(r"\n+", str(testo or "")[:400_000])[:6000]:
        if re.search(r"(?i)giorn|\bgg\b|settiman|mes[ei]|\bor[ae]\b|day|week|month|hour", riga):
            fuori += [(x, _piano(x)) for x in re.split(r"(?<=[^\d])[.;](?=\s|$)", re.sub(r"(?i)\bgg\.", "gg", riga[:20_000]))[:400] if re.search(r"\d|[a-z]{3}", x)]
    return fuori[:4000]


def _termini(piano: str) -> list[dict]:
    """Tutti i termini di una frase: «entro 3 giorni dal fatto in caso di furto ed entro 5 negli altri casi» sono due."""
    primi = {m.start(2): (m.end(), m[2], m[3], m[1]) for m in _REGOLA.finditer(piano)}
    if not primi:
        return []
    trovati = {**{m.start(1): (m.end(), m[1], m[2], "") for m in _ALTRO.finditer(piano) if m.start(1) > min(primi)}, **primi}
    fuori, unita, inizi = [], "", sorted(trovati)
    for k, dopo in zip(inizi[:40], [*inizi[1:], len(piano)]):
        fine, quanti, sua, davanti = trovati[k]
        unita, resto = sua or unita, piano[fine:min(dopo, fine + 140)]
        indietro = bool(_INDIETRO.search(resto))
        if 0 < int(quanti) <= 400 and (indietro or davanti not in ("almeno", "non meno di")):
            fuori.append({"quanti": int(quanti), "che": _che(unita), "lavorativi": bool(_LAVORATIVI.search(resto)), "indietro": indietro, "fine_mese": bool(_FINE_MESE.search(resto)), "resto": resto})
    return fuori


def regole(testo) -> list[dict]:
    """I termini scritti in un documento, ognuno con la sua frase. «forse» = non si sa da che parte contare: «60 giorni dalla scadenza», «fine mese + 10»."""
    fuori = []
    for scritta, piano in _frasi(testo):
        termini = [x for x in _termini(piano) if x["che"] != "ore"]
        if any(_DA.search(x["resto"]) or x["lavorativi"] or x["indietro"] for x in termini):
            fuori += [{**x, "frase": " ".join(scritta.split())[:200], "insieme": len(termini) > 1, "dalla_scadenza": bool(_DA_CHE_SCADE.search(x["resto"])), "forse": bool(_FINE_MESE_E_POI.search(x["resto"]))} for x in termini]
        if len(fuori) >= MASSIMO:
            break
    return fuori


def _anche_buone(testo, date: list[datetime.date]) -> set[datetime.date]:
    """I giorni a cui si arriva con QUALUNQUE numero di giorni, mesi o ore scritto nel documento, in avanti e all'indietro: una risposta che dice uno di questi ha scelto un altro termine, e non ha sbagliato il conto."""
    numeri = {(int(m[1]), _che(m[2]), lav) for _x, piano in _frasi(testo) if not _FINE_MESE.search(piano) or _FINE_MESE_E_POI.search(piano) for m in _OGNI.finditer(piano) for lav in {False, bool(_LAVORATIVI.search(piano))} if 0 < int(m[1]) <= 400}
    numeri = {((n + 23) // 24, "giorni", lav) if che == "ore" else (n, che, lav) for n, che, lav in sorted(numeri)[:200]}
    fuori = {arriva(da, verso * n, che, lav) for da in date for n, che, lav in numeri for verso in (1, -1)}
    return fuori | {d - datetime.timedelta(1) for d in fuori} if _FORSE_LO_STESSO.search(liscio(testo)) and not _NON_LO_STESSO.search(liscio(testo)) else fuori


def _fine_del_mese(d: datetime.date) -> datetime.date:
    return (d.replace(day=28) + datetime.timedelta(4)).replace(day=1) - datetime.timedelta(1)


def arriva(da: datetime.date, quanti: int, che: str, lavorativi: bool) -> datetime.date:
    """Il giorno a cui si arriva; con quanti < 0 si conta all'indietro."""
    if che == "mesi":
        import calendar
        k = da.year * 12 + da.month - 1 + quanti
        return datetime.date(k // 12, k % 12 + 1, min(da.day, calendar.monthrange(k // 12, k % 12 + 1)[1]))
    passo = 1 if quanti > 0 else -1
    if not lavorativi:
        return da + datetime.timedelta(quanti * (7 if che == "settimane" else 1))
    d, quanti = da, abs(quanti)
    while quanti:
        d += datetime.timedelta(passo)
        quanti -= d.weekday() < 5 and not festivo(d)
    return d


def _bella(d: datetime.date) -> str:
    return f"{('lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica')[d.weekday()]} {d.day} {_MESI[d.month - 1]} {d.year}"


def nota(stato: dict, chiesto, testi: dict, oggi: datetime.date | None = None) -> str:
    """Sotto al documento. "" = non chiede entro quando, o non c'e' nessuna regola coi giorni."""
    oggi = oggi or datetime.date.today()
    if not chiede(chiesto) or not (date := date_dette(chiesto, oggi)):
        return ""
    stato["entro_chiesto"] = str(chiesto or "")[:20_000]
    righe, contati, buone = [], stato.setdefault("entro_contati", []), stato.setdefault("entro_buone", set())
    stato.setdefault("entro_testi", {}).update(testi)
    for dove, testo in testi.items():
        piano = liscio(str(testo or "")[:400_000])
        stesso = (x := _CONTA_LO_STESSO.search(piano)) and not _NON_LO_STESSO.search(piano)
        trovate = regole(testo)
        if trovate:
            buone |= _anche_buone(testo, [d - datetime.timedelta(1) for d in date] if stesso else date)
        for r in trovate:
            for da in date:
                if r["forse"] or r["dalla_scadenza"] and da > oggi and not r["indietro"] or r["indietro"] and da < oggi and len(date) > 1:
                    continue
                fine = arriva(da - datetime.timedelta(1) if stesso and not r["indietro"] else da, -r["quanti"] if r["indietro"] else r["quanti"], r["che"], r["lavorativi"])
                if r["fine_mese"]:
                    buone.add(arriva(_fine_del_mese(da), r["quanti"], r["che"], r["lavorativi"]))   # c'e' chi va prima a fine mese, e poi conta
                    fine = _fine_del_mese(fine)
                if r["che"] == "mesi" and da == _fine_del_mese(da):
                    buone.add(_fine_del_mese(fine))   # tre mesi prima del 30 giugno: il 30 marzo, e c'e' chi dice il 31
                if (da, fine) not in [(c["da"], c["fine"]) for c in contati]:
                    contati.append({"da": da, "fine": fine, "quanti": r["quanti"], "che": r["che"], "frase": r["frase"], "indietro": r["indietro"]})
                    righe.append(_detta(r, str(dove), da, fine, (fine - oggi).days, bool(stesso)))
    if not righe:
        return ""
    fuori = "\n\nGIORNI GIA' CONTATI da un programma, coi giorni detti dall'utente (il giorno in cui si parte non conta, l'ultimo si'):\n" + "\n".join(righe[:12]) + "\nUsa quello che riguarda la sua domanda, e non rifare il conto a mente."
    stato.setdefault("letti_pc", []).append(fuori)
    return fuori


def _detta(r: dict, dove: str, da: datetime.date, fine: datetime.date, resta: int, stesso: bool) -> str:
    """La riga della nota: il termine, da dove si parte, dove si arriva."""
    come = (f", coi {r['quanti']} {r['che']}" if r["insieme"] else "") + (f", contando all'indietro da {_bella(da)}" if r["indietro"] else f", se si parte da {_bella(da)}") + (" (che conta anche lui, c'e' scritto)" if stesso and not r["indietro"] else "") + (" e poi si va a fine mese" if r["fine_mese"] else "")
    quando = f", fra {resta} giorn{'o' if resta == 1 else 'i'}" if resta > 0 else ", ed e' oggi" if not resta else f", ed e' gia' passato da {-resta} giorn{'o' if resta == -1 else 'i'}"
    return f"- «{r['frase']}» («{re.split(r'[\\/]', dove)[-1]}»){come}: l'ultimo giorno e' {_bella(fine)}{quando}"


_ENTRO = re.compile(r"\b(?:entro|non oltre|fino a|l'ultimo giorno (?:utile )?(?:e'|per \w+ e')|scade|scadenza:?|by)\s(?:(?:e non oltre|il|l'|al|di|il giorno|la sera di|la mezzanotte di)\s?){0,3}$")


_CONSIGLIO = re.compile(r"\b(?:convien\w+|consigli\w+|meglio|prudent\w+|sicur\w+|tranquill\w+|comod\w+|magari|prima possibile|rischi\w*|cerca di|prova a|anticip\w+)\b")
_SLITTA = re.compile(r"\b(?:slitt\w+|prorog\w+|festiv\w+|primo giorno (?:utile|lavorativo|feriale|non festivo)|si sposta|passa a)\b")


def _nella_frase(piano: str, m: re.Match) -> str:
    """Le parole attorno a quella data, nella stessa frase."""
    return piano[max(0, m.start() - 160):m.start()].rsplit(". ", 1)[-1] + " " + piano[m.end():m.end() + 100].split(". ", 1)[0]


def _dopo_la_festa(d: datetime.date) -> datetime.date:
    """Il primo giorno lavorativo, se quello e' un sabato, una domenica o una festa."""
    while d.weekday() > 4 or festivo(d):
        d += datetime.timedelta(1)
    return d


def _scritta(stato: dict, d: datetime.date) -> bool:
    """Quel giorno e' scritto in un documento: e' un'altra scadenza, e non un conto sbagliato."""
    for testo in {**(stato.get("documenti_letti") or {}), **(stato.get("entro_testi") or {})}.values():
        if any(_quale(m, d) == d for m in _DATA.finditer(liscio(str(testo or "")[:400_000]))):
            return True
    return False


def manca(stato: dict, risposta) -> str:
    """«Entro lunedì 4 gennaio», e contando si arriva a domenica 3. Una volta sola. Se nella risposta c'e' gia' uno dei giorni contati, o non si sa da quando si parte, va bene cosi'."""
    contati = stato.get("entro_contati") or []
    if not contati or stato.get("entro_detto") or not isinstance(risposta, str):
        return ""
    piano, giuste = _piano(re.sub(r"[*_`]", "", risposta[:20_000])), {c["fine"] for c in contati}
    dette = [(m, d) for m in _DATA.finditer(piano) if (d := _quale(m, contati[0]["fine"]))]
    if any(d in giuste for _m, d in dette) or _ALTRA_PARTENZA.search(_piano(stato.get("entro_chiesto"))):
        return ""
    for m, d in dette:
        if d in (stato.get("entro_buone") or ()) or not _ENTRO.search(piano[max(0, m.start() - 60):m.start()]):
            continue
        vicini = [c for c in contati if abs((d - c["fine"]).days) <= 4 and (d > c["fine"] or not c.get("indietro"))]   # «90 giorni prima»: un giorno d'anticipo non fa danni
        frase = _nella_frase(piano, m)
        if not vicini or all(d < c["fine"] for c in vicini) and _CONSIGLIO.search(frase) or _SLITTA.search(frase) and any(d == _dopo_la_festa(c["fine"]) for c in vicini) or _scritta(stato, d):
            continue
        stato["entro_detto"] = True
        if len({c["fine"] for c in vicini}) == 1:
            c = vicini[0]
            return f"dici «entro {m[0]}», ma «{c['frase']}», partendo da {_bella(c['da'])}, l'ultimo giorno e' {_bella(c['fine'])}: l'ha contato un programma. Ridai la risposta per intero con la data giusta"
        return f"dici «entro {m[0]}», ma contando viene un altro giorno: " + "; ".join(f"{c['quanti']} {c['che']} da {_bella(c['da'])}, l'ultimo e' {_bella(c['fine'])}" for c in vicini[:6]) + f" («{vicini[0]['frase']}»): li ha contati un programma. Scegli quello che riguarda la sua domanda, e ridai la risposta per intero con la data giusta"
    return ""
