"""«Dall'officina mi è arrivato un conto più alto del preventivo: che cosa mi ha messo in più, e quanto mi deve togliere?» (2/1/2027).

Provando Jack con un'AI vera: le voci del preventivo erano senza IVA e quelle della fattura con l'IVA, le ore erano passate da 4 a 5,5, e una voce era gia' compresa in un'altra. Jack ha detto «45,75 euro», ed erano 79,30.
Le due liste le confronta un programma, voce per voce e con la stessa IVA: che cosa c'e' in piu', quante ore, che cosa era gia' compreso, e che cosa se ne dice nei messaggi. Su che cosa era d'accordo lo decide l'AI, leggendo.
- nota():  il confronto, sotto ai documenti letti. Solo se le voci sommate danno proprio il totale scritto in fondo, in tutti e due;
- manca(): nella risposta non c'e' una delle voci in piu'. Una volta sola.
Vale anche per un ordine e la sua fattura, o la bolla. Nel dubbio niente. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_PRIMA = re.compile(r"\b(?:preventiv\w*|offert[ae]|ordin[ei]|conferma d'ordine|accord[oi]|pattuit\w|concordat\w|quote|estimate)\b")
_DOPO = re.compile(r"\b(?:fattur[ae]|conto|ricevut[ae]|parcell[ae]|bolla|ddt|scontrin[oi]|notula|invoice|bill)\b")
_CONFRONTA = re.compile(r"\b(?:confront\w*|in piu|di piu|differen\w+|non (?:mi )?torna\w*|torna(?:no)?|piu (?:alt|car|salat)\w|aument\w+|gonfiat\w|togliere|scalare|stornare|restituire|ridarmi|rimborsar\w*|giust[oaie]|corrispond\w*|ugual[ei]|divers[oaie]|controll\w*|verific\w*|quadra\w*|rispett\w+|compare|higher|overcharg\w*)\b")
_NUMERO = r"\d{1,3}(?:[.' ]\d{3})+(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?"
_RIGA = re.compile(rf"\s{{0,12}}(?:[-•*·–]\s{{1,3}}|\d{{1,2}}[.)]\s{{1,3}})?(?P<voce>[^\W\d_][^|:\n]{{2,110}}?)\s{{0,80}}(?:[:|]|\.{{3,90}}|(?<=\s)[–—-]|(?<=\s))\s{{0,80}}(?P<meno>[-–−]\s?)?(?P<e>€\s?)?(?P<imp>{_NUMERO})\s?(?P<eu>€|euro\b|eur\b)?\s{{0,20}}\Z", re.I)
_QUANTE = re.compile(rf"(?:[,;(–-]\s?|\s)(?P<q>\d{{1,5}}(?:[.,]\d{{1,2}})?)\s?(?P<u>or[ae]|h|pezz[oi]|pz\.?|mq|m2|metri|ml|m|kg|litri|l|giorn[oi]|viagg[io]|nott[ei]|person[ae]|)\s?(?:(?:a|x|×|da|per)\s?|@\s?)(?:€\s?)?(?P<p>{_NUMERO})\s?(?:€|euro|eur)?(?:\s?(?:l['’]un[ao]|cad\.?|ciascun\w|all['’]ora|l['’]ora|/\w{{1,4}}))?\)?", re.I)
_NON_UNA_VOCE = re.compile(r"\b(?:total\w*|subtotal\w*|imponibil\w*|iva\b|i\.v\.a|vat|acconto|accont\w*|saldo|da pagare|importo|netto|lordo|scadenz\w*|targa|telefono|tel|cap|p\.? ?iva|cod(?:ice)?|iban|fattura|preventivo|ordine|data|pagamento)\b")
_UN_TOTALE = re.compile(r"\b(?:total\w*|subtotal\w*|imponibil\w*|da pagare|importo|netto|lordo|somma)\b")
_ALIQUOTA = re.compile(r"\biva\b[^%\n\d]{0,30}(\d{1,2})\s?%|\b(\d{1,2})\s?%\s?(?:di\s)?iva\b")
_CON_IVA = re.compile(r"\biva\b[^.\n]{0,24}\b(?:compres|inclus)|\b(?:compres|inclus)\w{1,3} (?:di |l'|dell'|la )?\s?iva\b|\bivat[oi]\b")
_SENZA_IVA = re.compile(r"\b(?:senza|esclus\w|oltre|piu|\+) ?(?:l'|all'|la )?\s?iva\b|\biva (?:esclus|a parte|da aggiungere|non compres)|\+ ?iva\b")
_COMPRENDE = re.compile(r"\b(?:comprend\w+|compres[oaie]|inclus[oaie]|includ\w+)\b")
_PRIMA_SI_CHIEDE = re.compile(r"\b(?:chied\w+|avvis\w+|concord\w+|autorizz\w+|approv\w+|extra|preavvis\w*|conferm\w+)\b")
_VUOTE = frozenset("con per del della dei delle degli dal dalla nel nella una uno gli alla alle allo come piu che non tipo nuovo nuova nuovi nuove mano numero".split())
_UNITA = {"ore": "ore", "ora": "ore", "h": "ore", "": "pezzi", "pz": "pezzi", "pz.": "pezzi", "pezzo": "pezzi", "pezzi": "pezzi"}


def _n(t) -> float:
    t = re.sub(r"[' ]", "", str(t))
    return float(t.replace(".", "").replace(",", ".") if "," in t or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", t) else t)


def _e(x: float) -> str:
    return f"{x:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _q(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def _radici(t) -> set[str]:
    return {re.sub(r"[aeiou]\Z", "", p)[:5] for p in re.findall(r"[^\W\d_]{3,}", liscio(str(t))) if p not in _VUOTE}   # «tubo flessibile» e «tubi flessibili»


def _leggi(testo) -> dict | None:
    """{"voci": [{"nome", "q", "u", "p", "imp"}], "iva": vero | falso | None, "aliquota"}. None = le voci sommate non danno un totale scritto: non si e' letto tutto."""
    voci, totali, piano = [], [], liscio(str(testo or "")[:60_000]).replace("’", "'")
    righe = [r.rstrip() for r in str(testo or "")[:60_000].split("\n")][:800]
    for riga in righe:
        if len(riga) > 260:
            continue
        if riga.count("|") >= 2:
            celle = [x.strip() for x in riga.strip().strip("|").split("|")]
            nome, numeri = next((x for x in celle if re.search(r"[^\W\d_]{3}", x)), ""), [_n(m[1]) for x in celle if (m := re.fullmatch(rf"(?:€\s?)?({_NUMERO})\s?(?:€|euro|eur)?", x, re.I))]
            if not nome or not numeri:
                continue
            v = {"nome": nome[:80], "q": None, "u": "", "p": None, "imp": numeri[-1]}
            if len(numeri) >= 3 and abs(numeri[-3] * numeri[-2] - numeri[-1]) < .02:
                v.update(q=numeri[-3], u="ore" if re.search(r"\bor[ae]\b", liscio(riga)) else "pezzi", p=numeri[-2])
        else:
            m = _RIGA.match(riga)
            if not m or not (m["e"] or m["eu"] or re.search(r",\d\d\Z", m["imp"])):
                continue
            nome, dentro = m["voce"].strip(" ,;:-–."), _QUANTE.search(" " + m["voce"])
            v = {"nome": nome, "q": None, "u": "", "p": None, "imp": -_n(m["imp"]) if m["meno"] else _n(m["imp"])}
            if dentro and abs(_n(dentro["q"]) * _n(dentro["p"]) - v["imp"]) < .02:
                v.update(nome=(" " + m["voce"])[:dentro.start()].strip(" ,;:-–.(") or nome, q=_n(dentro["q"]), u=_UNITA.get(dentro["u"].lower(), dentro["u"].lower()), p=_n(dentro["p"]))
        che = liscio(v["nome"])
        if _UN_TOTALE.search(che) or re.search(r"\biva\b|\bvat\b", che):
            if _UN_TOTALE.search(che):
                totali.append(v["imp"])
        elif not _NON_UNA_VOCE.search(che) and _radici(v["nome"]):
            voci.append(v)
    somma = round(sum(v["imp"] for v in voci), 2)
    if not 1 <= len(voci) <= 120 or not any(abs(t - somma) < .02 for t in totali):
        return None
    aliquota = next((int(a or b) for a, b in _ALIQUOTA.findall(piano)), None)
    sopra = [t for t in totali if aliquota and abs(t - somma * (1 + aliquota / 100)) < .03 + .005 * len(voci)]
    con, senza = bool(_CON_IVA.search(piano)), bool(_SENZA_IVA.search(piano))
    iva = False if sopra else True if con and not senza else False if senza and not con else None
    return {"voci": voci, "iva": iva, "aliquota": aliquota, "somma": somma, "frasi": [" ".join(f.split()) for f in re.split(r"(?<=[.;!?])\s+|\n", str(testo)[:60_000]) if 12 < len(f) < 400]}


