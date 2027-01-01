"""Cercava l'attestato HACCP, e ha aperto quello della sicurezza sul lavoro (1/1/2027).

Provando Jack con un'AI vera: «ho rifatto l'haccp, l'attestato è nei Download, correggi fino a quando vale». La ricerca diceva in quale dei due c'era scritto HACCP, e sotto elencava l'altro, che aveva solo il nome della
persona. L'AI ha aperto l'altro, e nel curriculum è finita una scadenza che non c'entrava, detta come giusta.
- nota():   sotto al documento appena letto, se la parola cercata lì non c'è ed è in uno che ha trovato e non ha aperto;
- manca():  prima di rispondere, se quello giusto non l'ha mai letto e ha già cambiato qualcosa. Una volta per parola.
Solo regole, e solo per una parola precisa che ha detto l'utente. Sta sul server."""
from __future__ import annotations

import json
import re

from . import estranei
from .quale_riga import liscio

_TROVATO = re.compile(r"(?m)^[ \t]{0,4}- ([^\n—]{3,300}?\.\w{2,5})(?:, \d[^\n—]{0,30})? — «([^\n]{1,400})»")
_DENTRO = re.compile(r"C'E' SCRITTO DENTRO quest[oi] document[oi][^\n]{0,80}:\n")
_ALTRI = re.compile(r"\nQuesti non hanno|\nIn questi «|\nSe la risposta|\nC'E' SCRITTO DENTRO QUEST")
_SCRIVE = ("pc_file_cambia", "pc_foglio", "crea_file", "modifica_file")


def _corto(p) -> str:
    return re.split(r"[\\/]", str(p or ""))[-1].lower()


def _args(a) -> dict:
    try:
        a = json.loads(a) if isinstance(a, str) else a
    except ValueError:
        return {}
    return a if isinstance(a, dict) else {}


def _cercate(stato: dict, chiesto: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """[(la parola cercata, [(il documento dove c'e' scritta, la riga)])], solo per una parola sola che ha detto l'utente."""
    detto, fuori = set(re.findall(r"\w+", liscio(chiesto)[:20_000])), []
    for nome, a, esito in list(stato.get("fatti_pc") or [])[-60:]:
        a, e = _args(a), str(esito)
        parola = liscio(str(a.get("cerca") or "")).strip(" «»\"'.")
        if nome != "pc_file_leggi" or a.get("azione") != "cerca" or not re.fullmatch(r"\w{3,20}", parola) or parola not in detto or not (m := _DENTRO.search(e)):
            continue
        pezzo = _ALTRI.split(e[m.end() - 1:], maxsplit=1)[0]
        if li := [(x[1].strip(), x[2]) for x in _TROVATO.finditer(pezzo) if re.search(rf"\b{re.escape(parola)}\b", liscio(x[2]))]:
            fuori.append((parola, li))
    return fuori


def _nominato(dove: str, giusto: str, chiesto: str) -> bool:
    """Quel documento l'ha detto lui: una parola del suo nome che in quello giusto non c'e' («nella disdetta della luce», fra disdetta.docx e reclamo.docx)."""
    nomi = lambda f: {p for p in re.findall(r"[^\W\d_]{3,}|\d+", liscio(_corto(f).rsplit(".", 1)[0].replace("_", " ")))}  # noqa: E731
    return bool((nomi(dove) - nomi(giusto)) & set(re.findall(r"[^\W\d_]{3,}|\d+", liscio(chiesto)[:20_000])))


def _letti(stato: dict) -> dict[str, str]:
    return {_corto(k): liscio(str(v)[:60_000]) for k, v in (stato.get("documenti_letti") or {}).items()}


def _sbagliati(stato: dict, chiesto: str, quale: dict[str, str]) -> list[tuple[str, str, str, str]]:
    """[(parola, il documento letto che non ne parla, quello giusto, la sua riga)]"""
    fuori, letti = [], _letti(stato)
    for parola, li in _cercate(stato, chiesto):
        giusti = {_corto(f) for f, _r in li}
        if parola in (stato.get("letto_l_altro") or {}) or re.search(rf"\b{parola}\b[^.!?\n]{{0,30}}\b(?:lasci|non (?:tocc|serv|c'entr|interess))", liscio(chiesto)[:20_000]) or any(n in _SCRIVE and g in str(a).lower() for n, a, _e in stato.get("fatti_pc") or [] for g in giusti):
            continue   # gia' detto, o non gli serve, o quello giusto l'ha gia' cambiato
        if giusti & set(letti) or any(re.search(rf"\b{parola}\b", t) and _corto(k).rsplit(".", 1)[-1] in ("pdf", "jpg", "jpeg", "png") for k, t in letti.items()):
            continue   # quello giusto l'ha aperto
        for dove, testo in quale.items():
            # solo un documento come quello: fra il curriculum e l'attestato non c'e' da confondersi
            if testo.strip() and not re.search(rf"\b{parola}\b", liscio(testo[:60_000])) and any(_corto(dove).rsplit(".", 1)[-1] == g.rsplit(".", 1)[-1] for g in giusti) and _corto(dove) not in giusti and not _nominato(dove, li[0][0], chiesto):
                fuori.append((parola, dove, *li[0]))
                break
    return fuori


def nota(stato: dict, testi: dict[str, str]) -> str:
    if len(testi) != 1:
        return ""
    for parola, dove, giusto, riga in _sbagliati(stato, estranei.intera(stato), testi):
        stato.setdefault("letto_l_altro", {})[parola] = (str(dove), giusto, riga)
        return (f"\n\n(Dall'app: ATTENZIONE, in «{dove}» «{parola}» non c'e' scritto da nessuna parte. C'e' scritto in «{giusto}» («{riga[:160]}»), che hai trovato e non hai ancora letto: "
                f"leggi quello adesso, con pc_file_leggi {json.dumps({'azione': 'leggi', 'file': giusto}, ensure_ascii=False)}, e prendi i dati da li', non da questo. Se invece ti serviva proprio questo, vai avanti.)")
    return ""


def manca(stato: dict, risposta) -> str:
    """Ha cambiato un file dopo aver letto l'altro, e quello giusto non l'ha mai aperto."""
    letti = _letti(stato)
    for parola, (dove, giusto, riga) in (stato.get("letto_l_altro") or {}).items():
        if _corto(giusto) in letti or parola in stato.setdefault("letto_l_altro_detto", []) or not any(n in _SCRIVE for n, _a, _e in stato.get("fatti_pc") or []):
            continue
        stato["letto_l_altro_detto"].append(parola)
        return (f"(Controllo automatico di Jack, non dell'utente) Per «{parola}» hai letto «{dove}», dove di «{parola}» non c'e' scritto niente. C'e' scritto in «{giusto}» («{riga[:160]}»), e non l'hai mai aperto. "
                f"Leggilo adesso (pc_file_leggi, «leggi», «{giusto}»), guarda se il dato che hai scritto e' quello giusto, e se no correggilo nel file. Se invece «{dove}» era quello giusto, dillo all'utente col perche'. "
                "La risposta di prima l'utente non l'ha vista: racconta tutto quello che hai fatto.")
    return ""
