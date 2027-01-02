"""Una chiamata a pc_foglio senza valori (26/12/2026).

«Riempimi la colonna «Dovevano esserci»», e l'AI mandava «compila» coi nomi delle righe e basta. L'errore portava l'esempio di un altro foglio («Amato Leo», il telefono); lei la rifaceva con le caselle vuote, e il
PC rispondeva «non c'era niente da cambiare», che per l'app era un lavoro fatto. E i puntini della chiamata pronta, ricopiati, finivano scritti nelle caselle. Cinque cose, tutte sul server: valgono anche per i programmi
gia' installati.
tutte_le_righe:  nella chiamata pronta ci sono gia' tutte le righe di quel foglio che aspettano un valore, coi loro nomi: resta da metterci il numero (prima_occhiata: gia' alla prima domanda);
guarda:          prima di scrivere. I puntini non sono valori; e se di valori non ce n'e' nemmeno uno si torna indietro, con le righe vere che li aspettano (o con la chiamata che svuota, se vuole svuotare);
a_vuoto:         «non c'era niente da cambiare» perche' il valore era vuoto: il lavoro non e' fatto;
chi_c_e:         «non trovo «CS-103»»: accanto, i nomi che nel foglio ci sono davvero;
_non_sono_date:  «73.00» e «18.50» in una colonna ancora vuota: il PC diceva «e' una data che non esiste», e non scriveva nessuna riga.
E «tutte»: true senza dire quali righe («aumenta tutti i prezzi», «svuota la colonna Note»), che il PC rifiuta con «manca quale riga»: le righe le mette guarda, quando la richiesta parla davvero di tutte."""
from __future__ import annotations

import base64
import contextlib
import json
import re

from . import argini, foglio, lascia_scritte, pronti_fogli

MASSIMO, LUNGA = 40, 3_000   # righe elencate una per una, e caratteri della chiamata: oltre, basta dire come si fa
_I = re.IGNORECASE
_PUNTINI = re.compile(r"\s{0,3}(?:…|\.{3}|<[^<>\n]{1,200}>)\s{0,3}")   # quelli delle chiamate pronte: «…», «<le parole della riga>»
_COL_PUNTO, _NON_ESISTE = re.compile(r"\s{0,3}\d{1,2}\.\d{1,2}\s{0,3}"), "e' una data che non esiste"
_LI_VUOLE = re.compile(r"\bpuntini\b|\bdots\b|\bellipsis\b|[«\"“']\s?(?:…|\.{3})\s?[»\"”']", _I)   # «dove non lo sai metti "..."»
_SVUOTA = re.compile(r"(?<!non )(?<!senza )(?<!don't )(?<!not )\b(?:s?vuota(?:mi|re|l[aeio]|gl\w{1,5})?\b|azzer\w*|(?:lasci|mett|rend)\w*\s(?:\S{1,20}\s){0,4}?(?:vuot[aeio]|in bianco)\b|togli\w*|tolg\w*|cancell(?!o\b|i\b)\w*|elimin\w*|rimuov\w*|leva(?:mi|re|l[aeio])?\b|"
                     r"(?:empty|clear|blank|erase|delete|remove|wipe|leere?n?)\b|l[öo]sch\w*|entfern\w*|vide[rz]?\b|efface\w*|supprim\w*|vac[ií]a\w*|borra\w*|quita\w*|esvazi\w*|apag\w*|limp\w*)", _I)
_TUTTA = re.compile(r"\b(?:tutta la|l['’]intera|intera|the (?:whole|entire)|die ganze|toute la|toda (?:la|a)) (?:colonn[ae]|column|spalte|columna|coluna)\b|\b(?:s?vuota|azzera|cancella|empty|clear|leere|vide|vac[ií]a|esvazia)\w{0,4} (?:tutta )?(?:la|the|die|a) (?:\S{1,20} )?(?:colonn[ae]|column|spalte|columna|coluna)\b", _I)


