"""«Dimmi chi non me l'ha ancora mandata»: l'elenco delle persone e i file di una cartella li confronta il programma, nome per nome (1/1/2027).

Provando Jack con un'AI vera: quattordici ragazzi, undici compiti, e nella risposta ne mancava uno solo invece di tre. Chi c'e' e chi manca non si conta a mente:
- serve():     chiede chi non ha mandato, consegnato, compilato qualcosa, o chi manca;
- persone():   i nomi di un elenco gia' letto, ognuno col suo gruppo (la classe, la squadra): da una tabella, o un nome per riga;
- di_chi():    di chi e' un file, dalle parole che ha dentro, o dal nome;
- nota():      chi c'e', con quale file, e chi manca;
- manca(), aggiungi():  la risposta dice proprio quelli? Se ne scorda uno lo aggiunge l'app.
Un file che non si legge si dice. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

MASSIMO, PERSONE = 100, 400
_FATTO = (r"(?:mandat|consegnat|inviat|spedit|portat|dat|fatt|compilat|firmat|caricat|rispost|restituit|presentat|ricevut|riconsegnat|post|allegat)[oaie]")
_NON_HA = rf"non (?:\w{{1,20}}(?:'\s?|\s)){{0,5}}?{_FATTO}\b"
_DARE = r"(?:consegn|mand|invi|sped|port|compil|firm|caric|rispond|restitu|present|riconsegn|alleg)\w{2,6}"
_SERVE = re.compile(rf"\ba chi (?:devo|dobbiamo|bisogna|va|vanno|posso) (?:ancora )?(?:sollecit\w*|ricordar\w* (?:di|che dev\w+|che mi dev\w+) (?:\w+ )?{_DARE})\b|\b(?:qual[ei]|quant[ie]) (?:\w+ ){{0,3}}?(?:{_NON_HA}|mancano\b|manca\b)|\b(?:quell[ie]|tutti|person[ae]|ragazz[ie]|alunn[ie]|student[ei]|soc[ei]i?|client[ie]|famigli[ae]|bambin[ie]|genitori|iscritt[ie]|colleghi|qualcuno) che (?:{_NON_HA}|(?:ancora )?manc(?:a|ano)\b)|\bchi (?:(?:mi |ci )?dev(?:e|ono) ancora|ancora (?:mi |ci )?dev(?:e|ono)) (?:\w+ )?{_DARE}\b|\bhanno (?:\w+ )?{_FATTO} tutt[ie]\b|"
                    rf"\bchi (?:\w+ ){{0,2}}?(?:manca|mancano)\b|\b(?:mancano|manca) (?:qualcuno|ancora qualcuno)\b|\bchi (?:\w+ ){{0,2}}?non (?:\w{{1,20}}(?:'\s?|\s)){{0,5}}?{_FATTO}\b|\bda chi non (?:\w{{1,20}}(?:'\s?|\s)){{0,5}}?{_FATTO}\b|"
                    r"\bwho(?:'s| is)(?: still)? missing\b|\b(?:who|which \w{2,15}) (?:has|have|did)(?:n'?t| not) (?:\w+ ){0,4}?(?:sent|send|submitted|submit|handed|hand|returned|return|given|filled|replied)\b")
_DI = r"(?: (?:dell?a?|alunn[oa]|student\w{1,4}|ragazz[oa]|bambin[oa]|figli[oa]|soci[oa]|atleta|dell'(?:alunn[oa]|atleta|iscritt[oa]))){0,2}"
_COGNOME, _NOME = re.compile(rf"^(?:cognom[ei]|surname|last name|family name){_DI}$"), re.compile(rf"^(?:nom[ei]|first name|name|nome di battesimo){_DI}$")
_INTERO = re.compile(r"^(?:alliev[oaie]|nom[ei] e cognom[ei]|cognom[ei] e nom[ei]|nominativ[oi]|alunn[oaie]|student[ei]|studentess[ae]|ragazz[oaie]|bambin[oaie]|soci[oae]?|iscritt[oaie]|partecipant[ei]|atlet[aie]|persona|persone|chi|full name|student|members?|dipendent[ei]|condomin[oi]|invitat[oaie]|volontar[ioae]{1,2}|client[ei])$")
_GRUPPO = re.compile(r"^(?:class[ei]|sezion[ei]|class[ei] e sezion[ei]|grupp[oi]|squadr[ae]|cors[oi]|turn[oi]|repart[oi]|anno|class|group|team)$")
_UN_NOME = re.compile(r"^\W{0,4}(?:\d{1,3}\s{0,2}[.):-]\s{0,3})?(?P<n>[A-ZÀ-Ý][\w'’-]{1,24}(?:\s{1,2}[A-ZÀ-Ý][\w'’-]{1,24}){1,3})(?:\s{1,3}(?P<g>\d{1,2}\s?[A-Z]))?\s{0,3}[,;.]?\s{0,3}$")
_IL_FOGLIO = re.compile(r"^\[Foglio: ([^\]]{1,60})\]\s*$")
# «Scuola Media Verdolini» in cima all'elenco non e' una persona; «Squadra Rossa» e' il gruppo di quelli che seguono
_E_UN_GRUPPO = re.compile(r"(?i)^\W{0,4}(?:class[ei]|sezion[ei]|squadr[ae]|grupp[oi]|turn[oi]|cors[oi]|team|group|class)\b")
_E_UN_TITOLO = re.compile(r"(?i)^\W{0,4}(?:scuol[ae]|istitut[oi]|elenc[oh]\w*|list[ae]|societ[aà]|associazion[ei]|comune|parrocchia|condomini?o?|palestra|liceo|anno|compagnia|club|asd|a\.s\.d|coro|banda|via|piazza|totale|data|aggiornat[oa])\b")
_TITOLETTO = re.compile(r"^\W{0,4}(?P<t>[\w °^'’-]{1,30}?)\s{0,3}:?\s{0,3}$")


def _piano(t) -> str:
    return " ".join(re.findall(r"[^\W_]+(?:'[^\W_]+)?|'", re.sub(r"(?<=\w)'\s{1,3}(?=\w)", "'", liscio(str(t or "")).replace("’", "'"))))   # «D' Amico» e' D'Amico


def _corto(p) -> str:
    return re.split(r"[\\/]", str(p or ""))[-1]


def _cartella(p) -> str:
    return str(p or "").replace("\\", "/").rpartition("/")[0].strip("/ ").lower()


def serve(chiesto) -> bool:
    return isinstance(chiesto, str) and bool(_SERVE.search(" ".join(liscio(chiesto[:6000]).replace("’", "'").split())))


def _celle(riga: str) -> list[str]:
    segno = next((s for s in ("|", ";", "\t", ",") if s in riga), "")
    return [" ".join(x.split()).strip("*\"' ") for x in riga.strip().strip("|").split(segno)] if segno else [" ".join(riga.split())]


def persone(testo) -> list[dict]:
    """[{"nome": «Ricci Leo», "parole": [«ricci», «leo»], "gruppo": «3A»}]. [] = non e' un elenco di persone."""
    righe = [r[:1500] for r in str(testo or "")[:120_000].split("\n") if r.strip()][:2000]
    fuori, viste = [], set()

    def metti(nome: str, gruppo: str, cognome: str = "") -> None:
        parole = [p for p in _piano(nome).split() if not p.isdigit()]
        chiave = (*sorted(parole), _piano(gruppo))   # due Lina Abete in due classi sono due persone
        if 1 < len(parole) < 6 and chiave not in viste and len(fuori) < PERSONE:
            viste.add(chiave)
            fuori.append({"nome": nome, "parole": parole, "gruppo": gruppo[:20], "cognome": _piano(cognome)})
    for i, r in enumerate(righe[:15]):   # una tabella col suo titolo
        testa = [" ".join(liscio(c).split()) for c in _celle(r)]
        cerca = lambda come: next((k for k, c in enumerate(testa) if come.match(c)), None)  # noqa: E731
        c, n, g, tutto = cerca(_COGNOME), cerca(_NOME), cerca(_GRUPPO), cerca(_INTERO)
        if len(testa) < 2 or (c is None or n is None) and tutto is None and n is None:
            continue
        if (c is None or n is None) and tutto is None and g is None:   # «Nome | Telefono»: nomi interi, o solo di battesimo?
            due = [len(x[n].split()) > 1 for r2 in righe[i + 1:i + 40] if len(x := _celle(r2)) > n]
            if sum(due) * 10 < len(due) * 7 or len(due) < 4:
                continue
        quali = [c, n] if c is not None and n is not None else [tutto if tutto is not None else n]
        foglio = next((m[1] for r2 in reversed(righe[:i]) if (m := _IL_FOGLIO.match(r2))), "")
        uno = sum(bool(_IL_FOGLIO.match(r2)) for r2 in righe) < 2   # un foglio solo, che si chiama «Classi»: non e' il gruppo di nessuno
        for altra in righe[i + 1:]:
            if m := _IL_FOGLIO.match(altra):   # un foglio per classe, ognuno coi suoi titoli
                foglio = m[1]
                continue
            celle = _celle(altra)
            if [" ".join(liscio(x).split()) for x in celle] == testa:
                continue
            if len(celle) > max(quali) and all(re.search(r"[^\W\d_]{2}", celle[k]) for k in quali) and not re.match(r"(?i)total", celle[quali[0]]):
                metti(" ".join(celle[k] for k in quali), celle[g] if g is not None and g < len(celle) else "" if uno or re.match(r"(?i)(?:foglio|sheet)\s?\d*$|dati$", foglio) else foglio, celle[c] if len(quali) == 2 else "")
        return fuori
    nomi = sum(bool(_UN_NOME.match(r)) for r in righe)
    if nomi >= 4 and nomi * 10 >= len(righe) * 6:   # un nome per riga, magari sotto al titolo del gruppo
        gruppo = ""
        for r in righe:
            if _E_UN_GRUPPO.match(r) and len(r.split()) < 6:
                gruppo = r.strip(" :*#-")
            elif _E_UN_TITOLO.match(r):
                continue
            elif m := _UN_NOME.match(r):
                metti(m["n"], m["g"] or gruppo)
            elif (m := _TITOLETTO.match(r)) and len(r.split()) < 4:
                gruppo = m["t"]
    return fuori


