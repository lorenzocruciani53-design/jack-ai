"""Le righe che Jack ha appena aggiunto a un foglio, coi numeri veri (26/12/2026).

Otto moduli d'iscrizione: il foglio dei soci era giusto, tessere 48 e 49, e all'utente ha scritto «De Luca Pietro (Tessera 51)». I numeri in fila li aveva messi l'app, e lui ha ripetuto quelli della sua chiamata.
E di uno appena aggiunto: «c'era gia', lasciato com'era», perche' riprovando l'ha ritrovato nel foglio.
- voleva() e segna(): quello che l'AI ha chiesto di scrivere, e quello che c'e' davvero nel foglio;
- nota(): sotto alla risposta del PC, chi ha quale numero e chi ha aggiunto Jack poco fa;
- corretta(): nella risposta per l'utente il numero sbagliato accanto a quel nome diventa quello del foglio.

Tocca solo i numeri che ha cambiato l'app, e solo accanto al nome di quella persona. Niente AI. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

QUANTE = 300
_AGGIUNTE = re.compile(r"Aggiunt[ae] \d{1,5} rig(?:a|he) in ")
_RIGA = re.compile(r"(?m)^- riga (\d{1,7}): (\S[^\n]{1,400})$")
_SERIE = re.compile(r"(?m)^([^\n:]{1,60}): [^\n]{1,600}?, in fila dopo ")
_NOME = re.compile(r"(?:cognome|nome|nominativo|soci[oa]|client[ei]|fornitore|intestatari[oa]|persona|alunn[oa]|atleta|paziente|ospite|name|surname|customer|member|kunde|nachname|vorname|nom|pr[ée]nom|nombre|apellidos?|ditta|azienda|descrizione|prodotto|articolo|oggetto|titolo)\b", re.IGNORECASE)
_LETTERE = re.compile(r"[^\W\d_]{2,}")


def _pulito(valore) -> str:
    v = " ".join(str(valore if valore is not None else "").split())
    return v[:-2] if re.fullmatch(r"\d{1,12}\.0", v) else v


def _celle(parole: str) -> dict[str, str]:
    """«Tessera: 48 | Cognome e nome: De Luca Pietro» → le sue caselle."""
    return {k.strip(): v.strip() for x in parole.split(" | ") if ": " in x for k, v in (x.split(": ", 1),)}


def _chi(celle: dict[str, str], colonna: str) -> str:
    """Come si chiama quella riga: il nome (anche in due colonne), se no la prima casella di sole parole."""
    di_parole = {k: v for k, v in celle.items() if k != colonna and _LETTERE.search(v) and not re.search(r"\d|@", v) and len(v) <= 80}
    nomi = [v for k, v in di_parole.items() if _NOME.match(k)][:2]
    return " ".join(nomi) if nomi else next(iter(di_parole.values()), "")


def _parole(nome: str) -> list[str]:
    return [p for p in re.findall(r"[^\W_]+", liscio(nome)) if len(p) >= 2]


def _uguali(a: str, b: str) -> bool:
    return bool(a and b) and sorted(_parole(a)) == sorted(_parole(b))


def voleva(stato: dict, a: dict) -> None:
    """Prima di una chiamata al foglio, che riesca o no: i numeri che l'AI vorrebbe dare a ognuno."""
    if not isinstance(a, dict) or a.get("che") not in ("aggiungi", "compila"):
        return
    proposte = stato.setdefault("righe_proposte", [])
    for r in (a.get("righe") if isinstance(a.get("righe"), list) else [])[:QUANTE]:
        if isinstance(r, dict) and len(proposte) < QUANTE * 3:
            proposte.append({str(k)[:80]: _pulito(v)[:120] for k, v in list(r.items())[:40] if not isinstance(v, (dict, list))})


def segna(stato: dict, a: dict, testo) -> None:
    """Quello che il PC ha riletto nel foglio dopo aver aggiunto le righe."""
    if a.get("azione") == "annulla":   # tolte: non sono piu' sue
        stato.pop("aggiunti_da_me", None)
        return
    if a.get("che") not in ("aggiungi", "compila") or not isinstance(testo, str) or not (dove := _AGGIUNTE.search(testo[:400])):
        return
    miei, serie = stato.setdefault("aggiunti_da_me", []), _SERIE.search(testo, dove.start())
    colonna = serie[1].strip() if serie else ""
    for n, parole in _RIGA.findall(testo, dove.start())[:QUANTE]:
        celle = _celle(parole)
        if chi := _chi(celle, colonna):
            miei.append({"chi": chi, "riga": int(n), "colonna": colonna, "vero": celle.get(colonna, "") if colonna else "", "altri": {v for k, v in celle.items() if k != colonna}})


def _sbagliati(stato: dict, x: dict) -> list[str]:
    """I numeri che l'AI voleva dare a quella persona, e che nel foglio non ha."""
    if not x["vero"]:
        return []
    fuori = []
    for r in stato.get("righe_proposte") or []:
        detto = next((v for k, v in r.items() if liscio(k).strip() == liscio(x["colonna"]).strip()), "")
        if detto and re.search(r"\d", detto) and detto != x["vero"] and detto not in x["altri"] and detto not in fuori and _uguali(_chi(r, next((k for k in r if liscio(k).strip() == liscio(x["colonna"]).strip()), "")), x["chi"]):
            fuori.append(detto)
    return fuori


