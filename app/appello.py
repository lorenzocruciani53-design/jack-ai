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

MASSIMO, PERSONE = 40, 400
_FATTO = (r"(?:mandat|consegnat|inviat|spedit|portat|dat|fatt|compilat|firmat|caricat|rispost|restituit|presentat|ricevut|riconsegnat|post|allegat)[oaie]")
_SERVE = re.compile(rf"\bchi (?:\w+ ){{0,2}}?(?:manca|mancano)\b|\b(?:mancano|manca) (?:qualcuno|ancora qualcuno)\b|\bchi (?:\w+ ){{0,2}}?non (?:\w{{1,20}}(?:'\s?|\s)){{0,5}}?{_FATTO}\b|\bda chi non (?:\w{{1,20}}(?:'\s?|\s)){{0,5}}?{_FATTO}\b|"
                    r"\bwho(?:'s| is) missing\b|\bwho (?:has|have|did)(?:n'?t| not) (?:\w+ ){0,4}?(?:sent|send|submitted|submit|handed|hand|returned|return|given|filled|replied)\b")
_COGNOME, _NOME = re.compile(r"^(?:cognom[ei]|surname|last name|family name)$"), re.compile(r"^(?:nom[ei]|first name|name|nome di battesimo)$")
_INTERO = re.compile(r"^(?:nom[ei] e cognom[ei]|cognom[ei] e nom[ei]|nominativ[oi]|alunn[oaie]|student[ei]|studentess[ae]|ragazz[oaie]|bambin[oaie]|soci[oae]?|iscritt[oaie]|partecipant[ei]|atlet[aie]|persona|persone|chi|full name|student|members?|dipendent[ei]|condomin[oi]|invitat[oaie]|volontar[ioae]{1,2}|client[ei])$")
_GRUPPO = re.compile(r"^(?:class[ei]|sezion[ei]|class[ei] e sezion[ei]|grupp[oi]|squadr[ae]|cors[oi]|turn[oi]|repart[oi]|anno|class|group|team)$")
_UN_NOME = re.compile(r"^\W{0,4}(?:\d{1,3}\s{0,2}[.):-]\s{0,3})?(?P<n>[A-ZÀ-Ý][\w'’-]{1,24}(?:\s{1,2}[A-ZÀ-Ý][\w'’-]{1,24}){1,3})\s{0,3}[,;.]?\s{0,3}$")
_TITOLETTO = re.compile(r"^\W{0,4}(?P<t>[\w °^'’-]{1,30}?)\s{0,3}:?\s{0,3}$")


def _piano(t) -> str:
    return " ".join(re.findall(r"[^\W_]+(?:'[^\W_]+)?|'", liscio(str(t or "")).replace("’", "'")))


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
    righe = [r for r in str(testo or "")[:120_000].split("\n") if r.strip()][:2000]
    fuori, viste = [], set()

    def metti(nome: str, gruppo: str, cognome: str = "") -> None:
        parole = [p for p in _piano(nome).split() if not p.isdigit()]
        if len(parole) > 1 and len(parole) < 6 and tuple(sorted(parole)) not in viste and len(fuori) < PERSONE:
            viste.add(tuple(sorted(parole)))
            fuori.append({"nome": nome, "parole": parole, "gruppo": gruppo[:20], "cognome": _piano(cognome)})
    for i, r in enumerate(righe[:15]):   # una tabella col suo titolo
        testa = [" ".join(liscio(c).split()) for c in _celle(r)]
        cerca = lambda come: next((k for k, c in enumerate(testa) if come.match(c)), None)  # noqa: E731
        c, n, g, tutto = cerca(_COGNOME), cerca(_NOME), cerca(_GRUPPO), cerca(_INTERO)
        if len(testa) < 2 or (c is None or n is None) and tutto is None and (n is None or g is None):
            continue
        quali = [c, n] if c is not None and n is not None else [tutto if tutto is not None else n]
        for altra in righe[i + 1:]:
            celle = _celle(altra)
            if len(celle) > max(quali) and all(re.search(r"[^\W\d_]{2}", celle[k]) for k in quali) and not re.match(r"(?i)total", celle[quali[0]]):
                metti(" ".join(celle[k] for k in quali), celle[g] if g is not None and g < len(celle) else "", celle[c] if len(quali) == 2 else "")
        return fuori
    nomi = sum(bool(_UN_NOME.match(r)) for r in righe)
    if nomi >= 4 and nomi * 10 >= len(righe) * 6:   # un nome per riga, magari sotto al titolo del gruppo
        gruppo = ""
        for r in righe:
            if m := _UN_NOME.match(r):
                metti(m["n"], gruppo)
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
    chi = [p for p in gente if _c_e(p, dentro)]
    if len(chi) > 2:
        cima = f" {_piano(str(testo or '')[:400])} "   # nel tema nomina gli amici: conta chi sta in cima
        chi = [p for p in chi if _c_e(p, cima)]
        return (chi, True) if 0 < len(chi) < 3 else ([], True)
    if not chi:
        cima = f" {_piano(str(testo or '')[:600])} "   # «Cognome: Amati / Nome: Nora»
        chi = [p for p in gente if all(f" {w} " in cima for w in p["parole"])]
        chi = chi if len(chi) == 1 else []
    if chi or (chi := [p for p in gente if _c_e(p, fuori) or all(f" {w} " in fuori for w in p["parole"])]):
        return chi[:2], True
    sue = [p for p in gente if any(len(w) > 3 and f" {w} " in fuori for w in p["parole"])]   # «foto cartellone pagliai.jpg»: un Pagliai solo
    return (sue, False) if len(sue) == 1 else ([], True)


