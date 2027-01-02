"""«…e in fondo mettici la data del 4 gennaio 2027», e la data finiva a meta' del regolamento (1/1/2027).

Provando Jack con un'AI vera: un regolamento in Word che finisce con «Sabaudia, 12 marzo 2024» e la firma. L'AI ha usato «cambia_testo» per aggiungere una riga sotto a quella che aveva appena cambiato, all'articolo 5, e la data nuova e' rimasta li';
in fondo c'era ancora quella vecchia. Due cose che si vedono dalle parole, senza chiederle a un'AI:
- sistema():   «cerca» = una riga, «testo» = la stessa riga piu' altre sotto: non e' un cambio, e' un'aggiunta. Va in fondo se l'utente ha detto in fondo;
- la_vecchia(): si aggiunge solo una data, e in fondo al documento c'e' gia' «Sabaudia, 12 marzo 2024»: si cambia quella, e non ne restano due.
Nel dubbio resta com'e'."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio
from .stazioni import NOMI, SENZA_STAZIONE

_I = re.IGNORECASE
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_DATA = rf"(?:(?P<g>\d{{1,2}})(?:°|º|esimo)?\s{{1,3}}(?P<m>{'|'.join(_MESI)})\s{{1,3}}(?P<a>\d{{4}})|(?P<g2>\d{{1,2}})(?P<s>[/.-])(?P<m2>\d{{1,2}})(?P=s)(?P<a2>\d{{4}}|\d{{2}}))"
_UNA_DATA = re.compile(_DATA, _I)
# «Sabaudia, 12 marzo 2024», «Pisa, li' 12/03/2024», «Data: 12 marzo 2024». Il posto deve essere un posto vero: «Anna, 3 marzo 1980», «Scadenza: 31/12/2027», «Nata a Roma, 12 marzo 1980» hanno la stessa forma e non
# sono la data del documento (aggiungendo Ugo fra i compleanni spariva quello di Anna: il quarto ricontrollo, 1/1/2027)
_CHIUSURA = re.compile(rf"\s*(?:(?P<luogo>[^\W\d_][^\d,:\n]{{1,40}}?)\s?[, ]\s{{0,3}}(?P<li>l[iì]['’]?\s{{1,2}}|add[iì]['’]?\s{{1,2}}|il\s{{1,2}})?|(?:in )?data:?\s{{1,3}})?{_DATA}\s*\.?\s*", _I)
# «In fondo alla lista dei partecipanti», «alla fine dell'articolo 2»: in fondo a quel pezzo, non al documento.
_IN_FONDO = re.compile(r"\b(?:in fondo|alla fine|in calce|in basso|a pi[eè] di pagina|(?:come|nell['’])\s?ultima riga|at the (?:end|bottom))\b"
                       r"(?!\s(?:a|al|allo|alla|all['’]|ai|agli|alle|di|del|dello|della|dell['’]|dei|degli|delle|of|to)\b\s?(?!(?:tutto|(?:quest|quel|il|lo|la|the|this)\w{0,2}['’]?\s?)?(?:document|file|foglio|pagina|testo|tutto|regolament|letter|contratt|verbal|modul|volantin|avvis|word|nota|appunt|page|letter)\w*)[^\W\d_])", _I)
_ANCHE_L_ALTRA = re.compile(r"\b(?:sotto a(?:lla)?|accanto a(?:lla)?|dopo|lascia\w*|tieni|oltre a)\b[^.;!?\n]{0,30}\b(?:data|quella|vecchia|firma)\b|\b(?:un['’]altra|una seconda|(?<!cambia )(?<!cambiami )(?<!cambiare )(?<!aggiorna )(?<!aggiornami )(?<!aggiornare )(?<!correggi )(?<!sostituisci )(?<!modifica )(?<!modificami )(?<!modificare )(?<!cambi )(?<!aggiorni )(?<!modifichi )(?<!correggimi )(?<!sistema )(?<!sistemami )anche la) data\b", _I)
_DOCUMENTI = (".docx", ".odt")
_DI_TESTO = (".txt", ".md")


def _un_posto(luogo) -> str:
    """«Sabaudia» → «sabaudia», se e' un paese o una citta' vera. "" se no."""
    nome = re.sub(r"[^a-z]+", "_", liscio(str(luogo or ""))).strip("_")
    return nome if len(nome) > 1 and (nome in NOMI or nome in SENZA_STAZIONE or any(n.startswith(nome + "_") for n in NOMI)) else ""


def _di_chiusura(riga) -> re.Match | None:
    """La riga col luogo e la data, o con «Data: …», o la data da sola."""
    m = _CHIUSURA.fullmatch(str(riga or "")[:200])
    return m if m and (not m["luogo"] or _un_posto(m["luogo"]) or re.match(r"(?i)l[iì]|add", m["li"] or "") and len(m["luogo"].split()) < 4) else None


# «Aggiornato il 4 gennaio 2027»: l'utente aveva detto «mettici la data», e quella parola ce l'ha messa l'AI (1/1/2027)
_PAROLA_SUA = re.compile(r"\s*(?:(?:documento|regolamento|testo|data(?:\s(?:di|dell['’]))?)\s?)?(?:ultim[oa]\s)?(?:aggiorna(?:to|ta|mento)|modifica(?:to|ta)?|revision[ae]|rivist[oa]|versione|redatt[oa]|approvat[oa])(?:\s(?:al|il|in data|del|a|l[iì]))?\s?:?\s{0,2}", _I)


# «---» sopra alla data: una riga di trattini non e' testo, e la data restava un'aggiunta (1/1/2027)
_UNA_LINEA = re.compile(r"(?m)^[ \t]*[-–—_=*~•.]{2,}[ \t]*(?:\n|\Z)")


# «In fondo scrivi modificato il 4 gennaio 2027», «…scrivi che l'assemblea ha dato l'ok il 4 gennaio»: non e' la data del documento, e' una frase sua (il sesto ricontrollo, 1/1/2027)
_UNA_FRASE = re.compile(r"(?i)\b(?:modificat|cambiat|aggiornat|aggiornament|ultima modifica|revision|rivist|version|redatt|approvat|firmat|letto|valid[oa]|scad)")
# «Sotto la data metti anche la scadenza 12 marzo 2027», «la consegna il…»: quella e' un'altra data, e «Latina, 2 gennaio» diventava «Latina, 12 marzo» (il settimo ricontrollo, 1/1/2027)
_UN_ALTRA_DATA = re.compile(r"(?i)\b(?:scadenz\w+|scade|consegn\w+|riunion\w+|appuntament\w+|assemblea|convocazion\w+|entro|termine|inizio|fine lavori|partenz\w+|arriv\w+|pagament\w+|rata|nascita|nat[oa]|evento|festa|gara|visita|deadline|due date|delivery|meeting)\b(?![^.;\n]{0,30}\b(?:mett\w+|scriv\w+|aggiung\w+) (?:la |anche la )?data\b)")
_UNA_FRASE_SENZA_DATA = re.compile(r"(?i)\b(?:ok|fatt[oa]|quando|visto)\b|\bche\s")
# «In fondo non mettere la data, la scrivo io a penna», «togli la data», «l'ho già messa io»
_NON_LA_VUOLE = re.compile(r"(?i)\bnon (?:(?:ci|la|le|mi|ce la|me la) )?(?:mett|serv|scriv|vogl|aggiung|inser|va\b|occorr|cambi|tocc)|\blasci\w*|\b(?:la |ce la |l['’]ho )?(?:scrivo|metto|messa|messo|aggiungo|scritta|aggiunta) (?:gi[aà] |poi |dopo )?io\b|\bl['’]ho gi[aà]\b|"
                           r"\b(?:togli|leva|cancella|elimina|rimuovi)(?:la|re|rla|mi)?\b|"
                           # «cambia la data del 12 marzo con quella di oggi», «è ancora quella del 12 marzo», «che data c'è?»: quella e' la vecchia (il sesto ricontrollo, 1/1/2027)
                           r"\bcon (?:quella di|la data di|il giorno di) oggi\b|\b(?:cambi|sostitu)\w+ (?:la |quella )?(?:data )?(?:del|vecchi)|\bancora (?:quella|la data|scritt\w)|\b(?:che|quale) data c['’]")


def _dove_parla_della_data(chiesto) -> str:
    """La frase col «in fondo»; se non c'e', quella con la data."""
    frasi = re.split(r"(?:[;!?\n]|\.(?!\w))\s?", str(chiesto or "")[:6000])
    return next((f for f in frasi if _IN_FONDO.search(f) and _UNA_DATA.search(f)), "") or next((f for f in frasi if _IN_FONDO.search(f)), "") or next((f for f in frasi if _UNA_DATA.search(f)), "")


def _una_frase_sua(chiesto) -> bool:
    frase = _dove_parla_della_data(chiesto)
    return not re.search(r"(?i)\bdat[ae]\b", frase) and bool(_UNA_FRASE.search(frase) or _UNA_FRASE_SENZA_DATA.search(frase))


def _sola(testo, chiesto) -> str:
    """La data senza la parola che l'utente non ha detto. Se l'ha detta, resta."""
    t = _UNA_LINEA.sub("", str(testo or "")[:4000]).strip()
    m = _PAROLA_SUA.match(t[:120])
    return t[m.end():] if m and _UNA_DATA.match(t, m.end()) and not _una_frase_sua(chiesto) and not _UNA_FRASE.search(_dove_parla_della_data(chiesto)) else t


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


def _colla_firma(testo) -> tuple[str, list[str]]:
    """(la riga della data, le altre) di un pezzo di poche righe corte: «Sabaudia, 4 gennaio 2027 / Il presidente / Oreste Marini». ("", []) = non e' una chiusura."""
    righe = [r.strip() for r in _UNA_LINEA.sub("", str(testo or "")[:1000]).splitlines() if r.strip()]
    date = [r for r in righe if _di_chiusura(r)]
    return (date[0], [r for r in righe if r != date[0]]) if 2 <= len(righe) <= 6 and len(date) == 1 and all(len(r) <= 60 for r in righe) else ("", [])


