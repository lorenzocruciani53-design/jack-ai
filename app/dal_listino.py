"""«Il fornitore mi ha mandato i prezzi nuovi: mi metti i costi nuovi al posto di quelli vecchi, guardando il codice?» (1/1/2027).

Provando Jack con un'AI vera: quattordici codici abbinati a occhio, e due sbagliati: il cacciavite (che nel listino c'era) «il fornitore non lo fa piu'», e la prolunga (che non c'era) ha preso il prezzo della multipresa, la riga sotto.
Un abbinamento per codice lo fa il computer: 412 e 00412 sono lo stesso, 02231 e 02230 no, e «11,00 per 100 pezzi» e' 0,11 a pezzo.
- vuole():     mettere nel proprio foglio i prezzi, i costi o le quantita' che stanno in un altro documento;
- trova():     riga per riga: quali cambiano, quali restano perche' di la' non ci sono, quali non sono sicuri. None = le due tabelle non si leggono bene, e decide l'AI;
- nota():      i cambi, e la chiamata gia' pronta (li scrive l'app, come quelli di cambi_a_regole.py);
- fermo(), manca():  un valore scritto in una riga che doveva restare; gli articoli rimasti col prezzo di prima, non detti.
Sta sul server: vale anche per i Jack non aggiornati."""
from __future__ import annotations

import json
import math
import re
import statistics

from . import cambi_a_regole
from .quale_riga import liscio

_SOLDI = r"(?:prezz\w|cost[oi]\b|tariff\w|listin\w|import\w|prices?\b|costs?\b)"
_PEZZI = r"(?:giacenz\w|quantita\b|scort\w|pezzi\b|disponibilita\b|stock\b)"
_VERBO = re.compile(r"\b(?:mett(?:i|imi|ere|ermi|ici|iamo|a|ile|ili|icel\w)|aggiorn\w+|cambi(?:a|ami|are|armi|ale|ali|amel\w)?|sostitu\w+|riport\w+|copi(?:a|ami|are|armi)|sistem\w+|corregg\w+|inseri\w+|scriv(?:i|imi|ere|ermi|ici)|update|replace|put)\b")
_NUOVI = re.compile(r"\b(?:nuov[oiae]|aggiornat[oiae]|fornitor\w|listin\w|catalog\w|inventari\w|cambiat[oiae]|aumentat[oiae]|al posto|di quest'anno|del 20\d\d|codic\w|new|supplier)\b")
# un conto, una colonna in piu', solo alcuni, un foglio nuovo: non e' una copia per codice, e decide l'AI
_ALTRO = re.compile(r"\b(?:\d{1,3} ?(?:%|per ?cento)|percentual\w|scont\w+|rincar\w+|aument(?:a|ami|ali|ale|are)\b|abbass(?:a|ami|ali|ale|are)\b|arrotond\w+|(?:colonn\w|foglio|file|excel|tabella) (?:nuov|in piu|a parte|accanto)\w*|nuov[oa] (?:colonna|foglio|file|excel|tabella|scheda)|"
                    r"aggiung\w+ (?:una|la) colonna|solo (?:quell\w|i\b|le\b|gli\b|se\b|per\b|a\b)|soltanto|tranne|eccetto|a parte (?:il|lo|la|i|gli|le|quell\w)|escluso|esclus[ie]\b|media\b|margin\w|se (?:e|sono) (?:piu|meno|aument\w*|cambiat\w|maggior\w*|minor\w*)|piu (?:alt|bass)\w|except|only|"
                    r"(?:scriv(?:i|imi|ere|ermi)|manda(?:gli|le|mi|re)?|prepara(?:mi)?|rispondi\w*) (?:\w+ ){0,2}(?:mail|email|e-mail|messaggio|lettera))\b")
