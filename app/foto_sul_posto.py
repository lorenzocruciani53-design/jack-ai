"""«Dentro ogni foto c'e' scritto il punto dove l'ho scattata»: quale foto e' di quale posto lo conta il programma (2/1/2027).

Chi fa la guida ha dodici foto e un Excel coi murales, ognuno con la sua latitudine e la sua longitudine. Le foto si leggevano come «una foto senza parole», e Jack rispondeva che il posto non si poteva sapere. Il telefono
pero' il punto ce lo scrive: il PC lo legge (file_pc.punto), e qui si misura da quale riga del foglio e' piu' vicina ogni foto.
- vuole(chiesto):  parla di foto e del posto dove sono state scattate: l'elenco si chiede col punto;
- visto(stato, testo) e tabelle(stato, testi):  le foto coi loro punti, e i fogli con le coordinate;
- nota(stato, chiesto):  quale foto e' di quale riga, a quanti metri, quali restano fuori e a chi manca; coi nomi nuovi gia' composti, se ha fatto vedere come li vuole («tipo «03 La lavandaia»»).
Nel dubbio (due posti alla stessa distanza, o troppo lontano) la foto resta fuori, e si dice. Solo regole. Sta sul server."""
from __future__ import annotations

import json
import math
import re

from . import numero_detto
from .quale_riga import liscio

DA_VERSIONE = 30                  # pc_strumenti.VERSIONE: da qui il PC legge il punto dentro alle foto
VICINO, TROPPO = 75.0, 2000       # metri: il telefono sbaglia di dieci o venti, in mezzo alle case anche di cinquanta
_FOTO = re.compile(r"\b(?:foto|fotografi[ae]|immagin[ei]|scatt[oi]|photos?|pictures?)\b")
_DOVE = r"dove(?! (?:hai|stanno|sta|si trov\w+|le hai|le ho mess\w|sono(?! stat))\b)"   # «dove sono le foto fatte a Natale?» cerca una cartella
_POSTO = re.compile(r"\b(?:gps|geolocalizza\w*|coordinate|latitudine|longitudine|geotag\w*|exif|metadati)\b|"
                    rf"\b(?:punto|(?<!al )posto|luogo|posizione|{_DOVE})\b[^.!?\n]{{0,50}}\b(?:scattat[aeo]|scatto|fatt[aeo]|presa|prese)\b|"
                    rf"\b(?:scattat[aeo]|scatto|fatt[aeo])\b[^.!?\n,]{{0,40}}\b(?:{_DOVE}|punto|(?<!al )posto|luogo|posizione)\b|"
                    r"\b(?:per|in base al|secondo il) (?:luogo|posto|posizione)\b|\bwhere (?:it was|they were|i took)\b")
# «Abbina le foto alle tappe», «quale foto e' stata scattata in quale tappa?», «assegna ogni foto alla fontana piu' vicina» (2/1/2027)
_LUOGHI = r"(?:punt[oi]|tapp[ae]|post[oi]|luogh?[oi]|percors[oi]|fontan[ae]|sentier[oi]|ferma(?:ta|te)|monument[oi]|citta|paes[ei]|spiagg[ei]a?|rifugi\w?|coordinate)"
_A_QUALE = re.compile(rf"\b(?:abbin|assegn|associ|colleg|attribu|divid|smist|raggrupp)\w{{0,8}} (?:[\w']{{1,15}} ){{0,3}}?(?:foto|fotografi[ae]|immagin[ei]|scatt[oi])\b[^.!?\n]{{0,40}}?\b(?:al|alla|allo|ai|alle|agli|per|a|in base al|in base alla|secondo) (?:[\w']{{1,12}} )?{_LUOGHI}\b|"
                      rf"\b(?:foto|fotografi[ae]|immagin[ei]|scatt[oi])\b[^.!?\n]{{0,40}}?\b(?:in|a|di|da) (?:qual[ei]?|che|ognun[oa]|ogni|ciascun[oa]) {_LUOGHI}\b")
