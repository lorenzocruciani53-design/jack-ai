"""«Sono in cinque e vogliono stare attaccati: trovami la fila piu' avanti dove ci stanno» (2/1/2027).

Con un'AI vera, tre volte su tre sbagliato: in fila C sopra a chi c'era, quattro in C e uno in D, e poi in fila G, che e' piu' indietro. E la piantina diceva gia' quali posti sono vuoti. La fila la trova il programma:
- la_fila(testo, foglio, chiesto):  la prima (o l'ultima, se vuole stare in fondo) con abbastanza posti vuoti uno accanto all'altro. Il corridoio spezza; le file che non si vendono si saltano, e si dice la frase che lo dice;
- nota(testi, chiesto):             il conto gia' fatto, sotto alla piantina letta;
- fermo(stato, a, chiesto):         sta per scrivere altrove, o per dividerli. Una volta sola: la stessa chiamata ripetuta passa.
Se non dice ne' quanti sono ne' che li vuole vicini, tace. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import casella_di_altri, dentro_i_documenti
from .quale_riga import liscio

_VICINI = re.compile(r"\b(?:attaccat[ie]|vicin[ie]|accanto|affiancat[ie]|insieme|(?:tutti |uno )?di fila|stessa fila|uniti|next to each other|together|adjacent)\b")
_QUANTI = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
_SONO_IN = re.compile(r"\b(?:sono|siamo|erano|vengono|veniamo|vanno|saranno|saremo) in (\w{1,8})\b|\b(\w{1,8}) (?:posti|persone|biglietti|poltrone|sedie|seats|people|tickets)\b")
_DAVANTI = re.compile(r"\b(?:piu (?:avanti|davanti|vicin\w al palco)|davanti|prima fila (?:dove|in cui|con|libera|che)|sotto (?:il|al) palco|front|closest to the stage)\b")
_IN_FONDO = re.compile(r"\b(?:piu (?:indietro|in fondo|lontan\w)|in fondo|ultima fila|ultime file|back row|at the back)\b")
_NON_SI_USA = re.compile(r"\bnon (?:si |e |sono |va |vanno |e piu |sono piu )?(?:vend\w*|us\w*|prenot\w*|disponibil\w*|assegn\w*|dat\w|toccare|occupar\w*)|\briservat\w*|\bchius\w*|\binagibil\w*|\brott\w*|\bguast\w*|\btenere liber\w*|\b(?:lasciar\w*|rest\w*) (?:liber|vuot)\w*|\bnot (?:for sale|available)|\breserved\b")
_FILE = re.compile(r"\b(?:fil[ae]|rows?)\s+((?:[a-z]|\d{1,2})\b(?:(?:\s?,\s?|\s(?:e|ed|and)\s)(?:la |fila )?(?:[a-z]|\d{1,2})\b(?!\s(?:in|di|del|al)\b)){0,8})")
_TRANNE = re.compile(r"\b(?:tranne|escluse?|esclusa|eccetto|ma non|non (?:in|nella|nelle))\s(?:la |le |in |nella )?(?:fil[ae] )?([a-z]|\d{1,2})\b|\b(?:la |fila )([a-z]|\d{1,2}) no\b")


def _piatto(t) -> str:
    return re.sub(r"[ \t]+", " ", liscio(str(t or "")[:200_000])).replace("piu'", "piu").replace("e' ", "e ")


def quanti(chiesto) -> int:
    """Quanti posti vuole vicini, 0 se non lo dice."""
    piano = _piatto(str(chiesto or "")[:6000])
    if not _VICINI.search(piano):
        return 0
    nn = [int(x) if x.isdigit() else _QUANTI.get(x, 0) for m in _SONO_IN.finditer(piano) for x in [m[1] or m[2]] if x in _QUANTI or x.isdigit() and len(x) < 3]
    return nn[0] if nn and 1 < nn[0] < 40 and len(set(nn)) == 1 else 0


def _vietate(testo: str, chiesto, nomi) -> dict[str, str]:
    """{fila: la frase che dice perche' no}"""
    fuori = {}
    for riga in str(testo or "").split("\n")[:5000]:
        if len(riga) > 1500 or "fil" not in riga.lower() and "row" not in riga.lower():
            continue
        for frase in re.split(r"(?<=[.;])\s|\s\|\s", riga):
            p = _piatto(frase)
            if _NON_SI_USA.search(p):
                for m in _FILE.finditer(p):
                    for n in re.findall(r"\b(?:[a-z]|\d{1,2})\b", re.sub(r"\s(?:e|ed|and)\s", " , ", m[1])):
                        if n in nomi:
                            fuori.setdefault(n, frase.strip()[:160])
    for m in _TRANNE.finditer(_piatto(str(chiesto or "")[:6000])):
        n = m[1] or m[2]
        if n in nomi:
            fuori.setdefault(n, "l'ha detto l'utente")
    return fuori


def _tratti(riga: dict[str, str], n: int, colonne: list[str]) -> list[list[str]]:
    buoni = []
    for pezzo in casella_di_altri._di_fila(riga, n, colonne).split(", "):
        if m := re.fullmatch(r"dal (\d{1,3}) al (\d{1,3})", pezzo):
            buoni.append([c for c in colonne if c.isdigit() and int(m[1]) <= int(c) <= int(m[2])])
    return buoni


def la_fila(testo, foglio, chiesto) -> dict | None:
    """{"n", "fila", "tratti", "saltate", "altre", "certa"}; certa = ha detto davanti o in fondo, e quindi e' quella. None = non ne parla, o non e' una piantina."""
    if not (n := quanti(chiesto)) or "vuoti: " not in str(testo or ""):
        return None
    testo = str(testo)[:400_000]
    testa = next((c for c in ([x.strip() for x in r.split(" | ")] for r in testo.split("\n")) if sum(x.isdigit() for x in c) > 3 and not any(": " in x for x in c)), [])
    c_e = {k: v for k, v in casella_di_altri._chi_c_e(testo, foglio).items() if v and re.fullmatch(r"(?:fila )?(?:[a-z]{1,2}|\d{1,2})", k)} if testa else {}
    if len(c_e) < 2:
        return None
    nomi = {k.removeprefix("fila "): k for k in c_e}
    vietate = _vietate(testo, chiesto, nomi)
    buone = [(k, t) for k in c_e if k.removeprefix("fila ") not in vietate and (t := _tratti(c_e[k], n, testa[1:]))]
    piano = _piatto(str(chiesto or "")[:6000])
    avanti, fondo = bool(_DAVANTI.search(piano)), bool(_IN_FONDO.search(piano))
    righe = testo.split("\n")
    palco = next((i for i, r in enumerate(righe) if re.search(r"\b(?:palco|schermo|altare|stage)\b", liscio(r[:300])) and not re.search(r"vicin", liscio(r[:300]))), None)
    ultima = max((i for i, r in enumerate(righe) if r.split(" | ")[0].strip().lower() in c_e), default=0)
    if palco is not None and palco > ultima and sum(righe[k].startswith("[Foglio: ") for k in range(ultima, palco)) == 0 or palco is None and list(nomi) == sorted(nomi, reverse=True):
        buone.reverse()   # il palco sta sotto: la prima fila e' l'ultima riga
    if fondo and not avanti:
        buone.reverse()
    return {"n": n, "fila": buone[0][0] if buone else "", "tratti": buone[0][1] if buone else [], "altre": [k for k, _t in buone[1:]], "ognuna": {k.removeprefix("fila "): x for k, x in buone}, "saltate": {nomi[k]: v for k, v in vietate.items()}, "certa": avanti != fondo}


def _bella(k: str) -> str:
    return k.removeprefix("fila ").upper()


def _detta(f: dict) -> str:
    salta = "; ".join(f"la {_bella(k)} no: «{v}»" if v != "l'ha detto l'utente" else f"la {_bella(k)} no, l'ha detto l'utente" for k, v in list(f["saltate"].items())[:6])
    dove = " o ".join(f"dal {t[0]} al {t[-1]}" for t in f["tratti"])
    return f"fila {_bella(f['fila'])}, posti {dove}" + (f" ({salta})" if salta else "")


def nota(testi: dict[str, str], chiesto) -> str:
    """Il conto gia' fatto, per chi legge la piantina."""
    for t in list(testi.values())[:6]:
        if not (f := la_fila(t, "", chiesto)):
            continue
        if not f["fila"]:
            return f"\n\nPOSTI VICINI, gia' contati da Jack: {f['n']} posti vuoti uno accanto all'altro non ci sono in nessuna fila che si puo' usare. Dillo, e proponi com'e' meglio dividerli."
        return (f"\n\nPOSTI VICINI, gia' contati da Jack: {f['n']} posti vuoti uno accanto all'altro, " + ("e la fila che ha chiesto l'utente e' questa: " if f["certa"] else "la prima fila dove ci stanno: ") + _detta(f)
                + (f". Ci starebbero anche in: {', '.join(map(_bella, f['altre'][:12]))}" if f["altre"] else "") + ". Scrivili in una chiamata sola (che «compila», una riga con la fila e i posti).")
    return ""


def fermo(stato: dict, a: dict, chiesto) -> str:
    if stato.get("posti_vicini_detti") or a.get("che") not in ("compila", "scrivi") or casella_di_altri._VUOLE_CAMBIARE.search(casella_di_altri._n(str(chiesto or "")[:6000])) or not quanti(chiesto):
        return ""
    file = a.get("file")
    file = re.split(r"[\\/]", str(file[0] if isinstance(file, list) and file else file or ""))[-1].lower().strip('[]"\' ')
    testo = next((t for d, t in reversed(dentro_i_documenti.interi(stato).items()) if file and re.split(r"[\\/]", d)[-1].lower() in (file, file + ".xlsx")), None)
    if not testo or not (f := la_fila(testo, a.get("foglio"), chiesto)) or not f["fila"]:
        return ""
    if a["che"] == "scrivi":
        scritte = [(_piatto(a.get("quale")).strip(), str(a.get("colonna") or "").strip())] if a.get("valore") not in (None, "") else []
    else:
        scritte = [(_piatto(next(iter(r.values()), "")).strip(), str(k).strip()) for r in (a.get("righe") or [])[:60] if isinstance(r, dict) for k, v in list(r.items())[1:] if str(v or "").strip()]
    scritte = [(re.sub(r"^fila[\s:=]{1,3}", "", r), c) for r, c in scritte if c.isdigit()]   # «quale»: «Fila: D» e' la D (2/1/2027)
    if not scritte:
        return ""
    righe = {r for r, _c in scritte}
    if len(righe) == 1 and (fila := next(iter(righe))) in {k.removeprefix("fila ") for k in [f["fila"], *([] if f["certa"] else f["altre"])]}:
        cc = {c for _r, c in scritte}
        if any(cc <= set(x) and (a["che"] == "scrivi" or len(cc) == f["n"] and max(map(int, cc)) - min(map(int, cc)) == f["n"] - 1) for x in f["ognuna"][fila]):
            return ""
    stato["posti_vicini_detti"] = True
    return (f"NON SCRITTO ANCORA: l'utente vuole {f['n']} posti vicini" + (", " + ("nella fila piu' avanti" if not _IN_FONDO.search(_piatto(chiesto)) else "in fondo") if f["certa"] else "") + f", e il posto giusto l'ha gia' trovato l'app: {_detta(f)}"
            + (f". Ci starebbero anche in: {', '.join(map(_bella, f['altre'][:12]))}" if f["altre"] and not f["certa"] else "") + ". Un altro gia' seduto in quella fila non da' fastidio: i posti vuoti bastano. Scrivi li', tutti in una chiamata sola (che «compila»), "
            "e usa la stessa fila e gli stessi posti dappertutto (gli altri fogli, la risposta). Se l'utente ha detto proprio quei posti, rifai la stessa chiamata.")