def _corto(d) -> str:
    return re.split(r"[\\/]", str(d))[-1]


def _quali(testi: dict) -> tuple[str, str] | None:
    """(il preventivo, la fattura): dal nome del file, se no dalle prime righe. Se ce ne sono due non si sceglie."""
    def chi(regola, altra):
        dal_nome = [d for d in testi if regola.search(re.sub(r"[_.-]", " ", liscio(_corto(d))))]
        return dal_nome or [d for d, t in testi.items() if regola.search(testa := liscio("\n".join(str(t).split("\n")[:8]))) and not altra.search(testa)]
    prima, dopo = chi(_PRIMA, _DOPO), chi(_DOPO, _PRIMA)
    return (prima[0], dopo[0]) if len(prima) == len(dopo) == 1 and prima != dopo else None


def vuole(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:5000]).replace("’", "'")
    return bool(_PRIMA.search(piano) and _DOPO.search(piano) and _CONFRONTA.search(piano))


def _abbina(prima: list[dict], dopo: list[dict]) -> list[tuple[dict | None, dict | None]] | None:
    """Le voci uguali, scritte anche con una parola in piu'. None = una somiglia a due."""
    liberi, fuori = list(prima), []
    for v in dopo:
        mie, punti = _radici(v["nome"]), []
        for x in liberi:
            sue = _radici(x["nome"])
            if mie & sue and len(mie & sue) / min(len(mie), len(sue)) >= (1 if min(len(mie), len(sue)) < 3 else .66):
                punti.append((len(mie & sue) / len(mie | sue), x))
        if len(meglio := [x for p, x in punti if p == max(q for q, _x in punti)]) > 1 or len(punti) > 1 and _radici(meglio[0]["nome"]) != mie:   # «Vernice», e prima erano «Vernice bianca» e «Vernice bianca opaca»
            return None
        fuori.append((meglio[0] if meglio else None, v))
        if meglio:
            liberi = [x for x in liberi if x is not meglio[0]]
    return fuori + [(x, None) for x in liberi]


