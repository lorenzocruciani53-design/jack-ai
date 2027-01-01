"""«Il programma giorno per giorno, con gli orari e i codici di prenotazione» (26/12/2026).

Provando Jack con un'AI vera: sette prenotazioni lette bene, e il programma e' uscito diviso per tipo (voli, casa, parcheggio, cena…), col 18 marzo prima del 15, senza il codice della casa e senza il volo di ritorno.
Che cosa succede in ogni giorno sta scritto nei documenti, e a metterlo in fila ci arriva un programma:
- nota():   sotto ai documenti letti, i giorni gia' in ordine: l'ora, che cosa, il codice, e da quale documento;
- in_fila(): il documento che sta per scrivere non e' in ordine, o gli manca un giorno o un codice: ci si ferma una volta, coi giorni davanti.
Solo per chi ha chiesto un programma, un itinerario, le cose giorno per giorno. Solo regole. Sta sul server."""
from __future__ import annotations

import datetime
import re

from . import nessuno_fuori, numeri_in_ordine

_I = re.IGNORECASE
_VUOLE = re.compile(r"\bgiorno (?:per|dopo) giorno\b|\bgiornata per giornata\b|\bitinerari\w*|\b(?:un|il|col|del|uno col) programma (?:del(?:la|l['’])?|dei|di viaggio|per (?:il|la|i)|con gli orari|con le ore|delle giornate)\b|\bscaletta\b|\bday[- ](?:by|after)[- ]day\b|\bitinerary\b|"
                    r"\bschedule (?:of|for) (?:the|our|my) (?:trip|days?|week|holiday)\b|\btag für tag\b|\breiseplan\b|\btagesplan\b|\bjour (?:par|après) jour\b|\bitinéraire\b|\bd[ií]a (?:a|por|tras) d[ií]a\b|\broteiro\b", _I)
_CODICI = re.compile(r"\bcodic[ei]\b|\bcodes?\b|\bpnr\b|\b(?:numer[oi]|riferiment[oi]) (?:di |della )?prenotazion|\bbooking (?:ref\w*|numbers?)\b|\breference numbers?\b|\bc[oó]digos?\b|\bbuchungs(?:codes?|nummern?)\b|\bnum[eé]ros? de r[eé]servation\b|\blocalizador", _I)
_UN_CODICE = re.compile(r"\b(?i:codice(?: (?:(?:di|della|della tua|della vostra|della sua) )?prenotazione)?|cod\.|pnr|(?:numero |n\. ?)(?:di )?prenotazione|prenotazione n\.|booking (?:code|ref(?:erence)?|number)|reference(?: number)?|confirmation (?:code|number)|buchungs(?:code|nummer)|"
                        r"num[eé]ro de r[eé]servation|r[eé]f[eé]rence|localizador|c[oó]digo(?: de reserva)?)[ \t]{0,2}[:.#°º]{0,2}[ \t]{0,2}((?=[A-Z0-9/-]{0,20}\d)[A-Z0-9][A-Z0-9/-]{3,20})\b")
