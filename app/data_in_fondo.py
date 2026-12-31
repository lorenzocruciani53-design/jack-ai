"""«…e in fondo mettici la data del 4 gennaio 2027», e la data finiva a meta' del regolamento (1/1/2027).

Provando Jack con un'AI vera: un regolamento in Word che finisce con «Sabaudia, 12 marzo 2024» e la firma. L'AI ha usato «cambia_testo» per aggiungere una riga sotto a quella che aveva appena cambiato, all'articolo 5, e la data nuova e' rimasta li';
in fondo c'era ancora quella vecchia. Due cose che si vedono dalle parole, senza chiederle a un'AI:
- sistema():   «cerca» = una riga, «testo» = la stessa riga piu' altre sotto: non e' un cambio, e' un'aggiunta. Va in fondo se l'utente ha detto in fondo;
- la_vecchia(): si aggiunge solo una data, e in fondo al documento c'e' gia' «Sabaudia, 12 marzo 2024»: si cambia quella, e non ne restano due.
Nel dubbio resta com'e'."""
from __future__ import annotations

import re

_I = re.IGNORECASE
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_DATA = rf"(?:(?P<g>\d{{1,2}})(?:°|º|esimo)?\s{{1,3}}(?P<m>{'|'.join(_MESI)})\s{{1,3}}(?P<a>\d{{4}})|(?P<g2>\d{{1,2}})(?P<s>[/.-])(?P<m2>\d{{1,2}})(?P=s)(?P<a2>\d{{4}}|\d{{2}}))"
_UNA_DATA = re.compile(_DATA, _I)
# «Sabaudia, 12 marzo 2024», «Pisa, li' 12/03/2024», «Data: 12 marzo 2024». Senza niente davanti puo' essere il titolo di un giorno di un diario
_CHIUSURA = re.compile(rf"\s*(?P<luogo>(?!(?:luned|marted|mercoled|gioved|venerd|sabato|domenica|dal |al |entro |scad))[^\W\d_][^\d,:\n]{{1,40}}(?:[,:]|\s(?=l[iì]\b)|\s(?=il\b)|\s(?=addì))\s{{0,3}}(?:l[iì]['’]?\s{{1,2}}|il\s{{1,2}}|add[iì]['’]?\s{{1,2}})?){_DATA}\s*\.?\s*", _I)
_SOLO_DATA = re.compile(rf"\s*(?:[^\W\d_][^\d,:\n]{{1,40}}[,:]\s{{0,3}})?(?:l[iì]['’]?\s{{1,2}}|il\s{{1,2}}|add[iì]['’]?\s{{1,2}})?{_DATA}\s*\.?\s*", _I)
_IN_FONDO = re.compile(r"\b(?:in fondo|alla fine|in calce|in basso|a pi[eè] di pagina|(?:come|nell['’])\s?ultima riga|at the (?:end|bottom))\b", _I)
_ANCHE_L_ALTRA = re.compile(r"\b(?:sotto a(?:lla)?|accanto a(?:lla)?|dopo|lascia\w*|tieni|oltre a)\b[^.;!?\n]{0,30}\b(?:data|quella|vecchia|firma)\b|\b(?:un['’]altra|una seconda|anche la) data\b", _I)
_DOCUMENTI = (".docx", ".odt")
_DI_TESTO = (".txt", ".md")


def _uno(a: dict) -> str:
    f = a.get("file")
    f = f[0] if isinstance(f, list) and len(f) == 1 else f
    return f if isinstance(f, str) else ""


def _voluto_in_fondo(testo: str, chiesto: str) -> bool:
    """Nella frase dove ha detto «in fondo» ci sono le cose che si stanno aggiungendo."""
    nuove = set(re.findall(r"[^\W_]{2,}", testo.lower())) - {"euro", "di", "il", "la", "le", "un", "una", "del", "della", "per", "con", "che", "non"}
    for frase in re.split(r"[.;!?\n]\s", chiesto):
        if (m := _IN_FONDO.search(frase)) and nuove:
            dette = set(re.findall(r"[^\W_]{1,}", frase[max(0, m.start() - 160):m.end() + 240].lower()))
            if 2 * len({p for p in nuove if p.lstrip("0") in dette or p in dette}) > len(nuove):   # «aggiungi in fondo il pane», e sta aggiungendo il caffe': quello no
                return True
    return False


