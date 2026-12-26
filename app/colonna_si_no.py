"""«Solo le cose aperte a tutti», e nel foglio c'e' la colonna «Aperto a tutti»: si' o no, riga per riga (26/12/2026).

Provando Jack con un'AI vera: nel volantino per la gente c'era il montaggio dei gazebo, che e' per i volontari, e mancava il volo degli aquiloni giganti. Quali righe vanno e quali no sta scritto li': le sceglie il codice.
- nota(): sotto al foglio appena letto, quali sono le righe che vuole;
- nel_file(), nella_risposta(): ce n'e' una che non c'entra, o ne manca una. Una volta sola per lavoro.
Vale anche al contrario («chi non ha pagato», colonna «Pagato»). Parla solo se la colonna ha solo si' e no, e se tutte le parole dell'intestazione le ha dette l'utente. Solo regole, niente AI; sta sul server."""
from __future__ import annotations

import re

from . import di_chi_e
from .quale_riga import liscio

_SI = frozenset("si s x xx ✓ ✔ ☑ v yes y true vero ja oui sim ok".split())
_NO = frozenset("no n false falso nein non nao - – — ☐ 0".split()) | {""}
_SCEGLIE = re.compile(r"\b(?:solo|soltanto|solamente|unicamente|esclusivamente|only|just|nur|seulement|uniquement|so|somente|apenas|chi|quell[ei]|quali|coloro|those|who|which|ones|wer|welche\w*|diejenigen|ceux|celles|quien\w*|los que|las que|quem|os que|as que)\b")
_NEGA = re.compile(r"\b(?:non|not|didn't|hasn't|haven't|nicht|kein\w*|pas|no|nao|senza|without|ohne|sans|sin|sem)\b[^.;!?\n]{0,24}\Z")
_FUORI = re.compile(r"\b(?:esclus\w+|escludo|lasciat\w+ fuori|non|tranne|scartat\w+|senza|except|excluded?|not|without|ohne|nicht|sauf|pas|sans|salvo|sin|nao|sem)\b")
_GENERICHE = frozenset("sono stato stata stati state essere della delle dello degli dalla dalle nella nelle questo questa anche gia' data nome tipo note stato is are the has have been already".split())
MASSIMO = 60


def _radice(p: str) -> str:
    return p[:-1] if len(p) > 4 and p[-1] in "aeio" else p


def _parole(t, lunghe: int = 4) -> list[str]:
    return [_radice(p) for p in re.findall(r"[^\W\d_]+", liscio(str(t))) if len(p) >= lunghe and p not in _GENERICHE]


def _tabelle(testo: str) -> list[list[list[str]]]:
    """Le tabelle scritte «a | b | c», intestazione compresa."""
    fuori, ora = [], []
    for r in [*str(testo or "")[:200_000].splitlines(), ""]:
        celle = [c.strip() for c in r.split("|")] if " | " in r else []
        if len(celle) > 3 and not celle[0] and not celle[-1]:   # «| a | b |»
            celle = celle[1:-1]
        if celle and set("".join(celle)) <= set("-: "):
            continue
        if ora and 1 < len(celle) < len(ora[0]) <= len(celle) + 2:   # le ultime caselle vuote a volte non arrivano
            celle += [""] * (len(ora[0]) - len(celle))
        if ora and len(celle) != len(ora[0]):
            fuori += [ora] if len(ora) > 3 else []
            ora = []
        ora += [celle] if len(celle) > 1 else []
    return fuori


def _pari(p: str, q: str) -> bool:
    """«bezahlt» e «bezahlten»."""
    return p == q or min(len(p), len(q)) >= 5 and (p.startswith(q) or q.startswith(p)) and abs(len(p) - len(q)) <= 2