_RIGA = re.compile(r"(?m)^- ([^\n]{1,200}?\.(?:jpe?g|heic|heif|tiff?|png|webp)) — [^\n]{0,80}?, (?:scattata nel punto (-?\d{1,2}\.\d{1,8}), (-?\d{1,3}\.\d{1,8})|(senza il punto dello scatto))", re.IGNORECASE)
_TESTA = re.compile(r"^([^\n(]{1,200}) \(([^\n)]{1,300})\)")
_LAT, _LON, _TUTTE = re.compile(r"lat(?:itudine|itude)?\.?"), re.compile(r"(?:lon|lng|long)(?:gitudine|gitude|g)?\.?"), re.compile(r"(?:coordinate?|posizione|punto|gps)(?: gps)?")
_ESEMPIO = re.compile(r"(?:\b(?:tipo|come|cosi'?|per esempio|ad esempio|esempio|es\.?|like)\b[^«\"“\n]{0,20})[«\"“]([^»\"”\n]{3,80})[»\"”]", re.IGNORECASE)
_VIETATI = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def vuole(chiesto) -> bool:
    t = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    return bool(_FOTO.search(t) and (_POSTO.search(t) or _A_QUALE.search(t)))


def visto(stato: dict, testo) -> bool:
    """Un elenco di foto coi punti, com'e' tornato dal PC."""
    testo = str(testo or "")[:90_000]
    righe = [(m[1], (float(m[2]), float(m[3])) if m[2] else None) for m in _RIGA.finditer(testo)]
    if not righe or not (t := _TESTA.match(testo)):
        return False
    if re.search(r"(?m)^… altri \d+: restringi|punto non ancora letto", testo):   # contate a meta', i numeri sarebbero falsi (2/1/2027: 120 foto invece di 123, e «del treno non ne hai»)
        return False
    stato.setdefault("foto_coi_punti", {})[t[1].strip()] = dict(righe[:400])
    return True


def _numero(x) -> float | None:
    try:
        return float(str(x).strip().replace(",", ".").replace("°", ""))
    except ValueError:
        return None


def _punto(riga: list[str], quali: tuple[int, ...]) -> tuple[float, float] | None:
    if len(quali) == 2:
        a, b = _numero(riga[quali[0]]), _numero(riga[quali[1]])
    else:
        pezzi = re.findall(r"-?\d{1,3}[.,]\d{2,8}", riga[quali[0]])
        a, b = (_numero(pezzi[0]), _numero(pezzi[1])) if len(pezzi) == 2 else (None, None)
    return (a, b) if a is not None and b is not None and -90 <= a <= 90 and -180 <= b <= 180 and (a or b) else None


def tabelle(stato: dict, testi: dict[str, str]) -> bool:
    nuove = False
    for dove, testo in list(testi.items())[:20]:
        for foglio, colonne, righe in numero_detto.fogli(testo):
            nomi = [liscio(c).strip() for c in colonne]
            lat, lon = (next((i for i, n in enumerate(nomi) if r.fullmatch(n)), None) for r in (_LAT, _LON))
            quali = (lat, lon) if lat is not None and lon is not None else tuple(i for i, n in enumerate(nomi) if _TUTTE.fullmatch(n))[:1]
            if quali and sum(bool(_punto(r, quali)) for r in righe) >= 2:
                stato["posti_del_foglio"] = {"dove": str(dove), "foglio": foglio, "colonne": colonne, "righe": righe[:1000], "quali": quali}
                nuove = True
    return nuove


def metri(a: tuple[float, float], b: tuple[float, float]) -> float:
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(x, math.radians(b[0] - a[0])) * 6_371_008.8


def _esempio(chiesto, colonne: list[str], righe: list[list[str]], quali) -> tuple[str, int, list[int]] | None:
    """«03 La lavandaia» -> ("{0} {1}", 2 cifre, le colonne): la riga da cui viene l'esempio dice quali colonne ci vanno."""
    for m in _ESEMPIO.finditer(str(chiesto or "")[:6000]):
        detto = re.sub(r"(?i)\.(?:jpe?g|png|heic)$", "", m[1].strip())
        for r in righe:
            resto, usate, cifre = detto, [], 0
            for i, c in sorted(enumerate(r), key=lambda x: -len(x[1])):   # prima i testi lunghi: il titolo, poi il numero
                c = c.strip()
                if i in quali or not c or c == "(vuota)":
                    continue
                if c.isdigit():
                    if n := re.search(rf"(?<!\d)0*{re.escape(c)}(?!\d)", resto):
                        resto, cifre = resto[:n.start()] + f"{{{i}}}" + resto[n.end():], len(n[0])
                        usate.append(i)
                elif len(c) > 2 and (p := liscio(resto).find(liscio(c))) >= 0 and len(liscio(resto)) == len(resto):
                    resto = resto[:p] + f"{{{i}}}" + resto[p + len(c):]
                    usate.append(i)
            if any(not r[i].strip().isdigit() for i in usate) and not re.search(r"[^\W\d_]{3}", re.sub(r"\{\d+\}", "", resto)):
                return resto, cifre, usate
    return None


