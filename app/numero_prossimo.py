"""«Il numero va avanti come faccio sempre»: il numero della fattura nuova (2/1/2027).

Una fattura del 4 gennaio 2027, e nella cartella la 18/2025, la 1/2026 e la 16/2026: con un'AI vera e' uscita la 17/2026. Con l'anno dentro al numero si riparte da 1, e le sue carte lo dicono: dopo la 18/2025 c'e' la 1/2026.
- leggi(testi): il numero scritto in cima a ogni documento, con l'anno e la data.
- nota(stato, chiesto, testi, oggi): quale tocca a quello nuovo, per l'AI.
- fermo(stato, a): sta per creare il documento con un altro numero. Una volta sola; la stessa chiamata ripetuta passa.
Nel dubbio tace: il numero detto dall'utente, due serie diverse, un anno nuovo senza niente che dica se si riparte. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import dentro_i_documenti, nomi_da_esempio
from .quale_riga import liscio

_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_TIPI = {"fattura": r"fattur[ae]", "ricevuta": r"ricevut[ae]", "parcella": r"parcell[ae]", "preventivo": r"preventiv[oi]", "notula": r"notul[ae]", "ddt": r"(?:ddt|d\.d\.t\.|document[oi] di trasporto|boll[ae] di (?:consegna|accompagnamento))"}
_QUALE = "|".join(f"(?P<{n}>{p})" for n, p in _TIPI.items())
# «Fattura n. 16/2026», «RICEVUTA N° 7», «Preventivo 2026-014», «Fattura proforma n. 3»: in cima al foglio. La proforma e la nota di credito hanno i numeri loro
_N = r"(?:n\.?\s?[°ºo.]?|nr\.?|num\.?|numero|#)"
_NUMERO = r"(?:(?P<anno_prima>20\d\d)\s?(?P<fra1>[/-])\s?(?P<n1>\d{1,5})|(?P<n2>\d{1,6})(?:\s?(?P<fra2>[/-])\s?(?P<anno_dopo>20\d\d|\d\d))?)(?![\d.,/-]*\d)(?!\s?(?:euro|€|%|giorni|pezzi|kg))"
_IN_CIMA = re.compile(rf"(?<![^\W_])(?:{_QUALE})(?P<dopo>\s(?!pro\s?forma|di credito)[a-z ]{{1,24}}?)?\s{{0,3}}(?P<segno>{_N})?\s{{0,2}}:?\s{{0,2}}{_NUMERO}")
_DAVANTI = re.compile(r"(?!.{0,40}\b(?:oggetto|rif|riferimento|vs|vostra|nostra|causale|allegat\w)\b)(?:.{2,60}[-–—:|,]\s{0,3}|\W{0,6})\Z")   # «Livia Conti - Fattura n. 16», e non «le mando la fattura n. 16»
_DA_SOLO = re.compile(rf"^\s{{0,6}}(?:numero|{_N})\s{{0,2}}(?:(?:della |di )?(?:{'|'.join(_TIPI.values())}))?\s{{0,2}}:?\s{{0,2}}{_NUMERO}\s{{0,6}}$")
_SOLO_TIPO = re.compile(rf"^\W{{0,6}}(?:{_QUALE})\W{{0,6}}$")
_DATA = re.compile(r"(?<!\d)(\d{1,2})(?:°|º)?\s{1,3}(" + "|".join(_MESI) + r")\s{1,3}(20\d\d)|(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)(?!\d)")
_SENZ_ANNO = re.compile(r"(?<!\d)(\d{1,2})(?:°|º)?\s{1,3}(" + "|".join(_MESI) + r")\b(?!\s{1,3}20\d\d)")
# «mi prepari la fattura», «mi serve una ricevuta», «fammi il preventivo»
_NE_VUOLE_UNA = re.compile(rf"\b(?:prepar|fa(?:i|mmi|cci|re|rmi|mi|tt)?\b|scriv|cre[aio]|compil|emett|gener|mi serve|ci serve|mi servono|ci vuole|vorrei|devo (?:fare|mandare|emettere)|butta)[^.?!;\n]{{0,50}}?\b(?:{_QUALE})")
# il numero lo dice lui, o una di quelle che non sono nella cartella: allora si fa come dice
_LO_DICE_LUI = re.compile(rf"\b(?:col|con il|metti(?:ci)?(?: il)?|il|la|e'? (?:il|la)|sara (?:il|la)) numero (?:e' |sara )?\d|\b{_N}\s{{0,2}}\d{{1,6}}\b|\bnumero[: ]{{1,3}}\d|\bultim[oa] (?:\w+ ){{0,4}}(?:e|era|e'|e' stat\w|numero)\s(?:\w+ ){{0,3}}\d|\b(?:la|il|come la|come il) (?:prim[oa]|second[oa]|terz[oa])\b|\bsenza (?:il )?numero|\bil numero (?:lo metto|ce lo metto|lascia|non)")
_COPIA_VECCHIA = re.compile(r"\b(?:correggi|corregger\w|rifa\w{0,4}|rifare|ristamp\w+|traduci\w{0,2}|sistema\w{0,2}|modific\w+|aggiorna\w{0,2})\b[^.?!\n]{0,40}\b(?:fattur|ricevut|parcell|preventiv|notul)")


def _piano(t) -> str:
    return liscio(str(t or "")).replace("’", "'")


def _che_tipo(m: re.Match) -> str:
    return next((n for n in _TIPI if m.groupdict().get(n)), "")


def _anno(x: str | None) -> int | None:
    return None if not x else int(x) if len(x) == 4 else 2000 + int(x)


def _prima_data(t: str) -> datetime.date | None:
    for m in _DATA.finditer(t):
        try:
            return datetime.date(int(m[3]), _MESI.index(m[2]) + 1, int(m[1])) if m[2] else datetime.date(int(m[6]), int(m[5]), int(m[4]))
        except ValueError:
            continue
    return None


def _in_cima(testo) -> dict | None:
    """Il numero del documento, nelle prime righe: {"tipo", "n", "anno", "data", "scritto", "come"}"""
    righe = [r.strip(" #*|\t") for r in _piano(str(testo or "")[:3000]).split("\n") if r.strip(" #*|\t")][:14]
    tipo = ""
    for k, r in enumerate(righe):
        m = _IN_CIMA.search(r[:200])
        if m and (not _DAVANTI.match(r[:m.start()]) or not m["segno"] and not (m["anno_dopo"] or m["anno_prima"]) and m.end() < len(r.rstrip(" .")) - 30):   # «come da preventivo 12 del…»: parla di un altro
            m = None
        if m:
            tipo = _che_tipo(m)
        elif tipo:
            m = _DA_SOLO.match(r[:120])
        elif s := _SOLO_TIPO.match(r[:60]):
            tipo = _che_tipo(s)
        if not m:
            continue
        scritto = (m["n1"] or m["n2"])
        pezzo = r[:200][m.start("anno_prima") if m["n1"] else m.start("n2"):m.end()]
        data = _prima_data("\n".join(righe[k:k + 8])) or _prima_data("\n".join(righe))
        return {"tipo": tipo, "n": int(scritto), "anno": _anno(m["anno_prima"] or m["anno_dopo"]), "data": data, "scritto": pezzo.strip(), "cifre": len(scritto) if scritto[0] == "0" else 0, "prima": bool(m["n1"]), "fra": m["fra1"] or m["fra2"] or "", "corto": bool(m["anno_dopo"]) and len(m["anno_dopo"]) == 2}
    return None


def leggi(testi: dict) -> dict[str, dict]:
    return {str(d): x for d, t in list((testi or {}).items())[:200] if (x := _in_cima(t))}


def _cartella(d: str) -> str:
    return re.sub(r"[\\/]?[^\\/]*$", "", str(d)).replace("\\", "/").rstrip("/").lower()


def _le_altre(stato: dict, letti: dict[str, dict], tipo: str) -> dict[str, dict] | None:
    """Quelle della stessa cartella che non sono state lette: il numero sta nel nome del file («fattura 16-2026.docx»). None = la cartella non e' stata guardata tutta, e potrebbero essercene altre."""
    dove = {_cartella(d) for d, x in letti.items() if x["tipo"] == tipo}
    gia, fuori, viste = {re.split(r"[\\/]", d)[-1].lower() for d in letti}, {}, set()
    for testo in stato.get("letti_pc") or ():
        cartella, file = nomi_da_esempio.nell_elenco(str(testo))
        if not file or not (qui := next((d for d in dove if d == (c := cartella.replace("\\", "/").rstrip("/").lower()) or d.endswith("/" + c) or c.endswith("/" + d)), "")):
            continue
        viste.add(qui)
        for f in file:
            if f.lower() in gia or not (m := re.search(_QUALE, _piano(f))) or _che_tipo(m) != tipo or re.search(r"pro\s?forma|di credito|bozza|copia", _piano(f)):
                continue
            nome = re.sub(r"[_\s]+", " ", _piano(re.sub(r"\.\w{2,5}$", "", f)))
            n = re.search(r"(?<!\d)(?P<a1>20\d\d)\s?[-/. ]\s?(?P<n1>\d{1,4})(?!\d)(?!\s?[-/.]\s?\d)|(?<!\d)(?P<n2>\d{1,5})\s?[-/. ]\s?(?P<a2>20\d\d)(?!\d)(?!\s?[-/.]\s?\d)|(?<!\d)(?P<n3>\d{1,4})(?!\d)", nome)
            if not n or n["n3"] and len(re.findall(r"\d+", nome)) > 1:   # un nome da cui il numero non si capisce: «fattura Rossi.pdf»
                return None
            fuori[f] = {"tipo": tipo, "n": int(n["n1"] or n["n2"] or n["n3"]), "anno": _anno(n["a1"] or n["a2"]), "data": None, "scritto": (n["n1"] or n["n2"] or n["n3"]) + (f"/{n['a1'] or n['a2']}" if n["a1"] or n["a2"] else "")}
    for m in stato.get("messages") or ():   # «leggi» della cartella intera: le ha lette tutte
        for k in (m.get("tool_calls") or ()) if isinstance(m, dict) else ():
            try:
                a = json.loads(((k or {}).get("function") or {}).get("arguments") or "{}", strict=False)
            except (ValueError, TypeError):
                continue
            if isinstance(a, dict) and a.get("azione") == "leggi" and a.get("cartella") and a.get("file") in (None, "", "*", [], ["*"]):
                c = str(a["cartella"]).replace("\\", "/").rstrip("/").lower()
                viste |= {d for d in dove if d == c or d.endswith("/" + c) or c.endswith("/" + d)}
    return fuori if dove and dove <= viste else None


