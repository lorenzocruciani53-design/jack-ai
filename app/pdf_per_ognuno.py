"""«È un PDF solo con le ricevute di tutti i bambini: me lo dividi in un PDF per ognuno, col suo nome? Qualcuna è di due pagine, non me le spezzare» (1/1/2027). Buste paga, fatture, pagelle, attestati: lo stesso lavoro.
L'AI divideva una persona per volta (otto chiamate), una volta aveva messo due persone nello stesso PDF, e poi rifaceva tutto da capo. Di chi e' ogni pagina sta scritto li': qui si legge, si mettono insieme le pagine che
continuano, e all'AI si da' la chiamata gia' pronta, una sola. Se di una pagina non si capisce di chi e', non si dice niente e decide l'AI."""
import json
import re

from .quale_riga import liscio

PAGINE, PERSONE, LETTERE = 400, 120, 400_000
_PAGINA = re.compile(r"(?m)^\[Pagina (\d{1,4})(?:, letta dall'immagine)?\][ \t]*$")
_TAGLIATO = re.compile(r"(?m)^\[Lette? le prime \d+")
_CHI = (r"persona|bambin\w|dipendent\w|client\w|soci[oa]?|alunn\w|student\w+|pazient\w|condomin\w|inquilin\w|famigli\w|lavorator\w|operai\w?|iscritt\w|partecipant\w|genitor\w|collaborator\w|atlet\w|invitat\w|ragazz\w|socia|associat\w|"
        r"intestatari\w?|nominativ\w|nome|person|child|customer|client|employee|student|member")
_CARTA = r"ricevut\w|fattur\w|busta|buste|pagell\w|attestat\w|certificat\w|cedolin\w|letter\w|document\w|scheda|schede|bollett\w+|receipt|invoice|payslip"
# «un PDF per ogni bambino», «dividilo per dipendente», «uno per ognuno», «separami le fatture»
_SERVE = re.compile(rf"\b(?:divid|divis|separ|spez|spac|estra|stac|smist|split)\w*\b[^.?!\n]{{0,140}}?\b(?:per|a|di|by|per ogni|ogni|ciascun\w*) (?:ogni |ciascun\w* |singol\w )?(?:{_CHI}|{_CARTA}|ognun\w|ciascun\w)\b"
                    rf"|\b(?:un|uno|una|one|a)\b[^.?!\n]{{0,30}}\b(?:per|a|ad|for) (?:ogni|ciascun\w*|each|every) (?:{_CHI}|{_CARTA})\b|\b(?:un|uno|one) (?:pdf |file )?(?:per|a|for) (?:ognun\w|ciascun\w|testa|each)\b"
                    rf"|\b(?:divid|separ|split)\w* (?:\w+ ){{0,3}}(?:le|i|gli|the) (?:{_CARTA}|{_CHI})\b")
_A_PAGINE = re.compile(r"\b(?:per|a|in|ogni) (?:ogni )?(?:\d+ )?pagin\w\b(?! (?:intera|sola))|\buna pagina per (?:file|pdf)\b|\bper (?:ogni )?(?:mese|anno|reparto|capitolo|argomento|materia)\b")
_PER_CARTA = re.compile(rf"\b(?:per|a) (?:ogni|ciascun\w*|singol\w) (?:{_CARTA})\b")
_ETICHETTE = ("cognome e nome", "nome e cognome", "nominativo", "intestatario", "intestataria", "intestata a", "intestato a", "dipendente", "lavoratore", "lavoratrice", "alunno", "alunna", "alunno/a", "studente", "studentessa", "bambino", "bambina", "bambino/a",
              "paziente", "assistito", "assistita", "socio", "socia", "socio/a", "iscritto", "partecipante", "condomino", "condomina", "inquilino", "conduttore", "cliente", "committente", "destinatario", "beneficiario", "collaboratore", "atleta", "nome", "per", "a",
              "ricevuta per", "ricevuto da", "si attesta che", "si certifica che", "employee", "customer", "client", "student", "patient", "member", "name", "bill to", "to")