_E_L_ALTRO = re.compile(r"\A[\s,]{0,4}(?:ma|pero'?|e|o|oppure|but|and|or|aber|und|oder|mais|et|ou|pero|y|mas|tranne|eccett\w+|except)\s(?:(?:anche|also)\s)?(?:chi\s|quell\w\s|who\s)?(?:non|no|not|nicht|nein|pas|nao|il|la|i|le)\b")
_E_FALLO = re.compile(r"\b(?:e|poi|and|und|et|y)\s(?:poi\s)?(?:mand|mett|salv|famm|fai|scriv|damm|dimm|ordin|cre|stamp|spost|copi|aggiung|prepar|invi|send|save|put|make|print|write|tell)\w*")
_DOVE_STA = re.compile(r"\b(?:nel(?:l[ao'])?|sul(?:l[ao'])?|dal(?:l[ao'])?|in (?:un|una|uno|word|excel|ordine)|from|on the|in the|im|auf|dans|sur|en el)\b")
_IN_PIU = frozenset("gia ancora finora poi loro tutto tutta quota quote davvero proprio already yet bereits schon deja ya ja".split())


def _un_altra_condizione(prima: str, coda: str, t: list[list[str]], c: int) -> bool:
    """«chi ha pagato in contanti», «pagato 50 euro», «pagato ma non ha ritirato la tessera», «chi ha pagato e chi no»: la colonna da sola non basta, e l'elenco lo fa l'AI (26/12/2026: ne imponeva uno sbagliato)."""
    celle = {p for r in t[1:] for k, x in enumerate(r) if k != c for p in re.findall(r"[^\W_]{2,}", liscio(x)) if p not in _SI and p not in _NO}
    dette = lambda x: {p for p in re.findall(r"[^\W_]{2,}", x)}  # noqa: E731
    if _E_L_ALTRO.match(coda) or dette(prima) & celle:
        return True
    coda = _E_FALLO.split(re.split(r"[,:(]", coda)[0])[0]
    if dette(coda) & {p for p in celle if len(p) > 2 or p.isdigit()} or re.search(r"\d", coda):
        return True
    altre = {p for k, x in enumerate(t[0]) if k != c for p in _parole(x)}
    return any(not any(_pari(p, q) for q in altre) for p in _parole(_DOVE_STA.split(coda)[0]) if p not in {_radice(x) for x in _IN_PIU})


def _vuole(chiesto: str, titolo: str, t: list[list[str]] = (), c: int = 0) -> bool | None:
    """True = vuole le righe col si', False = quelle col no, None = di quella colonna non ha parlato."""
    parole = _parole(titolo)
    if not parole:
        return None
    for frase in re.split(r"[.;!?\n]|, (?=e |ma |and |but |und |et |y )", liscio(chiesto)[:4000]):
        for m in _SCEGLIE.finditer(frase):
            dopo = frase[m.end():m.end() + 90]
            dove = [next((n.start() for n in re.finditer(r"[^\W\d_]+", dopo) if _pari(_radice(n[0]), p)), -1) for p in parole]
            if min(dove) >= 0 and max(dove) - min(dove) <= 40 and not re.search(r"[:;]", dopo[:min(dove)]) and not re.search(r"[,:;]", dopo[min(dove):max(dove)]):
                fine = max(dove) + len(re.match(r"[^\W\d_]*", dopo[max(dove):])[0])
                if t and _un_altra_condizione(dopo[:min(dove)], frase[m.end() + fine:][:120], t, c):
                    return None
                return not _NEGA.search(frase[max(0, m.start() - 12):m.end()] + dopo[:min(dove)])
    return None


