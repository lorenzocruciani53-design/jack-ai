"""La classe energetica scritta senza averla letta (28/12/2026).

Con un'AI vera: «trovami tre frigoriferi sotto i 500 euro e fammi una tabella con prezzo e classe energetica». Nell'elenco dei risultati c'erano nome, prezzo e consumi, la classe no: e nella tabella c'era scritto E, E, F.
Chi compra si fida, e i consumi sono un'altra cosa.
- manca():  torna indietro una volta, con la strada per leggerla (la scheda del modello);
- togli():  se resta scritta lo stesso, al posto della lettera va un trattino, e si dice perche'."""
from __future__ import annotations

import re

from . import lo_fa_jack, recapiti_inventati

_I = re.IGNORECASE
_LETTERA = r"[A-G](?:\+{1,3})?"
_NOME = r"(?:class[ei]\s{1,3}(?:di\s{1,3}efficienza\s{1,3}|di\s{1,3}consumo\s{1,3})?energetic[ah]e?|classe|efficienza\s{1,3}energetica|energy\s{1,3}(?:efficiency\s{1,3})?(?:class|rating|label)|energieeffizienz\w*|classe\s{1,3}[eé]nerg[eé]tique|clase\s{1,3}energ[eé]tica|classe\s{1,3}energ[eé]tica)"
_COLONNA = re.compile(rf"^[\s*`_]*{_NOME}[\s*`_()\w.]*$", _I)
_CELLA = re.compile(rf"^[\s*`_]*({_LETTERA})[\s*`_]*$")
_IN_RIGA = re.compile(rf"(?i:\b{_NOME})(?:\s{{1,3}}energetica)?[\s:*`_(«\"è=-]{{1,6}}({_LETTERA})(?![\w'’+])")
_LETTA = re.compile(rf"(?i:\b(?:class[ei]?|clase|energ\w*|efficien\w*|label|etichetta)\b)[^\n]{{0,40}}?[\s:(«\"]({_LETTERA})(?![\w'’+])|(?i:\b(?:class[ei]?|clase|energ\w*|efficien\w*)\b)[^\n]{{0,30}}\n\W{{0,6}}({_LETTERA})\W{{0,4}}\n")
# «Vuoi che cerchi modelli con classe A o B?», «dalla classe A alla G», «almeno di classe C»: qui la lettera non dice che classe ha un modello, e usciva «con classe — o B?» (30/12/2026, con un'AI vera).
_POI = rf"[*_`«\"“(]{{0,3}}(?-i:{_LETTERA})(?![\w'’+])"
_DOPO_IN_GENERALE = re.compile(rf"[*_`»\"”)]{{0,3}}\s{{0,2}}(?:(?:o|od|oppure|or|oder|ou|[-–→/])\s{{0,2}}(?:(?:di|in|la|class[ei]?|klasse)\s){{0,2}}{_POI}|(?:al(?:la)?|to|bis|à|a)\s(?:class[ei]?\s|klasse\s)?{_POI}|"
                               r"(?:o|e|ed|or|and|oder|und|ou|et|y)\s(?:(?:di|in)\s)?(?:super|infer|miglior|peggior|meglio|più|oltre|higher|better|above|lower|besser|höher|meilleur|mejor|melhor)|in (?:su|giù)\b)", _I)
_PRIMA_IN_GENERALE = re.compile(r"(?i:\b(?:almeno|minimo|al massimo|dalla|oltre|sotto|sopra|at least|mindestens)\s(?:(?:la|una|in|di|a)\s){0,2})$|(?i:\bdall[ae]\s(?:class[ei]\s)?(?-i:[A-G])\+{0,3}\s(?:fino\s)?alla\s)$|"
                                r"(?i:\b(?:cerc(?:a|are|arti|arne|ando|o|hi|hiamo)|mostr(?:i|o|are|arti)|trov(?:i|are|arti|arne)|ved(?:ere|a)|guard(?:a|i|are)|filtr(?:a|i|o|are|ando)|scegli(?:ere|erne)?|punt(?:a|i|are)|search|look|find|show|choose|pick|suchen?|finden?|zeigen?)\b)"
                                r"(?:(?!\b(?i:è|sono|ha|hanno|is|are|has|have|ist|sind|hat)\b)[^.!?;:()\nA-ZÀ-Þ]){0,120}$")