# ------------------------------------------------------------------ che cosa c'e' nella chiamata

def _senza_puntini(a: dict, chiesto) -> tuple[dict, int]:
    """(la chiamata, quanti puntini ha tolto): una casella coi puntini e' una casella ancora da riempire."""
    if _LI_VUOLE.search(str(chiesto or "")[:6000]):
        return a, 0
    tolti = 0

    def pulito(v):
        nonlocal tolti
        if isinstance(v, str) and len(v) < 220 and _PUNTINI.fullmatch(v):
            tolti += 1
            return ""
        return v
    righe = a.get("righe")
    if isinstance(righe, list):
        nuove = [{n: pulito(v) for n, v in r.items()} if isinstance(r, dict) else [pulito(v) for v in r] if isinstance(r, list) else r for r in righe]
        a = {**a, "righe": [r for r in nuove if not isinstance(r, str) or not _PUNTINI.fullmatch(r)]} if tolti or any(isinstance(r, str) for r in righe) else a
    if isinstance(a.get("valore"), str) and len(a["valore"]) < 220 and _PUNTINI.fullmatch(a["valore"]):
        a, tolti = {**a, "valore": ""}, tolti + 1
    return a, tolti


def _chiave(voce: dict) -> str:
    """La colonna che dice di quale riga si parla: «quale», o la prima."""
    return next((n for n in voce if str(n).strip().lower() == "quale"), next(iter(voce)))


def _vuoto(v) -> bool:
    return v is None or isinstance(v, str) and not v.strip()


def _senza_valori(righe) -> bool:
    """Nemmeno una voce col nome della riga e un valore: il PC non ci puo' scrivere niente."""
    voci = [r for r in righe if isinstance(r, dict) and r] if isinstance(righe, list) else [righe] if isinstance(righe, dict) and righe else []
    return not any(not _vuoto(v) for r in voci for n, v in r.items() if n != _chiave(r)) or not any(not _vuoto(r[_chiave(r)]) for r in voci)


# ------------------------------------------------------------------ che cosa c'e' nel foglio

def _apri(dati: bytes, a: dict):
    """(il foglio, la tabella) che sceglierebbe il PC per quella chiamata, coi conti fatti."""
    libro = foglio._Libro(dati)
    foglio._Conti(libro).riempi()
    voci = [r for r in a["righe"] if isinstance(r, dict) and r] if isinstance(a.get("righe"), list) else []
    return libro, *foglio._scegli(libro, {"che": "compila", "foglio": a.get("foglio") or "", "righe": voci})


def _nomi(f, t, c: int, righe: list[int]) -> list[str]:
    """Come si chiamano quelle righe in quella colonna. [] = non le distingue: due volte lo stesso nome, una vuota, solo numeri o date."""
    valori, fuori = foglio._Valori(t, c), []
    for r in righe:
        n = " ".join(f.si_legge(r, c).split())
        if not re.search(r"[^\W\d_]", n) or len(n) > 90 or foglio._specie(f, f.celle.get(r, {}).get(c, foglio._VUOTA)) not in ("testo", "numero") or valori.righe(n) != [r]:
            return []
        fuori.append(n)
    return fuori