def scelte(chiesto, testo: str) -> dict:
    """{"colonna", "vuole", "si": [nome della riga], "altre": [...]}; {} = niente da scegliere."""
    if not isinstance(chiesto, str) or not _SCEGLIE.search(liscio(chiesto)[:4000]):
        return {}
    for t in _tabelle(testo):
        testa, righe = t[0], t[1:MASSIMO + 1]
        if len(t) - 1 > MASSIMO:
            continue
        for c, titolo in enumerate(testa):
            valori = [liscio(r[c]) for r in righe]
            if not all(v in _SI or v in _NO for v in valori) or not any(v in _SI for v in valori) or not any(v in _NO for v in valori) or (vuole := _vuole(chiesto, titolo, t, c)) is None:
                continue
            nomi = max((k for k in range(len(testa)) if k != c and len({liscio(r[k]) for r in righe}) == len(righe) and all(_parole(r[k], 3) for r in righe)), key=lambda k: sum(len(r[k]) for r in righe), default=None)
            if nomi is None:
                continue
            detto = set(_parole(chiesto[:4000], 3))
            if any(k != c and (pp := _parole(x)) and all(any(_pari(p, q) for q in detto) for p in pp) and (vv := {liscio(r[k]) for r in righe}) and vv <= _SI | _NO and vv & _SI for k, x in enumerate(testa)):
                return {}   # «ha pagato ma non ha ritirato la tessera»: le colonne sono due
            prese = [r[nomi] for r, v in zip(righe, valori) if (v in _SI) is vuole]
            return {"colonna": titolo, "vuole": vuole, "si": prese, "altre": [r[nomi] for r in righe if r[nomi] not in prese]} if prese else {}
    return {}


def nota(stato: dict, chiesto, documenti: dict[str, str]) -> str:
    """Da aggiungere sotto a quello che ha letto."""
    for testo in documenti.values():
        if s := scelte(chiesto, testo):
            stato["righe_si_no"] = s
            return (f"\n(L'utente vuole solo le righe con «{s['colonna']}»: {'sì' if s['vuole'] else 'no'}. Sono {len(s['si'])} su {len(s['si']) + len(s['altre'])}: {', '.join(f'«{n[:80]}»' for n in s['si'][:30])}. Le altre non ci vanno.)")
    return ""


def _sbagliate(s: dict, righe: list[str]) -> str:
    righe = [set(_parole(r, 3)) for r in righe if r.strip() and not _FUORI.search(liscio(r))]
    sue = {n: set(_parole(n, 3)) for n in (*s["si"], *s["altre"])}
    proprie = {n: pp - set().union(*(q for m, q in sue.items() if m != n)) for n, pp in sue.items()}
    intere = {n for n, pp in sue.items() if pp and any(pp <= r for r in righe)}
    accennate = {n for n in sue if any(proprie[n] & r for r in righe)} | intere
    if len(accennate) < 2 or not accennate & set(s["si"]):
        return ""
    di_troppo = [n for n in s["altre"] if n in intere and not any(sue[n] <= sue[g] for g in s["si"])]
    mancano = [n for n in s["si"] if n not in accennate]
    if not di_troppo and not mancano:
        return ""
    come, contro = ("sì", "no") if s["vuole"] else ("no", "sì")
    pezzi = [f"{', '.join(f'«{n[:80]}»' for n in di_troppo[:8])} non {'ci vanno' if len(di_troppo) > 1 else 'ci va'}: li' c'e' scritto {contro}"] if di_troppo else []
    pezzi += [f"manca{'no' if len(mancano) > 1 else ''} {', '.join(f'«{n[:80]}»' for n in mancano[:12])}"] if mancano else []
    return f"l'utente vuole solo le righe con «{s['colonna']}»: {come}. {'; '.join(pezzi)[0].upper()}{'; '.join(pezzi)[1:]}. Quelle giuste sono {len(s['si'])}, tutte: {', '.join(f'«{n[:80]}»' for n in s['si'][:30])}"


