"""«La canzone e' troppo alta: me la abbassi di un tono?»: gli accordi sopra alle parole li sposta un programma (2/1/2027).

Con un'AI vera: da Re a Do, e tre accordi su trenta sbagliati (La/Do# era diventato Sol/Do, Mi- era diventato Fa-). Sul palco si sente. Le regole sono fisse:
- di_quanto(chiesto, testo):   i semitoni, e di quanti nomi di nota si scende: «un tono sotto», «mezzo tono su», «portala in Sol»;
- sposta(testo, di):           solo gli accordi, ognuno sopra alla sua sillaba. «Re senza trono», «La sera scende» sono parole, e restano;
- nota(stato, chiesto, testi): il file gia' pronto per l'AI, che lo scrive mettendo «FILE PREPARATO» al posto del testo (file_preparato.py);
- fermo(stato, a):             l'ha riscritto a mano, e un accordo non torna. Una volta sola.
Note italiane (Re, Fa#-, Sib7+) e inglesi (D, F#m, Bbmaj7). Solo un pezzo, il capotasto, due cose diverse: decide l'AI. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_ITA, _ING = ("Do", "Re", "Mi", "Fa", "Sol", "La", "Si"), ("C", "D", "E", "F", "G", "A", "B")
_NATURALI = (0, 2, 4, 5, 7, 9, 11)
_SEGNO = {"#": 1, "♯": 1, "b": -1, "♭": -1, "": 0, "diesis": 1, "bemolle": -1, "##": 2, "bb": -2}
_SCRITTO = {-1: "b", 0: "", 1: "#"}
_RESTO = r"(?:maj|min|dim|aug|sus|add|m|M|-|\+|°|ø|Δ|[#b♯♭]?\d{1,2}|\((?:[#b♯♭]?\d{1,2},?){1,3}\)){0,6}"
_UNO = {"ita": re.compile(rf"(Do|Re|Mi|Fa|Sol|La|Si|DO|RE|MI|FA|SOL|LA|SI)(##|bb|[#b♯♭])?({_RESTO})(?:(/)(Do|Re|Mi|Fa|Sol|La|Si|DO|RE|MI|FA|SOL|LA|SI)([#b♯♭])?)?"),
        "ing": re.compile(rf"([A-G])(##|bb|[#b♯♭])?({_RESTO})(?:(/)([A-G])([#b♯♭])?)?")}
_ALTRO = re.compile(r"[|/%:.,*~–—-]{1,4}|\(?[x×]\s?\d{1,2}\)?|\(?\d{1,2}\s?[x×]\)?|N\.?C\.?|\.{3}|…|->|→|\((?:\d{1,2}|due|tre|quattro|una|bis|rit|stop)\.?|(?:volt[ae]|times?|battut[ae])\)?|\(bis\)", re.I)
_ETICHETTA = re.compile(r"\s{0,12}[^\W\d_][\w '’./()-]{0,30}[:=]\s{0,8}(?=\S)")
_TONALITA = re.compile(r"(?i)^(\s{0,8}(?:tonalit[aà]['’]?|tono|key|chiave|in)\s{0,3}[:=]?\s{0,3}(?:di |in |of )?)((?:do|re|mi|fa|sol|la|si|[A-G])(?:[#b♯♭])?m?-?)(?=(?:\s{1,3}(?:maggiore|minore|maj\w*|min\w*))?\s{0,4}(?:[,;.(|].{0,80})?$)")
_PARENTESI = re.compile(r"\[([^\[\]\s]{1,16})\]")
_TABLATURA = re.compile(r"^\s{0,6}(?:[eEBGDAbgda]|Mi|Si|Sol|Re|La)?\s{0,2}\|[-\dhpbx/\\~|() ]{8,}|[\s:=(][xX0-9]{6}(?:\)|\s|$)")

_N = r"(mezzo tono|(?:un |mezzo |\d{1,2} |due |tre |quattro |cinque |sei )?semiton[oi]|(?:un|due|tre|1|2|3) ton[oi](?: e mezzo)?|(?:a |one |two |three |half a |a half |a whole |half |whole )?(?:half |whole )?(?:steps?|semitones?|tones?))"
_GIU = re.compile(rf"\b(?:abbass\w*|cal(?:a|i|o|are|ala|ami|amela|iamo|iamola)\b|scend\w*|(?:port|tir|mett|trasport|spost)\w* (?:\w+ )?(?:piu )?(?:giu|sotto|in basso)|lower\w*|(?:bring|take|move|transpos)\w* (?:\w+ ){{0,3}}down)\b[^.!?\n]{{0,60}}?\b{_N}\b|\b{_N} (?:piu )?(?:sotto|bass[ao]|giu|in meno|in basso|down|lower|below)\b")
_SU = re.compile(rf"\b(?:alz\w*|sal(?:i|ire|iamo|ila|ga)\b|(?:port|tir|mett|trasport|spost)\w* (?:\w+ )?(?:piu )?(?:su|sopra|in alto)|raise\w*|(?:bring|take|move|transpos)\w* (?:\w+ ){{0,3}}up)\b[^.!?\n]{{0,60}}?\b{_N}\b|\b{_N} (?:piu )?(?:sopra|alt[ao]|su|in piu|in alto|up|higher|above)\b")
_IN_NOTA = re.compile(r"\b(?:trasport\w*|traspon\w*|port\w*|mett\w*|cambi\w*|riscriv\w*|pass\w*|transpos\w*|vorrei|voglio|serve|far\w*)\b[^.!?\n]{0,60}?\b(?:in|nella tonalita di|to|a) (do|re|mi|fa|sol|la|si|[a-g])(#|b| diesis| bemolle| sharp| flat)?(?: (maggiore|minore|major|minor))?(?=\s?[.,;:!?\n]|$| (?:che|perche|cosi|con|e|per|invece|al posto)\b)")
_PARLA = re.compile(r"\b(?:accord[oi]|canzon[ei]|tonalita|chitarra|pianoforte|canto|voce|brano|brani|spartit\w+|chords?|songs?|transpos\w+|traspon\w+|strofa|ritornell\w+)\b")
_SOLO_UN_PEZZO = re.compile(r"\b(?:solo|soltanto|only) (?!(?:gli |i |le |the )?(?:accord|chord|not[ae]\b|quell|se\b|che\b|un |mezzo|due))|\b(?:dal(?:la|l'ultimo)?|from the) [^.!?\n]{1,30}\bin poi\b|\bcapotast\w*|\bcapo\b|\b(?:tranne|eccetto|except)\b")
MASSIMO = 400_000


def _quanti(x: str) -> int:
    x = x.strip()
    if x in ("mezzo tono", "semitono", "un semitono", "mezzo semitono") or re.fullmatch(r"(?:a |one )?(?:half (?:a )?)(?:step|tone)|a half (?:step|tone)|(?:a |one )?semitone", x):
        return 1
    numero = next((n for p, n in (("quattro", 4), ("cinque", 5), ("sei", 6), ("due", 2), ("two", 2), ("tre", 3), ("three", 3)) if x.startswith(p)), int(m[0]) if (m := re.match(r"\d{1,2}", x)) else 1)
    return numero if "semiton" in x or "half" in x else numero * 2 + ("e mezzo" in x)


def _accordo(t: str, lingua: str) -> re.Match | None:
    return _UNO[lingua].fullmatch(t)


def _nudo(t: str) -> tuple[str, str, str]:
    """«(Re7)» → ( Re7 )"""
    m = re.fullmatch(r"(\(?)(.*?)([),;*]{0,3})", t)
    davanti, dentro, dietro = m[1], m[2], m[3]
    if dietro.startswith(")") and "(" in dentro and not davanti:   # «Re7(9)»
        return davanti, dentro + ")", dietro[1:]
    return davanti, dentro, dietro


def _pezzi(riga: str, lingua: str) -> list[tuple[int, str, re.Match | None]] | None:
    """[(colonna, com'e' scritto, l'accordo)] se e' una riga di accordi, se no None."""
    if len(riga) > 400 or not riga.strip():
        return None
    da = m.end() if (m := _ETICHETTA.match(riga)) else 0
    fuori, accordi = [(0, riga[:da].rstrip(), None)] if da else [], []
    for p in re.finditer(r"\S+", riga[da:]):
        a = _accordo(_nudo(p[0])[1], lingua)
        if not a and not _ALTRO.fullmatch(p[0]):
            return None
        fuori.append((da + p.start(), p[0], a))
        accordi += [a[0]] if a else []
    if not accordi or len(accordi) > 1 and len(set(accordi)) == 1 and "   " not in riga.strip() and accordi[0] in ("La", "Si", "Do", "Re", "Mi", "Fa", "Sol") and not da:   # «La La La»: si canta
        return None
    return fuori


def _che_lingua(righe: list[str]) -> str:
    conta = {k: sum(len([1 for _c, _t, a in p if a]) for r in righe if (p := _pezzi(r, k))) + sum(bool(_accordo(x, k)) for r in righe for x in _PARENTESI.findall(r)) for k in _UNO}
    vince = max(conta, key=lambda k: conta[k])
    return vince if conta[vince] >= 2 else ""


def _nota(nome: str, segno: str) -> tuple[int, int]:
    """(la lettera 0-6, i semitoni da Do)"""
    n = nome.capitalize()
    k = _ITA.index(n) if n in _ITA else _ING.index(nome.upper())
    return k, (_NATURALI[k] + _SEGNO.get((segno or "").strip(), 0)) % 12


def _scrivi(nome: str, segno: str, lettere: int, semi: int, diesis: bool) -> str:
    k, suono = _nota(nome, segno)
    nuovo, nota = (suono + semi) % 12, (k + lettere) % 7
    diff = (nuovo - _NATURALI[nota] + 6) % 12 - 6
    if abs(diff) > 1 or (nota, diff) in ((2, 1), (6, 1), (0, -1), (3, -1)):   # Mi#, Si#, Dob, Fab, e i doppi: col nome che si legge
        nota, diff = next((i, 0) for i in range(7) if _NATURALI[i] == nuovo) if nuovo in _NATURALI else next((i, 1) for i in range(7) if _NATURALI[i] + 1 == nuovo) if diesis else next((i, -1) for i in range(7) if (_NATURALI[i] - 1) % 12 == nuovo)
    nomi = _ITA if nome.capitalize() in _ITA else _ING
    return (nomi[nota].upper() if nome.isupper() and len(nome) > 1 else nomi[nota]) + _SCRITTO[diff].replace("#", "♯" if segno == "♯" else "#").replace("b", "♭" if segno == "♭" else "b")


_MAGGIORI, _MINORI = {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 5, 9: 5, 10: 6, 11: 6}, {0: 0, 1: 0, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4, 9: 5, 10: 6, 11: 6}   # come si chiama di solito la tonalita': Mib maggiore, ma Sol# minore


def _tonica(righe: list[str], lingua: str) -> tuple[str, str, bool] | None:
    """(la nota, il segno, minore): quella scritta, se no l'accordo con cui comincia o finisce."""
    for r in righe[:40]:
        if m := _TONALITA.match(r):
            if (a := _UNO["ita"].match(m[2].capitalize()) or _UNO["ing"].match(m[2][:1].upper() + m[2][1:])) and a[1]:
                return a[1], a[2] or "", bool(re.search(r"(?i)\bmin", r[m.end():]) or m[2][-1:] in "m-")
    tutti = [a for r in righe for _c, _t, a in _pezzi(r, lingua) or [] if a] + [a for r in righe for x in _PARENTESI.findall(r) if (a := _accordo(x, lingua))]
    if not tutti:
        return None
    primo, ultimo = tutti[0], tutti[-1]
    a = ultimo if sum(x[1] == ultimo[1] and x[2] == ultimo[2] for x in tutti) >= sum(x[1] == primo[1] and x[2] == primo[2] for x in tutti) else primo
    return a[1], a[2] or "", bool(re.match(r"m(?!aj)|-|min", a[3] or ""))


def di_quanto(chiesto, testo="") -> tuple[int, int] | None:
    """(i semitoni, di quante lettere si sposta il nome): «un tono sotto» da Re → (-2, -1). None = non si capisce, o non e' per tutta la canzone."""
    piano = re.sub(r"\s+", " ", liscio(str(chiesto or "")[:6000])).replace("piu'", "piu").replace("tonalita'", "tonalita").replace("giu'", "giu").replace("’", "'")
    righe = str(testo or "")[:MASSIMO].replace("\r\n", "\n").split("\n")
    if not _PARLA.search(piano) or _SOLO_UN_PEZZO.search(piano) or not (lingua := _che_lingua(righe)) or not (tonica := _tonica(righe, lingua)):
        return None
    lettera, suono = _nota(tonica[0], tonica[1])
    trovati = {-_quanti(m[1] or m[2]) for m in _GIU.finditer(piano)} | {_quanti(m[1] or m[2]) for m in _SU.finditer(piano)}
    verso = {(_nota(m[1] if m[1] in ("do", "re", "mi", "fa", "sol", "la", "si") else m[1].upper(), (m[2] or "").strip().replace("sharp", "diesis").replace("flat", "bemolle"))) for m in _IN_NOTA.finditer(piano)}
    if not trovati and len(verso) == 1:
        k, arrivo = verso.pop()
        di = (arrivo - suono + 6) % 12 - 6
        giu, su = bool(re.search(r"\b(?:troppo alt\w|abbass\w+|piu bass\w|giu)\b", piano)), bool(re.search(r"\b(?:troppo bass\w|alz\w+|piu alt\w)\b", piano))
        di = di - 12 if giu and not su and di > 0 else di + 12 if su and not giu and di < 0 else di
        return (di, (k - lettera) % 7) if di else None
    if len(trovati) != 1 or len(verso) > 1 or not 0 < abs(di := trovati.pop()) < 12:
        return None
    arrivo = (suono + di) % 12
    if verso and next(iter(verso))[1] != arrivo:
        return None
    return di, ((_MINORI if tonica[2] else _MAGGIORI)[arrivo] - lettera) % 7


def sposta(testo, di: tuple[int, int]) -> dict:
    """{"testo", "quanti", "tonalita": (prima, dopo), "a_mano": le righe che un programma non sa spostare}. {} = accordi non ce n'e'."""
    semi, lettere = di
    grezzo = str(testo or "")
    righe = grezzo.replace("\r\n", "\n").split("\n")
    if len(grezzo) > MASSIMO or not (lingua := _che_lingua(righe)) or not (tonica := _tonica(righe, lingua)):
        return {}
    arrivo = _scrivi(tonica[0], tonica[1], lettere, semi, True)
    diesis = arrivo[-1:] not in "b♭" and not (arrivo in ("Fa", "F") and not tonica[2] or arrivo in ("Re", "Sol", "Do", "Fa", "D", "G", "C", "F") and tonica[2])
    nuovo = lambda a: _scrivi(a[1], a[2] or "", lettere, semi, diesis) + a[3] + (f"/{_scrivi(a[5], a[6] or '', lettere, semi, diesis)}" if a[4] else "")  # noqa: E731
    fuori, quanti, a_mano = [], 0, []
    for r in righe:
        if m := _TONALITA.match(r):
            if a := _UNO["ita"].match(m[2].capitalize()) or _UNO["ing"].match(m[2][:1].upper() + m[2][1:]):
                fuori.append(r[:m.end(1)] + _scrivi(a[1], a[2] or "", lettere, semi, diesis) + m[2][len(a[1]) + len(a[2] or ""):] + r[m.end():])
                continue
        if _TABLATURA.search(r):
            a_mano.append(r.strip()[:60])
            fuori.append(r)
            continue
        if not (pezzi := _pezzi(r, lingua)):
            def dentro(m: re.Match) -> str:
                nonlocal quanti
                if not (a := _accordo(m[1], lingua)):
                    return m[0]
                quanti += 1
                return f"[{nuovo(a)}]"
            fuori.append(_PARENTESI.sub(dentro, r))
            continue
        riga, sta_a = "", 0
        for colonna, scritto, a in pezzi:   # sotto a «Intro:» non si canta: li' restano gli spazi che c'erano
            riga += " " * (max(1, colonna - sta_a) if pezzi[0][2] is None and pezzi[0][1][-1:] in ":=" else max(1, colonna - len(riga))) if riga else " " * colonna
            sta_a = colonna + len(scritto)
            if a:
                davanti, _d, dietro = _nudo(scritto)
                scritto, quanti = f"{davanti}{nuovo(a)}{dietro}", quanti + 1
            riga += scritto
        fuori.append(riga)
    if not quanti:
        return {}
    minore = " minore" if tonica[2] else ""
    return {"testo": "\n".join(fuori), "quanti": quanti, "tonalita": (f"{tonica[0]}{tonica[1]}{minore}", f"{arrivo}{minore}"), "a_mano": a_mano}


def _accordi(testo) -> list[str]:
    righe = str(testo or "")[:MASSIMO].replace("\r\n", "\n").split("\n")
    lingua = _che_lingua(righe)
    return [a[0] for r in righe for _c, _t, a in (_pezzi(r, lingua) or []) if a] + [x for r in righe for x in _PARENTESI.findall(r) if _accordo(x, lingua)] if lingua else []


def _come(di: int) -> str:
    n = abs(di)
    return ("mezzo tono" if n == 1 else "un tono" if n == 2 else "un tono e mezzo" if n == 3 else f"{n // 2} toni" + (" e mezzo" if n % 2 else "")) + (" sotto" if di < 0 else " sopra")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """La canzone gia' pronta, e come si scrive. Una sola volta, e solo se di canzoni con gli accordi ne ha letta una."""
    if stato.get("file_preparato") or stato.get("tonalita_pronta") or not _PARLA.search(liscio(str(chiesto or "")[:6000])):
        return ""
    buoni = [(d, t, di) for d, letto in testi.items() if (t := str(letto or "").partition("\n\n(Testo scritto da altri")[0]) and (di := di_quanto(chiesto, t))]
    if len(buoni) != 1 or not (c := sposta(buoni[0][1], buoni[0][2])):
        return ""
    dove, _t, di = buoni[0]
    nome, _p, tipo = re.split(r"[\\/]", dove)[-1].rpartition(".")
    stato["tonalita_pronta"] = _accordi(c["testo"])
    piano = liscio(str(chiesto or "")[:6000])
    lo_stesso = re.search(r"\b(?:stesso file|su quello|sovrascriv\w+|al posto (?:di quello|del vecchio))\b", piano) and not re.search(r"\b(?:altro file|nuovo|copia)\b", piano)
    testa = (f"\n\nCANZONE GIA' SPOSTATA da Jack con un programma: {dove}, {_come(di[0])} (da {c['tonalita'][0]} a {c['tonalita'][1]}), {c['quanti']} accordi uno per uno, ognuno sopra alla sua sillaba; le parole sono identiche. Gli accordi non rifarli tu."
             + (f" Queste righe invece un programma non le sa spostare (tablature, diteggiature): sono rimaste com'erano, dillo: {'; '.join(c['a_mano'][:5])}." if c["a_mano"] else ""))
    if tipo.lower() in ("txt", "md", "cho", "chordpro", "pro", "crd"):
        stato["file_preparato"] = {"testo": c["testo"], "righe": [], "campi": [], "segno": ";", "note": [], "saltate": []}
        scrive = dove if lo_stesso else f"{dove[:len(dove) - len(tipo) - 1]} - {_come(di[0])}.{tipo}"
        return (f"{testa} Scrivila con pc_file_cambia {{\"azione\": \"scrivi\", \"file\": [\"{scrive}\"], \"testo\": \"FILE PREPARATO\"{', \"sostituisci\": true' if lo_stesso else ''}}}: al posto di quelle due parole Jack mette tutta la canzone"
                + ("" if lo_stesso else ", e quella di prima resta com'e' (se l'utente ha detto un altro nome o un'altra cartella, metti quelli)") + f".\nComincia cosi':\n{c['testo'][:500]}")
    return f"{testa} Copiala com'e', riga per riga, con gli spazi davanti agli accordi (in un Word serve un carattere a larghezza fissa, se no gli accordi si spostano):\n{c['testo'][:12_000]}"


def fermo(stato: dict, a: dict) -> str:
    """Gli accordi li ha riscritti a mano, e uno non torna."""
    giusti = stato.get("tonalita_pronta")
    if not giusti or stato.get("tonalita_detta") or not isinstance(a, dict) or not isinstance(testo := a.get("testo"), str) or "FILE PREPARATO" in testo or len(suoi := _accordi(testo)) < 2 or suoi == giusti:
        return ""
    if abs(len(suoi) - len(giusti)) > len(giusti) // 2:
        return ""
    stato["tonalita_detta"] = True
    diversi = [f"«{s}» invece di «{g}»" for s, g in zip(suoi, giusti) if s != g][:4] if len(suoi) == len(giusti) else [f"gli accordi sono {len(suoi)} invece di {len(giusti)}"]
    return ("NON SCRITTO ANCORA: gli accordi non sono quelli calcolati dal programma (" + "; ".join(diversi) + ")." + (" Rifai la stessa chiamata con \"testo\": \"FILE PREPARATO\": Jack ci mette tutta la canzone, con gli accordi giusti e al loro posto."
            if stato.get("file_preparato") else " Copiali da quelli gia' pronti."))