def _nome(fatto: tuple[str, int, list[int]], riga: list[str]) -> str:
    forma, cifre, usate = fatto
    for i in usate:
        v = riga[i].strip()
        forma = forma.replace(f"{{{i}}}", v.zfill(cifre) if v.isdigit() else v)
    return re.sub(r"\s+", " ", _VIETATI.sub("", forma)).strip(" .")


def _chi(riga: list[str], quali) -> str:
    return " ".join(c for i, c in enumerate(riga) if i not in quali and c.strip() and c != "(vuota)")[:90]


def _in_coda(chiesto) -> bool:
    return bool(re.search(r"\b(?:1 e 2|uno e due|un numero|numerale|in fondo)\b", liscio(str(chiesto or "")[:6000])))


def abbina(stato: dict) -> dict | None:
    """{"di": {riga: [(foto, metri)]}, "fuori": [(foto, perche')]}: None se mancano le foto o il foglio."""
    foto, f = stato.get("foto_coi_punti"), stato.get("posti_del_foglio")
    if not foto or not f:
        return None
    dove = max(foto, key=lambda k: sum(p is not None for p in foto[k].values()))
    posti = [(i, p) for i, r in enumerate(f["righe"]) if (p := _punto(r, f["quali"]))]
    di, fuori = {}, []
    for n, p in list(foto[dove].items())[:400]:
        if p is None:
            fuori.append((n, "dentro non ha il punto dello scatto"))
            continue
        vicini = sorted((metri(p, q), i) for i, q in posti)[:2]
        quanto, i = vicini[0]
        if quanto > VICINO:
            fuori.append((n, f"il posto piu' vicino, {_chi(f['righe'][i], f['quali'])}, e' a {f'{quanto / 1000:.1f}'.replace('.', ',') + ' km' if quanto >= TROPPO else f'{quanto:.0f} metri'}"))
        elif len(vicini) > 1 and vicini[1][0] < max(quanto * 1.5, quanto + 5):
            fuori.append((n, f"sta fra {_chi(f['righe'][i], f['quali'])} ({quanto:.0f} metri) e {_chi(f['righe'][vicini[1][1]], f['quali'])} ({vicini[1][0]:.0f} metri): non si capisce"))
        else:
            di.setdefault(i, []).append((n, quanto))
    return {"cartella": dove, "di": di, "fuori": fuori, "mancano": [i for i, _q in posti if i not in di]}


def _quante(f: dict) -> int | None:
    return next((i for i, c in enumerate(f["colonne"]) if re.fullmatch(r"(?:n\.? ?|numero (?:di )?|quante )?(?:foto|fotografie)", liscio(c).strip())), None)


_SCRIVILO = re.compile(r"\b(?:scriv|segn|mett|aggiorn|compil|riemp|inser|aggiung|riport)\w*")
_UNA_SOLA = re.compile(r"(?<![\w-])([\w()-][\w() -]{0,60}?\.(?:jpe?g|heic|heif|tiff?|png|webp))\b", re.IGNORECASE)


def _una(chiesto, foto: dict) -> str:
    """«IMG_3.jpg, in che punto l'ho scattata?»: gli interessa quella."""
    dette = {n for m in _UNA_SOLA.finditer(str(chiesto or "")[:6000]) for n in foto if m[1].lower().endswith(n.lower())}
    return dette.pop() if len(dette) == 1 and not re.search(r"\b(?:tutte|ogni foto|ognuna|le foto)\b", liscio(str(chiesto or "")[:6000])) else ""