def _c_e(p: dict, piano: str) -> bool:
    """Tutto il nome, di fila: «Nora Amati», «Amati Nora», «Amati, Nora»."""
    w = p["parole"]
    giri = {" ".join(w[i:] + w[:i]) for i in range(len(w))}
    return any(f" {g} " in piano for g in giri)


def di_chi(nome_file: str, testo, gente: list[dict]) -> tuple[list[dict], bool]:
    """(di chi e', e' sicuro). Un file con dentro tre persone e' un elenco, non un compito."""
    dentro, fuori = f" {_piano(str(testo or '')[:20_000])} ", f" {_piano(_corto(nome_file).rpartition('.')[0])} "
    for p in gente:   # «Cognome: Abete   Nome: Lina»
        if p["cognome"] and (nome := " ".join(w for w in p["parole"] if w not in p["cognome"].split())) and (f" cognome {p['cognome']} nome {nome} " in dentro or f" nome {nome} cognome {p['cognome']} " in dentro):
            return [p], True
    chi = [p for p in gente if _c_e(p, dentro)]
    righe = [r.strip() for r in str(testo or "")[:3000].split("\n") if r.strip()][:5]
    testa = f" {_piano(' / '.join(r for k, r in enumerate(righe) if not k or len(r.split()) < 15 and not r.endswith('.')))} "
    if len(chi) > 1 and (in_testa := [p for p in chi if _c_e(p, testa)]) and len(in_testa) < len(chi) and len(in_testa) < 3:   # «gioco a pallone con Ugo Borsa», nel tema di Lina: conta chi firma
        return in_testa, True
    if len(chi) > 2:
        cima = f" {_piano(str(testo or '')[:400])} "   # nel tema nomina gli amici: conta chi sta in cima
        chi = [p for p in chi if _c_e(p, cima)]
        return (chi, True) if 0 < len(chi) < 3 else ([], True)
    if not chi:
        cima = f" {_piano(str(testo or '')[:600])} "   # «Cognome: Amati / Nome: Nora»
        chi = [p for p in gente if all(f" {w} " in cima for w in p["parole"])]
        chi = chi if len(chi) == 1 else []
    if chi or (chi := [p for p in gente if _c_e(p, fuori) or all(f" {w} " in fuori for w in p["parole"])]):
        if len(chi) == 2 and sorted(chi[0]["parole"]) == sorted(chi[1]["parole"]):   # stesso nome, due classi: lo dice la classe, se c'e' scritta
            chi = [p for p in chi if p["gruppo"] and (f" {_piano(p['gruppo'])} " in testa + fuori or f" {_piano(p['gruppo']).replace(' ', '')} " in testa + fuori)]
            return (chi, True) if len(chi) == 1 else ([], True)
        chi = [p for p in chi if not any(set(p["parole"]) < set(q["parole"]) for q in chi)]   # «maria pia rossi.jpg» e' di Maria Pia, non anche di Maria
        return chi[:2], True
    corti = [p for p in gente if len(p["parole"]) > 2 and any(f" {a} {b} " in testa + fuori for a in p["parole"] for b in p["parole"] if a != b and (not p["cognome"] or set(p["cognome"].split()) <= {a, b}))]   # «Abete Lina Maria», e si firma Lina Abete
    if len(corti) == 1:
        return corti, True
    sue = [p for p in gente if any(len(w) > 3 and f" {w} " in fuori for w in p["parole"])]   # «foto cartellone pagliai.jpg»: un Pagliai solo
    return (sue, False) if len(sue) == 1 else ([], True)


