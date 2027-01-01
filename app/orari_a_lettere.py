"""«Un foglietto con le corse che ci sono il sabato», e accanto agli orari ci sono le lettere: F, 5, 6, SC, D, niente (1/1/2027).

Un'AI vera ha preso solo quelle col «6», lasciando a casa chi prende quelle «feriali, dal lunedì al sabato» e quelle di tutti i giorni, e ci ha messo una corsa della domenica. Qui le legge il codice:
- legenda():  {"F": giorni, "5": giorni, …} dalle righe «F: feriale, dal lunedì al sabato»;
- tavole():   le tabelle del documento, anche di una pagina salvata, e anche quelle col giorno scritto in cima alle colonne;
- nota():     sotto al documento appena letto: quali corse valgono quel giorno, quali no e perche';
- manca():    prima di rispondere: nel foglietto ne manca una, o ce n'e' una che quel giorno non passa.
Se una lettera non si capisce non dice niente. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import html
import re
from functools import lru_cache

from .quale_riga import liscio

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica", "festivi")
_FESTIVI = 7
_NOMI = {"lunedi": 0, "lun": 0, "martedi": 1, "mar": 1, "mercoledi": 2, "mer": 2, "giovedi": 3, "gio": 3, "venerdi": 4, "ven": 4, "sabato": 5, "sabati": 5, "sab": 5, "domenica": 6, "domeniche": 6, "dom": 6,
         "monday": 0, "mondays": 0, "mon": 0, "tuesday": 1, "tuesdays": 1, "tue": 1, "wednesday": 2, "wednesdays": 2, "wed": 2, "thursday": 3, "thursdays": 3, "thu": 3, "friday": 4, "fridays": 4, "fri": 4, "saturday": 5, "saturdays": 5, "sat": 5, "sunday": 6, "sundays": 6, "sun": 6}
_G = "|".join(sorted(_NOMI, key=len, reverse=True))
_UN_GIORNO = re.compile(rf"\b({_G})\b")
_TRATTO = re.compile(rf"\b({_G})\b\.?\s?(?:-|–|—|/|al?\b|alla\b|to\b|through\b)\s?\b({_G})\b")
_SENZA = re.compile(r"\b(?:esclus\w*|escl\.?|tranne|eccetto|salvo|except|excluding|non)\b(.{0,60})")
_TUTTI = re.compile(r"\b(?:tutti i giorni|ogni giorno|giornalier\w*|quotidian\w*|daily|every day)\b")
_FESTA = re.compile(r"\b(?:festiv\w*|holidays?)\b")
_FERIALE = re.compile(r"\bferial\w*")
_PREFESTA = re.compile(r"\bprefestiv\w*")
# «Sabato escluso», «Saturdays excepted»: il giorno sta prima
_VOCE_GIORNO = rf"(?:{_G}|festiv\w*|prefestiv\w*|holidays?)"
_SENZA_DOPO = re.compile(rf"(?P<quali>{_VOCE_GIORNO}(?:\s?(?:,|\be\b|\bed\b|\band\b|&)\s?(?:(?:il|la|i|le)\s)?{_VOCE_GIORNO}){{0,4}})\s(?:esclus\w*|eccettuat\w*|excepted|excluded)\b")
# «Soppressa», e basta. «Non si effettua il sabato», «soppressa in agosto» e' un'altra cosa
_E_BASTA = re.compile(r"[\s,;:.!()-]*(?:(?:fino a (?:nuov\w+|altr\w+) (?:avviso|ordine|comunicazion\w+)|temporaneamente|definitivamente|al momento|per ora|until further notice)[\s.)]*)?")
# Il titolo della tabella: «ORARIO FERIALE», «Corse del sabato». Non «dal lunedì 14 settembre»
_UN_TITOLO = re.compile(r"\b(?:ferial\w*|festiv\w*|prefestiv\w*|lunedi|martedi|mercoledi|giovedi|venerdi|sabat[oi]|domenic\w*)\b(?!\s\d)")
# Ne ha chiesta una parte: quelle che mancano possono non servirgli
_UNA_PARTE = re.compile(r"\b(?:mattin\w*|pomeriggi\w*|sera|serata|notte|mezzogiorno|andata|ritorno|tornare|dopo (?:le|l'|mezz\w+|pranzo|cena)|prima (?:delle|dell'|di)|dalle|dalla|verso l|entro l|alle \d|(?:tra|fra) l\w* |prossim\w*|(?:la |il )?prim[ao]|ultim[aoe]|comod\w*|morning|afternoon|evening|after|before|next|first|last)\b")
_SCUOLA = re.compile(r"\bscol\w*|\bscuol\w*|\bschool")
_FERMA = re.compile(r"\b(?:soppress\w*|sospes\w*|non (?:si )?(?:effettu\w*|circol\w*|pass\w*)|annullat\w*|cancell\w*|suspended|cancelled|not running)\b")
_ORA = re.compile(r"(?<![\d.,:])([01]?\d|2[0-4])[.:h]([0-5]\d)(?![\d.,:]\d|\d)")
_CODICE = r"(?:[A-Za-z]{1,3}\d?|\d{1,2}|[*†‡§#°+]{1,3}|[①-⑳])"
_VOCE = re.compile(rf"(?:\A|[;•·|\n(]|\b(?i:legg?enda|note|simboli|segni|key|legend)\s?[:.–-]|\s[-–]\s|,\s)\s*(?:[-–•*]\s)?[«\"'(]?(?P<che>senza (?:letter[ae]|simbol[oi]|not[ae]|indicazion[ei]|segn[oi])|no (?:letter|symbol|code)|{_CODICE})[»\"')]?\s?(?:=|:|[–—-](?=\s)|→)\s?(?P<dice>[^\n;•|]{{3,140}})")
_COLONNA = re.compile(r"(?:not[ae]|giorni|giorno|frequenza|periodicita|validita|circola|effettuazione|tipo|cod\w*|lettera|simbolo|days?|notes?|runs?|code)\b")
_STAGIONE = re.compile(r"\bdal(?:l['’])?\s?(\d{1,2})[°º]?\s([a-z]{3,10})(?:\s(\d{4}))?\s(?:al(?:l['’])?|fino al(?:l['’])?)\s?(\d{1,2})[°º]?\s([a-z]{3,10})(?:\s(\d{4}))?")
_MESI = {m: n for n, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)}
_ASTERISCO = re.compile(r"\(?([*†‡§#])\)?[^.\n]{0,40}?\b(?:e'?|sono|is|are|corsa|corse)?\s?[^.\n]{0,30}?\b(soppress\w*|sospes\w*|annullat\w*|suspended|cancelled)")
# Il testo di un PDF: «6.20 6.38 6.56 SC», senza righe fra le caselle
_A_SPAZI = re.compile(rf"((?:(?:[01]?\d|2[0-4])[.:][0-5]\d\s{{1,12}}){{1,12}}(?:[01]?\d|2[0-4])[.:][0-5]\d)((?:\s{{1,12}}{_CODICE}[*†‡§#]?){{0,3}})\s{{0,4}}")
_MASSIMO = 200_000


def _oggi() -> datetime.date:
    return datetime.date.today()


def _giorni(dice: str) -> frozenset[int] | None:
    """I giorni di una riga della legenda. 0 = lunedì … 6 = domenica, 7 = i festivi. None = non si capisce; vuoto = non passa."""
    t = " ".join(liscio(dice).replace("’", "'").split())
    nomina = lambda x: {_NOMI[g] for g in _UN_GIORNO.findall(x)} | ({6, _FESTIVI} if _FESTA.search(x) else set()) | ({5} if _PREFESTA.search(x) else set())  # noqa: E731
    if (m := _FERMA.search(t)):
        if (via := nomina(t[m.end():] if nomina(t[m.end():]) else t[:m.start()])) and not re.search(r"\d", t):   # «non si effettua il sabato»: gli altri giorni si'
            return frozenset(set(range(8)) - via)
        return frozenset() if not via and _E_BASTA.fullmatch(t[m.end():]) else None
    tolti: set[int] = set()
    if (m := _SENZA_DOPO.search(t)):
        tolti = nomina(m["quali"])
        t = t[:m.start()] + t[m.end():]
        if not t.strip(" .,;:-–()"):
            return frozenset(set(range(8)) - tolti)
    elif (m := _SENZA.search(t)):
        tolti = nomina(m[1])
        t = t[:m.start()]
        if not tolti:
            return None
    buoni: set[int] = set()
    for m in _TRATTO.finditer(t):
        a, b = _NOMI[m[1]], _NOMI[m[2]]
        buoni |= set(range(a, b + 1)) if a <= b else set(range(a, 7)) | set(range(b + 1))
    resto = _TRATTO.sub(" ", t)
    if _TUTTI.search(resto):
        buoni |= set(range(8))
    buoni |= {_NOMI[g] for g in _UN_GIORNO.findall(resto)}
    if _FERIALE.search(resto) and not buoni:
        buoni = set(range(6))
    if _FESTA.search(resto):
        buoni |= {6, _FESTIVI}
    if _PREFESTA.search(resto):
        buoni = {5} if buoni == set(range(6)) else buoni | {5}   # «feriale prefestivo» e' il sabato
    if _SCUOLA.search(resto) and not buoni:
        return None   # «solo nei giorni di scuola»: il sabato dipende dalla scuola
    return frozenset(buoni - tolti) if buoni or tolti else None


@lru_cache(maxsize=32)
def _righe(testo: str) -> tuple[str, ...]:
    """Il documento a righe, con le caselle divise da « | ». Una pagina salvata si legge senza i suoi comandi."""
    t = testo[:_MASSIMO]
    if re.search(r"<(?:table|td|html|body)\b", t, re.IGNORECASE):
        t = re.sub(r"(?is)<(script|style)\b.{0,60000}?</\1>", " ", t)
        t = re.sub(r"\s*\n\s*", " ", t)
        t = re.sub(r"(?i)</t[dh]>\s*<t[dh]\b[^>]{0,200}>", " | ", t)
        t = re.sub(r"(?i)<(?:/?(?:tr|table|p|h[1-6]|li|ul|ol|div|section|br|header|footer|main)\b)[^>]{0,300}>", "\n", t)
        t = html.unescape(re.sub(r"<[^>]{0,400}>", "", t))
    return tuple(re.sub(r"[ \t\u00a0]+", " ", r).strip() for r in t.replace("\r", "").split("\n") if r.strip())[:4000]


def _della_voce(dice: str, oggi: datetime.date) -> frozenset[int] | None:
    """I giorni di una voce, contando il periodo: «solo il sabato, dal 15 giugno al 15 settembre» a gennaio non passa."""
    vale = _vale_oggi(dice, oggi)
    if vale is None or not (m := _STAGIONE.search(" ".join(liscio(dice).split()))):
        return _giorni(dice)
    senza = " ".join(liscio(dice).split())
    senza = f"{senza[:m.start()]} {senza[m.end():]}"
    if (f := _FERMA.search(senza)):   # «sospesa dal 15 giugno al 15 settembre»
        resto = f"{senza[:f.start()]} {senza[f.end():]}"
        return (frozenset() if vale else frozenset(range(8))) if _E_BASTA.fullmatch(resto) else None
    if not vale:
        return frozenset()
    return _giorni(senza) if re.search(r"[^\W\d_]{3,}", re.sub(r"\b(?:solo|valid\w*|periodo|effettuat\w*|si effettua|corsa|corse|in vigore|estiv\w*|invernal\w*)\b", " ", senza)) else frozenset(range(8))


def legenda(righe, oggi: datetime.date | None = None) -> dict[str, tuple[frozenset[int], str]]:
    """{"F": (giorni, «feriale, dal lunedì al sabato»), "": (…)} = senza lettera."""
    fuori: dict[str, tuple[frozenset[int], str]] = {}
    for r in righe:
        if r.count(" | ") > 3 or len(r) > 1200:
            continue
        for m in _VOCE.finditer(r.replace(" | ", ": ", 1) if re.match(rf"{_CODICE} \| ", r) else r):
            if (g := _della_voce(m["dice"], oggi or _oggi())) is not None:
                fuori.setdefault("" if " " in m["che"] else m["che"].upper(), (g, " ".join(m["dice"].split()).rstrip(" .,;)")))
        if (a := _ASTERISCO.search(liscio(r))):
            fuori.setdefault(a[1], (frozenset(), a[2]))
    return fuori


def _vale_oggi(titolo: str, oggi: datetime.date) -> bool | None:
    """«Orario invernale, dal 14 settembre 2026 al 12 giugno 2027»: vale adesso? None = non lo dice."""
    if not (m := _STAGIONE.search(liscio(titolo))) or m[2] not in _MESI or m[5] not in _MESI:
        return None
    try:
        fine = datetime.date(int(m[6]) if m[6] else oggi.year, _MESI[m[5]], int(m[4]))
        inizio = datetime.date(int(m[3]) if m[3] else fine.year, _MESI[m[2]], int(m[1]))
        if inizio > fine:
            inizio, fine = (inizio.replace(year=inizio.year - 1), fine) if oggi <= fine else (inizio, fine.replace(year=fine.year + 1))
    except ValueError:
        return None
    return inizio <= oggi <= fine


def tavole(righe, sanno: dict, oggi: datetime.date | None = None) -> list[dict]:
    """[{"titolo", "corse": [(orari, lettere)]}] delle tabelle che hanno gli orari e la colonna delle lettere, solo della stagione di adesso."""
    oggi, fuori, titoli, blocco = oggi or _oggi(), [], [], []

    def chiudi() -> None:
        if blocco and any(_ORA.fullmatch(c) for c in blocco[0][:1]):   # senza i titoli delle colonne
            blocco.insert(0, [""] * len(blocco[0]))
        if len(blocco) >= 2 and (tavola := _una(list(blocco), sanno)):
            stagione = next((v for t in reversed(titoli[-12:]) if (v := _vale_oggi(t, oggi)) is not None), None)
            fuori.append({"titolo": next((t for t in reversed(titoli[-2:]) if len(t) <= 90 and not _ORA.search(t)), ""), "vale": stagione, **tavola})
        blocco.clear()
    for r in righe:
        if " | " in r or r.endswith(" |"):
            blocco.append([c.strip() for c in r.split("|")])
        elif (m := _A_SPAZI.fullmatch(r)):
            if blocco and (" ".join(blocco[-1]).strip() and not _ORA.fullmatch(blocco[-1][0]) or len(blocco[-1]) != len(m[1].split()) + 1):
                chiudi()
            blocco.append([*m[1].split(), " ".join(m[2].split())])
        else:
            chiudi()
            titoli.append(r.strip("# *"))
    chiudi()
    return [t for t in fuori if t["vale"] is not False]


def _lettere(casella: str, sanno: dict) -> tuple[str, ...] | None:
    """«F*» → ("F", "*"), "" → (""). None = c'e' dell'altro."""
    c = casella.strip().strip("()").upper()
    if c in ("", "-", "–", "—", "(VUOTA)"):
        return ("",)
    if c in sanno:
        return (c,)
    pezzi = [p for p in re.split(r"[\s,/+·-]+|(?<=[A-Z0-9])(?=[*†‡§#])|(?<=[*†‡§#])(?=[A-Z0-9])", c) if p]
    return tuple(pezzi) if pezzi and all(p in sanno for p in pezzi) else None