def _in_attesa(dati: bytes, a: dict, colonne: list[str], chi: str, solo_vuote: bool = False) -> dict:
    """Le righe con quelle colonne ancora da scrivere: {"foglio": il suo nome, "piu_fogli", "chi": la colonna dei nomi, "colonne", "righe": [(come si chiama, le sue colonne vuote)], "quante", "piena": non ne manca nessuna,
    "mai": in quelle colonne non c'e' ancora niente, "tocca": fra le caselle della chiamata ce n'e' gia' di scritte}. {} = non si capisce, o quelle colonne non ci sono."""
    libro, f, t = _apri(dati, a)
    if not t or not t.testa or not t.dati:
        return {}
    conta = lambda r, c: f.piena(f.celle.get(r, {}).get(c, foglio._VUOTA))  # noqa: E731
    righe = [r for r in t.dati if r <= t.ultima and any(conta(r, c) for c in range(t.c1, t.c2 + 1))]
    volute = list(dict.fromkeys(foglio._quale_colonna(t, n) for n in colonne)) or [c for c, n in t.nomi.items() if n and not any(conta(r, c) for r in righe)][:3]
    if not righe or not volute:
        return {}
    if solo_vuote and any(not any(conta(r, c) for r in righe) for c in volute):   # «riempi «Da pagare» coi prezzi e i colli»: prezzi e colli ci sono gia', e servono per il conto
        volute = [c for c in volute if not all(conta(r, c) for r in righe)]
    vuote = [r for r in righe if any(not conta(r, c) for c in volute)]
    prima = [foglio._quale_colonna(t, chi)] if chi and chi.lower() != "quale" else []
    altre = sorted((c for c, n in t.nomi.items() if n and c not in volute), key=lambda c: not pronti_fogli._CHI_E.search(t.nomi[c]))
    nomi, sua = [], 0
    for c in dict.fromkeys([*prima, *altre]):
        if c not in volute and (nomi := _nomi(f, t, c, vuote[:MASSIMO + 1])):
            sua = c
            break
    sue, viste, fuori = set(), {}, []
    for r in (a["righe"] if isinstance(a.get("righe"), list) else [])[:200]:
        if isinstance(r, dict) and r and str(k := _chiave(r)).strip().lower() != "quale" and not _vuoto(r[k]):
            with contextlib.suppress(foglio.Errore):
                if k not in viste:
                    viste[k] = foglio._Valori(t, foglio._quale_colonna(t, k))
                queste = viste[k].righe(str(r[k]))
                sue.update(queste)
                fuori += [] if queste else [str(r[k])[:60]]
    come = {c: t.nomi[c] or foglio.lettera(c) for c in volute[:6]}
    return {"foglio": f.nome, "piu_fogli": sum(not g.nascosto for g in libro.fogli) > 1, "chi": t.nomi.get(sua, ""), "colonne": list(come.values()), "righe": [(n, [x for c, x in come.items() if not conta(r, c)]) for n, r in zip(nomi, vuote)],
            "quante": len(vuote), "piena": not vuote, "fuori": fuori, "mai": not any(conta(r, c) for r in righe for c in volute), "tocca": any(conta(r, c) for r in (sue or righe) for c in volute)}


def _scritta(a: dict, q: dict, righe: list[tuple[str, list[str]]]) -> str:
    """La chiamata pronta, con quelle righe."""
    return pronti_fogli._json({"file": a.get("file"), **({"cartella": a["cartella"]} if a.get("cartella") else {}), **({"foglio": q["foglio"]} if q["piu_fogli"] or a.get("foglio") else {}), "che": "compila",
                               "righe": [{q["chi"]: n, **{c: "…" for c in vuote}} for n, vuote in righe if vuote], **({"solo_vuote": True} if a.get("solo_vuote") else {})})


def tutte_le_righe(cc: list[str], dati: bytes, chiesto) -> list[str]:
    """Le chiamate di pronti_fogli.chiamate, e in quella di «compila» tutte le righe che aspettano: quando in quelle colonne non c'e' ancora niente (o vanno riempite solo le vuote), e sono poche."""
    fuori = []
    for c in cc:
        with contextlib.suppress(Exception):   # e' un aiuto in piu': se qualcosa non si capisce, la chiamata resta quella
            a, _fine = json.JSONDecoder().raw_decode(c, c.index("{"))
            voce = a["righe"][0] if a.get("che") == "compila" and len(a.get("righe") or ()) == 1 else None
            if isinstance(voce, dict) and all(v == "…" for v in voce.values()):
                q = _in_attesa(dati, {**a, "righe": []}, list(voce)[1:], next(iter(voce)), True)
                if q and q["righe"] and q["quante"] <= MASSIMO and (q["mai"] or lascia_scritte.solo_vuote(chiesto)) and len(nuova := _scritta(a, q, q["righe"])) <= LUNGA:
                    c = nuova + " (al posto di ogni «…» il suo valore; una riga di cui non lo sai, toglila)"
        fuori.append(c)
    return fuori