def confronto(testi: dict) -> dict | None:
    if not (due := _quali(testi)) or not (a := _leggi(testi[due[0]])) or not (b := _leggi(testi[due[1]])):
        return None
    aliquota = a["aliquota"] or b["aliquota"]
    if (a["iva"] is None) != (b["iva"] is None) or a["iva"] != b["iva"] and not aliquota or a["aliquota"] and b["aliquota"] and a["aliquota"] != b["aliquota"]:
        return None
    for lato, altro in ((a, b), (b, a)):   # tutto con l'IVA, se uno dei due ce l'ha
        if lato["iva"] is False and (altro["iva"] or aliquota):
            for v in lato["voci"]:
                v["imp"], v["p"] = round(v["imp"] * (1 + aliquota / 100), 2), v["p"] and round(v["p"] * (1 + aliquota / 100), 2)
            lato["messa"] = True
    if not (coppie := _abbina(a["voci"], b["voci"])) or sum(bool(x and y) for x, y in coppie) < 1:
        return None
    uguali, cambiate, nuove, sparite = [], [], [], []
    for x, y in coppie:
        if x and y:
            (uguali if abs(x["imp"] - y["imp"]) < .02 else cambiate).append((x, y))
        elif y:
            dentro = next((f for f in a["frasi"] if _COMPRENDE.search(liscio(f)) and not re.search(r"\biva\b", liscio(f)) and _radici(y["nome"]) <= _radici(f)), "")
            nuove.append((y, dentro))
        else:
            sparite.append(x)
    return {"prima": due[0], "dopo": due[1], "a": a, "b": b, "uguali": uguali, "cambiate": cambiate, "nuove": nuove, "sparite": sparite, "aliquota": aliquota}


def _se_ne_parla(testi: dict, c: dict) -> list[str]:
    """Negli altri documenti (i messaggi, le mail) le righe che parlano di quelle voci, con la risposta che viene dopo."""
    parole = {r for v, _d in c["nuove"] for r in _radici(v["nome"])} | {r for _x, y in c["cambiate"] for r in _radici(y["nome"])} | ({"or", "lavor", "manod"} if any(y["u"] == "ore" for _x, y in c["cambiate"]) else set())
    fuori = []
    for d, t in testi.items():
        if d in (c["prima"], c["dopo"]) or len(str(t)) > 60_000:
            continue
        righe = [" ".join(r.split()) for r in str(t).split("\n") if r.strip()]
        for i, r in enumerate(righe):
            if _radici(r) & parole:
                fuori.append(f"«{r[:260]}»" + (f" → «{righe[i + 1][:200]}»" if i + 1 < len(righe) else ""))
    return fuori[:8]