def _una(righe: list[list[str]], sanno: dict) -> dict | None:
    larga = max(map(len, righe))
    righe = [r + [""] * (larga - len(r)) for r in righe]
    for tabella in (righe, [list(c) for c in zip(*righe)]):   # anche girata: le corse nelle colonne, e le lettere in una riga
        testa, corpo = tabella[0], [r for r in tabella[1:] if any(_ORA.search(c) for c in r)]
        if len(corpo) < 2:
            continue
        for k in range(len(testa) - 1, -1, -1):
            sue = [_lettere(r[k], sanno) for r in corpo]
            if any(s is None for s in sue) or not any(s != ("",) for s in sue) or any(_ORA.search(r[k]) for r in corpo) or not (_COLONNA.match(liscio(testa[k])) or not testa[k].strip() or len({s for s in sue if s != ("",)}) >= 2):
                continue
            if any(s == ("",) for s in sue) and not any(r[k].strip() for r in corpo):
                continue
            orari = [i for i in range(len(testa)) if i != k and sum(bool(_ORA.fullmatch(r[i].strip())) for r in corpo) * 2 > len(corpo)]
            if not orari:
                continue
            return {"da": testa[orari[0]], "a": testa[orari[-1]] if len(orari) > 1 else "", "corse": [([r[i].strip() for i in orari if r[i].strip()], s, r[k].strip()) for r, s in zip(corpo, sue) if r[orari[0]].strip()]}
    return None