def ricorda(stato: dict, cartella: str, file: list[str]) -> None:
    """Che cosa c'e' in quella cartella: serve a sapere se i file sono stati letti tutti."""
    if cartella and 2 < len(file) <= 200:
        stato["appello_li"] = {"cartella": cartella, "file": list(file)}


def da_leggere(stato: dict, leggibile) -> list[str]:
    """I file di quella cartella ancora da aprire."""
    li = stato.get("appello_li")
    if not li or "appello" in stato:
        return []
    fine = _cartella(li["cartella"] + "/x")
    letti = {_corto(d).lower() for d in stato.get("documenti_letti") or {} if _cartella(d).endswith(fine.rpartition("/")[2])}
    quali = [f for f in li["file"] if leggibile(f) and f.lower() not in letti]
    return quali if len([f for f in li["file"] if leggibile(f)]) <= MASSIMO else []


def nota(stato: dict, chiesto) -> str:
    """Il confronto. "" = non l'ha chiesto, o manca ancora l'elenco o la cartella."""
    li, letti = stato.get("appello_li"), stato.get("documenti_letti") or {}
    if "appello" in stato or not li or not serve(chiesto):
        return ""
    fine = _cartella(li["cartella"] + "/x").rpartition("/")[2]
    suoi = {_corto(d): t for d, t in letti.items() if _cartella(d).rpartition("/")[2] == fine and _corto(d) in li["file"]}
    elenchi = sorted(((persone(t), d) for d, t in letti.items() if str(t).strip()), key=lambda x: -len(x[0]))
    if not elenchi or len(elenchi[0][0]) < 4:
        return ""
    gente, elenco = elenchi[0]
    di, ignoti, forse = {}, [], []
    for f in li["file"]:
        if f == _corto(elenco) and _cartella(elenco).rpartition("/")[2] == fine:
            continue
        chi, certo = di_chi(f, suoi.get(f), gente)
        for p in chi:
            di.setdefault(p["nome"], []).append(f)
            if not certo:
                forse.append(f"«{f}» sembra di {p['nome']}, dal nome del file")
        if not chi and not str(suoi.get(f) or "").strip():
            ignoti.append(f)
    if len(di) < 2 or len(di) * 3 < len(gente) and len(di) * 2 < len(li["file"]):   # quei file non sono delle persone di quell'elenco
        return ""
    col_gruppo = lambda p: p["nome"] + (f" ({p['gruppo']})" if p["gruppo"] else "")  # noqa: E731
    mancano = [p for p in gente if p["nome"] not in di]
    stato["appello"] = {"mancano": [(col_gruppo(p), p["parole"]) for p in mancano], "presenti": [(p["nome"], p["parole"]) for p in gente if p["nome"] in di], "ignoti": ignoti}
    return (f"\n\nCHI C'E' E CHI MANCA, confrontato dal programma nome per nome: l'elenco «{_corto(elenco)}» ({len(gente)} persone) coi {len(li['file'])} file di {li['cartella']}.\n"
            + (f"MANCANO, {len(mancano)}: " + ", ".join(map(col_gruppo, mancano)) + "." if mancano else "CI SONO TUTTI: ognuno ha il suo file.")
            + f"\nCI SONO, {len(di)}: " + "; ".join(f"{col_gruppo(p)}: " + ", ".join(f"«{f}»" for f in di[p["nome"]]) for p in gente if p["nome"] in di) + "."
            + ("\nNON E' SICURO: " + "; ".join(forse[:6]) + "." if forse else "")
            + (f"\nDi {', '.join(f'«{f}»' for f in ignoti[:8])} non si legge di chi e': potrebbe essere di uno di quelli che mancano, e va detto." if ignoti and mancano else "")
            + "\nNella risposta di' chi manca con questi nomi, tutti: non rifare il conto.")


_MANCA = re.compile(r"\bmanca\w*\b|\bnon (?:\w{1,20}(?:'\s?|\s)){0,5}?" + _FATTO + r"\b|\bancora da (?:consegnare|mandare|ricevere)\b|\bassent[ei]\b|\bmissing\b|\b(?:has|have)(?:n'?t| not)\b")


def _accusati(a: dict, risposta: str) -> list[str]:
    """Chi l'ha mandata, e nella lista di chi manca c'e' lo stesso."""
    fuori, aperta = [], False
    for riga in risposta.split("\n"):
        nuda = " ".join(liscio(riga).replace("’", "'").split())
        voce = bool(re.match(r"\s{0,8}(?:[-•*|]|\d{1,2}[.)])\s", riga))
        m = _MANCA.search(nuda)
        if not voce and nuda:
            aperta = bool(m) and nuda.rstrip("*_ ").endswith(":")
        pezzo = nuda if aperta and voce else re.split(r"[.;]|\b(?:ma|mentre|invece|tutti gli altri|gli altri)\b", nuda[m.start():])[0] if m and not voce else ""
        fuori += [n for n, w in a["presenti"] if pezzo and _c_e({"parole": w}, f" {_piano(pezzo)} ")]
    return list(dict.fromkeys(fuori))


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
                aperta = bool(_MANCA.search(" ".join(liscio(r).replace("’", "'").split()))) and r.rstrip("*_ ").endswith(":")
            if not (aperta and via(r)):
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
