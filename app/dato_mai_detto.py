"""Un dato che manca non si inventa (1/1/2027).

Provando Jack con un'AI vera: «aggiungi una colonna con la tassa di soggiorno di ognuno». Di un'ospite nel foglio mancava la partenza, il conto veniva -139101, e per farlo tornare l'AI ha scritto lei una data di partenza. Poi ha detto
«fatto, in tutto 96 euro», senza una parola su quella data.
- prima():  sta per scrivere una data o un'ora in una casella vuota, e quella data non l'ha detta ne' l'utente ne' un documento che parla di quella riga: si ferma;
- dopo():   una colonna di conti appena aggiunta usa una data che in qualche riga manca: li' il conto si lascia vuoto, lo fa l'app, e all'AI si dice chi e';
- dillo():  la risposta non dice che cosa manca: lo aggiunge l'app.
Solo date e ore: «Sconto» vuoto vuol dire zero, una partenza vuota no. Solo regole. Sta sul server."""
from __future__ import annotations

import contextlib
import re

from . import argini, foglio, valori_mancanti
from .quale_riga import liscio

_DATA = re.compile(r"(?<!\d)(?:(\d{1,2})[/.-](\d{1,2})(?:[/.-](?:\d{4}|\d{2}))?|(\d{4})-(\d{1,2})-(\d{1,2}))(?!\d)")
_ORA = re.compile(r"(?<!\d)([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d)")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_MESI_FUORI = ("january|february|march|april|may|june|july|august|september|october|november|december|januar|februar|marz|mai|juni|juli|oktober|dezember|janvier|fevrier|mars|avril|juin|juillet|aout|septembre|octobre|novembre|decembre|"
               "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|janeiro|fevereiro|marco|maio|junho|julho|setembro|outubro|novembro|dezembro")
# «Parte domani», «fino a venerdì», «una settimana dopo»: la data la conta l'AI, e l'ha detta l'utente a parole.
_A_PAROLE = re.compile(r"\b(?:oggi|ieri|domani|dopodomani|stasera|stanotte|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|fine mese|settiman[ae]|giorni dopo|giorni prima|nott[ei] (?:dopo|prima)|mese (?:dopo|prossimo|scorso)|natale|capodanno|epifania|pasqua|ferragosto"
                       r"|today|tomorrow|yesterday|monday|tuesday|wednesday|thursday|friday|saturday|sunday|heute|morgen|gestern|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag|demain|hier|hoy|manana|ayer|hoje|amanha|ontem"
                       # «Il primo febbraio», «si ferma 3 notti», «a fine gennaio», «uguale alla Verdi», «mezzogiorno», «le 3 del pomeriggio» (il settimo ricontrollo, 1/1/2027)
                       rf"|prim[oa] (?:giorno |di |del )?(?:{'|'.join(_MESI)}|mese|settimana)|ultim[oa] (?:giorno|di|del)|(?:fine|meta|inizio|end of|mid|ende|mitte|anfang) (?:di |del |der )?(?:mese|anno|month|{'|'.join(_MESI)}|{_MESI_FUORI})"
                       r"|\d{1,3} ?(?:giorn[io]|nott[ei]|settiman[ae]|mes[ei]|or[ae]|minut[io]|days?|nights?|weeks?|months?|hours?|tage?n?|nachte?|wochen?|jours?|nuits?|dias?|noches?)"
                       r"|mezzogiorno|mezzanotte|mezzodi|\d e mezz[ao]|\d e un quarto|\d meno un quarto|del pomeriggio|di sera|della sera|del mattino|di mattina|noon|midnight|\d ?[ap]\.?m|uguale a\w*|come quell\w|stess[oa] (?:data|giorno|ora|periodo)|insieme a\w*|same (?:day|date|time)(?: as)?"
                       rf"|(?:\d{{1,2}}(?:st|nd|rd|th|\.)?|[a-z]{{3,12}}ten|first|second|third) (?:of |de |d')?(?:{_MESI_FUORI})|(?:{_MESI_FUORI}) \d{{1,2}}(?:st|nd|rd|th)?)\b")
