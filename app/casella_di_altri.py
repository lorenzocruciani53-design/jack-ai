"""Cerca «Sara», e scrive «Dario» nella colonna «Lunedì»: ma in quelle righe Sara sta sotto a mercoledì, e il lunedì c'era «Posturale - Irma» (1/1/2027).

Provando Jack con un'AI vera, su un orario di palestra: cinque lezioni di altri sono diventate «Dario». In una griglia la parola cercata sta in piu' colonne: la riga e' quella, la casella no.
- fermo():  il foglio e' gia' letto, la parola cercata sta in un'altra colonna, e nella casella da scrivere c'e' altro: si ferma una volta e fa vedere le righe.
- posti_presi():  «trovami cinque posti vicini», e «Bonfanti» e' finito sopra a «Pasini», che i suoi li aveva gia' (2/1/2027).
Quando la parola sta sempre nella stessa colonna (il nome di chi ha pagato) la riga si cerca proprio cosi', e non dice niente. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from . import conti_a_programma
from .quale_riga import liscio


def _n(t) -> str:
    return " ".join(liscio(str(t if t is not None else "")).split())


def _la_tabella(stato: dict, a: dict) -> list[dict]:
    file = a.get("file")
    file = re.split(r"[\\/]", str(file[0] if isinstance(file, list) and file else file or ""))[-1].lower()
    testo = next((t for d, t in reversed((stato.get("documenti_letti") or {}).items()) if file and re.split(r"[\\/]", d)[-1].lower() in (file, file + ".xlsx")), None)
    tt = conti_a_programma.tabelle(testo) if testo else {}
    suo = _n(a.get("foglio"))
    if suo and list(tt) != ["dati"]:   # un foglio solo, letto senza il suo nome
        return next((rr for n, rr in tt.items() if _n(n) == suo), [])
    return next(iter(tt.values())) if len(tt) == 1 else next((rr for rr in tt.values() if rr and any(_n(k) == _n(a.get("colonna")) for k in rr[0])), [])


def fermo(stato: dict, a: dict) -> str:
    quale, colonna = a.get("quale"), _n(a.get("colonna"))
    if a.get("che") != "scrivi" or not isinstance(quale, str) or not (cerca := _n(quale)) or len(cerca) < 2 or not colonna or a.get("casella"):
        return ""
    righe = _la_tabella(stato, a)
    sua = next((k for k in righe[0] if _n(k) == colonna), None) if righe else None
    if sua is None:
        return ""
    if sum(_n(next(iter(r.values()), "")) == cerca for r in righe) == 1:   # «Ada Bini», e nelle note di un altro c'e' «viene con Ada Bini»: la riga e' la sua
        return ""
    c_e = re.compile(rf"(?<!\w){re.escape(cerca)}(?!\w)")
    dove = [(n, [k for k, v in r.items() if c_e.search(_n(v))]) for n, r in enumerate(righe)]
    trovate = [(n, kk) for n, kk in dove if kk]
    if len({k for _n2, kk in trovate for k in kk}) < 2:   # sta in una colonna sola: e' il nome della riga
        return ""
    male = [(n, kk) for n, kk in trovate if sua not in kk and _n(righe[n].get(sua)) and _n(righe[n].get(sua)) not in (_n(a.get("valore")), "-", "(vuota)", "0")]
    chiave = f"{cerca}|{colonna}"
    if not male or chiave in stato.setdefault("caselle_di_altri", set()):
        return ""
    stato["caselle_di_altri"].add(chiave)
    return ("NON CAMBIATO ANCORA: " + "; ".join(f"nella riga «{' | '.join(str(v) for v in list(righe[n].values())[:2] if v)}» la parola «{quale}» sta sotto «{'», «'.join(kk[:4])}», e sotto «{sua}» c'e' «{righe[n][sua]}», che non c'entra" for n, kk in male[:4])
            + f". Scrivendo li' si perderebbe. Di' la casella giusta con «casella» (per esempio C4), col testo nuovo intero, una per volta. Se e' proprio «{sua}» che va cambiata, rifai la stessa chiamata.")


_VUOLE_CAMBIARE = re.compile(r"\b(?:al posto d\w+|invece d\w+|sostitu\w+|cambi(?!o turno)\w*|scambi\w+|sovrascriv\w+|rimpiazz\w+|corregg\w+|sbagliat\w+|aggiorn\w+|spost\w+|toglie\w*|togli\w*|cancell\w+|elimin\w+|disd\w+|rinunci\w+|non (?:viene|vengono|c'e'|ci sono|puo|possono) piu|replace\w*|overwrite|swap|instead of|change)\b")
_VUOTO = frozenset(("", "-", "--", "(vuota)", "vuoto", "libero", "libera", "x", "?", "0", "none"))


def _chi_c_e(testo: str, foglio) -> dict[str, dict[str, str]]:
    """{riga: {colonna: chi c'e'}} di una piantina o di una griglia letta. Le caselle vuote ci sono, vuote."""
    fuori, testa, suo = {}, [], _n(foglio)
    nome = ""
    for riga in str(testo or "").partition("\n\nCONTI GIA' FATTI")[0][:400_000].split("\n")[:5000]:
        if riga.startswith("[Foglio: "):
            nome, testa = _n(riga[9:].rstrip("] ")), []
            continue
        if suo and nome and nome != suo or " | " not in riga:
            continue
        celle = [c.strip() for c in riga.split(" | ")]
        if not testa:
            testa = celle if len(celle) > 3 else []
            continue
        if any(re.match(r"(?:\d{1,3}: |vuoti: )", c) for c in celle[1:]):   # una piantina: «C | 7: Pasini | vuoti: dal 9 al 12 (4 di fila)»
            dentro = {c: "" for c in testa[1:] if c.isdigit()}
            dentro |= {m[1]: m[2] for c in celle[1:] if (m := re.match(r"(\d{1,3}): (.+)", c))}
        elif len(celle) == len(testa):
            dentro = dict(zip(testa[1:], celle[1:]))
        else:
            continue
        if fuori.setdefault(_n(celle[0]), dentro) is not dentro:
            fuori[_n(celle[0])] = {}   # due righe con lo stesso nome: non si sa quale
    return fuori


def _di_fila(riga: dict[str, str], quanti: int, colonne: list[str]) -> str:
    """I tratti vuoti lunghi abbastanza, nell'ordine del foglio. Il corridoio spezza."""
    tratto, buoni = [], []
    for c in [*colonne, None]:
        if c is not None and c in riga and _n(riga[c]) in _VUOTO and (not tratto or not c.isdigit() or int(c) == int(tratto[-1]) + 1):
            tratto.append(c)
            continue
        if len(tratto) >= quanti:
            buoni.append(f"dal {tratto[0]} al {tratto[-1]}")
        tratto = [c] if c is not None and c in riga and _n(riga[c]) in _VUOTO else []
    return ", ".join(buoni)


