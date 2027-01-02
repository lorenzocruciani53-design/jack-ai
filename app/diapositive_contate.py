"""«Ogni diapositiva non piu' di 30 parole, almeno tre foto, al massimo otto»: contate dal programma prima di creare la presentazione (2/1/2027, con un'AI vera: 49, 56 e 46 parole, e nella risposta «tutte sotto le 30»).

Le regole stanno nella richiesta, o nel foglio della prof che Jack ha letto. fermo(): "" = va bene, o di regole non ce ne sono. Due volte al massimo; la stessa chiamata ripetuta passa. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import dentro_i_documenti
from .quale_riga import liscio

_NUMERI = {n: i for i, n in enumerate("uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split(), 1)} | {
    "venticinque": 25, "trenta": 30, "trentacinque": 35, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50, "sessanta": 60, "settanta": 70, "ottanta": 80, "cento": 100}
_N = r"(?P<n>\d{1,3}|" + "|".join(sorted(_NUMERI, key=len, reverse=True)) + r")"
_AL_PIU = r"(?:non (?:ci devono essere |deve avere |devono avere |deve superare (?:le |i )?|superare (?:le |i )?)?piu' di|non piu' di|al massimo|massimo|max\.?|fino a|meno di|sotto le|entro le|non oltre(?: le)?)"
_DIAPO = r"(?:diapositiv[ae]|slides?|pagin[ae] della presentazione)"
_PAROLE = (re.compile(rf"\b(?:ogni|ognuna|ciascuna|ciascuna|in ogni|per ogni|una) {_DIAPO}\b[^.;\n]{{0,80}}?\b{_AL_PIU} {_N} parole\b"), re.compile(rf"\b{_DIAPO}\b[^.;\n]{{0,60}}?\b{_AL_PIU} {_N} parole\b"),
           re.compile(rf"\b{_AL_PIU} {_N} parole\b[^.;\n]{{0,30}}?\b(?:per|a|in|su|ogni|ciascuna|nella)\b[^.;\n]{{0,16}}?\b{_DIAPO}\b"))
_QUANTE = re.compile(rf"\b{_AL_PIU} {_N} {_DIAPO}\b|\b{_DIAPO}[^.;\n]{{0,30}}?\b{_AL_PIU} (?P<m>\d{{1,3}}|{'|'.join(sorted(_NUMERI, key=len, reverse=True))})(?=\s?(?:[.,;:)\n]|\Z|in tutto|comprese))")
_FOTO = re.compile(rf"\b(?:almeno|minimo|come minimo|non meno di) {_N} (?:foto\w*|immagini|figure)\b")
_SEGNO = re.compile(r"!\[[^\]\n]{0,200}\]\([^)\n]{1,300}\)|[\[(<]\s?(?:foto|immagine|image|photo|img|figura|fotografia)\s?(?:\d{1,3}\s?)?[:=][^\])>\n]{1,300}[\])>]", re.I)
_PARLA_DI_DIAPOSITIVE = re.compile(rf"\b{_DIAPO}\b")


def _piano(t) -> str:
    return re.sub(r"[ \t\xa0]+", " ", liscio(str(t or "")).replace("’", "'").replace("più", "piu'").replace("piu ", "piu' "))


def regole(chiesto, testi: dict) -> dict:
    """{"parole", "diapositive", "foto"}: i limiti detti dall'utente, o scritti in un documento che parla di diapositive. Quello che dice lui vale di piu'."""
    fuori: dict[str, int] = {}
    for t in (str(chiesto or "")[:6000], *(str(x)[:20_000] for x in list((testi or {}).values())[:20])):
        t = _piano(t)
        if not _PARLA_DI_DIAPOSITIVE.search(t):
            continue
        numero = lambda m: (lambda x: int(x) if x.isdigit() else _NUMERI[x])(m.groupdict().get("m") or m["n"])  # noqa: E731
        for chiave, come in (("parole", _PAROLE), ("diapositive", (_QUANTE,)), ("foto", (_FOTO,))):
            if chiave not in fuori and (m := next((m for c in come if (m := c.search(t))), None)):
                fuori[chiave] = numero(m)
    return {k: v for k, v in fuori.items() if v}


_FONTI = re.compile(r"(?im)^[ \t#*_\d.)-]{0,8}(?:(?:le )?(?:mie |nostre )?fonti(?: usate| consultate)?|bibliografia|sitografia|sources|bibliography)[ \t*_]{0,4}(?::(?P<li>[^\n]{0,300}))?\n(?P<sotto>(?:[^\n]{1,300}(?:\n|\Z)){0,15})")
_LE_VUOLE = re.compile(r"\b(?:ci (?:sono|vanno|devono essere)|mett\w+|con|scriv\w+|cit\w+|indic\w+|riport\w+)\b[^.;\n]{0,40}\b(?:fonti|bibliografia)\b|\b(?:fonti|bibliografia)\b[^.;\n]{0,40}\b(?:in fondo|alla fine|ultima)\b")


# «Le fonti di energia», «le fonti del fiume»: l'argomento, non i libri
_ALTRE_FONTI = re.compile(r"\bfonti (?:di (?!informazion|ricerc|quest)|d'|del (?!test|lavor)|dell'(?!artic|elabor)|della (?!tesin|ricerc)|rinnovabil|energetic|fossil|termal|idric)")
# «non dimenticare le fonti», «non puo' mancare la bibliografia», «senza foto e con le fonti»: le vuole eccome (2/1/2027)
_SENZA_FONTI = re.compile(r"\b(?:non|senza|niente|nessuna)\b(?! (?:[\w']{1,12} ){0,3}?(?:di)?(?:dimentic|scord|manc|tralasci|salt|omett|perd|trascur)\w*)(?: (?!(?:solo|con|ma|pero)\b|e (?:mett|scriv|aggiung|cit|ci)\w*)[\w']{1,14}){0,4}? (?:fonti|bibliografia)\b|\b(?:fonti|bibliografia)\b(?: (?!(?:e|ma)\b)[\w']{1,10}){0,3}?,? (?:toglil[ea]|lasciale? (?:fuori|stare|perdere)|saltal[ea]|evital[ea]|non (?:serv\w+|l[ae] (?:voglio|vogliamo|metto|metta)|metterl[ea]|ci vanno|vanno mess\w))\b")
_DI_UN_LIBRO = re.compile(r"(?i)\b(?:19|20)\d\d\b|www\.|https?:|\w\.(?:it|com|org|net|eu|info)\b|\b(?:intervist\w|libr[oi]|sit[oi]|articol[oi]|rivist\w|giornale|enciclopedia|museo|documentari\w|ed\.|edizion[ei]|a cura)\b|[«“]")
_UN_CAPITOLO = re.compile(r"(?i)(?:capitolo|paragrafo|parte(?= (?:\d|[ivx]{1,4}\b|prima|seconda|terza|quarta|ultima|finale)|\s*\Z)|introduzione|conclusion[ei]|indice|premessa|ringraziamenti|appendice|allegat[oi])\b")


def le_fonti(testi: dict) -> list[str]:
    """Le fonti scritte nel documento dell'utente sotto al loro titolo: «Le mie fonti», e poi una per riga."""
    fuori, tutti = [], [str(t)[:400_000] for t in testi.values() if isinstance(t, str)]
    solo_libri = any(_ALTRE_FONTI.search(_piano(t)) for t in tutti) or any(re.match(r"(?i)[ \t#*_\d.)-]{0,8}(?:bibliografia|sitografia|bibliography)", m[0]) for t in tutti for m in _FONTI.finditer(t))
    for t in tutti:
        for m in _FONTI.finditer(t):
            sotto = [r for r in m["sotto"].split("\n") if r.strip()]
            if solo_libri and sum(bool(_DI_UN_LIBRO.search(r)) for r in sotto) * 2 < max(len(sotto), 1) and re.match(r"(?i)[ \t#*_\d.)-]{0,8}(?:le )?fonti[ \t*_]{0,4}(?::|\n)", m[0]):
                continue
            for r in ([m["li"]] if (m["li"] or "").strip() else []) + m["sotto"].split("\n"):
                r = r.strip(" \t-•*·")
                if not r or r.startswith(("#", "«", "[", "(")) or _UN_CAPITOLO.match(r):
                    break
                if re.search(r"[^\W\d_]{4}", r):
                    fuori.append(r)
    return list(dict.fromkeys(fuori))[:20]