# «Segna anche l'ora»: «ora segna…» vuol dire adesso
_LE_ORE = re.compile(r"(?:\bl'|all'|un'|\bche )ora\b|\b(?:ore|orari[oi]?)\b")
_MANCA = r"(?:manc\w+|vuot\w+|non c['’]?\s?(?:è|e')|senza|non (?:risulta|è (?:indicat|scritt|segnat|riportat)\w|ha (?:la|una|l['’])|trovo|so\b)|missing|empty|fehlt|leer|manque|vide|falta|vac[ií]\w)"


def _giorno(valore) -> tuple[int, int] | None:
    m = _DATA.search(str(valore or ""))
    return None if not m else (int(m[1]), int(m[2])) if m[1] else (int(m[5]), int(m[4]))


def _c_e(valore: str, testo: str) -> bool:
    """Quel giorno, o quell'ora, sta scritto li': «31/12», «31 dicembre», «il 31», «2026-12-31», «alle 9»."""
    t = liscio(testo[:200_000])
    if g := _giorno(valore):
        if any(_giorno(m[0]) in (g, g[::-1]) for m in _DATA.finditer(t)):
            return True
        mese = _MESI[g[1] - 1] if 1 <= g[1] <= 12 else "-"
        return bool(re.search(rf"(?<!\d){g[0]}(?:°|º)? (?:di )?(?:{mese}|{mese[:3]})\b", t) or re.search(rf"\b(?:il|al|dal|del|l'|fino al|the|den|le|el|o|dia) ?{g[0]}(?![\d.,/:]|\s?(?:euro|%|[a-z]{{3,9}}\b(?<!{mese})))", t))
    m = _ORA.search(str(valore or ""))
    return bool(m and re.search(rf"(?<!\d)0?{int(m[1])}(?:[:.]{m[2]}|(?!\d)" + ("" if m[2] == "00" else r"(?=\s?e\b|\s?[a-z])") + ")", t))


def _di_date(f, t, c: int) -> bool:
    """La colonna tiene date o ore: almeno due, e quasi tutte."""
    specie = [s for r in t.dati if (s := foglio._specie(f, f.celle.get(r, {}).get(c, foglio._VUOTA)))]
    sue = sum(s in ("data", "ora") for s in specie) or sum(bool(_DATA.fullmatch(" ".join(f.si_legge(r, c).split())) or _ORA.fullmatch(" ".join(f.si_legge(r, c).split()))) for r in t.dati)
    return sue >= 2 and sue >= 0.6 * len(specie)


def _colonna(t, nome) -> int | None:
    detto = liscio(str(nome or ""))
    return next((c for c, n in t.nomi.items() if detto and liscio(str(n or "")) == detto), None)


def _lettera(c: int) -> str:
    fuori = ""
    while c > 0:
        c, resto = divmod(c - 1, 26)
        fuori = chr(65 + resto) + fuori
    return fuori


def _numero(lettere: str) -> int:
    n = 0
    for x in lettere.upper():
        n = n * 26 + ord(x) - 64
    return n


def _chi(f, t, r: int) -> str:
    """Come si chiama quella riga: la prima scritta che in quella colonna e' solo sua."""
    for c in sorted(t.nomi):
        voci = [" ".join(f.si_legge(x, c).split()) for x in t.dati]
        suo = " ".join(f.si_legge(r, c).split())
        if re.search(r"[^\W\d_]{3}", suo) and not _DATA.search(suo) and voci.count(suo) == 1:
            return suo[:60]
    return f"riga {r}"


def _vuota(f, r: int, c: int) -> bool:
    return not " ".join(f.si_legge(r, c).split()) and f.celle.get(r, {}).get(c, foglio._VUOTA)[3] is None