def ricorda(stato: dict, cartella: str, file: list[str], dentro: dict[str, int] | None = None) -> None:
    """Che cosa c'e' in quella cartella: serve a sapere se i file sono stati letti tutti. «dentro»: le sue cartelle, e quanti file hanno."""
    if cartella and 2 < len(file) <= 200:
        stato["appello_li"] = {"cartella": cartella, "file": list(file), "dentro": {k: n for k, n in (dentro or {}).items() if n}}


def sottocartelle(elenco: str) -> dict[str, int]:
    """{«2D»: 3} da «- 2D/ (3 file)»."""
    return {m[1]: int(m[2]) for m in re.finditer(r"(?m)^- ([^\n/]{1,120})/ \((\d{1,6}) (?:file|element\w|cose)", str(elenco or ""))}


def anche(stato: dict, cartella: str, file: list[str]) -> None:
    """I file di una cartella li' dentro: qualcuno l'aveva gia' sistemato per classe."""
    li = stato["appello_li"]
    li["file"] += [f for f in file if f not in li["file"]]
    li.setdefault("sotto", []).append(_cartella(cartella + "/x").rpartition("/")[2])
    li["dentro"].pop(_corto(cartella), None)


def da_leggere(stato: dict, leggibile) -> list[str]:
    """I file di quella cartella ancora da aprire."""
    li = stato.get("appello_li")
    if not li or "appello" in stato:
        return []
    fine = _cartella(li["cartella"] + "/x")
    letti = {_corto(d).lower() for d in stato.get("documenti_letti") or {} if _cartella(d).endswith(fine.rpartition("/")[2])}
    return [f for f in li["file"] if leggibile(f) and f.lower() not in letti][:MASSIMO]


