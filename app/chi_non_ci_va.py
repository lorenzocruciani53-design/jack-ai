"""«Quello di Elio Ferri non metterlo, che passa lui»: e nel file nuovo c'era (1/1/2027).

Chi non ci va l'ha detto l'utente, e se il suo nome sta per finire nel documento si vede prima di scriverlo. Vale per i nomi che ci sono anche in quello che Jack ha letto («tranne Ferri» in una frase che parla d'altro non conta).
- detti(chiesto):   i nomi da lasciare fuori;
- fermo(stato, a):  il file che sta per scrivere ne contiene uno. Una volta sola: se ci deve stare per un altro motivo, la stessa chiamata rimandata passa.
Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_NOME = r"((?:[A-ZÀ-Ý][\w'’-]+)(?:\s(?:d[aie]l?\s)?[A-ZÀ-Ý][\w'’-]+){0,2})"
_MINUSCOLO = r"([^\W\d_]{3,}\s[^\W\d_]{3,})"
_NON_CI_VA = (r"(?:non (?:ci va|ci vanno|metter\w+|lo mettere|la mettere|va mess[oa]|vanno mess\w|includer\w+|inserir\w+|contar\w+|aggiunger\w+|considerar\w+|serve|ci deve\w* (?:essere|stare|andare)|deve\w* (?:esserci|starci|andarci))"
              r"|(?:lasci\w+|tien\w+) fuori|lasciala fuori|lascialo fuori|escludi\w*|salta(?:lo|la|li)|togli(?:lo|la|li|ete\w*)|toglil[oaie]|leave (?:him|her|it|them)? ?out|don't include)")
_PRIMA = tuple(re.compile(rf"\b(?i:quell[oaie]|l'ordine|la riga|il pacco|la parte|i dati|la scheda|la voce|il foglio|la spedizione)\s(?i:di|del|della|dell'|dei|per)\s?{n}\s?,?\s?(?:\w+\s){{0,2}}?(?i:{_NON_CI_VA})") for n in (_NOME, _MINUSCOLO))
_NUDO = re.compile(rf"(?:(?<=[.;:!?\n,]\s)|(?<=^)|(?<=\b[eE]\s)|(?<=\b[mM]a\s)){_NOME}\s?,?\s(?:\w+\s){{0,1}}?(?i:{_NON_CI_VA})", re.M)
_TRANNE = re.compile(rf"\b(?i:tranne|trann[ea] che|eccetto|escluso|esclusa|esclusi|escluse|ad eccezione di|a parte|senza mettere|senza includere|non mettere|non includere|lascia fuori|lasciami fuori|escludi|except(?: for)?|leave out)\s(?i:(?:l'ordine|quell[oaie]|la riga|i dati|il pacco|la spedizione)\s)?(?i:di\s|per\s|del\s|della\s|dell')?{_NOME}(?:\s?(?:,|e|ed|and)\s{_NOME})?(?:\s?(?:,|e|ed|and)\s{_NOME})?")
_NON_NOMI = frozenset("word excel pdf natale pasqua capodanno ferragosto lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre jack iva italia euro documenti download desktop whatsapp".split())


def detti(chiesto) -> list[str]:
    """I nomi che l'utente ha detto di lasciare fuori."""
    t = re.sub(r"[ \t]+", " ", str(chiesto or "")[:6000]).replace("’", "'")
    nomi = [m[1] for p in _PRIMA for m in p.finditer(t)] + [m[1] for m in _NUDO.finditer(t)] + [x for m in _TRANNE.finditer(t) for x in m.groups() if x]
    buoni = []
    for n in nomi:
        n = re.sub(r"^(?i:quell[oaie] d\w{1,4}'?\s|(?:il|lo|la|i|gli|le|un|una|uno|the|quell[oaie]|quest[oaie]|signor\w?|sig\.?)\s)+", "", n)
        if not n or all(p in _NON_NOMI for p in liscio(n).split()) or liscio(n) in map(liscio, buoni):
            continue
        buoni.append(n)
    return buoni[:12]


def _c_e(nome: str, testo: str) -> bool:
    parti = [re.escape(p) for p in liscio(nome).split() if len(p) > 2]
    if not parti:
        return False
    dritto, rovescio = r"[\s,|]{1,3}(?:\w\.?\s)?".join(parti), r"[\s,|]{1,3}".join(reversed(parti))
    return bool(re.search(rf"(?<!\w)(?:{dritto}|{rovescio})(?!\w)", testo))


def fermo(stato: dict, a, chiesto) -> str:
    """Nel documento che sta per scrivere c'e' uno che l'utente ha detto di lasciare fuori. "" = va bene."""
    if stato.get("non_ci_va") or not isinstance(a, dict) or not (nomi := detti(chiesto)):
        return ""
    letto = liscio("\n".join(str(t)[:60_000] for t in list((stato.get("documenti_letti") or {}).values())[:20]) + "\n" + "\n".join(str(f[2])[:20_000] for f in (stato.get("fatti_pc") or [])[-30:]))
    dentro = liscio(json.dumps({k: a[k] for k in ("testo", "sezioni", "tabella", "tabelle", "fogli", "righe", "punti", "contenuto", "in_fondo", "in_cima") if a.get(k)}, ensure_ascii=False).replace("\\n", "\n").replace('"', "|"))
    male = [n for n in nomi if _c_e(n, dentro) and _c_e(n, letto)]
    if not male:
        return ""
    stato["non_ci_va"] = True
    quali, c_e = ", ".join(f"«{n}»" for n in male), "ci sono" if len(male) > 1 else "c'e'"
    return (f"NON FATTO: l'utente ha detto che {quali} non ci {'vanno' if len(male) > 1 else 'va'}, e in quello che stai per scrivere {c_e}. Rifai questa stessa chiamata senza, e se ci sono dei totali rifalli. "
            "Se invece ci deve stare per un altro motivo detto dall'utente, rimanda questa stessa chiamata com'e': la prossima passa.")
