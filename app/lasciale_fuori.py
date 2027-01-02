"""«Quelle sotto i cinque chilometri lasciale fuori», e nel foglio c'erano: 2,09 km, 4,28 km (2/1/2027, con un'AI vera).

La risposta diceva «le due uscite sotto i 5 chilometri le ho lasciate fuori», e il totale le contava. Confrontare un numero con cinque lo fa un programma, prima che il foglio nasca:
- soglie():  quello che l'utente non vuole, detto con un numero e la sua cosa («sotto i 5 chilometri», «con meno di 3 presenze», «solo quelle sopra i 100 euro»);
- gia_fatti: «quelli gia' venduti non metterceli», e nel catalogo c'era un quadro con accanto scritto «venduto il 12/12»;
- posti:     «ho dieci posti», e nel foglio di chi viene le persone fanno dodici;
- fermo():   le righe di troppo dette una per una, una volta sola.
Solo se la colonna si chiama come la cosa detta, e solo per un foglio nuovo. Nel dubbio zitto. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import come_nel_foglio, conti_detti
from .quale_riga import liscio

_NUMERO = r"(\d{1,6}(?:[.,]\d{1,2})?)"
_SOTTO = r"(?:sotto|al di sotto|meno|inferior[ei]|piu (?:cort|bass|piccol)\w)(?: (?:a|ai|al|di|dei|i|gli|le)){0,2}"
_SOPRA = r"(?:sopra|al di sopra|oltre|piu|superior[ei])(?: (?:a|ai|al|di|dei|i|gli|le)){0,2}"
_LIMITE = re.compile(rf"\b(?:(?P<sotto>{_SOTTO})|(?P<sopra>{_SOPRA})) (?P<n>{_NUMERO[1:-1]})(?![\d%/:]|[.,]\d) ?(?P<cosa>€|[a-z]{{1,16}})")
_FUORI = re.compile(r"\b(?:(?:lasci|tien|tenga)\w{0,7} (?:pure )?(?:fuori|da parte)|esclud\w{1,6}|salt(?:a|al[ei])|ignor(?:a|al[ei])|togli\w{0,4}|scart(?:a|al[ei])|non (?:(?:me|ce|mi) )?(?:le |li |la |lo )?(?:mett\w{1,6}|cont\w{1,6}|consider\w{1,6}|includ\w{1,6}|vogli\w|interess\w{1,4}|serv\w{1,4})|leave out|exclude|skip)\b")
_SOLO = re.compile(r"\b(?:solo|soltanto|solamente|unicamente|only)\b")
_QUELLE = re.compile(r"\b(?:quell[eiao]|chi|le|i|gli|tutt[ei]|those|the ones)\b")
_ALTRO_FOGLIO = re.compile(r"attes|riserv|esclus|fuori|scart|rest|non viene|non vengono|waiting|excluded")
_TOTALE = re.compile(r"\W*(?:total|somm|media|in tutto|sum\b)")
_MISURE = {"km": "chilometr", "kilometr": "chilometr", "eur": "euro", "€": "euro", "kg": "chil", "min": "minut", "h": "or", "mt": "metr", "m": "metr"}
_COLONNA_DEI_SOLDI = re.compile(r"euro|€|prezz|import|cost|spes|total|cifr|quot|valor")
_POSTI = re.compile(r"\b(?:(?:ho|abbiamo|ci sono|con|per|sono|solo|massimo|al massimo) (?:solo |soltanto |al massimo |massimo |in tutto )?(\d{1,3}) (?:posti|persone al massimo)|(?:massimo|al massimo|non piu di) (\d{1,3}) (?:persone|partecipanti|iscritti|posti))\b")
_PERSONE = re.compile(r"(?:n\W{0,3}|numero |quant[ei] )?(?:di )?(?:posti|persone|partecipanti|quanti|in quanti|seats|people)(?: occupati| prenotati)?\W*")


def _radice(x: str) -> str:
    x = liscio(x).strip(" .")
    return _MISURE.get(x, x[:-1] if len(x) > 4 else x)


def _piatto(chiesto) -> str:
    return liscio(conti_detti.cifre(str(chiesto or "")[:5000])).replace("piu'", "piu")


def _num(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"\s*(?:€\s?)?(-?\d{1,3}(?:\.\d{3}){1,3}(?:,\d{1,3})?|-?\d{1,9}(?:[.,]\d{1,3})?)\s*(?:€|euro|km|kg|m|mt|minuti|chilometri|metri)?\s*", str(v)[:60], re.I)
    if not m:
        return None
    t = m[1]
    return float(t.replace(".", "").replace(",", ".") if "," in t or re.fullmatch(r"-?\d{1,3}(?:\.\d{3}){2,3}", t) else t)


def tabelle(a: dict, minimo: int = 2) -> list[tuple[str, list[str], list[list]]]:
    """I fogli di crea_file: (il nome, le colonne, le righe), scritti a liste o a voci."""
    fogli = [f for f in a.get("fogli") if isinstance(f, dict)] if isinstance(a.get("fogli"), list) else []
    fuori = []
    for nome, righe in [*((str(f.get("nome") or ""), f.get("righe")) for f in fogli[:20]), *([("", a.get("tabella"))] if isinstance(a.get("tabella"), list) else [])]:
        righe = [r for r in righe[:3000] if r] if isinstance(righe, list) else []
        if len(righe) >= minimo and all(isinstance(r, dict) for r in righe):
            testa = list(dict.fromkeys(str(k) for r in righe for k in r))
            fuori.append((nome, testa, [[r.get(k) for k in testa] for r in righe]))
        elif len(righe) >= minimo + 1 and all(isinstance(r, list) for r in righe) and all(isinstance(c, str) and c.strip() for c in righe[0]):
            fuori.append((nome, [str(c) for c in righe[0]], [[*r, *[None] * (len(righe[0]) - len(r))] for r in righe[1:]]))
    return fuori


def soglie(chiesto) -> list[tuple[str, float, str, str]]:
    """[(«<» o «>»: quelle che NON vuole, il numero, la cosa, com'e' scritto)]"""
    fuori = []
    for frase in re.split(r"[;!?\n]|[.:](?=\s|$)", _piatto(chiesto)):
        trovati = list(_LIMITE.finditer(frase))
        if len(trovati) != 1:   # due soglie nella stessa frase: la legge l'AI
            continue
        m, prima = trovati[0], frase[:trovati[0].start()]
        via, solo = any(not re.search(r"\bnon (?:\w{1,3} ){0,2}$", frase[:x.start()]) for x in _FUORI.finditer(frase)), bool(_SOLO.search(prima[-60:]))
        if via == solo or not _QUELLE.search(prima[-60:]) or re.search(r"\b(?:non|se|quando|tranne|a meno)\b[^,]{0,20}$", prima):
            continue
        sotto = bool(m["sotto"])
        fuori.append(("<" if sotto == via else ">", float(m["n"].replace(",", ".")), m["cosa"], " ".join(m[0].split())))
    return fuori if len({(x[1], _radice(x[2])) for x in fuori}) == len(fuori) else []


def _colonna(testa: list[str], righe: list[list], cosa: str) -> int | None:
    r = _radice(cosa)
    nomi = [k for k, t in enumerate(testa) if (any(_radice(p).startswith(r) or r.startswith(_radice(p)) and len(_radice(p)) > 3 for p in re.findall(r"[a-z€]+", liscio(t))) or r == "euro" and _COLONNA_DEI_SOLDI.search(liscio(t)))
            and sum(_num(x[k]) is not None for x in righe) >= max(2, len(righe) * 0.6)]
    return nomi[0] if len(nomi) == 1 else None


def _di_troppo(chiesto, tt) -> tuple[list[str], str]:
    for come, n, cosa, scritto in soglie(chiesto):
        for nome, testa, righe in tt:
            if _ALTRO_FOGLIO.search(liscio(nome)) or (k := _colonna(testa, righe, cosa)) is None:
                continue
            male = [r for r in righe if not any(isinstance(c, str) and _TOTALE.match(liscio(c)) for c in r) and (v := _num(r[k])) is not None and (v < n - 1e-9 if come == "<" else v > n + 1e-9)]
            if male and len(male) < len(righe):
                return [" | ".join(str(c) for c in r if c not in (None, ""))[:120] for r in male], scritto
    return [], ""


def _troppe_persone(chiesto, tt) -> str:
    detti = {int(m[1] or m[2]) for m in _POSTI.finditer(_piatto(chiesto))}
    if len(detti) != 1:
        return ""
    posti = detti.pop()
    for nome, testa, righe in tt:
        kk = [k for k, t in enumerate(testa) if _PERSONE.fullmatch(liscio(t))]
        if len(kk) != 1 or _ALTRO_FOGLIO.search(liscio(nome)) or len(tt) < 2:
            continue
        vere = [r for r in righe if not any(isinstance(c, str) and _TOTALE.match(liscio(c)) for c in r)]
        quante = [_num(r[kk[0]]) for r in vere]
        if None in quante or not quante or sum(quante) <= posti or max(quante) > posti:
            continue
        fila, detto = 0, []
        for r, q in zip(vere, quante):
            fila += int(q)
            detto.append(f"{next((str(c) for c in r if isinstance(c, str) and re.search(r'[a-zA-Z]{2}', c)), '?')[:40]} {int(q)} (fanno {fila})")
        return (f"NON CREATO ANCORA: i posti sono {posti}, e nel foglio «{nome}» la colonna «{testa[kk[0]]}» fa {int(sum(quante))}. Contati uno per uno: {', '.join(detto[:60])}. Rimetti tutti in fila dal primo all'ultimo con la regola che ha dato l'utente, senza saltare nessuno, "
                f"fermati quando arrivi a {posti}, e chi viene dopo va nell'altro foglio. Poi ripeti la chiamata, e di' gli stessi nomi nella risposta.")
    return ""


_TRANNE = re.compile(r"\b(?:tranne|eccetto|a parte|escluso|esclusi|escluse|ma non|except)\b")
_PARTICIPIO = re.compile(r"\b([a-z]{2,14}(?:at|ut|it|ess|ett|ott|ert|ort|ust|pers|chius|res)[oaie])\b")
_SI = re.compile(r"\W*(?:si'?|x|ok|yes|true|vero|1|✓|✔|☑)\W*")


def gia_fatti(chiesto, letti) -> tuple[dict[str, str], list[str]]:
    """({chi non ci va: che cosa c'e' scritto accanto}, chi resta), dal foglio letto. ({}, []) = non l'ha detto, o non si capisce."""
    parole = []
    for frase in re.split(r"[;!?\n]|[.:](?=\s|$)", _piatto(chiesto)):
        dopo = [frase[x.end():] for x in _TRANNE.finditer(frase)][:1]
        if not dopo and not any(not re.search(r"\bnon (?:\w{1,3} ){0,2}$", frase[:x.start()]) for x in _FUORI.finditer(frase)):
            continue
        for m in _PARTICIPIO.finditer(dopo[0] if dopo else frase):
            prima = (dopo[0] if dopo else frase)[:m.start()]
            if re.search(r"\b(?:quell[ei]|chi|gli|i|le)\b(?: [\w']{1,10}){0,2} $", prima) and not re.search(r"\bnon (?:\w{1,8} ){0,2}$", prima):
                parole.append(m[1][:-1])
    trovati = []
    for testo in letti:
        for testa, righe in come_nel_foglio.tabelle(testo):
            nomi = next((k for k in range(len(testa)) if not re.match(r"not[ae]\b|osserv|stato\b|comment|situaz", liscio(testa[k])) and len({liscio(r[k]) for r in righe}) == len(righe) and all(re.search(r"[^\W\d_]{3}", r[k]) for r in righe)), None)
            if nomi is None or len(righe) < 3:
                continue
            for radice in dict.fromkeys(parole):
                come = re.compile(rf"(?<![a-z]){re.escape(radice)}[oaie]\b")
                for k in range(len(testa)):
                    if k == nomi:
                        continue
                    si_no = bool(come.search(liscio(testa[k])))
                    via = {r[nomi]: (f"{testa[k]}: {r[k]}" if si_no else r[k]) for r in righe if (_SI.fullmatch(liscio(r[k])) if si_no else (m := come.search(liscio(r[k]))) and not re.search(r"\b(?:non|mai|quasi|forse|da)\b[^,;]{0,15}$", liscio(r[k])[:m.start()]))}
                    if 0 < len(via) < len(righe):
                        trovati.append((via, [r[nomi] for r in righe if r[nomi] not in via]))
    return trovati[0] if len(trovati) == 1 else ({}, [])