_GIORNI = {"it": ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"), "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")}
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_FOGLI = (".xlsx", ".xls", ".xlsm", ".ods", ".csv", ".tsv")


def vuole(chiesto) -> bool:
    return isinstance(chiesto, str) and bool(_VUOLE.search(chiesto[:6000]))


def _corto(d: str) -> str:
    return re.split(r"[\\/]", str(d))[-1]


def _bella(g: datetime.date) -> str:
    return f"{_GIORNI['it'][g.weekday()]} {g.day} {_MESI[g.month - 1]} {g.year}"


def _righe(testo: str) -> list[str]:
    righe = [" ".join(r.split()) for r in str(testo).splitlines()[:300]]
    return [r for r in righe if r and not r.startswith("[letto dall'immagine")]


def eventi(stato: dict, oggi: datetime.date | None = None) -> dict[datetime.date, list[dict]]:
    """Che cosa c'e' in ogni giorno, dai documenti letti: {giorno: [{"ora", "doc", "titolo", "testo", "codice"}]}, in ordine d'ora."""
    oggi, fuori = oggi or datetime.date.today(), {}
    letti = [(d, str(t)) for d, t in (stato.get("documenti_letti") or {}).items() if str(t).strip() and not str(d).lower().endswith(_FOGLI)][:24]
    for dove, testo in letti:
        righe = _righe(testo)
        if not righe:
            continue
        codice, visti = m[1] if (m := _UN_CODICE.search(testo)) else "", set()
        titolo = next((r for r in righe[:3] if not numeri_in_ordine._date(r, oggi)), _corto(dove))[:70]
        for i, riga in enumerate(righe):
            for da, g, _fine in numeri_in_ordine._date(riga, oggi):
                if g in visti or numeri_in_ordine._NON_CONTA.search(riga[:da]):
                    continue
                visti.add(g)
                sotto = righe[i + 1][:100] if i + 1 < len(righe) and numeri_in_ordine._UN_ORA.search(righe[i + 1]) and not numeri_in_ordine._date(righe[i + 1], oggi) else ""
                fuori.setdefault(g, []).append({"ora": numeri_in_ordine.ora_di(testo, g, oggi), "doc": _corto(dove), "titolo": titolo, "testo": riga[:120] + (f"; {sotto}" if sotto else ""), "codice": codice})
    for lista in fuori.values():
        lista.sort(key=lambda e: e["ora"] or (24, 0))
    return dict(sorted(fuori.items()))


_MESE = re.compile(r"\b(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b", _I)


def del_viaggio(giorni: dict[datetime.date, list[dict]], chiesto) -> tuple[dict, list[str]]:
    """(i giorni di questo viaggio, i documenti che sono di un altro). «Un viaggio ad aprile», e nella cartella c'era anche l'albergo di giugno di un'altra persona: il controllo diceva «mancano il 3 e il 5 giugno», e Jack li ha aggiunti (1/1/2027)."""
    gruppi: list[list[datetime.date]] = []
    for g in giorni:   # sono gia' in ordine
        if gruppi and (g - gruppi[-1][-1]).days <= 10:
            gruppi[-1].append(g)
        else:
            gruppi.append([g])
    if len(gruppi) < 2:
        return giorni, []
    carte = [{e["doc"] for g in x for e in giorni[g]} for x in gruppi]
    mesi = {_MESI.index(m[1].lower()) + 1 for m in _MESE.finditer(str(chiesto or "")[:6000])}
    buoni = [i for i, x in enumerate(gruppi) if mesi & {g.month for g in x}]
    if not buoni:   # il mese non l'ha detto: vale il gruppo che ha quasi tutte le carte
        grosso = max(range(len(gruppi)), key=lambda i: len(carte[i]))
        buoni = [grosso] if len(carte[grosso]) >= 3 and all(len(c) == 1 for i, c in enumerate(carte) if i != grosso) else []
    if not buoni or len(buoni) == len(gruppi):
        return giorni, []
    suoi = set().union(*(carte[i] for i in buoni))
    fuori = {g: lista for i in buoni for g in gruppi[i] if (lista := giorni[g])}
    return dict(sorted(fuori.items())), sorted(set().union(*carte) - suoi)


def _detto(giorni: dict, codici: bool = True) -> str:
    righe = []
    for g, lista in list(giorni.items())[:20]:
        righe.append(f"{_bella(g)}:")
        for e in lista[:12]:
            cosa = e["testo"] if e["titolo"] == e["testo"][:len(e["titolo"])] else f"{e['titolo']} - {e['testo']}"
            righe.append(f"- {'ore %d:%02d' % e['ora'] if e['ora'] else 'senza ora'}: {cosa}" + (f" [codice {e['codice']}]" if codici and e["codice"] and e["codice"] not in cosa else "") + f" («{e['doc']}»)")
    return "\n".join(righe)


# «L'ultimo giorno la camera si lascia entro le 10:30»: un'ora che conta, e nel foglio per i genitori non c'era (1/1/2027)
_ENTRO = re.compile(r"\b(?:entro|non oltre|fino a|prima delle|al più tardi|ritrovo|appuntamento|presentarsi|presentatevi|check-?(?:in|out)|imbarc\w+|si lascia|va lasciat\w|liberare|riconsegn\w+|ultim[oa] (?:corsa|bus|ingresso|traghetto)|no later than|by|before|meeting point)\b", _I)
_NON_E_DEL_GIORNO = re.compile(r"\b(?:cancell|disdett|disdir|rimbors|annull|modific|pagament|pagar|pagat|saldo|caparr|acconto|chiamar|chiamat|telefon|numero verde|assistenza|refund|cancel|payment)\w*", _I)


_LE_VENTI = re.compile(r"\b(?:entro|oltre|prima del|fino al|tardi)\s?le ([01]?\d|2[0-3])\b(?![.,:/h]\d)(?! (?:person\w|ore|pagin\w|euro|copie|parole|righe|unità|iscri\w+|adesion\w)\b)", _I)   # «entro le 20», non «entro le 20 persone»


def _ore_di(testo: str) -> set[str]:
    return {f"{h}:{m:02d}" for h, m in ((int(x[1] or x[3]), int(x[2] or 0)) for x in numeri_in_ordine._UN_ORA.finditer(testo))} | {f"{int(x[1])}:00" for x in _LE_VENTI.finditer(testo)}


def da_rispettare(stato: dict, giorni: dict) -> list[tuple[str, str, set[str]]]:
    """Le righe con un'ora entro cui fare una cosa, nei documenti di questo viaggio: (riga, documento, ore)."""
    suoi, fuori = {e["doc"] for lista in giorni.values() for e in lista}, []
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        if _corto(dove) not in suoi or str(dove).lower().endswith(_FOGLI):
            continue
        for r in _righe(testo)[:120]:
            for p in re.split(r"(?<=[.;!])\s+(?=[A-ZÀ-Ý])", r[:600]):
                if (trovata := _ENTRO.search(p)) and not _NON_E_DEL_GIORNO.search(p) and (ore := _ore_di(p[trovata.start():])):
                    fuori.append((p[:160].rstrip(" ."), _corto(dove), ore))
    return fuori[:20]


def nota(stato: dict, chiesto) -> str:
    """Sotto ai documenti appena letti. "" = non l'ha chiesto, o i giorni sono pochi."""
    quanti = len(stato.get("documenti_letti") or {})
    if not vuole(chiesto) or stato.get("giorni_dati") == quanti:   # gli stessi di prima
        return ""
    giorni, altri = del_viaggio(eventi(stato), chiesto)
    if len(giorni) < 2 or sum(map(len, giorni.values())) < 3:
        return ""
    stato["giorni_dati"] = quanti
    fuori = f"\nNON SONO DI QUESTO VIAGGIO, le date sono lontane: {', '.join(f'«{d}»' for d in altri[:8])}. Nel programma non ci vanno; nella risposta di' in una riga che le hai lasciate fuori." if altri else ""
    return ("\n\nGIORNO PER GIORNO, gia' in ordine (l'ha fatto l'app coi documenti letti):\n" + _detto(giorni) + "\nPer il programma usa questi: un titolo per ogni giorno, e sotto le ore, che cosa" + (" e i codici." if _CODICI.search(str(chiesto)) else ".")
            + ("\nE QUESTE ORE, ognuna nel suo giorno: " + "; ".join(f"«{r}» ({d})" for r, d, _o in entro[:10]) + "." if (entro := da_rispettare(stato, giorni)) else "") + fuori)


def _sezioni(a: dict) -> list[dict]:
    s = a.get("sezioni") if isinstance(a.get("sezioni"), list) else a.get("diapositive") if isinstance(a.get("diapositive"), list) else []
    return [x for x in s if isinstance(x, dict)]


def _dette(a: dict, testo: str, oggi: datetime.date) -> list[datetime.date]:
    """I giorni nell'ordine in cui il documento li racconta: dai titoli, o dall'inizio delle righe, o dalla prima data di ogni sezione. [] = non si capisce."""
    prima = lambda t: next((g for _da, g, _f in numeri_in_ordine._date(" ".join(str(t).split()), oggi)), None)  # noqa: E731
    titoli = [g for s in _sezioni(a) if (g := prima(s.get("titolo") or ""))]
    if len(titoli) > 1:
        return titoli
    inizio = [g for r in testo.splitlines()[:600] for da, g, _f in numeri_in_ordine._date(" ".join(r.split()), oggi)[:1] if da <= 18]
    if len(inizio) > 2:
        return inizio
    return [g for s in _sezioni(a) if (g := prima("\n".join([str(s.get("titolo") or ""), nessuno_fuori._tutto(s)])))]


_COL_NOME = re.compile(r"\b(luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)('?\s*,?\s+(?:il\s+)?(\d{1,2})[°º]?\s+(" + "|".join(_MESI) + r")\b(?:\s+(20\d\d))?)", _I)
_LASCIATA_FUORI = re.compile(r"\bfuori\b|\bnon (?:fa|fanno|c['’]entra\w*|e['’]|è|riguarda\w*)\b|\besclus\w+|\baltro viaggio\b|\bnot part\b|\bleft out\b", _I)


def _ovunque(x, fai, riga: bool = False):
    """La stessa correzione in ogni testo della chiamata. Nella riga di una tabella una casella svuotata resta al suo posto."""
    if riga and isinstance(x, list):
        return [_ovunque(v, fai, True) for v in x]
    return fai(x) if isinstance(x, str) else [y for v in x if (y := _ovunque(v, fai, True)) not in ("", None) or v in ("", None)] if isinstance(x, list) else {k: _ovunque(v, fai) for k, v in x.items()} if isinstance(x, dict) else x


_PAROLE_DI_TUTTI = {"hotel", "albergo", "prenotazione", "prenotazioni", "conferma", "biglietto", "biglietti", "viaggio", "viaggi", "treno", "treni", "volo", "voli", "nave", "casa", "camera", "appartamento", "ristorante", "gita", "escursione", "escursioni", "noleggio", "parcheggio", "villa",
                    "residence", "ostello", "traghetto", "traghetti", "autobus", "ospite", "ospiti", "partenza", "arrivo", "ritorno", "andata", "booking", "reservation", "flight", "train", "ticket", "pensione", "agriturismo", "museo", "visita", "tour", "cena", "pranzo"}


def _esiste(anno: int, mese: int, giorno: int) -> bool:
    try:
        return bool(datetime.date(anno, mese, giorno))
    except ValueError:
        return False


def _e_un_giorno(s, giorni: dict) -> bool:
    return isinstance(s, dict) and bool(numeri_in_ordine._date(" ".join(str(s.get("titolo") or "").split()), min(giorni)))


def _giorni_scritti(stato: dict) -> dict:
    """{(giorno, mese): «vene»}: il giorno della settimana scritto nei documenti accanto a una data senza l'anno. Il diario del viaggio dell'anno scorso: nei biglietti c'e' «venerdì 12 giugno», e vale quello (1/1/2027)."""
    scritti = {}
    for testo in (stato.get("documenti_letti") or {}).values():
        for m in _COL_NOME.finditer(str(testo)[:60_000]):
            k = (int(m[3]), _MESI.index(m[4].lower()) + 1)
            if not m[5]:
                scritti[k] = m[1].lower()[:4]
    return scritti


def _raddrizza(a: dict, giorni: dict, altri: list[dict], stato: dict | None = None) -> tuple[dict, str]:
    """«lunedì 18 aprile 2027» era una domenica, e in fondo al foglio per i genitori «l'albergo di Trieste l'ho lasciato fuori»: il giorno lo sa il calendario, e quello che Jack ha lasciato fuori lo dice in chat (1/1/2027, con un'AI vera, due volte su due)."""
    primo, ultimo, cambiati, tolte = min(giorni), max(giorni), {}, []
    suoi = " ".join(str(t) for d, t in ((stato or {}).get("documenti_letti") or {}).items() if _corto(d) in {e["doc"] for lista in giorni.values() for e in lista}).lower()
    # Le parole che dicono proprio quell'altro viaggio: «Trieste» si', «hotel» e «prenotazione» no (1/1/2027: «bagagli fuori dalla stanza dell'hotel» spariva, e con lei l'ultimo giorno)
    segni = [s.lower() for e in altri for s in (e["codice"], e["titolo"]) if len(s) > 3] + [p.lower() for e in altri for p in re.findall(r"\b[A-ZÀ-Ý][a-zà-ÿ]{4,}\b", e["titolo"]) if p.lower() not in _PAROLE_DI_TUTTI and not re.search(rf"\b{re.escape(p.lower())}\b", suoi)]
    scritti = _giorni_scritti(stato or {})
    storti = any(_GIORNI["it"][datetime.date(primo.year, mm, gg).weekday()][:4] != nome for (gg, mm), nome in scritti.items() if _esiste(primo.year, mm, gg))   # nei documenti i giorni sono di un altro anno

    def giorno(m: re.Match) -> str:
        try:
            g = datetime.date(int(m[5] or primo.year), _MESI.index(m[4].lower()) + 1, int(m[3]))
        except ValueError:
            return m[0]
        giusto = next((x for x in _GIORNI["it"] if x[:4] == scritti.get((g.day, g.month))), None) if not m[5] else None
        if not giusto and storti and not m[5]:
            return m[0]
        giusto = giusto or _GIORNI["it"][g.weekday()]
        if not primo - datetime.timedelta(1) <= g <= ultimo + datetime.timedelta(1) or m[1].lower()[:4] == giusto[:4]:
            return m[0]
        cambiati[f"{m[1]} {m[3]}"] = f"{giusto} {m[3]}"
        return (giusto.upper() if m[1].isupper() else giusto.capitalize() if m[1][0].isupper() else giusto) + m[2].lstrip("'")

    def testo(t: str) -> str:
        righe = []
        for r in t.split("\n"):
            pezzi = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", r)
            resta = [p for p in pezzi if not (_LASCIATA_FUORI.search(p) and any(s in p.lower() for s in segni))]
            if len(resta) < len(pezzi):
                tolte.append(" ".join(p for p in pezzi if p not in resta)[:160])
                if not resta:
                    continue
            righe.append(_COL_NOME.sub(giorno, " ".join(resta) if len(resta) < len(pezzi) else r))
        return "\n".join(righe)
    a_prima = a
    nuovo = {k: _ovunque(v, testo) if k in ("sezioni", "testo", "titolo", "tabella", "fogli", "righe", "diapositive") else v for k, v in a.items()}
    if tolte and isinstance(nuovo.get("sezioni"), list):   # «Nota», e sotto non c'e' piu' niente
        nuovo["sezioni"] = [s for v, s in zip(a["sezioni"], nuovo["sezioni"]) if not isinstance(s, dict) or v == s or nessuno_fuori._tutto({k: x for k, x in s.items() if k != "titolo"}).strip()] if len(nuovo["sezioni"]) == len(a["sezioni"]) else nuovo["sezioni"]
    if tolte and isinstance(nuovo.get("sezioni"), list) and isinstance(a_prima.get("sezioni"), list) and len([s for s in nuovo["sezioni"] if _e_un_giorno(s, giorni)]) < len([s for s in a_prima["sezioni"] if _e_un_giorno(s, giorni)]):   # un giorno intero non sparisce mai
        nuovo, tolte = {**nuovo, "sezioni": _ovunque(a_prima["sezioni"], lambda t: _COL_NOME.sub(giorno, t))}, []
    if not cambiati and not tolte:
        return a, ""
    return nuovo, (("\nIL GIORNO DELLA SETTIMANA l'ha corretto l'app nel documento, col calendario: " + ", ".join(f"«{v}» e' «{n}»" for v, n in list(cambiati.items())[:8]) + ". Dillo giusto anche nella risposta." if cambiati else "")
                   + ("\nTOLTO DAL DOCUMENTO quello che riguarda solo te e l'utente (dillo nella risposta, non li'): «" + "»; «".join(tolte[:3]) + "»." if tolte else ""))


def in_fila(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Sta per scrivere il programma: (gli argomenti, la nota, il rifiuto). Una volta sola: se lo rifa' uguale passa."""
    from . import estranei   # solo qui: si appoggia a tante altre
    chiesto, oggi = estranei.intera(stato), datetime.date.today()
    if not vuole(chiesto) or a.get("azione") == "cambia_testo" or len(giorni := (di_che := del_viaggio(eventi(stato), chiesto))[0]) < 2 or sum(map(len, giorni.values())) < 3:
        return a, "", ""
    a, detto = _raddrizza(a, giorni, [e for lista in eventi(stato).values() for e in lista if e["doc"] in di_che[1]] if di_che[1] else [], stato)
    if stato.get("giorni_detti"):
        return a, detto, ""
    testo = nessuno_fuori._tutto(a)
    scritti = {g for r in testo.splitlines()[:600] for _da, g, _f in numeri_in_ordine._date(" ".join(r.split()), oggi)}
    ore = _ore_di(testo)
    tutti = [e for lista in giorni.values() for e in lista]
    con_ora = [e for e in tutti if e["ora"]]
    codici = {e["codice"]: e["doc"] for e in tutti if e["codice"]}
    messi = [c for c in codici if c.lower() in testo.lower()]
    # E' il programma, e non «quello che resta da pagare»: ci sono i giorni, o le ore, o i codici di almeno meta' delle cose.
    chiamato = bool(re.search(r"(?i)programm|itinerar|giorn|schedule|day|plan|roteiro", f"{a.get('titolo') or ''} {a.get('file') or ''}"))
    sue_ore = sum("%d:%02d" % e["ora"] in ore for e in con_ora)
    if not (len(scritti & set(giorni)) * 2 >= len(giorni) or chiamato) or not (sue_ore * 2 >= len(con_ora) and con_ora or len(messi) * 2 >= len(codici) and codici):
        return a, detto, ""
    dette, guai = _dette(a, testo, oggi), []
    if any(x > y for x, y in zip(dette, dette[1:])):
        guai.append("i giorni non sono in fila (" + ", ".join(f"{g.day}/{g.month}" for g in dette[:10]) + ")")
    if mancano := [g for g in giorni if g not in scritti]:
        guai.append(("manca " if len(mancano) == 1 else "mancano ") + ", ".join(_bella(g) for g in mancano[:8]))
    if _CODICI.search(chiesto) and (senza := [f"«{c}» ({d})" for c, d in codici.items() if c not in messi]):
        guai.append(("manca il codice " if len(senza) == 1 else "mancano i codici ") + ", ".join(senza[:10]))
    if saltate := [f"«{r}» ({d})" for r, d, o in da_rispettare(stato, giorni) if not o & ore]:
        guai.append("mancano delle ore da rispettare: " + "; ".join(saltate[:6]) + " (mettile nel loro giorno)")
    if di_troppo := [d for d in di_che[1] if (e := next((x for lista in eventi(stato).values() for x in lista if x["doc"] == d), None)) and (e["codice"] and e["codice"].lower() in testo.lower() or len(e["titolo"]) > 9 and e["titolo"].lower() in testo.lower())]:
        guai.append("c'e' la prenotazione di un altro viaggio (" + ", ".join(f"«{d}»" for d in di_troppo[:5]) + "): toglila")
    if not guai:
        return a, detto, ""
    stato["giorni_detti"] = True
    return a, "", (f"NON SCRITTO: l'utente lo vuole giorno per giorno, e nel tuo testo {'; '.join(guai)}. Ecco i giorni in ordine, con quello che c'e' scritto nei documenti:\n{_detto(giorni)}\n"
                   "Rimanda la chiamata cosi': un titolo per ogni giorno, in quest'ordine, e sotto le ore, che cosa e i codici. Se invece va bene com'era, ripeti questa stessa chiamata: la prossima volta passa.")