def solo_una_data(a: dict, chiesto) -> bool:
    """Si sta aggiungendo in fondo a un documento una data, da sola o con la firma: prima si guarda se ce n'e' gia' una."""
    if riga := _colla_firma(a.get("testo"))[0]:
        a = {**a, "testo": riga}
    return (_uno(a).lower().endswith(_DOCUMENTI + _DI_TESTO) and str(a.get("in_fondo")).lower() in ("true", "1", "si", "sì") and bool(_di_chiusura(_sola(a.get("testo"), chiesto)))
            and not _ANCHE_L_ALTRA.search(str(chiesto or "")[:6000]) and not _una_frase_sua(chiesto) and not _un_altra_data(a.get("testo"), chiesto))


def _un_altra_data(testo, chiesto) -> bool:
    """La data che si sta scrivendo l'ha detta come scadenza, consegna o riunione, e non come data del documento."""
    if not (nuova := _UNA_DATA.search(str(testo or "")[:400])):
        return False
    t = str(chiesto or "")[:6000]
    for d in _UNA_DATA.finditer(t):
        if _di_che_giorno(d) == _di_che_giorno(nuova):
            prima = re.split(r"[.;!?\n]\s|,\s(?!\d)", t[max(0, d.start() - 90):d.start()])[-1]
            if (x := list(_UN_ALTRA_DATA.finditer(prima))) and not re.search(r"(?i)\bdata\b(?! (?:di|della|del) )", prima[x[-1].end():]):
                return True
    return False