def _inventata(dati: bytes, a: dict) -> tuple[str, str]:
    """(la colonna, la riga) di una casella vuota in una colonna di date. ("", "") = non e' il caso."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    if m := re.fullmatch(r"\$?([A-Za-z]{1,3})\$?(\d{1,7})", str(a.get("casella") or "").strip()):
        c, righe = _numero(m[1]), [int(m[2])]
    else:
        c, quale = _colonna(t, a.get("colonna")), liscio(str(a.get("quale") or ""))
        righe = [r for r in t.dati if quale and any(liscio(f.si_legge(r, x)) == quale for x in t.nomi)]
    if c not in t.nomi or len(righe) != 1 or righe[0] not in t.dati or not _vuota(f, righe[0], c) or not _di_date(f, t, c):
        return "", ""
    return str(t.nomi[c]), _chi(f, t, righe[0])


async def prima(stato: dict, a: dict, chiedi, intera: str) -> str:
    """Il rifiuto. "" = quella data l'ha detta qualcuno, o non e' una data, o la casella non era vuota."""
    valore = str(a.get("valore") if a.get("valore") is not None else "")
    if a.get("che") != "scrivi" or valore.lstrip().startswith("=") or len(valore) > 40 or not (_DATA.search(valore) or _ORA.search(valore)) or a.get("tutte"):
        return ""
    from .mai_detto import _in_cifre
    intera = _in_cifre(str(intera or "")[:60_000])   # «va via il tredici», «si ferma tre notti»
    if _c_e(valore, intera) or _A_PAROLE.search(liscio(intera)):
        return ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    colonna = chi = ""
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            colonna, chi = await argini.in_corsia("documenti", _inventata, dati, a)
    if not colonna or set(liscio(colonna).split()) & set(re.findall(r"[a-z]{4,}", liscio(intera))):   # «metti tu le scadenze»: quella colonna l'ha chiesta lui
        return ""
    if re.search(r"\bor[ae]\b", liscio(colonna)) and _LE_ORE.search(liscio(intera)):
        return ""
    suoi = [p for p in re.findall(r"[a-z]{3,}", liscio(chi))]
    if suoi and all(re.search(rf"\b{p}\b", liscio(intera)) for p in suoi):   # quella riga l'ha nominata lui, ed e' li' che vuole scrivere
        return ""
    nome = re.split(r"[\\/]", str((a.get("file") or [""])[0] if isinstance(a.get("file"), list) else a.get("file") or ""))[-1].lower()
    for quale, testo in (stato.get("documenti_letti") or {}).items():   # «Parto il 14. Anna»
        if nome not in str(quale).lower() and suoi and any(re.search(rf"\b{p}\b", liscio(str(testo)[:60_000])) for p in suoi) and _c_e(valore, str(testo)):
            return ""
    stato.setdefault("dati_che_mancano", []).append((chi, colonna, ""))
    return (f"NON SCRITTO: in quella riga («{chi}») «{colonna}» è vuota, e «{valore}» non l'ha detto nessuno: né l'utente né un documento. Un dato che manca non si inventa. Lascia vuota quella casella, lascia vuoto anche il conto di quella riga, "
            f"fai il resto, e nella risposta di' che di «{chi}» nel foglio manca «{colonna}» e che quella riga non è nel totale.")


def _buchi(dati: bytes, a: dict) -> list[tuple[str, str, str, str]]:
    """Le righe dove il conto appena aggiunto usa una data che non c'e': (la casella del conto, chi, quale data, la formula che resta vuota finche' quella data manca)."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    c = _colonna(t, a.get("nome_colonna"))
    if c is None:
        return []
    fuori, di_date = [], {}
    for r in t.dati:
        formula = f.celle.get(r, {}).get(c, foglio._VUOTA)[3]
        if not isinstance(formula, str) or not " ".join(f.si_legge(r, c).split()):   # il conto sa gia' che cosa fare se manca
            continue
        for x in dict.fromkeys(_numero(m[1]) for m in re.finditer(r"(?<![A-Za-z!$.])\$?([A-Z]{1,3})\$?(\d{1,7})(?![\d(A-Za-z])", formula) if int(m[2]) == r):
            sua = rf"\$?{_lettera(x)}\$?{r}(?!\d)"   # «=IF(C2="","no","sì")»: la casella vuota la guarda gia' lei
            if re.search(rf'(?i){sua}\s?(?:=|<>)\s?""|""\s?(?:=|<>)\s?{sua}|\b(?:ISBLANK|LEN|COUNTA?|COUNTBLANK|ISNUMBER|IFERROR|N)\(\s?{sua}', formula):
                continue
            if x != c and x in t.nomi and _vuota(f, r, x) and di_date.setdefault(x, _di_date(f, t, x)):
                fuori.append((f"{_lettera(c)}{r}", _chi(f, t, r), str(t.nomi[x]), f'=IF({_lettera(x)}{r}="","",{formula.lstrip("=")})'))
                break
    return fuori if len(fuori) * 2 <= len(t.dati) else []


async def dopo(stato: dict, a: dict, chiedi) -> str:
    """Il conto di quelle righe resta vuoto finche' la data manca (se un giorno l'utente la scrive si fa da solo), e si dice perche'."""
    if a.get("che") != "colonna" or not str(a.get("valori") if isinstance(a.get("valori"), str) else "").lstrip().startswith("=") or not a.get("nome_colonna"):
        return ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    buchi = []
    if dati:
        with contextlib.suppress(Exception):
            buchi = await argini.in_corsia("documenti", _buchi, dati, a)
    vuotate = []
    for casella, chi, manca, formula in buchi[:12]:
        esito = await chiedi({"azione": "foglio", **{k: a[k] for k in ("file", "cartella", "foglio") if a.get(k)}, "che": "scrivi", "casella": casella, "valore": formula})
        if isinstance(esito, dict) and esito.get("ok"):
            vuotate.append((chi, manca))
            stato.setdefault("dati_che_mancano", []).append((chi, manca, str(a["nome_colonna"])))
    if not vuotate:
        return ""
    return ("\nATTENZIONE, " + "; ".join(f"di «{chi}» nel foglio manca «{manca}»" for chi, manca in vuotate) + f": lì il conto non vuol dire niente, e «{a['nome_colonna']}» l'ho già lasciata vuota io (si conta da sola quando quel dato c'è). Non inventarlo e non toccare più quella casella: "
            "aggiungi il totale se l'ha chiesto, e nella risposta di' all'utente che cosa manca e che quella riga non è nel totale.")


def dillo(stato: dict, risposta):
    """Nella risposta c'e' che cosa manca, e di chi? Se no lo aggiunge l'app."""
    if not isinstance(risposta, str) or not stato.get("dati_che_mancano"):
        return risposta
    manca: dict[str, list[str]] = {}
    for chi, che, conto in stato["dati_che_mancano"]:
        parole = [re.escape(p) for p in re.findall(r"[^\W\d_]{3,}|\d+", chi)] or [re.escape(chi)]
        nome, cosa = "(?:" + "|".join(parole) + ")", re.escape(re.split(r"[^\w]", che)[0][:6] or che)
        detto = any(re.search(rf"(?i)\b{nome}\b", frase) and re.search(rf"(?i){_MANCA}", frase) for frase in re.split(r"(?<=[.!?])\s+|\n", risposta)) or re.search(rf"(?i){_MANCA}[^.\n]{{0,60}}\b{cosa}", risposta) and re.search(rf"(?i)\b{nome}\b", risposta)
        if not detto and chi not in manca.get(che, []):
            manca.setdefault(che, []).append(chi)
    if not manca:
        return risposta
    return risposta.rstrip() + "\n\n" + "\n\n".join(f"Nel foglio manca «{che}» di {' e '.join(chi[:4])}: quella riga non è nel conto." for che, chi in manca.items())
