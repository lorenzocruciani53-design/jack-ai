"""Nel menù del campo la colazione c'è due volte, e il programma la contava una volta sola (1/1/2027).

Provando Jack con un'AI vera: «una riga sola per ogni ingrediente, col totale». Ha messo i piatti in un dizionario, {piatto: ricette[piatto] for piatto in menu}, e il latte di domenica e' sparito. Nessun errore, solo un numero piu' basso.
- nota():   sotto a un elenco letto (.csv): «colazione» c'e' 2 volte. Solo nelle colonne dove quasi ogni voce e' diversa: li' una ripetuta e' un fatto;
- guarda(): il programma appena scritto fa un dizionario da quell'elenco. Una volta per file.
Solo regole, sta sul server."""
from __future__ import annotations

import ast
import collections
import csv
import re
import textwrap

_NUMERATA = re.compile(r"^\s{0,12}\d{1,7}\| ?(.*)$")
_ELENCHI = (".csv", ".tsv")


def nota(stato: dict, percorso: str, testo) -> str:
    """Le voci ripetute di un elenco, e si tengono a mente."""
    if not str(percorso).lower().endswith(_ELENCHI):
        return ""
    righe = [m[1] for r in str(testo or "")[:300_000].split("\n") if (m := _NUMERATA.match(r)) and m[1].strip()]
    if not 4 <= len(righe) <= 3000:
        return ""
    segno = max("\t;,|", key=righe[0].count)
    if not righe[0].count(segno):
        return ""
    try:
        tabella = [r for r in csv.reader(righe, delimiter=segno)]
    except csv.Error:
        return ""
    titoli, dati = tabella[0], [r for r in tabella[1:] if len(r) == len(tabella[0])]
    if len(dati) < 3 or len(dati) < .8 * (len(tabella) - 1):
        return ""
    fuori = []
    for c, titolo in enumerate(titoli):
        in_fila = [" ".join(r[c].split()).lower() for r in dati if re.search(r"[^\W\d_]{2}", r[c])]
        voci = collections.Counter(in_fila)
        tante = {v: n for v, n in voci.items() if n > 1}
        if tante and sum(voci.values()) == len(dati) and len(voci) >= .6 * len(dati) and len(tante) <= 5 and not any(a == b for a, b in zip(in_fila, in_fila[1:])):   # una sotto l'altra sono un gruppo («maccheroni; pasta», «maccheroni; olio»), e si vede
            fuori.append((titolo.strip(), tante))
    if not fuori:
        return ""
    stato.setdefault("due_volte", {})[str(percorso)] = fuori
    return "\n" + "\n".join(f"- in «{t}» " + ", ".join(f"«{v}» c'e' {n} volte" for v, n in tante.items()) for t, tante in fuori) + ": se il programma conta le righe, valgono tutte."


def _dizionario(testo: str) -> str:
    """Il pezzo che tiene ogni voce una volta sola: {x: … for x in elenco}, dict.fromkeys(elenco). "" = non c'e'."""
    for prova in (testo, textwrap.dedent(testo), "if 1:\n" + textwrap.indent(textwrap.dedent(testo), " ")):
        try:
            albero = ast.parse(prova)
            break
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            continue
    else:
        return ""
    for n in ast.walk(albero):
        uno = isinstance(n, ast.DictComp) and len(n.generators) == 1 and isinstance(n.key, ast.Name) and isinstance(n.generators[0].target, ast.Name) and n.key.id == n.generators[0].target.id
        uno = uno and any(isinstance(x, ast.Name) and x.id == n.key.id for x in ast.walk(n.value))   # {squadra: 0 for squadra in …} prepara i conti, e va bene
        # {x: conta(x) for x in set(…)}, e quelli che contano con .count(x) o sommano, le ripetizioni le hanno gia' guardate
        if uno and not isinstance(n.generators[0].iter, (ast.Set, ast.Dict)) and not re.search(r"\b(?:set|sorted|keys|items|Counter)\(|\.count\(|\bsum\(", pezzo := ast.unparse(n)):
            return pezzo
    return ""


def guarda(stato: dict, percorso: str, scritto) -> str:
    """Sotto a «Riscritto spesa.py»."""
    ripetuti = stato.get("due_volte") or {}
    if not ripetuti or not str(percorso).lower().endswith(".py") or percorso in stato.get("due_volte_dette", ()) or not isinstance(scritto, str) or len(scritto) > 200_000 or not (pezzo := _dizionario(scritto)):
        return ""
    file, fuori = next(iter(ripetuti.items()))
    file = re.split(r"[\\/]", file)[-1]
    if (da := re.search(r"\bin\s+(\w{1,60})\b", pezzo)) and re.search(rf"(?m)^[ \t]*{da[1]}[ \t]*=[ \t]*[\[({{]", scritto):   # l'elenco e' scritto li' nel programma, non e' quello del file
        return ""
    stato.setdefault("due_volte_dette", []).append(percorso)
    voce, n = next(iter(fuori[0][1].items()))
    return (f"\nATTENZIONE: «{' '.join(pezzo.split())[:160]}» tiene ogni voce una volta sola, e in {file} «{voce}» c'e' {n} volte: una va persa, senza nessun errore. "
            "Se deve contare tutte le volte, scorri l'elenco com'e' e somma; poi prova il programma e rifai a mano il conto di una voce che ne dipende.")