def _come_quella(vecchia: re.Match, nuova: re.Match) -> str:
    """La data nuova, scritta come quella di prima: «12/03/2024» → «04/01/2027», «12 marzo 2024» → «4 gennaio 2027»."""
    g, m, a = int(nuova["g"] or nuova["g2"]), _MESI.index(nuova["m"].lower()) + 1 if nuova["m"] else int(nuova["m2"]), int(nuova["a"] or nuova["a2"])
    a += 2000 if a < 100 else 0
    if vecchia["m"]:
        mese = _MESI[(m - 1) % 12]
        return f"{g} {mese.capitalize() if vecchia['m'][0].isupper() else mese} {a}"
    due = len(vecchia["g2"]) == 2 and len(vecchia["m2"]) == 2
    return f"{g:02d}{vecchia['s']}{m:02d}{vecchia['s']}{a if len(vecchia['a2']) == 4 else a % 100:02d}" if due else f"{g}{vecchia['s']}{m}{vecchia['s']}{a if len(vecchia['a2']) == 4 else a % 100}"


def _di_che_giorno(m: re.Match) -> tuple[int, int, int]:
    a = int(m["a"] or m["a2"])
    return int(m["g"] or m["g2"]), _MESI.index(m["m"].lower()) + 1 if m["m"] else int(m["m2"]), a + 2000 if a < 100 else a