def _scrivi(come: dict, n: int, anno: int | None) -> str:
    """Il numero nuovo scritto come gli altri: «17/2026», «2026-017», «17/26»."""
    cifra = str(n).zfill(come["cifre"]) if come["cifre"] else str(n)
    if come["anno"] is None or anno is None:
        return cifra
    a = f"{anno % 100:02d}" if come["corto"] else str(anno)
    return f"{a}{come['fra']}{cifra}" if come["prima"] else f"{cifra}{come['fra']}{a}"


def _che_data(chiesto: str, oggi: datetime.date) -> datetime.date:
    """La data che vuole sul documento nuovo: quella detta («la data e' lunedi' 4 gennaio»), se no oggi."""
    for m in re.finditer(r"\b(?:la data|con data|datat\w|in data|data)\b[^.?!\n]{0,40}", chiesto):
        if g := _prima_data(m[0]):
            return g
        if s := _SENZ_ANNO.search(m[0]):
            possibili = []
            for a in (oggi.year - 1, oggi.year, oggi.year + 1):
                try:
                    possibili.append(datetime.date(a, _MESI.index(s[2]) + 1, int(s[1])))
                except ValueError:
                    continue
            if possibili:
                return min(possibili, key=lambda g: abs((g - oggi).days))
    return oggi