def nota(stato: dict, chiesto) -> str:
    """Il confronto. "" = non l'ha chiesto, o manca ancora l'elenco o la cartella."""
    li, letti = stato.get("appello_li"), stato.get("documenti_letti") or {}
    if "appello" in stato or not li or not serve(chiesto):
        return ""
    fine = _cartella(li["cartella"] + "/x").rpartition("/")[2]
    qui = {fine, *li.get("sotto", ())}
    suoi = {_corto(d): t for d, t in letti.items() if _cartella(d).rpartition("/")[2] in qui and _corto(d) in li["file"]}
    elenchi = sorted(((persone(t), d) for d, t in letti.items() if str(t).strip()), key=lambda x: -len(x[0]))
    if not elenchi or len(elenchi[0][0]) < 4:
        return ""
    gente, elenco = list(elenchi[0][0]), elenchi[0][1]
    prima_riga = lambda d: next((" ".join(liscio(r).split()) for r in str(letti[d])[:5000].split("\n") if len(_celle(r)) > 1), "")  # noqa: E731
    altri = [(pp, d) for pp, d in elenchi[1:] if len(pp) > 1 and prima_riga(d) and prima_riga(d) == prima_riga(elenco) and _corto(d) not in suoi]   # «elenco 2C» e «elenco 2D», con le stesse colonne: sono un elenco solo
    gia = {(*sorted(p["parole"]), p["gruppo"]) for p in gente}
    for pp, _d in altri[:12]:
        gente += [p for p in pp if (k := (*sorted(p["parole"]), p["gruppo"])) not in gia and not gia.add(k)]
    per = {id(p): i for i, p in enumerate(gente)}
    di, ignoti, forse, senza = {}, [], [], []
    for f in li["file"]:
        if f == _corto(elenco) and _cartella(elenco).rpartition("/")[2] == fine:
            continue
        chi, certo = di_chi(f, suoi.get(f), gente)
        for p in chi:
            di.setdefault(per[id(p)], []).append(f)
            if not certo:
                forse.append(f"«{f}» sembra di {p['nome']}, dal nome del file")
        if not chi:
            (senza if str(suoi.get(f) or "").strip() else ignoti).append(f)
    if len(di) < 2 or len(di) * 3 < len(gente) and len(di) * 2 < len(li["file"]):   # quei file non sono delle persone di quell'elenco
        return ""
    col_gruppo = lambda p: p["nome"] + (f" ({p['gruppo']})" if p["gruppo"] else "")  # noqa: E731
    mancano = [p for p in gente if per[id(p)] not in di]
    stato["appello"] = {"mancano": [(col_gruppo(p), p["parole"]) for p in mancano], "presenti": [(p["nome"], p["parole"]) for p in gente if per[id(p)] in di], "ignoti": ignoti + senza}
    dentro = "; ".join(f"«{k}» ({n} file)" for k, n in list((li.get("dentro") or {}).items())[:6])
    return (f"\n\nCHI C'E' E CHI MANCA, confrontato dal programma nome per nome: l'elenco «{_corto(elenco)}»{''.join(f' con «{_corto(d)}»' for _pp, d in altri[:12])} ({len(gente)} persone) coi {len(li['file'])} file di {li['cartella']}.\n"
            + (f"MANCANO, {len(mancano)}: " + ", ".join(map(col_gruppo, mancano)) + "." if mancano else "CI SONO TUTTI: ognuno ha il suo file.")
            + f"\nCI SONO, {len(di)}: " + "; ".join(f"{col_gruppo(p)}: " + ", ".join(f"«{f}»" for f in di[per[id(p)]]) for p in gente if per[id(p)] in di) + "."
            + ("\nNON E' SICURO: " + "; ".join(forse[:6]) + "." if forse else "")
            + (f"\nDi {', '.join(f'«{f}»' for f in ignoti[:8])} non si legge di chi e': potrebbe essere di uno di quelli che mancano, e va detto." if ignoti and mancano else "")
            + (f"\nIn {', '.join(f'«{f}»' for f in senza[:8])}{f' e altri {len(senza) - 8}' if len(senza) > 8 else ''} non c'e' il nome intero di nessuno dell'elenco: non si capisce di chi e', potrebbe essere di uno di quelli che mancano. Dillo all'utente, col nome del file." if senza and mancano else "")
            + (f"\nNon ho guardato nelle cartelle li' dentro: {dentro}. Chi manca potrebbe averla li': dillo." if dentro and mancano else "")
            + "\nNella risposta di' chi manca con questi nomi, tutti: non rifare il conto.")