def _dove_ci_stanno(c_e: dict, testa: list[str], quanti: int) -> list[str]:
    return [f"{str(n).upper() if len(n) < 3 else n} ({li})" for n, r in c_e.items() if r and not re.search(r"\b(?:liber|total|occupat|vendut)", n) and (li := _di_fila(r, quanti, testa[1:]))]


_VICINI = re.compile(r"\b(?:attaccat[ie]|vicin[ie]|accanto|affiancat[ie]|insieme|(?:tutti |uno )?di fila|stessa fila|uniti|next to each other|together|adjacent)\b")
_QUANTI = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12}
_SONO_IN = re.compile(r"\b(?:sono|siamo|erano|vengono|veniamo|vanno) in (\w{1,8})\b|\b(\w{1,8}) (?:posti|persone|biglietti|poltrone|sedie)\b")


def _separati(stato: dict, c_e: dict, testa: list[str], sparsi: dict, piano: str) -> str:
    """«Sono in cinque e vogliono stare attaccati»: quattro in fila C e uno in D, e cinque posti di fila c'erano (2/1/2027)."""
    if sum(c.isdigit() for c in testa) < 4 or not _VICINI.search(piano):
        return ""
    for v, righe in sparsi.items():
        quanti = max([sum(len(kk) for _n2, kk in righe), *(int(x) if x.isdigit() else _QUANTI.get(x, 0) for m in _SONO_IN.finditer(piano) if (x := m[1] or m[2]) and (x in _QUANTI or x.isdigit() and int(x) < 30))])
        kk = [k for _n2, suoi in righe for k in suoi]
        uniti = len(righe) == 1 and all(k.isdigit() for k in kk) and (pp := sorted(testa.index(k) for k in kk if k in testa)) and len(pp) == quanti and pp[-1] - pp[0] == quanti - 1
        if quanti < 2 or uniti or not all(k.isdigit() for k in kk):
            continue
        posti = _dove_ci_stanno(c_e, testa, quanti)
        if posti:
            stato["posti_presi_detti"] = True
            return (f"NON SCRITTO ANCORA: l'utente li vuole vicini, e cosi' «{v}» ha " + ", ".join(f"{len(suoi)} {'posto' if len(suoi) == 1 else 'posti'} nella riga «{n}»" for n, suoi in righe[:8]) + f". {quanti} posti vuoti uno accanto all'altro ci sono: {'; '.join(posti[:12])}. "
                    "Se nella fila c'e' gia' un altro in un altro posto va bene lo stesso. Scegli fra questi, guardando che cosa ha chiesto (la fila piu' avanti, quelle che non si possono usare). Se li vuole proprio divisi, rifai la stessa chiamata.")
    return ""