def quale_giorno(chiesto, oggi: datetime.date | None = None) -> list[int]:
    """I giorni che ha nominato: «il sabato», «la domenica», «nei festivi». [] = nessuno, o troppi."""
    t, oggi = liscio(str(chiesto or "")[:4000]), oggi or _oggi()
    if _TRATTO.search(t):
        return []
    detti = {_NOMI[g] for g in re.findall(rf"\b({'|'.join(n for n in sorted(_NOMI, key=len, reverse=True) if len(n) > 3)})\b", t)} | ({_FESTIVI} if re.search(r"\bfestiv[oi]\b", t) else set())
    if not detti and (m := re.search(r"\b(oggi|domani|dopodomani|today|tomorrow)\b", t)):
        from . import treni_diretti
        g = oggi + datetime.timedelta({"oggi": 0, "today": 0, "domani": 1, "tomorrow": 1}.get(m[1], 2))
        detti = {_FESTIVI if treni_diretti.festivo(g) else g.weekday()}
    return sorted(detti) if len(detti) <= 2 else []


def corse(testo: str, giorno: int, oggi: datetime.date | None = None) -> list[dict]:
    """Per ogni tabella: {"titolo", "da", "a", "si": [(orari, lettera, perche')], "no": […]}. [] = non e' un orario a lettere, o una lettera non si sa."""
    righe = _righe(testo)
    sanno = legenda(righe, oggi)
    if sum(bool(g) or _vale_oggi(d, oggi or _oggi()) is False for g, d in sanno.values()) < 2:
        return []
    fuori = []
    for t in tavole(righe, sanno, oggi):
        si, no = [], []
        del_titolo = (_giorni(t["titolo"]) if _UN_TITOLO.search(liscio(t["titolo"])) else None) or frozenset(range(8))
        if giorno not in del_titolo:   # «ORARIO FESTIVO», e lui chiede il sabato
            continue
        for orari, lettere, scritta in t["corse"]:
            sue = [sanno.get(x) or (frozenset(range(8)), "tutti i giorni") for x in lettere]
            ferma = next((d for g, d in sue if not g), "")
            giorni = [(g, d) for g, d in sue if g] or [(frozenset(range(8)), "tutti i giorni")]
            vale = not ferma and any(giorno in g for g, _d in giorni)
            (si if vale else no).append((orari, scritta, ferma or "; ".join(d for _g, d in giorni)))
        fuori.append({**{k: t[k] for k in ("titolo", "da", "a")}, "si": si, "no": no})
    return fuori if any(t["si"] for t in fuori) else []


