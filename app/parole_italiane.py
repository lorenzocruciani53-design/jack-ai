"""Rime, anagrammi e parole con certe lettere (1/1/2027): «cosa fa rima con cuore?», «anagramma di roma», «parole di 5 lettere che finiscono in ola», «che parole faccio con le lettere r t a o m e», «c_s_ra».

Un'AI legge le parole a pezzi, non a lettere: qui sbaglia spesso e non se ne accorge. vocabolario.txt: una parola per riga, dalla piu' usata, con quante lettere ci sono dalla vocale accentata alla fine
(«cuore3»: -ore); prima nomi, aggettivi e verbi, poi «questo» e «quando»; dopo «#» le parole rare. Le volgari non ci sono: le chiedono anche i bambini. Parole da napolux/paroleitaliane (MIT), accenti dal Wikizionario inglese (CC BY-SA, via kaikki.org), uso da hermitdave/FrequencyWords (CC BY-SA 4.0)."""
from __future__ import annotations

import pathlib
import re
from collections import Counter
from functools import lru_cache

_L = "a-zàèéìòù"
_N = {"una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "quindici": 15, "venti": 20, "trenta": 30}
_NUM = rf"(?:\d{{1,2}}|{'|'.join(_N)})"
_TESTA = rf"(?:(?:jack )?(?:mi )?(?:dimmi|dammi|trova(?:mi)?|elenca(?:mi)?|scrivi(?:mi)?|cerca(?:mi)?|fammi|fai|sai|suggerisci(?:mi)?|mi servono|mi serve|voglio|vorrei) )?(?:(?:un )?elenco di |una lista di |(?:tutte )?le |delle |dei |degli |gli |una? |un'|altre |qualche |alcune )?(?:({_NUM}) )?(?:altre )?"
_RIMA = re.compile(rf"{_TESTA}(?:(?:che )?(?:cosa|che) fa rima con|(?:quali |che )?(?:parol[ae]|termini)(?: italiane)? (?:che )?(?:fa|fanno|facciano|faccia|rima|rimano|in) ?(?:rima )?con|rim[ae] (?:con|di)|chi fa rima con|fa rima con) (?:la parola |il nome )?([{_L}]{{2,20}})")
_ANAGRAMMA = re.compile(rf"{_TESTA}(?:(?:qual è|quali sono|trova|fai|sai|c'è|esiste|esistono) )?(?:l'|un |gli |degli )?anagramm[ai] (?:di|della parola|con|per|del nome) (?:la parola |parola )?([{_L}]{{3,14}})")
_CON_LE_LETTERE = re.compile(rf"(?:{_TESTA})?(?:(?:che|quali) )?parol[ae](?: italiane)?(?: (?:posso|si possono|si può|riesco a) (?:fare|formare|comporre)| (?:faccio|si fanno|si formano))? (?:con|usando) (?:queste |le )?(?:lettere|letter[ae])(?: di| della parola)?:? ?([a-z](?:[ ,]+(?:e )?[a-z]){{2,11}}|[a-z]{{4,12}})")
_PAROLE = re.compile(rf"{_TESTA}(?:(?:che|quali) )?parol[ae](?: italiane)?((?:,? ?(?:e )?(?:(?:di|con|da|lung[ah]e?) {_NUM} lettere|(?:che )?(?:inizi\w*|cominci\w*) (?:con|per)(?: la lettera| le lettere)? «?[{_L}]{{1,6}}»?|(?:che )?(?:finisc\w*|termin\w*) (?:con|in|per)(?: la lettera| le lettere)? «?-?[{_L}]{{1,7}}»?|(?:che )?conten\w+(?: la lettera| le lettere)? «?[{_L}]{{1,7}}»?|con dentro «?[{_L}]{{1,7}}»?))+)")
_SCHEMA = re.compile(rf"(?:(?:{_TESTA})?(?:(?:parola|soluzione|cruciverba)(?: del cruciverba)?(?: di {_NUM} lettere)?(?: con lo schema| con queste lettere)?:? ?))?([{_L}_.?*-](?: ?[{_L}_.?*-]){{2,15}})")
_PALINDROME = re.compile(rf"{_TESTA}(?:parole )?(?:palindrom[ei]|parole che si leggono (?:uguali |allo stesso modo )?al contrario)(?: italiane)?")


@lru_cache(maxsize=1)
def _testo() -> tuple[str, int]:
    t = "\n" + (pathlib.Path(__file__).parent / "vocabolario.txt").read_text(encoding="utf-8")
    return t, t.index("\n#\n")


def _quante(x: str | None, solito: int) -> int:
    n = int(x) if x and x.isdigit() else _N.get(x or "", solito)
    return max(1, min(n, 50))


def _trova(modo: str, quante: int = 400) -> tuple[list[str], list[str]]:
    """Le parole (comuni, rare) di questa forma; `modo` e' gia' scritto da noi, mai dall'utente."""
    t, fine = _testo()
    comuni, rare = [], []
    for m in re.finditer(rf"\n({modo})(?=\d*\n)", t):
        (comuni if m.start() < fine else rare).append(m[1])
        if len(comuni) + len(rare) >= quante:
            break
    return comuni, rare


def _piatta(p: str) -> str:
    return p.translate(str.maketrans("àèéìòù", "aeeiou"))


def _accento(p: str) -> int:
    """Quante lettere dalla vocale accentata alla fine; 0 se non si sa."""
    if p[-1] in "àèéìòù":
        return 1
    t, _ = _testo()
    if m := re.search(rf"\n{p}(\d*)\n", t):
        return int(m[1] or 0)
    # Un nome o una parola che non c'e': come le altre che finiscono cosi', se sono tutte d'accordo.
    for k in range(min(5, len(p) - 1), 2, -1):
        detti = Counter(re.findall(rf"{p[-k:]}(\d+)\n", t))
        if sum(detti.values()) >= 4:
            n, volte = detti.most_common(1)[0]
            return int(n) if volte >= .95 * sum(detti.values()) and int(n) <= k else 0
    return 0


def _in_fila(p: list[str]) -> str:
    return ", ".join(p)


def _rime(parola: str, quante: int) -> str:
    n = _accento(parola)
    if not n or n > len(parola):
        return ""
    coda = parola[-n:]
    comuni, rare = _trova(rf"[{_L}]*{coda}(?={n}\n)", 4000)
    def diverse(x):
        return [w for w in x if w != parola and not w.endswith(parola)]
    buone = (diverse(comuni) + diverse(rare))[:quante]
    if not buone:
        return f"Non trovo parole italiane che facciano rima con «{parola}»."
    if len(buone) == 1:
        return f"Con «{parola}» fa rima **{buone[0]}**."
    return f"Con «{parola}» fanno rima: **{_in_fila(buone)}**."


def _anagrammi(parola: str) -> str:
    lettere = Counter(_piatta(parola))
    comuni, rare = _trova(rf"[{''.join(lettere)}àèéìòù]{{{len(parola)}}}", 60000)
    def buone(x):
        return [w for w in x if w != parola and Counter(_piatta(w)) == lettere]
    a, b = buone(comuni), buone(rare)
    if not a and not b:
        return f"Nessuna parola italiana del mio elenco, quasi 60.000, è un anagramma di «{parola}». Mettendo insieme più parole si può provare."
    if not a:
        a, b = b, []
    return f"{'Un anagramma' if len(a) == 1 else 'Anagrammi'} di «{parola}»: **{_in_fila(a[:20])}**." + (f" Più rare: {_in_fila(b[:10])}." if b else "")


def _con_le_lettere(lettere: str) -> str:
    conta = Counter(lettere)
    comuni, rare = _trova(rf"[{''.join(conta)}]{{3,{len(lettere)}}}", 60000)
    buone = [w for w in comuni if not Counter(w) - conta]
    if not any(len(w) == len(lettere) for w in buone):
        buone += [w for w in rare if len(w) >= len(lettere) - 1 and not Counter(w) - conta]
    if not buone:
        return ""
    gruppi: dict[int, list[str]] = {}
    for w in buone:
        gruppi.setdefault(len(w), []).append(w)
    righe = [f"- {n} lettere: {_in_fila(gruppi[n][:12])}" for n in sorted(gruppi, reverse=True)][:5]
    return f"Con le lettere {' '.join(lettere.upper())}, dalla più lunga:\n\n" + "\n".join(righe)


def _che_siano(pezzi: str, chieste: str | None, intera: str) -> str:
    quanto = inizio = fine = dentro = ""
    for m in re.finditer(rf"({_NUM}) lettere|(?:inizi\w*|cominci\w*) (?:con|per)(?: la lettera| le lettere)? «?([{_L}]+)|(?:finisc\w*|termin\w*) (?:con|in|per)(?: la lettera| le lettere)? «?-?([{_L}]+)|(?:conten\w+(?: la lettera| le lettere)?|con dentro) «?([{_L}]+)", pezzi):
        nuovo = m[1] or m[2] or m[3] or m[4]
        if nuovo in ("la", "le", "una", "un") and not m[1]:
            return ""
        if m[1]:
            quanto = m[1]
        elif m[2]:
            inizio = nuovo
        elif m[3]:
            fine = nuovo
        else:
            dentro = nuovo
    n = _quante(quanto, 0) if quanto else 0
    if not (inizio or fine or dentro) and not n:
        return ""
    def sicura(x):   # «perche'» e «perché»: la vocale vale anche accentata, in fondo
        return re.sub(r"[aeiou]$", lambda m: {"a": "[aà]", "e": "[eèé]", "i": "[iì]", "o": "[oò]", "u": "[uù]"}[m[0]], x)
    modo = (rf"(?=[{_L}]{{{n}}}\d*\n)" if n else "") + (rf"(?=[{_L}]*{dentro})" if dentro else "") + inizio + rf"[{_L}]*" + sicura(fine)
    comuni, rare = _trova(modo)
    quante = _quante(chieste, 1 if re.search(r"\bparola\b", intera) and not chieste else 15)
    if quante == 1:
        quante = 8
    tutte = [w for w in comuni + rare if len(w) > 2 and w not in (inizio, fine)]
    come = " e ".join(x for x in (f"che iniziano con «{inizio}»" if inizio else "", f"che finiscono in «{fine}»" if fine else "", f"con dentro «{dentro}»" if dentro else "") if x)
    come = " ".join(x for x in (f"di {n} lettere" if n else "", come) if x)
    if not tutte:
        return f"Non trovo parole italiane {come}."
    return f"Parole {come}: **{_in_fila(tutte[:quante])}**."


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 5 <= len(testo) <= 110 or "\n" in testo.strip():
        return ""
    t = re.sub(r"[«»\"“”]", "", " ".join(testo.replace("’", "'").split())).strip(" ?!.,").lower()
    if m := _RIMA.fullmatch(t):
        return _rime(m[2], _quante(m[1], 15))
    if m := _ANAGRAMMA.fullmatch(t):
        return _anagrammi(m[2])
    if m := _CON_LE_LETTERE.fullmatch(t):
        lettere = re.sub(r"[ ,]+(?:e (?=[a-z]$))?|[ ,]", "", m[2])
        return _con_le_lettere(lettere) if 3 <= len(lettere) <= 12 else ""
    if m := _PAROLE.fullmatch(t):
        return _che_siano(m[2], m[1], t)
    if _PALINDROME.fullmatch(t):
        comuni, rare = _trova(rf"([a-z])(?:[a-z]*)\2", 60000)
        return f"Parole che si leggono uguali al contrario: **{_in_fila([w for w in comuni + rare if len(w) > 2 and w == w[::-1]][:15])}**."
    # «s.p.a.» e «c*volo» non sono cruciverba: senza dirlo, contano solo i trattini bassi
    if ("_" in t or re.search(r"(?:parola|cruciverba|soluzione|schema|lettere)\b.*[.?*-]", t)) and (m := _SCHEMA.fullmatch(re.sub(r" +", " ", t))):
        schema = re.sub(r" ", "", m[2])
        if len(re.findall(rf"[{_L}]", schema)) < 2 or len(re.findall(r"[_.?*-]", schema)) < 1:
            return ""
        comuni, rare = _trova("".join(c if c.isalpha() else f"[{_L}]" for c in schema))
        tutte = comuni + rare
        return f"Ci stanno: **{_in_fila(tutte[:15])}**." if tutte else ""
    return ""