def prossimo(letti: dict[str, dict], tipo: str, anno: int) -> dict | None:
    """Quale numero tocca in quell'anno: {"n", "scritto", "perche"}. None = non si capisce."""
    suoi = {d: x for d, x in letti.items() if x["tipo"] == tipo}
    vere = [x for x in suoi.values() if "prima" in x]   # lette davvero: come si scrive il numero lo dicono loro
    if not vere or len({(x["anno"] is None, x["prima"]) for x in vere}) > 1 or any((x["anno"] is None) != (vere[0]["anno"] is None) and x["anno"] is None for x in suoi.values()):   # due modi di numerare: due serie
        return None
    per_anno: dict[int, dict[int, str]] = {}
    for d, x in suoi.items():
        a = x["anno"] or (x["data"].year if x["data"] else None)
        if a is None or x["anno"] and x["data"] and not 0 <= x["data"].year - x["anno"] <= 1:
            return None
        per_anno.setdefault(a, {}).setdefault(x["n"], d)
    anni = sorted(per_anno)
    riparte = None
    for prima, dopo in zip(anni, anni[1:]):   # dopo la 18/2025 c'e' la 1/2026: ogni anno da capo. Dopo la 18 del 2025 la 19 del 2026: sempre di seguito
        va_avanti = min(per_anno[dopo]) > max(per_anno[prima])
        nuovo = True if not va_avanti else False if all(x["anno"] is None for x in suoi.values()) else None
        if nuovo is not None and riparte is not None and nuovo != riparte:
            return None
        riparte = nuovo if nuovo is not None else riparte
    nome = lambda d: f"«{re.split(r'[\\/]', d)[-1]}»"  # noqa: E731
    come = next((x for x in sorted(vere, key=lambda x: (x["anno"] or 0, x["n"]), reverse=True)), vere[0])
    if anno < anni[-1]:
        return None
    if anno in per_anno:
        ultimo = max(per_anno[anno])
        return {"n": ultimo + 1, "scritto": _scrivi(come, ultimo + 1, anno), "perche": f"l'ultima del {anno} che c'e' e' la {suoi[per_anno[anno][ultimo]]['scritto']} ({nome(per_anno[anno][ultimo])})", "sicuro": True, "come": come}
    ultimo = max(per_anno[anni[-1]])
    if riparte:
        prima, dopo = next((p, q) for p, q in zip(reversed(anni[:-1]), reversed(anni[1:])) if min(per_anno[q]) <= max(per_anno[p]))
        x, y = suoi[per_anno[prima][max(per_anno[prima])]], suoi[per_anno[dopo][min(per_anno[dopo])]]
        return {"n": 1, "scritto": _scrivi(come, 1, anno), "perche": f"del {anno} non ce n'e' ancora nessuna, e coi numeri riparte da 1 ogni anno (dopo la {x['scritto']}{'' if x['anno'] else f' del {prima}'} c'e' la {y['scritto']}{'' if y['anno'] else f' del {dopo}'})", "sicuro": True, "come": come}
    if riparte is False:
        tutti = max(n for nn in per_anno.values() for n in nn)
        return {"n": tutti + 1, "scritto": _scrivi(come, tutti + 1, anno), "perche": f"i numeri vanno avanti anche quando cambia l'anno, e l'ultima che c'e' e' la {tutti}", "sicuro": True, "come": come}
    if come["anno"]:   # l'anno sta nel numero, e di anni se ne vede uno solo: quasi sempre si riparte, ma lo sa lui
        return {"n": 1, "scritto": _scrivi(come, 1, anno), "perche": f"del {anno} non ce n'e' ancora nessuna, e con l'anno nel numero si riparte da 1 (l'ultima che c'e' e' la {suoi[per_anno[anni[-1]][ultimo]]['scritto']})", "sicuro": False, "come": come}
    return None