def nota(stato: dict, chiesto) -> tuple[str, list[tuple[str, dict]]]:
    """(la nota per l'AI, le chiamate pronte). Una volta: ("", []) se non c'e' tutto."""
    if stato.get("foto_abbinate") or not vuole(chiesto) or not (x := abbina(stato)):
        return "", []
    stato["foto_abbinate"] = x
    if una := _una(chiesto, stato["foto_coi_punti"][x["cartella"]]):
        stato["foto_ridette"] = True
        f = stato["posti_del_foglio"]
        sua = next((f"{_chi(f['righe'][i], f['quali'])}, a {m:.0f} metri" for i, v in x["di"].items() for n, m in v if n == una), "") or next((p for n, p in x["fuori"] if n == una), "")
        return f"\n\nIL POSTO DI «{una}», gia' misurato da un programma (il punto scritto dentro alla foto, contro le coordinate di «{f['dove']}»): {sua}.", []
    f, t = stato["posti_del_foglio"], liscio(str(chiesto or "")[:6000])
    righe = [f"- {_chi(f['righe'][i], f['quali'])}: {', '.join(f'{n} ({m:.0f} m)' for n, m in v)}" for i, v in sorted(x["di"].items())]
    fuori = [f"- {n}: {p}" for n, p in x["fuori"]]
    pronte = []
    fatto = _esempio(chiesto, f["colonne"], f["righe"], f["quali"]) if re.search(r"\b(?:rinomin\w*|nom[ei]|chiam\w+|rename)\b", t) else None
    if fatto and x["di"]:
        file, nomi = [], []
        for i, v in sorted(x["di"].items()):
            for k, (n, _m) in enumerate(sorted(v), 1):
                file.append(n)
                nomi.append(_nome(fatto, f["righe"][i]) + (f" {k}" if len(v) > 1 else "") + "." + n.rsplit(".", 1)[-1])
        if len({n.lower() for n in nomi}) == len(nomi):
            pronte.append(("pc_file_cambia", {"azione": "rinomina", "cartella": x["cartella"], "file": file, "nomi": nomi}))
            stato["nomi_dell_app"] = nomi
    gia = [r[q].strip() for r in f["righe"]] if (q := _quante(f)) is not None else []
    if q is not None and re.search(r"\bquant[eo]\b", t) and _SCRIVILO.search(t) and all(v in ("", "(vuota)") or v.isdigit() for v in gia):   # «mi dici quante ne ho?» non e' «scrivilo», e dove c'e' «da rifare» non si scrive sopra
        chiave = next((i for i in range(len(f["colonne"])) if i not in f["quali"] and i != q and len({r[i] for r in f["righe"]}) == len(f["righe"]) and any(re.search(r"[^\W\d_]{2}", r[i]) for r in f["righe"])), None)
        if chiave is not None:
            pronte.append(("pc_foglio", {"file": f["dove"], "che": "compila", "righe": [{f["colonne"][chiave]: r[chiave], f["colonne"][q]: len(x["di"].get(i, ()))} for i, r in enumerate(f["righe"]) if _punto(r, f["quali"])]}))
    detto = [f"\n\nFOTO E POSTI, gia' misurati da un programma (il punto dello scatto scritto dentro a ogni foto di «{x['cartella']}», contro le coordinate di «{f['dove']}»): usa questi, non rifarli a occhio.", *righe]
    if fuori:
        detto += ["Queste foto non sono di nessuno, o non si capisce: lasciale col loro nome, e nella risposta di' quali sono e perche'.", *fuori]
    if x["mancano"]:
        detto.append("Senza nessuna foto, da dire nella risposta: " + "; ".join(_chi(f["righe"][i], f["quali"]) for i in x["mancano"][:60]) + ".")
    if pronte:
        detto.append("Chiamate gia' pronte, falle tutte cosi' come sono:\n" + "\n".join(f"{n} {json.dumps(a, ensure_ascii=False)}" for n, a in pronte))
    return "\n".join(detto), pronte


def manca(stato: dict, risposta) -> str:
    """Nella risposta mancano le foto rimaste fuori, o i posti senza foto: glieli aveva chiesti."""
    x, t = stato.get("foto_abbinate"), liscio(str(risposta or "")[:20_000])
    if not x or stato.get("foto_ridette"):
        return ""
    f = stato["posti_del_foglio"]
    fuori = [n for n, _p in x["fuori"] if liscio(n.rsplit(".", 1)[0]) not in t][:20]
    parola = lambda r: max((c for i, c in enumerate(r) if i not in f["quali"] and re.search(r"[^\W\d_]{3}", c)), key=lambda c: len(re.findall(r"[^\W\d_]", c)), default="")  # noqa: E731
    vuoti = [_chi(f["righe"][i], f["quali"]) for i in x["mancano"] if not any(len(c) > 2 and liscio(c) in t for j, c in enumerate(f["righe"][i]) if j not in f["quali"] and re.search(r"[^\W\d_]{3}", c)) and parola(f["righe"][i])][:20]
    if not fuori and not vuoti:
        return ""
    stato["foto_ridette"] = True
    return ("(Controllo automatico di Jack, non dell'utente) Nella risposta manca " + " e ".join(p for p in (f"quali foto sono rimaste col loro nome, e perche': {', '.join(fuori)}" if fuori else "", f"quali sono rimasti senza foto: {'; '.join(vuoti)}" if vuoti else "") if p)
            + ". Riscrivi la risposta intera con queste cose dentro, in parole semplici.")
