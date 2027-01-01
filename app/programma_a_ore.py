"""Un programma con gli orari (un festival, un congresso, i corsi, un open day, il cinema) letto riga per riga (1/1/2027).

«10:00 - 11:00   Si apre con la banda», e sotto «piazza Dante»: che giorno e', quando comincia, quando finisce, che cosa e dove lo ricava il codice, per chi deve scegliere (orari_scelti.py). Legge:
- le righe che cominciano con l'ora («10:00 - 11:00 Titolo, sala Verdi», «ore 10 Titolo»), con il posto accanto o nella riga sotto, e quelle con l'ora da sola e il titolo sotto;
- le righe che cominciano col titolo («Robot da guidare: sabato 16:30 - 17:30, domenica 14:00 - 15:00»), o col titolo sopra e sotto gli orari;
- le tabelle: una riga per appuntamento, oppure le ore a sinistra e in cima i giorni o le sale;
- i giorni scritti come titoli, in una colonna, nella riga, o nel nome del foglio.
Di quello che non capisce lo dice («dubbio»), e chi sceglie tace. Solo regole, sta sul server."""
from __future__ import annotations

import re
from collections import Counter

from .quale_riga import liscio

MASSIMO, RIGHE = 200_000, 4000
GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_SETT = {"lunedi": 0, "martedi": 1, "mercoledi": 2, "giovedi": 3, "venerdi": 4, "sabato": 5, "domenica": 6, "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
_CORTI = {"lun": 0, "mar": 1, "mer": 2, "gio": 3, "ven": 4, "sab": 5, "dom": 6, "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_MESE = {**{m: i for i, m in enumerate(MESI, 1)}, **{m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)},
         **{m: i for i, m in enumerate("gen feb mar apr mag giu lug ago set ott nov dic".split(), 1)}}
_S, _C, _M = "|".join(_SETT), "|".join(_CORTI), "|".join(sorted(_MESE, key=len, reverse=True))
# «sabato 8 maggio», «sab. 8/5», «l'8 maggio», «08/05/2027», «giorno 1», «seconda giornata». «Sabato 10:00» no: quel 10 e' l'ora
GIORNO = re.compile(rf"\b(?:(?P<s>{_S})|(?P<c>{_C})\b\.?(?=,?\s?\d{{1,2}}\b))\b,?(?:\s?(?P<g>\d{{1,2}})(?:°|º|th|st|nd|rd)?(?!\d|\s?[:.]\s?\d\d|\s?[-–]\s?\d)(?:\s(?:di\s|of\s)?(?P<m>{_M})\b\.?|/(?P<n>\d{{1,2}})(?!\d))?(?:[\s/]\d{{4}}\b)?)?"
                    rf"|(?<![\d/.:,])(?P<g2>\d{{1,2}})[°º]?\s(?P<m2>{_M})\b(?:\s\d{{4}}\b)?|(?<![\d/.:,-])(?P<g3>\d{{1,2}})/(?P<n3>\d{{1,2}})(?:/\d{{2,4}})?(?![\d/])"
                    r"|\b(?:giorno|day)\s(?P<q>[1-9])\b(?!\s?[:.]\d)|\b(?P<q2>prim|second|terz|quart)[oa]\s(?:giorno|giornata)\b")
_ORD = {"prim": 1, "second": 2, "terz": 3, "quart": 4}
_H = r"(?:[01]?\d|2[0-4])"
_FRA = r"\s{0,3}(?:->|[-–—→/]|\balle\b|\ball'|\ba\b|\bto\b|\buntil\b|\bfino alle\b)\s{0,3}(?:(?:ore|h)\s{0,2})?"
SPAN = re.compile(rf"(?<![\d/.:,€+])(?<!€ )(?P<prep>(?:\b(?:(?:dalle|dalla|from|ore|orario|h|alle|at)(?![^\W\d_])|dall'|all')[.:]?\s{{0,2}}){{0,2}})(?P<a>{_H})(?:[:.](?P<am>[0-5]\d))?(?P<ap>\s?[ap]\.?m\b\.?)?"
                  rf"(?:{_FRA}(?P<b>{_H})(?:[:.](?P<bm>[0-5]\d))?(?P<bp>\s?[ap]\.?m\b\.?)?(?![\d/]|[:.]\d))?(?![\d/%°]|[:.]\d|\s?(?:€|euro\b|eur\b|min\b|minuti\b|anni\b|kg\b|km\b|posti\b))")
_DURA = re.compile(r"(?:\b(?:durata|dura|duration)\b:?\s{0,2}(?:di\s|circa\s)?)?(?<![\d:.])(\d{2,3})\s?(?:'|’|′|min\b|minuti\b|minutes\b)|\b(?:durata|dura):?\s(?:di\s|circa\s)?(un'ora e mezza|un'ora|mezz'ora|due ore|tre quarti d'ora|1 ora|2 ore)")
_DURATE = {"un'ora": 60, "1 ora": 60, "un'ora e mezza": 90, "mezz'ora": 30, "due ore": 120, "2 ore": 120, "tre quarti d'ora": 45}
_POSTO = re.compile(r"(?:(?:in|nel|nella|nell'|presso|c/o|al|alla|all'|at|@)\s{0,2}(?:the\s)?)?(?:l'|il |la |lo )?(?:ex\b|sal[ae]\b|saletta|salone|aul[ae]\b|piazz\w*|largo\b|via\b|vial[ei]\b|vicolo|corso\b|palestra|bibliotec\w|teatr\w|parco\b|parchett\w|giardin\w|cortil[ei]|chiostro|palazz\w|palatenda|museo|auditorium|"
                    r"padiglion\w|stand\b|tend[ae]\b|tendone|scuol[ae]|chiesa|oratorio|stazione|castello|villa\b|centro\b|cinema\b|stadio|campo\b|campetto|palco\b|spazio\b|galleria|portic\w+|municipio|foyer|atrio|aul[ae]tt\w|laboratorio \d|lab\.? \d|piscina|porto\b|molo\b|spiaggia|lungo\w+|cascina|filanda|"
                    r"fabbrica|officina|magazzin\w|punto\b|ingresso|bar\b|ludoteca|asilo|liceo|istituto|universita|facolta|osservatorio|loggia|torre\b|rocca\b|piano terra|(?:primo|secondo|terzo) piano|room\b|hall\b|main\b|stage\b|theatre|library|park\b|online\b|zoom\b)")
_NOTA = re.compile(r"\b(?:prenot\w*|iscrizion\w*|post[io] (?:limitat\w|\d+)|\d+ posti|gratuit\w|gratis|ingresso|bigliett\w|€|euro|eta\b|(?:da|dai|per|fino a) \d{1,2}(?:\s?(?:-|ai|a)\s?\d{1,2})? anni|\d{1,2}\s?-\s?\d{1,2} anni|se piove|in caso di pioggia|replica|durata|booking|free|max\b|massimo)")
_REPLICA = re.compile(r"\b(?:replic\w+ (?:alle|dalle|anche|il|la|ogni|tutti|domani|sabato|domenica|\d)|si ripete|ripetut\w+|anche (?:alle|dalle|il|sabato|domenica|luned|marted|mercoled|gioved|venerd)|(?:e|poi) (?:di nuovo |ancora )?(?:alle|dalle) \d|annullat\w+|rinviat\w+|sospes\w+|spostat\w+)\b")
_VUOTE = frozenset("programma giornata giornate giorno mattina mattino pomeriggio sera serata prima seconda terza quarta ultima primo secondo del di della dei il la lo le i per e ore orario orari day programme program schedule morning afternoon evening the of first second calendario eventi attivita appuntamenti date data dal al".split())
_RUOLI = (("giorno", r"(?:il )?giorn[oi]|dat[ae]|day|date"), ("inizio", r"(?:ora |orario )?(?:di )?inizio|dalle|comincia|start(?: time)?|from|ora inizio"), ("fine", r"(?:ora |orario )?(?:di )?fine|alle|finisce|end(?: time)?|to"), ("ora", r"or[ae]|orari[oi]?|fascia oraria|quando|time|when|a che ora"),
          ("durata", r"durata(?: \(min(?:uti)?\))?|duration|minuti"), ("dove", r"dove|luog[oh]i?|sal[ae]|post[oi]|sed[ei]|aul[ae]|location|where|room|venue|place"),
          ("titolo", r"(?:che )?cosa|titol[oi]|event[oi]|attivita'?|laborator[io]+|incontr[oi]|film|cors[oi]|spettacol[oi]|appuntament[oi]|lezion[ei]|visit[ae]|descrizione|nome|programma|title|events?|activity|session|what|talk|argomento|intervento|impegno|cosa facciamo"),
          ("note", r"not[ae]|info(?:rmazioni)?|prenotazion[ei]|posti|eta'?|chi|relator[ei]|docente|insegnante|costo|prezzo|ingresso|notes?|speakers?"))


def _ore(h, m, ap) -> int:
    n = int(h) * 60 + int(m or 0)
    if ap:
        n = n % 720 + (720 if "p" in ap else 0)
    return n


def spans(piana: str, nude: bool = False) -> list[dict]:
    """Gli orari di una riga: {"da", "a" (None = non c'e' scritto), "i", "f"}. «10-11» senza minuti e senza «ore» vale solo in una colonna di ore (nude)."""
    fuori = []
    for m in SPAN.finditer(piana):
        if not (m["am"] or m["ap"] or m["bm"] or m["bp"] or nude or re.search(r"(?:ore|h|dalle|dall'|dalla|from|at)\W{0,3}$", m["prep"])) or m["prep"].strip(" :.") in ("alle", "all'") and not m["am"] and not nude:
            continue
        b = _ore(m["b"], m["bm"], m["bp"]) if m["b"] else None
        a = _ore(m["a"], m["am"], m["ap"] or (m["bp"] if m["b"] and int(m["a"]) < 12 and _ore(m["a"], m["am"], m["bp"]) < (b or 0) else None))
        if b is not None and b <= a:
            b = b + 1440 if a >= 17 * 60 and b <= 7 * 60 else -1   # «21:00 - 00:30»; «15:00 - 11:00» non si capisce
        if a < 1440:
            fuori.append({"da": a, "a": b, "i": m.start(), "f": m.end()})
    return fuori


def un_giorno(m: re.Match) -> dict:
    g, mese = m["g"] or m["g2"] or m["g3"], _MESE.get(m["m"] or m["m2"] or "") or (int(m["n"] or m["n3"]) if m["n"] or m["n3"] else None)
    return {"sett": _SETT.get(m["s"] or "", _CORTI.get(m["c"] or "")), "g": int(g) if g else None, "m": mese, "n": int(m["q"]) if m["q"] else _ORD.get(m["q2"] or "")}


def giorni_in(piana: str) -> list[tuple[dict, int, int]]:
    return [(d, m.start(), m.end()) for m in GIORNO.finditer(piana) if (d := un_giorno(m)) and (d["g"] is None or 1 <= d["g"] <= 31) and (d["m"] is None or 1 <= d["m"] <= 12)]


# «Lun/Gio 18:00», «lun-ven 9:00»: il primo, senza un numero vicino, non si riconosceva, e restava solo l'ultimo
_ACCANTO = re.compile(rf"(?i)\b({_C})\b\.?(?=\s?(?:[-–/,+&]|\be|\bal?)\s?(?:{_S}|{_C})\b)")
_DAL = re.compile(r"\s{0,3}(?:-|–|—|\bal?|\balla|\bfino al?|\bto)\s{0,3}")
_ANCHE = re.compile(r"[\s,;/+&]{0,5}(?:(?:e|ed|and)[\s,]{1,3})?(?:il |la |l')?")


def _per_esteso(r: str) -> str:
    return _ACCANTO.sub(lambda m: next(s for s, n in _SETT.items() if n == _CORTI[m[1].lower()]).capitalize(), r)


def _in_fila(piana: str, gg: list) -> list[dict]:
    """«Lunedi' e giovedi' 18:00»: tutti e due. «Dal lunedi' al venerdi'»: cinque."""
    fuori: list[dict] = []
    for n, (d, i, _f) in enumerate(gg):
        tra = piana[gg[n - 1][2]:i] if n else ""
        if n and _DAL.fullmatch(tra) and fuori and fuori[-1]["sett"] is not None and d["sett"] is not None and d["g"] is None and fuori[-1]["sett"] < d["sett"]:
            fuori += [{"sett": s, "g": None, "m": None, "n": None} for s in range(fuori[-1]["sett"] + 1, d["sett"] + 1)]
            continue
        fuori = [*fuori, d] if not n or _ANCHE.fullmatch(tra) else [d]
    return fuori


def _di_quando(piana: str, gg: list, ss: list, n: int) -> list[dict]:
    """I giorni scritti prima dell'orario n, dopo quello prima; se non ce ne sono, quelli dell'orario prima. [] = non ci sono."""
    while n >= 0:
        if suoi := [x for x in gg if (ss[n - 1]["f"] if n else 0) <= x[1] < ss[n]["i"]]:
            return _in_fila(piana, suoi)
        n -= 1
    return []


def stesso(a: dict, b: dict) -> bool:
    """«Sabato» e «sabato 8 maggio»: lo stesso, se niente di quello che dicono e' diverso e almeno una cosa e' uguale."""
    comuni = [k for k in ("sett", "g", "m", "n") if a.get(k) is not None and b.get(k) is not None]
    return bool(comuni) and comuni != ["m"] and all(a[k] == b[k] for k in comuni)


def nome_del_giorno(d: dict) -> str:
    if d.get("n") and d["sett"] is None and d["g"] is None:
        return f"Giorno {d['n']}"
    return " ".join(x for x in (GIORNI[d["sett"]].capitalize() if d["sett"] is not None else "", str(d["g"]) if d["g"] else "", MESI[d["m"] - 1] if d["m"] else "") if x)


def ora(minuti) -> str:
    return f"{minuti // 60 % 24:02d}:{minuti % 60:02d}"


def _nuda(r: str) -> str:
    """Senza i segni di Markdown e i punti degli elenchi. Le lettere restano al loro posto, gli spazi davanti no."""
    return re.sub(r"^\s*(?:[-–—•·▪◦*>#✓☐→]{1,6}\s*){0,3}", "", r.replace("**", "").replace("__", "").replace("`", "")).rstrip()


def _durata(t: str) -> int | None:
    m = _DURA.search(t)
    return (int(m[1]) if 10 <= int(m[1]) <= 400 else None) if m and m[1] else _DURATE.get(m[2]) if m else None


_TAGLIO = re.compile(r"\s{2,}|\t+|\s[|@·•]\s|\s[–—-]\s|,\s|;\s|\.\s|\s?\(|\s(?=(?:presso|c/o)\s)")


def _pezzi(testo: str) -> tuple[str, str, str]:
    """(titolo, dove, il resto) di «Robot da guidare – ex filanda (su prenotazione)». Il titolo finisce dove comincia un posto, o una nota."""
    testo = testo.strip(" \t:;,.-–—|·•→>")
    testo = testo[:-1] if testo.endswith(")") and testo.count(")") > testo.count("(") else testo
    tagli = [(m.start(), m.end(), m[0]) for m in _TAGLIO.finditer(testo)][:40]
    titolo, dove, altro, colonna = testo, "", [], False
    for k, (i, f, segno) in enumerate(tagli):
        fine = tagli[k + 1][0] if k + 1 < len(tagli) else len(testo)
        pezzo = testo[f:fine].strip(" )\t")
        piano = liscio(pezzo)
        if titolo is testo and not (_POSTO.match(piano) or _NOTA.search(piano) or re.match(r"\s{2,}|\t", segno) or _DURA.search(piano)):
            continue   # «Robot, ingranaggi e motori»: e' ancora il titolo
        if titolo is testo:
            titolo, colonna = testo[:i], bool(re.match(r"\s{2,}|\t", segno))
        if _NOTA.search(piano) and not (_POSTO.match(piano) and not dove and not _NOTA.match(piano)) or _DURA.search(piano):
            altro.append(pezzo)
        elif not dove and (_POSTO.match(piano) or colonna):
            dove = pezzo
        elif dove and not altro and segno.startswith(",") or dove and not altro and "(" not in segno and not segno.startswith("."):
            dove += f", {pezzo}"
        elif pezzo:
            altro.append(pezzo)
    return titolo.strip(" \t:;,.-–—(|·•"), dove.strip(" ,;."), "; ".join(altro)


def _voce(giorno, s: dict, testo: str, sotto=(), dubbio: bool = False) -> dict | None:
    titolo, dove, altro = _pezzi(testo)
    if len(re.findall(r"[^\W\d_]", titolo)) < 3:
        return None
    tutto = liscio(" ".join([testo, *sotto]))
    a = s["a"] if s["a"] is not None else s["da"] + d if (d := _durata(tutto)) else None
    return {"giorno": giorno, "da": s["da"], "a": a, "titolo": " ".join(titolo.split())[:120], "dove": " ".join(dove.split())[:120], "altro": altro[:200], "dubbio": dubbio or a is not None and a <= s["da"] or bool(_REPLICA.search(tutto))}


class _Giorni:
    def __init__(self) -> None:
        self.tutti: list[dict] = []

    def metti(self, d: dict) -> int:
        for i, x in enumerate(self.tutti):
            if stesso(x, d):
                x.update({k: v for k, v in d.items() if v is not None and x.get(k) is None})
                return i
        self.tutti.append(dict(d))
        return len(self.tutti) - 1


def _titolo_di_un_giorno(piana: str, gg: list, ss: list) -> bool:
    """«SABATO 8 MAGGIO», «Programma di sabato 8 – mattina», «Sabato 8 maggio, dalle 10 alle 19»."""
    if len(gg) != 1:
        return False
    resto = piana
    for i, f in sorted([(gg[0][1], gg[0][2]), *((s["i"], s["f"]) for s in ss)], reverse=True):
        resto = resto[:i] + " " + resto[f:]
    parole = [p for p in re.findall(r"[^\W\d_]{2,}", resto) if p not in _VUOTE]
    return not parole or not ss and len(parole) <= 5 and not re.search(r"[^\W\d_]{2,}", "".join(p for p in re.split(r"\W+", piana[:gg[0][1]]) if p not in _VUOTE)) and not re.search(r"\b(?:e'|sono|chius\w|apert\w|non|entro|alle|dalle|verra|sara)\b", resto)


def _celle(r: str, segno: str) -> list[str]:
    return ["" if (c := x.strip()) in ("(vuota)", "-", "–", "—", "/") else c for x in r.strip().strip("|" if segno == "|" else "").split(segno)]


def _ruolo(c: str) -> str:
    piano = " ".join(re.sub(r"[*_.:]", " ", liscio(c)).split())
    return next((k for k, come in _RUOLI if re.fullmatch(come, piano)), "")


def _solo_ore(c: str) -> dict | None:
    ss = spans(liscio(c), True)
    return ss[0] if len(ss) == 1 and not re.search(r"[^\W\d_]{3,}", liscio(c)[:ss[0]["i"]] + liscio(c)[ss[0]["f"]:]) else None


def _giorno_solo(c: str) -> dict | None:
    if (corto := liscio(c).strip(" .")) in _CORTI:   # «Lun | Mar | Mer», in cima a una tabella
        return {"sett": _CORTI[corto], "g": None, "m": None, "n": None}
    gg = giorni_in(liscio(c))
    return gg[0][0] if len(gg) == 1 and _titolo_di_un_giorno(liscio(c), gg, []) else None


def _tabella(righe: list[list[str]], giorni: _Giorni, adesso) -> tuple[list[dict], object] | None:
    """Le voci di una tabella, e il giorno a cui si e' arrivati. None = non e' un programma."""
    righe = [r for r in righe if any(r) and not all(re.fullmatch(r":?-{2,}:?|", c) for c in r)]
    if len(righe) < 2:
        return None
    largo = max(map(len, righe))
    righe = [r + [""] * (largo - len(r)) for r in righe]
    capo = next((k for k, r in enumerate(righe[:3]) if sum(bool(_ruolo(c)) for c in r) >= 2 or sum(bool(_giorno_solo(c)) for c in r) >= 2 and (not r[0] or _ruolo(r[0]) in ("ora", "inizio"))
                 or _ruolo(r[0]) in ("ora", "inizio") and len(r) >= 3 and all(c and not spans(liscio(c)) for c in r[1:])), None)   # «Ora | Sala Blu | Sala Rossa»
    testa, corpo = (righe[capo], righe[capo + 1:]) if capo is not None else ([""] * largo, righe)
    ruoli = [_ruolo(c) for c in testa]
    quante = lambda k, che: sum(bool(che(r[k])) for r in corpo)  # noqa: E731
    pieni = max(1, len(corpo))
    if capo is None:   # senza i nomi delle colonne: si guarda che cosa c'e' dentro
        ore = [k for k in range(largo) if quante(k, _solo_ore) * 10 >= pieni * 6]
        giorno = [k for k in range(largo) if quante(k, _giorno_solo) and quante(k, _giorno_solo) >= quante(k, bool) * .6 and k not in ore]
        altre = [k for k in range(largo) if k not in ore and k not in giorno and quante(k, lambda c: re.search(r"[^\W\d_]{3}", c)) * 2 >= pieni]
        if not 1 <= len(ore) <= 2 or len(giorno) > 1 or not altre:
            return None
        for k in giorno:
            ruoli[k] = "giorno"
        for k, che in zip(ore, ("ora",) if len(ore) == 1 else ("inizio", "fine")):
            ruoli[k] = che
        for k, che in zip(altre, ("titolo", "dove", "note", "note", "note")):
            ruoli[k] = che
    elif "titolo" not in ruoli:   # le ore a sinistra, e in cima i giorni o le sale
        ore = next((k for k, r in enumerate(ruoli) if r in ("ora", "inizio")), 0)
        fine = ruoli.index("fine") if "fine" in ruoli else None
        altre = [k for k in range(largo) if k not in (ore, fine) and testa[k]]
        if quante(ore, _solo_ore) * 10 < pieni * 6 or not altre:
            return None
        di_giorni = [_giorno_solo(testa[k]) for k in altre]
        if any(di_giorni) and not all(di_giorni) or not any(di_giorni) and (len(altre) < 2 or any(ruoli[k] for k in altre)):
            return None
        dove = {k: (giorni.metti(d), "") if d else (adesso, testa[k]) for k, d in zip(altre, di_giorni)}
        voci = []
        for r in corpo:
            if not (s := _solo_ore(r[ore])):
                if len([c for c in r if c]) == 1 and (d := _giorno_solo(next(c for c in r if c))) and not any(di_giorni):
                    adesso = giorni.metti(d)
                    dove = {k: (adesso, x) for k, (_g, x) in dove.items()}
                    continue
                if any(r):
                    return None
                continue
            if fine is not None and s["a"] is None and (f := _solo_ore(r[fine])):
                s = {**s, "a": f["da"] if f["da"] > s["da"] else None}
            voci += [{**v, "dove": v["dove"] or sala} for k, (g, sala) in dove.items() if r[k] and (v := _voce(g, s, r[k]))]
        return voci, adesso
    dove_sta = lambda che: ruoli.index(che) if che in ruoli else None  # noqa: E731
    k_g, k_o, k_i, k_f, k_t, k_d, k_dur = (dove_sta(x) for x in ("giorno", "ora", "inizio", "fine", "titolo", "dove", "durata"))
    k_i = k_i if k_i is not None else k_o
    if k_i is None or k_t is None or quante(k_i, _solo_ore) * 2 < pieni:
        return None
    voci, ultima, insieme = [], None, [adesso]
    for r in corpo:
        piene = [c for c in r if c]
        if len(piene) == 1 and (d := _giorno_solo(piene[0])):
            adesso, ultima = giorni.metti(d), None
            insieme = [adesso]
            continue
        if k_g is not None and r[k_g]:
            detto = liscio(_per_esteso(r[k_g]))
            if not (gg := giorni_in(detto)) or not any(d["g"] for d, _i, _f in gg):   # «Lun», «Mar e Gio»
                gg = giorni_in(detto := re.sub(rf"\b({_C})\b\.?", lambda m: GIORNI[_CORTI[m[1]]].replace("ì", "i"), detto))
            if not gg and _solo_ore(r[k_i]) and r[k_t]:
                return None   # «Tutti i giorni», «Da definire»: le righe dopo non si possono buttare via zitti
            if len(gg) != 1 and (not gg or len(suoi := _in_fila(detto, gg)) < len(gg)):
                return None if gg else (voci, adesso)
            insieme = [giorni.metti(d) for d in (suoi if len(gg) > 1 else [gg[0][0]])]
            adesso, ultima = insieme[-1], ultima if insieme[-1] == adesso else None
        elif k_g is None:
            insieme = [adesso]
        if len(spans(liscio(r[k_i]), True)) > 1:
            return None   # «9:00 - 10:00 / 18:00 - 19:00» nella stessa casella
        s, eredita = _solo_ore(r[k_i]), False
        if not s and not r[k_i] and r[k_t] and ultima:
            s, eredita = ultima, True   # la casella dell'ora unita a quella sopra: forse
        if not s or not r[k_t]:
            continue
        if k_f is not None and k_f != k_i and s["a"] is None and (f := _solo_ore(r[k_f])):
            s = {**s, "a": f["da"] if f["da"] > s["da"] else f["da"] + 1440 if s["da"] >= 17 * 60 and f["da"] <= 7 * 60 else -1}
        if k_dur is not None and s["a"] is None and (m := re.fullmatch(r"(\d{2,3})\s?(?:'|min\w*)?", r[k_dur].strip())):
            s = {**s, "a": s["da"] + int(m[1])}
        ultima = s
        for v in [v for g in insieme if (v := _voce(g, s, r[k_t], dubbio=eredita))]:
            voci.append({**v, "dove": r[k_d][:120] if k_d is not None and r[k_d] else v["dove"], "altro": "; ".join(x for x in (v["altro"], *(r[k] for k, che in enumerate(ruoli) if che == "note" and r[k])) if x)[:200]})
    return voci, adesso


def leggi(testo) -> dict | None:
    """{"giorni": [{sett, g, m, n}], "voci": [{giorno (posto in «giorni», o None), da, a (minuti; None = non c'e' scritto), titolo, dove, altro, dubbio}], "resto": [le righe che non sono appuntamenti]}. None = non e' un programma."""
    t = str(testo or "")
    if len(t) > MASSIMO or not re.search(r"\d\s?[:.]\s?\d\d|\bore\s\d", t):
        return None
    t = re.sub(r"(?<![\d:])(\d{1,2}:\d\d):00(?![\d:])", r"\1", t.replace("\xa0", " ").replace("’", "'"))
    righe = [r[:600] for r in t.split("\n")[:RIGHE]]
    giorni, adesso, voci, resto = _Giorni(), None, [], []
    grezze: list[dict] = []   # {giorno, span, testo, sotto}
    prima_colonna, k = "", 0
    sole: list[tuple[int, list]] = []
    testi: list[tuple[int, str]] = []   # le righe senza ore, in ordine
    nude = sum(bool(re.match(rf"\s*[-•*]?\s*{_H}\s?[-–]\s?{_H}\s+[^\W\d_]{{3}}", r)) for r in righe) >= 3 and not re.search(r"\d[:.]\d\d\s", t)
    stile = [bool(re.search(r"[^\W\d_]{3}", p[:s[0]["i"]])) for r in righe if "|" not in r and (s := spans(p := GIORNO.sub(" ", liscio(_nuda(r))), nude))]
    col_titolo_davanti = len(stile) >= 2 and sum(stile) * 3 > len(stile) * 2
    chiuso = True
    while k < len(righe):
        r = righe[k]
        segno = "|" if r.count("|") >= 1 else "\t" if "\t" in r.strip() else ";" if r.count(";") >= 2 else ""
        if segno:
            f = k
            while f < len(righe) and segno in righe[f]:
                f += 1
            if f - k >= 2 and (fatto := _tabella([_celle(_nuda(x) if segno != "|" else x.replace("**", ""), segno) for x in righe[k:f]], giorni, adesso)) and fatto[0]:
                voci += fatto[0]
                adesso, k, chiuso = fatto[1], f, True
                continue
            if segno == "|" and f - k >= 2:
                resto += righe[k:f]
                k, chiuso = f, True
                continue
        k += 1
        if m := re.match(r"\s*\[(Pagina|Foglio|Diapositiva)[ :]*([^\]]*)\]\s*$", r):
            if m[1] != "Foglio":
                continue
            r = m[2]
        nuda = _nuda(_per_esteso(r))
        if not nuda.strip():
            continue
        piana = liscio(nuda)
        if len(piana) != len(nuda):
            nuda = piana
        gg, ss = giorni_in(piana), spans(piana, nude)
        ss = [s for s in ss if not any(i < s["f"] and s["i"] < f for _d, i, f in gg)]
        if _titolo_di_un_giorno(piana, gg, ss) and not (ss and (len(ss) > 1 or k >= len(righe) or not spans(liscio(_nuda(righe[k])), nude) and not giorni_in(liscio(righe[k])))):
            adesso, chiuso = giorni.metti(gg[0][0]), True
            continue
        if not ss and len(gg) >= 2 and not [p for p in re.findall(r"[^\W\d_]{2,}", re.sub(GIORNO, " ", piana)) if p not in _VUOTE] and re.search(r"\s{3,}", nuda.strip()):
            return None   # «SABATO 8        DOMENICA 9»: due colonne una accanto all'altra
        if not ss:
            testi.append((k, nuda))
            if grezze and not chiuso and not (nuda.isupper() and len(nuda) > 3 and not _POSTO.match(piana)) and not (len(nuda) < 60 and nuda.rstrip().endswith(":")) and len(grezze[-1]["sotto"]) < 6:
                grezze[-1]["sotto"].append(nuda.strip())
            else:
                chiuso = True
                resto.append(nuda)
            continue
        senza = piana
        for i, f in sorted([(s["i"], s["f"]) for s in ss] + [(i, f) for _d, i, f in gg], reverse=True):
            senza = senza[:i] + " " * (f - i) + senza[f:]
        parole = [p for p in re.findall(r"[^\W\d_]{2,}", senza) if p not in _VUOTE and p not in ("ed", "and", "alle", "dalle", "poi", "turni", "turno", "spettacoli")]
        if not parole:   # solo giorni e ore: il titolo e' sopra, o sotto
            sole.append((k, [(d, i) for d, i, _f in gg]))
            quali, in_cima = [], adesso
            sopra, li = testi[-1][1].strip() if testi and testi[-1][0] == k - 1 else "", ""
            if sopra and _POSTO.match(liscio(sopra)) and len(testi) > 1 and testi[-2][0] == k - 2:   # «Il bosco segreto», «Sala 1», e sotto gli orari
                sopra, li = testi[-2][1].strip(), sopra
            for n, s in enumerate(ss):
                quali += [{"giorno": g, "s": s} for g in [giorni.metti(d) for d in _di_quando(piana, gg, ss, n)] or [in_cima]]
            grezze.append({"sole": quali, "ore": len(ss), "riga": k, "sotto": [], "sopra": sopra, "li": li})
            chiuso = False
            continue
        davanti = senza[:ss[0]["i"]]
        if re.search(r"[^\W\d_]{3}", "".join(p for p in re.split(r"[\W\d_]+", davanti) if p not in _VUOTE)):
            if not col_titolo_davanti:
                if len(gg) == 1 and not re.search(r"[^\W\d_]", piana[:gg[0][1]]):   # «Sabato 8 maggio (arrivo 10:30, si resta fino a sera)»
                    adesso, chiuso = giorni.metti(gg[0][0]), True
                    continue
                testi.append((k, nuda))
                (resto.append(nuda) if chiuso or not grezze else grezze[-1]["sotto"].append(nuda.strip()))
                continue
            titolo, in_fila = nuda[:min([ss[0]["i"], *(i for _d, i, _f in gg)])] or davanti, len(ss) >= 3 and all(re.fullmatch(r"\s*[-–]?\s*", senza[a["f"]:b["i"]]) for a, b in zip(ss, ss[1:]))
            titolo = re.sub(r"(?i)[\s:,(–-]+(?:dal|da|il|ogni|nei giorni|tutti i|tutte le)\s*$", "", titolo)
            coda = nuda[ss[-1]["f"]:].strip(" ):,.-–")
            for n, s in enumerate(ss):
                for g in [giorni.metti(d) for d in _di_quando(piana, gg, ss, n)] or [adesso]:
                    grezze.append({"giorno": g, "s": s, "testo": titolo.rstrip(" (,:-–") + (f"   {coda}" if coda and not in_fila else ""), "sotto": []})
            chiuso = False
            continue
        davvero = [adesso]
        if gg and gg[0][1] < ss[0]["i"]:   # «Sabato 8, 10:00 - 11:00 Banda», e sotto le altre di sabato
            davvero = [giorni.metti(d) for d in _di_quando(piana, gg, ss, 0)]
            adesso = davvero[0]
        insieme, fine = [ss[0]], ss[0]["f"]
        for s in ss[1:]:
            if re.fullmatch(r"\s*(?:,|;|/|\+|&|e|ed|and|poi)\s*(?:dalle\s|alle\s)?", piana[fine:s["i"]]):   # «11:00 - 11:45 e 15:00 - 15:45 Planetario»
                insieme.append(s)
                fine = s["f"]
            elif re.search(r"\s{3,}$", piana[:s["i"]]) and s["a"] is not None:
                return None   # due appuntamenti nella stessa riga: due colonne
            else:
                break
        testo_ = nuda[fine:]
        for s in insieme:
            grezze += [{"giorno": g, "s": s, "testo": testo_, "sotto": [], "insieme": len(insieme)} for g in davvero]
        chiuso = False
    return _componi(grezze, voci, resto, giorni)


def _componi(grezze: list[dict], voci: list[dict], resto: list[str], giorni: _Giorni) -> dict | None:
    sole = [g for g in grezze if "sole" in g]
    if sole:   # le righe con la sola ora: il titolo sta sotto se sopra alla prima c'e' il giorno, o niente
        sotto = not sole[0]["sopra"] and all(g["ore"] == 1 for g in sole)
        nuove = []
        for n, g in enumerate(grezze):
            if "sole" not in g:
                nuove.append(g)
                continue
            if sotto:
                if g["sotto"]:
                    nuove += [{"giorno": q["giorno"], "s": q["s"], "testo": g["sotto"][0], "sotto": g["sotto"][1:]} for q in g["sole"]]
                continue
            titolo = g["sopra"]
            if not titolo:
                return None
            if n and nuove and nuove[-1]["sotto"] and nuove[-1]["sotto"][-1] == titolo.strip():
                for v in nuove:   # il titolo di questo era finito sotto a quello di prima
                    if v["sotto"] and v["sotto"][-1] == titolo.strip() and v is not g:
                        v["sotto"] = v["sotto"][:-1]
            elif titolo in resto:
                resto.remove(titolo)
            prossimo = next((x["sopra"].strip() for x in grezze[n + 1:] if "sole" in x), None)
            coda = g["sotto"][:-1] if g["sotto"] and g["sotto"][-1] == prossimo else g["sotto"]
            nuove += [{"giorno": q["giorno"], "s": q["s"], "testo": titolo, "sotto": [*([g["li"]] if g["li"] else []), *coda]} for q in g["sole"]]
        grezze = nuove
    if grezze:
        # quante righe sotto ha di solito: in fondo a una giornata le note di tutti non sono dell'ultimo
        quante = Counter(len(g["sotto"]) for g in grezze)
        solito = max((n for n, c in quante.items() if c * 4 >= len(grezze)), default=0)
        primo = [g["sotto"][0] for g in grezze if g["sotto"]]
        e_un_posto = len(primo) * 10 >= len(grezze) * 7 and sum(len(x) <= 60 and not x.endswith(".") for x in primo) * 10 >= len(primo) * 7
        for n, g in enumerate(grezze):
            su_di_lui = g["sotto"][:solito] if len(g["sotto"]) > solito and (n + 1 == len(grezze) or len(grezze) > 3) else g["sotto"]
            resto += g["sotto"][len(su_di_lui):] if n + 1 == len(grezze) or g["testo"] != grezze[n + 1]["testo"] else []
            if not (v := _voce(g["giorno"], g["s"], g["testo"], su_di_lui)):
                continue
            altro = list(su_di_lui)
            if not v["dove"] and altro and (_POSTO.match(liscio(altro[0])) or e_un_posto and len(altro[0]) <= 60):
                v["dove"] = altro.pop(0).strip(" .;")[:120]
            v["altro"] = "; ".join(x for x in (v["altro"], *altro) if x)[:300]
            voci.append(v)
    if not voci:
        return None
    return {"giorni": giorni.tutti, "voci": voci, "resto": [r.strip() for r in resto if r.strip()][:400]}