async def prima_occhiata(chiesto, dove: str, com_e: str, chiedi) -> str:
    """Prima che l'AI cominci: la stessa chiamata, con tutte le righe di quel foglio, da mettere accanto a com'e' fatto. Senza i nomi delle righe la prima chiamata partiva vuota. "" = non c'e' da riempire, o le righe sono tante."""
    cc = pronti_fogli.chiamate(chiesto, dove, com_e) if pronti_fogli.dentro(chiesto) else []
    if not any('"che": "compila"' in c for c in cc) or all(int(n) > MASSIMO for n in re.findall(r"; (\d{1,7}) righe di dati", com_e) or ["1"]):
        return ""
    dati, _nome = await _letto({"file": [dove]}, chiedi)
    nuove = await argini.in_corsia("documenti", tutte_le_righe, cc, dati, chiesto) if dati else cc
    return "" if nuove == cc else pronti_fogli.RIGA_PER_RIGA + "".join(f"\n- {c}" for c in nuove)


# ------------------------------------------------------------------ prima di scrivere

async def _letto(a: dict, chiedi) -> tuple[bytes, str]:
    """(il foglio, com'e' adesso; come si chiama), dal PC. (b"", "") = non si legge."""
    with contextlib.suppress(Exception):
        esito = await chiedi({"azione": "leggi", **{k: a[k] for k in ("file", "cartella") if a.get(k)}})
        if esito.get("ok") and esito.get("dati") and str(esito.get("nome") or "").lower().endswith(pronti_fogli.TIPI):
            return base64.b64decode(str(esito["dati"])), str(esito.get("nome") or "")
    return b"", ""


def _gia_pronte(stato: dict, a: dict) -> list[str]:
    """Le chiamate coi valori veri che l'app aveva gia' preparato per quel foglio."""
    corto = lambda x: re.split(r"[\\/]", str(next(iter(x), "") if isinstance(x, (list, tuple)) else x or ""))[-1].lower()  # noqa: E731
    return [pronti_fogli._json(c[1]) for c in stato.get("da_fare_lei") or [] if c[0] == pronti_fogli.NOME and c[1].get("che") in ("compila", "scrivi") and corto(c[1].get("file")) == corto(a.get("file"))][:6]


def _vuole_svuotare(chiesto, colonne: list[str]) -> bool:
    """«Svuota la colonna Note», «togli il telefono di Rossi»; non «togli i mignon e compila la colonna Prezzi»."""
    pezzi = [p for p in re.split(r"[.;:!?,\n]|\b(?:e|poi|and|then|und|et|y)\b", " ".join(str(chiesto or "")[:4000].split())) if p.strip()]
    return any(_SVUOTA.search(p) for p in pezzi) and not any(pronti_fogli._RIEMPIE.search(p) and not _SVUOTA.search(p) and pronti_fogli._nominate(colonne, p) for p in pezzi)


def _le_pronte(dati: bytes, nome: str, a: dict, chiesto) -> list[tuple[str, dict]]:
    """Le chiamate che pronti_fogli darebbe per quella richiesta e quel foglio: (scritta, i suoi dati)."""
    file = a.get("file")
    file = str(next(iter(file), nome) if isinstance(file, list) else file or nome)
    return [(c, json.JSONDecoder().raw_decode(c, c.index("{"))[0]) for c in pronti_fogli.chiamate(chiesto, file, foglio.racconta(dati, nome, str(a.get("foglio") or "")))]