_SOLO_DIRLO = re.compile(r"\b(?:dimmi|mi dici|fammi (?:sapere|vedere)|elenca\w*|confront\w+|controll\w+|verific\w+) (?:solo |prima |soltanto )?(?:quali|quanto|cosa|che cosa|se|le differenze|i prezzi|i costi)\b")
_NON = re.compile(r"\b(?:non|senza) (?:\w+ ){0,2}(?:aggiorn|cambi|tocc|mett|modific)\w*(?: \w+){0,3} (?:prezz|cost|quantit)")
_CODICE = re.compile(r"^(?:cod(?:ice|\.)?(?: (?:articolo|art\.?|prodotto|fornitore|ean|a barre))?|cod\.? ?art\.?|sku|ean|rif(?:erimento)?\.?|art\.?|articolo n\.?|code|id|matricola|isbn)$")
_NOME = re.compile(r"^(?:articol\w|descrizion\w|prodott\w|nome|voce|materiale|item|description|product)\b")
_CONFEZIONE = re.compile(r"\b(?:confezion\w|conf\b|imball\w|pezzi per|pz per|pz/conf|unita di (?:vendita|misura)|um\b|u\.m\.|formato|pack)")
_A_PEZZO = re.compile(r"\b(?:unitari\w|a pezzo|al pezzo|cad\b|cadauno|l'uno|a pz|unit)\b")
_NUMERO = re.compile(r"[€$£]?\s{0,2}(\d{1,3}(?:\.\d{3}){1,3}(?:,\d{1,4})?|\d{1,7}(?:[.,]\d{1,4})?)\s{0,2}(?:€|\$|£|euro|eur)?", re.I)
MASSIMO_RIGHE, CASELLE, QUANTI, BLOCCO = 4000, 30_000, 2500, 120


def vuole(chiesto) -> bool:
    t = liscio(" ".join(str(chiesto or "")[:5000].split()).replace("’", "'"))
    return bool(20 <= len(t) and (re.search(rf"\b{_SOLDI}", t) or re.search(rf"\b{_PEZZI}", t)) and _VERBO.search(t) and _NUOVI.search(t) and not _ALTRO.search(t) and not _SOLO_DIRLO.search(t) and not _NON.search(t))


def _numero(t) -> float | None:
    m = _NUMERO.fullmatch(" ".join(str(t or "").replace("\u00a0", " ").split()))
    if not m:
        return None
    n = m[1]
    if re.fullmatch(r"\d{1,3}(?:\.\d{3}){1,3}(?:,\d{1,4})?", n):
        n = n.replace(".", "")
    return float(n.replace(",", "."))


def chiave(t) -> str:
    """«00412», «412» e «A-412», «a 412»: lo stesso codice scritto in due modi."""
    nudo = re.sub(r"[^0-9a-z]", "", liscio(str(t or "")))
    return nudo.lstrip("0") or ("0" if nudo else "") if nudo.isdigit() else nudo


def tabella(testo) -> tuple[list[str], list[list[str]]] | None:
    """La tabella piu' lunga del documento letto: (i titoli, le righe)."""
    righe = [r.strip() for r in str(testo or "")[:400_000].split("\n")]
    migliore = None
    for taglio in (";", "|", "\t", ","):
        for i, r in enumerate(righe[:60]):
            titoli = [" ".join(c.split()).strip('"') for c in r.strip("|").split(taglio)]
            if not 2 <= len(titoli) <= 30 or not any(re.search(rf"\b(?:{_SOLDI}|{_PEZZI}|netto|valore)", liscio(c)) for c in titoli) or sum(_numero(c) is not None for c in titoli) > 0:
                continue
            dati = []
            for x in righe[i + 1:i + 1 + MASSIMO_RIGHE * 2]:
                celle = [" ".join(c.split()).strip('"') for c in x.strip("|").split(taglio)]
                if len(celle) == len(titoli) and not all(re.fullmatch(r"[-: ]*", c) for c in celle):
                    dati.append(celle)
            if len(dati) >= 3 and (not migliore or len(dati) > len(migliore[1])):
                migliore = titoli, dati
            break
        if migliore:
            break
    return migliore if migliore and len(migliore[1]) <= MASSIMO_RIGHE else None


def _in_comune(mia: list[str], sua: list[str], nome) -> float:
    a, b = [nome(x) for x in mia if nome(x)], [nome(x) for x in sua if nome(x)]
    if len(a) < 3 or len(b) < 3 or len(set(a)) < len(a) * .8 or len(set(b)) < len(b) * .8:   # un codice sta su una riga sola, o quasi
        return 0
    return len(set(a) & set(b)) / min(len(set(a)), len(set(b)))


def _pezzi(t) -> int | None:
    """«100 pezzi», «conf. da 50», «1 scatola», «pz 12»: quanti. None = non lo dice."""
    m = re.findall(r"\d{1,5}", str(t or ""))
    return int(m[0]) if len(m) == 1 and 0 < int(m[0]) <= 20_000 else 1 if not m and re.search(r"\b(?:pz|pezzo|nr|cad|unita|scatola|conf\w*)\b", liscio(str(t or ""))) else None


def _bello(n: float) -> str:
    t = f"{n:,.4f}".rstrip("0")
    t = t + "0" * max(0, 2 - len(t.partition(".")[2]))
    return t.replace(",", " ").replace(".", ",").replace(" ", ".")