# «consegnato», «l'hanno mandato», «c'è», «sì»: chi e' li' accanto non e' accusato
_L_HA_DATO = re.compile(rf"(?<!non )(?<!non l')(?<!non me l')\b(?:ha|hanno|l'ha|l'hanno|e'? stat[oa]|gia'?) (?:\w+ )?{_FATTO}\b|(?:^|[:|(,–-] ?){_FATTO}\b|\bc'e\b(?!'? nessun)|\bci sono\b|\bsi'?(?=\W*$)|\bpresent[ei]\b|\bok\b|\barrivat[oaie]\b|[✓✔✅]")
_MANCA_ALTRO = re.compile(r"\bmanca\w* (?:solo |ancora )?(?:il |lo |la |l'|i |le |un |una |un')(?:class|dat|firm|pagin|nom[ei]\b|cognom|telefon|numer|indirizz|titol|copertin|vot)\w*")   # «manca la classe di Borsa Ugo»: lui c'e'
_MANCA = re.compile(r"(?<!non )\bmanca\w*\b|\bnon (?:\w{1,20}(?:'\s?|\s)){0,5}?" + _FATTO + r"\b|\bancora da (?:consegnare|mandare|ricevere)\b|\bassent[ei]\b|\bmissing\b|\b(?:has|have)(?:n'?t| not)\b")