def _spiega(stato: dict, a: dict, dati: bytes, nome: str, chiesto) -> str:
    """Perche' quella chiamata non scrive niente, e quella giusta coi nomi di quel foglio. "" = non si capisce: l'errore lo dice il PC."""
    voci = [r for r in a["righe"] if isinstance(r, dict) and r] if isinstance(a.get("righe"), list) else []
    dette = list(dict.fromkeys(str(n) for r in voci for n in r if n != _chiave(r)))
    chi = next((str(_chiave(r)) for r in voci), "")
    pronte = _le_pronte(dati, nome, a, chiesto)
    if not dette:   # solo i nomi delle righe: la colonna la dice la richiesta
        for _c, x in pronte:
            if x.get("che") == "compila" and x.get("righe"):
                dette, chi = [n for n in list(x["righe"][0])[1:] if n != chi], chi or next(iter(x["righe"][0]))
    q = _in_attesa(dati, a, dette, chi)
    if pronti_fogli.righe_nuove(chiesto) or pronti_fogli.in_piu(chiesto) and (not q or q["piena"]):   # «una riga per ognuno, sotto quelli che ci sono gia'»
        libro, _f, t = _apri(dati, a)
        nuova = {"file": a.get("file"), **({"foglio": _f.nome} if len(libro.fogli) > 1 else {}), "che": "aggiungi", "righe": [{n: "…" for n in t.nomi.values() if n}]}
        return f"NON SCRITTO: nella chiamata le caselle sono vuote. Qui vanno aggiunte righe nuove, una per ognuno, coi valori veri presi dai documenti: {next((c for c, x in pronte if x.get('che') == 'aggiungi'), '') or pronti_fogli._json(nuova)}"
    if not q:
        return ""
    dove = " e ".join(f"«{c}»" for c in q["colonne"][:4])
    if q["tocca"] and voci and _vuole_svuotare(chiesto, q["colonne"]):
        nomi = [r[_chiave(r)] for r in voci if not _vuoto(r[_chiave(r)])]
        svuota = [pronti_fogli._json({"file": a.get("file"), **({"foglio": q["foglio"]} if q["piu_fogli"] or a.get("foglio") else {}), "che": "scrivi", "quale": nomi[0] if len(nomi) == 1 else nomi, "colonna": c, "valore": ""}) for c in q["colonne"]]
        return "NON CAMBIATO: «compila» salta le caselle senza valore, e non svuota niente. Per svuotarle:\n" + "\n".join(f"- {c}" for c in svuota) if nomi else ""
    if q["piena"] and q["fuori"]:   # «Albero 10» nel foglio non c'e': non e' «gia' scritto in tutte le righe»
        return (f"NON SCRITTO: nel foglio {len(q['fuori'])} di quelle righe non ci sono ancora ({', '.join(f'«{x}»' for x in q['fuori'][:12])}), e nella chiamata mancano i valori di {dove}. Prendi i valori dai documenti dell'utente (se non li hai aperti: "
                "pc_file_leggi sulla cartella dove stanno), poi pc_foglio con «che»: «aggiungi» e una riga per ognuna. Quello che nei documenti non c'e' non inventarlo: dillo all'utente.")
    if q["piena"]:
        return f"NON SCRITTO: nella chiamata non c'e' nessun valore, e nel foglio {dove} e' gia' scritto in tutte le righe. Se qualcosa va cambiato rifai la chiamata col valore nuovo; se no dillo all'utente."
    if gia := _gia_pronte(stato, a):
        return f"NON SCRITTO: nella chiamata mancano i valori di {dove}. Erano gia' pronti, eccoli:\n" + "\n".join(f"- {c}" for c in gia)
    # un'AI vera, alla chiamata con tutte le righe, ha messo i numeri fatti a mente: due su quattro li aveva copiati dalla colonna accanto (26/12/2026)
    vero = "preso dai documenti" + (" (se c'e' un conto da fare prima usa calcola, riga per riga: a mente viene sbagliato)" if "calcola" in str(stato.get("nomi_attivi") or "") else " o calcolato")
    if not q["righe"]:
        return (f"NON SCRITTO: nella chiamata mancano i valori di {dove}, e nel foglio non e' cambiato niente. Li aspettano {q['quante']} righe: rifai la chiamata con «righe», una voce per ognuna, e in ogni voce «quale» (le parole di quella riga, "
                f"o «riga 7») e {dove} col suo valore, {vero}.")
    elenco = q["righe"][:MASSIMO] if q["quante"] <= MASSIMO and len(_scritta(a, q, q["righe"])) <= LUNGA else q["righe"][:3]
    altre = f" (qui ci sono le prime {len(elenco)}: vanno messe tutte e {q['quante']}, coi nomi che stanno in «{q['chi']}»)" if len(elenco) < q["quante"] else ""
    return (f"NON SCRITTO: nella chiamata mancano i valori di {dove}, e nel foglio non e' cambiato niente. {'Lo aspetta una riga' if q['quante'] == 1 else 'Li aspettano ' + str(q['quante']) + ' righe'}. Rifai questa chiamata, e al posto di ogni «…» metti il valore "
            f"vero, {vero}: {_scritta(a, q, elenco)}{altre}. Una riga di cui non si puo' sapere toglila, e dillo all'utente.")