_RIGA = re.compile(r"[ \t]{0,40}(?P<che>[^\W\d_][^:\n|]{0,24}?)\s{0,3}[:|]\s{0,40}(?P<chi>[^\n]{2,160})")
_SPETT = re.compile(r"(?i)[ \t]{0,40}(?:al |alla |all')?(?:sig(?:\.ra|\.na|nora|nor|\.)?|gent(?:\.mo|\.ma|ile|\.)?|egr(?:\.|egio)?|spett(?:\.le|abile|\.)?|dott(?:\.ssa|\.)?)\s{1,3}(?:sig(?:\.ra|nora|nor|\.)?\s{1,3})?(?P<chi>[A-ZÀ-Ý][^\n]{2,80})")
_QUANTE = re.compile(r"\b(?:pag(?:ina|\.)?|page|foglio)\s{0,3}(\d{1,3})\s{0,3}(?:di|/|su|of)\s{0,3}(\d{1,3})\b", re.I)


def _nome(t: str) -> str:
    """«Anna Conti        Matricola 12» -> «Anna Conti». "" se non e' il nome di qualcuno."""
    t = re.split(r"\s{2,}|\t|\s[-–—|]\s|[;(]|,\s", t.strip())[0].strip(" .:,-")
    if not 3 <= len(t) <= 60 or len(t.split()) > 7 or re.search(r"\d|€|@|https?:", t) or not re.match(r"[A-ZÀ-Ý]", t) or not any(len(p) > 2 for p in t.split()):
        return ""
    return " ".join(p.title() for p in t.split()) if t.isupper() else t


def _trovati(pagina: str) -> dict[str, str]:
    """{etichetta: nome} di una pagina: il primo per ogni etichetta."""
    fuori = {}
    for riga in pagina.splitlines()[:200]:
        riga = riga[:220]
        if (m := _RIGA.match(riga)) and (che := " ".join(liscio(m["che"]).split())) in _ETICHETTE and (n := _nome(m["chi"])):
            fuori.setdefault(che, n)
        elif (m := _SPETT.match(riga)) and (n := _nome(m["chi"])):
            fuori.setdefault("spett", n)
    return fuori


def gruppi(testo, per_carta: bool = False) -> list[tuple[str, list[int]]]:
    """[(«Mattia Ferri», [3, 4]), …] nell'ordine delle pagine. [] = di qualche pagina non si sa di chi e'. per_carta: uno per ogni ricevuta, e chi ne ha due ha due file."""
    if not isinstance(testo, str) or len(testo) > LETTERE or _TAGLIATO.search(testo):
        return []
    pezzi = _PAGINA.split(testo)
    numeri, pagine = [int(n) for n in pezzi[1::2]], pezzi[2::2]
    if not 2 <= len(numeri) <= PAGINE or numeri != list(range(1, len(numeri) + 1)) or any(not p.strip() for p in pagine):
        return []
    trovati, quale_di = [_trovati(p) for p in pagine], [next(((int(m[1]), int(m[2])) for m in _QUANTE.finditer(p) if 1 <= int(m[1]) <= int(m[2])), None) for p in pagine]
    if quale_di and all(q and q[1] == len(pagine) for q in quale_di):   # «pagina 3 di 9» di tutto il PDF: non dice dove comincia una ricevuta
        quale_di = [None] * len(pagine)
    comincia = [q is not None and q[0] == 1 for q in quale_di]
    segnate = any(comincia)
    buone = [(e, {t[e] for t in trovati if e in t}) for e in (*_ETICHETTE, "spett") if any(e in t for t in trovati)]
    for e, valori in buone:
        if len({liscio(v) for v in valori}) < 2 or e not in trovati[0] or segnate and any(c and e not in t for c, t in zip(comincia, trovati)) or not segnate and sum(e in t for t in trovati) * 2 < len(pagine):
            continue
        fuori: list[tuple[str, list[int]]] = []
        for n, (t, c) in enumerate(zip(trovati, comincia), 1):
            chi = t.get(e, "")
            if not fuori or c or chi and liscio(chi) != liscio(fuori[-1][0]):
                if not chi:
                    return []
                if not per_carta and (gia := next((g for g in fuori if liscio(g[0]) == liscio(chi)), None)):   # la stessa persona piu' avanti: il suo PDF e' uno
                    fuori.remove(gia)
                    fuori.append((gia[0], [*gia[1], n]))
                    continue
                fuori.append((chi, [n]))
            else:
                fuori[-1][1].append(n)
        if 2 <= len(fuori) <= PERSONE:
            return sorted(fuori, key=lambda g: g[1][0])
    return []


def serve(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:4000]).replace("’", "'")
    return bool(_SERVE.search(piano)) and not _A_PAGINE.search(piano)