def _accusati(a: dict, risposta: str) -> list[str]:
    """Chi l'ha mandata, e nella lista di chi manca c'e' lo stesso."""
    fuori, aperta = [], False
    for riga in risposta.split("\n"):
        nuda = " ".join(liscio(riga).replace("’", "'").split())
        voce = bool(re.match(r"\s{0,8}(?:[-•*|]|\d{1,2}[.)])\s", riga))
        m = _MANCA.search(nuda)
        if not voce and nuda:
            aperta = bool(m) and nuda.rstrip("*_ ").endswith(":") and not _L_HA_DATO.search(nuda)   # «ecco chi manca e chi c'è:» non accusa nessuno
        fuori += [n for n, w in a["presenti"] if any(_c_e({"parole": w}, f" {_piano(x)} ") for x in _accuse(nuda, voce, aperta, m))]
    return list(dict.fromkeys(fuori))


def _accuse(nuda: str, voce: bool, aperta: bool, m) -> list[str]:
    """I pezzi di quella riga che dicono chi manca."""
    if voce:
        return [nuda] if aperta and not _L_HA_DATO.search(nuda) else []
    if not m:
        return []
    return [x for x in re.split(r"[.;:(]|\b(?:ma|mentre|invece|tutti gli altri|gli altri)\b", re.sub(r"\([^()]{0,300}\)", " ", nuda[m.start():])) if not _L_HA_DATO.search(x.strip(" )*_")) and not _MANCA_ALTRO.search(x)]


def _zitti(a: dict, risposta: str) -> list[str]:
    piano = f" {_piano(risposta)} "
    return [n for n, w in a["mancano"] if not _c_e({"parole": w}, piano) and not all(f" {x} " in piano for x in w)]


def manca(stato: dict, risposta) -> str:
    """Ha detto che manca uno che c'e'. Una volta sola."""
    a = stato.get("appello")
    if not a or a.get("ricordato") or not isinstance(risposta, str) or not (falsi := _accusati(a, risposta[:20_000])):
        return ""
    a["ricordato"] = True
    return ("hai detto che manca " + ", ".join(falsi[:8]) + ", e invece il suo file c'e'. Mancano solo: " + (", ".join(n for n, _w in a["mancano"]) or "nessuno") + ". Ridai la risposta per intero, coi nomi giusti")


def aggiungi(stato: dict, risposta: str) -> str:
    """I nomi che mancano e non ha detto: li mette in fondo l'app. Uno che c'e', nella lista di chi manca, esce."""
    a = stato.get("appello")
    if not a or not isinstance(risposta, str) or not risposta.strip():
        return risposta
    if falsi := _accusati(a, risposta[:20_000]):
        suoi = [w for n, w in a["presenti"] if n in falsi]
        via = lambda r: re.match(r"\s{0,8}(?:[-•*]|\d{1,2}[.)])\s", r) and any(_c_e({"parole": w}, f" {_piano(r)} ") for w in suoi) and not any(_c_e({"parole": w}, f" {_piano(r)} ") for _n, w in a["mancano"])  # noqa: E731
        aperta, tenute = False, []
        for r in risposta.split("\n"):
            voce = bool(re.match(r"\s{0,8}(?:[-•*]|\d{1,2}[.)])\s", r))
            if r.strip() and not voce:
                detta = " ".join(liscio(r).replace("’", "'").split())
                aperta = bool(_MANCA.search(detta)) and r.rstrip("*_ ").endswith(":") and not _L_HA_DATO.search(detta)
            if not (aperta and via(r) and not _L_HA_DATO.search(" ".join(liscio(r).replace("’", "'").split()))):
                tenute.append(r)
        risposta = "\n".join(tenute)
    if not _zitti(a, risposta[:20_000]) and not _accusati(a, risposta[:20_000]):
        return risposta
    return risposta.rstrip() + "\n\n**Chi manca ancora:** " + (", ".join(n for n, _w in a["mancano"]) or "nessuno") + "."


def il_cognome(stato: dict, parole) -> str:
    """«Borsa» o «Ugo»? L'elenco gia' letto ha una colonna coi cognomi. "" = non c'e'."""
    sue = sorted(_piano(" ".join(map(str, parole))).split())
    for t in (stato.get("documenti_letti") or {}).values():
        for p in persone(t):
            if p["cognome"] and sorted(p["parole"]) == sue:
                return p["cognome"]
    return ""
