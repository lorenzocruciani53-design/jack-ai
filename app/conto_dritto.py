"""Un conto al contrario, e un totale scritto al posto sbagliato (1/1/2027).

Provando Jack con un'AI vera: «aggiungi la tassa di soggiorno di ognuno, e in fondo il totale». La formula diceva arrivo meno partenza, e veniva -6 a tutti; il totale e' finito sopra al titolo della colonna,
e nella risposta era diventato «97,50 euro». Sono due cose che si vedono guardando il foglio, e le mette a posto l'app prima di scriverle.
- dritta():  la differenza fra due date che verrebbe meno di zero in tutte le righe si gira;
- in_fondo(): una somma da scrivere «nella riga» che si chiama come la colonna va in una riga sua, sotto.
Solo regole. Sta sul server."""
from __future__ import annotations

import contextlib
import re

from . import argini, foglio, valori_mancanti
from .dato_mai_detto import _colonna, _di_date, _numero
from .quale_riga import liscio

# «C4-D4», «[@Arrivo]-[@Partenza]»: due caselle della stessa riga, una meno l'altra
_MENO = re.compile(r"(?<![A-Za-z!$.:\d])(?P<x>\$?[A-Z]{1,3}\$?\d{1,7}|\[@?\[?[^\[\]\n]{1,60}\]?\])(?P<segno>\s{0,3}-\s{0,3})(?P<y>\$?[A-Z]{1,3}\$?\d{1,7}|\[@?\[?[^\[\]\n]{1,60}\]?\])(?![\d(A-Za-z:])")
_CASELLA = re.compile(r"\$?([A-Z]{1,3})\$?(\d{1,7})")
# Dove meno di zero e' una risposta: il ritardo di chi ha pagato prima, lo scostamento fra due date
_ANTICIPO = re.compile(r"\b(?:anticip\w*|margin\w*|restan\w*|rimanent\w*|manca\w*|ritard\w*|scad\w*|scost\w*|scart\w*|differen\w*|previst\w*|previsione|effettiv\w*|pagat\w*|pagament\w*|saldat\w*|incassat\w*|puntual\w*|"
                       r"early|ahead|left|remaining|late|delay\w*|overdue|due|paid|variance|expected|actual|planned|versp\w*|f[aä]llig\w*|bezahlt|retard\w*|[ée]ch[ée]ance|pay[ée]e?|retras\w*|vencimiento|atras\w*)\b")
# Le coppie che hanno un verso solo: si arriva e poi si parte
_PRIMA = re.compile(r"\b(?:arriv\w*|dal|da|inizi\w*|entrat\w*|ingress\w*|check ?in|ritir\w*|consegnat\w*|presa|uscit[ao] dal magazzino|apertur\w*|assunt\w*|assunzione|nascita|nat[oa]|apert[oa]|from|start\w*|begin\w*|arrival|pick ?up|birth|ankunft|von|beginn|anreise|arriv[ée]e|d[ée]but|llegada|inicio|chegada)\b")
_DOPO = re.compile(r"\b(?:partenz\w*|part[ei]\w*|al|a|fin[ei]\w*|uscit\w*|check ?out|riconsegn\w*|restitu\w*|rientr\w*|reso|chius\w*|cessazione|dimission\w*|oggi|to|until|end\w*|departure|return\w*|drop ?off|abreise|bis|ende|d[ée]part|fin|salida|sa[ií]da|fim)\b")
_SENZA_VERSO = re.compile(r"\b(?:ASS|ABS|SEGNO|SIGN)\s?\(", re.IGNORECASE)
_SOMMA = re.compile(r"=\s?(?P<che>SOMMA|SUM|SUBTOTALE|SUBTOTAL|MEDIA|AVERAGE|CONTA\.VALORI|CONTA\.NUMERI|COUNTA?|MASSIMO|MAX|MINIMO|MIN)\s?\(", re.IGNORECASE)
_SI_CHIAMA = {"media": "Media", "average": "Media", "max": "Massimo", "massimo": "Massimo", "min": "Minimo", "minimo": "Minimo"}
_E_UN_TOTALE = re.compile(r"(?:riga (?:del |dei )?)?(?:il )?tot(?:ale|ali|\.)?\b|(?:la )?somma\b|(?:la )?media\b|total\b")


def _quanto(f, r: int, c: int) -> float | None:
    """Una data, come numero che cresce coi giorni."""
    v = f.valore(r, c)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    with contextlib.suppress(ValueError, TypeError):
        if g := foglio._data_o_niente(" ".join(str(f.si_legge(r, c)).split())):
            return float(g.toordinal())
    return None


def _quale(t, detta: str) -> tuple[int | None, int]:
    """(la colonna, la riga scritta nella formula; 0 con le quadre)."""
    if m := _CASELLA.fullmatch(detta):
        return _numero(m[1]), int(m[2])
    return _colonna(t, detta.strip("[]@ ")), 0