def _ci_sono_lo_stesso(stato: dict, a: dict, chiesto) -> str:
    if not (a.get("formato") or a.get("sezioni") or a.get("fogli") or a.get("azione") == "scrivi"):
        return ""
    via, restano = gia_fatti(chiesto, list((stato.get("documenti_letti") or {}).values())[:12])
    if not via:
        return ""
    scritto = liscio(json.dumps({k: v for k, v in a.items() if k in ("sezioni", "fogli", "tabella", "testo", "contenuto", "righe")}, ensure_ascii=False, default=str)[:300_000].replace("\\n", " \n ").replace('\\"', '"'))
    for n in sorted(restano, key=len, reverse=True):   # «Ulivi al sole» resta, «Ulivi» no
        if any(liscio(v) in liscio(n) for v in via):
            scritto = scritto.replace(liscio(n), " § ")
    c_e = lambda n: bool(re.search(rf"(?<![^\W_]){re.escape(liscio(n))}(?![^\W_])", scritto))  # noqa: E731
    male = [n for n in via if len(n) > 2 and c_e(n)]
    if not male or sum(c_e(n) for n in restano) + scritto.count("§") < min(2, len(restano)):
        return ""
    return ("NON CREATO ANCORA: l'utente ha detto di lasciarli fuori, e nel documento ci sono " + "; ".join(f"«{n}» (accanto c'e' scritto «{via[n][:60]}»)" for n in male[:20]) + f". Toglili del tutto, anche dalle note in fondo. Quelli che ci vanno sono {len(restano)}: "
            + ", ".join(f"«{n[:60]}»" for n in restano[:40]) + ". Nella risposta di' lo stesso numero.")


def fermo(stato: dict, a: dict, chiesto) -> str:
    """Prima di creare il foglio. Una volta per le righe, una per i posti; la stessa chiamata ripetuta passa."""
    if not isinstance(a, dict):
        return ""
    if not stato.get("gia_fatti_detti") and (no := _ci_sono_lo_stesso(stato, a, chiesto)):
        stato["gia_fatti_detti"] = True
        return no
    if not (tt := tabelle(a)):
        return ""
    if not stato.get("lasciate_fuori_dette"):
        male, scritto = _di_troppo(chiesto, tt)
        if male:
            stato["lasciate_fuori_dette"] = True
            return (f"NON CREATO ANCORA: l'utente ha detto «{scritto}», e nel foglio ci sono {len(male)} righe che non ci vanno: " + "; ".join(f"«{r}»" for r in male[:25])
                    + ". Toglile, rifai i totali senza di loro e ripeti la chiamata. Se invece ci vanno, ripeti la stessa chiamata uguale.")
    if not stato.get("posti_detti") and (no := _troppe_persone(chiesto, tt)):
        stato["posti_detti"] = True
        return no
    return ""