def posti_presi(stato: dict, a: dict, chiesto) -> str:
    """Lo stesso nome in piu' caselle di una riga, qualcuna vuota e qualcuna no: cercava dei posti liberi, e sta per cancellare chi c'era. Una volta sola; la stessa chiamata ripetuta passa."""
    if a.get("che") != "compila" or not isinstance(a.get("righe"), list) or stato.get("posti_presi_detti") or _VUOLE_CAMBIARE.search(piano := _n(str(chiesto or "")[:6000])):
        return ""
    file = a.get("file")
    file = re.split(r"[\\/]", str(file[0] if isinstance(file, list) and file else file or ""))[-1].lower()
    testo = next((t for d, t in reversed((stato.get("documenti_letti") or {}).items()) if file and re.split(r"[\\/]", d)[-1].lower() in (file, file + ".xlsx")), None)
    if not testo:
        return ""
    c_e, male, quanti, sparsi = _chi_c_e(testo, a.get("foglio")), [], 0, {}
    testa = next(([c.strip() for c in r.split(" | ")] for r in testo.split("\n") if r.count(" | ") > 2), [])
    for r in a["righe"][:60]:
        if not isinstance(r, dict) or len(r) < 2:
            continue
        chiave, *resto = r.items()
        sua = {_n(k): (k, v) for k, v in c_e.get(_n(chiave[1]), {}).items()}
        gruppi = {}
        for k, v in resto:
            if _n(k) in sua and re.search(r"[^\W\d_]{2}", str(v or "")):
                gruppi.setdefault(_n(v), []).append(sua[_n(k)])
        for v, caselle in gruppi.items():
            sparsi.setdefault(v, []).append((chiave[1], [k for k, _chi in caselle]))
            presi = [(k, chi) for k, chi in caselle if _n(chi) not in _VUOTO and _n(chi) != v]
            vuoti = [k for k, chi in caselle if _n(chi) in _VUOTO]
            if presi and vuoti and not all(not k.isdigit() and re.search(rf"(?<!\w){re.escape(_n(k))}(?!\w)", piano) for k, _c in presi):   # «martedi' e mercoledi'» li ha detti lui
                male.append((chiave[1], presi))
                quanti = max(quanti, len(caselle))
    if not male:
        return _separati(stato, c_e, testa, sparsi, piano)
    stato["posti_presi_detti"] = True
    posti = _dove_ci_stanno(c_e, testa, quanti) if testa and sum(c.isdigit() for c in testa) > 3 else []
    return ("NON SCRITTO ANCORA: " + "; ".join(f"nella riga «{n}» ci sono gia' altri: " + ", ".join(f"{k} (c'e' «{chi}»)" for k, chi in presi[:12]) for n, presi in male[:6]) + ". Scrivendo li' si cancellano, e l'utente non l'ha chiesto. "
            + (f"Dove ci sono {quanti} posti vuoti uno accanto all'altro: {'; '.join(posti[:12])}. Scegli fra questi, guardando che cosa ha chiesto. " if posti else "Usa solo caselle vuote. ")
            + "Se vuole proprio prendere il posto di chi c'e', rifai la stessa chiamata.")