def _manca_una_fonte(dd: list[dict], chiesto, testi: dict) -> str:
    """«Nell'ultima ci sono le fonti», e ci aveva messo il nome di chi ha scritto la tesina (AI vera, 2/1/2027)."""
    detto = lambda d: " ".join([str(d.get("titolo") or ""), *(json.dumps(v, ensure_ascii=False) for k, v in d.items() if k not in ("titolo", "foto", "note", "appunti", "note_relatore") and isinstance(v, (str, list, dict)))])  # noqa: E731
    sue = [d for d in dd if re.search(r"\b(?:fonti|bibliografia|sitografia)\b", _piano(d.get("titolo"))) and not _ALTRE_FONTI.search(_piano(d.get("titolo")))]
    if _SENZA_FONTI.search(_piano(chiesto)) or re.search(r"\bsolo (?:\w+ ){0,2}fonte\b", _piano(chiesto)) or _ALTRE_FONTI.search(_piano(chiesto)) and not sue:
        return ""
    if not sue and not any(_LE_VUOLE.search(_piano(t)[:200_000]) for t in (chiesto, *testi.values())):
        return ""
    fonti, scritto = le_fonti(testi), _piano(" ".join(map(detto, sue or dd[-1:])))
    parole = lambda f: {_piano(p) for p in re.findall(r"\b[A-ZÀ-Þ][^\W\d_]{3,}", f)} or {_piano(p) for p in re.findall(r"[^\W\d_]{5,}", f)}  # noqa: E731
    mancano = [f for f in fonti if not any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", scritto) for p in parole(f))]
    return f"{'le fonti' if len(mancano) == len(fonti) else 'queste fonti'} non ci sono, e nel suo documento sono scritte: {'; '.join(f'«{f[:160]}»' for f in mancano[:12])}. Mettile nell'ultima diapositiva, accorciate se serve (chi, che cosa, quando)" if mancano else ""


_SALUTO = re.compile(r"\b(?:grazie|domande|la fine|fine|thank|thanks|questions|arrivederci)\b")
_LO_VUOLE_LUI = re.compile(r"\b(?:ringraziament\w|grazie (?:per|a|dell|finale)|(?:un|il|con|di|e) grazie|(?:spazio|diapositiva|slide|pagina) (?:per|delle|con) (?:le )?domande)\b")   # il saluto in fondo l'ha chiesto l'utente
_FONTI_IN_FONDO = re.compile(r"\bultima\b[^.;\n]{0,40}\b(?:fonti|bibliografia)\b|\b(?:fonti|bibliografia)\b[^.;\n]{0,40}\b(?:ultima|in fondo|alla fine)\b")


def _detto(d: dict) -> tuple[list[str], list[str]]:
    """(le frasi, i segni delle foto) di una diapositiva."""
    punti = d.get("punti") or []
    punti = [str(p) for p in ([punti] if isinstance(punti, str) else punti if isinstance(punti, list) else [])]
    foto = [m[0] for p in punti for m in _SEGNO.finditer(p)]
    return [x for p in punti if (x := _SEGNO.sub(" ", p).strip())], foto


def _sue_foto(d: dict) -> list[str]:
    f = d.get("foto")
    return [x for x in (f if isinstance(f, list) else [f]) if isinstance(x, str) and x.strip()] + [m[0] for p in ([d["punti"]] if isinstance(d.get("punti"), str) else d.get("punti") if isinstance(d.get("punti"), list) else []) for m in _SEGNO.finditer(str(p))]


def _foto_perse(stato: dict, dd: list[dict]) -> tuple[list[dict], int]:
    """Fermata per le troppe parole, l'AI le accorciava e lasciava indietro le foto (2/1/2027): tornano nella diapositiva con lo stesso titolo."""
    erano, adesso, quante, fuori = stato.get("diapositive_foto") or {}, {f for d in dd for f in _sue_foto(d)}, 0, []
    for d in dd:
        sue = [f for f in erano.get(t, ()) if f not in adesso] if (t := _piano(d.get("titolo"))) and not _sue_foto(d) else []
        if sue:
            punti = d.get("punti") or []
            d, quante = {**d, "punti": [*([punti] if isinstance(punti, str) else punti if isinstance(punti, list) else [str(punti)]), *(f if _SEGNO.fullmatch(f.strip()) else f"[foto: {f}]" for f in sue)]}, quante + len(sue)
            adesso |= set(sue)
        fuori.append(d)
    return fuori, quante


def a_posto(stato: dict, a, chiesto) -> tuple[dict, str]:
    """(la chiamata sistemata, che cosa si e' fatto). Due copertine una dietro l'altra, e «Grazie per l'attenzione» quando le diapositive sono contate o nell'ultima ci vogliono le fonti: nove invece di otto (AI vera, 2/1/2027)."""
    if not isinstance(a, dict) or not isinstance(a.get("diapositive"), list) or len(a["diapositive"]) < 3 or not all(isinstance(d, dict) for d in a["diapositive"]):
        return a, ""
    testi, dd, fatto, sotto = dentro_i_documenti.interi(stato), list(a["diapositive"]), [], str(a.get("sottotitolo") or "").strip()
    dd, rimesse = _foto_perse(stato, dd)
    if rimesse:
        fatto.append(f"rimesse {rimesse} foto che avevi gia' scelto" if rimesse > 1 else "rimessa la foto che avevi gia' scelto")
    r, suo = regole(chiesto, testi), _piano(chiesto)
    troppe = lambda: bool(r.get("diapositive")) and len(dd) + 1 > r["diapositive"]  # noqa: E731
    in_fondo = any(_FONTI_IN_FONDO.search(_piano(t)[:200_000]) for t in (chiesto, *testi.values()))
    frasi, foto = _detto(dd[-1])
    if (troppe() or in_fondo) and not foto and not dd[-1].get("foto") and not dd[-1].get("tabella") and _SALUTO.search(_piano(" ".join([str(dd[-1].get("titolo") or ""), *frasi]))) and sum(len(f.split()) for f in frasi) <= 12 and not _LO_VUOLE_LUI.search(suo) and not any(re.search(r"\d", f) for f in frasi):
        dd.pop()
        fatto.append("tolta quella dei ringraziamenti in fondo")
    if in_fondo and not _LO_VUOLE_LUI.search(suo) and (quali := [i for i, d in enumerate(dd) if re.search(r"\b(?:fonti|bibliografia)\b", _piano(d.get("titolo")))]) and quali[-1] != len(dd) - 1:
        dd.append(dd.pop(quali[-1]))
        fatto.append("messe le fonti per ultime")
    parole = lambda t: set(re.findall(r"[^\W_]{3,}", _piano(t)))  # noqa: E731
    frasi, foto = _detto(dd[0])
    doppia = parole(dd[0].get("titolo")) and parole(dd[0].get("titolo")) <= parole(a.get("titolo")) and sum(len(f.split()) for f in frasi) <= 20 and not any(len(f.split()) > 8 or f.rstrip().endswith((".", ":")) for f in frasi) and not dd[0].get("tabella") and not dd[0].get("foto")
    posto = next((i for i, d in enumerate(dd[1:], 1) if not _detto(d)[1] and not d.get("foto") and not d.get("tabella")), 0) if foto else 0
    if doppia and len(dd) > 2 and (not foto or troppe() and posto and len(foto) == 1):   # la copertina la fa gia' l'app, col titolo
        sotto = " — ".join([x for x in (sotto, *(f for f in frasi if not parole(f) <= parole(f"{a.get('titolo') or ''} {sotto}"))) if x])[:200]
        if foto:
            dd[posto] = {**dd[posto], "punti": [*([dd[posto]["punti"]] if isinstance(dd[posto].get("punti"), str) else dd[posto].get("punti") or []), foto[0]]}
        dd.pop(0)
        fatto.append("unite le due copertine")
    if not fatto:
        return a, ""
    return {**a, "diapositive": dd, **({"sottotitolo": sotto} if sotto else {})}, f" Ho {', '.join(fatto)}: con la copertina sono {len(dd) + 1}."


def fermo(stato: dict, a: dict, chiesto) -> str:
    dd = [d for d in a.get("diapositive") or [] if isinstance(d, dict)] if isinstance(a, dict) and isinstance(a.get("diapositive"), list) else []
    firma = json.dumps(a, ensure_ascii=False, sort_keys=True, default=str)[:60_000] if dd else ""
    if not dd or len(stato.get("diapositive_contate") or ()) >= 4 or firma in (stato.get("diapositive_contate") or ()):
        return ""
    testi = dentro_i_documenti.interi(stato)
    r, fonti = regole(chiesto, testi), _manca_una_fonte(dd, chiesto, testi)
    if not r and not fonti:
        return ""
    guai, foto = [], 0
    lunghe, troppe = [], 0
    for i, d in enumerate(dd, 2):   # la prima e' la copertina
        punti = d.get("punti") or []
        testo = "\n".join(str(p) for p in ([punti] if isinstance(punti, str) else punti if isinstance(punti, list) else []))
        foto += len(_SEGNO.findall(testo)) + (len(d["foto"]) if isinstance(d.get("foto"), list) else 1 if isinstance(d.get("foto"), str) and d["foto"].strip() else 0)
        quante = len(re.findall(r"\w+(?:['’.,]\w+)*", _SEGNO.sub(" ", testo)))
        if r.get("parole") and quante > r["parole"]:
            lunghe.append(f"«{str(d.get('titolo') or i)[:50]}» {quante}")
            troppe += quante - r["parole"]
    if lunghe:
        guai.append(f"il massimo e' {r['parole']} parole per diapositiva (il titolo non si conta), e hanno piu' parole: {', '.join(lunghe[:30])}. Accorcia quelle: poche parole per punto, non le frasi del testo; i nomi, le date e i numeri importanti restano")
    if r.get("diapositive") and len(dd) + 1 > r["diapositive"]:
        guai.append(f"con la copertina sono {len(dd) + 1}, e il massimo e' {r['diapositive']}: metti insieme quelle che dicono cose vicine, senza perdere nessuna parte")
    if r.get("foto") and foto < r["foto"] and stato.get("cartelle_di_foto"):
        guai.append(f"ci vogliono almeno {r['foto']} foto e ce ne sono {foto}: fra i «punti» delle diapositive giuste metti [foto: cartella/nome.jpg], ognuna dove si parla di quella cosa")
    if fonti:
        guai.append(fonti)
    prima = stato.get("diapositive_troppe")
    if not guai or len(stato.get("diapositive_contate") or ()) >= 2 and not (len(guai) == 1 and lunghe and prima and troppe <= prima * .7):   # dopo due volte si insiste solo se sta venendo: 103 parole di troppo, poi 63, poi 22
        return ""
    stato["diapositive_troppe"] = troppe
    stato["diapositive_foto"] = {**(stato.get("diapositive_foto") or {}), **{_piano(d.get("titolo")): ff for d in dd if _piano(d.get("titolo")) and (ff := _sue_foto(d))}}
    stato.setdefault("diapositive_contate", []).append(firma)
    return "NON CREATO ANCORA: " + "; ".join(guai) + ". Poi ripeti la chiamata intera. Se l'utente ha chiesto proprio cosi', ripetila com'era."