def manca(stato: dict, risposta, chiesto) -> str:
    """Ha detto «in fondo mettici la data del 4 gennaio 2027», e Jack finisce senza averla messa, o gli chiede come la vuole scritta (1/1/2027). "" = c'e', o non l'ha chiesta."""
    voluta = None
    for frase in re.split(r"[.;!?\n]\s", str(chiesto or "")[:6000]):
        if _IN_FONDO.search(frase) and re.search(r"(?i)\bdat[ae]\b", frase) and not _NON_LA_VUOLE.search(frase) and len(date := list(_UNA_DATA.finditer(frase))) == 1:
            voluta = date[0]
    if not voluta:
        return ""
    nomi, fatte = {}, []
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            try:
                a = json.loads((c.get("function") or {}).get("arguments") or "{}")
            except (ValueError, TypeError, RecursionError):
                continue
            if not isinstance(a, dict):
                continue
            if (f := _uno(a)).lower().endswith(_DOCUMENTI + _DI_TESTO):
                nomi[re.split(r"[\\/]", f)[-1].lstrip("*").lower()] = f
            if str((c.get("function") or {}).get("name") or "") not in ("pc_file_leggi", "calcola", "cerca_web"):
                fatte += [_di_che_giorno(d) for d in _UNA_DATA.finditer(json.dumps(a, ensure_ascii=False, default=str)[:60_000])]
    letti = [t for d, t in (stato.get("documenti_letti") or {}).items() if str(d).lower().endswith(_DOCUMENTI + _DI_TESTO)]
    if len(nomi) != 1 or _di_che_giorno(voluta) in fatte or any(_di_che_giorno(voluta) == _di_che_giorno(d) for t in letti for d in _UNA_DATA.finditer(str(t)[-600:])):
        return ""
    return (f"L'utente l'ha gia' detto: in fondo al documento ci va la data «{voluta[0]}», e non c'e' ancora. Mettila adesso, senza chiedergli come la vuole scritta: pc_file_cambia con "
            + json.dumps({"azione": "scrivi", "file": next(iter(nomi.values())), "testo": voluta[0], "in_fondo": True}, ensure_ascii=False)
            + ". Se in fondo c'e' gia' una data, l'app cambia quella e tiene il suo aspetto. Poi racconta all'utente tutto quello che hai cambiato.")


def la_vecchia(a: dict, scritto, chiesto="") -> tuple[dict, str] | None:
    """(il cambio da fare, che cosa dirne) quando in fondo c'e' gia' la riga col luogo e la data. scritto: il documento com'e' adesso."""
    righe = [r.strip() for r in str(scritto or "").splitlines() if r.strip()]
    ultime = [(r, m) for r in righe[max(len(righe) - 8, len(righe) // 2):] if len(r) < 90 and (m := _di_chiusura(r)) and _UNA_DATA.match(r) is None]
    riga, altre = _colla_firma(a.get("testo"))
    if riga:   # la data nuova e, sotto, la firma che c'e' gia': tutta la chiusura si ritrovava due volte (1/1/2027)
        if any(liscio(x) not in {liscio(r) for r in righe[-8:]} for x in altre):
            return None
        a = {**a, "testo": riga}
    a = {**a, "testo": _sola(a.get("testo"), chiesto)}
    nuova = _UNA_DATA.search(str(a.get("testo") or "")[:200])
    if len(ultime) != 1 or not nuova or sum(r == ultime[0][0] for r in righe) != 1:
        return None
    riga, m = ultime[0]
    if (suo := _di_chiusura(a.get("testo"))) is None or suo["luogo"] and _un_posto(suo["luogo"]) != _un_posto(m["luogo"]):   # un altro posto, o un'altra cosa: resta un'aggiunta
        return None
    data = _UNA_DATA.search(riga)
    if not 1 <= int(nuova["g"] or nuova["g2"]) <= 31 or nuova["m2"] and not 1 <= int(nuova["m2"]) <= 12:
        return None
    dopo = riga[:data.start()] + _come_quella(data, nuova) + riga[data.end():]
    if dopo == riga:
        return None
    return ({k: v for k, v in a.items() if k not in ("in_fondo", "in_cima", "cerca", "testo", "sostituisci")} | {"azione": "cambia_testo", "cerca": riga, "testo": dopo},
            f" (In fondo al documento c'era gia' «{riga}»: ho cambiato la data li', e adesso dice «{dopo}». Un'altra data sotto non serve.)")