NON_C_E = "Dove c'è il trattino, la classe energetica nelle pagine che ho letto non c'era: non te la do a caso."


def _dette(risposta: str) -> list[tuple[int, int, int, str]]:
    """(riga, da, a, la lettera) di ogni classe scritta nella risposta: nella colonna di una tabella, o «classe E»."""
    fuori, colonna, dentro = [], -1, False
    for n, riga in enumerate(risposta[:20_000].split("\n")):
        dentro ^= riga.lstrip().startswith("```")
        if dentro:
            continue
        if not riga.lstrip().startswith("|"):
            colonna = -1
            fuori += [(n, m.start(1), m.end(1), m[1]) for m in _IN_RIGA.finditer(riga) if not _DOPO_IN_GENERALE.match(riga, m.end(1)) and not _PRIMA_IN_GENERALE.search(riga[max(0, m.start() - 200):m.start()])]
            continue
        celle, inizio = [], 0
        for pezzo in riga.split("|"):
            celle.append((inizio, pezzo))
            inizio += len(pezzo) + 1
        if colonna < 0:
            colonna = next((i for i, (_da, c) in enumerate(celle) if _COLONNA.match(c)), -2)
        elif 0 <= colonna < len(celle) and (m := _CELLA.match(celle[colonna][1])):
            fuori.append((n, celle[colonna][0] + m.start(1), celle[colonna][0] + m.end(1), m[1]))
    return fuori


def _mai_lette(stato: dict, risposta) -> list[tuple[int, int, int, str]]:
    if not isinstance(risposta, str) or not (stato.get("letti_pc") and (stato.get("browser_dove") or stato.get("pagine_viste"))) or not re.search(r"(?i)energ", risposta[:20_000]) or not (dette := _dette(risposta)):
        return []
    lette = {x for m in _LETTA.finditer(recapiti_inventati.saputo(stato)) for x in m.groups() if x}   # anche quello che ha trovato con una ricerca: «Classe efficienza energetica: E» era li', e usciva un trattino (30/12/2026)
    return [d for d in dette if d[3] not in lette]


def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per andarla a leggere, "" se va bene cosi'."""
    if stato.get("classi_rimandate") or stato.get("schermo_fermato") or not (fuori := _mai_lette(stato, risposta)):
        return ""
    stato["classi_rimandate"] = True
    mano = lo_fa_jack._davanti(stato)[0] or 1
    return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto la classe energetica («{'», «'.join(dict.fromkeys(d[3] for d in fuori))}»), e in niente di quello che hai letto c'e' scritta. Nell'elenco non c'e': "
            f"sta nella scheda di ogni modello. Apri la scheda di ognuno (pc_browser_clicca, mano {mano}, poi pc_browser_leggi con «cerca»: «classe») e rispondi con quello che leggi, per intero. "
            "Quella che non trovi lasciala fuori, e di' che li' non c'e' scritta: una classe inventata fa comprare la cosa sbagliata.")


def togli(stato: dict, risposta):
    """L'ultima difesa: la lettera mai letta diventa un trattino, e l'utente lo sa."""
    if not (fuori := _mai_lette(stato, risposta)):
        return risposta
    righe = risposta.split("\n")
    for n, da, a, _x in sorted(fuori, reverse=True):
        righe[n] = righe[n][:da] + "—" + righe[n][a:]
    testo, separa, dopo = "\n".join(righe).partition("\n```")
    return f"{testo.rstrip()}\n\n{NON_C_E}{chr(10) if separa else ''}{separa}{dopo}"