def _tutte(dati: bytes, nome: str, a: dict, chiesto) -> dict:
    """«Aumenta tutti i prezzi del 5%»: la stessa chiamata, con le righe dette una per una. {} = la richiesta non parla di tutte, e cambiarle tutte sarebbe un danno."""
    t = pronti_fogli._testo(chiesto)
    if not (pronti_fogli._TUTTI.search(t) or _TUTTA.search(t)):
        if not any(x.get("tutte") and "quale" not in x and "tranne" not in x for _c, x in _le_pronte(dati, nome, a, chiesto)):
            return {}
    _libro, f, tab = _apri(dati, {**a, "righe": [{str(a["colonna"]): ""}]})
    righe = [r for r in tab.dati if r <= tab.ultima and any(f.piena(k) for c, k in f.celle.get(r, {}).items() if tab.c1 <= c <= tab.c2)] if tab else []
    return {**a, "quale": [f"riga {r}" for r in righe]} if 0 < len(righe) <= 2_000 else {}


def _giorno_che_non_c_e(v) -> bool:
    """«73.00», «0.70»: come data non esiste. «12.10» si', ma quello il PC lo prende per un numero."""
    if isinstance(v, str) and len(v) < 12 and _COL_PUNTO.fullmatch(v):
        try:
            foglio._data_detta(v)
        except foglio.Errore:
            return True
    return False


def _con_la_virgola(a: dict, errore: str) -> dict:
    """La stessa chiamata coi «73.00» scritti «73,00», e solo nelle colonne che il PC ha rifiutato: la versione «10.40», in un'altra, resta com'e'."""
    no = lambda v: isinstance(v, str) and f"«{' '.join(v.split())}» {_NON_ESISTE}" in errore  # noqa: E731
    giusto = lambda v: v.replace(".", ",") if isinstance(v, str) and _COL_PUNTO.fullmatch(v) else v  # noqa: E731
    nuova, righe = dict(a), a.get("righe")
    if isinstance(righe, list):
        voci = [r.items() if isinstance(r, dict) else enumerate(r) if isinstance(r, list) else () for r in righe]
        colonne = {k for voce in voci for k, v in voce if no(v)}
        nuova["righe"] = [{k: giusto(v) if k in colonne else v for k, v in r.items()} if isinstance(r, dict) else [giusto(v) if i in colonne else v for i, v in enumerate(r)] if isinstance(r, list) else r for r in righe]
    if isinstance(a.get("valori"), list) and any(map(no, a["valori"])):
        nuova["valori"] = [giusto(v) for v in a["valori"]]
    if no(a.get("valore")):
        nuova["valore"] = giusto(a["valore"])
    return nuova