def nota(stato: dict, chiesto, testi: dict) -> str:
    if not vuole(chiesto) or stato.get("preventivo_e_conto"):
        return ""
    tutti = {**(stato.get("documenti_letti") or {}), **testi}
    if len(tutti) > 12 or not (c := confronto(tutti)) or not (c["cambiate"] or c["nuove"] or c["sparite"]):
        return ""
    come = "tutto con l'IVA compresa" if c["a"]["iva"] or c["b"]["iva"] or c["a"].get("messa") else "come sono scritti, dell'IVA non si dice niente" if c["a"]["iva"] is None else "tutto senza IVA"
    chi = [f"in «{_corto(c[k])}» le voci sono senza IVA, qui il {c['aliquota']}% c'e' gia'" for k, lato in (("prima", c["a"]), ("dopo", c["b"])) if lato.get("messa")]
    righe = []
    if c["uguali"]:
        righe.append("- uguali: " + " · ".join(f"{y['nome']} {_e(y['imp'])}" for _x, y in c["uguali"][:30]))
    for x, y in c["cambiate"]:
        if x["q"] and y["q"] and x["u"] == y["u"]:
            di_piu = round(y["q"] - x["q"], 2)
            pezzi = [f"{_q(k)} = {_e(k * y['p'])}" for k in ((.5, 1, 1.5, 2, 2.5, 3) if y["u"] == "ore" else (1, 2, 3)) if k <= di_piu]
            righe.append(f"- {y['nome']}: prima {_q(x['q'])} {x['u']}, {_e(x['imp'])} euro; adesso {_q(y['q'])} {y['u']}, {_e(y['imp'])} euro. Differenza {_e(y['imp'] - x['imp'])}"
                         + (f": {_q(abs(di_piu))} {y['u']} in {'piu' if di_piu > 0 else 'meno'}" + ("'" if di_piu > 0 else "") if di_piu else "") + (f" (a {_e(y['p'])} l'una: {', '.join(pezzi)})" if pezzi else "")
                         + (f"{';' if di_piu else ':'} {'e ' if di_piu else ''}il prezzo di {'un\'ora' if y['u'] == 'ore' else 'uno'} era {_e(x['p'])}, adesso {_e(y['p'])}" if abs(x["p"] - y["p"]) > .015 else ""))
        else:
            righe.append(f"- {y['nome']}: prima {_e(x['imp'])} euro, adesso {_e(y['imp'])}. Differenza {_e(y['imp'] - x['imp'])}")
    righe += [f"- {y['nome']}: {_e(y['imp'])} euro, prima non c'era" + (f". Ma prima era gia' scritto: «{d[:240]}»" if d else "") for y, d in c["nuove"]]
    righe += [f"- {x['nome']}: {_e(x['imp'])} euro, c'era prima e adesso non c'e'" for x in c["sparite"]]
    tot = round(sum(v["imp"] for v in c["b"]["voci"]) - sum(v["imp"] for v in c["a"]["voci"]), 2)
    regole = [f for f in c["a"]["frasi"] if _PRIMA_SI_CHIEDE.search(liscio(f)) and not _DOPO.search(liscio(f))][:2]
    parla = _se_ne_parla(tutti, c)
    stato["preventivo_e_conto"] = {"voci": [(y["nome"], y["imp"]) for y, _d in c["nuove"]] + [(y["nome"], round(y["imp"] - x["imp"], 2)) for x, y in c["cambiate"]]}
    return (f"\n\nVOCE PER VOCE, «{_corto(c['prima'])}» e «{_corto(c['dopo'])}» (contato dall'app, {come}{'; ' + '; '.join(chi) if chi else ''}):\n" + "\n".join(righe) + f"\nIn tutto {_e(abs(tot))} euro in {'piu' if tot > 0 else 'meno'}" + ("'" if tot > 0 else "") + "."
            + (f"\nI patti: {' '.join(f'«{f[:240]}»' for f in regole)}" if regole else "") + ("\nChe cosa se ne dice altrove:\n" + "\n".join(f"- {x}" for x in parla) if parla else "")
            + "\nSu che cosa era d'accordo lo dicono quelle righe: una voce accettata resta, e con lei le ore o i pezzi accettati li' («mezz'ora in piu'»). Una voce rifiutata, mai chiesta, o gia' compresa va tolta; delle ore in piu' va tolta solo la parte mai accettata. Di' di ognuna che cosa e', quanto costa e perche', anche di quelle giuste, e poi la somma di quelle da togliere (falla con calcola).")


def manca(stato: dict, risposta) -> str:
    """Le voci in piu' di cui la risposta non parla. Una volta sola."""
    c = stato.get("preventivo_e_conto")
    if not c or c.get("detto") or not isinstance(risposta, str) or len(risposta) < 40:
        return ""
    ci_sono = _radici(risposta)
    no = [(n, imp) for n, imp in c["voci"] if not _radici(n) & ci_sono]
    if not no or len(no) == len(c["voci"]) and len(risposta) < 120:
        return ""
    c["detto"] = True
    return "Nella risposta non dici niente di " + ", ".join(f"«{n}» ({_e(imp)} euro in piu')" for n, imp in no[:6]) + ": di ognuna di' se va tolta o se e' giusta, e perche'. Poi ricontrolla la somma di quelle da togliere."