def nota(stato: dict, chiesto, testi: dict, oggi: datetime.date) -> str:
    """Quale numero tocca a quella nuova, detto all'AI insieme ai documenti letti."""
    c = _piano(str(chiesto or "")[:6000])
    if not (m := _NE_VUOLE_UNA.search(c)) or _LO_DICE_LUI.search(c) or _COPIA_VECCHIA.search(c):
        return ""
    tipo, letti = _che_tipo(m), leggi({**dentro_i_documenti.interi(stato), **(testi or {})})
    altre, giorno = _le_altre(stato, letti, tipo), _che_data(c, oggi)
    if altre is None:   # ne ha letta una sola, e nella cartella ce ne possono essere altre venti
        return ""
    letti = {**letti, **altre}
    p = prossimo(letti, tipo, giorno.year)
    if not p or stato.get("numero_prossimo", {}).get("detto") == p["scritto"]:
        return ""
    stato["numero_prossimo"] = {"tipo": tipo, "anno": giorno.year, "letti": letti, "detto": p["scritto"]}
    return (f"\n\nIL NUMERO DI QUELLA NUOVA ({tipo}), gia' guardato nei documenti dell'utente: con la data del {giorno.day} {_MESI[giorno.month - 1]} {giorno.year} tocca alla n. {p['scritto']}: {p['perche']}."
            + ("" if p["sicuro"] else " Nella risposta digli che sei ripartito da 1 perche' e' la prima dell'anno, cosi' se lui fa in un altro modo te lo dice.")
            + (" Se ne fai piu' d'una, le altre vanno di seguito." if re.search(r"\b(?:fatture|ricevute|parcelle|preventivi|notule)\b", m[0]) else " Lo stesso numero va nel titolo, nel testo e nel nome del file."))


