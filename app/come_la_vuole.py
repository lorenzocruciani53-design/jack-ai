"""«Il codice utenza deve avere 8 cifre»: il valore scritto come lo vuole la pagina lo calcola l'app (25/12/2026).

Provando Jack con un'AI vera: «Il codice deve avere 8 cifre, se e' piu' corto aggiungi degli zeri davanti», e nel campo c'era 55120. L'AI ha scritto 000055120: sono nove. La pagina l'ha rifiutato, e da li' ha
provato a cambiare il giorno, le note, tutto tranne quello: quattro invii a vuoto, e la richiesta mai partita.
Contare le cifre, togliere gli spazi, girare una data o mettere le maiuscole non e' un ragionamento: qui, dalle parole della pagina e dai campi com'erano, esce il valore giusto, gia' dentro alla chiamata.

Niente AI, e in piu' lingue. Quando la regola non si capisce, o il valore non ci sta, non si propone niente."""
from __future__ import annotations

import datetime
import re

from . import date_campo, pc_pagina

_I = re.IGNORECASE
_NUMERI = {p: n for n, pp in enumerate(("", "", "due two zwei deux dos dois duas", "tre three drei trois tres", "quattro four vier quatre cuatro quatro", "cinque five funf cinq cinco", "sei six sechs seis", "sette seven sieben sept siete sete",
                                        "otto eight acht huit ocho oito", "nove nine neun neuf nueve", "dieci ten zehn dix diez dez", "undici eleven elf onze once", "dodici twelve zwolf douze doce doze", "tredici thirteen dreizehn treize trece treze",
                                        "quattordici fourteen vierzehn quatorze catorce catorze", "quindici fifteen funfzehn quinze quince", "sedici sixteen sechzehn seize")) for p in pp.split()}
_CIFRE = r"(?:cifre|digits?|ziffern|stellen|chiffres|d[ii]gitos|cijfers|cyfr|siffror|cifras)"
_QUANTE = re.compile(rf"\b(\d{{1,2}}|{'|'.join(_NUMERI)})(?:\s(?:sole|caratteri|numeri))?[\s-]{_CIFRE}\b")
_ZERI = re.compile(r"\bzer[oi]s?\b|\bzeroes\b|\bnull(?:en)?\b|\bceros?\b|\bnul(?:len)?\b")
_SOLO_CIFRE = re.compile(rf"\b(?:sol[eoai]|soltanto|solamente|only|just|nur|seulement|uniquement|apenas|somente|so)\s(?:(?:le|i|the|os|as|las|los|des|les|con|in|with|mit|em|en)\s){{0,2}}(?:{_CIFRE}|numeri|numbers|zahlen|numeros|nombres)\b|"
                         rf"\b(?:{_CIFRE}|numeri|numbers|zahlen|numeros)\s(?:only|soltanto|solamente|uniquement|apenas)\b")
_SENZA_SPAZI = re.compile(r"\b(?:senza|no|niente|togli\w*|without|remove|ohne|keine|sans|sin|sem|zonder)\s(?:\w{1,8}\s){0,2}(?:spazi\w*|punti|trattini|spaces?|dots|dashes|hyphens|leerzeichen|espaces?|points|tirets|espacios?|puntos|guiones|espacos?|pontos|hifens|spaties)\b")
_MAIUSCOLO = re.compile(r"\bmaiuscol[eoai]\b|\bupper[\s-]?case\b|\bcapital letters\b|\bgro(?:ss|ß)buchstaben\b|\bmajuscules?\b|\bmayusculas?\b|\bmaiusculas?\b")
_MINUSCOLO = re.compile(r"\bminuscol[eoai]\b|\blower[\s-]?case\b|\bkleinbuchstaben\b|\bminuscules?\b|\bminusculas?\b")
_LA_PRIMA = re.compile(r"\biniziale\b|\bprima lettera\b|\bfirst letter\b|\bersten? buchstabe|\bpremiere lettre\b|\bprimera letra\b|\bprimeira letra\b")
# gg/mm/aaaa, dd.mm.yyyy, TT.MM.JJJJ, jj/mm/aaaa, aaaa-mm-gg, mm/dd/yyyy
_DATA = re.compile(r"(?<![\w/.-])(?P<a>g{1,2}|d{1,2}|t{1,2}|j{1,2}|m{1,2}|a{2,4}|y{2,4}|j{4})(?P<s>[/.\- ])(?P<b>g{1,2}|d{1,2}|t{1,2}|m{1,2})(?P=s)(?P<c>a{2,4}|y{2,4}|j{2,4}|g{1,2}|d{1,2}|t{1,2})(?![\w/-])")
_COL_PUNTO = re.compile(r"\b(?:col|con il|usa il|usando il|with a|use a|mit|avec un|con un?|com)\s(?:punto|dot|period|point|ponto)\b|\bpunto (?:decimale|come separatore|e non la virgola)|\bdecimal point\b|\bpoint decimal\b|\bpunto decimal\b")
_CON_LA_VIRGOLA = re.compile(r"\b(?:con la|usa la|with a|use a|mit|avec une|con(?: la)?|com)\s(?:virgola|comma|komma|virgule|coma|virgula)\b|\bvirgola (?:decimale|come separatore|e non il punto)|\bdecimal comma\b|\bdezimalkomma\b")
_COMINCIA = re.compile(r"\b(?:cominci\w*|inizi\w*|start\w*|begin\w*|beginn\w*|commenc\w*|empez\w*|empiez\w*|comenz\w*|comienz\w*|come[cç]\w*)\s(?:con|per|with|mit|par|por|com)\s(?:le lettere |the letters |il prefisso |the prefix )?[«\"“'‘]?(\+?[A-Z0-9]{1,6})\b", _I)
_SI_SCRIVE = ("campo di testo", "area di testo")