def _senza(dato, di_troppo, fondo: int = 0):
    """Lo stesso contenuto senza le righe che parlano solo di quelle che non ci vanno: righe di un testo, voci di un elenco, righe di una tabella, sezioni col loro nome nel titolo."""
    una = lambda v: isinstance(v, (str, int, float, type(None)))  # noqa: E731
    if fondo > 5:
        return dato
    if isinstance(dato, str):
        return "\n".join(r for r in dato.split("\n") if not di_troppo(r)) if "\n" in dato else dato
    if isinstance(dato, dict):
        return {k: _senza(v, di_troppo, fondo + 1) for k, v in dato.items()}
    if not isinstance(dato, list):
        return dato
    fuori = []
    for v in dato:
        riga = v if isinstance(v, str) and "\n" not in v else " | ".join(str(x) for x in v if x is not None) if isinstance(v, list) and v and all(map(una, v)) else ""
        if isinstance(v, dict):
            riga = str(v["titolo"]) if "titolo" in v else " | ".join(str(x) for x in v.values()) if all(map(una, v.values())) else ""
        if not riga or not di_troppo(riga):
            fuori.append(_senza(v, di_troppo, fondo + 1))
    return fuori


_DOVE = ("fogli", "tabella", "sezioni", "righe", "contenuto", "testo")


def _le_toglie_l_app(s: dict, argomenti: dict) -> list[str]:
    """L'AI piccola rifaceva la stessa chiamata coi gazebo dentro: se ognuna sta su una riga sua, le toglie l'app (26/12/2026). [] = non si puo', o manca anche qualcosa."""
    giuste, altre = [set(_parole(n, 3)) for n in s["si"]], {n: set(_parole(n, 3)) for n in s["altre"]}
    tolte = []

    def di_troppo(riga: str) -> bool:
        p = set(_parole(riga, 3))
        quali = [n for n, pp in altre.items() if pp and pp <= p and not any(pp <= g for g in giuste)]
        if not quali or any(g and len(g & p) > len(g) / 2 for g in giuste) or len(p) > 25 or _FUORI.search(liscio(riga)):
            return False
        tolte.extend(quali)
        return True
    nuovi = {k: _senza(argomenti[k], di_troppo) for k in _DOVE if argomenti.get(k)}
    if not tolte or _sbagliate(s, di_chi_e._a_righe(list(nuovi.values()))):
        return []
    argomenti.update(nuovi)
    return list(dict.fromkeys(tolte))


def tolte(stato: dict) -> str:
    """Da dire all'AI dopo aver scritto il documento."""
    quali = stato.pop("righe_si_no_tolte", None)
    return (f" Ho tolto io {', '.join(f'«{n[:80]}»' for n in quali)}: l'utente vuole solo {'quelle' if stato['righe_si_no']['vuole'] else 'quelle senza'} «{stato['righe_si_no']['colonna']}». Il documento e' gia' giusto, non rifarlo." if quali else "")


def nel_file(stato: dict, argomenti: dict, chiesto) -> str:
    """Prima di scrivere il documento. Una volta sola."""
    s = stato.get("righe_si_no")
    if not s or stato.get("righe_si_no_dette") and not stato.get("righe_si_no_da_me") or not isinstance(argomenti, dict):
        return ""
    corpo = [argomenti.get(k) for k in _DOVE if argomenti.get(k)]
    if not (cosa := _sbagliate(s, di_chi_e._a_righe(corpo))):
        return ""
    gia, stato["righe_si_no_dette"] = stato.get("righe_si_no_dette"), True
    if quali := _le_toglie_l_app(s, argomenti):
        stato["righe_si_no_tolte"], stato["righe_si_no_da_me"] = quali, True   # l'AI piccola riscrive il volantino coi gazebo di nuovo dentro: si tolgono ogni volta
        return ""
    return "" if gia else f"NON SCRITTO: {cosa}. Rifai la chiamata cosi'. Se invece l'utente vuole anche le altre, ripeti la stessa chiamata: questa volta passa."


def nella_risposta(stato: dict, risposta: str, chiesto) -> str:
    s = stato.get("righe_si_no")
    if not s:
        return ""
    cosa = _sbagliate(s, [r for r in str(risposta or "").splitlines() if re.match(r"\s*(?:[-•*|]|\d{1,2}[.)])", r)])
    return f"{cosa[0].upper()}{cosa[1:]}. Correggi la risposta e, se l'hai gia' scritto, anche il file." if cosa else ""