def _pagine(nn: list[int]) -> str:
    fuori, i = [], 0
    while i < len(nn):
        j = i
        while j + 1 < len(nn) and nn[j + 1] == nn[j] + 1:
            j += 1
        fuori.append(str(nn[i]) if i == j else f"{nn[i]}-{nn[j]}")
        i = j + 1
    return ", ".join(fuori)


def _chiamata(dove: str, quali) -> dict:
    nomi, visti = [], {}
    for chi, _nn in quali:
        visti[liscio(chi)] = quanti = visti.get(liscio(chi), 0) + 1
        nomi.append(chi if quanti == 1 else f"{chi} {quanti}")
    return {"azione": "dividi", "file": [dove], "in": "la cartella che ha chiesto", "pagine": "; ".join(_pagine(nn) for _c, nn in quali), "nomi": nomi}


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Di chi sono le pagine, con la chiamata da fare. "" = non ha chiesto questo, o non si capisce."""
    if not stato.get("sul_pc") or not serve(chiesto):
        return ""
    fuori, per_carta = "", bool(_PER_CARTA.search(liscio(str(chiesto or "")[:4000])))
    for dove, testo in list(testi.items())[:6]:
        if not str(dove).lower().endswith(".pdf") or not (quali := gruppi(testo, per_carta)):
            continue
        stato.setdefault("pdf_per_ognuno", {})[str(dove)] = quali
        lunghi = [f"{chi} (pagine {_pagine(nn)})" for chi, nn in quali if len(nn) > 1]
        fuori += (f"\n(Dall'app, non dall'utente: di chi e' ogni pagina di «{dove}», letto pagina per pagina: " + "; ".join(f"{_pagine(nn)} {chi}" for chi, nn in quali) + f". Sono {len(quali)}" + (f", e con piu' pagine: {', '.join(lunghi[:12])}" if lunghi else "")
                  + f". I PDF si fanno tutti con UNA chiamata sola: pc_file_cambia {json.dumps(_chiamata(str(dove), quali), ensure_ascii=False)}. In «in» metti la cartella che ha chiesto l'utente; i nomi cambiali solo se li vuole scritti in un altro modo. Nessuna pagina resta fuori.)")
    return fuori


def _dette(a: dict) -> list[set[int]]:
    fuori = []
    for pezzo in str(a.get("pagine") or "").split(";")[:PERSONE * 2]:
        nn: set[int] = set()
        for m in re.finditer(r"(\d{1,4})(?:\s?[-–]\s?(\d{1,4}))?", pezzo[:200]):
            da, fino = int(m[1]), int(m[2] or m[1])
            if 0 <= fino - da <= PAGINE:
                nn |= set(range(da, fino + 1))
        if nn:
            fuori.append(nn)
    return fuori


def fermo(stato: dict, azione: str, a: dict) -> str:
    """Due persone nello stesso PDF, una ricevuta spezzata, o i file senza il nome: una volta sola si ferma, con la chiamata giusta. "" = va bene."""
    if azione != "dividi" or a.get("togli") or a.get("gira") or not (sanno := stato.get("pdf_per_ognuno")) or stato.get("pdf_per_ognuno_detto"):
        return ""
    solo = lambda p: re.split(r"[\\/]", str(p))[-1].strip("* ").lower()   # noqa: E731
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    dove = next((d for d in sanno if len(file) == 1 and solo(d).endswith(solo(file[0]))), "")
    if not dove:
        return ""
    giusti = [set(nn) for _c, nn in sanno[dove]]
    dette = _dette(a)
    if dette and a.get("nomi") and all(g in giusti for g in dette):
        return ""
    stato["pdf_per_ognuno_detto"] = True
    male = next((g for g in dette if g not in giusti), None)
    di_chi = [chi for chi, nn in sanno[dove] if male and male & set(nn)]
    perche = (f"le pagine {_pagine(sorted(male))} non sono di una persona sola e intera ({', '.join(di_chi[:4])})" if di_chi else "cosi' ogni pagina diventa un file, e chi ne ha due resta spezzato" if not dette else "senza «nomi» i file non si chiamano come le persone")
    giusta = {**_chiamata(dove, sanno[dove]), **({"in": a["in"]} if a.get("in") else {})}
    return f"NON CREATO ANCORA: {perche}. Fai tutto con una chiamata sola: pc_file_cambia {json.dumps(giusta, ensure_ascii=False)}. Se l'utente vuole davvero un'altra divisione, rimanda la stessa chiamata."