def _testo_di(a: dict) -> str:
    """Le prime righe del documento che sta per creare."""
    righe = [str(a.get("titolo") or "")]
    for s in a.get("sezioni") or [] if isinstance(a.get("sezioni"), list) else []:
        if isinstance(s, dict):
            righe += [str(s.get("titolo") or ""), str(s.get("testo") or "")[:1500]]
    for f in a.get("fogli") or [] if isinstance(a.get("fogli"), list) else []:
        for r in (f.get("righe") or [])[:14] if isinstance(f, dict) and isinstance(f.get("righe"), list) else []:
            if isinstance(r, list):
                righe.append(" ".join(str(x) for x in r if x not in (None, ""))[:300])
    return "\n".join([*righe, str(a.get("testo") or a.get("contenuto") or "")[:1500]])


def fermo(stato: dict, a: dict) -> str:
    """Sta per creare la fattura col numero sbagliato: gli si dice quello giusto. Una volta sola."""
    p = stato.get("numero_prossimo")
    if not p or not isinstance(a, dict) or p.get("fermata") or not (suo := _in_cima(_testo_di(a))) or suo["tipo"] != p["tipo"]:
        return ""
    anno = suo["data"].year if suo["data"] else p["anno"]
    giusto = prossimo(p["letti"], p["tipo"], anno)
    fatti = stato.get("numeri_fatti") or []
    if not giusto:
        return ""
    libero = giusto["n"] + len(set(fatti))
    if suo["n"] in fatti or suo["n"] == libero and suo["anno"] in (None, anno):
        stato["numeri_fatti"] = [*fatti, suo["n"]]
        return ""
    gia = next((d for d, x in p["letti"].items() if x["tipo"] == p["tipo"] and x["n"] == suo["n"] and (x["anno"] or (x["data"].year if x["data"] else None)) == (suo["anno"] or anno)), "")
    p["fermata"] = True
    return (f"NON CREATO ANCORA: il numero non e' quello. Hai scritto la n. {suo['scritto']}" + (f", che c'e' gia' («{re.split(r'[\\/]', gia)[-1]}»)" if gia else "") + f", e con la data del {anno} tocca alla n. {_scrivi(giusto['come'], libero, anno)}: {giusto['perche']}. "
            "Rifai la stessa chiamata col numero giusto, nel titolo, nel testo e nel nome del file. Se l'utente ha detto lui un altro numero, ripeti la chiamata com'era.")