def sistema(a: dict, chiesto) -> dict | None:
    """Un «cambia_testo» che in realta' aggiunge righe sotto a una che resta uguale: l'aggiunta com'e' da fare. None = e' un cambio vero."""
    nome = _uno(a).lower()
    cerca, testo = str(a.get("cerca") or "").strip(), str(a.get("testo") or "").replace("\r\n", "\n")
    if not nome.endswith(_DOCUMENTI + _DI_TESTO) or not cerca or "\n" in cerca or not testo.strip().startswith(cerca):
        return None
    resto = testo.strip()[len(cerca):]
    if not re.match(r"[ \t]*\n", resto) or not resto.strip():
        return None
    in_fondo = _voluto_in_fondo(resto, str(chiesto or "")[:6000])
    if not in_fondo and not nome.endswith(_DOCUMENTI):
        return None   # in un file di testo l'a capo si scrive cosi' com'e'
    resto = re.sub(r"\n{2,}", "\n", resto.strip()) if nome.endswith(_DOCUMENTI) else resto.strip("\n")
    return {k: v for k, v in a.items() if k not in ("cerca", "testo", "dappertutto", "frase_sua")} | {"azione": "scrivi", "testo": resto} | ({"in_fondo": True} if in_fondo else {"cerca": cerca})


def solo_una_data(a: dict, chiesto) -> bool:
    """Si sta aggiungendo in fondo a un documento una data e basta: prima si guarda se ce n'e' gia' una."""
    return (_uno(a).lower().endswith(_DOCUMENTI + _DI_TESTO) and str(a.get("in_fondo")).lower() in ("true", "1", "si", "sì") and bool(_SOLO_DATA.fullmatch(str(a.get("testo") or "")[:200]))
            and not _ANCHE_L_ALTRA.search(str(chiesto or "")[:6000]))


def _come_quella(vecchia: re.Match, nuova: re.Match) -> str:
    """La data nuova, scritta come quella di prima: «12/03/2024» → «04/01/2027», «12 marzo 2024» → «4 gennaio 2027»."""
    g, m, a = int(nuova["g"] or nuova["g2"]), _MESI.index(nuova["m"].lower()) + 1 if nuova["m"] else int(nuova["m2"]), int(nuova["a"] or nuova["a2"])
    a += 2000 if a < 100 else 0
    if vecchia["m"]:
        mese = _MESI[(m - 1) % 12]
        return f"{g} {mese.capitalize() if vecchia['m'][0].isupper() else mese} {a}"
    due = len(vecchia["g2"]) == 2 and len(vecchia["m2"]) == 2
    return f"{g:02d}{vecchia['s']}{m:02d}{vecchia['s']}{a if len(vecchia['a2']) == 4 else a % 100:02d}" if due else f"{g}{vecchia['s']}{m}{vecchia['s']}{a if len(vecchia['a2']) == 4 else a % 100}"


def la_vecchia(a: dict, scritto) -> tuple[dict, str] | None:
    """(il cambio da fare, che cosa dirne) quando in fondo c'e' gia' la riga col luogo e la data. scritto: il documento com'e' adesso."""
    righe = [r.strip() for r in str(scritto or "").splitlines() if r.strip()]
    ultime = [(r, m) for r in righe[max(len(righe) - 8, len(righe) // 2):] if len(r) < 90 and (m := _CHIUSURA.fullmatch(r))]
    nuova = _UNA_DATA.search(str(a.get("testo") or "")[:200])
    if len(ultime) != 1 or not nuova or sum(r == ultime[0][0] for r in righe) != 1:
        return None
    riga, m = ultime[0]
    data = _UNA_DATA.search(riga)
    if not 1 <= int(nuova["g"] or nuova["g2"]) <= 31 or nuova["m2"] and not 1 <= int(nuova["m2"]) <= 12:
        return None
    dopo = riga[:data.start()] + _come_quella(data, nuova) + riga[data.end():]
    if dopo == riga:
        return None
    return ({k: v for k, v in a.items() if k not in ("in_fondo", "in_cima", "cerca", "testo", "sostituisci")} | {"azione": "cambia_testo", "cerca": riga, "testo": dopo},
            f" (In fondo al documento c'era gia' «{riga}»: ho cambiato la data li', e adesso dice «{dopo}». Un'altra data sotto non serve.)")