def _che_giorno(g: int) -> str:
    return "nei festivi" if g == _FESTIVI else f"{'la' if g == 6 else 'il'} {GIORNI[g]}"


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto al documento appena letto: le corse di quel giorno, scelte dal codice."""
    parte = bool(_UNA_PARTE.search(re.sub(r"\bandata (?:e|ed|o|/) ?(?:il |al |di )?ritorno\b", " ", liscio(str(chiesto or "")[:4000]))))
    for dove, testo in (testi or {}).items():
        if not isinstance(testo, str) or len(testo) < 60 or not _ORA.search(testo) or not (giorni := quale_giorno(chiesto)):
            continue
        pezzi = []
        for g in giorni:
            if not (tutte := corse(testo, g)):
                continue
            stato.setdefault("corse_del_giorno", {})[(str(dove), g)] = tutte
            for t in tutte:
                capo = t["titolo"] or " → ".join(x for x in (t["da"], t["a"]) if x)
                pezzi.append(f"{capo}, {_che_giorno(g)}: " + ("; ".join(f"{' – '.join(o)}" + (f" ({s}: {p})" if s else " (senza lettera)") for o, s, p in t["si"]) or "nessuna")
                             + (f". NON ci sono: {', '.join(o[0] + (f' ({s}: {p})' if s else '') for o, s, p in t['no'])}." if t["no"] else "."))
        if pezzi:
            stato["corse_in_parte"] = parte
            return ("\n\n[Contato dall'app con la legenda, corsa per corsa. Usa proprio queste, " + ("fra queste scegli quelle che ha chiesto" if parte else "tutte") + ", e non metterci quelle che non ci sono; gli orari della stagione che non vale adesso li ho lasciati fuori.\n- " + "\n- ".join(pezzi) + "]")
    return ""


def _ore(testo: str) -> set[tuple[int, int]]:
    return {(int(m[1]), int(m[2])) for m in _ORA.finditer(testo)}


def manca(stato: dict, risposta) -> str:
    """Quello che ha scritto (il documento, o la risposta se non ne ha fatti) non ha tutte le corse, o ne ha una che quel giorno non c'e'. Una volta sola."""
    tutte = stato.get("corse_del_giorno") or {}
    if not tutte or stato.get("corse_dette"):
        return ""
    documento = "\n".join(str(f.get("testo") or "") for f in stato.get("scritti_davvero") or ())
    dove, scritte = ("nel documento che hai fatto", _ore(documento)) if len(_ore(documento)) >= 2 else ("nella risposta", _ore(str(risposta or "")))
    if len(scritte) < 2:
        return ""
    prima = lambda o: next(iter(_ore(o[0])), None)  # noqa: E731
    buone = {h: o[0] for x in tutte.values() for t in x for o, _s, _p in t["si"] if (h := prima(o))}
    # quella che non passa puo' avere la stessa ora di un arrivo giusto
    altre = {h for x in tutte.values() for t in x for o, _s, _p in t["si"] for c in o for h in _ore(c)}
    no = {h: (o[0], s, p) for x in tutte.values() for t in x for o, s, p in t["no"] if (h := prima(o)) and h not in altre}
    mancano, sbagliate = [o for h, o in buone.items() if h not in scritte], [v for h, v in no.items() if h in scritte]
    if stato.get("corse_in_parte"):   # «solo l'andata», «sabato mattina»
        mancano = []
    if dove == "nella risposta" and (len(mancano) * 2 > len(buone) or re.search(r"(?i)\bnon (?:c['’]è|ci sono|pass|vale|valgono)", str(risposta or ""))):   # ne racconta una parte, o dice quali non ci sono
        mancano, sbagliate = [], [] if len(mancano) * 2 > len(buone) else sbagliate if not re.search(r"(?i)\bnon (?:c['’]è|ci sono|pass|vale|valgono)", str(risposta or "")) else []
    if not mancano and not sbagliate:
        return ""
    stato["corse_dette"] = True
    return (f"{dove} gli orari non sono quelli giusti, guardati uno per uno con la legenda: " + (f"mancano le corse delle {', '.join(mancano)}" if mancano else "") + ("; e " if mancano and sbagliate else "")
            + (f"c'e' {', '.join(f'{o} ({s}: {p})' if s else o for o, s, p in sbagliate)}, che quel giorno non passa" if sbagliate else "") + ". Rifallo giusto, con tutte e solo quelle che valgono quel giorno.")