def _parole(nome: str) -> list[str]:
    """Le parole di un campo che lo fanno riconoscere: «Indirizzo (via e numero)» → indirizzo."""
    return [p for p in re.findall(r"[^\W\d_]{3,}", pc_pagina.piano(re.sub(r"\([^()]*\)", " ", nome))) if p not in ("del", "della", "dei", "the", "and", "tuo", "tua", "your", "der", "die", "das", "les", "des", "con", "per")]


def _parla_di(riga: str, nome: str) -> bool:
    pp = _parole(nome)
    return bool(pp) and all(re.search(rf"\b{re.escape(p[:max(4, len(p) - 1)])}", riga) for p in pp)


def _data(v: str, m: re.Match) -> str:
    """La stessa data, nell'ordine che dice la pagina."""
    iso, _nota = date_campo.nel_campo("date", v)
    if not iso:
        return ""
    g = datetime.date.fromisoformat(iso[:10])
    fuori = []
    for i, pezzo in enumerate((m["a"], m["b"], m["c"])):
        anno = pezzo[0] in "ay" or pezzo[0] == "j" and (len(pezzo) == 4 or i == 2)
        fuori.append((f"{g.year:04d}" if len(pezzo) > 2 else f"{g.year % 100:02d}") if anno else f"{g.month:02d}" if pezzo[0] == "m" else f"{g.day:02d}")
    return m["s"].join(fuori)


def scritto_bene(valore: str, riga: str) -> str:
    """Il valore come lo vuole quella riga della pagina. "" = va gia' bene cosi', o non si sa."""
    v, r = " ".join(str(valore or "").split()), pc_pagina.piano(riga)[:600]
    if not v or len(v) > 200 or not r:
        return ""
    nudo = re.sub(r"[\s.\-/()]", "", v)
    if m := _DATA.search(r):
        nuovo = _data(v, m)
        return nuovo if nuovo and nuovo != v else ""
    if (q := _QUANTE.search(r)) and nudo.isdigit():
        n = int(q[1]) if q[1].isdigit() else _NUMERI[q[1]]
        if len(nudo) != n and _ZERI.search(r) and len(nudo.lstrip("0")) <= n:
            nudo = nudo.lstrip("0").zfill(n)
        return nudo if len(nudo) == n and nudo != v else ""
    if (_SOLO_CIFRE.search(r) or _SENZA_SPAZI.search(r)) and nudo.isdigit():
        return nudo if nudo != v else ""
    nuovo = v
    if _SENZA_SPAZI.search(r) and not v.isalpha() and "@" not in v:
        nuovo = re.sub(r"[\s.\-]", "", v) if re.fullmatch(r"[\w\s.\-]+", v) else re.sub(r"\s", "", v)
    if _LA_PRIMA.search(r) and _MAIUSCOLO.search(r):
        nuovo = " ".join(p[:1].upper() + p[1:] for p in nuovo.split(" "))
    elif _MAIUSCOLO.search(r):
        nuovo = nuovo.upper()
    elif _MINUSCOLO.search(r):
        nuovo = nuovo.lower()
    if re.fullmatch(r"[\d.]*\d,\d+", v) and _COL_PUNTO.search(r):
        nuovo = v.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d+\.\d{1,2}", v) and _CON_LA_VIRGOLA.search(r):
        nuovo = v.replace(".", ",")
    if (m := _COMINCIA.search(str(riga)[:600])) and (m[1].isupper() or not m[1].isalpha()) and not nuovo.upper().startswith(m[1].upper()):
        nuovo = m[1] + (nudo if m[1].startswith("+") and nudo.isdigit() else nuovo)
    return nuovo if nuovo != v else ""


def _quante_ne_ha(valore: str, riga: str) -> str:
    """Il conto che un'AI sbaglia: quante cifre ha adesso, e quante ne vuole."""
    q, nudo = _QUANTE.search(pc_pagina.piano(riga)[:600]), re.sub(r"\D", "", str(valore))
    if not q or not nudo:
        return ""
    n = int(q[1]) if q[1].isdigit() else _NUMERI[q[1]]
    return f"adesso ne ha {len(nudo)}, e ne vuole {n}" if len(nudo) != n else ""


def correzioni(righe: list[str], elenco: dict) -> tuple[list[dict], list[str]]:
    """([{"numero", "nome", "testo"}] dei campi da riscrivere, [che cosa non torna negli altri]) da quello che dice la pagina. elenco = {numero: (tipo, nome, che cosa contiene)}."""
    pieni = [(n, v[1], v[2]) for n, v in (elenco or {}).items() if v[0] in _SI_SCRIVE and v[1] and v[2] and v[2] != pc_pagina.NASCOSTO][:60]   # una carta o un codice: com'e' scritto qui non si sa
    da_fare, conti, visti = [], [], set()
    for riga in [str(r)[:600] for r in righe or []][:40]:
        r = pc_pagina.piano(riga)
        suoi = [p for p in pieni if _parla_di(r, p[1])] or (pieni if len(pieni) == 1 else [])
        for n, nome, valore in suoi[:4]:
            if n in visti or len(valore) >= 58:   # nell'elenco i testi lunghi sono tagliati
                continue
            if giusto := scritto_bene(valore, riga):
                da_fare.append({"numero": n, "nome": nome, "testo": giusto})
                visti.add(n)
            elif quante := _quante_ne_ha(valore, riga):
                conti.append(f"«{nome[:50]}»: {quante}")
                visti.add(n)
    return da_fare, conti