def nota(stato: dict, testo) -> str:
    """Sotto a quello che ha risposto il PC: i numeri da dire, e chi non «c'era gia'», perche' l'ha aggiunto Jack."""
    miei = stato.get("aggiunti_da_me") or []
    if not miei or not isinstance(testo, str):
        return ""
    if _AGGIUNTE.search(testo[:400]):
        cambiati = [(x, no) for x in miei[-40:] if (no := _sbagliati(stato, x)) and re.search(rf"(?m)^- riga {x['riga']}: ", testo)]
        return "\nNella risposta usa i numeri del foglio: " + "; ".join(f"{x['chi']} ha {x['vero']}, non {no[-1]}" for x, no in cambiati[:20]) + "." if cambiati else ""
    if not re.search(r"c'e(?:rano)?'? gia'", testo):
        return ""
    t = liscio(testo)
    suoi = list(dict.fromkeys(x["chi"] for x in miei if re.search(rf"(?<!\w){re.escape(liscio(x['chi']))}(?!\w)[»\"]? \(riga ", t)))
    return "\n(" + ", ".join(suoi[:20]) + (": l'hai aggiunto tu" if len(suoi) == 1 else ": li hai aggiunti tu") + " poco fa, in questo lavoro. All'utente contal" + ("o" if len(suoi) == 1 else "i") + " fra i nuovi, non fra quelli che c'erano.)" if suoi else ""


def _dove(nome: str, riga: str) -> int:
    """Dove comincia quel nome in quella riga, in un ordine o nell'altro. -1 = non c'e'."""
    pp = _parole(nome)
    if not pp or not all(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", riga) for p in pp):
        return -1
    posti = [m.start() for p in pp for m in [re.search(rf"(?<!\w){re.escape(p)}(?!\w)", riga)]]
    return min(posti) if max(posti) - min(posti) <= len(nome) + 24 else -1


def _cambia(pezzo: str, no: list[str], vero: str, da_capo: bool) -> str:
    if re.search(rf"(?<![\w.,]){re.escape(vero)}(?![\w]|[.,]\d)", pezzo):   # quello giusto c'e' gia'
        return pezzo
    inizio = re.match(r"\W*\d{1,3}[.)](?=\s)", pezzo) if da_capo else None   # «51. De Luca»: il numero di un elenco non e' la tessera
    da = inizio.end() if inizio else 0
    return pezzo[:da] + re.sub("|".join(rf"(?<![\w.,/:-]){re.escape(x)}(?![\w/:]|[.,-]\d)" for x in sorted(no, key=len, reverse=True)), lambda _m: vero, pezzo[da:])


def corretta(stato: dict, risposta):
    """La risposta coi numeri che ci sono nel foglio."""
    miei = stato.get("aggiunti_da_me") or []
    if not miei or not isinstance(risposta, str) or len(risposta) > 60_000:
        return risposta
    ultimi = {liscio(x["chi"]): x for x in miei}   # aggiunto due volte: conta l'ultima
    da_vedere = [(x, no) for x in ultimi.values() if (no := _sbagliati(stato, x))]
    if not da_vedere:
        return risposta
    veri = {x["vero"] for x in ultimi.values()}
    di_chi: dict[str, set[str]] = {}
    for x, no in da_vedere:
        for n in no:
            di_chi.setdefault(n, set()).add(x["vero"])
    colonna, righe = liscio(da_vedere[0][0]["colonna"]), risposta.split("\n")
    parola = max(re.findall(r"[^\W\d_]{4,}", colonna), key=len, default="")[:6]
    for k, riga in enumerate(righe):
        t = liscio(riga)
        if len(riga) > 3000 or len(t) != len(riga) or not re.search(r"\d", riga):   # con qualche lettera strana i posti non tornano: non si tocca
            continue
        ci_sono = sorted(((d, x) for x in ultimi.values() if (d := _dove(x["chi"], t)) >= 0), key=lambda q: q[0])
        if len(ci_sono) == 1:
            x = ci_sono[0][1]
            if no := _sbagliati(stato, x):
                righe[k] = _cambia(riga, no, x["vero"], True)
        elif ci_sono:   # piu' nomi nella stessa riga: ognuno col pezzo che gli viene dopo
            fine, fuori = len(riga), ""
            for d, x in reversed(ci_sono):
                fuori = (_cambia(riga[d:fine], no, x["vero"], False) if (no := _sbagliati(stato, x)) else riga[d:fine]) + fuori
                fine = d
            righe[k] = riga[:fine] + fuori
        elif parola and parola in t:   # «Tessere assegnate: 46, 47, 51 e 52»: senza nomi, solo se quel numero non puo' essere di un altro
            chiari = {n: next(iter(v)) for n, v in di_chi.items() if len(v) == 1 and n not in veri}
            if chiari and not any(re.search(rf"\b{r}\b", t) for r in ("non", "invece", "prima", "erano")):
                righe[k] = re.sub("|".join(rf"(?<![\w.,/:-]){re.escape(x)}(?![\w/:]|[.,-]\d)" for x in sorted(chiari, key=len, reverse=True)), lambda m: chiari[m[0]], riga)
    return "\n".join(righe)