async def _non_sono_date(a: dict, chiedi) -> dict:
    """I programmi gia' installati, in una colonna vuota, prendono «73.00» per il 73 di un mese che non c'e'. Si prova: se dicono di no per quello, la chiamata va con la virgola. In una colonna di date dicono di no anche cosi'."""
    detti = [a.get("valore"), *(a["valori"] if isinstance(a.get("valori"), list) else ())]
    for r in a["righe"] if isinstance(a.get("righe"), list) else ():
        detti += r.values() if isinstance(r, dict) else r if isinstance(r, list) else ()
    if not any(map(_giorno_che_non_c_e, detti)):
        return a
    prova = await chiedi({**a, "prova": True})
    errore = str(prova.get("errore") or "")
    return a if prova.get("ok") or _NON_ESISTE not in errore else _con_la_virgola(a, errore)


async def guarda(stato: dict, a: dict, chiesto, chiedi) -> tuple[dict, str, str]:
    """(la chiamata da fare, una riga da aggiungere all'esito, perche' non si scrive). chiedi: un'azione sui file di quel PC."""
    a, in_piu, no = await _senza_vuoti(stato, a, chiesto, chiedi)
    if not no and a.get("che") in ("compila", "aggiungi", "scrivi", "colonna"):
        a = await _non_sono_date(a, chiedi)
    return a, in_piu, no


_PROPRIO_TUTTE = re.compile(r"\s{0,3}(?:tutt[ei](?:\s(?:le righe|i dati|quante|quanti))?|all(?:\srows)?|\*)\s{0,3}", _I)
_SOLO_UGUALE = re.compile(r"\s{0,5}=\s{0,5}")


def _numero_di_riga(a: dict) -> dict:
    """«quale»: "11" con la formula «=(B11-B9)/C11» e' la riga 11. Il PC cercava prima dove c'era scritto 11, e il conto finiva nella riga 4, accanto agli undici litri (AI vera, 2/1/2027)."""
    valore, quale = a.get("valore"), a.get("quale")
    if not isinstance(valore, str) or not valore.lstrip().startswith("=") or isinstance(quale, bool):
        return a
    sue = {int(n) for n in re.findall(r"(?<![\w$!'])\$?[A-Z]{1,3}\$?(\d{1,7})(?![\w(])", re.sub(r'"[^"]{0,200}"', " ", valore[:2000]))}
    come = lambda q: f"riga {int(q)}" if re.fullmatch(r"\d{1,7}", str(q).strip()) and int(q) in sue else q  # noqa: E731
    nuovo = [come(q) for q in quale] if isinstance(quale, list) else come(quale) if isinstance(quale, (str, int)) else quale
    return {**a, "quale": nuovo} if nuovo != quale else a


def _senza_uguali(a: dict) -> dict:
    """Un «=» da solo in una riga da scrivere e' una casella lasciata vuota, non una formula."""
    if not isinstance(righe := a.get("righe"), list):
        return a
    via = lambda v: "" if isinstance(v, str) and _SOLO_UGUALE.fullmatch(v) else v  # noqa: E731
    return {**a, "righe": [{n: via(v) for n, v in r.items()} if isinstance(r, dict) else [via(v) for v in r] if isinstance(r, list) else r for r in righe]}