def _girata(dati: bytes, a: dict) -> tuple[str, str, str]:
    """(la formula girata, che cosa viene prima, che cosa viene dopo)."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    formula, detti = str(a["valori"]), ("", "")
    for m in reversed(list(_MENO.finditer(formula))):
        (x, rx), (y, ry) = _quale(t, m["x"]), _quale(t, m["y"])
        if x is None or y is None or x == y or rx != ry or x not in t.nomi or y not in t.nomi or not _di_date(f, t, x) or not _di_date(f, t, y):
            continue
        if re.search(r"[<>=]", re.split(r"[;,]", formula[1:m.start()])[-1] + re.split(r"[;,]", formula[m.end():])[0]):   # «SE(C2-B2>0;…»: in un confronto il verso l'ha scelto apposta
            continue
        if not (_PRIMA.search(liscio(str(t.nomi[x]))) and _DOPO.search(liscio(str(t.nomi[y])))) or _ANTICIPO.search(liscio(f"{t.nomi[x]} {t.nomi[y]}")):
            continue
        coppie = [(p, q) for r in t.dati if (p := _quanto(f, r, x)) is not None and (q := _quanto(f, r, y)) is not None]
        if len(coppie) < 2 or any(p > q for p, q in coppie) or sum(p < q for p, q in coppie) * 2 <= len(coppie):
            continue
        formula, detti = formula[:m.start()] + m["y"] + m["segno"] + m["x"] + formula[m.end():], (str(t.nomi[x]), str(t.nomi[y]))
    return (formula, *detti) if detti[0] else ("", "", "")


async def dritta(a: dict, chiedi) -> tuple[dict, str]:
    """(la chiamata con la formula girata, quello che si dice all'AI). La stessa e "" = andava bene."""
    formula = a.get("valori")
    if a.get("che") != "colonna" or not isinstance(formula, str) or not formula.lstrip().startswith("=") or len(formula) > 2000 or _SENZA_VERSO.search(formula) or not _MENO.search(formula) or _ANTICIPO.search(liscio(str(a.get("nome_colonna") or ""))):
        return a, ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            nuova, prima, dopo = await argini.in_corsia("documenti", _girata, dati, a)
            if nuova:
                return {**a, "valori": nuova}, f"\n(La differenza era al contrario: «{prima}» viene prima di «{dopo}», e il risultato era meno di zero in tutte le righe. L'ho girata io: {nuova})"
    return a, ""


def _sotto(dati: bytes, a: dict) -> dict:
    """La riga del totale che non c'e' ancora. {} = non e' il caso."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    quale, che = liscio(str(a["quale"])).strip(" .:"), _SOMMA.match(str(a["valore"]).lstrip())["che"].lower()
    colonna = _colonna(t, a.get("colonna") or a["quale"])
    if colonna is None or not t.testa or a.get("nome_colonna"):
        return {}
    if t.totali:   # la riga dei totali c'e' gia': va li', nella sua colonna
        c, lettere = colonna, ""
        while c > 0:
            c, resto = divmod(c - 1, 26)
            lettere = chr(65 + resto) + lettere
        return {"casella": f"{lettere}{t.totali[-1]}"} if _colonna(t, a["quale"]) is not None and not f.si_legge(t.totali[-1], colonna).strip() else {}
    if any(liscio(f.si_legge(r, c)).strip(" .:") == quale for r in t.dati for c in t.nomi) or not (_colonna(t, a["quale"]) is not None or _E_UN_TOTALE.match(quale)):
        return {}
    prima = next((c for c in sorted(t.nomi) if c != colonna and t.nomi[c] and not _di_date(f, t, c) and any(re.search(r"[^\W\d_]{2}", f.si_legge(r, c)) for r in t.dati)), None)
    return {"righe": [{**({str(t.nomi[prima]): _SI_CHIAMA.get(che, "Totale")} if prima else {}), str(t.nomi[colonna]): a["valore"]}]}


async def in_fondo(a: dict, chiedi) -> tuple[dict, str]:
    """(«aggiungi» con la riga del totale, quello che si dice all'AI). La stessa e "" = andava bene."""
    if a.get("che") != "scrivi" or a.get("casella") or not isinstance(a.get("quale"), str) or not a["quale"].strip() or not _SOMMA.match(str(a.get("valore") or "").lstrip()):
        return a, ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    if dati:
        with contextlib.suppress(Exception):
            if riga := await argini.in_corsia("documenti", _sotto, dati, a):
                if riga.get("casella"):
                    return {**{k: v for k, v in a.items() if k not in ("quale", "colonna", "tutte")}, **riga}, f"\n(La riga dei totali c'era già: l'ho scritto lì, in {riga['casella']}.)"
                return {**{k: v for k, v in a.items() if k not in ("quale", "colonna", "valore", "tutte")}, "che": "aggiungi", **riga}, "\n(Quella riga non c'era: ho aggiunto io in fondo la riga del totale.)"
    return a, ""