def trova(chiesto, cc: dict[str, dict], testo) -> dict | None:
    """Le due tabelle accostate. {"fatti": come in cambi_a_regole, "restano": [(codice, nome, valore, di la' c'e' quasi)], "dubbi", "uguali", "altri"}."""
    sua = tabella(testo)
    t = liscio(" ".join(str(chiesto or "")[:5000].split()).replace("’", "'"))
    if not sua:
        return None
    titoli, dati = sua
    colonna = lambda j: [r[j] for r in dati]  # noqa: E731
    soldi = bool(re.search(rf"\b{_SOLDI}", t))
    parole = [p for p, re_ in (("cost", r"\bcost[oi]\b|acquisto|\bcosts?\b"), ("prezz", r"\bprezz|\bprices?\b"), ("tariff", r"\btariff"), ("import", r"\bimport")) if re.search(re_, t)] if soldi else ["giacenz", "quantit", "scort", "pezz", "disponib", "stock"]
    migliore = None
    for nome, f in cc.items():
        if not f["titoli"]:
            continue
        righe = {r: x for r, x in f["righe"].items() if r > f["testa"]}
        mie = {c: [x.get(c, "") for x in righe.values()] for c in f["titoli"]}
        # dove si scrive: la colonna di cui parla, con dei numeri e senza conti
        buone = [c for c in mie if any(p in liscio(f["titoli"][c]) or p == "prezz" and "price" in liscio(f["titoli"][c]) for p in parole) and not any(f"{c}{r}" in f["formule"] for r in righe) and sum(_numero(v) is not None for v in mie[c]) >= 3]
        if "cost" in parole and len(buone) > 1:   # «i costi nuovi … il prezzo di vendita poi si fa da solo»
            buone = [c for c in buone if re.search(r"cost|acquist", liscio(f["titoli"][c]))] or buone
        if len(buone) != 1:
            continue
        for c in mie:
            if c == buone[0]:
                continue
            for j, suo in enumerate(titoli):
                codice = bool(_CODICE.match(liscio(f["titoli"][c]).strip()) and _CODICE.match(liscio(suo).strip()))
                nomi = bool(_NOME.match(liscio(f["titoli"][c]).strip()) and _NOME.match(liscio(suo).strip()))
                if not codice and not nomi:
                    continue
                come = chiave if codice else lambda x: liscio(" ".join(str(x).split())).strip()
                quanto = _in_comune(mie[c], colonna(j), come)
                if quanto >= .5 and (not migliore or (codice, quanto) > migliore[0]):
                    migliore = (codice, quanto), nome, righe, c, j, buone[0], come
    if not migliore:
        return None
    _q, nome, righe, c, j, dove, come = migliore
    valori = [k for k, x in enumerate(titoli) if k != j and re.search(rf"\b(?:{_SOLDI if soldi else _PEZZI}|netto|valore)", liscio(x)) and sum(_numero(v) is not None for v in colonna(k)) >= len(dati) * .7]
    if len(valori) > 1:   # «prezzo 2026;prezzo 2027», «listino;netto»: quale vuole lo dice lui, o non si sa
        detti = [k for k in valori if (anno := re.search(r"20\d\d", titoli[k])) and anno[0] in t] or [k for k in valori if re.search(r"\bnuov", liscio(titoli[k]))]
        valori = detti if len(detti) == 1 else [k for k in valori if liscio(titoli[k]).strip() == liscio(cc[nome]["titoli"][dove]).strip()]
    if len(valori) != 1 or any(re.search(r"\bscont", liscio(x)) for x in titoli):
        return None
    k = valori[0]
    conf = [x for x, y in enumerate(titoli) if x not in (j, k) and _CONFEZIONE.search(liscio(y))]
    a_pezzo = bool(_A_PEZZO.search(liscio(titoli[k])))
    di_la: dict[str, list] = {}
    for r in dati:
        if come(r[j]):
            di_la.setdefault(come(r[j]), []).append(r)
    cella = cc[nome]
    articolo = next((x for x in cella["titoli"] if x not in (c, dove) and _NOME.match(liscio(cella["titoli"][x]).strip())), "")
    suo_nome = next((x for x, y in enumerate(titoli) if x not in (j, k) and _NOME.match(liscio(y).strip())), None)
    nuovi, erano, restano, dubbi, uguali, spiegati = {}, {}, [], [], 0, []
    rapporti = []
    for r, x in righe.items():
        codice, era = x.get(c, ""), _numero(x.get(dove))
        if era is not None and re.fullmatch(r"\d{1,9}(?:\.\d{1,15})?", vero := str(cella["veri"].get(f"{dove}{r}") or "")):   # si vede 0,09, ed e' 0,0875
            era = float(vero)
        if not come(codice) or dove not in x:
            continue
        di = x.get(articolo) or codice
        if not (li := di_la.get(come(codice))):
            vicino = next((y for q, yy in di_la.items() for y in yy if come is chiave and q.isdigit() and come(codice).isdigit() and abs(int(q) - int(come(codice))) == 1), None) if len(come(codice)) <= 15 else None
            restano.append((codice, di, x[dove], f"{vicino[j]} {vicino[suo_nome] if suo_nome is not None else ''}".strip() if vicino and not any(come(v.get(c, "")) == come(vicino[j]) for v in righe.values()) else "", r))
            continue
        prezzi = {(_numero(y[k]), _pezzi(y[conf[0]]) if conf else 1) for y in li}
        if len(prezzi) != 1 or (n := next(iter(prezzi)))[0] is None or era is None:
            dubbi.append(f"{di} ({codice}): " + ("di la' ha due valori diversi" if len(prezzi) > 1 else f"«{li[0][k]}» e «{x[dove]}» non si capiscono"))
            continue
        quanto, pz = n
        if soldi and era:
            intero, uno = quanto / era, quanto / (pz or 1) / era
            va = lambda q: .5 <= q <= 2  # noqa: E731
            if (pz or 1) > 1 and not a_pezzo and va(uno) and not va(intero):
                spiegati.append(f"{di}: {_bello(quanto)} per {pz} = {_bello(quanto / pz)}")
                quanto = quanto / pz
            elif (pz or 1) > 1 and not a_pezzo and va(uno) and va(intero) or not va(intero):
                dubbi.append(f"{di} ({codice}): adesso {x[dove]}, di la' {li[0][k]}" + (f" per «{li[0][conf[0]]}»" if conf else "") + ": la differenza e' troppo grande, o non si sa se e' il prezzo di uno o della confezione")
                continue
            rapporti.append(quanto / era)
        quanto = round(quanto, 4)
        if math.isclose(quanto, era, abs_tol=5e-5):
            uguali += 1
            continue
        nuovi[nome, f"{dove}{r}"], erano[nome, f"{dove}{r}"] = int(quanto) if quanto == int(quanto) else quanto, x[dove]
    if len(nuovi) < 2 or len(nuovi) > QUANTI or len(dubbi) > max(3, len(nuovi) // 2) or len(restano) > len(nuovi) + uguali or rapporti and not .5 <= statistics.median(rapporti) <= 2:
        return None
    miei = {come(x.get(c, "")) for x in righe.values()}
    return {"fatti": {"nuovi": nuovi, "erano": erano, "note": [], "dubbi": dubbi[:12]}, "restano": restano, "dubbi": dubbi, "uguali": uguali, "spiegati": spiegati, "altri": sum(q not in miei for q in di_la), "foglio": nome, "col_codice": come is chiave,
            "colonna": cella["titoli"][dove], "dove": dove, "chi": {f"{dove}{r}": (x.get(c, ""), x.get(articolo) or x.get(c, "")) for r, x in righe.items() if dove in x}}


def a_blocchi(t: dict, doc: str) -> list[dict]:
    """Tanti cambi, poche chiamate: cento righe per volta, ognuna trovata col suo codice. [] = sono pochi, o un codice non basta a trovare la riga."""
    nuovi = [(casella, v) for (_f, casella), v in t["fatti"]["nuovi"].items()]
    if len(nuovi) <= 40 or not t["col_codice"]:
        return []
    righe = [{"quale": t["chi"][casella][0], t["colonna"]: v} for casella, v in nuovi]
    return [{"azione": "foglio", "file": [doc], "che": "compila", "foglio": t["foglio"], "righe": righe[i:i + BLOCCO]} for i in range(0, len(righe), BLOCCO)]


def nota(t: dict, doc: str, altro: str) -> str:
    quante = len(t["fatti"]["nuovi"])
    righe = "\n".join(f"- {cella[1]}: {t['chi'][cella[1]][1]} ({t['chi'][cella[1]][0]}): {t['fatti']['erano'][cella]} → {_bello(float(v))}" for cella, v in list(t["fatti"]["nuovi"].items())[:80]) + (f"\n- …e altre {quante - 80}" if quante > 80 else "")
    restano = "\n".join(f"- {di} ({codice}): resta {era}" + (f" (di la' c'e' «{quasi}», che e' un'altra cosa)" if quasi else "") for codice, di, era, quasi, _r in t["restano"][:60]) + (f"\n- …e altri {len(t['restano']) - 60}" if len(t["restano"]) > 60 else "")
    return (f"\n\nI VALORI NUOVI, GIA' ABBINATI: riga per riga, dal computer, fra «{doc}» (foglio «{t['foglio']}», colonna «{t['colonna']}») e «{altro}». Cambiano {len(t['fatti']['nuovi'])} righe:\n{righe}"
            + (f"\nQUESTI DI LA' NON CI SONO, e restano com'erano ({len(t['restano'])}): dillo all'utente, uno per uno:\n{restano}" if restano else "\nCi sono tutti: nessuno resta col valore vecchio per mancanza.")
            + (f"\nGia' uguali: {t['uguali']}." if t["uguali"] else "") + ("\nDivisi per la confezione: " + "; ".join(t["spiegati"][:12]) + "." if t["spiegati"] else "")
            + ("\nNON SICURI, restano com'erano: dillo e chiedi: " + "; ".join(t["dubbi"][:12]) + "." if t["dubbi"] else "") + (f"\nDi la' ce ne sono altri {t['altri']} che nel foglio non ci sono: non si aggiungono." if t["altri"] else "")
            + "\nPer scriverli tutti insieme c'e' una chiamata sola: pc_foglio con " + json.dumps({"file": doc, "che": "scrivi", "valore": cambi_a_regole.PRONTI}, ensure_ascii=False) + "\nNon scriverli uno alla volta.")


def fermo(stato: dict, a: dict) -> str:
    """Un valore in una riga che doveva restare com'era. Una volta sola per la stessa chiamata."""
    t = stato.get("dal_listino")
    if not t or not isinstance(a, dict) or a.get("che") not in ("scrivi", "cambia"):
        return ""
    casella, quale = str(a.get("casella") or "").replace("$", "").strip().upper(), a.get("quale")
    colonna = liscio(str(a.get("colonna") or "")).strip()
    for codice, di, era, _quasi, r in t["restano"]:
        if casella == f"{t['dove']}{r}" or not casella and quale and (chiave(quale) == chiave(codice) or liscio(str(quale)).strip() == liscio(di).strip()) and (colonna in (liscio(t["colonna"]).strip(), t["dove"].lower())):
            if (questa := f"{r} {a.get('valore')}") in t.setdefault("fermate", []):
                return ""
            t["fermate"].append(questa)
            return f"NON CAMBIATO ANCORA: {di} ({codice}) nell'altro documento non c'e', e deve restare {era}. Hai preso il valore di un'altra riga. Se l'utente te l'ha detto lui, ripeti la stessa chiamata."
    return ""


def manca(stato: dict, risposta) -> str:
    """Quelli rimasti col valore di prima perche' di la' non ci sono: vanno detti. Una volta sola."""
    t = stato.get("dal_listino")
    if not t or t.get("detto") or not isinstance(risposta, str) or not (stato.get("cambi_a_regole") or {}).get("scritti") or not t["restano"] or len(t["restano"]) > 25:
        return ""
    detta = liscio(risposta[:30_000])
    parole = lambda di: [p for p in re.findall(r"[a-z]{4,}", liscio(di))][:1]  # noqa: E731
    no = [(codice, di, era) for codice, di, era, _q, _r in t["restano"] if str(codice).lower() not in detta and not any(p[:max(4, len(p) - 1)] in detta for p in parole(di))]
    if not no:
        return ""
    t["detto"] = True
    return "questi nell'altro documento non ci sono, sono rimasti col valore di prima, e l'utente non lo sa: " + "; ".join(f"{di} ({codice}), {era}" for codice, di, era in no) + ". Ridai la risposta per intero, e dillo"


_DI_ALTRI = re.compile(r"listin|fornitor|catalog|nuov|aggiornat|inventari|arrivat|supplier|price ?list|new\b")


def coppie(testi: dict[str, str], letti: dict[str, str]) -> list[tuple[str, str]]:
    """(il suo foglio, l'altro documento), fra quelli letti: almeno uno e' di adesso. Due Excel, e non si sa quale e' il suo: niente."""
    tutti, fuori = {**letti, **testi}, []
    nome = lambda d: liscio(re.split(r"[\\/]", str(d))[-1])  # noqa: E731
    for mio in tutti:
        if not str(mio).lower().endswith((".xlsx", ".xlsm")) or _DI_ALTRI.search(nome(mio)):
            continue
        for altro in tutti:
            if altro != mio and (mio in testi or altro in testi) and (not str(altro).lower().endswith((".xlsx", ".xlsm")) or _DI_ALTRI.search(nome(altro))):
                fuori.append((mio, altro))
    return fuori[:6]