async def _senza_vuoti(stato: dict, a: dict, chiesto, chiedi) -> tuple[dict, str, str]:
    che = a.get("che")
    if che in ("compila", "aggiungi"):
        a = _senza_uguali(a)
    if che not in ("compila", "aggiungi", "scrivi"):
        return a, "", ""
    pulita, tolti = _senza_puntini(a, chiesto)
    if che == "scrivi":
        if isinstance(a.get("valore"), str) and _SOLO_UGUALE.fullmatch(a["valore"]):
            return a, "", "NON SCRITTO: «=» da solo non e' una formula. Se quella casella deve restare vuota non c'e' niente da scriverci: passa alle altre. Se ci va un conto, scrivi la formula intera."
        a = _numero_di_riga(a)
        if a.get("tutte") and isinstance(a.get("quale"), str) and _PROPRIO_TUTTE.fullmatch(a["quale"]):   # «quale»: "tutte", «tutte»: true. «nessuna riga dice «tutte»» (AI vera, 2/1/2027)
            a = {k: v for k, v in a.items() if k != "quale"}
        if tolti:
            return a, "", "NON SCRITTO: al posto dei puntini ci va il valore vero. Rifai la stessa chiamata con «valore» giusto; se non lo sai, chiedilo all'utente."
        if a.get("tutte") and a.get("colonna") and not any(a.get(k) for k in ("quale", "casella", "tranne")):
            dati, nome = await _letto(a, chiedi)
            with contextlib.suppress(Exception):
                a = await argini.in_corsia("documenti", _tutte, dati, nome, a, chiesto) or a
        return a, "", ""
    if che == "aggiungi":
        return pulita, "\n(I puntini non sono un valore: quelle caselle le ho lasciate vuote.)" if tolti else "", ""
    if not _senza_valori(pulita.get("righe")):
        return pulita, "", ""
    dati, nome = await _letto(a, chiedi)
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: l'errore lo dice il PC
            if no := await argini.in_corsia("documenti", _spiega, stato, pulita, dati, nome, chiesto):
                return pulita, "", no
    return pulita, "", ""


def a_vuoto(a: dict, esito: dict, chiesto) -> str:
    """Il PC dice «non c'era niente da cambiare» perche' il valore era vuoto, e la casella anche: non e' un lavoro fatto. "" = era gia' cosi' davvero, o voleva svuotare."""
    if not esito.get("gia") or _SVUOTA.search(str(chiesto or "")[:6000]):
        return ""
    if a.get("che") == "scrivi" and (a.get("svuota") or _vuoto(a.get("valore"))) or a.get("che") == "compila" and _senza_valori(a.get("righe")):
        return "NON SCRITTO: nella chiamata il valore e' vuoto, e nel foglio non e' cambiato niente. Rifai la stessa chiamata col valore vero, preso dai documenti o calcolato; se non si puo' sapere, dillo all'utente."
    return ""


async def chi_c_e(a: dict, esito: dict, chiesto, chiedi) -> str:
    """«Non trovo «CS-103»» (26/12/2026: sette codici inventati, e rifatti uguali quattro volte): i nomi che in quella colonna ci sono davvero. "" = si sono trovati tutti, o vuole righe nuove (le aggiunge pronti_fogli.da_aggiungere)."""
    detto = str(esito.get("testo") or "")
    voce = next((r for r in a.get("righe") or [] if isinstance(r, dict) and r), None) if isinstance(a.get("righe"), list) else None
    if a.get("che") != "compila" or not voce or not re.search(r"\bnon trovo «|NON TROVATE nel foglio", detto) or str(k := _chiave(voce)).strip().lower() == "quale" or pronti_fogli.in_piu(chiesto):
        return ""
    dati, _nome = await _letto(a, chiedi)
    with contextlib.suppress(Exception):
        _libro, f, t = await argini.in_corsia("documenti", _apri, dati, a)
        c = foglio._quale_colonna(t, k)
        nomi = [n for n in dict.fromkeys(" ".join(f.si_legge(r, c).split())[:60] for r in t.dati if r <= t.ultima) if n]
        return f" In «{t.nomi[c]}» ci sono solo: " + ", ".join(f"«{n}»" for n in nomi[:MASSIMO]) + (f" e altri {len(nomi) - MASSIMO}" if len(nomi) > MASSIMO else "") + "."
    return ""
